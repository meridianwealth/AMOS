"""Stop hook: every turn ends DECLARED, and a RUNNABLE turn is sent back to its next step (F250 / CL-926 parts 1 and
2, ruled (R) by Hussain, ledger 199f1283). NOT WIRED: wiring is a .claude settings write, which is Hussain's typed
act; the entry it needs is `HOOK_ENTRY` below, the one copy.

The rule and its record are `adaptive_apex/governance/session_state.py` (`on_stop`); read its docstring. This file
is only the edge: it reads the hook's stdin, names the session (`shell_law.declared_session`), reads the clock
ONCE, and prints the decision. A session with no declared estate name is left alone, and so is any event but Stop.

Measured on Claude Code 2.1.329 (research/R-CL926-3-midbuild-check.md section 1.8): a Stop hook that prints
{"decision": "block", "reason": ...} re-prompts the session, and Claude Code does not cap a chain of them, so the
cap of two in `session_state` is the only bound.

Fails open: any error of its own exits 0 with no output, so a defect here lets a turn stop, never holds one.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: The settings entry this hook needs under "Stop", as Hussain would type it. The one copy.
HOOK_ENTRY = {"type": "command", "command": "py",
              "args": ["-3.14", "${CLAUDE_PROJECT_DIR}/tools/hooks/turn_state.py"], "timeout": 30}


def handle(event: dict, *, session, live, at: str) -> dict:
    """The hook's output for one event ({} lets the turn stop)."""
    if not session or event.get("hook_event_name") != "Stop":
        return {}
    from adaptive_apex.governance import session_state as SS
    return SS.on_stop(event, session=session, live=live, at=at)


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        if not isinstance(event, dict):
            return 0
        from adaptive_apex.governance import live_root, shell_law as SL
        from tools.hooks.pre_tool_use import in_estate
        live = str(live_root.live_root(str(ROOT)))
        if not in_estate(os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT), live):
            return 0
        session, _ = SL.declared_session(event, os.environ, SL.SESSIONS_DIR)
        import datetime as _dt                     # the clock is read HERE, once (S8)
        at = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        out = handle(event, session=session, live=live, at=at)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:                              # noqa: BLE001 - fail open (docstring)
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
