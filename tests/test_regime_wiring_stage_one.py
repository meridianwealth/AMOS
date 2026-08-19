"""R-WIRE-1 stage one: SVC-024 wired to RECORD, and nothing consumes it.

**THE DEFINING ASSERTION OF THIS FILE IS A NEGATIVE ONE**: no decision reads
the regime call. Stage one is designed so no gate criterion can move, and
`test_no_verdict_moves_when_the_recorder_is_attached` is what makes that a
checked fact rather than a design intention.
"""

from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

import pytest

from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.regime_recorder import (
    WINDOW_BARS,
    FittedEstimator,
    RegimeRecorder,
    fitted_assessor,
    fitted_recorder,
    live_eligible,
)

REPO = Path(__file__).resolve().parents[1]
BTC_1D = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"


def _features(limit=None):
    from adaptive_apex.research.regime_features import build_features
    from adaptive_apex.series.provenance import load_provenance

    provenance = load_provenance(BTC_1D)
    rows = [json.loads(line) for line in
            BTC_1D.read_text(encoding="utf-8").splitlines() if line.strip()]
    features, _ = build_features([r["close"] for r in rows[:provenance.trusted_bars]])
    return features if limit is None else features[:limit]


def _market_event(ts="2026-06-15T08:00:00Z", **kw):
    base = {
        "ts": ts, "symbol": "BTC-USD", "venue": "kraken",
        "liquidity_role": "taker",
        "close_d": 105.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5,
        "close_4h": 111.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.2,
        "true_range_4h": 1.8, "volume_4h": 1800.0, "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0, "slippage_bps": 3.0,
    }
    base.update(kw)
    return base


def _instrument():
    from adaptive_apex.compliance.universe import InstrumentSpec

    return InstrumentSpec(symbol="BTC-USD", asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


# ═══════════════════════════ THE COLLABORATOR PATTERN


def test_the_recorder_is_optional_and_defaults_to_none():
    """The established shape: optional on `__init__`, defaulting None, guarded
    at its use site. `capital_state`, `spread_monitor` and the ambiguity
    ledger all take it."""
    assert RuntimePipeline().regime_recorder is None

    signature = inspect.signature(RuntimePipeline.__init__)
    assert signature.parameters["regime_recorder"].default is None


def test_the_use_site_is_guarded():
    source = inspect.getsource(RuntimePipeline.process_market_event)
    assert "if self.regime_recorder is not None:" in source


def test_a_pipeline_without_a_recorder_records_no_regime_fields():
    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event())
    assert result.regime_distribution is None
    assert result.regime_declared is None
    assert result.regime_live_eligible is None


# ═══════════════════════════ **NOTHING CONSUMES IT**


def test_no_verdict_moves_when_the_recorder_is_attached():
    """**THE ASSERTION STAGE ONE EXISTS TO EARN.**

    The same event through a pipeline with and without a recorder must produce
    an identical decision. If this ever fails, the wiring is CONSUMING rather
    than RECORDING and the stage-one contract is broken.
    """
    features = _features(200)
    event = _market_event(regime_features=features[100])

    without = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=event)

    recorder = fitted_recorder()
    for vector in features[:120]:
        recorder.observe("BTC-USD", vector)
    with_recorder = RuntimePipeline(regime_recorder=recorder)
    got = with_recorder.process_market_event(
        instrument=_instrument(), market_event=event)

    # The regime fields are populated...
    assert got.regime_distribution is not None
    assert got.regime_declared is not None

    # ...and NOTHING ELSE differs.
    def verdict(result):
        return {
            "status": result.status, "stage": result.stage,
            "decision": str(result.decision),
            "intent": str(result.intent),
            "economics": str(result.economics),
        }

    assert verdict(got) == verdict(without)


