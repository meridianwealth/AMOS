#!/usr/bin/env python3
"""Phase 4 (GAP CLOSURE): the decay alarm — OLS slope per soak run; alarm
ONLY on a positive slope with t>2 in >=3 independent runs. Records slope +
run file + N, never a bare threshold. Findings append to
state/soak_findings.jsonl (the emitter's inbox reads them — ignoring one
is a visible decision). memlab is DIAGNOSIS ONLY, installed on first
firing, never before.

Named residual (report template): canvas/GPU retention is invisible to
heap sampling — watched via CR-024 frame degradation, unclosed."""

from __future__ import annotations

import glob
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "soak-runs")
FINDINGS = os.path.join(os.path.dirname(HERE), "state",
                        "soak_findings.jsonl")


def ols_t(ys):
    n = len(ys)
    if n < 3:
        return 0.0, 0.0
    xs = list(range(n))
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx
    resid = [y - (my + b * (x - mx)) for x, y in zip(xs, ys)]
    s2 = sum(r * r for r in resid) / max(n - 2, 1)
    se = math.sqrt(s2 / sxx) if sxx > 0 and s2 > 0 else 0.0
    return b, (b / se if se > 0 else 0.0)


def main() -> int:
    runs = sorted(glob.glob(os.path.join(RUNS, "run-*.json")))
    if not runs:
        print("no soak runs recorded yet")
        return 0
    per_metric = {"heap": [], "nodes": [], "listeners": []}
    for rp in runs:
        run = json.load(open(rp, encoding="utf-8"))
        for m in per_metric:
            ys = [s[m] for s in run["samples"] if s.get(m) is not None]
            slope, t = ols_t(ys)
            per_metric[m].append({"run": os.path.basename(rp),
                                  "n": len(ys), "slope": round(slope, 2),
                                  "t": round(t, 2)})
    alarms = []
    for m, rows in per_metric.items():
        hot = [r for r in rows if r["slope"] > 0 and r["t"] > 2]
        print(f"{m}: {len(rows)} run(s); positive-t>2 in {len(hot)}")
        for r in rows[-3:]:
            print(f"   {r['run']}: slope {r['slope']}/cycle "
                  f"(t={r['t']}, n={r['n']})")
        if len(hot) >= 3:
            alarms.append(
                {"metric": m,
                 "sentence": f"{m} rises across >=3 independent soak runs "
                             f"(positive OLS slope, t>2) — a leak-shaped "
                             f"trend, not a mood; runs: "
                             + ", ".join(r["run"] for r in hot[:3]),
                 "evidence": hot[:5]})
    if alarms:
        os.makedirs(os.path.dirname(FINDINGS), exist_ok=True)
        with open(FINDINGS, "a", encoding="utf-8") as fh:
            for a in alarms:
                fh.write(json.dumps(a) + "\n")
        print(f"ALARM: {len(alarms)} decay finding(s) filed to inbox — "
              "install memlab NOW for diagnosis (first firing)")
        return 0                          # non-blocking lane, by ruling
    print("no decay alarm: the 3-run t>2 rule is not met")
    return 0


if __name__ == "__main__":
    main()
