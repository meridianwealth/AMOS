"""Bench the programme's candidates on their cells and write one verdict record per cell (F142 / CL-577).

    py -3.14 scripts/run_rule_bench.py --as-of 2026-11-06 --out artifacts/<folder> [--only FAMILY ...]

The measurements are `adaptive_apex/research/rule_bench.py`; this is what reads the series and the book. Reads
the cached files directly and never fetches, so a bench cannot move a store. The doors, their order and the
reference instruments are the pre-registration's. Resumable: a cell whose record exists is not re-run, so a long
run can be restarted. Every record is written once.

NOT a decision path: it writes a record a building session reads. It imports the candidates from
`rule_library.CANDIDATES`, so the rule under test is registered into `run_specifications`' tables only inside
this process.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import sys
from typing import Dict, List, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import breadth_admission as ba  # noqa: E402
from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402

#: The pre-registration's reference instruments, per market.
REFERENCE = {"crypto": ("BTC-USD.CC", "ETH-USD.CC", "XRP-USD.CC", "LTC-USD.CC"),
             "fx": ("EURUSD.FOREX", "USDJPY.FOREX", "GBPUSD.FOREX", "CHFZAR.FOREX"),
             "equity": ("SPY.US", "AMD.US", "AAPL.US", "XOM.US")}
COST_REFERENCE = {"crypto": "BTC-USD.CC", "equity": "AMD.US", "fx": "EURUSD.FOREX"}
TAIL = 6000
CAUSAL_INSTRUMENTS, CAUSAL_CUTS = 2, 100
NULL_WORLDS, NULL_BARS = 6, 3000
#: CL-912: days of sub-day null world. CHOSEN A PRIORI: the longest window a candidate states (63 days) plus 200
#: days in which it can hold; `scripts/measure_cl777_wave4_overlap.py` read the first such rule on this length.
NULL_DAYS_SUBDAY = 263
SUBDAY_SAME_BET_PHI = 0.70
SEEDS = (20261106, 577)


def _stem(sym: str) -> str:
    return sym.replace("/", "-").replace(".", "_")


def read_rows(sym: str, interval: str) -> List[Tuple[str, float]]:
    """(stamp, close) from the cached file, stamps whole, newest bar dropped. Read shared, never a fetch."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.runtime.durable_replace import open_shared
    file_iv = {"1d": "daily", "4h": "1h", "8h": "1h"}.get(interval, interval)
    path = os.path.join(REPO, "data", "cache", f"{_stem(sym)}_{file_iv}.csv")
    rows: List[Tuple[str, float]] = []
    if not os.path.exists(path):
        return rows
    with open_shared(path, "utf-8") as fh:
        for row in csv.reader(fh):
            if len(row) < 2:
                continue
            try:
                v = float(row[1])
            except ValueError:
                continue
            if v > 0:
                rows.append((row[0], v))
    if interval in ("4h", "8h"):
        rows = list(md._clock_cut_hours(sym, rows, interval))
    return rows[:-1][-TAIL:]


def _with_cell(params: dict, sym: str, interval: str) -> dict:
    return {**params, "symbol": sym, "interval": interval}


def _returns(s, path, warmup) -> List[float]:
    """The engine's gross stream: the position held at the previous close earns this bar."""
    out, held = [], 0
    for k, i in enumerate(range(warmup, len(s))):
        out.append(math.log(s[i][1] / s[i - 1][1]) if held else 0.0)
        held = path[k]
    return out


def book_for(interval: str, market: str, extra=()) -> List[str]:
    """The families the plan runs on this cell that read closes only, at their candidates. A scope-bound family
    reading a feed cannot be replayed here and is left out, as `tools/breadth.py` leaves it out, and named."""
    import scripts.loop_background as lb
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.research import theme_variants as tv
    plan = tv.load(REPO)
    out = []
    for _e, fam in lb.EFFECTS:
        if not plan.allowed(fam).allowed or fs.out_of_interval(fam, interval):
            continue
        if fam in fs.F04_FAMILIES and not (fam in fs.SWING_FAMILIES and interval == "1d"
                                           and market == "equity"):
            continue
        out.append(fam)
    return out + [f for f in extra if f not in out]


