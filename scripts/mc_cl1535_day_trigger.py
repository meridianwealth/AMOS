"""R-CL1535 step 4 gate (F360 / CL-1535, session A13, 2026-12-23): replay the ask tier's real runs under O1 (today's
pre-run day gate, USD 10, run trigger USD 1.00) and O3 (run trigger min(USD 1.00, what is left of the day)).
Pre-registered in research/R-CL1535-ask-tier-ceiling-four-steps.md section 4 (0c539730), committed alone before
its results. Re-registered unchanged in section 6 (90182c79), because section 4 shared a commit with step 3;
this docstring line is the only change, and the gate's logic is byte-identical to f5133281.

    py -3.14 scripts/mc_cl1535_day_trigger.py [--seed N] [--live-root DIR] [--out PATH]

Read-only over data/alerts/asks.jsonl.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

R24 = {
    "red": ["P1: 12 runs of USD 0.95 in a day: O1 admits 11 (10.45, over USD 10), O3 ends at most USD 10"],
    "green": ["T1: 5 runs of USD 0.50 read the same under O1 and O3"],
    "same_path": "data/alerts/asks.jsonl total_cost_usd, the field adaptive_apex/alerts/ask.py records per run",
    "seeds": {"fixed": [1535, 15351], "fresh": "--seed, a value the operator chooses at run time"},
}
RUN, DAY, REOPEN_RUN = 1.00, 10.00, 2.00


def o1_day(costs):
    """Today's gate: a run starts only while the day's spend is under DAY; a run ends at its own cost."""
    spent = 0.0
    for c in costs:
        if spent >= DAY:
            break
        spent += c
    return spent


def o3_day(costs):
    """O3: each run's trigger is min(RUN, what is left of the day); a run that would cross is cut there.
    Its recorded cost already includes one response of overshoot, so O3 is credited with cutting AT the
    trigger: the most generous reading of O3."""
    spent, cut = 0.0, 0
    for c in costs:
        left = DAY - spent
        if left <= 0:
            break
        trig = min(RUN, left)
        if c > trig:
            cut += 1
            spent += trig
        else:
            spent += c
    return spent, cut


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--live-root", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    days = collections.defaultdict(list)
    for line in open(os.path.join(a.live_root, "data/alerts/asks.jsonl"), encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        c = r.get("total_cost_usd", r.get("cost_usd"))
        t = r.get("at") or r.get("ts") or r.get("asked_at")
        if not isinstance(c, (int, float)) or c <= 0:
            continue
        try:
            d = dt.datetime.fromtimestamp(float(t), dt.timezone.utc).date().isoformat()
        except (TypeError, ValueError):
            d = "undated"
        days[d].append(float(c))
    real = {d: {"o1": round(o1_day(cs), 4), "o3": round(o3_day(cs)[0], 4), "o3_cut": o3_day(cs)[1],
                "runs": len(cs)} for d, cs in sorted(days.items())}
    k1 = {"runs_cut_by_o3": sum(v["o3_cut"] for v in real.values()),
          "spend_in_cut_runs": round(sum(c for cs in days.values() for c in cs if c > RUN), 4)}
    k2 = {"o1_max_over_10": round(max((max(0.0, v["o1"] - DAY) for v in real.values()), default=0.0), 4),
          "o3_max_over_10": round(max((max(0.0, v["o3"] - DAY) for v in real.values()), default=0.0), 4)}
    allruns = [c for cs in days.values() for c in cs]
    k3 = {"days_over_10": sum(sum(cs) > DAY for cs in days.values()),
          "runs_over_2": sum(c > REOPEN_RUN for c in allruns)}
    p1_o1, p1_o3 = o1_day([0.95] * 12), o3_day([0.95] * 12)[0]
    t1 = (o1_day([0.5] * 5), o3_day([0.5] * 5)[0])
    boot = {}
    seeds = R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None and a.seed not in R24["seeds"]["fixed"] else [])
    for sd in seeds:
        rng = random.Random(sd)
        w1, w3 = [], []
        for _ in range(2000):
            day = [rng.choice(allruns) for _ in range(14)]
            w1.append(max(0.0, o1_day(day) - DAY))
            w3.append(max(0.0, o3_day(day)[0] - DAY))
        w1.sort(); w3.sort()
        boot[str(sd)] = {"o1_p95_over": round(w1[1899], 4), "o1_max_over": round(w1[-1], 4),
                         "o3_p95_over": round(w3[1899], 4), "o3_max_over": round(w3[-1], 4)}
    if a.seed is not None and a.seed in R24["seeds"]["fixed"]:
        boot["fresh_collapsed"] = f"--seed {a.seed} equals a fixed seed: the fresh leg did not run"
    verdicts = {"P1": p1_o1 > DAY and p1_o3 <= DAY + 1e-9, "T1": abs(t1[0] - t1[1]) < 1e-9,
                "K3_no_reopen": k3["days_over_10"] == 0 and k3["runs_over_2"] == 0}
    rep = {"R24": R24, "days": len(days), "runs": len(allruns), "K1": k1, "K2": k2, "K3": k3,
           "plants": {"P1_o1": round(p1_o1, 4), "P1_o3": round(p1_o3, 4), "T1": t1},
           "bootstrap_14_asks_a_day": boot, "per_day": real, "verdicts": verdicts,
           "VERDICT": "GREEN" if all(verdicts.values()) else "RED"}
    text = json.dumps(rep, indent=1, default=str)
    print(json.dumps({k: v for k, v in rep.items() if k != "per_day"}, indent=1, default=str))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if rep["VERDICT"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
