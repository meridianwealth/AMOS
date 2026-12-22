"""Fetch inception-to-date daily history for the panel instruments — the
remedy branch's route 2, taken for the MinTRL bind (addendum 128).

Writes one CSV per ticker under `data/panel_extended/` (date,
adjusted_close) with a provenance sidecar, and VERIFIES each series
against the existing panel on the overlap: the 2006+ panel is
dividend-adjusted, so fetched adjusted closes must agree on shared dates
to a stated tolerance or the fetch is refused, not silently trusted —
different adjustment bases would splice two price scales into one series.

New data changes no verdict by existing: every re-test on it is a new
counted trial (R-CL-22, window change) in a later act.

Usage:
    python scripts/fetch_extended_panel.py --fetched-on 2026-08-28
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                       # noqa: E402
from adaptive_apex.data_vendors.verification_gate import script_adapter  # noqa: E402

OUTDIR = REPO / "data" / "panel_extended"

#: Inception months from the issuers' own fund pages (R1: primary source
#: cited); the fetch simply starts earlier and takes what exists.
STARTS = {"SPY": date(1993, 1, 1), "EFA": date(2001, 8, 1),
          "IEF": date(2002, 7, 1), "VNQ": date(2004, 9, 1)}
END = date(2026, 8, 27)

#: Overlap tolerance. R1 — chosen a priori: EODHD rounds adjusted closes
#: to 4dp and the panel carries 4dp; 0.5% absorbs rounding and dividend
#: re-adjustment timing while still catching a wrong price BASIS, which
#: is off by whole percents.
TOLERANCE = 0.005


def _env_key():
    for line in (REPO / ".env").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("EODHD_API_KEY"):
            return line.split("=", 1)[1].strip()
    raise SystemExit("EODHD_API_KEY not found in .env")


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    args = ap.parse_args()
    OUTDIR.mkdir(parents=True, exist_ok=True)

    # F355 / CL-1481: built on the logged record and scoped per symbol (us_eod), never the bypass.
    adapter = script_adapter(_env_key())
    panel = rs.load_prices()

    for ticker, start in STARTS.items():
        bars = adapter.fetch_ohlcv(f"{ticker}.US", start, END)
        series = [(str(b.date), float(b.adjusted_close)) for b in bars
                  if b.adjusted_close]
        # ---- overlap verification against the existing panel ----------
        existing = dict(rs.series_for(panel, [ticker])[ticker])
        fetched = dict(series)
        shared = sorted(set(existing) & set(fetched))
        if len(shared) < 500:
            raise SystemExit(f"{ticker}: only {len(shared)} shared dates "
                             "with the panel — wrong symbol or basis")
        worst = max(abs(fetched[d] - existing[d]) / existing[d]
                    for d in shared[-500:])
        if worst > TOLERANCE:
            raise SystemExit(
                f"{ticker}: fetched adjusted closes diverge from the panel "
                f"by up to {worst:.2%} on the last 500 shared dates — a "
                "price-basis mismatch; REFUSED rather than spliced")
        out = OUTDIR / f"{ticker}_eod_adjusted.csv"
        out.write_text("date,adjusted_close\n"
                       + "\n".join(f"{d},{c}" for d, c in series),
                       encoding="utf-8")
        (OUTDIR / f"{ticker}_eod_adjusted.provenance.json").write_text(
            json.dumps({
                "ticker": ticker, "vendor": "EODHD",
                "field": "adjusted_close (dividend- and split-adjusted)",
                "fetched_on": args.fetched_on,
                "window": [str(start), str(END)],
                "bars": len(series),
                "first": series[0][0], "last": series[-1][0],
                "overlap_check": {
                    "shared_dates": len(shared),
                    "worst_relative_divergence_last_500": worst,
                    "tolerance": TOLERANCE},
                "note": ("single continuously-listed instrument, "
                         "survivorship-free; extends the 2006+ panel "
                         "backward to inception for the MinTRL remedy "
                         "(addendum 128, route 2)"),
                # F355 / CL-1481: every ticker here is one scope (.US end-of-day), so the handle's record
                # is this ticker's
                "verification": adapter.verification(),
            }, indent=2), encoding="utf-8")
        print(f"{ticker}: {len(series)} bars {series[0][0]} .. "
              f"{series[-1][0]}; overlap worst {worst:.4%} on last 500 "
              "shared dates — OK")


if __name__ == "__main__":
    main()
