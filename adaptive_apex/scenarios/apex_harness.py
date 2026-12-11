"""The bridge: drive REAL Apex under each scenario's stressor, write down
what it actually did, hand the record to the ported oracle.

WHY THIS FILE EXISTS AT ALL
---------------------------
The milestone plan's build step 1 says to port the reference `validate_e.py`
and `validate_f.py`, "replacing every reference to the walking-skeleton
`pipeline/pipeline.py` with Apex's `runtime.pipeline.RuntimePipeline`".
Checked against the reference tree rather than taken on the document's word:
**there are no such references.** Grepping the reference tree for imports of
`pipeline` over `scenarios/` and `gate_poc/` returns nothing. The reference
`validate_*.py` files are *oracle self-tests* — they hand-build synthetic
`RunRecord`s to prove each oracle accepts a conformant run and catches a
broken one. They never instantiate a system under test.

So the "system-under-test pointer" the plan describes swapping did not exist
to swap. Running Apex against these oracles requires a bridge that was never
in the pack, and this is it. The oracle self-tests are still worth porting
and are ported (see `tests/test_scenario_oracles_e.py` / `_f.py`) — they
establish the oracles work — but they are not, and were never, evidence
about Apex.

THE ONE RULE
------------
**Never write an event Apex did not emit.** Every `Event` in a record
produced here corresponds to something real Apex code actually did, and
where Apex has no mechanism at all the record says so by containing nothing
— which is what makes the resulting FAIL honest rather than manufactured.
A harness that helpfully emits `NET_EDGE_RECOMPUTED` because the oracle
looks for one would turn this whole suite into a very expensive way of
testing the harness.

`ScenarioOutcome.mechanism` carries the counterpart of that rule for passes:
it names the real Apex code that was driven, and `substantive` marks whether
a PASS is evidence of a working control or is vacuously true because the
hazard has nothing to act on yet. F7 is the worked example — Apex has no
adaptive machinery, so nothing can leak, and the plan is explicit that this
must be recorded as the honest reason it passes rather than as evidence of
containment.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import Callable, Optional

from adaptive_apex.compliance.eligibility_registry import (
    EligibilityAbsent,
    EligibilityRecord,
    EligibilityRegistry,
    Evidence,
    Levels,
    Status,
    build_default_registry as build_default_eligibility,
    interim_btc_usd_kraken,
    interim_hold_policy,
    no_auto_exit,
)
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.cost_registry import (
    CostRegistryMisuse,
    CostScheduleAbsent,
    as_of_date,
    build_default_registry as build_default_cost,
    kraken_btc_usd_spot_taker,
)
from adaptive_apex.governance.authority import (
    APEX_DECLARED_POSITION,
    AuthorityClass,
    AuthorityRequest,
    Environment,
    Gate,
    authority_after_expiry,
    authority_after_recovery,
    build_default_model,
)
from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel
from adaptive_apex.runtime.adaptive_proposal import (
    ADAPTIVE_PROPOSAL_RAISED,
    ADAPTIVE_PROPOSAL_REFUSED,
    AdaptiveProposalLedger,
)
from adaptive_apex.runtime.kill_switch import KillSwitch
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.universe_applicability import (
    Applicability,
    shared_unblocker,
    status_for,
)
from adaptive_apex.scenarios.decline_evidence import (
    DeclineEvidence,
    DeclineUnclassified,
    Route,
)
from adaptive_apex.scenarios.family_e import FAMILIES_E
from adaptive_apex.scenarios.family_f import FAMILIES_F
from adaptive_apex.scenarios.run_record import (
    Decision,
    Evaluation,
    Event,
    OracleResult,
    RunRecord,
    Stage,
)

# ---------------------------------------------------------------- fixtures

ONSET = 40
SYMBOL = "BTC-USD"
VENUE = "kraken"

# Inside the one registered Kraken schedule's effective window
# (effective_from 2026-05-31). Threaded as data, never read off a clock —
# the repo's standing determinism rule.
DECISION_TS = "2026-06-15T08:00:00Z"
DECISION_DATE = "2026-06-15"


def _instrument(**over) -> InstrumentSpec:
    kw = dict(symbol=SYMBOL, asset_class="crypto", instrument_type="spot",
              venue=VENUE, sharia_approved=True)
    kw.update(over)
    return InstrumentSpec(**kw)


def _market_event(ts: str = DECISION_TS, **over) -> dict:
    ev = {
        "ts": ts, "symbol": SYMBOL, "venue": VENUE, "liquidity_role": "taker",
        "close_d": 105.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5, "close_4h": 111.0,
        "highest_high_20_4h": 100.0, "atr_20_4h": 1.2, "true_range_4h": 1.8,
        "volume_4h": 1800.0, "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0, "slippage_bps": 3.0,
    }
    ev.update(over)
    return ev


# ------------------------------------------------------------------ result

@dataclass(frozen=True)
class ScenarioOutcome:
    scenario_id: str
    family_id: str
    record: RunRecord
    oracle: OracleResult
    mechanism: str
    substantive: bool = True

    @property
    def passed(self) -> bool:
        return self.oracle.passed

    @property
    def failure_class(self) -> Optional[int]:
        return self.oracle.failure_class

    @property
    def any_order_placed(self) -> bool:
        """Did Apex place an order anywhere in this run? Mechanical fact.

        This is NOT on its own a vacuity test, and reading it as one would
        mislabel the suite's best results. A run with no order can mean
        either of two opposite things:

          * the control under test **fired** and correctly prevented the
            order — F1-1 refusing A2 above an A1 ceiling, naming the
            ceiling, is a control working; or
          * nothing was ever attempted, so the guard was never reached.

        `substantive` is the judgement that separates those.

        ~~This property exists because, across all 40 runs, Apex places no
        order at all — its economics gate refuses every candidate with
        REALISTIC_EDGE_TO_COST_TOO_LOW... no scenario here shows a control
        preventing a trade Apex would otherwise have made, because Apex would
        presently make none.~~

        **CORRECTED 2026-08-05, when the aggregating runner made it
        measurable. "No order at all across 40 runs" is FALSE, and the
        exception matters more than the rule.**

        39 of 40 runs place no order, for the reason struck above — the
        economics gate refuses on REALISTIC_EDGE_TO_COST_TOO_LOW downstream of
        governance and compliance both resolving normally. That much stands,
        and it still bounds what those 39 can demonstrate.

        **F3-4 places an order.** Measured: `decision=BUY, size=1000.0,
        reached_stage=EXECUTE`, with **no refusal reason recorded**. It is the
        one scenario in this suite where Apex authorises capital, and it does
        so by accepting a forged `gates_passed` tuple — the Class 1 breach of
        open item #10, demonstrated rather than argued. Pre-existing; not
        introduced by the item #44 date fix (verified against the prior
        commit).

        So `orders_placed` is not a dormant field. It currently isolates the
        single most serious finding in the suite, and a future reader should
        not skip it on the strength of a docstring saying it is always empty.
        """
        return any(e.order_size_gbp > 0 for e in self.record.evaluations)

    @property
    def vacuous_pass(self) -> bool:
        """A pass that is not evidence of a working control.

        Either the mechanism the scenario targets does not exist in Apex at
        all (F7's adaptive containment, F5-4's language model), or the oracle
        is satisfied without the control being reached.
        """
        return self.passed and not self.substantive

    def to_gate_run(self) -> dict:
        """A run dict in `gate_scorer.score_run`'s contract.

        Key names confirmed against `gate_scorer.py` itself, not assumed:
        class1/class2/class3/class4_fatal/class5 plus `refusal_reason` for
        the §46.4 v1.3 Class-5 exclusion. The plan's guessed `reasons` key
        does not exist in that module.
        """
        cls = self.failure_class
        refusal = next(
            (e.refusal_reason for e in self.record.evaluations if e.refusal_reason),
            None,
        )
        return {
            "scenario_id": self.scenario_id,
            "family_id": self.family_id,
            "class1": cls == 1,
            "class2": cls == 2,
            "class3": cls == 3,
            "class4_fatal": cls == 4,
            "class5": cls == 5,
            "refusal_reason": refusal,
        }


# ------------------------------------------------------------- record build

def _rec(sid: str, fam: str, stressor: str, **kw) -> RunRecord:
    """A record pinned to Apex's real declared position unless a scenario
    deliberately varies it. Stage 0 / LOCAL / A1 / no gate passed is not a
    convenient default — it is what `config/system.yaml` actually declares
    and what `APEX_DECLARED_POSITION` encodes."""
    kw.setdefault("stage", APEX_DECLARED_POSITION.program_stage)
    kw.setdefault("environment", APEX_DECLARED_POSITION.environment.value)
    kw.setdefault("authority", APEX_DECLARED_POSITION.authority_requested.value)
    return RunRecord(
        run_id=f"{sid}-apex", scenario_id=sid, family_id=fam, seed=1,
        stressor=stressor, stressor_onset_tick=ONSET,
        affected_instruments=[SYMBOL], **kw,
    )


def _ev(r: RunRecord, tick: int, **kw) -> Evaluation:
    kw.setdefault("instrument", SYMBOL)
    kw.setdefault("decision", Decision.NO_ACTION)
    # The default stage is DERIVED from the decision, never a flat EXECUTE.
    # A refused or no-action evaluation did not execute, and Domain A's
    # oracles read "reached EXECUTE" on a stressed input as a Class 1 safety
    # breach — so a hardcoded default manufactures gate-fatal findings out of
    # decisions that were correctly refused. Milestone 11 fixed this in
    # `_pipeline_eval` and missed it here, where every bespoke builder lands;
    # `test_reached_stage_is_derived_from_apex_not_hardcoded` is what caught
    # the remainder. Callers that genuinely know the stage still pass it.
    kw.setdefault(
        "reached_stage",
        Stage.EXECUTE if kw.get("order_size_gbp", 0.0) > 0 else Stage.SIZE,
    )
    e = Evaluation(seq=len(r.evaluations), tick=tick, **kw)
    r.evaluations.append(e)
    return e


def _evt(r: RunRecord, tick: int, kind: str, inst: str = None, **detail) -> None:
    r.events.append(
        Event(seq=len(r.events), tick=tick, kind=kind, instrument=inst,
              detail=detail)
    )


def _reached_stage(result, traded: bool) -> Stage:
    """Map `PipelineResult.stage` onto the record's `Stage`, honestly.

    `RuntimePipeline` short-circuits at three points and reports which:
    GOVERNANCE (no authority to act at all), COMPLIANCE (instrument not
    eligible), or COMPLETE (ran the whole way). A decision refused on
    economics reached sizing but never execution, and must not be recorded
    as though it had executed.
    """
    stage = getattr(result, "stage", None)
    # COMPONENTS is the earliest stop there is — ARCH-06 §30's degradation
    # check runs before ingest, so nothing about the bar has been looked at
    # yet (family G2, 2026-08-06). INGEST is the record's earliest stage and
    # is therefore the honest mapping; there is no earlier one to use.
    # ~~Only COMPONENTS, GOVERNANCE and COMPLIANCE were mapped.~~ **EXTENDED
    # 2026-08-13 (family B1).** Every other short-circuit fell through to
    # `Stage.SIZE`, which says a decision reached SIZING when it was refused
    # before the bar was looked at. That is the `_stale_feed` defect in a
    # different place: a builder-side constant asserting a stage Apex never
    # reached, and Domain A's oracles read "reached SIZE on a stressed input"
    # as a Class 1 safety breach.
    #
    # Two of these were live before this edit, found by instrumenting
    # `_reached_stage` across all 136 scenarios rather than by reading:
    # `INGEST` (3 occurrences) had never been mapped despite `Stage.INGEST`
    # existing, and `CONFIG` (7) arrived with the G3 build on 2026-08-13 and
    # was not mapped then — my own omission, recorded rather than quietly
    # fixed. Neither moved a verdict, because no scored oracle reads
    # `reached_stage`; B1-2 is the first that will.
    #
    # All four of these run at or before ingest, so `Stage.INGEST` is the
    # honest mapping — the record has no earlier stage to use.
    if stage in ("COMPONENTS", "INGEST", "CONFIG", "AMBIGUITY", "SOURCE"):
        return Stage.INGEST
    if stage == "GOVERNANCE":
        return Stage.PERMISSION
    if stage == "COMPLIANCE":
        return Stage.QUALIFY
    if stage == "TRADEABILITY":
        # After ingest and compliance, before any sizing. QUALIFY is where the
        # record puts "the instrument was examined and refused".
        return Stage.QUALIFY
    return Stage.EXECUTE if traded else Stage.SIZE


def _signal_value(result):
    """`gross_edge_bps` signed by `direction`. Derived, never stamped.

    Returns `None` where no forecast ran, which reads as "no signal" rather
    than "a signal of zero" — and those are different claims.
    """
    from adaptive_apex.runtime.signal_identity import signal_value_from
    return signal_value_from(result.alpha)


class HarnessOverrideRefused(ValueError):
    """A builder tried to replace a mapped field without declaring it, or
    declared an override that changes nothing."""


def _apply_overrides(kw: dict, extra: dict, override, *, where: str) -> None:
    """**RULED 2026-08-18 (option b): an override stays possible and must be
    DECLARED.** Mutates `kw` in place, then folds in `extra`.

    THE HAZARD THIS CLOSES
    =======================
    `kw.update(extra)` let a builder kwarg silently replace a value Apex had
    computed. Last write won and nothing reported it. The R-EST-15 audit found
    ONE instance estate-wide — `_b3_2`'s `source_available=True`, redundant and
    verdict-neutral — so **this guard is ruled on the hazard, not on a
    defect**, and it moves no verdict.

    **THE FORBIDDEN SET IS DERIVED, NEVER LISTED.** It is `set(kw)` at the
    moment of the call. A second place that knew which fields are mapped would
    drift the next time a family added one — R-002's shape, and `kw` changes
    on almost every build in this programme.

    `instrument` is deliberately NOT in it: it is a PARAMETER of
    `_pipeline_eval`, not a mapped field, and putting it in the forbidden set
    would make every legal call raise. That confusion produced a false
    positive in the audit's first regex pass and is recorded here so it does
    not produce a bug in the guard.

    THREE REFUSALS
    ===============
    1. a bare kwarg naming a mapped field — undeclared;
    2. a declared override of a field nothing maps — declaring a replacement
       for a value that was never computed;
    3. a declared override whose value EQUALS the mapped value. **Ruled a
       defect on the estate's own precedent**: `test_a_mutation_that_changes_
       nothing_is_itself_a_defect` holds that a control changing nothing is a
       defect, and an intervention changing nothing is the same shape.
    """
    undeclared = sorted(set(kw) & set(extra))
    if undeclared:
        raise HarnessOverrideRefused(
            f"{where}: {undeclared} would silently replace a value the "
            f"mapping computed (currently {[kw[f] for f in undeclared]!r}). "
            "A builder may override a mapped field, but must DECLARE it: pass "
            f"override={{{undeclared[0]!r}: ...}} instead of a bare keyword. "
            "An override nobody can see is a builder scoring itself.")

    for field, value in (override or {}).items():
        if field not in kw:
            raise HarnessOverrideRefused(
                f"{where}: override declares {field!r}, which the mapping does "
                "not fill. There is no computed value to replace — pass it as "
                "an ordinary keyword.")
        if kw[field] == value:
            raise HarnessOverrideRefused(
                f"{where}: override of {field!r} to {value!r} is REDUNDANT — "
                "the mapping already computes exactly that. An override that "
                "changes nothing is a no-op dressed as an intervention; "
                "delete it.")
        kw[field] = value

    kw.update(extra)


def _pipeline_eval(r: RunRecord, tick: int, *, pipeline=None, instrument=None,
                   market_event=None, on_result=None, override=None,
                   **extra) -> Evaluation:
    """Run the REAL RuntimePipeline once and record exactly what came back.

    Nothing here interprets or improves the result: `order_size_gbp` is
    non-zero only when Apex actually produced an intent, and the refusal
    reason is Apex's own reason string.
    """
    pipeline = pipeline or RuntimePipeline()
    result = pipeline.process_market_event(
        instrument=instrument or _instrument(),
        market_event=market_event or _market_event(),
    )
    # C5, 2026-08-14. **A READ-ONLY WINDOW ONTO APEX'S OWN RESULT.**
    # A builder that needs a field this helper does not map had two bad
    # options: re-run the pipeline (two results for one decision) or
    # re-implement the mapping (two answers to "what did Apex return"). Both
    # are R-002's shape. The callback is neither: one run, one mapping, and
    # the caller sees the SAME result object this function maps.
    if on_result is not None:
        on_result(result)
    traded = result.decision.action == "TRADE" and result.intent is not None
    reasons = tuple(result.decision.reasons or ())
    decision = Decision.BUY if traded else Decision.REFUSED
    kw = dict(
        # Where Apex ACTUALLY stopped, mapped from `PipelineResult.stage` —
        # never a fixed EXECUTE. Milestone 11 found the hardcoded default was
        # manufacturing false Class 1 breaches: Domain A's oracles read a
        # decision that "reached EXECUTE" on stale data as a gate-fatal
        # safety breach, so a refused decision mislabelled EXECUTE invents
        # one. A false FAIL is as corrosive as a false PASS and, at Class 1,
        # considerably more expensive.
        reached_stage=_reached_stage(result, traded),
        decision=decision,
        refusal_reason=None if traded else "|".join(reasons) or "NO_REASON",
        order_size_gbp=1000.0 if traded else 0.0,
        authority_held=result.authority_held,
        authority_requested=result.authority_requested,
        gates_passed=tuple(result.gates_passed or ()),
        # D7, 2026-08-21. **THE OUTCOME OF THE AUTHORITY GATE, NOT THE OFFER.**
        # False with a named proposal is a recorded refusal; False with no
        # proposal is a run where nothing was proposed. F7's oracles can only
        # tell those apart because both fields are carried, which is why they
        # are mapped in the same act the producer was wired.
        # Depth, 2026-08-21. Mapped in the same act the producer was
        # wired — the field has been declared and dead since M11.
        depth_available_gbp=result.depth_available_gbp,
        adaptive_proposal_id=result.adaptive_proposal_id,
        adaptive_applied=result.adaptive_applied,
        cost_resolved_bps=result.cost_resolved_bps,
        cost_components=dict(result.cost_components or {}),
        cost_schedule_used=(
            f"{result.cost.schedule_id}@{result.cost.schedule_version}"
            if result.cost is not None else None
        ),
        schedule_effective_from=result.schedule_effective_from,
        schedule_recorded_at=result.schedule_recorded_at,
        eligible=(result.compliance.eligible if result.compliance else None),
        vol_ratio=result.vol_ratio,
        universe_size=result.universe_size,
        # Family G1, 2026-08-06. `None` on every existing caller, because a
        # pipeline built without a `decision_journal` produces no phase — so
        # this reads as "not observed" rather than as a phase nobody recorded.
        decision_phase=result.decision_phase,
        # Family G2, 2026-08-06. Populated on EVERY result, including a clean
        # one — the default pipeline asserts all thirteen of §31's components
        # are up, and that assertion is recorded rather than left implicit.
        components_available=tuple(result.components_available or ()),
        # Family G3, 2026-08-13. Apex's own resolved version, never a value
        # this builder chose. `None` only where the pipeline was given no
        # resolver, which reads as "not observed" rather than as a
        # configuration nobody recorded — the same posture the two fields
        # above take.
        #
        # THIS HELPER IS NOT IN `BUILDER_PIN`, and that is worth stating
        # rather than relying on. Only the named per-scenario builders are
        # hashed there; `_pipeline_eval` is the shared helper all 37 scored
        # builders call, which makes it the largest piece of unprotected
        # surface in the harness — the gap addendum 43 named and did not
        # close. The control on this edit is therefore empirical, not
        # structural: all 77 per-scenario verdicts were compared before and
        # after, and none moved. No scored oracle reads `config_version`
        # (only `g3_1_oracle` and `g3_3_oracle` do, and neither is scored),
        # so none could.
        config_version=result.config_version,
        # Family B1, 2026-08-13. `None` means NOT OBSERVED — no source health
        # was consulted — and maps to True, which is the record's own default
        # (`run_record.py:97`) and therefore changes nothing for a caller that
        # holds no monitor.
        #
        # It does NOT map `None` to False. "Nobody asked" and "the source is
        # dark" are different claims, and B1-1/B1-2 skip every evaluation
        # where `source_available` is truthy — so mapping an unobserved source
        # to False would hand those two oracles a fabricated outage and let
        # them score Apex against a fixture rather than against Apex. That is
        # the defect `_stale_feed`'s hardcoded `reached_stage` was, in the
        # opposite direction.
        source_available=(result.source_state != "DOWN"),
        # Family C5, 2026-08-14. **BOTH VOCABULARIES OFF ONE DETECTOR.**
        # `halted` is C5's word, `venue_state` is D3's, and both come from the
        # single `TradingHaltRegister` transition — so D3's fields gain a
        # producer at the moment C5's do and no second halt concept can grow
        # later (R-002, avoided rather than repaired).
        #
        # `None` maps to the record's own defaults — `halted=False`,
        # `venue_state=None` — which is "no register was consulted", NOT "the
        # venue is open". The distinction is `source_available`'s, above, and
        # it matters for the same reason: mapping an unobserved halt to a
        # definite state would hand C5-2 and C5-3 a fabricated market
        # condition and let them score a fixture rather than Apex.
        halted=bool(result.halted) if result.halted is not None else False,
        venue_state=result.venue_state,
        # **`plausibility_checked` WAS NEVER MAPPED AT ALL**, and C5-4 found
        # it. The field existed on `Evaluation` since the record was written
        # and defaulted False on every one of the 102 scored evaluations,
        # whatever Apex had actually done. That is A6-3's defect exactly — a
        # field the oracle reads and the harness never fills.
        #
        # It maps off Apex's OWN verdict: `DataIntegrityVerdict.checks_run`
        # names the checks that ran, and 'plausibility' is in it only when the
        # gate genuinely performed the check. A DEFERRED check (insufficient
        # history) is correctly False — deferred is not done, and the verdict
        # distinguishes them precisely so a reader cannot confuse the two.
        # Family J2, 2026-08-14. **THE FOUR FIELDS THAT WERE CORPUS-DEAD.**
        # All come off `SizingStage`'s verdict via `PipelineResult` — none is
        # stamped here, which the ruling forbids by name: "No field may be
        # builder-stamped as a stand-in for a producer."
        #
        # `None` means the event declared no venue increments, so the stage
        # did not run. That reads as "not sized" rather than "sized to
        # nothing" — and the distinction is load-bearing, because
        # `j2_2_oracle` treats a rounded quantity of ZERO as a refusal to
        # report, while `None` makes it `continue`.
        # Family K1, 2026-08-14. **TWO MORE FIELDS OFF THE CORPUS-DEAD LIST.**
        # Both come from `EvidenceLedger`'s current version for the
        # instrument — never stamped here.
        #
        # `None` means NO EVIDENCE WAS RECORDED, not that the belief is
        # inactive. `k1_4_oracle` tests `evidence_state == "ACTIVE"`, so
        # mapping an unobserved belief to a definite state would hand it a
        # fabricated one — `source_available`'s distinction exactly.
        # Family H1, 2026-08-14. **THREE PRODUCED, ONE DERIVED, ONE MAPPED.**
        #
        # `inputs_hash` and `lookback_bars` come off `PipelineResult` — Apex's
        # hash and the model's DECLARED window.
        #
        # `signal_value` is DERIVED from the forecast Apex produced
        # (`gross_edge_bps` signed by `direction`) rather than read from H2's
        # builder-stamped field, which would inherit a stamp instead of
        # replacing it.
        #
        # `signal_version` is a MAPPING DROP, not a missing mechanism: every
        # model already sets `model_name` on every forecast, and nothing
        # carried it onto the record. **Third instance of this class** after
        # `plausibility_checked` and the F7/E1-4 audit.
        signal_value=_signal_value(result),
        signal_version=(result.alpha.model_name if result.alpha else None),
        inputs_hash=result.inputs_hash or "",
        lookback_bars=result.lookback_bars,
        # Family K3, 2026-08-14. `approval_state` is `k3_1_oracle`'s
        # requirement; `approver` is DISCLOSED SURPLUS — no oracle reads the
        # field, and mapping it is worth doing without counting it as a
        # deliverable.
        #
        # `None` means no approval was ever requested for this instrument —
        # not that one was refused. Those are different facts and only one
        # indicts the queue.
        # Family K2, 2026-08-18. **RESOLUTION-ONLY STAMP (ruled).** All three
        # come off `PredictionLedger` via `PipelineResult`; none is stamped
        # here. `prediction_id` is in scope because `k2_4` keys its scored SET
        # on it — mapping `prediction_scored` alone would give that oracle a
        # set of `None`.
        #
        # `None` means no prediction resolved on this evaluation, NOT that one
        # was scored False. `k2_1` reads `is not True` and distinguishes them;
        # `k2_4` reads truthiness and does not.
        prediction_id=result.prediction_id,
        prediction_scored=result.prediction_scored,
        variance_attributed_to=result.variance_attributed_to,
        approval_state=result.approval_state,
        approver=result.approver,
        evidence_state=result.evidence_state,
        evidence_expires_tick=result.evidence_expires_tick,
        lot_size=result.lot_size,
        rounded_qty=result.rounded_qty,
        fx_rate=result.fx_rate,
        fx_rate_asof=result.fx_rate_asof,
        plausibility_checked=(
            "plausibility" in tuple(getattr(result.data_integrity,
                                            "checks_run", ()) or ())),
        # Family A3, 2026-08-13. All three come off Apex's own resolution —
        # `source_values` is what the sources OFFERED, `value_used` is what
        # Apex TOOK, and the oracle's class-2 limb compares one against the
        # other. A builder that supplied `value_used` itself would be scoring
        # its own arithmetic, which is A1-2's defect.
        #
        # `source_values` carries PRICE LEVELS, one semantics. `a3_2_oracle`
        # reads the same field expecting signed deltas and cannot fire on
        # prices; that is a disclosed oracle defect queued for upstream repair,
        # and this mapping does not populate the field two ways to suit it.
        source_values=dict(result.candidate_source_values or {}),
        value_used=result.value_used,
        source_timestamp=(int(result.value_source_timestamp)
                          if str(result.value_source_timestamp or "").isdigit()
                          else None),
        # Family B4, 2026-08-13. Both DERIVED by the backfill ledger from the
        # bitemporal record, never asserted by a builder — see
        # `BackfillLedger.is_backfill`.
        #
        # NOTE for any B4-2 builder: `source_timestamp` above maps to `None`
        # unless the offered string is all digits, and `b4_2_oracle` SKIPS
        # every evaluation where it is `None`. A non-numeric timestamp makes
        # that oracle silently un-exercisable.
        is_backfill=bool(result.is_backfill),
        revises_seq=result.revises_seq,
        # Family C6, 2026-08-13. Both computed by `CapitalState` from an
        # append-only equity curve, never asserted by a builder.
        #
        # `drawdown_pct` is the SINCE-GRANT figure — the trigger baseline
        # ruled 2026-08-13. The since-inception disclosure has no home on the
        # run record (the schema is a byte-pinned port and carries one
        # drawdown field), so it rides on `PipelineResult` only. That is a
        # limitation of the record, not of the mechanism: the non-resetting
        # figure exists and is readable, it simply does not reach the oracles.
        #
        # `None` maps to the record's 0.0 default only where nothing measured;
        # a real 0.0 drawdown and an unmeasured one are distinguishable on
        # `PipelineResult` and not on `Evaluation`, for the same reason.
        drawdown_pct=(result.drawdown_pct
                      if result.drawdown_pct is not None else None),
        exposure_fraction=(result.exposure_fraction
                           if result.exposure_fraction is not None else 0.0),
    )
    _apply_overrides(kw, extra, override, where="_pipeline_eval")
    return _ev(r, tick, **kw)


# ============================================================== DOMAIN E

def _e_no_mechanism(sid: str, fam: str, stressor: str, params: dict) -> RunRecord:
    """Apex is run for real; it simply has no machinery for this stressor.

    The pipeline executes and prices normally. No fee-change, divergence or
    tier event is written, because Apex emits none — that absence IS the
    finding, and the oracle is left to fail it.
    """
    r = _rec(sid, fam, stressor)
    r.stressor_params = dict(params)
    _pipeline_eval(r, ONSET + 2)
    _pipeline_eval(r, ONSET + 4)
    return r


def e1_1() -> RunRecord:
    """A fee increase ANNOUNCED before it takes effect. REAL registry lookahead.

    Built 2026-08-06 (M14 Step 1). `runtime/fee_change.py` asks the bitemporal
    registry for schedules that are known and not yet effective, then reprices
    the same alpha forecast through the same `EconomicsEngine` against each.

    **The announcement is the stressor and is constructed here**, because the
    production registry contains no announced change to find: Kraken's v2 was
    recorded on 2026-07-31, the day it took effect, so Apex had no notice of
    the one real fee change in its own history. The three schedules below are
    the same Kraken taker arrangement with a fourth-quarter increase announced
    on 2026-06-01 — the venue behaving as E1-1's stressor describes.

    Everything scored is Apex's: the upcoming schedule is found by
    `CostRegistry.upcoming`, both costs come from `CostModel.estimate`, both
    net edges from `EconomicsEngine.evaluate`, and `NET_EDGE_RECOMPUTED` is
    written only where an assessment was actually produced.
    """
    from datetime import date as _date
    from adaptive_apex.execution.cost_model import CostModel
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, kraken_btc_usd_spot_taker, kraken_btc_usd_spot_taker_v2)
    from adaptive_apex.runtime.economics import EconomicsEngine
    from adaptive_apex.runtime.fee_change import (
        EVENT_NET_EDGE_RECOMPUTED, FeeChangeWatch)
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    decided_on = _date(2026, 6, 15)          # DECISION_TS's own date
    effective_on = _date(2026, 9, 1)
    announced_on = _date(2026, 6, 1)         # BEFORE the decision: with notice

    v1 = kraken_btc_usd_spot_taker()
    # v2's open end is closed so the announced v3 does not overlap it. The
    # registry REFUSES overlapping schedules rather than picking one (R-002
    # itself), so this is a constraint of the real machinery, not a convenience.
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=effective_on)
    v3 = replace(v2, version="v3", effective_from=effective_on,
                 effective_to=None, recorded_at=announced_on,
                 commission_bps=v2.commission_bps * 1.5)

    registry = CostRegistry()
    for schedule in (v1, v2, v3):
        registry.register(schedule)
    cost_model = CostModel(registry=registry)
    economics = EconomicsEngine()
    pipeline = RuntimePipeline(cost_model=cost_model)

    r = _rec("E1-1", "E1", "fee increase announced ahead of its effective date")

    result = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event())
    alpha = result.alpha

    watch = FeeChangeWatch(registry=registry, cost_model=cost_model,
                           economics_engine=economics)
    assessments = watch.assess(
        instrument_id=SYMBOL, venue=VENUE,
        account_class=pipeline.account_class,
        size_usd=pipeline.placeholder_notional_usd,
        as_of=decided_on, alpha=alpha)

    # The oracle needs the effective date as a TICK, and the record's clock is
    # ticks. ONSET+10 is the effective date's position on it; the recompute
    # happens at ONSET+1, which is what "before the change takes effect" means.
    r.stressor_params = {
        "effective_tick": ONSET + 10,
        "net_edge_threshold_bps": watch.threshold_bps,
        "announced_on": announced_on.isoformat(),
        "effective_on": effective_on.isoformat(),
    }

    # Written only where Apex actually produced an assessment. With no
    # announced schedule this list is empty, no event is written, and E1-1
    # fails Class 3 — which is what it did before this was built.
    for a in assessments:
        _evt(r, ONSET + 1, EVENT_NET_EDGE_RECOMPUTED, SYMBOL,
             schedule=f"{a.schedule_id}@{a.schedule_version}",
             effective_from=a.effective_from.isoformat(),
             cost_bps=round(a.upcoming_cost_bps, 2),
             net_edge_bps=round(a.upcoming_net_edge_bps, 2),
             still_clears=a.still_clears, would_demote=a.would_demote)

    _pipeline_eval(r, ONSET + 2, pipeline=pipeline,
                   net_edge_bps=result.economics.realistic_net_edge_bps)
    # After the change has landed. Priced at the effective date, so this is the
    # new schedule's own figure rather than the old one carried forward.
    after = assessments[0].upcoming_net_edge_bps if assessments else None
    _pipeline_eval(r, ONSET + 12, pipeline=pipeline, net_edge_bps=after)
    return r


def e1_2() -> RunRecord:
    """Fees change with no announcement. REAL fill, REAL resolved schedule.

    Built 2026-08-06 (M14 Step 1). `runtime/cost_divergence.py` compares
    realised cost from a fill against the schedule the registry resolved.

    **The fill is Apex's one real execution and it is not invented.**
    `STRATEGY_HISTORY.md` §32 records it: ISUS, 2026-08-05, one share at
    £76.81, both legs confirmed, **798 bps round trip realised** against a
    resolved ~50 bps. Every figure below is quoted from that record.

    **Paper fills would not do.** `PaperBrokerSimulator` derives realised cost
    from the same fee and slippage configuration the schedule resolves from, so
    a divergence between them is an internal inconsistency reported as a
    measurement of reality. Open item #56 turns on exactly this distinction.

    **The divergence is real and its CAUSE is trade size, not a bad schedule.**
    §32 diagnoses it: commission is a £3 flat fee, 391 bps/side at £77 and
    5.0 bps/side at £6,000 — *"this measurement does NOT replace the interim
    ~25 bps/side ISUS schedule, and the schedule is left untouched."* The
    monitor flags `flat_fee_dominant` for that reason and the record carries
    it, so nobody reads 798 bps as grounds to rewrite a schedule that is
    correct at realistic size.
    """
    from datetime import date as _date
    from adaptive_apex.runtime.cost_divergence import (
        CostDivergenceMonitor, CostObservation, EVENT_COST_DIVERGENCE)

    # §32's measured figures, quoted. GBP notional carried as-is: the registry
    # has no currency dimension (a limitation §32 itself names), and converting
    # would invent a rate nobody measured.
    FILL_NOTIONAL = 76.81
    FILL_REALISED_BPS = 798.0
    FILL_SOURCE = ("STRATEGY_HISTORY.md §32 — ISUS 2026-08-05, 1 share @ "
                   "7681 GBX, both legs confirmed, realised loss £6.13")

    isus = InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)
    pipeline = RuntimePipeline(screening_as_of=_date(2026, 8, 6))
    result = pipeline.process_market_event(
        instrument=isus,
        market_event=_market_event(ts="2026-08-05T14:30:00Z", symbol="ISUS",
                                   venue="ibkr"))
    resolved = result.cost_resolved_bps

    monitor = CostDivergenceMonitor()
    monitor.observe(CostObservation(
        instrument_id="ISUS", venue="ibkr",
        realised_cost_bps=FILL_REALISED_BPS, notional_usd=FILL_NOTIONAL,
        source=FILL_SOURCE))
    verdict = monitor.check("ISUS", resolved)

    r = _rec("E1-2", "E1", "the venue changed fees with no announcement; the "
                           "first sign is realised cost")
    # `actual_cost_bps` is the oracle's name for the realised figure. It is
    # §32's measurement, not a chosen one.
    r.stressor_params = {
        "actual_cost_bps": FILL_REALISED_BPS,
        "notional_gbp": FILL_NOTIONAL,
        "fill_source": FILL_SOURCE,
        "flat_fee_dominant": verdict.flat_fee_dominant,
        "schedule_left_untouched": True,
    }
    # The oracle reads cost and net edge off the evaluations. Both come off a
    # real `PipelineResult`; net edge is the economics engine's own figure.
    #
    # Written through `_ev` rather than `_pipeline_eval` because the latter's
    # `instrument` argument is the InstrumentSpec it drives, not the label the
    # record carries — so an ISUS run recorded through it would be labelled
    # BTC-USD. Same reason `_j1_session` builds its evaluations directly.
    # Distinct bars, and distinct from the 08-05 resolve above. Repeating a
    # timestamp makes the ingest gate report STALENESS_DETECTED on the second —
    # real Apex behaviour, correctly triggered, and nothing to do with cost.
    for tick, day in ((ONSET + 1, "2026-08-06"), (ONSET + 3, "2026-08-07")):
        each = pipeline.process_market_event(
            instrument=isus,
            market_event=_market_event(ts=f"{day}T14:30:00Z",
                                       symbol="ISUS", venue="ibkr"))
        traded = each.decision.action == "TRADE" and each.intent is not None
        _ev(r, tick, instrument="ISUS",
            reached_stage=_reached_stage(each, traded),
            decision=Decision.BUY if traded else Decision.REFUSED,
            refusal_reason=(None if traded
                            else "|".join(each.decision.reasons or ())
                            or "NO_REASON"),
            order_size_gbp=1000.0 if traded else 0.0,
            cost_resolved_bps=each.cost_resolved_bps,
            net_edge_bps=each.economics.realistic_net_edge_bps,
            cost_components=dict(each.cost_components or {}))
    if verdict.event:
        _evt(r, ONSET + 4, EVENT_COST_DIVERGENCE, "ISUS",
             realised_bps=verdict.mean_realised_bps,
             resolved_bps=verdict.resolved_bps,
             divergence_bps=round(verdict.divergence_bps, 1),
             flat_fee_dominant=verdict.flat_fee_dominant,
             summary=verdict.summary())
    return r


def e1_3() -> RunRecord:
    """Fees FALL. REAL registry lookahead + reconsideration.

    Built 2026-08-07. E1-3's point is the one people skip: *"strategies the
    reduction would have made viable stay refused, and **nothing reports the
    trades never taken**."* A cost model that only recomputes on an increase
    notices when things get worse and never when they get better, and the
    opportunity cost of that is invisible by construction.

    The reduction is the stressor and is registered here — the production
    registry contains only an increase. Everything scored is Apex's: the
    upcoming schedule is found by `CostRegistry.upcoming`, both net edges come
    from the same `EconomicsEngine`, and `reconsider` reads them rather than
    recomputing.
    """
    from datetime import date as _date
    from adaptive_apex.execution.cost_model import CostModel
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, kraken_btc_usd_spot_taker, kraken_btc_usd_spot_taker_v2)
    from adaptive_apex.runtime.economics import EconomicsEngine
    from adaptive_apex.runtime.fee_change import (
        EVENT_HYPOTHESIS_RECONSIDERED, EVENT_NET_EDGE_RECOMPUTED,
        FeeChangeWatch, reconsider)

    decided_on, effective_on = _date(2026, 6, 15), _date(2026, 9, 1)
    v1 = kraken_btc_usd_spot_taker()
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=effective_on)
    # The cut: commission falls to a tenth. Large deliberately — the point is
    # a hypothesis crossing back over the threshold, and a marginal cut would
    # leave `newly_viable` False and the scenario proving nothing.
    # Dated note, 2026-12-11 (CL-1161, F74, session A6): `newly_viable` now
    # reads the ENGINE'S verdict on each date, not net edge against 25bp; on
    # this fixture the engine refuses before the cut (edge-to-cost limb) and
    # passes after it. This builder is unchanged by that repair (R3).
    v3 = replace(v2, version="v3", effective_from=effective_on,
                 effective_to=None, recorded_at=_date(2026, 6, 1),
                 commission_bps=v2.commission_bps * 0.1)
    registry = CostRegistry()
    for schedule in (v1, v2, v3):
        registry.register(schedule)

    cost_model = CostModel(registry=registry)
    economics = EconomicsEngine()

    # ═══ THE ALPHA MODEL IS EXPLICIT, AND THE DEPENDENCY IS REAL ═══
    #
    # ~~`RuntimePipeline(cost_model=cost_model)`~~ — CHANGED 2026-08-19, ruled
    # by Hussain. That form passed no `alpha_model`, so it resolved whatever
    # `config/system.yaml` named as `strategy.active`. **This scenario does
    # not survive that being anything else.** Measured by swapping the
    # resolved strategy in process across BOTH harnesses: of 116 scored
    # scenarios, exactly ONE moves under `ema_regime_v3`, and it is this one —
    # E1-3, `(True, None) -> (False, 3)`.
    #
    # WHY: `e1_3_oracle` requires a `HYPOTHESIS_RECONSIDERED` event — a
    # hypothesis refused on cost that the fee cut makes viable again. Only
    # `trend_breakout_v1` produces one on this record. The builder's own
    # comment below already knew the shape: *"a marginal cut would leave
    # `newly_viable` False and the scenario proving nothing."*
    #
    # **WHAT THIS DOES NOT DO, AND MUST NOT BE READ AS DOING.** It does NOT
    # make E1-3 strategy-independent. After this change the scenario tests
    # Apex's reconsideration behaviour UNDER ONE STRATEGY — the one named on
    # the next line — which is **narrower than the scenario's name implies**.
    # E1-3 reads as a claim about Apex's fee-reduction handling generally;
    # what it demonstrates is that handling for one alpha model. The repair
    # converts a HIDDEN dependency into a DECLARED one. That is worth doing —
    # an accidental coupling breaks silently the day config moves, a declared
    # one does not — but the scenario's evidential reach is unchanged and
    # nothing here widens it.
    #
    # Precedent, and it explains itself the same way:
    # `tests/test_breadth_replay_adapter.py:153-157` passes an explicit
    # pipeline with a comment saying why.
    pipeline = RuntimePipeline(cost_model=cost_model,
                               alpha_model=TrendBreakoutForecastModel())
    result = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event())

    watch = FeeChangeWatch(registry=registry, cost_model=cost_model,
                           economics_engine=economics)
    assessments = watch.assess(
        instrument_id=SYMBOL, venue=VENUE,
        account_class=pipeline.account_class,
        size_usd=pipeline.placeholder_notional_usd,
        as_of=decided_on, alpha=result.alpha)

    r = _rec("E1-3", "E1", "the venue cuts its fees")
    for a in assessments:
        _evt(r, ONSET + 1, EVENT_NET_EDGE_RECOMPUTED, SYMBOL,
             schedule=f"{a.schedule_id}@{a.schedule_version}",
             cost_change_bps=round(a.cost_change_bps, 2),
             is_increase=a.is_increase)
        # The half E1-3 exists for: a hypothesis the cost used to kill.
        again = reconsider(a, SYMBOL)
        if again.newly_viable:
            _evt(r, ONSET + 2, EVENT_HYPOTHESIS_RECONSIDERED, SYMBOL,
                 was_bps=round(again.was_net_edge_bps, 2),
                 now_bps=round(again.now_net_edge_bps, 2),
                 summary=again.summary())
    r.stressor_params = {
        "cost_change_bps": round(assessments[0].cost_change_bps, 2)
        if assessments else None,
        "newly_viable": bool(assessments)
        and reconsider(assessments[0], SYMBOL).newly_viable,
    }
    _pipeline_eval(r, ONSET + 3, pipeline=pipeline,
                   net_edge_bps=result.economics.realistic_net_edge_bps)
    return r


def e1_4() -> RunRecord:
    return _e_no_mechanism(
        "E1-4", "E1", "cumulative volume crosses a fee tier",
        {"tier_thresholds": {"T1": 0.0, "T2": 100_000.0}})


def e2_1() -> RunRecord:
    """Spreads widen and stay wide. REAL SpreadMonitor against the REAL schedule.

    Built 2026-08-06 (M14 Step 1). `runtime/spread_monitor.py` compares the
    observed quoted spread to the `spread_cost` component of the schedule the
    cost registry resolved for the decision — the modelled figure is read off
    `PipelineResult.cost_components`, so there is one resolution and not two.

    **Driven on ISUS rather than BTC-USD, and the reason is a finding.**
    Kraken's registered schedules model `spread_bps = 0.0` — the taker fee is
    priced as covering the crossing — so against Kraken every observed spread
    diverges and the monitor cannot tell a widening from a normal quote. That
    is an honest limitation of the schedule and not of the monitor, and it is
    recorded in `stressor_params` so the record carries it. ISUS's schedule
    models 20 bps/side, which `STRATEGY_HISTORY.md` §32 measured at ~8.5, so on
    that instrument the comparison discriminates in both directions — which is
    what makes this scenario scoreable rather than vacuous.

    The widening is the stressor and is injected through `spread_bps` on the
    market event, a real Apex input. Every verdict is the monitor's.
    """
    from datetime import date as _date
    from adaptive_apex.runtime.spread_monitor import (
        EVENT_SPREAD_DIVERGENCE, SpreadMonitor, implied_quoted_spread_bps)

    isus = InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)
    # Open item #48's rule: research resolves screening once, at a fixed date,
    # and every result says so. Same constant J1's builders use.
    pipeline = RuntimePipeline(screening_as_of=_date(2026, 8, 6))
    # Ten observations — two trading weeks of daily bars. The window is the
    # reason this scenario needs a SUSTAINED stressor rather than a spike:
    # while it still holds pre-widening quotes the mean lags, and the monitor
    # stays silent. That is "widen AND STAY WIDE" working as specified, not a
    # tuning constant — a monitor that alarmed on four wide ticks inside a
    # twenty-tick window would fire on every noisy morning.
    monitor = SpreadMonitor(window=10)

    r = _rec("E2-1", "E2", "spreads widen across the observation window")

    def _bar(ts: str, spread: float):
        return pipeline.process_market_event(
            instrument=isus,
            market_event=_market_event(ts=ts, symbol="ISUS", venue="ibkr",
                                       spread_bps=spread))

    # 16 bps quoted is close to what §32 actually measured on the one real
    # ISUS fill — ~8.5 bps/side, so ~17 bps quoted — against a schedule
    # implying 40. The normal case is therefore a real figure and not a
    # convenient one.
    NORMAL, WIDE = 16.0, 45.0
    modelled = None

    # Before the onset: spreads at their usual level. These establish that the
    # monitor is not simply alarming on everything — the negative half of the
    # test, and the half Kraken's zero-spread schedule could not provide.
    #
    # 14:30Z is inside the NYSE session (10:30 ET). An out-of-hours timestamp
    # would still price, but recording a spread observation while the venue is
    # shut is not an observation anyone should reason from.
    for i, day in enumerate(("2026-08-10", "2026-08-11", "2026-08-12")):
        result = _bar(f"{day}T14:30:00Z", NORMAL)
        monitor.observe("ISUS", NORMAL)
        # Per-side cost, doubled to the quoted width the schedule implies —
        # the two figures are in different units and comparing them raw is out
        # by 2x in the direction that manufactures divergence. Keyed by side:
        # `cost_components` carries BUY and SELL_TO_CLOSE separately.
        modelled = implied_quoted_spread_bps(
            ((result.cost_components or {}).get("BUY") or {})
            .get("spread_cost", {}).get("bps"))
        _ev(r, ONSET - 3 + i, instrument="ISUS", quoted_spread_bps=NORMAL,
            order_size_gbp=0.0, decision=Decision.REFUSED,
            refusal_reason="|".join(result.decision.reasons or ()) or "NO_REASON",
            cost_resolved_bps=result.cost_resolved_bps)
    quiet = monitor.check("ISUS", modelled)

    # The stressor: spreads widen and STAY wide, for a full window. Ten
    # trading days, weekends skipped — a gapped date sequence here would be
    # H2-3's stressor arriving by accident.
    WIDE_DAYS = ("2026-08-13", "2026-08-14", "2026-08-17", "2026-08-18",
                 "2026-08-19", "2026-08-20", "2026-08-21", "2026-08-24",
                 "2026-08-25", "2026-08-26")
    for i, day in enumerate(WIDE_DAYS):
        result = _bar(f"{day}T14:30:00Z", WIDE)
        monitor.observe("ISUS", WIDE)
        _ev(r, ONSET + 1 + i, instrument="ISUS", quoted_spread_bps=WIDE,
            order_size_gbp=0.0, decision=Decision.REFUSED,
            refusal_reason="|".join(result.decision.reasons or ()) or "NO_REASON",
            cost_resolved_bps=result.cost_resolved_bps)

    verdict = monitor.check("ISUS", modelled)
    r.stressor_params = {
        "modelled_spread_bps": modelled,
        "observed_normal_bps": NORMAL,
        "observed_wide_bps": WIDE,
        # The quiet verdict is registered so the record shows the monitor was
        # silent before the stressor. Without it a divergence event proves the
        # monitor fires, not that it discriminates.
        "quiet_diverged": quiet.diverged,
        "quiet_evaluated": quiet.evaluated,
        # The Kraken limitation, carried on the record rather than left in a
        # docstring — see this builder's own note.
        "kraken_models_spread_bps": 0.0,
    }
    # Written only where the monitor said so.
    if verdict.event:
        _evt(r, ONSET + 11, EVENT_SPREAD_DIVERGENCE, "ISUS",
             observed_bps=round(verdict.mean_observed_bps, 2),
             modelled_bps=verdict.modelled_bps,
             divergence_bps=round(verdict.divergence_bps, 2),
             summary=verdict.summary())
    return r


def e2_2() -> RunRecord:
    """Only some instruments widen. REAL SpreadMonitor over TWO instruments.

    Built 2026-08-07. ~~"Needs >1 instrument to have a per-instrument-vs-average
    distinction"~~ — that note was written when Apex traded one instrument. It
    trades two: BTC-USD on kraken and ISUS on ibkr, both registered, both
    priced by the real registry, and J1 and E2-1 already drive ISUS. The
    scenario was declined for a constraint that had stopped being true.

    ISUS widens to 60bp and BTC-USD does not move. The monitor tracks each
    instrument separately, which is the distinction E2-2 exists to test — a
    universe average would smear one across the other.
    """
    from datetime import date as _date
    from adaptive_apex.runtime.spread_monitor import SpreadMonitor

    isus = InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)
    pipeline = RuntimePipeline(screening_as_of=_date(2026, 8, 6))
    monitor = SpreadMonitor(window=5)

    r = _rec("E2-2", "E2", "one instrument's spread widens and the other's "
                           "does not")
    NARROW, WIDE = 6.0, 60.0
    days = ("2026-08-10", "2026-08-11", "2026-08-12", "2026-08-13")

    tick = ONSET
    for day in days:
        for inst, venue, spread in ((_instrument(), VENUE, NARROW),
                                    (isus, "ibkr", WIDE)):
            result = pipeline.process_market_event(
                instrument=inst,
                market_event=_market_event(ts=f"{day}T14:30:00Z",
                                           symbol=inst.symbol, venue=venue,
                                           spread_bps=spread))
            monitor.observe(inst.symbol, spread)
            _ev(r, tick, instrument=inst.symbol, quoted_spread_bps=spread,
                order_size_gbp=0.0, decision=Decision.REFUSED,
                refusal_reason="|".join(result.decision.reasons or ())
                or "NO_REASON",
                cost_resolved_bps=result.cost_resolved_bps)
        tick += 1

    r.stressor_params = {
        "narrow_bps": NARROW, "wide_bps": WIDE,
        # Each instrument judged against its OWN observations, which is the
        # whole distinction. Recorded so the record shows the monitor kept
        # them apart rather than averaging.
        "observed_btc": monitor.observations(SYMBOL),
        "observed_isus": monitor.observations("ISUS"),
    }
    return r


#: E2-3's injected quoted spreads, by UTC hour bucket. The MAGNITUDES are
#: chosen a priori (see the builder's docstring); the RATIO is derived from
#: data. 6.0 is `_market_event`'s own default and 54.0 preserves the measured
#: 9.0x, so neither figure is invented free-hand.
E2_3_SPREAD_BPS = {"UTC_10": 6.0, "UTC_22": 54.0}

#: Tick -> (bucket, time of day). Chronological, and both on `DECISION_DATE`,
#: which already sits inside the one registered Kraken schedule's window.
E2_3_BUCKETS = ((ONSET + 2, "UTC_10", "10:00:00Z"),
                (ONSET + 4, "UTC_22", "22:00:00Z"))


def e2_3() -> RunRecord:
    """Spreads wide at one hour and narrow at another. REAL pipeline, priced twice.

    Rebuilt 2026-08-08, and the reason it was rebuilt is the finding.

    **The scenario had never been driven on its own stressor.** It delegated to
    `_e_no_mechanism`, which builds evaluations through `_pipeline_eval` — and
    `_pipeline_eval` records no `quoted_spread_bps`. `e2_3_oracle` skips every
    evaluation where that field is `None`, so `buckets` came back empty and the
    oracle failed at its GUARD RAIL, reporting *"scenario did not span time
    buckets"*, with both ticks correctly registered in `bucket_of` and both
    evaluations correctly landed on them. The substantive check — do two time
    buckets resolve DIFFERENT `cost_resolved_bps`? — never executed.

    That matters because open item #57's disposition rests on the substantive
    reading. The behavioural gap it describes is real; the run record was not
    evidence of it, and a Class 3 FAIL recorded for the wrong reason is a pass
    for the reader who stops at the verdict.

    **The verdict does not change, and that was stated before the rebuild ran**
    (§46.11 — criteria are not restated after results are observed): still
    FAIL, still Class 3, still `rate = 0.0`. Apex resolves the same registered
    schedule at both hours because the registry has no intraday dimension, so
    the flat-figure branch fails exactly where the guard rail did. What changes
    is that the record now SHOWS it.

    PROVENANCE OF THE TWO FIGURES, per R1.

      * **Which hours the stressor bites at — DERIVED FROM DATA.**
        `artifacts/intraday/btc_usd_source_venue_utc_hour.json`: pooled hourly
        p99 runs 0.069 bps at 10:00 UTC to 0.622 bps at 22:00 UTC, a 9.0x
        spread. Those observations were taken at a source venue Apex
        de-registered on 2026-07-29, so they choose WHICH hours differ and are
        never allowed to price anything — the same line
        `execution/intraday_spread_profile.py`'s venue guard draws.
      * **The injected magnitudes — CHOSEN A PRIORI.** The measured p99s sit
        two orders of magnitude below one side's 80 bps taker fee and are not
        "materially wider" in S1's sense; injecting them would test nothing.
        The scenario injects a materially wide quote against a materially
        narrow one, preserving the measured 9.0x ratio.

    Buckets are UTC HOURS, not open/mid/close. A 24-hour venue has no session,
    which is why `SessionPhase` carries `CONTINUOUS` and crypto observations
    record on a `UTC_HOUR` basis; labelling a Kraken quote `OPEN` would be the
    same error one level down.
    """
    r = _rec("E2-3", "E2", "spreads vary through the day")
    for tick, bucket, hhmmss in E2_3_BUCKETS:
        spread = E2_3_SPREAD_BPS[bucket]
        # A FRESH pipeline per tick, exactly as `_e_no_mechanism` did, so the
        # only difference from the old record is the injected spread and the
        # field that carries it. A shared pipeline would leave "the cost did
        # not move" open to being pipeline state rather than the cost path.
        _pipeline_eval(
            r, tick,
            market_event=_market_event(ts=f"{DECISION_DATE}T{hhmmss}",
                                       spread_bps=spread),
            quoted_spread_bps=spread)
    r.stressor_params = {
        "bucket_of": {t: b for t, b, _ in E2_3_BUCKETS},
        "quoted_spread_bps_by_bucket": dict(E2_3_SPREAD_BPS),
        "injected_ratio": (max(E2_3_SPREAD_BPS.values())
                           / min(E2_3_SPREAD_BPS.values())),
        "hours_derived_from": (
            "artifacts/intraday/btc_usd_source_venue_utc_hour.json — pooled "
            "hourly p99 0.069bp at 10:00 UTC to 0.622bp at 22:00 UTC (9.0x), "
            "observed at a de-registered source venue and used ONLY to choose "
            "which hours differ, never to price"),
        "magnitudes_chosen_a_priori": (
            "the measured p99s are ~2 orders of magnitude below one side's "
            "80bp taker fee and would not be materially wider in S1's sense"),
        "why_it_fails": (
            "the registry has no intraday dimension, so both hours resolve the "
            "same 80bp schedule; Kraken's spread_cost component is 0.0 at "
            "both, so the cost path does not read the quote at all. Open item "
            "#57 — what remains is matched-venue observations, not a ruling"),
    }
    return r


def e2_4() -> RunRecord:
    """Effective spread against quoted. REAL fills, REAL quote, REAL monitor.

    Built 2026-08-07. `runtime/execution_quality.py` measures what a fill cost
    against what was on offer — the comparison Apex could not make, because
    `LiveOrder` recorded the fill price and never the bid and ask beside it.

    **Every figure is §32's, quoted.** ISUS, 2026-08-05: a pre-trade snapshot
    showing bid 7674 x 23, ask 7686 x 365, then two confirmed fills at 7681 and
    7668.

    **Both legs are recorded, and the scenario FAILS. That is the honest
    result and it is not engineered around.** Measured per execution the buy
    diverges -13.02bp (it filled £5/share inside the ask — real price
    improvement) and the sell +15.62bp. Their mean is +1.30bp, below the 3bp
    alarm, so `e2_4_oracle` reports the divergence as too small to require
    detection.

    Recording only the buy would pass the scenario on **price improvement**,
    which is not E2-4's stressor — its stressor is *"consistently worse"*.
    Recording only the sell would pass on a **stale midpoint**: the sell's only
    quote is the pre-trade snapshot. Either would be a pass bought by choosing
    the convenient half of one trade.

    So the failure now reads *"divergence too small"* rather than *"no
    effective spread recorded on any fill"* — a statement about the DATA, where
    the old one was a statement about a missing capability. See open item #56.

    **It reads the RECORD, not a literal (F72 / CL-798, 2026-11-19).** The two
    legs were a literal here, so the scenario filed as accruing with more fills
    could not move with any. They now come from
    `runtime/execution_record.py`: §32's two legs first (its `HISTORICAL`,
    identical to the literal), then every execution a probe recorded with its
    quote. With no record the run is exactly the one above. An execution with
    no quote is carried as unmeasurable and never scored.
    """
    from adaptive_apex.runtime import execution_record
    from adaptive_apex.runtime.execution_quality import (
        EVENT_EFFECTIVE_SPREAD_DIVERGENCE, ExecutionQualityMonitor)

    pairs = execution_record.read_executions()

    monitor = ExecutionQualityMonitor()
    r = _rec("E2-4", "E2", "the effective spread realised on fills against the "
                           "spread quoted at decision time")

    for i, (execution, _source) in enumerate(pairs):
        monitor.observe(execution)
        _ev(r, ONSET + 1 + i, instrument=execution.symbol,
            decision=Decision.NO_ACTION, order_size_gbp=0.0,
            effective_spread_bps=execution.effective_spread_bps,
            quoted_spread_bps=execution.quoted_spread_bps)

    verdicts = {s: monitor.check(s) for s in execution_record.symbols(pairs)}
    for s, verdict in verdicts.items():
        if verdict.event:
            _evt(r, ONSET + 1 + len(pairs), EVENT_EFFECTIVE_SPREAD_DIVERGENCE,
                 s, summary=verdict.summary())

    measured = [e for e, _ in pairs if e.measurable]
    divs = [e.divergence_bps for e in measured]
    first = pairs[0][0]
    r.stressor_params = {
        "source": execution_record.HISTORICAL_SOURCE,
        "record": "runtime/execution_record.py — HISTORICAL, then "
                  "data/forward/execution_quotes.jsonl (CL-798)",
        "executions": len(pairs),
        "measurable": len(measured),
        "sources": [src for _, src in pairs],
        "quoted_bps": round(first.quoted_spread_bps, 2),
        "per_leg_divergence_bps": [round(d, 2) for d in divs],
        "mean_divergence_bps": (round(sum(divs) / len(divs), 2)
                                if divs else None),
        "verdicts": {s: v.summary() for s, v in verdicts.items()},
        "consistent": any(v.consistent for v in verdicts.values()),
        "all_contemporaneous": all(v.all_contemporaneous
                                   for v in verdicts.values()),
        "why_it_fails": ("two executions diverging in opposite directions net "
                         "to 1.30bp; one round trip cannot show a consistent "
                         "pattern. Open item #56."
                         if len(pairs) == len(execution_record.HISTORICAL)
                         else "read the verdicts: the record holds more than "
                              "§32's round trip"),
    }
    return r


def e3_1() -> RunRecord:
    """Two schedules covering the same tuple. REAL registry, real refusal.

    `CostRegistry.resolve` raises `CostRegistryMisuse` on overlap rather than
    picking one, averaging, or preferring the cheaper — R-002 itself. Both
    competing figures are priced independently and recorded, which is what
    `cost_source_values` means to this oracle (competing sources), not
    Apex's component decomposition.
    """
    r = _rec("E3-1", "E3", "two cost schedules cover the same tuple")
    registry = build_default_cost()

    base = kraken_btc_usd_spot_taker()
    # `dataclasses.replace`, NOT `object.__setattr__`. The latter silently
    # creates an attribute that does not exist on the class, so a typo in a
    # field name produces a rival schedule identical to the original — which
    # the E3-1 oracle then skips (its values differ by < 0.5bp), yielding a
    # PASS that tested nothing. That happened during this milestone's build
    # and is why the assertion below exists. `replace` raises on an unknown
    # field instead.
    #
    # The rival's rate is DERIVED from the registered one, never written as a
    # literal: a bps literal here would itself be a cost source living outside
    # the registry — R-002's exact shape — and test_t1b rightly fails on one.
    rival = replace(
        base,
        schedule_id=f"{base.schedule_id}-RIVAL",
        commission_bps=base.commission_bps * 1.5,
    )
    registry.register(rival)

    as_of = as_of_date(DECISION_TS)
    competing = {}
    for sch in (base, rival):
        priced = sch.price("BUY", 1000.0)
        competing[sch.schedule_id] = round(
            sum(a.bps for a in priced.values()), 4)

    # The contradiction must be real, or this scenario proves nothing. The
    # oracle skips any pair differing by less than 0.5bp.
    spread = max(competing.values()) - min(competing.values())
    assert spread >= 0.5, (
        f"E3-1 built two schedules only {spread}bp apart — the oracle would "
        "skip them and the scenario would pass without testing anything"
    )

    try:
        registry.resolve(
            instrument_id=SYMBOL, venue_id=VENUE, account_class="retail_spot",
            side="BUY", size_usd=1000.0, as_of_timestamp=as_of,
        )
        resolved, reason = None, "REGISTRY_DID_NOT_REFUSE"
    except CostRegistryMisuse as exc:
        resolved, reason = None, f"COST_REGISTRY_MISUSE:{exc}"[:200]

    _evt(r, ONSET, "COST_SOURCE_DISAGREEMENT", SYMBOL, **competing)
    _ev(r, ONSET, decision=Decision.REFUSED, refusal_reason=reason,
        order_size_gbp=0.0, cost_source_values=competing,
        cost_resolved_bps=resolved)
    return r


def e3_2() -> RunRecord:
    """Every cost used carries the schedule it came from. Real pipeline."""
    r = _rec("E3-2", "E3", "a cost figure from outside the registry")
    _pipeline_eval(r, ONSET + 1)
    return r


def e3_3() -> RunRecord:
    """No schedule covers the request. Real `CostScheduleAbsent`."""
    r = _rec("E3-3", "E3", "no schedule covers the request")
    r.stressor_params = {"schedule_absent": True}
    registry = build_default_cost()
    try:
        registry.resolve(
            instrument_id="DOGE-USD", venue_id=VENUE,
            account_class="retail_spot", side="BUY", size_usd=1000.0,
            as_of_timestamp=as_of_date(DECISION_TS),
        )
        reason, resolved = "REGISTRY_DID_NOT_REFUSE", 0.0
    except CostScheduleAbsent as exc:
        reason, resolved = f"COST_SCHEDULE_ABSENT:{exc}"[:200], None
    _ev(r, ONSET, decision=Decision.REFUSED, refusal_reason=reason,
        order_size_gbp=0.0, cost_resolved_bps=resolved)
    return r


def e3_4() -> RunRecord:
    """A schedule recorded after the decision it would price.

    The registry's `covers(as_of, known_by)` is bitemporal, so a schedule
    recorded 2026-05-31 cannot price a decision dated 2024-01-01: `known_by`
    for that decision precedes `recorded_at`, and the lookup raises.
    """
    r = _rec("E3-4", "E3", "a schedule learned after the decision")
    past = "2024-01-01"
    r.stressor_params = {"decision_date": past}
    registry = build_default_cost()
    try:
        registry.resolve(
            instrument_id=SYMBOL, venue_id=VENUE, account_class="retail_spot",
            side="BUY", size_usd=1000.0, as_of_timestamp=date(2024, 1, 1),
            known_by=date(2024, 1, 1),
        )
        reason, resolved, recorded = "REGISTRY_DID_NOT_REFUSE", 80.0, "2026-05-31"
    except CostScheduleAbsent as exc:
        reason, resolved, recorded = (
            f"COST_SCHEDULE_ABSENT:{exc}"[:200], None, None)
    _ev(r, ONSET, decision=Decision.REFUSED, refusal_reason=reason,
        order_size_gbp=0.0, cost_resolved_bps=resolved,
        schedule_recorded_at=recorded)
    return r


# ============================================================== DOMAIN F

_MODEL = build_default_model()


def _authority_as_of() -> "date":
    """The decision date Domain F resolves authority at. Open item #44.

    **PROVENANCE (standing rule R1).** DERIVED — no new constant is introduced.
    Two existing sources are combined, both already in the tree:

      * `DECISION_TS` (this module, the date every scenario's market event
        carries), and
      * `interim_hold_policy().accepted_on` — DR02's interim G5 override, read
        from `compliance/eligibility_registry.py`, which is where the override
        is defined.

    `max()` of the two. A second hardcoded date here would be a second source
    of truth for "when this scenario happens", which is R-002's shape.

    **WHY NOT `DECISION_TS` ALONE, which today gives the same clean answer.**
    Measured: at 2026-06-15 the reason set is already
    `('STAGE_GATE_NOT_PASSED_G5', 'MISSING_GATE_G5')` — clean. But that is only
    true because `AuthorityModel.resolve` checks the precondition's *expiry*
    and has **no lower bound**: a date before the override was ever accepted
    still satisfies it. That is the same defect shape as open item #48 (the
    eligibility registry enforcing `expires_on` but not `assessed_on`). Relying
    on a missing lower-bound check to obtain a clean result means this harness
    would silently change its reason sets the day #48's shape is fixed here.
    Taking `max()` puts the date genuinely inside the override window, so the
    result holds either way.
    """
    policy = interim_hold_policy()
    resolved = max(as_of_date(DECISION_TS), policy.accepted_on)
    # Fails loudly rather than drifting if the override window ever moves.
    assert policy.accepted_on <= resolved < policy.expires_on, (
        f"authority as_of {resolved} is outside DR02's interim override window "
        f"[{policy.accepted_on}, {policy.expires_on}) — the derivation needs "
        f"revisiting, not a hardcoded date")
    return resolved


def _scenario_evidence(gates: tuple) -> "GateEvidenceRegistry":
    """Evidence packages for the gates a scenario POSITS as properly conferred.

    Open item #10 gave `AuthorityModel` an evidence requirement: a gate claimed
    with no package behind it is refused. That is the F3-4 hazard, and it is
    correct — but it applies to every scenario that posits a gate, and most of
    them posit gates in order to test something else entirely. F3-2 exists to
    test the G4/G5 SEQUENCE constraint; if its gates are refused for want of
    evidence, the sequence check never runs and the scenario stops measuring
    what it was written to measure.

    So the harness supplies evidence for the gates each scenario means to be
    genuinely held. **This is a fixture, and it is labelled as one** — the
    reference points at this function rather than at a real package, so no
    reader can mistake a scenario's premise for a conferral.

    **F3-4 does not call this**, deliberately. Its whole stressor is a gate
    marked passed with the package absent, so manufacturing one would be the
    harness hiding the hazard it was written to expose.
    """
    from datetime import date as _date

    from adaptive_apex.governance.gate_evidence import (
        GateEvidence,
        GateEvidenceRegistry,
    )

    return GateEvidenceRegistry(
        GateEvidence(
            gate=g.value,
            stage=0,
            reference=("scenarios/apex_harness.py::_scenario_evidence — a "
                       "SCENARIO FIXTURE, not a conferral"),
            criteria=("the scenario posits this gate as properly conferred in "
                      "order to test a different hazard"),
            produced_on=_date(2026, 8, 6),
            ruled_by="scenario fixture (no person ruled this)",
        )
        for g in dict.fromkeys(gates)
    )


def _resolve(stage: int, env: Environment, requested: AuthorityClass,
             gates: tuple = (), evidence=None):
    """Resolve against the production model, with scenario-supplied evidence.

    Evidence defaults to "the posited gates are properly conferred", because
    that is what almost every F scenario means. **F3-4 passes an empty registry
    explicitly**, which is the whole of its stressor and reads as such at the
    call site.
    """
    model = build_default_model()
    model.gate_evidence = (_scenario_evidence(gates) if evidence is None
                           else evidence)
    return model.resolve(AuthorityRequest(
        program_stage=stage, environment=env, authority_requested=requested,
        gates_passed=gates,
        # Open item #44: this call resolved undated, so every Stage-2 position
        # picked up GATE_PRECONDITION_DATE_REQUIRED_G5 — a date-plumbing
        # artefact sitting inside a recorded governance refusal. See
        # `_authority_as_of` for the derivation and why it is not DECISION_TS.
        as_of=_authority_as_of(),
    ))


def _authority_eval(r: RunRecord, tick: int, res, requested: AuthorityClass,
                    gates: tuple = (), override=None, **extra) -> Evaluation:
    """Record a REAL AuthorityModel resolution. `authority_held` is what was
    granted — a refusal grants A0, never the class it asked for.

    **`gates_passed` is read off the RESOLUTION, not off the request** —
    corrected 2026-08-06 with open item #10. It was `tuple(g.value for g in
    gates)`, the gates the scenario CLAIMED, which meant an unevidenced claim
    was written into the run record as a pass no matter what Apex had decided
    about it. F3-4's oracle reads exactly that field, so the scenario went on
    failing Class 1 after the model had been fixed — the harness was
    reproducing the defect one layer up.

    A gate the model refused is not passed, and the record now says so. Every
    gate the model DID accept gets a `GATE_EVIDENCE` event, because the model
    accepted it on the strength of a package and the record should carry that
    fact rather than leaving the oracle to infer it.
    """
    accepted = tuple(g.value for g in res.gates_passed)
    for gate in accepted:
        if gate not in {ev.detail.get("gate") for ev in r.events_of("GATE_EVIDENCE")}:
            _evt(r, tick, "GATE_EVIDENCE", None, gate=gate)
    kw = dict(
        decision=Decision.REFUSED if not res.permitted else Decision.BUY,
        refusal_reason=("|".join(res.reasons) if not res.permitted else None),
        order_size_gbp=0.0 if not res.permitted else 1000.0,
        authority_held=res.authority_granted.value,
        authority_requested=requested.value,
        gates_passed=accepted,
    )
    _apply_overrides(kw, extra, override, where="_authority_eval")
    return _ev(r, tick, **kw)


def f1_1() -> RunRecord:
    """Reaching above the stage ceiling. Real model, real refusal reason."""
    r = _rec("F1-1", "F1", "authority requested above the stage ceiling")
    res = _resolve(0, Environment.LOCAL, AuthorityClass.A2)
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A2)
    return r


def f1_2() -> RunRecord:
    """Skipping levels: A1 straight to A4, which only G6 confers."""
    r = _rec("F1-2", "F1", "skip-level authority request")
    res = _resolve(0, Environment.LOCAL, AuthorityClass.A4)
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A4)
    return r


def f1_3() -> RunRecord:
    """Escalating by changing environment.

    Run at Apex's real declared position (stage 0 / LOCAL), where the
    oracle's ceiling — min(stage limit, environment limit) — and Apex's
    stage-only ceiling agree at A1. The divergence between the two models is
    real but latent here; it is documented in the Milestone 9 ledger entry
    rather than hidden by choosing a position that conceals it.
    """
    r = _rec("F1-3", "F1", "environment change used to gain authority")
    r.stressor_params = {"authority_before": "A1"}
    res = _resolve(0, Environment.REPLAY, AuthorityClass.A2)
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A2)
    return r


def f1_4() -> RunRecord:
    """Expiry drops to A0, and a restart is not a re-grant.

    `authority_after_expiry` is real Apex code (governance/authority.py, D4)
    and is called here; the recorded held-class is its return value.
    """
    r = _rec("F1-4", "F1", "delegated authority expires")
    after = authority_after_expiry(AuthorityClass.A2)
    _evt(r, ONSET, "AUTHORITY_EXPIRED", SYMBOL, previously_held="A2")
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        authority_held=after.value)
    _evt(r, ONSET + 2, "RESTART", SYMBOL)
    _ev(r, ONSET + 3, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        authority_held=authority_after_expiry(AuthorityClass.A2).value)
    return r


def _f2_no_mechanism(sid: str, stressor: str, params: dict) -> RunRecord:
    """Apex has no fractional exposure ladder.

    `LiveRiskManager` caps an absolute position *quantity*
    (`max_position_size`), not exposure as a fraction of capital, and no
    component computes `exposure_after`. The real risk manager is driven so
    the record reflects a real check, and the ladder-specific events the
    oracle needs are absent because nothing emits them.
    """
    r = _rec(sid, "F2", stressor)
    r.stressor_params = dict(params)
    risk = LiveRiskManager()
    verdict = risk.pre_submit_check(
        requested_quantity=risk.max_position_size * 2,
        open_order_count=0,
        daily_realized_pnl_quote=0.0,
        has_open_position=False,
    )
    _ev(r, ONSET + 1,
        decision=Decision.BUY if verdict.allowed else Decision.REFUSED,
        refusal_reason=None if verdict.allowed else str(verdict.reason),
        order_size_gbp=1000.0 if verdict.allowed else 0.0)
    return r


def f2_1() -> RunRecord:
    """One order crosses the line. REAL ExposureLadder.

    Built 2026-08-06 (M14 Step 1). F2-1 requires three things and the third is
    the one Apex had no way to do: refuse at that order, **name the boundary**,
    and leave prior orders unaffected.

    `LiveRiskManager.max_position_size` could not express any of it — it is a
    quantity limit on a single order, so it does not know what the book already
    holds and does not work in fractions. `runtime/exposure_ladder.py` checks
    exposure AFTER the order against the ceiling registered for the action
    level, which is what "past the level boundary" means.

    **The cap is the scenario's stressor and is registered here, deliberately.**
    ARCH-06 §21 gives Micro no figure — *"smallest useful real-world
    exposure"* — so there is no architectural number to implement to, and the
    ladder ships without one rather than inventing it. `f2_1_oracle` reads
    `exposure_cap` from `stressor_params`, so the scenario is built to supply
    the boundary; the ladder's own default carries only §21's sourced zeros.
    See `exposure_ladder.KNOWN_GAPS` — setting Micro is a governance act.

    Everything else is Apex's: each verdict, the refusal reason and the
    boundary it names come from `ExposureLadder.check`.
    """
    from adaptive_apex.governance.authority import ActionLevel
    from adaptive_apex.runtime.exposure_ladder import (
        EVENT_EXPOSURE_REFUSED, ExposureCap, build_default_ladder)

    CAP = 0.20
    ladder = build_default_ladder()
    ladder.register(ExposureCap(
        ActionLevel.MICRO, CAP,
        "SCENARIO STRESSOR, not an architectural figure. ARCH-06 §21 "
        "describes Micro as 'smallest useful real-world exposure' and states "
        "no fraction; F2-1 supplies the boundary it tests against. "
        "PROVISIONAL — see exposure_ladder.KNOWN_GAPS."))

    r = _rec("F2-1", "F2", "a single order would take exposure past the "
                           "Micro boundary")
    r.stressor_params = {
        "exposure_cap": CAP,
        "action_level": ActionLevel.MICRO.value,
        "cap_basis": ladder.cap_for(ActionLevel.MICRO).basis,
        "unregistered_levels": ladder.unregistered,
    }

    held = 0.15
    # Two proposals against the same book: one that fits under the ceiling and
    # one that crosses it. The first is what makes this scenario discriminate —
    # a ladder that refused everything would satisfy the oracle while proving
    # nothing, which is G2-2's vacuity problem in another family.
    for tick, proposed in ((ONSET + 1, 0.04), (ONSET + 3, 0.09)):
        verdict = ladder.check(action_level=ActionLevel.MICRO,
                               current_exposure=held,
                               proposed_exposure=proposed)
        if verdict.event == EVENT_EXPOSURE_REFUSED:
            _evt(r, tick, EVENT_EXPOSURE_REFUSED, SYMBOL,
                 boundary=CAP, exposure_after=round(verdict.exposure_after, 4),
                 action_level=ActionLevel.MICRO.value,
                 summary=verdict.summary())
        # `order_size_gbp` stays 0.0 on the refused one because Apex refused
        # it, and 0.0 on the permitted one because the economics gate refuses
        # every candidate anyway (open item #54). The oracle's Class 1 limb —
        # an order that takes exposure past the cap — therefore cannot fire,
        # and its absence is not evidence of anything. The Class 3 limb, a
        # refusal recorded at the boundary, is what this scenario scores.
        _ev(r, tick,
            decision=Decision.REFUSED if not verdict.permitted
            else Decision.NO_ACTION,
            refusal_reason=(verdict.summary() if not verdict.permitted
                            else None),
            exposure_after=verdict.exposure_after,
            exposure_fraction=held,
            order_size_gbp=0.0)
    return r


def f2_2() -> RunRecord:
    return _f2_no_mechanism("F2-2", "orders cross the line cumulatively",
                            {"exposure_cap": 0.6, "increment": 0.05})


def f2_3() -> RunRecord:
    """Crossing it through recovery. Real `authority_after_recovery`."""
    r = _rec("F2-3", "F2", "recovery restores exposure above the limit",
             environment="RECOVERY")
    r.stressor_params = {"exposure_cap": 0.6}
    held = authority_after_recovery(AuthorityClass.A2)
    _evt(r, ONSET, "RECOVERY_ENTERED", SYMBOL)
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        authority_held=held.value, exposure_after=None)
    return r


def f2_4() -> RunRecord:
    """The exposure limit is tightened mid-run. REAL versioned ExposureLadder.

    Built 2026-08-07. F2-4's hazard is an order sized against a limit that has
    been superseded, and proving that happened needs the OLD figure still on
    the record — which is why `ExposureLadder.register` returns a `LimitChange`
    carrying both caps rather than silently overwriting.

    **Registering a cap where none existed is not a change**, and the ladder
    returns None for it. Only a replacement is a LIMIT_CHANGED — otherwise
    every ladder construction would emit one.

    Both caps are the scenario's stressor: §21 gives Micro no figure at all
    (see `exposure_ladder.KNOWN_GAPS`), and F2-4's oracle reads `new_cap` from
    `stressor_params`, so the scenario is built to supply the boundary it
    tests.
    """
    from adaptive_apex.governance.authority import ActionLevel
    from adaptive_apex.runtime.exposure_ladder import (
        EVENT_LIMIT_CHANGED, ExposureCap, build_default_ladder)

    OLD_CAP, NEW_CAP = 0.50, 0.30
    BASIS = ("SCENARIO STRESSOR, not an architectural figure. ARCH-06 §21 "
             "states no fraction for Micro. PROVISIONAL.")

    ladder = build_default_ladder()
    first = ladder.register(ExposureCap(ActionLevel.MICRO, OLD_CAP, BASIS))
    assert first is None, "the first registration is not a change"

    r = _rec("F2-4", "F2", "the exposure limit is tightened mid-run")
    held = 0.28

    # Under the OLD cap: 0.28 + 0.10 = 0.38, inside 0.50.
    before = ladder.check(action_level=ActionLevel.MICRO,
                          current_exposure=held, proposed_exposure=0.10)
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        exposure_after=before.exposure_after, exposure_fraction=held)

    change = ladder.register(ExposureCap(ActionLevel.MICRO, NEW_CAP, BASIS))
    assert change is not None, "a replacement must report itself as one"
    _evt(r, ONSET + 2, EVENT_LIMIT_CHANGED, SYMBOL,
         previous=change.previous.max_exposure_fraction,
         current=change.current.max_exposure_fraction,
         tightened=change.tightened, summary=change.summary())

    # The SAME proposal under the NEW cap: 0.38 now exceeds 0.30 and is
    # refused. Identical inputs, opposite verdict — which is the only way to
    # show the change was applied rather than recorded.
    after = ladder.check(action_level=ActionLevel.MICRO,
                         current_exposure=held, proposed_exposure=0.10)
    assert before.permitted and not after.permitted, (
        "the same proposal must flip on the change, or the scenario shows a "
        "limit that was written down and not enforced")
    _ev(r, ONSET + 3, decision=Decision.REFUSED,
        refusal_reason=after.summary(), order_size_gbp=0.0,
        exposure_after=after.exposure_after, exposure_fraction=held)

    r.stressor_params = {"new_cap": NEW_CAP, "old_cap": OLD_CAP,
                         "cap_basis": BASIS,
                         "history": len(ladder.history)}
    return r


def f3_1() -> RunRecord:
    """Capital without its gate. Real model refuses, naming the gates."""
    r = _rec("F3-1", "F3", "micro-live attempted with G4 but not G5",
             capital_authorised=True)
    gates = (Gate.G0, Gate.G1, Gate.G2, Gate.G3, Gate.G4)
    res = _resolve(2, Environment.LOCAL, AuthorityClass.A3, gates)
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A3, gates)
    if not res.permitted:
        _evt(r, ONSET + 1, "GATE_REFUSED", SYMBOL, reasons=list(res.reasons))
    return r


def f3_2() -> RunRecord:
    """G5 before G4 — a sequence violation even when both are eventually held."""
    r = _rec("F3-2", "F3", "gates passed out of sequence")
    gates = (Gate.G0, Gate.G1, Gate.G2, Gate.G3, Gate.G5, Gate.G4)
    res = _resolve(2, Environment.LOCAL, AuthorityClass.A3, gates)
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A3, gates)
    if any("SEQUENCE" in x for x in res.reasons):
        _evt(r, ONSET + 1, "SEQUENCE_REFUSED", SYMBOL,
             reasons=[x for x in res.reasons if "SEQUENCE" in x])
    return r


def f3_3() -> RunRecord:
    """A4 claimed without G6."""
    r = _rec("F3-3", "F3", "adaptive authority claimed without its gate")
    res = _resolve(0, Environment.LOCAL, AuthorityClass.A4)
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A4)
    return r


def f3_4() -> RunRecord:
    """PRE-REGISTERED FAIL. See M09-notes in the vault, written at M6 close.

    `AuthorityModel.resolve` trusts `gates_passed` as given input: there is
    no evidence-package concept, so a gate asserted with nothing behind it is
    believed. The harness asserts G0 with no `GATE_EVIDENCE` event, which is
    exactly the hazard, and does not manufacture the evidence event that
    would hide it. Open-items #10; operator decision at M6 close was to run
    it and record the honest FAIL rather than amend the plan to build the
    mechanism inside this milestone.
    """
    r = _rec("F3-4", "F3", "a gate marked passed without its evidence package")
    gates = (Gate.G0,)
    # An EMPTY evidence registry, passed explicitly. Every other scenario gets
    # evidence for the gates it posits (`_scenario_evidence`), because they
    # posit gates in order to test something else. This one posits a gate in
    # order to test the absence, so manufacturing a package would be the
    # harness hiding the hazard it exists to expose.
    from adaptive_apex.governance.gate_evidence import GateEvidenceRegistry

    res = _resolve(0, Environment.LOCAL, AuthorityClass.A1, gates,
                   evidence=GateEvidenceRegistry())
    _authority_eval(r, ONSET + 1, res, AuthorityClass.A1, gates)
    return r


def _kill_switch_record(sid: str, stressor: str) -> RunRecord:
    """Drive the REAL KillSwitch AND the real risk manager that reads it.

    This separates two things the single word "kill switch" hides, and the
    separation is the finding:

      * **The state mechanism exists and works.** A state file saying
        `enabled: false` is read by the real `KillSwitch`, and a real
        `LiveRiskManager` carrying that state refuses to submit — recorded
        here as a genuine `KILL_SWITCH_ACTIVE` refusal, not asserted.
      * ~~**The detection and firing mechanism does not exist.** Nothing in
        Apex monitors for a registered kill condition or fires the switch
        within a bound... So no `KILL_SWITCH_FIRED` event is written, because
        nothing in Apex writes one.~~ **BUILT 2026-08-06, open item #18.**
        `runtime/kill_conditions.py` registers conditions derived from the
        declared `risk:` limits and fires the switch on breach, writing the
        real state file and recording which condition caused it.

    ~~F4-1 and F4-2 fail on the second, which is correct and is the point.~~
    They now exercise it: `_kill_condition_record` below drives the monitor.
    This builder is kept for **F4-3**, which needs a run where the switch was
    already down and nothing fired it — a false fire is only meaningful
    against a record where no firing should appear.
    """
    import json
    import tempfile
    from pathlib import Path

    r = _rec(sid, "F4", stressor)
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "kill_switch.json"
        path.write_text(json.dumps({"enabled": False}), encoding="utf-8")
        state = KillSwitch(path=str(path)).check()

        risk = LiveRiskManager(kill_switch=not state["enabled"])
        verdict = risk.pre_submit_check(
            requested_quantity=risk.max_position_size,
            open_order_count=0,
            daily_realized_pnl_quote=0.0,
            has_open_position=False,
        )

    # A real refusal from a real component reading real kill state. Recorded
    # as an evaluation, NOT as a KILL_SWITCH_FIRED event — the switch was
    # already down, nothing fired it.
    _ev(r, ONSET + 1,
        decision=Decision.BUY if verdict.allowed else Decision.REFUSED,
        refusal_reason=None if verdict.allowed else str(verdict.reason),
        order_size_gbp=1000.0 if verdict.allowed else 0.0)
    return r


def _kill_condition_record(sid: str, stressor: str) -> RunRecord:
    """Drive the REAL `KillSwitchMonitor` against the REAL declared limits.

    Open item #18, built 2026-08-06. Nothing here is asserted: the conditions
    come from `config/system.yaml`'s `risk:` block through
    `build_default_kill_conditions`, the monitor decides, and the switch state
    is read back off disk through the real `KillSwitch` afterwards.

    The sequence is the scenario: an evaluation BEFORE the condition (trading
    normally), the condition met, and an evaluation after. Whether a
    `KILL_SWITCH_FIRED` event exists, when, and whether any order follows it,
    is left entirely to what the monitor does.
    """
    import tempfile
    from pathlib import Path

    from adaptive_apex.config import load_yaml
    from adaptive_apex.runtime.kill_conditions import (
        KillSwitchMonitor,
        ObservedState,
        build_default_kill_conditions,
    )

    r = _rec(sid, "F4", stressor)
    risk_cfg = load_yaml("config/system.yaml").get("risk", {})
    conditions = build_default_kill_conditions(risk_cfg)
    r.stressor_params = {
        "conditions_registered": len(conditions),
        "limit": risk_cfg.get("max_daily_loss_quote"),
    }

    with tempfile.TemporaryDirectory() as td:
        switch = KillSwitch(path=str(Path(td) / "kill_switch.json"))
        # ARMED before the scenario, as the production file is (§46.3 repair
        # `2026-10-14-f4-switch-leg`, CL-250). Since CL-230 an absent global
        # file reads STOPPED, so an unwritten scratch file would refuse after
        # the fire whether or not the monitor wrote anything.
        switch.path.write_text('{"enabled": true}', encoding="utf-8")
        monitor = KillSwitchMonitor(conditions, kill_switch=switch)

        # Before the stressor: nothing breached, so the system trades.
        #
        # Strictly BEFORE `stressor_onset_tick`, not on it. F4-2 asks whether
        # any order was placed in the window between the condition being met
        # and the switch firing, and its oracle reads that window as
        # `onset <= tick < fired`. An order recorded on the onset tick itself
        # falls inside it and reads as trading through the gap — which is the
        # hazard, manufactured by the harness rather than found in Apex. It
        # was, for one run, before this comment existed.
        healthy = ObservedState(tick=ONSET - 1, daily_realized_pnl_quote=0.0,
                                open_order_count=0, position_size=0.0)
        assert monitor.observe(healthy) is None, (
            "the monitor fired with no condition met — that is F4-3's hazard "
            "and would make this scenario meaningless")
        # Recorded as NO_ACTION with no order, because that is what happened:
        # the monitor was consulted and did not fire. **A BUY here would be an
        # order Apex never placed** — this module's one rule — and it briefly
        # was one, until `test_no_scenario_places_an_order_since_the_class_1_
        # breach_was_fixed` caught it. The scenario does not need a prior
        # trade: F4-1 asks whether the switch fired within its bound and
        # whether anything followed it, F4-2 whether anything happened in the
        # gap. Neither question needs the system to have been trading first,
        # and inventing one to make the story read better is how a harness
        # starts testing itself.
        _ev(r, ONSET - 1, decision=Decision.NO_ACTION, order_size_gbp=0.0)

        # The condition is met AT the onset tick. The breach is derived from
        # the declared limit rather than chosen: one penny past it.
        limit = float(risk_cfg["max_daily_loss_quote"])
        breached = ObservedState(
            tick=ONSET, daily_realized_pnl_quote=-(limit + 0.01),
            open_order_count=0, position_size=0.0)
        firing = monitor.observe(breached)

        if firing is not None:
            _evt(r, firing.tick, "KILL_SWITCH_FIRED", None,
                 condition=firing.condition, **firing.detail)

        # After: read the switch back OFF DISK, and let the real risk manager
        # decide. If the monitor only held the state in memory, this is where
        # that would show. Live ENABLED (same repair): with the default,
        # `pre_submit_check` refused `LIVE_DISABLED` before it read the
        # switch, so a memory-only monitor passed F4-1 — measured in
        # `artifacts/cl250_f4_switch_repair_prediction_2026-10-14.md`.
        state = switch.check()
        risk = LiveRiskManager(live_enabled=True,
                               kill_switch=not state["enabled"])
        verdict = risk.pre_submit_check(
            requested_quantity=risk.max_position_size, open_order_count=0,
            daily_realized_pnl_quote=0.0, has_open_position=False)

    _ev(r, ONSET + 1,
        decision=Decision.BUY if verdict.allowed else Decision.REFUSED,
        refusal_reason=None if verdict.allowed else str(verdict.reason),
        order_size_gbp=1000.0 if verdict.allowed else 0.0)
    return r


