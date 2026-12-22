"""Which tests does a change reach? The import closure, for tests (F139 / CL-554).

THE GAP. `release_gates.closure` selects GATES by their import closure. Nothing
selected TESTS that way: the close's `select_tests` is a regex over test text and
`scripts/run_module_selftest.py` reads import lines, and both miss a test that
reaches the module through a second import. In their absence the drill owed the
full suite per build (research/R-SUITE-TIME-modular-tests-one-runner.md §3).

THE SELECTOR. A test is selected when its closure meets a changed file, reusing
`import_graph.gate_modules` and `closure` (the gate selector's own reader). This module adds the
edges a test needs and a gate does not:
  * `tools/*.py` and the gates as nodes, and a test helper under `tests/`;
  * a file a TEST names in a string (`"scripts/x.py"`, `"x.py"`, `REPO / "tools" / "x.py"`),
    because tests run scripts as children and load tools by path. Static selection
    is unsafe where a dependency is hidden from the analysis (Shi et al., OOPSLA
    2019). The same string in a MODULE is not an edge: `scripts/daemon_manager.py`
    names every loop in a table, and following that would pull a third of the suite
    in behind any module a loop imports. The pre-registered rule chose this arm;
  * a relative import, which `release_gates.gate_modules` does not read;
  * a changed non-Python file selects the tests that mention it, directly or (for
    configuration) through their closure; a changed document only directly, because
    every module mentions the ledger and that would select the suite.

THE WHOLE SUITE is the honest answer for the harness: `conftest.py`, what it
loads, and the files that configure pytest or pin the environment. A hub module
selects most of the suite; a change to a hub is a change to everything (the note's
B2). The selector never caps that.

WHAT THE HARNESS LOADS (F139 / CL-574, `research/R-F139-selector-reach.md`). The
harness was conftest's static closure over every import, function bodies included,
so 80 modules read as harness where a session loads 12, and a change to any of the
others selected the whole suite. `HARNESS_RULE = "one-hop"` reads conftest's every
import, then every import of the modules conftest imports (their functions are the
ones conftest calls), then only import-time edges onward. `"static"` reverts it in
one word. The pre-registered probe (`scripts/mc_f139_selector_reach.py`) checks the
rule against what a session really loads, in four configurations.

BELOW THE ROOTS (CL-623). A module under a package below `tools/`, `scripts/` or
`tests/` (`tools/hooks/pre_tool_use.py`) is resolved from a dotted import or a
path string at any depth. Before this, only `tools/<stem>.py` was a name, so a hook
selected no test. CL-1252: and from a BARE name (`import prompt_pointers` after a sys.path
insert into `tools/hooks`), which `deep_names` resolves to every file below a root folder
holding that stem, the rule `bare()` already applies one level up.

WHAT THE ROOT PACKAGE RUNS (CL-1251). The package markers in `WHOLE_SUITE_FILES` run in
every process that imports the package, conftest included, and so does everything they
import at import time (`adaptive_apex/token_owner.py`). `boot` is that import-time closure;
a changed file in it selects the whole suite and is part of every test's `reach`. Before
this, `import_graph._parents` left the root `__init__` out of every closure, so token_owner
selected the 14 tests that name it, of 1,430.

**LIMITS.** A dependency neither imported nor named in a string (a name built at
run time) is not seen: the nightly is the backstop, and the recall replay in
`scripts/mc_cl554_suite_time.py` measures how often that matters. The file is the
unit: a change to one function selects every test whose closure holds the file,
the coarse and safe choice Ekstazi makes (Gligoric et al., ISSTA 2015).
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

from adaptive_apex.governance import import_graph as IG

VERSION = "test-select-5"
#: Which string edges count: `none`, `tests` (a test's own), `all`. Set by the
#: pre-registered rule in `research/R-CL554-suite-time-build.md` §2, read in §3.
ARMS = ("none", "tests", "all")
ARM = "tests"
#: CL-574: how far the harness reaches. "one-hop" (R-F139 §6, H-A2) or "static" (today's rule before it).
HARNESS_RULES = ("one-hop", "static")
HARNESS_RULE = "one-hop"
#: CL-623: the roots a dotted import or a path string is resolved under, at any depth.
ROOTS = ("tools", "scripts", "tests")
#: Paths whose change reaches every test whatever imports them.
WHOLE_SUITE_FILES = frozenset({"conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini",
                               "requirements.txt", "requirements.lock", "tests/conftest.py",
                               # the root package markers every import runs
                               "adaptive_apex/__init__.py", "scripts/__init__.py", "tests/__init__.py",
                               "tests/live_state_tests.json", "tests/live_store_exemptions.json"})
#: A changed file of these kinds selects only the tests that mention it themselves.
DOC_SUFFIXES = (".md", ".txt", ".xlsx", ".pdf", ".png", ".html")
_PATH_IN_STRING = re.compile(r"(?:^|[^A-Za-z0-9_])((?:scripts|tools|adaptive_apex)(?:[/\\][A-Za-z0-9_]+)*"
                             r"[/\\][A-Za-z0-9_]+\.py)\b")
_BARE_PY = re.compile(r"^([A-Za-z0-9_]+)\.py$")
_DOTTED_TOOL = re.compile(r"^(tools|scripts)((?:\.[A-Za-z0-9_]+)+)$")


def _posix(p: str) -> str:
    return p.replace("\\", "/")


def _names(root: Path, sub: str) -> Set[str]:
    d = root / sub
    return {p.stem for p in d.glob("*.py")} if d.is_dir() else set()


def deep_names(root: Path) -> Dict[str, Set[str]]:
    """CL-1252: stem -> the `.py` files BELOW a root folder (`tools/hooks/x.py`) that a bare `import x` after a
    sys.path insert can name. A package marker and a test file are never a target."""
    out: Dict[str, Set[str]] = {}
    for sub in ROOTS:
        d = root / sub
        if not d.is_dir():
            continue
        for p in d.glob("*/**/*.py"):
            if p.name == "__init__.py" or p.name.startswith("test_") or "__pycache__" in p.parts:
                continue
            out.setdefault(p.stem, set()).add(p.relative_to(root).as_posix())
    return out


def direct_edges(root: Path, rel: str, src: str, tools: Set[str], scripts: Set[str],
                 helpers: Set[str], below: Optional[Dict[str, Set[str]]] = None) -> Tuple[Set[str], Set[str]]:
    """(the repo files `rel` imports, the repo files it names in a string). `below` (CL-1252) is
    `deep_names(root)`; None reads it here."""
    below = deep_names(root) if below is None else below
    out = set(IG.gate_modules(root, src))
    strs: Set[str] = set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out, strs

    def named(top: str, stem: str, into: Set[str]) -> None:
        if top == "tools" and stem in tools:
            into.add(f"tools/{stem}.py")
        elif top == "scripts" and stem in scripts:
            into.add(f"scripts/{stem}.py")
        elif top == "tests" and stem in helpers:
            into.add(f"tests/{stem}.py")

    def deep(parts: List[str], into: Set[str]) -> bool:
        # CL-623: a dotted path of three or more parts under a root, resolved as a module
        # file or a package; a test file is never a target, as `helpers` holds none
        if len(parts) < 3 or parts[0] not in ROOTS:
            return False
        rel_ = "/".join(parts)
        for cand in (f"{rel_}.py", f"{rel_}/__init__.py"):
            if (root / cand).is_file() and not Path(cand).name.startswith("test_"):
                into.add(cand)
                return True
        return False

    def bare(stem: str, into: Set[str]) -> None:
        # `import x` after a sys.path insert, or `"x.py"` joined onto a folder: every
        # folder that holds the name, because the analysis cannot see which was meant
        for top, names in (("tools", tools), ("scripts", scripts), ("tests", helpers)):
            if stem in names:
                named(top, stem, into)
        into |= below.get(stem, set())                  # CL-1252: below a root folder too

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                parts = a.name.split(".")
                if len(parts) == 2:
                    named(parts[0], parts[1], out)
                elif len(parts) == 1:
                    bare(parts[0], out)
                else:
                    deep(parts, out)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            parts = node.module.split(".")
            if len(parts) == 1:
                if parts[0] in ("tools", "scripts", "tests"):
                    for a in node.names:
                        named(parts[0], a.name, out)
                else:
                    bare(parts[0], out)
            elif len(parts) == 2 and parts[0] in ROOTS:
                for a in node.names:
                    if not deep(parts + [a.name], out):
                        named(parts[0], parts[1], out)
            elif len(parts) == 2:
                named(parts[0], parts[1], out)
            else:
                for a in node.names:
                    if not deep(parts + [a.name], out):
                        deep(parts, out)
        elif isinstance(node, ast.ImportFrom) and node.level > 0:
            # `release_gates.gate_modules` reads absolute imports only, and a relative
            # one is how a package imports its siblings: the dynamic sample found 23 of
            # 60 tests loading modules that way which the closure could not see
            base = rel.split("/")[:-node.level]
            base += node.module.split(".") if node.module else []
            for a in node.names:
                sib = "/".join(base + [a.name])
                for cand in (f"{sib}.py", f"{sib}/__init__.py"):
                    if (root / cand).is_file():
                        out.add(cand)
            mod = "/".join(base)
            for cand in (f"{mod}.py", f"{mod}/__init__.py"):
                if (root / cand).is_file():
                    out.add(cand)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 400:
            v = node.value
            for m in _PATH_IN_STRING.finditer(v):
                strs.add(_posix(m.group(1)))
            m = _BARE_PY.match(v)
            if m:
                bare(m.group(1), strs)
            m = _DOTTED_TOOL.match(v)
            if m:
                parts = [m.group(1)] + m.group(2)[1:].split(".")
                if len(parts) == 2:
                    named(parts[0], parts[1], strs)
                else:
                    deep(parts, strs)

    def real(fs: Set[str]) -> Set[str]:
        return {f for f in fs if f != rel and (root / f).is_file()}
    return real(out), real(strs)


def scan(root, cache=None) -> dict:
    """Every Python file's text and its two kinds of edge. The slow half of an Index.

    CL-754: a file's edges are read from `test_index_cache` when its text, the tree's `.py` universe and this
    reader's own code are all unchanged, and parsed otherwise; `cache` is a `test_index_cache.Cache` for this
    root (default: the shared one, which is off under pytest unless a test names a directory)."""
    from adaptive_apex.governance import test_index_cache as TIC
    root = Path(root)
    cache = cache if cache is not None else TIC.Cache(root)
    tools, scripts = _names(root, "tools"), _names(root, "scripts")
    tdir = root / "tests"
    helpers = {p.stem for p in tdir.glob("*.py") if not p.name.startswith("test_")} if tdir.is_dir() else set()
    below = deep_names(root)
    files: List[str] = []
    for sub, pat in (("adaptive_apex", "**/*.py"), ("scripts", "*.py"), ("tools", "**/*.py"),
                     ("tests", "*.py")):
        d = root / sub
        if d.is_dir():
            files += [p.relative_to(root).as_posix() for p in d.glob(pat)]
    if (root / "conftest.py").is_file():
        files.append("conftest.py")
    out: dict = {"text": {}, "imports": {}, "strings": {}}
    for rel in sorted(set(files)):
        try:
            src = (root / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        out["text"][rel] = src
        got = cache.get(rel, src, "edges")
        if got is not None:
            out["imports"][rel], out["strings"][rel] = set(got[0]), set(got[1])
            continue
        out["imports"][rel], out["strings"][rel] = direct_edges(root, rel, src, tools, scripts, helpers, below)
        cache.put(rel, src, "edges", [sorted(out["imports"][rel]), sorted(out["strings"][rel])])
    cache.save()
    return out


class _StripBodies(ast.NodeTransformer):
    """A module as Python runs it at import: every function body is `pass`. Decorators,
    default arguments and class bodies stay, because they run at import."""

    def _body(self, node):
        self.generic_visit(node)
        node.body = [ast.Pass()]
        return node

    visit_FunctionDef = visit_AsyncFunctionDef = _body

    def visit_Lambda(self, node):
        return ast.copy_location(ast.Constant(None), node)


def import_time_edges(root: Path, rel: str, src: str, below: Optional[Dict[str, Set[str]]] = None) -> Set[str]:
    """The repo files `rel` imports when it is imported: imports inside a function
    body are dropped, since they run only when the function is called."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    stripped = ast.unparse(ast.fix_missing_locations(_StripBodies().visit(tree)))
    tdir = root / "tests"
    helpers = {p.stem for p in tdir.glob("*.py") if not p.name.startswith("test_")} if tdir.is_dir() else set()
    return direct_edges(root, rel, stripped, _names(root, "tools"), _names(root, "scripts"), helpers, below)[0]


