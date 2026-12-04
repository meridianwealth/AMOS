"""CL-1057 step 1 measurements (session A3, 2026-12-04). Read-only on the live stores; writes only its own
.out.json beside it. Derived from data; every figure in the note's step 1 comes from here.

What it measures, costs first (Hussain's ruling, addendum 1588: "costs measured first, one class and one session
per basket"):
  1. Every judged cell in data/loop_state/bg_failures.jsonl and bg_passes.jsonl, by asset class and bar size:
     how many, how many carry a cost door reading, how many pass it, the median cost in SR a year and the median
     family ceiling; and the sample-sufficiency door: how many pass, and on which branch they fail.
  2. The passes: by class and bar size.
  3. The basket lane's own record of its trials (bg_basket_refusals.jsonl): what it formed and what it refused.
Class is read from the instrument's suffix: .CC crypto, .FOREX fx (XAU/XAG pairs are commodity), .US US equity,
anything else non-US equity.
"""
import collections
import json
import statistics
import sys
from pathlib import Path

LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
STATE = LIVE / "data" / "loop_state"
HERE = Path(__file__).resolve().parent


def klass(inst: str) -> str:
    s = str(inst)
    if s.endswith(".CC"):
        return "crypto"
    if s.endswith(".FOREX"):
        return "commodity" if s.startswith(("XAU", "XAG", "XPT", "XPD")) else "fx"
    if s.endswith(".US"):
        return "us_equity"
    return "non_us_equity"


def rows(name):
    p = STATE / name
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def med(v):
    return round(statistics.median(v), 4) if v else None


def cells(rs, tag):
    by = collections.defaultdict(lambda: {"cells": 0, "instruments": set(), "cost_read": 0, "cost_pass": 0,
                                          "cost_sr": [], "ceiling": [], "suff_read": 0, "suff_pass": 0,
                                          "suff_branch": collections.Counter(), "families": collections.Counter()})
    for r in rs:
        iv = r.get("interval")
        if not iv:
            continue
        k = by[(klass(r.get("instrument")), iv)]
        k["cells"] += 1
        k["instruments"].add(r.get("instrument"))
        k["families"][r.get("family")] += 1
        dv = r.get("g1_door_values") or {}
        c = dv.get("cost_speed_limit") or {}
        if c.get("value") is not None and c.get("threshold") is not None:
            k["cost_read"] += 1
            k["cost_pass"] += c.get("state") == "PASSED"
            k["cost_sr"].append(float(c["value"]))
            k["ceiling"].append(float(c["threshold"]))
        s = dv.get("sample_sufficiency") or {}
        if s.get("state"):
            k["suff_read"] += 1
            k["suff_pass"] += s.get("state") == "PASSED"
            k["suff_branch"][s.get("branch")] += 1
    out = {}
    for (cl, iv), k in sorted(by.items()):
        out[f"{cl}|{iv}"] = {
            "cells": k["cells"], "instruments": len(k["instruments"]),
            "cost_read": k["cost_read"], "cost_pass": k["cost_pass"],
            "cost_pass_share": round(k["cost_pass"] / k["cost_read"], 4) if k["cost_read"] else None,
            "median_cost_sr_per_year": med(k["cost_sr"]), "median_ceiling": med(k["ceiling"]),
            "median_cost_over_ceiling": med([a / b for a, b in zip(k["cost_sr"], k["ceiling"]) if b > 0]),
            "suff_read": k["suff_read"], "suff_pass": k["suff_pass"],
            "suff_branch": dict(k["suff_branch"]), "top_families": k["families"].most_common(5)}
    return out


out = {"live_root": str(LIVE), "source": tag if (tag := "bg_failures.jsonl + bg_passes.jsonl") else None}
fail, passed = rows("bg_failures.jsonl"), rows("bg_passes.jsonl")
out["failures_by_class_interval"] = cells(fail, "fail")
out["passes_by_class_interval"] = cells(passed, "pass")
out["totals"] = {"failures": len(fail), "passes": len(passed),
                 "sub_day_failures": sum(1 for r in fail if r.get("interval") not in (None, "1d")),
                 "sub_day_passes": sum(1 for r in passed if r.get("interval") not in (None, "1d"))}
ref = rows("bg_basket_refusals.jsonl")
out["basket_lane_refusals"] = [{k: r.get(k) for k in ("recorded_on", "lane", "members", "state", "trial_key")}
                               | {"member_round_trips": [m.get("round_trip") for m in r.get("member_costs") or
                                                         r.get("members_costed") or []]}
                               for r in ref]
out["basket_lane_refusal_rows_raw_keys"] = sorted({k for r in ref for k in r})

# 4. The cost door with CL-1061's annualisation corrected: judge_survivor annualises vol with sqrt(252) at every bar
#    size (scripts/loop_background.py:2755) while cost and the ceiling use BARS_PER_YEAR, so a recorded cost/ceiling
#    ratio divided by sqrt(BARS_PER_YEAR/252) is the ratio the door would read with one annualisation.
import math  # noqa: E402
BPY = {"15m": 4 * 24 * 365, "1h": 24 * 365, "4h": 6 * 365, "8h": 3 * 365, "1d": 252}   # loop_background.BARS_PER_YEAR
fixed = collections.defaultdict(lambda: {"read": 0, "pass_recorded": 0, "pass_corrected": 0, "ratio": []})
for r in fail:
    iv = r.get("interval")
    c = (r.get("g1_door_values") or {}).get("cost_speed_limit") or {}
    if iv not in BPY or c.get("value") is None or not c.get("threshold"):
        continue
    f = math.sqrt(BPY[iv] / 252)
    ratio = float(c["value"]) / float(c["threshold"])
    k = fixed[f"{klass(r.get('instrument'))}|{iv}"]
    k["read"] += 1
    k["pass_recorded"] += ratio <= 1
    k["pass_corrected"] += ratio / f <= 1
    k["ratio"].append(ratio / f)
out["cost_door_cl1061_corrected"] = {k: {"read": v["read"], "pass_recorded": v["pass_recorded"],
                                         "pass_corrected": v["pass_corrected"],
                                         "median_corrected_ratio": med(v["ratio"])}
                                     for k, v in sorted(fixed.items())}
(HERE / "measure_step1.out.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1, default=str))