class Cell:
    """The book's paths on one (market, interval), computed once."""

    def __init__(self, market: str, interval: str):
        import scripts.run_specifications as rs
        self.rs, self.market, self.interval = rs, market, interval
        self.series: Dict[str, list] = {}
        self.paths: Dict[str, Dict[str, list]] = {}
        for sym in REFERENCE[market]:
            s = read_rows(sym, interval)
            if len(s) > rs.WARMUP + 100:
                self.series[sym] = s
                self.paths[sym] = {}

    def path(self, fam: str, sym: str) -> List[int]:
        if fam not in self.paths[sym]:
            fn, p = self.rs.SINGLE[fam], self.rs.GRIDS[fam][1]
            if fam in rl.CANDIDATES:            # an admitted rule on this cell reads its own symbol
                p = _with_cell(p, sym, self.interval)
            self.paths[sym][fam] = rb.positions(fn, self.series[sym], p, warmup=self.rs.WARMUP)
        return self.paths[sym][fam]


def _null_range_patch(world):
    """A random walk carries no range file, so a range rule's null reads a synthetic bar whose shape is seeded."""
    import numpy as np
    rng = np.random.default_rng(len(world))
    table = {}
    for k, (d, c) in enumerate(world):
        o = world[k - 1][1] if k else c
        h = max(o, c) * (1 + abs(rng.normal(0, 0.005)))
        l = min(o, c) * (1 - abs(rng.normal(0, 0.005)))
        table[d] = _NullBar(o, h, l)
    return table


class _NullBar(tuple):
    __slots__ = ()

    def __new__(cls, o, h, l):
        return tuple.__new__(cls, (o, h, l))

    open = property(lambda self: self[0])
    high = property(lambda self: self[1])
    low = property(lambda self: self[2])


def _stamped(world, interval: str):
    """A null world restamped at `interval` on a 24-hour clock, so a rule that reads the day from its stamps
    can hold on it. The walk is untouched."""
    import datetime as dt
    step = 1440 // rl._BARS_PER_DAY[interval]
    t0 = dt.datetime(2010, 1, 1)
    return [((t0 + dt.timedelta(minutes=step * k)).strftime("%Y-%m-%d %H:%M"), v)
            for k, (_d, v) in enumerate(world)]


def null_phis(rule, cand: dict, book: List[str], vol: float, seed: int,
              interval: str = "1d") -> Dict[str, float]:
    """The book overlap of two rules on random walks. `interval` other than 1d (CL-912) stamps the worlds at
    that bar size and lengthens them to NULL_DAYS_SUBDAY days, for a rule that cannot hold on a daily bar; the
    caller passes the per-BAR volatility then."""
    import scripts.run_specifications as rs
    bars = NULL_BARS if interval == "1d" else max(NULL_BARS,
                                                   NULL_DAYS_SUBDAY * rl._BARS_PER_DAY[interval] + rs.WARMUP)
    worlds = rb.null_worlds(bars, worlds=NULL_WORLDS, seed=seed, vol=vol)
    if interval != "1d":
        worlds = [_stamped(w, interval) for w in worlds]
    rows: Dict[str, List[float]] = {f: [] for f in book}
    real = rl._range
    try:
        for w in worlds:
            if rule.needs_range:
                table = _null_range_patch(w)
                rl._range = lambda s, i, p, t=table: t.get(s[i][0])
            mine = rb.positions(rule.fn, w, cand, warmup=rs.WARMUP)
            for f in book:
                got = rb.phi(mine, rb.positions(rs.SINGLE[f], w, rs.GRIDS[f][1], warmup=rs.WARMUP))
                if got is not None:
                    rows[f].append(got)
    finally:
        rl._range = real
    return {f: statistics.median(v) for f, v in rows.items() if v}


def _round_trip(sym: str, market: str, as_of: str, price: float) -> Tuple[float, str]:
    from adaptive_apex.research import cell_cost as cc
    got = cc.registry_cost(sym, as_of=as_of, share_price_usd=price)
    if got.priced:
        return got.round_trip * 10_000.0, sym
    ref = COST_REFERENCE.get(market)
    if ref:
        return cc.registry_cost(ref, as_of=as_of, share_price_usd=price).round_trip * 10_000.0, f"{ref} (for {sym})"
    # An unregistered name on a market with no stated reference is the bench's to refuse, never a zero.
    raise rb.BenchMisuse(f"{sym}: {got.reason}")


def day_end_path(s, path, warmup) -> Dict[str, int]:
    """The position at each date's last bar."""
    out = {}
    for k, i in enumerate(range(warmup, len(s))):
        out[s[i][0][:10]] = path[k]
    return out


