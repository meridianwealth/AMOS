"""The judge: fixed order, one verdict, and records that outlive their unruled
thresholds.
"""

from __future__ import annotations

import random

import pytest

from adaptive_apex.research.creation_score import compute
from adaptive_apex.research.judge import (
    G3Record, G4Record, G5Annotation, JudgeMisuse, Judgement,
    g3_predicted_retention, g4_correlation_to_book, judge)
from adaptive_apex.research.robustness_gate import DoorState, assemble


def _g1(**overrides):
    base = dict(
        observations=1000, min_track_record=300.0, plateau_passed=True,
        median_lag_bars=2.0, median_hold_bars=10.0,
        resampled_p95_drawdown=0.10, drawdown_limit=0.25,
        cost_sr_per_year=0.05, family_cost_ceiling=0.13,
        kc1_pass=True, kc1_ratio=1.5, kc2_pass=True, kc2_ratio=0.8,
        kc3_pass=True)
    base.update(overrides)
    return assemble(**base)


def _score():
    rng = random.Random(3)
    returns = [rng.gauss(0.001, 0.02) for _ in range(600)]
    return compute(returns, effective_trials=5, trial_sr_variance=0.0004)


def _g3():
    return g3_predicted_retention(in_sample_score=1.0, out_of_sample_score=0.6)


def _g4_empty():
    return g4_correlation_to_book({}, held_book=())


def _g5():
    return G5Annotation(edge_class="trend", historical_fade_rate=0.3)


# ------------------------------------------------------------- the fixed order

def test_a_failed_g1_short_circuits_and_no_score_is_recorded():
    """Health checks disqualify, never rank (R-CL-03) — and a disqualified
    row must not carry a creation score."""
    verdict = judge(g1=_g1(kc1_pass=False, kc1_ratio=0.9), g2=_score(),
                    g3=_g3(), g4=_g4_empty(), g5=_g5())
    assert verdict.state is DoorState.FAILED
    assert verdict.decided_by == "G1"
    assert verdict.g2 is None, "a disqualified strategy must not be scored"
    assert "failed: G1" in verdict.reason


def test_an_unevaluable_g1_leaves_the_judgement_unevaluable():
    verdict = judge(g1=_g1(cost_sr_per_year=None, family_cost_ceiling=None),
                    g2=_score(), g3=_g3(), g4=_g4_empty(), g5=_g5())
    assert verdict.state is DoorState.CANNOT_EVALUATE
    assert verdict.decided_by == "G1"


def test_a_passed_g1_with_no_score_is_refused():
    """A passed row with no score cannot be ranked, decayed or compared."""
    with pytest.raises(JudgeMisuse, match="no creation score"):
        judge(g1=_g1(), g2=None, g3=_g3(), g4=_g4_empty(), g5=_g5())


def test_missing_g3_or_g4_records_are_refused_not_skipped():
    """An absent record is indistinguishable from a question never asked, and
    F23 reserves their columns."""
    with pytest.raises(JudgeMisuse, match="must be RECORDS"):
        judge(g1=_g1(), g2=_score(), g3=None, g4=_g4_empty(), g5=_g5())
    with pytest.raises(JudgeMisuse, match="must be RECORDS"):
        judge(g1=_g1(), g2=_score(), g3=_g3(), g4=None, g5=_g5())


def test_a_full_pass_is_decided_by_g2_and_carries_everything():
    verdict = judge(g1=_g1(), g2=_score(), g3=_g3(), g4=_g4_empty(), g5=_g5())
    assert verdict.state is DoorState.PASSED
    assert verdict.decided_by == "G2"
    assert verdict.g2 is not None
    assert verdict.g3.threshold == "unruled"
    assert verdict.g4.line == "unruled"
    assert "no haircut" in verdict.g5.note


def test_the_judgement_exposes_no_boolean_shortcut():
    verdict = judge(g1=_g1(), g2=_score(), g3=_g3(), g4=_g4_empty(), g5=_g5())
    assert not hasattr(verdict, "passed")


# ---------------------------------------------------------------------- g3

def test_g3_records_the_ratio_and_does_not_gate_on_it():
    """The threshold is unruled; failing on it would be ruling it here."""
    poor = g3_predicted_retention(in_sample_score=1.0, out_of_sample_score=0.1)
    assert poor.predicted_retention == pytest.approx(0.1)
    verdict = judge(g1=_g1(), g2=_score(), g3=poor, g4=_g4_empty(), g5=_g5())
    assert verdict.state is DoorState.PASSED, (
        "a 10% retention is recorded, not failed — the threshold is unruled")


