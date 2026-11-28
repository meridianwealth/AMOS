r"""Do a series' intraday bar keys and its daily file's dates sit on one clock?

    py -3.14 scripts/measure_series_clock.py            # every symbol, a tally
    py -3.14 scripts/measure_series_clock.py --rows     # and one line per symbol

Read-only; prints only. Found while folding F02 / CL-396 (2026-10-26).

For each symbol cached at both 1h and daily, the 1h bar returns are compounded
within each key's first ten characters (EODHD intraday keys are UTC) and
correlated with the daily file's close-to-close returns at lags -1, 0 and +1.
Compounding bars keyed by their close reproduces the daily close-to-close
return exactly when the two clocks agree, so the best lag names the clock
offset: 0 is aligned, -1 is a daily file stamped one day after the intraday
trading day it summarises. The 1h series is split-UNADJUSTED and the .US
daily adjusted, so a split day is one outlier, and the lag is read by the
largest correlation, which one outlier does not move.

Every cache read goes through `durable_replace.read_shared_text`, as the
cache-reader census requires.
"""
from __future__ import annotations

import argparse
import collections
import glob
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.runtime.durable_replace import read_shared_text  # noqa: E402
from adaptive_apex.stats.alignment import pearson               # noqa: E402

CACHE = REPO / "data" / "cache"
LAGS = (-1, 0, 1)


def _rows(path):
    out = []
    for line in read_shared_text(str(path)).splitlines()[1:]:
        parts = line.split(",")
        try:
            out.append((parts[0], float(parts[1])))
        except (IndexError, ValueError):
            continue
    return out


def _returns(rows):
    return {d1: c1 / c0 - 1.0 for (_, c0), (d1, c1) in zip(rows[:-1], rows[1:]) if c0}


def clock_offset(intraday_rows, daily_rows):
    """({lag: (rho, n)}, best lag or None) for one symbol."""
    h, d = _returns(intraday_rows), _returns(daily_rows)
    agg = {}
    for k in sorted(h):
        day = k[:10]
        agg[day] = (1.0 + agg.get(day, 0.0)) * (1.0 + h[k]) - 1.0
    days = sorted(d)
    res = {}
    for lag in LAGS:
        a, b = [], []
        for i, day in enumerate(days):
            j = i + lag
            if i > 0 and 0 <= j < len(days) and days[j] in agg:
                a.append(agg[days[j]])
                b.append(d[day])
        res[lag] = (pearson(a, b), len(a))
    known = {lag: r for lag, (r, _) in res.items() if r is not None}
    return res, (max(known, key=known.get) if known else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", action="store_true")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    tally, off = collections.Counter(), collections.defaultdict(list)
    for p in sorted(glob.glob(str(CACHE / "*_1h.csv"))):
        stem = os.path.basename(p)[:-len("_1h.csv")]
        daily = CACHE / f"{stem}_daily.csv"
        if not daily.exists():
            continue
        res, best = clock_offset(_rows(p), _rows(daily))
        cls = stem.rsplit("_", 1)[-1]
        tally[(cls, "none" if best is None else f"lag{best:+d}".replace("+0", "0"))] += 1
        if best not in (0, None):
            off[cls].append(stem)
        if a.rows:
            print(stem, {lag: (None if r is None else round(r, 3), n) for lag, (r, n) in res.items()})
    for k in sorted(tally):
        print(*k, tally[k])
    for cls, stems in sorted(off.items()):
        print(f"OFFSET {cls} {len(stems)}: {' '.join(stems)}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
