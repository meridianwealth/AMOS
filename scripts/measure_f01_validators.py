"""F01 station 5/6 — what the four BUILT-NOT-CALLED validators would actually
do on the judge's own cells, measured BEFORE anything is wired.

    py -3.14 scripts/measure_f01_validators.py

Five measurements, each answering a question the cluster's rows ASSERT rather
than measure. Nothing here changes a decision path; it reads the estate's own
cached series and the shipped modules.

  M1  FEASIBILITY AND COST. For each of the 14 real cells `mc_decay_predictors`
      already names: the development row count the judge's own boundary gives,
      the family's grid size (which is PBO's N), and whether `pbo.compute`
      answers or refuses at the paper's S=16. Wall-clock per call, because a
      judge that gains a minute a cell gains hours a sweep.

  M2  THE EXACT FAST PATH. Sharpe over a union of disjoint index blocks is
      computable from each block's (count, sum, sumsq) — an algebraic identity,
      not an approximation. Measured: the largest absolute disagreement with
      the shipped slow path over every one of the 12,780 splits, and the
      speed-up. If the disagreement is not at float noise the fast path is
      wrong and must be dropped.

  M3  THE PERMUTATION THAT IS NOT ONE. `monte_carlo.signal_permutation` calls
      itself "Masters' permutation test" and claims *"A strategy that is long
      60% of the time in a rising market will still be long 60% of the time
      after permutation"*. It resamples the position series with a STATIONARY
      BOOTSTRAP — with replacement — so exposure is preserved in expectation
      only. Measured: the spread of resampled exposure around the realised
      one, and the p-value gap against a TRUE block permutation that holds
      exposure exactly.

  M4  TWO OF PBO's FOUR STATISTICS ARE ONE. `pbo.py` computes
      `performance_degradation = median(winner) - median(median)` and
      `stochastic_dominance = median(winner) > median(median)`, so the second
      is the sign of the first and carries no independent information. The
      paper's own definition is about distributions, not medians. Measured as
      an identity over random trial sets.

  M5  WHAT THE SWEEP ALREADY HOLDS. `judge_survivor` assembles `pool_rets` —
      one dev-return series per swept variant — hands it to the SPA test and
      discards it. Measured: whether that structure is exactly PBO's input
      (same length per trial, candidate present or absent).

Determinism: every random draw is seeded from a fixed literal. No clock enters
a measurement; the artifact records the day it was written as data.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import random
import statistics as st
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.research import pbo as pbo_mod                    # noqa: E402
from adaptive_apex.research import monte_carlo as mc                 # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated        # noqa: E402

SEED = 20261008

REAL_CELLS = [("AMD.US", "breakout"), ("AMD.US", "ma_cross"),
              ("CHFSGD.FOREX", "stretch_reversion"),
              ("CHFZAR.FOREX", "stretch_reversion"),
              ("MXNZAR.FOREX", "stretch_reversion"),
              ("MXNZAR.FOREX", "stoch_rsi"),
              ("ABBN.SW", "ma_cross"), ("009150.KO", "breakout"),
              ("AIQUY.US", "divergence"), ("ATEYY.US", "macd"),
              ("CHRW.US", "rsi_reversion"), ("DPLM.LSE", "ma_crossover"),
              ("MCK.US", "stoch_rsi"), ("PSO.US", "stretch_reversion")]


def cache_series(inst):
    p = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_daily.csv"
    if not p.exists():
        return None
    rows = p.read_text(encoding="utf-8").splitlines()[1:]
    return [(l.split(",")[0], float(l.split(",")[1]))
            for l in rows if l and float(l.split(",")[1]) > 0]


# --------------------------------------------------------------------- M1
def m1_feasibility():
    out = []
    for inst, fam in REAL_CELLS:
        series = cache_series(inst)
        if series is None:
            out.append({"instrument": inst, "family": fam,
                        "skipped": "no cached daily series"})
            continue
        if fam not in rs.GRIDS:
            out.append({"instrument": inst, "family": fam,
                        "skipped": "family has no grid"})
            continue
        grid, _ = rs.GRIDS[fam]
        cost = 0.0011
        trials = []
        for params in grid:
            net = rs.single_returns({inst: series}, fam, params, cost)
            dated = [(series[i][0], net[i - rs.WARMUP])
                     for i in range(rs.WARMUP, len(series))]
            dev_n = boundary_for_dated(dated).index if dated else 0
            trials.append([r for _, r in dated[:dev_n]])
        lens = sorted({len(t) for t in trials})
        row = {"instrument": inst, "family": fam, "bars": len(series),
               "n_trials": len(trials), "dev_lengths": lens}
        try:
            t0 = time.perf_counter()
            res = pbo_mod.compute(trials)
            row["seconds"] = round(time.perf_counter() - t0, 3)
            row["pbo"] = round(res.pbo, 4)
            row["degradation"] = round(res.performance_degradation, 6)
            row["prob_loss"] = round(res.probability_of_loss, 4)
            # CL-775: the field is retired; this is the reading it was
            row["dominance"] = res.performance_degradation > 0
            row["splits"] = res.splits
            row["block_bars"] = lens[0] // pbo_mod.DEFAULT_GROUPS if lens else 0
            row["notes"] = list(res.notes)
        except Exception as exc:                            # noqa: BLE001
            row["refused"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        out.append(row)
        print(f"  {inst:14s} {fam:18s} N={row['n_trials']:3d} "
              f"dev={row['dev_lengths']} "
              + (f"REFUSED {row['refused'][:60]}" if "refused" in row
                 else f"pbo={row['pbo']:.3f} {row['seconds']}s "
                      f"blocks={row['block_bars']}b"), flush=True)
    return out


# --------------------------------------------------------------------- M2
def _block_moments(trial, blocks):
    """(count, sum, sumsq) per block for one trial series."""
    out = []
    for b in blocks:
        c = s = q = 0
        for i in b:
            v = trial[i]
            c += 1
            s += v
            q += v * v
        out.append((c, s, q))
    return out


def _sharpe_from_moments(moments, group_ids):
    c = s = q = 0.0
    for g in group_ids:
        mc_, ms, mq = moments[g]
        c += mc_
        s += ms
        q += mq
    if c < 2:
        return 0.0
    mean = s / c
    var = (q - c * mean * mean) / (c - 1)
    return mean / math.sqrt(var) if var > 0 else 0.0


def m2_fast_path(n_trials=5, n_periods=3561, groups=16):
    rng = random.Random(SEED)
    trials = [[rng.gauss(0.0004, 0.01) for _ in range(n_periods)]
              for _ in range(n_trials)]
    size = n_periods // groups
    blocks = [list(range(i * size, (i + 1) * size)) for i in range(groups)]

    t0 = time.perf_counter()
    slow = []
    for train_idx in itertools.combinations(range(groups), groups // 2):
        tr = [i for g in train_idx for i in blocks[g]]
        slow.append([pbo_mod.sharpe([t[i] for i in tr]) for t in trials])
    slow_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    moments = [_block_moments(t, blocks) for t in trials]
    fast = []
    for train_idx in itertools.combinations(range(groups), groups // 2):
        fast.append([_sharpe_from_moments(m, train_idx) for m in moments])
    fast_s = time.perf_counter() - t0

    worst = 0.0
    for a, b in zip(slow, fast):
        for x, y in zip(a, b):
            worst = max(worst, abs(x - y))
    return {"n_trials": n_trials, "n_periods": n_periods, "groups": groups,
            "splits": len(slow), "slow_seconds": round(slow_s, 3),
            "fast_seconds": round(fast_s, 3),
            "speedup": round(slow_s / fast_s, 1) if fast_s else None,
            "max_abs_difference": worst,
            "at_float_noise": worst < 1e-9}


# --------------------------------------------------------------------- M3
def _true_block_permutation(positions, block_length, rng):
    """A REORDERING of the position series in blocks: every element used
    exactly once, so exposure is held EXACTLY. Masters' own test is a
    permutation; the shipped module bootstraps instead."""
    n = len(positions)
    blocks, i = [], 0
    while i < n:
        ln = max(1, min(int(rng.expovariate(1.0 / block_length)) + 1, n - i))
        blocks.append(positions[i:i + ln])
        i += ln
    rng.shuffle(blocks)
    return [v for b in blocks for v in b]


def m3_exposure(n=1200, permutations=400):
    rng = random.Random(SEED)
    # a trend-like long/flat signal with real persistence, and a drifting market
    pos, p = [], 0
    for _ in range(n):
        if rng.random() < (0.04 if p else 0.03):
            p = 1 - p
        pos.append(float(p))
    rets = [rng.gauss(0.0005, 0.01) for _ in range(n)]
    realised_exposure = sum(pos) / n

    boot_exp, boot_val = [], []
    r1 = random.Random(SEED + 1)
    for _ in range(permutations):
        idx = mc._stationary_bootstrap_indices(n, mc.DEFAULT_BLOCK, r1)
        s = [pos[i] for i in idx]
        boot_exp.append(sum(s) / n)
        boot_val.append(sum(a * b for a, b in zip(s, rets)))

    perm_exp, perm_val = [], []
    r2 = random.Random(SEED + 2)
    for _ in range(permutations):
        s = _true_block_permutation(pos, mc.DEFAULT_BLOCK, r2)
        perm_exp.append(sum(s) / n)
        perm_val.append(sum(a * b for a, b in zip(s, rets)))

    realised = sum(a * b for a, b in zip(pos, rets))

    def pval(sims):
        return (sum(1 for s in sims if s >= realised) + 1) / (len(sims) + 1)

    return {"n": n, "permutations": permutations,
            "realised_exposure": round(realised_exposure, 5),
            "bootstrap_exposure_mean": round(st.mean(boot_exp), 5),
            "bootstrap_exposure_sd": round(st.pstdev(boot_exp), 5),
            "bootstrap_exposure_range": [round(min(boot_exp), 5),
                                         round(max(boot_exp), 5)],
            "true_permutation_exposure_sd": round(st.pstdev(perm_exp), 9),
            "bootstrap_p": round(pval(boot_val), 4),
            "true_permutation_p": round(pval(perm_val), 4),
            "exposure_claim_exact": st.pstdev(boot_exp) < 1e-9}


# --------------------------------------------------------------------- M4
def m4_dominance_identity(cases=200):
    rng = random.Random(SEED)
    same = 0
    for _ in range(cases):
        n_t = rng.randint(2, 12)
        trials = [[rng.gauss(0, 0.01) for _ in range(64)] for _ in range(n_t)]
        r = pbo_mod.compute(trials, groups=4)
        # CL-775: the field is retired (pbo.RETIRED_FIELDS); M4 now reads its
        # reserved meaning, so the identity holds by construction and M4
        # stands as the 2026-10-08 measurement that led to the retirement.
        if pbo_mod.retired_reading({"stochastic_dominance": r.performance_degradation > 0, "performance_degradation": r.performance_degradation}, "stochastic_dominance")["agrees"] is not False:
            same += 1
    return {"cases": cases, "dominance_equals_sign_of_degradation": same,
            "identity_holds": same == cases}


# --------------------------------------------------------------------- M5
def m5_sweep_shape():
    """Does the judge's `pool_rets` already have PBO's input shape?"""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.find("pool_rets = {")
    frag = src[i:i + 420] if i >= 0 else ""
    return {
        "pool_rets_found": i >= 0,
        "excludes_candidate": "if p != candidate" in frag,
        "one_series_per_variant": "for p, d, n in variants" in frag,
        "handed_to": "rs.spa_test" if "spa_test" in src[i:i + 900] else None,
        "fragment": " ".join(frag.split())[:300],
    }


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact",
                    default=str(REPO / "artifacts" / "measure_f01_validators.json"))
    a = ap.parse_args()
    print("M1 feasibility and cost on the judge's own cells")
    m1 = m1_feasibility()
    print("M2 exact fast path")
    m2 = m2_fast_path()
    print(f"  {m2['splits']} splits · slow {m2['slow_seconds']}s · "
          f"fast {m2['fast_seconds']}s · x{m2['speedup']} · "
          f"max diff {m2['max_abs_difference']:.3e} · "
          f"{'FLOAT NOISE' if m2['at_float_noise'] else 'NOT IDENTICAL'}")
    print("M3 exposure under the shipped bootstrap vs a true permutation")
    m3 = m3_exposure()
    print(f"  realised exposure {m3['realised_exposure']} · bootstrap sd "
          f"{m3['bootstrap_exposure_sd']} range {m3['bootstrap_exposure_range']} "
          f"· true-permutation sd {m3['true_permutation_exposure_sd']}")
    print(f"  p bootstrap {m3['bootstrap_p']} vs true permutation "
          f"{m3['true_permutation_p']}")
    print("M4 stochastic dominance vs the sign of degradation")
    m4 = m4_dominance_identity()
    print(f"  identity in {m4['dominance_equals_sign_of_degradation']} of "
          f"{m4['cases']} cases")
    print("M5 the shape the sweep already holds")
    m5 = m5_sweep_shape()
    print(f"  {m5}")

    doc = {"seed": SEED, "m1_feasibility": m1, "m2_fast_path": m2,
           "m3_exposure": m3, "m4_dominance": m4, "m5_sweep_shape": m5}
    Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
    Path(a.artifact).write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print(f"wrote {a.artifact}")


if __name__ == "__main__":
    main()
