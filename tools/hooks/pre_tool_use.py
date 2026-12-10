"""The PreToolUse hook on the shell tools (R-LAW-2, ledger addendum 941; F121 /
CL-447). Claude Code runs it before every Bash and PowerShell call with the
call as JSON on stdin; the judgement is `adaptive_apex/governance/shell_law.py`.
Since F150 / CL-620 it also refuses the write-before-read trap in the Python a
call runs (`adaptive_apex/governance/write_trap.py`), and judges a Write or
Edit of a `.py` file once the settings' matcher sends those tools here.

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

#: The tools this hook judges. The shell tools carry the seven git and kill
#: rules and the write-before-read trap; the file tools carry the trap only,
#: and only for a `.py` path (F150 / CL-620: one incident was a script written
#: with the Write tool and run five seconds later). A file tool reaches this
#: script only once the project settings' matcher names it — that change is
#: Hussain's word at the building terminal (addendum 980 precedent).
SHELL_TOOLS = ("Bash", "PowerShell")
FILE_TOOLS = ("Write", "Edit", "MultiEdit")
#: F121 / CL-1204: the tools that read a file, judged by the credential rule only
#: (`adaptive_apex/governance/credential_law.py`). They reach this script only once the
#: settings' matcher names them, which is Hussain's write (R-CL1204-2).
READ_TOOLS = ("Read", "Grep")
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


#: An Edit's file is read to place the edit (`write_trap.scan_edit`); a
#: larger file is read as a fragment instead. Chosen a priori: ten times the
#: largest .py file in the tree on 2026-11-10 is under this.
READ_LIMIT_BYTES = 4_000_000


def _read_source(path: str, cwd: str):
    """The file an Edit targets, as it is now, or None. Never raises: a file
    that cannot be read is judged by the edit's own text."""
    try:
        p = Path(path) if os.path.isabs(path) else Path(cwd) / path
        if p.stat().st_size > READ_LIMIT_BYTES:
            return None
        with open(p, encoding="utf-8") as fh:   # universal newlines, as an Edit's old string is
            return fh.read()
    except (OSError, UnicodeDecodeError, ValueError):
        return None


def in_estate(project: str, estate: str) -> bool:
    """Whether the session's project is this estate (its live tree or a
    worktree of it). R-LAW-3 moves these hooks into the machine-wide managed
    settings, which every project on the machine reads: outside the estate the
    hook must do nothing, never judge another repository by this estate's law."""
    from adaptive_apex.governance import live_root, shell_law as SL
    return SL._canon(live_root.live_root(project)) == SL._canon(estate)


def heartbeat(live, event: dict, *, now: _dt.datetime, marker_dir=None) -> None:
    """F151 / CL-633: record that the hook RAN for this call, once per session,
    hour and tool class (`adaptive_apex/governance/hook_liveness.py`). Called
    before anything is judged, so a call the judgement then skips still beats.
    Its own failure is swallowed and never stops the judgement: a lost beat
    reads as a silent hour in the liveness reader, which is the alarm."""
    try:
        from adaptive_apex.governance import hook_liveness as HL
        if HL.beat(live, tool=event.get("tool_name"), session_id=event.get("session_id"), now=now,
                   marker_dir=marker_dir) is not None:
            HL.prune_markers(before_hour=(now - _dt.timedelta(days=1)).astimezone(_dt.timezone.utc)
                             .strftime("%Y-%m-%dT%H"), marker_dir=marker_dir)
    except Exception:                       # noqa: BLE001 - the reader sees the silent hour
        pass


def _vault_root():
    try:
        from adaptive_apex.governance import vault_path
        return str(vault_path.vault_root())
    except Exception:                       # noqa: BLE001 - no vault: its paths are not judged
        return None


