"""F03 / CL-970: the failure-learning report's data-gate line says what the
gate DOES. `data_gate.evaluate`'s not-ready verdict is recorded and refuses no
cell (`scripts/loop_background.py`: *"it changes no verdict here"*); only an
instrument-level refusal of `data_gate.decide` (F03's `_f03.refusal`) stops an
instrument. The line said *"the budget goes elsewhere by construction (the
gate refuses the cell)"*.

PLANTS (RED before the fix): a gate with not-ready records and no instrument
refusal must not claim a refusal, and must say the verdict is recorded only.
TWIN (GREEN before and after): an all-ready gate gives the same line."""

from __future__ import annotations

from adaptive_apex.reporting import failure_learning as fl


def _gate(records):
    return {"run_on": "2026-11-20", "records": records}


NOT_READY = {"A.US@1d@eodhd": {"ready": False, "hard_fails": ["minimum_trades"],
                               "untestable_cells": ["c1", "c2"]},
             "B.US@1d@eodhd": {"ready": True}}


def test_plant_a_not_ready_record_is_not_reported_as_a_refused_cell():
    line = fl.data_gate_line(_gate(NOT_READY))
    assert "refuses the cell" not in line["effect"], \
        "evaluate's not-ready verdict refuses no cell (CL-970)"


def test_plant_the_line_says_the_verdict_is_recorded_and_refuses_nothing():
    line = fl.data_gate_line(_gate(NOT_READY))
    assert "recorded only" in line["effect"] and "refuses no cell" in line["effect"]
    assert line["status"] == "recorded_only"


def test_plant_an_instrument_refusal_is_counted_as_the_only_refusal():
    rec = dict(NOT_READY)
    # an instrument-level refusal, as the loop records it ({"ready": False,
    # **_f03.record()}): `decision.refused_by` set, no cells evaluated
    rec["C.US@1d@eodhd"] = {"ready": False,
                            "decision": {"refused_by": {"check": "splice_seam"}}}
    line = fl.data_gate_line(_gate(rec))
    assert "1 instrument(s) refused" in line["effect"]


def test_twin_an_all_ready_gate_reads_as_before():
    line = fl.data_gate_line(_gate({"B.US@1d@eodhd": {"ready": True}}))
    assert line["failed"].startswith("0 of 1 instruments not ready")
