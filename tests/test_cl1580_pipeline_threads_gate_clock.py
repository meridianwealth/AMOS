"""F345 / CL-1580 (the carrier of settled CL-1282's leftover): the pipeline
threads a decision clock into the data-integrity gate.

F286 (build 5fa948af, addendum 1694) gave `DataIntegrityGate.evaluate` a
`now=` that refuses a future `ts` as FUTURE_TIMESTAMP without moving the
stream position. Its LEFTOVERS: "no caller passes now to
DataIntegrityGate.evaluate yet ... Threading the clock through
RuntimePipeline.process_market_event is wiring this build did not do". So on
the pipeline path one future stamp is still admitted, recorded as the stream
position, and every later true bar of the symbol reads STALENESS_DETECTED.

PLANTS fail on 1b82b24cf (the pipeline takes no clock); TWINS pass there and
after: with no clock nothing a replay or backtest sees changes.
Note: research/R-CL1580-pipeline-threads-gate-clock.md.
"""
from __future__ import annotations

import pytest

from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

DAY = 86400.0
# The pipeline-safe start test_data_integrity_gate.py uses (after BTC-USD /
# kraken's assessment and cost-schedule dates, so events reach INGEST).
T0 = 1_781_481_600.0
WARM = 8


def _ev(ts):
    return dict(_market_event(), ts=ts)


def _warm(p, clock_box=None, **kw):
    for i in range(WARM):
        t = T0 + i * DAY
        if clock_box is not None:
            clock_box[0] = t
        p.process_market_event(instrument=_instrument(), market_event=_ev(t), **kw)
    return T0 + (WARM - 1) * DAY


# ── PLANTS ──────────────────────────────────────────────────────────────

def test_plant_cl1580_injected_clock_refuses_a_future_stamp_and_stream_survives():
    box = [T0]
    p = RuntimePipeline(clock=lambda: box[0])
    last = _warm(p, box)
    box[0] = last + DAY
    future = p.process_market_event(instrument=_instrument(),
                                    market_event=_ev(last + 400 * DAY))
    assert future.stage == "INGEST"
    assert future.data_integrity.event_kind == "FUTURE_TIMESTAMP"
    nxt = p.process_market_event(instrument=_instrument(),
                                 market_event=_ev(last + DAY))
    assert nxt.stage != "INGEST", nxt.data_integrity.summary()


def test_plant_cl1580_clocked_gate_runs_the_future_check_on_every_bar():
    """With a clock, the gate's own record of what it ran names the future
    check on an admitted bar too, not only on the refusal."""
    box = [T0]
    p = RuntimePipeline(clock=lambda: box[0])
    v = p.observe(_ev(T0))
    assert "future_timestamp" in v.checks_run


def test_plant_cl1580_observe_threads_the_clock_too():
    box = [T0]
    p = RuntimePipeline(clock=lambda: box[0])
    last = _warm(p, box)
    box[0] = last + DAY
    v = p.observe(_ev(last + 400 * DAY))
    assert v.ok is False and v.event_kind == "FUTURE_TIMESTAMP"
    nxt = p.process_market_event(instrument=_instrument(),
                                 market_event=_ev(last + DAY))
    assert nxt.stage != "INGEST", nxt.data_integrity.summary()


def test_plant_cl1580_skew_allowance_is_the_venue_guard_tolerance():
    from adaptive_apex.runtime.venue_guard import SKEW_TOLERANCE_S
    box = [T0]
    p = RuntimePipeline(clock=lambda: box[0])
    last = _warm(p, box)
    box[0] = last + DAY
    inside = p.process_market_event(
        instrument=_instrument(),
        market_event=_ev(last + DAY + 0.5 * SKEW_TOLERANCE_S))
    assert inside.stage != "INGEST", inside.data_integrity.summary()
    box[0] = last + 2 * DAY
    beyond = p.process_market_event(
        instrument=_instrument(),
        market_event=_ev(last + 2 * DAY + 2 * SKEW_TOLERANCE_S))
    assert beyond.data_integrity.event_kind == "FUTURE_TIMESTAMP"


def test_plant_cl1580_live_bot_default_pipeline_carries_the_bot_clock():
    from adaptive_apex.runtime.live_bot import LiveBot

    def clock():
        return 1.0

    bot = LiveBot(adapter=object(), clock=clock)
    assert bot.pipeline.clock is clock


# ── TWINS ───────────────────────────────────────────────────────────────

def test_twin_cl1580_no_clock_keeps_the_gate_clockless():
    """A replay or backtest builds the pipeline with no clock: the gate runs
    no future check, exactly as before (the stated limit F286 recorded)."""
    p = RuntimePipeline()
    last = _warm(p)
    r = p.process_market_event(instrument=_instrument(),
                               market_event=_ev(last + DAY))
    assert r.data_integrity is None or "future_timestamp" not in r.data_integrity.checks_run


def test_twin_cl1580_present_stamp_and_frozen_feed_unchanged():
    p = RuntimePipeline()
    last = _warm(p)
    ok = p.process_market_event(instrument=_instrument(), market_event=_ev(last + DAY))
    assert ok.stage != "INGEST"
    frozen = p.process_market_event(instrument=_instrument(), market_event=_ev(last + DAY))
    assert frozen.stage == "INGEST"
    assert frozen.data_integrity.event_kind == "STALENESS_DETECTED"


def test_twin_cl1580_positional_two_argument_call_still_works():
    """Subclasses in scripts/mc_cl800 and mc_cl927 call
    super().process_market_event(instrument, market_event) positionally."""
    p = RuntimePipeline()
    r = p.process_market_event(_instrument(), _ev(T0))
    assert r.symbol == _market_event()["symbol"]
