"""R-CL-27's pooled conventions, cross-sectional momentum: which convention can
R-CL-28's shipped gate tell from noise?  PLANTED WORLDS ONLY; no real return is
read, so no holdout is touched.  Uses the shipped `cs_momentum.bucket_streams`
(its four constants set per arm) and the shipped `ledoit_wolf_test`, the gate's
own two comparisons and its own admission rule (beats BH_B AND S_B).  KC4
registration is skipped: these are planted, not trials.

WORLDS (R1: chosen a priori).  Daily returns = market (sd 1%, mean 4 bps) +
idiosyncratic (sd 1.5%) + the name's drift.
  null      no drift
  mom_LOW / mom_MID / mom_HIGH  each name's drift is an AR(1) with a 126-day
            half-life, cross-sectional sd 2, 4, 8 bps a day; the realised
            premium over 1/N is reported per arm, never assumed
  reversal  a name's drift is minus 2% of its own trailing 10-day idiosyncratic
            return, so short formation pays nothing and a 12-bar rank is wrong
  mixed     mom_MID on a bucket of half equities (idiosyncratic sd 1.5%, 5.51 bps
            a side) and half crypto (idiosyncratic sd 6%, 80 bps a side), as the
            2026-09-04 spawn's bucket was
Otherwise 30 names, 5.51 bps a side (the figure the first spawn used).

ARMS.  v1 the ratified 12-bar, skip 1, monthly; 12-1 month (252 skip 21) monthly,
quarterly; 6-1 month (126 skip 21) monthly; each top third, equal weight.
HOLDOUTS.  Last 252, 756 and 1,260 bars, 5-bar embargo moot: streams are fixed.

DECISION RULE, FIXED BEFORE THE FIRST RUN.
 D1 An arm is usable at a holdout only if its null admission rate's Wilson 95%
    upper bound is at or under 0.07.
 D2 The arm chosen is the usable arm with the highest admission at mom_MID, 252
    bars.  A lead smaller than twice the difference's standard error is a tie,
    and a tie goes to the cheaper turnover.
 D3 If no usable arm reaches 0.50 admission at mom_MID on 252 bars, the finding
    is that the gate's window cannot see that premium, and the shortest holdout
    reaching 0.50 is reported.  No threshold, alpha or gate clause is changed by
    this script, ever (R3).
 D4 mixed is worse than one-class only if its mom_MID admission is lower by more
    than twice the difference's standard error at the chosen arm and holdout.
"""
import json, math, sys, time
import numpy as np
sys.path.insert(0, ".")
from adaptive_apex.research import cs_momentum as CS
from adaptive_apex.research.sharpe_difference import ledoit_wolf_test

ARMS = {"v1_12bar_monthly": (12, 1, 21), "12_1_monthly": (252, 21, 21), "12_1_quarterly": (252, 21, 63), "6_1_monthly": (126, 21, 21)}
HOLDOUTS = (252, 756, 1260)
WORLDS = {"null": 0.0, "mom_LOW": 2e-4, "mom_MID": 4e-4, "mom_HIGH": 8e-4, "reversal": None, "mixed": 4e-4}
T = 2600; N = 30; EQ_COST = 5.51e-4; CC_COST = 80e-4
PHI = 0.5 ** (1 / 126)

def world(name, sd_mu, rng):
    m = rng.normal(4e-4, 0.01, T)
    idio_sd = np.full(N, 0.015); cost = np.full(N, EQ_COST)
    if name == "mixed":
        idio_sd[N // 2:] = 0.06; cost[N // 2:] = CC_COST
    e = rng.normal(0, 1, (T, N)) * idio_sd
    r = np.zeros((T, N))
    if name == "reversal":
        for t in range(T):
            d = -0.02 * e[max(0, t - 10):t].sum(axis=0) if t else 0.0
            r[t] = m[t] + e[t] + d
    else:
        mu = rng.normal(0, sd_mu, N) if sd_mu else np.zeros(N)
        sh = sd_mu * math.sqrt(1 - PHI ** 2)
        for t in range(T):
            r[t] = m[t] + e[t] + mu
            if sd_mu: mu = PHI * mu + rng.normal(0, sh, N)
    X = 100 * np.exp(np.cumsum(r, axis=0))
    dates = [f"d{t:05d}" for t in range(T)]
    return {f"M{i:02d}": list(zip(dates, X[:, i])) for i in range(N)}, {f"M{i:02d}": float(cost[i]) for i in range(N)}

def run(n_worlds, seed0, out):
    res = {}; t0 = time.time()
    for w, sd in WORLDS.items():
        for k in range(n_worlds):
            rng = np.random.default_rng(seed0 + 1000 * list(WORLDS).index(w) + k)
            p, c = world(w, sd, rng)
            for arm, (look, skip, reb) in ARMS.items():
                CS.LOOKBACK_BARS, CS.SKIP_BARS, CS.REBALANCE_BARS = look, skip, reb
                s = CS.bucket_streams(p, side_cost_by_member=c)
                M, BH, SB = s["M"], s["BH_B"], s["S_B"]
                for h in HOLDOUTS:
                    a = ledoit_wolf_test(M[-h:], BH[-h:], alpha=0.05, seed=seed0 + k)
                    b = ledoit_wolf_test(M[-h:], SB[-h:], alpha=0.05, seed=seed0 + k + 1)
                    r = res.setdefault(f"{w}|{arm}|{h}", {"n": 0, "admit": 0, "vs_bh": 0, "vs_s": 0, "prem": 0.0})
                    r["n"] += 1; r["admit"] += bool(a.better and b.better); r["vs_bh"] += bool(a.better); r["vs_s"] += bool(b.better)
                    r["prem"] += float((M[-h:] - BH[-h:]).mean()) * 252
        print(w, round(time.time() - t0), "s", flush=True)
        json.dump(res, open(out, "w"), indent=0)
    for r in res.values(): r["prem"] = round(r["prem"] / r["n"], 4)
    json.dump(res, open(out, "w"), indent=0)

if __name__ == "__main__":
    run(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
