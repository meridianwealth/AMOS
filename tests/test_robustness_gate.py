"""Gate 1's assembly: the third state, and the aggregation that must not hide it.

The CANNOT_EVALUATE tests lead because they are the module's reason to exist —
addendum 94's obligation that the Phase 3 build not mistake silence for a
pass, and addendum 99's that no ceiling be invented to let the cost door pass.
"""

from __future__ import annotations

import pytest

from adaptive_apex.research.robustness_gate import (
    Door, DoorState, GateVerdict, assemble)


def _all_passing(**overrides):
    base = dict(
        observations=1000, min_track_record=300.0,
        plateau_passed=True,
        median_lag_bars=2.0, median_hold_bars=10.0,
        resampled_p95_drawdown=0.10, drawdown_limit=0.25,
        cost_sr_per_year=0.05, family_cost_ceiling=0.13,
        kc1_pass=True, kc1_ratio=1.5,
        kc2_pass=True, kc2_ratio=0.8,
        kc3_pass=True,
    )
    base.update(overrides)
    return assemble(**base)


# ------------------------------------------------------------ the third state

def test_seven_passes_and_one_unknown_is_unknown_not_a_pass():
    """**ADDENDUM 94'S OBLIGATION.** Silence must not read as a pass."""
    verdict = _all_passing(kc2_pass=None, kc2_ratio=None,
                           kc_reason="basket shape: no closed-trade ledger")
    assert verdict.state is DoorState.CANNOT_EVALUATE
    assert "kc2" in verdict.reason


def test_an_unknown_door_does_not_fail_the_gate_either():
    """A basket strategy must not be killed for its SHAPE. Unknown is not
    fail; it is unknown, exactly as the data gate marks a cell cannot-test."""
    verdict = _all_passing(kc3_pass=None,
                           kc_reason="basket shape: no closed-trade ledger")
    assert verdict.state is DoorState.CANNOT_EVALUATE
    assert not verdict.failed_doors


def test_a_real_failure_beats_an_unknown():
    """FAILED dominates: a gate with one proven failure is failed regardless
    of what else could not be measured."""
    verdict = _all_passing(kc1_pass=False, kc1_ratio=0.9,
                           kc2_pass=None, kc2_ratio=None)
    assert verdict.state is DoorState.FAILED
    assert any(d.name == "kc1_risk_gate" for d in verdict.failed_doors)


def test_the_cost_door_cannot_pass_against_the_empty_registry():
    """**ADDENDUM 99'S DISPOSITION.** No schedule and no measured ceiling
    means CANNOT_EVALUATE — a ceiling is not invented to let it pass."""
    verdict = _all_passing(cost_sr_per_year=None, family_cost_ceiling=None)
    assert verdict.state is DoorState.CANNOT_EVALUATE
    (cost,) = [d for d in verdict.doors if d.name == "cost_speed_limit"]
    assert cost.state is DoorState.CANNOT_EVALUATE
    assert "invented" in cost.reason


def test_all_eight_evaluated_and_passing_passes():
    # AMENDED 2026-10-08 (addendum 622, CL-02): SEVEN doors; the name is kept
    # so this test's identity survives the amendment. ~~len == 8~~.
    verdict = _all_passing()
    assert verdict.state is DoorState.PASSED
    assert len(verdict.doors) == 7
    assert all(d.state is DoorState.PASSED for d in verdict.doors)


def test_the_verdict_exposes_no_boolean_shortcut():
    """`if gate.passed` would collapse the third state by accident. The class
    must force `state` to be inspected."""
    verdict = _all_passing()
    assert not hasattr(verdict, "passed")


# ---------------------------------------------------------------- the doors

def test_the_eight_doors_are_present_and_named():
    # AMENDED 2026-10-08 (addendum 622, CL-02): `drawdown_envelope` is no
    # longer a door — it is a RETIRED record, computed and never gating.
    verdict = _all_passing()
    names = {d.name for d in verdict.doors}
    assert names == {
        "sample_sufficiency", "parameter_plateau", "regime_lag",
        "cost_speed_limit",
        "kc1_risk_gate", "kc2_return_floor", "kc3_fragility"}
    assert [d.name for d in verdict.retired_doors] == ["drawdown_envelope"]


def test_mintrl_door_fails_on_too_few_observations():
    verdict = _all_passing(observations=100, min_track_record=300.0)
    (door,) = [d for d in verdict.doors if d.name == "sample_sufficiency"]
    assert door.state is DoorState.FAILED
    assert verdict.state is DoorState.FAILED


def test_a_mintrl_refusal_is_threaded_as_unknown_with_its_reason():
    """MinTRL refuses a Sharpe at or below the threshold as 'never'. The door
    reports that as unevaluable WITH the reason — 'never significant' is a
    property of the edge, and g2 is where the edge is judged."""
    verdict = _all_passing(min_track_record=None,
                           mintrl_reason="Sharpe 0.00 does not exceed 0: never")
    (door,) = [d for d in verdict.doors if d.name == "sample_sufficiency"]
    assert door.state is DoorState.CANNOT_EVALUATE
    assert "never" in door.reason


def test_the_lag_door_defers_to_the_measurements_own_rule():
    """LagMeasurement owns more-misses-than-catches; the assembly must not
    re-decide it. A supplied lag_door_passed=False binds even with numbers
    that look fine."""
    verdict = _all_passing(lag_door_passed=False,
                           lag_reason="more misses than catches")
    (door,) = [d for d in verdict.doors if d.name == "regime_lag"]
    assert door.state is DoorState.FAILED
    assert "misses" in door.reason


def test_the_drawdown_door_compares_against_the_supplied_limit():
    # AMENDED 2026-10-08 (addendum 622, CL-02): the comparison is still made
    # and recorded — what it would have read — and it no longer moves the
    # gate. ~~`assert door.state is FAILED` on `verdict.doors`~~.
    verdict = _all_passing(resampled_p95_drawdown=0.30, drawdown_limit=0.25)
    (door,) = [d for d in verdict.retired_doors
               if d.name == "drawdown_envelope"]
    assert door.state is DoorState.FAILED
    assert verdict.state is DoorState.PASSED


def test_every_unknown_door_carries_a_reason():
    verdict = _all_passing(
        kc1_pass=None, kc1_ratio=None,
        kc2_pass=None, kc2_ratio=None, kc3_pass=None,
        cost_sr_per_year=None, family_cost_ceiling=None)
    for door in verdict.unevaluable_doors:
        assert door.reason, f"{door.name} is unknown with no stated reason"


def test_f28_values_ride_on_the_doors():
    """The doors carry their measured values because R-CL-15 writes them to
    F28; a bare pass/fail would lose the dial."""
    verdict = _all_passing()
    by_name = {d.name: d for d in verdict.doors}
    assert by_name["sample_sufficiency"].value == 1000.0
    # AMENDED 2026-10-08 (addendum 622): the bad-luck dial now rides on the
    # RETIRED record, which is why that record is kept and not deleted.
    retired = {d.name: d for d in verdict.retired_doors}
    assert retired["drawdown_envelope"].value == 0.10
    assert by_name["kc1_risk_gate"].value == 1.5
    # AMENDED 2026-08-28 (operator ruling, addendum 130): the door's bar is
    # "any better than buy-and-hold"; §6's 1.25x lives on as the RECORDED
    # benchmark (kill_criteria.kc1_benchmark_met), not as this threshold.
    assert by_name["kc1_risk_gate"].threshold == 1.0
    assert by_name["kc2_return_floor"].threshold == 0.50


def test_it_is_deterministic():
    assert _all_passing() == _all_passing()
