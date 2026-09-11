"""Step 34 planted worlds — H69 hindsight-to-prediction, base-rate
capped.

DoD: a planted low-base-rate class is refused admission with the
arithmetic shown; an admitted predictor runs shadow-first and is
calibration-tracked; a planted degrading predictor demotes to shadow.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.prediction_pipeline import (
    ClassPredictor, PIPELINE_STAGES, admission_arithmetic,
    qualified_count_ok, register_shadow_prediction)
from adaptive_apex.health.temporal import CalibrationLedger


def _admissible():
    # 20 events/yr, FAR 0.1% over 5000 evals/yr -> 5 FP; precision 0.8
    return admission_arithmetic(
        class_name="fabric_stall", base_rate_per_year=20,
        false_alarm_rate_per_eval=0.001, evals_per_year=5000,
        detection_rate=0.8)   # measured on replay, stated per R1


def test_dod_low_base_rate_class_refused_with_arithmetic_shown():
    # the break-test case: ~1/1000 base at 1% FAR over 18,200 evals
    v = admission_arithmetic(
        class_name="rare_venue_break", base_rate_per_year=0.4,
        false_alarm_rate_per_eval=0.01, evals_per_year=18200,
        detection_rate=1.0)   # even at PERFECT detection it fails
    assert not v.admissible
    assert v.arithmetic.startswith("PREDICTION_INADMISSIBLE")
    assert "precision" in v.arithmetic and "budget" in v.arithmetic
    assert v.projected_false_alarms_per_year == 182.0
    with pytest.raises(FindingMalformed, match="never enters"):
        ClassPredictor(class_name="rare_venue_break", admission=v)


def test_dod_admitted_predictor_is_shadow_first_and_tracked(tmp_path):
    p = ClassPredictor(class_name="fabric_stall", admission=_admissible())
    p.advance("REPRODUCED_PIT", "replayed with PIT integrity, receipts")
    p.advance("LEADING_SIGNALS", "queue-age slope leads by ~2 days")
    p.advance("SHADOW_PREDICTION", "shadow rows accruing, applies nothing")
    led = CalibrationLedger(root=str(tmp_path))
    pred = register_shadow_prediction(
        p, run_on="2026-09-11", text="stall within 3 days",
        confidence=0.6, expected_by="2026-09-14", ledger=led)
    assert pred.prediction_id in led.open_predictions()
    row = led.score(pred, run_on="2026-09-14", happened=True,
                    actual_on="2026-09-13")
    assert row["brier"] == pytest.approx(0.16)


def test_no_skip_route_to_production():
    p = ClassPredictor(class_name="fabric_stall", admission=_admissible())
    with pytest.raises(FindingMalformed, match="never straight to"):
        p.advance("QUALIFIED", "skipping ahead")
    assert PIPELINE_STAGES[-1] == "QUALIFIED"


def test_dod_degrading_predictor_demotes_to_shadow():
    p = ClassPredictor(class_name="fabric_stall", admission=_admissible())
    for stage, ev in [("REPRODUCED_PIT", "e"), ("LEADING_SIGNALS", "e"),
                      ("SHADOW_PREDICTION", "e"),
                      ("PROSPECTIVE_PASS", "unseen fortnight held"),
                      ("QUALIFIED", "ruled live inside the cap")]:
        p.advance(stage, ev)
    p.demote_to_shadow("H60 rows: mean Brier 0.41 over last 10, "
                       "degrading from 0.12")
    assert p.stage == "SHADOW_PREDICTION"
    assert any("demoted" in h for h in p.history)


def test_per_phase_cap_counts_live_predictors():
    ps = []
    for i in range(4):
        p = ClassPredictor(class_name=f"c{i}", admission=_admissible())
        for stage in PIPELINE_STAGES[1:]:
            p.advance(stage, "e")
        ps.append(p)
    ok, words = qualified_count_ok(ps)
    assert not ok and "waits in shadow" in words


def test_break_first_optimistic_default_removed():
    """Break-first catch (addendum 252): detection_rate had a 1.0
    default — optimistic at an admission gate. Now required, bounded,
    and stated with its basis."""
    import pytest as _pt
    with _pt.raises(TypeError):
        admission_arithmetic(class_name="c", base_rate_per_year=1,
                             false_alarm_rate_per_eval=0.01,
                             evals_per_year=100)  # no detection_rate
    with _pt.raises(FindingMalformed, match="detection_rate"):
        admission_arithmetic(class_name="c", base_rate_per_year=1,
                             false_alarm_rate_per_eval=0.01,
                             evals_per_year=100, detection_rate=0.0)


def test_pre_shadow_predictor_does_not_predict(tmp_path):
    p = ClassPredictor(class_name="fabric_stall", admission=_admissible())
    with pytest.raises(FindingMalformed, match="does not predict"):
        register_shadow_prediction(
            p, run_on="2026-09-11", text="x", confidence=0.5,
            expected_by="2026-09-14",
            ledger=CalibrationLedger(root=str(tmp_path)))
