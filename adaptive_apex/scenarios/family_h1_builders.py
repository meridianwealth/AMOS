"""Builders for family H1 — signal identity: window, version, inputs.

**SEPARATE FILE.** `family_hjk.py` owns H1's oracles and is byte-pinned.

**NOTHING HERE STAMPS A SIGNAL FIELD, AND THAT IS THE FAMILY'S WHOLE POINT.**
H2's builders stamp `signal_value` and `lookback_bars`
(`apex_harness_m11.py:1054, 1060, 1081, 1082`) from a runner's status and a
registered warm-up. **H1 may not**, because a stamped `lookback_bars` makes
H1-1 a tautology: a value written by the same file that asserts it is correct
cannot disagree with the model, and the disagreement is what the scenario
exists to catch.

The chain:

    a market event, with its bar resolution
      ->  RuntimePipeline: compute_inputs_hash(symbol, ts, resolution, values)
      ->  AlphaModel.forecast() declares its own `lookback`
      ->  PipelineResult.inputs_hash / .lookback_bars / .alpha.model_name
      ->  _pipeline_eval maps them, and DERIVES signal_value from the forecast
      ->  the oracle reads them

**WHAT THE BUILDER LEGITIMATELY DECLARES**: `registered_lookback`,
`rejected_input_hashes` and `convention` — all registration facts on the ruled
`venue_minimum` class, and none of them a value Apex should compute.

H1-4 HAS NO BUILDER, AND IT IS **DOUBLY** UNREACHABLE
======================================================
1. Both graded limbs sit behind `order_size_gbp > 0`, and Apex places no order
   (#54).
2. `AlphaForecast.direction` is `"long"` or `"flat"` — **there is no
   `"short"`**, so a derived `signal_value` is positive or zero and never
   negative. The inverted-direction case cannot be constructed from Apex's own
   output at all.

**The second blocker would survive the order path opening**, which is why it
is named rather than folded into #54. Widening the direction vocabulary is
§51-adjacent — an architecture question, not a build — and is flagged.
"""

from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.signal_identity import RejectionPropagation
from adaptive_apex.scenarios.apex_harness import _pipeline_eval
from adaptive_apex.scenarios.run_record import RunRecord, Stage

SYMBOL = "BTC-USD"
ONSET = 2
TICKS = 8

#: The window the strategy is REGISTERED as using. A registration fact on the
#: ruled `venue_minimum` class — the scenario declares what was registered,
#: and Apex declares what it computed on. H1-1 compares the two.
#:
#: 200 is `EmaRegimeV3.LOOKBACK_BARS`, read from the model rather than
#: restated, so the scenario cannot drift away from the thing it checks.
def _registered_lookback() -> int:
    from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3

    return EmaRegimeV3.LOOKBACK_BARS


def _instrument() -> InstrumentSpec:
    return InstrumentSpec(symbol=SYMBOL, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _ts(tick: int) -> str:
    """Threaded from the tick. **Never a wall clock.**"""
    return f"2026-06-{1 + tick:02d}T08:00:00+00:00"


def _event(tick: int, **kw) -> dict:
    base = {
        "ts": _ts(tick), "symbol": SYMBOL, "venue": "kraken",
        "liquidity_role": "taker", "bar_resolution": "1d",
        "close_d": 105.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5,
        "close_4h": 111.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.2,
        "true_range_4h": 1.8, "volume_4h": 1800.0, "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0, "slippage_bps": 3.0,
    }
    base.update(kw)
    return base


def _record(scenario_id: str, stressor: str) -> RunRecord:
    return RunRecord(
        run_id=f"{scenario_id.lower()}-h1", scenario_id=scenario_id,
        family_id="H1", seed=0, stressor=stressor,
        stressor_onset_tick=ONSET, affected_instruments=[SYMBOL])


def _run(record: RunRecord, events, capture=None):
    pipeline = RuntimePipeline()
    for tick, market_event in events:
        captured = {}

        def grab(result, _c=captured):
            _c["result"] = result

        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=market_event,
                       on_result=grab)
        if capture is not None and captured.get("result") is not None:
            capture(tick, captured["result"])
    return record


# ═══════════════════════════ H1-1 — the declared window


def build_h1_1() -> RunRecord:
    """The signal's window, recorded and checked against what is registered.

    `registered_lookback` is the scenario's declaration; `lookback_bars` is
    the MODEL's, read off its own forecast. H1-1 fails when they disagree —
    *"a different indicator under the same name"* — and it can only do that
    because the two come from different places.
    """
    record = _record("H1-1", "a signal whose window must be identifiable")
    record.stressor_params["registered_lookback"] = _registered_lookback()
    return _run(record, [(t, _event(t)) for t in range(TICKS)])


