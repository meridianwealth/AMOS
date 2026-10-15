"""Read-only: compute each family's return stream on the five CL-18 reference
series, cut strictly before a date, through the record's own reader and runner.
Writes ONLY a pickle in this scratch dir."""
import os, sys, pickle, time
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import scripts.run_specifications as rs
from scripts.mc_family_collinearity import _cached_series, CL18_STEMS

FAMS = ["ts_momentum", "stretch_reversion", "seasonality", "rsi_reversion",
        "breakout", "ma_cross", "ma_crossover", "stoch_rsi", "bollinger_squeeze", "macd",
        "hull_ma", "log_corridor", "vcp", "divergence", "dead_cat", "martingale_dca"]


def load(before, daily_only=False):
    out = {}
    for label, stem in sorted(CL18_STEMS.items()):
        if daily_only:
            import csv
            rows = []
            with open(os.path.join(REPO, "data", "cache", f"{stem}_daily.csv"), encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    try: rows.append((r["date"], float(r["value"])))
                    except Exception: pass
            series = sorted(rows)
        else:
            series = _cached_series(stem, os.path.join(REPO, "data", "cache"))
        series = [r for r in series if str(r[0])[:10] < before]
        st = {}
        for f in FAMS:
            try:
                _g, cand = rs.GRIDS[f]
                st[f] = rs.single_returns({stem: series}, f, cand, 0.0)
            except Exception as exc:
                print(label, f, type(exc).__name__, str(exc)[:80])
        out[label] = {"through": series[-1][0] if series else None, "streams": st}
    return out


if __name__ == "__main__":
    before = sys.argv[1]; tag = sys.argv[2] if len(sys.argv) > 2 else before
    daily = len(sys.argv) > 3 and sys.argv[3] == "daily"
    t = time.time()
    d = load(before, daily)
    with open(f"streams_{tag}.pkl", "wb") as fh:
        pickle.dump(d, fh)
    print(tag, {k: (v["through"], len(v["streams"])) for k, v in d.items()}, round(time.time() - t, 1), "s")
