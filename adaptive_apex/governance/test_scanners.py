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

*(Dated addition, 2026-11-20, F74 / CL-980, session A6; research/R-CL980-scanner-package-folders.md:)* ONE run-time
folder is now read: a PACKAGE subfolder. When a scan's own statement names no top-level folder, the strings of its
enclosing top-level function (and the module constants that function reads) are read too, and a string naming a
folder of `adaptive_apex/` that holds a `.py` file (`runtime`, `data_vendors`, `health/x`) counts as that folder.
`decline_staleness.surface()` globs `PACKAGE / sub` for `sub in WATCHED`, which the statement rule could not read, so
a module arriving in `runtime/`, `execution/` or `data_vendors/` never met `tests/test_decline_staleness.py` at its
own close: the red landed in the next session's suite with no owner (CL-980; the re-read was done by a later session
at least eight times). Measured on the 25 package folders: 10 tests added, none lost. `PACKAGE_FOLDER_RULE = False`
reverts it in one word. Still not read: `os.walk`, `os.listdir`, and folders computed from data.

*(Dated addition, 2026-12-14, F74 / CL-1445, session A6; research/R-CL1445-glob-module-scans.md:)* a scan written as
the `glob` MODULE's function is now read too: `glob.glob(...)` / `glob.iglob(...)` (any alias, or the function
imported from `glob`). Its pattern is the literal path pieces of the argument joined by `/` (`os.path.join(root,
"data", "cache", "*.csv")` reads as `data/cache/*.csv`); where they name no top-level folder, as in
`readback_census.load`'s `glob.glob(os.path.join(root, pat))` for `pat in SCOPE`, each string of the statement or of
a module constant it reads that is itself a path under a top-level folder counts. A wildcard in a FOLDER segment
reads any depth below the part before it. Before this, the method form alone was read, the limits above did not
name the module form, and `tests/test_cl1065_readback_census.py` was never selected for a change in the folders it
reads (CL-1445, measured by A13 on 0f3aba67). `GLOB_MODULE_RULE = False` reverts it in one word. Still not read:
`os.walk`, `os.listdir`, `git ls-files`, and patterns built from data.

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

#: F74 / CL-980: the one package whose subfolders a run-time folder (`PACKAGE / sub`) is read against.
PACKAGE = "adaptive_apex"
#: F74 / CL-980: read a package subfolder named in a scan's enclosing function; False reverts it in one word.
PACKAGE_FOLDER_RULE = True
#: F74 / CL-1445: read a scan written as the `glob` module's function; False reverts it in one word.
GLOB_MODULE_RULE = True


def package_folders(root) -> frozenset:
    """Every folder of `PACKAGE`, relative to it, that holds a `.py` file at any depth (`runtime`, `health/x`).

    Derived from the `.py` paths alone, which `test_index_cache.universe` digests, so a cached scan is never read
    against a different set of folders."""
    pkg = Path(root) / PACKAGE
    if not PACKAGE_FOLDER_RULE or not pkg.is_dir():
        return frozenset()
    out: Set[str] = set()
    for p in pkg.rglob("*.py"):
        parts = p.relative_to(pkg).parts[:-1]
        if "__pycache__" in parts:
            continue
        for i in range(1, len(parts) + 1):
            out.add("/".join(parts[:i]))
    return frozenset(out)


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


def _glob_aliases(tree: ast.AST) -> Tuple[Set[str], Set[str]]:
    """CL-1445: (names bound to the `glob` module, names bound to its `glob` / `iglob` functions)."""
    mods: Set[str] = set()
    fns: Set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.asname or a.name for a in n.names if a.name == "glob"}
        elif isinstance(n, ast.ImportFrom) and n.module == "glob":
            fns |= {a.asname or a.name for a in n.names if a.name in ("glob", "iglob")}
    return mods, fns


def _is_module_glob(c: ast.Call, mods: Set[str], fns: Set[str]) -> bool:
    f = c.func
    if isinstance(f, ast.Attribute) and f.attr in ("glob", "iglob"):
        return isinstance(f.value, ast.Name) and f.value.id in mods
    return isinstance(f, ast.Name) and f.id in fns


