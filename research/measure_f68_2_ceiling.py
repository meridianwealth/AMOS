"""F68 #2 / CL-1192 and CL-1185, own-measurement leg (session A2, 2026-12-22).

READ-ONLY. For every stage-8 OHLCV cache (`<STEM>_ohlcv.csv`) under the cache
directory given, compare the capacity ceiling's ADV as HEAD read it (median
close x volume over the WHOLE history, in the quote currency, crypto
multiplied by price twice) with the build's reading (median of the last
`ADV_WINDOW_BARS` bars on or before AS_OF, in GBP at the cached cross on or
before AS_OF). Prints one line per cache and a summary; writes nothing.

    py -3.14 research/measure_f68_2_ceiling.py <live cache dir> <AS_OF>
"""
import csv
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.research.cell_cost import listing_currency  # noqa: E402
from adaptive_apex.testing.budget_estimator import (  # noqa: E402
    ADV_WINDOW_BARS, cached_gbp_rate, median_daily_notional)


def main(cache_dir: str, as_of: str) -> int:
    cache = Path(cache_dir)
    # 2026-12-22: the vendor's split records from the SAME cache (EODHD volume is split-adjusted,
    # OHLC raw), read through split_records, as the build reads them
    from adaptive_apex.data_vendors import split_records as sr
    sr.SPLITS_DIR = cache / "splits"
    n_split_in_window = 0
    fx_usd, why_usd = cached_gbp_rate("USD", on=as_of, cache_dir=cache)
    print(f"GBP per USD on or before {as_of}: "
          f"{None if fx_usd is None else round(fx_usd.rate, 6)} ({why_usd})")
    rows_out = []
    for p in sorted(cache.glob("*_ohlcv.csv")):
        stem = p.name[:-len("_ohlcv.csv")]
        if "_" not in stem:
            continue
        symbol = stem[::-1].replace("_", ".", 1)[::-1]
        pence = symbol.endswith(".LSE")
        to_account = 0.01 if pence else 1.0
        with p.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        try:
            old = sorted(float(r["close"]) * float(r["volume"]) * to_account
                         for r in rows)
        except (KeyError, ValueError):
            continue
        old_med = old[len(old) // 2] if old else None
        if not sr.applies_to(symbol):
            splits = []
        else:
            st, recs = sr.records_for(symbol)
            splits = recs if st == sr.PRESENT else None
        new_med, basis = median_daily_notional(
            rows, symbol=symbol, to_account=to_account, on=as_of,
            window=ADV_WINDOW_BARS, splits=splits)
        raw_med, _ = median_daily_notional(
            rows, symbol=symbol, to_account=to_account, on=as_of,
            window=ADV_WINDOW_BARS, splits=None)
        if new_med is not None and raw_med is not None and abs(new_med - raw_med) > 1e-9 * max(1.0, raw_med):
            n_split_in_window += 1
            print(f"SPLIT MOVES W20: {symbol} raw {raw_med:,.0f} -> split-adjusted {new_med:,.0f}")
        ccy = "GBP" if pence else listing_currency(symbol)[0]
        fx, why = cached_gbp_rate(ccy, on=as_of, cache_dir=cache)
        new_gbp = (new_med * fx.rate) if (new_med is not None and fx) else None
        rows_out.append((symbol, ccy, old_med, new_gbp, why if fx is None else ""))
    print(f"{'symbol':<16}{'ccy':<5}{'old 0.01xADV (quote ccy)':>26}"
          f"{'new 0.01xADV (GBP)':>22}  note")
    ratios = []
    for sym, ccy, old_med, new_gbp, note in rows_out:
        o = None if old_med is None else 0.01 * old_med
        n = None if new_gbp is None else 0.01 * new_gbp
        if o and n:
            ratios.append(n / o)
        print(f"{sym:<16}{ccy or '?':<5}"
              f"{'-' if o is None else f'{o:,.2f}':>26}"
              f"{'UNMEASURED' if n is None else f'{n:,.2f}':>22}  {note}")
    if ratios:
        print(f"\n{len(rows_out)} caches; {len(ratios)} with both readings; "
              f"new/old median {statistics.median(ratios):.3g}, "
              f"min {min(ratios):.3g}, max {max(ratios):.3g}; "
              f"UNMEASURED under the build: "
              f"{sum(1 for r in rows_out if r[3] is None)}; "
              f"W20 moved by a split record: {n_split_in_window}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
