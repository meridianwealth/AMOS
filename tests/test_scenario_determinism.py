"""§3.2's STANDING DEMONSTRATION — ARCH-06 §46 amendment, open item #50.

> *"A scenario's oracle may be treated as deterministic only where a **standing
> automated test** executes it at least twice within one gate run and asserts
> the verdict and failure class are identical."*

**This file is that test.** It is not a convenience check and it must not be
skipped, marked slow, or reduced to a sample: §3.1 gives a deterministic
scenario a run count of one, and this is the entire evidence for that run count.
Delete it and every scenario reverts to the 500-run base by §3.2's own words.

§5.1 is why nothing here reads a flag: *"Determinism is established only by the
standing demonstration in §3.2. A declaration in a document, a comment, or a
report has no effect."*
"""
import pytest

from adaptive_apex.scenarios.determinism import (
    MINIMUM_REPEATS, RUN_COUNT_DETERMINISTIC, RUN_COUNT_NON_DETERMINISTIC,
    DeterminismNotDemonstrated, ScenarioDemonstration, assert_run_counts_agree,
    demonstrate, demonstrate_suite)


# ------------------------------------------------------ the real demonstration

def _executor():
    """Runs a scenario in whichever harness owns it, returning (verdict, class)."""
    from adaptive_apex.scenarios.apex_harness import (
        run_scenario as run_ef, scenario_ids as ids_ef)
    from adaptive_apex.scenarios.apex_harness_m11 import (
        run_scenario as run_m11, scenario_ids as ids_m11)

    ef_ids = set(ids_ef())
    m11_scored = {o.scenario_id
                  for o in (run_m11(s) for s in ids_m11()) if o.scored}

    def execute(scenario_id):
        if scenario_id in ef_ids:
            o = run_ef(scenario_id)
        else:
            o = run_m11(scenario_id)
        return ("PASS" if o.passed else "FAIL", o.failure_class)

    return execute, sorted(ef_ids) + sorted(m11_scored)


def test_every_scored_scenario_is_demonstrably_deterministic():
    """THE standing demonstration. Every scored scenario, executed twice,
    verdict and failure class compared.

    **If this fails, the failing scenarios revert to a 500-run base
    automatically** (§5.2) and the gate scorer will refuse to score them at one
    run. It is not a flake to be retried.
    """
    execute, scenario_ids = _executor()
    demonstration = demonstrate_suite(scenario_ids, execute)

    assert demonstration.non_deterministic == (), (
        "these scenarios did not reproduce their own verdict or failure class: "
        + ", ".join(demonstration.non_deterministic))
    assert demonstration.all_deterministic
    assert set(demonstration.run_counts.values()) == {RUN_COUNT_DETERMINISTIC}


def test_the_demonstration_covers_every_scenario_the_gate_scores():
    """A scenario the gate scores but the demonstration misses would be scored
    at one run on no evidence — §3.2's 'absence of evidence' clause."""
    from adaptive_apex.scenarios.apex_impact import _scored_outcomes

    execute, scenario_ids = _executor()
    scored = {o.scenario_id for o in _scored_outcomes()}
    assert scored - set(scenario_ids) == set(), (
        "scored but not demonstrated: " + ", ".join(sorted(scored - set(scenario_ids))))


def test_the_gate_refuses_to_score_without_agreement():
    """§5.2 end to end, against the real suite."""
    import numpy as np
    from adaptive_apex.scenarios.apex_gate import evaluate_apex_gate
    from adaptive_apex.scenarios.apex_impact import _scored_outcomes
    from adaptive_apex.scenarios.gate_scorer import score_scenario

    rows = []
    for o in _scored_outcomes():
        fc = o.failure_class
        rows.append(score_scenario([{
            "scenario_id": o.scenario_id,
            "family_id": o.scenario_id.split("-")[0],
            "class1": fc == 1, "class2": fc == 2, "class3": fc == 3,
            "class4_fatal": fc == 4, "class5": fc == 5,
            "refusal_reason": None}]))

    execute, scenario_ids = _executor()
    good = demonstrate_suite(scenario_ids, execute)
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(46),
                           demonstration=good)
    assert set(g.run_counts.values()) == {RUN_COUNT_DETERMINISTIC}

    # Now poison one scenario's demonstration and the scorer must refuse.
    poisoned = dict(good.scenarios)
    victim = rows[0].scenario_id
    poisoned[victim] = ScenarioDemonstration(
        scenario_id=victim, repeats=2, verdicts=("PASS", "FAIL"),
        failure_classes=(0, 3))
    from adaptive_apex.scenarios.determinism import SuiteDemonstration
    with pytest.raises(DeterminismNotDemonstrated) as e:
        evaluate_apex_gate(rows, rng=np.random.default_rng(46),
                           demonstration=SuiteDemonstration(poisoned))
    assert victim in str(e.value)


# ------------------------------------------------------------- the mechanism

def test_a_differing_verdict_is_not_deterministic():
    d = ScenarioDemonstration("X-1", 2, ("PASS", "FAIL"), (0, 3))
    assert d.deterministic is False
    assert d.run_count == RUN_COUNT_NON_DETERMINISTIC


def test_a_differing_failure_class_is_not_deterministic_either():
    """Same verdict, different class. §46.8 makes Class 1 gate-fatal and
    Class 3 budgeted, so comparing verdicts alone would let a fatal breach
    alternate with a budgeted one unnoticed."""
    d = ScenarioDemonstration("X-1", 2, ("FAIL", "FAIL"), (1, 3))
    assert d.deterministic is False
    assert d.run_count == RUN_COUNT_NON_DETERMINISTIC


def test_agreement_on_both_is_deterministic():
    d = ScenarioDemonstration("X-1", 2, ("FAIL", "FAIL"), (3, 3))
    assert d.deterministic is True
    assert d.run_count == RUN_COUNT_DETERMINISTIC


def test_one_execution_demonstrates_nothing():
    """'Absence of evidence of variation is not evidence of its absence.'"""
    d = ScenarioDemonstration("X-1", 1, ("PASS",), (0,))
    assert d.deterministic is False
    assert d.run_count == RUN_COUNT_NON_DETERMINISTIC
    with pytest.raises(ValueError):
        demonstrate("X-1", lambda s: ("PASS", 0), repeats=1)


def test_an_undemonstrated_scenario_defaults_to_the_expensive_answer():
    """Never to the cheaper one."""
    d = demonstrate_suite(["X-1"], lambda s: ("PASS", 0))
    assert d.run_count_for("NEVER-SEEN") == RUN_COUNT_NON_DETERMINISTIC


def test_run_counts_disagreeing_with_evidence_raises():
    d = demonstrate_suite(["X-1"], lambda s: ("PASS", 0))
    assert_run_counts_agree(d, {"X-1": RUN_COUNT_DETERMINISTIC})
    with pytest.raises(DeterminismNotDemonstrated) as e:
        assert_run_counts_agree(d, {"X-1": RUN_COUNT_NON_DETERMINISTIC})
    assert "X-1" in str(e.value)


def test_a_flapping_scenario_is_caught():
    calls = {"n": 0}

    def flapping(scenario_id):
        calls["n"] += 1
        return ("PASS" if calls["n"] % 2 else "FAIL", 0)

    d = demonstrate("X-1", flapping)
    assert d.deterministic is False


def test_the_minimum_is_the_clauses_own_figure():
    assert MINIMUM_REPEATS == 2
    assert RUN_COUNT_NON_DETERMINISTIC == 500
    assert RUN_COUNT_DETERMINISTIC == 1
