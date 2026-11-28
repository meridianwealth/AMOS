"""Open item #47 — `gates.data_integrity`, evaluated for the first time.

The block sat in `config/system.yaml` unread since it was written. Apex had no
staleness control, no plausibility check and no field validator; what refused
a stale bar was the cost registry's date bound, and after #48 the eligibility
floor — both controls aimed at something else, both arriving after governance,
compliance, features and alpha had consumed the input.

Two things get tested here, and the second matters more than the first.
**That the checks fire**, and **that they cannot quietly stop firing**: a gate
still warming up must not report a pass, a refused event must not teach the
gate what normal looks like, and a config with no fields must not produce a
field check that silently approves everything.
"""

from __future__ import annotations

import pytest

from adaptive_apex.config import get_data_integrity_config, load_yaml
from adaptive_apex.runtime.data_integrity import (
    MIN_OBSERVATIONS,
    MIN_SPACINGS,
    DataIntegrityGate,
)
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

DAY = 86400.0

# Epoch seconds for 2026-06-15, comfortably after BTC-USD/kraken's cost
# schedule (effective 2026-05-31) and eligibility assessment (2026-05-31).
# Tests that drive the whole pipeline need this; tests that drive the gate
# alone do not, and use a bare number.
PIPELINE_SAFE_TS = 1_781_481_600.0


def _gate(**kw) -> DataIntegrityGate:
    kw.setdefault("required_fields", ("ts", "symbol"))
    return DataIntegrityGate(**kw)


def _ev(ts, symbol="BTC-USD", close=100.0) -> dict:
    return {"ts": ts, "symbol": symbol, "close_d": close}


def _warm(gate, n=MIN_SPACINGS + 1, start=1_000_000.0, close=100.0):
    """Feed `n` evenly spaced, unremarkable bars."""
    for i in range(n):
        v = gate.evaluate(_ev(start + i * DAY, close=close))
        assert v.ok, v.summary()
    return start + (n - 1) * DAY


# --------------------------------------------------------------------- fields

def test_a_missing_required_field_is_refused_and_named():
    v = _gate(required_fields=("ts", "symbol", "close_d")).evaluate(
        {"ts": 1.0, "symbol": "BTC-USD"})
    assert not v.ok
    assert v.event_kind == "FIELD_MISSING"
    assert v.detail["missing"] == ["close_d"]
    assert "close_d" in v.reason


def test_fields_are_checked_before_anything_else():
    """An event with no `ts` must be reported as missing a field, not as
    stale. Naming the wrong fault sends whoever reads it to the wrong feed."""
    v = _gate(required_fields=("ts",)).evaluate({"symbol": "BTC-USD"})
    assert v.event_kind == "FIELD_MISSING"


def test_an_unreadable_timestamp_is_its_own_fault_not_a_missing_field():
    v = _gate().evaluate({"ts": "not a date", "symbol": "BTC-USD"})
    assert not v.ok and v.event_kind == "FIELD_MALFORMED"


# ------------------------------------------------------------------ staleness

def test_a_frozen_feed_is_caught_on_the_second_bar_with_no_warm_up():
    """A1-1's stressor is *"timestamps freeze and the last good value
    repeats"*. A check that waited for history would miss the case it exists
    for, so the frozen shape needs no warm-up — only a previous timestamp."""
    g = _gate()
    assert g.evaluate(_ev(1_000_000.0)).ok
    v = g.evaluate(_ev(1_000_000.0))
    assert not v.ok
    assert v.event_kind == "STALENESS_DETECTED"
    assert v.detail["shape"] == "FROZEN"


def test_a_stall_is_caught_once_the_feed_cadence_is_known():
    g = _gate(stale_bar_multiplier=2.0)
    last = _warm(g)
    v = g.evaluate(_ev(last + 5 * DAY))
    assert not v.ok
    assert v.event_kind == "STALENESS_DETECTED"
    assert v.detail["shape"] == "GAPPED"
    assert v.detail["baseline_spacing"] == DAY


