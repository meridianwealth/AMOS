"""F236 / CL-1566: the R-24 (c) landing check and the R-24 ratchet read ONE admission rule.

THE GAP: `landing_reasons` admitted a note declaring an honestly empty graded leg (CL-1518), while the ratchet
test (`tests/test_r24_proposal_legs.py`) subtracted only four-step notes from the nonconforming count, so a note
the landing admitted turned the ratchet red the moment it landed (measured by A3 on two F268 notes, 73 <= 72).
The rule now lives once, in `r24_conformance.admitted_why` / `declared_exception`, read by the landing, the
survey and the pin count (`against_pin`). Each RED plant was run on 9712482c (before the build) and failed;
each GREEN twin is the same path, healthy. Note research/R-CL1566-empty-leg-ratchet.md.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import r24_conformance as R  # noqa: E402

GATE = "scripts/mc_plant_leg.py"
GATE_SRC = ('R24 = {"red": ["--plant-x: P must fail"], "green": ["no plant: P holds"], '
            '"same_path": "same notes", "seeds": {"fixed": [1], "fresh": "--fresh"}}\n')
MEASURED = "measured on this tree (derived from data).\n\n"
SIM = f"**Simulation leg:** {GATE}\n\n"
AGREE = "**Agreement:** they agree.\n"
READ = "| A | Author (2020), read in full, https://example.org/a | finding | scope |"
UNREAD = "| A | Author (2021), NOT USED (403), https://example.org/b | finding | scope |"


def note(*rows, decl=False, agreement=True, four_step=None):
    head = "# R-x\n\n"
    if four_step:
        head += f"**Four-step: step {four_step} of 4**\n\n"
    if decl:
        head += f"{R.EMPTY_LEG_LINE} (the source returned 403; asked of Hussain)\n\n"
    table = "| Grade | Source | Finding | Scope |\n|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
    return head + table + MEASURED + SIM + (AGREE if agreement else "")


def tree(tmp_path, notes):
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "artifacts" / "r24_sim_leg_cutover.json").write_text(json.dumps({"notes_before": []}))
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mc_plant_leg.py").write_text(GATE_SRC)
    (tmp_path / "research").mkdir()
    for name, text in notes.items():
        (tmp_path / "research" / name).write_text(text, encoding="utf-8")
    return str(tmp_path)


def landed(repo, name, text):
    path = f"research/{name}"
    return R.landing_reasons({path: None}, {path: text}, R.disk_reader(repo))


CASES = {
    "R-empty.md": note(UNREAD, decl=True),                       # admitted: empty leg beside its NOT USED row
    "R-read.md": note(READ),                                     # conforming
    "R-bare.md": note(decl=True),                                # refused: declaration beside no unread row
    "R-empty-noagree.md": note(UNREAD, decl=True, agreement=False),  # refused: another leg also missing
    "R-unread.md": note(UNREAD),                                 # refused: unread rows, no declaration
    "R-four.md": note(UNREAD, four_step=2),                      # admitted: four-step step 2
}


def test_plant_an_empty_leg_note_the_landing_admits_is_counted_apart_from_the_pin(tmp_path):
    repo = tree(tmp_path, {"R-empty.md": CASES["R-empty.md"]})
    assert landed(repo, "R-empty.md", CASES["R-empty.md"]) == []
    notes = R.survey_notes(repo)
    assert notes["R-empty.md"]["declared"] == "empty graded leg"
    count, listed, declared = R.against_pin(notes)
    assert count == 0 and listed == [] and declared == {"R-empty.md": "empty graded leg"}


def test_twin_a_note_with_a_source_read_in_full_conforms_and_declares_nothing(tmp_path):
    repo = tree(tmp_path, {"R-read.md": CASES["R-read.md"]})
    notes = R.survey_notes(repo)
    assert notes["R-read.md"]["conforms"] and notes["R-read.md"]["declared"] is None
    assert R.against_pin(notes) == (0, [], {})


def test_plant_a_declaration_the_landing_refuses_still_counts_against_the_pin(tmp_path):
    names = ("R-bare.md", "R-empty-noagree.md", "R-unread.md")
    repo = tree(tmp_path, {n: CASES[n] for n in names})
    notes = R.survey_notes(repo)
    count, listed, declared = R.against_pin(notes)
    assert count == 3 and sorted(listed) == sorted(names) and declared == {}


def test_the_landing_and_the_ratchet_agree_on_every_case(tmp_path):
    """The mechanism, not the check: whatever the landing admits as NEW, the ratchet counts apart or as
    conforming, and whatever it refuses, the ratchet counts against the pin. One rule, two readers."""
    repo = tree(tmp_path, CASES)
    notes = R.survey_notes(repo)
    _, listed, declared = R.against_pin(notes)
    for name, text in CASES.items():
        admitted = landed(repo, name, text) == []
        assert admitted == (name not in listed), (name, admitted, notes[name])
        assert admitted == (notes[name]["conforms"] or name in declared), name
