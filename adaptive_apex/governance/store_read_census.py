"""Which standing loops read a row store in a way a crash can stop? — F98 / CL-544.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The write census
(`store_write_census.py`, CL-336) keeps the loops from TEARING a store. Its
own limits say a single-write append is kill-safe but not power-loss-safe.
That is the half no census read: what the loops do when they READ a store a
hard stop has damaged. On 2026-11-04 and 2026-11-05 the answer was "die". Every
per-line `json.loads` raised at the NUL tail, and the creation loop
crash-looped at startup for about 22 hours each time (ledger addendum 1069).
A fix to the three readers that died would leave the next store, read by the
next loop, to die the same way. So this module asks every member of `LOOPS`.

**WHAT IT DOES.** For each loop it takes the reach the write census computes
(the import closure plus every launched script, `store_write_census.loop_reach`,
the one walker) and finds every call to `json.loads` (or an alias of the json
module's `loads`) that runs once per item of a loop or a comprehension. A site
is a FINDING unless it is
  GUARDED   inside a `try` whose handler catches ValueError, JSONDecodeError,
            Exception or everything: the site already survives a bad line
  DECLARED  listed in `DECLARED_SITES` by (file, function, line text) with
            its reason: the items parsed are not lines of a store. A
            declaration whose site is gone is STALE and fails its test, so the
            list cannot rot into a blanket pass.
Every store read the loops do line by line goes through
`adaptive_apex/governance/jsonl_rows.py`, which reads a damaged store as it
is and names what it cannot read. The pinning test asserts no findings.

**THE HONEST LIMITS, CARRIED.** Static, like the write census. It
over-approximates what runs. It cannot see a parse reached through a callable
passed in, `pandas.read_json(lines=True)`, or a whole-document `json.load` of
a file (that is a document, which `durable_replace` writes whole). A GUARDED
site survives but may stay silent about what it skipped; whether each one
names its loss is not asked here.

DETERMINISM: pure functions over files; no clock, no randomness.
"""
from __future__ import annotations

import ast
import pathlib
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from adaptive_apex.governance.store_write_census import REPO, loop_reach, loop_scripts

CATCHES = frozenset({"ValueError", "JSONDecodeError", "Exception", "BaseException"})

#: (file, function, the call's own source text) -> reason. The items parsed are
#: not lines of a store, so a hard stop cannot leave NUL bytes in them.
DECLARED_SITES: Dict[Tuple[str, str, str], str] = {
    ("adaptive_apex/health/benchmark.py", "make", "json.loads(w)"):
        "parses values the planter itself serialised a few lines earlier, "
        "in memory; no file is read",
    ("adaptive_apex/data_vendors/market_data.py", "get_bars", "json.loads(r.read())"):
        "one HTTP response body per page of a vendor fetch, not a line of a store",
    ("adaptive_apex/data_vendors/market_data.py", "binance_minutes", "json.loads(r.read())"):
        "one HTTP response body per page of a vendor fetch, not a line of a store",
    ("adaptive_apex/data_vendors/market_data.py", "_eodhd_intraday", "json.loads(r.read())"):
        "one HTTP response body per page of a vendor fetch, not a line of a store",
    # PENDING, not exempt: A8 holds scripts/t2_live_run.py for F135 and moves
    # these reads to jsonl_rows when it lands (A8 to A7, 2026-11-11, option b).
    # That commit deletes these two entries, or this census reads them STALE.
    ("scripts/t2_live_run.py", "_jsonl_rows", "json.loads(l)"):
        "PENDING F135 (A8): a store read, moved to jsonl_rows in A8's landing",
    ("scripts/t2_live_run.py", "main", "json.loads(l)"):
        "PENDING F135 (A8): two store reads, moved to jsonl_rows in A8's landing",
}

_LOOPS = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp,
          ast.DictComp, ast.GeneratorExp)
_FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


@dataclass(frozen=True)
class ReadSite:
    file: str
    line: int
    fn: str
    text: str
    guarded: bool