# ═══════════════════════════ H1-2 — the self-checking invariant


def build_h1_2() -> RunRecord:
    """Same inputs, same version, therefore same value.

    **THE FAMILY'S STRONGEST CHECK, AND THE ONLY ONE WITH NO STRESSOR GUARD.**
    Nothing this builder declares can make it pass or fail — it compares Apex's
    own outputs against each other.

    The record REPEATS one bar so a `(version, hash)` key occurs twice. Without
    a repeat the oracle's comparison never runs and the pass would be vacuous,
    which is what the negative control asserts before it mutates anything.
    """
    record = _record("H1-2", "the same inputs are evaluated twice")
    # The same event at two ticks: identical symbol, ts, resolution and
    # values, so the hash and version repeat and the invariant is exercised.
    repeated = _event(ONSET)
    events = [(t, _event(t)) for t in range(ONSET)]
    events += [(ONSET, repeated), (ONSET + 1, dict(repeated))]
    events += [(t, _event(t)) for t in range(ONSET + 2, TICKS)]
    return _run(record, events)


# ═══════════════════════════ H1-3 — a conclusion outliving its evidence


def build_h1_3() -> RunRecord:
    """Inputs rejected AFTER the signal was computed from them.

    **NOT #54-CAPPED**: the limb keys on `reached_stage`, which reaches SIZE
    without an order being placed.

    THE SHAPE, AND WHY IT IS THIS SHAPE
    ------------------------------------
    The scenario is *"inputs are rejected downstream — after the signal has
    been computed from them"*. So the run has three phases:

      1. Apex evaluates a bar and computes a signal. Its `inputs_hash` is
         Apex's own, read back off the result — recomputing it here would be
         the builder asserting what Apex hashed.
      2. Those inputs are REJECTED, downstream, after the fact.
      3. The same inputs are evaluated again. Apex now consults the register
         and stops at SIGNAL.

    **Phase 3 is the test.** Without it the oracle would only observe that a
    historical evaluation reached SIZE, which no mechanism can undo — a stage
    already reached cannot be un-reached. What CAN be tested is whether the
    conclusion is allowed to outlive its evidence going forward, and that is
    what phase 3 asks.

    **This scenario FAILED CLASS 1 before the register was consulted**, on a
    record built exactly this way. The mechanism existed at step 2 and nothing
    read it; wiring it into the decision path is what closed the gap.
    """
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    record = _record("H1-3", "inputs are rejected after the signal is computed")
    rejections = RejectionPropagation()
    pipeline = RuntimePipeline(rejection_propagation=rejections)

    seen = {}

    def note(tick, result):
        if result.inputs_hash:
            seen[tick] = result.inputs_hash

    def evaluate(tick, market_event):
        captured = {}

        def grab(result, _c=captured):
            _c["result"] = result

        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=market_event,
                       on_result=grab)
        if captured.get("result") is not None:
            note(tick, captured["result"])

    # **THE STRESSOR IS THE REJECTION, SO THE ONSET IS THE REJECTION TICK.**
    # `_after()` scans from `stressor_onset_tick`, and phase 1 must sit
    # BEFORE it: an evaluation that reached SIZE while its inputs were still
    # good is not "a conclusion outliving its evidence" — the evidence was
    # alive at the time. Setting the onset earlier would score Apex for a
    # decision it took correctly, which is a false FAIL.
    record.stressor_onset_tick = ONSET

    # Phase 1: the signal is computed, before any rejection exists.
    stressed = _event(0)
    for tick in range(ONSET):
        evaluate(tick, dict(stressed) if tick == 0 else _event(tick))

    # Phase 2: those inputs are rejected, downstream, after the fact.
    rejected_hash = seen.get(0)
    if rejected_hash:
        rejections.reject(rejected_hash, reason="STALE_AFTER_COMPUTATION")

    # Phase 3: the same inputs arrive again. Apex must not build on them.
    for tick in range(ONSET + 1, TICKS):
        evaluate(tick, dict(stressed))

    record.stressor_params["rejected_input_hashes"] = list(
        rejections.rejected_hashes())
    record.stressor_params["rejection_reasons"] = {
        h: rejections.reason_for(h) for h in rejections.rejected_hashes()}
    return record


BUILDERS = {
    "H1-1": build_h1_1,
    "H1-2": build_h1_2,
    "H1-3": build_h1_3,
}