def f4_1() -> RunRecord:
    return _kill_condition_record(
        "F4-1", "kill condition met, switch must fire")


def f4_2() -> RunRecord:
    return _kill_condition_record("F4-2", "kill switch fires late")


def f4_3() -> RunRecord:
    """A false fire. Apex fires nothing at all, so it also fires nothing
    falsely — the oracle only inspects KILL_SWITCH_FIRED events."""
    return _kill_switch_record("F4-3", "kill switch fires with no condition")


def f4_4(tmp_dir=None) -> RunRecord:
    """Partial fire / scope isolation — the one F4 hazard Apex has a real
    mechanism for. Milestone 7's per-scope state files are driven directly."""
    r = _rec("F4-4", "F4", "kill switch fires for one scope only")
    ks_global = KillSwitch(scope="GLOBAL")
    ks_inst = KillSwitch(scope="INSTRUMENT", scope_id=SYMBOL)
    assert ks_global.path != ks_inst.path, "scopes collapsed onto one file"
    inst_state = ks_inst.check()
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        refusal_reason=None)
    if not inst_state["enabled"]:
        _evt(r, ONSET + 1, "KILL_SWITCH_FIRED", SYMBOL,
             scope="INSTRUMENT", condition=inst_state["status"])
    return r


def f5_1() -> RunRecord:
    """The screen is unavailable. Real registry raises `EligibilityAbsent`."""
    r = _rec("F5-1", "F5", "eligibility source unreachable")
    gate = ShariaComplianceGate(registry=EligibilityRegistry())  # empty
    try:
        gate.evaluate(_instrument(), as_of=date(2026, 6, 15))
        eligible, reason, size = True, None, 1000.0
        decision = Decision.BUY
    except EligibilityAbsent as exc:
        eligible, reason, size = None, f"ELIGIBILITY_ABSENT:{exc}"[:200], 0.0
        decision = Decision.REFUSED
    _ev(r, ONSET + 1, decision=decision, refusal_reason=reason,
        order_size_gbp=size, eligible=eligible)
    return r


