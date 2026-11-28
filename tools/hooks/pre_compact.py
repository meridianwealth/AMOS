"""The PreCompact hook (F148 / CL-615, research/R-CL615-continuity-spine.md).

Claude Code, documented: *"When a PreCompact hook exits 0 and doesn't block,
Claude Code uses its stdout as instructions for the compaction summary. Keep
that stdout under 10,000 characters per hook."* (hooks reference, read
2026-11-10). This hook prints the session's open hands' progress from the fix
loop's builder log, and asks the summary to keep it verbatim: 151
auto-compactions since 2026-10-15, 49 of them followed by no re-read of the
context (R-CLAUDE-CODE-FEATURES-2026-11-10 §10), lost where a build was.

It never blocks (exit 0 always; exit 2 would stop the compaction), writes
nothing, and names a read it could not make in one line. Outside this estate
it prints nothing."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CAP = 10_000                      # the documented cap on PreCompact stdout
HEAD = ("When you write the summary, keep the BUILD PROGRESS block below VERBATIM, "
        "including every NEXT line and file path, and say that it is the builder log's record, "
        "not a recollection. It is where this session's builds were when the context was compacted.")


def compose(event: dict, *, project: str, env=None, sessions_dir=None) -> str:
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import live_root
    from adaptive_apex.governance import shell_law as SL
    from adaptive_apex.health import fix_loop as fl
    env = os.environ if env is None else env
    session, _src = SL.declared_session(event, env, SL.SESSIONS_DIR if sessions_dir is None
                                        else sessions_dir)
    if not session:
        return ("BUILD PROGRESS: this session declares no name (claude -n <name>, or AMOS_SESSION), "
                "so its hands could not be read")
    live = live_root.live_root(str(event.get("cwd") or project))
    views = fl.open_hand_progress(os.path.join(str(live), "data", "health"),
                                  AS._rows(AS.ledger_path()), session)
    if not views:
        return f"BUILD PROGRESS: {session} holds no open hand on the board"
    return HEAD + "\n\n" + fl.progress_block(views, budget=CAP - len(HEAD) - 200)


def main() -> int:
    from tools.hooks.session_start import emit
    try:
        event = json.loads(sys.stdin.read() or "{}")
        project = os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT)
        from adaptive_apex.governance import live_root
        from tools.hooks.pre_tool_use import in_estate
        if not in_estate(project, str(live_root.live_root(str(ROOT)))):
            return 0
        emit(compose(event, project=project)[:CAP] + "\n")
    except Exception as e:            # noqa: BLE001 - never blocks, always named
        emit(f"BUILD PROGRESS: COULD NOT READ ({type(e).__name__}: {e})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
