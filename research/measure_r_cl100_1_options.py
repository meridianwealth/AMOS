"""R-CL100-1 step 1 (F200 / CL-100, session A15, 2026-12-10): measure each option for naming the multi-writer
stores, ALONE, on this tree and on the live stores (read-only).

    py -3.14 research/measure_r_cl100_1_options.py [--data DIR]

Prints, as JSON:
  census    the append census on this tree (O1's standing state)
  targets   every append site's PATH expression classed by where it comes from: LITERAL (built only from
            constants and module-level names), PARAM (reaches a parameter of the enclosing function, so the
            caller picks the store), LOCAL (a local the AST does not resolve to either). O2 needs the store
            of every site; PARAM and LOCAL are the sites where it cannot read it from the code.
  stores    every live *.jsonl store outside cache/ and backtests/: the distinct values of the writer-identity
            fields a row carries (session, writer, pid, loop, source, by, host). O3 can only name a store whose
            rows say who wrote them.
  owners    the distinct files holding append sites (O5's routing work: each would send to a writer process).
Nothing is written; the stores are opened read-only.
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import append_census as ac  # noqa: E402

WRITER_KEYS = ("session", "writer", "pid", "loop", "source", "by", "host", "writer_pid", "process")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data")


def _module_names(tree) -> set:
    out = set()
    for n in tree.body:
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                out |= {x.id for x in ast.walk(t) if isinstance(x, ast.Name)}
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.add(n.name)
    return out


def _target_expr(call: ast.Call):
    f = call.func
    name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
    if name == "open" and isinstance(f, ast.Attribute) and not (
            isinstance(f.value, ast.Name) and f.value.id in ("io", "os", "gzip", "builtins")):
        return f.value                                   # Path(...).open("a")
    return call.args[0] if call.args else None


def _classify(expr, fn, modnames, depth=0) -> str:
    if expr is None:
        return "LOCAL"
    params = set()
    assigns = defaultdict(list)
    if fn is not None:
        a = fn.args
        params = {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs}
        params |= {x.arg for x in (a.vararg, a.kwarg) if x}
        params.discard("self")
        for n in ast.walk(fn):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        assigns[t.id].append(n.value)
            elif isinstance(n, (ast.For, ast.comprehension)):
                for x in ast.walk(n.target):
                    if isinstance(x, ast.Name):
                        assigns[x.id].append(None)
            elif isinstance(n, (ast.With,)):
                for it in n.items:
                    if it.optional_vars is not None and isinstance(it.optional_vars, ast.Name):
                        assigns[it.optional_vars.id].append(None)
    names = {x.id for x in ast.walk(expr) if isinstance(x, ast.Name)}
    # self.<attr> reaches the instance: the caller that built it picks the store
    if any(isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id == "self"
           for x in ast.walk(expr)):
        return "PARAM"
    if names & params:
        return "PARAM"
    kinds = set()
    for nm in names:
        if nm in assigns and depth < 3:
            for v in assigns[nm]:
                kinds.add(_classify(v, fn, modnames, depth + 1) if v is not None else "LOCAL")
        elif nm in modnames or nm in dir(__builtins__):
            kinds.add("LITERAL")
        else:
            kinds.add("LOCAL")
    if "PARAM" in kinds:
        return "PARAM"
    if "LOCAL" in kinds:
        return "LOCAL"
    return "LITERAL"


def targets(repo=REPO):
    rows = []
    for rel in ac.files(repo):
        src = (repo / rel).read_text(encoding="utf-8", errors="replace")
        sites = ac.sites(src, rel)
        if not sites:
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        modnames = _module_names(tree)
        parent = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
        calls = defaultdict(list)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                f = n.func
                nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                if nm in ("open", "open_append", "append_line"):
                    calls[n.lineno].append(n)
        for s in sites:
            cs = calls.get(s["line"], [])
            if not cs:
                rows.append({**s, "target": "LOCAL"})
                continue
            c = cs[0]
            fn = c
            while fn in parent and not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn = parent[fn]
            fn = fn if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
            rows.append({**s, "target": _classify(_target_expr(c), fn, modnames)})
    return rows


def stores(data: Path):
    out = []
    for p in sorted(data.rglob("*.jsonl")):
        rel = p.relative_to(data).as_posix()
        if rel.startswith(("cache/", "backtests/")):
            continue
        seen = defaultdict(set)
        n = 0
        try:
            with open(p, "rb") as fh:
                for raw in fh:
                    n += 1
                    try:
                        row = json.loads(raw)
                    except ValueError:
                        continue
                    if not isinstance(row, dict):
                        continue
                    for k in WRITER_KEYS:
                        v = row.get(k)
                        if isinstance(v, (str, int)) and len(seen[k]) < 50:
                            seen[k].add(str(v))
        except OSError:
            continue
        ident = {k: len(v) for k, v in seen.items() if v}
        out.append({"store": rel, "rows": n, "identity": ident})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(LIVE))
    a = ap.parse_args(argv)
    c = ac.census()
    t = targets()
    st = stores(Path(a.data))
    by_kind = Counter((r["kind"], r["target"]) for r in t)
    tgt = Counter(r["target"] for r in t)
    ident = [s for s in st if s["identity"]]
    multi = [s for s in ident if max(s["identity"].values()) >= 2]
    rep = {
        "census": {"sites": len(c["sites"]), "findings": len(c["findings"]), "stale": len(c["stale"]),
                   "kinds": dict(Counter(s["kind"] for s in c["sites"])),
                   "declared": dict(Counter(v[0] for v in ac.DECLARED_SITES.values()))},
        "targets": {"total": len(t), "by_target": dict(tgt),
                    "by_kind_target": {f"{k}|{g}": v for (k, g), v in sorted(by_kind.items())}},
        "stores": {"total": len(st), "rows": sum(s["rows"] for s in st),
                   "with_identity_field": len(ident), "two_or_more_writers_named": len(multi),
                   "no_identity_field": len(st) - len(ident),
                   "multi_examples": sorted(multi, key=lambda s: -s["rows"])[:12]},
        "owners": {"files_with_append_sites": len({r["file"] for r in t}),
                   "files_with_literal_only": len({r["file"] for r in t} - {r["file"] for r in t
                                                                            if r["target"] != "LITERAL"})},
    }
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
