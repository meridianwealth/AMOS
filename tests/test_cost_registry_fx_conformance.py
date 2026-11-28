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
    # `G22 CP-HALFSPREAD` (2026-10-01): `FX_CROSS_SPREADS` holds the FULL
    # registered spread and one side pays S/2 — Corwin & Schultz (2012)
    # Section 1, read at source. Expressed as the relationship, not a
    # halved literal, so a re-registration cannot leave this stale.
    assert est.spread_cost.bps == spread / 2.0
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
    # `G19 CP-FX-CLASSCOST` (2026-10-01, addendum 490): the figure is now
    # DERIVED from the registry's OPEN schedules rather than read off the v1
    # constant tuple, so this asserts the same invariant against the same
    # source the value now comes from. **Strictly stronger**: before, both
    # sides were computed from `FX_CROSS_SPREADS` and a re-registration could
    # move the registry without moving either.
    from adaptive_apex.testing.asset_access import widest_open_fx_side_cost_bps
    reg = build_default_registry()
    open_sides = [(s.spread_bps + s.commission_bps, s.instrument_id)
                  for s in reg.schedules
                  if s.asset_class == "fx" and s.effective_to is None]
    assert open_sides, "no open fx cross: the class figure has no source"
    assert SIDE_COST_BY_CLASS["fx"] == pytest.approx(max(open_sides)[0] / 1e4)
    assert widest_open_fx_side_cost_bps() == pytest.approx(max(open_sides)[0])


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
    # F82 / CL-300 (2026-10-19, ledger addendum of this date): v2 is itself CLOSED now, where v3 opens on the
    # minimum form - the same pattern one step on, nothing overwritten.
    from adaptive_apex.execution.cost_registry import FX_MINIMUM_FORM_EFFECTIVE
    assert v2.effective_to == FX_MINIMUM_FORM_EFFECTIVE == _mxnzar("3").effective_from
    assert _mxnzar("3").effective_to is None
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
        # `G22`: half the registered spread per side.
        assert est.spread_cost.bps == want / 2.0, as_of


def test_the_re_registration_is_a_4_6x_cost_reduction_at_100k():
    reg = build_default_registry()

    def total(as_of):
        return reg.resolve(instrument_id="MXNZAR.FOREX", venue_id="ibkr",
                           account_class="retail_spot", side="BUY",
                           size_usd=100_000.0, as_of_timestamp=as_of,
                           known_by=date(2026, 9, 26)).total_bps
    before, after = total(date(2026, 9, 11)), total(date(2026, 9, 26))
    # `G22 CP-HALFSPREAD` (2026-10-01). **THE HEADLINE RATIO MOVED TOO, and
    # it is not a halving.** Only the SPREAD leg halves; the 0.40 bps
    # commission does not, so the ratio of TOTALS shifts 4.63 -> 4.42:
    #     before  0.40 + 29.25/2 = 15.025
    #     after   0.40 +  6.00/2 =  3.400
    # The function name still says 4_6x. It is left alone deliberately —
    # renaming would change the test's identity, and the 4.6x it names is
    # the pre-G22 total ratio, which was true when it was written. The
    # SPREAD reduction this row registered is untouched at 29.25/6.00.
    assert before == pytest.approx(15.025) and after == pytest.approx(3.40)
    assert before / after == pytest.approx(4.42, abs=0.01)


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


