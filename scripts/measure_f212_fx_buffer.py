r"""F212 / CL-778 step 2: how much above USD 20,000 a GBP balance must start for
its USD value to stay at or above USD 20,000 through a holding window.

Kraken assesses Assets on Platform point-in-time, in USD, and "If the market
drops, your AoP value drops and your tier adjusts immediately" (support.kraken.com
cross-platform-fee-tier-changes, read 2026-12-02; research/R-CL778-kraken-tier-route.md
S5). A USD balance has no FX drawdown; a GBP balance does. This reads the cached
GBPUSD daily series (`data/cache/GBPUSD_FOREX_daily.csv`, live root, read-only)
and, for every start day, the worst GBPUSD within the next H trading days relative
to the start (the running minimum, so a breach on any day counts). The buffer is
the quantile of 1 / (min / start) - 1 across starts: start at 20,000 x (1 + buffer)
to stay above 20,000 through H days in that share of history.

Windows 21, 63, 252 trading days; quantiles 0.95 and 0.99; two spans: the whole
series and since 2016-01-01 (Brexit vote and after). Daily closes miss intraday lows,
so the buffer is a LOWER bound on what point-in-time assessment needs.

Run: py -3.14 scripts/measure_f212_fx_buffer.py [--root LIVE_ROOT]
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import live_root as LR  # noqa: E402

WINDOWS = (21, 63, 252)
QS = (0.95, 0.99)
SPANS = (("1990-", "0000-00-00"), ("2016-", "2016-01-01"))


def _quantile(xs, q):
    xs = sorted(xs)
    i = min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))
    return xs[i]


def buffers(series, window):
    out = []
    for i in range(len(series) - window):
        s = series[i]
        m = min(series[i + 1:i + 1 + window])
        out.append(max(0.0, s / m - 1.0))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    root = str(a.root or LR.live_root(REPO))
    path = os.path.join(root, "data", "cache", "GBPUSD_FOREX_daily.csv")
    with open(path, encoding="utf-8") as fh:
        rows = [(r["date"], float(r["value"])) for r in csv.DictReader(fh)
                if r.get("value") not in (None, "")]
    print(f"{path}: {len(rows)} rows, {rows[0][0]} .. {rows[-1][0]}, last {rows[-1][1]}")
    for label, since in SPANS:
        series = [v for d, v in rows if d >= since]
        for w in WINDOWS:
            b = buffers(series, w)
            qs = "  ".join(f"q{q:.2f} {100 * _quantile(b, q):5.2f}%" for q in QS)
            print(f"  span {label:6s} window {w:3d}d  starts {len(b):5d}  buffer {qs}  "
                  f"max {100 * max(b):5.2f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
