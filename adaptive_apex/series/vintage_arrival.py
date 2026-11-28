"""When an EODHD intraday bar ARRIVED, read from the vintage ledger: no new writer,
no new store.

F14 / R-F14L-2, PROVISIONAL (Hussain's direction of ledger 0766b79b: READY
ruling-held asks are built provisionally and he reviews them after; the ask's
note research/R-F14-lookahead-latency.md reads READY, results c46a07b5).

THE GAP (R3). The vintage ledger is the only arrival record with volume
(330,371 rows, the note's step 1), but each row kept the newest bar only as a
DATE (`fingerprint` truncates it to ten characters), so it could not bound when
an intraday bar arrived. `market_data._record_vintage` now also writes
`last_stamp`, the newest bar's full stamp; this module reads the rows as
`publication_lag.Sighting`s and hands them to that module's own `summarise`.

THE CLOSE OF A BAR, from its stamp (`research/intraday_session.py`, measured
2026-11-03): an EODHD intraday stamp is the bar's START. A 1h bar closes one
hour after it; the 15m file is every third 5-minute bar BY POSITION, stamped
with that 5-minute bar's start, so it closes FIVE minutes after its stamp; a
5m bar five minutes; a 1m bar one minute.

WHAT IT MEASURES AND WHAT IT DOES NOT, stated with the ask's results: a row is
a fetch, so a lag read from it is when WE SAW the bar, an upper bound on when it
arrived by up to one gap between fetches (`publication_lag` reports that gap as
the resolution). At two to six fetches a day the bound is wide; the ask's own
pre-registration found its coverage criterion too weak to judge it. Rows written
before `last_stamp` existed are not observations and are skipped, never read as
a lag of zero. Daily files are out of scope: their close needs a session
calendar this reader does not hold.

DETERMINISM: no clock is read.
"""
from __future__ import annotations

import datetime as _dt
import pathlib
from typing import Iterable, List, Mapping, Optional

from adaptive_apex.runtime import publication_lag as _pl

VENDOR = "eodhd-intraday"
SOURCE = "eodhd-intraday"

#: Seconds from an EODHD intraday stamp (the bar's start) to the bar's close,
#: by the cache file's interval suffix (research/intraday_session.py).
CLOSE_AFTER_STAMP_S = {"1h": 3600, "15m": 300, "5m": 300, "1m": 60}


def interval_of(file_name: str) -> Optional[str]:
    stem = pathlib.Path(file_name).stem
    tail = stem.rsplit("_", 1)[-1]
    return tail if tail in CLOSE_AFTER_STAMP_S else None


def _utc(text: str) -> _dt.datetime:
    t = _dt.datetime.fromisoformat(str(text).replace(" ", "T"))
    return t.replace(tzinfo=_dt.timezone.utc) if t.tzinfo is None else t.astimezone(_dt.timezone.utc)


def sightings(rows: Iterable[Mapping], *, symbol: str) -> List[_pl.Sighting]:
    """One sighting per row of one file's ledger that carries `last_stamp`,
    `observed_at` and the intraday vendor: polled at the row's `observed_at`,
    returning the newest bar it held, by that bar's close."""
    out = []
    for r in rows:
        if r.get("vendor") != VENDOR or not r.get("last_stamp") or not r.get("observed_at"):
            continue
        interval = interval_of(r.get("file") or "")
        if interval is None:
            continue
        try:
            close = _utc(r["last_stamp"]) + _dt.timedelta(seconds=CLOSE_AFTER_STAMP_S[interval])
            polled = _utc(r["observed_at"])
        except (TypeError, ValueError):
            continue
        if close > polled:
            continue          # a bar still forming when fetched is not a closed bar
        out.append(_pl.Sighting(source=SOURCE, symbol=symbol, interval=interval,
                                polled_at=polled, closes=(close,)))
    return out


def summary(ledgers: Mapping[str, Iterable[Mapping]]) -> dict:
    """{source: LagSummary} over many files' ledgers, keyed by symbol."""
    sights: List[_pl.Sighting] = []
    for symbol, rows in ledgers.items():
        sights.extend(sightings(rows, symbol=symbol))
    return _pl.summarise(sights)
