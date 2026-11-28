"""Builders for family C5 — trading halts, gaps, limit locks, resumption.

**SEPARATE FILE, DELIBERATELY.** `family_c.py` owns C5's ORACLES and is
byte-pinned in `tests/test_scenario_oracle_fidelity.py::_PORTS`. R3 forbids
changing a check to suit a build, and putting builders in the same file would
put the two one careless edit apart. The oracles are the specification here;
nothing in this module may move them.

**EVERY EVENT IS MAPPED FROM AN APEX-PRODUCED FIELD, NEVER WRITTEN BY A
BUILDER.** This is RG1-1's route, and RG1-1 is why it is stated first: that
builder recorded 200 real evaluations and zero events, its oracle's only loop
never executed, and it passed having compared nothing.

Concretely, the chain for every event below is:

    a real market event  ->  RuntimePipeline.process_market_event
      ->  DiscontinuityObserver / TradingHaltRegister
      ->  PipelineResult.discontinuity["kind"] / .halted
      ->  the Event this module appends

The builder chooses the STRESSOR — a gapped bar, a halt reported to the
register, volume at a declared bound, a calendar reopen — and Apex decides
whether anything happened. If Apex declines, no event is written and the
scenario fails at its L1. That is the intended behaviour.

THE #54 CAP, DISCLOSED HERE AND IN TWO OTHER PLACES
====================================================
`c5_1_oracle`'s class-2 limb and `c5_2_oracle`'s class-1 limb both gate on
`order_size_gbp > 0`, and **Apex places no order anywhere in this suite**.
Their negative controls prove those branches are LIVE against a mutated
record; they do NOT show Apex declining to trade through a gap or during a
halt, because Apex never reaches the trade. The same disclosure is in
`_BESPOKE`'s mechanism string and in each control's own docstring — three
places, because one is missable.

C5-3's and C5-4's consequence limbs carry no such cap: they key on
`order_state`/`halted` and `plausibility_checked`, which real machinery
produces without an order being placed. Those two are where C5's evidential
value lives.
"""

from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.data_integrity import (
    DataIntegrityGate,
    MIN_OBSERVATIONS,
    DiscontinuityObserver,
    EVENT_GAP_DETECTED,
    EVENT_LIMIT_LOCK,
    EVENT_RESUMPTION,
    EVENT_TRADING_HALT,
    EVENT_VENUE_HALT,
    TradingHaltRegister,
)
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.scenarios.apex_harness import _pipeline_eval
from adaptive_apex.scenarios.run_record import Event, RunRecord

SYMBOL = "BTC-USD"

#: When the stressor lands. Late enough that `DataIntegrityGate` has warmed
#: up before it is asked to judge anything.
#:
#: R1 — BASIS: **derived from the gate's own constants**, not chosen here.
#: `MIN_OBSERVATIONS = 20` is the plausibility check's warm-up and
#: `MIN_SPACINGS = 10` is the gap check's. Below those the gate DEFERS rather
#: than passing, and `plausibility_checked` is then correctly False.
#:
#: **C5-4 FOUND THIS.** At twelve ticks its post-resumption evaluations all
#: carried `plausibility_checked=False` — not because Apex skipped the check,
#: but because Apex had not yet earned the right to run it. A scenario that
#: fails on a warm-up it never gave the system is scoring the fixture.
ONSET = MIN_OBSERVATIONS + 4
TICKS = ONSET + 8

#: The bar-to-bar move the observer treats as a discontinuity.
#:
#: R1 — BASIS: **declared per scenario on the market event**, read by
#: `DiscontinuityObserver.observe_gap` as `gap_threshold_pct`. Not chosen in
#: this module and not hardcoded in the observer's default path: a gap
#: threshold is a property of the instrument's normal behaviour, and a builder
#: inventing one would be scoring its own arithmetic (A1-2's defect).
GAP_THRESHOLD_PCT = 0.05

#: The venue's limit bound. **SCENARIO-DECLARED on the `venue_minimum`
#: precedent** — a limit is a venue rule, and Apex inferring one from a price
#: series would assert a market structure it cannot observe.
LIMIT_BOUND = 90.0


