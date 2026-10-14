"""F77 BREADTH-RECORD-UNSCHEDULED: write row L65 and CL-248's Status cell.

Proves every pre-existing line byte-identical and REFUSES rather than writes
on any mismatch (the fold protocol, rule 2). Row by row, never a blanket
replace. Adapted from F13's apply script. L65 was agreed with the live peers
on 2026-10-14 (F73 keeps L63, F08 takes L64); the row is inserted after the
highest L row present when it runs, so a peer's row landing first is kept.

    py -3.14 tools/fold_pending/F77_apply_fold.py <addendum N> [--write]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
N = int(sys.argv[1])
WRITE = "--write" in sys.argv

ITEM = "R5's yearly breadth record had no scheduler, no due date and no alarm (CL-248)"
assert len(ITEM) <= 120, len(ITEM)

ROW = (f"| L65 | DONE | CR-BREADTH-RECORD-SCHEDULED | {ITEM} | engineering | BUILT 2026-10-14 (addendum {N}). "
       "`adaptive_apex/health/breadth_schedule.py`: due ANCHORED to the first record's anniversaries; the nightly "
       "TAKES the record on the first night a period is open (`tools/breadth.py record --scheduled` in a "
       "subprocess), write-once, never backwards, bars dated before `as_of` only (the first record reproduces "
       "exactly that way and not otherwise); an estate copy never takes it; an off-schedule record is never a "
       "never-fall baseline. `HC.breadth.record` at step 6z, in SHADOW: RED one day past due (the grace chosen "
       "by a rule fixed before the run), AMBER on FALL or an uncommitted record | nothing blocks it. "
       "**LEFTOVERS:** the question cannot alarm until the detector gate adopts it - `LIMIT - by design, H68; "
       "the take runs in shadow`; the first scheduled take is 2027-10-13 - `LIMIT - by design, nothing to "
       "exercise live before it`; R-F77-1..4 - `LIMIT - self-resolved readings, provisional until Hussain "
       "confirms`; AMD and BTC reference series frozen since 2026-09-02, so a scheduled take refuses until "
       "they are current - `CL-259`; the fault door's --help crashes in a cp1252 console - `LIMIT - not an "
       "estate fault, no benchmark class covers it; PYTHONIOENCODING=utf-8 works; reported`; one MemoryError "
       "in fold_clusters --cluster on 2026-10-14 - `LIMIT - not reproduced on retry; traceback in the "
       "addendum` | 1 | creation | M14 | `tests/test_f77_breadth_schedule.py` (16) | "
       "`scripts/mc_f77_breadth_schedule.py` GREEN (seeds 11, 7, fresh 20261014; seven plants RED) | "
       f"addendum {N} |")

NOTE = ("the record is now TAKEN on schedule: `adaptive_apex/health/breadth_schedule.py` (due anchored to the first "
        "record, taken by the nightly on the first night a period is open, write-once and point in time; "
        "`HC.breadth.record` RED past a one-day grace, in shadow); the tool refuses an unscheduled record "
        "unless marked off-schedule, which is never a baseline")

text = VAULT.read_text(encoding="utf-8")
lines = text.split("\n")
out, changed = [], 0
anchor = None
row_re = re.compile(r"^\| L(\d+) \|")
best = -1
for ln in lines:
    if ln.startswith("| L65 |"):
        sys.exit("REFUSED: an L65 row already exists")
    if ln.startswith("| **CL-248** |"):
        if not ln.rstrip().endswith("| OPEN |"):
            sys.exit(f"REFUSED: CL-248's Status cell is not OPEN: {ln[-80:]!r}")
        ln = (ln.rstrip()[: -len("OPEN |")]
              + f"~~OPEN~~ FOLDED 2026-10-14 as `CR-BREADTH-RECORD-SCHEDULED` (addendum {N}) - {NOTE} |")
        changed += 1
    out.append(ln)
    m = row_re.match(ln)
    if m and int(m.group(1)) < 65 and int(m.group(1)) > best:
        best, anchor = int(m.group(1)), len(out)
if changed != 1:
    sys.exit("REFUSED: CL-248's row not found")
if anchor is None or best < 62:
    sys.exit("REFUSED: no L62+ row to anchor after")
out.insert(anchor, ROW)
old = lines
new = out[:anchor] + out[anchor + 1:]
assert len(old) == len(new), (len(old), len(new))
diff = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
assert len(diff) == 1 and old[diff[0]].startswith("| **CL-248** |"), diff
print(f"PROVED: {len(old)} pre-existing lines, 1 Status cell changed, 1 row inserted after L{best} "
      f"(line {anchor + 1})")
if WRITE:
    # bytes, never write_text: on Windows it rewrites every line ending to CRLF
    VAULT.write_bytes("\n".join(out).encode("utf-8"))
    print("WRITTEN")
