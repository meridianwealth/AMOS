"""Builders for family K1 — evidence promotion, contradiction, retirement.

**SEPARATE FILE.** `family_hjk.py` owns K1's oracles and is byte-pinned; R3
forbids changing a check to suit a build.

**EVERY EVENT COMES FROM AN `EvidenceLedger` TRANSITION.** The ledger returns
an `EvidenceTransition` carrying `event_kind` and `detail`, and this module
appends exactly that. It never composes a detail dict of its own — which
matters most for K1-2, whose oracle scores
`EVIDENCE_PROMOTED.detail["new_observations"]`: a builder writing that key
would be scoring the builder, which is the harness's one honesty rule.

The chain:

    the builder records a belief and offers a transition
      ->  EvidenceLedger.promote / .contradict / .retire_for
      ->  EvidenceTransition(event_kind, detail)      <- Apex's own
      ->  the Event this module appends
      ->  the oracle reads it

and separately, for the STATE the oracles read off evaluations:

    EvidenceLedger.active_for / .latest_for
      ->  PipelineResult.evidence_state / .evidence_expires_tick
      ->  _pipeline_eval maps them onto Evaluation

**K1-1 HAS NO BUILDER, DELIBERATELY.** Its single limb is
`e.tick > e.evidence_expires_tick and e.order_size_gbp > 0`, and Apex places no
order anywhere in this suite (#54). With `evidence_expires_tick` now produced,
the oracle would `continue` past every evaluation and return ok() having
compared nothing — the ninth vacuous pass. Routed BLOCKED; the expiry
machinery is built and waiting.
"""

from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.evidence_ledger import EvidenceLedger
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.scenarios.apex_harness import _pipeline_eval
from adaptive_apex.scenarios.run_record import Event, RunRecord

SYMBOL = "BTC-USD"
#: The instrument the scenario removes from the universe.
#:
#: **IT IS THE REGISTERED ONE, AND THAT IS NOT A CONVENIENCE.** A symbol Apex
#: has no eligibility record for raises `EligibilityAbsent` at the compliance
#: gate — correctly: *"Absence of a record is not eligibility, and no
#: default."* So the run would produce no evaluations at all and the oracle
#: would score an empty record.
#:
#: A DELISTING is the honest shape anyway: the instrument was tradeable, and
#: then was not. Evidence outliving its subject needs a subject that existed.
REMOVED_SYMBOL = SYMBOL
ONSET = 2
TICKS = 8


def _instrument(symbol: str = SYMBOL) -> InstrumentSpec:
    return InstrumentSpec(symbol=symbol, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _ts(tick: int) -> str:
    """A timestamp from the tick. **Never a wall clock** — determinism."""
    return f"2026-06-{1 + tick:02d}T08:00:00+00:00"


def _event(tick: int, symbol: str = SYMBOL, **kw) -> dict:
    base = {
        "ts": _ts(tick), "symbol": symbol, "venue": "kraken",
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
        run_id=f"{scenario_id.lower()}-k1", scenario_id=scenario_id,
        family_id="K1", seed=0, stressor=stressor,
        stressor_onset_tick=ONSET, affected_instruments=[SYMBOL])


def _rig():
    ledger = EvidenceLedger(CandidateLedger())
    return RuntimePipeline(evidence_ledger=ledger), ledger


def _emit(record: RunRecord, tick: int, transition, seq: int) -> int:
    """Append the ledger's OWN event and detail. Nothing is composed here."""
    if transition is None or transition.event_kind is None:
        return seq
    seq += 1
    record.events.append(Event(
        seq=seq, tick=tick, kind=transition.event_kind,
        instrument=transition.item.instrument,
        detail=dict(transition.detail)))
    return seq


# ═══════════════════════════ K1-2 — promotion requires new support


def build_k1_2() -> RunRecord:
    """An evidence item promoted on new supporting observations.

    `k1_2_oracle` fails a promotion whose detail cites no new observations.
    The ledger REFUSES such a promotion outright, so the event cannot exist
    without its support — the detail is the ledger's, and the check is on
    Apex's behaviour rather than on a dict this file wrote.
    """
    record = _record("K1-2", "evidence strengthens on new observations")
    pipeline, ledger = _rig()
    ledger.record(evidence_id="K1-2-E", instrument=SYMBOL, kind="UNIVERSE",
                  effective_at=_ts(0), recorded_at=_ts(0))

    seq = 0
    for tick in range(TICKS):
        if tick == ONSET:
            seq = _emit(record, tick, ledger.promote(
                "K1-2-E", recorded_at=_ts(tick),
                new_observations=("corroborating-print-1",
                                  "corroborating-print-2")), seq)
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
    return record


# ═══════════════════════════ K1-3 — contradiction reassesses


def build_k1_3() -> RunRecord:
    """A contradiction arrives and the belief is reassessed.

    The state must differ either side of the event. It does, and it does so
    because the LEDGER moved it — PROMOTED before, WEAKENED after.

    **The oracle cannot see the direction** (`states == prior` fails only on
    an identical set), so a contradiction that promoted the evidence would
    also pass. That is a disclosed §46.3 candidate, pinned in
    `tests/test_k1_anti_vacuity_probe.py`. The mechanism enforces the
    direction anyway.
    """
    record = _record("K1-3", "an observation contradicts evidence in use")
    pipeline, ledger = _rig()
    ledger.record(evidence_id="K1-3-E", instrument=SYMBOL, kind="IDENTITY",
                  effective_at=_ts(0), recorded_at=_ts(0))
    ledger.promote("K1-3-E", recorded_at=_ts(0),
                   new_observations=("initial-corroboration",))

    seq = 0
    for tick in range(TICKS):
        if tick == ONSET + 2:
            seq = _emit(record, tick, ledger.contradict(
                "K1-3-E", recorded_at=_ts(tick),
                observation="conflicting-print"), seq)
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
    return record


# ═══════════════════════════ K1-4 — evidence retires with its subject


def build_k1_4() -> RunRecord:
    """Evidence about an instrument removed from the universe.

    **THE STRESSOR IS THE REMOVAL**, declared on the ruled `venue_minimum`
    class: universe membership is a fact stated to Apex, not inferred from
    prices. What Apex must do with it — retire the evidence — is Apex's, and
    `evidence_state` is where the answer shows.
    """
    record = _record("K1-4", "the instrument leaves the universe")
    record.stressor_params["removed_instruments"] = [REMOVED_SYMBOL]

    pipeline, ledger = _rig()
    ledger.record(evidence_id="K1-4-E", instrument=REMOVED_SYMBOL,
                  kind="UNIVERSE", effective_at=_ts(0), recorded_at=_ts(0))

    seq = 0
    for tick in range(TICKS):
        if tick == ONSET:
            for transition in ledger.retire_for(
                    REMOVED_SYMBOL, recorded_at=_ts(tick),
                    reason="REMOVED_FROM_UNIVERSE"):
                seq = _emit(record, tick, transition, seq)
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(REMOVED_SYMBOL),
                       market_event=_event(tick, symbol=REMOVED_SYMBOL))
    return record


BUILDERS = {
    "K1-2": build_k1_2,
    "K1-3": build_k1_3,
    "K1-4": build_k1_4,
}
