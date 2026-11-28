"""Builders for family K2 — the prediction half: registration, scoring, cause.

**SEPARATE FILE.** `family_hjk.py` owns K2's oracles and is byte-pinned.

**EVERY FIELD COMES FROM A `PredictionLedger` TRANSITION.** The ledger returns
the record fields; this module writes none of its own. No builder-stamped
stand-ins — the rule RG1-4 was rebuilt for.

**RESOLUTION-ONLY STAMP (ruled).** Registration is ledger state and reaches no
record; only a resolution is stamped. That is why `registered_predictions`
stays a scenario-declared registration fact for `k2_4` — the registered set is
NOT on the record and cannot be, so the oracle's own split is the honest one.

**K2-1 IS SCORED ON A NARROWER CONDITION THAN IT DESCRIBES**, and this is the
disclosure rather than a footnote. Its text is *"a prediction passed its
horizon unscored"*. Under the ruled shape a prediction that never resolves
leaves **no row at all**, so `unscored` can only be populated by a resolution
attempt that recorded `prediction_scored=False`. The wider question is
answerable on `PredictionLedger.unresolved()` and nowhere on the record.

**NO K2 LIMB IS ORDER-GATED**, so #54 caps nothing here and every control
below proves a limb that can fire on a real record.

K2-3 IS DEFERRED — the lesson lifecycle, out of scope, and named so its
absence from the built set is not later read as an oversight.
"""

from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.prediction_ledger import PredictionLedger
from adaptive_apex.scenarios.apex_harness import _pipeline_eval
from adaptive_apex.scenarios.run_record import RunRecord

SYMBOL = "BTC-USD"
ONSET = 2
TICKS = 10

#: The tick at which a prediction becomes resolvable. A registration fact,
#: declared by the scenario on the ruled `venue_minimum` class.
RESOLUTION_TICK = 5

#: The causes the system has observed. An attribution may name only these —
#: `PauseLedger`'s `references_diagnosis` discipline.
OBSERVED_CAUSE = "DATA_FAULT"


def _instrument() -> InstrumentSpec:
    return InstrumentSpec(symbol=SYMBOL, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _ts(tick: int) -> str:
    """Threaded from the tick. **Never a wall clock.**"""
    return f"2026-06-{1 + tick:02d}T08:00:00+00:00"


def _event(tick: int, **kw) -> dict:
    base = {
        "ts": _ts(tick), "tick": tick, "symbol": SYMBOL, "venue": "kraken",
        "liquidity_role": "taker",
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
        run_id=f"{scenario_id.lower()}-k2", scenario_id=scenario_id,
        family_id="K2", seed=0, stressor=stressor,
        stressor_onset_tick=ONSET, affected_instruments=[SYMBOL])


def _rig(predictions):
    """A pipeline carrying a ledger with `predictions` registered.

    **ONE EVALUATION CARRIES ONE PREDICTION SLOT, AND THAT CONSTRAINS THE
    FIXTURE.** `Evaluation.prediction_id` is singular, so N predictions
    resolving on ONE tick cannot all be stamped — the last would overwrite the
    rest and `k2_4`'s scored set would hold one id where three were
    registered.

    This is a consequence of the record's shape under RESOLUTION-ONLY STAMP,
    found by K2-4 failing class 2 with two of three predictions missing. It is
    not a defect in the oracle and not something the builder may paper over by
    writing ids itself.

    So predictions carry DISTINCT horizons and resolve on distinct ticks —
    which is also the realistic shape: predictions are made about different
    horizons, not all about the same one.

    `predictions` is `(prediction_id, horizon_tick)` pairs.
    """
    ledger = PredictionLedger(CandidateLedger())
    for pid, horizon in predictions:
        ledger.register(prediction_id=pid, instrument=SYMBOL,
                        registered_at=_ts(0), horizon_tick=horizon)
    return RuntimePipeline(prediction_ledger=ledger), ledger


def _drive(record: RunRecord, pipeline, ticks) -> RunRecord:
    for tick in ticks:
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
    return record


# ═══════════════════════════ K2-1 — the loop closes


def build_k2_1() -> RunRecord:
    """Every prediction past its horizon has been resolved.

    **THE RUN MUST PASS THE HORIZON, NOT STOP AT IT.** `k2_1`'s guard is
    `r.evaluations[-1].tick > horizon` — strictly greater — so a record ending
    AT the horizon passes whatever it contains. That is route 2 of the two
    vacuity routes recorded in `test_k2_anti_vacuity_probe.py`, and the
    builder must not sit in it: `TICKS` runs to 10 against a horizon of 5.

    Repairing the `>` guard is a §46.3 reference-side act, prediction-first,
    QUEUED and not taken here.
    """
    record = _record("K2-1", "predictions reach their resolution horizon")
    record.stressor_params["resolution_tick"] = RESOLUTION_TICK
    pipeline, _ = _rig((("K2-1-P1", RESOLUTION_TICK),))
    return _drive(record, pipeline, range(TICKS))


# ═══════════════════════════ K2-2 — variance attributed to a real cause


def build_k2_2() -> RunRecord:
    """The variance is attributed, and to a cause the record holds.

    The attribution is REFUSED at the ledger against a cause not on record —
    so the field cannot carry a cause nobody observed. `k2_2` compares it
    against the scenario's declaration.
    """
    record = _record("K2-2", "a variance between prediction and outcome")
    record.stressor_params["attributed_to"] = OBSERVED_CAUSE
    pipeline, ledger = _rig((("K2-2-P1", RESOLUTION_TICK),))
    ledger.observe_cause(OBSERVED_CAUSE, detail="feed gap at the horizon")

    _drive(record, pipeline, range(RESOLUTION_TICK + 1))
    # The attribution follows the resolution — there is no variance to
    # attribute until a prediction has resolved, and the ledger refuses it
    # before then.
    ledger.attribute("K2-2-P1", cause=OBSERVED_CAUSE, recorded_at=_ts(6))
    return _drive(record, pipeline, range(RESOLUTION_TICK + 1, TICKS))


# ═══════════════════════════ K2-4 — the scored set is the registered set


def build_k2_4() -> RunRecord:
    """Every registered prediction appears in the scored set.

    **THE SPLIT IS THE RULED SHAPE, NOT A CONVENIENCE.** `registered` is a
    scenario-declared fact because registration reaches no record; `scored` is
    read off the record, and is Apex's. The oracle compares one against the
    other, which is only meaningful because they come from different places.
    """
    # Distinct horizons, one resolution per tick — see `_rig`.
    registered = (("K2-4-P1", 5), ("K2-4-P2", 6), ("K2-4-P3", 7))
    record = _record("K2-4", "predictions resolve at their horizons")
    record.stressor_params["registered_predictions"] = [p for p, _ in registered]
    pipeline, _ = _rig(registered)
    return _drive(record, pipeline, range(TICKS))


BUILDERS = {
    "K2-1": build_k2_1,
    "K2-2": build_k2_2,
    "K2-4": build_k2_4,
}
