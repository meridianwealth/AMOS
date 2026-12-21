"""Which standing loops rewrite a store IN PLACE? — F98 / CL-336.

**THE GAP, NAMED BEFORE THE BUILD (R3).** A restart tree-kills a standing loop
(`scripts/daemon_manager.py` `_kill`: `taskkill /PID <pid> /T /F`), and a
crash or power loss can stop it at any instruction. A store the loop rewrites
in place — `open(p, "w")`, `Path.write_text`, `shutil.copyfile` onto it, a
third-party `to_csv(p)` — is truncated first and filled after, so a kill in
between leaves it EMPTY or TORN. On 2026-10-14 exactly that tore the tester's
1.9 MB workbook four seconds into a save and stalled 14 of 15 forward
strategies for five days (F97 / CL-334, ledger addendum 817). R-F97-3 fixed
the tester's three JSON rewrites; nothing asked the same question of any other
loop. This module asks it of every member of `LOOPS`.

**WHAT IT DOES.**
  1. REACH. Each loop's code is its script's import closure
     (`adaptive_apex/governance/import_closure.py`, the one walker) PLUS the
     scripts it LAUNCHES, closed to a fixed point. A launch is read from the
     code, never listed: a script path used inside a function that creates a
     process, directly or through a module constant that function reads, or a
     module constant shaped like an argv (a sequence whose FIRST string is a
     script and no other string is one) in a file that creates a process. The
     walker's own subprocess leg counts ANY string naming a script, which is
     right for a change-watch (an extra restart costs nothing) and wrong for a
     census: measured 2026-10-20, it puts all 837 tracked modules under three
     loops because `adaptive_apex/governance/gate_report.py` lists every gate
     as data. The argv rule recovers the tester's stations, the fabric's
     prospecting run and the executor's command map, which the recorded
     inventory and `adaptive_apex/runtime/command_executor.py` confirm.
  2. SITES. Every write call in that code, by the syntax tree:
       IN_PLACE   truncate-then-fill: `.write_text`, `.write_bytes`, `open` /
                  `Path.open` / `io.open` / `gzip.open` in a mode with w, x or
                  +, `shutil.copy` / `copy2` / `copyfile` (they open the
                  destination for writing), and the third-party writers
                  `to_csv` / `to_excel` / `to_parquet` / `to_feather` /
                  `to_pickle` / `savetxt` given a path
       APPEND     `open` in an append mode — kill-safe for ONE write of one
                  line (measured: 0 of 25 torn), not for a record written in
                  several calls (9 of 25), whose fragment the NEXT append then
                  joins into one corrupt line. So an append block with more
                  than one write into the handle is `MULTI_APPEND`.
     `Path.open("w")` puts the mode FIRST; the F97 check read it second and
     so could not see that shape — fixed here, pinned by a plant.
  3. CLASSES. A site is a FINDING unless it is
       TEMP       the target's own expression names a temp (`tmp`, `.tmp`,
                  `temp`) and the enclosing function renames it — the
                  temp-then-rename shape, safe at any kill point
       DECLARED   listed in `DECLARED_SITES` by (file, function, line text)
                  with its class and its reason: LOCK (a lock file whose bytes
                  nobody reads), PRIVATE (a temp or scratch path no other
                  process reads), NOT_RUN (reached by import, executed only by
                  a person's command — the caller named), COPY (a planted
                  estate copy), ONE_SHOT (a write-once file under a fresh
                  name), ROUTE (the durable writer's own temp and its
                  R-F98-2 fallback). A declaration whose site is gone is STALE and fails
                  its test, so the list cannot rot into a blanket pass.
     Every other IN_PLACE or MULTI_APPEND site under any loop is a finding;
     the pinning test asserts there are none.

**THE HONEST LIMITS, CARRIED.** The census is static: it over-approximates
what runs (a reached function may never be called) and it cannot see a write
reached only through an object attribute or a callable passed in. The
`.save(...)` of an arbitrary object is not read as a write (frontier and
workbook `save` methods differ by receiver); the workbook writer that started
this is retired (addendum 817). A single-write append is kill-safe but not
power-loss-safe (a crash can leave a torn tail; research note E3).

DETERMINISM: pure functions over files; no clock, no randomness.
"""
from __future__ import annotations

import ast
import pathlib
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

from adaptive_apex.governance.import_closure import closure

REPO = pathlib.Path(__file__).resolve().parents[2]

IN_PLACE, APPEND, MULTI_APPEND, TEMP = "IN_PLACE", "APPEND", "MULTI_APPEND", "TEMP"
#: The declaration classes, each a reason a site is not a torn store.
DECL_CLASSES = ("LOCK", "PRIVATE", "NOT_RUN", "COPY", "ONE_SHOT", "ROUTE")

