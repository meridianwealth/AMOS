"""THE WRITE-BEFORE-READ TRAP — refused at the tool call (F150 / CL-620).

    open(p, "w").write(f(open(p).read()))

opens `p` for WRITING, which truncates it to nothing, and only THEN evaluates
the argument, which reads the now-empty file. The file is destroyed every time,
whatever `f` does. A `with open(p, "w")` block that reads `p` inside it does
the same. It ran three times in five days in this estate (2026-11-06
`id_registry.py`; 2026-11-10 09:50 and 11:15 the vault register, the second
losing every peer's uncommitted edit since 09:58 — ledger addenda 1097, 1111,
1112), each time with the trap already named in the session's own memory note.
A note did not stop it; a refusal before the code runs does.

WHAT IS READ, and why it is not a text pattern. A regex over the command text
caught the three incidents and also five calls that only QUOTED the trap: a fix
script holding it in a string, a memory note, an addendum, a fault row
(`research/R-CLAUDE-CODE-FEATURES-2026-11-10.md` section 9, T2). Here the
Python a call will run is PARSED, and the trap is a property of the syntax
tree: a call `open(X, <write mode>).write(...)` whose arguments read X, or a
`with` that opens X for writing and reads X in its items or body. A form inside
a string or a comment is not a call and is never seen. Where a fragment does
not parse (an Edit's `new_string` is often a piece of a function), it is
re-parsed dedented, then read token by token with every string and comment
removed — so a quotation is still invisible.

WHERE THE PYTHON IS: a Write or Edit of a `.py` file (its content or new
string: one incident was a script written by the Write tool and run five
seconds later); in a shell command, every heredoc and PowerShell here-string
body and every `python -c` / `py -c` argument. A body that is not Python (a
markdown note, a JSON row) does not parse and does not tokenize to the form.

THE LIMIT, carried with the rule: only the STRICT form is refused — the same
path expression, written the same way, opened for write and read in one
statement or one `with`. `open(p, "w").write(build())`, where `build` reads
`p` somewhere else, cannot be told from a harmless write by any reading of the
text (it occurs 902 times in the transcripts), and neither can an alias
(`q = p`). The backstop for those is the watcher (`shared_watch`, CL-621),
which snapshots the shared records on every change. Pure: no clock, no I/O.
"""
from __future__ import annotations

import ast
import io
import re
import shlex
import textwrap
import tokenize
import warnings
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

#: What a refusal names, cut to this length (the record keeps no whole command;
#: Standing rules, "Never log credentials"). Chosen a priori: every incident's
#: offending line is under 160 characters.
SNIPPET_CHARS = 200


@dataclass(frozen=True)
class Trap:
    form: str          # "call" (open(X,'w').write(..read X..)) or "with"
    path: str          # the path expression, as written
    line: int          # 1-based line inside the source it was found in
    source: str        # where the source came from: "write", "edit", "heredoc", "-c", "here-string"
    snippet: str       # the offending line, cut


# ------------------------------------------------------------------ the tree
def _unwrap(node: ast.AST) -> ast.AST:
    """`Path(X)` / `pathlib.Path(X)` reads as X, so `Path(p).read_text()` and
    `open(p, "w")` name one file."""
    while (isinstance(node, ast.Call) and len(node.args) == 1 and not node.keywords
           and _name(node.func) in ("Path", "pathlib.Path", "PurePath")):
        node = node.args[0]
    return node


def _name(func: ast.AST) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        inner = _name(func.value)
        return f"{inner}.{func.attr}" if inner else func.attr
    return ""


def _key(node: ast.AST) -> str:
    return ast.dump(_unwrap(node), annotate_fields=False, include_attributes=False)


def _mode(call: ast.Call, pos: int) -> Optional[str]:
    """The literal mode of an open call, or None when absent or not a literal."""
    m = None
    if len(call.args) > pos:
        m = call.args[pos]
    for kw in call.keywords:
        if kw.arg == "mode":
            m = kw.value
    if m is None:
        return "r"
    if isinstance(m, ast.Constant) and isinstance(m.value, str):
        return m.value
    return None


def _opened(call: ast.AST) -> Optional[Tuple[str, Optional[str], ast.AST]]:
    """(path key, mode, path node) when `call` opens a file: `open(X, m)`,
    `io.open`/`codecs.open(X, m)`, or `X.open(m)` on a Path."""
    if not isinstance(call, ast.Call):
        return None
    n = _name(call.func)
    if n in ("open", "io.open", "codecs.open", "builtins.open") and call.args:
        return _key(call.args[0]), _mode(call, 1), call.args[0]
    if isinstance(call.func, ast.Attribute) and call.func.attr == "open" and n not in (
            "os.open", "gzip.open", "bz2.open", "lzma.open", "tarfile.open", "zipfile.open"):
        recv = call.func.value
        if isinstance(recv, ast.Name) and recv.id in ("os", "io", "codecs", "builtins"):
            return None
        return _key(recv), _mode(call, 0), recv
    return None


