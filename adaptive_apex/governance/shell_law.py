"""THE SHELL LAW — the standing rules read off a command's TEXT, before it runs
(R-LAW-2, RULED by Hussain, ledger addendum 941; F121 / CL-447).

    "a `PreToolUse` hook on the shell tools whose script parses the full
    command text for the six forms above (and `git branch -f` / `git
    update-ref` on a protected ref once `live-ready` exists), records every
    match as one row in a locked refusal record under the governance data
    folder with the declared session and `rev-parse --show-toplevel`, runs
    REPORT-ONLY for one week from its landing, then exits 2 with the clause as
    stderr"                                              (addendum 941, Reading)

This module is the judgement and the record; `tools/hooks/pre_tool_use.py` is
the hook that calls it. Each rule is one standing rule of `CLAUDE.md`, and a
match NAMES that rule's clause, so a refusal says which law it enforces and
never invents one.

WHAT IT CAN SEE, and the limit carried with the ruling: the command TEXT the
model wrote. A program that runs git itself (a Python one-liner, a script)
evades it - *"a hook sees the command text, not the program"* (addendum 941,
LEFTOVERS). The nightly's `repo_watch` and the sandbox are the backstop. The
parser is a tokenizer over the shell's quoting, not a shell: what it cannot
split it reads whole, and a command it cannot read is ALLOWED and the reason
recorded (fail-open, so a parser defect never stops every session's shell).

The clock is read by the hook, never here: `judge` takes `on` (R4, Standing
rules - determinism).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import shlex
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

CLAUSE = "R-LAW-2 (ledger addendum 941; ARCH-06 §28.F(iv) for worktree removal)"
RECORD_REL = os.path.join("data", "governance", "shell_refusals.jsonl")
HOLD_REL = os.path.join("data", "governance", "benchmark_hold.json")

#: The ruled week (addendum 941: "REPORT-ONLY for one week from its landing").
#: LANDED_ON is the day the hook was wired into the project settings; it is
#: chosen by the landing commit, not read from a clock. From ENFORCE_FROM a
#: match exits 2.
LANDED_ON = "2026-10-28"
ENFORCE_FROM = (_dt.date.fromisoformat(LANDED_ON) + _dt.timedelta(days=7)).isoformat()
REPORT, REFUSE = "REPORT", "REFUSE"

#: How much of a matched SEGMENT the record keeps. The record never holds the
#: whole command (it may carry a credential the model typed; Standing rules,
#: "Never log credentials"): only the matched simple command, cut to this
#: length, and a digest of the whole. Chosen a priori: every forbidden form is
#: a short git or kill invocation, far under it.
SEGMENT_CHARS = 200

#: name -> the standing rule's clause, quoted from CLAUDE.md where it has one
RULES = {
    "git_stash": ("never `git stash` (other than `list` or `show`) in this estate",
                  "CLAUDE.md Standing rules, extended (CL-167): never run `git stash --all`; "
                  "and the stash that reset 59 live ledgers"),
    "git_clean_ignored": ("never `git clean -x` or `-X`",
                          "CLAUDE.md Standing rules, extended (CL-167): they DELETE an ignored store"),
    "rewinding_checkout": ("never a checkout, switch, reset or restore that moves the LIVE tree to another commit",
                           "CLAUDE.md Standing rules, extended (CL-167): git silently overwrites ignored "
                           "files when switching; compare through `git show <commit>:<path>` or a "
                           "throwaway worktree"),
    "worktree_remove": ("never `git worktree remove`; remove a worktree only with `tools/worktree.py remove`",
                        "ARCH-06 §28.F(iv) and the standing rule it extends: the plain command "
                        "deletes through any junction it finds"),
    "kill_by_image": ("never kill processes by image or name (`taskkill /IM`, `Stop-Process -Name`); "
                      "kill by PID and check `scripts/daemon_manager.py status` after",
                      "the daemons are python processes: killing by image kills every standing loop"),
    "benchmark_under_hold": ("never run the health benchmark or `scripts/fix_blast.py` while a hold stands",
                             "R-LAW-2 (addendum 941); the hold is the record named in HOLD_REL"),
    "protected_ref": ("never move, delete or force a protected ref by hand (`live-ready`, a `live/` tag, "
                      "a proof pin); the line moves only through `tools/promote.py`",
                      "ARCH-06 §28.A(ii) and `repo_watch.PROTECTED_REFS`"),
    "write_before_read": ("never open a file for WRITING before reading the same file "
                          "(`open(p, 'w').write(f(open(p).read()))`, or a `with open(p, 'w')` that reads p): "
                          "read into a variable first, then write; for a shared file use "
                          "`adaptive_apex/runtime/durable_replace.py`",
                          "F150 / CL-620: opening for write TRUNCATES before the read, so the file is "
                          "destroyed every time; it emptied id_registry.py and the vault register "
                          "three times in five days (addenda 1097, 1111, 1112)"),
    "credential_read": ("never read a credential into the session: no `.env`, `.credentials.json` or `secrets/` "
                        "file, no credential variable by name, no whole-environment dump; read a credential in "
                        "code through `adaptive_apex/secret_env.py` (`get`), and check one by name and length "
                        "only (`secret_env.present`)",
                        "CLAUDE.md Standing rules, S11: \"Never log credentials\" - a value read into a session "
                        "is in its transcript and has gone to the model provider (F121 / CL-1204, "
                        "adaptive_apex/governance/credential_law.py)"),
}

#: F150 / CL-620. The write-before-read rule is judged by
#: `write_trap.scan_call` on the Python a call will run (shell, Write, Edit),
#: not by this module's command tokenizer. It REFUSES from its landing, with
#: no report-only week (R-CL620-1, provisional): the replay over 69,273 tool
#: calls refused the three real incidents and nothing else, and the act it
#: stops destroys a file.
TRAP_RULE = "write_before_read"
TRAP_LANDED_ON = "2026-11-10"


def trap_judgement(tool: str, tool_input: dict, *, on: str, read_file=None) -> "Judgement":
    """The write-before-read rule as a Judgement: one Match per trap. Empty
    before TRAP_LANDED_ON (a replay of an older day judges by that day's law).
    `read_file` is the caller's reader for an Edit's file (`write_trap.scan_call`)."""
    from adaptive_apex.governance import write_trap
    out = Judgement()
    if on < TRAP_LANDED_ON:
        return out
    for t in write_trap.scan_call(tool, tool_input, read_file=read_file):
        out.matches.append(Match(TRAP_RULE, f"[{t.source} line {t.line}] {t.snippet}"[:SEGMENT_CHARS],
                                 (tool_input or {}).get("file_path")))
    return out


def mode_for(j: "Judgement", on: str) -> str:
    """REFUSE when any match is the trap rule (it refuses from landing), or
    a credential match on or after its own enforcement date (F121 / CL-1204,
    `credential_law.mode_on`: REPORT until Hussain sets it), or any other
    rule's match once the ruled week is over. A call whose ONLY matches are
    credential matches takes the credential mode alone."""
    if any(m.rule == TRAP_RULE for m in j.matches) and on >= TRAP_LANDED_ON:
        return REFUSE
    cred = [m for m in j.matches if m.rule == CREDENTIAL_RULE]
    if cred:
        from adaptive_apex.governance import credential_law
        if credential_law.mode_on(on) == REFUSE:
            return REFUSE
        if len(cred) == len(j.matches):
            return REPORT
    return mode_on(on)

#: F121 / CL-1204. The credential rule's name; its judgement is `credential_law.judge_call`.
CREDENTIAL_RULE = "credential_read"


def assignment_free(toks: List[str]) -> List[str]:
    """A PowerShell assignment's command: `$p = Stop-Process -Name python` runs Stop-Process. `_segments` drops
    the `$`, so the tokens read `p = Stop-Process ...` and the program was read as `p`, hiding every rule
    (F121 / CL-1204, found on the transcript replay). Only the spaced `name =` and `name +=` forms; bash has no
    spaced assignment, so a program followed by a lone `=` is not otherwise a command form here."""
    if len(toks) > 2 and toks[1] in ("=", "+=") and re.match(r"^[A-Za-z_][A-Za-z0-9_:]*$", toks[0]):
        return toks[2:]
    return toks


_SEP = re.compile(r"(\|\||&&|;|\||\n|\r|\(|\)|\{|\}|`)")
_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SHELLS = {"bash", "sh", "zsh", "powershell", "pwsh", "cmd"}
_WRAPPERS = {"&", "call",
             # shell keywords that lead a command (`for ...; do cd $w && ...`): measured
             # on the replay, `do` hid a `cd` into a worktree and a checkout there read
             # as the live tree's
             "do", "then", "else", "elif", "if", "while", "until", "!"}


@dataclass(frozen=True)
class _Wrap:
    """A program that runs ANOTHER command named among its arguments, read from its own manual
    (research/R-CL768-wrapped-forms.md section 3, each row's source quoted there).

    `values`: options that take a value (a short one may carry it attached, `-n5`; a long one by `=`).
    `quiet`: options under which it runs NO command (`command -v`, `ionice -p`), so it is the program itself.
    `chdir`: options whose value is the folder the command runs in. `split`: options whose value is itself a
    command line (`env -S`). `operand`: a pattern the one operand before the command must match (timeout's
    DURATION); a wrapper whose operand does not match runs no command (Windows `timeout /t 5`)."""
    values: frozenset = frozenset()
    quiet: frozenset = frozenset()
    chdir: frozenset = frozenset()
    split: frozenset = frozenset()
    operand: Optional[re.Pattern] = None
    prefix: str = "-"


_DURATION = re.compile(r"^\d+(\.\d+)?[smhd]?$")
_F = frozenset
#: F121 / CL-768. Before it, these were skipped by NAME only (or not at all), so an option or a duration was read
#: as the program and every rule was blind behind `timeout 60`, `env -u X`, `nice -n 5`, `time -p` and the rest:
#: measured, 2,101 of 72,283 shell calls in this estate's transcripts lead a segment with one of them (section 4).
_ARG_WRAPPERS = {
    "timeout": _Wrap(values=_F({"-k", "--kill-after", "-s", "--signal"}), operand=_DURATION),
    "env": _Wrap(values=_F({"-u", "--unset", "-C", "--chdir", "-S", "--split-string", "-a", "--argv0",
                            "--env0-from"}),
                 chdir=_F({"-C", "--chdir"}), split=_F({"-S", "--split-string"})),
    "nice": _Wrap(values=_F({"-n", "--adjustment"})),
    "nohup": _Wrap(),
    "time": _Wrap(values=_F({"-f", "--format", "-o", "--output"})),
    "command": _Wrap(quiet=_F({"-v", "-V"})),
    "builtin": _Wrap(),
    "exec": _Wrap(values=_F({"-a"})),
    "stdbuf": _Wrap(values=_F({"-i", "--input", "-o", "--output", "-e", "--error"})),
    "ionice": _Wrap(values=_F({"-c", "--class", "-n", "--classdata", "-p", "--pid", "-P", "--pgid", "-u",
                               "--uid"}),
                    quiet=_F({"-p", "--pid", "-P", "--pgid", "-u", "--uid"})),
    "xargs": _Wrap(values=_F({"-a", "--arg-file", "-d", "--delimiter", "-E", "-I", "-L", "-n", "--max-args",
                              "-P", "--max-procs", "-s", "--max-chars", "--process-slot-var"})),
    "sudo": _Wrap(values=_F({"-a", "-C", "--close-from", "-c", "-D", "--chdir", "-g", "--group", "-h", "--host",
                             "-p", "--prompt", "-R", "--chroot", "-r", "--role", "-t", "--type", "-T",
                             "--command-timeout", "-U", "--other-user", "-u", "--user"}),
                  quiet=_F({"-l", "--list", "-v", "--validate", "-K", "--remove-timestamp", "-V", "--version",
                            "-e", "--edit"}),
                  chdir=_F({"-D", "--chdir"})),
    # cmd.exe's `start [title] [/d path] [/b /min ...] command`; in PowerShell `start` is Start-Process, told
    # apart by a `-` option (below)
    "start": _Wrap(values=_F({"/d"}), chdir=_F({"/d"}), prefix="/"),
}
#: Start-Process's parameters (Microsoft's reference, section 3): the ones that take a value; FilePath is
#: position 0 and ArgumentList position 1. PowerShell matches a parameter by any unique prefix.
_SAPS = ("start-process", "saps")
_SAPS_VALUES = ("filepath", "argumentlist", "workingdirectory", "windowstyle", "verb", "credential",
                "redirectstandardoutput", "redirectstandarderror", "redirectstandardinput", "environment")
_SAPS_ALIASES = {"path": "filepath", "pspath": "filepath", "args": "argumentlist"}


@dataclass(frozen=True)
class Unwrapped:
    """What a simple command RUNS: the program past every wrapper, its arguments, the folders a wrapper moved
    to (in order, each relative to the last), and any command line a wrapper hands on whole."""
    prog: Optional[str]
    args: List[str]
    chdirs: Tuple[str, ...] = ()
_STOP = {"stop-process", "spps", "kill"}
_GETPROC = {"get-process", "gps", "ps"}


@dataclass(frozen=True)
class Match:
    rule: str
    segment: str
    target: Optional[str]            # the folder the command acts on, when it is git


@dataclass
class Judgement:
    matches: List[Match] = field(default_factory=list)
    unread: List[str] = field(default_factory=list)   # what the parser could not split


# ------------------------------------------------------------------ splitting
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_HERESTRING = re.compile(r"@(['\"])\s*$")


def _without_bodies(text: str) -> str:
    """The command text with every heredoc body and PowerShell here-string
    removed: they are DATA handed to a program (a script written to a file, a
    patch's text), and reading their lines as commands made false refusals on
    the replay. A body fed to a shell (`bash <<EOF`) is therefore not judged:
    the same limit as a script that runs git itself."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        tags = [m.group(2) for m in _HEREDOC.finditer(line)]
        hs = _HERESTRING.search(line)
        i += 1
        for tag in tags:
            while i < len(lines) and lines[i].strip() != tag:
                i += 1
            i += 1
        if hs and not tags:
            close = hs.group(1) + "@"
            while i < len(lines) and not lines[i].startswith(close):
                i += 1
            if i < len(lines):
                out.append(lines[i][len(close):])
            i += 1
    return "\n".join(out)


def _segments(text: str) -> List[Tuple[str, str]]:
    """(separator before, simple command) pairs, splitting only OUTSIDE quotes.
    Quotes are the two the shells share; a backtick is read as a separator
    (bash command substitution) because PowerShell's escape never starts a
    command."""
    out, buf, q, before = [], [], None, ""
    i = 0
    while i < len(text):
        c = text[i]
        if q:
            buf.append(c)
            if c == q:
                q = None
            i += 1
            continue
        if c in "'\"":
            q = c
            buf.append(c)
            i += 1
            continue
        m = _SEP.match(text, i)
        if m:
            out.append((before, "".join(buf).strip()))
            before, buf = m.group(0), []
            i = m.end()
            continue
        buf.append(c)
        i += 1
    out.append((before, "".join(buf).strip()))
    return [(b, s.lstrip("$").strip()) for b, s in out if s.strip().lstrip("$").strip()]


_REDIRECT = re.compile(r"^\d*(>>?|<|>&|&>)")


def _strip_redirects(toks: List[str]) -> List[str]:
    """A redirection (`2>/dev/null`, `> out`, `2>&1`) is not an argument: read
    as one, `git reset -q 2>/dev/null` named a commit (measured on the
    transcript replay, R-F121 note)."""
    out, skip = [], False
    for t in toks:
        if skip:
            skip = False
            continue
        m = _REDIRECT.match(t)
        if m:
            skip = t == m.group(0)          # a bare operator takes the next token
            continue
        out.append(t)
    return out


def _tokens(segment: str) -> Optional[List[str]]:
    """POSIX tokens with every backslash read as a path separator first: on
    this machine a backslash in a command is a Windows path far more often than
    a bash escape, and shlex would drop it, joining the folder names."""
    try:
        return _strip_redirects(shlex.split(segment.replace(chr(92), "/"), posix=True))
    except ValueError:
        return None


def _base(tok: str) -> str:
    b = tok.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return b[:-4] if b.endswith(".exe") else b


def _program(toks: List[str]) -> Tuple[Optional[str], List[str]]:
    """The program and its arguments, past env assignments and wrappers (`unwrap`)."""
    u = unwrap(toks)
    return u.prog, u.args


def _split_line(text: str) -> List[str]:
    try:
        return shlex.split(text.replace(chr(92), "/"), posix=True)
    except ValueError:
        return text.split()


def _start_process(toks: List[str], chdirs: List[str]) -> "Unwrapped":
    """Start-Process's FilePath and ArgumentList, as the command they run. A string array arrives from the
    tokenizer joined by commas (`'a','b'` -> `a,b`); each piece is split as a command line, since the cmdlet
    "joins the array into a single string" (Microsoft's reference). Splatted arguments are not visible."""
    named, pos, k = {}, [], 0
    while k < len(toks):
        t = toks[k]
        if t.startswith("-") and len(t) > 1:
            name = t[1:].split(":", 1)[0].lower()
            name = _SAPS_ALIASES.get(name, name)
            hits = [p for p in _SAPS_VALUES if p.startswith(name)] if name else []
            if len(hits) == 1:
                named[hits[0]] = toks[k + 1] if k + 1 < len(toks) else ""
                k += 2
                continue
            k += 1                               # a switch (-Wait, -NoNewWindow, -PassThru)
            continue
        pos.append(t)
        k += 1
    path = named.get("filepath") or (pos[0] if pos else None)
    if "filepath" not in named:
        pos = pos[1:]
    arglist = named.get("argumentlist") or (pos[0] if pos else "")
    if not path:
        return Unwrapped(None, [], tuple(chdirs))
    if named.get("workingdirectory"):
        chdirs = chdirs + [named["workingdirectory"]]
    args = [a for piece in str(arglist).split(",") for a in _split_line(piece)]
    return unwrap([path] + args, chdirs)


def unwrap(toks: List[str], chdirs: Optional[List[str]] = None) -> "Unwrapped":
    """The command `toks` RUNS, past env assignments, argument-less wrappers and keywords (`_WRAPPERS`),
    and every wrapper that takes options or an operand (`_ARG_WRAPPERS`, Start-Process). F121 / CL-768: ONE
    unwrapping for `judge` and `write_forms`, so the refusal and the role lane read the same program."""
    toks, chdirs, i = list(toks), list(chdirs or []), 0
    while i < len(toks):
        t = toks[i]
        b = _base(t)
        if _ENV_ASSIGN.match(t) or b in _WRAPPERS or t == "":
            i += 1                               # `start "" cmd` leaves an empty title token
            continue
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if b in _SAPS or (b == "start" and nxt.startswith("-")):
            return _start_process(toks[i + 1:], chdirs)
        w = _ARG_WRAPPERS.get(b)
        if w is None:
            break
        j = i + 1
        while j < len(toks) and toks[j].startswith(w.prefix) and toks[j] != w.prefix:
            o = toks[j]
            if o == "--":
                j += 1
                break
            longopt = o.startswith("--")
            key = o.split("=", 1)[0] if longopt else o[:2]
            if key.lower() in w.quiet or key in w.quiet:
                return Unwrapped(b, toks[i + 1:], tuple(chdirs))
            if key in w.values or key.lower() in w.values:
                if longopt and "=" in o:
                    val, j = o.split("=", 1)[1], j + 1
                elif not longopt and len(o) > 2:
                    val, j = o[2:], j + 1        # attached, `-n5`, `-oL`, `-I{}`
                else:
                    val, j = (toks[j + 1] if j + 1 < len(toks) else ""), j + 2
                if key in w.chdir or key.lower() in w.chdir:
                    chdirs.append(val)
                if key in w.split:
                    toks[j:j] = _split_line(val)
            else:
                j += 1                           # a flag (`-p`, `-i`, `-0`, `--foreground`, nice's `-10`)
        if w.operand is not None:
            if j < len(toks) and w.operand.match(toks[j]):
                j += 1
            else:
                return Unwrapped(b, toks[i + 1:], tuple(chdirs))   # Windows `timeout /t 5`: runs nothing
        i = j
    if i >= len(toks):
        return Unwrapped(None, [], tuple(chdirs))
    return Unwrapped(_base(toks[i]), toks[i + 1:], tuple(chdirs))


def _inner_scripts(prog: str, args: List[str]) -> List[str]:
    """The script text a shell is handed to run (`bash -c "..."`, `powershell
    -Command "..."`, `cmd /c ...`): judged as commands in their own right."""
    out = []
    if prog in ("bash", "sh", "zsh"):
        for k, a in enumerate(args[:-1]):
            if a == "-c" or (a.startswith("-") and not a.startswith("--") and a.endswith("c")):
                out.append(args[k + 1])
                break
    elif prog in ("powershell", "pwsh"):
        for k, a in enumerate(args):
            if a.lower() in ("-command", "-c") and k + 1 < len(args):
                out.append(" ".join(args[k + 1:]))
                break
    elif prog == "cmd":
        for k, a in enumerate(args):
            if a.lower() in ("/c", "/k") and k + 1 < len(args):
                out.append(" ".join(args[k + 1:]))
                break
    elif prog in ("iex", "invoke-expression") and args:
        out.append(" ".join(args))
    return out


# ------------------------------------------------------------------ git
_GIT_OPT_WITH_ARG = {"-c", "--namespace", "--exec-path", "--config-env"}


def _git_parts(args: List[str], cwd: str) -> Tuple[str, Optional[str], List[str]]:
    """(the folder git acts on, the subcommand, its arguments)."""
    where = cwd
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-C" and i + 1 < len(args):
            where = os.path.join(where, os.path.expanduser(args[i + 1]))
            i += 2
            continue
        if a.startswith("--work-tree="):
            where = os.path.join(where, a.split("=", 1)[1])
        elif a in _GIT_OPT_WITH_ARG:
            i += 2
            continue
        elif not a.startswith("-"):
            return where, a.lower(), args[i + 1:]
        i += 1
    return where, None, []


_UNEXPANDED = re.compile(r"\$|%[A-Za-z_]+%")


def _known(folder: str) -> bool:
    """False for a folder named through a variable the hook cannot expand
    (`git -C "$W" ...`, `cd $WT`): it is NOT read as the live tree. Measured:
    every one of the replay's checkouts in a throwaway worktree was spelled
    this way, and reading it as the shell's cwd made each a false refusal."""
    return not _UNEXPANDED.search(folder)


def _same_repo(where: str, live: Optional[str]) -> bool:
    """Whether `where` is inside a tree of the live tree's repository: the
    live tree itself or a linked worktree of it. Unknown folders are not."""
    if live is None or not _known(where):
        return False
    top = _toplevel(where)
    if top is None:
        return False
    if _canon(top) == _canon(live):
        return True
    from adaptive_apex.governance import live_root
    main = live_root.main_tree_of(top)
    return main is not None and _canon(main) == _canon(live)


def _toplevel(folder: str) -> Optional[str]:
    """The working tree enclosing `folder` (its `.git` entry), read from files,
    never by `Path.resolve()` (it escapes junctions, CL-244 §3)."""
    d = os.path.normpath(os.path.abspath(folder))
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def _canon(p) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(str(p))))


def _positionals(args: List[str], takes_value: Sequence[str] = ()) -> Tuple[List[str], List[str], bool]:
    """(positionals before `--`, after `--`, whether `--` was given), skipping
    options and the values of the options that take one."""
    before, after, dd, skip = [], [], False, False
    for a in args:
        if skip:
            skip = False
            continue
        if dd:
            after.append(a)
        elif a == "--":
            dd = True
        elif a.startswith("-") and a != "-":
            if a in takes_value:
                skip = True
        else:
            before.append(a)
    return before, after, dd


def _is_path(where: str, arg: str) -> bool:
    return arg in (".", "..") or os.path.exists(os.path.join(where, arg))


def _rev_named(where: str, revs: List[str]) -> bool:
    """A positional that is not an existing path and not HEAD names a commit or
    a branch. Read without git: the hook must stay cheap and never run git
    in the tree it guards."""
    return any(r != "HEAD" and not _is_path(where, r) for r in revs)


def _git_rule(sub: str, args: List[str], where: str, live: Optional[str]) -> Optional[str]:
    if sub in ("stash", "clean", "worktree") and not _same_repo(where, live):
        return None                         # another repository (the vault, a scratch repo)
    if sub == "stash":
        return None if args and args[0].lower() in ("list", "show") else "git_stash"
    if sub == "clean":
        for a in args:
            if a.startswith("-") and not a.startswith("--") and ("x" in a[1:] or "X" in a[1:]):
                return "git_clean_ignored"
        return None
    if sub == "worktree":
        return "worktree_remove" if args and args[0].lower() == "remove" else None
    if sub in ("branch", "update-ref", "tag"):
        return "protected_ref" if _touches_protected(sub, args) else None
    if sub in ("checkout", "switch", "reset", "restore"):
        top = _toplevel(where) if _known(where) else None
        if live is None or top is None or _canon(top) != _canon(live):
            return None                     # not the live tree: a worktree or a scratch repo
        return "rewinding_checkout" if _moves_tree(sub, args, where) else None
    return None


def _moves_tree(sub: str, args: List[str], where: str) -> bool:
    if sub == "checkout":
        if "-" in args:
            return True
        create = any(a in ("-b", "-B", "--orphan") for a in args)
        before, _after, dd = _positionals(args, ("-b", "-B", "--orphan", "--conflict"))
        if create:
            return len(before) > 0              # a start point other than HEAD
        if dd:
            return _rev_named(where, before)    # `checkout <rev> -- path` reads one file from a commit
        return _rev_named(where, before)
    if sub == "switch":
        if "-" in args:
            return True
        create = any(a in ("-c", "-C", "--create", "--force-create", "--orphan") for a in args)
        before, _a, _d = _positionals(args, ("-c", "-C", "--create", "--force-create", "--orphan"))
        return len(before) > 0 if create else bool(before)
    if sub == "reset":
        before, _after, dd = _positionals(args)
        return False if dd else _rev_named(where, before)
    if sub == "restore":
        staged_only = ("--staged" in args or "-S" in args) and not ("--worktree" in args or "-W" in args)
        src = None
        for k, a in enumerate(args):
            if a.startswith("--source="):
                src = a.split("=", 1)[1]
            elif a in ("-s", "--source") and k + 1 < len(args):
                src = args[k + 1]
        return bool(src) and src != "HEAD" and not staged_only
    return False


def _protected(ref: str) -> bool:
    from adaptive_apex.governance import repo_watch
    full = ref if ref.startswith("refs/") else None
    cands = [full] if full else ["refs/heads/" + ref, "refs/tags/" + ref]
    return any(repo_watch.protected_rule(c) is not None for c in cands if c)


def _touches_protected(sub: str, args: List[str]) -> bool:
    if sub == "update-ref":
        refs = [a for a in args if not a.startswith("-")]
        return bool(refs) and _protected(refs[0])
    if sub == "branch":
        moving = any(a in ("-f", "--force", "-D", "-d", "--delete", "-m", "-M", "--move", "-c", "-C")
                     for a in args)
        names = [a for a in args if not a.startswith("-")]
        return moving and any(_protected(n) for n in names)
    if sub == "tag":
        moving = any(a in ("-d", "--delete", "-f", "--force") for a in args)
        names = [a for a in args if not a.startswith("-")]
        return moving and any(_protected("refs/tags/" + n if not n.startswith("refs/") else n)
                              for n in names[:1] or names)
    return False


# ------------------------------------------------------------------ judgement
def _held(live: Optional[str]) -> bool:
    """A hold stands while its record exists and says so. No writer of it
    exists yet: who declares a hold is Hussain's (CL-447 LEFTOVERS)."""
    if live is None:
        return False
    try:
        with open(os.path.join(live, HOLD_REL), encoding="utf-8") as fh:
            return bool(json.load(fh).get("held"))
    except (OSError, ValueError, AttributeError):
        return False


def judge(command: str, cwd: str, *, live: Optional[str], depth: int = 0) -> Judgement:
    """Every forbidden form in `command`, read as the shell would run it from
    `cwd`. `live` is the estate's MAIN working tree (the live tree)."""
    out = Judgement()
    here = str(cwd)                          # a Path from a caller (found by the gate's first run)
    live = str(live) if live is not None else None
    prev_prog, prev_args = None, []
    for sep, seg in _segments(_without_bodies(command or "")):
        toks = _tokens(seg)
        if toks is None:
            out.unread.append(seg[:SEGMENT_CHARS])
            toks = seg.split()
        u = unwrap(assignment_free(toks))
        prog, args = u.prog, u.args
        if prog is None:
            continue
        if sep != "|":
            prev_prog, prev_args = None, []
        if prog in ("cd", "set-location", "sl", "pushd", "chdir") and args:
            here = os.path.join(here, os.path.expanduser(args[-1]))
            prev_prog, prev_args = prog, args
            continue
        runs_in = here                       # a wrapper's own folder (`env -C`, `-WorkingDirectory`) is this
        for d in u.chdirs:                   # segment's only, never the next one's (CL-768)
            runs_in = os.path.join(runs_in, os.path.expanduser(d))
        rule, target = None, None
        if prog == "git":
            where, sub, rest = _git_parts(args, runs_in)
            if sub:
                rule, target = _git_rule(sub, rest, where, live), where
        elif prog == "taskkill":
            if any(a.lower() in ("/im", "-im") for a in args):
                rule = "kill_by_image"
        elif prog in _STOP:
            low = [a.lower() for a in args]
            if any(a in ("-name", "-processname") for a in low):
                rule = "kill_by_image"
            elif prog != "kill" and sep == "|" and prev_prog in _GETPROC and prev_args \
                    and not any(a.lower() == "-id" for a in prev_args):
                rule = "kill_by_image"       # Get-Process <name> | Stop-Process
        elif prog in ("python", "python3", "py") or prog.startswith("python3."):
            scripts = [a for a in args if a.endswith(".py")]
            if any(s.replace("\\", "/").endswith(("run_health_benchmark.py", "fix_blast.py"))
                   for s in scripts[:1]) and _held(live):
                rule = "benchmark_under_hold"
        if rule:
            out.matches.append(Match(rule, seg[:SEGMENT_CHARS], target))
        if depth < 3:
            for inner in _inner_scripts(prog, args):
                sub_j = judge(inner, runs_in, live=live, depth=depth + 1)
                out.matches.extend(sub_j.matches)
                out.unread.extend(sub_j.unread)
        prev_prog, prev_args = prog, args
    return out


def mode_on(on: str) -> str:
    return REFUSE if on >= ENFORCE_FROM else REPORT


# ------------------------------------------------------------------ the role lane (F149 / CL-763)
#: Role 3's ruled definition (e7e94174) names this lane as its enforcement: "the PreToolUse hook's report-only
#: lane (R-LAW-2) records any write form from this role, for the week's record. Making that a refusal is a later
#: ask." So a role row is ALWAYS mode REPORT, never joins `Judgement.matches` (whose mode is REFUSE since
#: ENFORCE_FROM) and is its own KIND: the sanction ladder and `scripts/measure_cutover.py` read `shell_refusal`
#: rows only, and a recorded write must move neither. `research/R-CL763-role-write-record.md` carries the replay.
ROLE_WRITE_KIND = "role_write"
ROLE_CLAUSE = ("CL-763; role definitions in agent_roles.ROLES, role 3 e7e94174: the report-only lane records any "
               "write form a role may not run")

#: The estate's write routes and the verbs of each that WRITE. A route script not listed writes only through its
#: own `--write` flag. Read from each script's own argparse on 2026-11-17 (A1); `None` means every call writes
#: unless it is a `--dry-run`.
_ROUTE_VERBS = {
    "safe_commit.py": None,
    "fold_claim.py": ("claim", "release", "reverify"),
    "assignments.py": ("hand", "rebind", "bind", "report", "release", "ruled", "withdraw", "move"),
    "close_queue.py": ("submit", "cancel", "run"),
    "worktree.py": ("add", "remove", "rebind", "sync", "clear", "gate"),
    "release.py": ("build", "verify", "inventory", "adopt", "rollback", "genesis"),
    "fix_loop.py": ("take", "prove", "diagnose", "contract", "read", "record", "progress"),
}
#: Programs that write the paths they are given, and the PowerShell options that name such a path.
_FILE_WRITERS = {"tee", "rm", "rmdir", "mv", "cp", "mkdir", "touch", "set-content", "sc", "out-file",
                 "add-content", "ac", "remove-item", "ri", "del", "erase", "new-item", "ni", "copy-item", "cpi",
                 "copy", "move-item", "mi", "move"}
_PS_PATH_OPTS = {"-path", "-filepath", "-literalpath", "-destination"}
#: git subcommands whose READ forms share the verb: (the flags that make it read, whether a bare call reads).
_GIT_READ_FORMS = {"branch", "tag", "stash", "config", "worktree", "notes", "remote"}


@dataclass(frozen=True)
class WriteForm:
    form: str               # "git", "route" or "file"
    what: str               # the git subcommand, the route script, or the written path
    segment: str


def _past_timeout(prog: Optional[str], args: List[str]) -> Tuple[Optional[str], List[str]]:
    """`timeout [-k D] [-s SIG] DURATION cmd ...` runs `cmd`: measured, live-review wrapped 35 of its 732
    timed shell calls this way, all four of its door writes among them (CL-763 replay). CL-763 unwrapped it here
    for the role lane alone; since F121 / CL-768 `unwrap` does it for every reader, so this is kept only for the
    callers that still name it (research/R-CL763-replay.py) and changes nothing `_program` has not."""
    if prog in _ARG_WRAPPERS or prog in _SAPS:
        return _program([prog] + list(args))
    return prog, args


def _py_script(args: List[str]) -> Tuple[Optional[str], List[str]]:
    for k, a in enumerate(args):
        if a.endswith((".py", ".pyw")) and not a.startswith("-"):
            return a.replace("\\", "/"), args[k + 1:]
        if a in ("-c", "-m") or a == "-":
            return None, []
    return None, []


def _route_writes(script: str, args: List[str]) -> bool:
    if any(a in ("--help", "-h") for a in args):
        return False
    name = script.rsplit("/", 1)[-1].lower()
    verbs = _ROUTE_VERBS.get(name, ())
    if verbs is None:
        return "--dry-run" not in args
    if verbs:
        first = next((a for a in args if not a.startswith("-")), None)
        return first in verbs
    return "--write" in args


def _git_writes(sub: str, rest: List[str]) -> bool:
    from adaptive_apex.governance.agent_roles import GIT_WRITE_SUBCOMMANDS
    if sub not in GIT_WRITE_SUBCOMMANDS and sub != "remote":
        return False
    if sub not in _GIT_READ_FORMS:
        return True
    flags = [a for a in rest if a.startswith("-")]
    pos = [a for a in rest if not a.startswith("-")]
    if sub == "branch":
        if any(f in ("-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy", "-f", "--force",
                     "-u", "--set-upstream-to", "--unset-upstream") for f in flags):
            return True
        listing = any(f in ("-l", "--list", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--show-current",
                            "--contains", "--merged", "--no-merged", "--points-at") or f.startswith("--format")
                      for f in flags)
        return bool(pos) and not listing
    if sub == "tag":
        if any(f in ("-d", "--delete", "-a", "-s", "-f", "--force", "-m", "-F") for f in flags):
            return True
        return bool(pos) and not any(f in ("-l", "--list", "--contains", "--points-at") for f in flags)
    if sub == "config":
        if any(f.startswith(("--get", "--list")) or f == "-l" for f in flags):
            return False
        return len(pos) >= 2 or any(f.startswith(("--unset", "--add", "--replace", "--edit", "-e",
                                                   "--rename-section", "--remove-section")) for f in flags)
    if sub == "remote":                     # bare `git remote` and `-v` list; show and get-url read
        return bool(pos) and pos[0].lower() not in ("show", "get-url")
    reads = {"stash": ("list", "show"), "worktree": ("list",), "notes": ("list", "show")}[sub]
    if not pos:                             # a bare `git stash` pushes; bare worktree and notes read
        return sub == "stash"
    return pos[0].lower() not in reads


def _inside(path: str, root: Optional[str]) -> bool:
    if not root:
        return False
    p, r = _canon(path), _canon(root)
    return p == r or p.startswith(r.rstrip("\\/") + os.sep)


def _in_trees(path: str, here: str, live: Optional[str], vault: Optional[str]) -> bool:
    """Whether a written path lies in the live tree, a worktree of it, or the vault. A path spelled through a
    variable the hook cannot expand is not judged (the limit carried with R-LAW-2's `_known`)."""
    if not path or not _known(path) or path.lower() in ("/dev/null", "nul", "$null", "null"):
        return False
    full = os.path.join(here, os.path.expanduser(path.replace("\\", "/")))
    if _inside(full, live) or _inside(full, vault):
        return True
    d = os.path.dirname(os.path.abspath(full))
    while d and not os.path.isdir(d):
        up = os.path.dirname(d)
        if up == d:
            return False
        d = up
    return _same_repo(d, live)


def _redirect_targets(segment: str) -> List[str]:
    """Each file an output redirection in `segment` writes (`> f`, `>> f`, `1>f`); `2>&1` and the null device
    write nothing."""
    try:
        toks = shlex.split(segment.replace(chr(92), "/"), posix=True)
    except ValueError:
        return []
    out = []
    for k, t in enumerate(toks):
        m = re.match(r"^(\d*)(>>?)(.*)$", t)
        if not m or m.group(1) == "2" or m.group(3).startswith("&"):
            continue
        target = m.group(3) or (toks[k + 1] if k + 1 < len(toks) else "")
        if target and not target.startswith("&"):
            out.append(target)
    return out


def _file_targets(prog: str, args: List[str]) -> List[str]:
    if prog == "sed":
        if not any(a == "-i" or (a.startswith("-i") and not a.startswith("--")) or a.startswith("--in-place")
                   for a in args):
            return []
        return [a for a in args if not a.startswith("-")][1:]
    if prog not in _FILE_WRITERS:
        return []
    low = [a.lower() for a in args]
    named = [args[k + 1] for k, a in enumerate(low) if a in _PS_PATH_OPTS and k + 1 < len(args)]
    if named:
        return named
    skip, pos = False, []
    for a in args:
        if skip:
            skip = False
            continue
        if a.startswith("-"):
            skip = a.lower() in ("-value", "-itemtype", "-encoding", "-t", "--target-directory")
            continue
        pos.append(a)
    if prog in ("cp", "copy", "copy-item", "cpi"):
        return pos[-1:]
    return pos


def write_forms(command: str, cwd: str, *, live: Optional[str], vault: Optional[str] = None,
                depth: int = 0) -> List[WriteForm]:
    """Every WRITE form in `command`, read as the shell would run it from `cwd`: an estate route run with a
    writing verb, a writing git subcommand on the live tree, a worktree of it or the vault, and a file written
    by redirect or by a writing program inside those trees. Role-agnostic: `role_breaches` keys it on a role.
    A program that writes by itself (`py -c "open(p, 'w')"`) is invisible here, as it is to `judge`."""
    out: List[WriteForm] = []
    here = str(cwd)
    live = str(live) if live is not None else None
    for _sep, seg in _segments(_without_bodies(command or "")):
        toks = _tokens(seg)
        if toks is None:
            toks = seg.split()
        u = unwrap(assignment_free(toks))    # CL-768: the same unwrapping as `judge` (CL-1204: and assignment)
        prog, args = u.prog, u.args
        if prog is None:
            continue
        if prog in ("cd", "set-location", "sl", "pushd", "chdir") and args:
            here = os.path.join(here, os.path.expanduser(args[-1]))
            continue
        runs_in = here
        for d in u.chdirs:
            runs_in = os.path.join(runs_in, os.path.expanduser(d))
        cut = seg[:SEGMENT_CHARS]
        for target in _redirect_targets(seg):
            if _in_trees(target, here, live, vault):
                out.append(WriteForm("file", target, cut))
        if prog == "git":
            where, sub, rest = _git_parts(args, runs_in)
            if sub and _git_writes(sub, rest) and _known(where) and \
                    (_same_repo(where, live) or _inside(_toplevel(where) or "", vault)):
                out.append(WriteForm("git", sub, cut))
        elif prog in ("python", "python3", "py", "pythonw") or prog.startswith("python3."):
            script, rest = _py_script(args)
            if script and _route_writes(script, rest):
                out.append(WriteForm("route", script, cut))
        else:
            for target in _file_targets(prog, args):
                if _in_trees(target, runs_in, live, vault):     # the program's own folder; a redirect is the shell's
                    out.append(WriteForm("file", target, cut))
        if depth < 3:
            for inner in _inner_scripts(prog, args):
                out.extend(write_forms(inner, runs_in, live=live, vault=vault, depth=depth + 1))
    return out


def role_breaches(forms: Sequence[WriteForm], role) -> List[WriteForm]:
    """The write forms `role` (an `agent_roles.AgentRole`) may not run: every one, except a route the role
    itself declares in `routes`, or a file under one of its `write_paths`. A read-only role declares neither,
    so every write form it runs is a breach (role 3, e7e94174)."""
    routes = [str(r).replace("\\", "/").lower() for r in (role.routes or ())]
    paths = [str(p).replace("\\", "/").lower().rstrip("/") for p in (role.write_paths or ())]
    out = []
    for f in forms:
        what = f.what.replace("\\", "/").lower()
        if f.form == "route" and any(what == r or what.endswith("/" + r) or r.endswith("/" + what) for r in routes):
            continue
        if f.form == "file" and any(what == p or what.startswith(p + "/") or ("/" + p + "/") in what
                                    for p in paths):
            continue
        out.append(f)
    return out


def role_rows(breaches: Sequence[WriteForm], *, agent_role: str, command: str, at: str, session: Optional[str],
              session_id: Optional[str], session_source: str, tree: Optional[str], cwd: str,
              tool: str) -> List[dict]:
    digest = hashlib.sha256((command or "").encode("utf-8")).hexdigest()
    return [{"kind": ROLE_WRITE_KIND, "at": at, "on": at[:10], "mode": REPORT, "clause": ROLE_CLAUSE,
             "agent_role": agent_role, "session": session, "session_id": session_id,
             "session_source": session_source, "tree": tree, "cwd": cwd, "tool": tool,
             "form": f.form, "what": f.what[:SEGMENT_CHARS], "segment": f.segment, "command_sha256": digest,
             "id": f"{digest[:12]}-r{k}"} for k, f in enumerate(breaches)]


def read_role_rows(live, *, since: str = "") -> List[dict]:
    p = record_path(live)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in _jsonl_rows.lines(text.splitlines()):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") == ROLE_WRITE_KIND and str(r.get("on") or "") >= since:
            out.append(r)
    return out


def refusal_text(j: Judgement, mode: str) -> str:
    """The stderr a refused command returns to the model: the clause, never a
    command to run instead beyond the rule's own route."""
    lines = []
    for m in j.matches:
        rule, why = RULES[m.rule]
        lines.append(f"REFUSED by {CLAUSE}, rule {m.rule}: {rule}. Why: {why}.")
    if mode == REPORT:
        lines.append(f"(report-only until {ENFORCE_FROM}: recorded, not refused)")
    elif any(m.rule == CREDENTIAL_RULE for m in j.matches):
        lines.append("A credential read is refused because a value read into a session reaches its transcript. "
                     "A script that opens the file itself is not seen by this rule and is not thereby permitted.")
    return "\n".join(lines)


# ------------------------------------------------------------------ who is asking
SESSIONS_DIR = os.path.join(os.path.expanduser("~"), ".claude", "sessions")


def declared_session(event: dict, env=None, sessions_dir: str = SESSIONS_DIR) -> Tuple[Optional[str], str]:
    """(the session's declared name, where it was read). In order:

    1. `session_title` in the hook's input: documented, *"present when one is
       set, for example with --name, /rename"* (hooks reference, 2026-10-28) -
       amos-assistant's `claude -n`;
    2. Claude Code's own session registry, `~/.claude/sessions/<pid>.json`,
       whose `name` is the name ListAgents and the board use and whose
       `sessionId` matches the hook's `session_id`. UNDOCUMENTED: measured on
       this machine on 2026-10-28 (`nameSource` "derived" for the engineering
       sessions, which are never started with a name), so it is a fallback;
    3. `AMOS_SESSION`, the routes' own default.

    None when none answers. A declared name is not an identity: one account
    runs every session (ARCH-06 §28.G), and the row says where it was read.

    F119 / CL-643: step 2 takes a registry name only when the registry does
    not record it as GENERATED (`nameSource` other than "user"; measured
    "derived" for a session started without -n). A generated name is the
    project folder plus two characters and has been another session's board
    name; it binds nothing, and the source then reads `generated (<name>)`
    so the record still says what Claude Code called the session. The
    reading is `session_identity.declared`, the one owner.

    *Dated addition, 2026-12-23 (F252, session A15; the fault row logged in the same landing from A12's draft
    e8f5228c):* the entries are VOUCHED first (`session_identity.vouch`, CL-1553, PROVISIONAL), exactly as the
    claim, commit and close routes vouch them inside `reading`: a peer-named background builder whose cwd is the
    worktree the board binds to its name is declared here too. Before this every hook (the Stop hook `turn_state`
    among them) read such a builder as GENERATED and recorded no state for it, so the launcher, the stall reader
    and the coordinator saw none. The board is read only when the hook's own entry is peer-named (the one case
    `vouch` can change); an unreadable board vouches nothing (`board_bindings` returns None)."""
    from adaptive_apex.governance import session_identity as SI
    env = os.environ if env is None else env
    entries = SI.read_registry(sessions_dir)[0] if (event or {}).get("session_id") \
        and not (event or {}).get("session_title") else []
    sid = (event or {}).get("session_id")
    if any(e.session_id == sid and e.name_source == SI.PEER for e in entries):
        entries = SI.vouch(entries, SI.board_bindings([]))
    name, source, generated = SI.declared(event or {}, env, entries)
    if name is None and generated:
        return None, f"generated ({generated})"
    return name, source


# ------------------------------------------------------------------ the record
def record_path(live) -> Path:
    return Path(str(live)) / RECORD_REL


def rows_for(j: Judgement, *, command: str, mode: str, at: str, session: Optional[str],
             session_id: Optional[str], tree: Optional[str], cwd: str, tool: str,
             session_source: str = "") -> List[dict]:
    digest = hashlib.sha256((command or "").encode("utf-8")).hexdigest()
    rows = []
    for k, m in enumerate(j.matches):
        rows.append({"kind": "shell_refusal", "at": at, "on": at[:10], "mode": mode,
                     "rule": m.rule, "clause": CLAUSE, "session": session,
                     "session_id": session_id, "session_source": session_source,
                     "tree": tree, "cwd": cwd, "tool": tool,
                     "target": m.target, "segment": m.segment, "command_sha256": digest,
                     "id": f"{digest[:12]}-{k}"})
    return rows


def append_rows(live, rows: Iterable[dict]) -> List[int]:
    from adaptive_apex.governance import locked_append
    p = record_path(live)
    p.parent.mkdir(parents=True, exist_ok=True)
    return [locked_append.append_line(p, json.dumps(r, sort_keys=True, ensure_ascii=False))
            for r in rows]


#: CL-458 (addendum 996, R-F121-6 RATIFIED): the hook fails open, so each call
#: it could not judge is one row of this kind in the same record. The ladder
#: reads `shell_refusal` rows only, so these count nothing against a session.
HOOK_ERROR_KIND = "shell_hook_error"


def hook_error_row(*, at: str, error: str, tool=None, session_id=None) -> dict:
    """One shell call that ran while the hook was failing: when, which
    exception TYPE, the tool, and the session id. Never the command text and
    never the exception's message, because either can carry the command."""
    return {"kind": HOOK_ERROR_KIND, "at": at, "on": at[:10], "error": str(error)[:80],
            "tool": tool, "session_id": session_id}


def read_hook_errors(live, *, since: str = "") -> List[dict]:
    p = record_path(live)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in _jsonl_rows.lines(text.splitlines()):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") == HOOK_ERROR_KIND and str(r.get("on") or "") >= since:
            out.append(r)
    return out


def read_rows(live) -> List[dict]:
    p = record_path(live)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in _jsonl_rows.lines(text.splitlines()):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") == "shell_refusal":
            out.append(r)
    return out
