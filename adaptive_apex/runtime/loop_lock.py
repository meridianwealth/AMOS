"""One process per standing loop per store — held by the OS for the life of the
process, released by the OS when the process dies. F107 `CODE-IDENTITY`
(CL-1238, CL-1281, CL-1354).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Nothing made a standing loop a
single writer of the stores it writes. The manager's pid file says which
process it LAUNCHED; it does not stop a second process of the same loop from
running, and `stop` removed it whatever the kill did. Measured on the live
stores (the three rows, 2026-12-09/10): at the 2026-11-19 cutover the
r20261111-b88fad4 alerts, tester and shared_watch processes outlived their
RESTART_RELEASE and wrote beside their r20261118-9af1181 replacements until a
host restart at 10:30Z; the old notifier resolved 15 of the new one's
incidents (`ibkr:GATEWAY_DOWN` among them, while the gateway was down) and the
old tester stepped two legs of the held Stage 1 book. Fourteen stores carry
rows of two releases interleaved. Nothing read the per-row `release` stamp,
and `status` and the adoption smoke read only the pid record.

**WHAT THIS DOES.** `LoopLock(loop, store)` takes an exclusive OS lock on one
byte of `<store>/daemon/loop_locks/<loop>.lock`, through the SAME primitive as
the venue account lock (`adaptive_apex/runtime/account_lock.py`: Windows
`msvcrt.locking`, POSIX `flock`; research `research/R-F28-live-path-residue.md`),
and holds it until process death. `hold_for(loop, script_file, argv)` is the one
call each standing loop makes in its `if __name__ == "__main__":` block: a
second process of that loop on the same store waits `ACQUIRE_TIMEOUT_S`, then
EXITS with `REFUSED_EXIT` and a row in `loop_lock_refusals.jsonl`, writing
nothing. The holder writes its own identity beside the lock (pid, create time,
release, root, script), so a process whose command line the manager cannot
read is still named — by itself (CL-1354).

**THE KEY IS THE STORE, NOT THE ROOT.** A release's `data/` is a junction onto
the live tree's, so two releases' loops write ONE store; a linked worktree
and a hermetic estate copy have their own. The lock directory is under
`os.path.realpath(<root>/data)`, which resolves the junction (Python 3.8+ on
Windows resolves junctions in `realpath`): same store, same lock; different
store, no contention. `--root X` on the command line (alerts, shared_watch,
bars) names the store root the process writes, and is read for that reason.

**WHY A LOCK AND NOT A LEASE OR A FENCING TOKEN** — the research is the
account lock's (F28), whose graded table is cited, not restated: the OS
removes the lock when the holder terminates, crash included (The Open Group
`fcntl`, A; Microsoft `LockFileEx`, B); a pid file must be judged stale in
"race-free fashion" (systemd `daemon(7)`, B), the race a lock avoids. A
time-bounded lease would let a paused holder wake and write after it lapsed
(Kleppmann 2016, C — read, shaping nothing). A FENCING token checked by every
store (the other way: reject a row from an older epoch) is the stronger
design and is NOT built: about 150 append sites would each have to read it
(F200's census), and the lock gets the same exclusion at the one place every
loop starts. Its limit is stated below.

**WHAT IT DOES NOT DO — stated, each with what covers it instead.**
* It does not stop a process that never asks for it (a REPL, a library call,
  a non-loop script writing a loop's store). `tests/test_f107_loop_lock.py`
  pins that every `LOOPS` script calls `hold_for` with its own name, and
  `adaptive_apex/governance/writer_census.py` reads the stores' `release`
  stamps for a return to an earlier release, which is what a lock-less second
  writer leaves behind.
* It does not span machines or synced folders (as F28).
* A HUNG holder keeps the lock while doing nothing: the manager's survivor
  read (`scripts/daemon_manager.py` `_lock_survivors`) names a holder that is
  not the recorded process, and the sweep kills it only when its ancestry was
  READ and no recorded pid owns it (CL-1462's rule).
* Under pytest (`PYTEST_CURRENT_TEST`, inherited by a test's subprocess) it
  takes nothing, as `health.runtime_reach.arm_process` does: a test driving an
  entry point must not contend with, or be refused by, a standing loop.
* FAIL-OPEN on a lock it cannot even try (the directory cannot be made, the
  file cannot be opened): the loop runs, and the line is printed and recorded
  as NOT HELD. A guard that stops the estate on its own fault is CL-1462's
  lesson; a contended lock is the only refusal.

Determinism: the bounded wait reads a monotonic clock and the holder's start
stamp is the wall clock read once at the entry point's edge — orchestration
and a recorder stamp, never a decision path (S8).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import time
from typing import Optional

from adaptive_apex.runtime.account_lock import (  # the one OS-lock primitive (F28)
    ACQUIRE_TIMEOUT_S, POLL_S, _lock, _unlock)

LOCK_SUBDIR = ("daemon", "loop_locks")
REFUSALS = "loop_lock_refusals.jsonl"
#: sysexits.h EX_TEMPFAIL (BSD, B): "temporary failure, indicating something
#: that is not really an error" — the loop is refused while another holds it.
#: Read by no decision; a person reading the manager's log sees it.
REFUSED_EXIT = 75
#: `--reading` prints a record and writes nothing (replay_nightly's docstring):
#: an operator's read is never refused by the loop it reads.
READ_ONLY_FLAGS = frozenset(("--reading",))

HELD, FREE, ABSENT, UNREAD = "held", "free", "absent", "unread"

#: The lock taken by this process, kept referenced for the process's life: a
#: closed handle is a released lock.
_HELD: dict = {}


class LoopLockHeld(RuntimeError):
    """Another process of this loop holds its lock on this store."""


def store_dir(root) -> str:
    """The real directory a root's `data/` is: the junction resolved."""
    return os.path.realpath(os.path.join(str(root), "data"))


