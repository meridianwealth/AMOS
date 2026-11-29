"""Measure market impact per instrument and size, WITHOUT placing an
order — 2026-09-22 (ledger addendum 331).

For every instrument the estate holds it reports, at a ruled size grid:
  * WALK THE BOOK, the exact cost against live resting depth, wherever a
    free or subscribed depth feed exists (Kraken's public book today; an
    equity depth subscription would extend it);
  * THE SQUARE-ROOT LAW at the instrument's own measured volume and
    volatility, flagged when the participation is below the law's
    validated domain (where it is an upper bound, not an estimate);
  * AMIHUD's return-per-dollar from the daily cache;
  * and the CAPACITY: the size at which walking the book costs the ruled
    impact budget.
A method with no input says ABSENT. Nothing is ever reported as zero
because it was not measured.

Usage:
  python scripts/impact_measure.py --on 2026-09-22
  python scripts/impact_measure.py --on 2026-09-22 --pair BTC-USD.CC=BTC-USD --equity AMD.US
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution.impact_estimate import (            # noqa: E402
    ImpactMisuse, amihud_illiquidity, amihud_impact_bps, daily_notional,
    kraken_depth, sample_impact, sqrt_law_impact_bps, walk_the_book)

#: The size grid, USD. A priori, UNRULED: it spans the pilot to the
#: institutional so the SHAPE of impact against size is visible.
SIZES = (33.0, 1_000.0, 5_000.0, 25_000.0, 100_000.0, 500_000.0)
#: The impact budget capacity is solved against, bps. A priori, UNRULED.
CAPACITY_BUDGET_BPS = 5.0
OUT = os.path.join(REPO, "data", "health", "impact_measurements.jsonl")


def series_stats(instrument: str, window: int = 250) -> dict:
    safe = instrument.replace("/", "-").replace(".", "_")
    p = os.path.join(REPO, "data", "cache", f"{safe}_ohlcv.csv")
    if not os.path.exists(p):
        return {"absent": f"no ohlcv cache for {instrument}"}
    rows = list(csv.DictReader(open(p, encoding="utf-8")))[-(window + 1):]
    dv, rets, prev = [], [], None
    unit_error = None
    for r in rows:
        try:
            c, v = float(r["close"]), float(r["volume"])
        except (KeyError, ValueError):
            continue
        if c > 0 and v > 0:
            try:
                dv.append(daily_notional(c, v, instrument=instrument))
            except ImpactMisuse as exc:
                unit_error = str(exc)
                break
        if prev and prev > 0 and c > 0:
            rets.append(c / prev - 1.0)
        prev = c
    if unit_error:
        return {"absent": unit_error}
    if not dv or len(rets) < 20:
        return {"absent": f"{instrument}: no volume or too few returns in the cache"}
    out = {"daily_volume_notional_median": statistics.median(dv),
           "daily_vol": statistics.pstdev(rets), "bars": len(rets),
           "last_close": prev}
    try:
        out["amihud"] = amihud_illiquidity(rows, window=window)
    except ImpactMisuse as exc:
        out["amihud"] = {"absent": str(exc)}
    return out


def capacity_usd(book: dict, budget_bps: float) -> dict:
    """The largest order whose walk costs at most `budget_bps`, bisected
    on the visible book. If the whole book is cheaper than the budget,
    the answer is the book's own depth and it says so."""
    total = sum(p * q for p, q in book["asks"])
    lo, hi = 1.0, total
    try:
        whole = walk_the_book(book["asks"], total * 0.999, mid=book["mid"])
        if whole["impact_vs_mid_bps"] <= budget_bps:
            return {"usd": total, "limited_by": "visible depth, not the budget",
                    "impact_at_full_depth_bps": whole["impact_vs_mid_bps"]}
    except ImpactMisuse:
        pass
    for _ in range(50):
        mid_n = (lo + hi) / 2
        try:
            w = walk_the_book(book["asks"], mid_n, mid=book["mid"])
            cost = w["impact_vs_mid_bps"] if w["fully_filled_by_visible_book"] else 1e9
        except ImpactMisuse:
            cost = 1e9
        if cost <= budget_bps:
            lo = mid_n
        else:
            hi = mid_n
    return {"usd": lo, "limited_by": f"the {budget_bps} bps budget",
            "visible_depth_usd": total}


