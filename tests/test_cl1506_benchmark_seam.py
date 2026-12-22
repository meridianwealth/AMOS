"""F03 / CL-1506 (session A8): a UNIT STEP in a held series is not a return, so a benchmark step read across it
is UNMEASURED, exactly as a hole is (F284 / CL-1135, R-CL1135-1, RULED ledger addendum 1834: "a benchmark with a
hole is UNMEASURED, never filled"). Research: research/R-CL1506-mxnzar-unit-step.md.

The seam line is the estate's one line, `research/data_defects.SEAM_LOG_RETURN` (e^3, ~20x; a priori, sentinel
2026-09-02, CL-39 break-test), read here and never restated: `benchmark_over_bars` was the one reader of a cached
daily close that no defect reading reached (creation parks MXNZAR.FOREX 1d on `splice_seam`; the held book drops
its seam and quantised windows under CL-308).

Plants (RED on HEAD 99d3cc2d): a x1000 step and a /1000 step between two path bars, a stepped leg in a two-leg
basket, MXNZAR.FOREX's own 2025-05-01 -> 2025-05-02 closes, and a step just past the line.
Green twins: the same paths with a large REAL move (+50%), with the step in the cache but outside the path's dates,
and a step just inside the line, each measured exactly as before.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.research import data_defects as dd
from adaptive_apex.testing import evidence_sizing as ES

DATES = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08"]


def _leg(*closes):
    return dict(zip(DATES, closes))


# ---------------------------------------------------------------- plants (RED on HEAD)

def test_plant_a_x1000_unit_step_between_two_bars_leaves_the_benchmark_unmeasured():
    assert ES.benchmark_over_bars(DATES, {"A": _leg(0.0009, 0.0009, 0.9459, 0.9386)}) is None


def test_plant_a_div1000_unit_step_leaves_the_benchmark_unmeasured():
    assert ES.benchmark_over_bars(DATES, {"A": _leg(945.9, 938.6, 0.9386, 0.94)}) is None


def test_plant_one_stepped_leg_of_two_leaves_the_basket_unmeasured():
    closes = {"A": _leg(100.0, 101.0, 102.0, 101.5), "B": _leg(0.0009, 0.0009, 0.9459, 0.9386)}
    assert ES.benchmark_over_bars(DATES, closes) is None


def test_plant_mxnzar_own_closes_across_2025_05_02_are_unmeasured():
    dates = ["2025-04-29", "2025-04-30", "2025-05-01", "2025-05-02", "2025-05-05"]
    cl = {"2025-04-29": 0.0009, "2025-04-30": 0.0009, "2025-05-01": 0.0009,
          "2025-05-02": 0.9459, "2025-05-05": 0.9386}
    assert ES.benchmark_over_bars(dates, {"MXNZAR.FOREX": cl}) is None


def test_plant_a_step_just_past_the_estate_line_is_unmeasured():
    up = math.exp(dd.SEAM_LOG_RETURN) * 1.001
    assert ES.benchmark_over_bars(DATES, {"A": _leg(1.0, 1.0, up, up)}) is None


# ---------------------------------------------------------------- green twins (same path, healthy)

def test_twin_a_large_real_move_is_measured_as_before():
    got = ES.benchmark_over_bars(DATES, {"A": _leg(1.0, 1.0, 1.5, 1.5)})
    assert got == pytest.approx([0.0, 0.5, 0.0])


def test_twin_a_step_outside_the_path_dates_is_not_read():
    cl = _leg(0.9459, 0.9386, 0.94, 0.95)
    cl["2026-01-02"] = 0.0009                    # the step sits before the path: never read
    got = ES.benchmark_over_bars(DATES, {"A": cl})
    assert got == pytest.approx([0.9386 / 0.9459 - 1, 0.94 / 0.9386 - 1, 0.95 / 0.94 - 1])


def test_twin_a_step_just_inside_the_estate_line_is_measured():
    up = math.exp(dd.SEAM_LOG_RETURN) * 0.999
    got = ES.benchmark_over_bars(DATES, {"A": _leg(1.0, 1.0, up, up)})
    assert got == pytest.approx([0.0, up - 1.0, 0.0])


def test_twin_a_basket_with_no_step_is_the_equal_weight_mean_as_before():
    closes = {"A": _leg(100.0, 110.0, 99.0, 99.0), "B": _leg(10.0, 10.0, 11.0, 11.0)}
    got = ES.benchmark_over_bars(DATES, closes)
    assert got == pytest.approx([(0.10 + 0.0) / 2, (-0.10 + 0.10) / 2, 0.0])