def _path_parts(node: ast.AST, consts: Dict[str, Set[str]]) -> List[str]:
    """The literal path pieces of a pattern expression, in source order: string constants, a module constant with
    ONE string value, the arguments of `os.path.join` / `Path(...)` / `str(...)`, and both sides of `/` or `+`.
    Anything else (a root, a loop variable, an f-string) contributes nothing."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.Name) and len(consts.get(node.id, ())) == 1:
        return [next(iter(consts[node.id]))]
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):
        return _path_parts(node.left, consts) + _path_parts(node.right, consts)
    if isinstance(node, ast.Call):
        return [p for a in node.args for p in _path_parts(a, consts)]
    return []


def _spec_of(path: str, recursive: bool, tops: Set[str]):
    """A path pattern `folder/.../pattern` as a Spec, or None when its first segment is no top-level folder. A
    folder segment holding a wildcard (`**`, `*`) cuts the folder there and reads any depth (a wider selection,
    never a narrower one)."""
    segs = [s for s in path.replace("\\", "/").split("/") if s and s != "."]
    if len(segs) < 2 or segs[0] not in tops:
        return None
    folder = segs[:-1]
    for i, s in enumerate(folder):
        if any(ch in s for ch in "*?["):
            folder, recursive = folder[:i], True
            break
    if not folder:
        return None
    return (("/".join(folder),), segs[-1], bool(recursive))


def _module_glob_specs(c: ast.Call, st: ast.AST, consts: Dict[str, Set[str]], tops: Set[str]) -> Set[Spec]:
    """CL-1445: the scans of one `glob.glob(...)` / `glob.iglob(...)` call. The pattern's literal pieces joined by
    `/`; when they name no top-level folder (the pattern is a loop variable, `os.path.join(root, pat)` over a
    module constant), every string of the statement, and of the module constants it reads, that is itself a path
    under a top-level folder."""
    if not c.args:
        return set()
    rec = any(k.arg == "recursive" and isinstance(k.value, ast.Constant) and k.value.value is True
              for k in c.keywords)
    out: Set[Spec] = set()
    joined = "/".join(p.strip("/") for p in _path_parts(c.args[0], consts) if p.strip("/"))
    spec = _spec_of(joined, rec, tops) if joined else None
    if spec is not None:
        return {spec}
    for s in _strings(st, consts):
        if "/" in s:
            spec = _spec_of(s, rec, tops)
            if spec is not None:
                out.add(spec)
    return out


def function_scans(src: str, tops: Set[str], subs: frozenset = frozenset()) -> Dict[str, Set[Spec]]:
    """{top-level function name, or MODULE: the scans it makes}, same-module calls followed to a fixed point.

    `subs` (CL-980): `package_folders` of the root. A scan whose statement names no top-level folder takes, from
    its enclosing top-level function's strings, each one that IS a package subfolder, as `PACKAGE/<sub>`."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    consts = _module_constants(tree)
    mods, fns = _glob_aliases(tree)
    out: Dict[str, Set[Spec]] = {}

    def visit(body, owner: str, scope) -> None:
        for st in body:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                top = owner == MODULE
                visit(st.body, st.name if top else owner, st if top else scope)
                continue
            if isinstance(st, ast.ClassDef):
                visit(st.body, owner, scope)
                continue
            for c in ast.walk(st):
                if GLOB_MODULE_RULE and isinstance(c, ast.Call) and _is_module_glob(c, mods, fns):
                    for spec in _module_glob_specs(c, st, consts, tops):
                        out.setdefault(owner, set()).add(spec)
                    continue
                if (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in ("glob", "rglob")
                        and c.args and isinstance(c.args[0], ast.Constant) and isinstance(c.args[0].value, str)):
                    folders = {s.strip("/").split("/")[0] for s in _strings(st, consts)} & tops
                    if not folders and subs:
                        folders = {f"{PACKAGE}/{s}" for s in _strings(scope if scope is not None else st, consts)
                                   if s in subs}
                    if folders:
                        out.setdefault(owner, set()).add((tuple(sorted(folders)), c.args[0].value,
                                                          c.func.attr == "rglob"))
    visit(tree.body, MODULE, None)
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
    for folder in folders:                      # a top-level folder, or `PACKAGE/<sub>` (CL-980)
        if rel.startswith(folder + "/"):
            rest = rel[len(folder) + 1:]
            if rest and fnmatch.fnmatch(rel.rsplit("/", 1)[-1], pattern) and (recursive or "/" not in rest):
                return True
    return False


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
    subs = package_folders(root)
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
                cache[rel] = function_scans(src, tops, subs)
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