def test_g3_with_no_in_sample_edge_is_undefined_not_zero():
    record = g3_predicted_retention(in_sample_score=0.0, out_of_sample_score=0.5)
    assert record.predicted_retention is None
    assert "undefined" in record.reason


# ---------------------------------------------------------------------- g4

def test_an_empty_held_book_is_a_recorded_triviality():
    record = _g4_empty()
    assert record.trivially_passed is True
    assert record.correlation_to_book is None
    assert "cold start" in record.reason


def _dates(n):
    return [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]


def test_g4_weights_the_book_by_running_score():
    """Fixture extended 2026-09-03: under R-CL-25 the old stranger's thin
    joint tail became UNMEASURED and rightly fell out of the mean, so the
    weighting property had nothing to act on. Shared crash days give both
    pairs MEASURED tails; the assertion is unchanged."""
    import math
    n = 900
    d = _dates(n)
    candidate = {d[i]: (-0.05 - 0.01 * math.sin(i) if i % 12 == 0
                        else math.sin(i / 7) * 0.02) for i in range(n)}
    twin = dict(candidate)                                   # correlation ~1
    stranger = {d[i]: (-0.05 - 0.01 * math.cos(i) if i % 12 == 0
                       else math.cos(i / 3) * 0.02) for i in range(n)}

    heavy_twin = g4_correlation_to_book(
        candidate, held_book=[("twin", twin, 10.0), ("s", stranger, 0.1)])
    heavy_stranger = g4_correlation_to_book(
        candidate, held_book=[("twin", twin, 0.1), ("s", stranger, 10.0)])
    assert heavy_twin.correlation_to_book > heavy_stranger.correlation_to_book, (
        "weighting by running score must pull the mean toward the heavy member")


def test_g4_records_thin_pairs_as_unmeasured_and_cannot_pass_on_them():
    """R-CL-25 rewrite (2026-09-03; was test_g4_surfaces_the_shrunk_pair_
    count): a thin pair is UNMEASURED — excluded from the mean, counted,
    and the record says gate 4 cannot pass on it. The shrink is gone."""
    n = 200                                    # short enough to be thin
    d = _dates(n)
    candidate = {d[i]: 0.001 * ((i % 11) - 5) for i in range(n)}
    other = {d[i]: 0.001 * ((i % 13) - 6) for i in range(n)}
    record = g4_correlation_to_book(candidate, held_book=[("o", other, 1.0)])
    assert record.unmeasured_pairs >= 1
    assert record.correlation_to_book is None  # nothing measured remains
    assert "R-CL-25" in record.reason and "cannot pass" in record.reason


def test_an_all_zero_weight_book_is_refused():
    with pytest.raises(JudgeMisuse, match="nobody scores"):
        g4_correlation_to_book({}, held_book=[("a", {}, 0.0)])


def test_a_negative_weight_is_refused():
    with pytest.raises(JudgeMisuse, match="negative running score"):
        g4_correlation_to_book({}, held_book=[("a", {}, -1.0)])


def test_it_is_deterministic():
    a = judge(g1=_g1(), g2=_score(), g3=_g3(), g4=_g4_empty(), g5=_g5())
    b = judge(g1=_g1(), g2=_score(), g3=_g3(), g4=_g4_empty(), g5=_g5())
    assert a == b



# ---- item 13B (addendum 304): the prediction's basis persists beside it

def test_13b_g3_persisted_fields_carry_both_inputs_and_make_a_near_zero_denominator_visible():
    from adaptive_apex.research.judge import g3_persisted_fields
    ok = g3_predicted_retention(in_sample_score=1.0, out_of_sample_score=0.7)
    f = g3_persisted_fields(ok)
    assert f == {"g3": 0.7, "g3_in_sample": 1.0, "g3_out_of_sample": 0.7,
                 "g3_reason": ""}
    absurd = g3_predicted_retention(in_sample_score=0.005, out_of_sample_score=1.1)
    fa = g3_persisted_fields(absurd)
    assert fa["g3"] == pytest.approx(220.0)
    assert fa["g3_in_sample"] == 0.005              # the 221.8 on disk, explained
    undefined = g3_predicted_retention(in_sample_score=0.0, out_of_sample_score=0.5)
    fu = g3_persisted_fields(undefined)
    assert fu["g3"] is None and "not positive" in fu["g3_reason"]
