"""The per-day P-R34 label history — the store `apply_hysteresis` reads.

**THE GAP, NAMED BEFORE THE BUILD (R3; F327 / CL-1410).** P-R34 flips a
timeframe label only after five consecutive days on the other side, and
`timeframe_labels.apply_hysteresis` implements that rule — but no store kept
yesterday's label, so the stamps could only call `raw_label`: every label in
`targeting_table.json` was one day's raw read, and the table is overwritten
daily, so flips could not even be counted (measured 2026-12-10,
research/R-FABRIC-CONTRACT-2026-12-10.md section 5, C-O4). What the system
did in its absence: a label could flip every day on noise, and creation's
try-order (`creation_feedback.prior_order`, which reads the 1d label)
followed it.

**WHAT THIS IS.** An append-only JSONL beside the targeting table, one row
per (day, instrument, venue, bar): the RAW read and its basis. The standing
label is not stored; `timeframe_labels.standing_from_history` derives it
from these rows on every read, so a standing label and the reads it rests
on can never disagree, and every flip is countable by replay. Rows are
appended through `governance/locked_append.append_line` (one whole row
under the sidecar lock: F200 / CL-100's rule for a multi-writer store).
A same-day re-run appends again; the replay keeps the later read of a day.

**WHAT IT DOES NOT DO.** It labels 1d only (the sentinel reads daily
closes); it never estimates an intraday label. A line that does not parse
is COUNTED and returned, never silently dropped and never fatal to a tick.

DETERMINISM: the day is supplied by the caller; no clock is read.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from adaptive_apex.governance.jsonl_rows import read_rows, tell
from adaptive_apex.governance.locked_append import append_line
from adaptive_apex.prospecting.timeframe_labels import (
    SUITABLE,
    UNMEASURED,
    UNSUITABLE,
    TimeframeLabelMisuse,
)

#: The store's file name, beside the targeting table it describes.
STORE_NAME = "timeframe_label_history.jsonl"

Key = Tuple[str, str, str]   # (instrument, venue, bar)


def store_beside(table_path) -> Path:
    """The history store for a targeting table: same folder, so a test's
    temporary table gets a temporary history and the live table the live
    one."""
    return Path(table_path).with_name(STORE_NAME)


def load(path) -> Tuple[Dict[Key, List[Tuple[str, str]]], int]:
    """Every recorded raw read, `{(instrument, venue, bar): [(day, raw)]}`
    in file order, and the number of lines that did not parse. An absent
    store is an empty history (the first tick)."""
    # CL-544: a standing loop's row-store reader goes through jsonl_rows, so
    # a hard stop's NUL tail or a torn last line is named, never raised.
    got = read_rows(path)
    tell(got)
    out: Dict[Key, List[Tuple[str, str]]] = {}
    bad = len(got.unreadable)
    for r in got.rows:
        try:
            key = (str(r["instrument"]), str(r["venue"]), str(r["bar"]))
            day, raw = str(r["day"]), str(r["raw"])
        except (KeyError, TypeError):
            bad += 1
            continue
        if raw not in (SUITABLE, UNSUITABLE, UNMEASURED):
            bad += 1
            continue
        out.setdefault(key, []).append((day, raw))
    return out, bad


def record(path, *, day: str,
           rows: Iterable[Tuple[str, str, str, str, str]]) -> int:
    """Append one row per `(instrument, venue, bar, raw, basis)` for `day`.
    Returns the number of rows written."""
    n = 0
    for instrument, venue, bar, raw, basis in rows:
        if raw not in (SUITABLE, UNSUITABLE, UNMEASURED):
            raise TimeframeLabelMisuse(f"unknown raw label {raw!r}")
        append_line(path, json.dumps(
            {"day": day, "instrument": instrument, "venue": venue,
             "bar": bar, "raw": raw, "basis": basis},
            sort_keys=True, ensure_ascii=False))
        n += 1
    return n