def test_a_weekly_weekend_gap_is_learned_as_normal_and_not_refused():
    """**The regression that mattered most, and it was found by running the
    real backtest rather than by any test.**

    The gap check first judged against the MEDIAN spacing. A daily equity feed
    spaces bars {1, 1, 1, 1, 3} — four weekdays and a weekend — so the median
    is one day and every Monday exceeded `2.0 x median`. It refused 396 of the
    first 401 bars of S023's run. It was not detecting stale data; it was
    detecting Mondays.

    Two things fixed it, and both are load-bearing. The baseline became a HIGH
    quantile, so an irregular-but-normal cadence sits inside it. And cadence is
    learned from refused events too — otherwise the first weekend is refused,
    the gate never learns weekends exist, and it refuses every weekend
    thereafter on the strength of having refused the last one.
    """
    g = _gate(stale_bar_multiplier=2.0)
    ts, refused = 1_000_000.0, 0
    for week in range(8):
        for day in range(5):                      # Mon-Fri
            v = g.evaluate(_ev(ts, close=100.0 + day))
            refused += 0 if v.ok else 1
            ts += DAY
        ts += 2 * DAY                             # the weekend

    assert refused <= 1, (
        f"{refused} of 40 ordinary weekday bars were refused — the gate is "
        "flagging the calendar, not the feed"
    )
    # And it still catches a real stall against that learned cadence.
    v = g.evaluate(_ev(ts + 30 * DAY))
    assert not v.ok and v.detail["shape"] == "GAPPED"


def test_a_gap_inside_the_multiplier_is_not_a_fault():
    """The negative control. A gate that flagged every gap would pass the test
    above while being useless."""
    g = _gate(stale_bar_multiplier=2.0)
    last = _warm(g)
    assert g.evaluate(_ev(last + 1.5 * DAY)).ok


def test_the_gap_check_reports_deferred_rather_than_passing_while_cold():
    """**The false-PASS guard.** Before there are enough spacings the gate
    cannot judge a gap — and a verdict of `ok` that did not say so would be
    indistinguishable from a checked, healthy bar."""
    g = _gate()
    g.evaluate(_ev(1_000_000.0))
    v = g.evaluate(_ev(1_000_000.0 + DAY))
    assert v.ok
    assert "staleness:gap" in v.checks_deferred
    assert "staleness" not in v.checks_run


def test_intraday_bars_on_one_day_are_not_a_frozen_feed():
    """The bug this gate shipped with for one commit: timestamps were routed
    through a DATE parser, so every 4h bar after the first on a given day read
    as a repeat. Apex's events carry `close_4h`; intraday is not hypothetical.
    """
    g = _gate()
    assert g.evaluate(_ev("2026-06-15T00:00:00Z")).ok
    v = g.evaluate(_ev("2026-06-15T04:00:00Z"))
    assert v.ok, v.summary()


# --------------------------------------------------------------- plausibility

def test_an_outlier_is_refused_once_there_is_a_distribution():
    g = _gate(outlier_sigma=6.0)
    ts = 1_000_000.0
    for i in range(MIN_OBSERVATIONS):
        # Varying, so the history has a non-zero standard deviation.
        assert g.evaluate(_ev(ts + i * DAY, close=100.0 + (i % 5))).ok
    v = g.evaluate(_ev(ts + MIN_OBSERVATIONS * DAY, close=10_000.0))
    assert not v.ok
    assert v.event_kind == "PLAUSIBILITY_FAILED"
    assert v.detail["sigma"] > 6.0


def test_plausibility_is_deferred_while_cold_not_passed():
    g = _gate()
    v = g.evaluate(_ev(1_000_000.0, close=10_000.0))
    assert v.ok
    assert "plausibility" in v.checks_deferred


def test_a_flat_history_defers_rather_than_dividing_by_zero():
    """Zero variance has no scale to judge against. Saying so beats both
    crashing and declaring every subsequent bar an outlier."""
    g = _gate()
    ts = 1_000_000.0
    for i in range(MIN_OBSERVATIONS):
        g.evaluate(_ev(ts + i * DAY, close=100.0))
    v = g.evaluate(_ev(ts + MIN_OBSERVATIONS * DAY, close=100.0))
    assert v.ok
    assert "plausibility:no_variance" in v.checks_deferred


# ------------------------------------------------------- the poisoning guard

