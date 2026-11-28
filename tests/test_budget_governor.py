"""The budget governor — stage 2 of the prospecting build.

Pins P-R4 (fail-closed breach, envelope never raised by the governor),
P-R11 (reserve = dual price), P-R18 (smoothed, rate-limited duals),
R-CL-21's futures condition on pilot capital, and the loaded phase-1
envelope's own values (Hussain, 2026-09-02).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.prospecting.budget_governor import (
    BudgetGovernor,
    DUAL_MAX_MOVE,
    Envelope,
    EnvelopeBreach,
    GovernorMisuse,
)
from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES

REPO = Path(__file__).resolve().parents[1]
PHASE1 = REPO / "data" / "prospecting" / "envelope_phase1.json"

ZERO = {k: 0.0 for k in BUDGET_TYPES}


def _gov() -> BudgetGovernor:
    return BudgetGovernor(Envelope.load(PHASE1))


def test_the_phase1_envelope_loads_with_the_logged_values():
    env = Envelope.load(PHASE1)
    assert env.lines["tokens"].ceiling is None            # metered, unbound
    assert env.lines["data_fetch_cost"].ceiling == 100000.0
    assert env.lines["pilot_capital"].ceiling == 1000.0
    assert env.lines["pilot_capital"].futures_require_authority_confirmation
    for line in env.lines.values():
        assert line.basis.strip()  # R1: no line without its basis


def test_a_missing_envelope_is_a_halt_not_a_default(tmp_path):
    with pytest.raises(GovernorMisuse, match="HALT"):
        Envelope.load(tmp_path / "absent.json")


def test_breaching_a_ceiling_raises_fail_closed():
    gov = _gov()
    spend = dict(ZERO, data_fetch_cost=99999.0)
    cost = dict(ZERO, data_fetch_cost=2.0)
    with pytest.raises(EnvelopeBreach, match="cannot raise its own allowance"):
        gov.authorise_look(cost_vector=cost, expected_gain=100.0,
                           spend_so_far=spend)


def test_unbound_budgets_authorise_and_meter():
    gov = _gov()
    ok, reason = gov.authorise_look(
        cost_vector=dict(ZERO, tokens=1e9, compute=1e9),
        expected_gain=0.001, spend_so_far=dict(ZERO))
    assert ok, reason  # no ceiling, dual 0: metered, not blocked


def test_the_reserve_banks_a_look_that_cannot_pay_the_dual_price():
    gov = _gov()
    gov.dual_prices["data_fetch_cost"] = 0.5
    ok, reason = gov.authorise_look(
        cost_vector=dict(ZERO, data_fetch_cost=10.0),
        expected_gain=1.0,  # 0.1 per unit < 0.5 dual
        spend_so_far=dict(ZERO))
    assert not ok and "banked" in reason
    ok2, _ = gov.authorise_look(
        cost_vector=dict(ZERO, data_fetch_cost=10.0),
        expected_gain=10.0,  # 1.0 per unit > 0.5
        spend_so_far=dict(ZERO))
    assert ok2


def test_dual_prices_are_smoothed_rate_limited_and_zero_when_unbound():
    gov = _gov()
    # Massive over-utilisation cannot move the price more than the cap.
    p = gov.update_dual_price("data_fetch_cost", spend=1e9,
                              phase_elapsed=0.01)
    assert 0.0 < p <= DUAL_MAX_MOVE
    # Unbound budgets have no scarcity, hence no shadow price.
    assert gov.update_dual_price("tokens", spend=1e12,
                                 phase_elapsed=0.5) == 0.0
    with pytest.raises(GovernorMisuse, match="clock"):
        gov.update_dual_price("tokens", spend=1.0, phase_elapsed=0.0)


def test_pilot_futures_without_authority_confirmation_is_refused_r_cl_21():
    gov = _gov()
    ok, reason = gov.authorise_pilot_commitment(
        amount_gbp=10.0, instrument_type="futures",
        spend_so_far=dict(ZERO))
    assert not ok and "R-CL-21" in reason
    ok2, _ = gov.authorise_pilot_commitment(
        amount_gbp=10.0, instrument_type="futures",
        spend_so_far=dict(ZERO),
        authority_confirmation_ref="AUTH-2026-XX contract confirmation")
    assert ok2
    ok3, _ = gov.authorise_pilot_commitment(
        amount_gbp=10.0, instrument_type="spot", spend_so_far=dict(ZERO))
    assert ok3


def test_pilot_capital_binds_at_the_logged_thousand():
    gov = _gov()
    with pytest.raises(EnvelopeBreach, match="pilot_capital"):
        gov.authorise_pilot_commitment(
            amount_gbp=50.0, instrument_type="spot",
            spend_so_far=dict(ZERO, pilot_capital=980.0))