def lock_dir(store: str) -> str:
    return os.path.join(store, *LOCK_SUBDIR)


def _paths(loop: str, store: str):
    d = lock_dir(store)
    return d, os.path.join(d, f"{loop}.lock"), os.path.join(d, f"{loop}.holder.json")


def read_holder(loop: str, store: str) -> Optional[dict]:
    """The holder record beside the lock — diagnostic, never the guard."""
    try:
        with open(_paths(loop, store)[2], encoding="utf-8") as fh:
            h = json.load(fh)
        return h if isinstance(h, dict) else None
    except (OSError, ValueError):
        return None


def probe(loop: str, store: str):
    """(HELD | FREE | ABSENT | UNREAD, holder record or None), without waiting
    and without creating anything. A lock that can be taken is released at
    once (as `account_lock.holders_elsewhere`). A Windows byte lock is per
    handle, so a lock held by THIS process also reads HELD."""
    _d, lp, _hp = _paths(loop, store)
    if not os.path.exists(lp):
        return ABSENT, None
    try:
        fh = open(lp, "rb")                 # read-only: a probe writes nothing (F98)
    except OSError:
        return UNREAD, read_holder(loop, store)
    try:
        try:
            _lock(fh)
        except OSError:
            return HELD, read_holder(loop, store)
        _unlock(fh)
        return FREE, None
    finally:
        fh.close()


def _self_identity() -> dict:
    ct = None
    try:
        import psutil
        ct = psutil.Process(os.getpid()).create_time()
    except Exception:
        pass
    try:
        from adaptive_apex.governance.live_root import release_id_here
        rel = release_id_here()
    except Exception:
        rel = None
    return {"pid": os.getpid(), "create_time": ct, "release": rel}


