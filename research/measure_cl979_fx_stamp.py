"""CL-979, step 1: what time is the price in an FX daily row dated D, and how far is it
from the price at the close T2 stamps it with (17:00 New York of D)?

Read only, on a cache folder (the live one is passed). For each pair, over the last
260 days of its 1h file (value = the bar's close, stamped at the bar's start):
  * the daily row dated D against the 1h close at 00:00 UTC of D (the bar 23:00 D-1);
  * |price at 17:00 New York of D / price at 00:00 UTC of D - 1| (the bar ending at
    `series.fx_day.day_end_utc(D)`).
Prints medians, p90 and max to stdout; writes nothing.

    py -3.14 research/measure_cl979_fx_stamp.py <cache dir> [PAIR ...]
"""
import csv
import datetime as dt
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.series import fx_day  # noqa: E402

PAIRS = ("CHFZAR", "CHFSGD", "MXNZAR")


def _rows(path):
    out = {}
    for r in list(csv.reader(open(path, encoding="utf-8")))[1:]:
        try:
            out[r[0][:16]] = float(r[1])
        except (IndexError, ValueError):
            pass
    return out


def main() -> int:
    cache = Path(sys.argv[1])
    for sym in (sys.argv[2:] or PAIRS):
        px = _rows(cache / f"{sym}_FOREX_1h.csv")
        daily = {k[:10]: v for k, v in _rows(cache / f"{sym}_FOREX_daily.csv").items()}
        at = lambda t: px.get(t.strftime("%Y-%m-%d %H:%M"))           # noqa: E731
        gap, agree = [], []
        for ds in sorted({k[:10] for k in px})[-260:]:
            d = dt.date.fromisoformat(ds)
            t00 = dt.datetime(d.year, d.month, d.day) - dt.timedelta(hours=1)
            tc = fx_day.day_end_utc(d).replace(tzinfo=None) - dt.timedelta(hours=1)
            a, b = at(t00), at(tc)
            if a and b:
                gap.append(abs(b / a - 1))
            if a and ds in daily:
                agree.append(abs(daily[ds] / a - 1))
        gap.sort()
        agree.sort()
        if not gap:
            print(sym, "no matched bars")
            continue
        print(f"{sym}: 17:00 NY vs 00:00 UTC of D, n {len(gap)}: median {st.median(gap):.5f}, "
              f"p90 {gap[int(.9 * len(gap))]:.5f}, max {gap[-1]:.5f} | daily row D vs 1h "
              f"close at 00:00 UTC D, n {len(agree)}: median {st.median(agree):.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
