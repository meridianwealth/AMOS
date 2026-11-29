"""`G20 CP-FX-JUDGE` (2026-10-03): measure the per-pair cost of every TARGETED
fx instrument, so creation stops charging a flat 4.00 bps to all of them.

WHAT THE ROW SAID, AND WHAT THE MEASUREMENT SAYS INSTEAD
=======================================================
The register row reads *"The creation judge charges a FLAT 4.00 bps for fx,
against a registry measuring 24—67"*, and its risk column reads *"it LOWERS
fx cost 4.9x—6.5x, so it ADMITS cells"*. **Those two halves contradict each
other and both are stale.** Measured 2026-10-03:

  * **The intersection is EMPTY.** 28 fx instruments are targeted
    (`config/instrument_universe.yaml`, ten ratified at addendum 137 plus
    eighteen under delegated admissions at addendum 229). The registry prices
    THREE fx crosses — CHFSGD, CHFZAR, MXNZAR — and **not one of them is in
    the targeted universe.** Wiring the judge to the registry for fx would
    have changed nothing for any cell the loop actually runs. This is exactly
    the state `G09` was in on 2026-09-26, and it is why that row waited for a
    measurement rather than a wiring.

  * **"24—67" was v1 and is superseded.** At USD 10,000 the three registered
    crosses now resolve to 9.35 / 5.71 / 10.40 bps round trip, against v1's
    15.91 / 24.77 / 33.65 — the Corwin-Schultz figures were replaced by
    measured ones at `G16`/`G17`/`G18`.

  * **THE ROW NAMES THE WRONG TERM.** The cost block's own notional is
    `cost_coverage.BLOCK_NOTIONAL_USD` = USD 1,000, and at USD 1,000 the
    IBKR fx **flat USD 2.00 per-order minimum** is 20 bps A SIDE. Resolved:

        CHFZAR.FOREX at USD  1,000   commission 40.400  spread 1.309  RT 41.709
        CHFZAR.FOREX at USD 10,000   commission  4.400  spread 1.309  RT  5.709

    against the judge's 4.00 bps. **So the understatement at the block's own
    notional is 10.4x, and 97% of the true cost is the commission minimum,
    not the spread.** The row is a spread row; the binding term is the flat
    fee. Same shape as ISUS #32 and Kraken #37, recorded again here because
    it keeps being the answer.

WHERE THE SPREAD COMES FROM, AND WHY IT IS ROLL-15M
===================================================
The estate's fx caches are CLOSE-ONLY at every frequency (`date,value`), so
EDGE, Corwin-Schultz and Abdi-Ranaldo — all three implemented in
`execution/spread_estimate.py` — cannot run on them at all. **Roll (1984) is
the only estimator this data supports**, which is why `G16` used it for
MXNZAR and why it is used here. Corwin-Schultz at DAILY inputs is refuted for
this purpose on the estate's own record (addendum 425: its noise floor is
about 20 bps on volatile names, so CHFZAR's v1 20.37 was indistinguishable
from the estimator's own noise).

**And Roll's figure is published only where Roll's assumption holds.** Of the
28 targeted pairs, 21 identify and 7 do not — see
`execution/spread_estimate.roll_identification` and
`scripts/mc_roll_identification.py`. The 7 get a row that DECLARES the
condition and carries no spread, so the judge falls back to the per-class
interim with its reason stated rather than to a number read off noise.

WHAT THIS WRITES, AND WHAT IT IS NOT
====================================
Rows appended to `data/health/per_instrument_cost.jsonl` — the same store
`G09`'s crypto measurement writes and `prospecting/cost_coverage.coverage_for`
already reads, consulted ONLY where the registry refuses. **It is a
MEASUREMENT, not a registration**: `cost_coverage` declares a MEASURED row
strictly JUNIOR to a PRICED one, which is the finding (addendum 497) that let
`G09` publish without a governance act. The same applies here. Registering
any of these as dated schedules is a separate, later, ruled act.

Determinism: the measurement date is a required argument; no wall clock is
read on any path. The cost arithmetic is the registry's own
(`cost_registry.fx_cross_ibkr_interim` built into a scratch registry and
resolved), never re-implemented here — R-002.

Usage:
    python scripts/measure_fx_spread_cost.py --measured-on 2026-10-03
    python scripts/measure_fx_spread_cost.py --measured-on 2026-10-03 --dry-run
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml  # noqa: E402

from adaptive_apex.execution import spread_estimate as SE  # noqa: E402
from adaptive_apex.execution.cost_registry import (  # noqa: E402
    CostRegistry, fx_cross_ibkr_interim,
)
from adaptive_apex.prospecting.cost_coverage import (  # noqa: E402
    BLOCK_NOTIONAL_USD,
)
from adaptive_apex.governance.locked_append import open_append

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENUE = "ibkr"
ACCOUNT = "retail_spot"

#: The window the point is measured over: one year back from the series' own
#: newest bar. `G16`'s convention (addendum 441), kept so the two figures are
#: comparable.
POINT_YEARS = 1

#: The band is the WIDER of two dispersion tests, which is `G16`'s own choice
#: and its stated reason: *"a band that understates is the defect this whole
#: row exists to close."* (a) five one-year windows sliding back a quarter
#: each, (b) five stepped back a full year each.
BAND_SLIDE_DAYS = 91
BAND_WINDOWS = 5


def targeted_fx() -> list:
    """Every fx instrument the creation loop targets, from the hand file.

    The hand file is senior everywhere (`config/instrument_universe.yaml`);
    the machine files merge UNDER it, and no fx row has ever come from one.
    """
    path = os.path.join(REPO, "config", "instrument_universe.yaml")
    with open(path, encoding="utf-8") as fh:
        uni = yaml.safe_load(fh)
    return [r["symbol"] for r in (uni.get("forex") or []) if r.get("symbol")]


def _closes(path: str, start: str, end: str) -> list:
    out = []
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            d = row["date"][:10]
            if start <= d <= end:
                try:
                    v = float(row["value"])
                except (KeyError, ValueError):
                    continue
                if v > 0:
                    out.append(v)
    return out


def _cache_path(symbol: str) -> str:
    return os.path.join(REPO, "data", "cache",
                        f"{symbol.replace('.', '_')}_15m.csv")


def _newest_bar(path: str) -> str:
    last = ""
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            last = row["date"]
    return last[:10]


def measure_one(symbol: str, *, measured_on: dt.date) -> dict:
    """One fx pair's row. Never raises on a missing or short series — it
    returns a row that says so, because a dropped pair is indistinguishable
    from a pair that costs nothing."""
    path = _cache_path(symbol)
    row = {"instrument": symbol, "venue": VENUE, "asset_class": "forex",
           "run_on": measured_on.isoformat(), "source": "roll_15m",
           "all_in_round_trip_bps": None, "quoted_spread_width_bps": None,
           "fee_tier": {}, "notional_usd": BLOCK_NOTIONAL_USD}
    if not os.path.exists(path):
        row["reason"] = (f"ABSENT — no cached 15-minute series at "
                         f"{os.path.relpath(path, REPO)}. Not a zero cost.")
        return row

    end_iso = _newest_bar(path)
    if not end_iso:
        row["reason"] = "ABSENT — the cached series carries no dated bar."
        return row
    end = dt.date.fromisoformat(end_iso)
    # The measurement is dated by the DATA's own newest bar, not by the
    # argument: a measurement cannot know more than its series does.
    row["series_newest_bar"] = end_iso
    if end > measured_on:
        row["reason"] = (f"REFUSED — the series' newest bar {end_iso} is after "
                         f"the measurement date {measured_on.isoformat()}; a "
                         "measurement may not read the future.")
        return row

    start = end.replace(year=end.year - POINT_YEARS).isoformat()
    closes = _closes(path, start, end_iso)
    row["bars"] = len(closes)
    row["window"] = [start, end_iso]
    if len(closes) < 1000:
        row["reason"] = (f"ABSENT — only {len(closes)} usable closes in "
                         f"{start}..{end_iso}; too short to estimate.")
        return row

    ident = SE.roll_identification(closes)
    row["roll"] = {"verdict": ident.verdict, "z": round(ident.z, 4),
                   "rho1": round(ident.rho1, 6),
                   "gamma1": ident.gamma1, "se": ident.se,
                   "n_products": ident.n_products,
                   "se_covers": ident.se_covers,
                   "reason": ident.reason}
    if not ident.identified:
        row["reason"] = (f"NO SPREAD FIGURE — Roll's own identifying "
                         f"assumption is {ident.verdict} on this series. "
                         + ident.reason)
        return row

    # --- the band: the wider of two dispersion tests (G16's convention)
    a, b = [], []
    for k in range(BAND_WINDOWS):
        e = end - dt.timedelta(days=BAND_SLIDE_DAYS * k)
        cl = _closes(path, e.replace(year=e.year - POINT_YEARS).isoformat(),
                     e.isoformat())
        if len(cl) >= 1000:
            i2 = SE.roll_identification(cl)
            if i2.identified:
                a.append(i2.spread_bps)
    for k in range(BAND_WINDOWS):
        try:
            e = end.replace(year=end.year - k)
        except ValueError:                      # 29 February
            e = end.replace(year=end.year - k, day=28)
        cl = _closes(path, e.replace(year=e.year - POINT_YEARS).isoformat(),
                     e.isoformat())
        if len(cl) >= 1000:
            i2 = SE.roll_identification(cl)
            if i2.identified:
                b.append(i2.spread_bps)
    sd_a = statistics.stdev(a) if len(a) > 1 else None
    sd_b = statistics.stdev(b) if len(b) > 1 else None
    cands = [x for x in (sd_a, sd_b) if x is not None]
    # An unresolvable band is declared, never floored to zero: the fifth and
    # sixth instances of that shape cost this estate two builds.
    band = max(cands) if cands else None
    row["band"] = {"sd_quarterly_slide": sd_a, "sd_yearly_step": sd_b,
                   "windows_quarterly": a, "windows_yearly": b,
                   "chosen": band,
                   "basis": ("the WIDER of two dispersion tests, G16's "
                             "convention (addendum 441)" if band is not None
                             else "UNRESOLVED — fewer than two windows "
                                  "identified, so no dispersion was OBSERVED. "
                                  "Not zero.")}

    # --- the all-in cost, from the REGISTRY's own arithmetic
    scratch = CostRegistry()
    scratch.register(fx_cross_ibkr_interim(
        symbol, ident.spread_bps,
        effective_from=end, recorded_at=measured_on,
        spread_band_bps=(band or 0.0),
        extra_gaps=(
            "MEASUREMENT, NOT A REGISTRATION: this schedule exists only "
            "inside scripts/measure_fx_spread_cost.py to reuse the registry's "
            "cost arithmetic. cost_coverage declares a MEASURED row strictly "
            "JUNIOR to a PRICED one.",
            "SPREAD is Roll (1984) on 15-minute closes, identified at the 5% "
            "level: " + ident.reason,
        )))
    rt = 0.0
    legs = {}
    for side in ("BUY", "SELL_TO_CLOSE"):
        est = scratch.resolve(instrument_id=symbol, venue_id=VENUE,
                              account_class=ACCOUNT, side=side,
                              size_usd=BLOCK_NOTIONAL_USD,
                              as_of_timestamp=measured_on)
        for name, amt in est.components.items():
            v = getattr(amt, "bps", None)
            if v:
                legs[name] = legs.get(name, 0.0) + float(v)
                rt += float(v)
    row["all_in_round_trip_bps"] = round(rt, 4)
    row["components_bps"] = {k: round(v, 4) for k, v in legs.items()}

    # THE SIZE GRID, and it is the most load-bearing field in this row.
    #
    # `config/system.yaml` says of `placeholder_notional_usd: 1000.0`:
    # *"PLACEHOLDER, and knowingly so... Apex's pipeline computes cost
    # BEFORE anything sizes the position, so there is no real notional to
    # hand it at that point. Sizing-before-cost is a genuine architectural
    # gap Milestone 4 surfaces and does not solve"* — and then, exactly:
    # *"It becomes load-bearing the moment a schedule with a flat fee or an
    # impact term is registered."*
    #
    # **THIS MEASUREMENT IS THAT MOMENT.** IBKR fx is a flat-fee schedule and
    # at USD 1,000 the flat USD 2.00 per-order minimum is 20 bps A SIDE, so
    # 97% of the published figure is the placeholder, not the instrument. The
    # grid is written so no reader can take the point for a property of the
    # pair: the SAME pair costs about 42 bps at USD 1,000 and about 2 bps at
    # USD 100,000.
    grid = {}
    for size in (1_000.0, 10_000.0, 100_000.0, 1_000_000.0):
        g = 0.0
        for side in ("BUY", "SELL_TO_CLOSE"):
            est = scratch.resolve(instrument_id=symbol, venue_id=VENUE,
                                  account_class=ACCOUNT, side=side,
                                  size_usd=size, as_of_timestamp=measured_on)
            for _n, amt in est.components.items():
                v = getattr(amt, "bps", None)
                if v:
                    g += float(v)
        grid[f"{int(size)}"] = round(g, 4)
    row["round_trip_bps_by_notional"] = grid
    row["notional_is_a_placeholder"] = {
        "notional_usd": BLOCK_NOTIONAL_USD,
        "source": "config/system.yaml placeholder_notional_usd",
        "declared": ("PLACEHOLDER, and knowingly so — sizing-before-cost is a "
                     "declared architectural gap. system.yaml states this "
                     "value becomes load-bearing the moment a flat-fee "
                     "schedule is registered; IBKR fx is one."),
        "flat_fee_share_of_point": (
            round(grid["1000"] and
                  (grid["1000"] - grid["1000000"]) / grid["1000"], 4)),
    }
    row["spread_bps"] = round(ident.spread_bps, 4)
    row["spread_se_bps"] = round(ident.spread_se_bps, 4)
    # `quoted_spread_width_bps` is the field `coverage_for` reads as the
    # dispersion R6's NOT SURE verdict needs. It is None where none was
    # OBSERVED, which is what `band_from_block` requires to refuse the
    # question rather than answer it with a zero width.
    row["quoted_spread_width_bps"] = (round(band, 4) if band is not None
                                      else None)
    row["reason"] = (
        f"MEASURED — all-in round trip {rt:.2f} bps at USD "
        f"{BLOCK_NOTIONAL_USD:,.0f}: "
        + ", ".join(f"{k} {v:.2f}" for k, v in sorted(legs.items()))
        + ". INTERIM and UNMEASURED by evidence grade: the commission is "
          "IBKR's published tier (primary source, cost_registry's own "
          "constants) and the spread is DERIVED FROM DATA by Roll-15m on the "
          "estate's own cache; no live IBKR fx fill exists for this pair.")
    return row


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--measured-on", required=True,
                    help="the measurement date; no wall clock is read")
    ap.add_argument("--dry-run", action="store_true",
                    help="measure and print, write nothing")
    ap.add_argument("--store", default=None)
    a = ap.parse_args()
    on = dt.date.fromisoformat(a.measured_on)
    store = a.store or os.path.join(REPO, "data", "health",
                                    "per_instrument_cost.jsonl")

    syms = targeted_fx()
    print(f"TARGETED fx instruments: {len(syms)}  "
          f"(config/instrument_universe.yaml, hand file)")
    print(f"measurement date {on.isoformat()}, block notional USD "
          f"{BLOCK_NOTIONAL_USD:,.0f}")
    print()
    rows = [measure_one(s, measured_on=on) for s in syms]

    print(f"{'instrument':16s} {'verdict':13s} {'spread':>8s} {'band':>7s} "
          f"{'all-in RT':>10s}  vs 4.00 const")
    priced = 0
    for r in rows:
        v = (r.get("roll") or {}).get("verdict", "NO SERIES")
        if r["all_in_round_trip_bps"] is not None:
            priced += 1
            mult = r["all_in_round_trip_bps"] / 4.0
            bd = r["quoted_spread_width_bps"]
            print(f"{r['instrument']:16s} {v:13s} "
                  f"{r['spread_bps']:8.3f} "
                  f"{(f'{bd:7.3f}' if bd is not None else '      -')} "
                  f"{r['all_in_round_trip_bps']:10.2f}  {mult:7.2f}x")
        else:
            print(f"{r['instrument']:16s} {v:13s} "
                  f"{'-':>8s} {'-':>7s} {'ABSENT':>10s}  "
                  f"falls back to the class interim, reason stated")

    print()
    print(f"PRICED {priced} of {len(rows)}; "
          f"{len(rows) - priced} declare the condition and carry no figure")
    if priced:
        vals = [r["all_in_round_trip_bps"] for r in rows
                if r["all_in_round_trip_bps"] is not None]
        print(f"all-in round trip at USD {BLOCK_NOTIONAL_USD:,.0f}: "
              f"min {min(vals):.2f}  median {statistics.median(vals):.2f}  "
              f"max {max(vals):.2f} bps")
        print(f"the creation judge's CLASS_COST['forex'] charges 4.00 bps — "
              f"every measured pair is "
              f"{min(vals)/4.0:.1f}x to {max(vals)/4.0:.1f}x dearer")
        print()
        print("AND THE POINT IS MOSTLY THE NOTIONAL, NOT THE PAIR. The same "
              "pairs, by notional (round trip bps):")
        grids = [r["round_trip_bps_by_notional"] for r in rows
                 if r.get("round_trip_bps_by_notional")]
        for key in ("1000", "10000", "100000", "1000000"):
            g = sorted(x[key] for x in grids)
            print(f"   USD {int(key):>9,}   min {g[0]:7.2f}   median "
                  f"{statistics.median(g):7.2f}   max {g[-1]:7.2f}")
        print("   The block is published at USD "
              f"{BLOCK_NOTIONAL_USD:,.0f}, which config/system.yaml calls a "
              "PLACEHOLDER and predicted would become load-bearing the "
              "moment a flat-fee schedule was registered. It has.")
        print("   SURFACED, NOT RESOLVED: which notional fx should be judged "
              "at is an operator call. The stated default — the placeholder "
              "— is what this writes and what the judge will read.")
        widths = sum(1 for r in rows
                     if r.get("quoted_spread_width_bps") is not None)
        print(f"{widths} of {priced} resolved a dispersion width, so that many "
              "can answer R6's *is the edge inside its own cost band*")

    if a.dry_run:
        print("\n--dry-run: nothing written")
        return 0
    os.makedirs(os.path.dirname(store), exist_ok=True)
    with open_append(store, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    print(f"\nappended {len(rows)} row(s) to "
          f"{os.path.relpath(store, REPO)} (append-only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