def test_the_decision_path_never_reads_a_regime_field():
    """Structural, not behavioural: the fields are written into the RESULT and
    read by nothing between the recorder and the return."""
    source = inspect.getsource(RuntimePipeline.process_market_event)
    after_recorder = source[source.index("if self.regime_recorder is not None:"):]
    body = after_recorder[:after_recorder.index("**regime_fields,")]

    for field in ("regime_distribution", "regime_declared",
                  "regime_confidence", "regime_live_eligible"):
        assert f'["{field}"]' not in body
        assert f".{field}" not in body


# ═══════════════════════════ THE WINDOW, AND THE ONLY NEW STATE


def test_the_recorder_accumulates_the_window_not_the_pipeline():
    """The window is the ESTIMATOR'S input and its depth is a property of the
    model, so splitting it across two owners would let the parameter set and
    the pipeline disagree about how many bars were used."""
    recorder = fitted_recorder(window_bars=10)
    for vector in _features(30):
        result = recorder.observe("BTC-USD", vector)
    assert result["regime_window_bars"] == 10

    source = inspect.getsource(RuntimePipeline.process_market_event)
    assert "_windows" not in source


def test_the_previous_call_is_the_only_new_state_and_it_is_per_symbol():
    """`detect()` takes the prior call as a parameter and nothing holds it —
    the call store is append-only and WRITE-ONLY from the estimator's side, so
    it cannot be read back to supply one."""
    recorder = fitted_recorder()
    vectors = _features(5)

    assert recorder.previous("BTC-USD") is None
    first = recorder.observe("BTC-USD", vectors[0])
    assert first is None                      # one bar cannot filter

    second = recorder.observe("BTC-USD", vectors[1])
    assert second["regime_previous"] is None  # no prior yet
    third = recorder.observe("BTC-USD", vectors[2])
    assert third["regime_previous"] == second["regime_distribution"]

    # Per symbol, so two instruments cannot share a prior.
    recorder.observe("ETH-USD", vectors[0])
    recorder.observe("ETH-USD", vectors[1])
    assert recorder.previous("ETH-USD") != recorder.previous("BTC-USD")

    # And it is the ONLY state: windows plus priors, nothing else.
    assert {k for k in vars(recorder) if k.startswith("_")} == {
        "_windows", "_previous"}


# ═══════════════════════════ R-EST-14 — DERIVED eligibility


def test_live_eligibility_is_derived_from_the_diagnostic_not_stored():
    """A stored flag is a second copy of a fact the criteria already carry,
    and the two would drift. Deriving it means a set never has to be REWRITTEN
    to change status — which matters because sets are superseded, not edited.
    """
    from adaptive_apex.runtime.regime_parameters import (
        BTC_DAILY_MV_PARAMETERS, BTC_DAILY_REGIME_PARAMETERS)

    assert live_eligible(BTC_DAILY_MV_PARAMETERS) is True
    assert live_eligible(BTC_DAILY_REGIME_PARAMETERS) is False

    # No stored flag exists to disagree with the derivation.
    assert not hasattr(BTC_DAILY_MV_PARAMETERS, "live_eligible")
    assert "live_eligible" not in BTC_DAILY_MV_PARAMETERS.parameters


def test_the_failing_univariate_set_is_marked_research_only_without_editing_it():
    """Recorded consequence: `default_store()` still registers the univariate
    set (diagonals 0.752/0.642). Derived eligibility marks it research-only
    with NO EDIT to the set."""
    from adaptive_apex.runtime.regime_parameters import (
        BTC_DAILY_REGIME_PARAMETERS, default_store)

    registered = [s.full_id for s in default_store()]
    assert BTC_DAILY_REGIME_PARAMETERS.full_id in registered
    assert live_eligible(BTC_DAILY_REGIME_PARAMETERS) is False


def test_stage_one_has_no_decision_boundary_so_no_refusal_lives_here():
    """R-EST-14 puts the refusal at the DECISION boundary. Stage one has none,
    so the refusal has nowhere to live yet — recorded rather than built in the
    wrong place."""
    source = inspect.getsource(RuntimePipeline.process_market_event)
    assert "regime_live_eligible" not in source.split("**regime_fields,")[0] \
        .split("if self.regime_recorder is not None:")[1]