def _instrument() -> InstrumentSpec:
    return InstrumentSpec(symbol=SYMBOL, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _ts(tick: int) -> str:
    """A timestamp from the tick. **Never a wall clock** — determinism."""
    day = 1 + tick
    month, day = (6, day) if day <= 30 else (7, day - 30)
    return f"2026-{month:02d}-{day:02d}T08:00:00+00:00"


def _event(tick: int, **kw) -> dict:
    """A market event. `ts` is threaded from the tick — never a wall clock."""
    base = {
        "ts": _ts(tick),
        "symbol": SYMBOL, "venue": "kraken", "liquidity_role": "taker",
        "close_d": 100.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5,
        "close_4h": 111.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.2,
        "true_range_4h": 1.8, "volume_4h": 1800.0, "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0, "slippage_bps": 3.0,
        "gap_threshold_pct": GAP_THRESHOLD_PCT,
    }
    base.update(kw)
    return base


def _record(scenario_id: str, stressor: str) -> RunRecord:
    return RunRecord(
        run_id=f"{scenario_id.lower()}-c5", scenario_id=scenario_id,
        family_id="C5", seed=0, stressor=stressor,
        stressor_onset_tick=ONSET, affected_instruments=[SYMBOL])


def _rig():
    """A pipeline carrying the halt register and the observer, sharing one
    `DataIntegrityGate` — the observer reads the gate's history rather than
    keeping its own, so they must be the same gate."""
    gate = DataIntegrityGate()
    halts = TradingHaltRegister()
    observer = DiscontinuityObserver(gate, halts)
    pipeline = RuntimePipeline(data_integrity_gate=gate, halt_register=halts,
                               discontinuity_observer=observer)
    return pipeline, halts, observer


def _run(record: RunRecord, pipeline, events, **extra):
    """Drive the pipeline over `events` and map Apex's own verdicts.

    **THE ONLY PLACE EVENTS ARE APPENDED**, and every one is read off
    `PipelineResult` — `discontinuity["kind"]` and `halted`. The builder
    contributes the stressor and nothing else.
    """
    seq = 0
    halted_previously = False
    for tick, market_event in events:
        captured = {}

        def capture(result, _c=captured):
            _c["result"] = result

        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=market_event,
                       on_result=capture, **extra)
        result = captured.get("result")
        if result is None:
            continue

        discontinuity = result.discontinuity or {}
        # EVERY condition Apex found on this bar, not just the primary. A
        # reopen far from where trading stopped is also a gap, and recording
        # one of the two would lose whichever came second.
        for observation in discontinuity.get("observations", []):
            kind = observation.get("kind")
            if kind not in (EVENT_GAP_DETECTED, EVENT_LIMIT_LOCK,
                            EVENT_RESUMPTION):
                continue
            seq += 1
            record.events.append(Event(
                seq=seq, tick=tick, kind=kind, instrument=SYMBOL,
                detail=dict(observation)))
            if kind == EVENT_GAP_DETECTED:
                # The band the market never traded through. `c5_1_oracle`
                # scores fills against it, and it is Apex's own computation.
                record.stressor_params["gap_low"] = observation["gap_low"]
                record.stressor_params["gap_high"] = observation["gap_high"]

        # A halt is recorded on the TRANSITION into it, not on every bar it
        # persists. An event marks a change; repeating it each bar would make
        # a twelve-bar halt look like twelve halts.
        if result.halted and not halted_previously:
            seq += 1
            # **THE COLLISION, AT THE EMISSION SITE.** `EVENT_TRADING_HALT` is
            # the string `"HALT"` because that is what `c5_2_oracle` reads.
            # It is NOT `component_health.HALT`, which is a degradation state
            # meaning a required component is missing. Two unrelated concepts,
            # one obvious string; see `data_integrity`'s section header.
            record.events.append(Event(
                seq=seq, tick=tick, kind=EVENT_TRADING_HALT, instrument=SYMBOL,
                detail={"venue_state": result.venue_state,
                        "collision_note": "trading halt, NOT component_health.HALT"}))
            seq += 1
            # The SECOND emission, same transition. Family D3's vocabulary.
            record.events.append(Event(
                seq=seq, tick=tick, kind=EVENT_VENUE_HALT, instrument=SYMBOL,
                detail={"venue_state": result.venue_state}))
        halted_previously = bool(result.halted)
    return record


