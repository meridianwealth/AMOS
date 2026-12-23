"""The fault door's lock: ONE owner of the lock every writer of the fault register takes.

F35 / CL-1570 follow-up (session A12, 2026-12-23). The lock primitive lived in
`adaptive_apex/governance/fault_intake.py` (the door). CL-1570 made
`ruling_record.write_working_copy` and `ruling_record.commit` take it too, by
importing `fault_intake` — and HC-39d (`tests/test_fault_intake.py`
`test_nothing_unattended_can_call_the_door`) forbids anything under
`adaptive_apex/` or `scripts/` from importing the door, because the register
is never written by an EMITTER. Taking the door's LOCK is not calling the door;
importing the door to reach its lock made the two indistinguishable to that
check, and gave every importer the door's row writers for free.

So the lock lives here, with no route to the door's writers. `fault_intake`
re-exports `DOOR_LOCK_REL`, `door_lock_path`, `DOOR_LOCK` and `door_lock` by
name, so `tools/log_fault.py`, `tools/register_order.py`,
`tools/residual_backlog.py` and `scripts/mc_fault_intake.py` are unchanged and
still take the same file (`FI.door_lock is door_lock`).

The lock lives in the REPO's LIVE root, so the vault gains no stray file, and
it ends `.md.lock` so `.gitignore`'s `*.md.lock` (the locked-append sidecars,
I53) keeps it out of every commit. CL-657 (F27, 2026-11-11): under the LIVE
root, never the running tree's — every session works in its own worktree, a
worktree's `data/` is its own folder, and a LockFileEx lock is a lock on ONE
file, so a repo-relative lock was one lock per tree.
"""
from __future__ import annotations

import contextlib
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

DOOR_LOCK_REL = Path("data") / "fault_intake" / "fault_log.md.lock"


def door_lock_path(repo: Path = REPO) -> Path:
    """The one door lock every tree shares: under the live root (a linked
    worktree answers its repository's main tree; `live_root` is the one
    resolver)."""
    from adaptive_apex.governance import live_root as _LR
    return _LR.live_root(repo) / DOOR_LOCK_REL


DOOR_LOCK = door_lock_path()


@contextlib.contextmanager
def door_lock(path: Path = DOOR_LOCK, timeout: float = 60.0):
    """Hold the door's OS lock for the block. Nothing is written to the lock file."""
    from adaptive_apex.governance.locked_append import (AppendLockTimeout,
                                                        _lock, _unlock)
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    with open(path, "a+b") as lk:
        while True:
            try:
                _lock(lk)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise AppendLockTimeout(f"no fault-log door lock in "
                                            f"{timeout}s; nothing written")
                time.sleep(0.005)
        try:
            yield
        finally:
            _unlock(lk)
