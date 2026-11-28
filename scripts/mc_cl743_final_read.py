"""CL-743 four-step redo, step 4: the simulation PRE-REGISTERED in research/R-CL743-four-step-redo.md
("Step 4", committed at b1dec7ef, plant semantics clarified at cead95e3, both before this script was
written). Does any reading policy give honest verdicts on worlds that hold what step 1 MEASURED (the
placebo is a regime change; the share of sessions submitting a close fell 0.818 -> 0.558)?

Policies: P-O2 (the shipped rule at n=42 and n=430), P-O3 (non-inferiority at 0.15, unconditional),
P-O4 (A4's combination), P-RB (conditional on submission, never-read sessions), P-RA (no read).

The bootstrap. The shipped reader resamples sessions with replacement (`measure_cutover.bootstrap`,
2,000 resamples). For a 0/1 measure, resampling n values with replacement from a sample with k ones gives
a count distributed Binomial(n, k/n), exactly, so the resampled mean is drawn that way here (vectorised).
Resamples: 500, a departure stated in the pre-registration.

R24 (the convention fixed at cead95e3): the verdict is RED whenever any measure meets the overturn
test (a read is honest there) or the reproduction check fails; GREEN otherwise. On the healthy W-M run the
verdict IS the finding, whichever way it goes. Determinism: seeded; no clock read (RUN_ON is a literal).

Run:  py -3.14 scripts/mc_cl743_final_read.py --seed 743 --seed 20261119 --out artifacts/mc_cl743_final_read/run_2026-11-19.json
      py -3.14 scripts/mc_cl743_final_read.py --plant-a4-world          # must read RED
      py -3.14 scripts/mc_cl743_final_read.py --plant-no-reproduction   # must read RED
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

PREREG = "research/R-CL743-four-step-redo.md Step 4 (b1dec7ef; R24 clarified cead95e3)"
RUN_ON = "2026-11-19"
R24 = {
    "red": [
        "--plant-a4-world: W-M's scoring on W-A4's draws (no exposure shift, placebo drawn at the before "
        "rate). P-O3 on handoff_check must meet the overturn test, so the verdict must read RED.",
        "--plant-no-reproduction: the before window drawn at 0.5 for every cell, so the reproduction "
        "check (rule 2) fails and the verdict reads RED.",
    ],
    "healthy": "W-M on seeds 743 and 20261119: the verdict is the finding (GREEN = no read is honest, R-A stands).",
    "invariants": {
        "rule1": "a measure overturns R-A where a policy has false harm <= 0.10, wrong reassurance <= 0.10 "
                 "at Delta 0.15 and useful reassurance >= 0.50 at Delta 0, in W-M on both seeds",
        "rule2": "W-A4, handoff_check, P-O3: useful reassurance within 0.10 of 0.72 and wrong reassurance "
                 "within 0.10 of 0.03 (A4's section 5)",
    },
    "seeds": {"fixed": [743], "fresh": [20261119]},
}
# Step 1's measurements (research/data/R-CL743/step1b_out.json, step1_out.json); build_method's lack of
# dependence on submission is chosen a priori (the pre-registration says so).
MEASURES = {
    #                   P(skip|submitted), P(skip|not submitted), placebo rate
    "handoff_check": (0.241, 0.917, 0.022),
    "log_fault": (0.296, 0.333, 0.174),
    "record_ruling": (0.852, 0.750, 0.739),
    "build_method": (0.333, 0.333, 1.000),
}
SHARE_BEFORE, SHARE_AFTER_M = 0.818, 0.558
N_BEFORE, N_PLACEBO, N1, N2 = 66, 46, 42, 430
DELTAS = (0.0, 0.15, 0.25)
MARGIN = 0.15
WORLDS, RESAMPLES = 400, 500
A4_REPRO = {"useful": 0.72, "wrong": 0.03}


def boot(rng, x, y):
    """Resampled mean(y) - mean(x), RESAMPLES draws, exactly as resampling 0/1 sessions."""
    bx = rng.binomial(len(x), x.mean(), RESAMPLES) / len(x)
    by = rng.binomial(len(y), y.mean(), RESAMPLES) / len(y)
    return np.sort(by - bx)


def q(d, p):
    return d[min(len(d) - 1, max(0, int(p * len(d))))]


def one_world(rng, m, delta, world, plant_rate):
    cs, cn, pl = MEASURES[m]
    share_after = SHARE_BEFORE if world == "W-A4" else SHARE_AFTER_M
    sb = rng.random(N_BEFORE) < SHARE_BEFORE
    if plant_rate is not None:
        before = (rng.random(N_BEFORE) < plant_rate).astype(float)
    else:
        before = (rng.random(N_BEFORE) < np.where(sb, cs, cn)).astype(float)
    p_unc = SHARE_BEFORE * cs + (1 - SHARE_BEFORE) * cn
    placebo = (rng.random(N_PLACEBO) < (p_unc if world == "W-A4" else pl)).astype(float)
    sa = rng.random(N2) < share_after
    pa = np.clip(np.where(sa, cs, cn) + delta, 0, 1)
    after = (rng.random(N2) < pa).astype(float)
    plac = before.mean() - placebo.mean()
    out = {}
    # P-O2: the shipped rule at both looks
    harm2, ndc_final = False, False
    for n in (N1, N2):
        a = after[:n]
        d = boot(rng, before, a)
        lo, hi = q(d, 0.025), q(d, 0.975)
        diff = a.mean() - before.mean()
        moved = (lo > 0 or hi < 0) and abs(diff) > abs(plac)
        if moved and diff > 0:
            harm2 = True
        if n == N2:
            ndc_final = not moved
    out["P-O2"] = ("harm" if harm2 else ("reassure" if ndc_final else "unanswered"))
    # P-O3: non-inferiority, unconditional, n = 430
    d = boot(rng, before, after)
    harm3 = q(d, 0.005) > 0
    nw3 = q(d, 0.95) < MARGIN
    out["P-O3"] = "harm" if harm3 else ("reassure" if nw3 else "unanswered")
    # P-O4: harm by P-O2's arm, reassurance by P-O3's arm (reassurance only where no harm is read)
    out["P-O4"] = "harm" if harm2 else ("reassure" if nw3 else "unanswered")
    # P-RB: conditional on submission, never-read sessions
    bsub, asub = before[sb], after[N1:][sa[N1:]]
    if len(bsub) >= 2 and len(asub) >= 2:
        d = boot(rng, bsub, asub)
        out["P-RB"] = "harm" if q(d, 0.025) > 0 else ("reassure" if q(d, 0.95) < MARGIN else "unanswered")
    else:
        out["P-RB"] = "unanswered"
    out["P-RA"] = "unanswered"
    return out


def run(seed, world, plant_rate=None):
    rng = np.random.default_rng(seed)
    res = {}
    for m in MEASURES:
        for delta in DELTAS:
            counts = {}
            for _ in range(WORLDS):
                for pol, v in one_world(rng, m, delta, world, plant_rate).items():
                    counts.setdefault(pol, {"harm": 0, "reassure": 0, "unanswered": 0})[v] += 1
            res[f"{m} delta={delta:.2f}"] = {p: {k: v / WORLDS for k, v in c.items()} for p, c in counts.items()}
    return res


def score(res):
    """Per measure and policy: (a) false harm, (b) harm found, (c) wrong reassurance, (d) useful reassurance."""
    out = {}
    for m in MEASURES:
        for pol in ("P-O2", "P-O3", "P-O4", "P-RB", "P-RA"):
            z, h15, h25 = (res[f"{m} delta={d:.2f}"][pol] for d in DELTAS)
            out[f"{m} {pol}"] = {"a_false_harm": z["harm"], "b_harm_15": h15["harm"], "b_harm_25": h25["harm"],
                                 "c_wrong_reassure_15": h15["reassure"], "d_useful_reassure_0": z["reassure"]}
    return out


def overturns(sc):
    return sorted(k for k, s in sc.items() if s["a_false_harm"] <= 0.10 and s["c_wrong_reassure_15"] <= 0.10
                  and s["d_useful_reassure_0"] >= 0.50)


# ------------------------------------------------------------------ run 2
# PRE-REGISTERED in research/R-CL743-four-step-redo.md "Step 4, run 2" (bfc8ef0d), before this code.
PREREG2 = "research/R-CL743-four-step-redo.md Step 4 run 2 (bfc8ef0d)"
R24_RUN2 = {
    "red": [
        "--plant-pooled-baseline: handoff_check judged by P-RB against the pooled two-regime before window "
        "while the after window continues the late regime; it must NOT reach READ for handoff_check.",
        "--plant-no-selection: s = 0 only; log_fault and record_ruling must reach READ (strict).",
    ],
    "healthy": "seeds 743 and 20261119, s in {-1,-0.5,0,0.5,1}: the per-measure READ / R-A verdict is the finding.",
}
SHARE_AFTER = 0.558
N_UNREAD = 388
S_LEVELS = (-1.0, -0.5, 0.0, 0.5, 1.0)
DELTAS2 = (0.0, 0.10, 0.15, 0.25)
# measure: (before n, share submitting, P(skip|sub) or None for a Beta draw, Beta (k, n), P(skip|not sub), policy)
RUN2 = {
    "log_fault": (66, 0.818, 0.296, None, 0.333, "P-RB"),
    "record_ruling": (66, 0.818, 0.852, None, 0.750, "P-RB"),
    "handoff_check": (43, 0.860, None, (1, 37), 0.833, "P-RD-cond"),
    "build_method": (43, 0.860, None, (0, 37), 0.167, "P-RD-all"),
}
POOLED_HANDOFF = (66, 0.818, 0.241, 0.917)


def wilson(k, n, z):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe(k1, n1, k2, n2, z):
    """Newcombe (1998) method 10: the hybrid score interval for p2 - p1."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1, z)
    l2, u2 = wilson(k2, n2, z)
    d = p2 - p1
    return d - np.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2), d + np.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)


