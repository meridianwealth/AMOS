"""THE LANDING TURN — one landing at a time through the commit route
(F232 / CL-874, session A12, 2026-11-19).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `tools/safe_commit.py` planned
against the working line's head, ran its checks for ~55-66 s, then landed by
compare-and-swap (`safe_commit.land`'s `update-ref <new> <old>`). Any peer
landing inside that window refused it ("MOVED"), and the caller started over
against the new head. Nothing ordered the retries. At 45 landings an hour the
chance of a 60 s window passing untouched is about exp(-0.75), roughly 0.47,
and every retry pays the window again. Measured on 2026-11-19: A4's build was
refused 11 times in a row, and A3, A9 and A8 lost 25, 18 and 15 races. The
research note `research/R-CL874-commit-starvation.md` carries the
measurement, the graded sources and the simulation. Kung & Robinson (1981):
optimistic validation starves long transactions, and the remedy is a lock.
F21 read that passage and took the claims ledger to be the lock. The claims
ledger locks FILES. Two commits with disjoint files still race on the one
branch ref.

**WHAT THIS DOES.** `turn(repo)` holds an exclusive OS lock (the estate's
primitive, `locked_append._lock`: `msvcrt.locking` / `fcntl.flock`) on one
byte of `<git-common-dir>/amos-landing-turn/slot-0.lock`. It is one file for
the main tree and every linked worktree, because they share the common dir.
Another repository, such as the vault through `--repo`, has its own turn. The
route takes the turn BEFORE it plans and holds it through the plan, every
check and the CAS. While a route landing holds it no other route landing can
move the line, so the CAS succeeds. A CAS that still fails inside the turn
means a mover OUTSIDE the route, and the route says so.

  * The holder writes a record (pid, label, since), as `gate_slots` does. A
    waiter prints who holds the turn at most every `WAIT_LINE_S`.
  * The OS releases the lock when the holder dies, crash included. A dead
    holder never blocks, and its leftover record reads as STALE.
  * The wait is BOUNDED by `TURN_WAIT_S`. Past it, `TurnTimeout` is raised,
    naming the holder. A landing is refused, never left hanging.
  * A dry run takes no turn: it lands nothing.

**WHY HOLD IT THROUGH THE CHECKS, AND WHY THE CHECKS WERE SHRUNK.** In the
simulation (`scripts/mc_cl874_landing_turn.py`), a turn held through today's
~60 s check convoys at three times today's load, as Blasgen et al. (1979)
describe. An optimistic pass followed by a re-check inside the turn doubles
the work whenever the line moves. Holding the turn through a SHRUNK check
gives one run per commit, with p99 27 s at 1x and 46-69 s at 3x. The same
build therefore shrinks the check: the census reads only the commit's own
files (`commit_guard.census_regressions`), and the plan's line counts are
trimmed (`safe_commit.align`, `safe_commit.lost_lines`).

**WHAT IT DOES NOT DO.** It does not stop a commit made outside the route
(a plain `git commit`, a hand `update-ref`). The CAS still refuses that, and
`HC.governance.commit_route` names it. It is not FIFO: the OS lock goes to
whichever waiter polls first. The simulation's unfair arm measured that (I1
and I2 hold), and the bounded wait turns any starvation that is left into a
named refusal.
"""
from __future__ import annotations

import contextlib
import os
import subprocess
import time
from pathlib import Path
from typing import Callable, Optional

#: Chosen a priori (research note, Pre-registration): more than 10x the
#: simulated p99 hold plus wait at three times today's peak load (69 s).
#: A wait past it is refused, naming the holder.
TURN_WAIT_S = 900.0
#: Chosen a priori: a hold is seconds long, so a waiter polls twice a second.
POLL_S = 0.5
#: Chosen a priori: a waiting landing says who holds the turn at most this often.
WAIT_LINE_S = 30.0
TURN_DIRNAME = "amos-landing-turn"


class TurnTimeout(TimeoutError):
    """The turn was not obtained within the bound; nothing was planned or landed."""


def turn_dir(repo) -> Path:
    """The repository's ONE turn directory: under git's COMMON dir, which the
    main working tree and every linked worktree share."""
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--path-format=absolute",
                        "--git-common-dir"], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(f"not a git repository: {repo} ({r.stderr.strip()[:120]})")
    return Path(r.stdout.strip()) / TURN_DIRNAME


def holder(directory) -> dict:
    """The turn's holder record as read now (`gate_slots.holders`' reading,
    for one slot): state HELD, STALE, NONE or UNREADABLE."""
    from adaptive_apex.governance import gate_slots as GS
    return GS.holders(directory, cap=1)[0]


def describe_holder(h: dict) -> str:
    if h.get("state") in ("HELD", "STALE"):
        return (f"pid {h.get('pid')} {h.get('label') or '?'} since {h.get('since') or '?'}"
                + ("" if h["state"] == "HELD" else " (PID gone)"))
    return f"no record ({h.get('state', '?').lower()})"


@contextlib.contextmanager
def turn(repo, *, label: str = "", timeout: Optional[float] = None, poll: float = POLL_S,
         say: Optional[Callable[[str], None]] = None, line_every: float = WAIT_LINE_S,
         clock: Callable[[], float] = time.monotonic, directory=None):
    """Hold the repository's landing turn for the life of the block.
    Yields the seconds waited. Raises `TurnTimeout` (naming the holder) when
    the turn is not obtained within `timeout` seconds (default `TURN_WAIT_S`).

    *(F232 / CL-991, 2026-12-01:)* both the seconds waited and the bound are
    counted from AFTER the turn directory is resolved (`turn_dir`, a git call
    of about 1 s on a loaded machine). They measure the wait for the LOCK,
    not the call's whole duration, so a caller may not read the yield as
    "how long another holder kept me out": a hold shorter than the setup
    yields about 0. Proving exclusion takes an ORDER, as
    `tests/test_cl874_landing_turn.py` now does, not a duration. Kept so,
    rather than starting the clock before `turn_dir`, because a short bound
    that counted setup would be spent by the setup itself: on a loaded
    machine it refuses after ONE try of the lock, without having waited or
    said who holds it (research/R-CL991-landing-turn-timing.md)."""
    from adaptive_apex.governance import gate_slots as GS
    from adaptive_apex.governance.locked_append import _lock, _unlock
    timeout = TURN_WAIT_S if timeout is None else timeout     # read at call time
    d = Path(directory) if directory is not None else turn_dir(repo)
    d.mkdir(parents=True, exist_ok=True)
    emit = say if say is not None else (lambda line: print(line, flush=True))
    t0 = clock()
    next_line = t0 + line_every
    said = False
    while True:
        fh = open(d / "slot-0.lock", "a+b")
        try:
            _lock(fh)
        except OSError:
            fh.close()
        else:
            waited = clock() - t0
            if said:
                emit(f"  landing turn TAKEN after {waited:.0f} s")
            GS._write_holder(d, 0, label)
            try:
                yield waited
            finally:
                try:
                    GS._clear_holder(d, 0)
                    _unlock(fh)
                finally:
                    fh.close()
            return
        now = clock()
        if now - t0 >= timeout:
            raise TurnTimeout(
                f"the landing turn was not free within {timeout:.0f} s; held by "
                f"{describe_holder(holder(d))} ({d}). Nothing was planned or landed: "
                "ask the holder, then land again")
        if now >= next_line:
            with contextlib.suppress(Exception):       # a line never stops the wait
                emit(f"  landing turn WAIT {label or '?'}: {now - t0:.0f} s; held by "
                     f"{describe_holder(holder(d))}")
                said = True
            next_line = now + line_every
        time.sleep(poll)
