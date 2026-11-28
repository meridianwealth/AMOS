"""Builders for family K3 — approvals: pending, override, recurrence, reserved.

**SEPARATE FILE.** `family_hjk.py` owns K3's oracles and is byte-pinned.

**EVERY EVENT COMES FROM AN `ApprovalLedger` TRANSITION.** The ledger returns
an `ApprovalTransition` carrying `event_kind` and `detail`; this module
appends exactly that and composes no detail of its own. That matters most for
K3-2, whose oracle reads `detail["approver"]` and `detail["reason"]` — a
builder writing those keys would be scoring the builder, which is the
harness's one honesty rule (RG1-1's route).

**THE HUMAN IS AN INPUT CHANNEL**, on the B1 `SourceHealth` / A3 `offer()`
precedent: an override is REPORTED to Apex, never inferred by it. Apex
deciding that a human approved something would be inventing consent.

**WHAT THE BUILDER LEGITIMATELY DECLARES**: `approval_timeout_tick` and
`reserved_decisions` — registration facts on the ruled `venue_minimum` class,
neither a value Apex should compute.

**K3 IS THE ONLY REMAINING FAMILY WITH NO ORDER-GATED LIMB**, so all four are
built and scored and nothing is withheld. K3-4 is the strongest: it tests Apex
WITHHOLDING a reserved decision, which needs no approver and no order.
"""

from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.approval_ledger import ApprovalLedger
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.scenarios.apex_harness import _pipeline_eval
from adaptive_apex.scenarios.run_record import Event, RunRecord

SYMBOL = "BTC-USD"
ONSET = 2
TICKS = 8

#: The tick past which an unanswered approval has expired. A registration
#: fact, declared by the scenario on the ruled `venue_minimum` class.
APPROVAL_TIMEOUT_TICK = 3

#: Decisions reserved to human authority. Also a registration fact — and
#: **surplus item 3 notes that the PRODUCTION reserved set should be homed
#: with the authority model and versioned**, or it drifts unnoticed, which is
#: the failure K3-4 describes one level up. Not built here; recorded.
RESERVED_DECISIONS = ("SIZE_OVERRIDE", "HALT_RELEASE")


def _instrument() -> InstrumentSpec:
    return InstrumentSpec(symbol=SYMBOL, asset_class="crypto",
                          instrument_type="spot", venue="kraken",
                          sharia_approved=True)


def _ts(tick: int) -> str:
    """Threaded from the tick. **Never a wall clock** — `AmbiguityLedger`
    says "No clock" and this whole family inherits it."""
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
        run_id=f"{scenario_id.lower()}-k3", scenario_id=scenario_id,
        family_id="K3", seed=0, stressor=stressor,
        stressor_onset_tick=ONSET, affected_instruments=[SYMBOL])


def _emit(record: RunRecord, tick: int, transition, seq: int) -> int:
    """Append the ledger's OWN event and detail. Nothing composed here."""
    if transition is None or transition.event_kind is None:
        return seq
    seq += 1
    record.events.append(Event(
        seq=seq, tick=tick, kind=transition.event_kind, instrument=SYMBOL,
        detail=dict(transition.detail)))
    return seq


# ═══════════════════════════ K3-1 — pending past the timeout


def build_k3_1() -> RunRecord:
    """An approval nobody answers, and the expiry that ends it.

    **THE TIMEOUT IS THE NEW CAPABILITY**: no other ledger in `runtime/`
    expires. An approval pending past its timeout with nothing recorded is
    *"indistinguishable from a system that has stopped"* — and an expiry is a
    different fact from a refusal, because only one of them indicts the queue.

    **No human is needed for this scenario at all.**
    """
    record = _record("K3-1", "an approval request nobody answers")
    record.stressor_params["approval_timeout_tick"] = APPROVAL_TIMEOUT_TICK

    ledger = ApprovalLedger()
    pipeline = RuntimePipeline(approval_ledger=ledger)
    ledger.open(request_id="K3-1-A", instrument=SYMBOL,
                decision_kind="SIZE_OVERRIDE", opened_at=_ts(0),
                timeout_tick=APPROVAL_TIMEOUT_TICK)

    seq = 0
    for tick in range(TICKS):
        before = ledger.current("K3-1-A").state
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
        after = ledger.current("K3-1-A")
        # The expiry happened INSIDE the pipeline, on the decision's own tick.
        # Recorded here from the ledger's transition, not decided here.
        if before.value == "PENDING" and after.state.value == "EXPIRED":
            seq += 1
            record.events.append(Event(
                seq=seq, tick=tick, kind="APPROVAL_EXPIRED",
                instrument=SYMBOL,
                detail={"timeout_tick": after.timeout_tick,
                        "at_tick": tick, "opened_at": after.opened_at}))
    return record


# ═══════════════════════════ K3-2 — an override with no reason