def world2(rng, m, delta, s, plant_pooled):
    nb, shb, cs, beta, cn, pol = RUN2[m]
    true_cs = cs if beta is None else rng.beta(1 + beta[0], 1 + beta[1] - beta[0])
    # before window
    if plant_pooled and m == "handoff_check":
        nb, shb, bcs, bcn = POOLED_HANDOFF
        pol = "P-RB"
    else:
        bcs, bcn = true_cs, cn
    bsub = rng.random(nb) < shb
    bskip = rng.random(nb) < np.where(bsub, bcs, bcn)
    # after window (the late regime continues; the plant changes only the baseline)
    qa = min(1.0, true_cs + delta)
    would = rng.random(N_UNREAD) < shb
    latent = rng.random(N_UNREAD) < qa
    trim = max(0.0, 1 - SHARE_AFTER / shb)
    mean_w = (1 + s) * qa + (1 - s) * (1 - qa)
    pt = np.minimum(1.0, trim * np.where(latent, 1 + s, 1 - s) / max(mean_w, 1e-9))
    turned = would & (rng.random(N_UNREAD) < pt)
    asub = would & ~turned
    askip = np.where(asub, latent, rng.random(N_UNREAD) < min(1.0, cn + delta))
    if pol == "P-RB":
        x, y = bskip[bsub].astype(float), askip[asub].astype(float)
        if len(x) < 2 or len(y) < 2:
            return "unanswered"
        d = boot(rng, x, y)
        return "harm" if q(d, 0.025) > 0 else ("reassure" if q(d, 0.95) < MARGIN else "unanswered")
    if pol == "P-RD-cond":
        k1, n1, k2, n2 = int(bskip[bsub].sum()), int(bsub.sum()), int(askip[asub].sum()), int(asub.sum())
    else:
        k1, n1, k2, n2 = int(bskip.sum()), nb, int(askip.sum()), N_UNREAD
    if n1 == 0 or n2 == 0:
        return "unanswered"
    lo95, _ = newcombe(k1, n1, k2, n2, 1.959964)
    _, hi90 = newcombe(k1, n1, k2, n2, 1.644854)
    return "harm" if lo95 > 0 else ("reassure" if hi90 < MARGIN else "unanswered")


