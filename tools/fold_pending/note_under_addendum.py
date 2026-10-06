"""Insert a dated NOTE at the END OF ADDENDUM N's OWN BLOCK, under the estate's
append lock.

WHY THIS EXISTS, and why appending was not enough. `append_note.py` appends to
the end of the file and refuses unless N is still the newest heading — correct,
because a note appended after a later heading reads as belonging to that
heading. But a note is sometimes OWED to a block that is already closed: the
seam tests parse PER ADDENDUM, so a missing `RULINGS:`/`FILES:` line in
addendum 601 cannot be repaired by a new addendum 604. The lines have to land
inside 601.

This is the standing rule's *"Correct in place ... append a dated note saying
what was checked and how"*, and NOT the *"rewrite wholesale"* it forbids:
nothing is struck, nothing is removed, and the script proves every pre-existing
line byte-identical before it writes.

Concurrency: the read-modify-write happens INSIDE the same lock
`append_addendum.py` and `locked_append` take, so a concurrent append cannot
interleave. The insertion point is re-derived inside the lock, never passed in.

    py -3.14 tools/fold_pending/note_under_addendum.py <note.md> <N>
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adaptive_apex.governance.locked_append import (            # noqa: E402
    AppendLockTimeout, _lock, _unlock)

LEDGER = Path(__file__).resolve().parents[2] / "MILESTONE_LEDGER.md"
HEAD = re.compile(r"^## Addendum (\d+)\b")

note_path, target = Path(sys.argv[1]), int(sys.argv[2])
note = note_path.read_text(encoding="utf-8").strip("\n")
assert not note.startswith("## "), "a note is not a heading"

deadline = time.monotonic() + 60.0
with open(str(LEDGER) + ".lock", "a+b") as lk:
    while True:
        try:
            _lock(lk)
            break
        except OSError:
            if time.monotonic() > deadline:
                raise AppendLockTimeout("no ledger append lock in 60s; nothing written")
            time.sleep(0.005)
    try:
        before = LEDGER.read_text(encoding="utf-8")
        lines = before.split("\n")

        starts = [(n, int(m.group(1)))
                  for n, l in enumerate(lines) if (m := HEAD.match(l))]
        mine = [n for n, num in starts if num == target]
        if len(mine) != 1:
            sys.exit(f"ABORTED inside the lock: {len(mine)} headings for "
                     f"Addendum {target}. Nothing written.")
        start = mine[0]
        later = [n for n, _num in starts if n > start]
        end = later[0] if later else len(lines)   # first line NOT in the block

        # insert after the block's last non-blank line, so the note sits inside
        # the block and the next heading keeps its blank-line separation
        at = end
        while at > start + 1 and lines[at - 1].strip() == "":
            at -= 1
        if at <= start + 1:
            sys.exit(f"ABORTED inside the lock: Addendum {target}'s block looks "
                     f"empty. Nothing written.")

        block = [""] + note.split("\n")
        after_lines = lines[:at] + block + lines[at:]
        after = "\n".join(after_lines)

        # PROOF: removing exactly the inserted lines restores the file byte for byte
        rest = [l for k, l in enumerate(after_lines)
                if not (at <= k < at + len(block))]
        if rest != lines:
            sys.exit("ABORTED inside the lock: a line other than the inserted "
                     "ones changed. Nothing written.")
        # PROOF: no heading moved relative to its own number
        after_starts = [(n, int(m.group(1)))
                        for n, l in enumerate(after_lines) if (m := HEAD.match(l))]
        if [num for _n, num in after_starts] != [num for _n, num in starts]:
            sys.exit("ABORTED inside the lock: the heading sequence changed. "
                     "Nothing written.")

        LEDGER.write_text(after, encoding="utf-8", newline="\n")
    finally:
        _unlock(lk)

print(f"inserted a dated note INSIDE Addendum {target}'s block at line {at + 1} "
      f"({len(block) - 1} lines); every pre-existing line byte-identical and the "
      f"heading sequence unchanged")