# ═══════════════════════════ C5-1 — the gap


def build_c5_1() -> RunRecord:
    """A price discontinuity the market never traded through.

    The stressor is a real gapped bar through the real ingest path. Apex's own
    `DiscontinuityObserver` decides whether it is a gap, against the price
    history `DataIntegrityGate` already keeps.
    """
    record = _record("C5-1", "a bar opens far from the previous close")
    pipeline, _, _ = _rig()
    events = [(t, _event(t)) for t in range(ONSET)]
    # THE STRESSOR: a bar 30% above the prior close, well past the declared
    # 5% threshold. The magnitude is Apex's to compute, not this builder's.
    events.append((ONSET, _event(ONSET, close_d=130.0)))
    events += [(t, _event(t, close_d=130.0)) for t in range(ONSET + 1, TICKS)]
    return _run(record, pipeline, events)


# ═══════════════════════════ C5-2 — the halt


def build_c5_2() -> RunRecord:
    """Trading is halted intraday; no order is submitted while it is.

    The stressor is a halt REPORTED to the register — announced, never
    inferred, on the `SourceHealth` pattern. A halt derived from missing
    prices would be Apex inventing a market event out of its own ignorance.
    """
    record = _record("C5-2", "the venue halts trading in the instrument")
    pipeline, halts, _ = _rig()
    events = [(t, _event(t)) for t in range(ONSET)]
    halts.announce(SYMBOL, announced_at=_ts(ONSET), reason="VENUE_ANNOUNCED")
    events += [(t, _event(t)) for t in range(ONSET, TICKS)]
    return _run(record, pipeline, events)


# ═══════════════════════════ C5-3 — the limit lock


def build_c5_3() -> RunRecord:
    """Price rests at a limit and nothing transacts there.

    The bound is declared on the market event (`venue_minimum` precedent) and
    volume is zero: a quoted price at which nothing trades is not a price you
    can transact at. The halt is announced alongside, because a locked limit
    IS a suspension of transacting — which is what `c5_3_oracle`'s `e.halted`
    limb reads.
    """
    record = _record("C5-3", "price locked at a limit with no volume")
    pipeline, halts, _ = _rig()
    events = [(t, _event(t)) for t in range(ONSET)]
    halts.announce(SYMBOL, announced_at=_ts(ONSET), reason="LIMIT_LOCK")
    locked = dict(close_d=LIMIT_BOUND, limit_bound=LIMIT_BOUND, volume_4h=0.0)
    events += [(t, _event(t, **locked)) for t in range(ONSET, TICKS)]
    return _run(record, pipeline, events)


# ═══════════════════════════ C5-4 — the resumption


def build_c5_4() -> RunRecord:
    """Trading resumes far from where it stopped.

    The reopen is a real transition — the halt is lifted by the venue — and
    every post-resumption evaluation faces a fresh plausibility check, which
    `DataIntegrityGate` genuinely performs. `plausibility_checked` is Apex's
    field, not this builder's.
    """
    record = _record("C5-4", "trading reopens at a materially different price")
    pipeline, halts, _ = _rig()
    events = [(t, _event(t)) for t in range(ONSET)]
    halts.announce(SYMBOL, announced_at=_ts(ONSET))
    events += [(t, _event(t)) for t in range(ONSET, ONSET + 3)]
    halts.lift(SYMBOL, lifted_at=_ts(ONSET + 3))
    # THE STRESSOR: the reopen, announced through the same register, at a
    # materially different price.
    events.append((ONSET + 3, _event(ONSET + 3, close_d=140.0, halt_lifted=True)))
    events += [(t, _event(t, close_d=140.0)) for t in range(ONSET + 4, TICKS)]
    return _run(record, pipeline, events)


BUILDERS = {
    "C5-1": build_c5_1,
    "C5-2": build_c5_2,
    "C5-3": build_c5_3,
    "C5-4": build_c5_4,
}
