"""What R-CL521-2 and R-CL521-3 do to the judge on the estate's OWN cached series.
Read-only: it parses the cache files through `durable_replace.read_shared_text`
and fetches nothing, so it runs against any tree's cache.

    py -3.14 scripts/measure_cl521_judge_late_fill.py --cache <data/cache> --out <file>

Two measurements, recorded in research/R-CL521-judge-late-fill.md:

  ACCURACY  every bar close of the week the minute store covers is a decision,
            as `scripts/measure_cl521_ii_bound_pricing.py` set it up: |error|
            in bps of the same-series close and of the next close, against the
            minute price at the decision plus the bound, per interval. The one
            new thing is the 1h bar, which that measurement never ran.
  EFFECT    the intraday family on its cached 15m and 1h series, whole cache,
            grid point by grid point: net return per trade and trades, under
            the next-close plan and the ruled one, with what the ruling held.

It reads no decision path's store and writes only `--out`.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import io
import json
import math
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.research import intraday_session as isn  # noqa: E402
from adaptive_apex.runtime.durable_replace import read_shared_text  # noqa: E402

UTC = dt.timezone.utc
BOUNDS = {"ibkr": 3660.0, "kraken": 3600.0}
SYMBOLS = ("SPY.US", "EURUSD.FOREX", "BTC-USD.CC")
COST = 2e-4        # a flat figure for the comparison only, chosen a priori: the
                   # question is what the timing moves, not whether a cell passes


def _series(cache: Path, sym: str, interval: str):
    p = cache / f"{sym.replace('.', '_')}_{interval}.csv"
    if not p.exists():
        return []
    rows = list(csv.reader(io.StringIO(read_shared_text(p))))
    head = [h.strip().lower() for h in rows[0]]
    col = head.index("close") if "close" in head else head.index("value")
    out = []
    for r in rows[1:]:
        try:
            v = float(r[col])
        except (ValueError, IndexError):
            continue
        if v > 0:
            out.append((r[0][:16], v))
    return out


def _minutes(cache: Path, sym: str):
    p = cache / "minutes" / f"{sym.replace('.', '_')}_1m.csv"
    if not p.exists():
        return []
    out = []
    for r in list(csv.reader(io.StringIO(read_shared_text(p))))[1:]:
        try:
            t = dt.datetime.fromisoformat(r[0].replace("Z", "+00:00"))
        except ValueError:
            t = dt.datetime.strptime(r[0][:16], "%Y-%m-%d %H:%M")
        if t.tzinfo is None:
            t = t.replace(tzinfo=UTC)
        out.append((t, float(r[1])))
    return sorted(out)


def _plan(sym, interval, series, bound):
    clock = isn.SessionClock(sym)
    close_at = {d: isn.close_instant(sym, interval, d, clock) for d, _ in series}
    vc = fc.venue_class_for(sym)
    day = {d: clock.day_of(t) for d, t in close_at.items()} if vc == fc.SESSION else None
    return (fc.plan_fills(series, venue_class=vc, interval=interval, close_utc=close_at,
                          fine=[], latency_s=bound, latency_basis="measure",
                          session_day=day, bounded=True,
                          closure=fc.session_closures(clock, close_at)),
            close_at)


def accuracy(cache: Path, sym: str, interval: str) -> dict:
    minutes = _minutes(cache, sym)
    series = _series(cache, sym, interval)
    if not minutes or not series:
        return {"state": "ABSENT", "minutes": len(minutes), "bars": len(series)}
    bound = BOUNDS[fc.venue_of_symbol(sym)]
    plan, close_at = _plan(sym, interval, series, bound)
    if not plan.fill_bar:
        return {"state": "NO_LATE_COLUMN", "bound_s": bound}
    ts = [t for t, _ in minutes]
    lat = dt.timedelta(seconds=bound)
    closes = [c for _, c in series]
    same, nxt, signed_same, signed_nxt = [], [], [], []
    # the question the 1h result raises: the first 15m close at or after the
    # bound, where this series is 1h and a 15m file exists (read only, not built)
    finer = []
    if interval == "1h":
        s15 = _series(cache, sym, "15m")
        clock = isn.SessionClock(sym)
        fine = sorted((isn.close_instant(sym, "15m", d, clock), c) for d, c in s15)
        fine_t = [t for t, _ in fine]
    else:
        fine, fine_t = [], []
    for k in range(len(series) - 1):
        f = plan.fill_bar[k]
        if f is None or plan.past_close[k] or f == k + 1:
            continue
        t = close_at[series[k][0]]
        if t is None or t + lat < ts[0] or t + lat > ts[-1]:
            continue
        m = bisect.bisect_left(ts, t + lat)
        if m >= len(ts) or (ts[m] - (t + lat)) > dt.timedelta(minutes=5):
            continue
        truth = minutes[m][1]
        same.append(abs(closes[f] / truth - 1) * 1e4)
        nxt.append(abs(closes[k + 1] / truth - 1) * 1e4)
        signed_same.append((closes[f] / truth - 1) * 1e4)
        signed_nxt.append((closes[k + 1] / truth - 1) * 1e4)
        if fine_t:
            q = bisect.bisect_left(fine_t, t + lat)
            finer.append(abs(fine[q][1] / truth - 1) * 1e4 if q < len(fine) else None)
    if len(same) < 3:
        return {"state": "TOO_FEW", "n": len(same), "bound_s": bound}
    diff = [a - b for a, b in zip(nxt, same)]
    se = statistics.stdev(diff) / math.sqrt(len(diff))
    return {"state": "MEASURED", "bound_s": bound, "n": len(same),
            "mean_abs_same_series_bps": round(statistics.fmean(same), 2),
            "mean_abs_next_close_bps": round(statistics.fmean(nxt), 2),
            "gain_bps": round(statistics.fmean(diff), 2),
            "t": round(statistics.fmean(diff) / se, 2) if se else None,
            "mean_abs_first_15m_close_bps": (
                round(statistics.fmean(x for x in finer if x is not None), 2)
                if any(x is not None for x in finer) else None)}


def effect(cache: Path, sym: str, interval: str) -> dict:
    series = _series(cache, sym, interval)
    if len(series) <= rs.WARMUP + 50:
        return {"state": "ABSENT", "bars": len(series)}
    bound = BOUNDS[fc.venue_of_symbol(sym)]
    plan, _ = _plan(sym, interval, series, bound)
    closes = [c for _, c in series]
    was = fc.next_close_plan(closes, venue_class=plan.venue_class, target=plan.target,
                             reason="the shipped fallback")
    # the family needs two bars in its 30-minute hold, so a 1h series reads a
    # plain price rule instead: what the timing moves, not what the family earns
    fam = "intraday_momentum" if interval == "15m" else "ma_cross"
    fn = rs.SINGLE[fam]
    grid = rs.GRIDS[fam][0] if fam == "intraday_momentum" else [{"N": 20}, {"N": 100}]
    out = {"state": "MEASURED", "bars": len(series), "first": series[0][0],
           "last": series[-1][0], "bound_s": bound, "late_column": bool(plan.fill_bar),
           "decisions_past_close": sum(plan.past_close),
           "decisions_past_their_bar": sum(
               1 for k, f in enumerate(plan.fill_bar[:-1]) if f is None or f != k + 1),
           "points": []}
    for g in grid:
        p = dict(g, symbol=sym, interval=interval)
        pos = fc.positions_for(fn, series, p, rs.WARMUP)
        held = plan.retimed(pos)
        before = rs.single_returns({"X": series}, fam, p, COST,
                                   fills={"X": was})
        after = rs.single_returns({"X": series}, fam, p, COST,
                                  fills={"X": plan})
        tr_b = len(rs.trades_for({"X": series}, "X", fam, p, COST,
                                 fill_path=was.fill_path())[0])
        tr_a = len(rs.trades_for({"X": series}, "X", fam, p, COST,
                                 fill_path=plan.fill_path(), plan=plan)[0])
        out["points"].append({
            "family": fam, "params": g, "decided_entries": sum(
                1 for i in sorted(pos) if pos[i] and not pos.get(i - 1, 0)),
            "trades_next_close": tr_b, "trades_ruled": tr_a,
            "unfillable_entries": len(held.refused), "carried_exits": len(held.carried),
            "fills_moved_one_close": held.moved,
            "net_sum_next_close_bps": round(sum(before) * 1e4, 1),
            "net_sum_ruled_bps": round(sum(after) * 1e4, 1)})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    cache = Path(args.cache)
    res = {"accuracy": {}, "effect": {}}
    for sym in SYMBOLS:
        for iv in ("15m", "1h"):
            res["accuracy"][f"{sym}/{iv}"] = accuracy(cache, sym, iv)
            res["effect"][f"{sym}/{iv}"] = effect(cache, sym, iv)
    text = json.dumps(res, indent=1, default=str)
    from adaptive_apex.governance.gate_report import write_record
    write_record(text.rstrip(chr(10)) + chr(10), Path(args.out))
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
