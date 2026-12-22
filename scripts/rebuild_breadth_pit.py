"""Rebuild S&P 500 breadth three ways and measure whether membership matters.

**THE QUESTION THIS ANSWERS.** `sp500_breadth_daily.csv` is built from today's
503 constituents applied backwards — its own README calls that *"a
survivorship-bias-style approximation, not a measurement"*. 222 companies that
were in the index during 2015-2026 are absent from it entirely.

That bias is DIRECTIONAL: names leave the index for underperforming, so
dropping them inflates the advance/decline ratio. But breadth is a RATIO over
~490 names, and the residual disagreement between two reconstructions is NOT
directional — it is rename drift and change-log gaps. Non-directional error
largely cancels in a ratio.

So the membership argument cannot be settled by comparing membership lists. It
is settled by computing the RATIO under each definition and seeing whether the
signal moves. That is what this does.

THREE DEFINITIONS, ONE SERIES EACH
===================================
  current  — today's roster applied backwards. Reproduces the existing file.
  wiki     — reconstructed from Wikipedia's roster + dated change log.
  hanshof  — an independently maintained constituent history.

**The delisted names are the whole point.** Fetching them needs
`expect_delisting=True`, because the adapter's truncation guard correctly
refuses a short series and cannot tell a page cap from an acquisition.

DETERMINISM
===========
No clock. Prices cache to disk, so a re-run over one cache gives one answer.

Usage:
    python scripts/rebuild_breadth_pit.py --fetch      # populate the cache
    python scripts/rebuild_breadth_pit.py --compare    # measure
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import pathlib
import statistics as st
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import adaptive_apex.data_vendors.index_membership as im  # noqa: E402
from adaptive_apex.data_vendors import verification_gate as vg  # noqa: E402

CACHE = REPO_ROOT / "artifacts" / "breadth_pit_cache"
WIKI_CACHE = REPO_ROOT / "artifacts" / "breadth_pit_cache" / "_wikitext"


def _cached_opener(page: str) -> str:
    """Read the change log and roster from disk, fetching once.

    **Wikipedia rate-limits, and a rebuild that refetches on every invocation
    both annoys the publisher and makes two runs of the same script capable
    of disagreeing.** The cache makes the membership input as fixed as the
    price cache beside it. Delete the directory to refresh deliberately.
    """
    WIKI_CACHE.mkdir(parents=True, exist_ok=True)
    path = WIKI_CACHE / (page.replace("/", "_").replace("&", "and") + ".wikitext")
    if path.exists():
        return path.read_text(encoding="utf-8")
    text = im._wikitext(page)          # the module's own live fetch
    path.write_text(text, encoding="utf-8")
    return text


def membership():
    return im.load(_cached_opener)


#: **THE WINDOW STARTS AT THE MEMBERSHIP HORIZON, NOT AT A ROUND NUMBER.**
#: It ran from 2015 until 2026-08-24 for no reason beyond the ISUS file
#: happening to start there, and that discarded four VIX>40 crisis episodes —
#: including August 2011 — from every strategy conditioned on stress. The
#: reconstruction reaches 2011-01-01 (`SP500Membership.horizon`), so the
#: series does too. Prices start a year earlier so a 200-day moving average
#: is defined on the horizon's first day rather than 200 days after it.
#:
#: The GFC stays out of reach and that is a real limit, not an oversight:
#: Wikipedia's change log is too sparse before 2011 to reconstruct membership,
#: so a breadth figure for 2008 would be today's roster applied backwards —
#: the bias this whole file exists to remove.
PRICE_START = dt.date(2010, 1, 1)
START, END = dt.date(2011, 1, 1), dt.date(2026, 8, 21)
XREF = REPO_ROOT / "artifacts" / "_xref_hanshof.json"


def _env():
    for line in (REPO_ROOT / ".env").read_text(
            encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, _, v = line.partition("=")
            import os
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def adapter():
    """F355 / CL-1481: the logged record (`verification_gate.production_registry`), not a second copy of
    it made here, and the per-scope gate: these are the aux breadth reads, scoped `aux` as
    `aux_feeds._eodhd` and `breadth_pit_feed` scope them, so an ENFORCED aux refuses them too."""
    _env()
    return vg.script_adapter(None, vg.AUX)


def universe(m):
    """Every ticker any definition ever needs: today's roster plus everything
    that left during the window. The departed names ARE the correction."""
    current = set(m._current)
    gone = set(m.departures_between(str(START), str(END)))
    return sorted(current | gone), current, gone


def fetch_all():
    CACHE.mkdir(parents=True, exist_ok=True)
    m = membership()
    tickers, current, gone = universe(m)
    print(f"universe: {len(tickers)} tickers "
          f"({len(current)} current, {len(gone)} departed)")
    ad = adapter()
    ok = empty = failed = 0
    for i, t in enumerate(tickers, 1):
        path = CACHE / f"{t.replace('.', '_')}.json"
        if path.exists():
            # **A CACHED SERIES THAT STARTS TOO LATE IS A CACHE MISS.** The
            # window moved back to the membership horizon; a bare exists()
            # check would keep serving the old short series and the extra
            # years would silently never arrive.
            try:
                have = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                have = {}
            if have and "__error__" not in have and min(have) <= str(
                    PRICE_START + dt.timedelta(days=25)):
                ok += 1
                continue
        try:
            bars = ad.fetch_ohlcv(t, PRICE_START, END, expect_delisting=True)
            path.write_text(json.dumps(
                {str(b.date): b.adjusted_close for b in bars}), encoding="utf-8")
            if bars:
                ok += 1
            else:
                empty += 1
        except Exception as exc:            # recorded, never silently skipped
            path.write_text(json.dumps({"__error__": type(exc).__name__}),
                            encoding="utf-8")
            failed += 1
        if i % 50 == 0:
            print(f"  {i}/{len(tickers)}  ok={ok} empty={empty} failed={failed}",
                  flush=True)
    print(f"done: ok={ok} empty={empty} failed={failed}")


def load_prices():
    prices = {}
    for path in CACHE.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "__error__" in data:
            continue
        if data:
            prices[path.stem.replace("_", ".")] = data
    return prices


def breadth(prices, member_fn, dates):
    """advances/(advances+declines) per date, over that date's members."""
    out = {}
    for d, prev in zip(dates[1:], dates[:-1]):
        members = member_fn(d)
        adv = dec = 0
        for t in members:
            series = prices.get(t)
            if not series:
                continue
            a, b = series.get(d), series.get(prev)
            if a is None or b is None or b <= 0:
                continue
            if a > b:
                adv += 1
            elif a < b:
                dec += 1
        if adv + dec >= 50:
            out[d] = adv / (adv + dec)
    return out


