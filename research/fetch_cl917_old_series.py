r"""CL-917, step 4: fetch ONCE the vendor's delisted-code series for the reused
tickers, into the frozen input the gate's real-data arm reads.

    py -3.14 research/fetch_cl917_old_series.py --as-of 2026-11-19 --out artifacts/cl917_reused_tickers/old_series_2026-11-20.json

For each ticker whose cached series begins after its last removal from the
index (the rule of step 1), ask `<TICKER>_old` from 2010-01-01 to --as-of and
keep its daily ADJUSTED closes. A code the vendor does not serve is recorded as
such, with the vendor's own answer. `--as-of` is required: no clock is read.
The vendor key is never printed or written.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "research"))
sys.path.insert(0, str(HERE))

import measure_cl917_options as O  # noqa: E402
import measure_f199_cl58_survivorship as F  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    _series_by, m = F.load()
    every = O.all_series()
    gone = O.removal_table(m)
    reused = sorted(t for t, last in gone.items() if t in every and every[t][0][0] > last)
    from adaptive_apex.data_vendors import aux_feeds as AF
    ad = AF._eodhd()
    series, answers = {}, {}
    for t in reused:
        code = f"{t.replace('.', '-')}_old"
        try:
            bars = ad.fetch_ohlcv(code, date(2010, 1, 1), date.fromisoformat(a.as_of),
                                  expect_delisting=True)
            series[t] = {b.date.isoformat(): float(b.adjusted_close) for b in bars}
            answers[t] = {"code": code, "bars": len(bars)}
        except Exception as exc:                        # noqa: BLE001
            series[t] = {}
            answers[t] = {"code": code, "error": type(exc).__name__}
    doc = {"what": "vendor delisted-code adjusted closes for the reused tickers of CL-917",
           "as_of": a.as_of, "removed": {t: gone[t] for t in reused}, "answers": answers,
           "series": series}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(doc, sort_keys=True), a.out)
    print(len(reused), "asked;", sum(1 for t in reused if series[t]), "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
