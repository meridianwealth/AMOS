"""Hold length across each shipped family's WHOLE grid, 2026-11-06.

Each family in scripts/run_specifications.py SINGLE is run at every point of
its GRIDS entry through the shipped rule function, on the last 3,000 daily
adjusted closes of 13 US series. Read per point: mean hold in bars and trades
a year (median across series). No return is computed. Families that need a
second series (the aux families) run without their own feed here and their
rows are not relied on; the note reads the price-only families.
"""
import csv, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.runtime import durable_replace as dr  # noqa: E402

SYMS = ("SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMD", "JPM", "KO", "XOM", "GLD", "TLT", "EFA")


def load(sym):
    p = os.path.join(REPO, "data", "cache", f"{sym}_US_ohlcv.csv")
    rows = list(csv.DictReader(dr.read_shared_text(p).splitlines()))[-3000:]
    return [(r["date"], float(r["adjusted_close"])) for r in rows]


def main():
    series = {s: load(s) for s in SYMS}
    out = {}
    for fam in sorted(rs.SINGLE):
        if fam not in rs.GRIDS:
            continue
        g = rs.GRIDS[fam]
        pts = g[0] if isinstance(g, tuple) else g
        res = []
        for p in pts:
            p = dict(p)
            holds, trs = [], []
            try:
                for s in series.values():
                    pos, seq = 0, []
                    for i in range(rs.WARMUP, len(s)):
                        pos = rs.SINGLE[fam](s, i, p, pos)
                        seq.append(1 if pos else 0)
                    t = sum(1 for i in range(1, len(seq)) if seq[i] and not seq[i - 1]) + (1 if seq and seq[0] else 0)
                    if t:
                        holds.append(sum(seq) / t)
                        trs.append(t / (len(seq) / 252))
                if holds:
                    res.append((round(statistics.median(holds), 1), round(statistics.median(trs), 1), p))
            except Exception as e:  # recorded, never hidden
                res.append((None, None, {"err": f"{type(e).__name__}: {e}"[:80]}))
        ok = [r for r in res if r[0] is not None]
        if not ok:
            print(fam, "no measurable point")
            continue
        lo, hi = min(ok, key=lambda r: r[0]), max(ok, key=lambda r: r[0])
        n_swing = sum(1 for r in ok if 2 <= r[0] <= 10)
        print("%-18s grid %2d  hold min %6s max %6s  points holding 2-10 bars: %d" % (fam, len(res), lo[0], hi[0], n_swing))
        out[fam] = {"grid": len(res), "min_hold": lo[0], "min_hold_trades_yr": lo[1], "max_hold": hi[0],
                    "points_2_to_10": n_swing, "fastest": lo[2], "all": [(r[0], r[1]) for r in res]}
    json.dump(out, open(os.path.join(HERE, "grid_holds.json"), "w", encoding="utf-8"), indent=1, default=str)


if __name__ == "__main__":
    main()