def compare():
    prices = load_prices()
    print(f"cached price series: {len(prices)}")
    m = membership()
    _, current, _ = universe(m)

    xref = json.loads(XREF.read_text(encoding="utf-8"))
    hanshof_2015 = set(xref["2015"][1])

    dates = sorted({d for s in prices.values() for d in s})
    dates = [d for d in dates if str(START) <= d <= str(END)]
    print(f"trading days: {len(dates)}  {dates[0]} -> {dates[-1]}")

    series = {
        "current (biased)": breadth(prices, lambda d: current, dates),
        "wiki PIT": breadth(prices, lambda d: m.members_on(d), dates),
        "hanshof 2015 snap": breadth(prices, lambda d: hanshof_2015, dates),
    }

    common = sorted(set.intersection(*(set(s) for s in series.values())))
    print(f"comparable days: {len(common)}\n")
    print(f"{'definition':<20} {'mean ratio':>11} {'stdev':>8}")
    for name, s in series.items():
        vals = [s[d] for d in common]
        print(f"{name:<20} {st.mean(vals):>11.4f} {st.stdev(vals):>8.4f}")

    base = [series["current (biased)"][d] for d in common]
    print()
    for name in ("wiki PIT", "hanshof 2015 snap"):
        other = [series[name][d] for d in common]
        diffs = [a - b for a, b in zip(base, other)]
        mb, mo = st.mean(base), st.mean(other)
        cov = sum((a - mb) * (b - mo) for a, b in zip(base, other)) / (len(base) - 1)
        rho = cov / (st.stdev(base) * st.stdev(other))
        print(f"current vs {name}:")
        print(f"  mean difference {st.mean(diffs):+.5f}   "
              f"max |diff| {max(abs(x) for x in diffs):.4f}   rho {rho:.5f}")
    return series, common


