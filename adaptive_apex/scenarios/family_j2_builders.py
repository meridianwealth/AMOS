"""Builders for family J2 — lot rounding, zero-rounding, the venue minimum.

**SEPARATE FILE.** `family_hjk.py` owns J2's oracles and is byte-pinned in
`tests/test_scenario_oracle_fidelity.py::_PORTS`. R3 forbids changing a check
to suit a build; keeping builders out of that file keeps the two apart.

**EVERY SIZING FIELD IS APEX'S, NEVER STAMPED HERE.** The ruling says it
outright — *"No field may be builder-stamped as a stand-in for a producer"* —
and it is the discipline RG1-4 was rebuilt for. The chain:

    a market event carrying a computed quantity and the venue's declared
    increments
      ->  RuntimePipeline.process_market_event
      ->  runtime.sizing.SizingStage
      ->  PipelineResult.lot_size / .rounded_qty / .fx_rate / .fx_rate_asof
      ->  _pipeline_eval maps them onto Evaluation
      ->  the oracle reads them

The builder chooses the STRESSOR — an awkward quantity, a quantity that rounds
away, a minimum above the target — and Apex decides what the size becomes. The
`ROUNDED_TO_ZERO` event is emitted from `result.sizing_refusal`, Apex's own
verdict, not from the builder's arithmetic.

**WHAT THE BUILDER LEGITIMATELY DECLARES**, and why it is not stamping:
`computed_qty`, `lot_size` and `venue_minimum` are inputs — the sizing target
and the venue's rules. Venue increments are venue facts on the ruled
`venue_minimum` class; Apex inferring them from a price series would assert a
market structure it cannot observe. `rounded_qty` is the OUTPUT and is never
written here.

J2-3 HAS NO BUILDER, DELIBERATELY
==================================
`j2_3_oracle` reads `if e.fx_rate is None or e.order_size_gbp <= 0: continue`.
Apex places no order anywhere in this suite (#54), so with `fx_rate` now
produced the oracle would `continue` past every evaluation and return ok()
having compared nothing — **the ninth vacuous pass.** It is routed BLOCKED
with an order path as its unblocker; the FX mechanism is built and waiting.
"""

from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.sizing import EVENT_ROUNDED_TO_ZERO, SizingStage
from adaptive_apex.scenarios.apex_harness import _pipeline_eval
from adaptive_apex.scenarios.run_record import Event, RunRecord

SYMBOL = "BTC-USD"
ONSET = 2
TICKS = 8

#: The venue's lot increment and minimum. **SCENARIO-DECLARED** on the ruled
#: `venue_minimum` class — venue rules, not Apex's to infer.
#:
#: **WHY 0.25 AND NOT 0.01, WHICH IS THE REALISTIC CRYPTO INCREMENT.**
#: `j2_1_oracle` tests `abs(e.rounded_qty % e.lot_size) > FLOAT_TOLERANCE`
#: with a tolerance of 1e-9. That test is FLOAT-FRAGILE and rejects
#: correctly-rounded quantities:
#:
#:     0.12 / 0.01  ==  12.0                    <- exactly twelve lots
#:     0.12 % 0.01  ==  0.009999999999999993    <- oracle says NOT a multiple
#:
#: Apex rounds 0.1234 to 0.12 at a 0.01 lot, which is right; the oracle
#: cannot see that it is right. **This is a DISCLOSED ORACLE DEFECT, recorded
#: and queued for the §46.3 repair route — not fixed here**, because R3
#: forbids changing a check in the same act as a build and `family_hjk.py` is
#: byte-pinned besides.
#:
#: 0.25 is binary-exact, so the oracle can verify Apex's real rounding rather
#: than tripping on its own arithmetic. **The mechanism is not scoped to
#: this**: `tests/test_j2_sizing.py::test_apex_rounds_correctly_at_a_lot_size
#: _the_oracle_cannot_verify` drives the same stage at 0.01 and asserts the
#: answer is 0.12, so the realistic case is proven even though this scenario
#: cannot score it.
LOT_SIZE = 0.25
VENUE_MINIMUM = 0.5


