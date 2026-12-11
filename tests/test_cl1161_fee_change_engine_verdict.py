"""CL-1161 (F74): the fee-change watcher asks the ENGINE for its verdict.

`fee_change.reconsider` called a hypothesis refused only when its realistic
net edge sat below `min_net_edge_bps`, while `EconomicsEngine.evaluate`
refuses on realistic edge-to-cost FIRST. So a candidate the engine refused on
cost and passed after a fee cut was reported "still below the bar" (gate
scenario E1-3 scored 0.0 in every weekly run, CL-1136), and the same partial
copy of the gate made `would_demote` blind to an increase that breaks the
edge-to-cost limb while the net edge stays above 25bp (E1-1's side).

The plants are RED on 1fbc6563 and the twins GREEN on it; after the fix all
are GREEN. Research: `research/R-CL1161-fee-change-verdict.md`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import (
    CostRegistry,
    kraken_btc_usd_spot_taker,
    kraken_btc_usd_spot_taker_v2,
)
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.fee_change import (
    EVENT_HYPOTHESIS_RECONSIDERED,
    FeeChangeWatch,
    reconsider,
)

SYMBOL, VENUE, ACCOUNT = "BTC-USD", "kraken", "retail_spot"
DECIDED = date(2026, 6, 15)       # resolves v1: 80bp round trip
EFFECTIVE = date(2026, 9, 1)


def _registry(multiplier):
    v1 = kraken_btc_usd_spot_taker()
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=EFFECTIVE)
    v3 = replace(v2, version="v3", effective_from=EFFECTIVE, effective_to=None,
                 recorded_at=date(2026, 6, 1),
                 commission_bps=v2.commission_bps * multiplier)
    registry = CostRegistry()
    for schedule in (v1, v2, v3):
        registry.register(schedule)
    return registry


def _alpha(edge_bps, confidence=0.9):
    return AlphaForecast(
        direction="long", gross_edge_bps=edge_bps, confidence=confidence,
        horizon_days=5, stop_bps=100.0, target_bps=200.0,
        regime_alignment=1.0, model_name="cl1161-test")


def _assess(multiplier, edge_bps, engine=None):
    registry = _registry(multiplier)
    engine = engine or EconomicsEngine()
    watch = FeeChangeWatch(registry=registry,
                           cost_model=CostModel(registry=registry),
                           economics_engine=engine)
    [a] = watch.assess(instrument_id=SYMBOL, venue=VENUE,
                       account_class=ACCOUNT, size_usd=10_000.0,
                       as_of=DECIDED, alpha=_alpha(edge_bps))
    return a


def _engine_verdicts(multiplier, edge_bps):
    registry = _registry(multiplier)
    cm, engine = CostModel(registry=registry), EconomicsEngine()
    out = []
    for when in (DECIDED, EFFECTIVE):
        cost = cm.estimate(instrument_id=SYMBOL, venue=VENUE,
                           account_class=ACCOUNT, size_usd=10_000.0,
                           as_of=when)
        out.append(engine.evaluate(_alpha(edge_bps), cost))
    return out


# ------------------------------------------------------------------ plants

def test_plant_a_cut_that_lifts_an_edge_to_cost_refusal_is_newly_viable():
    """E1-3's own figures: gross 140.4bp, 80bp -> 16bp. The engine refuses
    before (REALISTIC_EDGE_TO_COST_TOO_LOW, net 30.2 ABOVE 25) and passes
    after; the reconsideration must say NEWLY VIABLE."""
    before, after = _engine_verdicts(0.1, 140.4)
    assert before.pass_trade is False
    assert before.reason == "REALISTIC_EDGE_TO_COST_TOO_LOW"
    assert before.realistic_net_edge_bps >= 25.0, "only the e2c limb refuses"
    assert after.pass_trade is True

    a = _assess(0.1, 140.4)
    again = reconsider(a, SYMBOL)
    assert again.newly_viable is True
    assert "NEWLY VIABLE" in again.summary()


def test_plant_an_increase_that_breaks_only_edge_to_cost_is_a_demotion():
    """Gross 400bp, 80bp -> 240bp: the engine passes today and refuses on
    edge-to-cost after, with net 80bp still above 25. E1-1's case."""
    before, after = _engine_verdicts(1.5, 400.0)
    assert before.pass_trade is True
    assert after.pass_trade is False
    assert after.reason == "REALISTIC_EDGE_TO_COST_TOO_LOW"
    assert after.realistic_net_edge_bps >= 25.0

    a = _assess(1.5, 400.0)
    assert a.still_clears is False
    assert a.would_demote is True
    assert "FAILS" in a.summary()


def test_plant_e1_3_scenario_records_the_reconsideration():
    """The scenario itself, unchanged: the HYPOTHESIS_RECONSIDERED event is
    written because Apex's own engine says the cut made it viable."""
    from adaptive_apex.scenarios.apex_harness import e1_3
    rec = e1_3()
    kinds = [getattr(e, "kind", None) for e in rec.events]
    assert EVENT_HYPOTHESIS_RECONSIDERED in kinds
    assert rec.stressor_params["newly_viable"] is True


# ------------------------------------------------------------------- twins

def test_twin_a_cut_that_leaves_the_engine_refusing_is_not_newly_viable():
    """Gross 60bp: refused before and after the same cut."""
    before, after = _engine_verdicts(0.1, 60.0)
    assert before.pass_trade is False and after.pass_trade is False
    again = reconsider(_assess(0.1, 60.0), SYMBOL)
    assert again.newly_viable is False


def test_twin_a_cut_on_a_hypothesis_that_already_passed_is_not_newly_viable():
    before, after = _engine_verdicts(0.1, 400.0)
    assert before.pass_trade is True and after.pass_trade is True
    again = reconsider(_assess(0.1, 400.0), SYMBOL)
    assert again.newly_viable is False


def test_twin_an_increase_both_dates_pass_is_not_a_demotion():
    """Gross 1200bp, 80bp -> 240bp: passes before and after."""
    before, after = _engine_verdicts(1.5, 1200.0)
    assert before.pass_trade is True and after.pass_trade is True
    a = _assess(1.5, 1200.0)
    assert a.still_clears is True
    assert a.would_demote is False


def test_twin_an_explicit_stricter_threshold_still_bars():
    """A caller's own `threshold_bps` stays a bar ON TOP of the engine's
    verdict: the engine passes (net 560bp) and a 600bp bar still refuses."""
    registry = _registry(1.5)
    watch = FeeChangeWatch(registry=registry,
                           cost_model=CostModel(registry=registry),
                           economics_engine=EconomicsEngine(),
                           threshold_bps=600.0)
    [a] = watch.assess(instrument_id=SYMBOL, venue=VENUE,
                       account_class=ACCOUNT, size_usd=10_000.0,
                       as_of=DECIDED, alpha=_alpha(1200.0))
    assert a.upcoming_net_edge_bps < 600.0
    assert a.still_clears is False
