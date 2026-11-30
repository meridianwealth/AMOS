"""CL-1000 (F91-SESSION-ACCOUNTABILITY): the hand-off verifier reads the addendum's
`FILES.` seam as the seam it is.

FIX_DRILL.md step 19 names the seams `RULINGS:` and `FILES.`; the ledger holds
both spellings (`FILES. ` and `FILES: `). `handoff_check.leftovers_lines` stopped
a LEFTOVERS block only at `FILES:`, so a last bullet followed directly by
`FILES. ...` ran on into it, its trailing tag was no longer at its end, and L
read a correctly tagged line as untagged (addendum 1446, A7's F243 close).
`_files_line_tests` read only `^FILES:` the same way, so the tests a `FILES.`
line names never reached the close's selection. The seam's one owner is
`ledger_stage.FILES_SEAM` (`^FILES[.:]`); both readers now use it.

Each plant has a GREEN twin on the same path (the `FILES:` spelling, which read
right before the fix). research/R-CL1000-close-verifier-five-rows.md.
"""
from __future__ import annotations

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance.ledger_stage import FILES_SEAM

KNOWN = {"CL-1"}.__contains__


def _block(seam: str) -> str:
    return ("## Addendum 9001 - a planted addendum (2026-11-30, session P)\n\n"
            "Body.\n\n"
            "**LEFTOVERS:**\n"
            "- the gate's own rule stays as it is — `LIMIT — the gate's own rule (H68)`\n"
            f"{seam} `adaptive_apex/x.py`, `tests/test_planted_seam.py`\n")


def test_plant_a_leftovers_block_running_into_a_files_dot_line_stops_there():
    items = HC.leftovers_lines(_block("FILES."))
    assert items == ["the gate's own rule stays as it is — `LIMIT — the gate's own rule (H68)`"]


def test_plant_l_passes_a_tagged_last_bullet_followed_directly_by_files_dot():
    ok, why = HC.check_leftovers(_block("FILES."), KNOWN)
    assert ok, why


def test_twin_the_files_colon_spelling_stops_the_block_as_before():
    items = HC.leftovers_lines(_block("FILES:"))
    assert items == ["the gate's own rule stays as it is — `LIMIT — the gate's own rule (H68)`"]
    ok, why = HC.check_leftovers(_block("FILES:"), KNOWN)
    assert ok, why


def test_plant_a_files_dot_line_names_its_tests_to_the_close():
    assert HC._files_line_tests((9001, "2026-11-30", _block("FILES."))) == ["tests/test_planted_seam.py"]


def test_twin_a_files_colon_line_names_its_tests_as_before():
    assert HC._files_line_tests((9001, "2026-11-30", _block("FILES:"))) == ["tests/test_planted_seam.py"]


def test_an_untagged_last_bullet_before_files_dot_is_still_refused():
    """The fix moves where the block ends, not what L accepts."""
    block = _block("FILES.").replace(" — `LIMIT — the gate's own rule (H68)`", "")
    ok, why = HC.check_leftovers(block, KNOWN)
    assert not ok and "untagged" in why.lower()


def test_the_seam_has_one_owner_and_it_reads_both_spellings():
    assert FILES_SEAM.match("FILES. x") and FILES_SEAM.match("FILES: x")
    assert not FILES_SEAM.match("FILESYSTEM is x")