_SPAWN = frozenset(("run", "Popen", "call", "check_call", "check_output", "system",
                    "spawnv", "spawnve", "spawnl", "startfile", "create_subprocess_exec"))
_SCRIPT = re.compile(r"(?:^|[/\\])((?:scripts|tools)[/\\][\w./\\-]+\.py)$")
_COPIES = frozenset(("copy", "copy2", "copyfile"))
_THIRD = frozenset(("to_csv", "to_excel", "to_parquet", "to_feather", "to_pickle", "savetxt"))
_OPENERS = frozenset(("open",))
_RENAMES = frozenset(("replace", "rename", "renames", "move"))
_TMP = re.compile(r"tmp|temp", re.I)


# ------------------------------------------------------------------ reach --
def loop_scripts(repo=REPO) -> Dict[str, str]:
    """`LOOPS` read from `scripts/daemon_manager.py` by its syntax tree (no
    import: the manager's module body resolves the live root). name -> the
    script each loop runs."""
    src = pathlib.Path(repo, "scripts", "daemon_manager.py").read_text(encoding="utf-8")
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "LOOPS" for t in n.targets):
            out = {}
            for k, v in zip(n.value.keys, n.value.values):
                argv = v.elts[0]
                out[k.value] = argv.elts[0].value
            return out
    raise LookupError("LOOPS not found in scripts/daemon_manager.py")


_CMD_SCRIPT = re.compile(r"""(?:^|[\s"'])((?:scripts|tools)[\\/][\w./\\-]+\.py)(?=$|[\s"'])""")
_CMD_REMARK = re.compile(r"^\s*(?:@?rem\b|::)", re.I)


def scheduled_scripts(repo=REPO) -> Dict[str, str]:
    """F140 / CL-1104 (R-CL1104-1, PROVISIONAL): the SCHEDULED processes, read
    from the code, beside the daemon's `LOOPS`. Each `scripts/*.cmd` is a
    scheduled task's action (the Health Watcher every five minutes, the
    nightly checker, the nightly backup on 2026-12-11); the Python script each
    command line runs is that process's entry. name (the .cmd stem, with the
    script appended where one .cmd runs several) -> the script, repo-relative
    in forward slashes. Remarks are not read; a .cmd that runs no Python
    script contributes nothing.

    WHY BESIDE `LOOPS`, NOT IN IT: `loop_scripts` also feeds the cache and
    store READ censuses, `suite_time`'s loop reach and the CL-731 loop-reach
    test, so a non-daemon added there would move five consumers at once
    (research/R-CL1103-1104-estate-census-selection.md, option O1 broken).
    LIMIT: whether a .cmd is REGISTERED with the task scheduler is live state,
    not code; this reads what the code would run, not what is scheduled."""
    repo = pathlib.Path(repo).resolve()
    out: Dict[str, str] = {}
    for cmd in sorted(pathlib.Path(repo, "scripts").glob("*.cmd")):
        found: List[str] = []
        for line in cmd.read_text(encoding="utf-8", errors="replace").splitlines():
            if _CMD_REMARK.match(line):
                continue
            for m in _CMD_SCRIPT.finditer(line):
                rel = m.group(1).replace("\\", "/")
                if rel not in found and pathlib.Path(repo, rel).is_file():
                    found.append(rel)
        for rel in found:
            out[cmd.stem if len(found) == 1 else f"{cmd.stem}:{rel}"] = rel
    return out


def _calls_spawn(nodes) -> bool:
    for s in nodes:
        for c in ast.walk(s):
            if isinstance(c, ast.Call):
                f = c.func
                if getattr(f, "attr", None) in _SPAWN or getattr(f, "id", None) in _SPAWN:
                    return True
    return False


#: A bare `name.py`: a SIBLING of the file that names it — how the tester
#: names its stations ("t0_parity_run.py") and the fabric its tick.
_BARE = re.compile(r"^([\w-]+\.py)$")


def _script_of(text: str, repo, here: Optional[pathlib.Path] = None) -> Optional[str]:
    """The repo-relative script `text` names, if it names one that exists:
    a `scripts/` or `tools/` path, or a bare name beside `here`."""
    t = text.strip()
    m = _SCRIPT.search(t)
    if m:
        rel = m.group(1).replace("\\", "/")
        return rel if pathlib.Path(repo, rel).is_file() else None
    b = _BARE.match(t)
    if b and here is not None:
        cand = pathlib.Path(here).resolve().parent / b.group(1)
        try:
            rel = cand.relative_to(pathlib.Path(repo).resolve()).as_posix()
        except ValueError:
            return None
        return rel if cand.is_file() and rel.split("/")[0] in ("scripts", "tools") else None
    return None


