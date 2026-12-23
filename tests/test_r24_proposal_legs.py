"""I43 HC-PROPOSAL-LEGS (R-24 (c)) — a research note carries three
independent legs (a graded A/B source, a measurement on our own stores, a
simulation) and an Agreement line saying where they agree or disagree. The
count of notes that do not may only fall; a note once conforming may not
lose a leg.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import r24_conformance as r24  # noqa: E402

#: Measured 2026-10-03, the day the pin was written: of three notes under
#: research/, one carried all four parts after its agreement section was
#: added; the other two are another track's and carry two or three.
#: ~~NOTES_NONCONFORMING_BASELINE = 2~~   # struck 2026-11-18 by F74 / CL-322 (session A6): the pin was taken
#: on a population of 3 notes and never re-measured as research/ grew to 453 (122 nonconforming at 3b50b83e).
#: 63 notes that grade their sources in a later table column gained a dated restatement of their OWN grades
#: in a first-column table (no source added, none regraded; research/R-F74-cl322-cl752-plan.md step 1), and
#: the count was MEASURED with tools/r24_conformance.survey on this tree: 453 notes, 380 conforming, 73 not.
#: It moves DOWN only; the scope of R-24 (c) is a separate ask (research/R-CL322-scope-results.md).
#: ~~NOTES_NONCONFORMING_BASELINE = 73~~   # struck 2026-11-18 by F74 / CL-322 (session A6): the 74th note
#: at HEAD was A6's own O5 pre-registration (0161d112). It and the first scope pre-registration gained dated
#: post-run additions carrying their legs, and the count was MEASURED again: 455 notes, 72 nonconforming.
NOTES_NONCONFORMING_BASELINE = 72


def test_a_note_needs_three_legs_and_an_agreement_line():
    full = ("| Grade | Source |\n|---|---|\n| A | Someone 2019 |\n"
            "Measured on this tree: 3 of 9.\n`scripts/mc_x.py` over 4,000 worlds.\n"
            "**Agreement:** the legs agree on the mechanism.\n")
    assert r24.note_conforms(r24.note_legs(full)) == []
    one_source = "| A | Someone |\n"
    why = r24.note_conforms(r24.note_legs(one_source))
    assert len(why) == 3 and any("simulation" in w for w in why) and any("Agreement" in w for w in why)
    # three legs that share a source are one leg: no graded row, no leg
    assert "no graded (A/B) source row" in r24.note_conforms(r24.note_legs("measured; simulated; Agreement: x"))


def test_the_nonconforming_note_count_only_falls_and_no_note_regresses():
    cur = r24.survey(str(REPO))
    t = cur["tally"]
    # F74 / CL-863 (session A6, 2026-11-19): a note declaring a four-step step 1-3 is counted APART and listed
    # by name, never hidden; the pin binds the rest. The pin is NOT re-measured here: no note carried the
    # marker when it was added, so a re-measure would only raise it.
    # F236 / CL-1566 (session A6, 2026-12-23): the notes counted apart are every declared landing exception,
    # read by the landing's own rule (r24_conformance.declared_exception): a four-step step 1-3 AND an empty
    # graded leg beside its unread source (CL-1518). The count once subtracted only the first, so a note the
    # landing admitted turned this red the moment it landed (A3, 73 <= 72). The pin is not re-measured.
    non, listed, declared = r24.against_pin(cur["notes"])
    assert non == t["notes"] - t["notes_conforming"] - len(declared)
    assert non <= NOTES_NONCONFORMING_BASELINE, (
        f"{non} research notes lack a leg or an agreement line: {listed}"
        f"; declared landing exceptions (four-step before step 4, empty graded leg), listed: {declared}")
    rec = r24.load_ratchet(str(REPO))
    assert rec is not None
    regs = [r for r in r24.regressions(rec, cur) if "research note" in r or "notes conforming" in r]
    assert regs == [], regs


#: F236 / CL-888 (session A6, 2026-11-20; R-CL888-2 option (f), RATIFIED by Hussain, ledger 6d451fde): the notes
#: from before the build whose simulation leg stands on WORDS only (they conform by the word reading, name no gate
#: that exists and declare no leg), MEASURED with r24_conformance.word_leg_notes on the tree at fd123bbd (554
#: notes, cutover record artifacts/r24_sim_leg_cutover.json). Listed by name; the count moves DOWN only, as a note
#: gains a dated declared line pointing at what it already ran. None is refused and none is retrofitted.
WORD_LEG_NOTES_BASELINE = 82


def test_the_notes_standing_on_words_only_fall_and_are_listed_by_name():
    cur = r24.survey(str(REPO))
    listed = r24.word_leg_notes(cur["notes"])
    assert len(listed) <= WORD_LEG_NOTES_BASELINE, (
        f"{len(listed)} notes from before the CL-888 cutover stand on words only (pin "
        f"{WORD_LEG_NOTES_BASELINE}): {listed}")
    assert cur["tally"]["notes_word_leg"] == len(listed)
    before = r24.load_cutover(str(REPO))
    assert before and all(name in before for name in listed)


def test_this_sessions_proposal_note_conforms():
    cur = r24.survey(str(REPO))
    assert cur["notes"]["R-I38-design-absence.md"]["conforms"], cur["notes"]["R-I38-design-absence.md"]
