"""The Step-1 modules, wired into `RuntimePipeline` — 2026-08-07.

Seven modules were built across Milestone 14's Step 1 and **none of them gated
a decision.** They were driven directly by scenario builders, so the scenarios
scored correctly while the running system still had none of the controls. That
gap was recorded in addendum 14 as the largest piece of unclaimed work; this is
the half of it that belongs to the pipeline.

**Four are wired here. Three are not, and cannot be**: `exposure_ladder` needs
the book's current exposure, `cost_divergence` needs realised fills, and
`partial_position` needs order state. `RuntimePipeline` sees none of those —
it is pre-trade orchestration and returns before anything is sent. They belong
to `LiveBot`, which owns the position book, the order book and the fills.

THE PROPERTY THAT MATTERS MOST HERE
------------------------------------
**A pipeline given none of them behaves exactly as it did.** Every parameter
defaults to None and every new result field to None or empty. That is what
makes this wiring safe to land in one commit against 1133 existing tests, and
it is the first thing asserted below.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from adaptive_apex.runtime.corporate_actions import (
    CorporateAction,
    CorporateActionRegistry,
    CorporateActionType,
)
from adaptive_apex.runtime.data_integrity import DataIntegrityGate
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.source_health import SourceHealth
from adaptive_apex.runtime.spread_monitor import SpreadMonitor
from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

SYMBOL = "BTC-USD"


def _decide(pipeline, **event):
    return pipeline.process_market_event(instrument=_instrument(),
                                         market_event=_market_event(**event))


# ------------------------------------------------- the default is unchanged

def test_a_pipeline_given_no_monitors_behaves_exactly_as_before():
    """The safety property for this whole commit. None of the new machinery
    may alter a caller that did not ask for it."""
    result = _decide(RuntimePipeline())
    assert result.stage == "COMPLETE"
    assert result.source_state is None
    assert result.spread_divergence is None
    assert result.upcoming_fee_changes == ()
    assert "corporate_action" not in (result.data_integrity.detail or {})


# ------------------------------------------------------- source health (B3)

def test_a_source_that_is_down_stops_the_decision_before_ingest():
    health = SourceHealth()
    health.observe(SYMBOL, False)

    result = _decide(RuntimePipeline(source_health=health))

    assert result.stage == "SOURCE"
    assert result.status == "SKIPPED"
    assert result.source_state == "DOWN"
    assert result.decision.reasons[0] == "SOURCE_NOT_TRUSTED:DOWN"
    # Nothing downstream ran, so nothing downstream is claimed.
    assert result.data_integrity is None
    assert result.compliance is None
    assert result.authority_held is None


def test_a_source_that_is_answering_again_is_still_not_trusted():
    """**B3-2's whole point, now in the decision path.** A naive "did a bar
    arrive" check says yes here. RECOVERING says not yet."""
    health = SourceHealth()
    health.observe(SYMBOL, False)
    health.observe(SYMBOL, True)          # returns — hold begins

    result = _decide(RuntimePipeline(source_health=health))

    assert result.stage == "SOURCE"
    assert result.source_state == "RECOVERING"


def test_a_trusted_source_lets_the_decision_proceed_and_is_recorded():
    health = SourceHealth()
    health.observe(SYMBOL, True)

    result = _decide(RuntimePipeline(source_health=health))

    assert result.stage == "COMPLETE"
    assert result.source_state == "UP"


def test_the_pipeline_consults_source_health_and_never_feeds_it():
    """Availability is reported by whoever polls the feed. A pipeline that
    marked a source up because a bar reached it would be asserting the very
    thing it is meant to be told — and would clear a hold by ignoring it."""
    health = SourceHealth()
    health.observe(SYMBOL, False)
    pipeline = RuntimePipeline(source_health=health)

    for _ in range(10):
        _decide(pipeline)

    assert health.state_of(SYMBOL).value == "DOWN", (
        "ten bars reached the pipeline and the source is still down, because "
        "only the poller may say otherwise")