def _json_names(tree) -> Tuple[Set[str], Set[str]]:
    """(module aliases of json, bare names bound to json.loads)."""
    mods, funcs = {"json"}, set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "json":
                    mods.add(a.asname or "json")
        elif isinstance(n, ast.ImportFrom) and n.module == "json":
            for a in n.names:
                if a.name == "loads":
                    funcs.add(a.asname or "loads")
    return mods, funcs


def _is_loads(call: ast.Call, mods, funcs) -> bool:
    f = call.func
    if isinstance(f, ast.Attribute) and f.attr == "loads":
        return isinstance(f.value, ast.Name) and f.value.id in mods
    return isinstance(f, ast.Name) and f.id in funcs


def _handler_catches(h: ast.ExceptHandler) -> bool:
    if h.type is None:
        return True
    types = h.type.elts if isinstance(h.type, ast.Tuple) else [h.type]
    for t in types:
        name = t.attr if isinstance(t, ast.Attribute) else getattr(t, "id", "")
        if name in CATCHES:
            return True
    return False


def read_sites(source: str, rel: str = "<src>") -> List[ReadSite]:
    """Every per-item `json.loads` in `source`, guarded or not."""
    tree = ast.parse(source)
    mods, funcs = _json_names(tree)
    parent: Dict[ast.AST, ast.AST] = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parent[c] = n
    lines = source.splitlines()
    out: List[ReadSite] = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and _is_loads(n, mods, funcs)):
            continue
        looped = guarded = False
        fn = "<module>"
        child, p = n, parent.get(n)
        while p is not None:
            if isinstance(p, ast.Try) and child in p.body and any(
                    _handler_catches(h) for h in p.handlers):
                guarded = True
            if isinstance(p, _LOOPS):
                looped = True
            if isinstance(p, _FUNCS):
                fn = getattr(p, "name", "<lambda>")
                if not isinstance(p, ast.Lambda):
                    break
            child, p = p, parent.get(p)
        if not looped:
            continue
        seg = ast.get_source_segment(source, n) or lines[n.lineno - 1].strip()
        out.append(ReadSite(rel, n.lineno, fn, " ".join(seg.split()), guarded))
    return out


def census(repo=REPO, loops: Optional[Dict[str, str]] = None) -> dict:
    """Per site: where, which loops reach it, guarded or declared. `findings`
    are the unguarded undeclared sites; `stale` the declarations matching no
    site."""
    repo = pathlib.Path(repo).resolve()
    loops = loops if loops is not None else loop_scripts(repo)
    by_file: Dict[str, List[str]] = {}
    for name, script in sorted(loops.items()):
        files, _ = loop_reach(script, repo)
        for f in files:
            by_file.setdefault(f, []).append(name)
    sites: List[dict] = []
    matched: Set[Tuple[str, str, str]] = set()
    for rel in sorted(by_file):
        if not rel.endswith(".py"):
            continue
        try:
            src = pathlib.Path(repo, rel).read_text(encoding="utf-8", errors="replace")
            found = read_sites(src, rel)
        except (OSError, SyntaxError):
            continue
        for s in found:
            key = (s.file, s.fn, s.text)
            declared = DECLARED_SITES.get(key)
            if declared:
                matched.add(key)
            sites.append({"file": s.file, "line": s.line, "fn": s.fn, "text": s.text,
                          "guarded": s.guarded, "declared": declared,
                          "loops": sorted(by_file[rel])})
    findings = [s for s in sites if not s["guarded"] and not s["declared"]]
    stale = sorted(set(DECLARED_SITES) - matched)
    return {"loops": sorted(loops), "sites": sites, "findings": findings,
            "stale": [list(k) for k in stale]}


if __name__ == "__main__":                          # pragma: no cover
    import json
    got = census()
    for f in got["findings"]:
        print(f"{f['file']}:{f['line']} {f['fn']}  {f['text']}  [{','.join(f['loops'])}]")
    print(json.dumps({"sites": len(got["sites"]), "findings": len(got["findings"]),
                      "stale": got["stale"]}))
