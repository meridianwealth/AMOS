"""F115 / R-CL401-1, a basket's rebalance cadence, step 4 of the four-step method (simulate the refined set).

    py -3.14 research/R-F115-cadence-sim.py            # seeds 20261117 and 20261118

Research script, not a gate. It is cited from research/R-F115-basket-paper-route.md, section
"Dated addition, 2026-11-17". Its shape is the one that note pre-registered under "Simulation (step 13)":
planted 1/N worlds with and without cross-sectional mean reversion, at equity and crypto cost, N 6 to 80,
compared on (i) net Sharpe and (ii) tracking error to the object the verdict judged. The note's two plants
are included.

WORLD. A member's log price = market factor + idiosyncratic part. The idiosyncratic part is OU with
persistence phi: phi = 1 is no reversion; phi = 0.995 (half-life about 140 bars) is reversion
(Chambers & Zdanowicz's condition for a rebalancing bonus). Daily vol, chosen a priori from the class
(equity: factor 1.0%, idiosyncratic 1.5%; crypto: 3.0% and 4.0%), with a 0.03% daily drift. 1,000 bars,
400 worlds a cell. Cost per side, the paper engine's flat side cost: equity 5.51 bps, crypto 80 bps.

POLICIES (all start 1/N, fully invested, members never replaced):
  BH         held, never rebalanced (option (c))
  M21        back to 1/N every 21 bars (option (b)(2))
  D1         back to 1/N every bar
  BAND25     refined: a member is traded back to 1/N only when its weight is outside 1/N x (1 +/- 0.25),
             checked every bar (tolerance-band rebalancing; Leland 1999, Donohue & Yip 2003). 0.25 is
             chosen a priori and is a new number.
  TR21       refined: M21 split into 21 tranches, each rebalanced on its own day of the 21 (removes
             the choice of the rebalance day, "rebalance timing luck")
J is the judged object: the per-bar mean of member LOG returns (`bucket_verdict` `R.mean(0)`), no cost.

PLANTS (from the note):
  P1  no-reversion world at crypto cost: D1 must not beat BH on net Sharpe.
  P2  the judge-object plant: J's mean per-bar log growth must read below M21's by about half the
      cross-sectional variance of member returns.
"""
from __future__ import annotations

import sys

import numpy as np

BARS, WORLDS = 1000, 400
CLASSES = {"equity": (0.010, 0.015, 5.51e-4), "crypto": (0.030, 0.040, 80e-4)}
DRIFT = 3e-4
POLICIES = ("BH", "M21", "D1", "BAND25", "TR21")


def world(rng, n, cls, phi):
    f_sd, i_sd, _ = CLASSES[cls]
    f = rng.normal(DRIFT, f_sd, size=(WORLDS, BARS, 1))
    e = rng.normal(0.0, i_sd, size=(WORLDS, BARS, n))
    x = np.zeros_like(e)
    for t in range(1, BARS):
        x[:, t] = phi * x[:, t - 1] + e[:, t]
    idio = np.diff(x, axis=1, prepend=0.0)
    return f + idio          # member log returns, (W, T, N)


def run_policy(r, policy, cost):
    """Net simple returns of the basket, (W, T), and the end-of-run largest weight."""
    W, T, N = r.shape
    g = np.exp(r)            # gross simple return
    target = np.full((W, N), 1.0 / N)
    if policy == "TR21":
        tranches = [np.full((W, N), 1.0 / N / 21) for _ in range(21)]
        out = np.empty((W, T))
        for t in range(T):
            tot_before = sum(tr.sum(1) for tr in tranches)
            tranches = [tr * g[:, t] for tr in tranches]
            tot_after = sum(tr.sum(1) for tr in tranches)
            k = t % 21
            tr = tranches[k]
            v = tr.sum(1, keepdims=True)
            turn = np.abs(tr - v / N).sum(1)
            out[:, t] = (tot_after - turn * cost) / tot_before - 1.0
            # (W, N), never (W, 1): a (W, 1) tranche broadcast into every member and inflated the
            # basket on the first run (TR21 read a Sharpe of 54), found and fixed before any reading
            tranches[k] = np.broadcast_to(v / N, tr.shape).copy() * (1 - (turn * cost / v[:, 0]))[:, None]
        w = sum(tranches)
        return out, (w / w.sum(1, keepdims=True)).max(1)
    w = target.copy()
    out = np.empty((W, T))
    for t in range(T):
        w = w * g[:, t]
        v = w.sum(1, keepdims=True)
        out[:, t] = v[:, 0] - 1.0
        wn = w / v
        if policy == "D1" or (policy == "M21" and (t + 1) % 21 == 0):
            trade = np.abs(wn - 1.0 / N).sum(1)
        elif policy == "BAND25":
            off = np.abs(wn - 1.0 / N) > 0.25 / N
            trade = np.where(off.any(1), np.abs(wn - 1.0 / N).sum(1), 0.0)
        else:
            trade = np.zeros(W)
        c = trade * cost
        out[:, t] -= c
        w = np.where(trade[:, None] > 0, np.full_like(wn, 1.0 / N), wn) * (1 - c)[:, None]
    return out, (w / w.sum(1, keepdims=True)).max(1)


def sharpe(x):
    return x.mean(1) / x.std(1, ddof=1) * np.sqrt(252)


def cell(seed, n, cls, phi):
    rng = np.random.default_rng(seed)
    r = world(rng, n, cls, phi)
    cost = CLASSES[cls][2]
    j = r.mean(2)                                   # the judged object: mean LOG return per bar
    res = {}
    for p in POLICIES:
        net, maxw = run_policy(r, p, cost)
        lg = np.log1p(net)
        res[p] = {"sharpe": float(sharpe(net).mean()),
                  "te_to_J": float(((lg - j).std(1, ddof=1) * np.sqrt(252)).mean()),
                  "max_w_x_N": float((maxw * n).mean()),
                  "growth_minus_J_bps_day": float(((lg - j).mean(1)).mean() * 1e4),
                  "_sh": sharpe(net)}
    bh = res["BH"]["_sh"]
    for p in POLICIES:
        res[p]["beats_BH"] = float((res[p].pop("_sh") > bh).mean())
    xsv = float(np.var(r, axis=2).mean())           # cross-sectional variance of member log returns
    res["half_xs_var_bps_day"] = xsv / 2 * 1e4
    return res


def main() -> int:
    for seed in (20261117, 20261118):
        for cls in ("equity", "crypto"):
            for phi, tag in ((1.0, "no-reversion"), (0.995, "reversion")):
                for n in (6, 20, 80):
                    res = cell(seed + n, n, cls, phi)
                    print(f"seed {seed} {cls} {tag} N={n}  half-xs-var {res.pop('half_xs_var_bps_day'):.2f} bps/day")
                    for p, v in res.items():
                        print(f"   {p:6s} " + " ".join(f"{k}={v[k]:.3f}" for k in v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
