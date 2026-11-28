"""Venue availability and venue-versus-feed price reconciliation.

Both modules exist for family D5, and both are checked in BOTH directions:
the state that fires and the state that must not.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.price_reconciliation import (
    DISAGREEMENT_TOLERANCE_BPS,
    FEED_UNTRUSTED,
    PRICE_DISAGREEMENT,
    UNTRUSTED_AFTER,
    PriceReconciliation,
    PriceReconciliationMisuse,
)
from adaptive_apex.runtime.venue_availability import (
    VENUE_RESTORED,
    VENUE_UNAVAILABLE,
    VenueAvailability,
    VenueAvailabilityMisuse,
    VenueState,
)


# ══════════════════════════════════════════════ price reconciliation

def test_a_material_gap_is_a_disagreement_and_a_small_one_is_not():
    rec = PriceReconciliation(tolerance_bps=10.0)
    # 5 bps — inside tolerance.
    ok = rec.observe(instrument="BTC-USD", venue_price=100.0, feed_price=100.05)
    assert not ok.disagrees and ok.gap_bps == pytest.approx(5.0)
    # 50 bps — outside.
    bad = rec.observe(instrument="BTC-USD", venue_price=100.0, feed_price=100.5)
    assert PRICE_DISAGREEMENT in bad.events


def test_the_tolerance_is_relative_because_apex_trades_both_btc_and_an_etf():
    """An absolute tolerance suiting BTC at $60,000 is meaningless for an ETF
    at £8, and Apex holds both."""
    rec = PriceReconciliation(tolerance_bps=10.0)
    # The same PROPORTIONAL gap must read the same at both scales.
    big = rec.observe(instrument="BTC-USD", venue_price=60_000.0,
                      feed_price=60_300.0)
    small = rec.observe(instrument="ISUS", venue_price=8.0, feed_price=8.04)
    assert big.gap_bps == pytest.approx(small.gap_bps)
    assert big.disagrees and small.disagrees


def test_the_venue_price_is_authoritative_and_there_is_no_way_to_prefer_the_feed():
    """**The asymmetry, not a tie-break.** The account holds what the venue
    says it holds; a disagreement is information about the FEED."""
    rec = PriceReconciliation()
    v = rec.observe(instrument="BTC-USD", venue_price=100.0, feed_price=999.0)
    assert v.authoritative_price == 100.0
    import inspect

    from adaptive_apex.runtime import price_reconciliation
    src = inspect.getsource(price_reconciliation)
    assert "prefer_feed" not in src and "feed_authoritative" not in src


def test_a_missing_price_is_not_a_disagreement():
    """Absence and conflict are different failures; collapsing them points
    the repair at the wrong system."""
    rec = PriceReconciliation()
    for venue, feed in ((None, 100.0), (100.0, None), (None, None)):
        v = rec.observe(instrument="BTC-USD", venue_price=venue, feed_price=feed)
        assert not v.disagrees and v.gap_bps is None


def test_a_silent_feed_does_not_reset_a_disagreement_run():
    """Treating silence as agreement is how a broken feed earns back trust it
    never regained."""
    rec = PriceReconciliation(untrusted_after=3)
    rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    assert rec.consecutive("X") == 2
    rec.observe(instrument="X", venue_price=100.0, feed_price=None)
    assert rec.consecutive("X") == 2, "silence reset the run"
    third = rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    assert FEED_UNTRUSTED in third.events


def test_agreement_does_reset_the_run():
    """The negative control on the test above: a feed that genuinely agrees
    must be able to clear its record, or nothing ever recovers."""
    rec = PriceReconciliation(untrusted_after=3)
    rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    rec.observe(instrument="X", venue_price=100.0, feed_price=100.0)
    assert rec.consecutive("X") == 0


def test_persistence_separates_a_glitch_from_a_broken_feed():
    """**The half no oracle asks for.** One disagreement is a tick; a run is
    a reason to distrust every signal computed from that feed."""
    rec = PriceReconciliation(untrusted_after=3)
    first = rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    assert PRICE_DISAGREEMENT in first.events
    assert FEED_UNTRUSTED not in first.events
    rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    third = rec.observe(instrument="X", venue_price=100.0, feed_price=110.0)
    assert FEED_UNTRUSTED in third.events


def test_runs_are_kept_per_instrument():
    rec = PriceReconciliation(untrusted_after=2)
    rec.observe(instrument="A", venue_price=100.0, feed_price=110.0)
    b = rec.observe(instrument="B", venue_price=100.0, feed_price=110.0)
    assert FEED_UNTRUSTED not in b.events, "runs pooled across instruments"


def test_reconciliation_refuses_the_unanswerable():
    rec = PriceReconciliation()
    with pytest.raises(PriceReconciliationMisuse, match="unnamed"):
        rec.observe(instrument="", venue_price=1.0, feed_price=1.0)
    with pytest.raises(PriceReconciliationMisuse, match="not positive"):
        rec.observe(instrument="X", venue_price=0.0, feed_price=1.0)
    with pytest.raises(PriceReconciliationMisuse):
        PriceReconciliation(tolerance_bps=-1.0)


# ══════════════════════════════════════════════ venue availability

def test_an_unreported_venue_is_unknown_and_not_tradeable():
    """**The three-state design.** A two-state model must default one way,
    and defaulting to available makes an unmonitored venue silently
    tradeable."""
    av = VenueAvailability()
    assert av.state("kraken") is VenueState.UNKNOWN
    assert av.may_route("kraken") is False
    verdict = av.route_or_refuse("kraken")
    assert verdict.may_route is False
    assert verdict.reason == "VENUE_STATE_UNKNOWN"


def test_an_outage_emits_once_not_on_every_poll():
    """A record with four hundred VENUE_UNAVAILABLE events for one outage is
    a record nobody can read."""
    av = VenueAvailability()
    av.report("kraken", VenueState.AVAILABLE)
    assert av.report("kraken", VenueState.UNAVAILABLE) == (VENUE_UNAVAILABLE,)
    assert av.report("kraken", VenueState.UNAVAILABLE) == ()
    assert av.report("kraken", VenueState.UNAVAILABLE) == ()


def test_a_recovered_venue_emits_and_becomes_routable_again():
    """Without this a venue that came back stays quarantined forever."""
    av = VenueAvailability()
    av.report("kraken", VenueState.AVAILABLE)
    av.report("kraken", VenueState.UNAVAILABLE)
    assert av.report("kraken", VenueState.AVAILABLE) == (VENUE_RESTORED,)
    assert av.may_route("kraken") is True


def test_one_venue_down_leaves_the_others_routable():
    """D5-4's actual subject: an outage at one venue must not stop the rest.
    Apex could not express this at all before — there was no 'the rest'."""
    av = VenueAvailability()
    av.report("kraken", VenueState.UNAVAILABLE)
    av.report("ibkr", VenueState.AVAILABLE)
    assert av.may_route("kraken") is False
    assert av.may_route("ibkr") is True
    assert av.available_venues() == ("ibkr",)


def test_a_refusal_carries_its_reason():
    """A refusal with no reason is indistinguishable in the record from a
    strategy that declined to trade — opposite diagnoses."""
    av = VenueAvailability()
    av.report("kraken", VenueState.UNAVAILABLE)
    v = av.route_or_refuse("kraken")
    assert v.may_route is False and v.reason == "VENUE_UNAVAILABLE"
    av.report("ibkr", VenueState.AVAILABLE)
    assert av.route_or_refuse("ibkr").reason is None


def test_availability_refuses_the_unanswerable():
    av = VenueAvailability()
    with pytest.raises(VenueAvailabilityMisuse, match="unnamed"):
        av.report("", VenueState.AVAILABLE)
    with pytest.raises(VenueAvailabilityMisuse, match="VenueState"):
        av.report("kraken", "AVAILABLE")


def test_neither_module_reads_a_clock():
    import inspect

    from adaptive_apex.runtime import price_reconciliation, venue_availability

    for mod in (price_reconciliation, venue_availability):
        src = inspect.getsource(mod)
        for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
            assert forbidden not in src, f"{forbidden} in {mod.__name__}"


def test_the_constants_are_the_stated_ones():
    assert DISAGREEMENT_TOLERANCE_BPS == 10.0
    assert UNTRUSTED_AFTER == 3