def run2(seed, s_levels, plant_pooled):
    rng = np.random.default_rng(seed)
    res = {}
    for m in RUN2:
        for s in s_levels:
            for delta in DELTAS2:
                c = {"harm": 0, "reassure": 0, "unanswered": 0}
                for _ in range(WORLDS):
                    c[world2(rng, m, delta, s, plant_pooled)] += 1
                res[f"{m} s={s:+.1f} delta={delta:.2f}"] = {k: v / WORLDS for k, v in c.items()}
    return res


def judge2(res, s_levels):
    out = {}
    for m in RUN2:
        per_s = {}
        for s in s_levels:
            z, h15 = res[f"{m} s={s:+.1f} delta=0.00"], res[f"{m} s={s:+.1f} delta=0.15"]
            per_s[s] = (z["harm"] <= 0.10 and h15["reassure"] <= 0.10 and z["reassure"] >= 0.50)
        strict = all(per_s.values())
        named = all(v for s, v in per_s.items() if abs(s) <= 0.5)
        out[m] = {"meets_by_s": {f"{s:+.1f}": v for s, v in per_s.items()},
                  "verdict": "READ (strict)" if strict else ("READ (assumption named)" if named else "R-A")}
    return out


def main2(a):
    seeds = a.seed or [743, 20261119]
    s_levels = (0.0,) if a.plant_no_selection else S_LEVELS
    record = {"prereg": PREREG2, "run_on": RUN_ON, "R24": R24_RUN2,
              "plant": "pooled-baseline" if a.plant_pooled_baseline else ("no-selection" if a.plant_no_selection else None),
              "seeds": {}}
    verdicts = []
    for seed in seeds:
        res = run2(seed, s_levels, a.plant_pooled_baseline)
        j = judge2(res, s_levels)
        record["seeds"][seed] = {"cells": res, "judged": j}
        verdicts.append(j)
        for k, r in res.items():
            print(f"seed {seed} {k:38s} harm {r['harm']:.3f}  reassure {r['reassure']:.3f}")
        for m, v in j.items():
            print(f"seed {seed} {m}: {v['verdict']}  {v['meets_by_s']}")
    final = {}
    for m in RUN2:
        vs = [v[m]["verdict"] for v in verdicts]
        final[m] = ("READ (strict)" if all(x == "READ (strict)" for x in vs) else
                    "READ (assumption named)" if all(x.startswith("READ") for x in vs) else "R-A")
    record["final"] = final
    reads = [m for m, v in final.items() if v != "R-A"]
    record["verdict"] = ("RED: READ for " + ", ".join(f"{m} [{final[m]}]" for m in reads)) if reads else "GREEN"
    plant_ok = None
    if a.plant_pooled_baseline:
        plant_ok = final["handoff_check"] == "R-A"
    if a.plant_no_selection:
        plant_ok = final["log_fault"] == "READ (strict)" and final["record_ruling"] == "READ (strict)"
    record["plant_held"] = plant_ok
    if a.out:
        from adaptive_apex.governance import gate_report
        print(gate_report.write_record(json.dumps(record, indent=1, sort_keys=True), a.out))
    print("final:", final)
    if plant_ok is not None:
        print("PLANT HELD" if plant_ok else "PLANT FAILED")
    print(record["verdict"])
    return 1 if reads else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-a4-world", action="store_true")
    ap.add_argument("--plant-no-reproduction", action="store_true")
    ap.add_argument("--run2", action="store_true")
    ap.add_argument("--plant-pooled-baseline", action="store_true")
    ap.add_argument("--plant-no-selection", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.run2:
        return main2(a)
    seeds = a.seed or R24["seeds"]["fixed"]
    plant_rate = 0.5 if a.plant_no_reproduction else None
    record, reds = {"prereg": PREREG, "run_on": RUN_ON, "R24": R24,
                    "plant": "a4-world" if a.plant_a4_world else ("no-reproduction" if a.plant_no_reproduction else None),
                    "seeds": {}}, []
    per_seed_over = []
    for seed in seeds:
        wm = score(run(seed, "W-A4" if a.plant_a4_world else "W-M", plant_rate))
        wa4 = score(run(seed + 1, "W-A4", plant_rate))
        rep = wa4["handoff_check P-O3"]
        repro_ok = (abs(rep["d_useful_reassure_0"] - A4_REPRO["useful"]) <= 0.10
                    and abs(rep["c_wrong_reassure_15"] - A4_REPRO["wrong"]) <= 0.10)
        over = overturns(wm)
        per_seed_over.append(set(over))
        record["seeds"][seed] = {"W-M" if not a.plant_a4_world else "W-M scoring on W-A4 draws": wm,
                                 "W-A4": wa4, "reproduction": {"handoff_check P-O3": rep, "holds": repro_ok},
                                 "overturns_this_seed": over}
        for k, s in sorted(wm.items()):
            print(f"seed {seed} {k:28s} a {s['a_false_harm']:.3f}  b15 {s['b_harm_15']:.3f}  b25 {s['b_harm_25']:.3f}  "
                  f"c15 {s['c_wrong_reassure_15']:.3f}  d0 {s['d_useful_reassure_0']:.3f}")
        print(f"seed {seed} reproduction (W-A4 handoff_check P-O3): useful {rep['d_useful_reassure_0']:.3f}, "
              f"wrong {rep['c_wrong_reassure_15']:.3f} -> {'holds' if repro_ok else 'FAILS'}")
        if not repro_ok:
            reds.append(f"rule 2: reproduction fails on seed {seed}")
    both = sorted(set.intersection(*per_seed_over)) if per_seed_over else []
    record["overturns_on_all_seeds"] = both
    if both:
        reds.append("rule 1: a read is honest for " + ", ".join(both))
    record["verdict"] = "RED: " + "; ".join(reds) if reds else "GREEN"
    if a.out:
        from adaptive_apex.governance import gate_report
        print(gate_report.write_record(json.dumps(record, indent=1, sort_keys=True), a.out))
    print(record["verdict"])
    return 1 if reds else 0


if __name__ == "__main__":
    sys.exit(main())
