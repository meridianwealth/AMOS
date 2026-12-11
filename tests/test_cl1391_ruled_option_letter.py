"""CL-1391 and CL-1422 (F35, session A2; `research/R-CL1391-ruled-parenthesised-option.md`).

CL-1391: "RULED (A) by Hussain", an option letter between the verb and "by", is his ruling (1345, 1431).
CL-1422: a partial word inside HIS quotation ("provisional accepted", 1591) does not make the record's reading
partial; the record's own partial words still do (the rule `_BODY_OPEN` states for dated notes, CL-313).
"""
from __future__ import annotations

from adaptive_apex.governance import ruling_record as RR


def _block(line: str) -> str:
    return f"## Addendum 9431 — fixture\n\nRULINGS: {line}\nFILES: none.\n"


def test_plant_option_letter_ruling_is_ruled():
    seg = "CL-814's R-CL814-2 RULED (A) by Hussain, *\"yes\"*, ledger note d374390f under addendum 1421"
    got = RR.option_segments(_block(seg))
    assert len(got) == 1 and RR.is_ruled_segment(got[0]) and "(option A)" in got[0]
    from adaptive_apex.governance import adopt_authority as AA
    _blocks, by_id, _by_add = AA.ruled_index(_block(seg))
    assert "R-CL814-2" in by_id


def test_twin_negated_option_letter_is_not_ruled():
    assert RR.option_segments(_block("CL-814 was not RULED (A) by Hussain")) == []


def test_twin_in_part_is_not_an_option_letter():
    assert RR.option_segments(_block("CL-616 RULED (in part) by Hussain, *\"yes\"*")) == []


def test_twin_ruled_segments_contract_unchanged():
    """CL-394's pin: `ruled_segments` never gains an acceptance; the option letter is read beside it."""
    seg = "CL-62 RULED (a) by Hussain on 2026-11-19, verbatim \"yes\""
    assert RR.ruled_segments(_block(seg)) == []


def test_plant_partial_word_only_inside_his_quote_reads_whole():
    seg = ("CL-920 RULED by Hussain, *\"provisional accepted\"* (R-CL920-1: E-B event exit read by a reader, "
           "E-C reported, a kill never called enforced).")
    wr = RR.whole_reading(seg, "RULINGS: " + seg)
    assert wr is not None and wr.quote == "provisional accepted"


def test_twin_the_records_own_partial_word_still_refuses():
    seg = "CL-920 RULED by Hussain, *\"yes\"*, provisional until his confirm."
    assert RR.whole_reading(seg, "RULINGS: " + seg) is None