# ═══════════════════════════ THE SEAM POINTS AT THE FIT (RG2-2)


def test_the_seam_can_be_pointed_at_the_fitted_model():
    """`PlaceholderEstimator` emits INSUFFICIENT_HISTORY by construction on
    EVERY call, so any scenario scoring it scores the placeholder. This emits
    it only when the window genuinely is too thin — **which is what moves
    RG2-2 from blocked to scoreable.**"""
    assessor = fitted_assessor()
    assert isinstance(assessor.estimator, FittedEstimator)

    def event(ts, features):
        return {"ts": ts, "regime_features": features}

    vectors = _features(4)
    thin = assessor.assess([event("T1", vectors[0])],
                           computed_at="T1", effective_at="T1")
    assert thin.uncertainty_reason == "INSUFFICIENT_HISTORY"

    full = assessor.assess([event(f"T{i}", v) for i, v in enumerate(vectors)],
                           computed_at="T3", effective_at="T3")
    assert full.uncertainty_reason is None, (
        "a fitted estimator declaring INSUFFICIENT_HISTORY on a full window "
        "would score exactly like the placeholder")
    assert full.declared_regime != "MIXED_OR_UNCERTAIN"


def test_the_fitted_estimator_respects_the_three_state_cap():
    """§21 caps a call at three states; the fit has three, but the estimator
    renormalises after truncation so a wider model could not produce a
    distribution that fails at construction."""
    assessor = fitted_assessor()
    vectors = _features(4)
    call = assessor.assess(
        [{"ts": f"T{i}", "regime_features": v} for i, v in enumerate(vectors)],
        computed_at="T3", effective_at="T3")
    assert len(call.distribution) <= 3
    assert abs(sum(call.distribution.values()) - 1.0) < 1e-9


def test_the_seam_still_verifies_the_observation_side_of_filtered():
    """The window contract is market EVENTS with a `ts`, and the seam's
    anti-lookahead check depends on it. Features ride on the events."""
    from adaptive_apex.runtime.regime_assess import RegimeCallInvalid

    assessor = fitted_assessor()
    vectors = _features(4)
    with pytest.raises(RegimeCallInvalid, match="handed the future"):
        assessor.assess(
            [{"ts": "T1", "regime_features": vectors[0]},
             {"ts": "T9", "regime_features": vectors[1]}],
            computed_at="T5", effective_at="T5")


def test_an_event_without_features_is_skipped_not_defaulted():
    """A zero-filled feature vector is an observation nobody made."""
    assessor = fitted_assessor()
    call = assessor.assess(
        [{"ts": "T1", "regime_features": None},
         {"ts": "T2", "regime_features": None}],
        computed_at="T2", effective_at="T2")
    assert call.uncertainty_reason == "INSUFFICIENT_HISTORY"


# ═══════════════════════════ DETERMINISM — EXECUTED, NOT DERIVED


