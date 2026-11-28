"""CL-413: a PARTIAL word in a ruled RULINGS segment is scoped to its own SENTENCE.

`research/R-CL413-partial-scope.md`; the gate is `scripts/mc_cl413_partial_scope.py`. The real segments below are
copied verbatim from the committed ledger at cf60a200 (the record the hand labels were written on), so these tests
do not move when the live ledger grows."""
from __future__ import annotations

import pytest

from adaptive_apex.governance import adopt_authority as AA
from adaptive_apex.governance import ruling_record as RR


def block(n: int, rulings: str, prose_quote: str = "Recommendation to Hussain: (a)") -> str:
    """An addendum whose FIRST starred quote is not the ruling: the trap CL-384's fallback would fall into."""
    return (f'## Addendum {n} — t\n\nThe proposal read *"{prose_quote}"*.\n\n'
            f"RULINGS: {rulings}\nFILES: none.\n")


L620 = ('one ruled by Hussain in session — CL-26: per-fold stability recorded on every judged row, not a door '
        '("adopt it", the quoted block). None self-resolved.')
L622 = ('one ruled by Hussain in session — CL-02: drawdown_envelope retired as a gate-1 door (§51 amendment to R-CL-15, '
        'seven doors), with a re-raise trigger on the ruling of a real loss limit ("remove it as a check but make sure '
        'it gets bought up when we set the real limit"). None self-resolved.')
L619 = ('one ruled by Hussain in session — R-ECON-1\'s verbatim text, by adoption ("adopt that line"), the quoted block '
        "above. R-ECON-2 still owed (CL-115's second half). None self-resolved.")
L820 = ('CL-335 RULED by Hussain in addendum 819 (*"adopt e."*), built here as ruled. **R-F91-8, self-resolved, '
        'PROVISIONAL, break-tested, IN FORCE AWAITING PRESENTATION** (sent to amos-assistant): a cluster key leaves an '
        'OPEN assignment only by `closed` (verified, or a deliberate release) or by `withdrawn` to a named successor '
        'that must hold its open rows. A withdrawn key is never handed again, and the work is scored once, under the '
        'successor. CL-342 Needs a ruling: YES (raised to amos-assistant).')
L776 = ("R-F21-1 RATIFIED by Hussain 2026-10-17 (addendum 775, verbatim there). Five SELF-RESOLVED, **PROVISIONAL until "
        "Hussain's confirm, IN FORCE, AWAITING PRESENTATION** (addendum 718), sent to amos-assistant with their break "
        "tests: **R-F21-2** a shared-write-set file committed from the working tree needs a dry-run pin")
L850 = 'R-SP-2 RULED by Hussain, *"r-sp2 recommendation taken"* (N = 10, A = 72 h, replay owed)'


def test_a_segment_without_a_partial_word_reads_exactly_as_before():
    seg = 'CL-279 RULED by Hussain, *"switch"*'
    b = block(751, seg)
    wr = RR.whole_reading(seg, b)
    assert wr.text == seg and not wr.scoped
    assert (wr.quote, wr.quote_refused) == RR.segment_quote(seg, b)


def test_none_self_resolved_after_a_full_stop_no_longer_refuses_the_ruling():
    wr = RR.whole_reading(L620, block(620, L620))
    assert wr.scoped and "CL-26" in wr.text and wr.quote == "adopt it"


def test_the_scoped_reading_binds_its_own_quote_never_the_blocks_first():
    b = block(622, L622)
    assert RR.segment_quote(L622, b)[0] == "Recommendation to Hussain: (a)"      # the fallback CL-384 owns
    assert RR.whole_reading(L622, b).quote.startswith("remove it as a check")


def test_a_cl_id_is_never_read_inside_a_ruling_id():
    b = block(622, L622)
    assert RR.names_row(L622, "CL-02") and not RR.names_row(L622, "CL-15")
    assert "CL-02" in RR.ruled_rows(b) and "CL-15" not in RR.ruled_rows(b)


def test_an_id_a_partial_sentence_names_is_never_read_from_the_segment():
    b = block(619, L619)
    wr = RR.whole_reading(L619, b)
    assert wr.quote == "adopt that line"
    ids = [r.id for r in AA.addendum_rulings(b, 619)]
    assert ids == ["R-ECON-1"]
    assert not RR.ledger_rules(b, "CL-115")


def test_provisional_and_unruled_ids_in_other_sentences_ride_along_with_nothing():
    b = block(820, L820)
    assert [h.quote for h in RR.ledger_rules(b, "CL-335")] == ["adopt e."]
    assert not RR.ledger_rules(b, "CL-342")
    assert set(RR.ruled_rows(b)) == {"CL-335"}
    assert not [r for r in AA.addendum_rulings(b, 820) if r.id == "R-F91-8"]


def test_a_citation_without_its_own_quote_is_not_admitted_and_shadows_nothing():
    b = block(776, L776, prose_quote="Take cluster F21-GOVERNANCE-TOOLING.")
    assert RR.whole_reading(L776, b) is None
    assert AA.addendum_rulings(b, 776) == []


@pytest.mark.parametrize("seg", [
    'CL-9 RULED by Hussain, *"yes"*. The second half is still owed.',
    'R-X-1 RULED by Hussain, *"yes"*. It stays provisional until his confirm.',
    'CL-9 RULED by Hussain, *"yes"*, i.e. The second half still owed.',
])
def test_an_id_less_qualifier_sentence_refuses_the_ruling_before_it(seg):
    assert RR.whole_reading(seg, block(9, seg)) is None


def test_a_ruling_whose_every_id_is_qualified_again_rules_nothing_not_even_its_addendum():
    seg = 'R-X-1 RULED by Hussain, *"yes"*. Part b of R-X-1 is still owed.'
    b = block(9, seg)
    assert RR.whole_reading(seg, b) is None
    assert AA.addendum_rulings(b, 9) == []


@pytest.mark.parametrize("seg", [
    "one ruled by Hussain (CL-115's first half; the second still owed)",
    "one ruled by Hussain (CL-9, link 1 of four)",
    'CL-9 ruled by Hussain, *"yes"*: link 1 of four',
])
def test_a_partial_word_in_the_ruled_sentence_itself_still_refuses(seg):
    assert RR.whole_reading(seg, block(9, seg)) is None


def test_the_residual_is_refused_and_named_fail_closed():
    """850: "replay owed" qualifies the WORK, not the ruling, and shares its sentence. Refused, as before (the
    research note section 6 names it); R-SP-2's adopt authority is unaffected by it today because 850 names no
    release."""
    assert RR.whole_reading(L850, block(850, L850)) is None


def test_sentences_do_not_split_inside_parentheses_quotes_code_or_abbreviations():
    seg = 'CL-9 RULED by Hussain, *"adopt it."* (cf. §43 G6-2, p. 4), e.g. the 0.25 share (v1.7) `a. B`. None owed.'
    assert len(RR.sentences(seg)) == 2
