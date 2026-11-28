"""The SessionEnd hook (F148 / CL-615, research/R-CL615-continuity-spine.md).

Claude Code, documented: *"SessionEnd hooks have a default timeout of 1.5
seconds. It applies when you exit, run `/clear`, or switch sessions with
interactive `/resume`"*; a per-hook `timeout` raises it (hooks reference, read
2026-11-10). Python start-up alone measured 0.9 to 1.3 s on this machine the
same day, so the settings entry carries its own timeout.

It RECORDS that the session ended — `ended`, `end_reason` in the session's
status cache — and frees nothing. A claim is released by its holder or by a
separate act on the dead-holder report (`scripts/fix_loop.py dead-holders`),
never by this hook: a session that exits and restarts under the same name is
mid-build, and 83 restarts were measured across 11 names (§10). A kill or a
crash fires no SessionEnd at all (the documented reasons are `clear`,
`resume`, `logout`, `prompt_input_exit`, `other`), so the registry reading in
`dead-holders` is the backstop, not this.

It reads the clock once, here at the edge, and always exits 0."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def record(event: dict, *, live, at: str, env=None, sessions_dir=None):
    """The cache row written, or None when the session declares no name."""
    from adaptive_apex.governance import build_progress as BP
    from adaptive_apex.governance import shell_law as SL
    env = os.environ if env is None else env
    session, _src = SL.declared_session(event, env, SL.SESSIONS_DIR if sessions_dir is None
                                        else sessions_dir)
    if not session:
        return None
    return BP.write_status(live, session, ended=at, end_reason=str(event.get("reason") or "?"))


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        project = os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT)
        from adaptive_apex.governance import live_root
        from tools.hooks.pre_tool_use import in_estate
        live = live_root.live_root(str(ROOT))
        if not in_estate(project, str(live)):
            return 0
        import datetime as _dt
        record(event, live=live, at=_dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ"))
    except Exception:                 # noqa: BLE001 - an exit is never held up
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