def bench_family(fam: str, cell: Cell, admitted: List[str], as_of: str, daily_paths=None) -> dict:
    """Every door's measurement on one family and cell. Reads no mean return."""
    rs, rule = cell.rs, rl.CANDIDATES[fam]
    book = [f for f in book_for(cell.interval, cell.market, tuple(admitted)) if f != fam]
    rows, phis, nearest_phi = {}, {}, {}
    cost, trades, deltas_in = [], [], {}
    causal_total = {"checked": 0, "moved": 0}
    syms = sorted(cell.series)
    held_on = 0
    for pos_sym, sym in enumerate(syms):
        s = cell.series[sym]
        p = _with_cell(rule.candidate, sym, cell.interval)
        path = rb.positions(rule.fn, s, p, warmup=rs.WARMUP)
        mech = rb.mechanics(path, rb.years_of(s, rs.WARMUP))
        vol = rb.annual_vol(s, rs.WARMUP)
        rt, rt_basis = _round_trip(sym, cell.market, as_of, s[-1][1])
        cs = rb.cost_sharpe(mech.trades_per_year, rt, vol, mech.exposure)
        phi_row = rb.overlap(path, {f: cell.path(f, sym) for f in book})
        rows[sym] = {"mechanics": mech.as_dict(), "annual_vol": round(vol, 4), "round_trip_bps": round(rt, 2),
                     "round_trip_basis": rt_basis, "cost_sharpe": None if cs is None else round(cs, 3),
                     "phi": {k: None if v is None else round(v, 3) for k, v in phi_row.items()}}
        if mech.trades:
            held_on += 1
        trades.append(mech.trades_per_year)
        if cs is not None:
            cost.append(cs)
        for k, v in phi_row.items():
            if v is not None:
                phis.setdefault(k, []).append(v)
        if pos_sym < CAUSAL_INSTRUMENTS:
            got = rb.causal(rule.fn, s[-2000:], p, warmup=rs.WARMUP, max_cuts=CAUSAL_CUTS)
            causal_total["checked"] += got["checked"]
            causal_total["moved"] += got["moved"]
        deltas_in[sym] = ({f: _returns(s, cell.path(f, sym), rs.WARMUP) for f in book},
                          _returns(s, path, rs.WARMUP))
        if daily_paths is not None and sym in daily_paths:
            mine, day = day_end_path(s, path, rs.WARMUP), daily_paths[sym]
            common = sorted(set(mine) & set(day))
            same = rb.phi([mine[d] for d in common], [day[d] for d in common])
            rows[sym]["phi_with_its_own_daily_form"] = None if same is None else round(same, 3)
    vols = [rows[x]["annual_vol"] for x in rows]
    null_vol = statistics.median(vols) / math.sqrt(365.25 if cell.market == "crypto" else 252.0)
    null = null_phis(rule, _with_cell(rule.candidate, "NULL", "1d"), book, null_vol, SEEDS[0])
    null_stamps = "1d"
    if book and not null and cell.interval != "1d":
        # CL-912: a rule that exists only on sub-day bars never holds on a daily world, so every null phi was
        # undefined and the duplicate door went unread. Read it on worlds stamped at the cell's own interval.
        null_stamps = cell.interval
        null = null_phis(rule, _with_cell(rule.candidate, "NULL", cell.interval), book,
                         null_vol / math.sqrt(rl._BARS_PER_DAY[cell.interval]), SEEDS[0], cell.interval)
    med_phi = {k: statistics.median(v) for k, v in phis.items()}
    excess = rb.excess_overlap(med_phi, null)
    known = {k: v for k, v in excess.items() if v is not None}
    nearest = max(known, key=known.get) if known else None
    verdict = rb.r2_breadth(deltas_in, fam)
    same_bet = [rows[x].get("phi_with_its_own_daily_form") for x in rows
                if rows[x].get("phi_with_its_own_daily_form") is not None]
    return {"family": fam, "market": cell.market, "interval": cell.interval, "as_of": as_of,
            "book": book, "instruments": rows, "causal": causal_total,
            "median_trades_per_year": round(statistics.median(trades), 2) if trades else 0.0,
            "median_cost_sharpe": round(statistics.median(cost), 3) if cost else None,
            "median_phi": {k: round(v, 3) for k, v in med_phi.items()},
            "null_phi": {k: round(v, 3) for k, v in null.items()}, "null_stamps": null_stamps,
            "max_excess_phi": round(known[nearest], 3) if nearest else None, "nearest": nearest,
            "median_phi_with_its_own_daily_form": round(statistics.median(same_bet), 3) if same_bet else None,
            "breadth": verdict.as_dict(),
            "with_trades_on": held_on, "needs_range": rule.needs_range}


