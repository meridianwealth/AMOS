"""MC gate for R-CL1179-1 (F131 / CL-1179): does a weekly arm, or a weekly decision cadence, add counted power?

Pre-registration: research/R-CL1179-weekly-monthly-arms.md, section 4 (754e289a), amended in section 4a (1e1218d6).
R24: plants RED, healthy twin GREEN, a fixed seed AND a fresh one, the verdict names how many plants RAN.

WORLDS. Daily log returns over 20 years (5,040 bars), Student-t(5) noise.
  null : no predictability.
  edge : a latent drift m_t, AR(1) with half-life 60 trading days, scaled so the drift's
         share of return variance gives a perfect-foresight daily Sharpe of 0.9 (a priori);
         trend rules on lookbacks of 2-12 months harvest part of it.
Two cost levels, round trip: 20 bps (listed equity, a priori, as step 1) and 160 bps
(crypto, loop_background.CLASS_COST). Daily vol 1.5% at 20 bps, 4% at 160 bps (a priori).

POOLS, each tested as ONE counted family (a studentised max over its members against
cash, moving-block bootstrap, block 20, B resamples, Hansen-style recentring of the
members whose mean is positive), level 0.05:
  D     ts_momentum N in {63,126,189,252} and ma_cross N in {50,100,150,200,250}, daily
        bars, daily decision (9 members; today's 1d arm at the candidates' span)
  D+Wt  D plus the same 9 on weekly closes with N/5 (18 members; option O3)
  D+Dw  D plus the same 9 on daily bars deciding only at week ends (18 members; option O4)
Every member's net return: position decided at bar t's close, held over t+1, cost of
half a round trip per position change.

PLANT (must turn RED): `uncounted` — the best of D+Wt chosen in sample and tested ALONE,
on null worlds; its false-pass rate must exceed 0.05 + 3 SE.
TWIN (must stay GREEN): the same choice counted (D+Wt as one family) stays at or under it.

Usage:
    py -3.14 scripts/mc_cl1179_weekly_arms.py                 # seed 1215
    py -3.14 scripts/mc_cl1179_weekly_arms.py --seed 7
    py -3.14 scripts/mc_cl1179_weekly_arms.py --seed fresh
"""
from __future__ import annotations

import argparse
import json
import math
import secrets
import sys

import numpy as np

T = 5040
WEEK = 5
TS_N = (63, 126, 189, 252)
MA_N = (50, 100, 150, 200, 250)
HALF_LIFE = 60
FORESIGHT_SR = 0.9
COSTS = {20: 0.015, 160: 0.04}       # round-trip bps -> daily vol
BLOCK = 20
LEVEL = 0.05
MATERIAL = 0.05     # absolute counted pass-rate gain on edge worlds, chosen a priori (one edge in twenty)


R24 = {
    "red": ["uncounted: the best member of D+Wt chosen in sample and tested ALONE on zero-cost null worlds. "
            "V1 RED - its false-pass rate exceeds 0.05 + 3 SE, which proves the counted test is what holds the rate."],
    "green": ["counted: the same D+Wt choice tested as ONE family on the same worlds. V2 GREEN - at or under the line."],
    "same_path": "members() and spa_p() on the same null worlds; only whether the choice is counted differs",
    "seeds": {"fixed": [1215, 7], "fresh": [621779]},
}


def world(rng, kind, vol):
    eps = rng.standard_t(5, T) / math.sqrt(5 / 3) * vol
    if kind == "null":
        return eps
    phi = 0.5 ** (1 / HALF_LIFE)
    z = np.empty(T); z[0] = rng.standard_normal()
    shocks = rng.standard_normal(T) * math.sqrt(1 - phi * phi)
    for t in range(1, T):
        z[t] = phi * z[t - 1] + shocks[t]
    # E|m| / sd(eps) * sqrt(252) = FORESIGHT_SR  ->  scale of m
    scale = FORESIGHT_SR * vol / math.sqrt(252) / math.sqrt(2 / math.pi)
    return z * scale + eps


def rule_pos(px, fam, n):
    pos = np.zeros(len(px))
    if fam == "ts":
        pos[n:] = (px[n:] > px[:-n]).astype(float)
    else:
        cs = np.concatenate([[0.0], np.cumsum(px)])
        ma = (cs[n:len(px)] - cs[:len(px) - n]) / n       # mean of px[i-n:i] for i=n..len-1
        pos[n:] = (px[n:] > ma).astype(float)
    return pos


def net_returns(r, pos, cost_rt):
    held = pos[:-1]
    flips = np.abs(np.diff(pos))
    out = held * r[1:] - flips * cost_rt / 2
    return out


def members(r, cost_rt):
    px = np.exp(np.cumsum(r))
    daily, wk, dw = [], [], []
    wi = np.arange(WEEK - 1, T, WEEK)
    def expand(weekly_pos):
        # a position decided at week-end close wi[k] is held until the next week-end
        d = np.zeros(T)
        for k, t0 in enumerate(wi):
            d[t0:t0 + WEEK] = weekly_pos[k]
        return d
    for fam, ns in (("ts", TS_N), ("ma", MA_N)):
        for n in ns:
            p = rule_pos(px, fam, n)
            daily.append(net_returns(r, p, cost_rt))
            # O3: weekly closes, N/5, held over the daily returns of the next week
            pw = rule_pos(px[wi], fam, max(2, round(n / WEEK)))
            wk.append(net_returns(r, expand(pw), cost_rt))
            # O4: daily bars and N, decision only at week ends
            dw.append(net_returns(r, expand(p[wi]), cost_rt))
    start = max(TS_N + MA_N) + 1
    cut = lambda xs: np.array(xs)[:, start:]
    return cut(daily), cut(wk), cut(dw)


