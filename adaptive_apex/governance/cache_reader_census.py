"""Which standing-loop code reads the series cache with a PLAIN open? — CL-351.

**THE GAP, NAMED BEFORE THE BUILD (R3).** F98 (CL-336) publishes a cache CSV
and its sidecar by renaming staged files over them. A Windows reader that
opens a file without FILE_SHARE_DELETE — Python's plain `open`, `Path.open`,
`read_text`, `read_bytes` — refuses that rename for as long as it holds the
file (A, Microsoft CreateFileW: "Delete access allows both delete and rename
operations"), and measured here one plain read of the largest cache file
holds it 443 ms against the writer's 311 ms retry budget. Before CL-351 the
publish then wrote the pair IN PLACE (R-F98-2), which a restart's kill
tears; after it the publish DEFERS, which is never torn but leaves every
other plain reader on the OLD pair until a recovery applies it. Under
contention (`adaptive_apex/runtime/kill_trial.py` `arm_contend_journal`'s
companion measurement) three plain readers left 15 of 16 publishes deferred;
three share-delete readers, 0 of 1,147. Nothing listed which loop code reads
the cache plainly, so nothing could keep a new plain reader out.

**WHAT IT DOES.** Over each standing loop's reach (the F98 census's own
`loop_reach`, so the two censuses cannot disagree about what runs) it finds
every READ site — builtin `open` (and `io.open`) in a read mode, a method
`.open(...)` in a read mode, `.read_text(...)`, `.read_bytes(...)` — and
calls it a CACHE read when the file it names is the cache's:
  * its own expression names the cache (`CACHE`, `CACHE_DIR`, `cache_dir`,
    `cache_path(`, `companion_path(`, `_cache_file(`, `_cache_path(`, a
    `"cache"` path segment, `data/cache`, a `.provenance.json` sidecar), or
    a name assigned from such an expression in the same function (one hop,
    as F98's temp rule); or
  * it sits in a function listed in `CACHE_READER_FUNCTIONS` — a reader
    handed its path by a caller, which no syntax rule can see; each entry
    names the caller that hands it a cache path, checked by reading it.
A cache read through `durable_replace.open_shared`, `read_shared_text`,
`read_shared_bytes` or the door (`market_data._read_cached`,
`market_data.read_sidecar`) is SHARED. Any other cache read is a FINDING
unless declared in `DECLARED_SITES` with a checked reason.

**THE HONEST LIMITS, CARRIED.** Static, so it over-approximates what runs and
cannot follow a path through an object attribute or a callable; a reader
handed a cache path that is not in `CACHE_READER_FUNCTIONS` is invisible.
The dynamic check is the publish itself: every deferral is recorded with the
processes holding the file (Restart Manager), so a plain reader this census
missed is NAMED by the record the first time it blocks a publish.

DETERMINISM: pure functions over files; no clock, no randomness.
"""
from __future__ import annotations

import ast
import pathlib
import re
from typing import Dict, List, Optional, Set, Tuple

from adaptive_apex.governance import store_write_census as _swc

REPO = pathlib.Path(__file__).resolve().parents[2]

PLAIN, SHARED = "PLAIN", "SHARED"

_CACHE = re.compile(r"\bCACHE\b|CACHE_DIR|cache_dir|cache_path\(|companion_path\(|_cache_file\(|"
                    r"_cache_path\(|[\"']cache[\"']|data/cache|provenance\.json|\bcache\b")
_SHARED_CALLS = frozenset(("open_shared", "read_shared_text", "read_shared_bytes",
                           "_read_cached", "read_sidecar"))

#: (file, function) -> the caller that hands it a cache path, read in code.
CACHE_READER_FUNCTIONS: Dict[Tuple[str, str], str] = {
    ("adaptive_apex/research/family_scope.py", "read_closes"):
        "ScopeContext reads data/cache/<stem>_daily.csv through it (family_scope.py, the LEADER and member closes)",
    ("adaptive_apex/research/family_scope.py", "read_volume"):
        "ScopeContext.volume reads data/cache/<stem>_ohlcv.csv through it",
    ("adaptive_apex/research/cell_cost.py", "_read_window"):
        "derive_us_equity / derive_non_us_equity pass _cache_file(symbol, suffix, cache_dir)",
    ("adaptive_apex/testing/capital_framework.py", "series_from_path"):
        "_series_for passes _cache_path(instrument), data/cache/<stem>_daily.csv",
    ("adaptive_apex/series/trusted_series.py", "_sidecar_bars"):
        "the trusted-series read passes the cache CSV it loaded; the sidecar is resolved beside it",
    ("adaptive_apex/series/trusted_series.py", "_basis_of"):
        "trusted_series.py passes read.path, the cache CSV served",
    ("adaptive_apex/series/cache_provenance.py", "rows_in"):
        "the provenance census counts rows of each cache CSV under cache_dir",
    ("adaptive_apex/series/provenance.py", "_iter_rows"):
        "cache_provenance.py's verdict calls read_timestamps(path) on the cache CSV the loader opens",
    ("adaptive_apex/series/provenance.py", "load_provenance"):
        "cache_provenance.py and trusted_series.py load the sidecar beside a cache CSV",
    ("adaptive_apex/series/provenance.py", "resolve_sidecar"):
        "creation_gate._sidecar resolves the sidecar of data/cache/<file>; it reads both spellings' bytes",
}

