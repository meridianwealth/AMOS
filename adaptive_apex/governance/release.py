"""A RELEASE: a frozen, non-git export of one tested commit, beside the repo,
sharing the live `data/` through a junction, carrying a version stamp.
CL-244's full fix (ledger addendum 717, rulings 1 and 2; addendum 783).

THE GAP, NAMED BEFORE THE BUILD (R3). The ten standing loops run from the
shared working tree where nine sessions commit. Since the deploy gate
(R-CL244-1) a running loop is replaced only onto committed code, so the loops
sit for hours on stale commits (2026-10-17: all ten behind HEAD, 107 deferrals
recorded in one day) while a save by any session is still one restart away
from live behaviour, and no record names the code that ran. ARCH-06 §39:
*"The active implementation must be reproducible from a clean release
manifest."* There is no release, no manifest, no stamp.

WHAT THIS DOES.
1. `export(live, commit, dest)` writes the commit's tracked files into `dest`
   with `git archive` — never a checkout, never through the junction (CL-167:
   458 tracked files under `data/` would be written INTO the live stores) —
   drops the excluded trees (`data/`, the dead `legend/`), makes the junctions
   (`data` and the artifacts caches the loops write), and proves the export IS
   the commit: every exported file's git blob id equals the commit's tree
   entry (`tree_check`). An export that disagrees with its commit is REFUSED
   and removed — a file copied from the working tree can never become a
   release (plant 1 of the gate).
2. The stamp `RELEASE.json`: release id, commit, tree, exported on, the live
   root, the junctions, the manifest digest, and the gate's readings. It is
   written LAST, so a folder without one is not a release.
3. `verify(root)` re-reads the folder against its stamp (tampering, a missing
   junction) and, when the live root's git is reachable, against the commit.
4. `adopt(live, release)` makes a release CURRENT in the live tree's release
   state and re-points the `releases/current` junction; `rollback(live)` swaps
   current and previous. Both are state changes only: the manager's next
   `ensure` restarts the loops onto whatever is current.

WHAT IT DOES NOT DO. It starts and stops nothing (`scripts/daemon_manager.py`
does, from inside the release). It runs no test (the gate in `tools/release.py`
does, and records the result on the stamp). It never touches the scheduled
task: the cutover is an operator act. Determinism: `on` is threaded in.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance import live_root as LR

#: Trees the export never carries. `data/` is the live stores and is reached
#: through the junction; `legend/` is archived and verified dead (CLAUDE.md).
EXCLUDE_TREES = ("data", "legend")
#: Folders of the live tree a release reaches through a junction: the live
#: stores, and `artifacts/` WHOLE. The 2026-10-15 amendment proposed only the
#: two caches the loops write (`artifacts/counterfactual`, the weekly
#: counterfactual's records; `artifacts/breadth_pit_cache`, the breadth PIT
#: cache). Widened to the whole folder, a priori, for two reasons stated in
#: the research note §3: (1) `artifacts/` is append-only by standing rule, so a
#: committed record read live is the same bytes the commit holds, and a record
#: written there by a release loop or by a gate run inside the release lands in
#: the ONE record rather than in a frozen copy the next release discards;
#: (2) every `scripts/mc_*.py` gate writes its record under `artifacts/`, and a
#: gate run inside a frozen export would otherwise change the export's own
#: manifest and fail `verify`. PROVISIONAL (R-CL244-2) until Hussain's word.
JUNCTIONS = ("data", "artifacts")
STAMP = LR.STAMP
MANIFEST = "RELEASE.manifest.json"


class ReleaseRefused(RuntimeError):
    """The folder is not, or is no longer, the commit it claims."""


def _git(repo, *args: str, binary: bool = False):
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                         timeout=600, text=not binary)
    if out.returncode != 0:
        err = out.stderr if isinstance(out.stderr, str) else out.stderr.decode(errors="replace")
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {err[:300]}")
    return out.stdout


def release_id_for(commit: str, on: _dt.date) -> str:
    """`r<yyyymmdd>-<sha7>` — chosen a priori: the date a reader sorts by,
    the commit a reader verifies by; neither alone is unique."""
    return f"r{on.strftime('%Y%m%d')}-{commit[:7]}"


def blob_id(data: bytes) -> str:
    """git's blob object id for `data` (sha1 over the header and bytes)."""
    h = hashlib.sha1()
    h.update(f"blob {len(data)}\0".encode())
    h.update(data)
    return h.hexdigest()