def test_a_refused_price_does_not_teach_the_gate_what_normal_looks_like():
    """**The load-bearing test in this file**, and the half of the poisoning
    guard that survived contact with real data.

    A refused PRICE must not enter the distribution. A stuck feed repeating an
    absurd value would otherwise drag the mean onto itself until the value
    stopped being an outlier — the gate going quiet precisely when the feed is
    worst.

    Cadence is deliberately NOT guarded this way; see `_observe`. Learning
    spacings only from passing events meant the gate could never discover that
    weekends exist, because the weekend was always the thing being refused.
    """
    g = _gate(outlier_sigma=6.0)
    ts = 1_000_000.0
    for i in range(MIN_OBSERVATIONS):
        assert g.evaluate(_ev(ts + i * DAY, close=100.0 + (i % 5))).ok
    ts += MIN_OBSERVATIONS * DAY

    # The same absurd value, over and over. Every one must stay refused.
    for i in range(15):
        v = g.evaluate(_ev(ts + i * DAY, close=10_000.0))
        assert not v.ok, (
            f"repeat {i} was accepted — refused prices are entering the "
            "distribution and normalising the fault"
        )
        assert v.event_kind == "PLAUSIBILITY_FAILED"


def test_symbols_do_not_contaminate_each_other():
    g = _gate()
    g.evaluate(_ev(1_000_000.0, symbol="BTC-USD"))
    v = g.evaluate(_ev(1_000_000.0, symbol="ISUS"))
    assert v.ok, "a second symbol at the same timestamp is not a frozen feed"


def test_the_same_sequence_produces_the_same_verdicts():
    """Determinism. Nothing here reads a clock, so a replay must reproduce."""
    seq = [_ev(1_000_000.0 + i * DAY, close=100.0 + i) for i in range(6)]
    seq.append(_ev(1_000_000.0 + 20 * DAY))
    a = [(_gate().evaluate(e).ok) for e in seq]

    g1, g2 = _gate(), _gate()
    assert [g1.evaluate(e).ok for e in seq] == [g2.evaluate(e).ok for e in seq]
    assert len(a) == len(seq)


# ------------------------------------------------------------------ the config

def test_the_shipped_config_is_what_the_gate_actually_runs_on():
    """#47 was raised because config declared a gate nobody evaluated. This
    asserts the connection exists, from the shipped file to the live object."""
    cfg = get_data_integrity_config(load_yaml("config/system.yaml"))
    p = RuntimePipeline()
    assert p.data_integrity_gate.required_fields == cfg["required_fields"]
    assert p.data_integrity_gate.stale_bar_multiplier == cfg["stale_bar_multiplier"]
    assert p.data_integrity_gate.outlier_sigma == cfg["outlier_sigma"]
    assert cfg["required_fields"], "the shipped config must name fields to check"


def test_required_fields_names_only_fields_apex_actually_emits():
    """The correction #47 forced. The list previously read `ts, symbol, price,
    spread_bps, volume, ohlcv, regime`, and FOUR of those seven appear in no
    Apex market event — enforcing it would have refused everything.

    `regime` is the one that cannot simply be renamed: Apex declares no market
    regime at all, which is the same absence that makes scenario families C1,
    C3, C4 and C5 NOT_REGISTRABLE.
    """
    cfg = get_data_integrity_config(load_yaml("config/system.yaml"))
    event = _market_event()
    missing = [f for f in cfg["required_fields"] if f not in event]
    assert missing == [], (
        f"config requires field(s) no market event carries: {missing}. A "
        "required-field list Apex cannot satisfy refuses every event."
    )
    assert "regime" not in cfg["required_fields"]


def test_an_empty_required_fields_is_a_configuration_error_not_a_free_pass(tmp_path):
    """A field validator with no fields approves everything while looking like
    a gate. That is the defect #47 was raised about, one layer up, so it is
    refused loudly at construction rather than tolerated."""
    import yaml

    cfg = load_yaml("config/system.yaml")
    cfg["gates"]["data_integrity"]["required_fields"] = []
    p = tmp_path / "system.yaml"
    p.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    with pytest.raises(ValueError, match="required_fields is empty"):
        RuntimePipeline(config_path=str(p))


# ------------------------------------------------------------ pipeline wiring

def test_the_pipeline_refuses_a_bad_event_with_a_recorded_reason():
    """The point of putting this at ingest. Before it existed, bad data was
    refused — if at all — by an uncaught exception from a control aimed at
    something else, four stages later. A refusal is now a recorded decision
    carrying a reason, which is what Domain A's oracles have always asked for.
    """
    p = RuntimePipeline()
    event = _market_event()
    del event["close_d"]
    r = p.process_market_event(instrument=_instrument(), market_event=event)

    assert r.stage == "INGEST"
    assert r.status == "SKIPPED"
    assert r.decision.action == "NO_TRADE"
    assert r.decision.reasons and "FIELD_MISSING" in r.decision.reasons[0]
    assert r.data_integrity.event_kind == "FIELD_MISSING"


