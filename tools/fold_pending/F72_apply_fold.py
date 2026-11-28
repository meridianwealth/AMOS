"""F72 FILL-CAPTURE-UNSCHEDULED: write row L66 and CL-227's Status cell.

Proves every pre-existing line byte-identical and REFUSES rather than writes
on any mismatch (the fold protocol, rule 2). Row by row, never a blanket
replace. Adapted from F77's apply script. L66 is the next free L row on
2026-10-16 (L65 is F77's); the row is inserted after the highest L row
present when it runs, so a peer's row landing first is kept, and an existing
L66 refuses so the id is re-chosen rather than duplicated.

    py -3.14 tools/fold_pending/F72_apply_fold.py <addendum N> [--write]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
N = int(sys.argv[1])
WRITE = "--write" in sys.argv
SEQ = "L66"

ITEM = "The venue fill capture ran in no loop and the book read coverage off the fills (CL-227)"
assert len(ITEM) <= 120, len(ITEM)

ROW = (f"| {SEQ} | DONE | CR-FILL-CAPTURE-LOOP | {ITEM} | engineering | BUILT 2026-10-16 (addendum {N}). "
       "`scripts/capture_venue_telemetry.py` is the standing loop `fill_capture` in `scripts/daemon_manager.py` "
       "(hourly, the consumer's cadence; read-only; in the ghost pattern); every cycle writes one RUN RECORD per "
       "venue (OK / UNREACHABLE / NO_CREDENTIALS, the error TYPE only) and `adaptive_apex/connectors/fill_capture.py` "
       "`coverage_for` makes the newest OK run the venue's watermark - a quiet cycle covers its hour, a failed one "
       "covers nothing, the fill rows' `captured_on` stays a floor; Kraken is PAGED by cursor from the newest held "
       "instant (the one-page read lost fills); IBKR is asked for its 7-day maximum and two OK runs further apart "
       "than that are a HOLE the book refuses by name (R-F72-3). `adaptive_apex/testing/venue_book.py` reads it and "
       "every reading carries `covered_at`. Live: the Kraken account held 11 fills, the store 7 - four missed since "
       "2026-08-28. R-F72-1..3 provisional, break-tested, sent to amos-assistant. "
       "**LEFTOVERS:** a hole on a bounded venue has no backfill act - `CL-280`; the IBKR arm records UNREACHABLE "
       "until the gateway login Hussain deferred on 2026-09-23 - `LIMIT - by ruling`; the capture and the tester "
       "are not phase-locked, so a reading is up to one cycle stale within the day and says so in `covered_at` - "
       "`LIMIT - by design`; J6's pre-registered cadence statistic could not separate the cadences and J6b was "
       "added post-hoc, marked - `LIMIT - measured, in the research note §6` | nothing blocks it | 2 | testing | "
       "M14 | `tests/test_f72_fill_capture.py` (23); `tests/test_f02_wiring.py` (one test edited by function "
       "identity) | `scripts/mc_f72_fill_capture.py` GREEN (seeds 7272, 7273, fresh 20261016; 4 of 4 plants RED "
       f"over 15,734 opportunities) | addendum {N} |")

NOTE = ("the capture is the standing loop `fill_capture` (hourly, read-only, in the ghost pattern) and its RUN "
        "RECORD is the book's coverage: a quiet cycle covers its hour, a failed one covers nothing, a bounded "
        "venue's hole is refused by name (R-F72-3); Kraken is paged from the newest held instant; the live account "
        "held 11 fills against the store's 7. `scripts/mc_f72_fill_capture.py` GREEN, 4 of 4 plants RED. CL-280 "
        "(no backfill act for a hole) logged OPEN to its own cluster F80")

text = VAULT.read_text(encoding="utf-8")
lines = text.split("\n")
out, changed = [], 0
anchor = None
row_re = re.compile(r"^\| L(\d+) \|")
want = int(SEQ[1:])
best = -1
for ln in lines:
    if ln.startswith(f"| {SEQ} |"):
        sys.exit(f"REFUSED: an {SEQ} row already exists")
    if ln.startswith("| **CL-227** |"):
        if not ln.rstrip().endswith("| OPEN |"):
            sys.exit(f"REFUSED: CL-227's Status cell is not OPEN: {ln[-80:]!r}")
        ln = (ln.rstrip()[: -len("OPEN |")]
              + f"~~OPEN~~ FOLDED 2026-10-16 as `CR-FILL-CAPTURE-LOOP` ({SEQ}, addendum {N}) - {NOTE} |")
        changed += 1
    out.append(ln)
    m = row_re.match(ln)
    if m and int(m.group(1)) < want and int(m.group(1)) > best:
        best, anchor = int(m.group(1)), len(out)
if changed != 1:
    sys.exit("REFUSED: CL-227's row not found")
if anchor is None or best < want - 4:
    sys.exit(f"REFUSED: no L{want - 4}+ row to anchor after (highest {best})")
out.insert(anchor, ROW)
old = lines
new = out[:anchor] + out[anchor + 1:]
assert len(old) == len(new), (len(old), len(new))
diff = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
assert len(diff) == 1 and old[diff[0]].startswith("| **CL-227** |"), diff
print(f"PROVED: {len(old)} pre-existing lines, 1 Status cell changed, 1 row inserted after L{best} "
      f"(line {anchor + 1})")
if WRITE:
    # bytes, never write_text: on Windows it rewrites every line ending to CRLF
    VAULT.write_bytes("\n".join(out).encode("utf-8"))
