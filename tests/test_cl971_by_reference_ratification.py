"""CL-971 (F35, session A2): a RULINGS segment that ratifies rows BY REFERENCE to the segment before it is read.

Addendum 1095: `R-... RATIFIED by Hussain, *"accepting all the provisionals as built."*; CL-59, CL-76 and CL-97's
built provisionals RATIFIED on the same words; none self-resolved.` The second segment carries no "by Hussain", so
`is_ruled_segment` dropped it and `record_ruling` refused CL-76 and CL-97 (measured by A12 at e0d5898e).

Plants are RED on bc581667; twins are GREEN on both sides. The fixture lines are 1095's and 1116's VERBATIM under
fixture numbers. Research: `research/R-CL971-by-reference.md`.
"""
from __future__ import annotations

from adaptive_apex.governance import ruling_record as RR

N = 990971
L1095 = ('RULINGS: R-CL521-J1, R-CL524-1 and R-CL50-B1 RATIFIED by Hussain, *"accepting all the provisionals as '
         'built."*; CL-59, CL-76 and CL-97\'s built provisionals RATIFIED on the same words; none self-resolved.')
L1116 = ('RULINGS: CL-607 RULED by Hussain, *"recommendation taken on th thinning question"* (R-CL607-1: closes '
         'keep running every selected gate; no thinning); CL-560 RULED by the same words (no thinning); none '
         'self-resolved.')


def _block(line: str) -> str:
    return f"## Addendum {N} — fixture\n\n{line}\nFILES: none.\n"


def _q(line: str, row: str):
    hits = RR.ledger_rules(_block(line), row, addendum=N)
    return hits[0].quote if hits else None


# ------------------------------------------------------------------ PLANTS (RED before the fix)
def test_plant_rows_ratified_on_the_same_words_read_ruled_with_those_words():
    for row in ("CL-59", "CL-76", "CL-97"):
        assert _q(L1095, row) == "accepting all the provisionals as built."


def test_plant_ruled_by_the_same_words_reads_ruled():
    assert _q(L1116, "CL-560") == "recommendation taken on th thinning question"


def test_plant_the_sitting_retires_rows_ratified_by_reference():
    rr = RR.ruled_rows(_block(L1095))
    assert {"CL-59", "CL-76", "CL-97"} <= set(rr)


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_by_reference_after_an_unruled_segment_is_not_read():
    line = 'RULINGS: R-CL1-1 HELD by Hussain, NOT ruled; CL-2 RATIFIED on the same words.'
    assert _q(line, "CL-2") is None


def test_twin_by_reference_to_a_segment_with_two_quotes_is_not_read():
    line = ('RULINGS: CL-1 RULED by Hussain, *"yes"*, and CL-3 RULED by Hussain, *"no"*; CL-2 RULED on the same '
            'words.')
    assert _q(line, "CL-2") is None


def test_twin_a_negated_by_reference_is_not_read():
    line = 'RULINGS: CL-1 RULED by Hussain, *"yes"*; CL-2 not RULED on the same words.'
    assert _q(line, "CL-2") is None


def test_twin_the_referenced_segment_reads_as_before():
    assert _q(L1116, "CL-607") == "recommendation taken on th thinning question"
