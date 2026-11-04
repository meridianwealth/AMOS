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
imports, and the files that configure pytest or pin the environment. A hub module
selects most of the suite; a change to a hub is a change to everything (the note's
B2). The selector never caps that.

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

VERSION = "test-select-3"
#: Which string edges count: `none`, `tests` (a test's own), `all`. Set by the
#: pre-registered rule in `research/R-CL554-suite-time-build.md` §2, read in §3.
ARMS = ("none", "tests", "all")
ARM = "tests"
#: Paths whose change reaches every test whatever imports them.
WHOLE_SUITE_FILES = frozenset({"conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini",
                               "requirements.txt", "requirements.lock", "tests/conftest.py",
                               # the root package markers every import runs
                               "adaptive_apex/__init__.py", "scripts/__init__.py", "tests/__init__.py",
                               "tests/live_state_tests.json", "tests/live_store_exemptions.json"})
#: A changed file of these kinds selects only the tests that mention it themselves.
DOC_SUFFIXES = (".md", ".txt", ".xlsx", ".pdf", ".png", ".html")
_PATH_IN_STRING = re.compile(r"(?:^|[^A-Za-z0-9_])((?:scripts|tools|adaptive_apex(?:[/\\][A-Za-z0-9_]+)*)"
                             r"[/\\][A-Za-z0-9_]+\.py)\b")
_BARE_PY = re.compile(r"^([A-Za-z0-9_]+)\.py$")
_DOTTED_TOOL = re.compile(r"^(tools|scripts)\.([A-Za-z0-9_]+)$")


def _posix(p: str) -> str:
    return p.replace("\\", "/")


def _names(root: Path, sub: str) -> Set[str]:
    d = root / sub
    return {p.stem for p in d.glob("*.py")} if d.is_dir() else set()


def direct_edges(root: Path, rel: str, src: str, tools: Set[str], scripts: Set[str],
                 helpers: Set[str]) -> Tuple[Set[str], Set[str]]:
    """(the repo files `rel` imports, the repo files it names in a string)."""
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

    def bare(stem: str, into: Set[str]) -> None:
        # `import x` after a sys.path insert, or `"x.py"` joined onto a folder: every
        # folder that holds the name, because the analysis cannot see which was meant
        for top, names in (("tools", tools), ("scripts", scripts), ("tests", helpers)):
            if stem in names:
                named(top, stem, into)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                parts = a.name.split(".")
                if len(parts) == 2:
                    named(parts[0], parts[1], out)
                elif len(parts) == 1:
                    bare(parts[0], out)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            parts = node.module.split(".")
            if len(parts) == 1:
                if parts[0] in ("tools", "scripts", "tests"):
                    for a in node.names:
                        named(parts[0], a.name, out)
                else:
                    bare(parts[0], out)
            elif len(parts) == 2:
                named(parts[0], parts[1], out)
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
                named(m.group(1), m.group(2), strs)

    def real(fs: Set[str]) -> Set[str]:
        return {f for f in fs if f != rel and (root / f).is_file()}
    return real(out), real(strs)


def scan(root) -> dict:
    """Every Python file's text and its two kinds of edge. The slow half of an Index."""
    root = Path(root)
    tools, scripts = _names(root, "tools"), _names(root, "scripts")
    tdir = root / "tests"
    helpers = {p.stem for p in tdir.glob("*.py") if not p.name.startswith("test_")} if tdir.is_dir() else set()
    files: List[str] = []
    for sub, pat in (("adaptive_apex", "**/*.py"), ("scripts", "*.py"), ("tools", "*.py"),
                     ("tools/hooks", "*.py"), ("tests", "*.py")):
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
        out["imports"][rel], out["strings"][rel] = direct_edges(root, rel, src, tools, scripts, helpers)
    return out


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
        self.harness = IG.closure(["conftest.py"], self.graph) if "conftest.py" in self.graph else set()

    def mentions(self, path: str) -> Set[str]:
        """The Python files whose text names this file."""
        p = _posix(path)
        base = p.rsplit("/", 1)[-1]
        return {f for f, s in self.text.items() if p in s or base in s}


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
    whole = sorted(c for c in changed if c in WHOLE_SUITE_FILES or c in idx.harness)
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
                and idx.mentions(c) & idx.harness:
            whole.append(c)
    tests = list(idx.tests) if whole else sorted(why)
    return {"version": VERSION, "arm": idx.arm, "tests": tests, "why": {t: sorted(set(v)) for t, v in why.items()},
            "whole_suite": whole, "changed": changed,
            "unreached": sorted(set(changed) - reached - set(whole)),
            "of": len(idx.tests)}
