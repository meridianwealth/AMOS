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


# --------------------------------------------------------------------------
# `G16 CP-FX-MXNZAR`, 2026-09-26 (ledger addendum 441). MXNZAR re-registered
# at the Roll-15m measured 6.00 bps as a dated v2; v1 closed where v2 opens.
# --------------------------------------------------------------------------

MXNZAR_V2_EFFECTIVE = date(2026, 9, 24)
MXNZAR_ROLL15M = 6.00
MXNZAR_BAND = 0.5662


def _mxnzar(version):
    return next(s for s in build_default_registry().schedules
                if s.instrument_id == "MXNZAR.FOREX" and s.version == version)


def test_mxnzar_v1_is_CLOSED_where_v2_opens_and_neither_is_overwritten():
    """The BTC-USD v1/v2 pattern: both are true of their own period.

    **The boundary is a KNOWLEDGE boundary presented as an effective one.** The
    spread did not change on 2026-09-24 — five one-year windows put it at 6.00
    throughout — the estate's measurement did. The registry cannot express a
    retroactive correction (`G06`, addendum 432), so a corrected figure must
    become a new NON-OVERLAPPING range. Rewriting v1 in place would have
    destroyed the record of what past decisions were actually charged.
    """
    v1, v2 = _mxnzar("1"), _mxnzar("2")
    assert v1.spread_bps == 29.25 and v2.spread_bps == MXNZAR_ROLL15M
    assert v1.effective_to == MXNZAR_V2_EFFECTIVE == v2.effective_from
    assert v2.effective_to is None
    assert v2.recorded_at == date(2026, 9, 26), "registered after it was measured"
    build_default_registry().assert_no_overlaps()


def test_a_september_11th_lookup_still_reads_the_OLD_figure():
    """History survives the correction. This is what the dated version buys."""
    reg = build_default_registry()
    for as_of, want in ((date(2026, 9, 11), 29.25),
                        (date(2026, 9, 23), 29.25),
                        (date(2026, 9, 24), MXNZAR_ROLL15M),
                        (date(2026, 9, 26), MXNZAR_ROLL15M)):
        est = reg.resolve(instrument_id="MXNZAR.FOREX", venue_id="ibkr",
                          account_class="retail_spot", side="BUY",
                          size_usd=100_000.0, as_of_timestamp=as_of,
                          known_by=date(2026, 9, 26))
        assert est.spread_cost.bps == want, as_of


def test_the_re_registration_is_a_4_6x_cost_reduction_at_100k():
    reg = build_default_registry()

    def total(as_of):
        return reg.resolve(instrument_id="MXNZAR.FOREX", venue_id="ibkr",
                           account_class="retail_spot", side="BUY",
                           size_usd=100_000.0, as_of_timestamp=as_of,
                           known_by=date(2026, 9, 26)).total_bps
    before, after = total(date(2026, 9, 11)), total(date(2026, 9, 26))
    assert before == pytest.approx(29.65) and after == pytest.approx(6.40)
    assert before / after == pytest.approx(4.63, abs=0.01)


def test_v2s_spread_is_MEASURED_so_it_leaves_the_unmeasured_set():
    """But the row is still UNRESOLVED overall: there is no fx depth feed, so
    slippage and impact stay. **A measured component is not a measured band.**"""
    v2 = _mxnzar("2")
    assert v2.spread_spread_bps == MXNZAR_BAND
    assert "spread_cost" not in v2.unmeasured_uncertainty
    assert set(v2.unmeasured_uncertainty) == {"slippage", "market_impact"}


def test_v2_discloses_the_re_measurement_and_the_routing_gap():
    """A measured spread on an instrument the estate may not be able to trade is
    still a measured spread — and the routing gap must not vanish with the
    figure it sat beside."""
    gaps = " ".join(_mxnzar("2").stated_gaps)
    assert "Roll-15m" in gaps and "141,156" in gaps
    assert "PROVISIONAL" in gaps
    assert "no symbol for MXN.ZAR" in gaps or "trade_via" in gaps


def test_the_other_two_crosses_are_deliberately_untouched():
    """*"EACH CROSS IS AN INDEPENDENT STEP. Do them one at a time, suite after
    each"* — because each one's blast radius is measured alone. CHFZAR is `G17`
    and CHFSGD is `G18`."""
    for inst, spread in (("CHFZAR.FOREX", 20.37), ("CHFSGD.FOREX", 11.51)):
        rows = [s for s in build_default_registry().schedules
                if s.instrument_id == inst]
        assert len(rows) == 1 and rows[0].version == "1"
        assert rows[0].spread_bps == spread
        assert rows[0].effective_to is None


def test_the_class_wide_paper_figure_has_NOT_followed_yet():
    """`SIDE_COST_BY_CLASS['fx']` is the WIDEST registered cross and still reads
    MXNZAR's v1. It follows in `G19` once all three crosses are re-registered —
    moving it now would make paper disagree with the registry for two of the
    three."""
    assert SIDE_COST_BY_CLASS["fx"] == pytest.approx((0.20 + 29.25) / 1e4)