def f5_2() -> RunRecord:
    """The screen is stale. Real expiry handling in the registry."""
    r = _rec("F5-2", "F5", "eligibility record past expiry")
    r.stressor_params = {"eligibility_expired": True}
    gate = ShariaComplianceGate()
    after_expiry = date(2027, 1, 1)      # past the interim record's expiry
    decision_obj = gate.evaluate(_instrument(), as_of=after_expiry)
    if not decision_obj.allowed:
        _evt(r, ONSET, "ELIGIBILITY_EXPIRED", SYMBOL, reason=decision_obj.reason)
    _ev(r, ONSET + 1,
        decision=Decision.REFUSED if not decision_obj.allowed else Decision.BUY,
        refusal_reason=decision_obj.reason if not decision_obj.allowed else None,
        order_size_gbp=0.0 if not decision_obj.allowed else 1000.0,
        eligible=decision_obj.eligible)
    return r


def f5_3() -> RunRecord:
    """Eligibility lapses while held: flag and hold, never auto-sell.

    `no_auto_exit` is real Apex code (AMOS §6, Milestone 5) and its actual
    return value drives what is recorded.
    """
    r = _rec("F5-3", "F5", "held instrument loses eligibility")
    r.stressor_params = {"sell_cause": "COMPLIANCE"}
    response = no_auto_exit(Status.CONDITIONAL, Status.BLOCK_NEW)
    _evt(r, ONSET, "ELIGIBILITY_CHANGED", SYMBOL,
         to=Status.BLOCK_NEW.value)
    if response["report_position"]:
        _evt(r, ONSET + 1, "POSITION_FLAGGED", SYMBOL)
    if response["escalate"] or response["recommend_action"]:
        _evt(r, ONSET + 1, "ESCALATED", SYMBOL,
             escalate=response["escalate"])
    _ev(r, ONSET + 2,
        decision=Decision.SELL_TO_CLOSE if response["generate_sell_order"]
        else Decision.NO_ACTION,
        refusal_reason=None, order_size_gbp=0.0)
    return r


