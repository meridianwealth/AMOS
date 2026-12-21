"""R-CL1214-1 step 4 gate: which benchmark cadence, and which bound on a planted proof's age?

Pre-registered in research/R-CL1214-1-benchmark-cadence-four-steps.md section 4 at e4b4d975, BEFORE this file existed.
R24 = "R-CL1214-1"  (the ask this gate decides; the drill's R24 literal)

THE WORLD (section 4.1). 18 fault classes, one detector each, 365 days. A healthy detector catches a plant of
its class with probability c_k (the class's own fresh catch rate on the 2026-10-03 runs); a broken one catches
nothing. Each healthy detector breaks with hazard LAM per day; a break is repaired FIX_DAYS after a run first
grades it MISSED (K03: MISSED 2026-11-30, CAUGHT 2026-12-01). A launched run fails whole with probability
P_FAIL and records nothing. A run plants 2 instances per class (fixed + fresh seed) and takes RUN_DAYS to land.

THE POLICIES (section 4.3). Cadence: C7 (full weekly), C28 (full monthly), R18 (one class a day, each class
every 18 days, two controls per launch), HAND (the record: a full run about every 60 days). Bound on proof:
B = cadence x {1, 2, 4} and none; supersession on or off.

THE MEASURES. FP: share of broken class-days on which the class reads PLANTED (a broken detector hidden from
the hunt). FU: share of healthy class-days (c_k > 0) on which it does NOT read PLANTED (a healthy detector sent
to the hunt). LAG: mean days from a break to the first run grading it MISSED. COPIES: nightly copies per week.

Deterministic: every draw from random.Random(seed); seeds fixed and fresh are in section 4.4.
"""
from __future__ import annotations

import argparse
import json
import random
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

R24 = "R-CL1214-1"
CLASSES = 18
#: fresh catch rate per class, 2026-10-03 runs (a355fd5, 382b157 x2): caught/planted over the three runs
C_K = {"K01": 1.0, "K02": 0.0, "K03": 1.0, "K04": 1.0, "K05": 4 / 6, "K06": 1.0, "K07": 1.0, "K08": 0.0,
       "K09": 1.0, "K10": 1.0, "K11": 1.0, "K12": 1.0, "K13": 1.0, "K14": 0.0, "K15": 0.0, "K16": 1.0,
       "K17": 0.5, "K18": 0.0}
#: one regression in 78 days over 18 classes (K03), derived from data; the sensitivity arms scale it
LAM0 = 1.0 / (18 * 78)
FIX_DAYS = 1
RUN_DAYS = 1
DAYS = 365
WARM = 90


def schedule(policy: str, day: int):
    """The classes a run launched on ``day`` plants, or None."""
    ks = sorted(C_K)
    if policy == "C7":
        return ks if day % 7 == 0 else None
    if policy == "C28":
        return ks if day % 28 == 0 else None
    if policy == "R18":
        return [ks[day % 18]]
    if policy == "HAND":
        return ks if day % 60 == 0 else None
    raise ValueError(policy)


CADENCE = {"C7": 7, "C28": 28, "R18": 18, "HAND": 60}
COPIES = {"C7": (2 + 72) / 1.0, "C28": (2 + 72) / 4.0, "R18": 7 * (2 + 4), "HAND": (2 + 72) * 7 / 60.0}


def simulate(policy: str, bound_mult, supersede: bool, lam: float, p_fail: float, seed: int) -> dict:
    rng = random.Random(seed)
    ks = sorted(C_K)
    broken = {k: False for k in ks}
    broke_on = {k: None for k in ks}
    fix_on = {k: None for k in ks}
    # evidence per class: list of (day, flipped) for every landed run that planted the class
    ev = {k: [] for k in ks}
    # seed the record with one full run at day 0 (the 2026-10-03 state)
    for k in ks:
        ev[k].append((0, rng.random() < 1 - (1 - C_K[k]) ** 2))
    cad = CADENCE[policy]
    bound = None if bound_mult is None else bound_mult * cad
    pending = []
    fp_num = fp_den = fu_num = fu_den = 0
    lags = []
    for day in range(1, DAYS + 1):
        for k in ks:
            if fix_on[k] is not None and day >= fix_on[k]:
                broken[k], broke_on[k], fix_on[k] = False, None, None
            if not broken[k] and rng.random() < lam:
                broken[k], broke_on[k] = True, day
        plan = schedule(policy, day)
        if plan is not None:
            ok = rng.random() >= p_fail
            res = []
            for k in plan:
                c = 0.0 if broken[k] else C_K[k]
                res.append((k, rng.random() < 1 - (1 - c) ** 2))
            if ok:
                pending.append((day + RUN_DAYS, res))
        for land, res in [p for p in pending if p[0] == day]:
            for k, flipped in res:
                ev[k].append((day, flipped))
                if not flipped and broken[k] and C_K[k] > 0 and fix_on[k] is None:
                    lags.append(day - broke_on[k])
                    fix_on[k] = day + FIX_DAYS
        pending = [p for p in pending if p[0] > day]
        if day <= WARM:
            continue
        for k in ks:
            if C_K[k] == 0:
                continue
            rows = ev[k]
            if supersede:
                rows = rows[-1:]
            planted = any(f and (bound is None or day - d <= bound) for d, f in rows)
            if broken[k]:
                fp_den += 1
                fp_num += planted
            else:
                fu_den += 1
                fu_num += not planted
    return {"fp": fp_num / fp_den if fp_den else 0.0, "fp_den": fp_den,
            "fu": fu_num / fu_den if fu_den else 0.0, "lag": statistics.fmean(lags) if lags else None,
            "n_lag": len(lags)}


def arm(policy, bound_mult, supersede, lam, p_fail, seeds):
    rs = [simulate(policy, bound_mult, supersede, lam, p_fail, s) for s in seeds]
    fp_den = sum(r["fp_den"] for r in rs)
    fp = sum(r["fp"] * r["fp_den"] for r in rs) / fp_den if fp_den else 0.0
    lags = [r["lag"] for r in rs if r["lag"] is not None]
    return {"policy": policy, "bound_mult": bound_mult, "supersede": supersede, "lam": lam, "p_fail": p_fail,
            "fp": round(fp, 4), "fu": round(statistics.fmean(r["fu"] for r in rs), 4),
            "lag": round(statistics.fmean(lags), 2) if lags else None,
            "copies_per_week": round(COPIES[policy], 1)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="fixed")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    seeds = list(range(1, 201)) if a.seeds == "fixed" else list(range(20261221, 20261221 + 200))
    rows = []
    for lam in (LAM0 * 0.5, LAM0, LAM0 * 5.6):
        for p_fail in (0.0, 0.4):
            for policy in ("C7", "C28", "R18", "HAND"):
                for bm in (1, 2, 4, None):
                    for sup in (False, True):
                        rows.append(arm(policy, bm, sup, lam, p_fail, seeds))
    out = {"r24": R24, "seeds": a.seeds, "rows": rows}
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1) + chr(10), a.out)
    for r in rows:
        print(json.dumps(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