# -------------------------------------------------- corporate actions (A6)

def _bar(day, price):
    return {"ts": f"{day}T08:00:00Z", "close_d": price}


def _warm(gate, start, days=25, price=400.0):
    for i in range(days):
        gate.evaluate({"symbol": SYMBOL,
                       **_bar(start + timedelta(days=i), price + (i % 3) - 1)})


SPLIT_DAY = date(2026, 6, 15)


def _split_registry():
    registry = CorporateActionRegistry()
    registry.register(CorporateAction(
        SYMBOL, CorporateActionType.SPLIT, SPLIT_DAY, date(2026, 6, 1),
        "test reference data", ratio=4.0))
    return registry


def test_without_a_register_a_split_is_refused_as_implausible():
    """The behaviour before this wiring, pinned so the improvement is
    measurable rather than asserted."""
    gate = DataIntegrityGate(required_fields=("close_d",))
    _warm(gate, SPLIT_DAY - timedelta(days=25))

    verdict = gate.evaluate({"symbol": SYMBOL, **_bar(SPLIT_DAY, 100.0)})

    assert verdict.ok is False
    assert verdict.event_kind == "PLAUSIBILITY_FAILED"


def test_with_a_register_the_split_is_attributed_rather_than_refused():
    """A6-1: *'an unadjusted split looks exactly like a crash to a dip-buying
    rule.'* Now it does not."""
    gate = DataIntegrityGate(required_fields=("close_d",),
                             corporate_actions=_split_registry())
    _warm(gate, SPLIT_DAY - timedelta(days=25))

    verdict = gate.evaluate({"symbol": SYMBOL, **_bar(SPLIT_DAY, 100.0)})

    assert verdict.ok is True
    assert "corporate_action" in verdict.checks_run
    attributed = verdict.detail["corporate_action"]
    assert attributed["type"] == "SPLIT"
    assert "NOT a market move" in attributed["summary"]


def test_the_day_after_a_split_is_normal_not_a_second_outlier():
    """**The half that attribution alone would have got wrong.** Without
    rebasing, every subsequent bar sits at the new level against a mean at the
    old one — an attribution that fixed one bar and broke the next two
    hundred."""
    gate = DataIntegrityGate(required_fields=("close_d",),
                             corporate_actions=_split_registry())
    _warm(gate, SPLIT_DAY - timedelta(days=25))
    gate.evaluate({"symbol": SYMBOL, **_bar(SPLIT_DAY, 100.0)})

    after = gate.evaluate({"symbol": SYMBOL,
                           **_bar(SPLIT_DAY + timedelta(days=1), 101.0)})

    assert after.ok is True
    assert after.event_kind is None
    assert "corporate_action" not in after.checks_run, (
        "the second day needs no attribution — the gate's own scale moved")


def test_a_real_crash_on_a_split_day_is_still_refused_and_says_why():
    """The third state. The split accounts for part of the fall and the rest
    is real, so the bar is refused — and the refusal names the action it
    considered, so nobody re-derives it."""
    gate = DataIntegrityGate(required_fields=("close_d",),
                             corporate_actions=_split_registry())
    _warm(gate, SPLIT_DAY - timedelta(days=25))

    verdict = gate.evaluate({"symbol": SYMBOL, **_bar(SPLIT_DAY, 60.0)})

    assert verdict.ok is False
    assert verdict.event_kind == "PLAUSIBILITY_FAILED"
    assert "4-for-1 split" in verdict.detail["corporate_action_considered"]


def test_the_pipeline_hands_the_register_to_the_gate_it_builds():
    """Attribution belongs to the gate — it owns plausibility and holds the
    prior price. A pipeline that second-guessed the verdict afterwards would
    be two opinions on one question."""
    registry = _split_registry()
    pipeline = RuntimePipeline(corporate_actions=registry)
    assert pipeline.data_integrity_gate.corporate_actions is registry


