"""RETIRED 2026-10-06 (F21 / CL-103) — this script now REFUSES.

It staged MILESTONE_LEDGER.md as `git show HEAD` plus the caller's own
addendum, so every addendum another session had appended to the working tree
and not yet committed was left out of the commit and every commit after it:
eleven addenda, three of them ratifications, sat on disk only for three days
(recovered in 05a29b9). Its 14-line body is in git history at the commit
before the F21 one.

Use instead:

    py -3.14 tools/stage_ledger.py --mine <N> [paths...]

which proves the working tree loses no HEAD line (struck corrections kept),
refuses a new duplicate heading, names every other session's addendum that
travels, and stages the WHOLE file. It refuses rather than drops — kept as a
refusal here, not deleted, so a session running this by habit is told where
to go instead of getting a "file not found" it might work around.
"""
import sys

sys.exit("stage_slice.py is RETIRED (F21 / CL-103): it dropped other "
         "sessions' uncommitted addenda. Run: py -3.14 tools/stage_ledger.py "
         "--mine <N> [paths...]")