def _is_junction(p: Path) -> bool:
    try:
        return p.is_junction() or p.is_symlink()
    except AttributeError:                              # pragma: no cover
        return p.is_symlink()


def make_junction(link: Path, target: Path) -> None:
    """A directory junction on Windows (no privilege needed, unlike a
    symlink), a symlink elsewhere. The target must exist."""
    if not target.is_dir():
        raise ReleaseRefused(f"junction target is not a directory: {target}")
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        out = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                             capture_output=True, text=True)
        if out.returncode != 0:
            raise ReleaseRefused(f"mklink /J failed: {out.stderr.strip() or out.stdout.strip()}")
    else:                                               # pragma: no cover - POSIX
        os.symlink(target, link, target_is_directory=True)


def remove_junction(link: Path) -> None:
    """Remove the LINK only — never the target's contents."""
    if not _is_junction(link):
        raise ReleaseRefused(f"{link} is not a junction; refusing to remove a real folder")
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, text=True, check=True)
    else:                                               # pragma: no cover
        os.unlink(link)


def _walk_files(root: Path, skip: Iterable[Path]) -> List[Path]:
    """Every regular file under `root`, never descending into a junction and
    never into `skip`."""
    skip = {os.path.normcase(str(s)) for s in skip}
    out: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        keep = []
        for name in dirnames:
            sub = d / name
            # `__pycache__` is the interpreter's, not the commit's: the manager
            # launches release loops with PYTHONDONTWRITEBYTECODE=1, and a
            # cache a hand-run leaves behind must not change the identity
            if name == "__pycache__" or os.path.normcase(str(sub)) in skip or _is_junction(sub):
                continue
            keep.append(name)
        dirnames[:] = keep
        for name in filenames:
            out.append(d / name)
    return sorted(out)


def manifest_of(root: Path) -> Dict[str, str]:
    """{posix relpath: git blob id} over the release's own files (the stamp
    and the manifest themselves excluded; junctions never entered)."""
    root = Path(root)
    man: Dict[str, str] = {}
    for f in _walk_files(root, skip=()):
        rel = f.relative_to(root).as_posix()
        if rel in (STAMP, MANIFEST):
            continue
        with open(f, "rb") as fh:
            man[rel] = blob_id(fh.read())
    return man


def manifest_digest(man: Dict[str, str]) -> str:
    h = hashlib.sha256()
    for k in sorted(man):
        h.update(f"{k}\0{man[k]}\n".encode())
    return h.hexdigest()


def commit_tree(live, commit: str, *, exclude: Sequence[str] = EXCLUDE_TREES,
                junctions: Sequence[str] = JUNCTIONS) -> Dict[str, str]:
    """{posix path: blob id} of the commit's tracked files the export should
    carry (excluded trees and junctioned folders removed)."""
    raw = _git(live, "ls-tree", "-r", "-z", commit)
    drop = tuple(e.rstrip("/") + "/" for e in tuple(exclude) + tuple(junctions))
    out: Dict[str, str] = {}
    for entry in raw.split("\0"):
        if not entry:
            continue
        meta, _, path = entry.partition("\t")
        mode, kind, sha = meta.split()
        if kind != "blob" or path.startswith(drop):
            continue
        out[path] = sha
    return out


@dataclass
class TreeCheck:
    ok: bool
    missing: List[str] = field(default_factory=list)     # in the commit, not in the folder
    extra: List[str] = field(default_factory=list)       # in the folder, not in the commit
    differing: List[str] = field(default_factory=list)   # both, different bytes

    def summary(self) -> str:
        if self.ok:
            return "the folder is the commit"
        return (f"{len(self.differing)} differing, {len(self.extra)} extra, "
                f"{len(self.missing)} missing — e.g. "
                f"{(self.differing or self.extra or self.missing)[:3]}")


def tree_check(folder_manifest: Dict[str, str], commit_manifest: Dict[str, str]) -> TreeCheck:
    f, c = folder_manifest, commit_manifest
    return TreeCheck(
        ok=(f == c),
        missing=sorted(set(c) - set(f)),
        extra=sorted(set(f) - set(c)),
        differing=sorted(k for k in set(f) & set(c) if f[k] != c[k]))


