r"""Station-1 RE-MEASUREMENT for fault rows CL-95 and CL-96 — who owns the
development/holdout boundary, and which stage contracts no caller passes.

    py -3.14 scripts/measure_boundary_sites.py
    py -3.14 scripts/measure_boundary_sites.py --json out.json

WHY THIS SCRIPT EXISTS
=======================
CL-95 quotes *"`scripts/loop_background.py:934`, `scripts/loop_first_pass.py:231/304`,
`scripts/loop_kk_queue.py:182`"* — three scripts and four sites — and CL-96
quotes *"two lines per caller"*. Both are counts of CALL SITES, and a count
nobody can re-run is a count that drifts the moment a loop is copied. This
measures them from the source tree, by parsing rather than by grepping a
number, so the figure is reproducible on any day.

WHAT IT MEASURES
=================
1. **Every re-derivation of the boundary.** An assignment whose right-hand
   side multiplies a `len(...)` by the holdout complement — `int(len(x) *
   0.75)` and any spelling of it — found by walking the AST, not by matching
   the literal, so `0.750` or `1 - HOLDOUT_FRACTION` is caught too. Split
   into PRODUCTION loops, harnesses and this fold's own measurement scripts,
   because only the first group decides anything.
2. **Callers of the one library that owns the rule.** `holdout.partition`,
   and what its contract requires, against what the loops actually hold.
3. **The four stage contracts and who passes them** — `development_bars`
   (I45), `reservation=` (I46), `in_sample_positions` (L01) and
   `replay_window(` (L02) — separating the modules that DEFINE each from
   callers that USE it, since a contract satisfied only by its own test
   binds nothing in production.

HONEST LIMITS
==============
  * A site is counted where the boundary is COMPUTED. A loop that receives
    `dev_n` as an argument is not counted, so the figure is a lower bound on
    the code that depends on the boundary.
  * "Production" is decided by path and filename prefix (`scripts/loop_*`
    plus the named runners), not by whether a daemon currently runs the file.
    `tools/capability_inventory.py` is the tool for liveness; this one counts
    ownership.
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

#: Files whose boundary decides something a strategy is judged on.
PRODUCTION = ("loop_background.py", "loop_first_pass.py", "loop_kk_queue.py",
              "loop_extended_pilots.py", "loop_ku_continue.py", "loop_ku_pass.py",
              "loop_open_universe.py", "run_specifications.py",
              "counterfactual_cost_rejudge.py")
#: The four contracts built against the drill's probes and this fold's clusters.
CONTRACTS = {
    "development_bars": ("I45", "adaptive_apex/research/edge_screen.py"),
    "reservation": ("I46", "adaptive_apex/research/pilot_test.py"),
    "in_sample_positions": ("L01", "adaptive_apex/research/pilot_test.py"),
    "replay_window": ("L02", "adaptive_apex/research/pit_replay.py"),
}


class _Boundary(ast.NodeVisitor):
    """Assignments whose value is a fraction of a `len(...)`."""

    def __init__(self):
        self.hits = []

    def visit_Assign(self, node):
        for name, lineno in self._fractions_of_len(node.value, node.lineno):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            self.hits.append({"line": lineno, "assigns": targets, "shape": name})
        self.generic_visit(node)

    @staticmethod
    def _fractions_of_len(value, lineno):
        """`int(len(x) * k)` / `len(x) * k` / `int(k * len(x))`, any k."""
        out = []

        def walk(n):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "int":
                for a in n.args:
                    walk(a)
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mult):
                sides = (n.left, n.right)
                has_len = any(isinstance(s, ast.Call) and isinstance(s.func, ast.Name)
                              and s.func.id == "len" for s in sides)
                other = [s for s in sides
                         if not (isinstance(s, ast.Call) and isinstance(s.func, ast.Name)
                                 and s.func.id == "len")]
                if has_len and other:
                    o = other[0]
                    k = (o.value if isinstance(o, ast.Constant) else
                         o.id if isinstance(o, ast.Name) else "expr")
                    out.append((f"len(...) * {k}", lineno))
            for child in ast.iter_child_nodes(n):
                walk(child)

        walk(value)
        # DEDUPED: `int(len(x) * k)` is reached twice by the walk — once down
        # the `int` call's args and once by the generic descent — and a site
        # counted twice is exactly the kind of inflated figure this script
        # exists to replace.
        seen, uniq = set(), []
        for name, ln in out:
            if (name, ln) not in seen:
                seen.add((name, ln))
                uniq.append((name, ln))
        return uniq


def boundary_sites(root: Path):
    groups = {"production": [], "harness": [], "this_fold": [], "library": []}
    for p in sorted(list((root / "scripts").rglob("*.py"))
                    + list((root / "adaptive_apex").rglob("*.py"))):
        if "__pycache__" in p.parts:
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        v = _Boundary()
        v.visit(tree)
        # only the ones that look like a dev/holdout split
        hits = [h for h in v.hits
                if any(t.startswith("dev") or "holdout" in t or t.endswith("_n")
                       for t in h["assigns"])]
        if not hits:
            continue
        rel = str(p.relative_to(root)).replace("\\", "/")
        name = p.name
        if name in PRODUCTION:
            key = "production"
        elif name.startswith(("measure_", "mc_")) and ("boundary" in name or "pilot" in name
                                                       or "pit_replay" in name):
            key = "this_fold"
        elif name.startswith(("mc_", "plant_", "break_")):
            key = "harness"
        elif rel.startswith("adaptive_apex/research/holdout"):
            key = "library"
        else:
            key = "harness"
        groups[key].append({"file": rel, "sites": hits})
    return groups


def contract_callers(root: Path):
    out = {}
    for token, (row, owner) in CONTRACTS.items():
        definers, callers = [], []
        # The NEEDLE is the call shape, not the word: "reservation" appears in
        # the prose of six modules that pass nothing, and a prose hit read as
        # a caller is the false-presence this fold has already paid for twice.
        needle = f"{token}(" if token == "replay_window" else f"{token}="
        for p in sorted(list((root / "scripts").rglob("*.py"))
                        + list((root / "adaptive_apex").rglob("*.py"))):
            if "__pycache__" in p.parts:
                continue
            rel = str(p.relative_to(root)).replace("\\", "/")
            text = p.read_text(encoding="utf-8", errors="replace")
            if needle not in text:
                continue
            if rel == owner or rel.endswith("/stage_plants.py"):
                definers.append(rel)
            elif p.name.startswith(("mc_", "measure_", "plant_", "break_")):
                definers.append(rel + " (harness)")
            else:
                callers.append(rel)
        out[token] = {"row": row, "owner": owner, "definers_and_harnesses": definers,
                      "PRODUCTION_CALLERS": callers}
    return out


def partition_callers(root: Path):
    callers = []
    for p in sorted(list((root / "scripts").rglob("*.py"))
                    + list((root / "adaptive_apex").rglob("*.py"))):
        if "__pycache__" in p.parts or p.name.startswith("holdout"):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if "holdout import partition" in text or "holdout.partition(" in text:
            callers.append(str(p.relative_to(root)).replace("\\", "/"))
    return callers


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", default=str(_ROOT / "artifacts" / "measure_boundary_sites.json"))
    args = ap.parse_args(argv)

    groups = boundary_sites(_ROOT)
    n_prod_files = len(groups["production"])
    n_prod_sites = sum(len(g["sites"]) for g in groups["production"])
    today = _dt.date.today().isoformat()
    print(f"MEASURED {today} — who owns the development/holdout boundary\n")
    print(f"PRODUCTION: {n_prod_files} files, {n_prod_sites} sites "
          f"(CL-95's row says THREE files, FOUR sites)")
    for g in groups["production"]:
        print(f"  {g['file']:46} {[s['line'] for s in g['sites']]}")
    for key in ("harness", "this_fold"):
        tot = sum(len(g['sites']) for g in groups[key])
        print(f"{key}: {len(groups[key])} files, {tot} sites")

    pc = partition_callers(_ROOT)
    print(f"\nholdout.partition callers (the one library that owns §46.9's rule): {pc}")
    print("  its contract needs rows with `information_anchor` and `resolved_at`;")
    print("  every loop holds `[(date, return)]` tuples — which is WHY none calls it")

    cc = contract_callers(_ROOT)
    print("\nTHE FOUR STAGE CONTRACTS AND WHO PASSES THEM IN PRODUCTION")
    for token, d in cc.items():
        print(f"  {token:22} ({d['row']}) production callers: "
              f"{d['PRODUCTION_CALLERS'] or 'NONE'}")

    out = {"measured_on": today, "boundary": groups, "partition_callers": pc,
           "contracts": cc,
           "summary": {"production_files": n_prod_files, "production_sites": n_prod_sites,
                       "row_claimed_files": 3, "row_claimed_sites": 4,
                       "contracts_with_no_production_caller":
                           [t for t, d in cc.items() if not d["PRODUCTION_CALLERS"]]},
           "method": "scripts/measure_boundary_sites.py (docstring)"}
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(f"\nartifact: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
