"""The status line (F148 / CL-615, research/R-CL615-continuity-spine.md).

Claude Code feeds a status line JSON on stdin — `session_name`,
`workspace.current_dir`, `workspace.git_worktree`,
`context_window.used_percentage` among its fields — and re-runs it after each
assistant message, debounced at 300 ms (statusline docs, read 2026-11-10).
So this reads ONE cache file (`build_progress.status_path`, written by the
progress verb and the start hook) and never the board or the queue, whose
readers take 0.5 to 0.9 s (R-CLAUDE-CODE-FEATURES-2026-11-10 §10).

One line: session, tree, hand, drill step, context used. A field it cannot
read prints `?`, never a guess. It writes nothing and always exits 0.

Documented limit, carried: under managed settings' `allowManagedHooksOnly`
*"your custom status line disappears without warning"* — only a managed
`statusLine` runs, so this must be folded into the managed file (R-LAW-3)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def line(event: dict, cache) -> str:
    ws = event.get("workspace") or {}
    tree = ws.get("current_dir") or event.get("cwd") or "?"
    tree = os.path.basename(str(tree).rstrip("\\/")) or "?"
    ctx = (event.get("context_window") or {}).get("used_percentage")
    ctx_s = f"{ctx:.0f}%" if isinstance(ctx, (int, float)) else "?"
    name = event.get("session_name") or (cache or {}).get("session") or "?"
    c = cache or {}
    hand = c.get("hand") or "no hand"
    step = f"step {c['step']}" if c.get("step") else "no progress recorded"
    return f"{name} | {tree} | {hand} | {step} | ctx {ctx_s}"


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        cache = None
        name = event.get("session_name")
        if name:
            from adaptive_apex.governance import build_progress as BP
            from adaptive_apex.governance import live_root
            cache = BP.read_status(live_root.live_root(str(ROOT)), name)
        sys.stdout.write(line(event, cache) + "\n")
    except Exception as e:            # noqa: BLE001 - a status line never fails the session
        sys.stdout.write(f"status: could not read ({type(e).__name__})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
