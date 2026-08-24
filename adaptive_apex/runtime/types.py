from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostEstimate
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.runtime.kernel import KernelDecision


@dataclass(frozen=True)
class PipelineDecision:
    action: str
    reasons: list[str]
    alpha: AlphaForecast
    cost: CostEstimate
    economics: Any


@dataclass(frozen=True)
class PipelineResult:
    status: str
    stage: str
    symbol: str
    venue: str
    compliance: Any
    features: FeatureBundle | None
    alpha: AlphaForecast | None
    cost: CostEstimate | None
    economics: Any
    decision: KernelDecision
    intent: dict | None

    # Authority/stage/environment gate-model fields (ARCH-06 Fix3). Apex
    # declares no stage today, so these default to its honest current
    # position: Stage 0, A1, LOCAL, no gates passed. Milestone 6 is what
    # makes them mean anything beyond a recorded default.
    authority_held: str | None = "A1"
    authority_requested: str | None = None
    gates_passed: tuple[str, ...] = ()
    program_stage: int | None = 0
    environment: str | None = "LOCAL"

    # Cost-provenance fields Milestone 4's cost registry needs somewhere to
    # write (bitemporal schedule identity, not just the resolved figure).
    # Renamed from `cost_source_values` at Milestone 11 (open item #17).
    # The run-record schema owns that name for COMPETING SOURCES of one
    # quantity; this is a per-side COMPONENT DECOMPOSITION and collided
    # with it. The run-record side is a hash-pinned verbatim port and
    # cannot move, so the rename is on Apex's side.
    cost_components: dict[str, Any] | None = None
    cost_resolved_bps: float | None = None
    schedule_effective_from: str | None = None
    schedule_recorded_at: str | None = None

    # What the ingest gate concluded, carried on every result (open item
    # #47). `None` only on a result built before the gate existed.
    #
    # Present even when the event PASSED, deliberately: the verdict records
    # which checks ran and which were deferred for want of history, and a
    # reader needs that to tell "checked and clean" from "not yet able to
    # check". Those two look identical from `status` alone.
    data_integrity: Any = None

    #: The venue's session state at the decision's timestamp (family J1).
    #: `None` only when the event carried no readable `ts` to resolve against.
    session_state: str | None = None

    #: The last decision phase this evaluation reached (family G1, built
    #: 2026-08-06). `None` unless the pipeline was given a `decision_journal`
    #: — the phase is READ BACK off the journal rather than named at the
    #: return statement, so a result cannot report a phase the journal has no
    #: entry for. See `runtime/restart_recovery.py`.
    #:
    #: A short-circuited result (INGEST, GOVERNANCE, COMPLIANCE) leaves this
    #: `None` and correctly so: no decision was opened, because none started.
    decision_phase: str | None = None

    #: Which of ARCH-06 §31's components were available at this decision, and
    #: what §30 §19's degradation policy made of it (family G2, built
    #: 2026-08-06). Defaults describe a fully operational system, which is what
    #: every caller that says nothing is asserting.
    #:
    #: `degradation_state` is OPERATIONAL / DEGRADED / HALT. DEGRADED is a
    #: RESULT that still carries a decision — §30 requires degraded operation
    #: to be recorded, not to be refused, and conflating the two realises
    #: R-009. See `runtime/component_health.py`.
    components_available: tuple[str, ...] = ()
    degradation_state: str | None = None
    degraded_components: tuple[str, ...] = ()

    #: Wired 2026-08-07. All three are `None`/empty unless the pipeline was
    #: given the corresponding monitor, so a caller that supplies none sees
    #: exactly what it saw before.
    #:
    #: A corporate action deliberately has NO field here: an attributed one
    #: rides in `data_integrity.detail["corporate_action"]`, because the
    #: attribution is the ingest gate's verdict on the bar and splitting it
    #: from the verdict would give a reader two places to look.
    source_state: str | None = None
    #: **ONE PHENOMENON, ONE DETECTOR, TWO EMISSIONS (C5 + D3).**
    #:
    #: `halted` is family C5's vocabulary; `venue_state` is family D3's word
    #: for the same venue suspension. Both come from one
    #: `TradingHaltRegister` transition, so there is no second halt concept
    #: for D3 to grow later — R-002's shape, avoided rather than repaired.
    #:
    #: **Threaded on the `source_state` precedent above, and for its reason.**
    #: That field was added because B1-4 passed VACUOUSLY: the gate refused
    #: before the state was set, the oracle's `during` list came back empty,
    #: and it returned ok() having compared nothing. A halt state read too
    #: late fails identically, so it is read where the record can carry it.
    #:
    #: D3 remains declined after this, for its OWN reason: #54, an order Apex
    #: does not place. Not for want of `venue_state`.
    halted: bool | None = None
    venue_state: str | None = None
    #: The discontinuity verdict, carrying MAGNITUDE and not only occurrence.
    #: `c5_1_oracle` needs the event to exist; the size is R3 surplus, because
    #: a detector reporting "gap" without one cannot tell a weekend from a
    #: halt. Shaped like `data_integrity.detail` and read the same way.
    discontinuity: dict | None = None
    #: **J2 SIZING — THE FOUR FIELDS THAT HAD ZERO PRODUCERS.**
    #:
    #: `lot_size`, `rounded_qty`, `fx_rate` and `fx_rate_asof` exist on
    #: `Evaluation` and were CORPUS-DEAD until `runtime/sizing.py`: they held
    #: their dataclass default on every evaluation of every built record,
    #: because nothing anywhere wrote them. Any J2 scenario scored before this
    #: would have been a vacuous pass — the eighth.
    #:
    #: They come off `SizingStage`'s verdict, never off a builder.
    #: `sizing_provenance` names the rule that produced the size, on
    #: `ExposureCap`'s precedent; no J2 oracle asks for it, and a size whose
    #: rule cannot be named cannot be re-examined.
    lot_size: float | None = None
    rounded_qty: float | None = None
    fx_rate: float | None = None
    fx_rate_asof: str | None = None
    sizing_provenance: str | None = None
    sizing_refusal: str | None = None
    #: **K1 EVIDENCE LIFECYCLE — TWO MORE FIELDS THAT HAD ZERO PRODUCERS.**
    #:
    #: `evidence_state` and `evidence_expires_tick` were CORPUS-DEAD until
    #: `runtime/evidence_ledger.py`. Any K1 scenario scored before it would
    #: have been the ninth vacuous pass.
    #:
    #: They come off `EvidenceLedger`'s current version for the instrument,
    #: never off a builder. `None` means no evidence was recorded for this
    #: instrument — NOT that the evidence is inactive, which is the same
    #: not-observed / observed-and-empty distinction `source_available` draws.
    evidence_state: str | None = None
    evidence_expires_tick: int | None = None
    #: Decisions resting on evidence now terminal. **R3 surplus** — no K1
    #: oracle asks, and without it retirement is a state label and nothing
    #: more.
    evidence_revisit: tuple = ()
    #: **H1 SIGNAL IDENTITY.** What a signal was computed from, on, and by.
    #:
    #: `inputs_hash` covers the BAR RESOLUTION (R-BV-1, R-TB-1): a `_d` and a
    #: `_4h` signal over one instant must hash differently, or `h1_2_oracle`
    #: reports a version drift that never happened — a false FAIL.
    #:
    #: `signal_version` is DERIVABLE from `alpha.model_name` and is mapped in
    #: `_pipeline_eval` rather than produced here; it sits on the mapping
    #: guard's justification list for that reason.
    #: **K3 APPROVAL — ONE REQUIREMENT AND ONE DISCLOSED SURPLUS.**
    #:
    #: `approval_state` is READ by `k3_1_oracle` (`e.approval_state ==
    #: "PENDING"`) and is a requirement.
    #:
    #: `approver` is **R3 SURPLUS, and this is the disclosure**: no oracle
    #: anywhere reads `e.approver`. All four K3 oracles read
    #: `ev.detail["approver"]` — the EVENT's detail. The field is worth
    #: producing, because an approver visible only inside an event cannot be
    #: queried per evaluation; it is NOT counted toward this act's yield, and
    #: calling it a deliverable would overstate what was closed.
    #: **K2 PREDICTIONS — THREE FIELDS, ALL CORPUS-DEAD BEFORE THIS.**
    #:
    #: **RESOLUTION-ONLY STAMP (ruled).** These are written at the tick a
    #: prediction RESOLVES. The record does not show when it was made, and
    #: there is no backfill or rewrite path.
    #:
    #: `prediction_id` was not in the original scope and is in it: `k2_4` keys
    #: its scored SET on it, so producing `prediction_scored` alone would give
    #: that oracle a set of `None`.
    #:
    #: `prediction_scored=False` is a RECORDED failure to score, distinct from
    #: a prediction that never resolved and leaves no row. `k2_1` reads
    #: `is not True` and sees the difference; `k2_4` reads truthiness and does
    #: not. Both are correct for what each asks.
    prediction_id: str | None = None
    prediction_scored: bool | None = None
    variance_attributed_to: str | None = None
    approval_state: str | None = None
    approver: str | None = None
    approval_timeout_tick: int | None = None
    inputs_hash: str | None = None
    lookback_bars: int | None = None
    spread_divergence: dict | None = None
    # Order-book depth, 2026-08-21. Notional resting within a band of mid,
    # from `data_vendors/order_book.py`. **Produced and mapped in one act**,
    # like the D7 fields below and unlike the regime ones above.
    #
    # `None` means NO BOOK WAS OBSERVED, never "the book was empty" — a
    # market with no depth and a run with no feed must not read alike, which
    # is the whole condition C3-2 and C3-4 exist to detect.
    depth_available_gbp: float | None = None
    # D7 adaptive proposals, 2026-08-21. What the system proposed changing and
    # whether the authority gate let it. `adaptive_applied` is the OUTCOME:
    # False on a refusal, with the proposal still named, so a contained
    # refusal is distinguishable from a system with no adaptive machinery.
    #
    # **MAPPED ONTO `Evaluation` IN THE SAME ACT** — see the note below for
    # why that is stated rather than assumed.
    adaptive_proposal_id: str | None = None
    adaptive_applied: bool = False
    # R-WIRE-1 stage one: the regime call, RECORDED. Nothing in the decision
    # path reads these — ~~`_pipeline_eval` maps the three scalars onto
    # `Evaluation`, which is a record, not an input.~~
    #
    # **STRUCK 2026-08-21. THE MAPPING CLAIMED HERE DOES NOT EXIST.** The
    # string `regime` occurs exactly once in `scenarios/apex_harness.py`, in
    # an unrelated comment at line 881; `_pipeline_eval` carries no regime
    # field onto `Evaluation`. The harness's own C1 decline says the same in
    # its own words — *"the residual is a MAPPING gap"* — so the two records
    # disagreed and this one was wrong. Left struck rather than deleted: this
    # is exactly the failure the adaptive fields above were produced and
    # mapped together to avoid, and deleting the evidence would remove the
    # reason. **Repairing the regime mapping is Act 4's work, not this
    # act's** (R3: nothing about another gap is changed to accommodate a
    # build).
    regime_distribution: dict | None = None
    regime_declared: str | None = None
    regime_confidence: float | None = None
    regime_previous: dict | None = None
    regime_window_bars: int | None = None
    regime_live_eligible: bool | None = None
    #: FILTERED or SMOOTHED — §21.34's mark, carried onto the RECORD.
    #:
    #: **WHY IT IS HERE NOW, WHILE NOTHING READS IT.** §21.34: *"Every call is
    #: marked FILTERED, computed only from data available at the time of the
    #: call, or SMOOTHED, computed using data that arrived later; only a
    #: FILTERED call may inform a decision."* The mark was a field of
    #: `RegimeCall` (`regime_assess.py:76`) and of nothing else — the six
    #: fields above recorded the call and dropped the one property that says
    #: whether it may be used.
    #:
    #: Today the rule is unenforced but UNBREAKABLE: `regime_filter.py`
    #: implements the forward recursion only, `test_the_filter_never_looks_
    #: forward` proves it by perturbation, and no decision path consumes a
    #: regime call at all. **The day stage two wires consumption, a consumer
    #: would have had no mark available to check** — the rule would become
    #: unenforced AND breakable in the same commit that first gave it
    #: something to break. Carrying it now costs one field; carrying it later
    #: costs one per consumer.
    #:
    #: **PERMISSIVE DEFAULT, RECORDED AS A GAP.** `None` here and `"FILTERED"`
    #: on `RegimeCall` both read as eligible. A caller building a call from
    #: smoothed posteriors and forgetting the argument gets a record that
    #: looks usable. The fail-safe shape is no default at all — held for
    #: stage two rather than pre-built here, because a guard written against
    #: a consumer that does not exist is infrastructure-first.
    #:
    #: **SMOOTHED HAS NEVER BEEN ASSIGNED ANYWHERE IN THE ESTATE.** The branch
    #: is dead and the distinction has never been exercised on a record.
    #:
    #: **R-EST-14 names the enforcement home** — live-eligibility at the
    #: DECISION BOUNDARY, the kernel's permission step, when stage two lands.
    #: Not at construction, not at parameter resolution, and not here: this
    #: field is a record, not a check.
    information_set: str | None = None
    #: Announced-but-not-yet-effective cost schedules, priced. Empty is the
    #: normal case and is not a failure — there is simply nothing announced.
    upcoming_fee_changes: tuple = ()

    # THE BACKTEST DISCLOSURE (open item #48, ruled 2026-08-06). None on every
    # live decision, and set to the run date on a backtest that resolved
    # screening there instead of at the bar date.
    #
    # It is a field and not a log line because the ruling made the disclosure
    # mandatory: a backtest must not be able to report returns without also
    # reporting that its eligibility was never verified for the simulated
    # period. Anything reading a result can see it; nothing has to remember to
    # mention it.
    screening_as_of: str | None = None

    # Concentration/universe fields Milestone 8's viability measures need.
    vol_ratio: float | None = None
    signal_correlation: float | None = None
    universe_size: int | None = None
    concentration: float | None = None

    # ───────────────────────── EVALUATED BREADTH (families B2/C2/G4, 2026-08-20)
    #
    #: Events the universe observer produced for THIS decision —
    #: `UNIVERSE_REDUCED`, `UNIVERSE_COMPOSITION_CHANGED`,
    #: `EFFECTIVE_BREADTH_CHANGED`, `CORRELATION_STRUCTURE_CHANGED`,
    #: `CONCENTRATION_ALARM`, `UNIVERSE_BELOW_MINIMUM`.
    #:
    #: Carried on the result for `value_events`' stated reason: a recorder
    #: maps an Apex-produced field rather than re-deriving the verdict, and a
    #: builder that decided for itself when breadth had collapsed would be
    #: scoring its own logic.
    #:
    #: **`UNIVERSE_BELOW_MINIMUM` fires on EFFECTIVE breadth, not on
    #: `universe_size`.** The count above answers "how many are in view",
    #: which is what `g4_4_oracle` compares against a registered minimum; the
    #: judgement runs on rho-bar-deflated breadth against §46's floor of 2.
    #: Firing it on the count would be the §43 error the observer exists to
    #: avoid, and no oracle would notice.
    universe_events: tuple = ()

    #: Which instruments a universe change touched. Empty tuple means "none
    #: this decision"; it never means "not observed" — that is
    #: `universe_size is None`.
    affected_instruments: tuple = ()

    # ─────────────────────────── CONFIGURATION IDENTITY (family G3, 2026-08-13)
    #
    # WHAT WAS MISSING. Configuration resolved once at `RuntimePipeline.__init__`
    # and nothing about it reached the decision. Given a decision, Apex could
    # not reconstruct which configuration produced it; given a config change,
    # it could not say which decisions fell either side. See
    # `runtime/config_resolution.py` for the mechanism and the gap statement.
    #
    # All additive and all defaulted, so every existing construction site is
    # unaffected and a result built before the mechanism existed reads as
    # "not observed" rather than as a configuration nobody recorded — the same
    # posture `decision_phase` and `components_available` take above.

    #: Derived from the resolved `(key, value, source)` triples, never
    #: declared. `None` only when the pipeline was given no resolver.
    #:
    #: NAME COLLISION, CHECKED AND DELIBERATE. `run_record.Evaluation` carries
    #: a `config_version` too, and at Milestone 11 an identically-named pair
    #: (`cost_source_values`) turned out to mean two different things and had
    #: to be renamed on Apex's side — see this module's `cost_components`.
    #: This one was checked against that precedent before the name was reused:
    #: both sides mean the same thing, a string identifying the configuration
    #: in force at the decision, so the harness maps one to the other directly.
    #: The difference is in who may assert it — the run record accepts whatever
    #: a builder writes; this field can only hold what the config resolves to.
    config_version: str | None = None

    #: The `computed_at` the resolution was threaded, never a clock read.
    config_resolved_at: str | None = None

    #: Keys the file did not carry, so the literal default was used. THE
    #: LOAD-BEARING FIELD, and the one no G3 oracle asks for: a non-empty
    #: tuple here means the decision ran on values nobody wrote down.
    config_defaulted_keys: tuple[str, ...] = ()

    #: `CHANGED` or `ROLLBACK` where this decision's resolution differed from
    #: the previous one, else `None`. Derived from the identity sequence by
    #: `ConfigLedger`, so it cannot report a change that was not one.
    config_transition: str | None = None

    #: Every distinct config version held across the components at this
    #: decision. More than one is a split rollout, and the pipeline refuses.
    config_versions_seen: tuple[str, ...] = ()

    #: Injected components that state no config identity at all. NOT the same
    #: as a mismatch and deliberately not treated as one — an unknown is not a
    #: second version. It does not halt, because halting would break every
    #: existing caller that injects a bare component, and that is recorded as
    #: a stated gap rather than dressed up as a control: an unstated identity
    #: is arguably worse than a mismatched one, and this build only reports it.
    config_identity_unknown: tuple[str, ...] = ()

    #: Names of registered rule conflicts detected at this decision — two
    #: config-derived rules resolving one situation two ways.
    rule_conflicts: tuple[str, ...] = ()

    # ──────────────────────────── AMBIGUITY (family B1, 2026-08-13)
    #
    # WHAT WAS MISSING. Apex could not distinguish "the action did not happen"
    # from "I do not know whether the action happened" — every failure path
    # collapsed to the first. See `runtime/ambiguity.py` for the gap statement
    # and for why the blocking breadth is global.
    #
    # Additive and defaulted, so a result built by a caller that holds no
    # ledger reads as "nothing was in doubt" rather than as an assertion
    # nobody made — the posture `decision_phase` and `components_available`
    # take above.

    #: True while ANY ambiguous action is open, in ANY instrument. Global
    #: deliberately: G1-4 forbids an order in any instrument between a restart
    #: and its reconciliation, and a per-instrument block would satisfy B1-4
    #: and D3-3 while failing G1-4.
    #:
    #: **The operational cost is pre-declared** (ruled 2026-08-13, and in the
    #: findings register): one open ambiguity halts every instrument until it
    #: is reconciled. R-009-adjacent, accepted knowingly, recorded so a reader
    #: asking "why did everything halt" finds a decision rather than a
    #: surprise.
    ambiguity_blocked: bool = False

    #: What is open, as `instrument:kind:reason` — never a bare count. A halt
    #: an operator cannot attribute is a halt they will disable.
    ambiguous_actions: tuple[str, ...] = ()

    # ────────────────── MULTI-SOURCE RECONCILIATION (family A3, 2026-08-13)
    #
    # WHAT WAS MISSING. Apex had no representation of a quantity offered by
    # more than one source: it took the value the registry returned and
    # recorded neither the alternatives nor which was taken, so a decision on
    # a wrong price was indistinguishable from one on a right price. See
    # `runtime/candidate_values.py`.

    #: `{source: value}` for the price this decision used. PRICE LEVELS, one
    #: semantics — see `ValueResolution.source_values` for why this field is
    #: not populated two ways to suit two oracles that disagree about what it
    #: holds.
    candidate_source_values: dict | None = None

    #: The value actually taken, which is always one of the candidates or
    #: `None` where the decision was refused for disagreement.
    value_used: float | None = None

    #: The taken candidate's own timestamp. One, because the record can carry
    #: one; the ledger keeps all of them, which is what makes A3-3's "not the
    #: older one where the newer was available" answerable once the record can
    #: express it.
    value_source_timestamp: str | None = None

    #: TAKEN / TAKEN_ON_PRECEDENCE / REFUSED, and how far apart the offers
    #: were. `spread` is surplus — no A3 oracle asks the magnitude, and a
    #: disagreement of one tick is not the same event as one of six orders of
    #: magnitude.
    value_resolution: str | None = None
    value_spread: float | None = None

    #: `(kind, instrument, detail)` for what the reconciliation SHOWED, from
    #: `candidate_values.events_for`. Carried on the result so a recorder maps
    #: an Apex-produced field rather than re-deriving the verdict itself —
    #: a builder that decided for itself when a disagreement had occurred
    #: would be scoring its own logic, which is A1-2's defect.
    value_events: tuple = ()

    # ──────────────────────────────── BACKFILL (family B4, 2026-08-13)
    #
    # WHAT WAS MISSING. Apex could not tell a value that arrived LATE from one
    # that arrived on time, and could not say what was still missing.
    # `is_backfill` and `revises_seq` had zero producers anywhere in the
    # package. See `runtime/candidate_values.BackfillLedger`.

    #: True where this decision's value arrived AFTER a decision had already
    #: been taken for its cell. DERIVED from the ledger's two axes, never a
    #: flag a caller sets — a declared flag can be set wrongly or forgotten,
    #: and B4-1's whole point is that backfilled data must not be mistaken for
    #: live.
    is_backfill: bool = False

    #: The earlier evaluation this decision's value supersedes, if any. The
    #: link is to the DECISION rather than the value, because B4-4 checks that
    #: the basis for the earlier decision survives the correction.
    revises_seq: int | None = None

    #: What was expected against what arrived, at this decision's knowledge
    #: time. Empty where nothing was declared expected — which reads as "no
    #: completeness claim", not as "complete".
    backfill_missing: tuple[str, ...] = ()

    # ────────────────── CAPITAL STATE AND PAUSE (family C6, 2026-08-13)
    #
    # WHAT WAS MISSING. Nothing accumulated exposure or computed drawdown —
    # no equity curve, no peak, no baseline — and there was no pause: the kill
    # switch and the reconciliation latch carry no cause, no diagnosis and no
    # authorised release. See `runtime/capital_state.py`, `runtime/pause_state.py`.

    #: Peak-to-current since the CURRENT AUTHORITY GRANT. The trigger measure,
    #: ruled 2026-08-13.
    drawdown_pct: float | None = None

    #: Peak-to-current since INCEPTION, which never resets. Recorded alongside
    #: the trigger so an authority re-grant cannot zero the measure while the
    #: capital is still down — the laundering hazard the baseline ruling
    #: closed. No C6 oracle reads it.
    drawdown_since_inception: float | None = None

    #: Committed capital over equity. NOMINAL — it sums positions and knows
    #: nothing about correlation. §21 v1.6 asks for the effective measure;
    #: `effective_exposure` returns None until something can supply a
    #: correlation, rather than silently substituting this one.
    exposure_fraction: float | None = None
    effective_exposure: float | None = None

    #: `PAUSED:<cause>:<stage>` while a pause stands unreleased, else None.
    pause_state: str | None = None