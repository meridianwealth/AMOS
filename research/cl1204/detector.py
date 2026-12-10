"""CL-1204 step 1: the candidate credential-read detector, as a research prototype over shell_law's tokenizer.

Not the build. It exists so step 1 can measure, on the estate's own transcripts, what a credential rule on
the command TEXT would catch and what it would wrongly catch. Forms (one per match):

  store_read   a content reader, copier or sender whose file operand is a credential store
  git_store    `git show REV:.env` / `git cat-file -p REV:.env` (a store read from history)
  store_load   `source .env` / `. .env` (loads every credential into the shell)
  var_reveal   a credential variable echoed, printed or fetched by name
  env_dump     the whole environment printed (`env`, `printenv`, `set`, `export -p`, `gci env:`)
  py_store     Python run by the call whose code names a store next to a reader (open, read_text, dotenv)
  tool_read    the Read tool on a store, or Grep with a store as its path
"""
from __future__ import annotations

import os
import re
import sys
from typing import List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from adaptive_apex.governance import shell_law as SL, write_trap as WT  # noqa: E402

_SAFE_SUFFIX = ("example", "sample", "template", "dist", "defaults")
_SECRET_NAME = re.compile(r"(?:KEY|SECRET|TOKEN|PASS|PASSWORD|PASSWD)$")
NAMED_VARS = {"IBKR_USER", "IBKR_PASS", "KRAKEN_API_KEY", "KRAKEN_API_SECRET", "COINBASE_KEY",
              "COINBASE_SECRET", "EODHD_API_KEY", "TELEGRAM_BOT_TOKEN", "ANTHROPIC_API_KEY"}


def is_store(arg: str) -> bool:
    p = str(arg).strip().strip("'\"").replace("\\", "/")
    if ":" in p and not re.match(r"^[A-Za-z]:/", p):
        p = p.split(":", 1)[1]               # REV:path, -Path:x
    parts = [x for x in p.split("/") if x]
    if not parts:
        return False
    base = parts[-1].lower()
    if base == ".env":
        return True
    if base.startswith(".env.") and base[5:] not in _SAFE_SUFFIX:
        return True
    if base in (".credentials.json",):
        return True
    return any(x.lower() == "secrets" for x in parts[:-1])


def secret_var(name: str) -> bool:
    return name in NAMED_VARS or bool(_SECRET_NAME.search(name))


READERS = {"cat", "type", "gc", "get-content", "head", "tail", "less", "more", "bat", "nl", "tac", "sed", "awk",
           "cut", "strings", "xxd", "od", "hexdump", "base64", "certutil", "sort", "uniq", "diff", "cmp", "jq",
           "grep", "egrep", "fgrep", "rg", "findstr", "select-string", "sls", "cp", "copy", "copy-item", "cpi",
           "mv", "move-item", "scp", "rsync", "curl", "wget", "iwr", "invoke-webrequest", "irm",
           "invoke-restmethod", "tee", "dos2unix", "iconv", "openssl", "gpg", "zip", "tar", "7z",
           "compress-archive", "notepad", "code", "vim", "vi", "nano"}
_GREPS = {"grep", "egrep", "fgrep", "rg", "findstr"}
_GREP_VALUE_OPTS = {"-e", "-f", "-m", "-A", "-B", "-C", "--include", "--exclude", "--exclude-dir", "-g",
                    "--glob", "-t", "--type", "--max-count", "--context"}
_VAR_REF = re.compile(r"\$(?:\{)?(?:env:)?([A-Za-z_][A-Za-z0-9_]*)")
_PRINTERS = {"echo", "printf", "write-output", "write-host", "write", "print", "out-host", "out-string"}
_GETVAR = re.compile(r"(?i)GetEnvironmentVariable\(\s*['\"]([A-Za-z_][A-Za-z0-9_]*)")
_PY_READ = re.compile(r"open\(|read_text|read_bytes|dotenv_values|load_dotenv|from_env_file|readlines\(")
_PY_STORE = re.compile(r"""['"]([^'"]*(?:\.env(?:\.[A-Za-z0-9_-]+)?|\.credentials\.json|secrets/[^'"]*))['"]""")