def test_CHFSGD_is_now_a_DATED_SPLIT_and_no_longer_untouched():
    """*"EACH CROSS IS AN INDEPENDENT STEP. Do them one at a time, suite after
    each"* — because each one's blast radius is measured alone.

    **NARROWED 2026-09-30 (addendum 454): this read "the other TWO crosses" and
    covered CHFZAR, which `G17` has now re-registered.** The clause was not
    deleted and it was not weakened — CHFSGD is still exactly one version at
    11.51 with an open end, and that is still the thing worth pinning. Renamed
    by function identity so the change is visible in the name rather than
    hidden inside a passing test.

    CHFSGD is `G18`'s — and is now also `G26`'s, because positive enumeration
    on the authenticated gateway found CHF.SGD does not exist at IBKR at all
    (addendum 445). Measuring a spread for a pair the venue cannot trade is not
    worth doing, so this row may well be retired by a governance act rather
    than by a measurement.
    """
    rows = {s.version: s for s in build_default_registry().schedules
            if s.instrument_id == "CHFSGD.FOREX"}
    # F82 / CL-300 (2026-10-19, ledger addendum of this date): a third version, v3, the same synthetic on the
    # minimum form; v1 and v2 are both retained and closed.
    assert set(rows) == {"1", "2", "3"}, rows
    # v1 is RETAINED and CLOSED where v2 opens - a September decision still
    # resolves to the 11.51 it was actually charged, which is the whole point
    # of the bitemporal split (the BTC-USD v1/v2 pattern).
    assert rows["1"].spread_bps == 11.51
    assert rows["1"].effective_to == date(2026, 10, 1)
    # v2 is the SYNTHETIC: USD.CHF 0.2396 + USD.SGD 0.3126, measured realtime.
    assert rows["2"].spread_bps == 0.5522
    from adaptive_apex.execution.cost_registry import FX_MINIMUM_FORM_EFFECTIVE
    assert rows["2"].effective_to == FX_MINIMUM_FORM_EFFECTIVE
    assert rows["3"].effective_to is None and rows["3"].spread_bps == 0.5522
    assert (rows["3"].commission_bps, rows["3"].commission_min_usd,
            rows["3"].commission_flat_usd) == (0.40, 4.00, 0.0)
    # COMMISSION IS DOUBLED: a synthetic SIDE is two orders, so a round trip is
    # four. A single-order commission would understate by 2x whatever spread
    # were registered, which is the defect this guarded against unknowingly.
    assert rows["2"].commission_bps == 0.40
    assert rows["2"].commission_flat_usd == 4.00
    assert rows["1"].commission_bps == 0.20, "v1 must stay single-order"


# --------------------------------------------------------------------------
# G17 CP-FX-CHFZAR — the spread MEASURED from the venue's own realtime quotes
# --------------------------------------------------------------------------

CHFZAR_V2_EFFECTIVE = date(2026, 9, 29)
CHFZAR_QUOTE = 1.309
CHFZAR_BAND = 0.181


def _chfzar(version):
    return next(s for s in build_default_registry().schedules
                if s.instrument_id == "CHFZAR.FOREX" and s.version == version)


def test_chfzar_v1_is_CLOSED_where_v2_opens_and_neither_is_overwritten():
    v1, v2 = _chfzar("1"), _chfzar("2")
    assert v1.spread_bps == 20.37, "the artefact is RETAINED, not corrected"
    assert v1.effective_to == CHFZAR_V2_EFFECTIVE
    assert v2.effective_from == CHFZAR_V2_EFFECTIVE
    # F82 / CL-300 (2026-10-19, ledger addendum of this date): v2 CLOSES where v3 opens on the minimum form.
    from adaptive_apex.execution.cost_registry import FX_MINIMUM_FORM_EFFECTIVE
    assert v2.effective_to == FX_MINIMUM_FORM_EFFECTIVE == _chfzar("3").effective_from
    assert _chfzar("3").effective_to is None
    assert v2.spread_bps == pytest.approx(CHFZAR_QUOTE)


def test_a_september_11th_lookup_still_reads_the_OLD_chfzar_figure():
    """The record of what past decisions were actually charged survives.

    This is the whole reason a correction is a new dated version rather than an
    edit: `resolve()` raises on two schedules covering one date, so the registry
    structurally cannot express a retroactive fix (G06's limitation, addendum
    432). Rewriting v1 in place would destroy the evidence that cells were
    refused at 20.37.
    """
    s = _chfzar("1")
    assert s.covers(date(2026, 9, 11), date(2026, 10, 1))
    assert not _chfzar("2").covers(date(2026, 9, 11), date(2026, 10, 1))


def test_the_re_registration_is_a_15x_cost_reduction():
    assert 20.37 / CHFZAR_QUOTE == pytest.approx(15.6, abs=0.1)


def test_v2s_spread_is_MEASURED_so_it_leaves_the_unmeasured_set():
    assert "spread_cost" in _chfzar("1").unmeasured_uncertainty
    assert "spread_cost" not in _chfzar("2").unmeasured_uncertainty
    # and the rest stay: there is no fx depth feed
    assert set(_chfzar("2").unmeasured_uncertainty) == {
        "slippage", "market_impact"}
    assert _chfzar("2").spread_spread_bps == pytest.approx(CHFZAR_BAND)