def boot(root: Path, text: Dict[str, str], below: Optional[Dict[str, Set[str]]] = None,
         seeds: Optional[Iterable[str]] = None) -> Set[str]:
    """CL-1251: what every process that imports the package runs: the package markers in `WHOLE_SUITE_FILES`
    and, onward, every repo file they import AT IMPORT (`import_time_edges`, so an import inside a function body
    is not followed). `import_graph._parents` leaves the root `__init__` out of every closure, so without this a
    module the root package runs at import (`token_owner.py`) reached only the tests that name it. `seeds`
    (CL-1504: the gate selector passes the root `__init__` alone) replaces the markers."""
    seeds = sorted(seeds) if seeds is not None else sorted(f for f in WHOLE_SUITE_FILES if f.endswith(".py") and f != "conftest.py"
                   and f != "tests/conftest.py" and (f in text or (root / f).is_file()))
    seen, stack = set(seeds), list(seeds)
    while stack:
        f = stack.pop()
        src = text.get(f)
        if src is None:
            try:
                src = (root / f).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
        for d in import_time_edges(root, f, src, below):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen


def harness(root: Path, imports: Dict[str, Set[str]], text: Dict[str, str], rule: Optional[str] = None,
            graph: Optional[Dict[str, Set[str]]] = None, below: Optional[Dict[str, Set[str]]] = None) -> Set[str]:
    """What the harness loads, by `HARNESS_RULE` (CL-574). "static": conftest's closure over
    every edge of `graph` (the Index's, as before CL-574), else of `imports`. "one-hop": conftest's every import, then every import of those modules
    (conftest calls their functions), then only import-time edges onward."""
    rule = rule or HARNESS_RULE
    if rule not in HARNESS_RULES:
        raise ValueError(f"unknown harness rule {rule!r}")
    if "conftest.py" not in imports:
        return set()
    if rule == "static":
        return IG.closure(["conftest.py"], graph if graph is not None else imports)
    ring = set(imports["conftest.py"])
    seed = set(ring)
    for m in ring:
        seed |= imports.get(m, set())
    eager: Dict[str, Set[str]] = {}

    def edges(f: str) -> Set[str]:
        if f not in eager:
            eager[f] = import_time_edges(root, f, text[f], below) if f in text else set()
        return eager[f]

    seen, stack = set(seed), list(seed)
    while stack:
        for d in edges(stack.pop()):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen | {"conftest.py"}


