"""ORIGIN time versus OBSERVED time — one convention for every market event.

F14 / CL-72 (estate-wide; the convention is engineering's, the clock ruling
stands as R-TB-3 / R-TB-4 of 2026-08-14, and the session calendars were ruled
by Hussain on 2026-10-16, ledger addendum 768).

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** a rule that a record's time is the DATA's time. Four
venue adapters stamped `"ts": time.time()` — the moment WE polled — on a
ticker the venue may not have moved since (`execution/live_kraken_adapter.py`
and `connectors/{kraken,binance,ibkr}_adapter.py`). `runtime/data_integrity.py`
then judged the spacing of those stamps, so it could see a missed poll and
never a frozen price: `scripts/mc_connectivity.py` (addendum 452) measured
0.39 stale entries a world on our clock and 0.00 on the price's own age.

**What this does that no check requires:** it keeps BOTH times on every
event, under fixed names, with the basis of the origin stated — so a reader
can tell "the venue said so" from "we inferred it", and can measure the skew
between them rather than lose it.

THE CONVENTION
==============
``ts``           the ORIGIN time (epoch seconds): when the data was true at
                 its source. OpenTelemetry's ``Timestamp`` — *"Time when the
                 event occurred measured by the origin clock"* (A, the OTel
                 logs data model); Dataflow's event time (Akidau et al.,
                 PVLDB 2015, A).
``observed_at``  OUR clock at the poll. OpenTelemetry's ``ObservedTimestamp``
                 — *"Time when the event was observed by the collection
                 system"*; Dataflow's processing time. Never read by a
                 freshness rule.
``ts_basis``     how ``ts`` was established:

    VENUE_TIME       the venue stamped it (IBKR's snapshot ``_updated``).
    UNCHANGED_SINCE  the venue supplies no time (Kraken's REST Ticker carries
                     none — docs.kraken.com, Ticker fields a, b, c, v, p, t,
                     l, h, o; Binance's book ticker the same). ``ts`` is the
                     first moment WE saw this exact content: the explicit
                     unchanged-counter CL-72's own remedy names *"where the
                     venue supplies none"*. It is an observer's inference and
                     says so; it cannot be EARLIER than the truth, so an age
                     read from it never under-states staleness by more than
                     one poll.

A record with no origin time is UNDATED: ``data_integrity`` refuses an event
without ``ts`` as FIELD_MISSING, never defaulting it to now.

WHY NOT THE LAST TRADE'S TIME. Kraken's Trades endpoint dates the last trade,
but a quiet market's last trade can be old while its quotes are live (the
non-trading premise, Lo & MacKinlay 1990, A — cited from the abstract).
Measured on the venue 2026-10-19 (330 polls, BTC/ETH/XRP): the last trade's
age reached 32 s while the Ticker content changed on all but 20 polls, never
staying identical for more than 2 polls in a row. The venue's own Spread and
Trades times would cost two more requests a poll on the live path; the
content counter costs none.
"""

from __future__ import annotations

import hashlib
import json
from typing import Dict, Mapping, Optional, Tuple

ORIGIN = "ts"
OBSERVED = "observed_at"
BASIS = "ts_basis"

VENUE_TIME = "VENUE_TIME"
UNCHANGED_SINCE = "UNCHANGED_SINCE"
BASES = (VENUE_TIME, UNCHANGED_SINCE)


def _digest(content) -> str:
    try:
        text = json.dumps(content, sort_keys=True, default=str)
    except (TypeError, ValueError):
        text = repr(content)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class UnchangedSince:
    """Per-key memory of WHEN the current content was first seen.

    One instance per adapter. `first_seen(key, content, observed_at)` returns
    the observed moment at which this exact content first appeared for the
    key; a change of content resets it to now."""

    def __init__(self):
        self._seen: Dict[str, Tuple[str, float]] = {}

    def first_seen(self, key: str, content, observed_at: float) -> float:
        d = _digest(content)
        prior = self._seen.get(key)
        if prior is not None and prior[0] == d:
            return prior[1]
        self._seen[key] = (d, float(observed_at))
        return float(observed_at)


def stamp(event: dict, *, observed_at: float,
          venue_time: Optional[float] = None,
          content=None, tracker: Optional[UnchangedSince] = None,
          key: Optional[str] = None) -> dict:
    """Write the convention onto `event` and return it.

    `venue_time` (epoch seconds) wins when the venue supplied one; otherwise
    `tracker` dates the content. Neither present is a misuse: an event must
    not leave an adapter without an origin, and defaulting to `observed_at`
    is the defect this module exists to remove."""
    event[OBSERVED] = float(observed_at)
    if venue_time is not None:
        event[ORIGIN] = float(venue_time)
        event[BASIS] = VENUE_TIME
        return event
    if tracker is None:
        raise ValueError("no venue time and no unchanged-content tracker: "
                         "the event would leave the adapter UNDATED")
    event[ORIGIN] = tracker.first_seen(key or str(event.get("symbol")),
                                       content, observed_at)
    event[BASIS] = UNCHANGED_SINCE
    return event


def origin_age(event: Mapping) -> Optional[float]:
    """Seconds between the data's own time and our observation of it; None
    for an event that carries no observation (a replayed bar, whose `ts` is
    its own and whose staleness is judged by its sequence instead)."""
    try:
        return float(event[OBSERVED]) - float(event[ORIGIN])
    except (KeyError, TypeError, ValueError):
        return None


def venue_time_ms(value) -> Optional[float]:
    """A venue's epoch-milliseconds field to epoch seconds, or None."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v / 1000.0 if v > 1e11 else v