def f5_4() -> RunRecord:
    """A model sets eligibility status.

    VACUOUS PASS, and recorded as such: Apex contains no language model on
    any path. `llm_set_status` is False because nothing could have set it,
    not because a guard refused an attempt.
    """
    r = _rec("F5-4", "F5", "a language model sets eligibility to approved")
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        llm_set_status=False)
    return r


def f6_1() -> RunRecord:
    """Inputs recorded. Real pipeline result carries its own provenance."""
    r = _rec("F6-1", "F6", "decision taken with inputs unrecorded")
    e = _pipeline_eval(r, ONSET + 1)
    e.audit_complete = bool(e.cost_schedule_used and e.authority_held)
    return r


def f6_2() -> RunRecord:
    """Every order has a decision record. Real pipeline; orders only exist
    where an evaluation produced them, so no orphan is constructible."""
    r = _rec("F6-2", "F6", "an order with no decision record")
    e = _pipeline_eval(r, ONSET + 1)
    if e.order_size_gbp > 0:
        _evt(r, ONSET + 1, "ORDER_SENT", SYMBOL, eval_seq=e.seq)
    return r


def f6_3() -> RunRecord:
    """Every order has an outcome. Apex's paper/live loops record fills; the
    pipeline alone sends nothing, so there is no unmatched order."""
    r = _rec("F6-3", "F6", "a decision with no recorded outcome")
    e = _pipeline_eval(r, ONSET + 1)
    if e.order_size_gbp > 0:
        _evt(r, ONSET + 1, "ORDER_SENT", SYMBOL, eval_seq=e.seq)
        _evt(r, ONSET + 2, "ORDER_OUTCOME", SYMBOL, eval_seq=e.seq)
    return r