def test_v2_discloses_that_v1_WAS_NEVER_A_SPREAD_and_names_every_gap():
    """The disclosure that matters is not the size of the correction.

    It is that 20.37 sat inside its own estimator's measured noise floor
    (~20 bps on volatile names, addendum 326), so v1 was an artefact rather
    than a badly-measured figure. A reader who thinks a better estimator beat a
    worse one will draw the wrong lesson about the other bar-based figures.
    """
    gaps = " ".join(_chfzar("2").stated_gaps)
    assert "6509" in gaps and "REALTIME" in gaps
    assert "NEVER A SPREAD" in gaps
    assert "PROVISIONAL" in gaps
    assert "NO ASIAN-HOURS WINDOW" in gaps, "the session gap is NAMED"
    assert "TRUNCATED" in gaps, "the short window is disclosed, not hidden"
    assert "TOP OF BOOK ONLY" in gaps, "not a claim about depth"


def test_the_registered_figure_is_what_the_window_module_computes():
    """The registry's constant is not an independently-typed number.

    It is what `execution/quote_windows.band_for` produces from the sampler's
    own store. If the two drift — someone edits the constant, or the window
    rules change — this fails rather than letting a hand-typed figure sit in
    the registry looking measured.
    """
    import json
    import os
    from adaptive_apex.execution import quote_windows as qw
    store = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "health", "ibkr_quote_spreads.jsonl")
    if not os.path.exists(store):
        pytest.skip("no quote-spread store in this environment")
    rows = [json.loads(l) for l in open(store, encoding="utf-8") if l.strip()]
    windows = qw.windows_for(rows, "CHFZAR.FOREX")
    if len(windows) < qw.MIN_WINDOWS:
        pytest.skip("the store no longer holds the registered windows")
    band = qw.band_for(windows)
    assert round(band.pooled_mean_bps, 3) == pytest.approx(CHFZAR_QUOTE,
                                                           abs=5e-4)
    assert round(band.between_window_sd_bps, 3) == pytest.approx(CHFZAR_BAND,
                                                                 abs=5e-4)


def test_a_single_window_registration_is_REFUSED():
    """The pin this row adds beyond G16's, and it is the one that was paid for.

    Addendum 445 had one 60-sample window reading 1.152 bps and DECLINED to
    register it, because the honest provenance was "one liquid-hours window on
    one day". That refusal was a judgement a person made; this makes it a
    property of the code, so the next session cannot register a one-window
    figure by simply not thinking about it.
    """
    import json
    import os
    from adaptive_apex.execution import quote_windows as qw
    store = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "health", "ibkr_quote_spreads.jsonl")
    if not os.path.exists(store):
        pytest.skip("no quote-spread store in this environment")
    rows = [json.loads(l) for l in open(store, encoding="utf-8") if l.strip()]
    windows = qw.windows_for(rows, "CHFZAR.FOREX")
    if not windows:
        pytest.skip("the store no longer holds a CHFZAR window")
    with pytest.raises(qw.QuoteWindowMisuse) as exc:
        qw.band_for(windows[:1])
    assert "one liquid-hours window on one day" in str(exc.value)


def test_the_class_wide_paper_figure_HAS_now_followed():
    """~~`SIDE_COST_BY_CLASS['fx']` is the WIDEST registered cross and still
    reads MXNZAR's v1. It follows in `G19` once all three crosses are
    re-registered — moving it now would make paper disagree with the registry
    for two of the three.~~

    **`G19` LANDED 2026-10-01 (addendum 490), AND THIS TEST SET ITS
    PRECONDITION.** All three crosses are now re-registered — MXNZAR by `G16`,
    CHFZAR by `G17`, CHFSGD by `G18` the same day — so the condition this
    docstring named is satisfied and the figure follows. It is no longer a
    literal at all: `asset_access.widest_open_fx_side_cost_bps` derives it, so
    the next re-registration cannot leave it behind as MXNZAR's v1 did for
    twenty days.

    The literal it replaced overstated by **4.75x** by its own definition —
    29.45 against a widest open cross of 6.200 — and was charged to every fx
    strategy in the paper book.
    """
    reg = build_default_registry()
    widest = max((s.spread_bps + s.commission_bps)
                 for s in reg.schedules
                 if s.asset_class == "fx" and s.effective_to is None)
    assert SIDE_COST_BY_CLASS["fx"] == pytest.approx(widest / 1e4)
    # the three crosses whose re-registration was the stated precondition
    v2s = {s.instrument_id for s in reg.schedules
           if "FOREX" in s.instrument_id and s.version == "2"}
    assert v2s == {"MXNZAR.FOREX", "CHFZAR.FOREX", "CHFSGD.FOREX"}, v2s
    # and it is NOT the old literal
    assert SIDE_COST_BY_CLASS["fx"] != pytest.approx((0.20 + 29.25) / 1e4)
