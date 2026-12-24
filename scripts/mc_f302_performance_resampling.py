"""MC gate for F302 (session A9): CL-1307 (an interval on the Sharpe and the
mean), CL-1308 (the trade-order drawdown distribution), CL-1309 (the seed
band on a gating p). Pre-registered in research/R-F302-performance-resampling.md
section 9, committed alone before this gate was run.

Every leg runs the SHIPPED `adaptive_apex.research.performance_resampling`;
each RED plant reads the same record or calls the same function with one
thing wrong, so a plant that does not breach is a gate that cannot see.

Run:
  py -3.14 scripts/mc_f302_performance_resampling.py --fresh YYYYMMDD --out artifacts/R-F302/gate.json
  py -3.14 scripts/mc_f302_performance_resampling.py --fresh 0 --smoke        (crash-only, no record)
  add --plant-iid, --plant-realised or --plant-same-seed to run that leg's RED plant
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

import numpy as np  # noqa: E402

from adaptive_apex.research import hansen_spa as HS  # noqa: E402
from adaptive_apex.research import performance_resampling as PR  # noqa: E402

R24 = {
    "red": [
        "--plant-iid: the interval read from the SAME record's iid_sharpe_lo/hi (iid delta "
        "method, no dependence); MUST breach G1(a) in W4 (AR(1) 0.2, t5)",
        "--plant-realised: the trade leg's p95 replaced by the realised drawdown (risk read "
        "from one path, CL-1308's fault); MUST breach G2(b) at n 40",
        "--plant-same-seed: rerun_seeds returns the base seed k times (same-seed determinism "
        "only, CL-1309's fault); MUST breach G3(b)"],
    "green": [
        "G1 (a) bootstrap Sharpe coverage >= 0.95 - 2 se_R in every world W1..W4 at T 250; "
        "(b) the same for the mean interval",
        "G2 (a) invariants on every replicate; (b) IID world: a fresh ordering of the same "
        "trades has maxDD <= perm_p95 in >= 0.95 - 2 se_R at n 7 (exact) and n 40; "
        "(c) IID runs-test flag rate (p < 0.05) <= 0.05 + 2 se_R at n 40; "
        "(d) CLUSTER runs-test flag rate >= 0.50 at n 40",
        "G3 (a) the sd of p over seeds at a fixed data set with p near 0.05 is within "
        "[0.80, 1.25] of mc_p_band's se; (b) among bases whose band straddles, seed_stability "
        "records a flip on >= 0.50; (c) at a data set with p near 0.005 the band straddles on "
        "<= 0.05 + 2 se of bases"],
    "reported_not_gated": [
        "the plant's coverage in every world", "CLUSTER: a fresh draw of NEW trades from the "
        "same process covered by boot_p95 (the counter-source's understatement, measured)"],
    "same_path": "performance_resampling.sharpe_interval / trade_sequence_risk / seed_stability",
    "seeds": {"fixed": [302], "fresh": "the run day"},
}

FIXED = 302
T = 250
MU = 0.10            # true per-bar Sharpe in every G1 world (each has unit variance)
WORLDS = ("W1-normal-iid", "W2-t5-iid", "W3-garch", "W4-ar1-t5")


def _t5(rng, n):
    return rng.standard_t(5, n) / math.sqrt(5 / 3)


def g1_series(world, rng):
    if world == "W1-normal-iid":
        e = rng.standard_normal(T)
    elif world == "W2-t5-iid":
        e = _t5(rng, T)
    elif world == "W3-garch":
        om, a, b = 0.05, 0.10, 0.85          # unconditional variance 1
        z = rng.standard_normal(T + 200)
        h, e_all, prev = 1.0, [], 0.0
        for t in range(T + 200):
            h = om + a * prev * prev + b * h
            prev = math.sqrt(h) * z[t]
            e_all.append(prev)
        e = np.array(e_all[200:])
    else:
        phi = 0.2                            # innovation variance 1 - phi^2: unit variance
        u = _t5(rng, T + 200) * math.sqrt(1 - phi * phi)
        x, out = 0.0, []
        for t in range(T + 200):
            x = phi * x + u[t]
            out.append(x)
        e = np.array(out[200:])
    return MU + e


def leg_g1(seed, reps, plant):
    rng = np.random.default_rng(seed)
    se_r = math.sqrt(0.95 * 0.05 / reps)
    line = 0.95 - 2 * se_r
    out = {}
    for w in WORLDS:
        hit_s = hit_m = hit_iid = 0
        for r in range(reps):
            x = g1_series(w, rng)
            rec = PR.sharpe_interval(x, seed=seed * 1000 + r, resamples=999)
            lo, hi = ((rec.iid_sharpe_lo, rec.iid_sharpe_hi) if plant
                      else (rec.sharpe_lo, rec.sharpe_hi))
            hit_s += lo <= MU <= hi
            hit_m += rec.mean_lo <= MU <= rec.mean_hi
            hit_iid += rec.iid_sharpe_lo <= MU <= rec.iid_sharpe_hi
        out[w] = {"sharpe_coverage": hit_s / reps, "mean_coverage": hit_m / reps,
                  "iid_coverage_reported": hit_iid / reps}
    a = all(v["sharpe_coverage"] >= line for v in out.values())
    b = all(v["mean_coverage"] >= line for v in out.values())
    return {"line": line, "worlds": out, "a": a, "b": b}


def trades(world, n, rng):
    if world == "IID":
        return [max(-0.9, rng.gauss(0.005, 0.04)) for _ in range(n)]
    state = rng.random() < 0.5               # CLUSTER: win/loss state persists 0.8
    out = []
    for _ in range(n):
        if rng.random() > 0.8:
            state = not state
        m = abs(rng.gauss(0.0, 0.04)) + 0.002
        out.append(m if state else max(-0.9, -m))
    return out


def leg_g2(seed, reps, plant):
    rng = random.Random(seed)
    se_r = math.sqrt(0.95 * 0.05 / reps)
    res = {}
    inv_ok = True
    for n, paths in ((7, PR.TRADE_PATHS), (40, 2000)):
        for world in ("IID", "CLUSTER"):
            cov = flag = fresh_cov = 0
            for r in range(reps):
                tr = trades(world, n, rng)
                rec = PR.trade_sequence_risk(tr, seed=seed * 1000 + r, paths=paths)
                p95 = rec.realised_max_drawdown if plant else rec.perm_maxdd_p95
                inv_ok &= (rec.perm_maxdd_p50 <= rec.perm_maxdd_p95 <= rec.perm_maxdd_p99
                           and rec.boot_maxdd_p50 <= rec.boot_maxdd_p95 <= rec.boot_maxdd_p99
                           and 0 < rec.realised_maxdd_percentile <= 1
                           and rec.exact == (math.factorial(n) <= paths)
                           and rec.boot_terminal_p05 <= rec.boot_terminal_p50)
                shuffled = list(tr)
                rng.shuffle(shuffled)
                logs = [math.log1p(v) for v in shuffled]
                cov += PR._dd_and_terminal(logs)[0] <= p95 + 1e-12
                flag += (rec.runs_p_value is not None and rec.runs_p_value < 0.05)
                new = [math.log1p(v) for v in trades(world, n, rng)]
                fresh_cov += PR._dd_and_terminal(new)[0] <= rec.boot_maxdd_p95 + 1e-12
            res[f"{world}-n{n}"] = {"order_coverage": cov / reps,
                                    "runs_flag_rate": flag / reps,
                                    "fresh_trades_boot_coverage_reported": fresh_cov / reps}
    line = 0.95 - 2 * se_r
    return {"line": line, "cells": res, "a": inv_ok,
            "b": all(res[f"IID-n{n}"]["order_coverage"] >= line for n in (7, 40)),
            "c": res["IID-n40"]["runs_flag_rate"] <= 0.05 + 2 * math.sqrt(0.05 * 0.95 / reps),
            "d": res["CLUSTER-n40"]["runs_flag_rate"] >= 0.50}


def _spa_world(rng, shift):
    c = [rng.gauss(0.0, 0.01) for _ in range(T)]
    pool = {f"m{i}": [rng.gauss(0.0, 0.01) for _ in range(T)] for i in range(4)}
    return c, pool


def _p(c, pool, shift, seed):
    return HS.spa_test(candidate="c", candidate_returns=[v + shift for v in c],
                       pool_returns=pool, block_length=HS.KC4_BLOCK_LENGTH,
                       resamples=HS.KC4_RESAMPLES, seed=seed).p_consistent


def _tune(c, pool, target, seed):
    lo, hi = -0.003, 0.004
    for _ in range(16):
        mid = (lo + hi) / 2
        if _p(c, pool, mid, seed) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def leg_g3(seed, bases, plant):
    rng = random.Random(seed)
    c, pool = _spa_world(rng, 0.0)
    out = {}
    original = PR.rerun_seeds
    if plant:
        PR.rerun_seeds = lambda base, k=PR.RERUN_SEEDS: [int(base)] * k
    try:
        for name, target in (("near", 0.05), ("far", 0.005)):
            shift = _tune(c, pool, target, seed)
            ps, straddle, flips = [], 0, 0
            for i in range(bases):
                s = seed * 100_000 + i
                p = _p(c, pool, shift, s)
                ps.append(p)
                st = PR.seed_stability(p, draws=HS.KC4_RESAMPLES,
                                       line=HS.KC4_SIGNIFICANCE_LEVEL, base_seed=s,
                                       rerun=lambda z: _p(c, pool, shift, z))
                if st.band.straddles:
                    straddle += 1
                    flips += bool(st.flips)
            mean_p = sum(ps) / len(ps)
            sd = math.sqrt(sum((v - mean_p) ** 2 for v in ps) / (len(ps) - 1))
            se = PR.mc_p_band(mean_p, HS.KC4_RESAMPLES, HS.KC4_SIGNIFICANCE_LEVEL).se
            out[name] = {"shift": shift, "mean_p": mean_p, "sd_over_seeds": sd,
                         "formula_se": se, "ratio": sd / se, "bases": bases,
                         "straddling": straddle, "flipped": flips}
    finally:
        PR.rerun_seeds = original
    near, far = out["near"], out["far"]
    return {"cells": out, "a": 0.80 <= near["ratio"] <= 1.25,
            "b": near["straddling"] > 0 and near["flipped"] / near["straddling"] >= 0.50,
            "c": far["straddling"] / bases <= 0.05 + 2 * math.sqrt(0.05 * 0.95 / bases)}


def run(seed, reps, bases, plants):
    return {"seed": seed,
            "G1": leg_g1(seed, reps, "iid" in plants),
            "G2": leg_g2(seed, reps, "realised" in plants),
            "G3": leg_g3(seed, bases, "same-seed" in plants)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--bases", type=int, default=100)
    ap.add_argument("--out")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--plant-iid", action="store_true")
    ap.add_argument("--plant-realised", action="store_true")
    ap.add_argument("--plant-same-seed", action="store_true")
    a = ap.parse_args(argv)
    plants = {p for p, on in (("iid", a.plant_iid), ("realised", a.plant_realised),
                              ("same-seed", a.plant_same_seed)) if on}
    reps, bases = (10, 6) if a.smoke else (a.reps, a.bases)
    seeds = [FIXED] + ([a.fresh] if a.fresh else [])
    rep = {"R24": R24, "plants": sorted(plants), "reps": reps, "bases": bases,
           "runs": [run(s, reps, bases, plants) for s in seeds]}
    verdict = {}
    for r in rep["runs"]:
        for g in ("G1", "G2", "G3"):
            for k, v in r[g].items():
                if k in ("a", "b", "c", "d"):
                    verdict[f"{g}{k}@{r['seed']}"] = v
    rep["verdict"] = verdict
    rep["green"] = all(verdict.values())
    text = json.dumps(rep, indent=2, sort_keys=True, default=float)
    print(text)
    if a.out and not a.smoke:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
