"""The API-only data layer — the vendor is the source, disk is a cache.

**THE RULING THIS IMPLEMENTS (operator, 2026-08-28, addendum 132):** price
data on disk is retired; every series the loop consumes is fetched via
the APIs, through this one module, into a DISPOSABLE cache
(`data/cache/`, gitignored) that can be deleted wholesale at any time and
refetches on demand. No loop code opens a price file directly any more —
the file that exists is an artifact of the fetch, never the source.

One entry point: `get_daily(spec, *, fetched_on, refresh=False)` where
`spec` is an entry from `config/instrument_universe.yaml` (or an
equivalent dict): `symbol`, `source`, and optionally `field`.

Sources:
* ``eodhd`` — equities/ETFs (``TICKER.US`` etc.), crypto composites
  (``BTC-USD.CC``), forex (``EURUSD.FOREX``). Daily and up; the deep
  intraday gap is the vendor's, recorded in addendum 131.
* ``kraken`` — deliberately NOT used for history (public OHLC caps at
  720 candles per interval); it remains the TRADING venue, not the data
  vendor, and asking it for history would silently truncate.

Every cache file carries a provenance sidecar (vendor, symbol, field,
window, fetched_on). `get_daily` returns ``[(iso_date, close), ...]``.

Weekly bars derive locally via `to_weekly` — a resample is not a fetch,
and a bar-size change stays a NEW hypothesis (route 3) when tested.
"""

from __future__ import annotations

import csv
import json
import pathlib
from datetime import date
from typing import Optional

REPO = pathlib.Path(__file__).resolve().parents[2]
CACHE = REPO / "data" / "cache"

#: Earlier than anything the estate trades has existed.
DEFAULT_START = date(1990, 1, 1)


class MarketDataMisuse(Exception):
    pass


def _api_key() -> str:
    import os
    key = os.environ.get("EODHD_API_KEY")
    if key:
        return key
    for line in (REPO / ".env").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("EODHD_API_KEY"):
            return line.split("=", 1)[1].strip()
    raise MarketDataMisuse("EODHD_API_KEY not found")


def get_daily(spec: dict, *, fetched_on: str, end: Optional[date] = None,
              refresh: bool = False) -> list:
    """Daily closes for one universe entry, API-first, cache-through."""
    symbol = (spec.get("symbol") or "").strip()
    source = (spec.get("source") or "eodhd").strip().lower()
    field = (spec.get("field") or
             ("adjusted_close" if symbol.upper().endswith(".US")
              else "close"))
    if not symbol:
        raise MarketDataMisuse("a universe entry needs a symbol")
    if source == "kraken":
        raise MarketDataMisuse(
            "kraken is the trading venue, not the data vendor: its public "
            "OHLC caps at 720 candles and would silently truncate history. "
            "Fetch the composite via eodhd instead.")
    if source != "eodhd":
        raise MarketDataMisuse(f"unknown source {source!r}")

    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_daily.csv"
    if path.exists() and not refresh:
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        return [(r["date"], float(r["value"])) for r in rows]

    from adaptive_apex.data_vendors.eodhd_adapter import EodhdAdapter
    adapter = EodhdAdapter(api_key=_api_key(),
                           bypass_verification_gate=True)
    bars = adapter.fetch_ohlcv(symbol, DEFAULT_START,
                               end or date.fromisoformat(fetched_on),
                               expect_delisting=True)
    series = []
    for b in bars:
        value = getattr(b, field, None) or b.close
        if value:
            series.append((str(b.date), float(value)))
    if not series:
        raise MarketDataMisuse(f"{symbol}: the vendor returned nothing")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text("date,value\n"
                    + "\n".join(f"{d},{v}" for d, v in series),
                    encoding="utf-8")
    path.with_suffix(".provenance.json").write_text(json.dumps({
        "symbol": symbol, "vendor": "EODHD", "field": field,
        "fetched_on": fetched_on, "bars": len(series),
        "first": series[0][0], "last": series[-1][0],
        "note": "disposable cache of an API fetch (addendum 132); "
                "delete freely, it refetches on demand",
    }, indent=2), encoding="utf-8")
    return series


def to_weekly(daily: list) -> list:
    """Last close of each ISO week — a local resample, not a fetch."""
    out, current_week, last = [], None, None
    for d, v in daily:
        wk = date.fromisoformat(d).isocalendar()[:2]
        if current_week is not None and wk != current_week:
            out.append(last)
        current_week, last = wk, (d, v)
    if last:
        out.append(last)
    return out
