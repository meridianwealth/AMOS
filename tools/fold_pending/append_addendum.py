"""Append one addendum BLOCK to MILESTONE_LEDGER.md under the estate's own
append lock, re-checking the number INSIDE the lock.

`locked_append.append_line` refuses a multi-line block by design ("one call,
one row"), so this takes the same sidecar lock itself and writes the block in
one `write()`. The number is re-read from the file WHILE THE LOCK IS HELD,
because the concurrent session appends to this file too and a number read
before the lock is a number that can be taken between the read and the write
(addendum 582's measurement, CL-100).

    py -3.14 tools/fold_pending/append_addendum.py <block.md> <expected N>

Exits non-zero and writes NOTHING if the expected number is no longer
max+1 — renumbering is the caller's act, never this script's.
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
HEAD = re.compile(r"^## Addendum (\d+)\b", re.M)

block_path, expected = Path(sys.argv[1]), int(sys.argv[2])
block = block_path.read_text(encoding="utf-8").rstrip("\n")
assert block.startswith(f"## Addendum {expected} "), block[:60]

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
        text = LEDGER.read_text(encoding="utf-8")
        numbers = [int(n) for n in HEAD.findall(text)]
        newest = max(numbers)
        if newest + 1 != expected:
            sys.exit(f"ABORTED inside the lock: newest is {newest}, so the next "
                     f"number is {newest + 1}, not {expected}. Nothing written — "
                     f"renumber the block and run again.")
        if expected in numbers:
            sys.exit(f"ABORTED: Addendum {expected} already exists.")
        payload = ("" if text.endswith("\n\n") else
                   ("\n" if text.endswith("\n") else "\n\n")) + block + "\n"
        with open(LEDGER, "ab") as fh:
            fh.write(payload.encode("utf-8"))
            fh.flush()
    finally:
        _unlock(lk)

after = LEDGER.read_text(encoding="utf-8")
nums = [int(n) for n in HEAD.findall(after)]
assert nums.count(expected) == 1, f"duplicate heading for {expected}"
assert len(nums) == len(numbers) + 1
print(f"appended Addendum {expected}; headings now {len(nums)} "
      f"(was {len(numbers)}); newest {max(nums)}")
