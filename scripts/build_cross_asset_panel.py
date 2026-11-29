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

ONE PANEL, ONE PRODUCER (F33, fault CL-130, 2026-10-08)
========================================================
This script used to be the only place the arithmetic lived, it wrote its one
output through a literal END of 2026-08-21, and nothing read that output. The
cross-asset loop read a DIFFERENT, producer-less `cross_asset_panel.csv`
instead. The arithmetic now lives in `adaptive_apex/runtime/cross_asset_panel.py`
(`compute_rows`), which reproduces the frozen JSON 3,926 of 3,926 rows
identically; the definition is named `PANEL-I1` and contract-checked there;
and the live, advancing panel is that module's `refresh`, written under
`data/loop_state/` and called by the loop itself each poll.

This script keeps two jobs:

* `--frozen` rebuilds the frozen history to a path you name and reports
  whether it matches `artifacts/cross_asset_panel.json` — it NEVER writes the
  frozen file (append-only `artifacts/`; CL-131's ruling forbids a live store
  there).
* `--refresh --fetched-on YYYY-MM-DD` runs the producer once by hand.

DETERMINISM
===========
No clock. `--fetched-on` is required for a refresh; everything else is read
from cached files.

Usage:
    python scripts/build_cross_asset_panel.py --frozen OUT.json
    python scripts/build_cross_asset_panel.py --refresh --fetched-on 2026-10-08
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.runtime import cross_asset_panel as P  # noqa: E402

#: The frozen history's window. END is no longer a producer's limit — the
#: live panel advances past it through `P.refresh` — it is the date the
#: frozen file was built through, and `--frozen` rebuilds exactly that.
START, END = "2011-01-01", P.HISTORY_THROUGH


def build() -> dict:
    """The frozen history, recomputed from the point-in-time price cache."""
    import scripts.rebuild_breadth_pit as rb
    from adaptive_apex.data_vendors.fred_adapter import fetch_series
    prices, m = rb.load_prices(), rb.membership()
    dates = sorted({d for s in prices.values() for d in s})
    dates = [d for d in dates if START <= d <= END]
    vix = fetch_series("VIXCLS", observation_start=START).observations
    vxv = fetch_series("VXVCLS", observation_start=START).observations
    curve = fetch_series("T10Y2Y", observation_start=START).observations
    # **rho_proxy is index variance over mean single-name variance**, both on
    # the SAME day's cross-section: a co-movement statistic that moves the
    # day the market stops discriminating. The arithmetic is `compute_rows`.
    return P.compute_rows(prices, m.members_on, dates, vix=vix, vxv=vxv,
                          curve=curve)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--frozen", metavar="OUT",
                    help="rebuild the frozen history to OUT and compare")
    ap.add_argument("--refresh", action="store_true",
                    help="run the live producer once")
    ap.add_argument("--fetched-on", help="the fetch day (required for --refresh)")
    args = ap.parse_args(argv)
    if args.refresh:
        if not args.fetched_on:
            ap.error("--refresh needs --fetched-on: no clock is read here")
        res = P.refresh(fetched_on=args.fetched_on)
        print(f"  built through {res['built_through']}, added {res['added']}, "
              f"written {res['written']}, refused {res['refused']}, "
              f"stopped {res.get('stopped')}")
        return 0 if res["refused"] is None else 1
    if not args.frozen:
        ap.error("name --frozen OUT or --refresh; this script never writes "
                 "artifacts/cross_asset_panel.json")
    out = pathlib.Path(args.frozen).resolve()
    if out == P.FROZEN_HISTORY.resolve():
        ap.error("refusing to overwrite the frozen history")
    panel = build()
    out.write_text(json.dumps(panel), encoding="utf-8")
    frozen = json.loads(P.FROZEN_HISTORY.read_text(encoding="utf-8"))
    same = sum(1 for d in frozen if panel.get(d) == frozen[d])
    print(f"  matches the frozen history on {same} of {len(frozen)} rows")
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
