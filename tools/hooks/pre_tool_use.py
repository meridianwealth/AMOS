"""The PreToolUse hook on the shell tools (R-LAW-2, ledger addendum 941; F121 /
CL-447). Claude Code runs it before every Bash and PowerShell call with the
call as JSON on stdin; the judgement is `adaptive_apex/governance/shell_law.py`.

    exit 0, nothing printed      no forbidden form, or report-only (recorded)
    exit 2, the clause on stderr a forbidden form from ENFORCE_FROM: the call
                                 is blocked and the model reads the clause

"Exit code 2 ... Blocks the tool call", and any other non-zero code is a
non-blocking error (Claude Code hooks reference, read 2026-10-28). So every
failure of this script is caught and exits 0: a defect here must never stop
every session's shell. That is fail-OPEN, and the record of what was refused is
the evidence the sanction ladder reads (addendum 943), so a fail-open day
costs a missed row, never a stopped estate.

The clock is read HERE, once, and threaded into the library (Standing rules,
determinism)."""
from __future__ import annotations

import datetime as _dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _toplevel(cwd: str):
    try:
        from adaptive_apex.governance import git_env
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], capture_output=True,
                           text=True, env=git_env.scrubbed(), timeout=10)
        return r.stdout.strip() or None
    except Exception:                       # noqa: BLE001 - the tree is evidence, never a gate
        return None


def in_estate(project: str, estate: str) -> bool:
    """Whether the session's project is this estate (its live tree or a
    worktree of it). R-LAW-3 moves these hooks into the machine-wide managed
    settings, which every project on the machine reads: outside the estate the
    hook must do nothing, never judge another repository by this estate's law."""
    from adaptive_apex.governance import live_root, shell_law as SL
    return SL._canon(live_root.live_root(project)) == SL._canon(estate)


def decide(event: dict, *, now: _dt.datetime, project: str, env=None, sessions_dir=None,
           estate=None) -> tuple:
    """(exit code, stderr text, rows written). Pure but for the record append.
    `estate` is the estate's live tree, by default the one this script is in."""
    from adaptive_apex.governance import live_root, shell_law as SL
    env = os.environ if env is None else env
    sessions_dir = SL.SESSIONS_DIR if sessions_dir is None else sessions_dir
    if event.get("tool_name") not in ("Bash", "PowerShell"):
        return 0, "", []
    live = str(live_root.live_root(str(ROOT))) if estate is None else str(estate)
    if not in_estate(project, live):
        return 0, "", []
    command = str((event.get("tool_input") or {}).get("command") or "")
    cwd = str(event.get("cwd") or project)
    j = SL.judge(command, cwd, live=live)
    if not j.matches:
        return 0, "", []
    at = now.astimezone(_dt.timezone.utc).isoformat(timespec="seconds")
    mode = SL.mode_on(at[:10])
    session, source = SL.declared_session(event, env, sessions_dir=sessions_dir)
    rows = SL.rows_for(j, command=command, mode=mode, at=at, session=session,
                       session_id=event.get("session_id"), tree=_toplevel(cwd), cwd=cwd,
                       tool=event.get("tool_name"), session_source=source)
    try:
        SL.append_rows(live, rows)
    except Exception:                       # noqa: BLE001 - a lost row never unblocks a refusal
        pass
    if mode == SL.REFUSE:
        return 2, SL.refusal_text(j, mode), rows
    return 0, "", rows


def count_error(exc: BaseException, event, now: _dt.datetime, live=None) -> None:
    """The absence counter (CL-458, addendum 996): one row per call the hook
    could not judge, so a broken hook reads as N unjudged calls and not as a
    quiet day. It records and never blocks: its own failure is swallowed, and
    a hook that cannot even import this file is a limit it cannot count."""
    try:
        from adaptive_apex.governance import shell_law as SL
        if live is None:
            from adaptive_apex.governance import live_root
            live = live_root.live_root(str(ROOT))
        ev = event if isinstance(event, dict) else {}
        at = now.astimezone(_dt.timezone.utc).isoformat(timespec="seconds")
        SL.append_rows(live, [SL.hook_error_row(at=at, error=type(exc).__name__,
                                                tool=ev.get("tool_name"), session_id=ev.get("session_id"))])
    except Exception:                       # noqa: BLE001 - the counter never stops the call
        pass


def main() -> int:
    event, now = None, _dt.datetime.now(_dt.timezone.utc)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        project = os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT)
        code, err, _rows = decide(event, now=now, project=project)
    except Exception as e:                  # noqa: BLE001 - fail open, by design (docstring)
        count_error(e, event, now)
        return 0
    if err:
        try:                                # UTF-8, as the session start does (its `emit`)
            from tools.hooks.session_start import emit
            emit(err + "\n", sys.stderr)
        except Exception:                   # noqa: BLE001 - the block stands without its text
            pass
    return code


if __name__ == "__main__":
    sys.exit(main())
