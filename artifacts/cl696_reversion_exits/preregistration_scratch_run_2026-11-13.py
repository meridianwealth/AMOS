"""F175 / CL-696: exit variants of the reversion families on a broad universe.

PRE-REGISTERED before any variant return was read (this file's text is the
registration; its sha is recorded in the research note):
  * series: measure_strategy_metrics._series (the ADJUSTED source, CL-279).
  * universe: every 4th name, sorted, of data/cache/*_US_daily.csv, plus every
    *_FOREX_daily.csv; >= 1500 bars after cleaning. Not the passes.
  * params: each family's PRE-REGISTERED candidate (run_specifications.GRIDS).
  * base   : the rule as it runs.
  * time_N : exit at the close of bar entry+H, H = the rule's own lookback
             (stretch N, rsi n, stoch_rsi n, divergence N); then stand aside
             until the base rule itself goes flat (no instant re-entry).
  * time_2N: H = 2x lookback (sensitivity arm; counted, not chosen).
  * stop   : exit when close < entry * (1 - 2 * sd_daily * sqrt(L)), sd_daily
             the stdev of the L daily log returns before entry, L = lookback;
             same stand-aside.
  * read: per instrument and per time half, the annualised Sharpe of the daily
    net strategy return, mean trade, worst trade; variant minus base.
  * cost: the class side cost (asset_access.SIDE_COST_BY_CLASS) per leg.
"""
import json, math, pathlib, sys, statistics as st
WT = pathlib.Path(r"C:/dev/AdaptiveApex/wt-A4")
LIVE = pathlib.Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(WT))
import scripts.run_specifications as rs
import scripts.measure_strategy_metrics as M
M.CACHE = LIVE / "data" / "cache"

LOOK = {"stretch_reversion": "N", "rsi_reversion": "n", "stoch_rsi": "n", "divergence": "N"}
FAMS = list(LOOK)


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        head = f.readline().strip().split(",")
        ci = head.index("adjusted_close") if "adjusted_close" in head else (
            head.index("close") if "close" in head else head.index("value"))
        for line in f:
            p = line.strip().split(",")
            try:
                v = float(p[ci])
            except (ValueError, IndexError):
                continue
            if v > 0:
                rows.append((p[0], v))
    return rows


def paths(series, fam, p):
    fn, L = rs.SINGLE[fam], p[LOOK[fam]]
    n = len(series)
    base = [0] * n
    pos = 0
    for i in range(rs.WARMUP, n):
        pos = 1 if fn(series, i, p, pos) else 0
        base[i] = pos
    out = {"base": base}
    for name in ("time_N", "time_2N", "stop"):
        v = [0] * n
        ent, aside = None, False
        for i in range(n):
            if base[i] == 0:
                ent, aside = None, False
                continue
            if aside:
                continue
            if ent is None:
                ent = i
                if name == "stop":
                    lr = [math.log(series[j][1] / series[j - 1][1]) for j in range(max(1, i - L), i)]
                    sd = st.pstdev(lr) if len(lr) > 1 else 0.0
                    floor = series[i][1] * (1 - 2 * sd * math.sqrt(L))
            hit = False
            if name == "time_N" and i - ent >= L:
                hit = True
            elif name == "time_2N" and i - ent >= 2 * L:
                hit = True
            elif name == "stop" and i > ent and series[i][1] < floor:
                hit = True
            if hit:
                aside = True
                continue
            v[i] = 1
        out[name] = v
    return out


def evaluate(series, pos, cost, lo, hi):
    """daily net returns on bars [lo, hi): position at close i-1 earns bar i."""
    rets, trades, cur = [], [], None
    for i in range(max(lo, 1), hi):
        r = pos[i - 1] * (series[i][1] / series[i - 1][1] - 1)
        if pos[i] != pos[i - 1]:
            r -= cost
        rets.append(r)
        if pos[i] and not pos[i - 1]:
            cur = series[i][1] * (1 + cost)
        elif not pos[i] and pos[i - 1] and cur:
            trades.append(series[i][1] * (1 - cost) / cur - 1)
            cur = None
    sd = st.pstdev(rets) if len(rets) > 1 else 0
    sh = (st.mean(rets) / sd * math.sqrt(252)) if sd else 0.0
    return {"sh": sh, "n": len(trades), "mean": st.mean(trades) if trades else 0.0,
            "worst": min(trades) if trades else 0.0,
            "cum": math.prod(1 + x for x in rets) - 1}


def main(out_path):
    cache = LIVE / "data" / "cache"
    us = sorted(p for p in cache.glob("*_US_daily.csv"))[::4]
    fx = sorted(cache.glob("*_FOREX_daily.csv"))
    res = []
    for path in us + fx:
        cls = "fx" if "_FOREX_" in path.name else "equity"
        cost = M.SIDE_COST_BY_CLASS.get(cls, M.SIDE_COST_BY_CLASS["equity"])
        try:
            inst = path.name[:-len('_daily.csv')].rsplit('_', 1)
            s, _ = M._clean_series(M._series(inst[0] + '.' + inst[1]))
        except Exception:
            continue
        if len(s) < 1500:
            continue
        half = len(s) // 2
        for fam in FAMS:
            p = rs.GRIDS[fam][1]
            pp = paths(s, fam, p)
            row = {"inst": path.name, "cls": cls, "fam": fam, "bars": len(s)}
            for k, v in pp.items():
                row[k] = [evaluate(s, v, cost, 0, half), evaluate(s, v, cost, half, len(s))]
            res.append(row)
        print(path.name, len(s), flush=True)
    pathlib.Path(out_path).write_text(json.dumps(res), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
