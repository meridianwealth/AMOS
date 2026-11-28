"""CL-758 (F06), step 4 redo: the dependence run pre-registered in
`research/R-CL758-basket-regime-label.md` (committed bf422976 BEFORE this script existed).

The basket D1 world with a common return factor of weight rho on each date. The exact look is R-EFF with
the true rho (Kish's average cluster size); the reader is cluster-robust (one per-date sum per date, the
Fama-MacBeth form Petersen 2009 prescribes for a time effect). Rules compared: R-SUM, R-MEAN, the oracle
R-EFF, and MODE (the plant).

No clock; seeded generators only. The record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics as st
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_f06_trial_slots as f06                                  # noqa: E402

PREREG = "research/R-CL758-basket-regime-label.md, step 4 (bf422976)"
M = 8
QS = (0.3, 0.8)
RHOS = (0.0, 0.5, 0.9)
SEEDS = (7, 11, 9001)
FIXED = (7, 11)
RULES = ("SUM", "MEAN", "EFF", "MODE")
SHARES, MEAN_RUN = f06.D1_SHARES, f06.D1_MEAN_RUN
TRIALS, WINDOW, SERIES, WORLDS = f06.D1_TRIALS, f06.D1_WINDOW, f06.D1_SERIES, f06.D1_WORLDS
MIN, ALPHA = f06.MIN_SLICE, f06.ALPHA
STATES = sorted(SHARES)
NS = len(STATES)
VOLA = np.array([0.6 if s.startswith("LOW") else 1.5 for s in STATES])


def world(rr: random.Random, ng, q, rho):
    common = f06._regime_path(rr, SERIES, SHARES, MEAN_RUN)
    coupled = [rr.random() < q for _ in range(M)]
    paths = [common if c else f06._regime_path(rr, SERIES, SHARES, MEAN_RUN) for c in coupled]
    code = {s: i for i, s in enumerate(STATES)}
    PA = np.array([[code[x] for x in p] for p in paths], dtype=np.int8)
    f = ng.standard_normal(SERIES)
    e = ng.standard_normal((M, SERIES))
    RA = VOLA[PA] * (math.sqrt(rho) * f[None, :] + math.sqrt(1 - rho) * e)
    return PA, RA


def sets(P, rho):
    out = {k: set() for k in RULES}
    per_date = np.stack([(P == i).sum(0) for i in range(NS)])        # states x dates
    mode = np.bincount(per_date.argmax(0), minlength=NS)
    for i in range(NS):
        mt = per_date[i]
        mb = int(mt.sum())
        if mb >= MIN:
            out["SUM"].add(i)
        if mb / M >= MIN:
            out["MEAN"].add(i)
        if mb:
            mstar = float((mt.astype(float) ** 2).sum() / mb)
            if mb / (1 + (mstar - 1) * rho) >= MIN:
                out["EFF"].add(i)
        if mode[i] >= MIN:
            out["MODE"].add(i)
    return out, per_date


def run_world(rr, ng, q, rho):
    PA, RA = world(rr, ng, q, rho)
    counts = {k: np.zeros(NS, dtype=int) for k in RULES}
    slices = {i: [] for i in range(NS)}
    under = {k: [0, 0] for k in RULES}          # (oracle pairs the rule missed, oracle pairs)
    bad = {"I1": 0, "I4": 0}
    for _k in range(TRIALS):
        end = rr.randrange(WINDOW, SERIES)
        pos, on = [], rr.random() < 0.5
        for _ in range(WINDOW):
            if rr.random() < 0.05:
                on = not on
            pos.append(1.0 if on else -1.0)
        P = PA[:, end - WINDOW:end]
        R = RA[:, end - WINDOW:end] * np.array(pos)[None, :] / M
        ex, per_date = sets(P, rho)
        if not (ex["MEAN"] <= ex["EFF"] <= ex["SUM"]):
            bad["I4"] += 1
        if rho == 0.0 and ex["EFF"] != ex["SUM"]:
            bad["I1"] += 1
        for k in RULES:
            for i in ex[k]:
                counts[k][i] += 1
            under[k][0] += len(ex["EFF"] - ex[k])
            under[k][1] += len(ex["EFF"])
        for i in ex["EFF"]:                         # the cluster-robust reader
            mask = P == i
            y = (R * mask).sum(0)[per_date[i] > 0]
            slices[i].append(f06._p_one_sided(f06._t_stat(y.tolist()), int(y.size)))
    hit = {k: any(ps and min(ps) <= ALPHA / (max(int(counts[k][i]), 1) * NS)
                  for i, ps in slices.items()) for k in RULES}
    over = {k: (int(counts[k].sum()), int(counts["EFF"].sum())) for k in RULES}
    return hit, under, over, bad


def run_case(seed, q, rho):
    tag = seed * 1000 + int(q * 10) * 10 + int(rho * 10)
    rr = random.Random(tag)
    ng = np.random.default_rng(tag)
    hits = {k: 0 for k in RULES}
    bc = {k: [0, 0] for k in RULES}
    und = {k: [0, 0] for k in RULES}
    ovr = {k: [0, 0] for k in RULES}
    bad = {"I1": 0, "I4": 0}
    for _w in range(WORLDS):
        h, u, o, b = run_world(rr, ng, q, rho)
        for k in RULES:
            hits[k] += h[k]
            und[k][0] += u[k][0]
            und[k][1] += u[k][1]
            ovr[k][0] += o[k][0]
            ovr[k][1] += o[k][1]
            if h[k] and not h["EFF"]:
                bc[k][0] += 1
            elif h["EFF"] and not h[k]:
                bc[k][1] += 1
        for k in bad:
            bad[k] += b[k]
    out = {"fwer": {k: v / WORLDS for k, v in hits.items()}, "bad": bad, "vs_oracle": {}}
    for k in RULES:
        b, c = bc[k]
        ex = (b - c) / WORLDS
        se = math.sqrt(max((b + c) / WORLDS - ex ** 2, 0.0)) / math.sqrt(WORLDS)
        out["vs_oracle"][k] = {"b": b, "c": c, "excess": round(ex, 4), "se_paired": round(se, 4),
                               "pass": (b + c == 0) or ex <= 2 * se,
                               "under": round(und[k][0] / und[k][1], 4) if und[k][1] else None,
                               "over_ratio": round(ovr[k][0] / ovr[k][1], 4) if ovr[k][1] else None}
    return out


def everything():
    return {f"{s}|{q}|{r}": run_case(s, q, r) for s in SEEDS for q in QS for r in RHOS}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--twice", action="store_true")
    a = ap.parse_args()
    rec = everything()
    failed = []
    if any(v["bad"]["I1"] for v in rec.values()):
        failed.append("I1")
    if any(v["bad"]["I4"] for v in rec.values()):
        failed.append("I4")
    if a.twice and json.dumps(everything(), sort_keys=True) != json.dumps(rec, sort_keys=True):
        failed.append("I2")
    sum_ok = all(v["vs_oracle"]["SUM"]["under"] == 0 and v["vs_oracle"]["SUM"]["pass"] for v in rec.values())
    mode_red = any(not rec[f"{s}|0.3|{r}"]["vs_oracle"]["MODE"]["pass"] for s in FIXED for r in RHOS)
    cost = {r: st.median(v["vs_oracle"]["SUM"]["over_ratio"] for k, v in rec.items() if k.endswith(f"|{r}"))
            for r in RHOS}
    mean_under = {r: st.median(v["vs_oracle"]["MEAN"]["under"] for k, v in rec.items() if k.endswith(f"|{r}"))
                  for r in RHOS}
    decision = {"R758d": ("R-SUM recommended" if sum_ok else "R-SUM withdrawn: finding recorded, the build waits"),
                "MODE_plant_red": mode_red, "SUM_over_ratio_median_by_rho": cost,
                "MEAN_under_median_by_rho": mean_under, "failed_invariants": failed,
                "void": bool(failed)}
    verdict = "GREEN" if not failed and mode_red else "RED"
    out = {"run_on": a.run_on, "pre_registration": PREREG, "record": rec, "decision": decision,
           "verdict": verdict}
    print(json.dumps(decision, indent=1))
    print(f"\n{verdict}: {decision['R758d']}; MODE plant {'RED (caught)' if mode_red else 'NOT caught'}; "
          f"invariants {failed or 'OK'}")
    from adaptive_apex.governance import gate_report
    name = f"artifacts/mc_cl758_dependence_{a.run_on}.json"
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), name)
    print(f"record {name}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
