"""I21 HC-DETECTOR-GATE — no question is wired into the checker without the
five checks on the record, and two of the five are read from the benchmark.
"""

from __future__ import annotations

from pathlib import Path

from adaptive_apex.health import detector_changes as dc
from adaptive_apex.health.detector_gate import DetectorChange

REPO = Path(__file__).resolve().parents[1]


def _reg(classes=("K10",), after=1, **kw):
    base = dict(
        change=DetectorChange("X", "x", "an event", "a rule"),
        questions=("HC.x",), classes=classes, adopted_after_row=after,
        catches_original=(True, "named it"),
        quiet_on_non_events=(True, "silent on the live estate"),
        alarm_cost_fits=(True, "0 a week"))
    base.update(kw)
    return dc.Registered(**base)


def _row(*results):
    return {"rows": [{"klass": k, "seed": s, "grade": g} for k, s, g in results]}


def test_prospective_evidence_is_only_what_was_first_planted_after_adoption():
    history = [_row(("K10", 1, "MISSED"), ("K10", 2, "MISSED")),     # before the rule
               _row(("K10", 1, "CAUGHT"), ("K10", 2, "CAUGHT")),     # same instances
               _row(("K10", 101, "CAUGHT"), ("K10", 102, "MISSED"))]  # unseen
    adjacent, prospective = dc.benchmark_checks(_reg(), history)
    assert adjacent == (True, "2 of 2 instances planted before adoption of "
                              "class K10 caught, newest result")
    assert prospective[0] and prospective[1].startswith("1 of 2 instances first "
                                                        "planted after adoption")
    assert dc.gate(_reg(), history).adopted


def test_a_rule_with_no_unseen_instance_is_refused_on_the_prospective_check():
    history = [_row(("K10", 1, "MISSED")), _row(("K10", 1, "CAUGHT"))]
    v = dc.gate(_reg(), history)
    assert not v.adopted and v.failed_checks == ("prospective_pass",)


def test_a_rule_that_catches_under_half_of_the_unseen_is_refused():
    history = [_row(("K10", 1, "MISSED")), _row(("K10", 1, "CAUGHT")),
               _row(("K10", 101, "MISSED"), ("K10", 102, "MISSED"),
                    ("K10", 103, "CAUGHT"))]
    v = dc.gate(_reg(), history)
    assert not v.adopted and "prospective_pass" in v.failed_checks


def test_a_rule_that_lost_what_it_used_to_catch_fails_the_adjacent_check():
    history = [_row(("K10", 1, "CAUGHT"), ("K10", 2, "CAUGHT")),
               _row(("K10", 1, "MISSED"), ("K10", 2, "MISSED")),
               _row(("K10", 101, "CAUGHT"))]
    v = dc.gate(_reg(after=2), history)
    assert not v.adopted and v.failed_checks == ("holds_on_adjacent",)


def test_an_instance_that_was_never_planted_is_not_counted_either_way():
    history = [_row(("K10", 1, "NOT PLANTED"), ("K10", 101, "CAUGHT"))]
    adjacent, prospective = dc.benchmark_checks(_reg(after=0), history)
    assert "1 of 1" in prospective[1] and adjacent[1].startswith("0 of 0")


def test_a_change_with_no_benchmark_class_answers_by_hand_and_says_what_was_planted():
    reg = _reg(classes=(), adjacent_by_hand=(True, "nothing adjacent, stated"),
               prospective_by_hand=(True, "planted on a temporary root"))
    assert dc.gate(reg, []).adopted
    refused = _reg(classes=(), adjacent_by_hand=(True, "x"),
                   prospective_by_hand=(False, ""))
    assert dc.gate(refused, []).failed_checks == ("prospective_pass",)


def test_every_question_the_health_package_asks_is_claimed_by_a_change():
    assert dc.unclaimed_questions(REPO) == [], (
        "a question was wired in with no entry in "
        "adaptive_apex/health/detector_changes.py CHANGES")
    claimed = [q for reg in dc.CHANGES for q in reg.questions]
    assert len(claimed) == len(set(claimed)), "a question is claimed twice"


def test_what_the_gate_refuses_on_the_record_can_only_run_in_shadow():
    """The estate-level pin: what may ALARM is what the gate adopted. A
    change the benchmark's record does not support is named here unless its
    question can be capped — and then the nightly must cap it."""
    refused = [(reg, v) for reg, v in dc.gate_all(REPO) if not v.adopted]
    cannot = [(reg.change.change_id, v.failed_checks) for reg, v in refused
              if not reg.can_shadow]
    assert cannot == [], cannot
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    for reg, _v in refused:
        for q in reg.questions:
            # A one-question receipt caps with `shadow="<q>" in in_shadow`;
            # a receipt that asks several questions (row integrity, I34)
            # caps each by the same membership literal `"<q>" in in_shadow`
            # (added 2026-10-03 when I34b was first refused on a fresh seed
            # and HC.row.repeat had to be capped alongside its siblings).
            assert (f'shadow="{q}" in in_shadow' in src
                    or f'"{q}" in in_shadow' in src), (
                f"{q} is refused by the gate and the nightly does not cap it")


def test_a_shadowed_question_measures_and_does_not_alarm(tmp_path):
    import os
    from adaptive_apex.health import store_liveness as sl
    rel = tmp_path / "data" / "prospecting" / "bucket_odds_v1.json"
    rel.parent.mkdir(parents=True)
    rel.write_text("{}", encoding="utf-8")
    day, t0 = 86400.0, 1.79e9
    for night in range(12):
        if night < 8:
            t = t0 + night * day - 0.1 * day * (1 + night % 2)
            os.utime(rel, (t, t))
        kw = dict(root=str(tmp_path), health_root=str(tmp_path / "h"))
        loud, late = sl.store_liveness_receipt(f"n{night}", t0 + night * day,
                                               read_only=True, **kw)
        quiet, late2 = sl.store_liveness_receipt(f"n{night}", t0 + night * day,
                                                 shadow=True, **kw)
    assert late2 and quiet.outcome == "SKIPPED"
    assert quiet.detail.startswith("SHADOW") and "bucket_odds_v1.json" in quiet.detail


def test_every_class_a_change_claims_is_a_real_class():
    from adaptive_apex.health.benchmark import CLASSES
    for reg in dc.CHANGES:
        assert set(reg.classes) <= set(CLASSES), reg.change.change_id
        if not reg.classes:
            assert reg.adjacent_by_hand and reg.prospective_by_hand
