r"""CL-803 (F206) station-3 measurement: what the RECORDED window can still bound about a post-only
order's cancel and timeout, with no order placed (session A7, 2026-11-20).

    py -3.14 research/measure_cl803_cancel_timeout.py --window <path to maker_fill_windows.jsonl>

Reads the one window addendum 476 recorded (Kraken PUBLIC Depth and Trades, BTC-USD, 2026-10-01) and drives
`adaptive_apex.execution.maker_fill_replay.replay_resting_order` UNCHANGED. It adds four readings the
476 replay did not take, each of them a property of the order that did NOT fill:

  timeout      1 - fill rate at the horizon T (476's own figure, restated per side)
  runaway      for the attempts unfilled at T: how far the opposite touch stood from the arrival mid at T,
               in bps, signed so that positive is worse for us. This is what "cancel, then take" pays.
  race         of the attempts unfilled at T, the share that would fill inside (T, T + c]: a cancel sent at
               T that takes c seconds to land loses the race on these.
  cross        the share of posts whose price the tape traded THROUGH inside the send delay d, before the
               order could arrive: a proxy for a post-only order that would match at arrival, which Kraken
               accepts and then cancels at 9 rate points (support article 360045239571, read 2026-11-20).
               A proxy, because the book is sampled about every 3 s and the print says the level was gone,
               not where the other touch stood.

and one figure built from them, the implementation shortfall of two policies per side against the
arrival mid, in bps (the measure is attributed to Perold 1988, which was NOT read: paywalled):

  take_now          cross the spread at once: half spread + TAKER fee
  post_then_take    rest at the touch for T; filled pays -half spread + MAKER fee; unfilled is cancelled
                    and crosses at T: runaway + TAKER fee
An unfilled order that is abandoned instead is not priced here: the timeout rate and the runaway are its
two inputs, and what the missed trade was worth is the strategy's, not this script's.

FEES. taker 80.0 and maker 40.0 bps: `adaptive_apex/execution/cost_registry.py`, the Kraken bottom rung
(`from_volume=0.0, taker_bps=80.0, maker_bps=40.0`, basis TradeVolume, measured 2026-09-26). Read from the
registry's text by this note's author; passed as arguments so a later rung can be re-run.

No clock is read and no network is touched. One window, one day, one drift direction: grade D.
"""
from __future__ import annotations

import argparse
import bisect
import json
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution.maker_fill_replay import Trade, replay_resting_order  # noqa: E402

HORIZONS = (30.0, 60.0, 120.0, 300.0)
CANCEL_LAGS = (0.5, 1.0, 2.0)
SEND_DELAYS = (0.25, 0.5, 1.0, 2.0)


def _load(path: str) -> dict:
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    if len(rows) != 1:
        raise SystemExit(f"expected one window, found {len(rows)}")
    return rows[0]


def _touches(snaps):
    ts = [s["ts"] for s in snaps]

    def at(x: float):
        """The first snapshot at or after x: (bid, ask), or None past the window."""
        i = bisect.bisect_left(ts, x)
        if i >= len(snaps):
            return None
        s = snaps[i]
        if not s["bids"] or not s["asks"]:
            return None
        return s["bids"][0][0], s["asks"][0][0]

    return at


def _bps(a: float, b: float) -> float:
    return (a - b) / b * 1e4


