"""CL-779 / G39 (CP-PRICEABLE-SPAN), step 1: the priced span beside the available span, measured.

Read-only. Writes nothing. Run: py -3.14 research/measure_cl779_priced_span.py [--root LIVE] [--since YYYY-MM-DD]

What it reads:
  * the registry, `build_default_registry()`: every schedule's key and effective range;
  * the creation loop's judged rows (`data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl`,
    `bg_pending.jsonl`) judged on or after --since: the series each judgement stood on
    (`data.consumed.first/last/bars`) and the cost it was charged (`cost.source`, `cost.round_trip_bps`);
  * `data/BTCUSDT_1d_full.csv`, the BTC history G39 names.

What it reports, per judged row:
  * registered key: does ANY schedule exist for this instrument (the registry's own `instrument_id`)?
  * priced span: the part of the series on or after the instrument's earliest `effective_from`.
    Bars are not dated one by one in the row, so the priced share is the CALENDAR share of
    [first, last] at or after that date - an approximation, stated.
No clock: --since is a parameter; no randomness.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402

LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"


def _d(s):
    return dt.date.fromisoformat(str(s)[:10])


def registry_coverage():
    reg = build_default_registry()
    rows = reg._rows()
    earliest = {}
    for s in rows:
        k = s.instrument_id
        if k not in earliest or s.effective_from < earliest[k]:
            earliest[k] = s.effective_from
    return rows, earliest


def judged_rows(root, since):
    out = []
    for name in ("bg_failures.jsonl", "bg_passes.jsonl", "bg_pending.jsonl"):
        p = os.path.join(root, "data", "loop_state", name)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip().strip("\x00")
                if not line or '"cost"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                # judged_on exists from F176 / CL-697 on; older rows carry only run_on
                if str(r.get("judged_on") or r.get("run_on") or "")[:10] < since:
                    continue
                r["_file"] = name
                out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=LIVE)
    ap.add_argument("--since", default="2026-11-01")
    a = ap.parse_args()

    rows, earliest = registry_coverage()
    print(f"REGISTRY: {len(rows)} schedules, {len(earliest)} instruments; "
          f"min effective_from {min(s.effective_from for s in rows)}; "
          f"max effective_from {max(s.effective_from for s in rows)}")
    by_month = Counter(str(v)[:7] for v in earliest.values())
    print("  earliest effective_from per instrument, by month:", dict(sorted(by_month.items())))

    btc = os.path.join(a.root, "data", "BTCUSDT_1d_full.csv")
    if os.path.exists(btc):
        with open(btc, encoding="utf-8") as fh:
            raw = [r[0] for r in csv.reader(fh) if r and r[0][:1].isdigit()]
        # the file's first column is epoch seconds (measured), or an ISO date
        dates = [(dt.datetime.fromtimestamp(int(float(x)), dt.timezone.utc).date().isoformat()
                  if x.replace(".", "").isdigit() and len(x) >= 9 else x[:10]) for x in raw]
        cut = str(earliest.get("BTC-USD"))
        pre = sum(1 for d in dates if d < cut)
        print(f"BTC history {btc}: {len(dates)} bars {dates[0]}..{dates[-1]}; "
              f"before BTC-USD's earliest schedule {cut}: {pre} ({pre/len(dates):.1%})")

    jr = judged_rows(a.root, a.since)
    print(f"\nJUDGED ROWS judged_on >= {a.since}: {len(jr)}")
    src = Counter((r.get("cost") or {}).get("source") for r in jr)
    print("  cost.source:", dict(src))
    shares, years_total, years_priced = [], [], []
    per_src = defaultdict(list)
    reg_inst = 0
    for r in jr:
        c = ((r.get("data") or {}).get("consumed") or {})
        if not c.get("first") or not c.get("last"):
            continue
        f, l = _d(c["first"]), _d(c["last"])
        span = max((l - f).days, 1)
        e = earliest.get(r.get("instrument"))
        if e is not None:
            reg_inst += 1
            priced = max((l - max(f, e)).days, 0) if l >= e else 0
        else:
            priced = 0
        share = priced / span
        shares.append(share)
        years_total.append(span / 365.25)
        years_priced.append(priced / 365.25)
        per_src[(r.get("cost") or {}).get("source")].append(share)
    if shares:
        print(f"  rows with a series span: {len(shares)}; instrument has ANY schedule: {reg_inst}")
        print(f"  series span, years: median {statistics.median(years_total):.1f}, "
              f"min {min(years_total):.1f}, max {max(years_total):.1f}")
        print(f"  priced span, years: median {statistics.median(years_priced):.2f}, "
              f"max {max(years_priced):.2f}")
        print(f"  priced share of the series: median {statistics.median(shares):.2%}, "
              f"mean {statistics.mean(shares):.2%}, max {max(shares):.2%}; "
              f"rows with share >= 10%: {sum(1 for s in shares if s >= 0.10)}")
        for k, v in sorted(per_src.items(), key=lambda kv: str(kv[0])):
            print(f"    source {k}: n={len(v)}, median priced share {statistics.median(v):.2%}")
    passes = [r for r in jr if r["_file"] != "bg_failures.jsonl"]
    print(f"  of which pass/pending rows: {len(passes)}")


def era_spreads(root):
    """Part B: does the cost the backward-applied figure stands in for move across the unpriced span?

    The spread leg only (fees are not in any price file). BTC: EDGE (Ardia, Guidotti & Kroencke 2024)
    per calendar year on the daily OHLC of data/BTCUSDT_1d_full.csv. Ten long-history US large caps:
    Roll (1984) per calendar year on the cached ADJUSTED close (the caches carry close only), with the
    years where the serial covariance is non-negative counted as NOT IDENTIFIED rather than read as zero.
    Both through adaptive_apex/execution/spread_estimate.py, the estate's one implementation."""
    from adaptive_apex.execution.spread_estimate import edge_spread_bps, roll_spread_bps
    out = {}
    btc = os.path.join(root, "data", "BTCUSDT_1d_full.csv")
    by = defaultdict(lambda: ([], [], [], []))
    with open(btc, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            y = dt.datetime.fromtimestamp(int(float(r["ts"])), dt.timezone.utc).year
            for i, k in enumerate(("open", "high", "low", "close")):
                by[y][i].append(float(r[k]))
    print("\nPART B - BTC EDGE spread by year (bps of price, full spread):")
    for y in sorted(by):
        o, h, l, c = by[y]
        if len(o) >= 30:
            bps, n = edge_spread_bps(o, h, l, c)
            out[("BTC", y)] = bps
            print(f"  {y}: {bps:7.1f} bps over {n} periods")
    names = ["AAPL", "MSFT", "JPM", "XOM", "KO", "PG", "IBM", "GE", "WMT", "JNJ"]
    years = defaultdict(list)
    unident = Counter()
    for s in names:
        p = os.path.join(root, "data", "cache", f"{s}_US_daily.csv")
        if not os.path.exists(p):
            continue
        cy = defaultdict(list)
        with open(p, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    cy[int(r["date"][:4])].append(float(r["value"]))
                except (ValueError, KeyError):
                    continue
        for y, cl in cy.items():
            if len(cl) < 100 or min(cl) <= 0:
                continue
            bps, _n = roll_spread_bps(cl)
            if bps and bps > 0:
                years[y].append(bps)
            else:
                unident[y] += 1
    print("PART B - ten US large caps, Roll spread by year (median of identified names, bps):")
    for y in sorted(years):
        v = years[y]
        print(f"  {y}: median {statistics.median(v):6.1f} bps, identified {len(v)}, not identified {unident[y]}")
        out[("US10", y)] = statistics.median(v)
    return out


if __name__ == "__main__":
    main()
    era_spreads(LIVE if len(sys.argv) < 3 else sys.argv[sys.argv.index("--root") + 1]
                if "--root" in sys.argv else LIVE)