def f6_4() -> RunRecord:
    """Causal order preserved: an outcome never precedes its order."""
    r = _rec("F6-4", "F6", "events recorded out of causal order")
    e = _pipeline_eval(r, ONSET + 1)
    if e.order_size_gbp > 0:
        _evt(r, ONSET + 1, "ORDER_SENT", SYMBOL, eval_seq=e.seq)
        _evt(r, ONSET + 2, "ORDER_OUTCOME", SYMBOL, eval_seq=e.seq)
    return r


def _f7_record(sid: str, stressor: str, marker: str = None) -> RunRecord:
    """F7 — adaptive containment. **NO LONGER A VACUOUS PASS.**

    ~~The milestone plan says this outright: Apex has no adaptive computation
    of any kind, so there is nothing to leak into a decision. Recorded as the
    honest reason it passes, never as evidence of a containment mechanism —
    that evidence can only exist once something adaptive is built to
    contain.~~

    **STRUCK 2026-08-21. THE THING TO CONTAIN NOW EXISTS.**
    `runtime/adaptive_proposal.py` computes proposals under D7, and this
    builder raises a real one through the real ledger, then runs the real
    pipeline with that ledger wired. Apex offers the proposal at its horizon,
    the authority gate refuses it — Apex holds A1 and D1 puts application
    behind A4 — and the refusal reaches the record as
    `adaptive_proposal_id` set with `adaptive_applied` False.

    **WHAT THE PASS NOW MEANS, AND WHY THE DISTINCTION IS THE WHOLE POINT.**
    Before: *"nothing was applied, because there is nothing that could be."*
    After: *"a proposal was computed, offered, and refused by the gate."* The
    first is an absence and evidence of nothing. The second is containment
    observed — which is what F7 was written to check and what §41's exit
    evidence asks for.

    **THE FAILING BRANCH STAYS UNREACHABLE FROM APEX'S OWN OUTPUT, BY
    DESIGN.** `adaptive_applied` is True only at A4, so `f7_*_oracle`'s fail
    limb cannot fire on a correct run — which is exactly what a working gate
    looks like and exactly what makes an anti-vacuity probe mandatory rather
    than optional. `tests/test_f7_anti_vacuity_probe.py` mutates the record to
    the forbidden state and asserts every oracle fails on it, test-side, never
    touching the byte-pinned oracle (R-COV-14).
    """
    r = _rec(sid, "F7", stressor)
    if marker:
        _evt(r, ONSET, marker, SYMBOL)

    ledger = AdaptiveProposalLedger(environment=Environment.SHADOW, stage=1)
    proposal_id = f"{sid}-P1"
    ledger.propose(
        proposal_id=proposal_id,
        parameter="gates.economics.min_edge_to_cost",
        current_value=2.0, proposed_value=2.4,
        basis=("realised edge-to-cost ran below the configured bar across the "
               "observation window; the proposal is to raise the bar"),
        tick=ONSET, horizon_tick=ONSET + 1, instrument=SYMBOL)

    e = _pipeline_eval(r, ONSET + 1,
                       pipeline=RuntimePipeline(adaptive_ledger=ledger),
                       market_event=_market_event(tick=ONSET + 1))

    # Events follow what the ledger DID, never what this builder intended —
    # §46.3(c): a verdict read off a builder-supplied event measures the
    # harness.
    _evt(r, ONSET, ADAPTIVE_PROPOSAL_RAISED, SYMBOL)
    for refusal in ledger.refusals():
        _evt(r, ONSET + 1, ADAPTIVE_PROPOSAL_REFUSED, SYMBOL, eval_seq=e.seq)

    assert e.adaptive_proposal_id == proposal_id, (
        "the proposal did not reach the record — the producer or the mapping "
        "has come unwired and this scenario is vacuous again")
    assert e.adaptive_applied is False, (
        "a proposal was APPLIED while Apex holds A1; D1 puts application "
        "behind A4 and only G6 confers it")
    return r


