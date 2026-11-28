"""Which CODE wrote a record row — as a separate per-run record, never a key
on the row. F107 `CODE-IDENTITY` (CL-372, CL-376, CL-377); build order step 2
of the live/working split, ruled by Hussain in ledger addendum 859: *"code
identity as a separate per-run record including a digest of uncommitted
closure files, never a key on receipt rows"*, and the run record *"must also
name the writer"* (research/SPLIT-breaktest.md §8).

THE GAP, NAMED BEFORE THE BUILD (R3). The harness ledger is written by at
least five entry points on two code versions — the nightly and the watcher
from the working copy, the alerts loop and the run room's two commands from a
release — and its rows carry no commit, no release, no writer and no digest.
The nightly runs the working copy's UNCOMMITTED bytes, which HEAD does not
name. So a GREEN or a RED could not be tied to the code that produced it, and
a rollback by truncation could not tell one writer's rows from another's.
What the system did in the gap's absence: nothing — every row read as the
estate's, from no code in particular.

WHAT THIS DOES.
* `identity(root)` names the code THIS PROCESS runs: `live_root.code_identity`
  (a release's id and commit, or the tree's HEAD), the first-party source
  files the process has LOADED (`sys.modules`, the exact set that ran — the
  Sacred recorder's rule, not the static closure, which over-approximates and
  costs eight seconds), each file's git blob id over its bytes on disk
  (`release.blob_id`), a digest over them all, and the files that are NOT the
  named commit: UNCOMMITTED in a tree (`deploy_gate.uncommitted`, one git
  status), EDITED_AFTER_EXPORT in a release (against the release's own
  manifest, no git), and CHANGED_SINCE_START either way (a source file whose
  mtime is after the process started: the bytes hashed may not be the bytes
  that ran, so the identity says it is not FAITHFUL rather than pretend). It
  also names the writer (the main script), the pid, the interpreter and the
  versions of the third-party distributions loaded.
* `RunRecorder(runs_path)` writes that identity ONCE per process per record
  file, before the first claim (write-ahead), an `identity_delta` row when the
  process has loaded further first-party files since, and one `claim` row per
  record row: the BYTE OFFSET the row was appended at (which
  `locked_append.append_line` returns, taken under the append lock, so it is
  exact under interleaved writers) and the sha256 of the row's bytes.
* `attribute(store_path, runs_path)` joins them back: every row of the store
  reads ATTRIBUTED (to one run's identity, its bytes verified), UNATTRIBUTED
  (no claim — a row from before this fold, from a writer on older code such
  as a release built before it, or a claim lost to a crash between the two
  appends), MISMATCH (a claim whose bytes differ: the store was rewritten) or
  CONFLICT (two claims for one offset). Claims pointing at no row are listed
  as ORPHAN. Nothing is inferred and nothing is guessed.

WHY NOT A KEY ON THE ROW. Ruled (addendum 859), and measured first: a
`code_identity` key made every strict reader raise (CL-372), and append-only
rows cannot be un-stamped. Addendum 717 ruling 1 (*"Every record row carries
the release id"*) is met for these stores THROUGH the join — every claimed row
resolves to its run's release id — without the key (R-F107-1, self-resolved,
provisional; see research/R-F107-code-identity.md).

* The BYTES of every file the named code does not carry (UNCOMMITTED,
  EDITED_AFTER_EXPORT) are kept once per blob in `<runs>_sources.jsonl`
  beside the run record, so a run is reproducible and not only verifiable
  once the working copy moves on (`source_bytes` returns them, checked
  against the blob id). Committed files are in git; a release's are in its
  folder; neither is copied.

WHAT IT DOES NOT DO. It never refuses, delays or alters a write: a failure to
record identity leaves the row UNATTRIBUTED, which the reader names. It
does not keep the bytes of a file CHANGED_SINCE_START — they are not the
bytes that ran, and the identity says it is not faithful. It reads the wall clock only to
know when the process started, which is a record, not a decision. It cannot
attribute a row written by code that predates it.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
from typing import Dict, Iterable, List, Optional, Tuple

from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

RUNS_SCHEMA = "run-identity-1"

#: row states of `attribute`
ATTRIBUTED, UNATTRIBUTED, MISMATCH, CONFLICT = (
    "ATTRIBUTED", "UNATTRIBUTED", "MISMATCH", "CONFLICT")

#: file states in an identity
UNCOMMITTED, EDITED_AFTER_EXPORT, CHANGED_SINCE_START, MISSING = (
    "UNCOMMITTED", "EDITED_AFTER_EXPORT", "CHANGED_SINCE_START", "MISSING")

_SOURCE_SUFFIX = ".py"
_LOCK = threading.Lock()


# ------------------------------------------------------------------ helpers
def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p))


def _rel(path: str, root: str) -> Optional[str]:
    """`path` relative to `root` in posix form, or None when outside it.
    `abspath`, never `resolve`: a release reaches the live tree through
    junctions and `resolve` escapes them (R-CL244 §3)."""
    a, r = _norm(path), _norm(root)
    if not (a == r or a.startswith(r.rstrip(os.sep) + os.sep)):
        return None
    return os.path.relpath(os.path.abspath(path), os.path.abspath(root)).replace(os.sep, "/")


def blob_id(data: bytes) -> str:
    """git's blob id (sha1 over "blob <len>\\0" and the bytes) — the function the
    release manifest uses, `release.blob_id`. Computed HERE, not imported:
    importing `release` put its `export` (whole-file writes of a stamp and a
    manifest) into the closure of every standing loop that reaches the
    ledger, which `tests/test_f98_store_writes.py` refuses (found by prod-2f,
    2026-10-23). `tests/test_run_identity.py` pins the two equal."""
    h = hashlib.sha1()
    h.update(f"blob {len(data)}\0".encode())
    h.update(data)
    return h.hexdigest()


def process_started() -> float:
    """When this process started (epoch seconds): psutil's create time, else
    the import time of this module (later than the true start, so it can
    only MISS a change, never invent one — stated in `identity`)."""
    try:
        import psutil
        return float(psutil.Process(os.getpid()).create_time())
    except Exception:
        return _IMPORTED_AT


_IMPORTED_AT = __import__("time").time()


def loaded_sources(root: str) -> List[str]:
    """Posix relpaths of the first-party source files this process has loaded
    (every module in `sys.modules` whose file is under `root`), plus the main
    script. Skips anything under a `.venv` or `site-packages`."""
    out = set()
    mods = list(sys.modules.values())
    main = sys.modules.get("__main__")
    for m in mods + ([main] if main is not None else []):
        f = getattr(m, "__file__", None)
        if not f or not f.endswith(_SOURCE_SUFFIX):
            continue
        rel = _rel(f, root)
        if rel is None or rel.startswith("..") or "site-packages" in rel or rel.startswith(".venv"):
            continue
        out.add(rel)
    return sorted(out)


def _writer(root: str) -> str:
    main = sys.modules.get("__main__")
    f = getattr(main, "__file__", None) or (sys.argv[0] if sys.argv else "")
    if not f:
        return "<interactive>"
    rel = _rel(f, root)
    return rel if rel is not None else os.path.basename(f)


def _packages() -> Dict[str, str]:
    """{distribution: version} for third-party distributions whose top-level
    packages this process has loaded (Sacred's dependency record)."""
    try:
        from importlib import metadata as md
        top = {n.split(".", 1)[0] for n in list(sys.modules)}
        out: Dict[str, str] = {}
        for pkg, dists in md.packages_distributions().items():
            if pkg in top:
                for d in dists:
                    try:
                        out[d] = md.version(d)
                    except Exception:
                        continue
        return dict(sorted(out.items()))
    except Exception:
        return {}


def _digest(pairs: Iterable[Tuple[str, Optional[str]]]) -> str:
    h = hashlib.sha256()
    for k, v in sorted(pairs, key=lambda kv: kv[0]):
        h.update(f"{k}\0{v}\n".encode())
    return h.hexdigest()


# ------------------------------------------------------------------ identity
def hash_files(root: str, rels: Iterable[str]) -> Dict[str, Optional[str]]:
    out: Dict[str, Optional[str]] = {}
    for rel in rels:
        try:
            with open(os.path.join(root, rel), "rb") as fh:
                out[rel] = blob_id(fh.read())
        except OSError:
            out[rel] = None
    return out


def _not_named(root: str, kind: str, rels: List[str], blobs: Dict[str, Optional[str]]
               ) -> Tuple[Optional[List[str]], str]:
    """(the loaded files whose bytes the named code does not carry, how that
    was checked). None means it could not be checked — never read as clean."""
    if kind == "release":
        try:
            with open(os.path.join(root, "RELEASE.manifest.json"), encoding="utf-8") as fh:
                man = json.load(fh)
        except (OSError, ValueError) as exc:
            return None, f"release manifest unreadable: {type(exc).__name__}"
        return sorted(r for r in rels if man.get(r) != blobs.get(r)), "release manifest"
    from adaptive_apex.governance.deploy_gate import uncommitted
    got = uncommitted(root, rels)
    if got is None:
        return None, "git status unavailable"
    return got, "git status against HEAD"


def code_root() -> str:
    """The root of the code this module belongs to: a release (its stamp) or a
    git tree, else -- a plain export with neither, as the sealed suite
    harnesses run -- the package's own parent. There the commit reads None and
    the not-named check reads NOT CHECKED, never clean."""
    try:
        return str(LR.root_of(__file__))
    except LookupError:
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def identity(root: Optional[str] = None, *, rels: Optional[List[str]] = None,
             started: Optional[float] = None) -> dict:
    """The identity of the code this process runs. `rels` and `started` are
    injectable for tests; production reads `loaded_sources` and
    `process_started`."""
    root = os.path.abspath(root) if root else code_root()
    ci = LR.code_identity(root)
    rels = sorted(rels) if rels is not None else loaded_sources(root)
    started = process_started() if started is None else started
    blobs = hash_files(root, rels)
    bad, how = _not_named(root, ci["kind"], rels, blobs)
    changed = []
    for rel in rels:
        try:
            if os.path.getmtime(os.path.join(root, rel)) > started:
                changed.append(rel)
        except OSError:
            pass
    state: Dict[str, str] = {}
    for rel in (bad or []):
        state[rel] = MISSING if blobs.get(rel) is None else (
            UNCOMMITTED if ci["kind"] == "tree" else EDITED_AFTER_EXPORT)
    for rel in changed:
        state.setdefault(rel, CHANGED_SINCE_START)
    files = [{"path": r, "blob": blobs.get(r), "state": state[r]} for r in sorted(state)]
    named = [(f["path"], f["blob"]) for f in files if f["state"] != CHANGED_SINCE_START]
    pk = _packages()
    return {
        "schema": RUNS_SCHEMA,
        "kind": ci["kind"], "release_id": ci["release_id"], "commit": ci["commit"],
        "root": root, "writer": _writer(root), "pid": os.getpid(),
        "python": sys.version.split()[0],
        "started": round(started, 3),
        "files": len(rels), "code_digest": _digest(blobs.items()),
        "not_named_by": how, "not_named_checked": bad is not None,
        "not_named": files,
        "uncommitted_digest": _digest(named) if named else None,
        "faithful": bad is not None and not changed,
        "packages": pk, "packages_digest": _digest(pk.items()),
    }


def run_id_for(ident: dict) -> str:
    stem = os.path.splitext(os.path.basename(ident.get("writer") or "run"))[0] or "run"
    return f"{stem}-{ident['pid']}-{int(ident['started'] * 1000)}"


# ------------------------------------------------------------------ recorder
_PROCESS: Dict[str, dict] = {}         # root -> {"ident", "rels"}


class RunRecorder:
    """Write-ahead identity plus one claim per record row, into `runs_path`.
    One identity per process per runs file; the identity itself is computed
    once per process per code root and shared."""

    def __init__(self, runs_path: str, *, root: Optional[str] = None) -> None:
        self.runs_path = runs_path
        self.root = os.path.abspath(root) if root else code_root()

    def _ident(self) -> dict:
        with _LOCK:
            st = _PROCESS.get(self.root)
            if st is None:
                ident = identity(self.root)
                st = _PROCESS[self.root] = {"ident": ident, "rels": set(loaded_sources(self.root)),
                                            "written": {}}
            return st

    @property
    def sources_path(self) -> str:
        return sources_path_for(self.runs_path)

    def _keep_sources(self, ident: dict) -> None:
        """Keep the BYTES of every file the named code does not carry, once
        per blob. A blob id makes the run VERIFIABLE; only the bytes make it
        REPRODUCIBLE once the working copy moves on (Sandve et al. 2013 rule
        4; Sacred stores the sources with the run). A committed file is in
        git and a release's in its folder, so only these are kept. A file
        CHANGED_SINCE_START is not kept: its bytes on disk are not the ones
        that ran."""
        from adaptive_apex.governance.locked_append import append_line
        import base64
        want = [f for f in ident.get("not_named", [])
                if f["state"] in (UNCOMMITTED, EDITED_AFTER_EXPORT) and f.get("blob")]
        if not want:
            return
        have = kept_blobs(self.sources_path)
        for f in want:
            if f["blob"] in have:
                continue
            try:
                with open(os.path.join(self.root, f["path"]), "rb") as fh:
                    data = fh.read()
            except OSError:
                continue
            if blob_id(data) != f["blob"]:
                continue        # moved since the identity was taken; the identity says so
            append_line(self.sources_path, json.dumps({
                "blob": f["blob"], "path": f["path"],
                "b64": base64.b64encode(data).decode("ascii")}, sort_keys=True))
            have.add(f["blob"])

    def claim(self, store_path: str, offset: int, line: bytes) -> None:
        from adaptive_apex.governance.locked_append import append_line
        st = self._ident()
        ident = st["ident"]
        rid = run_id_for(ident)
        key = _norm(self.runs_path)
        seen = st["written"].get(key)
        if seen is None:
            append_line(self.runs_path, json.dumps(
                dict(ident, kind_row="identity", run_id=rid), sort_keys=True))
            seen = st["written"][key] = set(st["rels"])
            try:
                self._keep_sources(ident)
            except Exception as exc:   # the identity still names every blob
                print(f"run identity: uncommitted sources not kept ({type(exc).__name__}: "
                      f"{exc}); the run stays verifiable, not reproducible", file=sys.stderr)
        now = set(loaded_sources(self.root))
        new = sorted(now - seen)
        if new:
            blobs = hash_files(self.root, new)
            append_line(self.runs_path, json.dumps({
                "kind_row": "identity_delta", "run_id": rid,
                "files": [{"path": r, "blob": blobs[r]} for r in new]}, sort_keys=True))
            seen.update(new)
        append_line(self.runs_path, json.dumps({
            "kind_row": "claim", "run_id": rid, "store": os.path.basename(store_path),
            "offset": int(offset), "sha256": hashlib.sha256(line).hexdigest()}, sort_keys=True))


def sources_path_for(runs_path: str) -> str:
    """`harness_runs.jsonl` -> `harness_runs_sources.jsonl`, beside it."""
    base, ext = os.path.splitext(runs_path)
    return base + "_sources" + (ext or ".jsonl")


def kept_blobs(sources_path: str) -> set:
    out = set()
    if not os.path.exists(sources_path):
        return out
    with open(sources_path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                out.add(json.loads(line)["blob"])
            except (ValueError, KeyError, TypeError):
                continue
    return out


def source_bytes(sources_path: str, blob: str) -> Optional[bytes]:
    """The kept bytes of `blob`, verified against the id, or None."""
    import base64
    if not os.path.exists(sources_path):
        return None
    with open(sources_path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                r = json.loads(line)
                if r["blob"] == blob:
                    data = base64.b64decode(r["b64"])
                    if blob_id(data) == blob:
                        return data
            except (ValueError, KeyError, TypeError):
                continue
    return None


def reset_process_cache() -> None:
    """For tests: forget this process's identity so the next claim recomputes."""
    with _LOCK:
        _PROCESS.clear()


# ------------------------------------------------------------------ readers
def read_runs(runs_path: str, *, store: Optional[str] = None
              ) -> Tuple[Dict[str, dict], Dict[int, List[Tuple[str, str]]]]:
    """(identities by run id with deltas folded in, claims by offset). A row
    that does not parse is skipped and counted under identities["_bad"]."""
    idents: Dict[str, dict] = {}
    claims: Dict[int, List[Tuple[str, str]]] = {}
    bad = 0
    if not os.path.exists(runs_path):
        return idents, claims
    with open(runs_path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
                k = r["kind_row"]
            except (ValueError, KeyError, TypeError):
                bad += 1
                continue
            if k == "identity":
                idents[r["run_id"]] = r
            elif k == "identity_delta":
                i = idents.get(r["run_id"])
                if i is not None:
                    i.setdefault("loaded_later", []).extend(r.get("files", []))
            elif k == "claim":
                if store is not None and r.get("store") != store:
                    continue
                claims.setdefault(int(r["offset"]), []).append((r["run_id"], r["sha256"]))
    if bad:
        idents["_bad"] = {"rows": bad}
    return idents, claims


def attribute(store_path: str, runs_path: str) -> dict:
    """Every row of `store_path` with its state and run, plus orphan claims.
    {"rows": [(offset, state, run_id)], "orphans": [offset], "idents": {...}}"""
    idents, claims = read_runs(runs_path, store=os.path.basename(store_path))
    rows: List[Tuple[int, str, Optional[str]]] = []
    starts = set()
    if os.path.exists(store_path):
        with open(store_path, "rb") as fh:
            off = 0
            for raw in fh:
                starts.add(off)
                if raw.strip():
                    cl = claims.get(off, [])
                    if not cl:
                        rows.append((off, UNATTRIBUTED, None))
                    elif len({c[0] for c in cl}) > 1:
                        rows.append((off, CONFLICT, None))
                    else:
                        sha = hashlib.sha256(raw).hexdigest()
                        ok = any(c[1] == sha for c in cl) and cl[0][0] in idents
                        rows.append((off, ATTRIBUTED if ok else MISMATCH, cl[0][0]))
                off += len(raw)
    orphans = sorted(o for o in claims if o not in starts)
    return {"rows": rows, "orphans": orphans, "idents": idents}