def _truncates(mode: Optional[str]) -> bool:
    """A literal mode that truncates on open: any mode carrying "w". A mode
    that is not a literal is not read as truncating (strict form only)."""
    return mode is not None and "w" in mode


def _reads(tree: ast.AST, key: str) -> bool:
    """Whether `tree` reads the file named by `key`: an open of it that does
    not truncate, or `.read_text()` / `.read_bytes()` on it."""
    for node in ast.walk(tree):
        o = _opened(node)
        if o is not None and o[0] == key and not _truncates(o[1]):
            return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("read_text", "read_bytes")
                and _key(node.func.value) == key):
            return True
    return False


def _line_of(src: str, n: int) -> str:
    lines = src.splitlines()
    return lines[n - 1].strip()[:SNIPPET_CHARS] if 0 < n <= len(lines) else ""


def scan_tree(tree: ast.AST, src: str, source: str) -> List[Trap]:
    out: List[Trap] = []
    for node in ast.walk(tree):
        # open(X, "w").write(... reads X ...)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("write", "writelines")):
            o = _opened(node.func.value)
            if o is not None and _truncates(o[1]):
                args = ast.Module(body=[ast.Expr(a) for a in node.args]
                                  + [ast.Expr(k.value) for k in node.keywords], type_ignores=[])
                if _reads(args, o[0]):
                    out.append(Trap("call", ast.unparse(o[2])[:80], node.lineno, source,
                                    _line_of(src, node.lineno)))
        # with open(X, "w") ...: (reads X in another item or the body)
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for k, item in enumerate(node.items):
                o = _opened(item.context_expr)
                if o is None or not _truncates(o[1]):
                    continue
                others = [it.context_expr for j, it in enumerate(node.items) if j != k]
                scope = ast.Module(body=[ast.Expr(e) for e in others] + list(node.body),
                                   type_ignores=[])
                if _reads(scope, o[0]):
                    out.append(Trap("with", ast.unparse(o[2])[:80], node.lineno, source,
                                    _line_of(src, node.lineno)))
    return out


# ------------------------------------------------------------------ fragments
_CALL_FORM = re.compile(
    r"open\(\s*(?P<x>[A-Za-z_][\w.]*(?:\([^()]*\))?)\s*,\s*(?:mode\s*=\s*)?(?P<q>['\"])(?P<m>[wbt+]+)(?P=q)[^()]*\)"
    r"\s*\.\s*write(?:lines)?\s*\((?P<rest>.*)$")


def _code_only(src: str) -> Optional[str]:
    """The source with every string literal blanked to `""` (a mode literal is
    kept, it carries no parentheses) and every comment removed, line structure
    kept. None when it does not tokenize: then it is not Python."""
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    lines = src.splitlines(keepends=True)
    out = [list(l) for l in lines]
    blank_kinds = {tokenize.STRING, tokenize.COMMENT}
    fs = getattr(tokenize, "FSTRING_MIDDLE", None)
    ts = getattr(tokenize, "TSTRING_MIDDLE", None)
    for t in toks:
        keep = t.type == tokenize.STRING and re.fullmatch(r"[rbuRBU]?['\"][wbtrax+]{1,3}['\"]", t.string)
        if (t.type in blank_kinds and not keep) or t.type in (fs, ts):
            (r0, c0), (r1, c1) = t.start, t.end
            for r in range(r0, r1 + 1):
                row = out[r - 1] if r - 1 < len(out) else []
                a = c0 if r == r0 else 0
                b = c1 if r == r1 else len(row)
                for c in range(a, min(b, len(row))):
                    if row[c] not in "\r\n":
                        row[c] = " "
            if t.type == tokenize.STRING and r0 == r1:
                out[r0 - 1][c0:c0 + 2] = list('""')
    return "".join("".join(l) for l in out)


def _scan_fragment(src: str, source: str) -> List[Trap]:
    """The strict CALL form on a fragment that will not parse, read on the
    code-only text one line at a time. The `with` form needs the tree."""
    code = _code_only(src)
    if code is None:
        return []
    out = []
    for n, line in enumerate(code.splitlines(), 1):
        m = _CALL_FORM.search(line)
        if not m or not _truncates(m.group("m")):
            continue
        x, rest = re.escape(m.group("x")), m.group("rest")
        opens_to_read = (re.search(r"open\(\s*" + x + r"\s*[,)]", rest)
                         and not re.search(r"open\(\s*" + x + r"\s*,\s*(?:mode\s*=\s*)?['\"][wa]", rest))
        if opens_to_read or re.search(x + r"\s*\)?\s*\.\s*read_(?:text|bytes)\s*\(", rest):
            out.append(Trap("call", m.group("x")[:80], n, source, _line_of(src, n)))
    return out


def _parse(text: str) -> Optional[ast.AST]:
    try:
        with warnings.catch_warnings():     # a body with a stray escape warns; it is data
            warnings.simplefilter("ignore")
            return ast.parse(text)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return None