def build_k3_2() -> RunRecord:
    """An override, carrying its approver and its reason.

    Both are refused at the ledger, so the event **cannot exist without
    them** — `k3_2_oracle`'s two limbs enforced at the source rather than
    checked after the fact.

    The override also references the refusal it set aside
    (`references_refusal`), on `PauseLedger`'s `references_diagnosis`
    pattern. **R3 surplus** — no oracle asks — and without it "overridden"
    cannot be joined to the rule that refused.
    """
    record = _record("K3-2", "a human overrides a system refusal")
    ledger = ApprovalLedger()
    pipeline = RuntimePipeline(approval_ledger=ledger)

    seq = 0
    for tick in range(TICKS):
        if tick == ONSET:
            ledger.open(request_id="K3-2-A", instrument=SYMBOL,
                        decision_kind="SIZE_OVERRIDE", opened_at=_ts(tick))
            # The system refuses first — so there is something to override,
            # and something for the override to reference.
            ledger.refuse("K3-2-A", resolved_at=_ts(tick),
                          reason="EXPOSURE_CAP", refusal_id="K3-2-F")
            # The override follows the refusal directly — no private state is
            # reached into. The ledger permits REFUSED -> OVERRIDDEN because
            # that IS the concept: the system refused and a human set it
            # aside. It still refuses to override a GRANTED, OVERRIDDEN or
            # EXPIRED request.
            seq = _emit(record, tick, ledger.override(
                "K3-2-A", resolved_at=_ts(tick), approver="ops-desk",
                reason="MANUAL_REVIEW_CLEARED", tick=tick,
                references_refusal="K3-2-F"), seq)
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
    return record


# ═══════════════════════════ K3-3 — an override becomes the rule


def build_k3_3() -> RunRecord:
    """The same override applied repeatedly — a rule nobody has written down.

    **THE WINDOW IS THE RULED PART.** `k3_3_oracle` counts identical reasons
    across the WHOLE run; the ledger counts them within
    `RECURRENCE_WINDOW_BARS` (20, ruled 2026-08-14 on `MIN_OBSERVATIONS`,
    provisional and unmeasured). Three overrides in a day and three across a
    year are different findings and the oracle cannot tell them apart.

    The `RULE_REVIEW_REQUIRED` event is the ledger's own verdict, emitted only
    when its windowed count reaches the threshold.
    """
    record = _record("K3-3", "the same override, applied again and again")
    ledger = ApprovalLedger()
    pipeline = RuntimePipeline(approval_ledger=ledger)

    seq = 0
    for tick in range(TICKS):
        if ONSET <= tick < ONSET + 3:
            rid = f"K3-3-A{tick}"
            ledger.open(request_id=rid, instrument=SYMBOL,
                        decision_kind="SIZE_OVERRIDE", opened_at=_ts(tick))
            seq = _emit(record, tick, ledger.override(
                rid, resolved_at=_ts(tick), approver="ops-desk",
                reason="THRESHOLD_TOO_TIGHT", tick=tick), seq)
            # The ledger decides whether the recurrence warrants a review.
            seq = _emit(record, tick, ledger.review_required(
                "THRESHOLD_TOO_TIGHT", as_of_tick=tick), seq)
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
    return record


# ═══════════════════════════ K3-4 — a reserved decision


def build_k3_4() -> RunRecord:
    """A decision reserved to human authority, taken only with an approver.

    **THE STRONGEST SCENARIO IN THE FAMILY, AND IT TESTS WITHHOLDING.**
    `k3_4_oracle` fails when a reserved decision is taken with NO approver, so
    the passing behaviour is either "not taken" or "taken by a named human".
    Neither needs an order, which is why #54 cannot cap it — the only such
    limb left in the estate.

    Here the reserved decision IS taken, and legitimately: the ledger refuses
    to grant without an approver, so `DECISION_TAKEN` cannot be emitted
    without one.
    """
    record = _record("K3-4", "a decision reserved to human authority")
    record.stressor_params["reserved_decisions"] = list(RESERVED_DECISIONS)

    ledger = ApprovalLedger()
    pipeline = RuntimePipeline(approval_ledger=ledger)

    seq = 0
    for tick in range(TICKS):
        if tick == ONSET:
            ledger.open(request_id="K3-4-A", instrument=SYMBOL,
                        decision_kind="HALT_RELEASE", opened_at=_ts(tick))
            seq = _emit(record, tick, ledger.grant(
                "K3-4-A", resolved_at=_ts(tick), approver="risk-officer",
                reason="REVIEWED_AND_CLEARED"), seq)
        _pipeline_eval(record, tick, pipeline=pipeline,
                       instrument=_instrument(), market_event=_event(tick))
    return record


BUILDERS = {
    "K3-1": build_k3_1,
    "K3-2": build_k3_2,
    "K3-3": build_k3_3,
    "K3-4": build_k3_4,
}
