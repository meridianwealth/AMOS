"""F03 / CL-1026 (session A1, 2026-12-02): a bar the vendor's OWN two records
agree was no trading day is not a price. Research, measurements and the
route: `research/R-CL1026-zero-volume-bars.md`.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
EODHD serves two daily products per instrument, and the estate caches both:
`{stem}_daily.csv` (the series the creation loop judges, refetched by it) and
`{stem}_ohlcv.csv` (open/high/low/close/adjusted_close/volume). For
NOVO-B.CO they disagree on which days exist: the `_ohlcv` file carries 55
bars, 2001-04-12 to 2006-06-05, on Danish exchange holidays (Easter, Christmas,
Whit Monday, Constitution Day), every one with volume 0.0 and 48 of them at
about 2x both neighbours (2003-04-17 `480.0,480.0,480.0,480.0,15.1158,0.0`
after 2003-04-16 `...240.0,7.5579,12064000.0`), and the `_daily` file has none
of those dates (measured on the live cache 2026-12-02,
`research/measure_cl1026_sibling_absent.py`).

What the estate does in the gap's absence: the creation loop is not reached
(it judges `_daily`, which omits the dates; `research/measure_cl1026_reach.py`),
but `adjusted_source.resolve` — the money-path reader of g4's held book,
T2's metrics and `cache_provenance.data_file_for` (CL-279) — chooses between
the two files by last-bar date ALONE, and on a tie it takes `_ohlcv`. So a
reader is switched onto the file carrying the holidays at 2x by nothing more
than which file was refreshed last, and says nothing about it. Today NOVO's
`_daily` is one bar newer, so it is not; 8 of the 9 stems the CL-97 side
finding named DO resolve to `_ohlcv` today.

WHAT THIS RULE DOES
===================
`drop` removes an `_ohlcv` bar only where TWO vendor records agree the day
did not trade: its own volume is exactly zero, AND the same vendor's other
daily product for the stem does not carry the date, inside that product's
own span. The dates are DROPPED, not set to a value, so the series becomes
the one the vendor's daily product already describes (its dates), and every
dropped bar is recorded with its original value.

WHY NOT A THRESHOLD, AND WHY NOT ZERO VOLUME ALONE (measured, the same note):
zero volume alone is "not reported" far more often than "no trade" — every
FX file reports 0, and crypto eras before volume was recorded do too — so a
zero-volume rule alters 26,211 bars on the served series, 1,651 of them days
the instrument's own 1h file shows moving. A "far from both neighbours"
line (0.3 in log) on top catches 71 bars there, mostly crypto eras with no
volume at all, and none of NOVO's (they are not on the served series). The
two-record rule drops 55 bars in 1 of 435 file pairs: exactly NOVO's.

STATED LIMITS: a stem with no `_daily` sibling is not judged (recorded as
NOT_JUDGED, nothing dropped: one record is not two); a zero-volume bar the
sibling DOES carry is kept, so a holiday both products carry is not caught
(none measured); bars the sibling lacks that carry volume are kept (4
measured, all NOVO). Deterministic: no clock, no randomness, no I/O except
`read_volumes`, which reads only the file it is given.
"""
from __future__ import annotations

import csv
import pathlib
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

RULE = "vendor_non_trading"
RULE_VERSION = 1

DROPPED = "DROPPED"          # at least one bar both records call no trading day
CLEAN = "CLEAN"              # judged, nothing to drop
NOT_JUDGED = "NOT_JUDGED"    # a record was missing: nothing dropped, the reason named
STATES = (DROPPED, CLEAN, NOT_JUDGED)


def read_volumes(path) -> Dict[str, float]:
    """{date: volume} from an `_ohlcv` file; a row without a readable volume
    is left out (an unread volume is never a zero)."""
    out: Dict[str, float] = {}
    try:
        with pathlib.Path(path).open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    out[str(r["date"])[:10]] = float(r["volume"])
                except (KeyError, TypeError, ValueError):
                    continue
    except OSError:
        return {}
    return out


def drop(rows: Sequence[Tuple[str, float]], volumes: Optional[Mapping[str, float]],
         sibling_dates: Optional[Iterable[str]], *, sibling: str = "") -> Tuple[List[Tuple[str, float]], dict]:
    """(kept rows, reading). `rows` are the `_ohlcv` file's (date, value);
    `volumes` its own {date: volume}; `sibling_dates` the dates the vendor's
    other daily product carries. A bar is dropped only when its volume is
    exactly 0.0 AND its date lies inside the sibling's span AND the sibling
    lacks it. Either record absent: nothing is dropped, and the reading says
    which was missing."""
    s = [(str(d)[:10], v) for d, v in rows]
    reading = {"rule": RULE, "rule_version": RULE_VERSION, "sibling": sibling}
    if not volumes:
        return s, {**reading, "state": NOT_JUDGED, "why": "no volume record for the file",
                   "dropped": []}
    sib = {str(d)[:10] for d in (sibling_dates or ())}
    if not sib:
        return s, {**reading, "state": NOT_JUDGED,
                   "why": "no sibling daily product to corroborate a zero volume",
                   "dropped": []}
    lo, hi = min(sib), max(sib)
    kept, dropped = [], []
    for d, v in s:
        if volumes.get(d) == 0.0 and lo <= d <= hi and d not in sib:
            dropped.append({"date": d, "original": v, "volume": 0.0})
        else:
            kept.append((d, v))
    return kept, {**reading, "state": DROPPED if dropped else CLEAN,
                  "why": (f"{len(dropped)} bar(s) with zero volume that {sibling or 'the sibling'} "
                          f"does not carry" if dropped else "no bar both records call non-trading"),
                  "span": [lo, hi], "dropped": dropped}