class LoopLock:
    """Exclusive, process-lifetime claim on one loop of one store."""

    def __init__(self, loop: str, store: str, *, timeout: float = ACQUIRE_TIMEOUT_S,
                 poll: float = POLL_S):
        if not loop or os.sep in loop or "/" in loop:
            raise ValueError(f"not a loop name: {loop!r}")
        self.loop, self.store = loop, store
        self.dir, self.lock_path, self.holder_path = _paths(loop, store)
        self.timeout, self.poll = float(timeout), float(poll)
        self._fh = None

    @property
    def held(self) -> bool:
        return self._fh is not None

    def acquire(self, record: dict) -> dict:
        if self._fh is not None:
            raise RuntimeError(f"{self.lock_path} is already held by this process")
        os.makedirs(self.dir, exist_ok=True)
        fh = open(self.lock_path, "a+b")
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                _lock(fh)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    fh.close()
                    raise LoopLockHeld(_describe(self.loop, read_holder(self.loop, self.store))) from None
                time.sleep(self.poll)
        self._fh = fh
        rec = dict(record, loop=self.loop, store=self.store)
        from adaptive_apex.runtime.durable_replace import write_text
        write_text(self.holder_path, json.dumps(rec, sort_keys=True), encoding="utf-8")
        return rec

    def release(self) -> None:
        if self._fh is None:
            return
        try:
            try:
                os.remove(self.holder_path)   # record first: a successor writes its own after it holds
            except OSError:
                pass
            _unlock(self._fh)
        finally:
            self._fh.close()
            self._fh = None


def _describe(loop: str, h: Optional[dict]) -> str:
    if not h:
        return f"loop {loop!r} is held by another process (holder record absent)"
    return (f"loop {loop!r} is held by pid {h.get('pid')} (release {h.get('release') or 'working tree'}, "
            f"root {h.get('root')}, started {h.get('started')})")


def _root_from(script_file: str, argv) -> str:
    argv = list(argv or ())
    for i, a in enumerate(argv):
        if a == "--root" and i + 1 < len(argv):
            return os.path.abspath(argv[i + 1])
        if a.startswith("--root="):
            return os.path.abspath(a.split("=", 1)[1])
    from adaptive_apex.governance.live_root import root_of
    return str(root_of(os.path.abspath(script_file)))


def _record_refusal(store: str, row: dict) -> None:
    try:
        os.makedirs(lock_dir(store), exist_ok=True)
        from adaptive_apex.governance.locked_append import open_append
        with open_append(os.path.join(lock_dir(store), REFUSALS), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    except Exception:
        pass


def hold_for(loop: str, script_file: str, argv=None, *, environ=None, started: Optional[str] = None,
             timeout: float = ACQUIRE_TIMEOUT_S, out=None):
    """Take `loop`'s lock on the store this invocation writes, for the life of
    the process, or EXIT with REFUSED_EXIT when another process holds it. Call
    it from an entry point's `if __name__ == "__main__":` block only.

    Returns the LoopLock, or None when nothing was taken (under pytest, a
    read-only flag, or NOT HELD fail-open)."""
    environ = os.environ if environ is None else environ
    argv = list(sys.argv[1:] if argv is None else argv)
    out = out or sys.stdout
    if "PYTEST_CURRENT_TEST" in environ:
        return None
    if READ_ONLY_FLAGS & set(argv):
        return None
    # A RECORDER's stamp at the entry point's edge (S8 governs decision paths)
    started = started or _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    try:
        root = _root_from(script_file, argv)
        store = store_dir(root)
        lk = LoopLock(loop, store, timeout=timeout)
    except Exception as exc:
        print(f"{loop}: loop lock NOT HELD — {type(exc).__name__}: {exc}; running unlocked (fail-open)",
              file=out)
        return None
    ident = dict(_self_identity(), root=root, script=os.path.abspath(script_file),
                 argv=argv, started=started)
    try:
        lk.acquire(ident)
    except LoopLockHeld as exc:
        _record_refusal(store, dict(ident, loop=loop, action="refused", holder=read_holder(loop, store),
                                    why=str(exc)))
        print(f"{loop}: REFUSED — {exc}; one process per loop per store (F107 / CL-1238); "
              f"this process writes nothing and exits {REFUSED_EXIT}", file=out)
        raise SystemExit(REFUSED_EXIT)
    except OSError as exc:
        _record_refusal(store, dict(ident, loop=loop, action="not_held", why=f"{type(exc).__name__}: {exc}"))
        print(f"{loop}: loop lock NOT HELD — {type(exc).__name__}: {exc}; running unlocked (fail-open)",
              file=out)
        return None
    _HELD[loop] = lk
    return lk
