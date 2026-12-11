"""Has a live store gone BACKWARDS — and may the loop that dedupes from it
start? (F58 / CL-167, the residual guard.)

THE GAP. Once the live stores leave git (the CL-167 ruling), `stash`,
`checkout -- .` and `reset --hard` no longer touch them — measured, 30 rows
before and after each. Five operations still do, and git offers no switch
for any of them: `stash --all` and `clean -x` DELETE an ignored store
(git-stash, git-clean documentation, A); and checking out, switching to,
resetting to, restoring from or reverting onto ANY tree from before the
untrack act SILENTLY REWINDS it, because git *"Silently overwrite[s]
ignored files when switching branches. This is the default behavior"*
(git-checkout documentation, A). Measured in the F58 break test: each of the
five took a 30-row store to 10 rows or to nothing, with no message. git has
no pre-checkout hook, so none of it can be refused before it happens.

The CL-167 break test found the second half: *"Detection does not prevent
re-run work."* A deleted or rewound DEDUP memory makes its loop redo the
work, and a pid file deleted with it makes the 5-minute `ensure` kill the
running loop as a ghost and start it fresh — straight into the redo.

THE MECHANISM. A FLOOR per store, kept OUT of the tree (`live_stores.home`,
under git's common directory, which none of the five operations reaches):
the store's byte length and the sha256 of the 64 KiB ending at that length.
`observe` reads both against the file now:

    GROWN / SAME   the floor still lies inside the file: the floor rises
    SHRUNK         the file is shorter than the floor
    REWRITTEN      long enough, but the bytes at the floor's end differ
    DELETED        the file is gone
    FIRST          no floor yet: one is taken

A floor is NEVER lowered by `observe`. A store that went backwards stays
backwards until a person runs `accept` (or restores the store from the
evidence branch), which is logged with its reason. The newest evidence
snapshot's row count is a second floor the guard reads, so a lost floor file
still leaves the weekly record standing.

`restart_guard(loop)` reads every store `live_stores.GUARDED` names for that
loop and REFUSES when any is not GROWN/SAME/FIRST — `daemon_manager` then
does not start it, and a running loop over a store that went backwards is
stopped. A stopped loop is exactly the condition the P0 `DAEMON NOT RUNNING`
alert (`adaptive_apex/alerts/rules.py` `daemons_down`) already raises, so
the person is told by the alarm that exists, not by a new one.

R1 BASIS for the 64 KiB tail — derived from data, and corrected once. The
check runs every five minutes on stores up to 99 MB, so it must not re-hash
the whole file; a rewind either shortens the store (caught by length alone)
or puts a different history in its place, whose bytes at the old end differ
unless whole rows repeat at exactly that offset. The window must therefore
span SEVERAL rows. This docstring first said 4 KiB and asserted the widest
guarded row was "well under 4 KiB"; MEASURED 2026-10-12 before use, that was
false — `bg_failures.jsonl`'s widest row is 9,293 bytes, `bg_passes.jsonl`
3,890, `tester/loop_progress.jsonl` 3,929 (the rest 95 to 1,239). 64 KiB
spans at least seven of the widest row of every guarded store. The nightly
append-only monitor hashes the WHOLE prefix and is the complete check; this
is the fast one.

FAIL-OPEN where git or the floor file cannot be read: the guard says so in
its verdict and does not refuse. A guard that stops the estate because it
cannot read its own record is the false-alarm failure; the nightly monitor
still runs.

NOT JUDGED IS SAID AND RECORDED (R-CL240-1, RATIFIED by Hussain 2026-10-15
with the wording its break test forced, ledger addendum 715). The break test
held a live process on the floor lock: every guard waited the full 30 s and
`daemon_manager` then started all three loops with NOTHING printed and
nothing recorded, over a store planted to have gone backwards. The ruling
keeps the 30 s and the fail-open, and makes it visible: a verdict that could
not judge carries `judged=False` and its reason, the manager prints it and
appends it to `NOT_JUDGED` beside the refusals, and it NEVER stops a running
loop on it. A not-judged verdict is never a refusal.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple

from adaptive_apex.governance import live_stores as LS
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

TAIL = 65536
FLOORS = "floors.json"
ACCEPTS = "floor_accepts.jsonl"
REFUSALS = "guard_refusals.jsonl"
#: R-CL240-1: one row per guard that could not judge, and what the manager
#: then did (started the loop unchecked, or left it running).
NOT_JUDGED = "guard_not_judged.jsonl"
OK_STATES = frozenset({"GROWN", "SAME", "FIRST"})
#: CL-240. R-CL240-1, RATIFIED 2026-10-15 (addendum 715): the value holds —
#: the break test found no legitimate hold above 0.031 s. R1 — chosen a
#: priori: `locked_append.pair_lock`'s own default, so
#: a floor writer waits exactly as long as every other serialised estate
#: read-or-write. A hold is one or a few 64 KiB tail hashes plus a small JSON
#: replace (measured in `scripts/mc_cl240_floor_lock.py`), so only a wedged
#: or dying holder approaches it; a dead holder's lock is released by the OS
#: "depend[ing] upon available system resources" (LockFileEx, A), which the
#: gate measures rather than assumes.
LOCK_TIMEOUT = 30.0


def _tail_sha(path: str, length: int) -> str:
    start = max(0, length - TAIL)
    with open(path, "rb") as fh:
        fh.seek(start)
        return hashlib.sha256(fh.read(length - start)).hexdigest()


@dataclass(frozen=True)
class Reading:
    path: str
    state: str
    floor_bytes: Optional[int]
    now_bytes: Optional[int]
    detail: str = ""


class Floors:
    """The floor file — every read and every write of it under ONE lock (CL-240).

    THE GAP. The file has several writers: one guard per `LOOPS` member
    (`daemon_manager._store_guard`, from the scheduled `ensure`, the nightly
    and a session's `status`) and a person's `accept`
    (`tools/evidence_snapshot.py`). Each used to read the whole file once at
    construction and write it whole on save, with no lock and no re-read, so
    a writer holding an older copy put back every floor another writer had
    raised — or an old, higher floor a person had just ACCEPTED away, which
    re-refuses the loop that person released. That is the LOST UPDATE,
    Berenson, Bernstein, Gray, Melton, O'Neil & O'Neil 1995 phenomenon P4,
    "r1[x]...w2[x]...w1[x]...c1" (A, SIGMOD '95). Measured on HEAD's own blob
    by `scripts/mc_cl240_floor_lock.py`.

    THE MECHANISM. `observe` and `accept` hold `locked_append.pair_lock` on
    the floor file (the estate's serialised read-or-write primitive, CL-61:
    an exclusive OS lock on byte 0 of a sidecar beside it, out of the tree),
    RE-READ the file inside the hold, and save before releasing, so no writer
    ever replaces the file with a view older than the one it replaces. A
    reader takes the same lock, so no read can hold the file open across a
    writer's replace either.

    WHY NOT LOCK-FREE. Two opposing designs were weighed and measured.
    (1) A max-merge on save is a state-based CRDT only when "state is
    monotonically non-decreasing" (Shapiro, Preguica, Baquero & Zawirski
    2011, A); `accept` LOWERS a floor by design, so a merge by maximum
    resurrects the floor a person accepted away, every time. (2) Optimistic
    validation (Kung & Robinson 1981, A) still puts "validate, and do write
    phase all in [a] critical section"; for one whole-file replace that
    critical section IS this lock, and it pays only when conflicts are rare,
    while every guard rewrites the same file. Neither needs fencing tokens
    (Kleppmann 2016, B): those answer a LEASE that expires under a paused
    holder, and an OS file lock has no lease — a paused holder delays the
    others and never overlaps them.

    A lock not obtained within `LOCK_TIMEOUT` raises `AppendLockTimeout`
    before anything is read or written; `restart_guard` reads every
    exception as "not judged" (`judged=False`) and FAILS OPEN, and the
    manager prints and records it (R-CL240-1, ratified)."""

    def __init__(self, repo: str, root: Optional[str] = None) -> None:
        self.repo = repo
        self.root = root or LS.home(repo)
        self.path = os.path.join(self.root, FLOORS)
        self.floors: Dict[str, dict] = {}
        if os.path.exists(self.path):
            with self._held():
                pass

    @contextmanager
    def _held(self):
        """Hold the floor file's lock with `self.floors` re-read from disk."""
        from adaptive_apex.governance.locked_append import pair_lock
        os.makedirs(self.root, exist_ok=True)
        with pair_lock(self.path, timeout=LOCK_TIMEOUT):
            self.floors = self._read()
            yield

    def _read(self) -> Dict[str, dict]:
        """The file as it is NOW. Only inside `_held`.

        FOUND BY RUNNING the CL-240 gate: even with every reader and writer
        serialised, a read can meet a transient Windows refusal (WinError 5 or
        32: 25 raises in one trial of 60, against about 1,000 a seed on HEAD),
        presumably a replaced file still pending delete or an outside reader.
        Each raise is a guard that fails open, not judged. The read retries
        exactly the refusals `durable_replace` retries, on its budget."""
        from adaptive_apex.runtime.durable_replace import (RETRY_DELAYS_S,
                                                           is_sharing_refusal)
        last: Optional[BaseException] = None
        for d in RETRY_DELAYS_S:
            if d:
                time.sleep(d)
            if not os.path.exists(self.path):
                return {}
            try:
                with open(self.path, encoding="utf-8") as fh:
                    return json.load(fh)
            except OSError as exc:
                if not is_sharing_refusal(exc):
                    raise
                last = exc
        raise last

    def _save(self) -> None:
        """Replace the file with `self.floors`. Only inside `_held`."""
        os.makedirs(self.root, exist_ok=True)
        tmp = f"{self.path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.floors, fh, sort_keys=True, indent=1)
        from adaptive_apex.runtime.durable_replace import replace
        replace(tmp, self.path)

    def observe(self, rels: Iterable[str], save: bool = True) -> List[Reading]:
        with self._held():
            return self._observe(rels, save)

    def _observe(self, rels: Iterable[str], save: bool) -> List[Reading]:
        out, changed = [], False
        for rel in rels:
            full = os.path.join(self.repo, rel)
            fl = self.floors.get(rel)
            if not os.path.exists(full):
                out.append(Reading(rel, "FIRST" if fl is None else "DELETED",
                                   fl and fl["bytes"], None,
                                   "" if fl is None else "the store is gone; its floor stands"))
                continue
            size = os.path.getsize(full)
            if fl is None:
                self.floors[rel] = {"bytes": size, "tail": _tail_sha(full, size)}
                changed = True
                out.append(Reading(rel, "FIRST", None, size, "floor taken"))
                continue
            fb = int(fl["bytes"])
            if size < fb:
                out.append(Reading(rel, "SHRUNK", fb, size,
                                   f"{fb - size} byte(s) below its floor"))
                continue
            if _tail_sha(full, fb) != fl["tail"]:
                out.append(Reading(rel, "REWRITTEN", fb, size,
                                   "the bytes at the floor's end are not the ones recorded"))
                continue
            state = "SAME" if size == fb else "GROWN"
            if size != fb:
                self.floors[rel] = {"bytes": size, "tail": _tail_sha(full, size)}
                changed = True
            out.append(Reading(rel, state, fb, size))
        if changed and save:
            self._save()
        return out

    def accept(self, rel: str, reason: str, on: str) -> dict:
        """A person's act: take the store as it now is as its new floor."""
        if not reason.strip():
            raise ValueError("an accept needs its reason")
        full = os.path.join(self.repo, rel)
        with self._held():
            old = self.floors.get(rel)
            new = ({"bytes": os.path.getsize(full), "tail": _tail_sha(full, os.path.getsize(full))}
                   if os.path.exists(full) else None)
            if new is None:
                self.floors.pop(rel, None)
            else:
                self.floors[rel] = new
            self._save()
            row = {"on": on, "path": rel, "old": old, "new": new, "reason": reason}
            with open_append(os.path.join(self.root, ACCEPTS), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        return row


@dataclass
class GuardVerdict:
    loop: str
    ok: bool
    readings: List[Reading] = field(default_factory=list)
    snapshot_short: List[Tuple[str, int, int]] = field(default_factory=list)
    note: str = ""
    #: False when the guard could not read a record it judges by (the floor
    #: lock timed out, the floor file or the snapshot was unreadable). `ok`
    #: is then True — fail-open — and `note` says why (R-CL240-1).
    judged: bool = True

    def reason(self) -> str:
        bad = [f"{r.path} {r.state} ({r.detail})" for r in self.readings
               if r.state not in OK_STATES]
        bad += [f"{p} has {n} row(s), below the {s} the newest evidence snapshot holds"
                for p, n, s in self.snapshot_short]
        return "; ".join(bad)


def _rows(path: str) -> int:
    n = 0
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            n += chunk.count(b"\n")
    return n


def restart_guard(repo: str, loop: str, *, root: Optional[str] = None,
                  check_snapshot: bool = True) -> GuardVerdict:
    """May `loop` run? Refuses when a store it dedupes from went backwards
    against its floor or against the newest evidence snapshot."""
    rels = LS.GUARDED.get(loop, ())
    if not rels:
        return GuardVerdict(loop, True, note="no guarded store")
    try:
        readings = Floors(repo, root).observe(rels)
    except Exception as exc:                       # fail-open, said aloud
        from adaptive_apex.governance.locked_append import AppendLockTimeout
        why = (f"floor lock not obtained in {LOCK_TIMEOUT:g} s (a live holder is wedged "
               f"or slow), not judged" if isinstance(exc, AppendLockTimeout)
               else f"floor unreadable, not judged: {type(exc).__name__}: {exc}")
        return GuardVerdict(loop, True, note=why, judged=False)
    short = []
    if check_snapshot:
        try:
            from adaptive_apex.governance import evidence_snapshot as ES
            tip = ES.newest(repo)
            man = ES.manifest(repo, tip) if tip else {}
            for rel in rels:
                e = man.get(rel)
                full = os.path.join(repo, rel)
                if e and rel.endswith(".jsonl"):
                    n = _rows(full) if os.path.exists(full) else 0
                    if n < int(e["rows"]):
                        short.append((rel, n, int(e["rows"])))
        except Exception as exc:
            # the floors were judged; the snapshot's row floor was not
            return GuardVerdict(loop, all(r.state in OK_STATES for r in readings), readings,
                                note=f"snapshot not read, its row floor not judged: {exc}",
                                judged=False)
    ok = all(r.state in OK_STATES for r in readings) and not short
    return GuardVerdict(loop, ok, readings, short)


def record_refusal(repo: str, verdict: GuardVerdict, on: str, action: str,
                   root: Optional[str] = None) -> None:
    root = root or LS.home(repo)
    os.makedirs(root, exist_ok=True)
    row = {"on": on, "loop": verdict.loop, "action": action, "reason": verdict.reason(),
           "remedy": "restore the store from the evidence branch "
                     "(tools/evidence_snapshot.py restore) or, knowing what was lost, "
                     "tools/evidence_snapshot.py accept <path> --reason ..."}
    with open_append(os.path.join(root, REFUSALS), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


def record_not_judged(repo: str, verdict: GuardVerdict, on: str, action: str,
                      root: Optional[str] = None) -> dict:
    """R-CL240-1: append what a guard that could NOT judge led the manager to
    do. `action` is the manager's act ("start" -> the loop was started
    unchecked; "stop-running" -> the running loop was left running)."""
    root = root or LS.home(repo)
    os.makedirs(root, exist_ok=True)
    row = {"on": on, "loop": verdict.loop, "action": action, "note": verdict.note,
           "outcome": ("started unchecked" if action == "start" else "left running unchecked")}
    # its own row lock (`.lock`), not the floor file's pair lock, so a wedged
    # floor holder never blocks the record of having been wedged
    from adaptive_apex.governance.locked_append import append_line
    append_line(os.path.join(root, NOT_JUDGED), json.dumps(row, sort_keys=True))
    return row


def refusal_rows(repo: str, root: Optional[str] = None) -> List[dict]:
    """F120 / CL-1263: the guard's refusals, read back (the down page names the
    newest one for its loop; `alerts/rules.py` `down_cause`)."""
    return _record_rows(os.path.join(root or LS.home(repo), REFUSALS))


def not_judged_rows(repo: str, root: Optional[str] = None) -> List[dict]:
    return _record_rows(os.path.join(root or LS.home(repo), NOT_JUDGED))


def _record_rows(p: str) -> List[dict]:
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as fh:
        for ln in _jsonl_rows.lines(fh):
            if ln.strip():
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    out.append({"unreadable": ln.strip()[:200]})
    return out