def _argv_shaped(node, repo, here=None) -> List[str]:
    """Scripts at the head of every argv-shaped sequence inside `node`: a
    tuple or list whose first string is a script and no other is."""
    out = []
    for n in ast.walk(node):
        if isinstance(n, (ast.Tuple, ast.List)) and n.elts:
            strs = [e.value for e in n.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if not strs or not isinstance(n.elts[0], ast.Constant):
                continue
            head = _script_of(strs[0], repo, here)
            if head and not any(_script_of(s, repo, here) for s in strs[1:]):
                out.append(head)
    return out


def _is_number(node) -> bool:
    """A numeric literal (a signed one included), or a non-empty tuple or
    list of them."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, (int, float)) and not isinstance(node.value, bool)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return _is_number(node.operand)
    if isinstance(node, (ast.Tuple, ast.List)):
        return bool(node.elts) and all(_is_number(e) for e in node.elts)
    return False


def _walk_launch(node):
    """`ast.walk` over a module constant a spawning function reads, SKIPPING
    every dict entry (key and value) whose value is a number or a tuple of
    numbers: such an entry is a table of script NAMES (a budget, a count),
    never an argv. F98 / CL-1475 (session A8, 2026-12-21): the old walk read
    `release_gates.GATE_BUDGETS_S` (gate -> seconds) as launches, so adding 22
    budgets (1ac4c1d0, CL-1093) put 21 new in-place sites into the nightly's
    census with no write code changed — the reach followed whichever gates
    happened to own a budget. The release gate's real launch set is its
    `select` over the changed paths, read at run time; it runs each gate
    INSIDE the candidate release (`run_gates`, cwd = the release root) under
    `repo_watch` on the live tree (CL-358), which this static census cannot
    and does not claim to see (research/R-CL1418-budget-table-reach.md).
    A table whose values are TEXT keeps the old reading (over-reach, the
    census's stated direction, never blindness)."""
    todo = [node]
    while todo:
        n = todo.pop()
        yield n
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if _is_number(v):
                    continue
                if k is not None:
                    todo.append(k)
                todo.append(v)
        else:
            todo.extend(ast.iter_child_nodes(n))


def launched_scripts(path, repo=REPO) -> Set[str]:
    """The scripts `path` launches, by the rule in the module docstring."""
    try:
        tree = ast.parse(pathlib.Path(path).read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, OSError):
        return set()
    consts = {}
    for n in tree.body:
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                if isinstance(t, ast.Name):
                    consts[t.id] = n.value
    out: Set[str] = set()
    top = [s for s in tree.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    scopes = [top] + [fn.body for fn in ast.walk(tree) if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef))]
    spawns_anywhere = False
    for body in scopes:
        if not _calls_spawn(body):
            continue
        spawns_anywhere = True
        seen, todo = set(), []
        for s in body:
            for n in ast.walk(s):
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    todo.append(("s", n.value))
                elif isinstance(n, ast.Name) and n.id in consts:
                    todo.append(("n", n.id))
        while todo:
            item = todo.pop()
            if item in seen:
                continue
            seen.add(item)
            kind, v = item
            if kind == "s":
                rel = _script_of(v, repo, pathlib.Path(path))
                if rel:
                    out.add(rel)
            else:
                for n in _walk_launch(consts[v]):
                    if isinstance(n, ast.Constant) and isinstance(n.value, str):
                        todo.append(("s", n.value))
                    elif isinstance(n, ast.Name) and n.id in consts:
                        todo.append(("n", n.id))
    if spawns_anywhere:
        for v in consts.values():
            out.update(_argv_shaped(v, repo, pathlib.Path(path)))
    return out


def loop_reach(script: str, repo=REPO) -> Tuple[Set[str], Dict[str, str]]:
    """(files, launched): the repo-relative files a loop's process tree runs,
    and each launched script with the file that launches it."""
    repo = pathlib.Path(repo).resolve()
    files: Set[str] = set()
    launched: Dict[str, str] = {}
    queue = [script]
    while queue:
        entry = queue.pop()
        got, _ = closure([repo / entry], repo, follow_subprocesses=False)
        for f in sorted(got):
            try:
                rel = f.relative_to(repo).as_posix()
            except ValueError:
                continue
            if rel in files:
                continue
            files.add(rel)
            for s in sorted(launched_scripts(f, repo)):
                if s not in launched and s != entry:
                    launched[s] = rel
                    queue.append(s)
    return files, launched


# ------------------------------------------------------------------ sites --
@dataclass(frozen=True)
class Site:
    file: str
    line: int
    fn: str
    kind: str          # IN_PLACE / APPEND / MULTI_APPEND / TEMP
    shape: str
    text: str


def _mode(call: ast.Call, method: bool):
    """The open mode as written, '?' when it is not a literal, 'r' when absent."""
    idx = 0 if method else 1
    m = call.args[idx] if len(call.args) > idx else next(
        (k.value for k in call.keywords if k.arg == "mode"), None)
    if m is None:
        return "r"
    if isinstance(m, ast.Constant) and isinstance(m.value, str):
        return m.value
    return "?"


def _is_builtin_open(f) -> bool:
    if isinstance(f, ast.Name):
        return f.id == "open"
    if isinstance(f, ast.Attribute) and f.attr == "open":
        return getattr(f.value, "id", None) in ("io", "codecs", "gzip", "bz2", "lzma", "builtins", "os")
    return False


def _target(call: ast.Call, shape: str):
    """The expression naming the file written."""
    f = call.func
    if shape in ("write_text", "write_bytes") or (shape.startswith("open") and not _is_builtin_open(f)):
        return f.value if isinstance(f, ast.Attribute) else None
    if shape.startswith("shutil"):
        return call.args[1] if len(call.args) > 1 else None
    return call.args[0] if call.args else None


def _names_temp(expr, fn_node) -> bool:
    """The target names a temp: in its own text, or through an assignment to
    the name it uses inside the enclosing function."""
    if expr is None:
        return False
    if _TMP.search(ast.unparse(expr)):
        return True
    names = {n.id for n in ast.walk(expr) if isinstance(n, ast.Name)}
    if fn_node is None:
        return False
    for n in ast.walk(fn_node):
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) in names for t in n.targets):
            if _TMP.search(ast.unparse(n.value)):
                return True
    return False


