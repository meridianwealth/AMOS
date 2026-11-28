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

*Dated correction, 2026-11-13 (F150 / CL-708, session A2):* "neither can an
alias (`q = p`)" was too wide. It joined two kinds the text tells apart.
`build()` reading `p` elsewhere is still unaddressable. But a name whose value
the text DETERMINES can be resolved: a name with one binding site in the whole
source, bound to a pure path expression, or the target of a `for` over a
literal sequence of pairs, resolved per element. On 2026-11-13 at 15:23 the
vault register was emptied by `for src, dst in ((h, m), (wc, wc)):
open(dst, "wb").write(f(open(src, "rb").read()))`, which this module passed
until then. Those names are now resolved (`_environments`), and a trap is one
found under any resolution. Still NOT read: a name bound more than once, a
function's parameters (`def f(s, d)` called as `f(p, p)`), pairs built by a
call (`zip`, a comprehension), and a list mutated after it was written. Replay
over 56,921 transcript calls gives one new refusal, the incident itself, and
no new false refusal (`research/R-CL708-write-trap-alias.md`).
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


def _key(node: ast.AST, env: Optional[dict] = None) -> str:
    node = _unwrap(node)
    if env:
        node = _unwrap(_substitute(node, env))
    return ast.dump(node, annotate_fields=False, include_attributes=False)


# ------------------------------------------------------------------ names (CL-708)
# Two names bound to ONE path are one file. On 2026-11-13 at 15:23 the vault
# register was emptied by
#     for src, dst in ((h, m), (wc, wc)):
#         open(dst, "wb").write(f(open(src, "rb").read()))
# which the path-as-written key read as two files (`dst`, `src`). A name is
# resolved only where the text DETERMINES its value: it has exactly one binding
# site in the whole source, and that site is either `name = <pure expr>` /
# `a, b = <pure>, <pure>`, or the target of a `for` over a literal sequence of
# literal tuples (resolved PER ELEMENT, so `src` and `dst` stay paired: the
# element (h, m) is two files, the element (wc, wc) is one). A pure expression
# is built of names, constants, attributes, subscripts, operators, f-strings
# and the path builders below; it calls nothing else, so `a = f(); b = f()`
# never makes `a` and `b` one file. Anything else stays unresolved, and the
# path is compared as written, exactly as before.

#: Calls a pure path expression may contain: each returns the same path for
#: the same arguments. Chosen a priori from the path builders the transcripts
#: show (`research/R-CL708-write-trap-alias.md`).
_PURE_CALLS = frozenset({
    "Path", "pathlib.Path", "PurePath", "pathlib.PurePath", "str", "os.fspath",
    "os.path.join", "os.path.abspath", "os.path.normpath", "os.path.realpath",
    "os.path.expanduser", "os.path.expandvars",
})
#: The most loop environments read per source (the product over nested literal
#: loops). Beyond it each loop is read alone. Chosen a priori: the incident had
#: one loop of two elements.
_MAX_ENVS = 256
_MAX_DEPTH = 8          # q = p, p = r, ... resolved this many steps at most
#: Methods that change a container in place: a list of pairs built and then
#: appended to is not the literal it was assigned. Paths and strings are
#: immutable, so `src.read_text()` leaves `src` resolvable.
_MUTATORS = frozenset({"append", "extend", "insert", "pop", "remove", "clear", "update",
                       "setdefault", "add", "discard", "sort", "reverse", "popitem",
                       "__setitem__", "__delitem__"})


def _pure(node: ast.AST) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            if _name(n.func) not in _PURE_CALLS:
                return False
        elif isinstance(n, (ast.Lambda, ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom,
                            ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
                            ast.Starred)):
            return False
    return True


