"""CL-984, step 1: how far apart a non-US symbol's raw `close` and `adjusted_close`
are, on the 15 daily caches that alternated between them. One vendor request per
symbol (reads only); writes only --out.

    py -3.14 research/measure_cl984_field_gap.py --since 2016-01-01 --until 2026-11-19 --out PATH

Per symbol: the two fields' daily returns, their correlation, the mean daily
return difference annualised (x252), the largest one-day return difference, and
the ratio adjusted/close at the first and last bar. Both dates are required: no
clock is read. The vendor key is read by the estate's own data layer and is never
printed or written.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

SYMBOLS = ("005930.KO", "009150.KO", "1308.HK", "ABBN.SW", "AI.PA", "ASML.AS", "BHP.AU",
           "CHFSGD.FOREX", "CHFZAR.FOREX", "DOL.TO", "DPLM.LSE", "IMO.TO", "PME.AU", "STN.TO",
           "TIH.TO")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from adaptive_apex.data_vendors import aux_feeds as AF
    ad = AF._eodhd()
    out = {}
    for sym in SYMBOLS:
        try:
            bars = ad.fetch_ohlcv(sym, date.fromisoformat(a.since), date.fromisoformat(a.until))
        except Exception as exc:                        # noqa: BLE001
            out[sym] = {"error": type(exc).__name__}
            continue
        c = [b.close for b in bars if b.close and b.adjusted_close]
        j = [b.adjusted_close for b in bars if b.close and b.adjusted_close]
        rc = [y / x - 1 for x, y in zip(c, c[1:])]
        rj = [y / x - 1 for x, y in zip(j, j[1:])]
        n = len(rc)
        if n < 30:
            out[sym] = {"bars": len(c), "note": "too few bars"}
            continue
        mc, mj = sum(rc) / n, sum(rj) / n
        sc = (sum((x - mc) ** 2 for x in rc) / (n - 1)) ** 0.5
        sj = (sum((x - mj) ** 2 for x in rj) / (n - 1)) ** 0.5
        cov = sum((x - mc) * (y - mj) for x, y in zip(rc, rj)) / (n - 1)
        out[sym] = {"bars": len(c), "corr": cov / (sc * sj) if sc and sj else None,
                    "annual_return_gap": (mj - mc) * 252,
                    "largest_one_day_gap": max(abs(x - y) for x, y in zip(rc, rj)),
                    "ratio_first": j[0] / c[0], "ratio_last": j[-1] / c[-1],
                    "days_differing": sum(1 for x, y in zip(rc, rj) if abs(x - y) > 1e-9)}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out)
    for k, v in out.items():
        print(k, {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