def measure(*, on: str, pairs: dict, equities: list, sizes=SIZES) -> list:
    rows = []
    for instrument, pair in pairs.items():
        try:
            book = kraken_depth(pair)
        except Exception as exc:                # noqa: BLE001 — a venue outage is a row
            rows.append({"run_on": on, "instrument": instrument, "venue": "kraken",
                         "book": {"absent": f"{type(exc).__name__}: {str(exc)[:120]}"}})
            continue
        stats = series_stats(instrument)
        profile = []
        for n in sizes:
            try:
                w = walk_the_book(book["asks"], n, mid=book["mid"])
            except ImpactMisuse as exc:
                w = {"absent": str(exc)}
            entry = {"notional_usd": n, "walk_the_book": w}
            if "daily_vol" in stats:
                entry["sqrt_law"] = sqrt_law_impact_bps(
                    notional=n,
                    daily_volume_notional=stats["daily_volume_notional_median"],
                    daily_vol=stats["daily_vol"])
                if isinstance(w, dict) and "impact_vs_mid_bps" in w and w["impact_vs_mid_bps"] > 0:
                    entry["law_over_book_ratio"] = round(
                        entry["sqrt_law"]["impact_bps"] / w["impact_vs_mid_bps"], 2)
            if isinstance(stats.get("amihud"), dict) and "illiq" in stats["amihud"]:
                entry["amihud_bps"] = amihud_impact_bps(stats["amihud"]["illiq"], n)
            profile.append(entry)
        rows.append({"run_on": on, "instrument": instrument, "venue": "kraken",
                     "mid": book["mid"], "spread_bps": book["spread_bps"],
                     "top_of_book_usd": book["asks"][0][0] * book["asks"][0][1],
                     "visible_depth_usd": sum(p * q for p, q in book["asks"]),
                     "levels": book["levels"], "series": {k: v for k, v in stats.items()
                                                          if k != "amihud"},
                     "capacity": capacity_usd(book, CAPACITY_BUDGET_BPS),
                     "profile": profile,
                     "basis": "walk-the-book against Kraken's public order book; no order placed"})
    for instrument in equities:
        stats = series_stats(instrument)
        if "absent" in stats:
            rows.append({"run_on": on, "instrument": instrument, "venue": "ibkr",
                         "series": stats, "profile": [],
                         "basis": "no ohlcv cache: nothing measured, nothing assumed"})
            continue
        profile = []
        for n in sizes:
            entry = {"notional_usd": n,
                     "walk_the_book": {"absent": "no equity depth feed: a depth "
                                                 "subscription would make this exact"},
                     "sqrt_law": sqrt_law_impact_bps(
                         notional=n,
                         daily_volume_notional=stats["daily_volume_notional_median"],
                         daily_vol=stats["daily_vol"])}
            if isinstance(stats.get("amihud"), dict) and "illiq" in stats["amihud"]:
                entry["amihud_bps"] = amihud_impact_bps(stats["amihud"]["illiq"], n)
                if entry["amihud_bps"] > 0:
                    entry["law_over_amihud_ratio"] = round(
                        entry["sqrt_law"]["impact_bps"] / entry["amihud_bps"], 1)
            profile.append(entry)
        rows.append({"run_on": on, "instrument": instrument, "venue": "ibkr",
                     "series": {k: v for k, v in stats.items() if k != "amihud"},
                     "amihud": stats.get("amihud"),
                     "capacity": {"absent": "capacity needs depth; the square-root law "
                                            "gives a bound, not a book"},
                     "profile": profile,
                     "basis": "ESTIMATES only (square-root law and Amihud): no depth feed "
                              "for this venue, so no book to walk"})
    return rows



