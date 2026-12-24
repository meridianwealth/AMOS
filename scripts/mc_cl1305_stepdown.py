"""MC gate for CL-1305 (F301, session A6): the step-down SPA keeps the family-wise error and finds the
real rules a single step misses. Pre-registered in research/R-CL1305-stepdown-and-eb.md section 9,
committed alone (d8f43153) before this file.

Runs on the SHIPPED `hansen_spa.spa_stepdown_test` (single-step p's are its `p_single`, the same
draws). The RED plant tests each model at its OWN bootstrap p, no maximum, on the same draws.

Run:
  py -3.14 scripts/mc_cl1305_stepdown.py --fresh YYYYMMDD --out artifacts/R-CL1305/stepdown_gate.json
  py -3.14 scripts/mc_cl1305_stepdown.py --fresh 0 --reps 10 --smoke   (crash-only, no record)
  add --plant-marginal to run the RED plant in place of the shipped step-down
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adaptive_apex.research import hansen_spa as HS  # noqa: E402

R24 = {
    "red": ["--plant-marginal: each model at its own bootstrap p, no maximum; MUST breach (a), the "
            "family-wise error, in E0 at k 12"],
    "green": ["the shipped step-down on the same worlds and draws: (a) FWE <= 0.05 + 2 se in every world; "
              "(b) power >= the single step's in E2 and E3 and above it by 0.02 in E2 or E3 at k 12; "
              "(c) p_stepdown <= p_single and step 1 = the global p on every replicate"],
    "same_path": "hansen_spa._consistent_null's draws and t, read by the step-down or by the plant",
    "seeds": {"fixed": [1305], "fresh": "the run day"},
}

ALPHA, T, SIGMA, RHO, BLOCK, B = 0.05, 250, 0.01, 0.5, 5.0, 400
FIXED = 1305


def worlds(k):
    q = max(1, k // 4)
    e0 = {f"n{i}": (-1.0 if i < q else 0.0) for i in range(k)}
    def edges(srs):
        w = {f"e{i}": s for i, s in enumerate(srs)}
        w.update({f"n{i}": 0.0 for i in range(k - len(srs))})
        return w
    return {"E0": e0, "E1": edges([3.0]), "E2": edges([3.5, 2.0]), "E3": edges([2.0, 2.0, 2.0])}


def draw(rng, sr):
    mu = {m: s / math.sqrt(252) * SIGMA for m, s in sr.items()}
    out = {m: [] for m in sr}
    for _ in range(T):
        f = rng.gauss(0, 1)
        for m in sr:
            out[m].append(mu[m] + SIGMA * (math.sqrt(RHO) * f + math.sqrt(1 - RHO) * rng.gauss(0, 1)))
    return out


def one(series, seed, plant):
    if plant:
        names, t, null = HS._consistent_null(series, None, block_length=BLOCK, resamples=B, seed=seed)
        rej = {k for j, k in enumerate(names)
               if float((null[:, j] >= max(0.0, float(t[j]))).mean()) <= ALPHA}
        return rej, rej, True
    res = HS.spa_stepdown_test(models=series, block_length=BLOCK, resamples=B, seed=seed)
    sd = set(HS.stepdown_rejections(res, alpha=ALPHA))
    single = {k for k, p in res.p_single.items() if p <= ALPHA}
    top = max(res.statistic, key=lambda k: (res.statistic[k], k))
    ok = (all(res.p_stepdown[k] <= res.p_single[k] + 1e-12 for k in res.p_single)
          and abs(res.p_stepdown[top] - res.p_single[top]) < 1e-12)
    return sd, single, ok


def run(seed, reps, plant):
    out = {}
    for k in (4, 12):
        for wname, sr in worlds(k).items():
            rng = random.Random(f"{seed}|{k}|{wname}")
            fwe = fwe1 = 0
            pw = pw1 = 0.0
            inv = True
            real = [m for m, s in sr.items() if s > 0]
            for r in range(reps):
                s = draw(rng, sr)
                sd, single, ok = one(s, seed * 1000 + r, plant)
                inv = inv and ok
                fwe += any(m.startswith("n") for m in sd)
                fwe1 += any(m.startswith("n") for m in single)
                if real:
                    pw += len(sd & set(real)) / len(real)
                    pw1 += len(single & set(real)) / len(real)
            out[f"k{k}_{wname}"] = {"fwe": fwe / reps, "fwe_single": fwe1 / reps,
                                    "power": pw / reps if real else None,
                                    "power_single": pw1 / reps if real else None,
                                    "invariants": inv}
    return out


def score(res, reps, plant):
    bound = ALPHA + 2 * math.sqrt(ALPHA * (1 - ALPHA) / reps)
    a = all(v["fwe"] <= bound for v in res.values())
    if plant:
        return {"bound": bound, "a": a, "red_breach_E0_k12": res["k12_E0"]["fwe"] > bound}
    b_ge = all(res[w]["power"] >= res[w]["power_single"] for w in res if w[-2:] in ("E2", "E3"))
    b_gain = any(res[w]["power"] - res[w]["power_single"] >= 0.02 for w in ("k12_E2", "k12_E3"))
    c = all(v["invariants"] for v in res.values())
    return {"bound": bound, "a": a, "b_ge": b_ge, "b_gain": b_gain, "c": c,
            "pass": a and b_ge and b_gain and c}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--plant-marginal", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = [FIXED] + ([a.fresh] if a.fresh and a.fresh != FIXED else [])
    rec = {"gate": "mc_cl1305_stepdown", "prereg": "d8f43153", "plant": a.plant_marginal,
           "reps": a.reps, "alpha": ALPHA, "T": T, "B": B, "seeds": {}}
    for s in seeds:
        res = run(s, a.reps, a.plant_marginal)
        rec["seeds"][str(s)] = {"worlds": res, "score": score(res, a.reps, a.plant_marginal)}
        print(s, json.dumps(rec["seeds"][str(s)]["score"]))
        for w, v in res.items():
            print(f"  {w}: {json.dumps(v)}")
    if a.smoke:
        return 0
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1), a.out)
    key = "red_breach_E0_k12" if a.plant_marginal else "pass"
    return 0 if all(v["score"][key] for v in rec["seeds"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