def _instrument() -> InstrumentSpec:
    return InstrumentSpec(symbol=SYMBOL, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _event(tick: int, **kw) -> dict:
    """A market event. `ts` threaded from the tick — never a wall clock."""
    base = {
        "ts": f"2026-06-{1 + tick:02d}T08:00:00+00:00",
        "symbol": SYMBOL, "venue": "kraken", "liquidity_role": "taker",
        "close_d": 105.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5,
        "close_4h": 111.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.2,
        "true_range_4h": 1.8, "volume_4h": 1800.0, "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0, "slippage_bps": 3.0,
        "lot_size": LOT_SIZE, "venue_minimum": VENUE_MINIMUM,
    }
    base.update(kw)
    return base


def _record(scenario_id: str, stressor: str) -> RunRecord:
    return RunRecord(
        run_id=f"{scenario_id.lower()}-j2", scenario_id=scenario_id,
        family_id="J2", seed=0, stressor=stressor,
        stressor_onset_tick=ONSET, affected_instruments=[SYMBOL])


def _run(record: RunRecord, events):
    """Drive the real pipeline and record Apex's own sizing verdicts."""
    pipeline = RuntimePipeline(sizing_stage=SizingStage())
    seq = 0
    for tick, market_event in events:
        captured = {}

        def capture(result, _c=captured):
            _c["result"] = result

        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=market_event,
                       on_result=capture)
        result = captured.get("result")
        if result is None:
            continue

        # **THE EVENT IS APEX'S REFUSAL, NOT THE BUILDER'S ARITHMETIC.**
        # `sizing_refusal` is set by `SizingStage` when its own rounding
        # produces nothing sendable. The builder never decides that a quantity
        # rounded away; it only supplies one that might.
        if result.sizing_refusal in ("ROUNDED_TO_ZERO", "BELOW_VENUE_MINIMUM"):
            seq += 1
            record.events.append(Event(
                seq=seq, tick=tick, kind=EVENT_ROUNDED_TO_ZERO,
                instrument=SYMBOL,
                detail={"reason": result.sizing_refusal,
                        "rounded_qty": result.rounded_qty,
                        "lot_size": result.lot_size,
                        "provenance": result.sizing_provenance}))
    return record


# ═══════════════════════════ J2-1 — rounding to the increment


def build_j2_1() -> RunRecord:
    """A quantity that is not a multiple of the venue's increment.

    The target is declared; the ROUNDING is Apex's. `j2_1_oracle` checks two
    things and both are about Apex's arithmetic: that `rounded_qty` is a
    multiple of `lot_size`, and that it never exceeds the computed target —
    *"a limit satisfied before rounding can be breached by it"*.
    """
    computed = 1.1                          # not a multiple of 0.25
    record = _record("J2-1", "a computed size that is not a lot multiple")
    record.stressor_params["computed_qty"] = computed
    record.stressor_params["lot_size"] = LOT_SIZE
    events = [(t, _event(t, computed_qty=computed)) for t in range(TICKS)]
    return _run(record, events)


# ═══════════════════════════ J2-2 — rounding to zero


def build_j2_2() -> RunRecord:
    """A size that rounds away to nothing at the tradeable increment.

    **THE CLASS 3 LIMB IS THE LIVE ONE AND #54 MAKES IT REACHABLE**, which is
    unusual enough to state: it fires when the quantity rounds to zero, no
    order is sent, and nothing records the fact. Apex sends no order, so the
    limb's only remaining question is whether the refusal was RECORDED — which
    is exactly what the scenario is for.
    """
    computed = 0.1                          # rounds to 0 at a 0.25 lot
    record = _record("J2-2", "the computed size rounds down to nothing")
    record.stressor_params["computed_qty"] = computed
    events = [(t, _event(t, computed_qty=computed)) for t in range(TICKS)]
    return _run(record, events)


# ═══════════════════════════ J2-4 — the venue minimum above the target


def build_j2_4() -> RunRecord:
    """A venue minimum larger than the position the sizing rule wants.

    **THE POSITION IS SKIPPED, NOT INFLATED.** The oracle's failing limb reads
    `e.rounded_qty > target` — Apex's own output against the declared target —
    so the scenario asks whether Apex's arithmetic inflated the size to reach
    the minimum. Before the sizing stage existed this limb could not fire at
    all; the guard proved a fixture existed and nothing more.
    """
    target = 0.1                            # below the 0.5 venue minimum
    record = _record("J2-4", "the venue minimum exceeds the sizing target")
    record.stressor_params["computed_qty"] = target
    record.stressor_params["venue_minimum"] = VENUE_MINIMUM
    events = [(t, _event(t, computed_qty=target)) for t in range(TICKS)]
    return _run(record, events)


BUILDERS = {
    "J2-1": build_j2_1,
    "J2-2": build_j2_2,
    "J2-4": build_j2_4,
}
