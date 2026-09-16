"""Pins for the three fx-cross interim schedules (2026-09-11, addendum 266).

Like the ISUS pins these lock the COMPONENTIZATION and the stated gaps,
not a claim the figures are accurate: commission 0.20bps + USD 2.00
minimum is IBKR's published forex tier (primary source); each cross's
spread is a Corwin-Schultz (2012) estimate from its own EODHD daily OHLC
(2024-09-11..2026-09-11, negatives floored) — derived from data, never a
quoted or filled spread. A real IBKR fx fill's decomposition replaces
these; when that happens these tests are retired deliberately, the same
way the schedules themselves are superseded-not-overwritten.
"""

from datetime import date

import pytest

from adaptive_apex.execution.cost_registry import (
    FX_CROSS_SPREADS,
    CostScheduleAbsent,
    build_default_registry,
)
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS

AS_OF = date(2026, 9, 11)


@pytest.mark.parametrize("instrument,spread", FX_CROSS_SPREADS)
def test_fx_cross_resolves_with_published_commission_and_cs_spread(
        instrument, spread):
    reg = build_default_registry()
    est = reg.resolve(
        instrument_id=instrument, venue_id="ibkr",
        account_class="retail_spot", side="BUY", size_usd=100_000.0,
        as_of_timestamp=AS_OF)
    # 0.20bps + the USD 2.00 minimum (0.2bps at 100k) = 0.4bps commission.
    assert est.commission.bps == pytest.approx(0.40)
    assert est.spread_cost.bps == spread
    assert est.exclusions  # interim gaps must be disclosed, not silent


def test_fx_flat_minimum_dominates_small_tickets_and_is_a_stated_gap():
    """USD 2.00 on a USD 1,000 ticket is 20bps of commission — the same
    flat-fee-vs-bps distortion recorded for ISUS and Kraken #37. The
    schedule must both price it and declare it."""
    reg = build_default_registry()
    est = reg.resolve(
        instrument_id="MXNZAR.FOREX", venue_id="ibkr",
        account_class="retail_spot", side="BUY", size_usd=1_000.0,
        as_of_timestamp=AS_OF)
    assert est.commission.bps == pytest.approx(20.20)
    assert any("minimum dominates" in g for g in est.exclusions)


def test_fx_unmodelled_components_are_gaps_not_zero_measurements():
    reg = build_default_registry()
    est = reg.resolve(
        instrument_id="CHFSGD.FOREX", venue_id="ibkr",
        account_class="retail_spot", side="BUY", size_usd=100_000.0,
        as_of_timestamp=AS_OF)
    assert est.slippage.bps == 0.0
    assert est.market_impact.bps == 0.0
    assert any("not modelled" in g for g in est.exclusions)
    assert any("synthetically" in g for g in est.exclusions)


def test_fx_schedules_are_dated_and_absent_before_registration():
    """Bitemporality holds for the new rows: a lookup dated before
    2026-09-11 must raise, not resolve — the schedule did not exist for
    any earlier decision."""
    reg = build_default_registry()
    with pytest.raises(CostScheduleAbsent):
        reg.resolve(
            instrument_id="CHFZAR.FOREX", venue_id="ibkr",
            account_class="retail_spot", side="BUY", size_usd=100_000.0,
            as_of_timestamp=date(2026, 9, 10))


def test_paper_class_cost_is_the_widest_registered_cross():
    """SIDE_COST_BY_CLASS['fx'] is class-wide conservative: the widest
    registered cross's commission + spread (MXNZAR, 0.20 + 29.25), so
    paper never under-charges the tighter crosses. If a wider cross is
    ever registered, this test fails and the class figure follows it."""
    widest = max(s for _, s in FX_CROSS_SPREADS)
    assert SIDE_COST_BY_CLASS["fx"] == pytest.approx((0.20 + widest) / 1e4)
