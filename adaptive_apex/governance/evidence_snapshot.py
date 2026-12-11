"""The evidence record of a live store once it has left git — CL-167's
snapshot route (F58; ruled 2026-10-12 under ledger addendum 665: *"their
history is kept as dated, hashed snapshots on a separate evidence branch,
weekly and at each addendum, and ledger citations point at the snapshot"*).

WHAT A SNAPSHOT IS. One commit on the branch `evidence/live-stores`, an
orphan history of its own, whose tree holds each snapshotted store at
`live-stores/<its data/ path>` beside a `MANIFEST.json` naming, per store,
its class, the date it was captured, its byte length, its complete-row count
and its sha256. A store not captured this time is CARRIED from the parent
snapshot with its own capture date, so every snapshot is a whole picture and
a reader never walks history to find a store.

WHY THE PREFIX, MEASURED (F58 break test, throwaway repos): with the stores
at their own `data/` paths, `git switch evidence/live-stores` overwrote a
30-row live store with the 1-row snapshot and switching back DELETED it —
git *"Silently overwrite[s] ignored files when switching branches. This is
the default behavior"* (git-checkout documentation, A). Under the
`live-stores/` prefix the same switch left the live store at 30 rows both
ways. No path in this tree can ever coincide with a live path.

HOW IT IS WRITTEN. Git plumbing only — `hash-object -w`, a PRIVATE index
(`GIT_INDEX_FILE` in a temp directory, seeded with `read-tree` of the
parent, never the shared index), `write-tree`, `commit-tree`, and
`update-ref <ref> <new> <old>`, which updates *"only if its current value is
<old-oid>"* (git-update-ref documentation, A). The working tree, the shared
index and HEAD are never touched, so it cannot collide with a concurrent
session (the CL-103 and safe_commit lessons). Measured: eight racers from one
old value, one landed, seven refused; a refused writer rebuilds on the new
parent once and otherwise says so.

A CONSISTENT CUT, NOT A TORN ONE. A `.jsonl` store is captured up to its
LAST complete line, so a row being appended at the instant of reading is
left for the next snapshot rather than recorded half-written; a whole-file
`.json` must parse or it is retried, then named as not captured. Reads go
through `durable_replace.open_shared`, so a writer's rename is never refused
because a snapshot was reading (F52's measured failure).

WHAT IT DOES THAT THE RULING'S WORDS DO NOT REQUIRE. (1) Every store's
capture date travels with it, so a citation can say exactly how old the
evidence it points at is. (2) `holds` verifies a cited snapshot is
REACHABLE from the evidence branch, so a dangling or foreign commit cannot
pass as evidence. (3) The manifest's row counts are the floor the restart
guard (`store_floor`) and the append-only monitor read, so the record that
preserves evidence is also the record that detects its loss.

AN ABSENCE IS EVIDENCE TOO (F58 / CL-1071, 2026-12-04). A store that does not
exist cannot be held. Before this, an addendum whose evidence WAS the absence
("no live order has ever been sent: the store does not exist") was refused
whatever token it carried, and two addenda (744 and 1622) landed only by
rewording the path out of the line. Now, when a `take` names a path and finds
it absent, it RECORDS that under the manifest's `absent` key (path ->
first_checked_on, checked_on, class). The record is carried from snapshot to
snapshot like a store and dropped the moment the store is captured. `absence`
reads it. A citation of a snapshot that records the path absent is ABSENT,
which the stager admits. The record is kept apart from `stores` on purpose:
`manifest()` feeds the restart floor and the drift receipt, and an absent path
has no rows to floor. Only a path that was LOOKED FOR is recorded; the nightly
walks what is on disk, so an absence enters only when someone names the path.
A store the branch already held that has vanished is recorded absent AND still
named `not_captured`, so the nightly's AMBER on a lost store does not go quiet.

WHAT IT DOES NOT DO. Push. The branch lives in this clone until a person
pushes it; publishing is an outward act and not this module's. Prune: a
snapshot is never rewritten or dropped, by the same append-only rule as the
ledger.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple

from adaptive_apex.governance import live_stores as LS

# CL-404 (2026-10-27): owned by `live_tree`, which names no store, so the
# receipt chain's anchor can read the branch without importing the store table.
from adaptive_apex.governance.live_tree import BRANCH, REF  # noqa: E402,F401
PREFIX = "live-stores/"

#: F58 / CL-1074: Windows device names. Git for Windows (core.protectNTFS, on
#: by default) prints "Ignoring path" and EXITS 0 for any path with such a
#: component, so `data/aux/...` never reached a snapshot tree while the
#: manifest listed it (measured 2026-12-04, git 2.53.0.windows.1). A Windows
#: unzip cannot make such a folder either. Such a component is stored under
#: RESERVED_MARK + its name, and the manifest entry records the tree path.
#: The list is Microsoft's own ("Naming Files, Paths, and Namespaces": CON,
#: PRN, AUX, NUL, COM0-COM9, LPT0-LPT9 and the superscript-digit forms), a
#: superset of the names git refuses, so a name git admits today and Windows
#: forbids is still marked.
RESERVED_NAMES = frozenset({"con", "prn", "aux", "nul",
                            *(f"{d}{i}" for d in ("com", "lpt")
                              for i in (*"0123456789", "¹", "²", "³"))})
RESERVED_MARK = "_rn_"


def tree_path(rel: str) -> str:
    """Where store `rel` sits in a snapshot tree: PREFIX + its path, with a
    Windows-reserved component (its name before the first dot) marked."""
    parts = [RESERVED_MARK + c if c.split(".")[0].lower() in RESERVED_NAMES else c
             for c in rel.split("/")]
    return PREFIX + "/".join(parts)
from adaptive_apex.governance.live_tree import MANIFEST  # noqa: E402,F401
#: ruled cadence: "weekly and at each addendum"
WEEKLY_DAYS = 7
JSON_READ_ATTEMPTS = 3

#: How a ledger cites a snapshot: `evidence@<commit>` (the whole picture) or
#: `evidence@<commit>:data/<path>` (one store in it). Neither spelling can be
#: read as a working-tree path by `ledger_stage.CITED_PATH`, which admits no
#: `@`; `tests/test_f58_live_stores.py` holds that.
TOKEN = re.compile(r"evidence@([0-9a-f]{7,40})(?::(data/[A-Za-z0-9_./-]+))?")


class SnapshotError(RuntimeError):
    pass


#: F58 / CL-1428: the git calls that only ADD content-addressed objects (or
#: write this snapshot's PRIVATE index). Writing the same bytes again yields
#: the same object name, so retrying one after a transient refusal cannot
#: record anything the first attempt would not have. `update-ref` is NOT here:
#: its refusal is the compare-and-swap that tells two writers apart (`_Moved`).
OBJECT_WRITES = frozenset({"hash-object", "update-index", "write-tree", "commit-tree", "read-tree"})
#: The waits before each retry: git_env's CL-550 series, reused, so no new
#: number (0.5, 1, 2, 4 s; 7.5 s at most per call).
from adaptive_apex.governance.git_env import SCRATCH_RETRY_DELAYS_S as WRITE_RETRY_DELAYS_S  # noqa: E402


def _git(repo: str, *args: str, env: Optional[dict] = None, inp: Optional[bytes] = None,
         check: bool = True) -> subprocess.CompletedProcess:
    """One git call in `repo`. CL-1428: an OBJECT_WRITES call refused with a
    held-file text (`git_env.TRANSIENT_MARKS`, e.g. "unable to write file
    .git/objects/..: Permission denied", measured on the live tree on
    2026-12-11) is retried after each of WRITE_RETRY_DELAYS_S, and each retry
    is printed to stderr, so it is never silent. Any other failure, and every
    `update-ref`, is returned or raised at once, as before."""
    import sys
    import time
    from adaptive_apex.governance.git_env import is_transient
    delays = list(WRITE_RETRY_DELAYS_S) if args and args[0] in OBJECT_WRITES else []
    while True:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True, input=inp,
                           env={**os.environ, **env} if env else None)
        if p.returncode == 0 or not delays or not is_transient(p.stderr):
            break
        wait = delays.pop(0)
        print(f"evidence snapshot: git {args[0]} refused on a held file, retrying in {wait}s "
              f"(CL-1428): {p.stderr.decode('utf-8', 'replace').strip()[-160:]}", file=sys.stderr)
        time.sleep(wait)
    if check and p.returncode != 0:
        raise SnapshotError(f"git {' '.join(args[:3])}: "
                            f"{p.stderr.decode('utf-8', 'replace').strip()}")
    return p


def _out(p: subprocess.CompletedProcess) -> str:
    return p.stdout.decode("utf-8", "replace").strip()


# ------------------------------------------------------------------ reading
def read_consistent(path: str) -> Tuple[Optional[bytes], str]:
    """(bytes, note). `.jsonl`: up to and including the last newline.
    `.json`: the whole file, only if it parses. (None, why) otherwise."""
    from adaptive_apex.runtime.durable_replace import open_shared
    last = "not read"
    for _ in range(JSON_READ_ATTEMPTS):
        try:
            with open_shared(path) as fh:
                data = fh.buffer.read()
        except FileNotFoundError:
            return None, "absent"
        except OSError as exc:
            last = f"unreadable: {exc}"
            continue
        if path.endswith(".jsonl"):
            cut = data.rfind(b"\n")
            kept = data[:cut + 1] if cut >= 0 else b""
            torn = len(data) - len(kept)
            return kept, (f"{torn} trailing byte(s) of a row in progress left for the next snapshot"
                          if torn else "")
        try:
            json.loads(data.decode("utf-8") or "null")
            return data, ""
        except (ValueError, UnicodeDecodeError) as exc:
            last = f"did not parse ({type(exc).__name__}) on {JSON_READ_ATTEMPTS} reads"
    return None, last


# ------------------------------------------------------------------ the branch
def newest(repo: str) -> Optional[str]:
    from adaptive_apex.governance.live_tree import evidence_newest
    return evidence_newest(repo)


def manifest(repo: str, commit: str) -> Dict[str, dict]:
    from adaptive_apex.governance.live_tree import evidence_manifest
    return evidence_manifest(repo, commit)


def manifest_meta(repo: str, commit: str) -> dict:
    p = _git(repo, "show", f"{commit}:{MANIFEST}", check=False)
    if p.returncode != 0:
        return {}
    return json.loads(p.stdout.decode("utf-8"))


def reachable(repo: str, commit: str) -> bool:
    """Is `commit` a snapshot on the evidence branch (itself or an ancestor
    of its tip)? A foreign or dangling commit is not evidence."""
    tip = newest(repo)
    full = _out(_git(repo, "rev-parse", "--verify", "--quiet", commit + "^{commit}", check=False))
    if not tip or not full:
        return False
    return _git(repo, "merge-base", "--is-ancestor", full, tip, check=False).returncode == 0


def absence(repo: str, commit: str, path: str) -> Optional[dict]:
    """CL-1071: the record that snapshot `commit` LOOKED FOR `path` and found
    no file ({first_checked_on, checked_on, class}). None when the commit is
    not on the evidence branch, or never recorded that path absent."""
    if not reachable(repo, commit):
        return None
    return (manifest_meta(repo, commit).get("absent") or {}).get(path)


def holds(repo: str, commit: str, path: str) -> Optional[dict]:
    """The manifest entry for `path` in snapshot `commit`, or None when the
    commit is not on the evidence branch or does not hold that store.

    CL-1074: HOLDS means the snapshot's TREE has the store, not only its
    manifest. A manifest entry whose bytes never reached the tree (the
    `data/aux/` hole) is not evidence, and reads None."""
    if not reachable(repo, commit):
        return None
    entry = manifest(repo, commit).get(path)
    if entry is None:
        return None
    where = entry.get("tree") or PREFIX + path
    if _git(repo, "cat-file", "-e", f"{commit}:{where}", check=False).returncode != 0:
        return None
    return entry


@dataclass
class Snapshot:
    commit: Optional[str]            # None: nothing new to record
    taken_on: str
    captured: List[str] = field(default_factory=list)
    carried: List[str] = field(default_factory=list)
    not_captured: Dict[str, str] = field(default_factory=dict)
    notes: Dict[str, str] = field(default_factory=dict)
    parent: Optional[str] = None
    absent: List[str] = field(default_factory=list)     # CL-1071: looked for, not there
    whole: bool = False                                 # CL-1203: looked at every store on disk


def take(repo: str, taken_on: str, *, paths: Optional[Iterable[str]] = None,
         reason: str = "weekly", attempts: int = 2) -> Snapshot:
    """Snapshot `paths` (default: every D/E store on disk) onto the evidence
    branch, carrying the rest from the parent. `taken_on` is the caller's
    date — threaded, never read here (determinism rule)."""
    _dt.date.fromisoformat(taken_on)
    if not LS.is_live_tree(repo):
        raise SnapshotError(f"{repo} is not the live tree (a copy, a worktree or a "
                            "planted estate under another tree's git dir): its stores "
                            "are not evidence and no snapshot is taken")
    disk = LS.snapshot_paths(repo)          # CL-1423: on_disk plus the cache's D/E stores
    want = sorted(set(paths) if paths is not None else disk)
    bad = [p for p in want if not LS.snapshotted(p)]
    if bad:
        raise SnapshotError(f"not a D/E store under the CL-167 ruling: {bad}")
    # CL-1203: WHOLE is what the take looks at, however it was asked: every
    # D/E store on disk (a Full is defined by its file set, not its caller)
    whole = set(disk) <= set(want)
    last_exc: Optional[Exception] = None
    for _ in range(max(1, attempts)):
        try:
            return _take_once(repo, taken_on, want, reason, whole)
        except _Moved as exc:
            last_exc = exc
    raise SnapshotError(f"{REF} kept moving under this snapshot ({last_exc}); nothing landed")


class _Moved(Exception):
    pass


def _take_once(repo: str, taken_on: str, want: List[str], reason: str,
               whole: bool = False) -> Snapshot:
    parent = newest(repo)
    prev = manifest(repo, parent) if parent else {}
    prev_meta = manifest_meta(repo, parent) if parent else {}
    last_on = prev_meta.get("taken_on")
    if last_on and taken_on < last_on:
        # a snapshot dated before its parent is a record that lies about when
        # its content was seen (the copy-run defect, 2026-10-12): refused
        raise SnapshotError(f"taken_on {taken_on} is earlier than the newest snapshot's "
                            f"{last_on}: a snapshot's date never goes backwards")
    snap = Snapshot(None, taken_on, parent=parent, whole=whole)
    # CL-1203: the date of the newest WHOLE take travels in every manifest;
    # a partial take carries its parent's, never its own date
    whole_on = taken_on if whole else prev_meta.get("whole_on")
    # CL-1074: what the parent's TREE really holds. A manifest entry whose
    # path is not in it was never kept; it is re-captured whenever the store
    # is on disk, whether or not this take named it, so the hole heals.
    in_tree = set(_out(_git(repo, "ls-tree", "-r", "--name-only", parent)).splitlines()) \
        if parent else set()
    unkept = sorted(p for p, e in prev.items() if (e.get("tree") or PREFIX + p) not in in_tree)
    want = sorted(set(want) | {p for p in unkept if os.path.exists(os.path.join(repo, p))})
    stores = dict(prev)
    blobs: Dict[str, str] = {}
    prev_absent: Dict[str, dict] = dict(prev_meta.get("absent") or {})
    absent = dict(prev_absent)
    for rel in want:
        data, note = read_consistent(os.path.join(repo, rel))
        if data is None:
            if note == "absent":
                # CL-1071: looked for and not there is a fact with a date
                first = (prev_absent.get(rel) or {}).get("first_checked_on", taken_on)
                absent[rel] = {"class": LS.classify(rel), "checked_on": taken_on,
                               "first_checked_on": first}
                snap.absent.append(rel)
                if rel in prev:
                    snap.not_captured[rel] = note      # a held store vanished: still said
            else:
                snap.not_captured[rel] = note
            continue
        absent.pop(rel, None)                          # it exists now
        if note:
            snap.notes[rel] = note
        blob = _out(_git(repo, "hash-object", "-w", "--stdin", inp=data))
        old = prev.get(rel)
        if old and old.get("blob") == blob and rel not in unkept:
            continue                                   # unchanged: carried
        blobs[rel] = blob
        stores[rel] = {"class": LS.classify(rel), "captured_on": taken_on,
                       "bytes": len(data), "rows": data.count(b"\n"),
                       "sha256": hashlib.sha256(data).hexdigest(), "blob": blob}
        if tree_path(rel) != PREFIX + rel:
            stores[rel]["tree"] = tree_path(rel)       # CL-1074: a reserved name, marked
        snap.captured.append(rel)
    snap.carried = sorted(p for p in stores if p not in blobs)
    if not blobs and absent == prev_absent and whole_on == prev_meta.get("whole_on"):
        return snap                                    # nothing new to record
    # (a whole take that found nothing changed still lands: "every store was
    # looked at on this date" is the fact the weekly duty is judged on)
    meta = {"format": 1, "taken_on": taken_on, "reason": reason, "parent": parent,
            "ruling": "CL-167, ledger addendum 665 note of 2026-10-12",
            "layout": f"each store at {PREFIX}<its path>; never at its live path",
            "captured": sorted(blobs), "not_captured": snap.not_captured,
            "stores": stores}
    if whole_on:
        meta["whole_on"] = whole_on                    # CL-1203; omitted until a whole take
    if absent:
        meta["absent"] = absent                        # CL-1071; key omitted when empty
    man_blob = _out(_git(repo, "hash-object", "-w", "--stdin",
                         inp=(json.dumps(meta, indent=1, sort_keys=True) + "\n").encode()))
    tmp = tempfile.mkdtemp(prefix="evsnap_")
    try:
        env = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
        if parent:
            _git(repo, "read-tree", parent, env=env)
        else:
            _git(repo, "read-tree", "--empty", env=env)
        lines = [f"100644 {blob}\t{tree_path(rel)}" for rel, blob in sorted(blobs.items())]
        lines.append(f"100644 {man_blob}\t{MANIFEST}")
        _git(repo, "update-index", "--add", "--index-info", env=env,
             inp=("\n".join(lines) + "\n").encode())
        tree = _out(_git(repo, "write-tree", env=env))
        # CL-1074: git can drop a path and exit 0. Prove the tree holds every
        # blob this snapshot wrote, at its path, before the ref moves.
        got = dict(ln.split(" ", 2)[2].split("\t", 1)[::-1]
                   for ln in _out(_git(repo, "ls-tree", "-r", tree)).splitlines())
        lost = [rel for rel, blob in blobs.items() if got.get(tree_path(rel)) != blob]
        if got.get(MANIFEST) != man_blob or lost:
            raise SnapshotError(f"the written tree does not hold what the manifest claims "
                                f"({lost or MANIFEST}); nothing landed")
        msg = (f"evidence snapshot {taken_on}: {len(blobs)} store(s) captured, "
               f"{len(snap.carried)} carried"
               + (f", {len(snap.absent)} recorded absent" if snap.absent else "")
               + (", whole" if whole else "")
               + f" ({reason})\n\n"
               f"CL-167 (F58): live stores leave git; their history is kept here.\n"
               f"Evidence-Snapshot: {taken_on}\n")
        args = ["commit-tree", tree] + (["-p", parent] if parent else [])
        commit = _out(_git(repo, *args, inp=msg.encode()))
        r = _git(repo, "update-ref", "-m", f"evidence snapshot {taken_on}", REF, commit,
                 parent or "", check=False)
        if r.returncode != 0:
            raise _Moved(r.stderr.decode("utf-8", "replace").strip())
        snap.commit = commit
        return snap
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def last_whole(repo: str) -> Optional[str]:
    """CL-1203: the date of the newest WHOLE take (every D/E store on disk
    looked at), read from the tip's manifest; None when no snapshot records
    one (every tip written before 2026-12-11)."""
    tip = newest(repo)
    return manifest_meta(repo, tip).get("whole_on") if tip else None


def weekly_due(repo: str, run_on: str) -> bool:
    """True when no WHOLE take is on record or the newest was taken
    WEEKLY_DAYS or more before `run_on` (the caller's date).

    CL-1203: this read the newest snapshot of ANY kind. One-store addendum
    takes landed every few days, so the whole capture the ruling's "weekly"
    owes was never due (audit R12 W02.01: 123 snapshots, 0 weekly; 53 nightly
    receipts all GREEN "not due"). A partial take re-reads only what it
    names, so it says nothing about the stores it carried: only a whole take
    moves the clock (Bacula's Max Full Interval is measured from the last
    successful Full, never from a job of any level)."""
    last = last_whole(repo)
    if not last:
        return True
    return (_dt.date.fromisoformat(run_on) - _dt.date.fromisoformat(last)).days >= WEEKLY_DAYS


def restore_to(repo: str, commit: str, path: str, out_path: str) -> dict:
    """Write snapshot `commit`'s copy of `path` to `out_path`. Refuses to
    write onto the live path itself: putting a store back is a person's act,
    made knowing the rows since the snapshot are not in it."""
    entry = holds(repo, commit, path)
    if entry is None:
        raise SnapshotError(f"{commit[:12]} is not an evidence snapshot holding {path}")
    if os.path.abspath(out_path) == os.path.abspath(os.path.join(repo, path)):
        raise SnapshotError("refused: restore writes beside the live store, never onto it")
    data = _git(repo, "cat-file", "blob", entry["blob"]).stdout
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(data)
    return entry


# ------------------------------------------------------------------ citations
@dataclass(frozen=True)
class SnapshotCitation:
    number: int                       # the addendum (0 = head of file)
    rel: str                          # the live store cited
    mine: bool
    state: str                        # HELD | ABSENT | UNHELD | NO_TOKEN | NOT_EVIDENCE
    detail: str = ""


def citations(blocks: Iterable[Tuple[int, str]], repo: str, mine: Iterable[int] = (),
              cited_tokens=None) -> List[SnapshotCitation]:
    """Judge every SNAPSHOT-class store a carried block cites.

    A block that cites a D/E store must carry an `evidence@<commit>` token
    (or a per-store `evidence@<commit>:<path>`) naming a snapshot on the
    evidence branch that HOLDS that store: HELD. A token naming a snapshot
    that LOOKED FOR the store and recorded it absent: ABSENT, admitted like
    HELD, with its date in the detail (CL-1071). A token whose commit does
    neither: UNHELD. No token at all: NO_TOKEN. A store of a class the
    ruling does not snapshot (R, M, L, S, K) cited as if it were evidence:
    NOT_EVIDENCE — advisory only; a log travels as an excerpt under
    `artifacts/`, by the same ruling."""
    if cited_tokens is None:
        from adaptive_apex.governance.ledger_stage import _cited_tokens as cited_tokens
    mine = set(mine)
    out: List[SnapshotCitation] = []
    for number, text in blocks:
        tokens = TOKEN.findall(text)
        whole = [c for c, p in tokens if not p]
        per = {}
        for c, p in tokens:
            if p:
                per.setdefault(p, []).append(c)
        cited = {t for t in cited_tokens(text) if t.startswith("data/")}
        cited |= set(per)
        for rel in sorted(cited):
            cls = LS.classify(rel)
            if cls in LS.SNAPSHOT:
                cands = per.get(rel, []) + whole
                if not cands:
                    out.append(SnapshotCitation(number, rel, number in mine, "NO_TOKEN",
                                                "cites a live store and no evidence snapshot"))
                    continue
                hit = next((c for c in cands if holds(repo, c, rel)), None)
                if not hit:
                    gone = next(((c, a) for c in cands
                                 for a in [absence(repo, c, rel)] if a), None)
                    if gone:
                        out.append(SnapshotCitation(
                            number, rel, number in mine, "ABSENT",
                            f"evidence@{gone[0][:12]} recorded it absent, checked "
                            f"{gone[1]['checked_on']}"))
                        continue
                out.append(SnapshotCitation(
                    number, rel, number in mine, "HELD" if hit else "UNHELD",
                    f"evidence@{hit[:12]}" if hit else
                    f"no snapshot among {sorted(set(c[:12] for c in cands))} holds it"))
            elif cls in LS.LEAVES:
                out.append(SnapshotCitation(number, rel, number in mine, "NOT_EVIDENCE",
                                            f"{cls}: not a record under the ruling"))
    return out