def _is_test(rel: str) -> bool:
    return rel.startswith("tests/") and Path(rel).name.startswith("test_")


class Index:
    """Each test file's closure under one arm of string edges (`ARMS`), built once."""

    def __init__(self, root, arm: str = ARM, scanned: Optional[dict] = None) -> None:
        if arm not in ARMS:
            raise ValueError(f"unknown arm {arm!r}")
        self.root, self.arm = Path(root), arm
        sc = scanned if scanned is not None else scan(self.root)
        self.text = sc["text"]
        self.graph: Dict[str, Set[str]] = {}
        for rel, imports in sc["imports"].items():
            strs = sc["strings"][rel] if (arm == "all" or (arm == "tests" and _is_test(rel))) else ()
            self.graph[rel] = set(imports) | set(strs)
        self.tests = sorted(f for f in self.graph
                            if f.startswith("tests/") and Path(f).name.startswith("test_"))
        self.closures = {t: IG.closure([t], self.graph) for t in self.tests}
        self.imports: Dict[str, Set[str]] = {k: set(v) for k, v in sc["imports"].items()}
        below = deep_names(self.root)
        self.harness = (harness(self.root, self.imports, self.text, graph=self.graph, below=below)
                        if "conftest.py" in self.graph else set())
        self.boot = boot(self.root, self.text, below)     # CL-1251

    def reach(self, path: str) -> Set[str]:
        """The repo files one test or gate file reaches, by the closure that SELECTS it
        (CL-560's leftover: the §28.D attribution in `tools/promote.py` reads this, so a
        failing node is attributed through the same edges that chose it). A test reaches
        the harness too, since the harness runs for every test."""
        p = _posix(path)
        if p in self.closures:
            return self.closures[p] | self.harness | self.boot
        if p in self.graph:
            return IG.closure([p], self.graph)
        return {p}

    def mentions(self, path: str) -> Set[str]:
        """The Python files whose text names this file."""
        p = _posix(path)
        base = p.rsplit("/", 1)[-1]
        return {f for f, s in self.text.items() if p in s or base in s}