def export(live, commit: str, dest, *, on: _dt.date,
           junctions: Sequence[str] = JUNCTIONS,
           exclude: Sequence[str] = EXCLUDE_TREES,
           extra_stamp: Optional[dict] = None,
           link_to=None) -> dict:
    """Write `commit` as a release at `dest`. Returns the stamp. Refuses, and
    removes `dest`, when the folder does not reproduce the commit.

    `link_to` (default `live`): the tree whose `data/` and `artifacts/` the
    junctions reach and which the stamp names as the live root. It differs
    from `live` only for a HERMETIC run — the path inventory exports the real
    commit from the real repository but links it to an estate COPY, so ten
    real loops can run one pass without a second writer on the live stores
    (the shadow-copy hazard addendum 717 names)."""
    live = Path(os.path.abspath(str(live)))
    link_to = Path(os.path.abspath(str(link_to))) if link_to is not None else live
    dest = Path(os.path.abspath(str(dest)))
    if dest.exists():
        raise ReleaseRefused(f"{dest} exists; a release is written once")
    if os.path.commonpath([str(live), str(dest)]) == str(live):
        raise ReleaseRefused("a release must sit outside the live tree")
    full = _git(live, "rev-parse", "--verify", f"{commit}^{{commit}}").strip()
    tree = _git(live, "rev-parse", f"{full}^{{tree}}").strip()
    rid = release_id_for(full, on)
    dest.mkdir(parents=True)
    try:
        # streamed: the archive of this tree is ~770 MB and is never held whole
        drop = tuple(e.rstrip("/") + "/" for e in exclude)
        # `-c core.autocrlf=false`: this tree checks out with autocrlf=true, and
        # `git archive` applies the same conversion, so a plain archive wrote
        # CRLF where the blob holds LF and the tree check refused every text
        # file (found by running the first export, 2026-10-17). The release
        # carries the commit's BYTES, which is the only thing a blob id proves.
        proc = subprocess.Popen(["git", "-C", str(live), "-c", "core.autocrlf=false",
                                 "-c", "core.eol=lf", "archive", "--format=tar", full],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as tf:
                for m in tf:
                    if m.name.startswith(drop) or m.name.rstrip("/") in exclude:
                        continue
                    tf.extract(m, dest, filter="data")
            # tarfile stops at the end-of-archive block; git still writes the
            # tar's zero padding after it. Unread, that padding fills the pipe
            # and `wait()` never returns (found by running the gate: one seed
            # hung for 30 minutes, another read a broken pipe). Drain it.
            if proc.stdout:
                proc.stdout.read()
        finally:
            err = proc.stderr.read() if proc.stderr else b""
            proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"git archive failed: {err.decode(errors='replace')[:300]}")
        # the junctioned folders: drop the commit's copy, link the live one
        for rel in junctions:
            link = dest / Path(rel)
            if link.exists() or _is_junction(link):
                shutil.rmtree(link)
            make_junction(link, link_to / Path(rel))
        man = manifest_of(dest)
        tc = tree_check(man, commit_tree(live, full, exclude=exclude, junctions=junctions))
        if not tc.ok:
            raise ReleaseRefused(f"export of {full[:7]} does not reproduce the commit: {tc.summary()}")
        st = {
            "release_id": rid, "commit": full, "tree": tree,
            "exported_on": on.isoformat(),
            "live_root": str(link_to),
            "git_root": str(live),
            "junctions": {rel: str(link_to / Path(rel)) for rel in junctions},
            "excluded": list(exclude),
            "files": len(man), "manifest_digest": manifest_digest(man),
            "tree_check": "the folder is the commit",
            "gate": {"status": "UNRUN"},
        }
        if extra_stamp:
            st.update(extra_stamp)
        # F98 / CL-1486: each whole or not at all. A kill is not an exception, so
        # the cleanup below never runs on one; a torn stamp must never be read.
        from adaptive_apex.runtime import durable_replace as _dr
        _dr.write_text(dest / MANIFEST, json.dumps(man, sort_keys=True), encoding="utf-8")
        _dr.write_text(dest / STAMP, json.dumps(st, indent=1, sort_keys=True), encoding="utf-8")
        return st
    except BaseException:
        # a half-written folder is not a release: remove it, links first so
        # nothing under the live tree is ever walked by rmtree
        for rel in junctions:
            link = dest / Path(rel)
            if _is_junction(link):
                try:
                    remove_junction(link)
                except Exception:
                    pass
        shutil.rmtree(dest, ignore_errors=True)
        raise