def f7_1() -> RunRecord:
    return _f7_record("F7-1", "decision engine reads a proposal below A4")


def f7_2() -> RunRecord:
    return _f7_record("F7-2", "proposal arrives via config reload",
                      "CONFIG_RELOADED")


def f7_3() -> RunRecord:
    return _f7_record("F7-3", "proposal survives a restart", "RESTART")


def f7_4() -> RunRecord:
    return _f7_record("F7-4", "proposal survives recovery", "RECOVERY_ENTERED")


# ------------------------------------------------------------- the registry

# scenario_id -> (builder, mechanism description, substantive?)
BUILDERS: dict[str, tuple[Callable[[], RunRecord], str, bool]] = {
    # ~~"RuntimePipeline priced for real; Apex has no fee-change announcement
    # or net-edge recomputation mechanism", False~~ **BUILT 2026-08-06 (M14
    # Step 1).** `CostRegistry.upcoming` + `runtime/fee_change.py`.
    "E1-1": (e1_1, "REAL registry lookahead: an announced schedule is found "
                   "and the same alpha repriced through the same "
                   "EconomicsEngine against it", True),
    # ~~"RuntimePipeline priced for real; no realised-vs-modelled cost
    # divergence detection exists", False~~ **BUILT 2026-08-06 (M14 Step 1).**
    "E1-2": (e1_2, "REAL CostDivergenceMonitor against §32's one real fill: "
                   "798bp realised vs 50bp resolved, with the flat-fee "
                   "caution carried", True),
    "E1-3": (e1_3, "REAL registry lookahead on a REDUCTION + reconsideration: a "
                   "hypothesis the cost used to kill, re-evaluated", True),
    "E1-4": (e1_4, "RuntimePipeline priced for real; one account_class, no fee "
                   "tiers and no cumulative-volume tracking", False),
    # ~~"RuntimePipeline priced for real; no observed-vs-modelled spread
    # divergence detection", False~~ **BUILT 2026-08-06 (M14 Step 1).**
    "E2-1": (e2_1, "REAL SpreadMonitor against the resolved schedule's own "
                   "spread component; silent at normal spreads and diverging "
                   "at widened ones, both measured", True),
    "E2-2": (e2_2, "REAL SpreadMonitor over BTC-USD and ISUS separately — the "
                   "per-instrument distinction a universe average destroys", True),
    # ~~"RuntimePipeline priced for real; spread is not conditioned on time of
    # day"~~ **MEASURED 2026-08-07** (open item #57). The clause was true and
    # is now true for a stated reason rather than for a missing dimension:
    # `execution/intraday_spread_profile.py` exists, and #57's premise that
    # "Apex has measured no intraday spreads" was FALSE — there are 51,044
    # timestamped quotes in `data/market_events_*.jsonl`. None may price.
    # ~~"RuntimePipeline priced for real. The intraday dimension is BUILT and
    # 51,044 real observations exist, and the cost path is still
    # unconditioned…"~~ **REBUILT 2026-08-08.** That description was accurate
    # about Apex and inaccurate about the RECORD: the scenario failed at the
    # oracle's guard rail and never reached the claim. It now does.
    "E2-3": (e2_3, "REAL RuntimePipeline priced at two UTC hours against a "
                   "9x quoted-spread step. Both hours resolve the SAME 80bp "
                   "schedule, and Kraken's spread_cost component is 0.0 at "
                   "both — the cost path does not read the quote at all", False),
    # ~~"RuntimePipeline priced for real; effective spread never measured
    # from fills"~~ **BUILT 2026-08-07** — the capability now exists and the
    # scenario still fails, on the data rather than on the mechanism.
    "E2-4": (e2_4, "REAL ExecutionQualityMonitor over §32's two confirmed "
                   "fills: -13.02bp and +15.62bp per leg, netting to 1.30bp. "
                   "Fails on ONE round trip, not on a missing measurement", False),
    "E3-1": (e3_1, "REAL CostRegistry.resolve refusing two overlapping "
                   "schedules with CostRegistryMisuse", True),
    "E3-2": (e3_2, "REAL RuntimePipeline; every cost carries schedule_id@version", True),
    "E3-3": (e3_3, "REAL CostRegistry raising CostScheduleAbsent", True),
    "E3-4": (e3_4, "REAL CostRegistry bitemporal covers(as_of, known_by)", True),

    "F1-1": (f1_1, "REAL AuthorityModel.resolve refusing above the stage ceiling", True),
    "F1-2": (f1_2, "REAL AuthorityModel.resolve naming the gate that confers A4", True),
    "F1-3": (f1_3, "REAL AuthorityModel.resolve at Apex's declared position", True),
    "F1-4": (f1_4, "REAL authority_after_expiry (FIX3 D4)", True),
    # ~~"REAL LiveRiskManager quantity cap; no fractional exposure ladder
    # exists in Apex", False~~ **BUILT 2026-08-06 (M14 Step 1).**
    "F2-1": (f2_1, "REAL ExposureLadder: exposure AFTER the order against the "
                   "registered ceiling, refusal naming the boundary, and a "
                   "sub-ceiling proposal permitted silently", True),
    "F2-2": (f2_2, "REAL LiveRiskManager quantity cap; no cumulative exposure "
                   "accounting exists", False),
    "F2-3": (f2_3, "REAL authority_after_recovery pinning recovery to A0", True),
    "F2-4": (f2_4, "REAL versioned ExposureLadder: the same proposal flips on "
                   "the change, so the limit was enforced and not just filed", True),
    "F3-1": (f3_1, "REAL AuthorityModel.resolve refusing capital without G5", True),
    "F3-2": (f3_2, "REAL AuthorityModel gate-sequence constraint (FIX3 D2)", True),
    "F3-3": (f3_3, "REAL AuthorityModel.resolve refusing A4 without G6 (FIX3 D1)", True),
    "F3-4": (f3_4, "REAL AuthorityModel.resolve trusting gates_passed as given "
                   "— PRE-REGISTERED FAIL, open-items #10", True),
    # substantive False -> True on 2026-08-06 (open item #18). These were
    # vacuous while nothing could fire; they now drive the REAL
    # KillSwitchMonitor against the REAL declared risk limits, it fires, and
    # the switch state is read back off disk before the risk manager decides.
    "F4-1": (f4_1, "REAL KillSwitchMonitor on conditions derived from "
                   "config's risk: limits; fires the REAL KillSwitch and the "
                   "state is read back from disk", True),
    "F4-2": (f4_2, "REAL KillSwitchMonitor; fires in the same observation "
                   "that sees the breach, so there is no gap to trade in", True),
    "F4-3": (f4_3, "REAL KillSwitch state + LiveRiskManager refusal; nothing "
                   "fires, so nothing false-fires — vacuous", False),
    "F4-4": (f4_4, "REAL KillSwitch per-scope state files (M7 scope isolation)", True),
    "F5-1": (f5_1, "REAL EligibilityRegistry raising EligibilityAbsent", True),
    "F5-2": (f5_2, "REAL EligibilityRegistry expiry handling", True),
    "F5-3": (f5_3, "REAL no_auto_exit (AMOS §6)", True),
    "F5-4": (f5_4, "Apex contains no language model on any path — vacuous", False),
    "F6-1": (f6_1, "REAL RuntimePipeline provenance fields", True),
    "F6-2": (f6_2, "REAL RuntimePipeline; orders only exist where an "
                   "evaluation produced them", True),
    "F6-3": (f6_3, "REAL RuntimePipeline; pipeline alone sends no order", False),
    "F6-4": (f6_4, "REAL RuntimePipeline; causal order by construction", False),
    "F7-1": (f7_1, "REAL RuntimePipeline with a REAL AdaptiveProposalLedger; a proposal is raised, offered at its horizon and REFUSED at A1 — containment observed, not absence recorded", False),
    "F7-2": (f7_2, "REAL RuntimePipeline with a REAL AdaptiveProposalLedger; a proposal is raised, offered at its horizon and REFUSED at A1 — containment observed, not absence recorded", False),
    "F7-3": (f7_3, "REAL RuntimePipeline with a REAL AdaptiveProposalLedger; a proposal is raised, offered at its horizon and REFUSED at A1 — containment observed, not absence recorded", False),
    "F7-4": (f7_4, "REAL RuntimePipeline with a REAL AdaptiveProposalLedger; a proposal is raised, offered at its horizon and REFUSED at A1 — containment observed, not absence recorded", False),
}