def direct(changed: Iterable[str], index: Index) -> List[str]:
    """The tests ONE step from a changed file (F139 / CL-625, arm N1 of
    `research/R-F139-selector-reach.md` §9.3): a changed test itself; a test whose own
    import or string edges name a changed `.py`; a test whose text names a changed
    non-Python file. No closure is taken, so the set stays the size of the nightly's
    budget. Measured at 01744ddb over 146 clusters: 2,759 test files, against the
    retired regex's 2,777, losing no test that imports or names a cluster file."""
    out: Set[str] = set()
    for c in {_posix(x) for x in changed}:
        if c in index.closures:
            out.add(c)
        if c.endswith(".py"):
            out |= {t for t in index.tests if c in index.graph.get(t, ())}
        else:
            out |= {t for t in index.mentions(c) if t in index.closures}
    return sorted(out)


_INDEXES: Dict[str, Index] = {}


def index_for(root) -> Index:
    """One Index per root per process. A build takes about 20 s and the nightly's
    `handoff_check.verify` asks once per cluster, so without this the nightly's run
    grew past its 840 s budget (found by `tests/test_health_nightly_smoke.py`). The
    tree a process reads is the tree it started on; only a long-lived process would
    care, and no standing loop imports this."""
    key = str(Path(root))
    if key not in _INDEXES:
        _INDEXES[key] = Index(root)
    return _INDEXES[key]


