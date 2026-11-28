r"""The close finish notice that re-arms itself (F151 / CL-632).

THE GAP. `tools/close_queue.py wait` (F140 / CL-599) is the finish notice: a
process that blocks until a close finishes, and whose exit wakes the session
that started it. It exits once per finished close and nothing started it
again, so the relay depended on the assistant remembering to re-run it after
every close and after every restart. Measured 2026-11-10 (research section 10,
leg M-b): finished closes were relayed a median 9.4 h after finishing, the
worst 65.7 h, 7 of 17 at once.

THE MECHANISM. This script is an `asyncRewake` command hook, wired on two
events: SessionStart (startup, resume, compact) and Stop (the end of every
assistant turn). Claude Code documents both halves (hooks reference, read
2026-11-11): an async hook *"runs in the background"*, and *"an asyncRewake
hook that exits with code 2 wakes Claude immediately even when the session is
idle"*, its stderr *"shown to Claude as a system reminder"*. So:

  * in any session but the assistant's it exits 0 at once (Claude Code has no
    per-session hook scope, so the scope is checked here, from the session's
    declared name: `shell_law.declared_session`, R-F121-4);
  * in the assistant's session it runs the SAME wait as a person's command,
    under the same lock. When a waiter is already armed (the assistant's own
    background `wait`, or this hook from an earlier turn), the lock refuses
    and it exits 0: one waiter is enough;
  * otherwise it waits. A finished close makes it print the relay report on
    stderr and exit 2, which wakes the assistant; the assistant's turn ends,
    Stop fires, and the notice is armed again - nobody re-arms it by hand.
  * it stops quietly (exit 0) when the session it would wake has ended, so a
    dead session's waiter never holds the lock against the next session's,
    and before the hook's own timeout (Claude Code *"still enforces timeout
    on a hook you run with asyncRewake"*), so the timeout never kills it in
    the middle of recording a `noticed` row. The next turn's Stop re-arms it.

WHAT IT DOES NOT DO, stated. An idle assistant session whose waiter reached
its deadline is not re-armed until its next turn or start; CL-599's hourly
backstop page (`alerts/rules.py` `close_results`) still covers that window.
Whether Claude Code accepts `asyncRewake` on Stop is not documented either
way (SessionStart is); the build installs it on both, and the session that
confirms the install reads whether Stop's arm ran (`research/R-F151-hook-
upkeep.md` section 5).

Fails open: any error of its own exits 0, so a defect here costs a missed arm,
never a stuck turn."""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: How long one arm waits before stopping by itself, in seconds. Chosen a
#: priori: a close runs an hour or more (`tools/close_queue.py` WAIT_POLL_S's
#: basis), so twelve hours spans several closes; the settings' timeout below is
#: two minutes longer, so the hook ends itself before Claude Code kills it.
ARM_DEADLINE_S = 12 * 3600 - 120
HOOK_TIMEOUT_S = 12 * 3600

#: The two hook entries this script needs, as the settings carry them. The ONE
#: copy: the project settings and the managed-settings fold are compared with
#: it by `tests/test_stop_hook_rearm.py`, never retyped.
HOOK_ENTRY = {"type": "command", "command": "py",
              "args": ["-3.14", "${CLAUDE_PROJECT_DIR}/tools/hooks/close_rearm.py"],
              "asyncRewake": True, "timeout": HOOK_TIMEOUT_S}
HOOK_EVENTS = {"SessionStart": "startup|resume|compact", "Stop": None}


def session_pid(session_id, sessions_dir) -> int | None:
    """The pid Claude Code's own session registry records for this session id
    (`~/.claude/sessions/<pid>.json`, measured 2026-10-28; undocumented, so a
    fallback is kept), or None."""
    if not session_id:
        return None
    try:
        names = os.listdir(sessions_dir)
    except OSError:
        return None
    for name in names:
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(sessions_dir, name), encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and d.get("sessionId") == session_id and isinstance(d.get("pid"), int):
            return d["pid"]
    return None


def _claude_ancestor() -> int | None:
    """The nearest ancestor process named like Claude Code, or None."""
    try:
        import psutil
        p = psutil.Process(os.getpid()).parent()
        while p is not None:
            if "claude" in (p.name() or "").lower():
                return p.pid
            p = p.parent()
    except Exception:                       # noqa: BLE001 - a reading, never a decision
        return None
    return None


def run(event: dict, *, project: str, live=None, sessions_dir=None, wait=None, alive=None,
        poll=None) -> tuple:
    """(exit code, stderr text). Pure but for the wait it runs."""
    from adaptive_apex.governance import close_queue as CQ, live_root, shell_law as SL
    from tools.hooks.pre_tool_use import in_estate
    sessions_dir = SL.SESSIONS_DIR if sessions_dir is None else sessions_dir
    live = str(live_root.live_root(str(ROOT))) if live is None else str(live)
    if not in_estate(project, live):
        return 0, ""
    name, _source = SL.declared_session(event, sessions_dir=sessions_dir)
    if name != CQ.ASSISTANT_SESSION:
        return 0, ""
    if CQ.waiter_alive(live):
        return 0, ""                        # one waiter is enough
    if alive is None:
        from adaptive_apex.governance.promotion import _pid_alive
        pid = session_pid(event.get("session_id"), sessions_dir) or _claude_ancestor()
        alive = (lambda: _pid_alive(pid)) if pid else (lambda: True)
    if wait is None:
        from tools import close_queue as tool
        wait = tool.cmd_wait
        kw = {} if poll is None else {"poll": poll}
    else:
        kw = {}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = wait(types.SimpleNamespace(by=CQ.ASSISTANT_SESSION), still_wanted=alive,
                    deadline_s=ARM_DEADLINE_S, **kw)
    if code != 0:
        return 0, ""                        # armed elsewhere, session gone, or the deadline
    text = out.getvalue().rstrip("\n")
    return 2, (text + "\n(F151 / CL-632: this notice re-arms itself when this turn ends; "
               "record the relay with report --ack as usual.)")


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        project = os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT)
        code, err = run(event if isinstance(event, dict) else {}, project=project)
    except Exception:                       # noqa: BLE001 - fail open (docstring)
        return 0
    if err:
        try:
            from tools.hooks.session_start import emit
            emit(err + "\n", sys.stderr)
        except Exception:                   # noqa: BLE001
            sys.stderr.write(err + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