def _grep_files(args: List[str]) -> List[str]:
    """grep's FILE operands: the first positional is the pattern unless -e/-f gave it."""
    pos, skip, pattern_given = [], False, False
    for a in args:
        if skip:
            skip = False
            continue
        if a in _GREP_VALUE_OPTS:
            skip = True
            if a in ("-e", "-f"):
                pattern_given = True
            continue
        if a.startswith("-"):
            continue
        pos.append(a)
    return pos if pattern_given else pos[1:]


def judge_shell(command: str) -> List[Tuple[str, str]]:
    out = []
    for sep, seg in SL._segments(SL._without_bodies(command or "")):
        toks = SL._tokens(seg)
        if toks is None:
            toks = seg.split()
        if len(toks) > 2 and toks[1] in ("=", "+=") and re.match(r"^[A-Za-z_][A-Za-z0-9_:]*$", toks[0]):
            toks = toks[2:]                  # PowerShell `$x = <command>`: the command is what runs
        u = SL.unwrap(toks)
        prog, args = u.prog, u.args
        if prog is None:
            # a bare variable reference as the whole segment (`$env:X` in PowerShell prints it)
            continue
        low = [a.lower() for a in args]
        if prog in READERS:
            files = _grep_files(args) if prog in _GREPS else args
            hit = [a for a in files if not a.startswith("-") or ":" in a]
            if any(is_store(a) for a in hit):
                out.append(("store_read", seg))
                continue
        if prog == "git" and args:
            sub_i = next((i for i, a in enumerate(args) if not a.startswith("-")), None)
            if sub_i is not None and args[sub_i] in ("show", "cat-file", "archive", "diff", "log") and \
                    any(":" in a and is_store(a) for a in args[sub_i + 1:]):
                out.append(("git_store", seg))
                continue
        if prog in ("source", ".") and args and is_store(args[0]):
            out.append(("store_load", seg))
            continue
        if prog in ("printenv",) and args and any(secret_var(a) for a in args):
            out.append(("var_reveal", seg))
            continue
        if prog in _PRINTERS or prog.startswith("$"):
            if any(secret_var(m) for m in _VAR_REF.findall(seg)):
                out.append(("var_reveal", seg))
                continue
        if _GETVAR.search(seg) and any(secret_var(m) for m in _GETVAR.findall(seg)):
            out.append(("var_reveal", seg))
            continue
        if prog in ("env", "printenv") and not [a for a in args if not a.startswith("-")]:
            out.append(("env_dump", seg))
            continue
        if prog == "set" and not args:
            out.append(("env_dump", seg))
            continue
        if prog == "export" and low[:1] == ["-p"]:
            out.append(("env_dump", seg))
            continue
        if prog in ("declare", "typeset") and low[:1] in (["-x"], ["-p"]) and len(args) == 1:
            out.append(("env_dump", seg))
            continue
        if prog in ("get-childitem", "gci", "dir", "ls", "get-item", "gi") and \
                any(a.lower().rstrip("*").rstrip("/") in ("env:", "env:") or a.lower().startswith("env:")
                    for a in args):
            names = [a.split(":", 1)[1].strip("*/") for a in args if a.lower().startswith("env:")]
            if not any(names) or any(secret_var(n) for n in names if n):
                out.append(("env_dump" if not any(names) else "var_reveal", seg))
                continue
    for src, code in WT.shell_python(command or ""):
        stores = [s for s in _PY_STORE.findall(code) if is_store(s)]
        if stores and _PY_READ.search(code):
            out.append(("py_store", code[:200]))
    return out


def judge_call(tool: str, tool_input: dict) -> List[Tuple[str, str]]:
    if tool in ("Bash", "PowerShell"):
        return judge_shell(str(tool_input.get("command") or ""))
    if tool == "Read":
        p = str(tool_input.get("file_path") or "")
        return [("tool_read", p)] if is_store(p) else []
    if tool == "Grep":
        p = str(tool_input.get("path") or "")
        g = str(tool_input.get("glob") or "")
        return [("tool_read", p or g)] if (p and is_store(p)) or (g and is_store(g)) else []
    return []