def measure(rec: dict, side: str, horizon: float, taker: float, maker: float) -> dict:
    buying = side == "BUY"
    trades = [Trade(price=t["price"], volume=t["volume"], ts=t["ts"], side=t["side"])
              for t in rec["trades"]]
    snaps = rec["book_snapshots"]
    end = float(rec["collected_to"])
    at = _touches(snaps)
    max_lag = max(CANCEL_LAGS)
    n = fills = 0
    runaway, half_spreads, sf_take, sf_ptt = [], [], [], []
    race = {c: 0 for c in CANCEL_LAGS}
    for s in snaps:
        t0 = s["ts"]
        if t0 + horizon + max_lag > end or not s["bids"] or not s["asks"]:
            continue
        bid0, ask0 = s["bids"][0][0], s["asks"][0][0]
        mid0 = (bid0 + ask0) / 2.0
        price, ahead = (s["bids"][0] if buying else s["asks"][0])
        later = at(t0 + horizon)
        if later is None:
            continue
        n += 1
        half = _bps(ask0, mid0)
        half_spreads.append(half)
        sf_take.append(half + taker)
        r = replay_resting_order(side=side, price=price, queue_ahead=ahead, trades=trades,
                                 placed_at=t0, horizon_s=horizon)
        if r.filled:
            fills += 1
            sf_ptt.append(-half + maker)
            continue
        bid_t, ask_t = later
        run = _bps(ask_t, mid0) if buying else -_bps(bid_t, mid0)
        runaway.append(run)
        sf_ptt.append(run + taker)
        for c in CANCEL_LAGS:
            if replay_resting_order(side=side, price=price, queue_ahead=ahead, trades=trades,
                                    placed_at=t0, horizon_s=horizon + c).filled:
                race[c] += 1
    unfilled = n - fills
    return {
        "side": side, "horizon_s": horizon, "attempts": n, "fills": fills,
        "timeout_rate": round(unfilled / n, 4) if n else None,
        "unfilled": unfilled,
        "runaway_bps_mean": round(statistics.fmean(runaway), 3) if runaway else None,
        "runaway_bps_median": round(statistics.median(runaway), 3) if runaway else None,
        "runaway_bps_max": round(max(runaway), 3) if runaway else None,
        "race_lost": {str(c): race[c] for c in CANCEL_LAGS},
        "half_spread_bps_mean": round(statistics.fmean(half_spreads), 4) if half_spreads else None,
        "shortfall_take_now_bps": round(statistics.fmean(sf_take), 3) if sf_take else None,
        "shortfall_post_then_take_bps": round(statistics.fmean(sf_ptt), 3) if sf_ptt else None,
    }


def cross(rec: dict, side: str, delay: float) -> dict:
    """Posts whose level the tape traded strictly THROUGH before the order could arrive."""
    buying = side == "BUY"
    flag = "s" if buying else "b"
    end = float(rec["collected_to"])
    prints = sorted((t["ts"], t["price"]) for t in rec["trades"] if t["side"] == flag)
    ts = [p[0] for p in prints]
    n = hit = 0
    for s in rec["book_snapshots"]:
        t0 = s["ts"]
        if t0 + delay > end or not s["bids"] or not s["asks"]:
            continue
        price = s["bids"][0][0] if buying else s["asks"][0][0]
        n += 1
        i, j = bisect.bisect_right(ts, t0), bisect.bisect_right(ts, t0 + delay)
        if any((p < price) if buying else (p > price) for _, p in prints[i:j]):
            hit += 1
    return {"side": side, "delay_s": delay, "posts": n, "traded_through_before_arrival": hit,
            "rate": round(hit / n, 4) if n else None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", required=True)
    ap.add_argument("--taker-bps", type=float, default=80.0)
    ap.add_argument("--maker-bps", type=float, default=40.0)
    a = ap.parse_args(argv)
    rec = _load(a.window)
    snaps, trades = rec["book_snapshots"], rec["trades"]
    first, last = snaps[0], snaps[-1]
    mid = lambda s: (s["bids"][0][0] + s["asks"][0][0]) / 2.0      # noqa: E731
    gaps = [b["ts"] - x["ts"] for x, b in zip(snaps, snaps[1:])]
    out = {
        "window": {"pair": rec["pair"], "snapshots": len(snaps), "trades": len(trades),
                   "seconds": round(float(rec["collected_to"]) - float(rec["collected_from"]), 1),
                   "drift_bps": round(_bps(mid(last), mid(first)), 3),
                   "snapshot_gap_s_median": round(statistics.median(gaps), 2)},
        "fees_bps": {"taker": a.taker_bps, "maker": a.maker_bps},
        "by_horizon": [measure(rec, side, h, a.taker_bps, a.maker_bps)
                       for h in HORIZONS for side in ("BUY", "SELL")],
        "cross_before_arrival": [cross(rec, side, d) for d in SEND_DELAYS for side in ("BUY", "SELL")],
    }
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