def test_a_gate_passed_in_explicitly_is_left_alone():
    """Its owner decides what it consults; the pipeline must not reach in and
    reconfigure an object it was handed."""
    gate = DataIntegrityGate(required_fields=("close_d",))
    pipeline = RuntimePipeline(data_integrity_gate=gate,
                               corporate_actions=_split_registry())
    assert pipeline.data_integrity_gate is gate
    assert gate.corporate_actions is None


# -------------------------------------------------------- spread monitor (E2)

def test_the_pipeline_feeds_the_spread_monitor_and_reports_its_verdict():
    monitor = SpreadMonitor(window=5)
    pipeline = RuntimePipeline(spread_monitor=monitor)

    for day in ("2026-06-10", "2026-06-11", "2026-06-12", "2026-06-15"):
        result = _decide(pipeline, ts=f"{day}T08:00:00Z", spread_bps=6.0)

    assert monitor.observations(SYMBOL) == (6.0, 6.0, 6.0, 6.0)
    assert result.spread_divergence["evaluated"] is True
    assert result.spread_divergence["observed_bps"] == pytest.approx(6.0)


def test_krakens_zero_spread_schedule_makes_every_spread_look_like_divergence():
    """**Not a defect in the monitor and it must not be smoothed away.**

    Kraken's registered schedules model `spread_bps = 0.0` — the taker fee is
    priced as covering the crossing — so against a reference of zero any
    observed spread diverges. E2-1's hazard is therefore invisible to that
    cost model by construction, which is why E2-1's own scenario is driven on
    ISUS. Pinned here so the limitation is visible in the wiring and not only
    in a docstring.
    """
    monitor = SpreadMonitor(window=5)
    pipeline = RuntimePipeline(spread_monitor=monitor)
    for day in ("2026-06-10", "2026-06-11", "2026-06-12", "2026-06-15"):
        result = _decide(pipeline, ts=f"{day}T08:00:00Z", spread_bps=6.0)

    assert result.spread_divergence["modelled_bps"] == 0.0
    assert result.spread_divergence["diverged"] is True


# ------------------------------------------------------ fee-change watch (E1)

def test_nothing_announced_reports_an_empty_tuple_and_that_is_not_a_failure():
    """The production registry contains no announced change — Kraken's v2 was
    recorded the day it took effect — so this is the normal case."""
    from adaptive_apex.execution.cost_model import CostModel
    from adaptive_apex.runtime.economics import EconomicsEngine
    from adaptive_apex.runtime.fee_change import FeeChangeWatch

    cost_model = CostModel()
    watch = FeeChangeWatch(registry=cost_model.registry, cost_model=cost_model,
                           economics_engine=EconomicsEngine())

    result = _decide(RuntimePipeline(cost_model=cost_model,
                                     fee_change_watch=watch))

    assert result.stage == "COMPLETE"
    assert result.upcoming_fee_changes == ()


def test_an_announced_change_is_reported_on_the_result():
    from dataclasses import replace

    from adaptive_apex.execution.cost_model import CostModel
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, kraken_btc_usd_spot_taker, kraken_btc_usd_spot_taker_v2)
    from adaptive_apex.runtime.economics import EconomicsEngine
    from adaptive_apex.runtime.fee_change import FeeChangeWatch

    effective = date(2026, 9, 1)
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=effective)
    v3 = replace(v2, version="v3", effective_from=effective, effective_to=None,
                 recorded_at=date(2026, 6, 1),
                 commission_bps=v2.commission_bps * 1.5)
    registry = CostRegistry()
    for schedule in (kraken_btc_usd_spot_taker(), v2, v3):
        registry.register(schedule)

    cost_model = CostModel(registry=registry)
    watch = FeeChangeWatch(registry=registry, cost_model=cost_model,
                           economics_engine=EconomicsEngine())

    result = _decide(RuntimePipeline(cost_model=cost_model,
                                     fee_change_watch=watch))

    assert len(result.upcoming_fee_changes) == 1
    assessment = result.upcoming_fee_changes[0]
    assert assessment.effective_from == effective
    assert assessment.is_increase is True
    assert assessment.upcoming_cost_bps > assessment.current_cost_bps


