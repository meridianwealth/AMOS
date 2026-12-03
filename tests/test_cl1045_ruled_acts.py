"""F273 / CL-1045: a ruled option's held switch is read against the ledger, and an act still owed is named.

Plants (each RED on the tree before the build, where `ruled_acts` did not exist): a switch held after its ruling
reads UNAPPLIED; a switch the registry forgot is caught by the recall guard; a ruling the same addendum says is
NOT ruled is not read as ruled. Twins: the same switch flipped reads APPLIED; unruled reads HELD; a ratified
condition reads ON_CONDITION; a vanished literal reads MISSING.
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex.governance import ruled_acts as RA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LEDGER = """# ledger

## Addendum 1540 — something else (session X; 2026-12-01)

RULINGS: none.

## Addendum 1542 — TWO rulings RATIFIED by Hussain as recommended, "yes" (session amos-assistant; 2026-12-02)

1. R-CL900-1 (CL-900, `research/x.md`): (a) as built; pkg.mod.SWITCH turns on.
2. R-CL901-1 (CL-901): the switch is taken up again once run 2 reads.

RULINGS: CL-900 and CL-901 RATIFIED by Hussain, *"yes"*. Not ruled here: R-CL903-1.
"""


def _tree(tmp_path, value="False", comment="#: R-CL900-1: HELD False until his yes."):
    pkg = tmp_path / "adaptive_apex" / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "mod.py").write_text(f"{comment}\nSWITCH = {value}\n", encoding="utf-8")
    return str(tmp_path)


def _sw(**kw):
    base = dict(path="adaptive_apex/pkg/mod.py", name="SWITCH", held=False, ruled=True, ruling="R-CL900-1",
                row="CL-900", held_test="tests/test_x.py::test_held")
    base.update(kw)
    return RA.HeldSwitch(**base)


def test_plant_a_ruled_switch_still_held_reads_unapplied_with_its_act(tmp_path):
    root = _tree(tmp_path)
    [r] = RA.census(root, LEDGER, switches=[_sw()], owners=lambda row: ("F900-X", None, True))
    assert r.state == RA.UNAPPLIED
    assert r.addendum == 1542 and r.day == "2026-12-02"
    line = r.line()
    assert "ACT OWED: set SWITCH = True" in line and "retire tests/test_x.py::test_held" in line
    assert "NO OPEN HAND" in line and "CLOSE QUEUED" in line


def test_twin_the_same_switch_flipped_reads_applied(tmp_path):
    root = _tree(tmp_path, value="True")
    [r] = RA.census(root, LEDGER, switches=[_sw()])
    assert r.state == RA.APPLIED and "ACT OWED" not in r.line()


def test_twin_an_unruled_switch_reads_held(tmp_path):
    root = _tree(tmp_path)
    [r] = RA.census(root, LEDGER, switches=[_sw(ruling="R-CL902-1", row="CL-902")])
    assert r.state == RA.HELD


def test_twin_a_ratified_condition_reads_on_condition_not_owed(tmp_path):
    root = _tree(tmp_path)
    [r] = RA.census(root, LEDGER, switches=[_sw(ruling="R-CL901-1", row="CL-901", condition="once run 2 reads")])
    assert r.state == RA.ON_CONDITION and "ACT OWED" not in r.line()


def test_twin_a_vanished_literal_reads_missing(tmp_path):
    root = _tree(tmp_path)
    [r] = RA.census(root, LEDGER, switches=[_sw(name="GONE")])
    assert r.state == RA.MISSING


def test_none_held_addendum_switch_set_to_a_number_reads_applied(tmp_path):
    root = _tree(tmp_path, value="1542")
    [r] = RA.census(root, LEDGER, switches=[_sw(held=None, ruled=RA.ADDENDUM)])
    assert r.state == RA.APPLIED


def test_plant_an_id_the_addendum_says_is_not_ruled_is_not_read_as_ruled():
    ruled = RA.ruled_ids(LEDGER)
    assert {"R-CL900-1", "R-CL901-1"} <= set(ruled)
    assert "R-CL903-1" not in ruled
    assert ruled["R-CL900-1"].addendum == 1542


def test_plant_an_undeclared_held_switch_is_caught_by_the_recall_guard(tmp_path):
    root = _tree(tmp_path)
    found = RA.undeclared(root, switches=[], not_switches={})
    assert [(u["name"], u["ids"]) for u in found] == [("SWITCH", ["R-CL900-1"])]
    assert RA.undeclared(root, switches=[_sw()], not_switches={}) == []


def test_twin_held_at_a_stage_is_not_the_held_form(tmp_path):
    root = _tree(tmp_path, comment="#: R-CL481-1 (provisional): False = a hold is held at the forward stage's intake.")
    assert RA.undeclared(root, switches=[], not_switches={}) == []


def test_owed_by_rows_names_only_the_rows_switches(tmp_path):
    root = _tree(tmp_path)
    got = RA.owed_by_rows(["cl-900"], root, LEDGER, switches=[_sw(), _sw(row="CL-999", ruling="R-CL999-1")])
    assert [r.switch.row for r in got] == ["CL-900"]


def test_every_declared_switch_exists_in_this_tree():
    missing = [f"{s.path}::{s.name}" for s in RA.HELD_SWITCHES
               if RA.current_value(ROOT, s.path, s.name) is RA._MISSING]
    assert missing == []


def test_every_declared_switch_would_be_caught_if_undeclared():
    """The recall guard's form reads every literal the registry declares (measured 9 of 9 on 2026-12-03); a switch
    already applied (no longer None/False) is out of the guard's reach by design."""
    held_now = [s for s in RA.HELD_SWITCHES if RA.current_value(ROOT, s.path, s.name) == s.held]
    caught = {(u["path"], u["name"]) for u in RA.undeclared(ROOT, switches=[], not_switches={})}
    assert [f"{s.path}::{s.name}" for s in held_now if (s.path, s.name) not in caught] == []


@pytest.mark.parametrize("value", ["None", "False"])
def test_the_guard_ignores_a_literal_with_no_ruling_id(tmp_path, value):
    root = _tree(tmp_path, value=value, comment="#: HELD for a later word.")
    assert RA.undeclared(root, switches=[], not_switches={}) == []
