"""THE TESTS THAT SCAN A FOLDER — what a close must run when a file lands in one (F140 / CL-677; pre-registration E4
in `research/R-F140-rerun-pin-and-env-label.md`).

`test_select` selects a test when its import closure, or a file name in its strings, meets a changed file. A census
reads a folder BY GLOB and names no file, so a NEW `scripts/mc_*.py` met no closure, and the close that added it
never ran the census it broke. A2's `mc_f22_sixth_fold.py` turned `test_git_env_census` red for every later close
that way, and on 2026-11-12 A1's new `mc_cl616_robust_szz.py` did it again.

THE RULE, measured before it was built (the note's table): a test SCANS a path when
  * its own code holds a scan the path matches, or
  * it uses BY NAME a function of a module it imports directly, and that function scans the path, itself or
    through a same-module call by bare name (`git_env.census` -> `tracked_sources` -> `rglob("*.py")`).
A scan is a `.glob(PAT)` / `.rglob(PAT)` call with a literal pattern; its folders are the repository's top-level
folders named by a string in the same statement, or by a module-level constant that statement reads. `glob` matches
one level, `rglob` any depth. The coarser rules (any module in the closure, or one import hop) selected most of the
suite, because `git_env` and `citation_check` are imported for other reasons.

What it does NOT see, stated: a scan by `os.walk`, `os.listdir` or `git ls-files` alone; a pattern or folder built
at run time; a scanning function reached through another module. Each is a miss in the safe direction for the
selection (the census still runs nightly), never a wrong selection.

Pure apart from reading source files; no clock, no git.
"""
from __future__ import annotations

import ast
import fnmatch
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

#: (folders, pattern, recursive)
Spec = Tuple[Tuple[str, ...], str, bool]
MODULE = "<module>"


def _module_constants(tree: ast.Module) -> Dict[str, Set[str]]:
    out: Dict[str, Set[str]] = {}
    for st in tree.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            v = {n.value for n in ast.walk(st.value) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
            if v:
                out[st.targets[0].id] = v
    return out


def _strings(node: ast.AST, consts: Dict[str, Set[str]]) -> Set[str]:
    out: Set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.add(n.value)
        elif isinstance(n, ast.Name) and n.id in consts:
            out |= consts[n.id]
    return out


def function_scans(src: str, tops: Set[str]) -> Dict[str, Set[Spec]]:
    """{top-level function name, or MODULE: the scans it makes}, same-module calls followed to a fixed point."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    consts = _module_constants(tree)
    out: Dict[str, Set[Spec]] = {}

    def visit(body, owner: str) -> None:
        for st in body:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                visit(st.body, st.name if owner == MODULE else owner)
                continue
            if isinstance(st, ast.ClassDef):
                visit(st.body, owner)
                continue
            for c in ast.walk(st):
                if (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in ("glob", "rglob")
                        and c.args and isinstance(c.args[0], ast.Constant) and isinstance(c.args[0].value, str)):
                    folders = {s.strip("/").split("/")[0] for s in _strings(st, consts)} & tops
                    if folders:
                        out.setdefault(owner, set()).add((tuple(sorted(folders)), c.args[0].value,
                                                          c.func.attr == "rglob"))
    visit(tree.body, MODULE)
    calls = {st.name: {n.func.id for n in ast.walk(st) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
             for st in tree.body if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef))}
    changed = True
    while changed:
        changed = False
        for f, callees in calls.items():
            for c in callees:
                if c in out and not out[c] <= out.get(f, set()):
                    out.setdefault(f, set()).update(out[c])
                    changed = True
    return out


def matches(spec: Spec, rel: str) -> bool:
    folders, pattern, recursive = spec
    top, _, rest = rel.partition("/")
    return top in folders and bool(rest) and fnmatch.fnmatch(rel.rsplit("/", 1)[-1], pattern) \
        and (recursive or "/" not in rest)


def _used_names(tree: ast.AST) -> Set[str]:
    out: Set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.ImportFrom):
            out |= {a.name for a in n.names}
    return out


def _scans_json(scans: Dict[str, Set[Spec]]) -> Dict[str, list]:
    return {o: sorted([list(f), p, r] for f, p, r in s) for o, s in scans.items()}


def _scans_back(v: Dict[str, list]) -> Dict[str, Set[Spec]]:
    return {o: {(tuple(f), p, bool(r)) for f, p, r in s} for o, s in v.items()}


def scanners(changed: Iterable[str], root, cache=None) -> Dict[str, List[str]]:
    """{test: [the changed paths it scans]} for every test under `root`/tests that scans a changed path.

    CL-754: each file's scans, a test's names in use and its import edges are read from `test_index_cache` when the
    file's text, the tree's universe (which holds the top-level folders a scan is read against) and the readers'
    code are unchanged; `cache` as in `test_select.scan`."""
    from adaptive_apex.governance import test_index_cache as TIC
    from adaptive_apex.governance import test_select as TS
    root = Path(root)
    changed = sorted({str(c).replace("\\", "/") for c in changed})
    if not changed:
        return {}
    disk = cache if cache is not None else TIC.Cache(root)
    tops = {p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")}
    tools, scripts = TS._names(root, "tools"), TS._names(root, "scripts")
    tdir = root / "tests"
    helpers = {p.stem for p in tdir.glob("*.py") if not p.name.startswith("test_")} if tdir.is_dir() else set()
    cache: Dict[str, Dict[str, Set[Spec]]] = {}

    def scans_of(rel: str, src=None) -> Dict[str, Set[Spec]]:
        if rel not in cache:
            f = root / rel
            if src is None and not f.is_file():
                cache[rel] = {}
                return cache[rel]
            src = src if src is not None else f.read_text(encoding="utf-8", errors="replace")
            got = disk.get(rel, src, "scans")
            if got is not None:
                cache[rel] = _scans_back(got)
            else:
                cache[rel] = function_scans(src, tops)
                disk.put(rel, src, "scans", _scans_json(cache[rel]))
        return cache[rel]

    out: Dict[str, List[str]] = {}
    for t in sorted(tdir.glob("test_*.py")) if tdir.is_dir() else []:
        rel = t.relative_to(root).as_posix()
        src = t.read_text(encoding="utf-8", errors="replace")
        used_got = disk.get(rel, src, "used")
        if used_got is False:                           # a test that does not parse, as read before
            continue
        if used_got is None:
            try:
                tree = ast.parse(src)
            except SyntaxError:
                disk.put(rel, src, "used", False)
                continue
            used = _used_names(tree)
            disk.put(rel, src, "used", sorted(used))
        else:
            used = set(used_got)
        specs: Set[Spec] = set()
        for s in scans_of(rel, src).values():
            specs |= s
        edges = disk.get(rel, src, "edges")
        if edges is not None:
            imports = set(edges[0])
        else:
            imports, strs = TS.direct_edges(root, rel, src, tools, scripts, helpers)
            disk.put(rel, src, "edges", [sorted(imports), sorted(strs)])
        for m in imports:
            for owner, s in scans_of(m).items():
                if owner != MODULE and owner in used:
                    specs |= s
        hit = [c for c in changed if any(matches(sp, c) for sp in specs)]
        if hit:
            out[rel] = hit
    disk.save()
    return out
