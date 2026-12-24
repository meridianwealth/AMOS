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
            Exception or everything, AND inside a loop over
            `jsonl_rows.lines(...)` (CL-672, 2026-11-12). A `try` alone
            survives a bad line, but it skips the row a restarted loop
            appended straight onto a NUL run along with the residue. CL-544's
            gate reads that drop RED (I3, I7). A handler that RE-RAISES is
            STRICT, not guarded, and is clean on the same footing through
            `lines`. Two readers that refuse a garbage line by policy were
            counted GUARDED before this, and raised on a NUL line.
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
site may stay silent about a newline-ended line of GARBAGE it skipped. No
crash leaves that line, and `row_integrity` names it nightly; whether each
reader names it is not asked here. Crash residue reaches no guarded parse
(CL-672).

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
    ('adaptive_apex/governance/external_intake.py', 'load_lists', 'json.loads(p.read_text(encoding="utf-8"))'):
        'one whole JSON document per file of the external-findings intake lists (governance/external_intake/, '
        'git-tracked, written whole by tools/external_intake.py and the fault door), in a loop over files, not a '
        'line of a row store; a bad file raises IntakeListInvalid, which the door reports (F27 / CL-1262)',
    ('adaptive_apex/research/pit_companion.py', 'all_series', 'json.loads(p.read_text(encoding="utf-8"))'):
        'one whole JSON document per file of the point-in-time breadth price cache, in a loop over files '
        '(written whole by rebuild_breadth_pit.py), not a line of a row store; a bad file is skipped (F199 / CL-58)',
    ("adaptive_apex/health/benchmark.py", "make", "json.loads(w)"):
        "parses values the planter itself serialised a few lines earlier, "
        "in memory; no file is read",
    ("adaptive_apex/data_vendors/market_data.py", "get_bars", "json.loads(r.read())"):
        "one HTTP response body per page of a vendor fetch, not a line of a store",
    ("adaptive_apex/data_vendors/market_data.py", "binance_minutes", "json.loads(r.read())"):
        "one HTTP response body per page of a vendor fetch, not a line of a store",
    ("adaptive_apex/data_vendors/market_data.py", "_eodhd_intraday", "json.loads(r.read())"):
        "one HTTP response body per page of a vendor fetch, not a line of a store",
    ('adaptive_apex/data_vendors/freshness.py', 'scan', 'json.loads(read_shared_text(path, encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('adaptive_apex/health/data_need.py', 'scan', 'json.loads(read_shared_text(path, encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('adaptive_apex/research/cost_sensitivity.py', 'read_judged_artifacts', 'json.loads(s.read_text(encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    # F287 / CL-1232: the pooled judged count reads each run's whole per-point and per-day summaries
    ('adaptive_apex/research/cost_sensitivity.py', 'pooled_judged', 'json.loads((d / sub / "summary.json").read_text(encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('adaptive_apex/research/cost_sensitivity.py', 'pooled_judged', 'json.loads(day.read_text(encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('adaptive_apex/research/pool_witness.py', 'read_proofs', 'json.loads(p.read_text(encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('scripts/build_conviction_register.py', 'save', 'json.loads(REGISTER.read_text(encoding="utf-8"))'):
        'one whole JSON document re-read in a retry loop, not a line of a row store (CL-672)',
    ('scripts/cost_sensitivity_weekly.py', 'last_completed_run', 'json.loads(f.read_text(encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('scripts/loop_bars.py', 'lag_summaries', 'json.loads(p.read_text(encoding="utf-8"))'):
        'one whole JSON document per file in a loop over files, written whole (durable_replace), not a line of a row store (CL-672)',
    ('adaptive_apex/governance/session_identity.py', 'read_registry', 'json.loads(raw)'):
        'one whole session .json file per registry entry, not a line of a row store (CL-672)',
    ('adaptive_apex/governance/evidence_snapshot.py', 'read_consistent', 'json.loads(data.decode("utf-8") or "null")'):
        'validates one whole non-.jsonl document per read attempt; a .jsonl store returns before this parse (CL-672)',
    ('adaptive_apex/data_vendors/market_data.py', 'read_sidecar', 'json.loads(fh.read())'):
        'one whole provenance sidecar per candidate path (pending, then committed), not a line of a store (CL-672)',
    ('adaptive_apex/governance/red_cause.py', 'parse', 'json.loads(ln[len(CAUSE_PREFIX):])'):
        'parses the CAUSE lines a close printed to its own output text, not a store on disk (CL-672)',
    ('adaptive_apex/governance/t_three_point.py', 'parse', 'json.loads(ln[len(NAMED_PREFIX):])'):
        'parses the NAMED RED lines a close printed to its own output text, not a store on disk (F347 / CL-1463)',
    ('adaptive_apex/governance/jsonl_rows.py', 'parse_lines', 'json.loads(body)'):
        'the crash-tolerant reader itself: each piece is already split off its NUL run (CL-544)',
    ('adaptive_apex/governance/jsonl_rows.py', 'lines', 'json.loads(body)'):
        'the crash-tolerant line splitter itself: each piece is already split off its NUL run (CL-672)',
    ('adaptive_apex/health/benchmark.py', '_rows', 'json.loads(raw)'):
        "the health benchmark's planter edits a COPY of the estate line by line and writes the raw lines back by position; splitting a NUL run would rewrite bytes it did not plant (CL-672)",
    ('adaptive_apex/health/benchmark.py', 'plant_k13', 'json.loads(p.read_text(encoding="utf-8"))'):
        'one whole daemon pid .json document per file, not a line of a row store (CL-672)',
    ('adaptive_apex/health/benchmark.py', 'new_rows', 'json.loads(raw)'):
        "the health benchmark's planter edits a COPY of the estate line by line and writes the raw lines back by position; splitting a NUL run would rewrite bytes it did not plant (CL-672)",
    ('adaptive_apex/health/benchmark.py', 'make', 'json.loads(raw)'):
        "the health benchmark's planter edits a COPY of the estate line by line and writes the raw lines back by position; splitting a NUL run would rewrite bytes it did not plant (CL-672)",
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
    #: CL-672: the loop around the parse iterates `jsonl_rows.lines(...)`, so a
    #: row glued onto a NUL run reaches it whole
    via_lines: bool = False
    #: CL-672: the handler catches the parse error and RAISES (a reader that
    #: refuses a garbage line by policy); not a guard, but not a crash on NUL
    #: residue either once the line comes through `jsonl_rows.lines`
    strict: bool = False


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


def _lines_names(tree) -> Tuple[Set[str], Set[str]]:
    """(names bound to the jsonl_rows module, bare names bound to its `lines`)."""
    mods, funcs = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.endswith("jsonl_rows") and a.asname:
                    mods.add(a.asname)
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                if a.name == "jsonl_rows":
                    mods.add(a.asname or "jsonl_rows")
                elif a.name == "lines" and (n.module or "").endswith("jsonl_rows"):
                    funcs.add(a.asname or "lines")
    # A name also bound at module level by a def, a class or an assignment is
    # not the module when the loop runs (found by running: t2_live_run defines
    # its own `_jsonl_rows`, which shadowed the import of the same name).
    rebound = set()
    for st in getattr(tree, "body", []):
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            rebound.add(st.name)
        elif isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            tgts = st.targets if isinstance(st, ast.Assign) else [st.target]
            for t in tgts:
                rebound.update(x.id for x in ast.walk(t) if isinstance(x, ast.Name))
    return mods - rebound, funcs - rebound


def _is_lines(node, mods, funcs) -> bool:
    """A call to `jsonl_rows.lines` anywhere in a loop's iterable (it may be
    wrapped, as in `reversed(list(lines(tail)))`)."""
    for n in ast.walk(node):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Attribute) and f.attr == "lines":
            if isinstance(f.value, ast.Name) and f.value.id in mods:
                return True
        elif isinstance(f, ast.Name) and f.id in funcs:
            return True
    return False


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
    lmods, lfuncs = _lines_names(tree)
    parent: Dict[ast.AST, ast.AST] = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parent[c] = n
    lines = source.splitlines()
    out: List[ReadSite] = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and _is_loads(n, mods, funcs)):
            continue
        looped = guarded = via = strict = False
        fn = "<module>"
        child, p = n, parent.get(n)
        while p is not None:
            if isinstance(p, ast.Try) and child in p.body:
                for h in p.handlers:
                    if not _handler_catches(h):
                        continue
                    if any(isinstance(x, ast.Raise) for st in h.body for x in ast.walk(st)):
                        strict = True       # CL-672: re-raising is not a guard
                    else:
                        guarded = True
            if isinstance(p, _LOOPS):
                looped = True
                if isinstance(p, (ast.For, ast.AsyncFor)):
                    if child is not p.iter and _is_lines(p.iter, lmods, lfuncs):
                        via = True
                elif not isinstance(p, ast.While):
                    if any(_is_lines(g.iter, lmods, lfuncs) for g in p.generators):
                        via = True
            if isinstance(p, _FUNCS):
                fn = getattr(p, "name", "<lambda>")
                if not isinstance(p, ast.Lambda):
                    break
            child, p = p, parent.get(p)
        if not looped:
            continue
        seg = ast.get_source_segment(source, n) or lines[n.lineno - 1].strip()
        out.append(ReadSite(rel, n.lineno, fn, " ".join(seg.split()), guarded, via, strict))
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
                          "guarded": s.guarded, "via_lines": s.via_lines,
                          "strict": s.strict,
                          "declared": declared,
                          "loops": sorted(by_file[rel])})
    # CL-672: a `try` that skips a line is not enough on its own. A row a
    # restarted loop glues onto a NUL run fails its line and is skipped with
    # it, so a guarded parse is clean only through `jsonl_rows.lines`.
    # A STRICT parse (its handler re-raises) is clean on the same footing.
    findings = [s for s in sites if not s["declared"]
                and not ((s["guarded"] or s["strict"]) and s["via_lines"])]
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
