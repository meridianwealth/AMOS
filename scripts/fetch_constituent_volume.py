"""Fetch VOLUME for the PIT S&P 500 constituents, so breadth can be computed.

**THE GAP, NAMED BEFORE THE BUILD (R3).** S012 (Arms Index / TRIN) needs four
numbers per day: advancing issues, declining issues, advancing VOLUME and
declining volume. The 807 cached constituent files hold CLOSES ONLY, so two of
the four are computable and two are not.

**What Apex does in its absence:** S012 is unrunnable, and was labelled
"PIT volume" — read as a purchase. It is not. EODHD's EOD endpoint serves
volume on the plan already held (verified 2026-08-25: the `volume` field is
present in an EOD response, while `intraday` and `fundamentals` both return
403). So this is a FETCH against a 100,000-call daily limit, not a
subscription.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT FETCHES THE FULL SURVIVORSHIP-FREE ROSTER, NOT TODAY'S INDEX.** The 807
cached tickers include companies that LEFT the index — that is the whole point
of the point-in-time reconstruction, and the breadth series is worthless
without them. A ticker that has been delisted returns a short series for the
correct reason, so `expect_delisting=True` is declared rather than letting the
truncation guard reject exactly the rows that make the series honest.

**IT RECORDS WHAT IT COULD NOT GET.** A breadth series computed from 600 of
807 names is a different series from one computed from 807, and the difference
is not visible in the output. The failures are written beside the data.

DETERMINISM
===========
No clock in the decision path; the span is passed in. Network order does not
affect the result — output is keyed by (ticker, date).
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CACHE = REPO / "artifacts" / "breadth_pit_cache"
OUT = REPO / "artifacts" / "constituent_volume_raw.csv"
FAILED = REPO / "artifacts" / "constituent_volume_failures.json"
START, END = date(2010, 1, 1), date(2026, 8, 25)


def main() -> int:
    key = None
    for line in (REPO / ".env").read_text(encoding="utf-8",
                                          errors="replace").splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "EODHD_API_KEY":
            key = v.strip().strip('"').strip("'")
    if not key:
        print("EODHD_API_KEY absent.")
        return 1

    tickers = sorted(p.stem for p in CACHE.glob("*.json"))
    if not tickers:
        print(f"no cached constituents under {CACHE}")
        return 1
    print(f"credential loaded (length {len(key)}); {len(tickers)} tickers")

    # F355 / CL-1481: built on the logged record, never the bypass, and scoped `aux`: this file is
    # `aux_feeds.CONSTITUENT_SEED`, the series `produce_breadth` extends under the same scope.
    from adaptive_apex.data_vendors.verification_gate import AUX, script_adapter
    adapter = script_adapter(key, AUX)

    rows, failures, done = [], {}, 0
    for t in tickers:
        try:
            bars = adapter.fetch_ohlcv(t, START, END, expect_delisting=True)
            if not bars:
                failures[t] = "vendor returned no bars"
                continue
            for b in bars:
                if b.volume:
                    rows.append((t, b.date.isoformat(), b.volume,
                                 b.adjusted_close))
            done += 1
        except Exception as exc:  # noqa: BLE001
            failures[t] = f"{type(exc).__name__}: {str(exc)[:110]}"
        if (done + len(failures)) % 100 == 0:
            print(f"  {done + len(failures)}/{len(tickers)} "
                  f"({done} ok, {len(failures)} failed)")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["symbol", "date", "volume", "adjusted_close"])
        w.writerows(rows)
    FAILED.write_text(json.dumps(failures, indent=1), encoding="utf-8")
    # F355 / CL-1481: the verification state of what was fetched, beside it
    from adaptive_apex.runtime import durable_replace as _dr
    _dr.write_text(OUT.with_suffix(".verification.json"),
               json.dumps(adapter.verification(), indent=2), encoding="utf-8")

    print()
    print(f"  {done}/{len(tickers)} tickers, {len(rows)} rows -> "
          f"{OUT.relative_to(REPO)}")
    print(f"  {len(failures)} failures -> {FAILED.relative_to(REPO)}")
    if failures:
        print("  **THE BREADTH SERIES IS COMPUTED FROM WHAT ARRIVED.** A "
              "series built\n  from fewer names is a DIFFERENT series and the "
              "difference does not\n  show in the output, so the count "
              "travels with it.")
        for t, why in sorted(failures.items())[:8]:
            print(f"    {t:<8}{why[:78]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