#: (file, function, line text) -> reason. A READ site, never a file waiver.
DECLARED_SITES: Dict[Tuple[str, str, str], str] = {
    # 2026-10-22: scripts/t2_live_run.py is held by prod-2f's F102 claim, so
    # CL-351 did not edit it; the two one-line moves were sent to prod-2f to
    # carry (prod-2f applied both, to land in F102's commit). An OWED entry
    # never reads stale: in either landing order the suite stays green, and
    # once the lines are at HEAD the entries are removed by a dated edit.
    ("scripts/t2_live_run.py", "_price_of",
     'for line in path.read_text(encoding="utf-8").splitlines()[1:]:'):
        "OWED under F102 (prod-2f's claim): the T2 day's cached close; read once a cycle",
    ("scripts/t2_live_run.py", "_budget_for",
     '_csv.DictReader(ohlcv.open(encoding="utf-8")))'):
        "OWED under F102 (prod-2f's claim): the budget's cached OHLCV; read once a cycle",
}


def _is_read_open(call: ast.Call) -> Optional[str]:
    """The shape of a read-open call, or None."""
    f = call.func
    name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
    if name in ("read_text", "read_bytes"):
        return name
    if name == "open":
        method = isinstance(f, ast.Attribute) and not _swc._is_builtin_open(f)
        mode = _swc._mode(call, method)
        if mode == "?" or not any(c in mode for c in "wax+"):
            return "open" if not method else "path.open"
    return None


def _target_text(call: ast.Call, shape: str) -> str:
    f = call.func
    if shape in ("read_text", "read_bytes", "path.open"):
        return ast.unparse(f.value) if isinstance(f, ast.Attribute) else ""
    return ast.unparse(call.args[0]) if call.args else ""


def _names_cache(text: str, fn_node, depth: int = 2) -> bool:
    if _CACHE.search(text):
        return True
    if fn_node is None or depth == 0:
        return False
    names = set(re.findall(r"[A-Za-z_]\w*", text))
    for n in ast.walk(fn_node):
        if isinstance(n, ast.Assign) and any(_binds(t, names) for t in n.targets):
            if _names_cache(ast.unparse(n.value), fn_node, depth - 1):
                return True
        if isinstance(n, (ast.For, ast.comprehension)) and _binds(n.target, names):
            if _names_cache(ast.unparse(n.iter), fn_node, depth - 1):
                return True
        # `cands.append(<a cache path>)` puts a cache path in `cands`
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in ("append", "extend", "insert")
                and getattr(n.func.value, "id", None) in names
                and any(_names_cache(ast.unparse(a), fn_node, depth - 1) for a in n.args)):
            return True
    return False


def _binds(target, names) -> bool:
    """A target (a name, or a tuple of them) binds one of `names`."""
    if isinstance(target, ast.Name):
        return target.id in names
    if isinstance(target, (ast.Tuple, ast.List)):
        return any(_binds(e, names) for e in target.elts)
    return False


def read_sites(source: str, rel: str = "<src>") -> List[dict]:
    """Every cache READ site in one file, PLAIN or SHARED."""
    tree = ast.parse(source)
    parent = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        shape = _is_read_open(node)
        fn = node
        while fn in parent and not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = parent[fn]
        fn_node = fn if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
        fname = fn_node.name if fn_node else "<module>"
        listed = (rel, fname) in CACHE_READER_FUNCTIONS
        if shape is not None:
            # CL-807 (a): a SIDECAR target is a cache read too; before it, a plain
            # open of a sidecar resolved through `resolve_sidecar` named no cache
            # token and was invisible here (adjusted_source._read_sidecar).
            tgt = _target_text(node, shape)
            if not (listed or _names_cache(tgt, fn_node) or _names_sidecar(tgt, fn_node)):
                continue
            kind = PLAIN
        else:
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if name not in ("open_shared", "read_shared_text", "read_shared_bytes"):
                continue
            shape, kind = name, SHARED
        line = source.splitlines()[node.lineno - 1].strip()
        out.append({"file": rel, "line": node.lineno, "fn": fname, "shape": shape,
                    "kind": kind, "text": line})
    return out


