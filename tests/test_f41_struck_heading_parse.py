"""F41-STRUCK-HEADING-PARSE, CL-138: a ledger heading whose NUMBER was
corrected in place is read as the number that replaces it, and no other
unreadable heading may enter the ledger.

research/R-F41-struck-heading-parse.md; gate `scripts/mc_f41_struck_heading_parse.py`.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest

from adaptive_apex.governance import citation_check as cc
from adaptive_apex.governance.ledger_stage import prove_stageable

REPO = Path(__file__).resolve().parents[1]

#: THE NO-GROWTH RATCHET on headings whose number was struck in place:
#: (line's struck number, replacing number). One exists, from `70ccc83`
#: (2026-09-18). The ten other ledger parsers in this estate still read the
#: old shape and cannot see such a heading, so a new one would be a block they
#: misattribute; a collision is recorded in the duplicate ratchet instead
#: (`DUPLICATED_ADDENDUM_NUMBERS`), never renumbered by strike. May shrink,
#: may not grow. PROVISIONAL engineering default (F41), surfaced in the
#: addendum: the ledger's correction rule permits striking in place, and this
#: narrows it for the heading NUMBER only.
STRUCK_HEADING_RATCHET = frozenset({(315, 316)})


@pytest.fixture(scope="module")
def ledger():
    return (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")


def _block(n, title=None, body="text"):
    head = title or f"## Addendum {n} — title {n}"
    return f"{head}\n\n{body} {n}\n\n"


def test_a_struck_number_reads_as_the_number_that_replaces_it():
    text = _block(1) + _block(2, "## Addendum ~~2~~ 9 — title 2")
    assert [a.number for a in cc.split_addenda(text)] == [1, 9]
    assert cc.struck_headings(text) == ((5, 2, 9),)


def test_a_liberal_reader_takes_the_struck_number_and_the_shared_one_does_not():
    """The refuted alternative: "first number after the word" reads 315 in
    all 356 ledger commits that carry the line — the misreading itself."""
    line = "## Addendum ~~315~~ 316 — BUILD ORDER LINE 8 DONE"
    assert int(re.match(r"^## Addendum\D*?(\d+)", line).group(1)) == 315
    assert int(cc.ADDENDUM_HEAD.match(line).group(1)) == 316


@pytest.mark.parametrize("line", [
    "## Addendum 640a — a suffix",
    "## Addendum ~~315~~316 — no space after the strike",
    "## Addendum — no number at all",
    "## Addendum ~~315~~ — struck with no replacement",
])
def test_a_planted_unreadable_heading_is_caught(line):
    assert cc.malformed_headings(_block(1) + line + "\n\nbody\n") == ((5, line),)


def test_sub_headings_are_not_addendum_headings():
    assert cc.malformed_headings("### Addendum 4's three defects\n") == ()


def test_every_heading_in_the_ledger_parses(ledger):
    """RFC 9413 §5.1: a form nobody specified fails HERE, visibly, rather
    than in every reader silently (each skips it and gives its block away)."""
    assert cc.malformed_headings(ledger) == ()


def test_no_new_heading_number_is_struck_in_place(ledger):
    found = {(old, new) for _, old, new in cc.struck_headings(ledger)}
    assert found <= STRUCK_HEADING_RATCHET, (
        f"heading number(s) struck in place: {sorted(found - STRUCK_HEADING_RATCHET)}. "
        "Do not renumber a committed heading: record the collision in "
        "DUPLICATED_ADDENDUM_NUMBERS (tests/test_addendum_citations_are_quote_verified.py)")


def test_the_live_316s_are_both_seen_and_315_no_longer_holds_the_struck_block(ledger):
    adds = cc.split_addenda(ledger)
    assert Counter(a.number for a in adds)[316] == 2
    struck = next(a for a in adds if a.title.startswith("## Addendum ~~315~~ 316"))
    assert all("~~315~~ 316" not in a.text for a in adds if a.number == 315)
    assert struck.number == 316


def test_a_renumbering_that_collides_is_now_a_new_duplicate_to_the_stager():
    """CL-138's own complaint: the duplicate check was blind to this."""
    head = _block(5) + _block(6) + _block(7)
    wt = head.replace("## Addendum 5 — title 5", "## Addendum ~~5~~ 7 — title 5")
    v = prove_stageable(head, wt)
    assert v.new_duplicates == (7,) and not v.ok


def test_a_heading_corrected_in_place_is_a_correction_not_a_travelling_addendum():
    head = _block(5) + _block(6)
    wt = head.replace("## Addendum 6 — title 6", "## Addendum ~~6~~ 9 — title 6")
    v = prove_stageable(head, wt)
    assert v.ok, v.reasons
    assert v.travelling == ()
    assert [(b.number, b.notes, b.corrections) for b in v.travelling_notes] == [(9, 0, 1)]
