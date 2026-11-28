"""Hold length of the SHIPPED price families on 1h bars, 2026-11-06.

Question: do the families the estate already hunts produce day-trade-length
holds when they run on a sub-day bar? Each price-only family is run at its
FASTEST grid point (the point with the shortest daily hold in
grid_holds.json) through the shipped rule function, on the last 3,000 hourly
closes of seven cached series. Read: mean hold in bars, trades a year, and
the share of trades that open and close on one calendar date. No return is
computed anywhere in this file.
"""
import csv, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.runtime import durable_replace as dr  # noqa: E402

FILES = ("SPY_US_1h", "QQQ_US_1h", "AAPL_US_1h", "MSFT_US_1h", "EURUSD_FOREX_1h", "BTC-USD_CC_1h", "ETH-USD_CC_1h")
FAMILIES = ("breakout", "bollinger_squeeze", "vcp", "ma_cross", "ma_crossover", "macd", "hull_ma", "ts_momentum",
            "stretch_reversion", "rsi_reversion", "stoch_rsi", "divergence", "rsi2_trend")
LAST = 3000


def load(name):
    rows = list(csv.DictReader(dr.read_shared_text(os.path.join(REPO, "data", "cache", name + ".csv")).splitlines()))[-LAST:]
    return [(r["date"], float(r["value"])) for r in rows]


def main():
    grid = json.load(open(os.path.join(HERE, "grid_holds.json"), encoding="utf-8"))
    series = {n: load(n) for n in FILES}
    out = {}
    for fam in FAMILIES:
        p = dict(eval(grid[fam]["fastest"])) if isinstance(grid[fam]["fastest"], str) else dict(grid[fam]["fastest"])
        per = {}
        for name, s in series.items():
            pos, seq = 0, []
            for i in range(rs.WARMUP, len(s)):
                pos = rs.SINGLE[fam](s, i, p, pos)
                seq.append((s[i][0], 1 if pos else 0))
            trades, start = [], None
            for k, (d, x) in enumerate(seq):
                if x and start is None:
                    start = k
                if not x and start is not None:
                    trades.append((start, k))
                    start = None
            if not trades:
                per[name] = None
                continue
            span_days = max(1, len({d[:10] for d, _ in seq}))
            same = sum(1 for a, b in trades if seq[a][0][:10] == seq[b][0][:10])
            per[name] = {"mean_hold_bars": round(sum(b - a for a, b in trades) / len(trades), 1),
                         "trades_per_100_days": round(100 * len(trades) / span_days, 1),
                         "same_date_share": round(same / len(trades), 2), "trades": len(trades)}
        ok = [v for v in per.values() if v]
        out[fam] = {"params": p, "per_series": per,
                    "median_hold_bars": round(statistics.median(v["mean_hold_bars"] for v in ok), 1) if ok else None,
                    "median_same_date_share": round(statistics.median(v["same_date_share"] for v in ok), 2) if ok else None,
                    "median_trades_per_100_days": round(statistics.median(v["trades_per_100_days"] for v in ok), 1) if ok else None}
        print("%-18s hold %6s bars  same-date %5s  trades/100d %6s  %s" % (
            fam, out[fam]["median_hold_bars"], out[fam]["median_same_date_share"], out[fam]["median_trades_per_100_days"], p), flush=True)
    json.dump({"run_on": "2026-11-06", "files": list(FILES), "bars": LAST, "families": out},
              open(os.path.join(HERE, "intraday_holds.json"), "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