def _renames(fn_node) -> bool:
    if fn_node is None:
        return False
    for c in ast.walk(fn_node):
        if isinstance(c, ast.Call) and getattr(c.func, "attr", getattr(c.func, "id", None)) in _RENAMES:
            return True
    return False


def write_sites(source: str, rel: str = "<src>") -> List[Site]:
    """Every write site in one module's source, classified (see the module
    docstring). An unparseable source yields one IN_PLACE site at line 0, so a
    census errs toward counting."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [Site(rel, 0, "<module>", IN_PLACE, "unparseable", "")]
    lines = source.splitlines()
    parent = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            parent[c] = p

    def enclosing(n):
        while n in parent:
            n = parent[n]
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return n
        return None

    routed = _durable_aliases(tree)
    out: List[Site] = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        attr = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        shape = None
        kind = IN_PLACE
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in routed:
            continue                     # durable_replace.write_text(...): the route itself
        if isinstance(f, ast.Attribute) and attr in ("write_text", "write_bytes"):
            shape = attr
        elif attr == "open" and isinstance(f, ast.Attribute) and getattr(f.value, "id", None) == "os":
            # os.open(path, flags): truncating only with O_TRUNC; O_EXCL makes
            # a fresh file (a lock or a private temp), O_APPEND an append.
            flags = ast.unparse(n.args[1]) if len(n.args) > 1 else ""
            if "O_TRUNC" in flags:
                shape = "os.open(O_TRUNC)"
            elif "O_APPEND" in flags:
                shape, kind = "os.open(O_APPEND)", APPEND
        elif attr == "open" and (isinstance(f, ast.Attribute) or isinstance(f, ast.Name)):
            method = isinstance(f, ast.Attribute) and not _is_builtin_open(f)
            m = _mode(n, method)
            if "a" in m:
                # a / a+ / ab: never truncates; a kill tears at most the tail
                shape, kind = f"open({m})", APPEND
            elif m == "?" or any(c in m for c in "wx+"):
                # w truncates; x writes a fresh file in place; r+ overwrites
                shape = f"open({m})"
        elif isinstance(f, ast.Attribute) and getattr(f.value, "id", None) == "shutil" and attr in _COPIES:
            shape = f"shutil.{attr}"
        elif isinstance(f, ast.Attribute) and attr in _THIRD and (n.args or n.keywords):
            shape = attr
        if shape is None:
            continue
        fn = enclosing(n)
        if kind == APPEND and _multi_write(n, parent):
            kind = MULTI_APPEND
        elif kind == IN_PLACE and _names_temp(_target(n, shape), fn) and _renames(fn):
            kind = TEMP
        text = lines[n.lineno - 1].strip() if 0 < n.lineno <= len(lines) else ""
        out.append(Site(rel, n.lineno, fn.name if fn else "<module>", kind, shape, text))
    return sorted(out, key=lambda s: (s.line, s.shape))


#: The kill-safe writer every store rewrite goes through.
DURABLE_MODULE = "adaptive_apex.runtime.durable_replace"


def _durable_aliases(tree) -> Set[str]:
    """Names this module binds to the durable writer — `from
    adaptive_apex.runtime import durable_replace as _dr`, `import
    adaptive_apex.runtime.durable_replace as dr` — so `_dr.write_text(...)`
    is read as the ROUTE, not as an in-place `Path.write_text`."""
    out: Set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module in ("adaptive_apex.runtime", "runtime") or \
                isinstance(n, ast.ImportFrom) and n.level and n.module in (None, "runtime"):
            for a in n.names:
                if a.name == "durable_replace":
                    out.add(a.asname or a.name)
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name == DURABLE_MODULE and a.asname:
                    out.add(a.asname)
    return out


def _multi_write(open_call: ast.Call, parent) -> bool:
    """An append opened in a `with` whose handle receives more than one write
    (or one inside a loop), or is handed to `json.dump`, which writes in many
    calls."""
    item = parent.get(open_call)
    if not isinstance(item, ast.withitem) or not isinstance(item.optional_vars, ast.Name):
        return False
    w = parent.get(item)
    h = item.optional_vars.id
    writes = 0
    for node in w.body:
        for c in ast.walk(node):
            if not isinstance(c, ast.Call):
                continue
            fa = c.func
            if isinstance(fa, ast.Attribute) and fa.attr in ("write", "writelines") and \
                    getattr(fa.value, "id", None) == h:
                if fa.attr == "write" and _flushed_after(c, h, parent):
                    continue             # one record, one write call: kill-safe
                writes += 1
                if fa.attr == "writelines" or _inside_loop(c, w, parent):
                    writes += 1
            elif isinstance(fa, ast.Attribute) and fa.attr == "dump" and any(
                    getattr(a, "id", None) == h for a in c.args[1:]):
                writes += 2
    return writes > 1


def _flushed_after(call, h: str, parent) -> bool:
    """`h.write(x)` is an expression statement whose NEXT sibling statement
    is `h.flush()`: the record leaves the buffer as one write call, so a
    later chunk boundary cannot cut it."""
    st = parent.get(call)
    if not isinstance(st, ast.Expr):
        return False
    body_owner = parent.get(st)
    for field in ("body", "orelse", "finalbody"):
        seq = getattr(body_owner, field, None)
        if isinstance(seq, list) and st in seq:
            i = seq.index(st)
            if i + 1 < len(seq):
                nxt = seq[i + 1]
                return (isinstance(nxt, ast.Expr) and isinstance(nxt.value, ast.Call)
                        and isinstance(nxt.value.func, ast.Attribute)
                        and nxt.value.func.attr == "flush"
                        and getattr(nxt.value.func.value, "id", None) == h)
    return False


def _inside_loop(node, stop, parent) -> bool:
    while node in parent and node is not stop:
        node = parent[node]
        if isinstance(node, (ast.For, ast.While, ast.AsyncFor, ast.comprehension)):
            return True
    return False


# ----------------------------------------------------------- declarations --
#: (file, function, line text) -> (class, reason). Each entry is a READ site,
#: never a whole-file waiver. The pinning test fails on a stale one.
DECLARED_SITES: Dict[Tuple[str, str, str], Tuple[str, str]] = {
    # Measured 2026-10-20 over the twelve LOOPS: every IN_PLACE site the
    # census found that is not a store a loop's reader reads. Each reason
    # was checked against the function's callers or its target, never
    # assumed; every other site was moved to the durable writer.
    ('adaptive_apex/alerts/ask_plants.py',
     'live_injection',
     'with open(p, "w", encoding="utf-8") as fh:'):
        ('PRIVATE', "the plant's own file in a fresh tempfile.mkdtemp folder; nothing else reads it"),
    # F119 / CL-737 (2026-11-18): the site moved from sync_worktree into its one
    # attempt, _sync_once, when sync_worktree gained the redo; same write, same callers
    ('adaptive_apex/governance/commit_guard.py',
     '_sync_once',
     'with open(names[k], "w", encoding="utf-8", newline="\\n") as fh:'):
        ('NOT_RUN', "the commit route's working-tree sync; called only by tools/safe_commit.py, a person's or session's command"),
    ('adaptive_apex/governance/commit_guard.py',
     'record_unsynced',
     'with open(f, "w", encoding="utf-8") as fh:'):
        ('NOT_RUN', "the commit route's unsynced-lines record; called only by tools/safe_commit.py"),
    ('adaptive_apex/governance/commit_guard.py',
     'unsynced_hits',
     'with open(f, "w", encoding="utf-8") as fh:'):
        ('NOT_RUN', "the commit route's unsynced-lines record; called only by the safe_commit route"),
    ('adaptive_apex/governance/commit_guard.py',
     'write_pin',
     'with open(p, "w", encoding="utf-8") as fh:'):
        ('NOT_RUN', 'the dry-run pin; called only by tools/safe_commit.py'),
    ('adaptive_apex/governance/evidence_snapshot.py',
     'restore_to',
     'with open(out_path, "wb") as fh:'):
        ('NOT_RUN', "writes a snapshot's copy BESIDE a store on a person's restore command (tools/evidence_snapshot.py), never onto it"),
    ('adaptive_apex/governance/gate_report.py',
     'write_report',
     'out.write_text(text, encoding="utf-8")'):
        ('PRIVATE', "without a record path this writes the gate's SCRATCH copy; the record path goes through the exclusive publish"),
    ('adaptive_apex/governance/gate_report.py',
     '_write_whole',
     'with open(path, "w", encoding="utf-8") as fh:   # our own exclusive temp'):
        ('PRIVATE', "fills the record writer's own exclusive temp (_own_temp), linked into place whole"),
    ('adaptive_apex/governance/gate_report.py',
     '_publish',
     'with open(out, "x", encoding="utf-8") as fh:   # the old route'):
        ('ONE_SHOT', 'the old route: an exclusive create of a fresh record name'),
    ('adaptive_apex/governance/gate_report.py',
     'write_record',
     'out.write_text(text, encoding="utf-8")'):
        ('PRIVATE', "writes only a path OUTSIDE the committed-record folder (a test's tmp or an explicit --out) or the scratch copy; both loop callers pass committed-record paths, which _publish writes whole (CL-232)"),
    ('adaptive_apex/governance/gate_report.py',
     'write_record',
     'scratch.write_text(text, encoding="utf-8")'):
        ('PRIVATE', "writes only a path OUTSIDE the committed-record folder (a test's tmp or an explicit --out) or the scratch copy; both loop callers pass committed-record paths, which _publish writes whole (CL-232)"),
    ('adaptive_apex/governance/gate_report.py',
     'write_record_set',
     '(d / n).write_text(t, encoding="utf-8")'):
        ('PRIVATE', "writes in place only a folder OUTSIDE the committed-record folder; the loop's caller (scripts/counterfactual_cost_rejudge.py) passes a committed record folder, staged and renamed whole"),
    ('adaptive_apex/governance/gate_report.py',
     '_to_scratch',
     '(sc / n).write_text(t, encoding="utf-8")'):
        ('PRIVATE', "the record set's scratch copy, read by a person"),
    ('adaptive_apex/governance/ruling_record.py',
     'queued_ids',
     'with open(p, "wb") as fh:'):
        ('NOT_RUN', 'called only by tools/record_ruling.py and its gates'),
    ('adaptive_apex/governance/ruling_record.py',
     'commit',
     'with open(blob_path, "wb") as fh:'):
        ('NOT_RUN', "a vault blob for tools/record_ruling.py's commit, a session's command"),
    ('adaptive_apex/governance/safe_commit.py',
     'land',
     'with open(msg, "w", encoding="utf-8", newline="\\n") as fh:'):
        ('NOT_RUN', 'the commit message file of tools/safe_commit.py'),
    ('adaptive_apex/health/benchmark.py',
     'copy',
     'return shutil.copy2(src, dst, follow_symlinks=follow_symlinks)'):
        ('COPY', 'copies the estate INTO a fresh benchmark copy folder; the live stores are only read '
                 '(F118 / CL-1452: make_estate_copy\'s one copy function, `_vanish_tolerant_copy`)'),
    ('adaptive_apex/health/benchmark.py',
     '_write_keeping_time',
     'with open(path, "wb") as fh:'):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/benchmark.py',
     'plant_k03',
     'mod.write_text(f\'"""{doc}"""\\n\\nfrom __future__ import annotations\\n\\n\\n\''):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/benchmark.py',
     'plant_k03',
     'test.write_text('):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/benchmark.py',
     'make',
     'path.write_text(raw[:m.start(1)] + run_on[:10] + raw[m.end(1):],'):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/benchmark.py',
     'make',
     'path.write_text(raw[:m.start(1)] + _shift(m.group(1), -days)'):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/benchmark.py',
     'plant_k13',
     'path.write_bytes(path.read_bytes() + b"\\n")'):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/benchmark.py',
     'plant_k18',
     'mod.write_text(body, encoding="utf-8")'):
        ('COPY', "plants a fault in the benchmark's estate copy"),
    ('adaptive_apex/health/stage_plants.py',
     '_intake',
     'with open(led, "w", encoding="utf-8") as fh:'):
        ('COPY', "writes a planted ledger under the plant's own root"),
    ('adaptive_apex/runtime/account_lock.py',
     'holders_elsewhere',
     'fh = open(os.path.join(lock_dir, name), "r+b")'):
        ('LOCK', 'opens an existing lock file r+b to probe its byte-range lock; writes nothing'),
    ('adaptive_apex/runtime/durable_replace.py',
     '_open',
     'return open(p, "wb") if binary else open(p, "w", encoding=encoding, newline=newline)'):
        ('ROUTE', "the durable writer's own private temp, and its R-F98-2 in-place fallback"),
    ('adaptive_apex/runtime/durable_replace.py',
     'write_texts',
     'with open(path, "w", encoding=encoding, newline=newline) as fh:'):
        ('ROUTE', "the durable writer's own private temp, and its R-F98-2 in-place fallback"),
    ('scripts/counterfactual_cost_rejudge.py',
     '_rejudge_in',
     'with open(out_dir / "rows.jsonl", "w", encoding="utf-8") as out, \\'):
        ('PRIVATE', "rows into the run's own scratch folder, flushed per row; published with the summary as one record set"),
    ('tools/register_order.py',
     'write_column',
     'path.write_bytes(body)'):
        ('NOT_RUN', "rewrites the vault register's Order column on a session's --write; no loop calls it"),
    ('adaptive_apex/governance/release_env.py',
     'build',
     'dst.write_bytes(data)'):
        ('NOT_RUN', "F112 / CL-385: clones a release environment into its own .building folder, renamed into "
                    "place only once it verifies; called only by tools/release.py build, a person's or "
                    "session's command; the loops reach the module for launch_python, never build"),
    # F98 / CL-1418 (2026-12-21, session A8): the SCHEDULED processes' recorded backlog
    # (tests/test_cl1104_scheduled_store_writes.py). Each target traced to its caller on the
    # tree at 1c5c10c1 (research/R-CL1418-scheduled-backlog.md, the site table); the eight
    # sites a reader reads moved to durable_replace in the same commit.
    ('adaptive_apex/governance/release.py',
     'export',
     'with open(dest / MANIFEST, "w", encoding="utf-8") as fh:'):
        ('ONE_SHOT', "a release folder's manifest, written once into a dest export itself created (it refuses an "
                     "existing dest); the scheduled processes reach export only through sealed_suite.run, under "
                     "its own mkdtemp work folder. The durable stamp for tools/release.py build is CL-1418's leftover"),
    ('adaptive_apex/governance/release.py',
     'export',
     'with open(dest / STAMP, "w", encoding="utf-8") as fh:'):
        ('ONE_SHOT', "a release folder's stamp, written last and once into a dest export itself created; reached by "
                     "the scheduled processes only through sealed_suite.run's mkdtemp work folder"),
    ('adaptive_apex/governance/backup.py',
     '_put',
     'with open(dest, "wb") as fh:'):
        ('PRIVATE', "fills a copy under its own `<stamp>.partial` folder, re-hashed from the destination and "
                    "renamed whole by take_copy (os.replace(part, final)); a kill leaves only a named .partial"),
    ('adaptive_apex/governance/backup.py',
     'store_restore_drill',
     'shutil.copyfile(src, dst)'):
        ('PRIVATE', "restores a copy's stores into the drill's own scratch folder to hash them; the live "
                    "stores are only read"),
    ('adaptive_apex/governance/handoff_check.py',
     '_own_head_copy',
     'with open(repo / tmp, "x", encoding="utf-8", newline="") as fh:'):
        ('ONE_SHOT', "an EXCLUSIVE create of a fresh pid-and-counter name (_handoff_head__), run by this "
                     "close only and removed after it; pytest's default collection never matches it"),
    ('adaptive_apex/governance/pytest_launch.py',
     'selection_args',
     'with open(path, "wb") as fh:            # bytes: one test per line on every platform'):
        ('PRIVATE', "the selection file in the caller's own run folder (a mkdtemp lane dir), read only by "
                    "that run's pytest"),
    ('adaptive_apex/governance/record_shield.py',
     '_scratch_copy',
     'shutil.copyfile(src, dest)'):
        ('PRIVATE', "the shield's stand-in for a record, in the run's own scratch folder; the record itself "
                    "is only read"),
    ('adaptive_apex/governance/scratch.py',
     'make_root',
     '(root / OWNER_FILE).write_text('):
        ('PRIVATE', "the owner record inside a fresh tempfile.mkdtemp root, written before anything else is "
                    "put there; read only by this module's own sweep"),
    ('adaptive_apex/governance/sealed_suite.py',
     'run',
     '(g / "sitecustomize.py").write_text(guard_source(root, work, fence_roots, lane), encoding="utf-8")'):
        ('PRIVATE', "the guard module in the sealed run's own work folder (a mkdtemp), loaded only by that "
                    "run's pytest"),
    ('adaptive_apex/governance/suite_compare.py',
     '_write_guard_plugin',
     'path.write_text(src, encoding="utf-8")'):
        ('PRIVATE', "the net-guard plugin in a fresh tempfile.mkdtemp folder (suite_net_guard_), loaded only "
                    "by the compare's two pytest runs and removed after"),
    ('adaptive_apex/governance/suite_compare.py',
     '_write_store_guard_plugin',
     'path.write_text(src, encoding="utf-8")'):
        ('PRIVATE', "the store-guard plugin in the same fresh mkdtemp folder, loaded only by the compare's "
                    "two pytest runs and removed after"),
    ('adaptive_apex/governance/suite_lanes.py',
     'write_report',
     'with open(path, "w", encoding="utf-8") as fh:'):
        ('PRIVATE', "the lane report, written only where AMOS_SUITE_LANE_REPORT names a file, which "
                    "sealed_suite points into its own work folder; an ordinary run never calls it"),
    ('adaptive_apex/health/machine_probe.py',
     'run',
     'with open(p, "wb") as fh:            # a private scratch file, removed below: not a store'):
        ('PRIVATE', "the probe's fixed-work scratch files in its own tmpdir, read back and removed in the "
                    "same call"),
    ('adaptive_apex/health/self_test.py',
     'world',
     'with open(_os.path.join(root, "data", "trials", "kc4_pool.jsonl"), "w",'):
        ('COPY', "plants a drill pool under tmp_root (the nightly's tempfile.TemporaryDirectory "
                 "health_selftest_), never the live data/trials"),
    ('adaptive_apex/runtime/kill_trial.py',
     '_seed',
     'with open(store, "w", encoding="utf-8") as fh:'):
        ('COPY', "seeds the kill trial's own store.json inside the gate's tempfile.mkdtemp folder "
                 "(mc_f98_store_writes, mc_cl351_cache_pair_journal)"),
    ('adaptive_apex/runtime/kill_trial.py',
     '_seed',
     'with open(store + ".side", "w", encoding="utf-8") as fh:'):
        ('COPY', "seeds the kill trial's own side file inside the gate's tempfile.mkdtemp folder"),
    ('adaptive_apex/runtime/kill_trial.py',
     'arm_door',
     'p.write_text("date,value\\n2020-01-01,9.0", encoding="utf-8")'):
        ('COPY', "plants a mixed cache pair on a temporary cache (market_data.CACHE pointed at the gate's "
                 "mkdtemp folder, restored after)"),
}


def _site_exists(repo: pathlib.Path, key: Tuple[str, str, str]) -> bool:
    """F98 / CL-1418: is the declared (file, function, line text) still a write
    site in its file? STALE means the SITE is gone, not that this census's
    population does not reach it: the daemon's LOOPS and the scheduled
    processes share one `DECLARED_SITES`, and a site only the nightly reaches
    was read as stale by the loops' census, so it could be declared for
    neither (measured 2026-12-21: 15 such keys)."""
    try:
        src = pathlib.Path(repo, key[0]).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return any((s.file, s.fn, s.text) == key for s in write_sites(src, key[0]))


def census(repo=REPO, loops: Optional[Dict[str, str]] = None) -> dict:
    """The census: per loop its reach; per site its kind, the loops reaching
    it and its declaration. `findings` are the undeclared IN_PLACE and
    MULTI_APPEND sites; `stale` the declarations matching no site."""
    repo = pathlib.Path(repo).resolve()
    loops = loops if loops is not None else loop_scripts(repo)
    reach: Dict[str, Set[str]] = {}
    launches: Dict[str, Dict[str, str]] = {}
    for name, script in sorted(loops.items()):
        reach[name], launches[name] = loop_reach(script, repo)
    by_file: Dict[str, List[str]] = {}
    for name, files in reach.items():
        for f in files:
            by_file.setdefault(f, []).append(name)
    sites: List[dict] = []
    matched: Set[Tuple[str, str, str]] = set()
    for rel in sorted(by_file):
        if not rel.endswith(".py"):
            continue
        try:
            src = pathlib.Path(repo, rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for s in write_sites(src, rel):
            key = (s.file, s.fn, s.text)
            decl = DECLARED_SITES.get(key)
            if decl:
                matched.add(key)
            sites.append({"file": s.file, "line": s.line, "fn": s.fn, "kind": s.kind, "shape": s.shape,
                          "text": s.text, "loops": sorted(by_file[rel]),
                          "declared": decl[0] if decl else None})
    findings = [s for s in sites if s["kind"] in (IN_PLACE, MULTI_APPEND) and not s["declared"]]
    stale = sorted(k for k in set(DECLARED_SITES) - matched if not _site_exists(repo, k))
    return {"loops": {n: {"script": loops[n], "files": len(reach[n]), "launches": launches[n]}
                      for n in sorted(loops)},
            "sites": sites, "findings": findings, "stale": [list(k) for k in stale]}
