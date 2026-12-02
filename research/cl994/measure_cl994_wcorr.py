"""CL-994 / R-CL994-1 step 1, option C3: how far a volatility-scaled nested stream
sits from its flat parent, on real daily series. READ ONLY.

The station's stream is the strategy's development returns; a long-only rule is
in the market a share of the time, so the instrument's own daily log returns are
the 100%-in-market case of that stream (the case where w has the most to act on).
For each series: corr(r, w*r) with w = regime_weight_test.causal_volatility_weights
(the shipped weight), and the share of bars with w < 1. Lower-tail correlation is
what R-CL-23's clusters read, so the correlation over the parent's worst decile
of bars is reported beside it.
"""
from __future__ import annotations

import csv
import json
import math
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from adaptive_apex.research.regime_weight_test import causal_volatility_weights  # noqa: E402

CACHE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache")
NAMES = ["SPY_US", "AAPL_US", "MSFT_US", "BTC-USD_CC", "ETH-USD_CC", "XOM_US",
         "GLD_US", "EURUSD_FOREX", "000660_KO", "CSCO_US"]


def _closes(p):
    with p.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    key = next(k for k in ("adjusted_close", "close", "value") if rows and k in rows[0])
    out = []
    for r in rows:
        try:
            v = float(r[key])
        except (KeyError, TypeError, ValueError):
            continue
        if v > 0:
            out.append(v)
    return out


def _corr(a, b):
    ma, mb = st.fmean(a), st.fmean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else float("nan")


def main():
    res = {}
    for n in NAMES:
        p = CACHE / f"{n}_daily.csv"
        if not p.exists():
            res[n] = "absent"
            continue
        c = _closes(p)[-1500:]
        r = [math.log(b / a) for a, b in zip(c, c[1:])]
        if len(r) < 300:
            res[n] = f"short ({len(r)})"
            continue
        w = causal_volatility_weights(r)
        wr = [x * y for x, y in zip(w, r)]
        cut = sorted(r)[len(r) // 10]
        tail = [i for i, x in enumerate(r) if x <= cut]
        res[n] = {"bars": len(r), "corr": round(_corr(r, wr), 4),
                  "lower_decile_corr": round(_corr([r[i] for i in tail],
                                                   [wr[i] for i in tail]), 4),
                  "share_w_below_1": round(sum(1 for x in w if x < 1) / len(w), 3),
                  "mean_w": round(st.fmean(w), 3)}
    (HERE / "measure_cl994_wcorr.out.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
