"""Import closure by AST — the ONE implementation of "what code does this
script actually run?", shared by the daemon manager's change-watch and the
learning-wire audit.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/daemon_manager.py`
watched a HAND-LISTED four shared files plus each loop's own script, so a
loop kept running stale code whenever a commit touched any of the other
modules it imports. Measured over the 174 commits of the 30 days to
2026-09-18 (addendum 305): the tester's import closure is 50 files and 43
of those commits touched it; the hand list caught 15. Twenty-eight commits
changed code the tester was running and nothing restarted it — the "loops
ran four commits behind" defect of addendum 288, item 6, measured rather
than remembered. The audit `scripts/mc_learning_wire_audit.py` had
meanwhile built its own closure walker; two walkers is R-002's shape, so
this module is the one and both call it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE: it also derives the scripts a
loop SUBPROCESSES (`loop_tester` runs three runners; `loop_fabric` runs
`run_prospecting`) from the string constants in the script, so a runner's
own closure is watched too — a hand list would have missed those exactly
as it missed the modules.

Reaching = transitive `import` / `from ... import` resolution to a file
under `<repo>/adaptive_apex/`, never by grep: grep finds the word in a
docstring and calls it an import. Only first-party modules are followed;
the standard library and third parties are not "code the loop runs" in the
sense a change-watch cares about (they change by upgrade, not by commit).

FIRST-PARTY IS MORE THAN ONE PACKAGE (I05 HC-CLOSURE-SCRIPTS, 2026-10-02).
The walker kept only names beginning `adaptive_apex`, so the creation loop's
`import scripts.run_specifications as rs` — the rule engine it runs every
cell through — was dropped and its closure read 89 files without it. The
daemon manager's watch set is this closure: the creation daemon was not
restarted when the rule engine changed (fault log CL-86). A module under
`scripts/` or `tools/` is first-party too, and so is a script's SIBLING
imported by its bare name, which is how a script run from that folder
imports its neighbours.

DETERMINISM: no clock, no randomness; pure functions over files on disk. A
missing file resolves to nothing rather than raising, so a caller with a
redirected root (the daemon tests point ROOT at a temp dir) degrades to an
empty closure, never an error.
"""

from __future__ import annotations

import ast
import pathlib
from typing import Iterable, List, Set, Tuple

FIRST_PARTY = "adaptive_apex"
#: Top-level names that are this repo's own code. `tests` is not here: a
#: loop does not run its tests.
FIRST_PARTY_ROOTS = (FIRST_PARTY, "scripts", "tools")


def _package_of(path: pathlib.Path, repo: pathlib.Path | None) -> List[str]:
    """Dotted package parts of the file's own package, relative to repo."""
    if repo is None:
        return []
    try:
        rel = path.resolve().relative_to(pathlib.Path(repo).resolve())
    except ValueError:
        return []
    parts = list(rel.parent.parts)
    return parts if parts and parts[0] == FIRST_PARTY else []


def imports_of(path: pathlib.Path, repo: pathlib.Path | None = None
               ) -> Set[str]:
    """Dotted module names this file imports, first-party only, by AST.

    DEFECT FOUND BY THE FIRST RUN OF THIS MODULE'S OWN TESTS, KEPT AS A
    NOTE (addendum 305): the first version kept only `level == 0` imports,
    so every RELATIVE import inside the package — 141 statements across 52
    files, measured — was invisible and the closure under-counted. A
    relative import is resolved against the importing file's own package
    (`repo` is needed for that; without it, relative imports are skipped
    and the caller gets the absolute-only closure it used to).
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError, ValueError):
        return set()
    mods: Set[str] = set()
    pkg = _package_of(path, repo)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                mods.add(a.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    mods.add(node.module)
                    for a in node.names:
                        mods.add(f"{node.module}.{a.name}")
            elif pkg:
                base = pkg[:len(pkg) - (node.level - 1)] if node.level > 1 else pkg
                if not base:
                    continue
                stem = ".".join(base + ([node.module] if node.module else []))
                mods.add(stem)
                for a in node.names:
                    mods.add(f"{stem}.{a.name}")
    out = {m for m in mods if m.split(".")[0] in FIRST_PARTY_ROOTS}
    # A sibling imported by its bare name, from a script folder.
    if repo is not None and path.parent.name in FIRST_PARTY_ROOTS[1:]:
        try:
            in_repo = path.resolve().parent.parent == pathlib.Path(repo).resolve()
        except OSError:
            in_repo = False
        if in_repo:
            for m in mods:
                root = m.split(".")[0]
                if (root not in FIRST_PARTY_ROOTS
                        and (path.parent / f"{root}.py").is_file()):
                    out.add(f"{path.parent.name}.{root}")
    return out


def module_path(module: str, repo: pathlib.Path) -> pathlib.Path | None:
    """`a.b.c` -> `<repo>/a/b/c.py` or `<repo>/a/b/c/__init__.py`, or None."""
    base = repo.joinpath(*module.split("."))
    if base.with_suffix(".py").is_file():
        return base.with_suffix(".py")
    if (base / "__init__.py").is_file():
        return base / "__init__.py"
    return None


#: Folders a `.py` named by a string constant is looked for in, in order.
#: CL-86's second miss (F22, 2026-10-09): `l_emitter` loads
#: `tools/sectiongraph.py` BY PATH (`spec_from_file_location`), which no
#: import statement names and which the scripts-only lookup could not see.
PATH_LOADED_ROOTS = ("scripts", "tools")


def subprocessed_scripts(path: pathlib.Path, repo: pathlib.Path
                         ) -> List[pathlib.Path]:
    """First-party `.py` files this file names as a string constant — the
    scripts it hands to `subprocess`, and the files it loads BY PATH. A bare
    name (`"t1_paper_run.py"`) and a path (`"scripts/run_prospecting.py"`)
    both resolve, under each of `PATH_LOADED_ROOTS`; anything that does not
    exist on disk is ignored.

    An OVER-approximation by construction — a constant that only MENTIONS a
    file is followed too. That direction is deliberate: a watch set that
    holds an extra file costs a restart when it changes; one that misses a
    file runs stale code (Mokhov, Mitchell & Peyton Jones, "Build systems à
    la carte", JFP 2020, A: an over-approximation of dependencies is safe
    "but not vice versa")."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError, ValueError):
        return []
    out: List[pathlib.Path] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and node.value.endswith(".py"):
            name = node.value.replace("\\", "/").split("/")[-1]
            for folder in PATH_LOADED_ROOTS:
                cand = repo / folder / name
                if cand.is_file() and cand.resolve() != path.resolve():
                    out.append(cand)
    return sorted(set(out))


