"""CL-1523 (F35-SITTING-RULING-ROUTE): the presentation list could not see a provisional written in the ledger's
current wording, "PROVISIONAL R-CLn-k ... for Hussain's review". `health/governance_interval.py` `_MADE` read only
'self-ruled', 'self-resolved', 'provisionally applied' and 'RESOLVED-PROVISIONAL'.

The reader now also reads a PROVISIONAL beside an R-id as made, on the FIRST addendum that names that R-id so: a
later RULINGS line that only names it again ("R-CL796-1 to R-CL796-4 (addendum 1364) stay PROVISIONAL with Hussain")
is a reference to the first one and makes nothing, so one ruling is presented once, not once per mention. And a
provisional that carries R-ids is settled when a later sentence records each one RULED, confirmed or ratified,
the form the ledger records Hussain's word in ("R-CL768-1 RULED by Hussain, ..."). Without that half, every newly
visible provisional he had already ruled would be asked of him again (R2).

Measured on the live ledger (research/cl1523/measure_readers.out): the reader as shipped reads 264 addenda made,
A13's gate candidate 340, this reader 303; 37 of the candidate's 76 additions are references.
"""
from __future__ import annotations

from adaptive_apex.health import governance_interval as G


def _add(n: int, rulings: str, body: str = "") -> str:
    return f"## Addendum {n} — fixture (session t, 2026-12-0{n % 9 + 1})\n\n{body}\n\nRULINGS: {rulings}\n\nFILES. none.\n"


def _ledger(*blocks: str) -> str:
    return "# ledger\n\n" + "\n".join(blocks)


MAKE = "none yet. PROVISIONAL R-CL9001-1, option (a), built under ledger 0766b79b for Hussain's review."
REF = "none yet. R-CL9001-1 (addendum 901) stays PROVISIONAL with Hussain under addendum 718."
RULED = "R-CL9001-1 RULED by Hussain, \"recommendation taken\": option (a) as built."


def _ids(text):
    return [p.id for p in G.ledger_provisionals(text)]


# ------------------------------------------------------------------ made
def test_red_a_provisional_in_the_current_wording_is_made():
    assert _ids(_ledger(_add(901, MAKE))) == ["ADD-901"]


def test_red_an_rid_before_the_word_is_made_too():
    assert _ids(_ledger(_add(901, "R-CL9001-1 PROVISIONAL (above), for Hussain's confirm."))) == ["ADD-901"]


def test_red_a_later_line_naming_the_same_rid_again_is_a_reference_not_a_second_provisional():
    assert _ids(_ledger(_add(901, MAKE), _add(905, REF))) == ["ADD-901"]


def test_red_a_reference_to_a_provisional_the_old_wording_made_is_not_a_second_one():
    old = "R-CL9001-1 is a PROVISIONAL, self-resolved and with amos-assistant for his confirm."
    assert _ids(_ledger(_add(901, old), _add(905, REF))) == ["ADD-901"]


def test_red_an_rid_merely_mentioned_beside_another_provisional_is_still_made_later():
    first = "none yet. PROVISIONAL R-CL9002-1 built for review; R-CL9001-1 is asked through amos-assistant."
    assert _ids(_ledger(_add(901, first), _add(905, MAKE))) == ["ADD-901", "ADD-905"]


def test_green_twin_lines_without_a_provisional_rid_make_nothing():
    for line in ("none outstanding.", 'CL-9 RATIFIED by Hussain, "yes" (R-CL9-1 accepted as built).',
                 "none self-resolved; R-CL9001-1 asked through amos-assistant.",
                 "PROVISIONAL is the word for a built default."):
        assert _ids(_ledger(_add(901, line))) == [], line


def test_green_twin_the_old_wording_still_reads_made_and_its_negation_still_does_not():
    assert _ids(_ledger(_add(901, "R-F9-1 self-resolved, routed to amos-assistant."))) == ["ADD-901"]
    assert _ids(_ledger(_add(901, "none asked; none self-resolved."))) == []


def test_the_provisional_carries_the_rids_it_made():
    p = G.ledger_provisionals(_ledger(_add(901, MAKE)))[0]
    assert p.rids == ("R-CL9001-1",)


# ------------------------------------------------------------------ settled
def _rows(text):
    return {r["id"]: r for r in G.assess("2026-12-23", build_order_text="", ledger_text=text, queue_items=[],
                                         tickets=[])["rows"]}


def test_red_a_provisional_ruled_later_by_its_rid_reads_settled():
    assert _rows(_ledger(_add(901, MAKE), _add(910, RULED)))["ADD-901"]["settled"]


def test_red_a_ruling_in_a_later_body_sentence_settles_it_too():
    body = "**Reading.** R-CL9001-1 RULED option (A), and the quarantine rule is the recommended one."
    assert _rows(_ledger(_add(901, MAKE), _add(910, "none outstanding.", body)))["ADD-901"]["settled"]


def test_green_twin_a_waiting_or_negated_mention_does_not_settle_it():
    for later in ("R-CL9001-1 is not yet RULED; asked through amos-assistant.",
                  "R-CL9001-1 stays PROVISIONAL until Hussain confirms it.",
                  "R-CL9001-1 was never RULED."):
        assert not _rows(_ledger(_add(901, MAKE), _add(910, later)))["ADD-901"]["settled"], later


def test_green_twin_one_of_two_rids_ruled_leaves_it_waiting():
    two = "none yet. PROVISIONAL R-CL9001-1 and R-CL9001-2, built for Hussain's review."
    rows = _rows(_ledger(_add(901, two), _add(910, RULED)))
    assert not rows["ADD-901"]["settled"]


def test_green_twin_a_ruling_before_the_provisional_does_not_settle_it():
    assert not _rows(_ledger(_add(905, RULED), _add(906, MAKE)))["ADD-906"]["settled"]


def test_red_a_verb_inside_a_parenthesis_about_something_else_does_not_settle_it():
    """Live case, addendum 1182 on R-CL652-2: the verb belongs to the parenthesis, and the sentence says not ruled."""
    two = "none yet. PROVISIONAL R-CL9001-1, built for Hussain's review."
    for later in ("R-CL9001-1 (PSLV, SPPP, GLTR read as ratified under addendum 137) is presented separately.",
                  "R-CL9001-1 is presented separately and is not ruled by this note; R-CL9001-2 RATIFIED."):
        assert not _rows(_ledger(_add(901, two), _add(910, later)))["ADD-901"]["settled"], later


def test_red_a_partial_ruling_with_the_rest_held_open_in_the_same_addendum_stays_waiting():
    """Live case, addendum 1931 on R-CL77-2: the phase period RULED, W1b as a whole still PROVISIONAL."""
    later = ("R-CL9001-1 (the phase period) RULED by Hussain, \"week is accepted\"; "
             "R-CL9001-1 W1b as a whole is still PROVISIONAL, and its confirmation is asked.")
    assert not _rows(_ledger(_add(901, MAKE), _add(910, later)))["ADD-901"]["settled"]
    # a later addendum ruling the whole settles it
    assert _rows(_ledger(_add(901, MAKE), _add(910, later), _add(912, RULED)))["ADD-901"]["settled"]


def test_red_a_ruling_in_part_leaves_it_waiting():
    """Live case, addendum 1717: "R-CL96-1 RULED in part: the fixed revisit boundary is chosen, built only after ..."."""
    later = "R-CL9001-1 RULED in part: the boundary is chosen, built only after research."
    assert not _rows(_ledger(_add(901, MAKE), _add(910, later)))["ADD-901"]["settled"]
