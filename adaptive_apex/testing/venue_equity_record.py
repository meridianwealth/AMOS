"""The dated record of each venue book's GBP equity, so a past S1-6 reading can be priced at its own window.

THE GAP THIS CLOSES (F357 / CL-1502, residual of CL-1173; session A15, 2026-12-24)
-----------------------------------------------------------------------------------
`scripts/t2_live_run.py` overwrites `data/tester/t2_status.json` every run, so the venue books' equity existed
only as of the newest run. Stage-1's S1-6 (`health/milestone_score.read_continuation`) prices S1-1's latest
window at "the deployed capital", and S1-1's windows are 63-date blocks that can end up to 63 book dates before
the run day, so S1-6 priced a window at a capital the book may not have held then, and since addendum 1838 it
says so. A past reading could not be reproduced: the snapshot it read is gone. 17 CFR 275.204-2(a)(16) and GIPS
2020 1.A.25 (research/R-F357-book-input-records.md section 2) both ask that a performance figure be
recomputable from records kept as of its own period.

WHAT IT IS. One JSON row per venue per T2 run, appended (never rewritten) to `data/tester/venue_equity.jsonl`:
{"as_of", "venue", "equity_gbp", "state", "why", "by"}. `equity_gbp` is the run's `read_book` reading for the
venue, None when the book was UNMEASURED or not SIZED (its `why` kept, never a zero: R4 clause (c)).

HOW IT IS READ. `window_equity(root, start, end)`: the newest run day D with start <= D <= end that the record
holds; on D, the LAST row per venue (a re-run of the same day supersedes the earlier row, both kept). The sum
over EVERY venue recorded on D (CL-1126), or None naming each venue without a finite equity. A record with no
row inside the window answers None, and the reader falls back to the snapshot and says it is not the window's
own capital, as before. No nearest-date match outside the window, so no age bound is introduced.

THE WRITE IS FAIL-OPEN (amos-assistant's condition, 2026-12-24): `record_book_guarded` runs after the run has
written its own status, catches everything, and returns why it did not write. A failed append costs this
record one day; it never stops or delays the run.

LIMITS, stated. It records forward from its first run: windows before that have no row and read the snapshot,
said by name. The equity is the book's reading at the run's `as_of` (the bankroll plus fill P&L, `venue_book`),
not an intraday figure. Determinism: no clock; `as_of` is the run's.
"""
from __future__ import annotations

import json
import math
import os
from typing import Callable, Mapping, Optional, Tuple

RECORD_REL = os.path.join("data", "tester", "venue_equity.jsonl")
WRITER = "scripts/t2_live_run.py"


def rows_for(as_of: str, book: Mapping[str, Mapping]) -> list:
    """One row per venue of a T2 run's `framework.book`, sorted by venue."""
    out = []
    for venue, v in sorted((book or {}).items()):
        rd = (v or {}).get("reading") or {}
        x = rd.get("equity_gbp")
        ok = isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        out.append({"as_of": str(as_of)[:10], "venue": str(venue), "equity_gbp": float(x) if ok else None,
                    "state": rd.get("state") if rd else None,
                    "why": None if ok else (rd.get("why") or (v or {}).get("why") or "no reading"),
                    "by": WRITER})
    return out


def record_book(root: str, as_of: str, book: Mapping[str, Mapping], *,
                append: Optional[Callable[[str, str], object]] = None, path: Optional[str] = None) -> int:
    """Append the run's rows to the record under `root` (or at `path`: the T2 run passes the folder of its own
    status file, so a run redirected to a scratch folder writes its record there too); returns how many."""
    if append is None:
        from adaptive_apex.governance.locked_append import append_line as append
    path = path or os.path.join(root, RECORD_REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rows = rows_for(as_of, book)
    for r in rows:
        append(path, json.dumps(r, sort_keys=True))
    return len(rows)


def record_book_guarded(root: str, as_of: str, book: Mapping[str, Mapping], **kw) -> Tuple[int, Optional[str]]:
    """`record_book`, fail-open: (rows written, None) or (0, why it did not write). Never raises."""
    try:
        return record_book(root, as_of, book, **kw), None
    except Exception as exc:  # noqa: BLE001 - the run's order path must never stop on this record
        return 0, f"venue equity record not written: {type(exc).__name__}: {exc}"


def window_equity(root: str, start: str, end: str) -> Tuple[Optional[float], Optional[str], str]:
    """(GBP equity summed over every venue, the run day D it was read on, why) for the newest D inside
    [start, end]; (None, None, why) when the record holds no row inside the window; (None, D, why) when a
    venue on D carries no finite equity."""
    path = os.path.join(root, RECORD_REL)
    if not os.path.exists(path):
        return None, None, "no dated equity record exists"
    from adaptive_apex.governance.jsonl_rows import rows as _rows   # CL-544: crash residue skipped and named
    by_day: dict = {}
    for r in _rows(path):
        d = str(r.get("as_of", ""))[:10]
        if d and start[:10] <= d <= end[:10] and r.get("venue"):
            by_day.setdefault(d, {})[str(r["venue"])] = r
    if not by_day:
        return None, None, f"no dated equity record covers {start}..{end}"
    d = max(by_day)
    vals, missing = [], []
    for venue, r in sorted(by_day[d].items()):
        x = r.get("equity_gbp")
        if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x):
            vals.append(float(x))
        else:
            missing.append(venue)
    if missing:
        return None, d, f"venue book(s) {', '.join(missing)} carry no measured equity on {d} (dated record)"
    return sum(vals), d, ""