def read_verdict(rec: dict, door_clears=None) -> Tuple[str, str]:
    if rec.get("book") and rec.get("max_excess_phi") is None:
        # CL-912: `rule_bench.verdict` skips the duplicate door on a None, which is right for an empty book and
        # was a silent pass for a rule whose overlap could not be measured. An unread door is not a cleared one.
        raise rb.BenchMisuse(f"{rec['family']} on {rec['market']} {rec['interval']}: the duplicate door was "
                             f"not read (no excess phi against a book of {len(rec['book'])})")
    same = rec.get("median_phi_with_its_own_daily_form")
    if same is not None and same >= SUBDAY_SAME_BET_PHI and rec["causal"]["moved"] == 0:
        return rb.REFUSE_DUPLICATE, (f"its end-of-day position reads phi {same:.2f} with its own daily form, "
                                     f"at or above {SUBDAY_SAME_BET_PHI}: another look at the daily bet")
    return rb.verdict(rb.BenchReading(
        family=rec["family"], causal_moved=rec["causal"]["moved"], causal_checked=rec["causal"]["checked"],
        median_trades_per_year=rec["median_trades_per_year"], max_excess_phi=rec["max_excess_phi"],
        nearest=rec["nearest"], median_cost_sharpe=rec["median_cost_sharpe"],
        breadth_state=rec["breadth"]["state"], breadth_delta=rec["breadth"]["median_delta"],
        door_clears=True if door_clears is None else door_clears))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    import scripts.run_specifications as rs
    from adaptive_apex.governance import gate_report
    if a.only and "seasonality" in a.only:      # CL-576: an existing family read through the same doors
        rl.CANDIDATES["seasonality"] = rl.Rule(
            rs.r_seasonality, tuple(rs.GRIDS["seasonality"][0]), dict(rs.GRIDS["seasonality"][1]),
            "seasonality", "calendar", ("crypto", "fx"), ("1d",), False)
    for fam, rule in rl.CANDIDATES.items():
        rs.SINGLE.setdefault(fam, rule.fn)
        rs.GRIDS.setdefault(fam, ([dict(g) for g in rule.grid], dict(rule.candidate)))
    out = os.path.join(REPO, a.out)
    os.makedirs(out, exist_ok=True)
    cells: Dict[tuple, Cell] = {}
    daily: Dict[str, Dict[str, Dict[str, int]]] = {}
    admitted: Dict[tuple, List[str]] = {}
    for fam, rule in rl.CANDIDATES.items():
        if a.only and fam not in a.only:
            continue
        for market in rule.markets:
            for interval in rule.intervals:
                if rule.needs_range and market == "equity" and interval != "1d":
                    continue                # R-CL571-1 clause 5: intraday equity bars carry no range read
                key = (market, interval)
                path = os.path.join(out, f"{fam}__{market}__{interval}.json")
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as fh:
                        rec = json.load(fh)
                    print("HAVE", fam, market, interval, rec.get("verdict"), flush=True)
                    if rec.get("verdict") == rb.ADMIT:
                        admitted.setdefault(key, []).append(fam)
                    continue
                if key not in cells:
                    cells[key] = Cell(market, interval)
                cell = cells[key]
                if not cell.series:
                    print("NO SERIES", fam, market, interval, flush=True)
                    continue
                rec = bench_family(fam, cell, admitted.get(key, []), a.as_of,
                                   daily.get(fam, {}).get(market) if interval != "1d" else None)
                if interval == "1d":
                    fam_daily = {}
                    for sym, s in cell.series.items():
                        p = _with_cell(rule.candidate, sym, "1d")
                        fam_daily[sym] = day_end_path(s, rb.positions(rule.fn, s, p, warmup=rs.WARMUP), rs.WARMUP)
                    daily.setdefault(fam, {})[market] = fam_daily
                state, why = read_verdict(rec)
                rec["verdict"], rec["reason"] = state, why
                if state == rb.ADMIT:
                    admitted.setdefault(key, []).append(fam)
                gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True, default=str), path)
                print(fam, market, interval, state, "|", why, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
