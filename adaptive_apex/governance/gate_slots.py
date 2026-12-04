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
import datetime as _dt
import json
import os
import time
from pathlib import Path
from typing import Callable, List, Optional

#: CL-515 (F118, 2026-11-04): a waiting close says so at least this often, so
#: a queued close never reads as a hung one. Chosen a priori: the poll is 2 s
#: and a budgeted gate runs for tens of minutes, so one line a minute is
#: visible within a glance at the close without flooding its log.
WAIT_LINE_S = 60.0
#: F140 / CL-572: a wait line prints only when the holders change, and otherwise this often, so a
#: long wait still shows a live close without burying it: 2,118 of F16's 2,351 output lines were waits.
#: Chosen a priori: the longest budgets run for hours and a holder change is what a reader acts on.
WAIT_QUIET_S = 900.0


def slot_dir(root=None) -> Path:
    """Where the cross-session slots live: BESIDE the live tree, outside every
    repository, so every session, worktree and release export that resolves
    the same live tree (`live_root.live_root`, section 28.F) takes the same
    slots, and no store under `data/` is born. CL-423 (C)."""
    from adaptive_apex.governance import live_root as LR
    lr = Path(LR.live_root(root))
    return lr.parent / "gate-slots" / lr.name


def holder_path(directory, i: int) -> Path:
    """CL-515: the HOLDER record of slot `i`, beside its lock file. The lock
    file stays empty (an empty file locks); the record is a separate file the
    holder writes after it takes the lock and removes when it lets go, so a
    waiter can say WHO holds a slot. Diagnostic only: the lock decides, the
    record never does, and a record left by a crash names a dead PID."""
    return Path(directory) / f"slot-{i}.holder.json"


def _pid_alive(pid, written_at: Optional[float] = None) -> Optional[bool]:
    """CL-1078: promotion's reading, so a holder this session may not open reads HELD, and a pid
    created after its record was written (a reused pid) reads STALE."""
    try:
        from adaptive_apex.governance import promotion as P
        return P._pid_alive(int(pid), written_at=written_at)
    except Exception:                            # noqa: BLE001 - a reading, never a decision
        return None


def holders(directory, cap: int = 2) -> List[dict]:
    """What each slot's holder record says, read now: one dict per slot,
    `{"slot", "state"}` plus the record's `pid`, `label`, `since` and
    `alive`. `state` is HELD (a record whose PID is alive), STALE (a record
    whose PID is gone: a crash, and the OS has already freed the lock),
    UNREADABLE, or NONE (no record: free, or held by code from before
    CL-515)."""
    out = []
    for i in range(max(1, int(cap))):
        hp = holder_path(directory, i)
        row = {"slot": i}
        try:
            rec = json.loads(hp.read_text(encoding="utf-8"))
        except FileNotFoundError:
            row["state"] = "NONE"
        except (OSError, ValueError):
            row["state"] = "UNREADABLE"
        else:
            try:
                written_at = hp.stat().st_mtime
            except OSError:
                written_at = None
            alive = _pid_alive(rec.get("pid"), written_at)
            row.update({k: rec.get(k) for k in ("pid", "label", "since")})
            row["alive"] = alive
            row["state"] = "STALE" if alive is False else "HELD"
        out.append(row)
    return out


def wait_line(directory, *, cap: int, label: str, waited_s: float) -> str:
    """CL-515: the one line a waiting gate prints, naming every slot's holder
    and how long this gate has waited."""
    parts = []
    for h in holders(directory, cap):
        if h["state"] in ("HELD", "STALE"):
            parts.append(f"slot-{h['slot']} pid {h.get('pid')} {h.get('label') or '?'} since "
                         f"{h.get('since') or '?'}" + ("" if h["state"] == "HELD" else " (PID gone)"))
        else:
            parts.append(f"slot-{h['slot']} {h['state'].lower()}")
    return (f"  gate-slot WAIT {label or '?'}: {int(waited_s)} s waited for one of {int(cap)} "
            f"slots in {directory}; " + "; ".join(parts))


def _write_holder(directory, i: int, label: str) -> None:
    try:
        from adaptive_apex.runtime import durable_replace as DR
        DR.write_json(str(holder_path(directory, i)),
                      {"pid": os.getpid(), "label": label,
                       "since": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    except Exception:                            # noqa: BLE001 - the record is a reading; the lock holds
        pass


def _clear_holder(directory, i: int) -> None:
    with contextlib.suppress(OSError):
        holder_path(directory, i).unlink()


@contextlib.contextmanager
def gate_slot(directory, *, cap: int = 2, label: str = "",
              poll: float = 2.0, say: Optional[Callable[[str], None]] = None,
              line_every: float = WAIT_LINE_S, clock: Callable[[], float] = time.monotonic,
              quiet_every: float = WAIT_QUIET_S):
    """Hold one of `cap` slots for the life of the block, waiting until one is
    free. A slot is an exclusive OS lock on one byte of its lock file (the
    estate's own primitive, `locked_append`), so the OS releases it when the
    holder dies, crash included, and two handles in ONE process conflict too.
    `label` names the holder; the wait is recorded on the gate's result by
    `run_gates`. Yields the slot number.

    CL-515 (F118, 2026-11-04): a holder writes its record (`holder_path`) and
    a WAITER prints `wait_line` through `say` (default: print, flushed) every
    `line_every` seconds it waits, naming each holder's PID, gate and start,
    so a queued close is told from a dead one without searching for open file
    handles. The cap, the poll and the lock are unchanged (addendum 984);
    nothing here bounds the wait."""
    from adaptive_apex.governance.locked_append import _lock, _unlock
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    emit = say if say is not None else (lambda line: print(line, flush=True))
    t0 = clock()
    next_line = t0 + line_every
    said, said_at = None, None      # F140 / CL-572: what the last wait line named, and when
    while True:
        for i in range(max(1, int(cap))):
            fh = open(d / f"slot-{i}.lock", "a+b")
            try:
                _lock(fh)       # an empty file locks too, as `locked_append` does
            except OSError:
                fh.close()
                continue
            _write_holder(d, i, label)
            try:
                yield i
            finally:
                try:
                    _clear_holder(d, i)
                    _unlock(fh)
                finally:
                    fh.close()
            return
        now = clock()
        if now >= next_line:
            with contextlib.suppress(Exception):     # a line never stops the wait
                line = wait_line(d, cap=cap, label=label, waited_s=now - t0)
                naming = line.split("; ", 1)[-1]     # the holders, without the seconds waited
                if naming != said or said_at is None or now - said_at >= quiet_every:
                    emit(line)
                    said, said_at = naming, now
            next_line = now + line_every
        time.sleep(poll)