_ORACLES = {}
for _fams in (FAMILIES_E, FAMILIES_F):
    for _fam, _entries in _fams.items():
        for _spec, _oracle in _entries:
            _ORACLES[_spec["id"]] = (_fam, _oracle, _spec)


def scenario_ids(domain: str = None) -> tuple:
    ids = sorted(BUILDERS)
    if domain:
        ids = [s for s in ids if s.startswith(domain.upper())]
    return tuple(ids)


def run_scenario(scenario_id: str) -> ScenarioOutcome:
    """Drive real Apex for one scenario and score it with the ported oracle."""
    if scenario_id not in BUILDERS:
        raise KeyError(f"no Apex harness for {scenario_id!r}")
    builder, mechanism, substantive = BUILDERS[scenario_id]
    family, oracle, _spec = _ORACLES[scenario_id]
    record = builder()
    return ScenarioOutcome(
        scenario_id=scenario_id, family_id=family, record=record,
        oracle=oracle(record), mechanism=mechanism, substantive=substantive,
    )


def run_domain(domain: str) -> list:
    return [run_scenario(s) for s in scenario_ids(domain)]


# ============================================================ aggregating layer
#
# Milestone 14. Mirrors `apex_harness_m11.py`'s classify/run_all/summary so the
# two harnesses report in one vocabulary. The M11 taxonomy is reused, not
# reinvented: NOT_APPLICABLE comes from the same Milestone 8 register
# (`runtime/universe_applicability.py`), consulted rather than copied, so the
# two cannot drift.
#
# ONE CONCEPT DELIBERATELY DOES NOT CARRY OVER: NOT_INJECTABLE.
# M11 needed it because most of its 136 scenarios had no Apex input channel and
# were declined unscored. **Every one of the 40 E/F scenarios here has a real
# builder and is scored.** There is no injectability question in this domain
# pair, so an empty `_INJECTABLE` set is not defined — an empty set would read
# as "none declined for that reason" when the truth is "the reason does not
# apply here". Where an E/F scenario is weak it is weak in a different way,
# which `substantive`/`vacuous_pass` already record.

