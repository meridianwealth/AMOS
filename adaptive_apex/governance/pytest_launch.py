"""A pytest SELECTION is handed to pytest by file, never on the command line (F241 / CL-899).

THE GAP, NAMED. Every launcher in this estate passed its selected tests as
command-line arguments. Windows allows one command line 32,767 characters
(primary source: Microsoft, CreateProcessW, `lpCommandLine`: "The maximum
length of this string is 32,767 characters, including the Unicode terminating
null character"), and a selection grows with the suite: on 2026-11-20 the 1028
`tests/test_*.py` paths of the tree, joined by spaces, were 35,206 characters
(measured, session A13). A close whose selection was most of the suite died at
the launch, three runs of three, with `[WinError 206] The filename or
extension is too long` and no verdict
(`data/governance/close_runs/F161-20261117T004837Z-208-run3.txt`).

WHAT THIS DOES. `selection_args` writes the selection to a file, one per
line, and returns the single argument `@<file>` that pytest reads in its
place (pytest's own "read arguments from file", in pytest since 8.2; this
estate runs 9.0.3, checked 2026-11-20). The launch line is then the same
length for one test and for ten thousand. `by_file` is the same with its own
temporary folder, for a caller that has none.

WHAT IT REFUSES. A selection entry that pytest would read as something other
than one test: an empty one, one starting with `-` (an option) or `@` (a
second file), or one holding a line break. Options stay on the command line,
where a reader of the launch can see them.

THE CENSUS. `census` reads every pytest command line built as a list in
`adaptive_apex/`, `tools/` and `scripts/` and names each starred element that
is neither this module's output nor declared in `BOUNDED_SPLATS` with the
reason it cannot grow. Its limit: it reads a list literal that holds the word
`pytest`; a command line assembled in pieces (`cmd += [...]`) is not seen.
"""

from __future__ import annotations

import ast
import contextlib
import tempfile
from pathlib import Path
from typing import Dict, Iterator, List, Sequence, Tuple

#: Microsoft, CreateProcessW, `lpCommandLine` (primary source, cited above)
WINDOWS_COMMAND_LINE_LIMIT = 32767

#: pytest reads `@path` as "the arguments are the lines of this file"
FROM_FILE_PREFIX = "@"

SELECTION_BASENAME = "selection.txt"


def selection_args(tests: Sequence[str], folder) -> List[str]:
    """The argument(s) that hand `tests` to pytest: `["@<folder>/selection.txt"]`,
    the file written here, or `[]` for an empty selection (pytest then runs as
    it does with no test named, exactly as before). The caller owns `folder`
    and keeps it until the run has ended: a worker of the pool reads the file
    again."""
    tests = [str(t) for t in tests]
    for t in tests:
        if not t or t[0] in "-@" or "\n" in t or "\r" in t or t != t.strip():
            raise ValueError(f"not one test path or node id, so it is not passed by file: {t!r}")
    if not tests:
        return []
    path = Path(folder).resolve() / SELECTION_BASENAME
    data = ("\n".join(tests) + "\n").encode("utf-8")
    with open(path, "wb") as fh:            # bytes: one test per line on every platform
        fh.write(data)
    return [FROM_FILE_PREFIX + str(path)]


def selection_of(argv: Sequence[str]) -> List[str]:
    """The selection a launch line hands pytest: the lines of each `@file` it
    names, read now. For a reader of a launch (a test's stand-in for the run):
    the file lives only as long as the run does."""
    out: List[str] = []
    for a in argv:
        a = str(a)
        if a.startswith(FROM_FILE_PREFIX):
            out += Path(a[len(FROM_FILE_PREFIX):]).read_text(encoding="utf-8").splitlines()
    return out


@contextlib.contextmanager
def by_file(tests: Sequence[str]) -> Iterator[List[str]]:
    """`selection_args` in a temporary folder of its own, removed on exit."""
    with tempfile.TemporaryDirectory(prefix="amos_pytest_sel_") as d:
        yield selection_args(tests, d)