def role_lane(event: dict, *, command: str, cwd: str, live: str, vault, env, sessions_dir, at: str,
              tool: str) -> list:
    """F149 / CL-763: the rows recording each write form the calling session's agent ROLE may not run, already
    appended. Report-only, by role 3's ruling (e7e94174): this lane never sets the exit code. The session is
    resolved only when the command writes, so a read costs a tokenize. Its own failure is counted as a hook
    error and never touches the judgement."""
    try:
        from adaptive_apex.governance import agent_roles as AR, shell_law as SL
        forms = SL.write_forms(command, cwd, live=live, vault=vault)
        if not forms:
            return []
        session, source = SL.declared_session(event, env, sessions_dir=sessions_dir)
        key = AR.role_of_session(session)
        if key is None or key not in AR.ROLES:
            return []
        breaches = SL.role_breaches(forms, AR.ROLES[key])
        if not breaches:
            return []
        rows = SL.role_rows(breaches, agent_role=key, command=command, at=at, session=session,
                            session_id=event.get("session_id"), session_source=source, tree=_toplevel(cwd),
                            cwd=cwd, tool=tool)
        SL.append_rows(live, rows)
        return rows
    except Exception as e:                  # noqa: BLE001 - the lane records; it never stops a call
        try:
            from adaptive_apex.governance import shell_law as SL
            SL.append_rows(live, [SL.hook_error_row(at=at, error="role_lane:" + type(e).__name__, tool=tool,
                                                    session_id=event.get("session_id"))])
        except Exception:                   # noqa: BLE001
            pass
        return []


def decide(event: dict, *, now: _dt.datetime, project: str, env=None, sessions_dir=None,
           estate=None, marker_dir=None, vault=None) -> tuple:
    """(exit code, stderr text, rows written). Pure but for the record appends.
    `estate` is the estate's live tree, by default the one this script is in.
    Every call inside the estate beats first (F151 / CL-633). `vault` is the
    vault's root for the role lane, by default the resolver's."""
    from adaptive_apex.governance import live_root, shell_law as SL
    env = os.environ if env is None else env
    sessions_dir = SL.SESSIONS_DIR if sessions_dir is None else sessions_dir
    tool = event.get("tool_name")
    if tool not in SHELL_TOOLS + FILE_TOOLS + READ_TOOLS:
        return 0, "", []
    tool_input = event.get("tool_input") or {}
    live = str(live_root.live_root(str(ROOT))) if estate is None else str(estate)
    if not in_estate(project, live):
        return 0, "", []
    heartbeat(live, event, now=now, marker_dir=marker_dir)
    if tool in FILE_TOOLS and not str(tool_input.get("file_path") or "").lower().endswith((".py", ".pyw")):
        return 0, "", []                    # only a Python file can run the trap (CL-620)
    at = now.astimezone(_dt.timezone.utc).isoformat(timespec="seconds")
    cwd = str(event.get("cwd") or project)
    from adaptive_apex.governance import credential_law
    if tool in SHELL_TOOLS:
        command = str(tool_input.get("command") or "")
        j = SL.judge(command, cwd, live=live)
    elif tool in READ_TOOLS:                # the path is hashed, never kept
        command = str(tool_input.get("file_path") or tool_input.get("path") or "")
        j = SL.Judgement()
    else:                                   # the written source is hashed, never kept
        command = str(tool_input.get("content") or tool_input.get("new_string") or "")
        j = SL.Judgement()
    if tool in SHELL_TOOLS + READ_TOOLS:    # F121 / CL-1204: S11, the store or variable NAME only
        j.matches.extend(credential_law.judge_call(tool, tool_input))
    if tool not in READ_TOOLS:
        j.matches.extend(SL.trap_judgement(tool, tool_input, on=at[:10],
                                           read_file=lambda p: _read_source(p, cwd)).matches)
    lane = role_lane(event, command=command, cwd=cwd, live=live,
                     vault=_vault_root() if vault is None else vault, env=env, sessions_dir=sessions_dir,
                     at=at, tool=tool) if tool in SHELL_TOOLS else []
    if not j.matches:
        return 0, "", lane
    mode = SL.mode_for(j, at[:10])
    session, source = SL.declared_session(event, env, sessions_dir=sessions_dir)
    rows = SL.rows_for(j, command=command, mode=mode, at=at, session=session,
                       session_id=event.get("session_id"), tree=_toplevel(cwd), cwd=cwd,
                       tool=tool, session_source=source)
    try:
        SL.append_rows(live, rows)
    except Exception:                       # noqa: BLE001 - a lost row never unblocks a refusal
        pass
    if mode == SL.REFUSE:
        return 2, SL.refusal_text(j, mode), rows + lane
    return 0, "", rows + lane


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
