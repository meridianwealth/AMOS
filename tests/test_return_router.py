"""The matured attribution router — stage 4 of the prospecting build.

Pins the maturation refusal (max of both legs), the Q4 strategy-id join
(an unhanded-off outcome routes nowhere), P-R16's sum-to-one membership,
the phase-boundary-only application with shrunk credits (R-CL-18 pattern),
and the empty-inputs posture (empty report with its reason, not a zero).
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
)
from adaptive_apex.prospecting.return_router import (
    MaturedOutcome,
    ReturnRouter,
    RouterMisuse,
)

COST = {k: 0.0 for k in BUDGET_TYPES}


def _handoff(strategy_id="STRAT-1"):
    return FabricEntry(
        entry_id=f"h-{strategy_id}", event=FabricEvent.LOOK,
        recorded_on="2026-09-01", occurred_at="2026-09-01",
        patch_id="crypto/global/spot-route", stage="hand_off",
        cost_vector=dict(COST), strategy_id=strategy_id)


def _outcome(**over):
    kwargs = dict(strategy_id="STRAT-1", contribution=100.0,
                  matured_on="2026-12-01",
                  triple_penance_horizon_end="2026-11-01",
                  min_trl_forward_end="2026-11-15",
                  membership={"crypto/global/spot-route": 1.0})
    kwargs.update(over)
    return MaturedOutcome(**kwargs)


def test_an_immature_outcome_cannot_be_constructed():
    with pytest.raises(RouterMisuse, match="chasing"):
        _outcome(matured_on="2026-11-10")  # before the MinTRL leg ends


def test_membership_weights_must_sum_to_one_p_r16():
    with pytest.raises(RouterMisuse, match="P-R16"):
        _outcome(membership={"a/b/c": 0.7, "d/e/f": 0.7})
    split = _outcome(membership={"a/b/c": 0.6, "d/e/f": 0.4})
    assert sum(split.membership.values()) == 1.0


def test_an_outcome_the_fabric_never_handed_off_routes_nowhere():
    router = ReturnRouter()
    with pytest.raises(RouterMisuse, match="hand_off"):
        router.route(_outcome(), ledger_entries=[])


def test_credits_apply_only_at_a_named_boundary_and_are_shrunk():
    router = ReturnRouter()
    router.route(_outcome(), ledger_entries=[_handoff()])
    assert len(router.pending()) == 1
    report = router.apply_at_boundary(boundary_on="2026-12-31")
    credit = report["crypto/global/spot-route"]
    assert credit.raw == pytest.approx(100.0)
    assert credit.shrunk == pytest.approx(100.0 * 1 / (1 + 4.0))  # n/(n+K)
    assert "R-CL-18" in credit.basis
    assert router.pending() == ()  # applied and cleared


def test_membership_splits_credit_across_patches():
    router = ReturnRouter()
    outcome = _outcome(membership={"crypto/global/spot-route": 0.25,
                                   "crypto/global/majors": 0.75})
    router.route(outcome, ledger_entries=[_handoff()])
    report = router.apply_at_boundary(boundary_on="2026-12-31")
    assert report["crypto/global/spot-route"].raw == pytest.approx(25.0)
    assert report["crypto/global/majors"].raw == pytest.approx(75.0)


def test_an_outcome_maturing_after_the_boundary_is_refused():
    router = ReturnRouter()
    router.route(_outcome(matured_on="2027-01-15"),
                 ledger_entries=[_handoff()])
    with pytest.raises(RouterMisuse, match="next"):
        router.apply_at_boundary(boundary_on="2026-12-31")


def test_empty_inputs_return_an_empty_report_not_a_zero():
    report = ReturnRouter().apply_at_boundary(boundary_on="2026-12-31")
    assert report == {}  # nothing measured — and nothing pretending to be
