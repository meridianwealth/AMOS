r"""MC gate for R-CL1565-7 (the exploratory paper lane), pre-registered in
`research/R-CL1565-7-exploratory-paper-lane-four-steps.md` section 4 (64f4da0ca),
committed BEFORE this script.

    py -3.14 scripts/mc_cl1565_lane.py --seed 1565 --out research/data/R-CL1565-lane/gate_1565.json
    py -3.14 scripts/mc_cl1565_lane.py --seed 15657 ...
    py -3.14 scripts/mc_cl1565_lane.py --seed <fresh> ...

RESEARCH ONLY. Reads no store, changes nothing. A two-stage lane on synthetic
strategy populations: stage 1 the lane (KC4 grid-max p <= a1 and MinTRL z >=
z_{1-a1}); stage 2 the crossing arms X3, XR, XJm, XJa, XJs; E0 today's doors.

MODEL: daily returns i.i.d. normal, sd 1; a candidate is a grid of G variants
with pairwise correlation RHO, all sharing the candidate's true Sharpe; every
statistic is computed from sufficient statistics (sums are multivariate normal),
so a variant's z is exact under the model. KC4 is modelled as the grid-max p
under the null (NULL_DRAWS draws of the max of G correlated z's). BHY is not
modelled (it only makes the real gates stricter: false-crossing readings are
upper bounds).

R1 PROVENANCE: W = 400 a week derived from data (6,993 judged rows in about 17
weeks, step 1); G = 9, RHO = 0.8, PI = 0.02, 4-year development record, 5-year
horizon, 21-bar months, 200,000 null draws: chosen a priori (section 4); DELTA
0.26 from McLean & Pontiff 2016 p.5; ALPHA1 0.20 from Harvey & Liu 2015 p.18.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from statistics import NormalDist

import numpy as np

R24 = {
    "red": ["P1: arm X3 (cross after 6 months of paper on a positive forward mean, "
            "no edge check) - false crossings per null lane entrant > 0.2, RED as "
            "expected: T2's execution gates alone would let luck reach live."],
    "green": ["T1: with PI = 0, E0's false pass rate per null candidate <= 0.05 + 3 se; "
              "K1 generator size; K2 stage-1 decisions independent of forward draws."],
    "same_path": "`stage1` (entry and E0), `cross` (every arm): one function each.",
}

W, WEEKS, G, RHO, PI = 400, 52, 9, 0.8, 0.02
DEV_YEARS, HORIZON_YEARS, BARS_YEAR, MONTH = 4, 5, 252, 21
NULL_DRAWS = 200_000
ALPHA, ALPHA1S, DELTAS = 0.05, (0.10, 0.20), (0.0, 0.26)
ARMS = ("X3", "XR", "XJm", "XJa", "XJs")
JOINT = ("XJm", "XJa", "XJs")
Z = NormalDist().inv_cdf


def _chol():
    S = np.full((G, G), RHO)
    np.fill_diagonal(S, 1.0)
    return np.linalg.cholesky(S)


L = _chol()


def null_max(rng) -> np.ndarray:
    e = rng.standard_normal((NULL_DRAWS, G)) @ L.T
    return np.sort(e.max(axis=1))


def kc4_p(zmax: np.ndarray, table: np.ndarray) -> np.ndarray:
    return 1.0 - np.searchsorted(table, zmax, side="left") / len(table)


def population(rng, pi: float):
    n = W * WEEKS
    edge = rng.random(n) < pi
    theta = np.where(edge, rng.uniform(0.3, 1.0, n), 0.0)
    return theta, edge


def dev_sums(rng, theta) -> np.ndarray:
    n_dev = DEV_YEARS * BARS_YEAR
    mu = theta / math.sqrt(BARS_YEAR)
    return mu[:, None] * n_dev + math.sqrt(n_dev) * (rng.standard_normal((len(theta), G)) @ L.T)


def stage1(S_dev, table, a1):
    n_dev = DEV_YEARS * BARS_YEAR
    z = S_dev / math.sqrt(n_dev)
    sel = z.argmax(axis=1)
    zmax = z.max(axis=1)
    p = kc4_p(zmax, table)
    e0 = (p <= ALPHA) & (zmax >= Z(1 - ALPHA))
    lane = (p <= a1) & (zmax >= Z(1 - a1)) & ~e0
    return e0, lane, sel


def cross(S_dev, theta, lane, sel, rng_fwd, table, delta):
    """{arm: (crossed bool array over lane entrants, years to cross)}."""
    idx = np.flatnonzero(lane)
    k = len(idx)
    n_dev = DEV_YEARS * BARS_YEAR
    months = HORIZON_YEARS * 12
    mu_f = theta[idx] * (1 - delta) / math.sqrt(BARS_YEAR)
    out = {a: (np.zeros(k, bool), np.full(k, np.nan)) for a in ARMS}
    if k == 0:
        return out, idx
    S = np.zeros((k, G))
    s_idx = sel[idx]
    rows = np.arange(k)
    for m in range(1, months + 1):
        S += mu_f[:, None] * MONTH + math.sqrt(MONTH) * (rng_fwd.standard_normal((k, G)) @ L.T)
        n_f = MONTH * m
        yrs = m / 12
        if m == 6:
            c, t = out["X3"]
            hit = S[rows, s_idx] > 0
            c[hit] = True
            t[hit] = yrs
        if m == 36:
            c, t = out["XR"]
            zf = S[rows, s_idx] / math.sqrt(n_f)
            hit = zf >= Z(1 - ALPHA / max(k, 1))
            c[hit] = True
            t[hit] = yrs
        n_tot = n_dev + n_f
        zj = (S_dev[idx] + S) / math.sqrt(n_tot)
        p = kc4_p(zj.max(axis=1), table)
        zsel = zj[rows, s_idx]
        for arm, every, level in (("XJm", 1, ALPHA), ("XJa", 12, ALPHA),
                                  ("XJs", 12, ALPHA / HORIZON_YEARS)):
            if m % every:
                continue
            c, t = out[arm]
            hit = (p <= level) & (zsel >= Z(1 - level)) & ~c
            c[hit] = True
            t[hit] = yrs
    return out, idx


def _se(p, n):
    return math.sqrt(max(p * (1 - p), 1e-12) / max(n, 1))


def run(seed: int, a1: float, delta: float, pi: float = PI) -> dict:
    rng = np.random.default_rng([seed, 0])
    table = null_max(np.random.default_rng([seed, 1]))
    theta, edge = population(rng, pi)
    S_dev = dev_sums(rng, theta)
    e0, lane, sel = stage1(S_dev, table, a1)
    res, idx = cross(S_dev, theta, lane, sel, np.random.default_rng([seed, 2]), table, delta)
    null = ~edge
    n_null, n_edge = int(null.sum()), int(edge.sum())
    e0_fp = float((e0 & null).sum() / n_null)
    e0_tp = float((e0 & edge).sum() / max(n_edge, 1))
    out = {"candidates": len(theta), "null": n_null, "edge": n_edge,
           "E0": {"false_pass_per_null_candidate": e0_fp, "se": _se(e0_fp, n_null),
                  "true_reach": e0_tp, "passes": int(e0.sum())},
           "lane_entrants": int(lane.sum()), "lane_null": int((lane & null).sum()),
           "lane_edge": int((lane & edge).sum()), "arms": {}}
    lane_null = null[idx]
    lane_edge = edge[idx]
    for arm in ARMS:
        c, t = res[arm]
        fc = int((c & lane_null).sum())
        tc = int((c & lane_edge).sum())
        per_entrant = fc / max(int(lane_null.sum()), 1)
        per_cand = fc / n_null
        add = tc / max(n_edge, 1)
        out["arms"][arm] = {
            "false_crossings": fc, "M1_per_null_entrant": per_entrant,
            "M1_per_null_candidate": per_cand, "se_per_candidate": _se(per_cand, n_null),
            "true_crossings": tc, "M2_reach": e0_tp + add, "M2_added": add,
            "M2_added_se": _se(add, n_edge),
            "median_years_true": (float(np.nanmedian(t[c & lane_edge])) if tc else None)}
    return out


def verdict(r: dict) -> dict:
    e0 = r["E0"]
    out = {}
    for arm in JOINT:
        a = r["arms"][arm]
        safe = a["M1_per_null_candidate"] <= e0["false_pass_per_null_candidate"] + 3 * e0["se"]
        adds = a["M2_added"] > 3 * a["M2_added_se"]
        immaterial = a["false_crossings"] < 1          # per cohort-year
        out[arm] = {"safe_i": bool(safe), "adds_ii": bool(adds),
                    "M1_immaterial": bool(immaterial)}
    return out


def gate(seed: int) -> dict:
    rng = np.random.default_rng([seed, 9])
    z = rng.standard_normal(20_000)
    rej = float((z >= Z(1 - ALPHA)).mean())
    k1 = abs(rej - ALPHA) <= 3 * _se(ALPHA, 20_000)
    # K2: stage-1 decisions do not read the forward stream
    rngA = np.random.default_rng([seed, 0])
    table = null_max(np.random.default_rng([seed, 1]))
    theta, _edge = population(rngA, PI)
    S_dev = dev_sums(rngA, theta)
    e0a, la, _s = stage1(S_dev, table, 0.20)
    cross(S_dev, theta, la, _s, np.random.default_rng([seed, 2]), table, 0.26)
    e0b, lb, _s2 = stage1(S_dev, table, 0.20)
    cross(S_dev, theta, lb, _s2, np.random.default_rng([seed, 777]), table, 0.26)
    k2 = bool(np.array_equal(la, lb) and np.array_equal(e0a, e0b))
    t1 = run(seed, 0.20, 0.26, pi=0.0)["E0"]
    t1_ok = t1["false_pass_per_null_candidate"] <= ALPHA + 3 * _se(ALPHA, W * WEEKS)
    main = run(seed, 0.20, 0.26)
    p1 = main["arms"]["X3"]["M1_per_null_entrant"]
    return {"K1": {"ok": bool(k1), "rejection": rej},
            "K2": {"ok": k2},
            "T1": {"ok": bool(t1_ok), "E0_false_pass_pi0": t1["false_pass_per_null_candidate"]},
            "P1": {"red": p1 > 0.2, "X3_false_per_null_entrant": p1}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    g = gate(a.seed)
    runs = {f"a1={a1},delta={d}": run(a.seed, a1, d) for a1 in ALPHA1S for d in DELTAS}
    verdicts = {k: verdict(v) for k, v in runs.items()}
    payload = {"R24": R24, "seed": a.seed, "gate": g,
               "gate_green": all(v.get("ok", True) for k, v in g.items() if k != "P1")
               and g["P1"]["red"], "runs": runs, "verdicts": verdicts}
    text = json.dumps(payload, indent=1, sort_keys=True)
    if a.out:
        sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(
            __import__("os").path.abspath(__file__))))
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(text)
    return 0 if payload["gate_green"] else 1


if __name__ == "__main__":
    sys.exit(main())
