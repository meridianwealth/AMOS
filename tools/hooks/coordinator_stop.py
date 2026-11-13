"""Stop and UserPromptSubmit hook for the COORDINATOR role only (F149 / CL-616 role 2). NOT WIRED:
wiring is a .claude settings write, which is Hussain's typed act.

Stop: blocks the end of a turn whose reply ends on two or more decision asks
(adaptive_apex/governance/coordinator_checks.py), once, and remembers each reply's asks.
UserPromptSubmit: beside a bare "yes" that follows two or more open asks, adds one grounding line.
Silent for every other session and on every error: a hook that fails must never hold a turn."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

COORDINATOR = "amos-assistant"


def state_path(session_id: str, base=None) -> Path:
    base = Path(base) if base else Path(tempfile.gettempdir()) / "amos_coordinator"
    return base / (("".join(c for c in str(session_id) if c.isalnum() or c in "-_") or "none") + ".json")


def _load(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:                       # noqa: BLE001 - absent or torn reads as empty
        return {"asks": [], "turns": 0}


def _save(p: Path, state: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(state)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


def handle(event: dict, *, session: str, base=None) -> dict:
    """The hook's JSON output for one event ({} is silence)."""
    from adaptive_apex.governance import coordinator_checks as CC
    if session != COORDINATOR:
        return {}
    p = state_path(event.get("session_id", ""), base)
    name = event.get("hook_event_name")
    if name == "Stop":
        msg = str(event.get("last_assistant_message") or "")
        st = _load(p)
        st["asks"] = (st.get("asks") or []) + CC.asks(msg)
        st["turns"] = int(st.get("turns") or 0) + 1
        _save(p, st)
        reason = CC.stop_reason(msg, stop_hook_active=bool(event.get("stop_hook_active")))
        return {"decision": "block", "reason": reason} if reason else {}
    if name == "UserPromptSubmit":
        st = _load(p)
        note = CC.prompt_note(str(event.get("prompt") or ""), st.get("asks") or [], int(st.get("turns") or 0))
        _save(p, {"asks": [], "turns": 0})
        if note:
            return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}
    return {}


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        from adaptive_apex.governance import shell_law as SL
        session, _ = SL.declared_session(event, os.environ, SL.SESSIONS_DIR)
        out = handle(event, session=session or "")
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:                       # noqa: BLE001 - silent by design, see the docstring
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
