"""Fetch inception-to-date daily history for all ten §8 Group A cryptos.

WHY THIS EXISTS: the loop had been treating on-disk data as the universe —
BTC's one Binance file — when fetching costs NOTHING against the trial
pool (only computed statistics are counted looks). The ten spot-route
assets are already Sharia-screened and ratified (crypto_screening.py);
what was missing was ever asking the vendor.

Source: EODHD's crypto feed (SYMBOL-USD.CC), daily closes. For BTC the
fetched series is OVERLAP-VERIFIED against the existing Binance file —
different venue composites can diverge, so the tolerance is wider than
the equity panel's and the worst divergence is RECORDED either way;
a basis mismatch beyond tolerance refuses rather than splices.

Intraday note, recorded here so nobody assumes otherwise: EODHD's EOD
endpoint is daily-and-up; deep 4h/1h history is not freely available
(Kraken's public OHLC caps at 720 candles per interval). Weekly bars are
DERIVED locally from daily when a weekly hypothesis is spawned — a
resample is not a fetch. A bar-size change remains a NEW hypothesis
(route 3), counted when tested, free to prepare.

Usage:
    python scripts/fetch_crypto_universe.py --fetched-on 2026-08-28
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
from datetime import date, datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.compliance.crypto_screening import GROUP_A_SPOT_ROUTE  # noqa: E402
from adaptive_apex.data_vendors.verification_gate import script_adapter  # noqa: E402

OUTDIR = REPO / "data" / "crypto_extended"
START = date(2010, 1, 1)   # earlier than any of the ten existed; the
                           # vendor returns what it has
END = date(2026, 8, 27)

#: BTC overlap tolerance vs the Binance file. R1 — chosen a priori: the
#: two are different venue composites; daily closes typically agree
#: within tens of bps, and a wrong-basis error is whole percents.
BTC_TOLERANCE = 0.02


def _env_key():
    for line in (REPO / ".env").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("EODHD_API_KEY"):
            return line.split("=", 1)[1].strip()
    raise SystemExit("EODHD_API_KEY not found in .env")


def _existing_btc():
    rows = list(csv.DictReader(open(REPO / "data" / "BTCUSDT_1d_full.csv")))
    out = {}
    for r in rows:
        d = datetime.fromtimestamp(int(r["ts"]), tz=timezone.utc).date()
        out[d.isoformat()] = float(r["close"])
    return out


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    args = ap.parse_args()
    OUTDIR.mkdir(parents=True, exist_ok=True)
    # F355 / CL-1481: built on the logged record and scoped per symbol (crypto), never the bypass.
    adapter = script_adapter(_env_key())

    for asset in GROUP_A_SPOT_ROUTE:
        symbol = f"{asset}-USD.CC"
        try:
            bars = adapter.fetch_ohlcv(symbol, START, END,
                                       expect_delisting=True)
        except Exception as exc:
            print(f"{asset}: FETCH FAILED — {type(exc).__name__}: "
                  f"{str(exc)[:120]}")
            continue
        series = [(str(b.date), float(b.close)) for b in bars if b.close]
        if len(series) < 504:
            print(f"{asset}: only {len(series)} bars — below the data "
                  "gate's floor; written anyway, the gate will say so")
        note = ""
        if asset == "BTC":
            existing = _existing_btc()
            fetched = dict(series)
            shared = sorted(set(existing) & set(fetched))
            worst = max(abs(fetched[d] - existing[d]) / existing[d]
                        for d in shared[-500:])
            if worst > BTC_TOLERANCE:
                print(f"BTC: REFUSED — {worst:.2%} divergence vs the "
                      "Binance file on the last 500 shared dates")
                continue
            note = (f"overlap vs Binance file: {len(shared)} shared "
                    f"dates, worst {worst:.4%} on the last 500")
        out = OUTDIR / f"{asset}_usd_eod.csv"
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(out, "date,close\n"
                       + "\n".join(f"{d},{c}" for d, c in series), encoding="utf-8")
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(OUTDIR / f"{asset}_usd_eod.provenance.json", json.dumps({
                "asset": asset, "vendor": f"EODHD {symbol}",
                "field": "close (spot composite)",
                "fetched_on": args.fetched_on,
                "bars": len(series),
                "first": series[0][0], "last": series[-1][0],
                "sharia_screening": "§8 Group A spot-route "
                                    "(crypto_screening.py, ratified)",
                "overlap_note": note or "no prior series to verify against",
                "note": "single asset, survivorship-free; fetched under "
                        "the demand-driven data rule (addendum 131)",
                "verification": adapter.verification(),     # F355 / CL-1481
            }, indent=2), encoding="utf-8")
        print(f"{asset:<5} {len(series):>5} bars  {series[0][0]} .. "
              f"{series[-1][0]}" + (f"  [{note}]" if note else ""))


if __name__ == "__main__":
    main()
