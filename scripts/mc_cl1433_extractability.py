"""CL-1433 / F321 gate: does the shipped C-O10 diversification factor recover a
patch's planted downside dependence on the book, where the carried 1.0 and the
average (Pearson) do not?

R24 = {
    "red": [
        "plant C: the carried 1.0 prior (today's index) on the worlds; J2 must fail",
        "plant B: 1 - clip(weighted Pearson) on the same baskets; J5 must fail",
    ],
    "green": ["no plant: arm A (the shipped diversification.patch_diversification) holds "
              "J2, J5 and J4 on every seed; J1 (rank, per T), J3 and arm M are reported, "
              "not bars"],
    "same_path": "the shipped basket_returns, patch_diversification and d_of, over the same "
                 "drawn worlds for every arm (common random numbers)",
    "seeds": {"fixed": [1433, 20261211], "fresh": "--seed"},
}

Pre-registered in research/R-CL1433-1-life-and-diversification-four-steps.md,
section "4. Step 4a". Worlds (all chosen a priori): a market factor M with a
persistent volatility state (enter high w.p. 0.02, stay w.p. 0.95; high days
M = -1 + 3 N(0,1), else M ~ N(0,1)), the Forbes-Rigobon mechanism by which
tail co-movement exceeds the average. Book: 4 members,
r_k = b_k M + e_k, b_k ~ U(0.5, 2.0), e_k ~ N(0,1), weight 1 each. Patch:
m in {5, 20} members, r_i = beta(day) M + jitter_i M + 1.5 e_i, where
beta = beta_n on normal days and beta_c on high-state days, beta_n ~ U(0, 2),
beta_c ~ U(0, 3) per world (so tail and average dependence differ), jitter_i ~
U(-0.1, 0.1). Sample length T in {3000, 6000} days (the live patches hold 2,630-11,256, note section 1). A world's TRUE D is
1 - clip(g4 rho) of the same world on 40,000 days (the large-sample value of
the ruled estimator; R-CL-17/18 rule the tail, so the tail is the truth).

Arms on the T-day sample:
  A  shipped: patch_diversification(basket_returns(members), held_book=book)
  B  plant:   1 - clip(book-weighted mean Pearson of the basket to each member)
  C  plant:   1.0
  M  reported: arm A run on ONE member's series instead of the basket

Criteria (fixed before the run; set after a disclosed feasibility probe on seed 7,
never a gate seed, research note section 4):
  J2  level: mean |arm - true D| over the worlds where A and the truth both measure
      <= 0.12, and A's strictly below B's and C's
  J5  level bias: |mean(arm - true D)| over the same worlds <= 0.05
  J1  reported, not a bar: Spearman(true D, arm), overall and per T
  J3  reported: share of worlds A measures (an unmeasured world is None, not a value)
  J4  identity: d_of equals scheduler.Candidate.score on 6 probes (1e-15); A on a
      fixed probe equals 1 - clip(g4 rho); A is None on an independent-tail probe.
Plants: C must fail J2; B must fail J5. GREEN = A passes J2, J5, J4 on every seed
and both plants fail as stated.
ROUND 2 (pre-registration 6e240f7d, note section 6): unchanged scoring; an o4e
feasibility block is read before any world is drawn. Records
artifacts/mc_cl1433_extractability_r2_seed<seed>.json.
Usage: py -3.14 scripts/mc_cl1433_extractability.py --seed 1433 --prereg SHA [--worlds 120] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.prospecting.diversification import (  # noqa: E402
    basket_returns, d_of, patch_diversification)
from adaptive_apex.research.judge import g4_correlation_to_book  # noqa: E402
from adaptive_apex.testing.scheduler import Candidate  # noqa: E402

R24 = {
    "red": [
        "plant C: the carried 1.0 prior (today's index) on the worlds; J2 must fail",
        "plant B: 1 - clip(weighted Pearson) on the same baskets; J5 must fail",
    ],
    "green": ["no plant: arm A (the shipped diversification.patch_diversification) holds "
              "J2, J5 and J4 on every seed; J1 (rank, per T), J3 and arm M are reported, "
              "not bars"],
    "same_path": "the shipped basket_returns, patch_diversification and d_of, over the same "
                 "drawn worlds for every arm (common random numbers)",
    "seeds": {"fixed": [1433, 20261211], "fresh": "--seed"},
}
TRUE_T = 40000
D0 = date(1990, 1, 1)


def _dates(n):
    return [(D0 + timedelta(days=i)).isoformat() for i in range(n + 1)]


def draw(rng, T, params):
    b, beta_n, beta_c, jit, m = params
    # a persistent volatility state: enter high w.p. 0.02, stay w.p. 0.95
    # (stationary share ~0.29); high days scale M by 3 and shift it by -1
    u = rng.random(T)
    crash = np.zeros(T, dtype=bool)
    for t in range(1, T):
        crash[t] = (u[t] < 0.95) if crash[t - 1] else (u[t] < 0.02)
    M = np.where(crash, -1.0 + 3.0 * rng.standard_normal(T), rng.standard_normal(T))
    beta = np.where(crash, beta_c, beta_n)
    ds = _dates(T)
    book = [(f"B{k}", dict(zip(ds[1:], (b[k] * M + rng.standard_normal(T)).tolist())), 1.0)
            for k in range(4)]
    members = {}
    for i in range(m):
        r = (beta + jit[i]) * M + 1.5 * rng.standard_normal(T)
        px = 100.0 * np.exp(np.concatenate([[0.0], np.cumsum(0.01 * r)]))
        members[f"P{i}"] = list(zip(ds, px.tolist()))
    return book, members


def pearson_d(basket, book):
    num = den = 0.0
    for _n, ret, w in book:
        common = sorted(set(basket) & set(ret))
        a = np.array([basket[d] for d in common])
        c = np.array([ret[d] for d in common])
        num += w * float(np.corrcoef(a, c)[0, 1])
        den += w
    return d_of(num / den)


def spearman(x, y):
    if len(x) < 3 or len(set(x)) < 2 or len(set(y)) < 2:
        return 0.0
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    return float(np.corrcoef(rx, ry)[0, 1])


def identity():
    ok = all(abs(Candidate("s", "c", edge=1.0, regime_weight=1.0, downside_rho=r,
                           footprint=1.0).score() - d_of(r)) <= 1e-15
             for r in (-0.3, 0.0, 0.25, 0.7, 1.0, 1.4))
    rng = np.random.default_rng(14330)
    book, members = draw(rng, 3000, ([0.8] * 4, 0.9, 0.9, [0.0] * 5, 5))
    bk = basket_returns(members)
    a = patch_diversification("probe", bk, held_book=book).value
    g = g4_correlation_to_book(bk, held_book=book).correlation_to_book
    ok = ok and g is not None and a == d_of(g)
    book2, members2 = draw(rng, 3000, ([0.8] * 4, 0.0, 0.0, [0.0] * 5, 5))
    ok = ok and patch_diversification("probe", basket_returns(members2),
                                      held_book=book2).value is None
    return ok


def feasibility(worlds):
    """Round 2 (pre-registration 6e240f7d, o4e): the deciding inputs' counts,
    read from the design alone BEFORE any world is drawn or scored."""
    from adaptive_apex.governance import prereg_feasibility as PF
    return PF.require_inputs({"J2": PF.times_entry(worlds, 30),
                              "J5": PF.times_entry(worlds, 30),
                              "J4": PF.times_entry(6, 6)})


def run(seed, worlds):
    rng = np.random.default_rng(seed)
    rows = []
    for w in range(worlds):
        m = (5, 20)[w % 2]
        T = (3000, 6000)[(w // 2) % 2]
        params = (rng.uniform(0.5, 2.0, 4).tolist(), float(rng.uniform(0, 2)),
                  float(rng.uniform(0, 3)), rng.uniform(-0.1, 0.1, m).tolist(), m)
        tb, tm = draw(np.random.default_rng([seed, w, 1]), TRUE_T, params)
        truth = patch_diversification("t", basket_returns(tm), held_book=tb).value
        book, members = draw(np.random.default_rng([seed, w, 2]), T, params)
        bk = basket_returns(members)
        a = patch_diversification("a", bk, held_book=book).value
        one = patch_diversification("m", basket_returns({"P0": members["P0"]}),
                                    held_book=book).value
        rows.append({"m": m, "T": T, "beta_n": params[1], "beta_c": params[2],
                     "truth": truth, "A": a, "B": pearson_d(bk, book), "C": 1.0,
                     "M": one})
    both = [r for r in rows if r["A"] is not None and r["truth"] is not None]
    t = [r["truth"] for r in both]
    arms = {}
    for k in ("A", "B", "C"):
        est = np.array([r[k] for r in both]); tt = np.array(t)
        err = est - tt
        arms[k] = {"J1_spearman": spearman(t, list(est)),
                   "J1_spearman_by_T": {str(T): spearman(
                       [r["truth"] for r in both if r["T"] == T],
                       [r[k] for r in both if r["T"] == T]) for T in (3000, 6000)},
                   "J2_mean_abs_err": float(np.mean(np.abs(err))) if both else None,
                   "J5_bias": float(np.mean(err)) if both else None}
        arms[k]["J5"] = arms[k]["J5_bias"] is not None and abs(arms[k]["J5_bias"]) <= 0.05
    for k in ("A", "B", "C"):
        arms[k]["J2"] = (arms[k]["J2_mean_abs_err"] is not None
                         and arms[k]["J2_mean_abs_err"] <= 0.12)
    arms["A"]["J2"] = arms["A"]["J2"] and all(
        arms["A"]["J2_mean_abs_err"] < arms[k]["J2_mean_abs_err"] for k in ("B", "C"))
    mm = [r["M"] - r["A"] for r in rows if r["M"] is not None and r["A"] is not None]
    rep = {"J3_measured_share": sum(r["A"] is not None for r in rows) / len(rows),
           "worlds_scored": len(both),
           "M_minus_A_mean": float(np.mean(mm)) if mm else None,
           "M_minus_A_n": len(mm)}
    return rows, arms, rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=120)
    ap.add_argument("--prereg", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    feas = feasibility(a.worlds)
    rows, arms, rep = run(a.seed, a.worlds)
    j4 = identity()
    green = (arms["A"]["J2"] and arms["A"]["J5"] and j4
             and not arms["C"]["J2"] and not arms["B"]["J5"])
    rec = {"R24": R24, "seed": a.seed, "worlds": a.worlds, "prereg": a.prereg,
           "feasibility": feas, "arms": arms, "reported": rep, "J4_identity": j4,
           "verdict": "GREEN" if green else "RED", "rows": rows}
    text = json.dumps(rec, indent=2, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text + "\n", a.out))
    print(json.dumps({k: rec[k] for k in ("seed", "verdict", "arms", "reported",
                                          "J4_identity")}, indent=1))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