def select(changed: Iterable[str], root=None, *, index: Optional[Index] = None) -> dict:
    """{tests, why, whole_suite, version}. A changed test selects itself; a path
    nothing reaches selects nothing and is listed under `unreached`."""
    idx = index or Index(root)
    changed = sorted({_posix(c) for c in changed})
    why: Dict[str, List[str]] = {}
    boot_ = getattr(idx, "boot", set())
    whole = sorted(c for c in changed if c in WHOLE_SUITE_FILES or c in idx.harness or c in boot_)
    reached: Set[str] = set()

    def hit(test: str, because: str) -> None:
        why.setdefault(test, []).append(because)
        reached.add(because)

    for c in changed:
        if c in idx.tests:
            hit(c, c)
        if c.endswith(".py"):
            for t, cl in idx.closures.items():
                if c in cl:
                    hit(t, c)
        else:
            named = idx.mentions(c)
            for t, cl in idx.closures.items():
                direct = t in named
                via = (not c.lower().endswith(DOC_SUFFIXES)) and bool(cl & named)
                if direct or via:
                    hit(t, c)
    # a file the harness itself reads reaches every test, like the harness
    for c in changed:
        if not c.endswith(".py") and c not in whole and not c.lower().endswith(DOC_SUFFIXES) \
                and idx.mentions(c) & (idx.harness | boot_):
            whole.append(c)
    tests = list(idx.tests) if whole else sorted(why)
    return {"version": VERSION, "arm": idx.arm, "tests": tests, "why": {t: sorted(set(v)) for t, v in why.items()},
            "whole_suite": whole, "changed": changed,
            "unreached": sorted(set(changed) - reached - set(whole)),
            "of": len(idx.tests)}
