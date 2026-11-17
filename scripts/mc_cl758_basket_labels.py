"""CL-758 (F06): the basket D1 simulation pre-registered in
`research/R-CL758-basket-regime-label.md` (committed 5b307e27 BEFORE this script existed).

F06's D1 world (`scripts/mc_f06_trial_slots.py` `d1_label_semantics`) extended to equal-weight baskets of
M members, a share q of which follow a common regime path. The reader is FIXED: per regime, one pooled
member slice per trial. Three label semantics differ only in how many trials the registry counts as
having examined each regime: POOLED-mean, POOLED-sum, MODE. FWER per semantic, world and seed.

No clock. Seeded `random.Random` only. The record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import collections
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
from adaptive_apex.research import trial_registry as tr           # noqa: E402

R24 = {
    "red": ["MODE in the q = 0.3 world: FWER above 0.05 + 2 SE on at least one fixed seed (the plant)."],
    "green": ["POOLED-mean, or else POOLED-sum, at or below 0.05 + 2 SE in both worlds on all seeds."],
    "same_path": "every semantic reads the same worlds, trials and reader; only the count differs.",
    "seeds": {"fixed": [7, 11], "fresh": [20261117]},
}

M = 8                                    # pre-registered, a priori
QS = (0.3, 0.8)                          # pre-registered worlds
SEMS = ("POOLED-mean", "POOLED-sum", "MODE")
SHARES, MEAN_RUN = f06.D1_SHARES, f06.D1_MEAN_RUN
TRIALS, WINDOW, SERIES, WORLDS = f06.D1_TRIALS, f06.D1_WINDOW, f06.D1_SERIES, f06.D1_WORLDS
MIN, ALPHA = f06.MIN_SLICE, f06.ALPHA
STATES = sorted(SHARES)
VOL = {s: (0.6 if s.startswith("LOW") else 1.5) for s in SHARES}


def world(rng, q):
    common = f06._regime_path(rng, SERIES, SHARES, MEAN_RUN)
    coupled = [rng.random() < q for _ in range(M)]
    paths = [common if c else f06._regime_path(rng, SERIES, SHARES, MEAN_RUN) for c in coupled]
    rets = [[rng.gauss(0.0, VOL[p[t]]) for t in range(SERIES)] for p in paths]
    return common, paths, rets


def examined(P):
    """The examined set under each semantic, for one window. P: M x window state codes."""
    mb = np.bincount(P.ravel(), minlength=len(STATES))
    per_date = np.stack([(P == i).sum(0) for i in range(len(STATES))])   # states x dates
    mode = np.bincount(per_date.argmax(0), minlength=len(STATES))      # ties to name order
    return {"POOLED-mean": {STATES[i] for i in range(len(STATES)) if mb[i] / P.shape[0] >= MIN},
            "POOLED-sum": {STATES[i] for i in range(len(STATES)) if mb[i] >= MIN},
            "MODE": {STATES[i] for i in range(len(STATES)) if mode[i] >= MIN}}


def run_world(rng, q):
    common, paths, rets = world(rng, q)
    code = {st_: i for i, st_ in enumerate(STATES)}
    PA = np.array([[code[x] for x in p] for p in paths], dtype=np.int8)
    RA = np.array(rets)
    slices = collections.defaultdict(list)
    counts = {k: collections.Counter() for k in SEMS + ("ORACLE",)}
    i1_bad = 0
    i3_bad = 0
    for _k in range(TRIALS):
        end = rng.randrange(WINDOW, SERIES)
        idx = range(end - WINDOW, end)
        pos, on = [], rng.random() < 0.5
        for _i in idx:
            if rng.random() < 0.05:
                on = not on
            pos.append(1.0 if on else -1.0)
        P = PA[:, end - WINDOW:end]
        ex = examined(P)
        for sem in SEMS:
            for s in ex[sem]:
                counts[sem][s] += 1
        if q == 1.0:
            lab = tr.join_regime_label({str(t): (common[t], "FILTERED") for t in idx},
                                       [str(t) for t in idx])
            if set(tr.regimes_examined(lab, minimum_bars=MIN)) != ex["POOLED-mean"]:
                i1_bad += 1
        X = RA[:, end - WINDOW:end] * np.array(pos)[None, :] / M
        looked = set()
        for i, s in enumerate(STATES):                     # the FIXED reader
            sl = X[P == i]
            if sl.size >= MIN:
                slices[s].append(f06._p_one_sided(f06._t_stat(sl.tolist()), int(sl.size)))
                counts["ORACLE"][s] += 1
                looked.add(s)
        if looked != ex["POOLED-sum"]:
            i3_bad += 1
    hit = {}
    for sem in SEMS + ("ORACLE",):
        hit[sem] = any(min(ps) <= ALPHA / (max(counts[sem][s], 1) * len(STATES))
                       for s, ps in slices.items())
    looks = {sem: [len(ps) / max(counts[sem][s], 1) for s, ps in slices.items()] for sem in SEMS}
    RUN_WORLD_I3.append(i3_bad)
    return hit, looks, i1_bad


RUN_WORLD_I3: list = []
ORACLE_SEEDS = [7, 11, 4242]          # second pre-registration (b2e167f7): 4242 unseen


def run_oracle(seed, q):
    """Each semantic against the ORACLE on the same worlds (second pre-registration, b2e167f7)."""
    rng = random.Random(seed * 1000 + int(q * 100))
    worlds = WORLDS if q != 1.0 else 20
    bc = {k: [0, 0] for k in SEMS}
    hits = {k: 0 for k in SEMS + ("ORACLE",)}
    looks = {k: [] for k in SEMS}
    i1 = 0
    del RUN_WORLD_I3[:]
    for _w in range(worlds):
        h, lk, b = run_world(rng, q)
        i1 += b
        for k in hits:
            hits[k] += h[k]
        for k in SEMS:
            looks[k].extend(lk[k])
            if h[k] and not h["ORACLE"]:
                bc[k][0] += 1
            elif h["ORACLE"] and not h[k]:
                bc[k][1] += 1
    out = {"worlds": worlds, "fwer": {k: v / worlds for k, v in hits.items()},
           "looks_per_counted_look_median": {k: st.median(v) if v else None for k, v in looks.items()},
           "i1_bad_trials": i1, "i3_bad_trials": sum(RUN_WORLD_I3), "vs_oracle": {}}
    for k, (b, c) in bc.items():
        ex = (b - c) / worlds
        se = math.sqrt(max((b + c) / worlds - ex ** 2, 0.0)) / math.sqrt(worlds)
        out["vs_oracle"][k] = {"b": b, "c": c, "excess": round(ex, 4), "se_paired": round(se, 4),
                               "pass": (b + c == 0) or ex <= 2 * se}
    return out


def main_oracle(run_on: str, twice: bool) -> int:
    def everything():
        out = {f"{s}|{q}": run_oracle(s, q) for s in ORACLE_SEEDS for q in QS}
        out["I1_joint_twin"] = run_oracle(ORACLE_SEEDS[0], 1.0)
        return out

    rec = everything()
    bar = ALPHA + 2 * math.sqrt(ALPHA * (1 - ALPHA) / WORLDS)
    failed = []
    if rec["I1_joint_twin"]["i1_bad_trials"]:
        failed.append("I1")
    if any(v["i3_bad_trials"] for k, v in rec.items() if "|" in k):
        failed.append("I3")
    if twice and json.dumps(everything(), sort_keys=True) != json.dumps(rec, sort_keys=True):
        failed.append("I2")
    cases = [k for k in rec if "|" in k]
    passes = {k: all(rec[c]["vs_oracle"][k]["pass"] for c in cases) for k in SEMS}
    sum_twin_ok = passes["POOLED-sum"]
    mode_red = any(not rec[f"{s}|0.3"]["vs_oracle"]["MODE"]["pass"] for s in ORACLE_SEEDS)
    oracle_over = [c for c in cases if rec[c]["fwer"]["ORACLE"] > bar]
    if passes["POOLED-mean"] and sum_twin_ok:
        finding = "both pass: the choice between POOLED-mean and POOLED-sum goes to Hussain with the undercount figures"
    elif sum_twin_ok:
        finding = "POOLED-mean fails, POOLED-sum passes: station 3 tilts to POOLED-sum, a finding for Hussain"
    else:
        finding = "VOID: POOLED-sum (the twin) failed against the oracle"
    void = bool(failed) or not sum_twin_ok
    rec["decision"] = {"bar": round(bar, 4), "passes_vs_oracle": passes, "MODE_plant_red": mode_red,
                       "oracle_over_bar_cases": oracle_over,
                       "reader_door_row_owed": bool(oracle_over), "finding": finding,
                       "failed_invariants": failed, "void": void}
    verdict = "GREEN" if not void and mode_red else "RED"
    print(json.dumps(rec, indent=1))
    print(f"\n{verdict}: {finding}; MODE plant {'RED (caught)' if mode_red else 'NOT caught'}; "
          f"oracle over the bar on {oracle_over or 'no case'}; invariants {failed or 'OK'}")
    from adaptive_apex.governance import gate_report
    name = f"artifacts/mc_cl758_basket_oracle_{run_on}.json"
    gate_report.write_record(json.dumps({"run_on": run_on, "record": rec, "verdict": verdict,
                                         "pre_registration": "research/R-CL758-basket-regime-label.md, second (b2e167f7)"},
                                        indent=1, sort_keys=True), name)
    print(f"record {name}")
    return 0 if verdict == "GREEN" else 1


def run(seed, q):
    rng = random.Random(seed * 1000 + int(q * 100))
    hits = {k: 0 for k in SEMS}
    looks = {k: [] for k in SEMS}
    i1 = 0
    worlds = WORLDS if q != 1.0 else 20
    for _w in range(worlds):
        h, lk, b = run_world(rng, q)
        i1 += b
        for k in SEMS:
            hits[k] += h[k]
            looks[k].extend(lk[k])
    return {"worlds": worlds, "fwer": {k: v / worlds for k, v in hits.items()},
            "looks_per_counted_look_median": {k: st.median(v) if v else None for k, v in looks.items()},
            "i1_bad_trials": i1}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--oracle", action="store_true")
    a = ap.parse_args()
    if a.oracle:
        return main_oracle(a.run_on, a.twice)
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]

    def everything():
        out = {f"{s}|{q}": run(s, q) for s in seeds for q in QS}
        out["I1_joint_twin"] = run(seeds[0], 1.0)
        return out

    rec = everything()
    se = math.sqrt(ALPHA * (1 - ALPHA) / WORLDS)
    bar = ALPHA + 2 * se
    failed = []
    if rec["I1_joint_twin"]["i1_bad_trials"]:
        failed.append("I1")
    if a.twice and json.dumps(everything(), sort_keys=True) != json.dumps(rec, sort_keys=True):
        failed.append("I2")
    ok_all = lambda sem: all(rec[f"{s}|{q}"]["fwer"][sem] <= bar for s in seeds for q in QS)  # noqa: E731
    r758 = ("POOLED-mean" if ok_all("POOLED-mean") else
            "POOLED-sum" if ok_all("POOLED-sum") else "none: finding recorded, the build waits")
    mode_red = any(rec[f"{s}|0.3"]["fwer"]["MODE"] > bar for s in R24["seeds"]["fixed"])
    rec["decision"] = {"bar": round(bar, 4), "R758": r758, "MODE_plant_red": mode_red,
                       "failed_invariants": failed}
    verdict = "GREEN" if not failed and mode_red else "RED"
    print(json.dumps(rec, indent=1))
    print(f"\n{verdict}: R758 = {r758}; MODE plant {'RED (caught)' if mode_red else 'NOT caught'}; "
          f"invariants {'OK' if not failed else failed}")
    from adaptive_apex.governance import gate_report
    name = f"artifacts/mc_cl758_basket_labels_{a.run_on}.json"
    gate_report.write_record(json.dumps({"run_on": a.run_on, "R24": R24, "record": rec, "verdict": verdict,
                                         "pre_registration": "research/R-CL758-basket-regime-label.md (5b307e27)"},
                                        indent=1, sort_keys=True), name)
    print(f"record {name}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
