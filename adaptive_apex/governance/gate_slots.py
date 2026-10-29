"""Cross-session slots for the release gate runner — F118 / CL-423 option (C).

RULED by Hussain, ledger addendum 984 (2026-10-29), built by session prod-07
under addendum 989: the BUDGETED simulation gates run at most two at a time
across every session, taken in the gate runner
(`adaptive_apex/governance/release_gates.py` `run_gates`), so a release build
and a hand-off close share one cap.

A slot is an exclusive OS lock on one byte of its own lock file, by the
estate's primitive (`adaptive_apex/governance/locked_append.py`, Windows
`msvcrt.locking`, POSIX `fcntl.flock`). The OS releases it when the holder
dies, crash included, so a dead session never holds the cap; two handles in
ONE process conflict too, so threads of one run are counted. Nothing is
written into the lock files: an empty file locks.

The slots live BESIDE the live tree, outside every repository (`slot_dir`):
every session, worktree and release export that resolves the same live tree
(`adaptive_apex/governance/live_root.py`) takes the same slots, and no store
is born under `data/`. The cap governs the gates' own load only: suites and
builds running beside them are outside it.
"""
from __future__ import annotations

import contextlib
import time
from pathlib import Path


def slot_dir(root=None) -> Path:
    """Where the cross-session slots live: BESIDE the live tree, outside every
    repository, so every session, worktree and release export that resolves
    the same live tree (`live_root.live_root`, section 28.F) takes the same
    slots, and no store under `data/` is born. CL-423 (C)."""
    from adaptive_apex.governance import live_root as LR
    lr = Path(LR.live_root(root))
    return lr.parent / "gate-slots" / lr.name


@contextlib.contextmanager
def gate_slot(directory, *, cap: int = 2, label: str = "",
              poll: float = 2.0):
    """Hold one of `cap` slots for the life of the block, waiting until one is
    free. A slot is an exclusive OS lock on one byte of its lock file (the
    estate's own primitive, `locked_append`), so the OS releases it when the
    holder dies, crash included, and two handles in ONE process conflict too.
    `label` names the holder for a reader of the code; the wait is recorded on
    the gate's result by `run_gates`. Yields the slot number."""
    from adaptive_apex.governance.locked_append import _lock, _unlock
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(max(1, int(cap))):
            fh = open(d / f"slot-{i}.lock", "a+b")
            try:
                _lock(fh)       # an empty file locks too, as `locked_append` does
            except OSError:
                fh.close()
                continue
            try:
                yield i
            finally:
                try:
                    _unlock(fh)
                finally:
                    fh.close()
            return
        time.sleep(poll)