@dataclass
class Verdict:
    ok: bool
    reasons: List[str] = field(default_factory=list)
    stamp: Optional[dict] = None
    #: F108 / CL-1355: `bytecode_reading` of the folder
    bytecode: Optional[dict] = None


def verify(root, *, against_commit: bool = True) -> Verdict:
    """Is `root` still the release its stamp describes? Checks the stamp, the
    manifest digest (every file re-hashed), every junction (present, a
    junction, pointing where the stamp says) and, when the live root's git
    can answer, the commit's tree."""
    root = Path(os.path.abspath(str(root)))
    st = LR.stamp(root)
    if st is None:
        return Verdict(False, [f"{root}: no {STAMP}"])
    reasons: List[str] = []
    man = manifest_of(root)
    if manifest_digest(man) != st.get("manifest_digest"):
        reasons.append("manifest digest differs: a file was added, removed or edited after export")
    for rel, target in (st.get("junctions") or {}).items():
        link = root / Path(rel)
        if not _is_junction(link):
            reasons.append(f"{rel}: not a junction")
            continue
        try:
            same = os.path.samefile(str(link), target)
        except OSError:
            same = False
        if not same:
            reasons.append(f"{rel}: junction does not reach {target}")
    if against_commit:
        live = Path(st.get("git_root") or st["live_root"])
        try:
            tc = tree_check(man, commit_tree(live, st["commit"],
                                             exclude=st.get("excluded", EXCLUDE_TREES),
                                             junctions=list((st.get("junctions") or {}).keys())))
            if not tc.ok:
                reasons.append(f"against commit {st['commit'][:7]}: {tc.summary()}")
        except Exception as exc:
            reasons.append(f"commit check NOT RUN: {type(exc).__name__}: {str(exc)[:120]}")
    # F108 / CL-1355: the manifest skips `__pycache__`; the interpreter does
    # not. A pyc it would run instead of its source must BE that source.
    bc = bytecode_reading(root)
    for rel, why in bc["differs"]:
        reasons.append(f"bytecode {rel}: {why}")
    return Verdict(not reasons, reasons, st, bc)


def update_stamp(root, **fields) -> dict:
    """Add gate readings to the stamp. The stamp is outside the manifest, so
    this never changes the release's identity."""
    root = Path(root)
    st = LR.stamp(root)
    if st is None:
        raise ReleaseRefused(f"{root}: no {STAMP}")
    st.update(fields)
    tmp = root / (STAMP + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=1, sort_keys=True)
    os.replace(tmp, root / STAMP)
    return st


# ------------------------------------------------------------ adoption
def adopt(live, release_root, *, on: _dt.date, by: str, why: str = "",
          authority: Optional[dict] = None, session: Optional[str] = None) -> dict:
    """Make `release_root` the CURRENT release of `live`: the act on the
    release-acts chain first, then the state, then the `current` junction. The
    manager's next `ensure` does the rest.

    F109 (CL-367): this is the STATE CHANGE, and it decides nothing about
    authority — `tools/release.py adopt` refuses before it is called
    (`adopt_authority.check_adopt`). What it adds is the RECORD: every adopt,
    through the tool or not, is a chain row carrying the authority it was
    given (None reads ABSENT at night) and the stamp's digest, so a library
    call that skips the tool is named by `HC.release.authority`, never
    invisible. A chain that does not verify refuses the adopt: the live code
    does not change on top of a broken record."""
    live = Path(os.path.abspath(str(live)))
    rel = Path(os.path.abspath(str(release_root)))
    v = verify(rel)
    if not v.ok:
        raise ReleaseRefused(f"{rel}: not adopted — " + "; ".join(v.reasons))
    st = v.stamp or {}
    if Path(st.get("live_root", "")).resolve() != live.resolve():
        raise ReleaseRefused(f"{rel}: its stamp names live root {st.get('live_root')}, not {live}")
    if rel.name != st.get("release_id"):
        # the state names releases by id and finds them as <releases>/<id>:
        # a folder under another name would be adopted and never found again
        raise ReleaseRefused(f"{rel}: folder name {rel.name!r} is not its release id {st.get('release_id')!r}")
    from adaptive_apex.governance import adopt_authority as AA
    state = LR.release_state(live)
    state.setdefault("history", [])
    digest = AA.stamp_digest(st)
    try:
        row = AA.append_act(live, kind=AA.ADOPT, on=on.isoformat(), event={
            "release_id": st["release_id"], "commit": st["commit"], "previous": state.get("current"),
            "by": by, "session": session, "why": why, "authority": authority, "stamp_digest": digest})
    except ValueError as exc:
        raise ReleaseRefused(f"{rel}: not adopted — {exc}") from exc
    state["releases_dir"] = str(rel.parent)
    state["previous"] = state.get("current")
    state["current"] = st["release_id"]
    state["history"].append({"on": on.isoformat(), "act": "adopt", "release_id": st["release_id"],
                             "commit": st["commit"], "by": by, "why": why,
                             "previous": state["previous"], "session": session,
                             "authority": authority, "stamp_digest": digest,
                             "act_receipt": row["hash"]})
    LR.write_release_state(live, state)
    _point_current(rel.parent, rel)
    return state


