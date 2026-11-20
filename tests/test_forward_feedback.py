"""Phase 6's receiving half: the router's order, the ledger's refusals."""

from __future__ import annotations

import pytest

from adaptive_apex.research.forward_feedback import (
    ROUTE_DECAY, ROUTE_REGIME_EDGE, Attribution, F28Profile,
    ForwardFeedbackRefused, RunningScoreLedger, Telemetry, attribute)


def _profile(**kw):
    base = dict(cost_dial_bps=100.0, delay_dial_bars=5.0,
                parameter_dial_steps=1.0, regime_lag_dial_bars=8.0,
                bad_luck_dial_drawdown=0.25)
    base.update(kw)
    return F28Profile(**base)


# ------------------------------------------------------------------ the router

def test_the_first_dial_in_f28_order_wins_not_the_worst_breach():
    """'First' is the spec's dial order, not severity: cost precedes bad_luck
    even when the drawdown breach is proportionally larger."""
    t = Telemetry(strategy_id="S", observed_cost_bps=150.0,
                  observed_drawdown=0.99)
    result = attribute(t, _profile())
    assert result.cause == "cost crossed"
    assert "feasibility grade" in result.route


def test_each_route_matches_the_specs_table():
    cases = [
        (dict(observed_delay_bars=9.0), "delay crossed", "latency review"),
        (dict(observed_parameter_drift_steps=2.0), "parameter crossed",
         "family_conventions"),
        (dict(observed_regime_lag_bars=20.0), "regime_lag crossed",
         "regime_detect health"),
    ]
    for kw, cause, route_fragment in cases:
        result = attribute(Telemetry(strategy_id="S", **kw), _profile())
        assert result.cause == cause
        assert route_fragment in result.route


def test_when_two_causal_dials_are_crossed_the_earlier_in_f28_order_names_the_cause():
    """R-CL-12: "Live failures are attributed to the FIRST dial crossed". F256 / CL-959: every other router test
    crosses ONE causal dial, so the order that resolves "first" (cost, delay, parameter, regime_lag, the spec's
    F28 listing) was pinned by nothing: reversed, every test passed. Each pair, and all four at once."""
    crossed = {"cost": dict(observed_cost_bps=150.0), "delay": dict(observed_delay_bars=9.0),
               "parameter": dict(observed_parameter_drift_steps=2.0),
               "regime_lag": dict(observed_regime_lag_bars=20.0)}
    order = ["cost", "delay", "parameter", "regime_lag"]
    for i, first in enumerate(order):
        for later in order[i + 1:]:
            t = Telemetry(strategy_id="S", **crossed[first], **crossed[later])
            assert attribute(t, _profile()).cause == f"{first} crossed", (first, later)
    every = {k: v for kw in crossed.values() for k, v in kw.items()}
    assert attribute(Telemetry(strategy_id="S", **every), _profile()).cause == "cost crossed"


def test_drawdown_outside_the_envelope_with_nothing_crossed_is_decay_not_luck():
    """The conflation the pipeline check caught on its first run: beyond the
    p95 envelope with no causal dial crossed is FALSIFIED, not unlucky."""
    t = Telemetry(strategy_id="S", observed_drawdown=0.40)
    result = attribute(t, _profile())          # envelope dial is 0.25
    assert result.route == ROUTE_DECAY
    assert "falsified" in result.note


def test_no_dial_crossed_and_score_holding_is_bad_luck_no_action():
    t = Telemetry(strategy_id="S", observed_drawdown=0.10)
    result = attribute(t, _profile())
    assert result.cause == "bad luck only"
    assert "no action" in result.route


def test_none_crossed_but_score_fell_is_genuine_decay():
    t = Telemetry(strategy_id="S", observed_drawdown=0.10,
                  running_score_fell=True)
    result = attribute(t, _profile())
    assert result.route == ROUTE_DECAY
    assert "never edits the recipe" not in result.route  # routes retire, not edit


def test_regime_edge_fade_routes_to_the_edge_map():
    t = Telemetry(strategy_id="S", observed_drawdown=0.10,
                  regime_edge_faded=True)
    assert attribute(t, _profile()).route == ROUTE_REGIME_EDGE


def test_an_unmeasured_dial_is_skipped_with_a_reason_never_crossed():
    """The calibration rows carry None cost dials — unmeasured is not safe
    and not crossed; it is skipped and SAID."""
    t = Telemetry(strategy_id="S", observed_cost_bps=999.0,
                  observed_drawdown=0.10)
    result = attribute(t, _profile(cost_dial_bps=None))
    assert result.cause == "bad luck only"
    assert ("cost", "dial never measured at creation") in result.skipped_dials


def test_an_empty_profile_refuses_rather_than_retiring_on_missing_instruments():
    t = Telemetry(strategy_id="S", running_score_fell=True)
    with pytest.raises(ForwardFeedbackRefused, match="missing instrumentation"):
        attribute(t, F28Profile())


# ------------------------------------------------------------------ the ledger

def test_f25_initialises_at_the_creation_score_with_no_forward_evidence():
    ledger = RunningScoreLedger()
    ledger.initialise(strategy_id="S1", creation_score=0.79,
                      judged_on="2026-08-28", recorded_at="2026-08-28")
    assert ledger.current("S1") == pytest.approx(0.79)


def test_the_forward_path_refuses_while_the_exchange_rates_are_unruled():
    """R-CL-18: both rates are a ruling after first forward data. The pipe
    exists; the tap is governance."""
    ledger = RunningScoreLedger()
    ledger.initialise(strategy_id="S1", creation_score=0.79,
                      judged_on="2026-08-28", recorded_at="2026-08-28")
    with pytest.raises(ForwardFeedbackRefused, match="UNRULED"):
        ledger.update_from_forward(
            strategy_id="S1", new_score=0.7, effective_at="2026-09-01",
            recorded_at="2026-09-01", trade_evidence_ref="paper-batch-1",
            exchange_rate_ruling="")
    assert ledger.current("S1") == pytest.approx(0.79), "the refusal wrote nothing"


def test_the_forward_path_refuses_evidence_free_updates():
    ledger = RunningScoreLedger()
    ledger.initialise(strategy_id="S1", creation_score=0.5,
                      judged_on="2026-08-28", recorded_at="2026-08-28")
    with pytest.raises(ForwardFeedbackRefused, match="manufactured here"):
        ledger.update_from_forward(
            strategy_id="S1", new_score=0.6, effective_at="2026-09-01",
            recorded_at="2026-09-01", trade_evidence_ref="  ",
            exchange_rate_ruling="R-FUTURE-1")


def test_a_ruled_update_lands_and_history_is_kept():
    ledger = RunningScoreLedger()
    ledger.initialise(strategy_id="S1", creation_score=0.5,
                      judged_on="2026-08-28", recorded_at="2026-08-28")
    ledger.update_from_forward(
        strategy_id="S1", new_score=0.42, effective_at="2026-09-01",
        recorded_at="2026-09-01",
        trade_evidence_ref="paper-batch-1/fills.jsonl",
        exchange_rate_ruling="R-CL-99 (hypothetical, for the test)")
    assert ledger.current("S1") == pytest.approx(0.42)
    assert len(ledger.ledger._offers) == 2, "the initial score stays readable"


def test_an_unknown_strategy_has_no_score_rather_than_zero():
    assert RunningScoreLedger().current("NOBODY") is None