# --------------------------------------------------------------------------
# F103 / CL-807 part (a), session A9, 2026-12-03: THE PAIR AXIS.
#
# THE GAP (research/R-CL807-cache-readers-and-staleness.md section 5): the
# census above asks HOW a cache file is opened (plain or share-delete). It
# never asked whether a reader of a SIDECAR ties it to the CSV it describes.
# A sidecar read on its own, later than the series it is judged beside, can
# describe another vintage (CL-359 measured 52 mixed pairs in 12,683 joined
# reads under a publisher). The door's joint routes are `served_sidecar`
# (the record served WITH the series in hand), `read_pair` (both under one
# pair lock, digest checked) and a read under `pair_lock`. Nothing listed the
# sidecar readers outside them, so nothing kept a new one out.
#
# WHAT IT DOES: per function in a standing loop's reach, outside the door's
# own file, it finds every sidecar read (a read site whose target names a
# sidecar, one assignment hop, or a call of `provenance.resolve_sidecar` /
# `load_provenance`) and marks the function JOINT when it also takes one of
# the joint routes. A sidecar reader that is not JOINT is a PAIR FINDING
# unless `DECLARED_PAIR_READERS` gives it a checked reason (it reads the
# sidecar ALONE, with no CSV judged beside it in that call).
#
# THE HONEST LIMITS: static, as above. A caller of `fx_candle.read_sidecar`
# or `market_data.read_sidecar` is not followed (the latter is the door's own
# single-file read, CL-351 committed-sidecar rule); the census sees the read
# inside the function that does it.
_SIDECAR = re.compile(r"provenance\.json|sidecar", re.I)
_SIDECAR_CALLS = frozenset(("resolve_sidecar", "load_provenance"))
_JOINT_CALLS = frozenset(("served_sidecar", "read_pair", "pair_lock"))
_DOOR_FILE = "adaptive_apex/data_vendors/market_data.py"

#: (file, function) -> why its sidecar read needs no joint route, read in code.
DECLARED_PAIR_READERS: Dict[Tuple[str, str], str] = {
    ("adaptive_apex/series/fx_candle.py", "read_sidecar"):
        "SIDECAR ALONE: the fx-candle store's own single-file read; no cache CSV is read in the same call",
    ("adaptive_apex/series/provenance.py", "load_provenance"):
        "LIBRARY: the sidecar loader; a caller that judges a CSV beside it is the pair reader, listed by name",
    ("adaptive_apex/series/provenance.py", "load_and_verify"):
        "VINTAGE-INVARIANT: checks the CSV's spacing against the sidecar's declared interval, which no republish of a file changes (the interval is in the file name)",
    ("adaptive_apex/series/cache_provenance.py", "verdict_for"):
        "SIDECAR + ROW COUNT, A CENSUS: a skew between the count and the sidecar reads as a mismatch for one sweep and is re-read the next; it judges no series",
    ("adaptive_apex/series/adjusted_source.py", "_read_sidecar"):
        "CLASSIFIES, NEVER JUDGES: symbol and field pick the candidate's column; a skew reads the newer record's field for one read, the window CL-984 (c1)'s field switch opens once per series",
    ("adaptive_apex/series/trusted_series.py", "_sidecar_bars"):
        "FALLBACK, SAID: reached only when the joint record (_the_record, served or under pair_lock) returned none; trusted_series.py:288 names it a separate read",
    ("adaptive_apex/series/trusted_series.py", "_basis_of"):
        "NO CALLER: a grep of adaptive_apex/, scripts/, tools/ and tests/ on 2026-12-03 finds none",
    ("adaptive_apex/data_vendors/split_records.py", "records_for"):
        "CONSERVATIVE SKEW: a newer sidecar's fetched_on dates the records LATER than the CSV read, never earlier, so no record claims a knowledge date it did not have",
    ("scripts/measure_proxy_fidelity.py", "_route_series"):
        "SIDECAR ALONE: fetched_on decides whether to refetch; the series is then read through get_daily_ohlcv, the door",
}


def _names_sidecar(text: str, fn_node, depth: int = 1) -> bool:
    if _SIDECAR.search(text):
        return True
    if fn_node is None or depth == 0:
        return False
    names = set(re.findall(r"[A-Za-z_]\w*", text))
    for n in ast.walk(fn_node):
        if isinstance(n, ast.Assign) and any(_binds(t, names) for t in n.targets):
            if _names_sidecar(ast.unparse(n.value), fn_node, depth - 1):
                return True
    return False