def package_inits(module: str, repo: pathlib.Path) -> List[pathlib.Path]:
    """The `__init__.py` of every package ABOVE `module`, outermost first.

    CL-86's first miss (F22, 2026-10-09), found by importing each registered
    loop in a fresh process and comparing what LOADED with this closure:
    importing `a.b.c` runs `a/__init__.py` and `a/b/__init__.py` first (the
    Python Language Reference, "The import system", §5.4.2), and the walker
    read neither. Seven package `__init__` files import code, so the
    creation loop ran `compliance/sharia.py`, `compliance/purification.py`
    and `compliance/universe.py` — through `compliance/__init__.py` — with
    none of the three in its watch set."""
    parts = module.split(".")
    out = []
    for i in range(1, len(parts)):
        init = repo.joinpath(*parts[:i]) / "__init__.py"
        if init.is_file():
            out.append(init)
    return out


def closure(entries: Iterable[pathlib.Path], repo: pathlib.Path,
            *, follow_subprocesses: bool = True
            ) -> Tuple[Set[pathlib.Path], Set[str]]:
    """(files, modules): every first-party file reachable from `entries` by
    import, plus the subprocessed scripts and THEIR closures. `files`
    includes the entries themselves. Deterministic; cycles are fine."""
    files: Set[pathlib.Path] = set()
    modules: Set[str] = set()
    queue = [pathlib.Path(e) for e in entries if pathlib.Path(e).is_file()]
    # F72 / CL-227 (2026-10-16): an ENTRY that sits inside a package loads
    # that package's `__init__.py` whenever it is imported as a module
    # (`scripts.capture_venue_telemetry`), which is how the independent
    # oracle in tests/test_import_closure.py loads it. Every other loop
    # reached `scripts/__init__.py` through some `scripts.x` import of its
    # own; the first loop that imported nothing from the package was the
    # first the walker under-approximated. An over-approximation, by the
    # walker's own rule: watching a package init a path-run never loads
    # costs one restart on a file that is empty today and never hides one.
    for e in list(queue):
        init = e.resolve().parent / "__init__.py"
        try:
            under_repo = init.is_relative_to(repo.resolve())
        except (AttributeError, ValueError):
            under_repo = False
        if under_repo and init.is_file():
            queue.append(init)
    while queue:
        cur = queue.pop()
        rc = cur.resolve()
        if rc in files:
            continue
        files.add(rc)
        for mod in imports_of(cur, repo):
            base = mod
            p = None
            while base:
                p = module_path(base, repo)
                if p is not None:
                    break
                base = base.rsplit(".", 1)[0] if "." in base else ""
            if p is None or base in modules:
                continue
            modules.add(base)
            queue.append(p)
            queue.extend(package_inits(base, repo))
        if follow_subprocesses:
            queue.extend(subprocessed_scripts(cur, repo))
    return files, modules


def closure_relpaths(entries: Iterable[str], repo) -> List[str]:
    """Convenience for callers that think in repo-relative POSIX paths."""
    repo = pathlib.Path(repo).resolve()
    files, _ = closure([repo / e for e in entries], repo)
    out = []
    for f in files:
        try:
            out.append(f.relative_to(repo).as_posix())
        except ValueError:
            continue
    return sorted(out)