def spa_p(X, rng, B):
    """Studentised max-mean test against 0 over the rows of X (members x time)."""
    k, n = X.shape
    mu = X.mean(1)
    sd = X.std(1, ddof=1) + 1e-12
    stat = np.max(np.sqrt(n) * mu / sd)
    keep = (np.sqrt(n) * mu / sd) > -math.sqrt(2 * math.log(math.log(n)))   # Hansen's recentring
    centre = np.where(keep, mu, 0.0)
    nb = math.ceil(n / BLOCK)
    exceed = 0
    for _ in range(B):
        starts = rng.integers(0, n - BLOCK, nb)
        idx = (starts[:, None] + np.arange(BLOCK)[None, :]).ravel()[:n]
        mb = X[:, idx].mean(1)
        s = np.max(np.sqrt(n) * (mb - centre) / sd)
        exceed += s >= stat
    return (exceed + 1) / (B + 1)


def run(seed, reps, B):
    rng = np.random.default_rng(seed)
    out = {}
    for cost_bps, vol in COSTS.items():
        c = cost_bps / 1e4
        res = {k: {"null": [], "edge": []} for k in ("D", "D+Wt", "D+Dw", "uncounted")}
        for kind in ("null", "edge"):
            for _ in range(reps):
                r = world(rng, kind, vol)
                D, W, Dw = members(r, c)
                res["D"][kind].append(spa_p(D, rng, B) <= LEVEL)
                DW = np.vstack([D, W])
                res["D+Wt"][kind].append(spa_p(DW, rng, B) <= LEVEL)
                res["D+Dw"][kind].append(spa_p(np.vstack([D, Dw]), rng, B) <= LEVEL)
                best = int(np.argmax(DW.mean(1) / (DW.std(1, ddof=1) + 1e-12)))
                res["uncounted"][kind].append(spa_p(DW[best:best + 1], rng, B) <= LEVEL)
        out[cost_bps] = {k: {kk: float(np.mean(vv)) for kk, vv in v.items()} for k, v in res.items()}
        for k in ("D+Wt", "D+Dw"):
            d = np.array(res[k]["edge"], dtype=float) - np.array(res["D"]["edge"], dtype=float)
            out[cost_bps][k]["gain_se"] = float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else 0.0
    # The plant and its twin on the selection effect alone: null worlds at zero cost.
    pl, tw = [], []
    for _ in range(reps):
        r = world(rng, "null", 0.015)
        D, W, _ = members(r, 0.0)
        DW = np.vstack([D, W])
        best = int(np.argmax(DW.mean(1) / (DW.std(1, ddof=1) + 1e-12)))
        pl.append(spa_p(DW[best:best + 1], rng, B) <= LEVEL)
        tw.append(spa_p(DW, rng, B) <= LEVEL)
    out["plant_zero_cost"] = {"uncounted": float(np.mean(pl)), "counted": float(np.mean(tw))}
    return out


def verdict(out, reps):
    se = math.sqrt(LEVEL * (1 - LEVEL) / reps)
    line = LEVEL + 3 * se
    pz = out.pop("plant_zero_cost")
    plant_red = pz["uncounted"] > line
    twin_green = pz["counted"] <= line
    fp_ok = all(out[c][k]["null"] <= line for c in out for k in ("D", "D+Wt", "D+Dw"))
    gain_wt = {c: out[c]["D+Wt"]["edge"] - out[c]["D"]["edge"] for c in out}
    gain_dw = {c: out[c]["D+Dw"]["edge"] - out[c]["D"]["edge"] for c in out}
    material = lambda g, se: g >= MATERIAL and g >= 2 * se
    mat_wt = {c: material(gain_wt[c], out[c]["D+Wt"]["gain_se"]) for c in out}
    mat_dw = {c: material(gain_dw[c], out[c]["D+Dw"]["gain_se"]) for c in out}
    out["plant_zero_cost"] = pz
    return {"false_pass_line": line, "plants_ran": 1, "plant_red": plant_red,
            "twin_green": twin_green, "counted_false_pass_ok": fp_ok,
            "gain_Wt": gain_wt, "gain_Dw": gain_dw,
            "material_Wt": mat_wt, "material_Dw": mat_dw}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", default="1215")
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--B", type=int, default=300)
    a = ap.parse_args()
    seed = secrets.randbelow(10 ** 6) if a.seed == "fresh" else int(a.seed)
    out = run(seed, a.reps, a.B)
    v = verdict(out, a.reps)
    print(json.dumps({"seed": seed, "reps": a.reps, "B": a.B, "pass_rates": out, "verdict": v}, indent=1))
    ok = v["plant_red"] and v["twin_green"]
    print(f"R24: {v['plants_ran']} plant RAN; plant {'RED' if v['plant_red'] else 'GREEN (FAILED)'}; "
          f"twin {'GREEN' if v['twin_green'] else 'RED (FAILED)'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
