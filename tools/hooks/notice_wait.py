r"""The notice waiter: wakes a session when a notice addressed to it is posted (F250 / CL-926 part 4, ruled (R) by
Hussain, ledger 199f1283). NOT WIRED: wiring is a .claude settings write, which is Hussain's typed act; the entries it
needs are `HOOK_ENTRY` and `HOOK_EVENTS` below, the one copy.

THE MECHANISM, the `close_rearm.py` pattern. An `asyncRewake` command hook on SessionStart and Stop. It names its
session (`shell_law.declared_session`); if a waiter for that session is already alive (its pid file), it exits 0 at
once: one waiter is enough. Otherwise it records itself and polls `data/governance/session_notices.jsonl` every
`POLL_S` seconds for a notice addressed to the session with no `delivered` row. On one it records `delivered`,
writes the notices on stderr and exits 2, which wakes the session even when it is idle: measured on Claude Code
2.1.329 for an asyncRewake hook on STOP (research/R-CL926-3-midbuild-check.md section 1.8), which the vendor's
reference does not document. The woken turn ends, Stop fires, and the waiter is armed again.

It stops quietly (exit 0) when its session has ended, and before the hook's own timeout (ARM_DEADLINE_S), so the
timeout never kills it between recording `delivered` and exiting. The next turn's Stop re-arms it.

Notices come from `fold_claims.release` (a claim this session waited on was released, part 4) and from
`session_state.on_stop` (a LOOP notice to amos-assistant, part 2). Wiring this hook for amos-assistant makes a LOOP
notice a cause that wakes the assistant, which CL-692's ruling does not list: that wiring is offered to Hussain as a
separate line.

*(Dated note, 2026-11-20, CL-940, session A15:)* the same waiter carries the ASSISTANT'S TIMER, RULED by Hussain
(R-CL926-3, ledger note ee2fc766, "1.yes"). Each SessionStart or Stop of amos-assistant writes the instant its turn
ended (`record_turn_end`); its waiter, at every poll, posts a `timer` notice when the assistant has been idle 30
minutes (21:00Z-10:00Z) or 55 minutes (10:00Z-21:00Z), and delivers it like any notice, which wakes it to check the
running builds. The interval is `session_state.timer_interval_s`; its 55-minute basis (the one-hour prompt cache) is
recorded there. Any other wake resets the timer, because the waiter reads the latest turn end at every poll. Like the
rest of this hook it acts only once wired for amos-assistant (Hussain's settings write); the LOOP-notice line above
is a separate wiring question, and this timer is RULED.

Fails open: any error of its own exits 0, so a defect here costs a missed notice, never a stuck turn. The notice
stays pending and is delivered by the next arm.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: Poll period, seconds. Chosen a priori: a notice asks a session to re-claim, and a claim wait is minutes to hours
#: (A14 step 1b.3); 30 s is under a tenth of the smallest idle episode A14 counted (5 minutes), and a poll reads one
#: small file.
POLL_S = 30
#: As close_rearm: twelve hours less two minutes, so the hook ends itself before Claude Code's timeout.
ARM_DEADLINE_S = 12 * 3600 - 120
HOOK_TIMEOUT_S = 12 * 3600
HOOK_ENTRY = {"type": "command", "command": "py",
              "args": ["-3.14", "${CLAUDE_PROJECT_DIR}/tools/hooks/notice_wait.py"],
              "asyncRewake": True, "timeout": HOOK_TIMEOUT_S}
HOOK_EVENTS = {"SessionStart": "startup|resume|compact", "Stop": None}
WAITERS_REL = os.path.join("data", "governance", "notice_waiters")


def _safe(name: str) -> str:
    return "".join(c for c in str(name) if c.isalnum() or c in "-_") or "none"


def pid_file(live, session: str) -> Path:
    return Path(live) / WAITERS_REL / (_safe(session) + ".pid")


def waiter_alive(live, session: str, pid_alive) -> bool:
    try:
        pid = int(pid_file(live, session).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return False
    return pid != os.getpid() and pid_alive(pid)


def turn_end_file(live, session: str) -> Path:
    return Path(live) / WAITERS_REL / (_safe(session) + ".turn_end")


def record_turn_end(live, session: str, at_epoch: float) -> None:
    """The assistant's timer (CL-940) counts from the end of its last turn: every SessionStart or Stop of
    amos-assistant writes the instant here. Other sessions have no timer and write nothing."""
    from adaptive_apex.governance import session_state as SS
    if session != SS.ASSISTANT:
        return
    p = turn_end_file(live, session)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(repr(float(at_epoch)), encoding="utf-8")


def read_turn_end(live, session: str):
    from adaptive_apex.governance import session_state as SS
    if session != SS.ASSISTANT:
        return None
    try:
        return float(turn_end_file(live, session).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def run(session, *, live, still_wanted, now, sleep, pid_alive, on: str, deadline_s: float = ARM_DEADLINE_S,
        poll_s: float = POLL_S, utc=None, last_turn_end=None) -> tuple:
    """(exit code, stderr text). `now` and `sleep` are injected (S8: the core reads no clock of its own). For
    amos-assistant, `utc` (epoch seconds) and `last_turn_end` (epoch seconds or None) drive its ruled timer
    (CL-940): both are read at every poll, so a turn that ends while this waiter is armed resets the timer."""
    from adaptive_apex.governance import session_state as SS
    if not session:
        return 0, ""
    if waiter_alive(live, session, pid_alive):
        return 0, ""                                   # one waiter is enough
    pf = pid_file(live, session)
    pf.parent.mkdir(parents=True, exist_ok=True)
    pf.write_text(str(os.getpid()), encoding="utf-8")
    t0 = now()
    timed = session == SS.ASSISTANT and utc is not None and last_turn_end is not None
    try:
        while True:
            # F250 / CL-1008: the date and instant of THIS poll, not of the arming (the waiter lives up to 12 h,
            # so a date read once filed the first wake after midnight under the day before, and `at` was empty
            # on every row). Without an injected `utc` the core reads no clock (S8) and keeps the given date.
            at = SS.utc_stamp(utc()) if utc is not None else ""
            day = at[:10] or on
            if timed:
                SS.post_timer_if_due(live, last_turn_end=last_turn_end(), now_epoch=utc(), on=day, at=at)
            got = SS.pending(live, session)
            if got:
                SS.mark_delivered(live, [n["id"] for n in got], by=session, on=day, at=at)
                text = "\n".join(f"NOTICE {n['id']} ({n['kind']}, from {n['from']}): {n['text']}" for n in got)
                return 2, text + "\n(F250 / CL-926 part 4: this waiter re-arms when this turn ends.)"
            if not still_wanted() or now() - t0 >= deadline_s:
                return 0, ""
            sleep(poll_s)
    finally:
        try:
            if pf.read_text(encoding="utf-8").strip() == str(os.getpid()):
                pf.unlink()
        except OSError:
            pass


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        if not isinstance(event, dict):
            return 0
        from adaptive_apex.governance import live_root, shell_law as SL
        from adaptive_apex.governance.promotion import _pid_alive
        from tools.hooks.pre_tool_use import in_estate
        from tools.hooks.close_rearm import session_pid, _claude_ancestor
        live = str(live_root.live_root(str(ROOT)))
        if not in_estate(os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT), live):
            return 0
        session, _ = SL.declared_session(event, os.environ, SL.SESSIONS_DIR)
        pid = session_pid(event.get("session_id"), SL.SESSIONS_DIR) or _claude_ancestor()
        import datetime as _dt                         # the date is read HERE, once (S8)
        on = _dt.datetime.now(_dt.timezone.utc).date().isoformat()
        if session:
            record_turn_end(live, session, time.time())  # CL-940: this event IS the assistant's turn end
        code, err = run(session, live=live, still_wanted=(lambda: _pid_alive(pid)) if pid else (lambda: True),
                        now=time.monotonic, sleep=time.sleep, pid_alive=_pid_alive, on=on,
                        utc=time.time, last_turn_end=lambda: read_turn_end(live, session))
    except Exception:                                  # noqa: BLE001 - fail open (docstring)
        return 0
    if err:
        sys.stderr.write(err + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
