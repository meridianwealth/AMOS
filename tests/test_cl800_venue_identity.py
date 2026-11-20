"""F205 / CL-800: the instrument's venue and the market event's venue are
compared at the pipeline's boundary, and a disagreement is REFUSED.

Before this build `RuntimePipeline.process_market_event` took its venue from
the market event alone. Compliance judged `instrument.venue`; the session
calendar, the halt register, the venue rules and cost all read the event's
venue; nothing compared the two (research/R-CL800-venue-identity.md).

The plants (RED on the tree before the guard): a disagreeing pair, a missing
or empty venue on either side, and a case-only difference are each refused
at stage VENUE_IDENTITY, naming both venues, with nothing judged or priced.
The GREEN twin: an agreeing pair goes where it went before.
"""
from __future__ import annotations

import inspect
from datetime import date

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline


def _spec(venue="kraken", symbol="BTC-USD") -> InstrumentSpec:
    return InstrumentSpec(symbol=symbol, asset_class="crypto",
                          instrument_type="spot", venue=venue,
                          sharia_approved=True)


def _event(venue="kraken", **overrides) -> dict:
    event = {
        "ts": "2026-06-15T08:00:00Z", "symbol": "BTC-USD", "venue": venue,
        "liquidity_role": "taker", "fees_bps": 10.0, "close_d": 105.0,
        "ema_50_d": 100.0, "ema_200_d": 92.0, "adx_14_d": 38.0,
        "atr_20_d": 2.5, "close_4h": 111.0, "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2, "true_range_4h": 1.8, "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0, "spread_bps": 6.0, "slippage_bps": 3.0,
    }
    event.update(overrides)
    return event


def _refused(result, spec_venue, event_venue):
    assert result.stage == "VENUE_IDENTITY"
    assert result.status == "SKIPPED"
    assert result.decision.action == "NO_TRADE"
    reason = result.decision.reasons[0]
    assert reason == f"VENUE_IDENTITY:spec={spec_venue}:event={event_venue}"
    # Nothing was judged or priced on either venue.
    assert result.compliance is None
    assert result.cost is None
    assert result.session_state is None
    assert result.intent is None


# ------------------------------------------------------------------ plants


def test_plant_a_disagreeing_pair_is_refused_naming_both_venues():
    """Both venues are registered everywhere (calendar, cost), so before the
    guard this pair ran: compliance on kraken, session and cost on ibkr."""
    result = RuntimePipeline().process_market_event(
        instrument=_spec("kraken"), market_event=_event("ibkr"))
    _refused(result, "kraken", "ibkr")


def test_plant_the_refusal_comes_before_the_session_calendar_reads_the_venue():
    """An event venue with no calendar raised `SessionCalendarMisuse` at the
    SESSION stage. A guard placed only before cost would still let the
    calendar read a venue compliance never judged; this one refuses first."""
    result = RuntimePipeline().process_market_event(
        instrument=_spec("kraken"), market_event=_event("coinbase"))
    _refused(result, "kraken", "coinbase")


def test_plant_a_case_only_difference_is_refused_not_folded():
    """The registries key on the exact string, so `Kraken` is not `kraken`."""
    result = RuntimePipeline().process_market_event(
        instrument=_spec("kraken"), market_event=_event("Kraken"))
    _refused(result, "kraken", "Kraken")


def test_plant_a_missing_event_venue_is_refused():
    event = _event()
    del event["venue"]
    result = RuntimePipeline().process_market_event(
        instrument=_spec("kraken"), market_event=event)
    _refused(result, "kraken", None)


@pytest.mark.parametrize("empty", ["", None])
def test_plant_an_empty_venue_on_both_sides_does_not_count_as_agreement(empty):
    """Two absent venues are equal as values and identify nothing."""
    result = RuntimePipeline().process_market_event(
        instrument=_spec(empty), market_event=_event(empty))
    _refused(result, empty, empty)


def test_plant_the_refusal_records_the_event_venue_it_was_handed():
    result = RuntimePipeline().process_market_event(
        instrument=_spec("kraken"), market_event=_event("ibkr"))
    assert result.stage == "VENUE_IDENTITY"
    assert result.venue == "ibkr" and result.symbol == "BTC-USD"


def test_plant_the_check_is_wired_and_takes_no_switch():
    """H2's definition of done: WIRED, not injectable. The guard is reached
    on a default-constructed pipeline, and neither the constructor nor the
    call carries a parameter that could turn it off."""
    call = inspect.signature(RuntimePipeline.process_market_event)
    assert list(call.parameters) == ["self", "instrument", "market_event"]
    init = inspect.signature(RuntimePipeline.__init__)
    assert not [p for p in init.parameters if "venue" in p.lower()]
    result = RuntimePipeline().process_market_event(
        instrument=_spec("ibkr"), market_event=_event("kraken"))
    _refused(result, "ibkr", "kraken")


def test_plant_t1s_default_instrument_takes_the_adapters_venue():
    """T1's default spec was `venue="replay"` beside events carrying the
    adapter's venue: unexercised, and a refusal on every bar once used."""
    from adaptive_apex.strategy_testing import t1_strategy_tester as t1

    class _Adapter:
        venue = "kraken"
        resolution = "1d"

        def iter_market_events(self):
            return iter(())

    tester = t1.StrategyTester(replay_adapter=_Adapter(), pipeline=object())
    assert tester.instrument.venue == "kraken"
    # A caller's own instrument is still the caller's.
    own = _spec("ibkr")
    assert t1.StrategyTester(replay_adapter=_Adapter(), pipeline=object(),
                             instrument=own).instrument is own


# -------------------------------------------------------------- GREEN twin


def test_twin_an_agreeing_pair_is_not_refused_at_the_boundary():
    result = RuntimePipeline().process_market_event(
        instrument=_spec("kraken"), market_event=_event("kraken"))
    assert result.stage != "VENUE_IDENTITY"
    assert result.venue == "kraken"
    assert result.compliance is not None
    assert not any(str(r).startswith("VENUE_IDENTITY")
                   for r in result.decision.reasons)


def test_twin_an_agreeing_pair_still_reaches_the_cost_registry():
    """The same path the cost conformance suite takes: ISUS at ibkr on both
    sides, dated before its schedule, is refused by the REGISTRY and not by
    the guard."""
    from adaptive_apex.execution.cost_registry import CostScheduleAbsent

    isus = InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)
    june = _event("ibkr", ts="2026-06-15T14:00:00Z", symbol="ISUS")
    with pytest.raises(CostScheduleAbsent):
        RuntimePipeline(screening_as_of=date(2026, 8, 6)).process_market_event(
            instrument=isus, market_event=june)
