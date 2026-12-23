"""R-CL1540 step 4 gate (F360 / CL-1540, session A13, 2026-12-23): replay a whole-localisation wall-time budget B over
the record's reds, in each close's own log order. Pre-registered in
research/R-CL1540-close-localisation-budget-four-steps.md section 4 (3d7ba96c), committed alone before its results.

    py -3.14 scripts/mc_cl1540_budget_replay.py [--seed N] [--live-root DIR] [--out PATH]

Read-only over data/governance/close_runs/*run*.txt (2026-11-19 on). B values are candidates only, never adopted.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import random
import re
import sys

R24 = {
    "red": ["P1: one 4 h red then three 60 s reds, B = 3600: K2 = 10800/10980 (pre-registered as 1.0, a slip)"],
    "green": ["T1: forty 300 s reds, B = 3600: K2 <= 300/8400, nearly all excess saveable"],
    "same_path": "the per-red 'red cause: <node> finished in N s, P probe(s): VERDICT' lines "
                 "adaptive_apex/governance/red_cause_probe.close_causes writes (CL-878)",
    "seeds": {"fixed": [1540, 15401], "fresh": "--seed, a value the operator chooses at run time"},
}
RED = re.compile(r"red cause: (\S+) finished in (\d+) s, (\d+) probe\(s\): (\w+)")
BUDGETS = (1800, 3600, 7200)


def replay(reds, B):
    """reds: [(seconds, verdict)] in log order. Returns (beyond, saved, unsaveable, not_started_verdicts)."""
    total = sum(s for s, _ in reds)
    beyond = max(0, total - B)
    t, unsaveable, saved, lost = 0, 0, 0, collections.Counter()
    for s, v in reds:
        if t >= B:
            saved += s
            lost[v] += 1
        elif t + s > B:
            unsaveable += t + s - B
        t += s
    return beyond, saved, unsaveable, lost


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--live-root", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    closes = {}
    for f in sorted(glob.glob(os.path.join(a.live_root, "data/governance/close_runs/*run*.txt"))):
        m = re.search(r"-(\d{8})T", os.path.basename(f))
        if not m or m.group(1) < "20261119":
            continue
        rs = [(int(s), v) for _n, s, _p, v in RED.findall(open(f, encoding="utf-8", errors="replace").read())]
        if rs:
            closes[os.path.basename(f)] = rs
    out = {}
    for B in BUDGETS:
        beyond = saved = unsave = 0
        lost = collections.Counter()
        for rs in closes.values():
            b, s, u, l = replay(rs, B)
            beyond += b; saved += s; unsave += u; lost += l
        out[str(B)] = {"seconds_beyond_B": beyond, "K1_saved_share": round(saved / beyond, 4) if beyond else None,
                       "K2_unsaveable_share": round(unsave / beyond, 4) if beyond else None,
                       "K3_not_started_by_verdict": dict(lost)}
    p1 = replay([(14400, "UNKNOWN"), (60, "ENV"), (60, "ENV"), (60, "ENV")], 3600)
    p1_k2 = p1[2] / p1[0]
    t1 = replay([(300, "ENV")] * 40, 3600)
    t1_k2 = t1[2] / t1[0]
    names = sorted(closes)
    boot = {}
    seeds = R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None and a.seed not in R24["seeds"]["fixed"] else [])
    for sd in seeds:
        rng = random.Random(sd)
        vals = []
        for _ in range(2000):
            pick = [closes[rng.choice(names)] for _ in names]
            be = sum(replay(rs, 3600)[0] for rs in pick); un = sum(replay(rs, 3600)[2] for rs in pick)
            vals.append(un / be if be else 0.0)
        vals.sort()
        boot[str(sd)] = [round(vals[50], 4), round(vals[1949], 4)]
    if a.seed is not None and a.seed in R24["seeds"]["fixed"]:
        boot["fresh_collapsed"] = f"--seed {a.seed} equals a fixed seed: the fresh leg did not run"
    k2_3600 = out["3600"]["K2_unsaveable_share"]
    # Pre-registration said P1 K2 = 1.0; its own text makes the three short reds (180 s) saveable, so the exact
    # value is 10800 / 10980. Deviation disclosed in the results; the gate checks the exact value.
    verdicts = {"P1": abs(p1_k2 - 10800 / 10980) < 1e-9, "T1": t1_k2 <= 300 / 8400 + 1e-9,
                "K2_claim_holds_at_3600": k2_3600 is not None and k2_3600 > 0.5}
    rep = {"R24": R24, "closes": len(closes), "reds": sum(len(v) for v in closes.values()), "by_budget": out,
           "plants": {"P1_K2": round(p1_k2, 4), "T1_K2": round(t1_k2, 4)}, "K2_3600_bootstrap_95": boot,
           "verdicts": verdicts, "VERDICT": "GREEN" if all(verdicts.values()) else "RED"}
    text = json.dumps(rep, indent=1, default=str)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if rep["VERDICT"] == "GREEN" else 1


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.exit(main())
