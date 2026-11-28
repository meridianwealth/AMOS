"""CL-20's general form: each checker question labelled by its discrimination
evidence. Two-way: what must be named UNPROVEN, and the twins that must not."""

from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.health import question_proof as qp

REPO = Path(__file__).resolve().parents[1]


def _led(q, outcomes, detail="ok"):
    return [{"question_id": q, "run_on": f"2026-09-{i + 1:02d}", "outcome": o, "detail": detail}
            for i, o in enumerate(outcomes)]


def _ev(q, outcome, detail="x"):
    return f"receipt CORRECT/50/{q} {outcome}: {detail}"


def _state(led, hist=()):
    return {r.question: r.state for r in qp.read_questions(led, list(hist))}


def test_a_question_green_every_night_and_never_planted_is_unproven():
    assert _state(_led("Q1.A1", ["GREEN"] * 31)) == {"Q1.A1": qp.UNPROVEN}


def test_a_flip_under_a_caught_or_shadow_plant_is_planted_evidence():
    led = _led("Q9.A1", ["GREEN"] * 5) + _led("HC.x", ["GREEN"] * 5)
    hist = [{"rows": [{"grade": "CAUGHT", "evidence": [_ev("Q9.A1", "AMBER")]},
                      {"grade": "SHADOW", "evidence": [_ev("HC.x", "SKIPPED",
                                                           "SHADOW — it would read AMBER: y")]}]}]
    assert _state(led, hist) == {"Q9.A1": qp.PLANTED, "HC.x": qp.PLANTED}


def test_an_indiscriminate_plant_or_an_error_under_a_plant_proves_nothing():
    led = _led("Q2.A1", ["GREEN"] * 5) + _led("Q3.A1", ["GREEN"] * 5)
    hist = [{"rows": [{"grade": "INDISCRIMINATE", "evidence": [_ev("Q2.A1", "RED")]},
                      {"grade": "CAUGHT", "evidence": [_ev("Q3.A1", "ERROR")]},
                      {"grade": "MISSED", "evidence": [_ev("Q3.A1", "RED")]}]}]
    assert _state(led, hist) == {"Q2.A1": qp.UNPROVEN, "Q3.A1": qp.UNPROVEN}


def test_a_live_flip_is_fired_live_and_skipped_or_error_alone_is_no_verdict():
    led = (_led("Q4.A1", ["GREEN", "AMBER", "GREEN"])
           + _led("Q5.A1", ["SKIPPED", "ERROR", "ABSENT"])
           + _led("Q6.A1", ["SKIPPED"], "SHADOW — not adopted; it would read AMBER: z"))
    assert _state(led) == {"Q4.A1": qp.FIRED_LIVE, "Q5.A1": qp.NO_VERDICT, "Q6.A1": qp.FIRED_LIVE}


def test_the_receipt_is_amber_naming_unproven_and_shadow_caps_it_without_hiding_it():
    rs = qp.read_questions(_led("Q1.A1", ["GREEN"] * 9) + _led("Q4.A1", ["AMBER"]), [])
    r = qp.receipt_from("2026-10-07", rs)
    assert r.outcome == "AMBER" and "Q1.A1 (9 nights)" in r.detail and "not broken" in r.detail
    s = qp.receipt_from("2026-10-07", rs, shadow=True)
    assert s.outcome == "SKIPPED" and "would read AMBER" in s.detail and "Q1.A1" in s.detail
    g = qp.receipt_from("2026-10-07", qp.read_questions(_led("Q4.A1", ["AMBER"]), []))
    assert g.outcome == "GREEN"
    assert qp.receipt_from("2026-10-07", []).outcome == "SKIPPED"


def test_its_own_receipt_is_never_counted_and_the_nightly_and_gate_are_wired():
    led = _led(qp.QUESTION, ["SKIPPED"] * 3)
    assert qp.QUESTION not in _state(led)
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert 'shadow="HC.discrimination.questions" in in_shadow' in src
    from adaptive_apex.health.detector_changes import refused_questions, unclaimed_questions
    assert "HC.discrimination.questions" in refused_questions(".")       # born in shadow
    assert unclaimed_questions(".") == []
    rec = json.loads((REPO / "artifacts" / "mc_question_proof.json").read_text(encoding="utf-8"))
    assert rec["verdict"] == "GREEN" and set(rec["mutants_must_be_red"].values()) == {"RED"}
