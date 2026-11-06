r"""`G09 CP-FABRIC-COST` — per-instrument cost, with the fee tier stamped on it.

Hussain's decision, 2026-10-01: *"take measurements per instruments to increase
the registry. we need near accurate figures rather and they have to be tier
recorded"* — taken against a recommendation to declare the per-class fallback.

**THE RECOMMENDATION WAS WRONG ON ITS FEASIBILITY LEG, and these pins record
both halves so neither is re-argued from memory.**

*The half that holds:* pricing from cached bars is refuted. Roll-15m is validated
on LIQUID names (CHFZAR 1.14x, AMD 1.07x against live quotes) and reads **86.8 bps
on GMAB.CO against a live quoted 8.547 — 10.16x** on a thin one.

*The half that did not:* "live measurement is infeasible" was never checked. One
`AssetPairs` call returns **109 of 109** targeted crypto pairs listed on Kraken
with USD quotes, each with a free public book.

**AND THE FALLBACK TURNED OUT TO UNDERSTATE, not merely to lack discrimination.**
`CLASS_COST["crypto"]` is `2 x 80 bps` — fee only, with NO spread term. Measured
on the targeted universe the median quoted spread is tens of bps and the tail
reaches thousands, so the constant omits the larger half of the cost for exactly
the instruments creation is screening.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution.per_instrument_cost import (
    FeeTier,
    PerInstrumentMisuse,
    SIZE_GRID_USD,
    depth_to_fill_bps,
    measure_instrument,
    quoted_spread_bps,
    fold_samples,
)

#: Verbatim from `venue_fee_measure.kraken_trade_volume`, this account,
#: 2026-10-01. Kept whole so a change in that row's shape fails here.
TRADE_VOLUME_ROW = {
    "run_on": "2026-10-01", "venue": "kraken", "instrument": "BTC-USD",
    "venue_pair": "XXBTZUSD", "source": "TradeVolume", "measured": True,
    "liquidity_role": "taker", "fee_bps": 80.0, "maker_fee_bps": 40.0,
    "volume_30d": 54.15999, "volume_currency": "ZUSD", "tier_volume": 0.0,
    "next_fee_bps": 60.0, "next_volume": 2500.0,
}


def _tier():
    return FeeTier.from_trade_volume_row(dict(TRADE_VOLUME_ROW))


# ------------------------------------------------------------- the fee tier

def test_the_tier_is_built_from_the_venues_own_row():
    t = _tier()
    assert (t.taker_bps, t.maker_bps) == (80.0, 40.0)
    assert t.volume_30d == pytest.approx(54.15999)
    assert t.source == "TradeVolume"


def test_the_tier_carries_HOW_FAR_the_account_is_from_leaving_it():
    """**A bare rate cannot say that the figure is about to stop being true.**
    The next rung is 60 bps at 2,500 of volume and the account is at 54.16, so
    every figure stamped with this tier is 2,445.84 of volume from expiring."""
    rec = _tier().as_record()
    assert rec["next_fee_bps"] == 60.0
    assert rec["distance_to_next_tier"] == pytest.approx(2500.0 - 54.15999)


def test_an_UNMEASURED_tier_is_refused():
    """Stamping a figure with a tier nobody read would make the stamp a guess
    about the account's standing — worse than no stamp, because it looks like
    provenance."""
    row = dict(TRADE_VOLUME_ROW, measured=False, basis="key absent")
    with pytest.raises(PerInstrumentMisuse, match="not measured"):
        FeeTier.from_trade_volume_row(row)


@pytest.mark.parametrize("missing", ["fee_bps", "maker_fee_bps", "volume_30d"])
def test_a_tier_missing_a_field_is_refused_rather_than_defaulted(missing):
    row = dict(TRADE_VOLUME_ROW)
    row[missing] = None
    with pytest.raises(PerInstrumentMisuse, match=missing):
        FeeTier.from_trade_volume_row(row)


# ---------------------------------------------------------- the spread

def test_the_quoted_spread_is_the_touch_over_the_mid():
    assert quoted_spread_bps(bids=[(99.0, 1.0)], asks=[(101.0, 1.0)]) == \
        pytest.approx((101 - 99) / 100 * 1e4)


def test_a_ONE_SIDED_book_is_refused_and_is_not_a_zero():
    for kw in ({"bids": [], "asks": [(1.0, 1.0)]},
               {"bids": [(1.0, 1.0)], "asks": []}):
        with pytest.raises(PerInstrumentMisuse, match="one-sided"):
            quoted_spread_bps(**kw)


def test_a_CROSSED_book_is_a_venue_state_and_not_a_negative_cost():
    """A locked or crossed book would otherwise produce a negative spread, which
    would subtract from cost and read as being paid to trade."""
    with pytest.raises(PerInstrumentMisuse, match="crossed or locked"):
        quoted_spread_bps(bids=[(101.0, 1.0)], asks=[(100.0, 1.0)])


# ------------------------------------------------------------- the depth walk

def test_an_order_inside_the_touch_pays_NOTHING_beyond_it():
    """The threshold case. Impact beyond the touch is zero by construction when
    the order never leaves the touch, and `fits_at_touch` says so."""
    r = depth_to_fill_bps(levels=[(100.0, 100.0), (100.5, 100.0)],
                          notional_usd=1_000.0)
    assert r["filled"] is True
    assert r["fits_at_touch"] is True
    assert r["impact_beyond_touch_bps"] == pytest.approx(0.0)


def test_walking_the_book_costs_MORE_the_deeper_it_goes():
    levels = [(100.0, 1.0), (101.0, 1.0), (102.0, 1.0)]
    small = depth_to_fill_bps(levels=levels, notional_usd=100.0)
    big = depth_to_fill_bps(levels=levels, notional_usd=300.0)
    assert big["impact_beyond_touch_bps"] > small["impact_beyond_touch_bps"] >= 0


def test_a_book_too_THIN_to_absorb_the_size_REFUSES_to_extrapolate():
    """**The no-silent-number rule applied to depth.** Reporting a cost for a
    size the visible book cannot fill would invent liquidity."""
    r = depth_to_fill_bps(levels=[(100.0, 0.01)], notional_usd=1_000_000.0)
    assert r["filled"] is False
    assert "could not absorb" in r["reason"]
    assert "impact_beyond_touch_bps" not in r


def test_the_walk_is_BEYOND_THE_TOUCH_and_never_versus_the_mid():
    """Y05's rule: the registry prices spread separately, so a vs-mid impact
    would double-charge the half-spread. Asserted by construction — a wide book
    whose order fits at the touch must still read zero impact."""
    r = depth_to_fill_bps(levels=[(100.0, 1_000.0)], notional_usd=10.0)
    assert r["impact_beyond_touch_bps"] == pytest.approx(0.0)


@pytest.mark.parametrize("kw,match", [
    ({"levels": [(1.0, 1.0)], "notional_usd": 0.0}, "must be positive"),
    ({"levels": [], "notional_usd": 1.0}, "not a zero cost"),
])
def test_depth_misuse_is_refused(kw, match):
    with pytest.raises(PerInstrumentMisuse, match=match):
        depth_to_fill_bps(**kw)


# ------------------------------------------------------ the measurement record

def test_the_record_carries_the_TIER_INSIDE_IT():
    """**The whole point of Hussain's instruction.** A figure must not be
    readable without the account standing it was true of."""
    rec = measure_instrument(
        instrument="PAXG-USD", venue_pair="PAXGUSD",
        bids=[(99.0, 10.0)], asks=[(101.0, 10.0)], tier=_tier(),
        run_on="2026-10-01")
    assert rec["fee_tier"]["taker_bps"] == 80.0
    assert rec["fee_tier"]["source"] == "TradeVolume"
    assert rec["fee_tier"]["distance_to_next_tier"] == pytest.approx(2445.84001)


def test_the_all_in_round_trip_counts_the_fee_TWICE_and_the_spread_ONCE():
    """Two crossings pay two commissions and ONE full spread — ruling R2, and
    `G22`'s build. A round trip that charged the spread twice is the defect G22
    removed, and it must not come back through this door."""
    rec = measure_instrument(
        instrument="X-USD", venue_pair="XUSD",
        bids=[(99.0, 10.0)], asks=[(101.0, 10.0)], tier=_tier(),
        run_on="2026-10-01")
    spread = rec["quoted_spread_bps"]
    assert rec["half_spread_bps"] == pytest.approx(spread / 2)
    assert rec["all_in_round_trip_bps"] == pytest.approx(2 * 80.0 + spread)


def test_the_profile_covers_the_same_size_grid_the_coverage_report_uses():
    rec = measure_instrument(
        instrument="X-USD", venue_pair="XUSD",
        bids=[(99.0, 10_000.0)], asks=[(101.0, 10_000.0)], tier=_tier(),
        run_on="2026-10-01")
    assert len(rec["profile"]) == len(SIZE_GRID_USD)
    assert [p["notional_usd"] for p in rec["profile"]] == list(SIZE_GRID_USD)


def test_a_record_without_a_DATE_is_refused():
    """The registry resolves bitemporally; a cost without a date cannot enter
    it."""
    with pytest.raises(PerInstrumentMisuse, match="run_on is required"):
        measure_instrument(instrument="X", venue_pair="X",
                           bids=[(1.0, 1.0)], asks=[(2.0, 1.0)],
                           tier=_tier(), run_on="")


def test_the_basis_states_that_the_figure_is_TIER_BOUND():
    rec = measure_instrument(
        instrument="X-USD", venue_pair="XUSD", bids=[(99.0, 1.0)],
        asks=[(101.0, 1.0)], tier=_tier(), run_on="2026-10-01")
    assert "true of that tier only" in rec["basis"]
    assert "double-charges the half-spread" in rec["basis"]


def test_tick_states_do_not_split_when_the_mid_moves():
    """CL-561: two one-tick books are one tradable spread state."""
    samples = []
    for spread, tick in ((0.04321885379, 0.04321885379),
                         (0.04321325091, 0.04321325091),
                         (1.7293483383, 0.04323370846)):
        samples.append({
            "quoted_spread_bps": spread,
            "tick_size_bps": tick,
            "half_spread_bps": spread / 2.0,
            "all_in_round_trip_bps": 160.0 + spread,
            "profile": {},
            "fee_tier": {"taker_bps": 80.0},
        })
    row = fold_samples(samples, interval_s=1.2)
    assert row["quoted_spread_tick_samples"] == [1, 1, 40]
    assert row["spread_distinct_samples"] == 2
    assert row["spread_distinct_bps_samples"] == 3
    assert "venue tick states" in row["spread_dispersion_basis"]


def test_missing_tick_metadata_keeps_the_explicit_raw_state_path():
    samples = [{"quoted_spread_bps": x, "half_spread_bps": x / 2.0,
                "all_in_round_trip_bps": 160.0 + x, "profile": {},
                "fee_tier": {"taker_bps": 80.0}}
               for x in (1.0, 1.0, 2.0)]
    row = fold_samples(samples, interval_s=1.2)
    assert row["spread_distinct_samples"] == 2
    assert row["spread_state_unit"] == "raw bps (tick size unavailable)"
    assert "quoted_spread_tick_samples" not in row