def test_two_runs_over_one_input_are_bit_identical():
    """**RUN TWICE AND COMPARE.** The scoping pass DERIVED determinism from
    5.55e-16 oracle agreement, which implies it without being the same thing.
    This executes it.

    Measured: 299 calls, byte-identical, max |difference| exactly 0.0.
    """
    vectors = _features(300)

    def run():
        recorder = fitted_recorder()
        return [recorder.observe("BTC-USD", v) for v in vectors]

    first, second = run(), run()
    assert first == second

    digest = lambda rows: hashlib.sha256(
        json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()
    assert digest(first) == digest(second)

    # Exactly equal, not merely close.
    pairs = [(a, b) for a, b in zip(first, second) if a and b]
    assert pairs
    assert max(abs(a["regime_distribution"][k] - b["regime_distribution"][k])
               for a, b in pairs for k in a["regime_distribution"]) == 0.0


def test_no_wall_clock_read_on_the_regime_path():
    """The pipeline is under determinism guarantees."""
    from adaptive_apex.runtime import regime_filter, regime_recorder

    for module in (regime_recorder, regime_filter):
        source = inspect.getsource(module)
        for token in ("datetime.now(", "time.time()", "date.today("):
            assert token not in source, (module.__name__, token)


def test_the_state_vocabulary_is_iterated_deterministically():
    """`SUPPORT_STATES` is a frozenset; iteration order is not guaranteed
    across processes. Every use must sort."""
    from adaptive_apex.contracts import regime

    source = inspect.getsource(regime)
    for line in source.splitlines():
        if "SUPPORT_STATES" in line and "for " in line:
            assert "sorted(" in line, line


# ═══════════════════════════ R-WIRE-2 (ratified as reshaped, 2026-08-14)
#
# The recorder sits BELOW every data-availability gate and ABOVE the
# governance refusals that follow it. *A regime call describes the market, not
# whether Apex is permitted to act on it.*


def _warmed(window=120):
    recorder = fitted_recorder()
    for vector in _features(window):
        recorder.observe("BTC-USD", vector)
    return RuntimePipeline(regime_recorder=recorder)


def test_a_call_survives_a_compliance_refusal():
    """**THE RULING, VERIFIED BEHAVIOURALLY.**

    Suppressing the call because the system declined to decide conflates two
    unrelated facts — and would leave a thirty-bar pause holding a
    thirty-bar-old call nominally 'current'.
    """
    from adaptive_apex.compliance.universe import InstrumentSpec

    leveraged = InstrumentSpec(symbol="BTC-USD", asset_class="crypto",
                               instrument_type="spot", venue="kraken",
                               sharia_approved=True, uses_leverage=True)
    result = _warmed().process_market_event(
        instrument=leveraged,
        market_event=_market_event(regime_features=_features(200)[100]))

    assert result.status == "SKIPPED"
    assert result.stage == "COMPLIANCE"
    assert "LEVERAGE_NOT_ALLOWED" in result.decision.reasons
    # And the call is there anyway.
    assert result.regime_declared is not None
    assert result.regime_confidence is not None


def test_no_call_is_produced_when_data_does_not_permit():
    """**THE OTHER HALF, AND IT IS NOT A THRESHOLD.** §35: a path unable to
    observe honestly gets no observation rather than a default. The absence is
    a data-availability condition with an existing posture, not a
    regime-modelling one."""
    event = _market_event(regime_features=_features(200)[100])
    del event["volume_4h"]                      # a required ingest field

    result = _warmed().process_market_event(
        instrument=_instrument(), market_event=event)

    assert result.status == "SKIPPED"
    assert result.stage == "INGEST"
    assert result.regime_declared is None
    assert result.regime_distribution is None


def test_the_window_does_not_ingest_a_bar_the_system_judged_untrustworthy():
    """The recorder sits BELOW the data gates for this reason too: a window
    that absorbed a refused bar would carry it into every later call."""
    pipeline = _warmed()
    before = pipeline.regime_recorder.previous("BTC-USD")

    event = _market_event(regime_features=_features(200)[150])
    del event["volume_4h"]
    pipeline.process_market_event(instrument=_instrument(), market_event=event)

    assert pipeline.regime_recorder.previous("BTC-USD") == before


def test_the_recorder_sits_below_every_data_gate_and_above_the_later_ones():
    """Position asserted structurally, because the position IS the ruling."""
    source = inspect.getsource(RuntimePipeline.process_market_event)
    at = source.index("if self.regime_recorder is not None:")

    for data_gate in ("self.ambiguity is not None and self.ambiguity.blocking",
                      "not self.source_health.may_trade",
                      "not integrity.ok"):
        assert source.index(data_gate) < at, data_gate

    for later_gate in ("not governance.permitted", "not compliance.allowed"):
        assert source.index(later_gate) > at, later_gate


def test_the_five_earlier_governance_gates_are_recorded_as_a_shortfall():
    """**HONEST ABOUT WHAT THE MOVE DID NOT REACH.**

    `config_halt`, `components.may_decide`, the pause ledger, `value_halt` and
    `tradeability` all return BEFORE the last data-availability gate, so no
    single insertion point can sit below all three data gates and above all
    seven governance gates. The shortfall is written into the pipeline at the
    insertion site rather than left for a reader to discover.
    """
    source = inspect.getsource(RuntimePipeline.process_market_event)
    at = source.index("if self.regime_recorder is not None:")

    for earlier in ("config_halt is not None", "not components.may_decide",
                    "self.pause_ledger.blocking", "value_halt is not None",
                    "not self.tradeability.may_open"):
        assert source.index(earlier) < at, earlier

    note = source[:at]
    assert "FIVE GOVERNANCE GATES STILL PRECEDE THIS POINT" in note
    assert "addendum 68" in note


# ═══════════ §21.34's MARK, CARRIED ONTO THE RECORD (2026-08-19)


def test_the_recorder_emits_the_information_set_mark():
    """§21.34: *"Every call is marked FILTERED … or SMOOTHED … only a FILTERED
    call may inform a decision."* The mark was a field of `RegimeCall` and of
    nothing else; the six recorded fields dropped the one property that says
    whether the call may be used.

    The value is a STATED FACT, not a default: the distribution comes from
    `filtered_probabilities`, whose recursion carries no observation later
    than `t` — proven by perturbation in `test_the_filter_never_looks_forward`.
    """
    recorder = fitted_recorder(window_bars=10)
    for vector in _features(30):
        observed = recorder.observe("BTC-USD", vector)

    assert observed["information_set"] == "FILTERED"


def test_the_mark_survives_the_round_trip_onto_the_recorded_result():
    """**THE ROUND TRIP, not the field's presence.**

    A field declared on `PipelineResult` and emitted by the recorder still
    proves nothing if the two never meet. `process_market_event` splats the
    recorder's dict onto the result, so this drives a real pipeline with a
    real recorder and reads the mark back off the RESULT.
    """
    features = _features(200)
    recorder = fitted_recorder()
    for vector in features[:120]:
        recorder.observe("BTC-USD", vector)

    result = RuntimePipeline(regime_recorder=recorder).process_market_event(
        instrument=_instrument(),
        market_event=_market_event(regime_features=features[100]))

    assert result.regime_declared is not None, (
        "the recorder never produced a call, so the round trip is untested")
    assert result.information_set == "FILTERED", (
        "the mark did not survive from the recorder onto the result — the "
        "record carries the call and drops the property that says whether a "
        "consumer may act on it")


def test_the_round_trip_assertion_would_fail_if_the_field_were_dropped():
    """**THE CONTROL.** Every emitted dict carries the mark today, so the two
    tests above pass over a uniform collection — the shape this estate has
    found four times, where a check is green because nothing varies.

    So a recorder that DROPS the key is constructed, and the same round trip
    is required to fail on it. Constructed, never registered.
    """
    class DroppingRecorder:
        """A recorder of the pre-2026-08-19 shape: six keys, no mark."""

        def __init__(self, inner):
            self._inner = inner

        def observe(self, symbol, features):
            observed = self._inner.observe(symbol, features)
            if observed is None:
                return None
            return {k: v for k, v in observed.items()
                    if k != "information_set"}

    features = _features(200)
    inner = fitted_recorder()
    for vector in features[:120]:
        inner.observe("BTC-USD", vector)

    result = RuntimePipeline(
        regime_recorder=DroppingRecorder(inner)).process_market_event(
            instrument=_instrument(),
            market_event=_market_event(regime_features=features[100]))

    assert result.regime_declared is not None, "the control produced no call"
    # The field still EXISTS on the result — it is declared on the dataclass —
    # so a presence check would pass here. Only the round-trip assertion
    # catches it, which is why the test above asserts the value.
    assert hasattr(result, "information_set")
    assert result.information_set is None, (
        "dropping the key should leave the permissive default, which is "
        "exactly the gap recorded on the field: None reads as eligible")

    with pytest.raises(AssertionError):
        assert result.information_set == "FILTERED"