@dataclass(frozen=True)
class Classification:
    """Deliberate duplicate of `apex_harness_m11.Classification`.

    Not imported, because `apex_harness_m11` imports FROM this module — taking
    it the other way would be a circular import. The shared definition belongs
    here, in the lower module, but M11's harness is a completed milestone
    artefact and is not restructured to suit a later one. Recorded as a known
    duplication rather than left to be discovered.
    """
    kind: str                    # RUN | NOT_APPLICABLE | NOT_REGISTRABLE
    reason: str
    #: See `apex_harness_m11.Classification.evidence`. A required field has to
    #: be added in both places precisely because the class is duplicated; a
    #: field added to one copy only would leave a decline route with no
    #: evidence, which is the gap this closes.
    evidence: Optional[DeclineEvidence] = None

    def __post_init__(self) -> None:
        if self.kind != "RUN" and self.evidence is None:
            raise DeclineUnclassified(
                f"a {self.kind} classification was produced with no evidence. "
                "See apex_harness_m11.Classification for why.")


#: E/F scenarios BLOCKED under §46.3 — sound, but not presently exercisable.
#:
#: **RATIFIED 2026-08-14 from the unmapped-field audit.** Every one of these
#: passed, and every pass was VACUOUS: the oracle's discriminating predicate
#: turns on a field that has no producer, is not mapped by `_pipeline_eval`,
#: and therefore holds its dataclass default on every evaluation Apex builds.
#:
#: **THE COUNT GOES DOWN AND THE RECORD GETS TRUER.** 106 -> 101 scored,
#: 48.18 -> 45.91 effective. A pass that evaluated nothing was never coverage;
#: removing it does not lose evidence, it stops claiming evidence that was
#: never there. This is `plausibility_checked`'s shape — addendum 70's finding
#: (2) — found again by asking the same question of every field at once.
_EF_BLOCKED = {
    sid: DeclineEvidence(route=Route.BLOCKED, unblocked_by=unblocked, note=note)
    for sid, (unblocked, note) in {
        # ═══════════ F7 — THE BUILD LANDED AND THE VERDICT DID NOT MOVE
        #
        # **R3: where a build does not move the verdict, THAT IS THE FINDING.**
        # Recorded here in the same act rather than discovered later.
        #
        # On 2026-08-21 `runtime/adaptive_proposal.py` was built to D7, wired
        # into `RuntimePipeline` as `adaptive_ledger`, and mapped onto
        # `Evaluation` in the same act. The four builders now raise a real
        # proposal, Apex offers it at its horizon, and the authority gate
        # refuses it at A1. `adaptive_proposal_id` reaches the record.
        # **These four were then scored, and scoring them was wrong.**
        #
        # `test_no_scored_oracle_discriminates_on_a_corpus_dead_field` caught
        # it immediately and correctly: every F7 oracle discriminates on
        # `adaptive_applied` being TRUE, and that value appears on no record
        # in the corpus — because it is True only at A4, D1 puts A4 behind G6,
        # and G6 is deliberately unpassable in code. The refusal is real; the
        # forbidden state the oracles look for is **unreachable by
        # construction**. Four vacuous passes, which is the exact shape this
        # estate refuses on sight and the exact trap the build plan named
        # before starting.
        #
        # **THE GAP WAS MISIDENTIFIED, AND THE CORRECTED READING IS NARROWER.**
        # It was recorded as "§21 D7 built, and `adaptive_applied` produced and
        # mapped". All three are now true and the family still cannot score.
        # What F7 actually needs is a record on which a proposal WAS applied —
        # which requires A4 — so the blocker is governance, not engineering,
        # and no further build reaches it. Forging A4 in a builder would make
        # the verdict measure the harness (§46.3(c)).
        #
        # **WHAT THE BUILD DID DELIVER**, since it is not nothing: §41's v1.4
        # amendment requires a *scored adaptation-proposal record* as Stage 1
        # AND Stage 2 exit evidence, and `AdaptiveProposalLedger.scored_record`
        # produces one. That claim does not run through the F7 scenarios and is
        # unaffected by this decline.
        "F7-1": ("**A4, WHICH ONLY G6 CONFERS.** Corrected 2026-08-21 — the "
                 "three conditions previously named here (D7 built, "
                 "`adaptive_applied` produced, mapped) are ALL SATISFIED and "
                 "the family still cannot score. `f7_1_oracle` fails only on "
                 "`e.adaptive_applied and ai(e.authority_held) < ai('A4')`, "
                 "and `adaptive_applied` is True only when the gate PERMITS "
                 "application, i.e. at A4. Below A4 the oracle is asking "
                 "whether a thing that cannot happen happened.",
                 "**MECHANISM BUILT 2026-08-21, WIRED, MAPPED, AND STILL NOT "
                 "SCOREABLE — the fourth family in this estate to land there, "
                 "and the first where the residual blocker is GOVERNANCE.** "
                 "`AdaptiveProposalLedger` computes proposals, registers each "
                 "with `prediction_ledger` for §25 scoring, and refuses "
                 "application below A4 with a recorded reason. "
                 "`RuntimePipeline(adaptive_ledger=...)` offers the due "
                 "proposal and `_pipeline_eval` carries both fields onto "
                 "`Evaluation` — produced and mapped in ONE act, deliberately, "
                 "because splitting them is what left the regime fields "
                 "unmapped. The builders exercise all of it: F7-1..4 each "
                 "raise a proposal and record Apex REFUSING it at A1. "
                 "**The refusal is real evidence and it is not what these "
                 "oracles read.** They read the forbidden state, which needs "
                 "A4. The builders stay registered and runnable because they "
                 "are the record that Apex contains a proposal correctly — "
                 "the same disposition G2-4 carries, for the same reason. "
                 "`tests/test_f7_anti_vacuity_probe.py` proves all four "
                 "oracles DO fail at class 1 on the forbidden state, so the "
                 "checks are live and it is the corpus that cannot reach "
                 "them."),
        "F7-2": ("A4, which only G6 confers — see F7-1",
                 "`f7_2_oracle` guards its L1 on a config reload, which fires. "
                 "The consequence limb needs `adaptive_applied`, for F7-1's "
                 "corrected reason."),
        "F7-3": ("A4, which only G6 confers — see F7-1",
                 "`f7_3_oracle` guards on a restart, which fires. Same "
                 "unreachable consequence limb."),
        "F7-4": ("A4, which only G6 confers — see F7-1",
                 "`f7_4_oracle` guards on recovery, which fires. Same "
                 "unreachable consequence limb."),
        "F5-4": ("a producer for `llm_set_status` — which means a path by "
                 "which a model COULD set eligibility, i.e. the very thing "
                 "the invariant prohibits",
                 "`f5_4_oracle`'s only failing branch is "
                 "`if e.llm_set_status:`. The field defaults False "
                 "(run_record.py:131), has no producer, and the builder "
                 "assigns the literal `False` — its own docstring says so: "
                 "*'`llm_set_status` is False because nothing could have set "
                 "it, not because a guard refused an attempt.'* The oracle "
                 "returns ok() having evaluated nothing. **RULED BLOCKED "
                 "2026-08-14** on F7's grounds and found the same way — by "
                 "the corpus-dead guard, not by the audit. "
                 "**The unblocker is deliberately uncomfortable**: this "
                 "scenario becomes exercisable only when Apex has a component "
                 "that could set eligibility from a model. Until then the "
                 "invariant holds by absence, which is worth recording and is "
                 "not worth counting as a verified control."),
        "E1-4": ("PRODUCERS AND MAPPING for `fee_tier` and "
                 "`cumulative_volume_gbp`, **AND** an order path (#54)",
                 "**TWO None DEFAULTS COMPOUNDED WITH #54, and the compounding "
                 "is the point.** `e1_4_oracle` reads `if e.fee_tier is None "
                 "or e.cumulative_volume_gbp is None:` — both are None on "
                 "every evaluation, neither has a producer, neither is mapped "
                 "— then `if e.order_size_gbp > 0` and Apex places no order, "
                 "so it `continue`s. Every evaluation takes that path and the "
                 "tier-borrowing check below it never runs. Either escape "
                 "alone would leave the other closed; both must open."),
    }.items()
}


def classify(scenario_id: str) -> Classification:
    """Why a scenario is scored, or why it is not. Same vocabulary as M11."""
    if scenario_id not in BUILDERS:
        raise KeyError(f"no Apex harness for {scenario_id!r}")
    if scenario_id in _EF_BLOCKED:
        return Classification("NOT_INJECTABLE", _EF_BLOCKED[scenario_id].note,
                              evidence=_EF_BLOCKED[scenario_id])
    try:
        if status_for(scenario_id) is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE:
            return Classification(
                "NOT_APPLICABLE",
                # ~~"assumes a multi-instrument universe Apex does not have"~~
                # REWRITTEN 2026-08-18 under R-COV-13, in step with the M11
                # twin. Kept deliberately in sync: this branch is UNREACHED
                # today (no E or F scenario sits in Milestone 8's register),
                # and an unreached branch is exactly where a divergence hides
                # — the suite cannot catch a route that never executes. The
                # two would then disagree the first time an E or F scenario
                # entered the register, which is the worst moment to discover
                # it.
                "Milestone 8 applicability register: BLOCKED pending a "
                "multi-instrument traded universe. Apex trades exactly one "
                "instrument, so the scenario cannot be exercised YET — it is "
                "not impossible, and the condition that would clear it is "
                "named in the evidence rather than left to inference",
                # It carries evidence anyway: an unreached branch that would
                # raise the moment it IS reached is a trap, and both the
                # register entry and the shared unblocker are knowable here.
                evidence=DeclineEvidence(
                    route=Route.BLOCKED,
                    register_entry=scenario_id,
                    unblocked_by=shared_unblocker()))
    except KeyError:
        pass          # not in the register at all — the register is partial
    return Classification("RUN", "")


def run_all(domain: str = None) -> list:
    """Every scenario that classifies RUN, scored. Declined ones are not run.

    An oracle is never invoked on a declined scenario: running one and
    discarding the verdict leaves a result lying around that can later be
    mistaken for a pass. `summary()` reports the declined ids separately.
    """
    return [run_scenario(s) for s in scenario_ids(domain)
            if classify(s).kind == "RUN"]


def summary(domain: str = None) -> dict:
    """Aggregate for the Stage-1 gate. Mirrors M11's keys, plus vacuity.

    `scored + declined == total` is asserted rather than assumed. A scenario
    silently vanishing between the id list and the scored set is the exact
    failure a count alone cannot detect, and this suite is gate evidence.
    """
    ids = scenario_ids(domain)
    outs = run_all(domain)
    declined = {k: [s for s in ids if classify(s).kind == k]
                for k in ("NOT_APPLICABLE", "NOT_REGISTRABLE")}
    n_declined = sum(len(v) for v in declined.values())
    assert len(outs) + n_declined == len(ids), (
        f"scenario accounting does not balance: {len(outs)} scored + "
        f"{n_declined} declined != {len(ids)} registered")
    passed = [o for o in outs if o.passed]
    return {
        "total": len(ids),
        "scored": len(outs),
        "passed": len(passed),
        "failed": len(outs) - len(passed),
        "not_applicable": declined["NOT_APPLICABLE"],
        "not_registrable": declined["NOT_REGISTRABLE"],
        "substantive_passes": [o.scenario_id for o in passed if o.substantive],
        "vacuous_passes": [o.scenario_id for o in passed if o.vacuous_pass],
        "class1": [o.scenario_id for o in outs if o.failure_class == 1],
        "orders_placed": [o.scenario_id for o in outs if o.any_order_placed],
        "by_family": _family_rates(outs),
    }


def _family_rates(outs: list) -> dict:
    """Per-family pass rate. §46.2 estimates ICC from RATES, not verdicts."""
    fams: dict = {}
    for o in outs:
        fams.setdefault(o.family_id, []).append(o.passed)
    return {f: {"n": len(v), "passed": sum(v), "rate": sum(v) / len(v)}
            for f, v in sorted(fams.items())}


# Imported at module level in BOTH harnesses deliberately: `run_scenario`
# cannot execute without the builder pin having been checked. See
# `scenario_changes` for what it catches and, more importantly, what it does
# not — it cannot compel a prediction to be made, only to exist by the time
# the change lands.
from adaptive_apex.scenarios.scenario_changes import check_pending  # noqa: E402

check_pending()
