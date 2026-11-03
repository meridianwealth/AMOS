"""The 1-minute closes a sub-hour fill is priced from (CL-517, F131).

THE GAP (R3)
============
The judge prices a continuous venue's decision at its close plus the bounded
execution delay, from finer bars (`fill_convention.plan_fills`). The finer bars
it was given are the cached 1h file (`scripts/loop_background.py`
`_continuous_plan`), and a 1h close cannot lie inside the NEXT 15-minute bar
except by coincidence: every 15m decision fell back to the next close with
`NO_FINE`, whatever the delay, so a 15m family could only ever be judged one
bar late — on a 30-minute hold, half the trade. Nothing in the estate kept
1-minute bars: `market_data.eodhd_minutes` fetches them for the FX candle
build, which aggregates as it fetches and keeps none.

WHAT THIS MODULE IS
===================
A store of 1-minute CLOSES per symbol under the cache's `minutes` folder,
each keyed by the minute's CLOSE instant (its start plus one minute), written
through `market_data._publish` (the cache pair journal, CL-351) and read
through `market_data._read_cached`. `fetch_window` asks the vendor the bar
layer already routes the symbol to — EODHD for everything that is not `.CC`
(`market_data.eodhd_minutes`, at most `MINUTE_WINDOW_MAX_DAYS` a request),
Binance for `.CC` (`market_data.binance_minutes`) — and MERGES what comes back
into the store, so windows accumulate and a refetched minute replaces the old
one. `fine_between` returns what the fill plan reads.

THE FEEDS ARE NOT SPLICED. The vendor's FX 1-minute feed is a different feed
from its 1h bars (research/HANDOVER-F14-fx-aligned-candle.md section 3), and
Binance is not the venue the estate would trade crypto on. A minute here is
used only to PRICE a fill inside a bar of the series being judged; it is never
appended to that series, and the store names its vendor on every file.

The loop never fetches minutes itself: a fetch is an act
(`scripts/fetch_minute_bars.py`), so the call budget is spent deliberately,
and a window the store does not cover falls back to the next close, named.

R1 PROVENANCE: `MINUTE` is definitional. The windows are the vendor's own
limits, read from `market_data` (never restated here).

DETERMINISM: no clock is read; `fetched_on` is a parameter.
"""

from __future__ import annotations

import bisect
import datetime as _dt
import pathlib
from typing import Dict, List, Optional, Sequence, Tuple

UTC = _dt.timezone.utc
VERSION = "minute-bars-1"
MINUTE = _dt.timedelta(minutes=1)
STAMP = "%Y-%m-%d %H:%M"


class MinuteBarsMisuse(ValueError):
    """The question cannot be asked as posed."""


def _dir(cache_dir=None) -> pathlib.Path:
    from adaptive_apex.data_vendors import market_data as md
    return pathlib.Path(cache_dir) if cache_dir else md.CACHE / "minutes"


def path_for(symbol: str, cache_dir=None) -> pathlib.Path:
    safe = symbol.replace("/", "-").replace(".", "_")
    return _dir(cache_dir) / f"{safe}_1m.csv"


def vendor_for(symbol: str) -> str:
    return "binance-public-klines-1m" if symbol.upper().endswith(".CC") else "eodhd-intraday-1m"


def _parse(rows) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for r in rows:
        try:
            v = float(r["close"])
        except (KeyError, TypeError, ValueError):
            continue
        if v > 0:
            out[r["close_at"][:16]] = v
    return out


def read(symbol: str, cache_dir=None) -> List[Tuple[_dt.datetime, float]]:
    """Every stored minute of `symbol`, sorted by close instant (UTC)."""
    from adaptive_apex.data_vendors import market_data as md
    p = path_for(symbol, cache_dir)
    if not p.exists():
        return []
    got = md._read_cached(p, _parse)
    return sorted((_dt.datetime.strptime(k, STAMP).replace(tzinfo=UTC), v)
                  for k, v in got.items())


def merge(symbol: str, minutes: Sequence[Tuple[_dt.datetime, float]], *,
          fetched_on: str, cache_dir=None) -> Dict[str, int]:
    """Merge `minutes` (close instant, close) into the store and publish it.
    A minute already stored is REPLACED by the newer fetch. Returns counts."""
    from adaptive_apex.data_vendors import market_data as md
    p = path_for(symbol, cache_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    have = {t.strftime(STAMP): v for t, v in read(symbol, cache_dir)}
    before = len(have)
    replaced = 0
    for t, v in minutes:
        if not v or v <= 0:
            continue
        k = t.astimezone(UTC).strftime(STAMP)
        if k in have and have[k] != v:
            replaced += 1
        have[k] = float(v)
    keys = sorted(have)
    text = "close_at,close\n" + "\n".join(f"{k},{have[k]}" for k in keys)
    sidecar = {"symbol": symbol, "vendor": vendor_for(symbol), "interval": "1m",
               "keyed_by": "the minute's CLOSE instant, UTC (start + 1 minute)",
               "fetched_on": fetched_on, "bars": len(keys),
               "first": keys[0] if keys else None,
               "last": keys[-1] if keys else None, "version": VERSION,
               "note": ("prices FILLS inside a bar of the series being judged "
                        "(CL-517); never spliced into that series")}
    md._publish(p, text, sidecar, indent=1)
    return {"stored": len(keys), "added": len(keys) - before, "replaced": replaced}


def fetch_window(symbol: str, start: _dt.datetime, end: _dt.datetime, *,
                 fetched_on: str, cache_dir=None) -> Dict[str, int]:
    """Ask the symbol's vendor for its 1-minute bars over [start, end) and
    merge them. EODHD is asked in windows of at most its own limit."""
    from adaptive_apex.data_vendors import market_data as md
    if end <= start:
        raise MinuteBarsMisuse("an empty window")
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    got: List[Tuple[_dt.datetime, float]] = []
    if symbol.upper().endswith(".CC"):
        for open_ms, close, _ in md.binance_minutes(
                symbol, int(start.timestamp() * 1000), int(end.timestamp() * 1000)):
            got.append((_dt.datetime.fromtimestamp(open_ms / 1000, UTC) + MINUTE, close))
    else:
        span = _dt.timedelta(days=md.MINUTE_WINDOW_MAX_DAYS)
        cur = start
        while cur < end:
            stop = min(cur + span, end)
            for r in md.eodhd_minutes(symbol, int(cur.timestamp()), int(stop.timestamp())):
                ts, c = r.get("timestamp"), r.get("close")
                if ts is None or c is None:
                    continue
                got.append((_dt.datetime.fromtimestamp(int(ts), UTC) + MINUTE, float(c)))
            cur = stop
    counts = merge(symbol, got, fetched_on=fetched_on, cache_dir=cache_dir)
    counts["fetched"] = len(got)
    return counts


def fine_between(minutes: Sequence[Tuple[_dt.datetime, float]],
                 t0: _dt.datetime, t1: _dt.datetime
                 ) -> List[Tuple[_dt.datetime, float]]:
    """The stored minutes closing in (t0, t1], from a sorted `read` result."""
    keys = [t for t, _ in minutes]
    lo = bisect.bisect_right(keys, t0)
    hi = bisect.bisect_right(keys, t1)
    return list(minutes[lo:hi])


def coverage(minutes: Sequence[Tuple[_dt.datetime, float]]) -> Optional[Tuple[str, str]]:
    """(first, last) close instants stored, or None."""
    if not minutes:
        return None
    return minutes[0][0].strftime(STAMP), minutes[-1][0].strftime(STAMP)
