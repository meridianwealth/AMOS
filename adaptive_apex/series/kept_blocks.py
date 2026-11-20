"""The year blocks a restating fetch REPLACED, kept so the replaced vintage can be
rebuilt.

F14 / R-F14L-1, PROVISIONAL (Hussain's direction of ledger 0766b79b: READY
ruling-held asks are built provisionally and he reviews them after; the ask's
note research/R-F14-lookahead-latency.md reads READY, results c46a07b5).

THE GAP (R3). The vendor changed served bars on 333 US daily series in 35 days
(the note's step 1), and a cache file is replaced whole on each fetch, so no
value a past decision read could be rebuilt: the vintage ledger records THAT a
year changed (its block digests), never what it said.

WHAT THIS DOES. When a fetch of a daily or OHLCV file restates its history
(`fingerprint.Change.history_differs`), the replaced file's lines for every
changed year (and, on a RESPANNED file, every year before the new first bar)
are written to `kept/<stem>.<previous digest>.csv` beside the ledger, once and
never over another file. The vintage row names the file, the years, the line
count and a digest. The new body with the kept years put back IS the replaced
body; the planted measurement found 0 mismatches in 14,000 rebuilds at about
1.1 KB per series a day.

WHAT IT REFUSES. A replaced text whose whole digest is not the previous row's
keeps nothing: a block taken from a file the ledger does not describe would
rebuild the wrong history. The refusal is the row's field, never a raise.

This module is the kept file's only writer; `market_data` calls it, so the
cache module keeps its one write site, the cache pair in `_publish`.
"""
from __future__ import annotations

import hashlib
import pathlib

from adaptive_apex.series import fingerprint as _fp

#: Daily and OHLCV only; intraday is excluded until a per-row design is costed
#: (about 20 MB a day against 52 GB, the note's step 3).
KEEP_SUFFIXES = ("_daily.csv", "_ohlcv.csv")
FOLDER = "kept"


def keepable(path) -> bool:
    return pathlib.Path(path).name.endswith(KEEP_SUFFIXES)


def keep(ledger_dir, stem: str, replaced: str, prev, change) -> dict:
    """Write the replaced year blocks, once; return the vintage row's `kept`."""
    old = _fp.fingerprint_text(replaced)
    if old.digest != prev.digest:
        return {"refused": "the replaced file is not the previous vintage",
                "replaced_digest": old.digest, "previous_digest": prev.digest}
    body = _fp.csv_body_lines(replaced)
    years = set(change.changed_years)
    if change.kind == "RESPANNED":
        new_first = change.new_first or ""
        years |= {ln[:4] for ln in body if ln[:10] < new_first}
    lines = [ln for ln in body if ln[:4] in years]
    header = replaced.replace("\r\n", "\n").split("\n", 1)[0]
    text = "\n".join([header] + lines) + "\n"
    folder = pathlib.Path(ledger_dir) / FOLDER
    target = folder / f"{stem}.{prev.digest}.csv"
    if not target.exists():
        # Kill-safe (F98 / CL-336): staged whole and renamed into place; written
        # only where none exists, never over one.
        from adaptive_apex.runtime import durable_replace as _dr
        folder.mkdir(parents=True, exist_ok=True)
        _dr.write_text(str(target), text, encoding="utf-8", newline="")
    return {"file": f"{FOLDER}/{target.name}", "years": sorted(years), "lines": len(lines),
            "digest": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}