# --------------------------------------------------------------------------
# The census.
# --------------------------------------------------------------------------

CENSUS_ROOTS = ("adaptive_apex", "tools", "scripts")

#: (file, function, starred expression) -> why it cannot outgrow a command line
BOUNDED_SPLATS: Dict[Tuple[str, str, str], str] = {
    ("adaptive_apex/governance/handoff_check.py", "run_pytest", "TDL.PLUGIN_ARGS"):
        "a constant: the deadline plugin's own arguments",
    ("adaptive_apex/governance/handoff_check.py", "run_pytest", "par or []"):
        "the pool's arguments and one --deselect per SERIAL_ONLY node, a constant list",
    ("adaptive_apex/governance/handoff_check.py", "run_pytest",
     "['--durations=0', '--durations-min=0'] if durations else []"):
        "two fixed flags or none (F345 / CL-1540 O4: a probe's node seconds), a constant list",
    ("adaptive_apex/health/full_assurance.py", "runner", "ns"):
        "the nodes of ACCEPTANCE_MATRIX, a constant of the module",
    ("tools/release.py", "run_suite", "TDL.PLUGIN_ARGS"):
        "a constant: the deadline plugin's own arguments",
    ("tools/release.py", "run_suite", "_LN.serial_nodes()"):
        "the manifest's serial-only nodes, a short committed list",
    ("scripts/mc_f100_vault_readers.py", "_pytest_cmd", "args"):
        "the gate's own probe files, a handful it writes itself",
    ("scripts/mc_f139_selector_reach.py", "probe", "extra"):
        "the gate's own options for one configuration; its two probe files are literals",
}


def _splats(tree: ast.AST) -> List[Tuple[str, str, bool]]:
    """(function, starred expression, is it this module's output) for every
    starred element of a list or tuple literal that holds the word `pytest`."""
    out: List[Tuple[str, str, bool]] = []

    def walk(node: ast.AST, fn: str, ours: frozenset) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = node.name
            bound = set()
            for sub in ast.walk(node):
                if isinstance(sub, ast.With):
                    for item in sub.items:
                        if ("by_file(" in ast.unparse(item.context_expr)
                                and isinstance(item.optional_vars, ast.Name)):
                            bound.add(item.optional_vars.id)
            ours = frozenset(bound)
        if isinstance(node, (ast.List, ast.Tuple)) and any(
                isinstance(e, ast.Constant) and e.value == "pytest" for e in node.elts):
            for e in node.elts:
                if isinstance(e, ast.Starred):
                    text = ast.unparse(e.value)
                    out.append((fn, text, "selection_args(" in text or text in ours))
        for child in ast.iter_child_nodes(node):
            walk(child, fn, ours)

    walk(tree, "<module>", frozenset())
    return out


def census(repo) -> Dict[str, object]:
    """`undeclared`: starred elements of a pytest command line that are neither
    passed by file nor in `BOUNDED_SPLATS`; `stale`: declared and no longer in
    the code; `by_file`: how many go through this module."""
    repo = Path(repo)
    undeclared: List[Tuple[str, str, str]] = []
    seen = set()
    n_by_file = 0
    for top in CENSUS_ROOTS:
        for p in sorted((repo / top).rglob("*.py")) if (repo / top).is_dir() else []:
            try:
                tree = ast.parse(p.read_bytes())
            except SyntaxError:
                continue
            rel = p.relative_to(repo).as_posix()
            for fn, text, ours in _splats(tree):
                key = (rel, fn, text)
                if ours:
                    n_by_file += 1
                elif key in BOUNDED_SPLATS:
                    seen.add(key)
                else:
                    undeclared.append(key)
    return {"undeclared": sorted(set(undeclared)),
            "stale": sorted(k for k in BOUNDED_SPLATS if k not in seen),
            "by_file": n_by_file}