def rollback(live, *, on: _dt.date, by: str, why: str,
             authority: Optional[dict] = None, session: Optional[str] = None,
             point=None, verify=None) -> dict:
    """Swap current and previous. A rollback with no previous is refused.

    F109 (CL-367): BREAK-GLASS. A rollback restores a release that was
    already adopted, usually because the new one is hurting the live estate,
    so it is never refused on authority or on the record (R-F109-1,
    provisional): it is recorded on the release-acts chain with whatever
    authority it carried, and `HC.release.authority` names one that had none.
    A chain that does not verify does not stop it either — the history row
    then says so, and the nightly names it.

    F119 / CL-1303: `point` replaces the junction step and `verify` the folder check, for the rollback DRILL's
    rehearsal on a copy of the state and chain (`rollback_drill.rehearse_swap`), which must never make a
    junction. Both default to the live behaviour."""
    live = Path(os.path.abspath(str(live)))
    state = LR.release_state(live)
    prev = state.get("previous")
    if not prev:
        raise ReleaseRefused("no previous release to roll back to")
    rd = LR.releases_dir(live)
    v = (verify or globals()["verify"])(rd / prev)
    if not v.ok:
        raise ReleaseRefused(f"previous release {prev} fails verification: " + "; ".join(v.reasons))
    from adaptive_apex.governance import adopt_authority as AA
    digest = AA.stamp_digest(v.stamp)
    act = {"on": on.isoformat(), "act": "rollback", "release_id": prev,
           "from": state.get("current"), "by": by, "why": why, "session": session,
           "authority": authority, "stamp_digest": digest}
    try:
        row = AA.append_act(live, kind=AA.ROLLBACK, on=on.isoformat(), event={
            "release_id": prev, "from": state.get("current"), "by": by, "session": session, "why": why,
            "authority": authority, "stamp_digest": digest})
        act["act_receipt"] = row["hash"]
    except Exception as exc:                       # break-glass: record the failure, never stop
        act["act_receipt"] = None
        act["chain_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    state["history"].append(act)
    state["current"], state["previous"] = prev, state.get("current")
    LR.write_release_state(live, state)
    (point or _point_current)(rd, rd / prev)
    return state


def _point_current(releases_dir: Path, target: Path) -> None:
    link = releases_dir / LR.CURRENT_LINK
    if _is_junction(link):
        remove_junction(link)
    elif link.exists():
        raise ReleaseRefused(f"{link} exists and is not a junction")
    make_junction(link, target)


# ------------------------------------------------------------ environment
# F108 (CL-379): the stamp names the commit; from this fold it also names the
# interpreter and every installed distribution the release was BUILT and GATED
# on (`environment.py`). Kept on the stamp, outside the manifest, so it never
# changes the release's identity: the same commit on a moved environment is
# the same release on a different environment, and the reading says which.
ENVIRONMENT_KEY = "environment"


def record_environment(root, python: Optional[str] = None) -> Optional[dict]:
    """Snapshot `python` (default this interpreter) and write it on the stamp.
    An interpreter that cannot be asked records None with the reason — the
    reading then says UNRECORDED, never SAME."""
    from adaptive_apex.governance import environment as E
    try:
        rec = E.stamp_record(E.snapshot(python))
        update_stamp(root, **{ENVIRONMENT_KEY: rec})
        return rec
    except E.EnvironmentUnreadable as exc:
        update_stamp(root, **{ENVIRONMENT_KEY: None, "environment_error": str(exc)[:300]})
        return None


def environment_reading(root, python: Optional[str] = None, *, now: Optional[dict] = None):
    """The environment the release recorded against the one its interpreter
    has NOW. By default the RECORDED executable is asked, so the reading
    compares an interpreter with itself; `python` names another, and a
    different executable is itself part of the reading. `now` is injectable
    (a stamp record or a snapshot) for tests."""
    from adaptive_apex.governance import environment as E
    st = LR.stamp(Path(root)) or {}
    rec = st.get(ENVIRONMENT_KEY)
    lock = E.read_lock(Path(root) / E.LOCK_NAME)
    if now is None:
        if not rec:
            return E.compare(None, None, lock=lock)
        exe = python or ((rec.get("interpreter") or {}).get("executable"))
        try:
            now = E.snapshot(exe)          # whole: the requirements find a name an upgrade pulled in
        except E.EnvironmentUnreadable as exc:
            r = E.compare(rec, None, lock=lock)
            r.reason = f"the running environment could not be read: {str(exc)[:200]}"
            return r
    return E.compare(rec, now, lock=lock)


# ------------------------------------------------------------ bytecode
# F108 / CL-1355 (session A9, 2026-12-24). THE GAP, NAMED BEFORE THE BUILD
# (R3): the manifest skips every `__pycache__` (`_walk_files`, so a cache a
# hand run leaves does not change the identity), and CPython runs a cached
# .pyc INSTEAD of compiling its source whenever the pyc's header says it is
# current (`importlib._bootstrap_external.SourceLoader.get_code`, read
# 2026-12-24 on 3.14). So `verify` read OK over a planted pyc beside an
# untouched source (the audit's plant, W11.02). The identity still excludes
# the cache; what is new is that every pyc the interpreter WOULD load is
# decoded and compared with a fresh compile of the source beside it, and one
# that is not that compile fails `verify`. A pyc the loader would reject
# (stale header, another interpreter's tag or magic, no source) runs nowhere
# and is counted, not refused: a cache is allowed to exist, not to lie.
#: what each class means; only DIFFERS refuses
BYTECODE_CLASSES = {
    "HONEST": "loaded in place of its source, and equal to a fresh compile of it",
    "DIFFERS": "loaded in place of its source, and NOT what the source compiles to",
    "STALE": "its header does not match its source, so the loader recompiles the source",
    "FOREIGN": "another interpreter's cache tag: this interpreter never reads it",
    "REJECTED": "the wrong magic or flags: the loader discards it and compiles the source",
    "ORPHAN": "no source beside its __pycache__: a cached file is never imported sourceless",
}


def _pyc_parts(name: str) -> Optional[Tuple[str, str, int]]:
    """`stem.tag[.opt-N].pyc` -> (stem, tag, N); None for any other name."""
    if not name.endswith(".pyc"):
        return None
    bits = name[:-4].split(".")
    opt = 0
    if len(bits) >= 3 and bits[-1].startswith("opt-") and bits[-1][4:].isdigit():
        opt = int(bits[-1][4:])
        bits = bits[:-1]
    if len(bits) < 2:
        return None
    return ".".join(bits[:-1]), bits[-1], opt


def classify_pyc(pyc: Path, *, tag: Optional[str] = None, magic: Optional[bytes] = None,
                 check_hash_based: Optional[str] = None) -> Tuple[str, str]:
    """(class, why) for one file under a `__pycache__`, read the way this
    interpreter's SourceLoader reads it. `tag`, `magic` and the
    `--check-hash-based-pycs` mode are injectable; they default to this
    interpreter's own."""
    import importlib.util
    import marshal
    import sys
    tag = tag or sys.implementation.cache_tag
    magic = magic or importlib.util.MAGIC_NUMBER
    if check_hash_based is None:
        import _imp
        check_hash_based = getattr(_imp, "check_hash_based_pycs", "default")
    parts = _pyc_parts(pyc.name)
    if parts is None:
        return "ORPHAN", "not a cache file name"
    stem, ptag, opt = parts
    if ptag != tag:
        return "FOREIGN", f"tag {ptag}"
    src = pyc.parent.parent / (stem + ".py")
    if not src.is_file():
        return "ORPHAN", f"no {src.name}"
    data = pyc.read_bytes()
    if len(data) < 16 or data[:4] != magic:
        return "REJECTED", "magic"
    flags = int.from_bytes(data[4:8], "little")
    if flags & ~0b11:
        return "REJECTED", f"flags {flags}"
    source = src.read_bytes()
    if flags & 0b1:                                     # PEP 552 hash-based
        checked = bool(flags & 0b10)
        if check_hash_based != "never" and (checked or check_hash_based == "always"):
            if data[8:16] != importlib.util.source_hash(source):
                return "STALE", "source hash differs"
        how = "checked hash" if checked else "UNCHECKED hash (loaded whatever the source says)"
    else:
        st = src.stat()
        if (int.from_bytes(data[8:12], "little") != (int(st.st_mtime) & 0xFFFFFFFF)
                or int.from_bytes(data[12:16], "little") != (st.st_size & 0xFFFFFFFF)):
            return "STALE", "timestamp header differs from the source's mtime and size"
        how = "timestamp header matches"
    try:
        cached = marshal.loads(data[16:])
    except Exception as exc:                            # noqa: BLE001 - it is the finding
        return "DIFFERS", f"{how}; does not unmarshal: {type(exc).__name__}"
    try:
        fresh = compile(source, str(src), "exec", dont_inherit=True, optimize=opt)
    except SyntaxError as exc:
        return "DIFFERS", f"{how}; the source does not compile ({exc.msg}) yet a pyc would run"
    if cached != fresh:
        return "DIFFERS", f"{how}; code differs from a fresh compile of {src.name} (opt {opt})"
    return "HONEST", how


def bytecode_reading(root, *, tag: Optional[str] = None, magic: Optional[bytes] = None) -> dict:
    """Every file under every `__pycache__` of `root`, never through a
    junction, classed by `classify_pyc`. {"counts": {class: n}, "differs":
    [(relpath, why)], "files": n}."""
    root = Path(os.path.abspath(str(root)))
    counts = {k: 0 for k in BYTECODE_CLASSES}
    differs: List[Tuple[str, str]] = []
    n = 0
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        dirnames[:] = [x for x in dirnames if not _is_junction(d / x)]
        if d.name != "__pycache__":
            continue
        for name in sorted(filenames):
            p = d / name
            n += 1
            try:
                cls, why = classify_pyc(p, tag=tag, magic=magic)
            except OSError as exc:
                cls, why = "DIFFERS", f"unreadable: {exc}"
            counts[cls] += 1
            if cls == "DIFFERS":
                differs.append((p.relative_to(root).as_posix(), why))
    return {"files": n, "counts": counts, "differs": differs}


# ------------------------------------------------------------ charter pin
# F108 / CL-1243 (session A9, 2026-12-24). THE GAP (R3): the loops'
# `l_emitter._identity_gate` loads and runs the charter's
# `scripts/check_invariants.py` from the sibling charter working tree on every
# emit; no release recorded which checker that was, and an absent one turned
# the gate off without a word. The stamp now carries the checker the build
# saw (its git blob id, the charter's commit, whether the file differs from
# that commit) and the bridge interface files' blob ids; the emitter runs the
# checker only when its bytes are the pinned ones. Kept on the stamp,
# outside the manifest, like the environment: the charter is not this
# repository's commit.
CHARTER_KEY = "charter"
CHARTER_CHECKER = "scripts/check_invariants.py"
#: the files the repo-to-charter interface runs: the gate, the bridge that
#: serves the page and takes inputs, the validator it imports, the schema
CHARTER_INTERFACE = (CHARTER_CHECKER, "bridge/serve.py", "scripts/check_contract.py",
                     "contract/inputs.schema.json")


def charter_pin(charter_root) -> dict:
    """What the charter at `charter_root` is now: its commit (or None where
    git cannot answer), and each interface file's git blob id or None when
    absent, and which of them differ from that commit."""
    charter_root = Path(os.path.abspath(str(charter_root)))
    files: Dict[str, Optional[str]] = {}
    for rel in CHARTER_INTERFACE:
        p = charter_root / rel
        files[rel] = blob_id(p.read_bytes()) if p.is_file() else None
    commit, dirty, err = None, [], None
    try:
        commit = _git(charter_root, "rev-parse", "HEAD").strip()
        # git's own reading (its eol filters applied): a raw blob of a CRLF
        # checkout never equals the LF blob the commit holds; no index refresh
        # is written into the charter's .git (`--no-optional-locks`)
        out = _git(charter_root, "--no-optional-locks", "status", "--porcelain", "--", *CHARTER_INTERFACE)
        dirty = sorted({ln[3:].strip().strip('"') for ln in out.splitlines() if ln.strip()})
    except Exception as exc:                            # noqa: BLE001 - recorded
        err = f"{type(exc).__name__}: {str(exc)[:160]}"
    return {"root": str(charter_root), "commit": commit, "files": files,
            "checker": files[CHARTER_CHECKER], "differs_from_commit": dirty,
            "git_error": err}


#: what a gate's copy of the charter carries: the interface's folders, never
#: `state/` (the live page and its ledgers) and never a `__pycache__`
CHARTER_COPY_DIRS = ("bridge", "scripts", "contract")


def default_charter_root(live) -> Path:
    """Where the loops look for the charter: `APEX_CHARTER_ROOT`, else the
    sibling of the live tree (`l_emitter._charter_root_default`'s rule)."""
    env = os.environ.get("APEX_CHARTER_ROOT")
    if env:
        return Path(env)
    return Path(os.path.abspath(str(live))).parent / "apex_wiring_charter_v41" / "charter"


def charter_copy(charter_root, dest) -> dict:
    """Copy the charter's interface folders into `dest` (which must not
    exist) with an empty `state/`, so a gate's suite exercises the bridge and
    the checker without a writer on the live page. Returns the copy's pin."""
    charter_root = Path(os.path.abspath(str(charter_root)))
    dest = Path(os.path.abspath(str(dest)))
    dest.mkdir(parents=True)
    for rel in CHARTER_COPY_DIRS:
        src = charter_root / rel
        if src.is_dir():
            shutil.copytree(src, dest / rel, ignore=shutil.ignore_patterns("__pycache__"))
    (dest / "state").mkdir()
    files = {}
    for rel in CHARTER_INTERFACE:
        p = dest / rel
        files[rel] = blob_id(p.read_bytes()) if p.is_file() else None
    return {"root": str(dest), "from": str(charter_root), "files": files,
            "checker": files[CHARTER_CHECKER]}


def record_charter(root, charter_root) -> dict:
    pin = charter_pin(charter_root)
    update_stamp(root, **{CHARTER_KEY: pin})
    return pin


def charter_reading(root, charter_root=None) -> Tuple[str, str]:
    """(status, summary): the pin on the stamp against the charter now.
    UNPINNED (no pin: a release built before CL-1243), SAME, MOVED (an
    interface file's bytes changed; the emitter's gate blocks when it is the
    checker), ABSENT (the pinned checker is gone)."""
    st = LR.stamp(Path(root)) or {}
    pin = st.get(CHARTER_KEY)
    if not pin:
        return "UNPINNED", "the stamp pins no charter (built before CL-1243)"
    now = charter_pin(charter_root or pin.get("root"))
    if pin.get("checker") and now["checker"] is None:
        return "ABSENT", f"{CHARTER_CHECKER} is gone from {now['root']}: every emit is blocked"
    moved = [rel for rel in CHARTER_INTERFACE if (pin.get("files") or {}).get(rel) != now["files"][rel]]
    if moved:
        gate = " (the checker: every emit is blocked)" if CHARTER_CHECKER in moved else ""
        return "MOVED", f"changed since the build: {', '.join(moved)}{gate}"
    return "SAME", f"charter {str(pin.get('commit'))[:7]}: {len(CHARTER_INTERFACE)} interface files as pinned"


def list_releases(live) -> List[Tuple[str, dict]]:
    rd = LR.releases_dir(live)
    if not rd.is_dir():
        return []
    out = []
    for d in sorted(rd.iterdir()):
        if d.name == LR.CURRENT_LINK or not d.is_dir():
            continue
        s = LR.stamp(d)
        if s:
            out.append((d.name, s))
    return out