def report_row(r: dict) -> bool:
    """Print one measured row. Returns whether it carried a profile.

    `G30 HC-IMPACT-ABSENT-CRASH` (2026-10-01, addendum 468). **An absence is
    REPORTED, never raised.** `measure()` records a venue outage as a row by
    design — *"a venue outage is a row"* — and such a row has a `book.absent`
    reason and no `profile`. This used to be inline in `main()`, which did
    `for e in r["profile"]` unconditionally and raised `KeyError: 'profile'`
    AFTER the rows had already been written: the data landed and the operator
    saw a traceback.

    **The declared reason is printed rather than a generic "no data"**, because
    the two absences a reader must tell apart look identical otherwise — a
    venue outage, and a mapping defect of the kind addendum 433 found when XRP
    fell through to an unregistered `XRPUSD`. The reason names which.

    Extracted so the reporting path is testable without a live book; it was
    previously reachable only by running against Kraken.
    """
    head = f"{r['instrument']:12s} {r['venue']:7s}"
    absent = r.get("book", {}).get("absent") if isinstance(
        r.get("book"), dict) else None
    if absent:
        print(f"{head} NO BOOK, nothing measured: {absent}")
        return False
    if "mid" in r:
        print(f"{head} mid {r['mid']:,.2f} spread {r['spread_bps']:.4f} bps, "
              f"top of book USD {r['top_of_book_usd']:,.0f}, visible depth USD "
              f"{r['visible_depth_usd']:,.0f}, capacity at {CAPACITY_BUDGET_BPS} bps "
              f"USD {r['capacity'].get('usd', float('nan')):,.0f}")
    else:
        print(f"{head} estimates only (no depth feed)")
    profile = r.get("profile")
    if not profile:
        print(f"    no profile on this row and no declared absence — the row is "
              f"on disk and this is a SHAPE nobody anticipated, not a measurement")
        return False
    for e in profile:
        w = e["walk_the_book"]
        book = (f"{w['impact_vs_mid_bps']:7.3f}" if "impact_vs_mid_bps" in w else "  absent")
        law = e.get("sqrt_law", {})
        flag = "" if law.get("within_validated_domain") else "*"
        print(f"    USD {e['notional_usd']:>9,.0f}  book {book} bps   "
              f"law {law.get('impact_bps', float('nan')):7.2f}{flag} bps   "
              f"amihud {e.get('amihud_bps', float('nan')):6.2f} bps")
    return True

def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    ap.add_argument("--pair", action="append", help="INSTRUMENT=KRAKENPAIR")
    ap.add_argument("--equity", action="append")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--samples", type=int, default=8,
                    help="book reads per pair: one read is a snapshot, not a measurement")
    ap.add_argument("--interval-s", type=float, default=4.0)
    args = ap.parse_args(argv)
    # the estate's own symbol on both sides: the depth adapter owns the
    # venue pair mapping and refuses an unregistered symbol (addendum 332)
    pairs = {}
    for item in (args.pair or ["BTC-USD.CC=BTC-USD"]):
        inst, _, sym = item.partition("=")
        pairs[inst] = sym or "BTC-USD"
    equities = args.equity or ["AMD.US", "CHRW.US", "ATEYY.US", "AIQUY.US"]
    rows = measure(on=args.on, pairs=pairs, equities=equities)
    for inst, pair in pairs.items():
        try:
            s = sample_impact(symbol=pair, notionals=list(SIZES),
                              samples=args.samples, interval_s=args.interval_s)
        except Exception as exc:                # noqa: BLE001
            s = {"absent": f"{type(exc).__name__}: {str(exc)[:120]}"}
        for r in rows:
            if r["instrument"] == inst:
                r["sampled"] = s
        print(f"{inst} sampled {s.get('successful', 0)}/{args.samples} reads:")
        for n, st in (s.get("impact_bps_by_notional") or {}).items():
            if "median" in st:
                print(f"    USD {float(n):>9,.0f}  median {st['median']:7.3f} bps  "
                      f"p90 {st['p90']:7.3f}  min {st['min']:7.3f}  max {st['max']:7.3f}  "
                      f"range {st['max_over_min']}x")
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(args.out, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True, default=str) + "\n")
    measured = sum(report_row(r) for r in rows)
    if measured != len(rows):
        print(f"{len(rows) - measured} of {len(rows)} row(s) carry no profile — "
              "the reason is printed against each, and the row is on disk")
    print("* participation below the square-root law's validated domain: an upper bound")
    print(f"{len(rows)} row(s) appended to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
