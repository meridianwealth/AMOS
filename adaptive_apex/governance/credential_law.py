r"""THE CREDENTIAL RULE — standing rule S11 ("Never log credentials") read off a tool call before it runs.
F121 / CL-1204 (session A5, 2026-12-10). Four-step note `research/R-CL1204-credential-reads-four-steps.md`
(steps 87971bde, 4119d9b5, 26d73579; pre-registration 25ef8208; gate `scripts/mc_cl1204_credential_reads.py`).

THE GAP, NAMED (R3). Every agent session can read every production credential: the shell law carried eight
rules and none for a credential, no settings file carried a deny rule, and the hook judged nothing about `.env`.
Measured on 121,774 tool calls in the estate's transcripts (2026-11-06 to 2026-12-10): 7 direct credential reads,
all deliberate engineering or audit work, none recorded anywhere, and no credential VALUE in any transcript. The
session shells' own environment carries live secrets (`ALPHAVANTAGE_API_KEY`, `CLAUDE_CODE_MESSAGING_TOKEN`), so a
bare `env` is a credential read too.

WHAT IT JUDGES (one `Match` per call, rule `credential_read`; the forms):
  store_read  a reader, copier or sender whose FILE operand is a credential store (`STORE` below)
  git_store   `git show|cat-file|diff REV:<store>`: a store read out of history
  store_load  `source .env` / `. .env`: every credential loaded into the shell
  var_reveal  a credential variable printed or fetched by NAME (`echo $X`, `$env:X`, `printenv X`,
              `[Environment]::GetEnvironmentVariable('X')`, `gci env:X`)
  env_dump    the whole environment printed (`env`, `printenv`, `set`, `gci env:`)
  py_store    Python the call RUNS (`py -c`, a heredoc fed to `py`/`python`, a here-string piped to it) that names
              a store inside a reader's own call (`open(".env")`, `Path(".env").read_text()`, `git show X:.env`)
  tool_read   the Read tool on a store, or Grep whose path or glob is a store

WHAT IT IS NOT, carried with it (research note, section 3: S1 *"isn't a security boundary around the program"*;
S8; S5). It reads the TEXT a model wrote. A script FILE that opens `.env`, a path built by concatenation, or a
program that reads the environment itself walks round it. It stops the mistaken and the naive read and records
every read it sees; against a deliberate injected exfiltration the boundary is OS isolation, PARKED by Hussain
until Stage 1 exits (ledger, dated note under addendum 1179, 2026-11-12).

S11 IN ITS OWN RECORD. A matched segment may carry a value a model typed, so a `Match` here never keeps the
segment: its `segment` is the form and the store or variable NAME, nothing else.

THE ROUTE A REFUSAL NAMES: `adaptive_apex/secret_env.py`, `present()` (names and lengths) and `get()` (a value
to code, never printed). It already exists; nothing here duplicates it.

MODE. `CREDENTIAL_ENFORCE_FROM = None`: REPORT (recorded, never refused) until Hussain answers R-CL1204-1, which
is his act ("which credentials sessions may read", the row's ruling cell). The recommendation is to refuse from
his word. The clock is the hook's, threaded in as `on` (Standing rules, determinism).
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from adaptive_apex.governance import shell_law as SL

RULE = "credential_read"
#: None = report-only. Set to an ISO date only on Hussain's answer to R-CL1204-1.
CREDENTIAL_ENFORCE_FROM: Optional[str] = None

#: `.env.<suffix>` files that hold no credential by convention (templates committed for others to copy).
SAFE_SUFFIXES = ("example", "sample", "template", "dist", "defaults")
#: the estate's credential names, read from `.env`'s NAMES (audit R06, 2026-12-09) and the session environment.
#: The retired venue's pair (its `_KEY` and `_SECRET`) is NOT spelled here: `_SECRET_NAME` below already reads
#: both, and a literal of that venue's name in package code reds tests/test_single_venue_discipline.py
#: (F121 / CL-1395).
NAMED_VARS = frozenset({"IBKR_USER", "IBKR_PASS", "KRAKEN_API_KEY", "KRAKEN_API_SECRET",
                        "EODHD_API_KEY", "TELEGRAM_BOT_TOKEN", "ANTHROPIC_API_KEY",
                        "ALPHAVANTAGE_API_KEY", "ALPHA_VANTAGE_API_KEY", "CLAUDE_CODE_MESSAGING_TOKEN"})
#: any other variable whose NAME ends in a credential word after a prefix (`GITHUB_TOKEN`); a bare `KEY` or
#: `TOKEN`, often a loop variable, is not read as one
_SECRET_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*_(?:KEY|SECRET|TOKEN|PASS|PASSWORD|PASSWD)$",
                          re.I)

READERS = frozenset({
    "cat", "type", "gc", "get-content", "head", "tail", "less", "more", "bat", "nl", "tac", "sed", "awk", "cut",
    "strings", "xxd", "od", "hexdump", "base64", "certutil", "sort", "uniq", "diff", "cmp", "jq", "grep", "egrep",
    "fgrep", "rg", "findstr", "select-string", "sls", "cp", "copy", "copy-item", "cpi", "mv", "move-item", "scp",
    "rsync", "curl", "wget", "iwr", "invoke-webrequest", "irm", "invoke-restmethod", "tee", "dos2unix", "iconv",
    "openssl", "gpg", "zip", "tar", "7z", "compress-archive", "notepad", "code", "vim", "vi", "nano"})
_GREPS = frozenset({"grep", "egrep", "fgrep", "rg", "findstr"})
_GREP_VALUE_OPTS = frozenset({"-e", "-f", "-m", "-A", "-B", "-C", "--include", "--exclude", "--exclude-dir", "-g",
                              "--glob", "-t", "--type", "--max-count", "--context"})
_GIT_READS = frozenset({"show", "cat-file", "diff"})
_LISTS = frozenset({"get-childitem", "gci", "dir", "ls", "get-item", "gi"})

#: printing a variable: a printer anywhere before `$X`, `${X}` or `$env:X` in the same statement
_PRINT_VAR = re.compile(r"(?i)\b(?:echo|printf|write-output|write-host|write|print|out-host|out-string)\b"
                        r"[^;&|\n]*?\$\{?(?:env:)?([A-Za-z_][A-Za-z0-9_]*)")
_GETVAR = re.compile(r"(?i)GetEnvironmentVariable\(\s*['\"]([A-Za-z_][A-Za-z0-9_]*)")
_PY_HEREDOC = re.compile(r"(?i)(?:^|[\s;&|(])(?:py|python[0-9.]*)(?:\.exe)?\b[^<|;&\n]*<<-?\s*(['\"]?)"
                         r"([A-Za-z_][A-Za-z0-9_]*)\1")
_PY_PIPE = re.compile(r"(?i)\|\s*(?:py|python[0-9.]*)(?:\.exe)?\b")
_READ_CALL = re.compile(r"\b(open|read_text|read_bytes|dotenv_values|load_dotenv|from_env_file|readlines)\s*\(")
_PATH_READ = re.compile(r"\bPath\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*\.\s*(?:read_text|read_bytes|open)\b")
_GIT_IN_PY = re.compile(r"""['"](?:show|cat-file)['"]\s*,\s*['"]([^'"]*:[^'"]+)['"]""")
_LITERAL = re.compile(r"""['"]([^'"\n]{1,260})['"]""")
#: a filter after `env |` can show a credential when its pattern names a credential word
_SECRET_WORD = re.compile(r"(?i)KEY|SECRET|TOKEN|PASS|CRED|AUTH")
#: `cat > PATH <<TAG`: a heredoc written to a file (group 2 the path, group 4 the tag)
_WRITE_HEREDOC = re.compile(r"""(?:^|[\s;&|(])cat\s*>\s*(['"]?)([^\s'"<>|;&]+)\1\s*<<-?\s*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\3""")


def is_store(arg: str) -> bool:
    """Whether a path names a credential store: `.env`, `.env.<x>` other than a template, `.credentials.json`,
    or anything under a folder named `secrets`. A `REV:path` or `@path` operand is read as its path."""
    p = str(arg or "").strip().strip("'\"")
    if "=@" in p:
        p = p.split("=@", 1)[1]                       # curl -F name=@file
    p = p.lstrip("@").replace("\\", "/")
    if ":" in p and not re.match(r"^[A-Za-z]:/", p):
        p = p.split(":", 1)[1]
    parts = [x for x in p.split("/") if x]
    if not parts:
        return False
    base = parts[-1].lower()
    if base == ".env" or base == ".credentials.json":
        return True
    if base.startswith(".env.") and base[5:] not in SAFE_SUFFIXES:
        return True
    return any(x.lower() == "secrets" for x in parts[:-1])


def secret_var(name: str) -> bool:
    return name.upper() in NAMED_VARS or bool(_SECRET_NAME.match(name))


#: a value shorter than this is not scrubbed from text (`alerts/content.py` MIN_SECRET_LEN, same reason: a
#: one-character "secret" would rewrite every report); the variable is still withheld whatever its length
SCRUB_MIN_LEN = 6


def withhold(environ) -> List[str]:
    """F121 / CL-1387: remove every credential-named variable (`secret_var`) from `environ` IN PLACE and return
    their non-empty VALUES, for in-memory comparison only, never written or logged (S11).

    The test process holds no credential, so no child it starts inherits one and no traceback that prints an
    `env=` argument can show one (CWE-526: *"remove it entirely"*). Names only are kept by the caller."""
    vals: List[str] = []
    for k in [k for k in list(environ) if secret_var(k)]:
        v = environ.pop(k, None)
        if v and len(v) >= SCRUB_MIN_LEN:
            vals.append(v)
    return vals


def _m(form: str, what: str) -> SL.Match:
    """A match that keeps the form and the NAME only, never the segment (S11)."""
    return SL.Match(RULE, f"{form}:{what}"[:SL.SEGMENT_CHARS], what)


def _grep_files(args: List[str]) -> List[str]:
    """grep's FILE operands: the first positional is the pattern unless `-e` or `-f` gave it."""
    pos, skip, given = [], False, False
    for a in args:
        if skip:
            skip = False
            continue
        if a in _GREP_VALUE_OPTS:
            skip = True
            given = given or a in ("-e", "-f")
            continue
        if a.startswith("-"):
            continue
        pos.append(a)
    return pos if given else pos[1:]


def _filtered(nxt: Optional[List[str]]) -> bool:
    """Whether the command an `env` dump is piped into shows no credential: names only (`cut -d= -f1`), or a
    grep whose pattern names no credential word (`env | grep -i "^GIT_"`). Measured on the replay: 17 such
    filtered dumps, reading GIT_, AMOS or SANDBOX variables (the note's results section)."""
    if not nxt:
        return False
    u = SL.unwrap(nxt)
    flat = " ".join(u.args).replace(" ", "")
    if u.prog == "cut" and "-d=" in flat and ("-f1" in flat) and "-f1-" not in flat:
        return True
    if u.prog == "wc":                                # a count, never a value
        return True
    if u.prog in _GREPS or u.prog in ("select-string", "sls"):
        pats = [a for a in u.args if not a.startswith("-")][:1]
        return bool(pats) and not _SECRET_WORD.search(pats[0]) and \
            not any(n in pats[0].upper() for n in NAMED_VARS)
    return False


def _segment(toks: List[str], nxt: Optional[List[str]] = None) -> Optional[SL.Match]:
    if not toks:
        return None
    first = SL._base(toks[0])
    if first.startswith("env:") and secret_var(first[4:]):
        return _m("var_reveal", toks[0][4:])          # PowerShell: a bare `$env:X` statement prints X
    if first in ("env", "printenv") and not [a for a in toks[1:] if not a.startswith("-")]:
        if _filtered(nxt):
            return None
        return _m("env_dump", "environment")          # `env` with no command runs nothing: it prints
    if toks == ["set"]:
        return _m("env_dump", "environment")
    u = SL.unwrap(toks)
    prog, args = u.prog, u.args
    if prog is None:
        return None
    low = [a.lower() for a in args]
    if prog in READERS:
        files = _grep_files(args) if prog in _GREPS else [a for a in args if not a.startswith("-")]
        for a in files:
            if is_store(a):
                return _m("store_read", a.replace("\\", "/").rsplit("/", 1)[-1])
    if prog == "git":
        _where, sub, rest = SL._git_parts(args, ".")
        if sub in _GIT_READS:
            for a in rest:
                if ":" in a and not re.match(r"^[A-Za-z]:[\\/]", a) and is_store(a):
                    return _m("git_store", a.split(":", 1)[1])
    if prog in ("source", ".") and args and is_store(args[0]):
        return _m("store_load", args[0].replace("\\", "/").rsplit("/", 1)[-1])
    if prog == "printenv":
        for a in args:
            if secret_var(a):
                return _m("var_reveal", a)
    if prog in ("export", "declare", "typeset") and low in (["-p"], ["-x"]):
        return _m("env_dump", "environment")
    if prog in _LISTS:
        for a in args:
            if a.lower().startswith("env:"):
                name = a[4:].strip("*/\\")
                if not name:
                    return _m("env_dump", "environment")
                if secret_var(name):
                    return _m("var_reveal", name)
    return None


def _call_args(code: str, start: int) -> str:
    """The text inside the parentheses opened at `start - 1`, up to 400 characters."""
    depth, i = 1, start
    while i < len(code) and depth and i - start < 400:
        depth += {"(": 1, ")": -1}.get(code[i], 0)
        i += 1
    return code[start:i - 1] if depth == 0 else code[start:i]


def python_reads(code: str) -> List[str]:
    """The stores Python code reads: a store literal inside a reader's own call, `Path(<store>).read_text()`,
    or `git show REV:<store>` in a subprocess list. A store named elsewhere (an exclusion list, a message) is
    not a read."""
    found = []
    for m in _READ_CALL.finditer(code):
        found += [s for s in _LITERAL.findall(_call_args(code, m.end())) if is_store(s)]
    for m in _PATH_READ.finditer(code):
        found += [s for s in _LITERAL.findall(m.group(1)) if is_store(s)]
    found += [s.split(":", 1)[1] for s in _GIT_IN_PY.findall(code) if is_store(s)]
    return found


def _python_run(command: str) -> List[str]:
    """The Python a shell command RUNS: `-c` arguments, heredocs whose line runs `py`/`python`, and PowerShell
    here-strings piped into it. A heredoc written to a file (`cat > x.py <<EOF`) is data, not run."""
    from adaptive_apex.governance import write_trap as WT
    out = [text for kind, text in WT.shell_python(command) if kind == "-c"]
    # a heredoc written to a file that the SAME command then runs with Python (`cat > x.py <<EOF ... EOF; py x.py`)
    run_later = set()
    for m in _WRITE_HEREDOC.finditer(command):
        base = m.group(2).replace("\\", "/").rsplit("/", 1)[-1]
        if re.search(r"(?i)(?:^|[\s;&|(])(?:py|python[0-9.]*)(?:\.exe)?\b[^\n;&|]*" + re.escape(base),
                     command[m.end():]):
            run_later.add(m.group(4))
    lines = command.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        tags = [m.group(2) for m in _PY_HEREDOC.finditer(line)]
        tags += [m.group(4) for m in _WRITE_HEREDOC.finditer(line) if m.group(4) in run_later]
        i += 1
        for tag in tags:
            body = []
            while i < len(lines) and lines[i].strip() != tag:
                body.append(lines[i])
                i += 1
            i += 1
            out.append("\n".join(body))
        if not tags and SL._HERESTRING.search(line):
            body, j = [], i
            while j < len(lines) and not lines[j].lstrip().startswith(("'@", '"@')):
                body.append(lines[j])
                j += 1
            if j < len(lines) and _PY_PIPE.search(lines[j]):
                out.append("\n".join(body))
            i = j + 1
    return out


def judge_shell(command: str) -> List[SL.Match]:
    """At most one credential match for a shell command: the first form found, in reading order."""
    text = command or ""
    segs = SL._segments(SL._without_bodies(text))
    toks_all = []
    for _sep, seg in segs:
        toks = SL._tokens(seg)
        toks_all.append(SL.assignment_free(toks if toks is not None else seg.split()))
    for k, toks in enumerate(toks_all):
        nxt = toks_all[k + 1] if k + 1 < len(segs) and segs[k + 1][0] == "|" else None
        if toks in (["set"], ["env"], ["printenv"]) and (segs[k][0] == "(" or
                                                          (k + 1 < len(segs) and segs[k + 1][0] == "(")):
            continue                                  # `sorted(set(x))`: Python text the segmenter cut at `(`
        m = _segment(toks, nxt)
        if m:
            return [m]
    outer = SL._without_bodies(text)
    for name in _PRINT_VAR.findall(outer) + _GETVAR.findall(outer):
        if secret_var(name):
            return [_m("var_reveal", name)]
    for code in _python_run(text):
        stores = python_reads(code)
        if stores:
            return [_m("py_store", stores[0].replace("\\", "/").rsplit("/", 1)[-1])]
    return []


def judge_call(tool: str, tool_input: dict) -> List[SL.Match]:
    """The credential matches of one tool call. Shell tools by their command; Read by its file; Grep by its
    path or glob. Any other tool: none."""
    inp = tool_input if isinstance(tool_input, dict) else {}
    if tool in ("Bash", "PowerShell"):
        return judge_shell(str(inp.get("command") or ""))
    if tool == "Read":
        p = str(inp.get("file_path") or "")
        return [_m("tool_read", p.replace("\\", "/").rsplit("/", 1)[-1])] if is_store(p) else []
    if tool == "Grep":
        for key in ("path", "glob"):
            p = str(inp.get(key) or "")
            if p and is_store(p):
                return [_m("tool_read", p.replace("\\", "/").rsplit("/", 1)[-1])]
    return []


def mode_on(on: str, enforce_from: Optional[str] = None) -> str:
    """REFUSE from the enforcement date, REPORT before it and while none is set."""
    when = CREDENTIAL_ENFORCE_FROM if enforce_from is None else enforce_from
    return SL.REFUSE if when is not None and on >= when else SL.REPORT
