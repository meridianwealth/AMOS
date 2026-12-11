"""MC gate for R-HORIZON-RESOLUTION-2026-12-11 (step 4): does D1, the fixed-horizon resolution probe, find the input
resolution that suits a strategy at its own horizon, keep the false-pass rate when the resolution choice is counted in
the SPA pool, need that count, and keep its power against an oracle?

Pre-registered in `research/R-HORIZON-RESOLUTION-2026-12-11.md` section 4, committed at 8bccc1f2 BEFORE this file was
written. Every constant below is that section's, copied with its basis; nothing is tuned after a run.

    py -3.14 scripts/mc_horizon_resolution.py --run-on 2026-12-11
    py -3.14 scripts/mc_horizon_resolution.py --run-on 2026-12-11 --reps 2 --no-write   # a smoke, not a scored run

It writes one record, `artifacts/mc_horizon_resolution/run_<run-on>.json`, once (artifacts are append-only); its
`feasibility` block is computed by `prereg_feasibility.require_inputs` from the truth alone, before any replicate is
scored.

READINGS OF SECTION 4 MADE HERE (stated so a reader can check them against the text):
  * The drift on day t uses the deviation x at the close of day t-1 (causal); it is spread evenly over the day's
    sub-bars.
  * A strategy trades at its bar's close at the observed price; cost c is charged on |position change| at that close;
    a bar's P&L is booked to the day its closing price falls on. Before H days of its bars exist it is flat.
  * Sharpe for selection and truth is mean / standard deviation of DAILY net returns (a flat series reads 0).
  * ORACLE uses the truth's top resolution in every edge world, including NO CLEAR BEST worlds (the argmax); C1 alone
    excludes NO CLEAR BEST worlds, as section 4 says.
  * UNCOUNTED's pool is the candidate's two sibling variants at its own resolution; COUNTED's is the other eight.
  * Each replicate's three SPA calls share one bootstrap seed, so they share one index draw, exactly as three calls of
    the shipped `spa_test` with that seed would.

DETERMINISM (S8): no wall clock; the fresh seed is the run day's ordinal, passed in. Data draws use numpy PCG64 from
`SeedSequence`; bootstrap indices use the shipped `random.Random` sequence (`hansen_spa._stationary_bootstrap_indices`).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import itertools
import json
import math
import os
import random
import sys
from typing import Dict, List

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import hansen_spa as HS  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402

R24 = {
    "red": [
        "P1 uncounted selection: on null replicates, the best of 30 pure-noise daily series tested against 2 of the "
        "others MUST pass more often than 0.05 + 2 SE (the gate sees selection inflation)",
        "I-x: the numpy SPA copy with block length 1 MUST differ from the shipped spa_test on at least one probe",
    ],
    "green": [
        "P2 counted twin: the same 30 series and candidate tested against all 29 others MUST NOT pass more often "
        "than 0.05 + 2 SE",
        "I identity: the numpy SPA copy equals the shipped spa_test's p_consistent on five fixed probes within 1e-12",
    ],
    "same_path": "every SPA reading, criteria and plants alike, goes through `spa_np` with indices from the shipped "
                 "`hansen_spa._stationary_bootstrap_indices`; P1 and P2 share series, candidate and indices and "
                 "differ only in the pool",
    "seeds": {"fixed": [1211, 7], "fresh": "the run day's ordinal (--run-on)"},
}

# ---------------------------------------------------------------- section 4's constants, with their bases
DAYS = 1512                 # derived from data: median intraday history 6.2 years (section 1.1), rounded down to 6
DEV_DAYS = 1134             # the loop's 25% holdout by count (required_depth.HOLDOUT_FRACTION): 75% of 1,512
F = 8                       # chosen a priori: sub-bars a day, near US equity's 7 hourly bars a session
RESOLUTIONS = {"1d": 1, "4h": 2, "1h": 8}   # bars a day
SIGMA_D = 0.015             # chosen a priori: equity-like 24% a year
HS_ = (5, 21, 63)           # chosen a priori: a week, a month, a quarter
FAMILIES = {"reversion": -1, "momentum": 1}
SRS = (0.0, 0.5, 1.0)       # chosen a priori; 0 = null world
NOISE_BPS = (5.0, 25.0)     # chosen a priori: a liquid and an illiquid bounce
COST_BPS = (5.0, 40.0)      # chosen a priori: near IBKR's 5.51 interim and half Kraken's registered 80 taker
K_GRID = (0.0, 0.5, 1.0)    # chosen a priori
REPS = 30                   # chosen a priori
TRUTH_DAYS = 252 * 40       # chosen a priori: a 40-year truth sample
CLEAR_MARGIN = 0.05         # chosen a priori: annual Sharpe by which the top resolution must beat the second
ALPHA = HS.KC4_SIGNIFICANCE_LEVEL           # 0.05, KC4's ruled level
BLOCK = HS.KC4_BLOCK_LENGTH                 # 5.0, KC4's
RESAMPLES = 500             # chosen a priori for runtime (KC4's is 10,000); p resolution 0.002
FLOOR = 100                 # chosen a priori: each deciding input must hold at least 100
C1_GAIN = 0.15              # chosen a priori
C3_ABS, C3_REL = 0.02, 1.25  # chosen a priori
C4_SHARE = 0.75             # chosen a priori
P_SERIES = 30               # plants P1/P2: series per null replicate


def worlds() -> List[dict]:
    return [dict(H=h, family=f, sgn=FAMILIES[f], SR=sr, s=s, c=c)
            for h, f, sr, s, c in itertools.product(HS_, FAMILIES, SRS, NOISE_BPS, COST_BPS)]


def _rng(*key) -> np.random.Generator:
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([int(k) for k in key])))


def simulate(w: dict, days: int, rng: np.random.Generator) -> np.ndarray:
    """Observed log prices at every sub-bar, shape (days, F)."""
    H, sgn = w["H"], w["sgn"]
    kappa = w["SR"] * SIGMA_D / (0.8 * math.sqrt(252.0))
    eps = rng.standard_normal((days, F))
    eff = np.empty((days, F))
    closes = np.empty(days)
    p, run = 0.0, []
    x_prev = 0.0
    for d in range(days):
        mu = sgn * kappa * x_prev
        path = p + np.cumsum(mu / F + (SIGMA_D / math.sqrt(F)) * eps[d])
        eff[d] = path
        p = path[-1]
        closes[d] = p
        lo = max(0, d - H + 1)
        x_prev = (p - closes[lo:d + 1].mean()) / (SIGMA_D * math.sqrt(H)) if d + 1 >= H else 0.0
    return eff + rng.standard_normal((days, F)) * (w["s"] / 1e4)


def daily_returns(obs: np.ndarray, w: dict) -> Dict[tuple, np.ndarray]:
    """Net daily return series for every (resolution, k): the common clock."""
    days = obs.shape[0]
    out = {}
    for res, b in RESOLUTIONS.items():
        step = F // b
        px = obs[:, step - 1::step].reshape(-1)              # bar closes, days*b
        win = w["H"] * b
        cs = np.concatenate([[0.0], np.cumsum(px)])
        mean = np.full(px.shape, np.nan)
        mean[win - 1:] = (cs[win:] - cs[:-win]) / win
        z = (px - mean) / (SIGMA_D * math.sqrt(w["H"]))
        dpx = np.diff(px)
        for k in K_GRID:
            pos = np.where(np.isnan(z), 0.0, w["sgn"] * np.sign(z) * (np.abs(z) > k))
            trade = np.abs(np.diff(np.concatenate([[0.0], pos])))
            pnl = np.zeros(px.shape)
            pnl[1:] = pos[:-1] * dpx
            pnl -= trade * (w["c"] / 1e4)
            out[(res, k)] = pnl.reshape(days, b).sum(axis=1)
    return out


def sharpe(x: np.ndarray) -> float:
    sd = x.std()
    return float(x.mean() / sd) if sd > 0 else 0.0


def boot_indices(n: int, seed: int) -> np.ndarray:
    rng = random.Random(seed)
    return np.array([HS._stationary_bootstrap_indices(n, BLOCK, rng) for _ in range(RESAMPLES)], dtype=np.int64)


def spa_np(cand: np.ndarray, pool: List[np.ndarray], idx: np.ndarray) -> float:
    """p_consistent of the shipped `hansen_spa.spa_test`, benchmark zero, on precomputed indices."""
    models = [cand] + list(pool)
    n = len(cand)
    stat, means, omegas, boots = 0.0, [], [], []
    for d in models:
        bm = d[idx].mean(axis=1)
        m = float(d.mean())
        om = math.sqrt(n * float(np.var(bm)))
        means.append(m); omegas.append(om); boots.append(bm)
        if om > 0:
            stat = max(stat, math.sqrt(n) * m / om)
    zmax = np.zeros(idx.shape[0])
    for m, om, bm in zip(means, omegas, boots):
        if om <= 0:
            continue
        g = m if m >= -(0.25 * n ** -0.25) * om else 0.0
        zmax = np.maximum(zmax, math.sqrt(n) * (bm - g) / om)
    return float(np.mean(zmax >= stat))


def identity_check() -> dict:
    """I and I-x: the copy against the shipped function, 200 resamples, five fixed probes."""
    global RESAMPLES, BLOCK
    keep_r, keep_b = RESAMPLES, BLOCK
    diffs, diffs_x = [], []
    try:
        RESAMPLES = 200
        for j in range(5):
            r = _rng(424242, j)
            cand = r.normal(0.0004 * j, 0.01, 300)
            pool = [r.normal(0.0002, 0.01, 300) for _ in range(3 + j)]
            ship = HS.spa_test(candidate="c", candidate_returns=list(cand),
                               pool_returns={f"p{i}": list(p) for i, p in enumerate(pool)},
                               block_length=HS.KC4_BLOCK_LENGTH, resamples=200, seed=1000 + j).p_consistent
            BLOCK = HS.KC4_BLOCK_LENGTH
            diffs.append(abs(spa_np(cand, pool, boot_indices(300, 1000 + j)) - ship))
            BLOCK = 1.0
            diffs_x.append(abs(spa_np(cand, pool, boot_indices(300, 1000 + j)) - ship))
    finally:
        RESAMPLES, BLOCK = keep_r, keep_b
    return {"max_diff": max(diffs), "identity_ok": max(diffs) <= 1e-12,
            "block1_diffs": diffs_x, "block1_differs": any(d > 1e-12 for d in diffs_x)}


def truth(w: dict, seed: int, wi: int) -> dict:
    rets = daily_returns(simulate(w, TRUTH_DAYS, _rng(seed, 7777, wi)), w)
    best = {res: max(sharpe(rets[(res, k)]) for k in K_GRID) * math.sqrt(252) for res in RESOLUTIONS}
    order = sorted(best, key=best.get, reverse=True)
    clear = best[order[0]] - best[order[1]] >= CLEAR_MARGIN
    return {"sharpe_by_res": best, "top": order[0], "clear": bool(clear)}


def run(seed: int, reps: int) -> dict:
    W = worlds()
    T = [truth(w, seed, wi) for wi, w in enumerate(W)]
    null_reps = sum(reps for w in W if w["SR"] == 0)
    clear_edge = sum(reps for w, t in zip(W, T) if w["SR"] > 0 and t["clear"])
    feas = PF.require_inputs({"null_reps": PF.times_entry(null_reps, FLOOR),
                              "clear_edge_reps": PF.times_entry(clear_edge, FLOOR)})
    feas["read_before_scoring"] = True
    rows = []
    p1 = p2 = 0
    for wi, (w, t) in enumerate(zip(W, T)):
        for r in range(reps):
            rets = daily_returns(simulate(w, DAYS, _rng(seed, wi, r)), w)
            dev = {key: v[:DEV_DAYS] for key, v in rets.items()}
            keys = list(dev)
            cand = max(keys, key=lambda kk: sharpe(dev[kk]))
            idx = boot_indices(DEV_DAYS, int(_rng(seed, wi, r, 99).integers(1, 2**31 - 1)))
            p_cnt = spa_np(dev[cand], [dev[k] for k in keys if k != cand], idx)
            p_unc = spa_np(dev[cand], [dev[k] for k in keys if k[0] == cand[0] and k != cand], idx)
            okeys = [k for k in keys if k[0] == t["top"]]
            ocand = max(okeys, key=lambda kk: sharpe(dev[kk]))
            p_orc = spa_np(dev[ocand], [dev[k] for k in okeys if k != ocand], idx)
            rows.append({"wi": wi, "rep": r, "res": cand[0], "k": cand[1], "p_cnt": p_cnt, "p_unc": p_unc,
                         "p_orc": p_orc})
            if w["SR"] == 0:                      # plants P1 / P2 on the null replicate's own seed
                pr = _rng(seed, wi, r, 55)
                series = [pr.normal(0.0, SIGMA_D, DEV_DAYS) for _ in range(P_SERIES)]
                ci = max(range(P_SERIES), key=lambda i: sharpe(series[i]))
                others = [series[i] for i in range(P_SERIES) if i != ci]
                p1 += spa_np(series[ci], others[:2], idx) <= ALPHA
                p2 += spa_np(series[ci], others, idx) <= ALPHA
    return score(seed, W, T, rows, null_reps, clear_edge, feas, p1, p2)


def score(seed, W, T, rows, null_reps, clear_edge, feas, p1, p2) -> dict:
    se = math.sqrt(ALPHA * (1 - ALPHA) / null_reps)
    size_line = ALPHA + 2 * se
    nul = [x for x in rows if W[x["wi"]]["SR"] == 0]
    edg = [x for x in rows if W[x["wi"]]["SR"] > 0]
    clr = [x for x in edg if T[x["wi"]]["clear"]]
    fp_cnt = sum(x["p_cnt"] <= ALPHA for x in nul) / len(nul)
    fp_unc = sum(x["p_unc"] <= ALPHA for x in nul) / len(nul)
    hit = sum(x["res"] == T[x["wi"]]["top"] for x in clr) / max(1, len(clr))
    pw_cnt = sum(x["p_cnt"] <= ALPHA for x in edg) / len(edg)
    pw_unc = sum(x["p_unc"] <= ALPHA for x in edg) / len(edg)
    pw_orc = sum(x["p_orc"] <= ALPHA for x in edg) / len(edg)
    c1 = hit >= 1 / 3 + C1_GAIN
    c2 = fp_cnt <= size_line
    c3 = (fp_unc - fp_cnt >= C3_ABS) and (fp_unc >= C3_REL * fp_cnt)
    c4 = pw_cnt >= C4_SHARE * pw_orc
    p1_rate, p2_rate = p1 / null_reps, p2 / null_reps

    def by(field):
        out = {}
        for v in sorted({w[field] for w in W}, key=str):
            sub = [x for x in edg if W[x["wi"]][field] == v]
            csub = [x for x in sub if T[x["wi"]]["clear"]]
            if sub:
                out[str(v)] = {"pass_counted": sum(x["p_cnt"] <= ALPHA for x in sub) / len(sub),
                               "pass_oracle": sum(x["p_orc"] <= ALPHA for x in sub) / len(sub),
                               "c1_hit": (sum(x["res"] == T[x["wi"]]["top"] for x in csub) / len(csub))
                               if csub else None}
        return out
    weekly_rev = [(w, t) for w, t in zip(W, T) if w["H"] == 5 and w["family"] == "reversion" and w["SR"] > 0]
    truth_tab = [{"H": w["H"], "family": w["family"], "SR": w["SR"], "s": w["s"], "c": w["c"], "top": t["top"],
                  "clear": t["clear"], "sharpe_by_res": {k: round(v, 3) for k, v in t["sharpe_by_res"].items()}}
                 for w, t in zip(W, T) if w["SR"] > 0]
    return {"seed": seed, "worlds": len(W), "feasibility": feas,
            "null_reps": null_reps, "clear_edge_reps": clear_edge, "size_line": size_line,
            "fp_counted": fp_cnt, "fp_uncounted": fp_unc, "c1_hit": hit,
            "pass_counted": pw_cnt, "pass_uncounted": pw_unc, "pass_oracle": pw_orc,
            "C1": c1, "C2": c2, "C3": c3, "C4": c4,
            "plants": {"P1_uncounted_rate": p1_rate, "P1_red_ok": p1_rate > size_line,
                       "P2_counted_rate": p2_rate, "P2_green_ok": p2_rate <= size_line},
            "no_clear_best_edge_worlds": sum(1 for w, t in zip(W, T) if w["SR"] > 0 and not t["clear"]),
            "weekly_reversion_truth": {"worlds": len(weekly_rev),
                                       "truth_1d": sum(1 for _, t in weekly_rev if t["top"] == "1d"),
                                       "truth_1d_clear": sum(1 for _, t in weekly_rev
                                                             if t["top"] == "1d" and t["clear"])},
            "by_H": by("H"), "by_family": by("family"), "by_noise": by("s"), "by_cost": by("c"),
            "truth": truth_tab}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal (S8)")
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--no-write", action="store_true", help="print only; a smoke, not a scored run")
    a = ap.parse_args(argv)
    path = os.path.join(REPO, "artifacts", "mc_horizon_resolution", f"run_{a.run_on}.json")
    if not a.no_write and os.path.exists(path):
        print(f"REFUSED: {path} exists; artifacts are append-only", file=sys.stderr)
        return 2
    ident = identity_check()
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    runs = [run(s, a.reps) for s in list(R24["seeds"]["fixed"]) + [fresh]]
    plants_ok = (ident["identity_ok"] and ident["block1_differs"]
                 and all(r["plants"]["P1_red_ok"] and r["plants"]["P2_green_ok"] for r in runs))
    stands = all(r["C1"] and r["C2"] and r["C4"] for r in runs)
    count_needed = all(r["C3"] for r in runs)
    record = {"gate": "mc_horizon_resolution", "pre_registration": "8bccc1f2", "run_on": a.run_on,
              "fresh_seed": fresh, "reps": a.reps, "resamples": RESAMPLES, "identity": ident,
              "feasibility": runs[0]["feasibility"], "runs": runs, "plants_ok": plants_ok,
              "d1_stands": stands, "count_needed": count_needed}
    text = json.dumps(record, indent=1)
    if not a.no_write:
        from adaptive_apex.runtime.durable_replace import write_bytes
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_bytes(path, (text + "\n").encode("utf-8"))
    print(text)
    if not plants_ok:
        print("RED: plants MISBEHAVE; no criterion is read")
        return 1
    print(f"GREEN: plants behave; D1 {'STANDS' if stands else 'DOES NOT STAND'} under the pre-registered rule; "
          f"the resolution count is {'NEEDED' if count_needed else 'NOT SHOWN NEEDED'} (C3)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
