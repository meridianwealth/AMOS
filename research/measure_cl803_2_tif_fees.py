r"""R-CL803-2, STEP 1: break each time-in-force option for a KRAKEN order alone, WITH venue fees, on the
stores the 2026-11-11 break test used (session A7, 2026-11-20).

    py -3.14 research/measure_cl803_2_tif_fees.py [--seed 803]

`scripts/mc_cl521_tif.py` is imported UNCHANGED and is the owner of the data loader, the decisions, the
resting-fill rule and the day-block bootstrap. Its docstring states what it left out: "maker fee is lower
than the taker fee, which favours limits; stated, not modelled". This script models it and changes nothing
else. `simulate_fees` is that gate's `simulate` with two additions, and with both fees at zero it must
return the gate's own rows exactly (asserted on every world before anything is printed):

  fees      each fill is charged: a fill that RESTED pays the maker fee, a fill that CROSSED (an IOC, or a
            resting exit forced out at its session close) pays the taker fee. A missed entry pays nothing
            and costs its ideal, as in the gate.
  ptt_T     a new option, "post, then take": the order rests at the touch for T minutes; unfilled, it is
            cancelled and crosses at once. It always trades.

Options: ioc (the ruling of 2026-11-11), day (rests to the UTC day end, the option the ruling refused),
day_c (the same, the entry cancelled at the strategy's exit decision), ptt_1, ptt_5, ptt_15.

Figures passed in, each with its basis:
  fee rungs   (80, 40) and (60, 30) bps taker and maker: adaptive_apex/execution/cost_registry.py, the
              Kraken ladder's first two rungs, measured 2026-09-26. (0, 0) is the gate's own world.
  half-spread 0.5 bps is the gate's a priori figure; 0.006 bps is half the 0.0119 bps BTC-USD spread
              addendum 476 measured on 2026-10-01 (derived from data).
  T           1, 5 and 15 minutes: chosen a priori, the store's own bar (one minute), the longest horizon
              addendum 476's window supports (300 s), and the strategy's bar (15 minutes).
No clock is read. Nothing is written. The store is read as it stands today, so its days are printed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_cl521_tif as G                                   # noqa: E402

SYM = "BTC-USD.CC"
#: (38, 22) and (30, 15) were ADDED 2026-11-20 in the return to step 1 that step 2 sent back: the third
#: and fifth rungs of Kraken's own spot table (kraken.com/pro/fees, read in full text 2026-11-20). The
#: third is reachable by assets on platform alone since 2026-07-09.
FEES = ((0.0, 0.0), (80.0, 40.0), (60.0, 30.0), (38.0, 22.0), (30.0, 15.0))
HALF_SPREADS = (0.5, 0.006)
OPTIONS = ("ioc", "day", "day_c", "ptt_1", "ptt_5", "ptt_15")


def simulate_fees(ts, mid, venue, rule, h_bps, option, queue, taker, maker):
    h = h_bps / 1e4
    trad = np.array([G.tradable(venue, t) for t in ts])
    rows = []
    end_t = ts[-1]
    ptt = float(option.split("_")[1]) * 60.0 if option.startswith("ptt_") else None

    def take_at(until_t):
        return min(int(np.searchsorted(ts, until_t, side="right")), len(ts) - 1)

    for i, e, s in G.decisions(ts, mid, venue, rule):
        ideal = s * math.log(mid[e] / mid[i])
        send = i + 1
        stale = cross = False
        fee = 0.0
        if option == "ioc":
            ein, epx = send, mid[send] * (1 + s * h)
            fee += taker
        elif ptt is not None:
            f = G.rest_fill(ts, mid, venue, send, s, h, ts[send] + ptt, queue, trad)
            if f is None:
                ein = take_at(ts[send] + ptt)
                epx = mid[ein] * (1 + s * h)
                fee += taker
            else:
                ein, epx = f
                fee += maker
        else:
            until = G.session_end(venue, ts[send])
            if option == "day_c":
                until = min(until, ts[e])
            f = G.rest_fill(ts, mid, venue, send, s, h, until, queue, trad)
            if f is None:
                rows.append(dict(day=int(ts[i] // 86400), ideal=ideal, entered=False, actual=0.0,
                                 sf=ideal * 1e4, stale=False, cross=False, fee=0.0, rested=0, crossed=0))
                continue
            ein, epx = f
            fee += maker
            stale |= ts[ein] - ts[send] > G.BAR
            cross |= ts[ein] > G.session_end(venue, ts[send])
        rested = int(fee == maker and option != "ioc")
        xsend = max(e + 1, ein + 1)
        if xsend >= len(ts):
            xsend = len(ts) - 1
        if option == "ioc":
            xpx = mid[xsend] * (1 - s * h)
            xfee = taker
        elif ptt is not None:
            f = G.rest_fill(ts, mid, venue, xsend, -s, h, ts[xsend] + ptt, queue, trad)
            if f is None:
                xk = take_at(ts[xsend] + ptt)
                xpx = mid[xk] * (1 - s * h)
                xfee = taker
            else:
                xk, xpx = f
                xfee = maker
        else:
            until = G.session_end(venue, ts[xsend])
            f = G.rest_fill(ts, mid, venue, xsend, -s, h, until, queue, trad)
            if f is None:
                ci = min(np.searchsorted(ts, until, side="right") - 1, len(ts) - 1)
                xpx = mid[ci] * (1 - s * h)
                xfee = taker
            else:
                xk, xpx = f
                xfee = maker
                stale |= ts[xk] - ts[xsend] > G.BAR
                cross |= ts[xk] > G.session_end(venue, ts[xsend])
        rested += int(xfee == maker and option != "ioc")
        fee += xfee
        actual = s * math.log(xpx / epx)
        rows.append(dict(day=int(ts[i] // 86400), ideal=ideal, entered=True, actual=actual,
                         sf=(ideal - actual) * 1e4 + fee, stale=stale, cross=cross, fee=fee,
                         rested=rested, crossed=2 - rested))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=803)
    a = ap.parse_args(argv)
    _fn, _h, _d, venue = G.SYMBOLS[SYM]
    ts, mid = G.load_real(SYM)
    days_all = sorted({int(t // 86400) for t in ts})
    out = {"symbol": SYM, "minutes": int(len(ts)), "days_in_store": len(days_all),
           "first_utc_day": days_all[0], "last_utc_day": days_all[-1], "seed": a.seed, "worlds": {}}
    # the copy must BE the gate when the fees are zero
    for rule in ("reversal", "momentum"):
        for q in ("through", "touch"):
            for opt in ("ioc", "day", "day_c"):
                mine = simulate_fees(ts, mid, venue, rule, 0.5, opt, q, 0.0, 0.0)
                theirs = G.simulate(ts, mid, venue, rule, 0.5, opt, q)
                assert len(mine) == len(theirs), (rule, q, opt)
                assert all(abs(m["sf"] - t["sf"]) < 1e-9 and m["entered"] == t["entered"]
                           for m, t in zip(mine, theirs)), (rule, q, opt)
    out["zero_fee_copy_equals_gate"] = True
    for taker, maker in FEES:
        for h in HALF_SPREADS:
            for rule in ("reversal", "momentum"):
                for q in ("through", "touch"):
                    rng = np.random.default_rng(a.seed)
                    arms = {o: simulate_fees(ts, mid, venue, rule, h, o, q, taker, maker)
                            for o in OPTIONS}
                    days = sorted({r["day"] for r in arms["ioc"]})
                    A = {k: G._days(v, days) for k, v in arms.items()}
                    picks = G._picks(rng, len(days))
                    cell = {}
                    for k, rows in arms.items():
                        ent = [r for r in rows if r["entered"]]
                        legs = 2 * len(ent)
                        cell[k] = {
                            "n": len(rows), "days": len(days),
                            "entered_share": round(len(ent) / len(rows), 4),
                            "rested_leg_share": round(sum(r["rested"] for r in ent) / legs, 4) if legs else None,
                            "cost_bps": {kk: round(v, 3) for kk, v in G.boot1(picks, A[k], G._mean_sf).items()},
                            "q01_bps": round(G.q01(rows), 2),
                        }
                        if k != "ioc":
                            cell[k]["minus_ioc_bps"] = {kk: round(v, 3) for kk, v in
                                                        G.boot2(picks, A[k], A["ioc"], G._mean_sf).items()}
                    out["worlds"][f"fees={taker:g}/{maker:g}|h={h}|{rule}|{q}"] = cell
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
