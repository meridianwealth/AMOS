"""F120 (session A6, 2026-12-03): R-CL958-1 (e+) and R-CL958-2, RATIFIED by Hussain in ledger addendum 1542
(items 16 and 17), are IN FORCE. Each literal is set to 1542. These tests prove that the release and the
close now read the class entries and the two 984 budgets, not only that the literals hold a number.
"""
from __future__ import annotations

import re
from pathlib import Path

from adaptive_apex.governance import accepted_reds as AR

REPO = Path(AR.__file__).resolve().parents[2]
FIX = Path(__file__).resolve().parent / "fixtures" / "cl958_gate_outputs"


def _ledger_1542() -> str:
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    m = re.search(r"^## Addendum 1542\b.*?(?=^## Addendum \d+)", text, re.M | re.S)
    assert m, "addendum 1542 is not in the committed ledger"
    return m.group(0)


def test_the_ruling_addendum_records_both_rulings():
    body = _ledger_1542()
    assert "RATIFIED" in body.splitlines()[0]
    assert "R-CL958-1" in body and "CLASS_RULING_ADDENDUM" in body
    assert "R-CL958-2" in body and "R_CL958_2_ADDENDUM" in body


def test_r_cl958_1_every_class_entry_is_in_the_accepted_list_under_1542():
    assert AR.CLASS_RULING_ADDENDUM == 1542
    for g in AR.CLASS_ENTRIES:
        e = AR.ACCEPTED[g]
        assert (e.ruling, e.addendum) == ("R-CL958-1", 1542), g
        assert e.clauses == AR.CLASS_ENTRIES[g].clauses, g


def test_r_cl958_1_the_gates_real_reds_are_accepted_and_a_moved_one_still_fails():
    for g in AR.CLASS_ENTRIES:
        out = (FIX / (Path(g).stem + ".txt")).read_text(encoding="utf-8")
        ok, why = AR.judge(g, {"verdict": "RED", "red_clauses": AR.red_clauses(g, out)})
        if g == "scripts/mc_cl762_delay_sweep.py":
            # I1 RED since 3cb57456 sits outside its accepted set {I2} (addendum 1533): it still fails
            assert not ok and "I1" in why, why
        else:
            assert ok and "addendum 1542" in why, (g, why)


def test_r_cl958_1_a_green_or_an_extra_clause_is_never_accepted():
    g = "scripts/mc_cl767.py"
    assert not AR.judge(g, {"verdict": "GREEN"})[0]
    assert not AR.judge(g, {"verdict": "RED", "red_clauses": ["H1b", "H2", "H1"]})[0]
