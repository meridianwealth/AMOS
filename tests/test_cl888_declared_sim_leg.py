"""F236 / CL-888 (session A6, 2026-11-20; RATIFIED by Hussain, ledger 6d451fde, "the ones which are ready are
ratified": R-CL888-1 option (ii), R-CL888-2 option (f)). A research note first committed after the build reads
its SIMULATION leg from one declared line, by path, at every landing that touches it; a planted run may stand as
the leg only under its own name and is counted apart; earlier notes keep their reading and those whose leg stands
on words are listed by name. Research note research/R-CL888-sim-leg-scope.md; gate
scripts/mc_cl888_sim_leg_readers.py.

Measured on the base 38c23093: all 15 RED, the plants for the fault and the twins only because the reader they
call did not exist there. After the build: 15 passed. The fault itself was also shown through the real route: a
dry run of a new note whose only simulation leg is the word was refused, where the base admits it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import r24_conformance as R  # noqa: E402

LEGS = ("# R-X\n\n| A | Reiter 1978 | x |\n\nMeasured on our stores: 3 of 9.\n\n"
        "**Agreement:** the legs agree.\n\n")
GATE_OK = 'R24 = {"red": ["--plant-x"], "green": ["twin"], "same_path": "p", "seeds": {"fixed": [1], "fresh": "f"}}\n'
GATE_NO_R24 = "print('no declaration')\n"
CUT = {"research/R-OLD.md"}


def _cutover(before=("R-OLD.md",)):
    return json.dumps({"notes_before": sorted(before)})


def _reader(files):
    """The landing tree: path -> text, the cutover record among them."""
    tree = {R.CUTOVER_REL: _cutover(), "scripts/mc_ok.py": GATE_OK, "scripts/mc_bare.py": GATE_NO_R24,
            "tests/test_ok.py": "def test_x():\n    pass\n"}
    tree.update(files)
    return lambda path: tree.get(path)


def _land(path, head, text, extra=None):
    files = {path: text}
    files.update(extra or {})
    return R.landing_reasons({path: head}, {path: text}, _reader(files))


# ---------------------------------------------------------------- plants (RED on the base)
def test_plant_a_new_note_whose_only_simulation_is_the_word_is_refused():
    why = _land("research/R-NEW.md", None, LEGS + "The simulation is the argument above.\n")
    assert len(why) == 1 and "simulation" in why[0]
    assert R.SIM_LINE_FORM in why[0] and R.PLANT_LINE_FORM in why[0]


def test_plant_a_declared_line_naming_a_gate_that_does_not_exist_is_refused():
    why = _land("research/R-NEW.md", None, LEGS + "**Simulation leg:** scripts/mc_planned.py\n")
    assert len(why) == 1 and "scripts/mc_planned.py" in why[0] and "does not exist" in why[0]


def test_plant_a_line_that_names_no_file_is_refused():
    why = _land("research/R-NEW.md", None,
                LEGS + "**Simulation leg.** None owed: no figure, threshold or policy moves.\n")
    assert len(why) == 1 and "no declared" in why[0]


def test_plant_a_gate_without_a_conforming_r24_is_refused():
    why = _land("research/R-NEW.md", None, LEGS + "**Simulation leg:** scripts/mc_bare.py\n")
    assert len(why) == 1 and "R24" in why[0]


def test_plant_each_kind_on_the_other_kinds_line_is_refused():
    assert _land("research/R-NEW.md", None, LEGS + "**Simulation leg:** tests/test_ok.py\n")
    assert _land("research/R-NEW.md", None, LEGS + "**Simulation leg (planted run):** scripts/mc_ok.py\n")


def test_plant_an_edit_that_drops_the_line_from_a_post_cutover_note_is_refused():
    head = LEGS + "**Simulation leg:** scripts/mc_ok.py\n"
    why = _land("research/R-NEW.md", head, LEGS + "The simulation is above.\n")
    assert len(why) == 1 and "R-NEW.md" in why[0]


def test_plant_drill_note_gaps_read_a_post_cutover_note_by_its_line(tmp_path):
    from adaptive_apex.health import fix_judgement as FJ
    _repo(tmp_path, {"research/R-NEW.md": LEGS + "The simulation is above.\n"})
    gaps = FJ.drill_note_gaps("research/R-NEW.md", str(tmp_path))
    assert any("simulation" in g for g in gaps)


# ---------------------------------------------------------------- twins (GREEN on both)
def test_twin_a_declared_gate_with_r24_is_admitted_as_a_simulation():
    text = LEGS + "**Simulation leg:** `scripts/mc_ok.py`; fixed and fresh seed.\n"
    assert _land("research/R-NEW.md", None, text) == []
    assert R.declared_leg(text, _reader({}))[0] == "simulation"


def test_twin_a_gate_landing_in_the_same_commit_is_admitted():
    text = LEGS + "**Simulation leg:** scripts/mc_new.py\n"
    assert _land("research/R-NEW.md", None, text, {"scripts/mc_new.py": GATE_OK}) == []


def test_twin_a_planted_run_named_as_one_is_admitted_as_planted():
    text = LEGS + "**Simulation leg (planted run):** tests/test_ok.py\n"
    assert _land("research/R-NEW.md", None, text) == []
    assert R.declared_leg(text, _reader({}))[0] == "planted"


def test_twin_a_pre_cutover_note_keeps_its_reading_and_a_marked_note_is_admitted():
    assert _land("research/R-OLD.md", LEGS, LEGS + "The simulation is above.\nmore\n") == []
    marked = "**Four-step: step 2 of 4**\n\n# R-X\n"
    assert _land("research/R-NEW.md", None, marked) == []
    assert _land("research/R-NEW.md", marked, marked + "more\n") == []


def test_twin_without_a_cutover_record_the_landing_is_what_it_was():
    words = LEGS + "The simulation is above.\n"
    assert R.landing_reasons({"research/R-NEW.md": None}, {"research/R-NEW.md": words}) == []
    assert R.landing_reasons({"research/R-NEW.md": None}, {"research/R-NEW.md": words}, lambda p: None) == []


# ---------------------------------------------------------------- the census, counted apart and listed
def _repo(root, notes, before=("R-OLD.md",)):
    for d in ("research", "scripts", "tests", "artifacts"):
        (root / d).mkdir(exist_ok=True)
    (root / R.CUTOVER_REL).write_text(_cutover(before), encoding="utf-8")
    (root / "scripts" / "mc_ok.py").write_text(GATE_OK, encoding="utf-8")
    (root / "tests" / "test_ok.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    for rel, text in notes.items():
        (root / rel).write_text(text, encoding="utf-8")


def test_the_census_counts_planted_legs_apart_and_lists_the_word_legs_by_name(tmp_path):
    _repo(tmp_path, {
        "research/R-OLD.md": LEGS + "The simulation is above.\n",            # before, words only: listed
        "research/R-OLDGATE.md": LEGS + "scripts/mc_ok.py ran.\n",           # before, names a gate: not listed
        "research/R-NEW.md": LEGS + "**Simulation leg (planted run):** tests/test_ok.py\n",
        "research/R-NEW2.md": LEGS + "The simulation is above.\n",           # after, words only: nonconforming
    }, before=("R-OLD.md", "R-OLDGATE.md"))
    notes = R.survey_notes(str(tmp_path))
    assert notes["R-OLD.md"]["conforms"] and notes["R-OLD.md"]["word_leg"]
    assert notes["R-OLDGATE.md"]["conforms"] and not notes["R-OLDGATE.md"]["word_leg"]
    assert notes["R-NEW.md"]["conforms"] and notes["R-NEW.md"]["leg_kind"] == "planted"
    assert not notes["R-NEW2.md"]["conforms"] and notes["R-NEW2.md"]["after_cutover"]
    assert R.word_leg_notes(notes) == ["R-OLD.md"]


def test_the_route_reads_the_landing_tree():
    src = (REPO / "tools" / "safe_commit.py").read_text(encoding="utf-8")
    assert "R24C.landing_reasons(heads, texts, read_landed)" in src


def test_the_real_tree_carries_the_cutover_record_and_every_listed_note_exists():
    before = R.load_cutover(str(REPO))
    assert before, "artifacts/r24_sim_leg_cutover.json is the build's record of which notes came before"
    missing = sorted(n for n in before if not (REPO / "research" / n).exists())
    assert missing == [], missing