def scan_python(src: str, source: str, *, fragment: bool = False) -> List[Trap]:
    """Every strict trap in one piece of Python source.

    A WHOLE program (a heredoc, a `-c` argument, a Write) is judged by its
    syntax tree alone: Python compiles a whole script before it runs a line,
    so source that does not parse never runs, and a markdown note or a JSON
    row quoting the trap is never refused. Only a `fragment` (an Edit's new
    string that cannot be placed in its file) falls back to the code-only
    line reading."""
    if not src or "open" not in src:
        return []
    tree = _parse(src)
    if tree is not None:
        return scan_tree(tree, src, source)
    if not fragment:
        return []
    ded = textwrap.dedent(src)
    tree = _parse(ded)
    if tree is not None:
        return scan_tree(tree, ded, source)
    return _scan_fragment(ded, source)


def scan_edit(old_text: Optional[str], old_string: str, new_string: str, *,
              replace_all: bool = False) -> List[Trap]:
    """The traps an Edit would leave IN ITS OWN NEW TEXT, read on the whole
    file as it will be after the edit (`old_text` is the file now, supplied
    by the caller: this module reads nothing). A trap elsewhere in the file is
    not this edit's. When the file cannot be read, the edit cannot be placed,
    or the result does not parse, the new string is read as a fragment."""
    if not new_string or "open" not in new_string:
        return []
    if old_text is not None and old_string and old_string in old_text:
        at = old_text.index(old_string)
        after = (old_text.replace(old_string, new_string) if replace_all
                 else old_text[:at] + new_string + old_text[at + len(old_string):])
        tree = _parse(after)
        if tree is not None:
            first = after[:at].count("\n") + 1
            spans = [(first, first + new_string.count("\n"))]
            if replace_all:
                spans, pos = [], 0
                while True:
                    k = after.find(new_string, pos)
                    if k < 0:
                        break
                    s = after[:k].count("\n") + 1
                    spans.append((s, s + new_string.count("\n")))
                    pos = k + max(len(new_string), 1)
            return [t for t in scan_tree(tree, after, "edit")
                    if any(a <= t.line <= b for a, b in spans)]
    return scan_python(new_string, "edit", fragment=True)


# ------------------------------------------------------------------ the shell
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_HERESTRING_OPEN = re.compile(r"@(['\"])\s*$")
_PY = re.compile(r"^(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?$", re.I)


def shell_python(command: str) -> List[Tuple[str, str]]:
    """(source kind, Python text) for every piece of a shell command that may
    run as Python: heredoc bodies, PowerShell here-strings, `-c` arguments.
    A body that is not Python is returned too and simply finds nothing."""
    out: List[Tuple[str, str]] = []
    lines = (command or "").split("\n")
    i, outer = 0, []
    while i < len(lines):
        line = lines[i]
        outer.append(line)
        tags = [m.group(2) for m in _HEREDOC.finditer(line)]
        hs = _HERESTRING_OPEN.search(line)
        i += 1
        for tag in tags:
            body = []
            while i < len(lines) and lines[i].strip() != tag:
                body.append(lines[i])
                i += 1
            i += 1
            out.append(("heredoc", "\n".join(body)))
        if hs and not tags:
            close = hs.group(1) + "@"
            body = []
            while i < len(lines) and not lines[i].lstrip().startswith(close):
                body.append(lines[i])
                i += 1
            i += 1
            out.append(("here-string", "\n".join(body)))
    from adaptive_apex.governance.shell_law import _segments   # quote-aware, the law's own
    for _sep, seg in _segments("\n".join(outer)):
        try:
            toks = shlex.split(seg, posix=True)
        except ValueError:
            continue
        for k, t in enumerate(toks):
            base = t.replace("\\", "/").rsplit("/", 1)[-1]
            if _PY.match(base):
                rest = toks[k + 1:]
                for j, a in enumerate(rest[:-1]):
                    if a == "-c":
                        out.append(("-c", rest[j + 1]))
                        break
                break
    return out


def scan_call(tool: str, tool_input: dict, *,
              read_file: Optional[Callable[[str], Optional[str]]] = None) -> List[Trap]:
    """Every strict trap a tool call would run. Write and Edit are read only
    for a `.py` path; Bash and PowerShell for the Python inside the command.
    `read_file(path)` returns an Edit's file as it is now, or None; the hook
    supplies it, so this module stays free of I/O."""
    tool_input = tool_input or {}
    if tool in ("Write", "Edit", "MultiEdit"):
        path = str(tool_input.get("file_path") or "")
        if not path.lower().endswith((".py", ".pyw")):
            return []
        if tool == "Write":
            return scan_python(str(tool_input.get("content") or ""), "write")
        edits = ([tool_input] if tool == "Edit" else list(tool_input.get("edits") or []))
        text = read_file(path) if read_file is not None else None
        out: List[Trap] = []
        for e in edits:                      # MultiEdit applies in order: carry the text
            old, new = str(e.get("old_string") or ""), str(e.get("new_string") or "")
            out.extend(scan_edit(text, old, new, replace_all=bool(e.get("replace_all"))))
            if text is not None and old and old in text:
                text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
            else:
                text = None
        return out
    if tool in ("Bash", "PowerShell"):
        return [t for kind, src in shell_python(str(tool_input.get("command") or ""))
                for t in scan_python(src, kind)]
    return []