def pair_sites(source: str, rel: str = "<src>") -> List[dict]:
    """Every function in one file that reads a cache SIDECAR, with whether it
    takes a joint route. The door's own file is the door, never a site."""
    if rel == _DOOR_FILE:
        return []
    tree = ast.parse(source)
    out = []
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        first, joint = None, False
        for node in ast.walk(fn):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if name in _JOINT_CALLS:
                joint = True
                continue
            hit = name in _SIDECAR_CALLS
            if not hit:
                shape = _is_read_open(node)
                if shape is not None:
                    hit = _names_sidecar(_target_text(node, shape), fn)
                elif name in ("open_shared", "read_shared_text", "read_shared_bytes") and node.args:
                    hit = _names_sidecar(ast.unparse(node.args[0]), fn)
            if hit and first is None:
                first = node
        # a nested function is walked as its own; count the read where it is
        if first is not None and not any(
                isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)) and inner is not fn
                and any(n is first for n in ast.walk(inner)) for inner in ast.walk(fn)):
            out.append({"file": rel, "fn": fn.name, "line": first.lineno,
                        "joint": joint,
                        "text": source.splitlines()[first.lineno - 1].strip()})
    return out


# F103 / CL-807 (b): a module DECLARED dormant, and the importers it may keep.
# A new importer anywhere under adaptive_apex/, scripts/ or tools/ is a finding.
DORMANT_MODULES: Dict[str, Tuple[str, ...]] = {
    "adaptive_apex.data_vendors.storage": (),
}
_DORMANT_ROOTS = ("adaptive_apex", "scripts", "tools")


def dormant_importers(repo=REPO) -> List[dict]:
    """Every import of a DORMANT module from the code roots (tests and the
    archive are outside them), relative imports resolved."""
    repo = pathlib.Path(repo).resolve()
    out = []
    for root in _DORMANT_ROOTS:
        for path in sorted(pathlib.Path(repo, root).rglob("*.py")):
            rel = path.relative_to(repo).as_posix()
            try:
                tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            except (OSError, SyntaxError):
                continue
            pkg = rel[:-3].replace("/", ".").rsplit(".", 1)[0]
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ""
                    if node.level:
                        parts = pkg.split(".")
                        parts = parts[:len(parts) - node.level + 1]
                        base = ".".join(parts + ([base] if base else []))
                    names = [base] + [f"{base}.{a.name}" for a in node.names]
                for mod, allowed in DORMANT_MODULES.items():
                    if mod in names and rel not in allowed and rel != mod.replace(".", "/") + ".py":
                        out.append({"file": rel, "line": node.lineno, "module": mod})
    return out


def census(repo=REPO, loops: Optional[Dict[str, str]] = None) -> dict:
    """Per standing loop's reach: every cache read site. `findings` are the
    undeclared PLAIN ones; `stale` the declarations or listed reader
    functions that match nothing. CL-807 (a): `pair_sites` are the sidecar
    readers outside the door, `pair_findings` the ones neither JOINT nor
    declared, and `pair_stale` the declarations that match no reader."""
    repo = pathlib.Path(repo).resolve()
    loops = loops if loops is not None else _swc.loop_scripts(repo)
    by_file: Dict[str, Set[str]] = {}
    for name, script in sorted(loops.items()):
        files, _ = _swc.loop_reach(script, repo)
        for f in files:
            by_file.setdefault(f, set()).add(name)
    sites, matched, fns_seen = [], set(), set()
    pairs, pair_seen = [], set()
    for rel in sorted(by_file):
        if not rel.endswith(".py"):
            continue
        try:
            src = pathlib.Path(repo, rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        try:
            got = read_sites(src, rel)
        except SyntaxError:
            continue
        tree_fns = {n.name for n in ast.walk(ast.parse(src))
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for (f, fn) in CACHE_READER_FUNCTIONS:
            if f == rel and fn in tree_fns:
                fns_seen.add((f, fn))
        for s in got:
            key = (s["file"], s["fn"], s["text"])
            if key in DECLARED_SITES:
                matched.add(key)
                s["declared"] = DECLARED_SITES[key]
            s["loops"] = sorted(by_file[rel])
            sites.append(s)
        for s in pair_sites(src, rel):
            key = (s["file"], s["fn"])
            if key in DECLARED_PAIR_READERS:
                pair_seen.add(key)
                s["declared"] = DECLARED_PAIR_READERS[key]
            s["loops"] = sorted(by_file[rel])
            pairs.append(s)
    findings = [s for s in sites if s["kind"] == PLAIN and not s.get("declared")]
    # An OWED declaration is a debt another session's claim holds; paid, its
    # site simply leaves, so it is never stale. Every other one is.
    stale = sorted([list(k) for k in set(DECLARED_SITES) - matched
                    if not DECLARED_SITES[k].startswith("OWED")]
                   + [list(k) for k in set(CACHE_READER_FUNCTIONS) - fns_seen])
    return {"sites": sites, "findings": findings, "stale": stale,
            "pair_sites": pairs,
            "pair_findings": [s for s in pairs if not s["joint"] and not s.get("declared")],
            "pair_stale": sorted(list(k) for k in set(DECLARED_PAIR_READERS) - pair_seen)}
