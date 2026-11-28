"""CL-966, step 1: what weekend-stamped FX daily bars do to a RAW-DATE join, against
the series clock's own join. READ ONLY over the live cache; writes only --out.

    py -3.14 research/measure_cl966_weekend_joins.py --cache PATH --since 2025-01-01 --out PATH

For each pair below, daily returns are computed on each file's own rows (close to
the previous row's close), then joined two ways:
  RAW    by stamp date, as `stats/alignment.aligned_observations` joins them;
  CLOCK  each side first relabelled by `series_clock.align(returns,
         reading_for(symbol), kind="return")`, the join CL-416 put under the
         capital framework, then the same `aligned_observations`.
Reported per pair: shared dates, how many of the RAW shared dates fall on a
weekend, and the Pearson correlation each way. No clock is read.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.series import series_clock as SC  # noqa: E402
from adaptive_apex.stats.alignment import aligned_observations, pearson  # noqa: E402

PAIRS = (("EURUSD.FOREX", "GBPUSD.FOREX"), ("EURUSD.FOREX", "USDJPY.FOREX"),
         ("CHFZAR.FOREX", "EURUSD.FOREX"), ("AUDUSD.FOREX", "NZDUSD.FOREX"),
         ("EURUSD.FOREX", "SPY.US"), ("XAUUSD.FOREX", "EURUSD.FOREX"))


def returns(cache: Path, symbol: str, since: str):
    rows = SC._read_rows(cache / (symbol.replace(".", "_") + "_daily.csv"))
    out = []
    for (d0, v0), (d1, v1) in zip(rows, rows[1:]):
        if d1[:10] >= since and v0:
            out.append((d1[:10], v1 / v0 - 1.0))
    return out


def weekend(d: str) -> bool:
    return dt.date.fromisoformat(d).weekday() >= 5


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cache = Path(a.cache)
    out = {}
    for x, y in PAIRS:
        try:
            rx, ry = returns(cache, x, a.since), returns(cache, y, a.since)
        except Exception as exc:                        # noqa: BLE001
            out[f"{x}|{y}"] = {"error": f"{type(exc).__name__}: {exc}"[:160]}
            continue
        raw = {x: dict(rx), y: dict(ry)}
        r = next(iter(aligned_observations(raw, min_overlap=1)), None)
        row = {}
        if r:
            _, _, dates, va, vb = r
            row["raw"] = {"shared": len(dates), "weekend_shared": sum(1 for d in dates if weekend(d)),
                          "pearson": pearson(va, vb)}
        try:
            cx = SC.align(rx, SC.reading_for(x, cache_dir=cache), kind="return")
            cy = SC.align(ry, SC.reading_for(y, cache_dir=cache), kind="return")
            clk = {x: dict(cx.pairs), y: dict(cy.pairs)}
            c = next(iter(aligned_observations(clk, min_overlap=1)), None)
            if c:
                _, _, dates, va, vb = c
                row["clock"] = {"shared": len(dates),
                                "weekend_shared": sum(1 for d in dates if weekend(d)),
                                "pearson": pearson(va, vb),
                                "held": {x: len(cx.held), y: len(cy.held)}}
        except Exception as exc:                        # noqa: BLE001
            row["clock"] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
        out[f"{x}|{y}"] = row
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=str), a.out)
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
