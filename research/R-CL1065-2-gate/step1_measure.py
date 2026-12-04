"""R-CL1065-2 step 1: which held-out answers are read back, and what they steer.

Read-only over the live stores under --root (default: the live tree). Prints
only; writes nothing. Run:
    py -3.14 research/R-CL1065-2-gate/step1_measure.py --root C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from adaptive_apex.research import hunt_allocation as ha  # noqa: E402


def rows(path, needle=None):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip() or (needle and needle not in line):
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    a = ap.parse_args()
    st = os.path.join(a.root, "data", "loop_state")

    # 1. the allocator: focus over its whole history, and the family prior's state
    plans = [r for r in rows(os.path.join(st, "bg_hunt_allocation.jsonl"))
             if r.get("kind") == "plan"]
    changes, prev = [], None
    for p in plans:
        f = tuple(p.get("focus") or ())
        if f != prev:
            changes.append((p.get("run_on"), p.get("tick_ordinal"), f))
            prev = f
    print(f"allocator plans: {len(plans)}; first {plans[0].get('run_on')}, last {plans[-1].get('run_on')}")
    print(f"focus changes over the history: {len(changes)}")
    for c in changes:
        print("  ", c)
    last = plans[-1]
    fp = last.get("family_prior") or {}
    print(f"family prior (spawn_priors): acts={fp.get('acts')} state={fp.get('state')}")
    for arm, v in sorted((last.get("arms") or {}).items()):
        print(f"  {arm}: looks {v.get('looks')} finds {v.get('finds')} index {round(v.get('index') or 0, 5)}")

    # 2. finds per arm against the distinct instruments (periods) they rest on
    prog = rows(os.path.join(st, "bg_progress.jsonl"), needle="FINAL PASS")
    by = collections.defaultdict(list)
    for r in prog:
        if not ha.is_charged(r):
            continue
        arm = ha.arm_of_cell_key(str(r.get("cell", "")))
        if arm:
            by[arm].append(str(r.get("cell")).split("|")[0])
    print("allocator finds against distinct instruments:")
    for arm, insts in sorted(by.items()):
        c = collections.Counter(insts)
        print(f"  {arm}: finds {len(insts)}, distinct instruments {len(c)}, top {c.most_common(3)}")

    # 3. judged passes: per cell and per period, by route
    passes = rows(os.path.join(st, "bg_passes.jsonl"))
    routes = collections.Counter(str(r.get("route")) for r in passes)
    cell = collections.Counter((r.get("instrument"), r.get("family"), r.get("interval") or "1d")
                               for r in passes)
    period = collections.Counter((r.get("instrument"), r.get("interval") or "1d") for r in passes)
    print(f"judged passes {len(passes)} by route {dict(routes)}")
    print(f"distinct cells {len(cell)}; cells passing more than once {sum(1 for v in cell.values() if v > 1)}")
    print(f"distinct periods (instrument, interval) {len(period)}; top {period.most_common(4)}")
    for r in passes:
        k = (r.get("instrument"), r.get("family"), r.get("interval") or "1d")
        if cell[k] > 1:
            print(f"  repeat: {r.get('run_on')} {k} {r.get('strategy_id')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