def _bindings(tree: ast.AST) -> Tuple[dict, set]:
    """(name -> number of binding sites, names whose attributes or items are
    assigned). Every way Python binds a name is counted, so a name rebound
    anywhere is never resolved."""
    count: dict = {}
    mutated: set = set()

    def bump(n: str) -> None:
        count[n] = count.get(n, 0) + 1

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            bump(node.id)
        elif isinstance(node, ast.arg):
            bump(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bump(node.name)
        elif isinstance(node, ast.alias):
            bump((node.asname or node.name).split(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bump(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            for n in node.names:
                bump(n)
                bump(n)                      # bound from outside: never resolved
        elif type(node).__name__ in ("MatchAs", "MatchStar") and getattr(node, "name", None):
            bump(node.name)
        elif type(node).__name__ == "MatchMapping" and getattr(node, "rest", None):
            bump(node.rest)
        elif isinstance(node, (ast.Attribute, ast.Subscript)) and isinstance(
                node.ctx, (ast.Store, ast.Del)):
            base = node.value
            while isinstance(base, (ast.Attribute, ast.Subscript)):
                base = base.value
            if isinstance(base, ast.Name):
                mutated.add(base.id)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            base = node.func.value           # p.append(...), d.update(...): not a fixed value
            while isinstance(base, (ast.Attribute, ast.Subscript)):
                base = base.value
            if isinstance(base, ast.Name) and node.func.attr in _MUTATORS:
                mutated.add(base.id)
    return count, mutated


def _fixed(node: ast.AST, once: set) -> bool:
    """A pure expression every name of which is bound at most once and never
    mutated (a name bound nowhere in the source is a fixed input)."""
    return _pure(node) and all(n.id in once for n in ast.walk(node) if isinstance(n, ast.Name))


def _seq(node: ast.AST) -> Optional[list]:
    return list(node.elts) if isinstance(node, (ast.Tuple, ast.List, ast.Set)) else None


def _environments(tree: ast.AST) -> List[dict]:
    """Every assignment of determined values to names the text allows: one
    dict per combination of literal-loop elements, each carrying the fixed
    single assignments. Always at least one (possibly empty) environment."""
    count, mutated = _bindings(tree)
    unbound_or_once = {n for n, c in count.items() if c == 1 and n not in mutated}
    # names never bound in the source and never mutated are fixed inputs too
    every = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    once = unbound_or_once | {n for n in every if n not in count and n not in mutated}

    fixed: dict = {}
    loops: List[List[dict]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            t, v = node.targets[0], node.value
            if isinstance(t, ast.Name) and t.id in unbound_or_once and _fixed(v, once):
                fixed[t.id] = v
            elif isinstance(t, (ast.Tuple, ast.List)) and _seq(v) is not None:
                vs = _seq(v)
                if len(vs) == len(t.elts):
                    for tn, vn in zip(t.elts, vs):
                        if (isinstance(tn, ast.Name) and tn.id in unbound_or_once
                                and _fixed(vn, once)):
                            fixed[tn.id] = vn
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            if (isinstance(node.target, ast.Name) and node.target.id in unbound_or_once
                    and _fixed(node.value, once)):
                fixed[node.target.id] = node.value
    for node in ast.walk(tree):
        if not isinstance(node, (ast.For, ast.AsyncFor)):
            continue
        it = node.iter
        if isinstance(it, ast.Name) and it.id in fixed:
            it = fixed[it.id]                # pairs = (...); for a, b in pairs:
        elems = _seq(it)
        if not elems:
            continue
        t = node.target
        names = ([t] if isinstance(t, ast.Name) else
                 list(t.elts) if isinstance(t, (ast.Tuple, ast.List)) else [])
        if not names or not all(isinstance(n, ast.Name) and n.id in unbound_or_once
                                for n in names):
            continue
        choices: List[dict] = []
        for e in elems:
            if isinstance(t, ast.Name):
                if _fixed(e, once):
                    choices.append({t.id: e})
                continue
            parts = _seq(e)
            if parts is None or len(parts) != len(names):
                continue
            choices.append({n.id: p for n, p in zip(names, parts) if _fixed(p, once)})
        if choices:
            loops.append(choices)
    envs: List[dict] = [dict(fixed)]
    total = 1
    for c in loops:
        total *= len(c)
    if total <= _MAX_ENVS:
        for c in loops:
            envs = [{**e, **ch} for e in envs for ch in c]
    else:
        envs = [dict(fixed)] + [{**fixed, **ch} for c in loops for ch in c]
    return envs


class _Sub(ast.NodeTransformer):
    def __init__(self, env: dict):
        self.env = env

    def visit_Name(self, node: ast.Name) -> ast.AST:
        v = self.env.get(node.id)
        return v if v is not None and isinstance(node.ctx, ast.Load) else node


def _substitute(node: ast.AST, env: dict) -> ast.AST:
    import copy
    cur = copy.deepcopy(node)
    for _ in range(_MAX_DEPTH):
        before = ast.dump(cur)
        cur = _Sub(env).visit(copy.deepcopy(cur))
        if ast.dump(cur) == before:
            break
    return cur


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


def _opened(call: ast.AST, env: Optional[dict] = None
            ) -> Optional[Tuple[str, Optional[str], ast.AST]]:
    """(path key, mode, path node) when `call` opens a file: `open(X, m)`,
    `io.open`/`codecs.open(X, m)`, or `X.open(m)` on a Path. The key is read
    under `env` (CL-708): names the text determines are replaced by their value."""
    if not isinstance(call, ast.Call):
        return None
    n = _name(call.func)
    if n in ("open", "io.open", "codecs.open", "builtins.open") and call.args:
        return _key(call.args[0], env), _mode(call, 1), call.args[0]
    if isinstance(call.func, ast.Attribute) and call.func.attr == "open" and n not in (
            "os.open", "gzip.open", "bz2.open", "lzma.open", "tarfile.open", "zipfile.open"):
        recv = call.func.value
        if isinstance(recv, ast.Name) and recv.id in ("os", "io", "codecs", "builtins"):
            return None
        return _key(recv, env), _mode(call, 0), recv
    return None


def _truncates(mode: Optional[str]) -> bool:
    """A literal mode that truncates on open: any mode carrying "w". A mode
    that is not a literal is not read as truncating (strict form only)."""
    return mode is not None and "w" in mode


def _reads(tree: ast.AST, key: str, env: Optional[dict] = None) -> bool:
    """Whether `tree` reads the file named by `key`: an open of it that does
    not truncate, or `.read_text()` / `.read_bytes()` on it, both read under
    the same `env` as `key`."""
    for node in ast.walk(tree):
        o = _opened(node, env)
        if o is not None and o[0] == key and not _truncates(o[1]):
            return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("read_text", "read_bytes")
                and _key(node.func.value, env) == key):
            return True
    return False


def _line_of(src: str, n: int) -> str:
    lines = src.splitlines()
    return lines[n - 1].strip()[:SNIPPET_CHARS] if 0 < n <= len(lines) else ""


def scan_tree(tree: ast.AST, src: str, source: str) -> List[Trap]:
    """Every strict trap in a syntax tree. A write and a read name one file
    when their path expressions are equal as written, OR equal once the names
    the text determines are resolved (CL-708, `_environments`): a trap is one
    found under ANY environment, the written form being the empty one."""
    envs = _environments(tree)

    def any_env(test: Callable[[Optional[dict]], bool]) -> bool:
        return test(None) or any(test(e) for e in envs if e)

    out: List[Trap] = []
    for node in ast.walk(tree):
        # open(X, "w").write(... reads X ...)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("write", "writelines")):
            o = _opened(node.func.value)
            if o is not None and _truncates(o[1]):
                args = ast.Module(body=[ast.Expr(a) for a in node.args]
                                  + [ast.Expr(k.value) for k in node.keywords], type_ignores=[])
                if any_env(lambda e: _reads(args, _opened(node.func.value, e)[0], e)):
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
                ce = item.context_expr
                if any_env(lambda e: _reads(scope, _opened(ce, e)[0], e)):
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
