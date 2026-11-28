"""Announced fee changes and the net-edge recompute — E1-1.

Covers `CostRegistry.upcoming` and `runtime/fee_change.py`, built 2026-08-06
(M14 Step 1).

**"A fee change with notice" is a bitemporal statement**, and the tests below
are mostly about getting the two dates the right way round: a schedule is
*announced* when `recorded_at` has passed, and *effective* when
`effective_from` has. A change Apex has not been told about yet must not be
warned on, and one that has already landed is not upcoming — it is current.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import (
    CostRegistry,
    build_default_registry,
    kraken_btc_usd_spot_taker,
    kraken_btc_usd_spot_taker_v2,
)
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.fee_change import (
    EVENT_NET_EDGE_RECOMPUTED,
    KNOWN_GAPS,
    FeeChangeWatch,
)

SYMBOL, VENUE, ACCOUNT = "BTC-USD", "kraken", "retail_spot"
DECIDED = date(2026, 6, 15)
EFFECTIVE = date(2026, 9, 1)


def _registry(announced_on=date(2026, 6, 1), multiplier=1.5):
    v1 = kraken_btc_usd_spot_taker()
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=EFFECTIVE)
    v3 = replace(v2, version="v3", effective_from=EFFECTIVE, effective_to=None,
                 recorded_at=announced_on,
                 commission_bps=v2.commission_bps * multiplier)
    registry = CostRegistry()
    for schedule in (v1, v2, v3):
        registry.register(schedule)
    return registry


def _kw(registry):
    return dict(instrument_id=SYMBOL, venue_id=VENUE, account_class=ACCOUNT)


# -------------------------------------------------------- the lookahead

def test_a_schedule_announced_before_it_takes_effect_is_upcoming():
    ahead = _registry().upcoming(as_of=DECIDED, **_kw(None))
    assert [s.version for s in ahead] == ["v3"]
    assert ahead[0].effective_from == EFFECTIVE


def test_a_change_apex_has_not_been_told_about_yet_is_not_upcoming():
    """`recorded_at` in the future means the announcement has not reached
    Apex. Warning on it would be warning on information nobody had."""
    ahead = _registry(announced_on=date(2026, 8, 1)).upcoming(
        as_of=DECIDED, **_kw(None))
    assert ahead == []


def test_a_change_that_has_already_landed_is_not_upcoming_but_current():
    ahead = _registry().upcoming(as_of=date(2026, 10, 1), **_kw(None))
    assert ahead == [], "past its effective date it is the resolved schedule"


def test_upcoming_is_ordered_so_the_first_entry_is_the_next_change():
    registry = _registry()
    later = replace(kraken_btc_usd_spot_taker_v2(), version="v4",
                    effective_from=date(2027, 1, 1), effective_to=None,
                    recorded_at=date(2026, 6, 1))
    registry.register(later)
    assert [s.version for s in registry.upcoming(as_of=DECIDED, **_kw(None))] \
        == ["v3", "v4"]


def test_the_lookahead_leaves_no_trace_on_the_lookup_trail():
    """Nothing here prices a decision. A forward scan appearing beside real
    lookups would make an audit read as though a decision had been priced
    against a schedule not yet in force."""
    registry = _registry()
    registry.upcoming(as_of=DECIDED, **_kw(None))
    assert registry.lookup_trail == []


def test_the_production_registry_has_no_announced_change_and_that_is_a_finding():
    """**Kraken's v2 was recorded on 2026-07-31, the day it took effect.**

    So Apex had no notice of the one real fee change in its own history, and
    this watcher would not have helped on the single occasion it mattered.
    That is E1-1's hazard as a property of the shipped record rather than a
    hypothetical, and it is pinned here so it cannot quietly stop being true.
    """
    registry = build_default_registry()
    for as_of in (date(2026, 6, 15), date(2026, 7, 1), date(2026, 7, 30)):
        assert registry.upcoming(as_of=as_of, **_kw(None)) == []


# ------------------------------------------------------------ the recompute

def _Alpha(edge_bps=400.0, confidence=0.9):
    """A REAL `AlphaForecast`, not a stub.

    A hand-rolled stub was tried first and every net edge came back 0.0: the
    engine returns `NO_LONG_DIRECTION` for anything whose `direction` is not
    the lower-case `"long"`, and the stub said `"LONG"`. The stub therefore
    exercised nothing while looking like it did, which is this suite's
    signature failure mode — so the real dataclass is used and its own field
    contract does the checking.

    The edge is large by default so the threshold is crossed BY the fee change
    rather than by the forecast being marginal to begin with.
    """
    return AlphaForecast(
        direction="long", gross_edge_bps=edge_bps, confidence=confidence,
        horizon_days=5, stop_bps=100.0, target_bps=200.0,
        regime_alignment=1.0, model_name="fee-change-test")


def _watch(registry):
    return FeeChangeWatch(registry=registry, cost_model=CostModel(registry=registry),
                          economics_engine=EconomicsEngine())


def _assess(registry, alpha=None):
    return _watch(registry).assess(
        instrument_id=SYMBOL, venue=VENUE, account_class=ACCOUNT,
        size_usd=10_000.0, as_of=DECIDED, alpha=alpha or _Alpha())


def test_nothing_announced_produces_no_assessment_and_is_not_a_failure():
    assert _assess(build_default_registry()) == []


def test_an_announced_increase_is_priced_against_the_same_engine():
    [a] = _assess(_registry())
    assert a.effective_from == EFFECTIVE
    assert a.is_increase is True
    assert a.upcoming_cost_bps > a.current_cost_bps
    assert a.upcoming_net_edge_bps < a.current_net_edge_bps
    assert a.cost_change_bps == pytest.approx(
        a.upcoming_cost_bps - a.current_cost_bps)


def test_a_hypothesis_that_clears_today_and_not_after_is_flagged_for_demotion():
    """E1-1's actual case: fine right now, and already known to be finished on
    a stated date."""
    # ~~`multiplier=2.0, edge_bps=400.0`~~ — RECALIBRATED 2026-08-21 under
    # R-ECON-1, which doubled the haircut. **The FIXTURE was calibrated to
    # the old gate**, not the behaviour: at haircut 0.5 the upcoming net edge
    # rose above the 25.0 threshold and the hypothesis went on clearing, so
    # the test could no longer see the demotion it exists to see.
    #
    # **The magnitudes are raised; the ASSERTIONS are untouched.** Re-pinning
    # `still_clears` to True would have inverted the test's own subject — it
    # is named for a hypothesis that is FLAGGED FOR DEMOTION — and left a
    # green test asserting the opposite of its name. A steeper fee increase
    # restores the condition on the real mechanism.
    [a] = _assess(_registry(multiplier=4.0), alpha=_Alpha(edge_bps=400.0))
    assert a.current_net_edge_bps >= a.threshold_bps, "must clear today"
    assert a.still_clears is False
    assert a.would_demote is True
    assert "FAILS" in a.summary()


def test_a_hypothesis_already_failing_is_not_reported_as_a_demotion():
    """`would_demote` means "clears today, will not tomorrow". A hypothesis
    that already fails has not been demoted BY the fee change, and reporting it
    as such would credit the watcher with a finding it did not make."""
    [a] = _assess(_registry(), alpha=_Alpha(edge_bps=10.0))
    assert a.current_net_edge_bps < a.threshold_bps
    # Unchanged by R-ECON-1: this hypothesis fails before the fee change and
    # after it, at either haircut. A blanket edit touched this assertion
    # alongside its neighbour's on 2026-08-21 and was restored — the two
    # tests look alike and assert opposite things.
    assert a.still_clears is False
    assert a.would_demote is False


def test_the_threshold_defaults_to_the_engine_that_would_refuse_the_trade():
    """The watcher and the gate cannot disagree about where the bar is."""
    engine = EconomicsEngine(min_net_edge_bps=42.0)
    watch = FeeChangeWatch(registry=_registry(),
                           cost_model=CostModel(registry=_registry()),
                           economics_engine=engine)
    assert watch.threshold_bps == 42.0


def test_the_upcoming_schedule_is_priced_at_its_own_effective_date():
    """Asking one day earlier would resolve the OLD schedule and report no
    change at all — the quietest possible way to lose the finding."""
    registry = _registry()
    [a] = _assess(registry)
    resolved = [entry for entry in registry.lookup_trail
                if entry["as_of"] == EFFECTIVE]
    assert resolved, "the future cost must be resolved AT the effective date"
    assert a.upcoming_cost_bps == pytest.approx(
        sum(e["total_bps"] for e in resolved))


def test_the_event_kind_matches_what_the_oracle_reads():
    assert EVENT_NET_EDGE_RECOMPUTED == "NET_EDGE_RECOMPUTED"


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("Nothing is demoted" in gap for gap in KNOWN_GAPS), (
        "reporting and demoting are different acts and this does the first")
