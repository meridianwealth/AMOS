"""The cross-market panel: what one instrument cannot show you.

**WHY THIS EXISTS.** `runtime/regime_estimator.py` reads ONE instrument and is
therefore forbidden by R-VOC-4 from emitting the cross-asset states — which is
exactly what `c1_1_oracle` requires (`HIGH_VOLATILITY_DISLOCATION`). R-VOC-4
records why the division is real: risk-on/risk-off *"is defined by capital
rotating BETWEEN asset classes and is measured across many markets at once"*,
and *"'dislocation' in the literature denotes cross-market arbitrage-parity
violations, not single-asset volatility."*

So this builds the panel a cross-asset model needs. Four columns, each
measuring something no single price series contains:

  vix          — equity fear.                          FRED VIXCLS
  term_ratio   — VIXCLS / VXVCLS. Above 1.0 is BACKWARDATION: near-term fear
                 priced above three-month. The classic dislocation tell, and
                 the one thing here that is a market-structure signal rather
                 than a level.
  participation— share of the POINT-IN-TIME S&P 500 below its 200-day MA.
                 Breadth, not price.
  rho_proxy    — index variance divided by mean single-name variance across
                 the PIT universe. Rises toward 1.0 when everything moves
                 together, which is what "the market stopped discriminating"
                 looks like numerically.

WHAT IS DELIBERATELY ABSENT, AND WHY IT IS NOT SUBSTITUTED
===========================================================
**Credit.** BAMLH0A0HYM2 serves 793 rows from 2023-08-25 whatever window is
asked; the ICE BofA family appears licence-restricted on FRED's keyless
endpoint. A Baa stand-in sits near 2% against a high-yield threshold near 8%
and would not be the same quantity.

**Commodities.** No commodity series is in the stack at all, so
COMMODITY_OR_INFLATION_SHOCK has no basis and the estimator declares itself
unable to emit it rather than inferring it from breakevens alone.

DETERMINISM
===========
No clock. Everything is threaded or read from cached files.

Usage:
    python scripts/build_cross_asset_panel.py
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import scripts.rebuild_breadth_pit as rb  # noqa: E402
from adaptive_apex.data_vendors.fred_adapter import fetch_series  # noqa: E402

OUT = REPO_ROOT / "artifacts" / "cross_asset_panel.json"
START, END = "2011-01-01", "2026-08-21"

#: Names needed on a date before a cross-sectional statistic is computed from
#: it. R1 — BASIS: chosen a priori, matching `rebuild_breadth_pit`'s own floor
#: so the two series are defined on the same days.
MIN_NAMES = 50


def build() -> dict:
    prices, m = rb.load_prices(), rb.membership()
    dates = sorted({d for s in prices.values() for d in s})
    dates = [d for d in dates if START <= d <= END]

    vix = fetch_series("VIXCLS", observation_start=START).observations
    vxv = fetch_series("VXVCLS", observation_start=START).observations
    curve = fetch_series("T10Y2Y", observation_start=START).observations

    # Rolling 200-day MA per name, for the participation column.
    ma = {}
    for t, s in prices.items():
        it = sorted(s.items())
        ds, vs = [d for d, _ in it], [v for _, v in it]
        run, per = 0.0, {}
        for i, v in enumerate(vs):
            run += v
            if i >= 200:
                run -= vs[i - 200]
            if i >= 199:
                per[ds[i]] = run / 200
        ma[t] = (dict(it), per)

    panel = {}
    for d, prev in zip(dates[1:], dates[:-1]):
        members = m.members_on(d)
        rets, below, n = [], 0, 0
        for t in members:
            got = ma.get(t)
            if not got:
                continue
            px, mavg = got
            a, b = px.get(d), px.get(prev)
            if a and b and b > 0:
                rets.append(math.log(a / b))
            if d in px and d in mavg:
                n += 1
                if px[d] < mavg[d]:
                    below += 1
        if len(rets) < MIN_NAMES or n < MIN_NAMES:
            continue

        # **rho_proxy: index variance over mean single-name variance.**
        # Both are measured on the SAME day's cross-section, so this is a
        # co-movement statistic, not a trailing correlation — it moves the
        # day the market stops discriminating rather than twenty days later.
        k = len(rets)
        index_ret = sum(rets) / k
        mean_sq = sum(r * r for r in rets) / k
        rho = (index_ret * index_ret) / mean_sq if mean_sq > 0 else 0.0

        row = {"participation": below / n, "rho_proxy": rho, "names": k}
        if d in vix:
            row["vix"] = vix[d]
        if d in vix and d in vxv and vxv[d] > 0:
            row["term_ratio"] = vix[d] / vxv[d]
        if d in curve:
            row["curve"] = curve[d]
        panel[d] = row
    return panel


def main() -> int:
    panel = build()
    OUT.write_text(json.dumps(panel), encoding="utf-8")
    ds = sorted(panel)
    print(f"cross-asset panel: {len(panel)} days  {ds[0]} .. {ds[-1]}")
    for col in ("vix", "term_ratio", "participation", "rho_proxy", "curve"):
        vals = sorted(r[col] for r in panel.values() if col in r)
        if not vals:
            print(f"  {col:14} ABSENT")
            continue
        print(f"  {col:14} n={len(vals):>5}  min {vals[0]:>8.4f}  "
              f"med {vals[len(vals)//2]:>8.4f}  max {vals[-1]:>8.4f}")
    back = [d for d, r in panel.items() if r.get("term_ratio", 0) > 1.0]
    print(f"\n  days in BACKWARDATION (term_ratio > 1.0): {len(back)} "
          f"({len(back)/len(panel):.1%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