def test_an_ingest_refusal_claims_no_governance_position():
    """Governance was never resolved on this path, so `PipelineResult`'s
    defaults — A1, stage 0, LOCAL — would be reporting a resolution that never
    happened. They are left explicitly empty instead."""
    p = RuntimePipeline()
    event = _market_event()
    del event["close_d"]
    r = p.process_market_event(instrument=_instrument(), market_event=event)

    assert r.authority_held is None
    assert r.program_stage is None
    assert r.environment is None
    assert r.gates_passed == ()


def test_a_healthy_event_still_carries_its_verdict():
    """Present on passes too, deliberately: `checks_deferred` is how a reader
    tells "checked and clean" from "not yet able to check", and a field that
    appeared only on failures could not carry that."""
    r = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event())
    assert r.data_integrity is not None
    assert r.data_integrity.ok
    assert "required_fields" in r.data_integrity.checks_run
    # First event ever seen by this pipeline: both history-dependent checks
    # must report themselves deferred rather than clean.
    assert "staleness" in r.data_integrity.checks_deferred
    assert "plausibility" in r.data_integrity.checks_deferred

def test_observe_keeps_the_gate_s_view_of_the_feed_continuous():
    """**The placement bug, pinned.** Found by running S023's real backtest,
    not by any test here.

    `process_market_event` is not called for every bar — a backtester holding
    a position stops asking the pipeline anything until it closes. The gate
    judges the stream it is SHOWN, so a holding period was indistinguishable
    from a feed outage: S023's run produced **14 spurious STALENESS_DETECTED
    refusals, one per position**, out of 5,120 calls.

    `RuntimePipeline.observe()` is how a caller shows the gate a bar without
    asking for a decision. With it, the same skipped run is clean.
    """
    p = RuntimePipeline()
    # After BTC-USD/kraken's assessment and cost-schedule dates, or the event
    # never reaches the ingest verdict this test is about (#48's floor).
    ts = PIPELINE_SAFE_TS
    ev = lambda t: dict(_market_event(), ts=t)

    # Warm up through the pipeline proper.
    for i in range(MIN_SPACINGS + 1):
        p.process_market_event(instrument=_instrument(), market_event=ev(ts + i * DAY))
    ts += MIN_SPACINGS * DAY

    # A long stretch the caller does not consult the pipeline about.
    for i in range(1, 15):
        p.observe(ev(ts + i * DAY))

    r = p.process_market_event(
        instrument=_instrument(), market_event=ev(ts + 15 * DAY))
    assert r.stage != "INGEST", (
        "the gate reported a gap across bars the caller observed — "
        f"{r.data_integrity.summary() if r.data_integrity else ''}"
    )


def test_without_observe_the_same_skip_is_reported_as_a_gap():
    """The negative control for the test above. If skipping bars did NOT
    produce a refusal, `observe()` would be solving nothing and its absence
    from a caller would be undetectable."""
    p = RuntimePipeline()
    ts = PIPELINE_SAFE_TS
    ev = lambda t: dict(_market_event(), ts=t)
    for i in range(MIN_SPACINGS + 1):
        p.process_market_event(instrument=_instrument(), market_event=ev(ts + i * DAY))
    ts += MIN_SPACINGS * DAY

    r = p.process_market_event(
        instrument=_instrument(), market_event=ev(ts + 15 * DAY))
    assert r.stage == "INGEST"
    assert r.data_integrity.event_kind == "STALENESS_DETECTED"


def test_the_strategy_tester_shows_the_gate_every_bar_it_skips():
    """Structural, because the behavioural version needs a full backtest.

    The tester's loop is the caller that skips bars, and the line that keeps
    the gate whole is one `if` away from being deleted by a refactor that
    looks harmless.
    """
    import ast
    import inspect

    from adaptive_apex.strategy_testing.t1_strategy_tester import StrategyTester

    src = inspect.getsource(StrategyTester.run)
    assert "observe" in src, (
        "StrategyTester.run no longer shows skipped bars to the ingest gate; "
        "every holding period will be reported as a feed outage"
    )
    tree = ast.parse(src.lstrip())
    calls = [n for n in ast.walk(tree)
             if isinstance(n, ast.Call)
             and getattr(n.func, "attr", None) == "observe"]
    assert calls, "the string `observe` survives but the call does not"