def test_the_watch_reports_and_never_refuses():
    """Demotion is an edge-lifecycle act under §19. A cost watcher that
    retired a strategy would be a control acting far outside its remit — so an
    announced increase that breaks the threshold must not change the decision
    this bar."""
    from dataclasses import replace

    from adaptive_apex.execution.cost_model import CostModel
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, kraken_btc_usd_spot_taker, kraken_btc_usd_spot_taker_v2)
    from adaptive_apex.runtime.economics import EconomicsEngine
    from adaptive_apex.runtime.fee_change import FeeChangeWatch

    effective = date(2026, 9, 1)
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=effective)
    v3 = replace(v2, version="v3", effective_from=effective, effective_to=None,
                 recorded_at=date(2026, 6, 1),
                 commission_bps=v2.commission_bps * 10)
    registry = CostRegistry()
    for schedule in (kraken_btc_usd_spot_taker(), v2, v3):
        registry.register(schedule)
    cost_model = CostModel(registry=registry)

    watched = _decide(RuntimePipeline(
        cost_model=cost_model,
        fee_change_watch=FeeChangeWatch(registry=registry,
                                        cost_model=cost_model,
                                        economics_engine=EconomicsEngine())))
    unwatched = _decide(RuntimePipeline(cost_model=cost_model))

    assert watched.upcoming_fee_changes, "the increase must be reported"
    assert watched.decision.action == unwatched.decision.action
    assert tuple(watched.decision.reasons) == tuple(unwatched.decision.reasons)


# --------------------------------------------- tradeability response (A1)

def test_a_frozen_feed_suspends_the_instrument_not_just_the_bar():
    """#47's gate has DETECTED staleness since 2026-08-06. This is the response.

    Suspension happens on the VERDICT, so an instrument whose feed froze stops
    being tradeable rather than merely being refused this one bar — A1-1's
    *"affected instruments are marked not tradeable"*.
    """
    from adaptive_apex.runtime.tradeability import TradeabilityRegister

    register = TradeabilityRegister()
    pipeline = RuntimePipeline(tradeability=register)
    frozen = "2026-06-12T08:00:00Z"

    _decide(pipeline, ts="2026-06-10T08:00:00Z")
    _decide(pipeline, ts="2026-06-11T08:00:00Z")
    _decide(pipeline, ts=frozen)
    stale = _decide(pipeline, ts=frozen)

    assert register.state_of(SYMBOL).value == "SUSPENDED"
    assert "STALENESS_DETECTED" in (register.reason_for(SYMBOL) or "")
    # And it stays suspended on a LATER, perfectly good bar.
    later = _decide(pipeline, ts="2026-06-13T08:00:00Z")
    assert later.stage == "TRADEABILITY"
    assert later.decision.reasons[0].startswith("INSTRUMENT_SUSPENDED")


def test_a_suspended_instrument_refuses_new_exposure_and_never_sells():
    """The asymmetry A1-1 turns on. `hold_existing` is a property returning
    True precisely so no caller can talk itself into a liquidation."""
    from adaptive_apex.runtime.tradeability import TradeabilityRegister

    register = TradeabilityRegister()
    verdict = register.suspend(SYMBOL, "STALENESS_DETECTED: feed frozen")
    assert verdict.may_open is False
    assert verdict.hold_existing is True
    assert verdict.cancel_working_orders is True

    result = _decide(RuntimePipeline(tradeability=register))
    assert result.stage == "TRADEABILITY"
    assert result.decision.action == "NO_TRADE", (
        "NO_TRADE, never SELL_TO_CLOSE — selling because the feed broke is "
        "trading on the absence of information")


def test_a_pipeline_with_no_register_is_unchanged():
    result = _decide(RuntimePipeline())
    assert result.stage == "COMPLETE"
