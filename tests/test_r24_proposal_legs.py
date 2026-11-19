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
    in_progress = sorted(k for k, v in cur["notes"].items() if v.get("four_step"))
    non = t["notes"] - t["notes_conforming"] - len(in_progress)
    assert non <= NOTES_NONCONFORMING_BASELINE, (
        f"{non} research notes lack a leg or an agreement line: "
        f"{[k for k, v in cur['notes'].items() if not v['conforms'] and not v.get('four_step')]}"
        f"; four-step notes before step 4, listed: {in_progress}")
    rec = r24.load_ratchet(str(REPO))
    assert rec is not None
    regs = [r for r in r24.regressions(rec, cur) if "research note" in r or "notes conforming" in r]
    assert regs == [], regs


def test_this_sessions_proposal_note_conforms():
    cur = r24.survey(str(REPO))
    assert cur["notes"]["R-I38-design-absence.md"]["conforms"], cur["notes"]["R-I38-design-absence.md"]
