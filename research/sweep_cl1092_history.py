"""F118 / CL-1092: each failing gate's run history from data/governance/gate_verdicts.jsonl (read-only):
per gate, GREEN runs (count, median and max seconds, last date), TIMEOUT and RED counts, the last
verdict and date, and the median GREEN seconds before and from 2026-11-20. Input: the sweep table.

    py -3.14 research/sweep_cl1092_history.py SWEEP.jsonl [--live LIVE] > out.jsonl
"""
import argparse
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("sweep")
ap.add_argument("--live", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
a = ap.parse_args()
want = {json.loads(l)["node"][5:] for l in open(a.sweep, encoding="utf-8") if l.strip()
        and json.loads(l)["node"].startswith("gate:")}
hist = defaultdict(list)
for ln in open(Path(a.live) / "data/governance/gate_verdicts.jsonl", encoding="utf-8"):
    try:
        r = json.loads(ln)
    except ValueError:
        continue
    if r.get("gate") in want:
        hist[r["gate"]].append(r)


def med(xs):
    return round(st.median(xs), 1) if xs else None


for g in sorted(want):
    rs = sorted(hist[g], key=lambda r: (r.get("date") or "", r.get("on") or ""))
    gr = [r for r in rs if r.get("verdict") == "GREEN" and r.get("seconds")]
    out = {"gate": g, "runs": len(rs),
           "green": len(gr), "green_med_s": med([r["seconds"] for r in gr]),
           "green_max_s": max((r["seconds"] for r in gr), default=None),
           "green_last": gr[-1]["date"] if gr else None,
           "green_med_before_1120": med([r["seconds"] for r in gr if (r.get("date") or "") < "2026-11-20"]),
           "green_med_from_1120": med([r["seconds"] for r in gr if (r.get("date") or "") >= "2026-11-20"]),
           "timeout": sum(1 for r in rs if r.get("verdict") == "TIMEOUT"),
           "red": sum(1 for r in rs if r.get("verdict") == "RED"),
           "last": (rs[-1].get("verdict"), rs[-1].get("date")) if rs else None}
    print(json.dumps(out))
