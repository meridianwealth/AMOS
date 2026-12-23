"""R-CL1527 step 4 gate (F345/F360 / CL-1527, session A13, 2026-12-23): does a runtime record on the executor and
the bar loop add information the static census cannot give? Pre-registered in
research/R-CL1527-order-path-reach-four-steps.md section 4 (d2ec7132), committed alone before its results.

    py -3.14 scripts/mc_cl1527_reach_value.py [--seed N] [--live-root DIR] [--out PATH]

Read-only over the live tree's data/health/reach.json and data/health/runtime_reach.jsonl.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

R24 = {
    "red": ["P1: a synthetic runtime row naming a census-uncalled function reads STATIC MISS"],
    "green": ["T1: a census-uncalled function no runtime row names reads UNCONFIRMED, never dead, never a miss"],
    "same_path": "data/health/reach.json `uncalled` (adaptive_apex/health/reach.py) against "
                 "data/health/runtime_reach.jsonl `functions` (adaptive_apex/health/runtime_reach.py)",
    "seeds": {"fixed": [1527, 15271], "fresh": "--seed, a value the operator chooses at run time"},
}
LIVE_ONLY_FUNCS = ("_live_sender", "_live_reconciler")


def _imports(nodes):
    out = set()
    for top in nodes:
        for n in ast.walk(top):
            if isinstance(n, ast.Import):
                out |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                out.add(n.module)
                out |= {f"{n.module}.{a.name}" for a in n.names}
    return {m for m in out if m.startswith("adaptive_apex")}


def _file_of(m):
    p = m.replace(".", "/")
    for c in (p + ".py", p + "/__init__.py"):
        if os.path.exists(os.path.join(ROOT, c)):
            return c
    return None


def _closure(seed_mods):
    seen, todo = set(), [f for f in (_file_of(m) for m in seed_mods) if f]
    seen |= set(todo)
    while todo:
        f = todo.pop()
        try:
            tree = ast.parse(open(os.path.join(ROOT, f), encoding="utf-8").read())
        except Exception:
            continue
        for m in _imports([tree]):
            g = _file_of(m)
            if g and g not in seen:
                seen.add(g)
                todo.append(g)
    return seen


def _script_closure(script, exclude=()):
    tree = ast.parse(open(os.path.join(ROOT, script), encoding="utf-8").read())
    keep = [n for n in tree.body if not (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in exclude)]
    return _closure(_imports(keep))


def classify(fn, uncalled, seen_runtime):
    if fn in uncalled and fn in seen_runtime:
        return "STATIC MISS"
    if fn in uncalled:
        return "UNCONFIRMED"
    return "CALLED"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--live-root", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    census = json.load(open(os.path.join(a.live_root, "data/health/reach.json"), encoding="utf-8"))
    uncalled = set(census["uncalled"])
    rows, seen, by_root = [], set(), {}
    for line in open(os.path.join(a.live_root, "data/health/runtime_reach.jsonl"), encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        fns = set(r.get("functions") or ())
        rows.append(fns)
        seen |= fns
        by_root.setdefault(r.get("root"), set()).update(fns)
    probe = sorted(uncalled)[0]
    plant = classify(probe, uncalled, seen | {probe})
    twin_fn = next((u for u in sorted(uncalled) if u not in seen), None)
    twin = classify(twin_fn, uncalled, seen) if twin_fn else None
    misses = sorted(uncalled & seen)
    k1 = {"census_uncalled": len(uncalled), "seen_at_runtime": len(misses),
          "share": round(len(misses) / max(1, len(uncalled)), 4), "examples": misses[:12],
          "by_root": {k: len(v & uncalled) for k, v in by_root.items()}}
    k2 = {}
    for root, script in (("executor", "scripts/loop_executor.py"), ("bar_loop", "scripts/loop_bars.py")):
        clo = _script_closure(script)
        unc = {u for u in uncalled if u.split("::")[0] in clo}
        k2[root] = {"closure_modules": len(clo), "uncalled_in_closure": len(unc),
                    "already_seen_by_other_roots": len(unc & seen),
                    "only_this_root_could_confirm": len(unc - seen)}
    full = _script_closure("scripts/loop_bars.py")
    shadow = _script_closure("scripts/loop_bars.py", exclude=LIVE_ONLY_FUNCS)
    live_only = sorted(full - shadow)
    k3 = {"live_only_modules": live_only, "count": len(live_only),
          "their_uncalled_functions": sum(1 for u in uncalled if u.split("::")[0] in set(live_only))}
    boot = {}
    seeds = R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None and a.seed not in R24["seeds"]["fixed"] else [])
    for sd in seeds:
        rng = random.Random(sd)
        ru = [x & uncalled for x in rows]
        vals = []
        for _ in range(200):
            s = set()
            for _i in range(len(rows)):
                s |= ru[rng.randrange(len(ru))]
            vals.append(len(uncalled & s) / max(1, len(uncalled)))
        vals.sort()
        boot[str(sd)] = [round(vals[5], 4), round(vals[194], 4)]
    if a.seed is not None and a.seed in R24["seeds"]["fixed"]:
        boot["fresh_collapsed"] = f"--seed {a.seed} equals a fixed seed: the fresh leg did not run"
    verdicts = {"P1": plant == "STATIC MISS", "T1": twin == "UNCONFIRMED", "K1": len(misses) >= 1}
    rep = {"R24": R24, "runtime_rows": len(rows), "plant": plant, "twin": [twin_fn, twin], "K1": k1, "K2": k2,
           "K3": k3, "K1_bootstrap_95": boot, "verdicts": verdicts,
           "VERDICT": "GREEN" if all(verdicts.values()) else "RED"}
    text = json.dumps(rep, indent=1, default=str)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if rep["VERDICT"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
