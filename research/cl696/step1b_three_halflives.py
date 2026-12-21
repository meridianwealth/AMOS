"""R-CL696-1 step 1, returned to: O5' broken alone on our stores (F175 / CL-696, session A4, 2026-12-21).

Step 2 found that Chan's own time cap is THREE half-lives ("we will exit a spread once we have held it for 3 times the
half-life"), where step 1's O5 tested one. This reads O5' on exactly step 1's universe, cells and cross-fit, with
H = ceil(3 x half-life fitted on the OTHER half), reusing `research/cl696/step1_breaks.py` unchanged.

    py -3.14 research/cl696/step1b_three_halflives.py --out <path>.json
No clock, no randomness. Writes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import pathlib
import statistics as st
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

spec = importlib.util.spec_from_file_location("_s1", REPO / "research" / "cl696" / "step1_breaks.py")
S1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S1)
X, M, rs = S1.X, S1.M, S1.rs
from adaptive_apex.governance.live_root import live_root        # noqa: E402

MULT = 3


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    X._point_live(live_root(REPO))
    cache = M.CACHE
    paths = (sorted(cache.glob("*_US_daily.csv"))[::4] + sorted(cache.glob("*_FOREX_daily.csv"))
             + sorted(cache.glob("*_CC_daily.csv")))
    rows = []
    for path in paths:
        sym, venue = path.name[:-len("_daily.csv")].rsplit("_", 1)
        cls = {"FOREX": "fx", "CC": "crypto"}.get(venue, "equity")
        cost = M.SIDE_COST_BY_CLASS[cls]
        try:
            series, _ = M._clean_series(M._series(f"{sym}.{venue}"))
        except (OSError, ValueError):
            continue
        if len(series) < X.MIN_BARS:
            continue
        half = len(series) // 2
        spans = ((0, half), (half, len(series)))
        for fam in X.FAMILIES:
            params = rs.GRIDS[fam][1]
            L = params[X.LOOK[fam]]
            base = X.base_path(series, fam, params)
            hl = [S1.half_life(series, L, half, len(series)), S1.half_life(series, L, 0, half)]
            row = {"class": cls, "family": fam, "base": [], "hl3": []}
            for k, (lo, hi) in enumerate(spans):
                row["base"].append(X.evaluate(series, base, cost, lo, hi))
                H = None if hl[k] is None else max(1, math.ceil(MULT * hl[k]))
                p = base if H is None else S1.capped_path(base, H)
                row["hl3"].append(dict(X.evaluate(series, p, cost, lo, hi), H=H))
            rows.append(row)
    table, pooled = {}, {}
    for cls in ("equity", "fx", "crypto"):
        for h in (0, 1):
            okc = [r for r in rows if r["class"] == cls and r["base"][h]["trades"] >= S1.MIN_TRADES]
            pooled[f"{cls}|h{h}"] = {"base": round(st.mean(r["base"][h]["sharpe"] for r in okc), 4),
                                     "hl3": round(st.mean(r["hl3"][h]["sharpe"] for r in okc), 4),
                                     "cells": len(okc)}
            for fam in X.FAMILIES:
                ok = [r for r in okc if r["family"] == fam]
                d = [r["hl3"][h]["sharpe"] - r["base"][h]["sharpe"] for r in ok]
                Hs = [r["hl3"][h]["H"] for r in ok if r["hl3"][h]["H"] is not None]
                table[f"{fam}|{cls}|h{h}"] = {"cells": len(ok), "median_dsharpe": round(st.median(d), 4),
                                              "share_better": round(sum(x > 0 for x in d) / len(d), 3),
                                              "median_H": st.median(Hs) if Hs else None}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps({"rows": len(rows), "table": table, "pooled": pooled}, indent=1), a.out)
    print("rows", len(rows))


if __name__ == "__main__":
    main()
