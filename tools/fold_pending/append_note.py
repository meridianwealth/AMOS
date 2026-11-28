"""Append a dated NOTE (not a heading) to MILESTONE_LEDGER.md under the estate's
own append lock, asserting INSIDE the lock that the addendum it belongs under is
still the newest. A note appended after a later heading landed would read as
belonging to that heading instead."""
import re, sys, time
from pathlib import Path
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
from adaptive_apex.governance.locked_append import AppendLockTimeout, _lock, _unlock

LEDGER = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/MILESTONE_LEDGER.md")
HEAD = re.compile(r"^## Addendum (\d+)\b", re.M)
note_path, under = Path(sys.argv[1]), int(sys.argv[2])
note = note_path.read_text(encoding="utf-8").rstrip("\n")
assert not note.startswith("## "), "a note is not a heading"

deadline = time.monotonic() + 60.0
with open(str(LEDGER) + ".lock", "a+b") as lk:
    while True:
        try:
            _lock(lk); break
        except OSError:
            if time.monotonic() > deadline:
                raise AppendLockTimeout("no ledger append lock in 60s; nothing written")
            time.sleep(0.005)
    try:
        text = LEDGER.read_text(encoding="utf-8")
        newest = max(int(n) for n in HEAD.findall(text))
        if newest != under:
            sys.exit(f"ABORTED inside the lock: newest heading is {newest}, not "
                     f"{under}. The note would read as belonging to {newest}. "
                     f"Nothing written.")
        payload = ("" if text.endswith("\n\n") else
                   ("\n" if text.endswith("\n") else "\n\n")) + note + "\n"
        with open(LEDGER, "ab") as fh:
            fh.write(payload.encode("utf-8")); fh.flush()
    finally:
        _unlock(lk)
print(f"appended a dated note under Addendum {under}; newest heading still {under}")
