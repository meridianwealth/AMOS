"""I14 HC-DRILL-REAL — the mutation drill runs the real data gate and
reports per station in the gate's own vocabulary.
"""

from __future__ import annotations

import ast
from pathlib import Path

import numpy as np

from adaptive_apex.health.checkers.correct import PLANTED_DEFECTS
from adaptive_apex.health.drill_real import (DECLARED_NOT_INFERRED, IN_SCOPE, OUTSIDE_SCOPE,
                                             clean_waivers, drill_the_real_gate,
                                             frame_to_gate_args, real_drill_receipt,
                                             real_gate)
from adaptive_apex.research import data_gate as dg

REPO = Path(__file__).resolve().parents[1]


def _frame(n=600, seed=1):
    rng = np.random.default_rng(seed)
    return {"close": 100 + np.cumsum(rng.standard_normal(n) * 0.004),
            "regime": (np.arange(n) // max(n // 4, 1)) % 2.0}


def test_the_adapter_hands_the_gate_what_the_creation_loop_hands_it():
    args = frame_to_gate_args(_frame(), "2026-10-03")
    assert len(args["dated_closes"]) == 600 and max(args["dated_closes"]) == "2026-10-02"
    assert all(v[1] == "FILTERED" for v in args["regime_labels"].values())
    assert args["minimum_trades_per_cell"] == 30 and "a priori" in args["minimum_trades_provenance"]
    v = dg.evaluate(**args)
    assert v.ready and clean_waivers(_frame(), "2026-10-03") == ("ohlc_fields",)


def test_every_planted_defect_is_classified_and_the_seven_cover_the_three_classes():
    classes = set(DECLARED_NOT_INFERRED) | set(IN_SCOPE) | set(OUTSIDE_SCOPE)
    assert classes == set(PLANTED_DEFECTS)


def test_the_first_reading_is_on_the_record_the_gate_refuses_none_of_the_seven():
    """The measurement this row was built to make, pinned: the real gate's
    own scope covers one planted defect (the price-basis splice, splice_seam)
    and a 10% splice passes under its 20x bound; the other six are outside
    its claimed scope or declared-not-inferred by its design. The toy gate
    read 7/7 every night. If this test starts failing because the gate
    catches more, retire it deliberately with the gate's change on record."""
    results, stations = drill_the_real_gate("2026-10-03", seed=1)
    assert sum(r.caught for r in results) == 0
    assert stations["mixed_price_basis"].startswith("PASSED — inside the gate's scope (splice_seam)")
    assert stations["duplicated_series"] == "PASSED — no check of the gate claims it"
    assert stations["look_ahead_field"].endswith("(gate design)")
    r = real_drill_receipt("2026-10-03", seed=1)
    assert r.outcome == "RED" and r.component_no == 17 and r.question_id == "Q17.C1.drill"
    assert "INSIDE its own scope: ['mixed_price_basis']" in r.detail
    assert "panel waivers on the clean frame: ohlc_fields" in r.detail


def test_a_hard_refusal_is_reported_as_refused_by_its_check():
    """A seam beyond the gate's bound is still only a WAIVER; a HARD check
    is the history floor — a frame too short is refused by name."""
    gate = real_gate("2026-10-03", ("ohlc_fields",))
    passed, station = gate(_frame(n=100))
    assert passed is False and station == "data_gate.history_length"
    seam = _frame()
    seam["close"][300:] *= 40.0                   # beyond e^3
    passed, station = gate(seam)
    assert passed is True and station == "data_gate.waived:splice_seam"


def test_a_frame_the_gate_cannot_be_drilled_on_is_red_and_says_so(monkeypatch):
    import adaptive_apex.health.drill_real as m
    monkeypatch.setattr(m, "frame_to_gate_args",
                        lambda frame, run_on: {**frame_to_gate_args(frame, run_on), "provenance": ""})
    r = real_drill_receipt("2026-10-03", seed=1)
    assert r.outcome == "RED" and "refused the CLEAN frame" in r.detail


def test_the_nightly_drills_the_real_gate_and_the_toy_is_gone():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_toy_gate"]
    names = [getattr(n.func, "id", "") for n in ast.walk(tree) if isinstance(n, ast.Call)]
    assert names.count("real_drill_receipt") == 1 and names.count("mutation_drill") == 0