def _ema(values, span=10):
    k, out, cur = 2 / (span + 1), [], None
    for v in values:
        cur = v if cur is None else v * k + cur * (1 - k)
        out.append(cur)
    return out


def emit():
    """Write the PIT series ALONGSIDE the biased one, never over it.

    The biased file is the evidence that the bias existed and the only thing
    a later reader can diff against. Overwriting it would leave the repo
    looking correct and destroy the record that it once was not — the same
    reasoning the append-only rule states for the ledger.
    """
    prices = load_prices()
    m = membership()
    dates = sorted({d for s in prices.values() for d in s})
    dates = [d for d in dates if str(START) <= d <= str(END)]

    rows = []
    for d, prev in zip(dates[1:], dates[:-1]):
        members = m.members_on(d)
        adv = dec = 0
        for t in members:
            series = prices.get(t)
            if not series:
                continue
            a, b = series.get(d), series.get(prev)
            if a is None or b is None or b <= 0:
                continue
            if a > b:
                adv += 1
            elif a < b:
                dec += 1
        if adv + dec >= 50:
            rows.append([d, adv, dec, adv / (adv + dec), len(members)])

    for row, e in zip(rows, _ema([r[3] for r in rows])):
        row.append(e)

    out = REPO_ROOT / "data" / "backtests" / "s023" / "sp500_breadth_daily_pit.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "advances", "declines", "ratio",
                    "members_on_date", "ratio_ema10"])
        w.writerows(rows)

    counts = [r[4] for r in rows]
    sidecar = {
        "schema_version": 2,
        "series_id": "SP500_BREADTH_DAILY_PIT",
        "bar_interval_seconds": 86400,
        "timestamp_unit": "seconds",
        "timestamp_convention": "close",
        "interval_declared_by": "BUILDER_EMITTED",
        "symbol": "SP500-BREADTH-PIT",
        "venue": "derived",
        "source": (
            "advance/decline ratio over POINT-IN-TIME S&P 500 membership, "
            "reconstructed by adaptive_apex/data_vendors/index_membership.py "
            "from Wikipedia's current roster plus its dated change log. "
            "Prices from EODHD, including delisted names fetched with "
            "expect_delisting=True."
        ),
        # **THE CAVEAT TRAVELS IN THE SIDECAR, NOT ONLY IN A README.** The
        # superseded series carried its bias disclosure in prose that no
        # consumer read; that is why the bias survived into a scored result.
        "reconstruction_caveat": im.RECONSTRUCTION_CAVEAT,
        "supersedes": "sp500_breadth_daily.csv",
        "notes": (
            "Replaces a series built from the CURRENT (2026) roster applied "
            "backwards, which omitted 233 companies that were index members "
            "during the window. MEASURED DIFFERENCE (2026-08-24): mean ratio "
            "0.5226 PIT vs 0.5258 biased, rho 0.9967, and Zweig thrust counts "
            "of 14 PIT vs 14 biased. The bias is real and DIRECTIONAL — the "
            "biased series reads high, as survivorship predicts — and it is "
            "too small to move the signal. The PIT series is used because it "
            "is correct and free, NOT because the correction changed a "
            "verdict. See artifacts/breadth_survivorship_measurement_"
            "2026-08-24.md.\n\n"
            "STATED GAP: membership is reconstructed, not licensed. Rename "
            "drift (FISV->FI, BNY->BK) leaves a handful of names wrongly in "
            "or out on any given date."
        ),
        "trusted_bars": len(rows),
        # F355 / CL-1481: the state of the scope the --fetch step read under (its handle is gated by it)
        "verification": vg.summarise([vg.scope_reading(vg.AUX)]),
        "membership_count_min": min(counts),
        "membership_count_max": max(counts),
    }
    (out.parent / "sp500_breadth_daily_pit.csv.provenance.json").write_text(
        json.dumps(sidecar, indent=2), encoding="utf-8")

    print(f"wrote {out.name}: {len(rows)} rows "
          f"{rows[0][0]} -> {rows[-1][0]}")
    print(f"members per date: {min(counts)} .. {max(counts)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--emit", action="store_true")
    args = ap.parse_args()
    if args.fetch:
        fetch_all()
    if args.compare:
        compare()
    if args.emit:
        emit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
