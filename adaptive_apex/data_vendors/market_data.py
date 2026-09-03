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


def get_daily_ohlcv(spec: dict, *, fetched_on: str, end: Optional[date] = None,
                    refresh: bool = False) -> list:
    """Full daily OHLCV for one universe entry, API-first, cache-through.

    Added 2026-09-02 (prospecting stage 8, capability-register B2): the
    vendor has ALWAYS returned open/high/low/close/volume and `get_daily`'s
    cache discards everything but one close per bar — so capacity, Amihud
    illiquidity and range-based volatility were blocked by our own cache
    schema, not by the vendor. This is the additive fix: a parallel
    `{sym}_ohlcv.csv` cache; `get_daily` and its close-only cache are
    UNCHANGED, so every existing consumer keeps its exact contract.

    Returns [(iso_date, open, high, low, close, adjusted_close, volume)].
    """
    symbol = (spec.get("symbol") or "").strip()
    source = (spec.get("source") or "eodhd").strip().lower()
    if not symbol:
        raise MarketDataMisuse("a universe entry needs a symbol")
    if source != "eodhd":
        raise MarketDataMisuse(
            f"get_daily_ohlcv: source {source!r} unsupported — eodhd only "
            "(kraken remains the trading venue, not the data vendor)")

    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_ohlcv.csv"
    if path.exists() and not refresh:
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        return [(r["date"], float(r["open"]), float(r["high"]),
                 float(r["low"]), float(r["close"]),
                 float(r["adjusted_close"]), float(r["volume"]))
                for r in rows]

    from adaptive_apex.data_vendors.eodhd_adapter import EodhdAdapter
    adapter = EodhdAdapter(api_key=_api_key(),
                           bypass_verification_gate=True)
    bars = adapter.fetch_ohlcv(symbol, DEFAULT_START,
                               end or date.fromisoformat(fetched_on),
                               expect_delisting=True)
    series = [(str(b.date), float(b.open), float(b.high), float(b.low),
               float(b.close), float(b.adjusted_close), float(b.volume))
              for b in bars if b.close]
    if not series:
        raise MarketDataMisuse(f"{symbol}: the vendor returned nothing")
    CACHE.mkdir(parents=True, exist_ok=True)
    header = "date,open,high,low,close,adjusted_close,volume\n"
    path.write_text(header + "\n".join(",".join(str(v) for v in row)
                                       for row in series),
                    encoding="utf-8")
    path.with_suffix(".provenance.json").write_text(json.dumps({
        "symbol": symbol, "vendor": "EODHD", "fields": "ohlcv+adj",
        "fetched_on": fetched_on, "bars": len(series),
        "first": series[0][0], "last": series[-1][0],
        "note": "disposable OHLCV cache (stage 8 act 1, addendum 173); "
                "delete freely, it refetches on demand",
    }, indent=2), encoding="utf-8")
    return series


#: Intervals the bar layer accepts. "1d" routes to `get_daily`;
#: intraday routes per source below. Weekly stays a LOCAL resample.
INTERVALS = ("15m", "1h", "4h", "8h", "1d")

#: Binance kline interval names for the fetchable grains; 4h/8h derive
#: locally from 1h (a resample is not a fetch — same rule as weekly).
_BINANCE_NATIVE = {"15m": "15m", "1h": "1h"}
_RESAMPLE_FROM_1H = {"4h": 4, "8h": 8}


class IntradayUnavailable(MarketDataMisuse):
    """The interval exists; the vendor path for this instrument does not
    (yet). Carries WHICH upgrade unlocks it, so a caller can record a
    cell as vendor-blocked rather than absent."""


def get_bars(spec: dict, *, interval: str, fetched_on: str,
             refresh: bool = False) -> list:
    """Bars at any supported interval — the timeframe-agnostic entry
    point (operator directive 2026-09-01: the pipeline hunts all
    timeframes for all approved contracts).

    * ``1d`` — `get_daily`, unchanged (EODHD).
    * intraday, crypto (``*.CC``) — Binance PUBLIC klines, paginated
      full history, into the same disposable cache with provenance.
      RESEARCH DATA ONLY: the execution venue remains Kraken and every
      cost resolves against the registry's Kraken schedule; a Binance
      close is a price observation, never a fee assumption.
    * intraday, everything else — `IntradayUnavailable` until the EODHD
      intraday plan is active (their endpoint 403s on the current
      tier, measured 2026-09-01, addendum 161). When the plan lands,
      this branch is the ONE place that changes.
    """
    if interval not in INTERVALS:
        raise MarketDataMisuse(
            f"interval {interval!r} not in {INTERVALS}")
    if interval == "1d":
        return get_daily(spec, fetched_on=fetched_on, refresh=refresh)

    symbol = (spec.get("symbol") or "").strip()
    if not symbol.upper().endswith(".CC"):
        raise IntradayUnavailable(
            f"{symbol}: intraday bars need the EODHD intraday plan "
            "(403 on current tier, addendum 161); daily only until the "
            "upgrade lands")

    if interval in _RESAMPLE_FROM_1H:
        hourly = get_bars(spec, interval="1h", fetched_on=fetched_on,
                          refresh=refresh)
        k = _RESAMPLE_FROM_1H[interval]
        return hourly[k - 1::k]

    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_{interval}.csv"
    if path.exists() and not refresh:
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        return [(r["date"], float(r["value"])) for r in rows]

    import time as _time
    import urllib.request
    from datetime import datetime, timezone
    base = symbol.replace("-USD.CC", "USDT")
    series, start = [], 0
    while True:
        url = ("https://api.binance.com/api/v3/klines?symbol="
               f"{base}&interval={_BINANCE_NATIVE[interval]}"
               f"&startTime={start}&limit=1000")
        req = urllib.request.Request(
            url, headers={"User-Agent": "apex-data-layer"})
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.loads(r.read())
        if not isinstance(batch, list) or not batch:
            break
        for b in batch:
            ts = datetime.fromtimestamp(
                b[0] / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
            series.append((ts, float(b[4])))
        if len(batch) < 1000:
            break
        start = batch[-1][0] + 1
        _time.sleep(0.12)
    if not series:
        raise IntradayUnavailable(
            f"{symbol}: no {interval} bars from the public source "
            f"(pair {base} may not be listed)")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text("date,value\n"
                    + "\n".join(f"{d},{v}" for d, v in series),
                    encoding="utf-8")
    path.with_suffix(".provenance.json").write_text(json.dumps({
        "symbol": symbol, "vendor": "binance-public-klines",
        "interval": interval, "fetched_on": fetched_on,
        "bars": len(series), "first": series[0][0],
        "last": series[-1][0],
        "note": "disposable cache of an API fetch (addendum 132); "
                "RESEARCH data only — execution venue and costs stay "
                "on the registry's Kraken schedule",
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
