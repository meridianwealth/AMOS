"""CL-1151 and CL-1152 (F35, session A2): the step-4 run-1 gates of two settled rows are carried under R-CL958-1.

`scripts/mc_r_cl995_1_misshape_excusal.py` (CL-995 FIXED, 1646) reads RED on G1 alone, its recorded result;
`scripts/mc_r_cl1082_1_answered_later.py` (CL-1082 FIXED, 1754) reads RED on P3 alone. Each is a class entry whose
clauses are exactly what its RECORDED run reads; any other red still fails and names its clause.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import accepted_reds as AR

REPO = Path(__file__).resolve().parents[1]
GATES = {"scripts/mc_r_cl995_1_misshape_excusal.py": {"G1"},
         "scripts/mc_r_cl1082_1_answered_later.py": {"P3"}}


def test_plant_both_run1_gates_are_class_entries():
    for gate, clauses in GATES.items():
        e = AR.CLASS_ENTRIES[gate]
        assert set(e.clauses) == clauses and e.settled in AR.CLASS_SETTLED
        assert gate in AR.class_entries()


def test_plant_each_recorded_run_reads_exactly_its_clauses():
    for gate, clauses in GATES.items():
        e = AR.CLASS_ENTRIES[gate]
        out = (REPO / e.record).read_text(encoding="utf-8")
        assert AR.READERS[e.reader](out) == clauses, gate


def test_twin_a_new_red_clause_is_outside_the_set():
    e = AR.CLASS_ENTRIES["scripts/mc_r_cl1082_1_answered_later.py"]
    out = (REPO / e.record).read_text(encoding="utf-8").replace(
        "P1: items ['ADD-9001'] reported True (want True)", "P1: items ['ADD-9001'] reported False (want True)")
    assert AR.READERS[e.reader](out) == {"P1", "P3"}
    e2 = AR.CLASS_ENTRIES["scripts/mc_r_cl995_1_misshape_excusal.py"]
    out2 = (REPO / e2.record).read_text(encoding="utf-8").replace("G3 True", "G3 False")
    assert AR.READERS[e2.reader](out2) == {"G1", "G3"}


def test_twin_unreadable_output_is_never_accepted():
    for gate in GATES:
        e = AR.CLASS_ENTRIES[gate]
        assert AR.READERS[e.reader]("Traceback (most recent call last):\nAttributeError: x") == {AR.UNREADABLE}
