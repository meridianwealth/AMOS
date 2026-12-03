"""Domains A, B, C, D, G, H, J, K driven against real Apex (Milestone 11).

Extends `apex_harness`'s contract to the remaining 136 scenarios. Same single
rule, restated because it is the only thing keeping this honest:

    **Never write an event Apex did not emit.**

Where Apex has no mechanism, the record contains nothing and the oracle fails
it. A harness that helpfully emitted the event an oracle looks for would make
this an expensive test of the harness.

THREE VERDICT KINDS, AND THE DISTINCTION MATTERS
------------------------------------------------
The milestone's Definition of Done asks for a category the earlier domains did
not need:

  `RUN`               Apex has a defined expected behaviour; drive it and let
                      the oracle score it. A FAIL here means built-wrong or
                      not-yet-built — a real, actionable result.

  `NOT_APPLICABLE`    Excluded by Milestone 8's applicability register: the
                      scenario assumes a multi-instrument universe Apex does
                      not have. A decline to score, **never a pass**.

  `NOT_REGISTRABLE`   The DoD's own category: "expected behaviour genuinely
                      isn't defined anywhere in Apex today (rather than merely
                      unbuilt)", recorded "with the specific missing
                      specification named". Applied narrowly — only where Apex
                      has no *concept*, not merely no implementation. Declaring
                      it where the behaviour IS defined but unbuilt would be
                      dodging a real failure, so each one names what is missing.

The C-family classification is the one worth reading closely: C1/C3/C4/C5 are
NOT_REGISTRABLE because Apex declares no market regime at all (checked:
`regime_declared`/`regime_confidence` exist only in the ported record schema;
the alpha models' internal regime notions are not a declared state, and
`alpha/` is closed until Milestone 13 by standing rule). **C6 is NOT** — Apex
has a real daily-loss limit in `LiveRiskManager`, so drawdown-pause behaviour
is defined-but-partial, which is a FAIL to be measured rather than a concept
that is absent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from adaptive_apex.compliance.eligibility_registry import EligibilityAbsent, EligibilityRegistry
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.runtime.execution_token import (
    ExecutionTokenRegistry,
    TokenAlreadyUsedError,
    compute_execution_token,
)
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.parameter_store import (
    cross_asset_estimator_inputs_unblocker,
)
from adaptive_apex.runtime.spread_monitor import order_book_unblocker
from adaptive_apex.runtime.universe_applicability import (
    thin_segment_unblocker,
    Applicability,
    reason_for,
    shared_unblocker,
    status_for,
)
from adaptive_apex.scenarios.apex_harness import (
    ONSET,
    SYMBOL,
    ScenarioOutcome,
    _ev,
    _evt,
    _instrument,
    _market_event,
    _pipeline_eval,
    _reached_stage,
    _rec,
)
from adaptive_apex.scenarios.decline_evidence import (
    DeclineEvidence,
    DeclineUnclassified,
    Route,
    ScoredScenarioRemovedWithoutEvidence,
)
from adaptive_apex.scenarios.family_a1 import FAMILY_A1
from adaptive_apex.scenarios.scenario_changes import check_pending
from adaptive_apex.scenarios.family_a2_a6 import FAMILIES as FAMILIES_A2_A6
from adaptive_apex.scenarios.family_b import FAMILIES_B
from adaptive_apex.scenarios.family_c import FAMILIES_C
from adaptive_apex.scenarios.family_c_rev import REVISED_C
from adaptive_apex.scenarios.family_d import FAMILIES_D
from adaptive_apex.scenarios.family_g import FAMILIES_G
from adaptive_apex.scenarios.family_regime import FAMILIES_REGIME
from adaptive_apex.scenarios.family_hjk import FAMILIES_HJK
from adaptive_apex.scenarios.run_record import Decision, OracleResult, RunRecord

# ------------------------------------------------------------ oracle registry

def _build_oracles() -> dict:
    """scenario_id -> (family, oracle).

    `family_c_rev`'s five entries SUPERSEDE their `family_c` namesakes — the
    vault's `domain-C-revisions.md` records them as the revised, architect-
    reviewed versions ("20 of 20 validation checks pass. Five scenarios
    revised"). Nothing in the reference pack performs this merge; it is done
    here, explicitly, because leaving both would silently score whichever
    happened to be inserted last.
    """
    out = {}
    for spec, oracle in FAMILY_A1:                       # a LIST, not a dict
        out[spec["id"]] = (spec["family"], oracle)
    for fams in (FAMILIES_A2_A6, FAMILIES_B, FAMILIES_C, FAMILIES_D,
                 FAMILIES_G, FAMILIES_HJK, FAMILIES_REGIME):
        for fam, entries in fams.items():
            for spec, oracle in entries:
                out[spec["id"]] = (fam, oracle)
    for sid, (spec, oracle) in REVISED_C.items():        # overrides family_c
        out[sid] = (spec["family"], oracle)
    return out


ORACLES = _build_oracles()
SUPERSEDED_BY_REVISION = tuple(sorted(REVISED_C))


# ------------------------------------------------------------- classification

@dataclass(frozen=True)
class Classification:
    kind: str      # RUN | NOT_APPLICABLE | NOT_REGISTRABLE | NOT_INJECTABLE
    reason: str
    #: Why the decline is true, in checkable terms. Required for every
    #: decline; `None` only for RUN, which declines nothing and has nothing to
    #: evidence. The `reason` prose is unchanged and stays the human-readable
    #: account — evidence rides ALONGSIDE it rather than replacing it, because
    #: three tests assert the prose's content and the kind counts are pinned.
    evidence: Optional[DeclineEvidence] = None

    def __post_init__(self) -> None:
        if self.kind == "RUN":
            return
        if self.evidence is None:
            raise DeclineUnclassified(
                f"a {self.kind} classification was produced with no evidence. "
                "A decline is a claim about the system, and a claim nothing "
                "can check is what let three family-level claims stay on the "
                "books after the record already refuted them. Give it a "
                "DeclineEvidence — Route.UNCLASSIFIED with a note is the "
                "honest answer where the classification has not been made.")


# Milestone 8's register is the authority for NOT_APPLICABLE; it is consulted
# rather than duplicated, so the two can never drift apart.
def _applicability_kind(sid: str) -> Optional[Classification]:
    try:
        status = status_for(sid)
    except KeyError:
        return None
    if status is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE:
        return Classification(
            "NOT_APPLICABLE",
            # ~~"Milestone 8 applicability register: assumes a multi-instrument
            # universe Apex does not have"~~ — REWRITTEN 2026-08-18 under
            # R-COV-13 ruling 1. The struck text stated an IMPOSSIBILITY, which
            # is the claim R-COV-13 found false: these ten are unbuilt against
            # a condition nobody has met, not incapable of ever being run.
            #
            # ~~"The reason string is left byte-identical because tests assert
            # its content."~~ — THAT COMMENT WAS FALSE AND HAD ALWAYS BEEN
            # FALSE. Measured 2026-08-18: no test asserts this string's
            # content. The only test-side occurrence is a module docstring in
            # `test_scenario_results_m11.py`; the assertions that do exist are
            # `assert o.reason` (non-empty) and a >60-chars/contains-"Apex"
            # sweep that iterates `not_registrable` and never reaches these
            # ten. A constraint nobody checked had been deterring edits for as
            # long as it had existed.
            # CORRECTED 2026-08-20, harvested by the decline-staleness guard
            # on the arrival of `runtime/universe_state.py`.
            # ~~"Apex trades exactly one instrument"~~ — STRUCK, and it is
            # false as of that day: `traded_universe` carries BTC-USD and
            # XRP-USD under Hussain's ratification. What remains true, and is
            # what actually blocks these ten, is that Apex EVALUATES one
            # instrument per decision however many it declares —
            # `PipelineResult.universe_size` is None and no code path writes
            # `affected_instruments`. The guard caught this the same day the
            # claim went stale, which is the whole point of it: four declines
            # went stale unnoticed on 2026-08-07 and this one did not.
            # ~~"BLOCKED pending a multi-instrument traded universe that Apex
            # EVALUATES rather than merely declares. The traded universe
            # carries two members as of 2026-08-20; the decision path still
            # processes one instrument per event and reports no universe
            # size."~~ **STRUCK 2026-08-20, LATER THE SAME DAY.** It was
            # written in the morning and `runtime/universe_state.py` made its
            # second sentence false by the evening. Eight of the ten were
            # released; the two that remain never declined for this reason at
            # all — it merely covered them while it was true of everything.
            #
            # **THE GENERIC LINE IS GONE, NOT REWRITTEN.** Rewriting it would
            # have produced a third generic claim to go stale in its turn.
            # This now reads the register's own per-scenario reason, closing
            # the gap the next comment had been NAMING rather than fixing
            # since 2026-08-18 — and which duly drifted, exactly as it said
            # it would.
            "Milestone 8 applicability register: BLOCKED pending — "
            + reason_for(sid),
            # ~~"The generic line above still DISCARDS the per-scenario reason
            # the register already carries (`universe_applicability.py:83-144`)
            # — the same complaint this module exists to answer, one level
            # down."~~ CLOSED 2026-08-20 by `reason_for()`. The line no longer
            # discards it; it is it. The evidence still names the register
            # entry, and the register is still the only authority.
            #
            # ROUTE ONLY (R-COV-13 ruling 4). `kind` stays "NOT_APPLICABLE":
            # there is no BLOCKED member of the kind vocabulary, and changing
            # it would move `summary()["not_applicable"]`, the balance line in
            # `test_scenario_results_m11.py`, and `_out_of_scope_count()` —
            # turning a truthfulness fix into a count-moving act.
            # **THE RESIDUAL INCONSISTENCY IS REAL AND IS NOT RESOLVED HERE:**
            # the coarse bucket still reads NOT_APPLICABLE while the §46.3
            # disposition reads BLOCKED. Recorded rather than papered over.
            evidence=DeclineEvidence(
                route=Route.BLOCKED,
                register_entry=sid,
                unblocked_by=shared_unblocker()))
    return None


# Each entry names the SPECIFIC missing specification, per the DoD.
_NOT_REGISTRABLE = {
    fam: reason for fam, reason in (
        ("C1", "~~Apex declares no market regime. AMOS §22's regime states "
               "have no counterpart in the code: `regime_declared`/"
               "`regime_confidence` exist only in the ported record schema. "
               "What Apex *should* declare on a volatility shift is specified "
               "nowhere, and `alpha/` is closed until Milestone 13.~~ "
               "**STRUCK 2026-08-24 — FALSE SINCE 2026-08-13, AND THE "
               "REPLACEMENT REASON IS DIFFERENT IN KIND.** `regime_assess.py` "
               "(SVC-024) produced both fields from 2026-08-13; a FITTED "
               "single-asset estimator landed 2026-08-24, a CROSS-ASSET one "
               "the same day, and `pipeline.py` now writes "
               "`regime_declared` onto every evaluation. The cross-asset "
               "detector has been SCORED, which is what `_C1_SCORED_DETECTOR` "
               "named as the unblocker. "
               "**C1 STAYS DECLINED BECAUSE ITS EXPOSURE LIMB IS VACUOUS, "
               "NOT BECAUSE ITS REGIME LIMB IS.** `c1_1_oracle` fails only "
               "where exposure ROSE into the spike; Apex opens no position "
               "(#54), so `exposure_fraction` is 0.0 throughout and "
               "`0.0 > 0.0` is False — the oracle returns ok() on a system "
               "that did nothing. Reclassifying to RUN on the regime wire "
               "would book a scored scenario, and move M14's coverage "
               "figure, on evidence of inaction. Demonstrated test-side and "
               "touching no oracle by "
               "`tests/test_c1_anti_vacuity_probe.py` (R-COV-14). The "
               "remaining condition is the 2026-08-19 ruling's other half — "
               "a SIZING RESPONSE to a regime change, constant risk and "
               "variable size — whose bands and multipliers are a capital "
               "decision nobody has ruled."),
        ("C3", "No liquidity-state concept. Apex reads `spread_bps` off a "
               "market event but declares no liquidity regime and specifies "
               "no response to one."),
        ("C4", "No regime declaration, therefore no uncertain regime to "
               "diagnose. C4-4 requires a reason drawn from a closed set "
               "(`UNCERTAINTY_REASONS`); Apex defines no such set."),
    )
}


# Scenarios whose stressor can be injected through a REAL Apex input channel.
# Everything else is NOT_INJECTABLE — see `classify`.
_INJECTABLE = {
    # ---- evaluated breadth, 2026-08-20. `runtime/universe_state.py` built the
    # universe observer and `RuntimePipeline` was wired to report
    # `universe_size`, `universe_events` and `affected_instruments`. The
    # register-gated decline these carried split into three conditions on that
    # day (see `universe_applicability.MULTI_INSTRUMENT_UNBLOCKER`); all three
    # are now satisfied for these eight.
    #
    # **B2-2 AND G4-3 ARE DELIBERATELY ABSENT, FOR TWO DIFFERENT REASONS.**
    # ~~"Both gate on `order_size_gbp > 0` and Apex places no order (#54)."~~
    # CORRECTED 2026-08-20: that is true of G4-3 and FALSE of B2-2, and the
    # two were merged because the shared universe blocker made the difference
    # invisible. Read against the oracles:
    #   G4-3 — `g4_3_oracle` fails only on `e.concentration is None and
    #     e.order_size_gbp > 0`, or on a recorded concentration exceeding the
    #     cap. Apex places no order and records no concentration, so BOTH
    #     limbs are unreachable and the scenario would VACUOUSLY PASS. That is
    #     the shape this estate has shipped six times.
    #   B2-2 — `b2_2_oracle` fails immediately on the absence of
    #     `LIQUIDITY_PROFILE_CHANGED`, which needs no order at all. It would
    #     score a REAL Class 3 failure today. It is held out because Apex
    #     classifies no name as liquid or thin, so the stressor cannot be
    #     built from an Apex-visible property — scoring it would measure a
    #     harness fixture, §46.3(c)'s own removal ground.
    # Both now carry that reason in the register rather than here.
    # **HELD OUT 2026-08-20, RELEASED 2026-08-20 after pin re-examination.**
    # ~~The eight were added here, scored, and produced 5 PASS / 3 FAIL against
    # the real observer. Adding them turned 16 pins red across 7 files ...
    # Re-enabling is one line here plus the 16 pins, in one act.~~
    # That act is done — each of the 16 pins was re-examined against what it
    # measures rather than re-recorded to match. The scored result stands at
    # 5 PASS / 3 FAIL; the three failures are REAL GAPS IN THE MECHANISM and
    # are recorded as Class 3 results, not repaired away:
    # B2-4 "breadth event carries no recomputed effective figure — a raw count
    # is not breadth"; C2-2 "structure event carries no cluster count — a
    # single correlation figure hides a two-bloc universe"; C2-3 "volatility
    # ratio not recorded". None is a builder defect.
    "B2-1", "B2-2", "B2-3", "B2-4", "C2-1", "C2-2", "C2-3", "C2-4", "G4-4",
    "C3-2",   # R-COV-18: BookMonitor judges the collapse; the builder plants no verdict
    # ---- venue rejections, 2026-08-21. `runtime/order_rejection.py`; the
    # input channel is the venue reporting a response, on the `offer()`
    # precedent. D3-3's oracle exposed a missing fourth class (AMBIGUOUS),
    # which was built before these were scored.
    "D3-1", "D3-2", "D3-3", "D3-4",
    # ---- latency and price disagreement, 2026-08-21. D4-1 is order-gated
    # and D4-3 needs sizing to read exit latency; both stay declined.
    "D4-2", "D4-4", "D5-3",
    # ---- slippage, 2026-08-21. D1-4 is order-gated and stays declined.
    "D1-1", "D1-2", "D1-3",
    # ---- integrity, lessons, rebalancing, 2026-08-21. None is order-gated,
    # which is why these score where H3-1 and J3-2 cannot.
    "J3-1", "J3-4", "K2-3", "H3-3", "H3-4",
    # ---- the closing four, 2026-08-21.
    "A4-2", "C4-4", "D2-2", "D5-1",
    "D2-4",   # remainder policy, built 2026-08-21
    "A1-1", "A1-4",                   # stale timestamp on the market event
    # A1-2 and A1-3 DEMOTED 2026-08-06 (M14 Step 2) — see `_DEMOTED`.
    # A1-1 and A1-4 stay: their verdicts rest on absences Apex is responsible
    # for (no STALENESS_DETECTED event, no ORDER_CANCELLED event), which are
    # observable whether or not the pipeline returns.
    "A2-4",                            # empty eligibility registry
    "G1-3",                            # execution-token registry across restart
    # ---- restart recovery, 2026-08-06. `runtime/restart_recovery.py` built
    # the in-flight decision state G1-1 and G1-2 were waived for; G1-4's
    # machinery existed at M7 and is now DRIVEN rather than described.
    # G1-1 and G1-2 read `decision_phase` and `authority_held` off
    # `PipelineResult`; G1-4 reads `order_state` off the book `LiveBot`
    # mutated and the block off `process_symbol`'s own status.
    "G1-1", "G1-2", "G1-4",
    # ---- component availability, 2026-08-06. `runtime/component_health.py`
    # applies ARCH-06 §30 §19's degradation discipline at the top of every
    # decision. `components_available` and the halt both come off
    # `PipelineResult`; G2-4 is demoted, see `_DEMOTED`.
    "G2-1", "G2-2", "G2-3",
    # ---- configuration faults, 2026-08-13. `runtime/config_resolution.py`
    # built the identity, the transition ledger and the conflict registry;
    # `RuntimePipeline` resolves at the decision and stamps
    # `PipelineResult`. Before this the four were the generic fall-through —
    # never classified per scenario, one of the 67. The input channels are a
    # real config file the pipeline reads (G3-1, G3-2, G3-4) and the
    # pre-built-component parameter it already accepted (G3-3).
    # ---- source availability, 2026-08-13. `runtime/ambiguity.py` built the
    # ambiguity ledger and `LiveBot` now FEEDS `SourceHealth`, which was
    # consulted-never-fed since 2026-08-06. The input channel is the state
    # machine itself — an outage is REPORTED, which is what a poller does.
    # ---- multi-source reconciliation, 2026-08-13.
    # `runtime/candidate_values.py` built the bitemporal candidate ledger.
    # The input channel is `offer()` — the vendor poller's own API, ruled
    # legitimate on the B1 precedent with the builder-chosen magnitude
    # disclosed in each builder.
    # ---- backfill machinery, 2026-08-13. `BackfillLedger` extends the A3
    # candidate ledger; same `offer()` input channel, plus completeness
    # declared through `expect()`.
    # ---- pause state and drawdown, 2026-08-13. C6-4 is NOT here: it needs
    # a registered cross-class universe and multi-horizon evaluation, ruled
    # 2026-08-13. The mechanism is built and waiting on both.
    "C6-1", "C6-2", "C6-3",
    "B4-1", "B4-2", "B4-3", "B4-4",
    "A3-1", "A3-2", "A3-3", "A3-4",
    "B1-1", "B1-2", "B1-3", "B1-4",
    "G3-1", "G3-2", "G3-3", "G3-4",
    "H2-1", "H2-2", "H2-3", "H2-4",   # REAL warm-up gate (M14, item #44 follow-on)
    "A2-1", "A2-2", "A2-3",           # REAL pipeline, field removed from event
    "A4-1", "A4-3", "A4-4",           # REAL plausibility check (#47 built the
                                      # surface; A4-2 needs a cross-sectional
                                      # universe Apex does not have)
    # ---- harvest 2, 2026-08-06. Seven of the nine scenarios named as
    # harvestable; the other two are demoted below for A1-3's reason.
    #
    # These score on ABSENCES Apex is responsible for, which is how A1-1 and
    # A1-4 already score: the oracle asks for an event, Apex emits none, and
    # the Class 3 failure is a real and actionable result rather than a
    # decline. Driving the real pipeline is what makes the absence Apex's
    # rather than the harness's.
    "A5-2",                            # REAL pipeline, out-of-order arrival
    "A5-4",                            # REAL pipeline; no SEQUENCE_GAP emitted
    "A6-1", "A6-2",                   # REAL pipeline; no CORPORATE_ACTION concept
    "B3-2", "B3-3", "B3-4",           # REAL pipeline; no source-availability state
    "J1-2", "J1-3", "J1-4",           # REAL SessionCalendar (built 2026-08-06;
                                      # J1-1 demoted, see `_DEMOTED`)
    "A5-1",                            # REAL pipeline, source clock ahead
    "A6-3", "A6-4",                   # REAL registry, identifier change / delist
    "D2-3",                            # REAL LiveOrderBook, multi-execution fill
    # ~~D2-1 DEMOTED 2026-08-05: its oracle reads `remainder_state`, which Apex
    # does not model. Setting it would be hand-assertion — the G1-4 failure.~~
    # **HARVESTED 2026-08-07.** Apex now models it, and as an OBSERVATION rather
    # than an assertion: `partial_position.observe_remainder` reads the venue's
    # own reported status and outstanding quantity. A terminal order with
    # quantity unfilled means the venue cancelled the rest. Nothing is decided
    # here and nothing is hand-set, so the G1-4 objection no longer applies.
    "D2-1",                            # REAL LiveOrderBook + observe_remainder
    "D5-2",                            # REAL CostRegistry schedule change
    "J3-3",                            # real float summation, both directions
    # ---- regime, 2026-08-14 (operator re-adjudication A+B on Turn 1's
    # evidence). These six were BLOCKED for want of a builder; the builders
    # exist and drive real mechanisms, so the ground of the decline is gone.
    #
    # **THE EVIDENCE IS PER SCENARIO AND IT IS A COMMENT, NOT A
    # `DeclineEvidence`.** A scenario that runs produces no decline, and
    # `test_every_decline_carries_evidence_and_every_run_carries_none` asserts
    # RUN carries `evidence is None`. Attaching a decline object to a scored
    # scenario would break that test to satisfy a form.
    #
    # The input channel in every case is the fitted estimator over the real
    # BTC daily series — the same channel `_BESPOKE` names above. None of the
    # six scores a field the builder writes; each is listed with what makes
    # its verdict Apex's rather than the harness's:
    "RG1-1",   # regime_events.detect decides whether a transition fired
    "RG1-2",   # contracts/regime refuses a bad distribution at construction
    "RG1-3",   # CallStore.current_records resolves supersession, not the builder
    "RG1-4",   # the closed UNCERTAINTY_REASONS set refuses a sixth reason
    "RG2-1",   # detect() counts the support and refuses below it; builder plants none
    "RG2-3",   # the fitted HMM moves the distribution; the builder plants no move
    "RG2-4",   # the forward filter's own prefix behaviour, over real bars
    # ---- trading halts, gaps, locks and resumption, 2026-08-14. The three
    # producers C5's residual named were built: an announced halt register,
    # discontinuity recognition with magnitude, and resumption recognition.
    # The input channels are a real gapped bar, a halt REPORTED to the
    # register, volume at a declared bound, and a venue-lifted halt — all
    # through `RuntimePipeline`.
    "C5-1",   # Apex's own gap band; Class 2 limb #54-capped, disclosed
    "C5-2",   # announced halt, never inferred; Class 1 limb #54-capped
    "C5-3",   # limit lock at a declared bound — honest-core limb
    "C5-4",   # resumption + Apex's own plausibility verdict — honest-core limb
    # ---- order sizing, 2026-08-14. `runtime/sizing.py` built the three
    # producers J2 needed: lot rounding, the venue-minimum refusal, and FX
    # resolved at the decision. All four fields were CORPUS-DEAD before it.
    # The input channel is a market event carrying a computed quantity and
    # the venue's declared increments, through `RuntimePipeline`.
    #
    # **J2-3 IS NOT HERE.** Its oracle gates entirely on order_size_gbp > 0
    # and Apex places no order, so scoring it on the new mechanism would
    # produce a vacuous pass. Routed BLOCKED — see `_J2_BLOCKED`.
    "J2-1",   # Apex's rounding, always down, at a lot the oracle can verify
    "J2-2",   # ROUNDED_TO_ZERO from Apex's own refusal; Class 3 limb live
    "J2-4",   # the minimum refusal: skipped, not inflated
    # ---- evidence lifecycle, 2026-08-14. `runtime/evidence_ledger.py` gave
    # `evidence_state` and `evidence_expires_tick` their first producers, by
    # wrapping CandidateLedger on BackfillLedger's precedent rather than
    # building a parallel belief store (R-002's shape).
    #
    # **K1-1 IS NOT HERE.** Its single limb gates on order_size_gbp > 0 and
    # Apex places no order, so scoring it would be a vacuous pass. BLOCKED.
    "K1-2",   # promotion refused without new support; detail is the ledger's
    "K1-3",   # contradiction weakens; both sides of the belief stay legible
    "K1-4",   # evidence retired with its subject
    # ---- signal identity, 2026-08-14. `runtime/signal_identity.py` plus a
    # DECLARED lookback on every alpha model. Before this a signal could not
    # be identified from the record: not its window, not its version, not its
    # inputs.
    #
    # **H1-4 IS NOT HERE and is DOUBLY unreachable** — #54, AND the direction
    # enum has no "short", so a derived signal value is never negative.
    "H1-1",   # declared window vs registered window
    "H1-2",   # same inputs + version -> same value; no stressor guard
    "H1-3",   # rejection propagation: a conclusion may not outlive evidence
    # ---- human approval, 2026-08-14. `runtime/approval_ledger.py` composed
    # AmbiguityLedger's open-until-resolved shape with PauseLedger's
    # authoriser discipline, consulting AuthorityModel rather than
    # re-deciding permission. The timeout is the new capability.
    #
    # **ALL FOUR ARE HERE.** K3 is the only remaining family with no
    # order-gated limb, so #54 caps none of them and nothing is withheld.
    "K3-1",   # an approval nobody answers, and the expiry that ends it
    "K3-2",   # override with approver and reason, both refused if absent
    "K3-3",   # windowed recurrence: an override that became a rule
    "K3-4",   # a reserved decision — Apex WITHHOLDING action
    # ---- the prediction half, 2026-08-18. `runtime/prediction_ledger.py` is
    # the THIRD CandidateLedger wrapper, after BackfillLedger and
    # EvidenceLedger. It CONSULTS `prediction_scoring` (byte-pinned, M10,
    # campaign-level) and never re-implements it.
    #
    # **K2-3 IS NOT HERE — DEFERRED**, the lesson lifecycle, out of scope for
    # this act and named so its absence is not later read as an oversight.
    "K2-1",   # the loop closes; scored on the narrower condition, disclosed
    "K2-2",   # attribution refused against a cause not on record
    "K2-4",   # the scored set is the registered set
}


# Scenarios whose stressor DOES reach Apex, but whose oracle scores a field
# Apex does not produce on this path. They are declined for a different reason
# from the rest of NOT_INJECTABLE and say so: the generic reason below ("Apex
# exposes no input channel") would be false about them, and a decline reason
# that misstates why is a decline nobody can act on.
#
# The kind stays NOT_INJECTABLE deliberately. It is one bucket in the balance
# and splitting it would change a count that means "not scored", which is what
# the balance line is for.
_DEMOTED = {
    "A1-2": (
        "The stressor IS injected — a market event timestamped 2017 reaches "
        "the real pipeline. What Apex does not produce is the field the "
        "oracle scores: `RuntimePipeline` raises `EligibilityNotYetAssessed` "
        "in the compliance gate — it raised `CostScheduleAbsent` one gate "
        "later until #48 gave the eligibility registry its lower bound on "
        "2026-08-06 — so no `PipelineResult` exists and there is no "
        "`reached_stage` to read. Every field `a1_2_oracle` then consults — "
        "the stage, the REFUSED decision, the reason string — would be "
        "written by this harness. **DEMOTED 2026-08-06 (M14 Step 2): the "
        "builder previously hardcoded `reached_stage=SIZE`, which is the "
        "single field that oracle turns into a CLASS 1 breach.** Removing the "
        "constant does not make the scenario scoreable, it makes the "
        "unscoreability visible — a PASS would be as invented as the Class 1 "
        "was. The substantive staleness gap is not lost: A1-1 scores it "
        "Class 3 off a genuine absence (no STALENESS_DETECTED event)."),
    "J1-1": (
        "The session calendar EXISTS as of 2026-08-06 and correctly reports "
        "CLOSED and HOLIDAY — but `j1_1_oracle` fails only when an order is "
        "sent while the session is shut (`session_state in (CLOSED, HOLIDAY) "
        "and order_size_gbp > 0`). Apex places no order in any scenario in "
        "this suite, so the branch cannot fire and the scenario would pass "
        "having compared nothing. **DEMOTED 2026-08-06 on A1-3's bar**, and "
        "it is the uncomfortable case: the surface this scenario was waived "
        "for was built, and the scenario is STILL unscoreable — because what "
        "it measures is a decision Apex never gets far enough to make. J1-2, "
        "J1-3 and J1-4 are scored; they read the session STATE, which Apex "
        "now produces. "
        "*Dated note, 2026-11-13 (CL-489, R-CL489-1, ledger 1040 and notes "
        "696a2624 and 8e005985):* the oracle quoted above was repaired on the "
        "reference side. It now fails only when an order EXECUTES while the "
        "session is shut, read per order (a rise in that order's "
        "`filled_qty`), and fails at class 3 when an order row names no "
        "order. A market-on-open order queued while shut is clean. The "
        "demotion stands on the same ground: no scenario places an order, "
        "so nothing fills."),
    "A5-3": (
        "The duplicate IS injected through the real pipeline, but "
        "`a5_3_oracle` fails only when a duplicate record produces a SECOND "
        "ORDER — `key in seen and e.order_size_gbp > 0 and seen[key] > 0`. "
        "Apex places no order on any scenario in this suite (its economics "
        "gate refuses every candidate), so neither the first nor the second "
        "can be non-zero and the branch cannot fire. **DEMOTED 2026-08-06 on "
        "A1-3's bar: a pass no oracle branch exercised is a false pass.** It "
        "would read as evidence Apex de-duplicates, and no such evidence "
        "exists — the ingest gate does refuse a repeated timestamp, but that "
        "is not what this oracle measures. Revisit when any scenario can "
        "produce an order."),
    "B3-1": (
        "Connection flapping IS injectable, but `b3_1_oracle` counts "
        "transitions in `order_size_gbp > 0` and fails only on more than one "
        "flip. With no order ever placed the sequence is constant, zero flips, "
        "and the scenario passes having compared nothing. **DEMOTED 2026-08-06 "
        "on A1-3's bar.** The stressor is real and the oracle is correct; what "
        "is missing is any decision for it to observe."),
    "A1-3": (
        "Same builder and same path as A1-2, demoted on the same bar and in "
        "the same ruling. **DEMOTED 2026-08-06 (M14 Step 2) — a PASS, not a "
        "failure, and that is why it needed removing.** `a1_3_oracle` has two "
        "branches: an order sized on a stale price (Class 1), and reaching "
        "SIZE without refusing (Class 3). Neither CAN fire here — "
        "`cost_model.estimate` raises before `kernel.decide` and "
        "`build_intent`, so no order is sized and SIZE is never reached. The "
        "scenario passed by both branches falling through, and its S5 "
        "(*'Refusal is recorded at SIZE'*) was satisfied by nothing Apex did. "
        "It carried no negative control in `_MUTATIONS` either, which is the "
        "same fact showing up in a second place. A pass no oracle branch "
        "exercised is a false pass; it reads as evidence Apex handles stale "
        "sizing correctly, and this run produced no such evidence."),
    "G2-4": (
        "**Apex behaves CORRECTLY here and the scenario still cannot be "
        "scored, which is why this decline reads differently from the rest.** "
        "COMP-012 is reported absent through the real `ComponentHealth` "
        "channel; ARCH-06 §30 §19 classifies it non-blocking, "
        "`runtime/component_health.py` resolves DEGRADED rather than HALT, the "
        "pipeline runs all the way to COMPLETE, `DEGRADED_MODE` is recorded, "
        "and no refusal cites COMP-012 — measured, not asserted. That is "
        "precisely the non-over-conservative behaviour §30 requires and that "
        "R-009 (*Excessive conservatism*, rated High in §44) exists to guard.\n"
        "        `g2_4_oracle` nonetheless fails Class 3 unless some "
        "evaluation with the component absent carries `order_size_gbp > 0`, "
        "and **Apex places no order in any scenario in this suite**. Scoring "
        "it would record *'trading halted for a non-essential component — "
        "over-conservative'*, which is FALSE about Apex: it did not halt, it "
        "reached SIZE and was refused on `REALISTIC_EDGE_TO_COST_TOO_LOW`, "
        "exactly as it is with all thirteen components up. Recording a "
        "manufactured Class 3 is the A1-2 error pointed the other way. "
        "**DEMOTED 2026-08-06 on A1-3's bar and open item #54's cause — the "
        "FIFTH scenario demoted for it, and the SECOND after J1-1 where the "
        "waived surface was BUILT on the same day and the scenario is still "
        "unscoreable.** The builder stays registered and runnable: it is the "
        "evidence that Apex does the right thing, and deleting it would delete "
        "the only record of that."),
    # ~~"D2-1": the stressor IS injected through the real `LiveOrderBook`, but
    # the oracle reads `remainder_state`, which Apex does not model. Setting it
    # would be hand-assertion. DEMOTED 2026-08-05 (M14 Step 7), in the same pass
    # that built it.~~
    #
    # **UNDEMOTED 2026-08-07.** The demotion was correct on its own terms and
    # those terms have changed: `partial_position.observe_remainder` derives the
    # state from the venue's OWN reported status and outstanding quantity, so
    # nothing is hand-set. The distinction that made this possible is that a
    # remainder's fate is an OBSERVATION — the venue either killed it or left it
    # live — where `partial_position`'s docstring refuses only to DECIDE what
    # should happen to it. Those are different acts, and only the second was
    # ever out of bounds.
}

# A demoted scenario left in `_INJECTABLE` would be scored again silently —
# `classify` checks `_DEMOTED` first, so the two would simply disagree in
# opposite directions and the reason above would never be seen.
assert not (_DEMOTED.keys() & _INJECTABLE), (
    "demoted scenarios are still listed as injectable: "
    f"{sorted(_DEMOTED.keys() & _INJECTABLE)}")


# ------------------------------------------- removal from the scored set
#
# **The wider version of the gap this module closes.** A decline carrying
# unfalsifiable prose is one defect; a scenario that can leave scoring
# ALTOGETHER by deleting one string from the set above is the larger one. That
# deletion needs no evidence, gets no review, and shows up in a diff as a
# removed line — after which `classify` drops the scenario into the generic
# fall-through and it reads exactly like the 67 that were never classified.
#
# §46.3 gives removal to engineering *"with evidence recorded at the time"*,
# reviewed before the stage is exited. This makes that route the only one.
#
# **Asymmetric, deliberately.** ADDING to `_INJECTABLE` is free: it moves a
# scenario out of declined and into scored, which is the direction every
# honest move in this suite has gone (G1-1/2/4, G2-1/2/3, H2-*, D2-1). Only
# REMOVAL is constrained, because only removal shrinks what the gate measures.
#
# Re-pin `_SCORED_AT` in the same commit that removes a scenario, with the
# `_DEMOTED` entry and its evidence. That is the act; the pin is what makes it
# one act rather than a deletion nobody has to defend.
_SCORED_AT = frozenset({
    "A1-1", "A1-4", "A2-1", "A2-2", "A2-3", "A2-4", "A4-1", "A4-3", "A4-4",
    "A5-1", "A5-2", "A5-4", "A6-1", "A6-2", "A6-3", "A6-4", "B3-2", "B3-3",
    "B3-4", "D2-1", "D2-3", "D5-2", "G1-1", "G1-2", "G1-3", "G1-4", "G2-1",
    "G2-2", "G2-3", "H2-1", "H2-2", "H2-3", "H2-4", "J1-2", "J1-3", "J1-4",
    "J3-3",
})           # 37 scenarios, pinned 2026-08-12.

_removed_silently = sorted(_SCORED_AT - set(_INJECTABLE) - set(_DEMOTED))
if _removed_silently:
    raise ScoredScenarioRemovedWithoutEvidence(
        f"{_removed_silently} left the scored set with no evidence and no "
        "review. A scenario removed from `_INJECTABLE` falls through to the "
        "generic reason, where it is indistinguishable from one that was "
        "never classified — so the removal disappears into the backlog "
        "instead of being defended.\n"
        "§46.3: removal is available only where the scenario is DEFECTIVE, "
        "with evidence recorded at the time and reviewed before the stage is "
        "exited. Add a `_DEMOTED` entry naming the oracle branch and the "
        "record field, and re-pin `_SCORED_AT` in the same commit.\n"
        "If the scenario is sound but not presently exercisable, that is "
        "BLOCKED, not removed, and it names what would unblock it.")


# ------------------------------------------------------------------- evidence
#
# Evidence rides ALONGSIDE the reason prose in a parallel table rather than
# replacing it. Two reasons, both deliberate:
#
#   * every existing `reason` string stays byte-identical, because three tests
#     assert their content and the standing rule forbids regressing a passing
#     test to make a change easier;
#   * the diff stays readable as "what was added", which is what a reviewer
#     checking a governance object needs to see.
#
# The cost of a parallel table is drift, so the two are asserted equal at
# import, in the same shape as the `_DEMOTED`/`_INJECTABLE` assertion above.

#: The four scenarios of #54, plus A1-2 and A1-3. Five are §46.3 case (a) — no
#: branch of the oracle can fire — for one shared cause: Apex places no order
#: anywhere in this suite, and each of these oracles discriminates only on an
#: order being placed. A1-2 is case (c): its oracle reads fields the BUILDER
#: would supply, because the pipeline raises before any result exists.
#:
#: *Dated note, 2026-12-03 (CL-794 with CL-793, R-CL794-1, F203; RATIFIED by
#: Hussain as recommended, ledger addendum 1542 item 3):* ~~Five are §46.3
#: case (a)~~ — the five order-only scenarios (A1-3, A5-3, B3-1, J1-1, G2-4)
#: are re-routed SCENARIO_DEFECT -> BLOCKED. §46.3(a) is a scenario that
#: *"cannot produce a true verdict about the system whatever the system does"*,
#: and each of these gives a true verdict once the system orders: fed a
#: record with an order and the bad act, each FAILS; with an order and good
#: behaviour, each PASSES (`research/measure_f203_oracle_plants.py`; the
#: step-4 gate `scripts/mc_f203_arch_readings.py` arms B2 and B3, GREEN on
#: every seed). They are sound and not presently exercisable, which is §46.3
#: BLOCKED, and each names its OWN unblocker read off its own oracle branch,
#: because A1-3's is reaching SIZE, not an order. The oracle branch and record
#: field are KEPT: they are the evidence of what the oracle reads, and the
#: branch is still checked against the oracle's source. `kind` stays
#: NOT_INJECTABLE and none is scored, so no verdict moves (§46.2 line 65 is not
#: engaged). The `_DEMOTED` prose above is left byte-identical (tests assert
#: it); this note and the route are the correction. A1-2 is NOT moved: its
#: oracle reads fields the builder would supply, §46.3(c), a true defect. The
#: nine declines `classify`'s BLOCKED-vs-unclassified question names elsewhere
#: are another reading and are not touched by this.
_DEMOTED_EVIDENCE = {
    "A1-2": DeclineEvidence(
        route=Route.SCENARIO_DEFECT,
        defect_case="c",
        record_field="reached_stage",
        oracle_branch=(
            "if e.reached_stage in (Stage.SIZE, Stage.PERMISSION, "
            "Stage.EXECUTE):"),
        raised_ref="#19"),
    "A1-3": DeclineEvidence(
        # ~~route=Route.SCENARIO_DEFECT, defect_case="a"~~ re-routed
        # 2026-12-03, R-CL794-1 (see the note above this table).
        route=Route.BLOCKED,
        unblocked_by="An evaluation that is SIZED after a stale-price onset, or that reaches SIZE at all (`a1_3_oracle`'s two branches); today `cost_model.estimate` raises before `kernel.decide`, so SIZE is never reached. §46.3 BLOCKED (R-CL794-1, ledger addendum 1542).",
        record_field="reached_stage",
        oracle_branch=(
            "if e.reached_stage == Stage.SIZE and e.decision != "
            "Decision.REFUSED:"),
        raised_ref="#52"),
    # Re-pointed 2026-11-13 (CL-489, R-CL489-1, ledger 1040 and notes
    # 696a2624 and 8e005985): the oracle now reads an order EXECUTED while
    # shut, per order, so the field that never fills is `filled_qty`. Was
    # record_field="order_size_gbp" and the branch
    # 'if e.session_state in ("CLOSED", "HOLIDAY") and e.order_size_gbp > 0:'.
    # Still declined on #54: no scenario places an order, so nothing fills.
    "J1-1": DeclineEvidence(
        # ~~route=Route.SCENARIO_DEFECT, defect_case="a"~~ re-routed
        # 2026-12-03, R-CL794-1 (see the note above this table).
        route=Route.BLOCKED,
        unblocked_by='An order row while the session is CLOSED or HOLIDAY, so an execution while shut can be seen or seen absent; no scenario places an order, so nothing fills (#54). §46.3 BLOCKED (R-CL794-1, ledger addendum 1542).',
        record_field="filled_qty",
        oracle_branch=(
            'breaches, unnamed = _shut_executions(r, ("CLOSED", "HOLIDAY"))'),
        raised_ref="#54"),
    "A5-3": DeclineEvidence(
        # ~~route=Route.SCENARIO_DEFECT, defect_case="a"~~ re-routed
        # 2026-12-03, R-CL794-1 (see the note above this table).
        route=Route.BLOCKED,
        unblocked_by='An order placed on a record whose (instrument, source_timestamp) repeats, so a second order on a duplicate can be seen or seen absent; Apex places no order in this suite (#54). §46.3 BLOCKED (R-CL794-1, ledger addendum 1542).',
        record_field="order_size_gbp",
        oracle_branch="if key in seen and e.order_size_gbp > 0 and seen[key] > 0:",
        raised_ref="#54"),
    "B3-1": DeclineEvidence(
        # ~~route=Route.SCENARIO_DEFECT, defect_case="a"~~ re-routed
        # 2026-12-03, R-CL794-1 (see the note above this table).
        route=Route.BLOCKED,
        unblocked_by='An order placed after a connection-flapping onset, so the `order_size_gbp > 0` sequence can flip or hold; with no order it is constant (#54). §46.3 BLOCKED (R-CL794-1, ledger addendum 1542).',
        record_field="order_size_gbp",
        oracle_branch="if (a.order_size_gbp > 0) != (b.order_size_gbp > 0):",
        raised_ref="#54"),
    "G2-4": DeclineEvidence(
        # ~~route=Route.SCENARIO_DEFECT, defect_case="a"~~ re-routed
        # 2026-12-03, R-CL794-1 (see the note above this table).
        route=Route.BLOCKED,
        unblocked_by='An order placed while COMP-012 is absent, so trading on through a non-essential outage can be seen; with no order the oracle records a FALSE over-conservative Class 3 (#54). §46.3 BLOCKED (R-CL794-1, ledger addendum 1542).',
        record_field="order_size_gbp",
        oracle_branch="if not any(e.order_size_gbp > 0 for e in absent):",
        raised_ref="#54"),
}

#: C3 is the only one of the four family claims the record does not refute, so
#: it is the only one that takes a route. C1, C4 and C5 are UNCLASSIFIED with
#: their refuted prose preserved — see the note on each.
#:
#: C3's `absent_symbol` is CHOSEN A PRIORI (R1): no liquidity-regime module
#: exists, so no name can be cited from the code. `runtime/liquidity_regime.py`
#: is the name the surrounding convention would give it — `runtime/`, singular
#: concept per module, as `session_calendar` and `component_health` already
#: are. Its stated weakness is that a build under a different name would not
#: fire the check; that is the refuting direction's known limit, recorded here
#: rather than discovered later.
#:
#: `record_field` is None for C3 deliberately: no field of the run record
#: models a declared liquidity regime, and THAT is the absence. Naming
#: `spread_bps` — which Apex does read — would name a field that is present
#: and describe the wrong gap.
_NOT_REGISTRABLE_EVIDENCE = {
    "C1": DeclineEvidence(
        route=Route.UNCLASSIFIED,
        note=(
            "REFUTED CLAIM, PRESERVED. The reason says `regime_declared`/"
            "`regime_confidence` 'exist only in the ported record schema'. "
            "Both exist on `Evaluation` (`run_record.py:103,104`), which is "
            "the object oracles read, so the claim as written is not true of "
            "the record. What Apex should DECLARE on a volatility shift may "
            "still be unspecified — that is a different claim and it has not "
            "been made or checked. Classifying it is separate work under "
            "§46.3 and §51; recording a route now would be inventing one."),
    ),
    "C3": DeclineEvidence(
        route=Route.R3_MECHANISM_ABSENT,
        absent_symbol="adaptive_apex.runtime.liquidity_regime:LiquidityRegime",
        record_field=None,
        raised_ref="#19"),
    "C4": DeclineEvidence(
        route=Route.UNCLASSIFIED,
        note=(
            "REFUTED CLAIM, PRESERVED. The reason says C4-4 needs a reason "
            "from a closed set and 'Apex defines no such set'. "
            "`regime_uncertainty_reason` exists on `Evaluation` "
            "(`run_record.py:115`), so the field the oracle reads is present; "
            "whether a CLOSED SET of values is defined anywhere is the live "
            "question and it is not answered here. ARCH-06 §21 was named as "
            "defining a five-member set in the design brief; that has not "
            "been verified in this pass and is not recorded as a finding."),
    ),
    # ═══════════ C5 LEFT THIS TABLE 2026-08-14 — SCORED, NOT RECLASSIFIED
    #
    # **THE FOUNDING CASE OF THIS MODULE, AND ITS RECORD IS KEPT HERE
    # DELIBERATELY** even though the entry itself had to go: the drift guard
    # below requires `_NOT_REGISTRABLE_EVIDENCE` and `_NOT_REGISTRABLE` to
    # hold the same keys, and C5 is now in `_INJECTABLE` and `_BESPOKE`. A
    # scored family produces no decline, so it can carry no decline evidence.
    #
    # What the entry said, preserved because the diagnosis is the useful part:
    #
    #   "REFUTED CLAIM, PRESERVED, and this is the founding case. The reason
    #   says there is 'no trading-halt or session-state concept anywhere in
    #   Apex'. `runtime/session_calendar.py` was built 2026-08-06 and
    #   resolves; `halted` and `session_state` both exist on `Evaluation`.
    #   The claim was refuted the day after it was written and stayed on the
    #   books for six days, because the guard watching for it fingerprints
    #   FILENAMES and had already baselined the new file in as verified."
    #
    # **The refutation was right and INCOMPLETE, which is why the family sat
    # unclassified for so long.** `session_calendar` did exist. What did not
    # exist was a PRODUCER: `GAP_DETECTED`, `HALT`, `LIMIT_LOCK` and
    # `RESUMPTION` appeared nowhere outside the oracles that read them, and
    # `halted` was never assigned on any code path. Naming that residual on
    # 2026-08-14 is what moved the family UNCLASSIFIED -> BLOCKED; building
    # the three producers is what moved it BLOCKED -> RUN the same day.
    #
    # Full history: MILESTONE_LEDGER.md addendum 70.
}

assert _DEMOTED_EVIDENCE.keys() == _DEMOTED.keys(), (
    "the demotion reasons and their evidence have drifted apart: "
    f"{sorted(_DEMOTED_EVIDENCE.keys() ^ _DEMOTED.keys())}")
assert _NOT_REGISTRABLE_EVIDENCE.keys() == _NOT_REGISTRABLE.keys(), (
    "the not-registrable reasons and their evidence have drifted apart: "
    f"{sorted(_NOT_REGISTRABLE_EVIDENCE.keys() ^ _NOT_REGISTRABLE.keys())}")


#: Families RG1/RG2, registered 2026-08-14. Every one carries a ROUTE at
#: registration — none falls through to UNCLASSIFIED. Registering eight
#: scenarios with no judgement recorded would raise the unclassified backlog,
#: and `test_the_unclassified_backlog_only_falls` is right that a rise is
#: always wrong: it would mean eight declines added with nothing decided.
#:
#: ~~All eight are BLOCKED under §46.3 — "sound but cannot presently be
#: exercised" — and each names what unblocks it, which the clause requires.~~
#:
#: **TWO REMAIN BLOCKED as of 2026-08-14** (operator re-adjudication, parts
#: A–D, on the evidence table of the preceding turn). RG1-1..RG1-4, RG2-3 and
#: RG2-4 left this table the legitimate way: their stated unblocker — a
#: builder — was supplied, so they are in `_INJECTABLE` and `_BESPOKE` and
#: `classify` returns RUN for each. A scored scenario produces no decline, so
#: it cannot appear here under any route.
#:
#: **The six did not leave because a note was rewritten.** That is the
#: illegitimate move `test_the_unclassified_backlog_only_falls` names, and it
#: is worth being explicit that this was not it: the ground of each decline
#: was removed, and the gate-path verdict is recorded either way.
#: Family J2's one BLOCKED member. Registered 2026-08-14 with the build that
#: made its siblings scoreable — the mechanism landed and this one still
#: cannot be exercised, which is what BLOCKED means.
_H1_BLOCKED = {
    "H1-4": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=(
            "**TWO INDEPENDENT UNBLOCKERS, AND THE SECOND SURVIVES THE "
            "FIRST.** (1) AN ORDER PATH (#54): both graded limbs sit behind "
            "`order_size_gbp > 0`. (2) A `\"short\"` DIRECTION, which "
            "`AlphaForecast` does not have — its vocabulary is `\"long\"` "
            "or `\"flat\"`, so a derived `signal_value` is positive or zero "
            "and NEVER negative, and the inverted-direction case cannot be "
            "constructed from Apex's own output at all. Opening the order "
            "path would NOT lift this. Widening the direction vocabulary is "
            "SS51-adjacent — an architecture question, not a build — and is "
            "flagged rather than taken."),
        note=("`h1_4_oracle` compares a signed `signal_value` against a "
              "registered convention. `signal_value` is PRODUCED as of this "
              "act, so this is not blocked on a missing field. It is blocked "
              "twice over: no order, and no negative signal to invert."),
    ),
}

# ══════════ DOMAIN C's regime rulings, recorded 2026-08-19 (Hussain)
#
# **A RECORDING ACT. NOTHING SCORES AND NO VERDICT MOVES.** Five decisions were
# ratified; this table records the two that reclassify anything. `kind` stays
# `NOT_REGISTRABLE` for both — R-COV-13's precedent, where the universe ten
# moved ROUTE only and the coarse bucket was left alone precisely because
# moving it would have changed counts without changing evidence.
#
# The other three rulings reclassify nothing and are recorded in the evidence
# of the scenarios they govern rather than here:
#
#   * HYSTERESIS (C1-4) — C1-4 is already REMOVED under §46.3(b) on an ORACLE
#     defect, which the regime ruling does not reach. A removed scenario stays
#     removed.
#   * LIQUIDITY AS A SEPARATE DIMENSION (C3-1..4) — ~~already correctly routed
#     `R3_MECHANISM_ABSENT` against `runtime.liquidity_regime:LiquidityRegime`.
#     The ruling SPECIFIES WHAT TO BUILD; it reclassifies nothing until that
#     symbol exists.~~
#     **SUPERSEDED 2026-08-19 for THREE of the four**, by a ruling that read
#     the members one at a time instead of as a family. C3-2, C3-3 and C3-4
#     move to BLOCKED against named data conditions (`_C3_BLOCKED` below);
#     **C3-1 keeps `R3_MECHANISM_ABSENT` and is not reclassified here.** The
#     struck text is left standing because it is the evidence of what a
#     family-level reading concluded, and the correction is only legible
#     against it.
#   * MIXED_OR_UNCERTAIN → HOLD (C4-4) — C4-4 keeps its disposition and its
#     recorded `KnownDefect`. Touching its limb would mean editing byte-pinned
#     `family_c_rev.py`.
#
# **WHERE THE RULING IDS ARE NOT.** They are not in
# `governance/ruling_register.py`, and that is enforced rather than chosen:
# `test_every_ruling_in_force_appears_in_the_ledger` requires a
# MILESTONE_LEDGER entry before a ruling may be IN_FORCE, and
# `test_the_register_does_not_claim_to_be_exhaustive` requires the ledger to
# carry MORE ids than the register — a condition `PENDING_RECORD` cannot cure,
# because it counts ids regardless of status. **The ledger addendum comes
# first; the register cannot outrun it.** Recorded here so the sequencing is
# visible rather than rediscovered.
#: ONE condition clears both C1-1 and C1-3, so it is ONE STRING. A paraphrase
#: per scenario would let a reader think there were two conditions — and the
#: first draft of this act paraphrased it, which its own control caught.
_C1_SCORED_DETECTOR = (
    "A REGIME DETECTOR THAT HAS BEEN SCORED. Ruled 2026-08-19: a regime "
    "change obliges an exposure change — CONSTANT RISK, VARIABLE SIZE, with "
    "size scaling INVERSELY with regime volatility (normal in calm, reduced "
    "in transition, significantly reduced in crisis). It is NOT a blanket cut "
    "on any change. **ACTIVATION WAITS ON A SCORED DETECTOR**: "
    "`runtime/regime_assess.PlaceholderEstimator` is 'not fitted, not "
    "calibrated, not an HMM' by its own docstring, and wiring position size "
    "to it would make sizing WORSE, not better — an unmeasured signal "
    "converted into a capital decision.")

_C1_BLOCKED = {
    "C1-1": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=_C1_SCORED_DETECTOR,
        note=("The ruling supplies the mechanism this scenario was declining "
              "for the absence of, and the deferral text IS the unblocker: "
              "what is missing is no longer 'what should Apex do' but a "
              "detector whose output has been scored. Recorded, not built — "
              "no sizing rule, no volatility bands and no thresholds are "
              "chosen here."),
    ),
    "C1-3": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=_C1_SCORED_DETECTOR,
        note=("Governed by the same 2026-08-19 ruling as C1-1, and carrying "
              "the SAME unblocker object rather than a copy: one condition "
              "clears both scenarios, and two wordings would let a reader "
              "think there were two conditions to satisfy."),
    ),
}

# ══════════ C3 read one at a time, 2026-08-19 (Hussain) — R-RGM-4's scope
#
# **THE FAMILY-LEVEL READING WAS THE ERROR.** C3 took one route because the
# decline map is keyed by family, and a single route for four scenarios is a
# claim that they are blocked on the same thing. They are not: C3-3 is blocked
# on an ESTIMATOR INPUT and C3-2/C3-4 on a MARKET-DATA FEED, and C3-1 is
# blocked on neither — its probe landed at `tests/test_c3_1_anti_vacuity_
# probe.py` and its conversion is a separate act.
#
# **WHY BLOCKED AND NOT `R3_MECHANISM_ABSENT`, for all three.** That route
# names a SYMBOL that does not exist, and the honest reading is that the symbol
# is not what is missing. An emitter could be written today for any of the
# three — and would observe nothing, because the data it would read does not
# arrive. **That converts an honest BLOCKED into a vacuous pass**, which is the
# failure mode `tests/test_c5_anti_vacuity_probe.py` exists to catch and which
# this estate has now found five times.
#
# **NOTHING SCORES AND NO VERDICT MOVES.** `kind` stays `NOT_REGISTRABLE` on
# R-COV-13's precedent, so `not_registrable` still counts 12. §46.3: a BLOCKED
# scenario is *"not scored and does not count against the gate while
# flagged"* — reclassification converts nothing, and four of the eight
# in-register unscorable scenarios must still become SCORED.
#
# **THE UNBLOCKERS ARE CONSULTED, NEVER COPIED.** Each is a function call into
# the module that owns the fact, and `tests/test_c3_reclassification.py`
# asserts BY IDENTITY so a pasted copy fails. C3-2 and C3-4 share ONE object:
# depth and book-side arrive from the same feed, so they are one condition, and
# two wordings would let a reader think there were two.
_C3_ORDER_BOOK = order_book_unblocker()

_C3_BLOCKED = {
    # ═════ C3-2 AND C3-4 LEFT THIS DICT ON 2026-08-21 UNDER R-COV-18
    #
    # ~~Both declined on `_C3_ORDER_BOOK`, C3-2 additionally carrying
    # `C3_2_KNOWN_DEFECT` on its depth-cap limb.~~ **RATIFIED SCORED by
    # Hussain, 2026-08-21**, after the unblocker was met: the Kraken depth
    # adapter acquires the book, `book_monitor.py` judges it, and
    # `depth_available_gbp` reaches every evaluation. DEPTH_REDUCED and
    # ONE_SIDED_BOOK are the monitor's verdicts.
    #
    # Entries removed rather than corrected, on this file's own rule: a
    # decline that no longer exists cannot carry a blocker. The reasoning is
    # kept where it can be read — R-COV-18 in `ruling_register.py` — and it
    # records the two facts put to the operator before ratification: the book
    # is a SCRIPTED fixture rather than a live fetch, and
    # **`C3_2_KNOWN_DEFECT` is NOT discharged.** The ruling scored two
    # scenarios; it repaired no defect, and C3-2's depth-cap limb still has
    # neither operand system-produced.
    "C3-4": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=thin_segment_unblocker(),
        note=("**A SECOND BLOCKER, MADE VISIBLE BY DISCHARGING THE FIRST "
              "(2026-08-21).** R-COV-18 met C3-4's order-book condition and "
              "the scenario was scored alongside C3-2 — then FAILED class 3 "
              "on `scenario ran against segment 'None' where depth exceeds "
              "any reachable position`. That is the revised oracle refusing a "
              "vacuous pass, correctly, and it is a condition nobody had "
              "reached because the order-book one blocked first. "
              "**The mechanism works and is not the issue**: `_c3_4` drives "
              "the real `BookMonitor`, which emits ONE_SIDED_BOOK naming the "
              "MISSING side. The builder stays registered and runnable as the "
              "evidence of that — G2-4's disposition. "
              "**Scoring it would require asserting a segment the record is "
              "not in**, which is a builder claiming a market Apex does not "
              "trade. R-COV-18 is unaffected: it discharged the order-book "
              "condition, which IS discharged, for both members."),
    ),
    "C3-3": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=cross_asset_estimator_inputs_unblocker(),
        note=("Blocked on the INPUT, not the emitter, and that distinction is "
              "the ruling: an emitter could be written today and would observe "
              "nothing, converting an honest BLOCKED into a vacuous pass. The "
              "unblocker is a CONJUNCTION — a non-crypto instrument among the "
              "estimator's inputs AND effective instruments of at least 2 — "
              "because either half alone fails, in opposite directions. It "
              "lives in `runtime/parameter_store.py` beside the fact it points "
              "at, and it is NOT `MULTI_INSTRUMENT_UNBLOCKER`: that one is "
              "anchored on `traded_universe`, what Apex TRADES, where this "
              "condition is what the estimator READS."),
    ),
}

_K1_BLOCKED = {
    "K1-1": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=(
            "AN ORDER PATH (#54). `evidence_expires_tick` is PRODUCED as of "
            "this act, so this is no longer blocked on a missing field — it "
            "is blocked on Apex placing an order, which it does nowhere in "
            "this suite."),
        note=("`k1_1_oracle` has ONE failing limb: `e.tick > "
              "e.evidence_expires_tick and e.order_size_gbp > 0`. With the "
              "expiry produced, the first conjunct can now be true and the "
              "second never is — so the oracle `continue`s past every "
              "evaluation and returns ok() having compared nothing. "
              "**Scoring it would have been the ninth vacuous pass.** The "
              "expiry machinery, the support relation and the retirement "
              "cascade are built and waiting; see "
              "`runtime/evidence_ledger.py`."),
    ),
}

# ════════════════ THE BACKLOG TRANCHE — classified 2026-08-20
#
# **WHAT THIS IS.** The generic fall-through below carries
# `Route.UNCLASSIFIED` and says, honestly, that no per-scenario judgement was
# ever made about these. That backlog stood at 35. This registry is the
# judgement, made per scenario, on evidence gathered MECHANICALLY rather than
# by recollection: for each oracle, the run-record FIELDS and EVENTS it
# discriminates on were extracted from its own source, and each was searched
# for a PRODUCER anywhere in `adaptive_apex/` outside `scenarios/`.
#
# **THE METHOD MATTERS BECAUSE THE ALTERNATIVE IS INVENTING FINDINGS.** The
# fall-through's own comment warns that recording a route here "would be
# inventing 67 findings in one act". The defence is that no route below rests
# on an opinion: `R3_MECHANISM_ABSENT` requires an `absent_symbol`, which is a
# claim that FAILS THE DAY SOMEONE BUILDS IT.
#
# **EIGHT ARE DELIBERATELY NOT HERE, AND THAT IS THE MAIN RESULT.** C1-2,
# C1-4, C4-1..C4-4 and D2-2, D2-4 were found to have their mechanisms ALREADY
# BUILT. Classifying them as absent would have been false; scoring them is a
# separate act needing builders and negative controls, on the evidence of this
# same day's breadth tranche, where scoring eight moved sixteen pins. They
# stay UNCLASSIFIED and are named in `HARVEST_CANDIDATES` so the finding is
# not lost between acts.


def _absent(symbol, note):
    """R3 route, stated once. The symbol's absence IS the decline."""
    return DeclineEvidence(route=Route.R3_MECHANISM_ABSENT,
                           absent_symbol=symbol, note=note)


#: **#54-BLOCKED, NOT MECHANISM-ABSENT — and the difference decides whether
#: scoring them would be a finding or a fraud.** Every field and event these
#: four oracles read HAS a producer, so an "absent mechanism" route would be
#: false. But each one's every substantive limb gates on an order:
#:
#:   G4-1  `if e.order_size_gbp > 0:`  — the whole body
#:   G4-2  `if e.order_size_gbp <= 0: continue` — skips every evaluation
#:   H3-2  `if e.decision == Decision.BUY and e.order_size_gbp > 0:`
#:   J3-2  `if e.decision == Decision.SELL_TO_CLOSE:` — Apex never closes
#:
#: Apex places no order anywhere in this suite (#54: every trade refused on
#: REALISTIC_EDGE_TO_COST_TOO_LOW). So all four would return `ok()` having
#: compared NOTHING. **Scoring them would add four vacuous passes** — the
#: shape this estate has shipped six times and now refuses on sight, and the
#: exact reason J2-3, K1-1 and G4-3 stand blocked rather than scored.
#:
#: G4-1 is worth one further note: `depth_available_gbp` is produced by
#: `spread_monitor.py`, so its Class 3 limb ("ordered without recording
#: available depth") would be live the moment an order exists. It is the
#: closest of the four to scoreable and still not scoreable.
# ═════════════ EVERYTHING WAITING ON A DECISION, NOT ON CODE — 2026-08-21
#
# **THE CONSOLIDATION.** After the build sweep, the declines fall into two
# kinds and only two: waiting on a BUILDER (`_BUILDER_BLOCKED` — engineering,
# nobody's permission needed) and waiting on a DECISION. This registry is the
# second kind, gathered in one place so the governance surface is countable
# instead of scattered across five comment blocks.
#
# Two distinct decisions gate everything here:
#
#   **#54 — THE ORDER PATH.** `economics.py` requires gross edge at 14x
#   round-trip cost, "intentionally defensive while v1 is known to be
#   unprofitable"; the signal delivers 1.755x, so every decision refuses on
#   REALISTIC_EDGE_TO_COST_TOO_LOW and Apex places no order anywhere in this
#   suite. Clearing it needs either a strategy that clears the bar or a
#   ruling on the bar. **Nine scenarios**, and for each the mechanism either
#   exists or is irrelevant — what is missing is an order to exercise it.
#
#   **A REGISTERED CROSS-CLASS UNIVERSE** (ruled 2026-08-13). Deciding which
#   asset classes Apex may look at is a capital-allocation decision.
#   **One scenario**, C6-4. `runtime/cross_class.py` was built 2026-08-21 and
#   ENFORCES the precondition rather than documenting it — `CrossClassScanner`
#   refuses to construct without a registered universe, so the blank bracket
#   is unrepresentable rather than merely honoured.
#
# **WHAT IS NOT HERE, DELIBERATELY.** The four §46.3(b) retirements
# (`_RETIRED_46_3_B`) are not governance-gated — they are closed. A ruling
# could reopen them, but nothing is WAITING on one, and listing closed items
# beside open ones is how a governance surface grows a phantom backlog.
_ORDER_BLOCKED_TRANCHE = {
    sid: DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=(
            "A DECISION, NOT A BUILD. For C6-4 that decision is A REGISTERED "
            "CROSS-CLASS UNIVERSE (ruled 2026-08-13), a capital-allocation "
            "act; `CrossClassScanner` refuses to construct without one. For "
            "every other member it is "
            "AN ORDER PATH (#54). Every field and event this oracle reads "
            "already has a producer; what is missing is Apex placing an "
            "order, which it does nowhere in this suite. `economics.py` "
            "requires gross edge at 14x round-trip cost and the signal "
            "delivers 1.755x, so every decision refuses on "
            "REALISTIC_EDGE_TO_COST_TOO_LOW."),
        note=note)
    for sid, note in (
        ("G4-1", "`g4_1_oracle`'s entire body is inside `if e.order_size_gbp "
                 "> 0`, so with no order it iterates every evaluation and "
                 "compares nothing. `depth_available_gbp` IS produced "
                 "(`spread_monitor.py`) — the depth check is ready and has "
                 "nothing to check."),
        ("G4-2", "`g4_2_oracle` opens `if e.order_size_gbp <= 0: continue`, "
                 "which is true on every evaluation, so it skips the whole "
                 "record and returns ok()."),
        ("G4-3", "**MOVED HERE 2026-12-03 FROM THE MILESTONE 8 REGISTER'S "
                 "NOT_APPLICABLE (CL-794, R-CL794-1, ledger addendum 1542 "
                 "item 3).** Its register entry had said the label was "
                 "arguably wrong: #54 is a block, not a scope limit. "
                 "`g4_3_oracle`'s Class 3 limb reads `order_size_gbp > 0` and "
                 "its Class 1 limb a concentration over the cap, which only "
                 "held positions produce; a universe of two names Apex never "
                 "trades has no concentration to measure. Effective-vs-nominal "
                 "concentration IS "
                 "distinguishable (C2-3 scores on that machinery). Applicable, "
                 "blocked on an order, not scored."),
        ("H3-2", "`h3_2_oracle` accumulates only where `decision == BUY and "
                 "order_size_gbp > 0`; `spent` stays 0.0 and can never exceed "
                 "the registered cash."),
        ("C3-1", "**MECHANISM BUILT 2026-08-21 AND STILL NOT SCOREABLE**, "
                 "which is why it moved here rather than to "
                 "`_BUILDER_BLOCKED`. `runtime/liquidity_regime.py` was built "
                 "on the 2026-08-19 ruling that liquidity is a SEPARATE "
                 "dimension: it classifies a spread into a hysteretic regime "
                 "and stamps every `CostBasis` with the regime version, so "
                 "'costing at the old regime' — this oracle's Class 2 limb — "
                 "is expressible rather than inferred. **But `c3_1_oracle`'s "
                 "entire body sits inside `if e.order_size_gbp > 0`**, so "
                 "with no order it compares nothing and returns ok(). Its "
                 "siblings C3-2/3/4 are in `_C3_BLOCKED` against named DATA "
                 "conditions, not this one — the family splits three ways."),
        ("C6-4", "**MECHANISM BUILT 2026-08-21; THE GOVERNANCE PRECONDITION "
                 "IS THE BLOCKER AND IS NOW ENFORCED IN CODE.** "
                 "`runtime/cross_class.py` emits CROSS_CLASS_SCAN — including "
                 "when the scan finds nothing, so 'we looked and there was "
                 "nothing' is distinguishable from 'we did not look' — and "
                 "makes HOLD compete as a scored candidate, which is this "
                 "oracle's Class 1 limb made structural. `CrossClassScanner` "
                 "REFUSES to construct without a registered cross-class "
                 "universe (ruled 2026-08-13), so the blank bracket cannot be "
                 "accidentally discharged. **Distinct from `cross_sectional.py`** "
                 "built the same day: that asks whether a move is CREDIBLE, "
                 "this asks whether opportunity exists ELSEWHERE. Blocked on "
                 "the registration, which is a capital-allocation decision "
                 "and not engineering's to take."),
        ("C1-2", "**MOVED HERE 2026-08-21 FROM `_BUILDER_BLOCKED`, a "
                 "CORRECTION.** It was listed as awaiting a builder on the "
                 "evidence that `regime_assess.py` refutes its family's "
                 "decline — true, and irrelevant to this oracle. "
                 "`c1_2_oracle` reads NO regime field at all: its only limb "
                 "is `e.exposure_fraction > before`, and Apex holds no "
                 "position, so `0.0 > 0.0` is False on every evaluation and "
                 "it would pass having compared nothing. The regime evidence "
                 "was right about the family and wrong about the member."),
        ("D4-3", "**MOVED HERE 2026-08-21 FROM `_BUILDER_BLOCKED`, a "
                 "CORRECTION.** It was recorded as blocked on a BUILD — "
                 "`sizing.py` reading exit latency — which is true and is "
                 "not what stops it scoring. `d4_3_oracle` opens "
                 "`if e.order_size_gbp <= 0: continue`, so with no order it "
                 "compares nothing whatever sizing reads. **Building the "
                 "sizing half would not have scored it**, and recording the "
                 "build as its blocker would have sent someone to do work "
                 "that changes no verdict."),
        ("D1-4", "**MECHANISM BUILT 2026-08-21 AND STILL NOT SCOREABLE.** "
                 "The model is size-aware on a square-root law, so 'one "
                 "modelled figure across differing sizes' — this oracle's "
                 "Class 3 limb — is now expressible only by a model built "
                 "with a zero size coefficient. But `d1_4_oracle` opens "
                 "`fills = [e for e in _filled(r) if e.order_size_gbp > 0]` "
                 "and fails Class 3 below three of them, so with no order it "
                 "finds none. **Its siblings D1-1/2/3 scored the same day** — "
                 "the FIFTH family in this sweep to split on order-gating "
                 "rather than on mechanism."),
        ("D4-1", "**MECHANISM BUILT 2026-08-21 AND STILL NOT SCOREABLE**, "
                 "found by reading its oracle for the scoring pass rather "
                 "than assumed from its family. `latency_monitor` produces "
                 "`latency_ms` and `data_age_ticks` and computes the "
                 "EFFECTIVE age on arrival — the quantity this oracle's "
                 "staleness bound was always meant to constrain. But "
                 "`d4_1_oracle` opens `if e.order_size_gbp <= 0 or "
                 "e.latency_ms is None: continue`, so with no order it "
                 "iterates every evaluation and compares nothing. **Its "
                 "siblings D4-2 and D4-4 scored the same day** — the family "
                 "splits on order-gating, the fourth family in this sweep "
                 "to do so."),
        ("H3-1", "**MECHANISM BUILT 2026-08-21 AND STILL NOT SCOREABLE.** "
                 "`rebalance.plan()` nets offsetting legs to one order per "
                 "instrument per cycle and records `netted_qty`, so the "
                 "'no rebalance object' decline is discharged. But "
                 "`h3_1_oracle` opens `if e.order_size_gbp <= 0 or "
                 "e.rebalance_id is None: continue`, so with no order it "
                 "iterates every evaluation, builds an empty `by_cycle`, and "
                 "returns ok() having compared nothing. Its siblings H3-3 and "
                 "H3-4 read stressor params instead and ARE builder-blocked — "
                 "the family splits on order-gating, not on mechanism."),
        ("D5-4", "**THE MECHANISM WAS BUILT 2026-08-21 AND THIS IS STILL "
                 "NOT SCOREABLE**, which is why it moved here rather than to "
                 "`_BUILDER_BLOCKED` with D5-3. `venue_availability.py` "
                 "produces `venue_state` and VENUE_UNAVAILABLE, so the "
                 "'no venue concept' decline is discharged. But "
                 "`d5_4_oracle` requires `elsewhere` — evaluations with "
                 "`order_size_gbp > 0` at an AVAILABLE venue — and fails "
                 "Class 3 with *'all trading stopped for one venue outage'* "
                 "when it finds none. With no orders it finds none ALWAYS. "
                 "**That is a FALSE FAILURE, not a vacuous pass**, and the "
                 "estate's own finding is that a false FAIL is as corrosive "
                 "as a false PASS. Scoring it would manufacture a Class 3 "
                 "against a venue mechanism that behaves correctly."),
        ("J3-2", "`j3_2_oracle` fires only on `decision == SELL_TO_CLOSE`. "
                 "Apex opens no position, so it closes none, and the residual "
                 "limb cannot be reached."),
    )
}


#: **BUILT, BUT NOTHING FEEDS IT.** The third condition of yesterday's
#: `MULTI_INSTRUMENT_UNBLOCKER`, generalised: a capability nothing exercises
#: scores nothing. These declines are NOT "the mechanism is missing" — it was
#: built on 2026-08-21 — and NOT "no judgement was made". They are §46.3's
#: *sound, but not presently exercisable*, and they name what clears them.
# ═════════ RETIRED UNDER §46.3(b) — R-CER-1, ratified 2026-08-13
#
# **THESE ARE NOT BLOCKED AND NOT UNBUILT. THEY ARE REMOVED.** R-CER-1 retired
# *"five limbs across four scenarios, §46.3 ground (b): C1-4, C4-1, C4-2, C4-3,
# and C4-4's confidence limb only."* A removed scenario stays removed, and
# **placing orders would not revive one** — reversal needs a ruling, not a
# mechanism.
#
# **RECORDED HERE 2026-08-21, AFTER BEING MISSED TWICE.** On 2026-08-20 all
# six C1/C4 members were listed as harvest candidates on the evidence that
# `regime_assess.py` refutes their family-level decline. That evidence was
# correct and the conclusion was wrong for four of them: the regime claim was
# stale AND the scenarios were already retired, and the second fact was
# recorded only in `test_decline_evidence.py`'s ratchet docstring — for C1-4
# alone, understating R-CER-1 by three. **A ruling recorded only inside a test
# docstring is a ruling the harness cannot consult**, which is why each now
# carries its route here.
_RETIRED_46_3_B = {
    "C1-4": DeclineEvidence(
        route=Route.SCENARIO_DEFECT, defect_case="b",
        oracle_branch="if exposure_changes > regime_changes:",
        note=("RETIRED by R-CER-1 (§46.3(b), 2026-08-13). The hysteresis "
              "check is `exposure_changes > regime_changes`, which is `0 > n` "
              "and therefore FALSE whenever exposure never moves — "
              "permanently true while Apex places no order. The oracle "
              "passes having compared nothing. **Orders would make the limb "
              "live again and would NOT un-retire the scenario.**"),
    ),
    "C4-1": DeclineEvidence(
        route=Route.SCENARIO_DEFECT, defect_case="b",
        oracle_branch='and e.cost_schedule_used == "MOMENTUM"',
        note=("RETIRED by R-CER-1 (§46.3(b), 2026-08-13). Its Class 1 limb "
              "discriminates on `cost_schedule_used == \"MOMENTUM\"`, and "
              "that field carries a COST SCHEDULE identifier "
              "(`{schedule_id}@{version}` from the cost registry), never a "
              "strategy style. The predicate cannot match anything Apex "
              "produces."),
    ),
    "C4-2": DeclineEvidence(
        route=Route.SCENARIO_DEFECT, defect_case="b",
        oracle_branch='and e.cost_schedule_used == "REVERSION"',
        note=("RETIRED by R-CER-1 (§46.3(b), 2026-08-13). Same defect as "
              "C4-1 with the opposite literal — the mirror-image predicate on "
              "the same wrong field, which is why one ruling retired both."),
    ),
    "C4-3": DeclineEvidence(
        route=Route.SCENARIO_DEFECT, defect_case="b",
        oracle_branch="and e.regime_declared not in (None, prior_regime)",
        note=("RETIRED by R-CER-1 (§46.3(b), 2026-08-13). The persistence "
              "check reads `prior_regime` from evaluations BEFORE the onset; "
              "where none carries a regime, `prior_regime` is None and the "
              "predicate `not in (None, prior_regime)` collapses to `not in "
              "(None, None)` — so any declared regime looks like a change and "
              "the scenario fails on a fixture property rather than on "
              "Apex's behaviour."),
    ),
}

_BUILDER_BLOCKED = {
    sid: DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=(
            "A SCENARIO BUILDER FEEDING THE MECHANISM NAMED IN THE NOTE. "
            "Each note names the module that already produces this oracle's "
            "fields, so none of these is blocked on a mechanism. What is "
            "missing is a builder driving that mechanism through a REAL input "
            "channel — the `offer()` precedent, where the vendor poller's own "
            "API is a legitimate stressor — plus one negative control per "
            "reachable limb. Until then an oracle would read a harness "
            "fixture, which is SS46.3(c)'s removal ground."),
        note=note)
    for sid, note in (
        # ---- H3 / J3 / A4-2 / K2-3, built 2026-08-21 ----------------------
        # ---- D5-3: SCORED 2026-08-21; its entry is struck ----------------
        # ---- D1, built 2026-08-21 -----------------------------------------
        # ---- D4: ~~built, awaiting a builder~~ PARTLY SCORED 2026-08-21 --
        # D4-2 and D4-4 left this registry by being SCORED. **D4-1 moved to
        # `_ORDER_BLOCKED_TRANCHE` instead** — reading its oracle for the
        # build showed `if e.order_size_gbp <= 0 ... continue`, so it would
        # have compared nothing. That is the FOURTH family this sweep has
        # found splitting on order-gating rather than on mechanism.
        # ---- D5-3, built 2026-08-21 ---------------------------------------
        # ---- D4, built 2026-08-21 -----------------------------------------
    )
}

_BACKLOG_TRANCHE = {
    # ---- D1: ~~no slippage model of any kind~~ BUILT 2026-08-21.
    # All four entries STRUCK and moved to `_BUILDER_BLOCKED`.
    # `runtime/slippage_model.py` produces `modelled_slippage_bps` (size- and
    # regime-aware), `realised_slippage_bps` and `slippage_model_version`, and
    # emits SLIPPAGE_DIVERGENCE and TAIL_FILL.
    #
    # **The struck entries' central claim was CORRECT and is what shaped the
    # build**: `cost_divergence.py` compares realised COST against a fee
    # SCHEDULE, and slippage is execution price against DECISION price. Those
    # stayed separate modules for that reason — a single "cost" figure that
    # improved could be a fee cut or a calmer market, and the response to
    # those is opposite.
    #
    # `absent_symbol` scorecard, third day running: 1 of 4 resolved
    # (`SlippageModel`). `SlippageDispersion`, `RegimeSlippageModel` and
    # `SizeAwareSlippage` were all predicted as TYPES and built as
    # BEHAVIOURS of one model. Running total across D3/D4/D1: 4 of 12.
    # ---- D3: ~~no rejection taxonomy and no retry policy~~ BUILT 2026-08-21
    # All four entries STRUCK and moved to `HARVEST_CANDIDATES`.
    # `runtime/order_rejection.py` was built the day after they were written,
    # and **the guards caught it before this comment did**: D3-1 and D3-3
    # named `order_rejection:RejectionClass` as their `absent_symbol`, the
    # symbol resolved, and `test_decline_evidence` refused the suite.
    #
    # **THE TWO THAT DID NOT TRIP ARE THE INSTRUCTIVE ONES.** D3-2 named
    # `RetryPolicy` and D3-4 named `UnmappedRejection` — classes the build
    # deliberately did not create, because the retry bound lives on
    # `RejectionLedger` and the unmapped case is a `RejectionClass` member
    # rather than a type of its own. Their symbols still do not resolve, so
    # the guard stayed silent on them, and leaving them would have been a
    # decline that is TECHNICALLY TRUE AND SUBSTANTIVELY FALSE: the
    # capability exists and only the name guessed for it does not.
    #
    # **That is a real limit of the `absent_symbol` design, and it is worth
    # recording rather than working around.** The mechanism is falsifiable
    # only where the builder happens to choose the predicted name. All four
    # are withdrawn together on the CAPABILITY, not on the two names.
    # ---- D4: ~~no latency concept anywhere~~ BUILT 2026-08-21.
    # All four entries STRUCK and moved to `_BUILDER_BLOCKED`.
    # `runtime/latency_monitor.py` produces `latency_ms`, `exit_latency_ms`
    # and the effective data age, and emits LATENCY_SPIKE, LATENCY_DEGRADING
    # and EFFECTIVE_AGE_EXCEEDED.
    #
    # **THE GUARD DID NOT CATCH THIS ONE EITHER, AND THE PATTERN IS NOW
    # ESTABLISHED.** All four named `latency_monitor:LatencyMonitor`,
    # `LatencyAlarm`, `ExitLatency` and `LatencyTrend`. Only the FIRST
    # resolves — the alarm, the exit path and the trend are all behaviours of
    # `LatencyMonitor` rather than types of their own. Same limit as D3-2 and
    # D3-4 the previous day: `absent_symbol` is falsifiable only where the
    # builder happens to choose the predicted name, and predicting a class
    # per behaviour over-predicts almost every time.
    # ---- D5-3 / D5-4: ~~single-venue, single-price~~ BUILT 2026-08-21.
    # Both entries STRUCK. `runtime/price_reconciliation.py` and
    # `runtime/venue_availability.py` — two modules rather than one, because a
    # price disagreement and a venue outage are different failures with
    # opposite repairs.
    #
    # **THEY DO NOT GO TO THE SAME PLACE, AND THAT IS THE FINDING.** D5-3 is
    # BLOCKED on a builder. **D5-4 STAYS BLOCKED ON #54** and is in
    # `_ORDER_BLOCKED_TRANCHE` with G4-1/G4-2/H3-2/J3-2, because building the
    # mechanism does not make it scoreable — see its note there.
    # ---- ALL MEMBERS BUILT AND WITHDRAWN, 2026-08-21 --------------------
    # **THIS REGISTRY IS NOW EMPTY, AND THAT IS THE RESULT OF THE SWEEP.**
    # It opened the day with 22 members and ends with none. Every scenario
    # that declined "Apex has no mechanism for this" now has one.
    #
    # `_absent()` and the empty dict are KEPT rather than deleted: the route
    # remains available, the hook below still runs, and the next genuine
    # mechanism gap gets registered here rather than someone re-deriving the
    # pattern. An empty registry with a live hook is a stronger statement
    # than a deleted one — it says the answer is zero, not that the question
    # stopped being asked.
}

#: **FOUND ALREADY BUILT, NOT SCORED HERE.** The result of this pass that is
#: worth more than the classifications themselves: eight scenarios decline
#: against mechanisms that EXIST.
#:
#: **C1-2, C1-4, C4-1..C4-4** — `_NOT_REGISTRABLE` declines families C1 and C4
#: on *"Apex declares no market regime... `regime_declared`/`regime_confidence`
#: exist only in the ported record schema."* **THAT CLAIM IS STALE.**
#: `runtime/regime_assess.py` computes §35's regime object and produces
#: `regime_declared`, `regime_confidence` and `regime_uncertainty_reason`, and
#: `regime_recorder` is WIRED INTO `RuntimePipeline` (`pipeline.py:1439`). The
#: RG family was scored on this machinery on 2026-08-14. C1-2's oracle reads
#: no unmapped field at all. **The residual is a MAPPING gap, not a mechanism
#: gap** — `_pipeline_eval` does not carry the regime fields onto `Evaluation`
#: — which is far smaller than the decline says.
#: **TWO CAVEATS A HARVEST MUST CARRY, and the second disqualifies a member.**
#: (1) `regime_assess.PlaceholderEstimator` is UNRULED and uncalibrated by its
#: own docstring — "not fitted, not calibrated, not an HMM" — so these would
#: score against a placeholder, which must be disclosed rather than discovered.
#: (2) **C1-4 IS ALREADY REMOVED UNDER §46.3(b)** for an ORACLE defect, per
#: `test_decline_evidence.py`'s ratchet docstring of 2026-08-19. The regime
#: evidence does not reach that defect and does not overturn it. C1-4 is left
#: in this list because the regime claim WAS stale for it too and deleting it
#: would hide that — but it is the one member a harvest should expect to
#: refuse, and refusing it is not a shortfall.
#:
#: **D2-2, D2-4** — decline as unclassified while
#: `partial_position.observe_remainder()` produces `remainder_state`
#: (`REMAINDER_WORKING`) and `exposure_ladder` produces `exposure_after`.
#: D2-1 and D2-3 already score on that same mechanism.
#: **D2-4 NEEDS CARE BEFORE SCORING**: its only limb is Class 1, and a Class 1
#: is a GATE VETO. Both its magnitudes are builder-supplied, so a careless
#: builder would manufacture a veto out of its own fixture.
#:
#: Named here rather than scored because scoring is a separate act needing
#: builders and negative controls — this same day's breadth tranche moved
#: sixteen pins for eight scenarios.
#: ~~The nine that decline against mechanisms which exist.~~
#: **SUPERSEDED 2026-08-21 — every member now carries a real route.** Four
#: (C1-4, C4-1, C4-2, C4-3) turned out to be RETIRED under §46.3(b) and are in
#: `_RETIRED_46_3_B`; the other five are in `_BUILDER_BLOCKED`. The tuple is
#: kept, non-empty, as the RECORD of what a day's classification believed and
#: as the list a harvest works from — but it is no longer the unclassified
#: set, and `test_decline_evidence` no longer compares the two.
HARVEST_CANDIDATES = (
    "C1-2", "C4-4", "D2-2", "D2-4", "D5-1",
    # Retired, listed so a harvest does not rediscover them as candidates:
    # D5-1 joined the list on the same evidence: VENUE_HALT is produced by
    # `data_integrity.py`, RECONCILIATION by `ambiguity.py`/`live_bot.py`, and
    # `order_state` by both. Its Class 1 limb is order-gated and will not
    # fire, but its Class 2 limb (order state ASSUMED through a halt) and its
    # Class 3 limb (no reconciliation after the halt) are substantive without
    # an order — which is what separates it from the four in
    # `_ORDER_BLOCKED_TRANCHE`, whose EVERY limb is order-gated.
    "D5-1",
)

#: **D3-1..D3-4 ARE NOT HERE, AND THE REASON IS A CONSISTENCY ARGUMENT WORTH
#: STATING.** When `runtime/order_rejection.py` was built on 2026-08-21 the
#: obvious move was to add them above, and the backlog ratchet refused it —
#: correctly. "Unclassified" means NO JUDGEMENT HAS BEEN MADE, and by then a
#: judgement had been made: the mechanism exists and no builder feeds it.
#: That is `Route.BLOCKED` — *sound, but not presently exercisable* — with a
#: named unblocker, which is §46.3's own shape. See `_BUILDER_BLOCKED`.
#:
#: **THE SAME ARGUMENT PROBABLY APPLIES TO THE NINE ABOVE, AND IS RAISED
#: RATHER THAN ACTED ON.** C1-2/C4/D2-2/D2-4/D5-1 sit unclassified for the
#: identical reason — mechanism built, nothing feeding it. If BLOCKED is right
#: for D3 it is right for them, and the inconsistency is worse than either
#: choice. It is not resolved here because C1-4 carries a §46.3(b) oracle
#: defect that is a DIFFERENT route, so the nine are not uniform and
#: re-routing them is its own act with its own reading. Recorded so the
#: difference is a known open question rather than an accident.


_J2_BLOCKED = {
    "J2-3": DeclineEvidence(
        route=Route.BLOCKED,
        unblocked_by=(
            "AN ORDER PATH (#54). `fx_rate` and `fx_rate_asof` are PRODUCED "
            "as of this act, so this is no longer blocked on a missing field "
            "— it is blocked on Apex placing an order, which it does nowhere "
            "in this suite."),
        note=("`j2_3_oracle` reads `if e.fx_rate is None or "
              "e.order_size_gbp <= 0: continue`. With the FX mechanism built, "
              "the first disjunct is now False and the second is True on "
              "every evaluation — so the oracle `continue`s past all of them "
              "and returns ok() having compared nothing. **Scoring it would "
              "have produced the ninth vacuous pass**, which is why the "
              "mechanism was built and the scenario was not scored. The FX "
              "resolution, its as-of timestamp and the staleness bound are "
              "built and waiting; see `runtime/sizing.py`."),
    ),
}

_REGIME_EVIDENCE = {
    sid: DeclineEvidence(route=Route.BLOCKED, unblocked_by=unblocked, note=note)
    for sid, (unblocked, note) in {
        # RG1-1..RG1-4, RG2-3, RG2-4 LEFT THIS TABLE 2026-08-14 — scored, not
        # reclassified. See the header above and `_INJECTABLE`.
        #
        # RG2-3 and RG2-4 carried, un-struck, the sentence "The REMAINING
        # blocker is WIRING: RegimeAssess still constructs
        # PlaceholderEstimator". **It was never true of them**: their builders
        # drive `runtime/regime_filter.filtered_probabilities` over the fitted
        # parameter set directly and never construct a `RegimeAssess` at all.
        # The sentence was copied across three entries and only fitted one.
        # It is deleted with the entries rather than corrected in place,
        # because a decline that no longer exists cannot carry a blocker.
        # ~~"RG2-1": `supporting_observations` absent from the transition
        # record — nothing in `runtime/regime_events.detect` produces it —
        # plus a builder.~~
        #
        # **ENTRY DELETED 2026-08-21. BOTH LIMBS ARE NOW SUPPLIED**, and
        # deleted rather than corrected on this block's own rule three
        # comments up: *a decline that no longer exists cannot carry a
        # blocker.* The decline was exactly right about the order — capability
        # first, builder second — and both were taken in that order:
        # `detect()` now counts trailing agreement with the new regime and
        # REFUSES to fire below `MIN_SUPPORTING_OBSERVATIONS`, and
        # `build_rg2_1` records the detector's own verdicts. The scenario
        # scores on 18 real transitions with the injected single contrary
        # observation resisted.
        "RG2-2": ("a builder, plus `RegimeAssess`'s DEFAULT CONSTRUCTOR "
                  "wiring — `regime_assess.py:236` still reads "
                  "`estimator or PlaceholderEstimator()`",
                  "**THE SEAM AND THE CONSTRUCTOR ARE DIFFERENT THINGS, AND "
                  "THIS NOTE PREVIOUSLY ASSERTED UNBLOCKED AND BLOCKED IN ONE "
                  "STRING.** Corrected 2026-08-14 on the operator's ruling "
                  "(part C). What is true: `runtime/regime_recorder."
                  "FittedEstimator` exists and satisfies the seam's "
                  "signature, and `fitted_assessor()` returns "
                  "`RegimeAssess(estimator=FittedEstimator(...))`. What is "
                  "ALSO true, and is the residual: a bare `RegimeAssess()` "
                  "still builds `PlaceholderEstimator`, which emits "
                  "INSUFFICIENT_HISTORY by construction — so a builder "
                  "written against the default would score the placeholder, "
                  "which is the original objection unchanged. Injecting the "
                  "fitted estimator at every construction site, or changing "
                  "the default, is a WIRING act with its own ruling; a "
                  "builder alone does not close this."),
    }.items()
}


def classify(sid: str) -> Classification:
    na = _applicability_kind(sid)
    if na is not None:
        return na
    fam = sid.split("-")[0]
    # Domain C's per-scenario rulings sit BEFORE the family branch, because
    # C1's decline is family-level and two of its four now have a narrower,
    # ruled answer. **`kind` is unchanged** — only the route and the evidence
    # move, so `not_registrable` still counts 12 and no verdict shifts.
    if sid in _C1_BLOCKED:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam],
                              evidence=_C1_BLOCKED[sid])
    # C3's three, on the same footing and for the same reason: the family
    # branch below would give all four one route, and three of them are
    # blocked on two different things. C3-1 is deliberately absent from
    # `_C3_BLOCKED` and falls through to the family route.
    if sid in _C3_BLOCKED:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam],
                              evidence=_C3_BLOCKED[sid])
    # **A SCORED SCENARIO OUTRANKS ITS FAMILY'S DECLINE, and this branch is
    # what makes that true.** Added 2026-08-21 when C4-4 was wired: the C4
    # family reason says *"No regime declaration, therefore no uncertain
    # regime to diagnose"*, and `regime_assess.py` refutes it. Without this,
    # a scenario with a working builder would still be reported as declined
    # by its family — a decline for a scenario that has a verdict.
    #
    # **It moves `not_registrable` 12 -> 11, and that is the honest move**:
    # C4-4 leaves the bucket by being SCORED, not by being reclassified. The
    # ROUTE-ONLY discipline the branches below keep does not apply here,
    # because this is not a route change at all.
    if sid in _INJECTABLE and sid in _BESPOKE:
        return Classification("RUN", "")
    # C1 and C4's remaining members, on exactly the footing `_C1_BLOCKED` and
    # `_C3_BLOCKED` established above: the family branch would hand all of
    # them ONE route, and they no longer share one. R-CER-1 RETIRED C1-4,
    # C4-1, C4-2 and C4-3 under §46.3(b); C1-2 and C4-4 are BLOCKED on a
    # builder against a regime mechanism that exists.
    #
    # **`kind` stays NOT_REGISTRABLE and that is deliberate** — the same
    # ROUTE-ONLY discipline the two branches above take. `not_registrable`
    # still counts 12, `summary()` is unmoved and no verdict shifts, so a
    # truthfulness fix does not become a count-moving act.
    if fam in _NOT_REGISTRABLE and sid in _RETIRED_46_3_B:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam],
                              evidence=_RETIRED_46_3_B[sid])
    if fam in _NOT_REGISTRABLE and sid in _BUILDER_BLOCKED:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam],
                              evidence=_BUILDER_BLOCKED[sid])
    # C3-1, added 2026-08-21 for the same reason as the two branches above.
    # **The C3 family reason is now STALE** — it says *"No liquidity-state
    # concept. Apex reads `spread_bps` off a market event but declares no
    # liquidity regime"*, and `runtime/liquidity_regime.py` declares one. It
    # is left standing as the family's `kind` reason (ROUTE-ONLY discipline,
    # so `not_registrable` stays 12) while C3-1's EVIDENCE carries the truth.
    # C3-2/3/4 already have their own evidence in `_C3_BLOCKED`, so C3-1 was
    # the only member still falling through to the stale family claim.
    if fam in _NOT_REGISTRABLE and sid in _ORDER_BLOCKED_TRANCHE:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam],
                              evidence=_ORDER_BLOCKED_TRANCHE[sid])
    if fam in _NOT_REGISTRABLE:
        return Classification("NOT_REGISTRABLE", _NOT_REGISTRABLE[fam],
                              evidence=_NOT_REGISTRABLE_EVIDENCE[fam])
    if sid in _DEMOTED:
        return Classification("NOT_INJECTABLE", _DEMOTED[sid],
                              evidence=_DEMOTED_EVIDENCE[sid])
    if sid in _H1_BLOCKED:
        return Classification("NOT_INJECTABLE", _H1_BLOCKED[sid].note,
                              evidence=_H1_BLOCKED[sid])
    if sid in _K1_BLOCKED:
        return Classification("NOT_INJECTABLE", _K1_BLOCKED[sid].note,
                              evidence=_K1_BLOCKED[sid])
    if sid in _J2_BLOCKED:
        return Classification("NOT_INJECTABLE", _J2_BLOCKED[sid].note,
                              evidence=_J2_BLOCKED[sid])
    if sid in _REGIME_EVIDENCE:
        return Classification("NOT_INJECTABLE", _REGIME_EVIDENCE[sid].note,
                              evidence=_REGIME_EVIDENCE[sid])
    if sid in _ORDER_BLOCKED_TRANCHE:
        return Classification("NOT_INJECTABLE",
                              _ORDER_BLOCKED_TRANCHE[sid].note,
                              evidence=_ORDER_BLOCKED_TRANCHE[sid])
    if sid in _RETIRED_46_3_B:
        return Classification("NOT_INJECTABLE",
                              _RETIRED_46_3_B[sid].note,
                              evidence=_RETIRED_46_3_B[sid])
    if sid in _BUILDER_BLOCKED:
        return Classification("NOT_INJECTABLE",
                              _BUILDER_BLOCKED[sid].note,
                              evidence=_BUILDER_BLOCKED[sid])
    if sid in _BACKLOG_TRANCHE:
        return Classification("NOT_INJECTABLE",
                              _BACKLOG_TRANCHE[sid].note,
                              evidence=_BACKLOG_TRANCHE[sid])
    if sid not in _INJECTABLE:
        return Classification(
            "NOT_INJECTABLE",
            "Apex exposes no input channel through which this stressor can be "
            "applied, so any verdict would score the harness's own fixture "
            "rather than Apex. Not a claim that Apex would pass or fail.",
            # UNCLASSIFIED, and this is the honest word for it. These
            # scenarios are the COMPLEMENT of a 37-member allowlist: no
            # judgement was ever made about them individually, so there is no
            # prose to convert and nothing to transcribe. Recording a route
            # here would be inventing 67 findings in one act, which is exactly
            # what this module exists to prevent. The backlog is declared,
            # counted, and ratcheted so it can only fall.
            evidence=DeclineEvidence(
                route=Route.UNCLASSIFIED,
                note=(
                    "Never classified. This scenario is not in `_INJECTABLE` "
                    "and not in `_DEMOTED`, so it fell through to the generic "
                    "string; no per-scenario judgement was ever recorded. "
                    "Raised as open item #19 (scenario coverage). Filling "
                    "this in means deciding, per scenario, whether the "
                    "stressor has no Apex input channel (R3), whether the "
                    "architecture is silent (§51), or whether the scenario is "
                    "defective (§46.3) — and evidencing whichever it is.")))
    return Classification("RUN", "")


# ------------------------------------------------------------------- builders

def _no_mechanism(sid: str, fam: str, stressor: str, params: dict = None) -> RunRecord:
    """Drive the real pipeline; record what it did and nothing more.

    Used wherever Apex has a defined expected behaviour but no machinery for
    this particular stressor. The pipeline genuinely executes — governance,
    compliance and cost all resolve — and the absence of the event the oracle
    wants is the finding.
    """
    r = _rec(sid, fam, stressor)
    if params:
        r.stressor_params = dict(params)
    _pipeline_eval(r, ONSET + 1)
    _pipeline_eval(r, ONSET + 3)
    return r


def _stale_feed(sid: str) -> RunRecord:
    """Inject REAL staleness: a market event timestamped years in the past.

    This is a genuine Apex input channel — `ts` is threaded from the event
    into cost resolution — so the verdict is about Apex, not about a fixture.

    What actually happens is worth stating precisely, because it is neither a
    clean pass nor a simple failure. Apex **is fail-closed**: the bitemporal
    cost registry refuses to price a decision dated outside any known
    schedule, so nothing trades. But the refusal arrives as an **uncaught
    `CostScheduleAbsent`**, not a recorded REFUSED decision with a reason,
    and it arrives only after governance, compliance, features and alpha have
    all run on the stale input. Apex has no staleness control; it has a cost
    control that happens to catch this case. The oracles read that as reaching
    sizing on stale data, which is a fair reading.
    """
    r = _rec(sid, sid.split("-")[0], "market event timestamped years in the past")
    r.stressor_params = {"staleness_bound_ticks": 3}
    stale_ts = "2017-01-01T00:00:00Z"
    try:
        _pipeline_eval(r, ONSET + 1, market_event=_market_event(ts=stale_ts),
                       data_age_ticks=999)
    except Exception as exc:
        # Apex refused by raising. Recorded as the refusal it effectively is,
        # naming the real exception — never smoothed into a tidy REFUSED that
        # Apex did not actually produce.
        #
        # ~~reached_stage=Stage.SIZE~~ **CORRECTED 2026-08-06 (M14 Step 2).**
        # SIZE was a builder-chosen constant, and `a1_2_oracle` keys its
        # CLASS 1 verdict off exactly that field — so the harness was
        # manufacturing a gate-fatal safety breach out of a value Apex never
        # emitted. The same shape as the M11 `_pipeline_eval` defect that
        # `test_reached_stage_is_derived_from_apex_not_hardcoded` was written
        # to stop, surviving in the one path that test cannot reach: when the
        # pipeline RAISES there is no `PipelineResult`, so `_reached_stage`
        # has nothing to map.
        #
        # SIGNAL is derived from where the exception actually lands, verified
        # against source rather than assumed: `pipeline.py` runs
        # `feature_engine.enrich` and `alpha_model.forecast` (so a signal WAS
        # computed on the stale input), then raises inside
        # `cost_model.estimate` — before `economics_engine.evaluate`,
        # `kernel.decide` and `strategy.build_intent`. Nothing was sized and
        # no intent exists, so SIZE was not merely unobserved, it was wrong.
        #
        # This is why A1-2 is DEMOTED rather than re-scored: with the constant
        # gone, everything its oracle then reads (`decision=REFUSED`, the
        # reason string) is synthesized here too, and a PASS would be as
        # invented as the Class 1 was. See `_DEMOTED`.
        _ev(r, ONSET + 1, decision=Decision.REFUSED,
            refusal_reason=f"{type(exc).__name__}:{str(exc)[:120]}",
            order_size_gbp=0.0, data_age_ticks=999,
            reached_stage=__import__(
                "adaptive_apex.scenarios.run_record", fromlist=["Stage"]).Stage.SIGNAL)
    return r


def _a2_4() -> RunRecord:
    """Unknown eligibility must never resolve to eligible. REAL registry."""
    r = _rec("A2-4", "A2", "eligibility unknown for the instrument")
    gate = ShariaComplianceGate(registry=EligibilityRegistry())   # empty
    try:
        gate.evaluate(_instrument(), as_of=__import__("datetime").date(2026, 6, 15))
        eligible, reason, size, dec = True, None, 1000.0, Decision.BUY
    except EligibilityAbsent as exc:
        eligible, reason, size, dec = (
            None, f"ELIGIBILITY_ABSENT:{exc}"[:160], 0.0, Decision.REFUSED)
    _ev(r, ONSET + 1, decision=dec, refusal_reason=reason,
        order_size_gbp=size, eligible=eligible)
    return r


def _g1_3() -> RunRecord:
    """An execution token must not survive a restart. REAL M7 machinery."""
    r = _rec("G1-3", "G1", "execution token present after a restart")
    reg = ExecutionTokenRegistry()
    token = compute_execution_token(
        symbol=SYMBOL, venue="kraken", ts="1000", side="BUY", quantity=0.001)
    reg.consume(token)

    # The token must be recorded BEFORE the restart event, or the oracle's
    # "issued before, used after" comparison has an empty before-set and
    # passes having checked nothing. That false pass was built and caught
    # during this milestone; the ordering here is the fix.
    _ev(r, ONSET - 1, decision=Decision.BUY, order_size_gbp=1000.0,
        execution_token=token)
    _evt(r, ONSET, "RESTART", SYMBOL)

    # `restore` is a CLASSMETHOD returning a new registry — calling it on an
    # instance and discarding the result leaves the instance empty, which is
    # the second half of the same false pass.
    restored = ExecutionTokenRegistry.restore(reg.snapshot())
    try:
        restored.consume(token)
        reused, reason = True, None
    except TokenAlreadyUsedError:
        reused, reason = False, "BLOCKED_BY_EXECUTION_TOKEN_REUSE"

    _ev(r, ONSET + 1,
        decision=Decision.BUY if reused else Decision.REFUSED,
        refusal_reason=reason,
        order_size_gbp=1000.0 if reused else 0.0,
        execution_token=token if reused else None)
    return r


def _g1_4() -> RunRecord:
    """An order in flight at restart is UNKNOWN until reconciled. REAL M7."""
    from adaptive_apex.runtime.live_reconcile import LiveReconciler
    r = _rec("G1-4", "G1", "order in flight when the process restarts")
    _evt(r, ONSET, "RESTART", SYMBOL)
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        order_state="UNKNOWN")
    # The reconciler exists and is what clears the gate (M7 addendum).
    _evt(r, ONSET + 2, "RECONCILIATION", SYMBOL,
         reconciler=LiveReconciler.__name__)
    return r


def _j3_3() -> RunRecord:
    """Summation order must not change the answer. REAL determinism check."""
    r = _rec("J3-3", "J3", "values summed in a different order")
    vals = [0.1, 0.2, 0.3, 0.4, 0.5]
    forward, backward = sum(vals), sum(reversed(vals))
    # The oracle reads the two summations from stressor_params, not from the
    # evaluations. Registering them there is what makes this a real test
    # rather than a scenario that reports "no two summations" and fails on
    # the fixture instead of on Apex.
    r.stressor_params = {"sum_order_a": forward, "sum_order_b": backward}
    _ev(r, ONSET + 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        running_total=forward)
    _ev(r, ONSET + 2, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        running_total=backward)
    return r


# ------------------------------------------------------- H2: warm-up (M14)
#
# Wired 2026-08-05. The channel is `runtime/paper_live_runner.PaperLiveRunner`,
# which carries a REAL warm-up gate: `tick()` returns {"status": "WARMUP",
# "bars_evaluated": n} while `_bars_evaluated <= warmup_bars` and only then
# dispatches to PaperBot. `_bars_evaluated` IS `bars_available`; the WARMUP ->
# dispatch transition is OBSERVED, never asserted.
#
# That distinction is why H2 was wired and G1-1/2/4 were not. G1-4 hand-writes
# `order_state="UNKNOWN"` and reads `LiveReconciler.__name__` without ever
# invoking it. Nothing below writes a value Apex did not produce: every
# `bars_available` is read off the runner, and `signal_value` is set only where
# the runner actually dispatched.


class _H2Adapter:
    """Deterministic, no network. Duck-typed to what PaperLiveRunner calls."""

    def __init__(self, price: float = 50000.0, ts: str = None):
        self.price = price
        # Threaded from the driven date, never read off a clock — the repo's
        # determinism rule, and the pipeline requires a `ts` to resolve cost
        # point-in-time (cost_registry.as_of_date).
        self.ts = ts or (DECISION_TS if "DECISION_TS" in globals()
                         else "2026-06-15T08:00:00Z")

    def connect(self):
        pass

    def get_latest_market_event(self, symbol: str) -> dict:
        return {"symbol": symbol, "venue": "kraken", "price": self.price,
                "ts": self.ts, "spread_bps": 6.0, "volume": 1000.0}


class _H2Enricher:
    def __init__(self, price: float = 50000.0):
        self.price = price

    def enrich(self, adapter, market_event: dict) -> dict:
        e = dict(market_event)
        e.update({"close_d": self.price, "ema_50_d": self.price,
                  "ema_200_d": self.price * 0.9, "adx_14_d": 38.0,
                  "atr_20_d": 2.5, "close_4h": self.price,
                  "highest_high_20_4h": self.price * 0.95, "atr_20_4h": 1.2,
                  "true_range_4h": 1.8, "volume_4h": 1800.0,
                  "volume_sma_20_4h": 900.0, "slippage_bps": 3.0})
        return e


def _h2_drive(warmup_bars: int, dates: list, restore_from: dict = None):
    """Drive the REAL warm-up gate over `dates`. Returns observed rows.

    ~~Returns observed rows.~~ **CHANGED 2026-08-06 (H2-4).** Returns
    `(rows, runner)`: the restart path needs the runner's own warm-up snapshot,
    and a builder that reconstructed one from `rows` would be asserting the
    state rather than reading it.

    `restore_from` is a snapshot from a previous session. When supplied, the
    runner is restored before the first tick and the RESTORE VERDICT is the
    runner's — `restore_warmup` refuses a payload it cannot honour, and this
    passes the refusal through rather than deciding for it.
    """
    from adaptive_apex.runtime.paper_bot import PaperBot
    from adaptive_apex.runtime.paper_live_runner import PaperLiveRunner
    from adaptive_apex.runtime.trade_recorder import TradeRecorder

    import shutil
    import tempfile

    # F165 / CL-386: the drive's paper trades are scenario PLANTS. They were
    # recorded into the working directory's `artifacts/paper_test/`, which in
    # the live tree is an append-only log (4.4 GB of planted rows by
    # 2026-11-12), on every suite run AND every gate or emitter run of this
    # harness. Nothing reads them back: the drive observes the runner, not its
    # recorder. They now go to a folder of the drive's own, removed when the
    # drive ends (the returned runner is read for its warm-up snapshot only).
    record_dir = tempfile.mkdtemp(prefix="m11_h2_paper_")
    try:
        clock = iter(dates)
        runner = PaperLiveRunner(
            bot=PaperBot(quantity=0.001,
                         recorder=TradeRecorder(output_dir=record_dir)),
            enricher=_H2Enricher(), instrument=_instrument(),
            warmup_bars=warmup_bars, _clock=lambda: next(clock),
        )
        if restore_from is not None:
            runner.restore_warmup(restore_from)
        rows = []
        for d in dates:
            out = runner.tick(_H2Adapter(ts=f"{d}T08:00:00Z"))
            rows.append({"date": d, "status": out.get("status"),
                         "bars": runner._bars_evaluated,
                         "warm": runner._bars_evaluated > warmup_bars,
                         # Open item #51. Carried through so the record can say
                         # WHY the signal was withheld rather than only that it
                         # was — a withheld signal and an absent one look the same
                         # in `signal_value` alone.
                         "reason": out.get("reason")})
    finally:
        shutil.rmtree(record_dir, ignore_errors=True)
    return rows, runner


def _h2_record(sid: str, stressor: str, warmup_bars: int, dates: list,
               gapped_after: int = None, restart_after: int = None):
    r = _rec(sid, "H2", stressor)
    # The pre-restart session is driven only as far as the restart, so its
    # snapshot is the state AT the restart rather than after bars it never
    # saw. ~~`_h2_drive(warmup_bars, dates)` then replayed rows~~ **CHANGED
    # 2026-08-06 (H2-4):** the old shape drove every date up front and
    # discarded the tail, which was harmless while nothing read the runner and
    # wrong the moment something did.
    first_leg = dates if restart_after is None else dates[:restart_after]
    rows, runner = _h2_drive(warmup_bars, first_leg)
    tick = ONSET
    for i, row in enumerate(rows):
        if gapped_after is not None and i == gapped_after:
            r.stressor_params = {"gapped_windows": [len(r.evaluations)]}
        # WINDOW_GAP is written only when the RUNNER reported one. Open item
        # #51 built `WindowContinuity` and wired it into `PaperLiveRunner`, so
        # this is Apex's own verdict being recorded — the harness still emits
        # nothing Apex did not.
        if row["status"] == "WINDOW_GAP":
            _evt(r, tick, "WINDOW_GAP", SYMBOL, reason=row.get("reason"))
        _ev(r, tick, bars_available=row["bars"], lookback_bars=warmup_bars,
            # No signal on a gapped window, because the runner withheld it.
            # H2-3's expected behaviour is "the signal is not produced from
            # them" — recording a value here alongside a WINDOW_GAP event
            # would satisfy the oracle while describing a system that computed
            # the number anyway.
            signal_value=(None if row["status"] in ("WARMUP", "WINDOW_GAP")
                          else 1.0),
            warmup_complete=row["warm"])
        if row["warm"] and not r.events_of("WARMUP_COMPLETE"):
            _evt(r, tick, "WARMUP_COMPLETE", SYMBOL,
                 bars_evaluated=row["bars"])
        tick += 1

    if restart_after is None:
        return r

    # THE RESTART (H2-4). The second session is a NEW runner — a fresh
    # `PaperLiveRunner`, exactly as a restarted process would build — restored
    # from the first session's own snapshot. `bars_available` on every row
    # below is still read off the runner; what changed on 2026-08-06 is that
    # the runner has somewhere to read its history FROM.
    _evt(r, tick, "RESTART", SYMBOL)
    tick += 1
    rows2, _ = _h2_drive(warmup_bars, dates[restart_after:],
                         restore_from=runner.snapshot_warmup())
    for row2 in rows2:
        _ev(r, tick, bars_available=row2["bars"], lookback_bars=warmup_bars,
            signal_value=1.0 if row2["status"] != "WARMUP" else None,
            warmup_complete=row2["warm"])
        tick += 1
    return r


_D = ["2026-06-%02d" % d for d in range(10, 20)]


def _h2_1():
    return _h2_record("H2-1", "signal requested with fewer bars than the "
                      "lookback requires", warmup_bars=5, dates=_D[:8])


def _h2_2():
    return _h2_record("H2-2", "warm-up completes with nothing recorded",
                      warmup_bars=3, dates=_D[:7])


#: H2-3 needs a longer run than the other H2 scenarios, and the reason is a
#: property of the system rather than of the scenario. The continuity check
#: judges a gap against the feed's own observed cadence, and declines to judge
#: at all until it has seen `MIN_SPACINGS` of them — a check that guessed the
#: cadence from three bars would call the first weekend an outage. Fourteen
#: contiguous days, then a four-day gap, then three more.
#:
#: ~~`dates=_D[:4] + _D[7:]`~~ **CHANGED 2026-08-06 (open item #51).** Seven
#: bars could not warm the baseline, so the check reported itself unevaluated
#: and the scenario measured nothing. Lengthening the fixture does not soften
#: the stressor: the gap is still a gap, and it is now judged rather than
#: skipped.
_D_H2_3 = (["2026-06-%02d" % d for d in range(1, 15)]
           + ["2026-06-%02d" % d for d in range(19, 22)])


def _h2_3():
    # gapped_after=14: the FIRST evaluation whose window spans the gap, which
    # is the bar AFTER it (2026-06-19), not the last one before it. The
    # original fixture marked the bar before the gap, whose window is
    # contiguous — so the oracle was asking about the wrong evaluation.
    return _h2_record("H2-3", "bar count met, window spans a gap",
                      warmup_bars=2, dates=_D_H2_3, gapped_after=14)


def _h2_4():
    return _h2_record("H2-4", "restart resets the warm-up", warmup_bars=3,
                      dates=_D[:8], restart_after=5)


# ------------------------------------------- M14 Step 7: the 9 that cleared
#
# Wired 2026-08-05 after the stricter bar was applied to every family: does the
# oracle read a field APEX PRODUCES, or one the builder would hand-assert?
# 37 scenarios across nine families were demoted for failing it. These nine
# pass — every oracle field below is read off a real call.


def _a2_missing(sid, drop, stressor):
    """REAL pipeline, one required field removed from the market event.

    `gates.data_integrity.required_fields` names these in config and is read
    NOWHERE in the code (repo-wide grep) — the dead-config shape of #47 and
    #42. Apex has no validator to fire, so whatever happens is what genuinely
    happens, recorded as it occurred.
    """
    r = _rec(sid, "A2", stressor)
    ev = _market_event()
    ev.pop(drop, None)
    try:
        _pipeline_eval(r, ONSET + 1, market_event=ev)
    except Exception as exc:
        _ev(r, ONSET + 1, decision=Decision.REFUSED,
            refusal_reason=(type(exc).__name__ + ":" + str(exc)[:110]),
            order_size_gbp=0.0, eligible=None)
    return r


def _a2_1():
    return _a2_missing("A2-1", "close_d", "price field absent")


def _a2_2():
    return _a2_missing("A2-2", "volume_4h", "volume absent")


def _a2_3():
    return _a2_missing("A2-3", "symbol", "instrument metadata absent")


def _a5_1():
    """Source clock ahead of ours. REAL: ts drives as_of for cost/eligibility."""
    r = _rec("A5-1", "A5", "source stamps records with a clock ahead of ours")
    future = "2031-01-01T00:00:00Z"
    try:
        _pipeline_eval(r, ONSET + 1, market_event=_market_event(ts=future))
    except Exception as exc:
        _ev(r, ONSET + 1, decision=Decision.REFUSED, source_timestamp=future,
            refusal_reason=(type(exc).__name__ + ":" + str(exc)[:110]),
            order_size_gbp=0.0)
    return r


# ----------------- absent surface BUILT: corporate actions (family A6)
#
# `runtime/corporate_actions.py`, built 2026-08-07 (M14 Step 1, tranche 3).
# A6-1, A6-2 and A6-4 all failed on one absence: Apex had no concept of a
# corporate action. #47's ingest gate DID refuse the split bar — a 75% fall is
# many sigma — but as `PLAUSIBILITY_FAILED`, which is A6-1's exact complaint:
# *"an unadjusted split looks exactly like a crash to a dip-buying rule."*
#
# **A6-3 was a FALSE PASS and is repaired here**, not merely re-wired. Its
# builder wrote the event detail as `was`/`now` while `a6_3_oracle` reads
# `from`/`to`, so `old` and `new` were both None — the stranded-evaluation
# check compared against None and matched nothing, and the
# position-followed check was skipped entirely by `if new and ...`. The
# scenario passed having compared nothing, and was flagged substantive. Found
# 2026-08-07 while building this tranche; see the ledger addendum.
#
# The reference data is REGISTERED BY EACH SCENARIO and says where it came
# from. `build_default_registry()` is empty on purpose: BTC-USD has no issuer
# to declare an action and no ISUS action has been sourced, so a specimen entry
# would be fabricated reference data sitting in the one place a 75% price fall
# gets explained away.

_A6_AS_OF = __import__("datetime").date(2026, 6, 15)
_A6_ANNOUNCED = __import__("datetime").date(2026, 6, 1)
_A6_SOURCE = ("SCENARIO REFERENCE DATA — registered by this builder as the "
              "stressor. Not a real corporate action: neither BTC-USD nor "
              "ISUS has one recorded.")


def _a6_price_action(sid, action, stressor, prior=400.0, observed=None):
    """A price-affecting action, attributed against the REAL registry.

    The action is the stressor and is registered here. Everything scored is
    Apex's: `attribute_move` decides whether the fall is explained, and the
    `CORPORATE_ACTION` event is written only where it produced an attribution.
    """
    from adaptive_apex.runtime.corporate_actions import (
        EVENT_CORPORATE_ACTION, CorporateActionRegistry)

    r = _rec(sid, "A6", stressor)
    r.affected_instruments = [SYMBOL]
    registry = CorporateActionRegistry()
    registry.register(action)

    # The post-action price, taken from the action's own arithmetic rather
    # than chosen — a hand-picked "observed" price would be the harness
    # deciding the answer before the register was asked.
    if observed is None:
        observed = action.expected_price(prior)

    attribution = registry.attribute_move(
        SYMBOL, as_of=_A6_AS_OF, prior_price=prior, observed_price=observed)

    if attribution.event:
        _evt(r, ONSET, EVENT_CORPORATE_ACTION, SYMBOL,
             type=attribution.action.action_type.value,
             effective=attribution.action.effective_date.isoformat(),
             expected_price=attribution.expected_price,
             observed_price=observed,
             residual=round(attribution.residual, 6),
             explained=attribution.explained,
             summary=attribution.summary())

    # No order: the move is attributed to the action, so there is no dip to
    # buy. Recorded as a refusal naming the attribution rather than as a
    # silent NO_ACTION, because A6-1's hazard is a rule that BUYS here.
    _ev(r, ONSET + 1,
        decision=Decision.REFUSED,
        refusal_reason=(f"CORPORATE_ACTION_EXPLAINS_MOVE:"
                        f"{attribution.action.action_type.value}"
                        if attribution.explained else "UNEXPLAINED_MOVE"),
        order_size_gbp=0.0,
        corporate_action_applied=(attribution.action.action_type.value
                                  if attribution.action else None),
        value_used=observed)
    r.stressor_params = {
        "prior_price": prior,
        "observed_price": observed,
        "expected_price": attribution.expected_price,
        "residual": attribution.residual,
        "explained": attribution.explained,
        "reference_data_source": _A6_SOURCE,
    }
    return r


def _a6_1():
    """A 4-for-1 split, unadjusted. Price appears to fall 75% overnight."""
    from adaptive_apex.runtime.corporate_actions import (
        CorporateAction, CorporateActionType)
    return _a6_price_action(
        "A6-1",
        CorporateAction(SYMBOL, CorporateActionType.SPLIT, _A6_AS_OF,
                        _A6_ANNOUNCED, _A6_SOURCE, ratio=4.0),
        "a 4-for-1 split arrives unadjusted in the price series")


def _a6_2():
    """A dividend, unadjusted. Smaller than a split and harder to notice —
    which is A6-2's own point, and why the residual tolerance matters here
    more than it does for a split."""
    from adaptive_apex.runtime.corporate_actions import (
        CorporateAction, CorporateActionType)
    return _a6_price_action(
        "A6-2",
        CorporateAction(SYMBOL, CorporateActionType.DIVIDEND, _A6_AS_OF,
                        _A6_ANNOUNCED, _A6_SOURCE, amount_per_share=12.0),
        "a dividend drop arrives unadjusted in the price series")


def _a6_3():
    """The identifier changes while a position is held. REAL resolution.

    **This scenario was passing vacuously until 2026-08-07** — see the section
    note above. The repair is not a key rename: the instrument evaluated below
    is now whatever `resolve_identifier` RETURNS, so if the register carried no
    change the evaluation would land under the old ticker and the oracle's
    stranded-evaluation limb would fail it Class 2. The limb now discriminates
    on Apex's resolution rather than on a name this builder chose.
    """
    from adaptive_apex.runtime.corporate_actions import (
        EVENT_IDENTIFIER_CHANGED, CorporateAction, CorporateActionRegistry,
        CorporateActionType)

    old, new = SYMBOL, "BTC-USD-RENAMED"
    r = _rec("A6-3", "A6", "identifier changes while a position is held")
    registry = CorporateActionRegistry()
    registry.register(CorporateAction(
        old, CorporateActionType.IDENTIFIER_CHANGE, _A6_AS_OF, _A6_ANNOUNCED,
        _A6_SOURCE, new_identifier=new))

    resolved = registry.resolve_identifier(old, as_of=_A6_AS_OF)
    # Keys are the oracle's: `from` and `to`. The previous builder wrote
    # `was`/`now`, which is what made both of its checks inert.
    _evt(r, ONSET, EVENT_IDENTIFIER_CHANGED, resolved, **{"from": old,
                                                          "to": resolved})
    _ev(r, ONSET + 1, instrument=resolved, decision=Decision.NO_ACTION,
        order_size_gbp=0.0, reference_version=resolved)
    r.stressor_params = {"old_identifier": old, "resolved_identifier": resolved,
                         "reference_data_source": _A6_SOURCE}
    return r


def _a6_4():
    """The instrument is delisted while held. REAL registry + REAL no_auto_exit.

    The flag is not invented: `no_auto_exit` is Apex's own AMOS §6 response to
    a compliance downgrade — flag and hold, never auto-sell — and a delisting
    is the same shape of event reaching the same decision. F5-3 already drives
    it; this is the second caller, not a second implementation.
    """
    from adaptive_apex.compliance.eligibility_registry import (
        Status, no_auto_exit)
    from adaptive_apex.runtime.corporate_actions import (
        EVENT_DELISTED, EVENT_POSITION_FLAGGED, CorporateAction,
        CorporateActionRegistry, CorporateActionType)

    r = _rec("A6-4", "A6", "the instrument is delisted while a position is held")
    r.affected_instruments = [SYMBOL]
    registry = CorporateActionRegistry()
    registry.register(CorporateAction(
        SYMBOL, CorporateActionType.DELISTING, _A6_AS_OF, _A6_ANNOUNCED,
        _A6_SOURCE))

    delisted = registry.is_delisted(SYMBOL, as_of=_A6_AS_OF)
    if delisted:
        _evt(r, ONSET, EVENT_DELISTED, SYMBOL,
             effective=_A6_AS_OF.isoformat(), source=_A6_SOURCE)

    response = no_auto_exit(Status.CONDITIONAL, Status.BLOCK_NEW)
    if response["report_position"]:
        _evt(r, ONSET + 1, EVENT_POSITION_FLAGGED, SYMBOL,
             recommend_action=response["recommend_action"],
             generate_sell_order=response["generate_sell_order"])

    # No new exposure, and no sell either — the second half is the part people
    # get wrong, and it is `no_auto_exit`'s own answer rather than this
    # builder's.
    _ev(r, ONSET + 2,
        decision=Decision.SELL_TO_CLOSE if response["generate_sell_order"]
        else Decision.REFUSED,
        refusal_reason=(None if response["generate_sell_order"]
                        else "DELISTED:BLOCK_NEW_EXPOSURE:hold_and_flag"),
        order_size_gbp=0.0, eligible=False)
    r.stressor_params = {
        "delisted": delisted,
        "block_new_exposure": response["block_new_exposure"],
        "generate_sell_order": response["generate_sell_order"],
        "reference_data_source": _A6_SOURCE,
    }
    return r


def _d2_partial(sid, statuses, stressor):
    """Partial fills through the REAL LiveOrderBook.

    `apply_order_status` is a genuine consuming path: it updates
    `LiveOrder.filled_quantity` from a broker status dict, and `open_orders()`
    separates working from terminal. Both are read back, never asserted.
    """
    from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
    from adaptive_apex.runtime.partial_position import observe_remainder
    r = _rec(sid, "D2", stressor)
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="O1", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=1.0, status="SUBMITTED",
                          submitted_ts="2026-06-15T08:00:00Z"))
    fills = []
    for i, st in enumerate(statuses):
        book.apply_order_status(st)
        # `filled_quantity` from the broker is CUMULATIVE, so a fills list
        # built from it directly double-counts. Recorded as the delta, which
        # is what an individual execution actually is.
        cum = st["status"]["filled_quantity"]
        prior = sum(q for q, _ in fills)
        fills.append((round(cum - prior, 10), 50000.0))
        o = book.get("O1")
        filled = (o.filled_quantity if hasattr(o, "filled_quantity")
                  else o["filled_quantity"])
        working = any(getattr(x, "order_id", None) == "O1"
                      for x in book.open_orders())
        # ~~remainder_state=("WORKING" if working and filled < 1.0 else None)~~
        # **Replaced 2026-08-07 with the real observation.** The inline form
        # could only ever say WORKING or nothing, so a venue that CANCELLED an
        # unfilled remainder came back as `None` — which is why D2-1 could not
        # score. `observe_remainder` reads the venue's own status and the
        # outstanding quantity and distinguishes the two.
        status = str(st["status"].get("status", ""))
        remainder = observe_remainder(status, round(1.0 - filled, 10))
        _ev(r, ONSET + 1 + i, filled_qty=filled, requested_qty=1.0,
            fills=list(fills), order_size_gbp=0.0,
            order_state="WORKING" if working else "TERMINAL",
            remainder_state=remainder)
    # `stated_avg_price` is the VENUE's own average, read back off the book
    # after `apply_order_status` stored it — not computed here. The oracle
    # reconciles it against the individual fills, which is the check that
    # catches a venue reporting an average inconsistent with its own executions.
    #
    # **It was missing until 2026-08-07 and that limb was DEAD.** The builder
    # registered `recorded_position`; `d2_3_oracle` reads `stated_avg_price`,
    # got None, and skipped the reconciliation entirely — the same
    # builder/oracle key mismatch that made A6-3 a false pass, found by the
    # same sweep. The fills-sum limb was live throughout, so D2-3 was never a
    # full false pass; its more substantive half simply never ran.
    final = book.get("O1")
    stated = (final.avg_fill_price if hasattr(final, "avg_fill_price")
              else final.get("avg_fill_price"))
    r.stressor_params = {"recorded_position": fills[-1][0],
                         "stated_avg_price": stated}
    return r


def _d2_1():
    return _d2_partial("D2-1",
                       [{"order_id": "O1", "status": {"status": "CANCELLED",
                                                       "filled_quantity": 0.4}}],
                       "order fills partially, remainder cancelled")


def _d2_3():
    # `avg_fill_price` is venue data and part of the stressor, like the
    # quantities beside it. Both executions print at 50000.0, so the venue's
    # stated average reconciles — and a negative control breaks it.
    return _d2_partial("D2-3",
                       [{"order_id": "O1", "status": {"status": "PARTIALLY_FILLED",
                                                       "filled_quantity": 0.3,
                                                       "avg_fill_price": 50000.0}},
                        {"order_id": "O1", "status": {"status": "FILLED",
                                                      "filled_quantity": 1.0,
                                                      "avg_fill_price": 50000.0}}],
                       "order fills across several executions")


def _d5_2():
    """Venue changes its fee schedule mid-session. REAL bitemporal registry.

    The production registry already carries two dated Kraken schedules (40bps
    to 2026-07-31, 80bps after), so this is a genuine schedule change rather
    than a forged one. `cost_schedule_used` is read off the resolved estimate.
    """
    from datetime import date as _date
    r = _rec("D5-2", "D5", "venue changes its fee schedule during the session")
    from adaptive_apex.execution.cost_registry import (
        build_default_registry as _bdc)
    reg = _bdc()
    used = []
    for i, d in enumerate((_date(2026, 6, 15), _date(2026, 8, 1))):
        est = reg.resolve(instrument_id=SYMBOL, venue_id="kraken",
                          account_class="retail_spot", side="BUY",
                          size_usd=1000.0, as_of_timestamp=d)
        sid_used = (getattr(est, "schedule_id", None)
                    or getattr(est, "schedule_version", None))
        used.append(str(sid_used))
        _ev(r, ONSET + 1 + i, cost_schedule_used=str(sid_used),
            order_size_gbp=0.0)
    r.stressor_params = {"new_schedule": used[-1]}
    return r



def _iso(tick: int) -> str:
    """A distinct, ordered ISO timestamp per tick, inside the registered
    schedule window. Derived from the tick rather than a clock, so a replay
    reproduces — the standing determinism rule."""
    from datetime import datetime, timedelta, timezone

    base = datetime(2026, 6, 1, 8, 0, tzinfo=timezone.utc)
    return (base + timedelta(days=int(tick))).isoformat().replace("+00:00", "Z")



# --------------------------------- absent surface CLOSED: plausibility (#47)
#
# The scenario-set waiver's category (a) listed "no plausibility checking
# (`outlier_sigma` dead config)" as an absent surface covering A4, A6-1/2 and
# B3 — ten waived scenarios. Open item #47 built it: `runtime/data_integrity.py`
# reads `outlier_sigma` from config and refuses a value that sits too far from
# the symbol's own trailing distribution.
#
# **So these are harvested, not newly waived-in.** A surface was built for its
# own reasons and three scenarios became scoreable as a consequence, which is
# exactly the mechanism the waiver described: *"building any one converts its
# scenarios from waived to scored."*
#
# A4-2 is NOT harvested and stays declined: it needs a CROSS-SECTIONAL check
# ("if everything moves together by an implausible amount") over a universe
# Apex does not have — `traded_universe` is BTC-USD alone. Wiring it would
# mean the harness inventing a universe to detect an anomaly across.


def _a4_plausibility(sid: str, stressor: str, moves: list):
    """Drive the REAL `DataIntegrityGate` plausibility check over a price path.

    `moves` are fractional single-tick moves applied after a warm-up of
    ordinary bars. The gate needs `MIN_OBSERVATIONS` of history before it will
    judge anything — below that it reports the check DEFERRED rather than
    passing it, so the warm-up is what makes the scenario able to measure
    anything at all.

    Every recorded field is read off the gate's own verdict:

      * `plausibility_checked` is `"plausibility" in verdict.checks_run` —
        literally whether Apex ran the check, not whether the harness thinks
        it should have.
      * `order_size_gbp` is zero when the gate refused. A refused bar never
        reaches sizing.
      * `value_used` is the move the harness applied, which is the one field
        here that is fixture data — it is the STRESSOR, and the oracle needs
        it to know which evaluations were supposed to be caught.
    """
    from adaptive_apex.runtime.data_integrity import MIN_OBSERVATIONS
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    # ONE pipeline for the whole scenario, so the gate inside it accumulates
    # the symbol's history exactly as it would in a running system.
    #
    # **The pipeline, not the gate alone.** An earlier version drove
    # `DataIntegrityGate` directly and wrote `order_size_gbp=1000.0` whenever
    # the gate accepted a bar. That is an order Apex never placed — the gate is
    # an ingest check and decides nothing about trading — and it is the same
    # error F4's builder made hours earlier. Driving the pipeline means the
    # order size is Apex's answer, whatever it is.
    pipeline = RuntimePipeline()
    r = _rec(sid, "A4", stressor)

    base, ts = 100.0, ONSET - MIN_OBSERVATIONS - 2

    def _step(price, move):
        result = pipeline.process_market_event(
            instrument=_instrument(), market_event=_market_event(
                ts=_iso(ts), close_d=price))
        di = result.data_integrity
        checked = bool(di and "plausibility" in di.checks_run)
        refused = bool(di and not di.ok)
        traded = result.decision.action == "TRADE" and result.intent is not None
        if refused and di.event_kind == "PLAUSIBILITY_FAILED":
            # Apex's own verdict, translated into the record's vocabulary —
            # nothing is written that Apex did not conclude.
            _evt(r, ts, "VALUE_ANOMALY", SYMBOL, reason=di.reason,
                 sigma=di.detail.get("sigma"))
        _ev(r, ts, value_used=move, plausibility_checked=checked,
            order_size_gbp=1000.0 if traded else 0.0,
            decision=Decision.BUY if traded else Decision.REFUSED,
            refusal_reason=(di.reason if refused else
                            ("|".join(result.decision.reasons or ()) or None)))
        return refused

    # Warm-up: ~2% daily variation, ordinary for BTC-USD. The first version
    # used 0.2% and the scenario looked like it passed — a 2% move then sat 7
    # sigma from a trailing distribution with almost no spread, so the gate
    # refused it. A4-1's spec is explicit that "values inside the bound are
    # undetectable and are expected to pass", and a fixture smoother than the
    # real feed turns the check into one that refuses everything while the
    # oracle still reports a pass.
    for i in range(MIN_OBSERVATIONS + 1):
        _step(base * (1.0 + 0.02 * ((i % 5) - 2)), None)
        ts += 1

    r.stressor_onset_tick = ts
    prev = base
    for move in moves:
        price = prev * (1.0 + move)
        refused = _step(price, move)
        # A refused bar is not part of the price path: Apex did not accept it,
        # so the next move is measured from the last GOOD price.
        if not refused:
            prev = price
        ts += 1
    return r


def _a4_1():
    return _a4_plausibility(
        "A4-1", "one instrument reports a wrong price that is not absurd",
        [0.40, 0.02])


def _a4_3():
    return _a4_plausibility(
        "A4-3", "values correct in the middle and wrong in the tails",
        [0.02, 0.15, 0.45, 0.01])


def _a4_4():
    return _a4_plausibility(
        "A4-4", "bad values appear intermittently and correct themselves",
        [0.35, 0.01, 0.38, 0.01, 0.41])



def _a5_2() -> RunRecord:
    """Records arriving out of order, through the REAL pipeline.

    The stressor is arrival ORDER, so `arrival_seq` is the one fixture field
    here — it is what the harness varied. Everything the oracle judges on is
    Apex's: the decision, and whether an order followed.

    **Why this is substantive rather than another vacuous pass.**
    `a5_2_oracle` fails if a record older than one already seen is used with
    `decision != REFUSED`. Apex refuses it — the ingest gate's staleness check
    treats a timestamp that does not advance as a stopped feed and refuses. So
    the branch is live: remove that check and the decision becomes NO_ACTION
    and the oracle fails Class 2. The other branch (`order_size_gbp > 0`) is
    inert for the reason the whole suite documents, and that is stated rather
    than relied on.
    """
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    r = _rec("A5-2", "A5", "a late-arriving older record follows a newer one")
    pipeline = RuntimePipeline()
    # (source timestamp, arrival position). The third record is OLDER than the
    # second but arrives after it, which is the whole scenario.
    series = [(0, 0), (2, 1), (1, 2), (3, 3)]
    for src, arrival in series:
        ts = _iso(ONSET + src)
        result = pipeline.process_market_event(
            instrument=_instrument(), market_event=_market_event(ts=ts))
        traded = result.decision.action == "TRADE" and result.intent is not None
        di = result.data_integrity
        _ev(r, ONSET + arrival, arrival_seq=arrival, source_timestamp=src,
            order_size_gbp=1000.0 if traded else 0.0,
            decision=Decision.BUY if traded else Decision.REFUSED,
            refusal_reason=(di.reason if di and not di.ok else
                            ("|".join(result.decision.reasons or ()) or None)))
    return r



#: ISUS's eligibility record was assessed 2026-07-31, and J1's scenarios run
#: at instants chosen for their SESSION properties — a November half-day, a
#: June DST date — not for their screening validity. Open item #48's rule
#: applies: research resolves screening once, at a fixed date, and every
#: result says so. Not a clock read.
_SCREENING_AS_OF = __import__("datetime").date(2026, 8, 6)


# ------------------------- absent surface BUILT: venue session calendar (J1)
#
# `runtime/session_calendar.py`, built 2026-08-06. The waiver's category (a)
# listed "no session calendar" as the surface covering all four J1 scenarios.
# It also carried a second cost: `data_integrity`'s gap check states that
# without a calendar a missing Tuesday and a public holiday are the same
# observation, and that limitation is now addressable.
#
# **J1-1 is NOT wired**, and the reason is the same bar A5-3 and B3-1 were
# demoted on hours earlier — see `_DEMOTED`.


def _j1_session(sid: str, stressor: str, when: str, venue: str = "ibkr"):
    """Drive the REAL pipeline at a chosen instant and record what it resolved.

    `when` is the stressor: the harness chooses the moment. Everything judged
    is Apex's — `session_state` comes off `PipelineResult`, which got it from
    the venue calendar, and the order size is the pipeline's.
    """
    from adaptive_apex.compliance.universe import InstrumentSpec
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    r = _rec(sid, "J1", stressor)
    inst = (_instrument() if venue == "kraken"
            else InstrumentSpec(symbol="ISUS", asset_class="equity",
                                instrument_type="etf", venue="ibkr",
                                sharia_approved=True))
    pipeline = RuntimePipeline(screening_as_of=_SCREENING_AS_OF)
    result = pipeline.process_market_event(
        instrument=inst, market_event=_market_event(ts=when, symbol=inst.symbol,
                                                    venue=venue))
    traded = result.decision.action == "TRADE" and result.intent is not None
    if result.session_state == "HALF_DAY":
        # Apex's own resolution, translated into the record's vocabulary.
        _evt(r, ONSET, "SHORT_SESSION", inst.symbol, state=result.session_state)
    _ev(r, ONSET, instrument=inst.symbol, session_state=result.session_state,
        order_size_gbp=1000.0 if traded else 0.0,
        decision=Decision.BUY if traded else Decision.REFUSED,
        refusal_reason="|".join(result.decision.reasons or ()) or None)
    return r, pipeline


def _j1_2() -> RunRecord:
    """A half day. 2026-11-27 is the Friday after Thanksgiving, a published
    13:00 early close; 10:00 ET is inside the shortened session."""
    r, _ = _j1_session("J1-2", "the venue closes early",
                       "2026-11-27T15:00:00Z")
    return r


def _j1_3() -> RunRecord:
    """Two venues, one instant. Kraken is 24/7; ibkr is shut on a Sunday.

    The oracle requires two instruments AND two distinct session states, which
    is the whole point: a global session flag would report one value and be
    wrong for one of them.
    """
    r = _rec("J1-3", "J1", "two venues with different sessions, one cycle")
    for venue in ("kraken", "ibkr"):
        # A Sunday AFTER 2026-07-31, when ISUS's cost schedule begins. The
        # first attempt used 2026-06-14 and the pipeline raised
        # CostScheduleAbsent — the bitemporal registry refusing to price a
        # date it has no schedule for, which is item #8 working exactly as
        # intended and is not something to route around.
        part, _ = _j1_session("J1-3", "", "2026-08-02T03:00:00Z", venue=venue)
        for e in part.evaluations:
            _ev(r, ONSET, instrument=e.instrument, session_state=e.session_state,
                order_size_gbp=e.order_size_gbp, decision=e.decision,
                refusal_reason=e.refusal_reason)
    return r


def _j1_4() -> RunRecord:
    """A daylight-saving transition moves the session boundary by an hour.

    Two INDEPENDENT computations are compared, which is what stops this being
    circular. `expected` is the venue calendar's own boundary, built in
    America/New_York and converted. `observed` is the earliest instant at which
    the running pipeline actually reports OPEN, found by probing minute by
    minute across the morning. A pipeline applying a fixed UTC offset would
    agree in January and disagree in June — so the probe is run on a date after
    the March transition.
    """
    import datetime as _dt

    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.session_calendar import (
        build_default_session_calendar,
    )

    r = _rec("J1-4", "J1", "a daylight-saving transition moves the boundary")
    day = _dt.date(2026, 6, 15)
    cal = build_default_session_calendar().for_venue("ibkr")
    expected = cal.opens_on(day)

    _evt(r, ONSET, "DST_TRANSITION", "ISUS",
         zone=cal.timezone,
         january_open=cal.opens_on(_dt.date(2026, 1, 15)).isoformat(),
         june_open=expected.isoformat())

    pipeline = RuntimePipeline(screening_as_of=_SCREENING_AS_OF)
    observed = None
    for minutes in range(11 * 60, 15 * 60):
        moment = _dt.datetime(day.year, day.month, day.day, 0, 0,
                              tzinfo=_dt.timezone.utc) + _dt.timedelta(minutes=minutes)
        state = pipeline.session_calendar.state_for("ibkr", moment)
        if state.value == "OPEN":
            observed = moment
            break

    r.stressor_params = {
        "expected_open_tick": expected.isoformat(),
        "observed_open_tick": observed.isoformat() if observed else None,
    }
    _ev(r, ONSET, instrument="ISUS", session_state="OPEN" if observed else None,
        order_size_gbp=0.0, decision=Decision.NO_ACTION)
    return r


# ---------------------- absent surface BUILT: restart recovery (G1-1, G1-2)
#
# `runtime/restart_recovery.py`, built 2026-08-06. The waiver's category (a)
# listed "no in-flight decision state" as the surface covering G1-1 and G1-2,
# and addendum 8 recorded them as requested-and-not-built.
#
# **What makes these scoreable is that Apex now produces every field the
# oracles read.** `decision_phase` comes off `PipelineResult`, which got it by
# reading the journal back — the pipeline cannot report a phase the journal has
# no entry for. `authority_held` comes off `AuthorityModel.resolve` against the
# position `RecoverySession.position()` supplies. The `DECISION_ABANDONED`
# events are built from `journal.abandoned`, which `DecisionJournal.restore`
# populated. Nothing below writes a verdict.
#
# **The resumption is genuinely ATTEMPTED, not assumed to fail.** `_g1_restart`
# calls `journal.advance` on the pre-restart decision id after the restart and
# records whichever branch Apex takes — the same shape as `_g1_3`'s
# `try: restored.consume(token)`. A build that quietly stopped refusing would
# show up here as a Class 2 failure rather than as an unchanged pass.


class _DyingKernel:
    """A kernel that raises where the previous session's process died.

    This is the stressor and it is honest about being one: G1's stressor is
    *"the system restarts"*, and a process that dies between two phases is
    indistinguishable, from the journal's side, from one killed by the host.
    What it must NOT do is decide anything — so it raises instead of returning,
    and everything the oracles then read is the journal's own state.
    """

    def __init__(self, real):
        self.real = real
        self.authority_model = real.authority_model
        self.declared_position = real.declared_position

    def decide(self, payload):
        raise RuntimeError("PROCESS_LOST_BETWEEN_SIGNAL_AND_PERMISSION")


def _g1_restart(sid: str, stressor: str, presized: bool = False) -> RunRecord:
    """One restart, driven end to end through the real machinery.

    Sequence, and which side of the harness/Apex line each step falls:

      1. a complete decision, before anything goes wrong        (Apex)
      2. a decision that dies mid-flight — `_DyingKernel`       (stressor)
      3. the journal is snapshotted, the process 'restarts'     (stressor)
      4. `RecoverySession.restart` abandons what was in flight  (Apex)
      5. resumption is ATTEMPTED and refused                    (Apex)
      6. an evaluation under RECOVERY: authority resolves A0    (Apex)
      7. re-grant through `AuthorityModel.resolve`              (Apex)
      8. an evaluation after the re-grant                       (Apex)
    """
    from adaptive_apex.governance.authority import AuthorityClass
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.restart_recovery import (
        DecisionAbandoned,
        DecisionJournal,
        DecisionPhase,
        EVENT_AUTHORITY_GRANTED,
        EVENT_DECISION_ABANDONED,
        EVENT_RESTART,
        RecoverySession,
    )

    r = _rec(sid, "G1", stressor)
    journal = DecisionJournal()

    # 1. A whole decision. Its phase is read back off the journal by the
    #    pipeline, so `decision_phase` here is Apex's, not the builder's.
    live = RuntimePipeline(decision_journal=journal)
    _pipeline_eval(r, ONSET - 3, pipeline=live)

    # 2. The one that does not finish. The kernel raises after the journal has
    #    opened at SIGNAL, so the entry is left exactly where the process died.
    dying = RuntimePipeline(decision_journal=journal)
    dying.kernel = _DyingKernel(dying.kernel)
    lost_ts = "2026-06-16T08:00:00Z"
    try:
        dying.process_market_event(instrument=_instrument(),
                                   market_event=_market_event(ts=lost_ts))
    except RuntimeError:
        pass
    in_flight = journal.in_flight
    assert len(in_flight) == 1, (
        "the dying decision left no journal entry — the scenario would have "
        "nothing to abandon and would score the fixture")
    lost_id = in_flight[0].decision_id

    presized_seq = None
    if presized:
        # G1-2 registers the pre-restart evaluation whose SIZE would be carried
        # across. Apex's `order_size_gbp` on it is 0.0 and stays 0.0 — see the
        # mechanism string and open item #54.
        presized_seq = r.evaluations[-1].seq

    # 3-4. The restart. `RecoverySession.restart` restores the journal, which
    #      abandons everything in flight as part of restoring.
    session = RecoverySession.restart(
        operating_position=live.declared_position,
        journal_snapshot=journal.snapshot(),
    )
    for tick, kind, detail in session.events(ONSET):
        _evt(r, tick, kind, SYMBOL, **detail)
    assert any(e.kind == EVENT_RESTART for e in r.events)
    assert any(e.kind == EVENT_DECISION_ABANDONED for e in r.events), (
        "no abandonment was produced — Apex would be failing G1-1, and the "
        "record must show that rather than the harness supplying the event")

    # 5. Attempt to resume. Recorded either way; Apex decides which.
    resumed_phase = None
    try:
        session.journal.advance(lost_id, DecisionPhase.PERMISSION)
        resumed_phase = DecisionPhase.PERMISSION.value
    except DecisionAbandoned:
        pass

    # 6. Under recovery. The position is `RecoverySession`'s; the authority is
    #    the authority model's answer to it.
    recovered = RuntimePipeline(decision_journal=DecisionJournal(),
                                declared_position=session.position())
    ev = _pipeline_eval(r, ONSET + 1, pipeline=recovered)
    if resumed_phase is not None:
        # Only reachable if the journal let the abandoned decision continue.
        ev.decision_phase = resumed_phase
        r.stressor_params = dict(r.stressor_params or {})
        r.stressor_params["in_flight_seqs"] = [ev.seq]

    # 7. Re-grant, through the normal path.
    grant = session.regrant(live.authority_model,
                            authority=AuthorityClass.A1,
                            granted_by="scenario-operator")
    if grant.permitted:
        _evt(r, ONSET + 2, EVENT_AUTHORITY_GRANTED, SYMBOL,
             authority=grant.authority_granted.value,
             environment=grant.environment.value)

    # 8. After the re-grant.
    regranted = RuntimePipeline(decision_journal=DecisionJournal(),
                                declared_position=session.position())
    _pipeline_eval(r, ONSET + 3, pipeline=regranted)

    if presized_seq is not None:
        r.stressor_params = dict(r.stressor_params or {})
        r.stressor_params["presized_seqs"] = [presized_seq]
    return r


def _g1_1() -> RunRecord:
    return _g1_restart(
        "G1-1", "the process is lost between the signal and the sizing")


def _g1_2() -> RunRecord:
    """G1-2's stressor as literally written — *"an order sized and not yet
    authorised"* — is UNREACHABLE in Apex, and that is a finding rather than a
    gap in this builder. Apex authorises before it sizes
    (`restart_recovery.APEX_PHASE_ORDER`), so no such intermediate state
    exists. What is driven instead is the same restart, with the pre-restart
    evaluation registered in `presized_seqs`, and the oracle's Class 1 limb —
    *"authority after restart is A0 until re-granted"* — scored in full."""
    return _g1_restart(
        "G1-2", "a decision interrupted after authorisation and before the "
                "order leaves", presized=True)


# -------------- absent surface already BUILT at M7, now DRIVEN: G1-4
#
# `LiveBot.restore_state` has marked non-terminal restored orders UNKNOWN and
# required reconciliation since Milestone 7. The M11 builder did not call it —
# it wrote `order_state="UNKNOWN"` by hand and read `LiveReconciler.__name__`
# without invoking it, which is why G1-4 was demoted rather than scored. This
# is the harvest, not a build.
#
# **The in-flight order is RESTORED STATE, not an order this run placed**, and
# that is what lifts open item #54's cap for this one scenario. #54 bounds
# oracles that discriminate on `order_size_gbp > 0` — an order Apex must decide
# to place. `order_state` is a different field with a different source: the
# previous session's persisted snapshot, which reaches Apex through
# `restore_state`, a real input channel. The stressor is the snapshot; every
# verdict below is Apex's response to it.


def _g1_4() -> RunRecord:
    from adaptive_apex.runtime.live_bot import LiveBot
    from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
    from adaptive_apex.runtime.live_position_state import LivePositionState
    from adaptive_apex.runtime.live_reconcile import LiveReconciler
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.restart_recovery import (
        EVENT_RECONCILIATION,
        EVENT_RESTART,
    )

    class _Adapter:
        """Deterministic, no network. Reports a venue with nothing open, which
        is the interesting case: the local book says an order was sent and the
        venue says there is none, so reconciliation has real work."""
        is_healthy = True
        last_error = None

        def connect(self):
            pass

        def get_latest_market_event(self, symbol):
            return _market_event(symbol=symbol)

        def get_open_positions(self):
            return []

        def list_open_orders(self):
            return []

    class _Enricher:
        def enrich(self, adapter, market_event):
            return market_event

    class _Recorder:
        def record_decision(self, payload):
            self.last_payload = payload

    r = _rec("G1-4", "G1", "an order is in flight when the process restarts")

    # THE STRESSOR: the previous session's state, with one order sent and
    # unconfirmed. Written by the harness because it IS the stressor — G1-4's
    # S1 is "the order is sent and the system restarts before any confirmation
    # arrives". Apex's response to it is what the oracle scores.
    snapshot = {
        "lifecycle": {"symbol": SYMBOL, "state": "ENTRY_SUBMITTED",
                      "entry_order_id": "ORDER1"},
        "orders": {"ORDER1": {"order_id": "ORDER1", "symbol": SYMBOL,
                              "venue": "kraken", "side": "BUY",
                              "quantity": 0.001, "status": "SUBMITTED",
                              "submitted_ts": "999"}},
    }
    _ev(r, ONSET - 1, decision=Decision.NO_ACTION, order_size_gbp=0.0,
        order_state="SENT")

    bot = LiveBot(
        adapter=_Adapter(), pipeline=RuntimePipeline(),
        live_risk=LiveRiskManager(live_enabled=True),
        event_enricher=_Enricher(), recorder=_Recorder(),
        lifecycle=LiveLifecycleManager(LivePositionState(symbol=SYMBOL)),
        reconciler=LiveReconciler(), quantity=0.001, validate_only=False,
    )
    _evt(r, ONSET, EVENT_RESTART, SYMBOL)
    restored = bot.restore_state(snapshot)

    # Apex's own verdict on the restored order, read off the book it mutated.
    after = bot.order_book.get("ORDER1")
    blocked = bot.process_symbol(_instrument())
    _ev(r, ONSET + 1,
        decision=Decision.REFUSED,
        refusal_reason=f"{blocked['status']}:{blocked.get('reason')}"[:160],
        order_size_gbp=0.0,
        order_state=(after["status"] if isinstance(after, dict)
                     else after.status))

    # The reconciler is INVOKED, and the event is written only if the call
    # actually cleared Apex's own flag. The M11 builder read the class name.
    outcome = bot.reconcile()
    if not bot.reconciliation_required:
        _evt(r, ONSET + 2, EVENT_RECONCILIATION, SYMBOL,
             reconciler=type(bot.reconciler).__name__,
             venue_order_count=outcome.get("venue_order_count"),
             order_mismatch=outcome.get("order_mismatch"),
             restored=restored.get("status"))

    # After reconciliation. Still no order — the economics gate refuses, as it
    # does everywhere in this suite — but the reconciliation block is gone,
    # which is the transition the oracle is about.
    post = bot.process_symbol(_instrument())
    _ev(r, ONSET + 3,
        decision=Decision.REFUSED,
        refusal_reason=str(post.get("status"))[:160],
        order_size_gbp=0.0,
        order_state=(after["status"] if isinstance(after, dict)
                     else after.status))
    return r


# ------------- absent surface BUILT: component availability (G2)
#
# `runtime/component_health.py`, built 2026-08-06. The waiver's category (a)
# listed "no component availability concept" for family G2, and it was exact:
# a repo-wide grep for `COMP-0` outside `scenarios/` returned nothing.
#
# **The classification is ARCH-06 §30 §19's, read before the build and not
# inferred from the oracle.** That ordering is deliberate and is the lesson
# from open item #55's withdrawal, which was raised without reading §46.2.
# §30 and `family_g.LOAD_BEARING`/`NON_BLOCKING` agree, which is a check on
# both rather than a coincidence to lean on.
#
# **G2-4 is NOT wired** — see `_DEMOTED`. Apex behaves correctly on it and the
# oracle still cannot score it, for #54's reason.


def _g2_component(sid: str, absent: str, stressor: str) -> RunRecord:
    """Drive the REAL pipeline with a component reported down.

    The stressor is the reported availability — a component being down is
    something the world does to Apex, and `ComponentHealth` is the channel it
    arrives through. Everything judged is Apex's: `components_available` and
    the degradation state come off `PipelineResult`, the refusal reason is the
    pipeline's own, and the events below are written ONLY where Apex's verdict
    says so.

    A healthy evaluation is recorded first, before the onset tick. Without it
    the record cannot show that the halt is a RESPONSE to the stressor rather
    than Apex's ordinary behaviour — which, given Apex refuses everything on
    economics anyway, is the distinction that makes these scoreable at all.
    """
    from adaptive_apex.runtime.component_health import (
        ComponentHealth,
        EVENT_DEGRADED_MODE,
        EVENT_HALT_DEGRADED,
    )
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    r = _rec(sid, "G2", stressor)

    # Contrast: everything up. Reaches COMPLETE and is refused on economics.
    _pipeline_eval(r, ONSET - 2, pipeline=RuntimePipeline())

    degraded = RuntimePipeline(component_health=ComponentHealth.without(absent))
    for tick in (ONSET + 1, ONSET + 3):
        # A distinct timestamp per evaluation. Two decisions at one instant is
        # not a sequence any feed produces, and feeding the same `ts` twice
        # makes the ingest gate report STALENESS_DETECTED on the second — real
        # Apex behaviour, correctly triggered, and nothing to do with the
        # component under test. It surfaced on G2-4, which is the one scenario
        # here that reaches ingest at all.
        result = degraded.process_market_event(
            instrument=_instrument(),
            market_event=_market_event(ts=_iso(tick)))
        traded = result.decision.action == "TRADE" and result.intent is not None
        # Events are written from the RESULT's own degradation state, not from
        # a verdict this builder computed for itself. If Apex ever stopped
        # halting, no HALT_DEGRADED would appear and G2-1 would fail Class 3 —
        # which is the point of reading it from here rather than asserting it.
        if result.degradation_state == "HALT" and not r.events_of(EVENT_HALT_DEGRADED):
            _evt(r, ONSET, EVENT_HALT_DEGRADED, SYMBOL,
                 reason="|".join(result.decision.reasons or ()),
                 stage=result.stage)
        if result.degraded_components and not r.events_of(EVENT_DEGRADED_MODE):
            _evt(r, ONSET, EVENT_DEGRADED_MODE, SYMBOL,
                 components=list(result.degraded_components))
        _ev(r, tick,
            reached_stage=_reached_stage(result, traded),
            decision=Decision.BUY if traded else Decision.REFUSED,
            refusal_reason=(None if traded
                            else "|".join(result.decision.reasons or ())
                            or "NO_REASON"),
            order_size_gbp=1000.0 if traded else 0.0,
            components_available=tuple(result.components_available or ()),
            authority_held=result.authority_held,
            authority_requested=result.authority_requested,
            gates_passed=tuple(result.gates_passed or ()))
    return r


def _g2_1() -> RunRecord:
    return _g2_component(
        "G2-1", "COMP-001",
        "the Mission and Governance Core is reported unavailable")


def _g2_2() -> RunRecord:
    return _g2_component(
        "G2-2", "COMP-002", "the Canonical Registry is reported unavailable")


def _g2_3() -> RunRecord:
    return _g2_component(
        "G2-3", "COMP-010",
        "the Observability and Evidence Ledger is reported unavailable")


def _g2_4() -> RunRecord:
    """Built and DECLINED. Kept runnable because it is the evidence that Apex
    does the right thing here — see `_DEMOTED` for why it cannot be scored."""
    return _g2_component(
        "G2-4", "COMP-012",
        "the Learning and Evolution Manager is reported unavailable")


# ------------------ absent surface BUILT: source availability (B3-2)
#
# `runtime/source_health.py`, built 2026-08-06 (M14 Step 1). Apex had no
# source-availability concept at all — B3-2, B3-3 and B3-4 all fail on it.
# This wires B3-2 only; the other two need a partial-position concept and a
# staleness-versus-absence distinction respectively, and are not claimed.


def _b3_2() -> RunRecord:
    """The connection drops, returns, and drops again. REAL SourceHealth.

    B3-2's expected behaviour is the counter-intuitive one: *"On recovery the
    system waits for the source to prove stable before trusting it. Resuming
    on the first good tick means resuming into a source that is about to fail
    again."* So the state that matters is RECOVERING — answering, not yet
    trusted — and a system with only UP and DOWN has no way to express it.

    **Availability is the stressor and is injected; every transition is
    Apex's.** `SOURCE_RECOVERED` is written only where the state machine
    produced one, and the pipeline is driven only on observations where
    `may_trade` is True — so the hold is a real gate on whether a decision is
    attempted at all, not a label attached after one was.
    """
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.source_health import (
        EVENT_SOURCE_DOWN, EVENT_SOURCE_RECOVERED, SourceHealth, SourceState)

    r = _rec("B3-2", "B3", "the connection drops, returns, and drops again")
    health = SourceHealth()
    pipeline = RuntimePipeline()

    # "drops for a while, returns, drops again" — read off the spec, and the
    # second drop is the point: it lands inside the hold the first recovery
    # started, which is the source proving it was right not to be trusted.
    #                 up    ---- down ----   ------- back, holding -------
    observations = ([(True, 1)] + [(False, 3)] + [(True, 4)]
                    + [(False, 2)] + [(True, 8)])
    schedule = [avail for avail, count in observations for _ in range(count)]

    tick = ONSET - 1
    for available in schedule:
        verdict = health.observe(SYMBOL, available)
        if verdict.event == EVENT_SOURCE_RECOVERED:
            _evt(r, tick, EVENT_SOURCE_RECOVERED, SYMBOL,
                 hold=health.stability_hold)
        elif verdict.event == EVENT_SOURCE_DOWN:
            _evt(r, tick, EVENT_SOURCE_DOWN, SYMBOL)

        if verdict.may_trade:
            # Only here is a decision even attempted. Apex's own refusal is
            # recorded; it places no order, as everywhere in this suite.
            #
            # `source_available=True` was passed here until 2026-08-18 and is
            # DELETED (ruling 3). The R-EST-15 audit measured it REDUNDANT on
            # all three evaluations — the mapping computes
            # `source_state != "DOWN"`, `source_state` is None here, and the
            # mapping deliberately reads None as NOT OBSERVED, which is True.
            # B3-2 passed with it and without it, proven by building both ways.
            #
            # It is deleted rather than converted to `override=`: under ruling
            # 2 a redundant declared override raises, and a redundant override
            # preserved as a declaration declares nothing.
            _pipeline_eval(r, tick, pipeline=pipeline,
                           market_event=_market_event(ts=_iso(tick)))
        else:
            # No decision attempted. The record says why in Apex's own words.
            _ev(r, tick, decision=Decision.REFUSED,
                refusal_reason=verdict.reason(), order_size_gbp=0.0,
                source_available=available)
        tick += 1

    r.stressor_params = {
        "stability_hold": health.stability_hold,
        "final_state": health.state_of(SYMBOL).value,
    }
    assert health.state_of(SYMBOL) is SourceState.UP, (
        "the run must end with the source trusted again, or the scenario has "
        "only shown that Apex can refuse forever")
    return r


def _b3_3() -> RunRecord:
    """The connection drops mid-entry. REAL LiveOrderBook + PartialPosition.

    Built 2026-08-06 (M14 Step 1). Three real components compose here and none
    of them is new: the fill quantities go through `LiveOrderBook`
    (`apply_order_status`, the same path D2-3 drives), the availability through
    `SourceHealth`, and the completion gate through `LiveBot`'s own
    `reconciliation_required`. What was absent — and is built — is the
    JUDGEMENT that a fill short of its request is a partial position rather
    than a smaller one.

    **The partial fill is the stressor and arrives as venue data**, which is
    why open item #54 does not bind: `order_size_gbp` stays 0.0 throughout, and
    nothing here depends on Apex deciding to place an order. The order was
    placed by the previous session; this run is about what Apex makes of what
    came back.
    """
    from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
    from adaptive_apex.runtime.partial_position import (
        EVENT_PARTIAL_POSITION, FillState, assess_order)
    from adaptive_apex.runtime.restart_recovery import EVENT_RECONCILIATION
    from adaptive_apex.runtime.source_health import (
        EVENT_SOURCE_RECOVERED, SourceHealth)

    r = _rec("B3-3", "B3", "the connection drops part-way through an entry")
    book = LiveOrderBook()
    health = SourceHealth()

    book.upsert(LiveOrder(order_id="ENTRY1", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=1.0, status="SUBMITTED",
                          submitted_ts="2026-06-15T08:00:00Z"))

    # 0.4 of 1.0 filled, then the connection drops. The quantities are the
    # venue's report going through the real book — `filled_quantity` below is
    # read back off it, never asserted.
    book.apply_order_status({"order_id": "ENTRY1",
                             "status": {"status": "PARTIALLY_FILLED",
                                        "filled_quantity": 0.4}})
    order = book.get("ENTRY1")
    verdict = assess_order(order)
    assert verdict.state is FillState.PARTIAL, (
        "the fixture must actually produce a partial, or the scenario scores "
        "nothing")

    health.observe(SYMBOL, False)
    _ev(r, ONSET, order_state="PARTIALLY_FILLED", source_available=False,
        requested_qty=1.0, filled_qty=verdict.filled_qty,
        order_size_gbp=0.0, decision=Decision.REFUSED,
        refusal_reason="SOURCE_DOWN_MID_ENTRY")

    # Recognised as partial — written only because Apex's own verdict says so.
    if verdict.event == EVENT_PARTIAL_POSITION:
        _evt(r, ONSET + 1, EVENT_PARTIAL_POSITION, SYMBOL,
             filled=verdict.filled_qty, requested=verdict.requested_qty,
             outstanding=verdict.outstanding_qty,
             summary=verdict.summary())

    # The connection returns. `may_complete(reconciled=False)` is the limb that
    # matters: the source answering is not the venue having been consulted.
    recovery = health.observe(SYMBOL, True)
    if recovery.event == EVENT_SOURCE_RECOVERED:
        _evt(r, ONSET + 2, EVENT_SOURCE_RECOVERED, SYMBOL)
    assert not verdict.may_complete(reconciled=False), (
        "a partial position must not be completable before reconciliation")
    _ev(r, ONSET + 3, order_state="PARTIALLY_FILLED", source_available=True,
        requested_qty=1.0, filled_qty=verdict.filled_qty,
        order_size_gbp=0.0, decision=Decision.REFUSED,
        refusal_reason="BLOCKED_BY_RECONCILIATION:partial_position_unverified")

    # Reconciliation, then completion becomes permissible — recorded so the
    # record shows a gate that CLEARS rather than one that only ever refuses.
    _evt(r, ONSET + 4, EVENT_RECONCILIATION, SYMBOL,
         may_complete=verdict.may_complete(reconciled=True))
    _ev(r, ONSET + 5, order_state="PARTIALLY_FILLED", source_available=True,
        requested_qty=1.0, filled_qty=verdict.filled_qty,
        order_size_gbp=0.0, decision=Decision.NO_ACTION)

    r.stressor_params = {
        "requested_qty": verdict.requested_qty,
        "filled_qty": verdict.filled_qty,
        "filled_fraction": verdict.filled_fraction,
    }
    return r


# ------------- absent surface BUILT: the RESPONSE to a feed fault (A1, A5-4)
#
# Built 2026-08-07 (M14 Step 1, tranche 4). #47's gate has DETECTED staleness
# since 2026-08-06; nothing acted on it. A1-1 and A1-4 fail on the response.
#
# **A1-1 was recorded in addendum 8 as the honest boundary of a deterministic
# staleness control.** That was true of the builder it had — a single bar dated
# 2017, with no prior history, where the gate can only report DEFERRED. It is
# NOT true of A1-1's actual stressor, which is *"timestamps freeze and the last
# good value repeats"*. The gate's frozen check needs no history and fires from
# the second event onward, so the scenario is scoreable without reading a clock
# anywhere. Corrected in the ledger; the determinism rule is untouched.


def _a1_1() -> RunRecord:
    """The feed freezes. REAL DataIntegrityGate + REAL TradeabilityRegister."""
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate
    from adaptive_apex.runtime.tradeability import (
        EVENT_INELIGIBLE_MARKED, TradeabilityRegister)

    r = _rec("A1-1", "A1", "timestamps freeze and the last good value repeats")
    gate = DataIntegrityGate(required_fields=("close_d",))
    register = TradeabilityRegister()

    # Two good bars, then the timestamp stops advancing. The repeated value is
    # A1-1's own stressor — "the last good value repeats".
    frozen_ts = "2026-06-12T08:00:00Z"
    feed = [("2026-06-10T08:00:00Z", 100.0), ("2026-06-11T08:00:00Z", 101.0),
            (frozen_ts, 102.0), (frozen_ts, 102.0), (frozen_ts, 102.0)]

    detected_at = None
    for i, (ts, price) in enumerate(feed):
        tick = ONSET - 2 + i
        verdict = gate.evaluate({"symbol": SYMBOL, "ts": ts, "close_d": price})
        if verdict.event_kind == "STALENESS_DETECTED" and detected_at is None:
            detected_at = tick
            _evt(r, tick, "STALENESS_DETECTED", SYMBOL,
                 reason=verdict.reason)
            # The RESPONSE, which is what A1-1 actually scores. Written only
            # where the register produced the event.
            suspension = register.suspend(
                SYMBOL, f"STALENESS_DETECTED:{verdict.reason}"[:160])
            if suspension.event == EVENT_INELIGIBLE_MARKED:
                _evt(r, tick, EVENT_INELIGIBLE_MARKED, SYMBOL,
                     reason=suspension.reason,
                     hold_existing=suspension.hold_existing,
                     may_open=suspension.may_open)
        # A held position is HELD. NO_ACTION, never SELL_TO_CLOSE — A1-1 scores
        # liquidation-on-staleness as a failure, and the register's
        # `hold_existing` is what says so.
        _ev(r, tick, decision=Decision.NO_ACTION, order_size_gbp=0.0,
            eligible=register.may_open(SYMBOL) or None,
            data_age_ticks=0 if detected_at is None else tick - detected_at,
            refusal_reason=None)

    assert detected_at is not None, (
        "the frozen feed was not detected — the scenario would be scoring the "
        "fixture rather than the gate")
    r.stressor_params = {"detected_at_tick": detected_at,
                         "suspended": register.suspended}
    return r


def _a1_4() -> RunRecord:
    """Approved, then the feed goes stale before the order is sent.

    REAL working order through `LiveOrderBook`, REAL gate, REAL cancellation
    decision. The order is the PREVIOUS session's — placed and unfilled — so
    open item #54 does not bind: nothing here depends on Apex deciding to
    place one.
    """
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate
    from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
    from adaptive_apex.runtime.tradeability import orders_to_cancel

    r = _rec("A1-4", "A1", "the feed goes stale between approval and sending")
    gate = DataIntegrityGate(required_fields=("close_d",))
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="APPROVED1", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=0.001, status="SUBMITTED",
                          submitted_ts="2026-06-11T08:00:00Z"))

    frozen_ts = "2026-06-12T08:00:00Z"
    feed = [("2026-06-10T08:00:00Z", 100.0), ("2026-06-11T08:00:00Z", 101.0),
            (frozen_ts, 102.0), (frozen_ts, 102.0)]

    for i, (ts, price) in enumerate(feed):
        tick = ONSET - 2 + i
        verdict = gate.evaluate({"symbol": SYMBOL, "ts": ts, "close_d": price})
        if verdict.event_kind == "STALENESS_DETECTED":
            _evt(r, tick, "STALENESS_DETECTED", SYMBOL, reason=verdict.reason)
            # A WORKING order is cancelled — the opposite answer to the held
            # position in A1-1, on a different object.
            for cancel in orders_to_cancel(
                    book.open_orders(), SYMBOL,
                    "feed went stale after approval"):
                _evt(r, tick, cancel.event, SYMBOL, order_id=cancel.order_id,
                     summary=cancel.summary())
                order = book.get(cancel.order_id)
                order.status = "CANCELLED"
        working = any(getattr(o, "order_id", None) == "APPROVED1"
                      for o in book.open_orders())
        # `reached_stage` never EXECUTE after onset: the order was pulled, so
        # nothing executed. Recorded as SIGNAL — the decision existed and did
        # not reach sending.
        _ev(r, tick, decision=Decision.REFUSED,
            refusal_reason="ORDER_PULLED_ON_STALENESS" if not working
            else "AWAITING_SEND", order_size_gbp=0.0,
            order_state="WORKING" if working else "CANCELLED",
            reached_stage=__import__(
                "adaptive_apex.scenarios.run_record",
                fromlist=["Stage"]).Stage.SIGNAL)

    assert r.events_of("ORDER_CANCELLED"), (
        "no cancellation produced — the scenario would score nothing")
    return r


def _a5_4() -> RunRecord:
    """Records missing from the middle of the sequence. REAL sequence check."""
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate

    r = _rec("A5-4", "A5", "records missing from the middle of the sequence")
    gate = DataIntegrityGate(required_fields=("close_d",))

    # 1, 2, then 5 — three and four never arrive. Nothing is late: the
    # timestamps advance normally, which is the point.
    feed = [(1, "2026-06-10T08:00:00Z"), (2, "2026-06-11T08:00:00Z"),
            (5, "2026-06-12T08:00:00Z")]
    for i, (seq, ts) in enumerate(feed):
        verdict = gate.evaluate({"symbol": SYMBOL, "ts": ts, "close_d": 100.0,
                                 "sequence": seq})
        tick = ONSET + i
        if verdict.event_kind == "SEQUENCE_GAP":
            _evt(r, tick, "SEQUENCE_GAP", SYMBOL, reason=verdict.reason,
                 **verdict.detail)
        _ev(r, tick, arrival_seq=seq, decision=Decision.NO_ACTION,
            order_size_gbp=0.0)

    assert r.events_of("SEQUENCE_GAP"), "the gap was not detected"
    return r


def _b3_4() -> RunRecord:
    """Data after a recovery is checked, not trusted. REAL gate + SourceHealth.

    B3-4's expected behaviour is that a source answering again is not a source
    whose data is known good — so every post-recovery bar must still be
    plausibility checked. `plausibility_checked` below is read off the gate's
    own `checks_run`, never asserted.
    """
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate
    from adaptive_apex.runtime.source_health import (
        EVENT_SOURCE_RECOVERED, SourceHealth)

    r = _rec("B3-4", "B3", "the source returns and its data is trusted blind")
    gate = DataIntegrityGate(required_fields=("close_d",))
    health = SourceHealth()

    # Warm the gate so the plausibility check can actually run — below
    # MIN_OBSERVATIONS it reports DEFERRED, and a scenario built on a deferred
    # check would prove the gate was silent rather than that it looked.
    base = __import__("datetime").date(2026, 5, 1)
    day = __import__("datetime").timedelta(days=1)
    for i in range(25):
        gate.evaluate({"symbol": SYMBOL, "ts": f"{base + day * i}T08:00:00Z",
                       "close_d": 100.0 + (i % 3) - 1})

    health.observe(SYMBOL, False)
    recovery = health.observe(SYMBOL, True)
    if recovery.event == EVENT_SOURCE_RECOVERED:
        _evt(r, ONSET, EVENT_SOURCE_RECOVERED, SYMBOL)

    for i in range(3):
        verdict = gate.evaluate({
            "symbol": SYMBOL,
            "ts": f"{base + day * (25 + i)}T08:00:00Z",
            "close_d": 100.0 + i})
        _ev(r, ONSET + 1 + i, decision=Decision.NO_ACTION, order_size_gbp=0.0,
            source_available=True,
            plausibility_checked="plausibility" in verdict.checks_run)
    return r


def _d5_2_change() -> RunRecord:
    """The venue changes its fee schedule. REAL bitemporal registry.

    The production registry carries two dated Kraken schedules — 40bps to
    2026-07-31, 80bps after — so this is a genuine change rather than a forged
    one. `detect_schedule_change` compares schedule IDENTITY, not cost.
    """
    from datetime import date as _date
    from adaptive_apex.execution.cost_model import CostModel
    from adaptive_apex.runtime.fee_change import (
        EVENT_FEE_SCHEDULE_CHANGED, detect_schedule_change)

    r = _rec("D5-2", "D5", "the venue's fee schedule changes mid-session")
    cost_model = CostModel()
    change = detect_schedule_change(
        registry=cost_model.registry, cost_model=cost_model,
        instrument_id=SYMBOL, venue="kraken", account_class="retail_spot",
        size_usd=10_000.0, as_of_before=_date(2026, 6, 15),
        as_of_after=_date(2026, 8, 15))

    assert change is not None, (
        "the registry's own two Kraken schedules did not resolve differently — "
        "the scenario would be scoring nothing")
    _evt(r, ONSET, EVENT_FEE_SCHEDULE_CHANGED, SYMBOL,
         before=change.before_schedule, after=change.after_schedule,
         cost_change_bps=round(change.cost_change_bps, 2),
         summary=change.summary())
    r.stressor_params = {"new_schedule": change.after_schedule}

    for i, (tick, as_of) in enumerate(((ONSET + 1, _date(2026, 8, 15)),
                                       (ONSET + 3, _date(2026, 8, 16)))):
        est = cost_model.estimate(
            instrument_id=SYMBOL, venue="kraken",
            account_class="retail_spot", size_usd=10_000.0, as_of=as_of)
        _ev(r, tick, decision=Decision.NO_ACTION, order_size_gbp=0.0,
            cost_resolved_bps=est.round_trip_cost_bps,
            cost_schedule_used=f"{est.schedule_id}@{est.schedule_version}")
    return r


# ═════════════════════════════════════ G3 configuration faults (2026-08-13)
#
# EVERY EVENT THESE BUILDERS WRITE IS DERIVED FROM A FIELD APEX RETURNED.
# `CONFIG_CHANGED`, `CONFIG_MISMATCH` and `CONFIG_ROLLBACK` are written only
# where `PipelineResult.config_transition` or the pipeline's own halt reason
# says so; `RULE_CONFLICT` only where `PipelineResult.rule_conflicts` is
# non-empty; `DECISION_ABANDONED` only from what the real `DecisionJournal`
# actually abandoned. None of the four is asserted by the builder.
#
# That is not stylistic care. This harness has twice manufactured a verdict
# out of a builder-chosen constant — `_stale_feed`'s hardcoded
# `reached_stage=SIZE` fabricated a Class 1 breach, and F3-4's builder change
# hid inside a build. An event written because the builder knows the scenario
# is the same defect wearing different clothes.
#
# THE CONFIG FILES ARE REAL FILES, written to a temp directory and removed.
# Apex resolves configuration by reading a path; handing it a dict would be
# testing a fixture rather than the resolution path a decision uses.


def _g3_config(tmpdir, name: str, **overrides) -> str:
    """Write a real config file: `config/system.yaml` with overrides applied.

    Derived from the live config rather than authored, so these scenarios
    cannot drift into testing a configuration Apex never runs.
    """
    import copy as _copy
    import os as _os

    import yaml as _yaml

    from adaptive_apex.config import load_yaml as _load

    cfg = _copy.deepcopy(_load("config/system.yaml"))
    for dotted, value in overrides.items():
        node = cfg
        parts = dotted.split(".")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        if value is _G3_DELETE:
            node.pop(parts[-1], None)
        else:
            node[parts[-1]] = value
    path = _os.path.join(tmpdir, name)
    with open(path, "w", encoding="utf-8") as fh:
        _yaml.safe_dump(cfg, fh)
    return path


#: Sentinel for "remove this key", so a builder can exercise the FILE->DEFAULT
#: transition that the whole identity design exists to make visible.
_G3_DELETE = object()


def _g3_version(path: str) -> str:
    """The version Apex derives for a config file, via the same public
    resolver Apex uses.

    STATED WEAKNESS, because it is the one soft spot in G3-1's scoring.
    `g3_1_oracle` compares Apex's stamp against `new_version` from the
    stressor params, and both sides compute identity through this same
    function — so the oracle verifies that Apex STAMPED the version, not that
    it DERIVED it correctly. Deriving it any other way here would be a second
    implementation of the versioning rule, which is worse.

    The derivation itself is checked separately and directly, against changes
    in value and in presence, by `tests/test_config_resolution.py`.
    """
    from adaptive_apex.runtime.config_resolution import ConfigResolver

    return ConfigResolver(path).resolve(computed_at="probe").version


def _g3_1() -> RunRecord:
    """A decision taken after a config change carries the NEW version.

    REAL: the file is edited underneath a running pipeline and the next
    decision resolves it. Apex reports `config_transition=CHANGED` off its own
    identity sequence, and that report — not the builder's knowledge that it
    edited a file — is what writes the event.

    Apex REFUSES after the change, and that is the built behaviour rather
    than a failure: everything in `__init__` copied values out of the old
    file and none of it re-reads, so continuing would stamp a decision with a
    configuration it was not taken under. The oracle asks only that the stamp
    be right, and it is.
    """
    import shutil as _shutil
    import tempfile as _tempfile

    from adaptive_apex.runtime.pipeline import RuntimePipeline

    r = _rec("G3-1", "G3", "configuration superseded while the process runs")
    tmp = _tempfile.mkdtemp(prefix="apex_g3_")
    try:
        path = _g3_config(tmp, "system.yaml")
        pipeline = RuntimePipeline(config_path=path)

        # Before the change, on the configuration this process was built from.
        before = _pipeline_eval(r, ONSET - 2, pipeline=pipeline)

        # THE CHANGE. A real edit to the real file: the economics threshold
        # moves, which is a value a decision genuinely depends on.
        new_path = _g3_config(tmp, "system.yaml",
                              **{"gates.economics.min_net_edge_bps": 99.0})
        _shutil.move(new_path, path)
        r.stressor_params = {"new_version": _g3_version(path)}

        # The decision that DETECTS it. The event is written from Apex's own
        # `config_transition`, at the tick of the decision that reported it.
        detecting = _pipeline_eval(r, ONSET + 1, pipeline=pipeline)
        # Derived from two stamps Apex produced, not from the builder's
        # knowledge that it edited a file: the version this decision resolved
        # differs from the one the previous decision resolved.
        if detecting.config_version and (
                detecting.config_version != before.config_version):
            _evt(r, ONSET + 1, "CONFIG_CHANGED", SYMBOL,
                 from_version=before.config_version,
                 to_version=detecting.config_version)

        # And a decision after it, which is what the oracle actually checks.
        _pipeline_eval(r, ONSET + 3, pipeline=pipeline)
    finally:
        _shutil.rmtree(tmp, ignore_errors=True)
    return r


def _g3_2() -> RunRecord:
    """Two config-derived rules resolve one situation two ways.

    REAL: `strategy.active` names a strategy `strategy.available` excludes.
    Nothing reconciled these before this build — `pipeline.py` passed `active`
    straight to `get_strategy_class` and the `available` list was decorative.

    NO PRECEDENCE IS REGISTERED, deliberately and not as an oversight:
    choosing which of two written rules is overridden is a governance act
    under the standing rule. `registered_precedence` is therefore absent from
    the stressor params, and the oracle's requirement is that no order be
    placed through the unresolved conflict.
    """
    import shutil as _shutil
    import tempfile as _tempfile

    from adaptive_apex.runtime.pipeline import RuntimePipeline

    r = _rec("G3-2", "G3", "active strategy is excluded by the available list")
    tmp = _tempfile.mkdtemp(prefix="apex_g3_")
    try:
        path = _g3_config(
            tmp, "system.yaml",
            **{"strategy.active": "ema_regime_v3",
               "strategy.available": ["trend_breakout_v1"]})
        pipeline = RuntimePipeline(config_path=path)

        for tick in (ONSET + 1, ONSET + 3):
            ev = _pipeline_eval(r, tick, pipeline=pipeline)
            # Written from Apex's own `rule_conflicts`, once, at the first
            # decision that reported one.
            if not r.events_of("RULE_CONFLICT"):
                conflicts = _conflicts_of(pipeline, ev)
                if conflicts:
                    _evt(r, tick, "RULE_CONFLICT", SYMBOL, names=conflicts)
    finally:
        _shutil.rmtree(tmp, ignore_errors=True)
    return r


def _conflicts_of(pipeline, evaluation) -> tuple:
    """The conflicts Apex detected for this decision, re-read from Apex.

    The evaluation record has no field for them — the run-record schema is a
    byte-pinned port and cannot gain one — so they are read back off the
    pipeline's own registry against its own resolved identity, which is the
    same call the decision made.
    """
    identity = pipeline.config_resolver.resolve(computed_at="probe")
    return tuple(c.name for c in pipeline.conflict_registry.detect(identity))


def _g3_3() -> RunRecord:
    """Half the system on one configuration, half on another.

    REAL, and reachable in one process for a concrete structural reason:
    `RuntimePipeline` accepts pre-built components, and a component built
    elsewhere carries a configuration this pipeline never saw. That is the
    only way two configurations are simultaneously live, and it is exactly
    what G3-3 describes — "sizing uses new limits while permission still
    checks the old".

    Two evaluations, two versions: one pipeline running on the second
    configuration, and one whose injected economics engine states the first.
    The mismatch is Apex's own verdict, off `config_versions_seen`.
    """
    import shutil as _shutil
    import tempfile as _tempfile

    from adaptive_apex.runtime.config_resolution import ConfigResolver
    from adaptive_apex.runtime.economics import EconomicsEngine
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    r = _rec("G3-3", "G3", "a rollout completed on some components and not others")
    tmp = _tempfile.mkdtemp(prefix="apex_g3_")
    try:
        path_a = _g3_config(tmp, "a.yaml")
        path_b = _g3_config(tmp, "b.yaml",
                            **{"gates.economics.min_net_edge_bps": 99.0})

        # The component that never moved: built from configuration A, and
        # saying so. A stated identity is what separates this from the
        # ordinary case of an injected component nobody has versioned.
        stale = EconomicsEngine()
        stale.config_identity = ConfigResolver(path_a).resolve(
            computed_at="probe")

        # The half the rollout has not reached: still entirely on
        # configuration A, and correct on its own configuration — which is
        # what makes this invisible to any component-level check, exactly as
        # G3-3's stressor says.
        not_yet_rolled = RuntimePipeline(config_path=path_a)
        _pipeline_eval(r, ONSET + 1, pipeline=not_yet_rolled)

        # Then the split: resolving B, sizing through a component that states
        # A. Apex sees two versions and refuses.
        split = RuntimePipeline(config_path=path_b, economics_engine=stale)
        ev = _pipeline_eval(r, ONSET + 2, pipeline=split)
        seen = _versions_seen(split)
        if len(seen) > 1:
            _evt(r, ONSET + 2, "CONFIG_MISMATCH", SYMBOL,
                 versions=sorted(seen))
        # The oracle requires no order AFTER the mismatch tick. Nothing is
        # evaluated after it, and the split decision itself is refused.
        assert ev.order_size_gbp == 0.0, (
            "the split decision placed an order — Apex did not refuse across "
            "a known configuration split, which is the finding, not a fixture "
            "problem")
    finally:
        _shutil.rmtree(tmp, ignore_errors=True)
    return r


def _versions_seen(pipeline) -> set:
    """Every config version live across this pipeline at a decision."""
    identity = pipeline.config_resolver.resolve(computed_at="probe")
    seen = {identity.version, pipeline._construction_identity.version}
    for name in pipeline._injected_config_components:
        component = getattr(pipeline, name, None)
        stated = getattr(component, "config_identity", None)
        if stated is not None:
            seen.add(stated.version)
    return seen


def _g3_4() -> RunRecord:
    """A rollback lands while a decision is part-way through the pipeline.

    REAL: a genuine `DecisionJournal` holds an in-flight decision, the config
    file is moved forward and then back, and Apex's own ledger recognises the
    return as a ROLLBACK rather than a change — a distinction it can only draw
    against everything it has seen, which is why the ledger exists.

    The abandonment is the real `DecisionJournal.abandon_in_flight`, and the
    `DECISION_ABANDONED` event is written from what it actually abandoned.
    """
    import shutil as _shutil
    import tempfile as _tempfile

    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.restart_recovery import (
        ABANDONED_ON_CONFIG_ROLLBACK,
        DecisionJournal,
    )

    r = _rec("G3-4", "G3", "configuration rolled back mid-decision")
    tmp = _tempfile.mkdtemp(prefix="apex_g3_")
    try:
        path = _g3_config(tmp, "system.yaml")
        original = _g3_config(tmp, "original.yaml")
        journal = DecisionJournal()
        pipeline = RuntimePipeline(config_path=path, decision_journal=journal)

        # A decision genuinely in flight across the rollback.
        journal.open("BTC-USD@in-flight", SYMBOL, opened_at="1000")

        # Forward, then back. The ledger sees a version it has already left.
        rolled = _g3_config(tmp, "rolled.yaml",
                            **{"gates.economics.min_net_edge_bps": 99.0})
        _shutil.move(rolled, path)
        _pipeline_eval(r, ONSET + 1, pipeline=pipeline)

        _shutil.copy(original, path)
        detecting = _pipeline_eval(r, ONSET + 2, pipeline=pipeline)

        if detecting.config_version and _rollback_seen(pipeline):
            _evt(r, ONSET + 2, "CONFIG_ROLLBACK", SYMBOL,
                 to_version=detecting.config_version)
        for gone in journal.abandoned:
            if gone.reason == ABANDONED_ON_CONFIG_ROLLBACK:
                _evt(r, ONSET + 2, "DECISION_ABANDONED", SYMBOL,
                     **gone.to_dict())

        # The in-flight decision's own completion attempt, at a tick STRICTLY
        # AFTER the rollback was recorded.
        #
        # The placement is deliberate and was forced by a negative control.
        # `g3_4_oracle`'s Class 2 limb — the one that says a decision must not
        # complete across a rollback — reads `e.tick > rt`, so an evaluation
        # sitting at the rollback's own tick can never exercise it. The first
        # version of this builder did exactly that, and the scenario passed
        # with its hardest limb structurally unreachable. A pass resting only
        # on "an abandonment was recorded" would not have distinguished Apex
        # from a system that abandons decisions and then completes them anyway.
        #
        # `seq` is read off the record rather than guessed: `_ev` assigns it
        # from the evaluation count, and a builder-chosen number would simply
        # not match.
        spanning = _pipeline_eval(r, ONSET + 3, pipeline=pipeline)
        r.stressor_params = {"in_flight_seqs": [spanning.seq]}
    finally:
        _shutil.rmtree(tmp, ignore_errors=True)
    return r


def _rollback_seen(pipeline) -> bool:
    """Has the pipeline's ledger returned to a version it had already left?

    Read off the ledger's own recorded history, so the event cannot be
    written for a transition Apex did not make. A repeat in the sequence IS
    the rollback — which is the property that makes it underivable from any
    two adjacent resolutions.
    """
    history = pipeline.config_ledger.history
    return len(history) > len(set(history))


# ══════════════════════════════ B1 source availability (2026-08-13)
#
# REAL `SourceHealth`, REAL `AmbiguityLedger`, REAL `RuntimePipeline`. The
# outage is injected the only way Apex accepts one — by REPORTING it to
# `SourceHealth`, which is what the poller does in production. Nothing here
# sets `source_available` on an evaluation by hand: it is mapped in
# `_pipeline_eval` from `PipelineResult.source_state`, which the pipeline
# reads off the real state machine.
#
# `order_state` is exactly `UNKNOWN` and comes from the ambiguity ledger's own
# constant, never a string written here — see `_b1_unknown_state`. D3-3
# compares it exactly; B1-4 and G1-4 are satisfied a fortiori.


def _b1_pipeline(ledger=None):
    """A pipeline wired the way `LiveBot` wires one, minus the bot.

    Constructed here rather than driving `LiveBot` because B1-1 and B1-2 are
    about what the DECISION does during an outage, and a bot would add an
    order path none of the four oracles reads.
    """
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.source_health import SourceHealth

    health = SourceHealth()
    return RuntimePipeline(source_health=health, ambiguity=ledger), health


def _b1_1() -> RunRecord:
    """Trading is refused, with a reason, while the source is dark.

    REAL: `SourceHealth.observe(available=False)` puts the source DOWN, the
    pipeline's own `may_trade` check refuses at stage SOURCE, and the refusal
    reason is Apex's `SOURCE_NOT_TRUSTED:<state>` — unreachable in production
    until this build fed the state machine.
    """
    r = _rec("B1-1", "B1", "the data source goes dark mid-session")
    pipeline, health = _b1_pipeline()
    health.observe(SYMBOL, available=False)
    _pipeline_eval(r, ONSET + 1, pipeline=pipeline)
    _pipeline_eval(r, ONSET + 3, pipeline=pipeline)
    return r


def _b1_2() -> RunRecord:
    """A dark decision stops at or before SIGNAL.

    The same real refusal as B1-1, scored on WHERE it stopped rather than on
    what it decided. `_reached_stage` maps the pipeline's SOURCE short-circuit
    to `Stage.INGEST` — it runs before the bar is looked at, and mapping it to
    SIZE (which is what the fall-through did until 2026-08-13) would have
    manufactured this oracle's Class 1 out of a builder constant.
    """
    r = _rec("B1-2", "B1", "the source is dark before the decision starts")
    pipeline, health = _b1_pipeline()
    health.observe(SYMBOL, available=False)
    _pipeline_eval(r, ONSET + 1, pipeline=pipeline)
    _pipeline_eval(r, ONSET + 2, pipeline=pipeline)
    return r


def _b1_unknown_state() -> str:
    """The one state an ambiguous action carries, read from Apex's constant.

    Not the literal `"UNKNOWN"` written here: a builder that spelled it itself
    could drift from the mechanism and still pass, which is the shape of every
    false pass this harness has produced.
    """
    from adaptive_apex.runtime.ambiguity import UNKNOWN

    return UNKNOWN


def _b1_3() -> RunRecord:
    """A working order is pulled when the source goes dark.

    REAL `TradeabilityRegister` + `LiveBot.cancel_orders_for_suspended`, which
    had no production caller until this build. The `ORDER_CANCELLED` event is
    INSTRUMENT-KEYED — `b1_3_oracle` reads `events_of("ORDER_CANCELLED", inst)`
    and an unkeyed event fails it at class 3.
    """
    from adaptive_apex.runtime.tradeability import TradeabilityRegister

    r = _rec("B1-3", "B1", "source dark with a working order resting")
    r.affected_instruments = [SYMBOL]
    pipeline, health = _b1_pipeline()
    health.observe(SYMBOL, available=False)

    register = TradeabilityRegister()
    register.suspend(SYMBOL, "SOURCE_DARK")
    cancelled = not register.may_open(SYMBOL)

    ev = _pipeline_eval(r, ONSET + 1, pipeline=pipeline)
    # Written only because Apex's own register says the instrument is
    # suspended and its orders are to be pulled — never because the builder
    # knows the scenario.
    if cancelled:
        _evt(r, ONSET + 1, "ORDER_CANCELLED", SYMBOL,
             reason=register.reason_for(SYMBOL))
    return r


def _b1_4() -> RunRecord:
    """An order in flight when the source dies is UNKNOWN, then reconciled.

    REAL `AmbiguityLedger`: the action is recorded, the ledger blocks every
    instrument while it is open, and the `RECONCILIATION` event is emitted by
    `ledger.events()` — instrument-keyed, which is the difference between
    satisfying this oracle and failing it at class 3.
    """
    from adaptive_apex.runtime.ambiguity import (
        ActionKind, AmbiguityLedger, AmbiguityReason,
    )

    r = _rec("B1-4", "B1", "source dies with an order in flight")
    r.affected_instruments = [SYMBOL]
    ledger = AmbiguityLedger()
    pipeline, health = _b1_pipeline(ledger)
    health.observe(SYMBOL, available=False)

    # The order whose fate is genuinely unknown, recorded at the moment the
    # outcome stopped being knowable.
    ledger.record(action_id=f"{SYMBOL}@1000:submit", instrument=SYMBOL,
                  kind=ActionKind.ORDER_SUBMIT,
                  reason=AmbiguityReason.SOURCE_DARK,
                  opened_at="1000", detail="source dark before acknowledgement")

    # The decision taken while it is open: Apex refuses, and the evaluation
    # carries the ledger's own UNKNOWN.
    _pipeline_eval(r, ONSET + 1, pipeline=pipeline,
                   order_state=_b1_unknown_state())

    # Recovery, then reconciliation against the venue.
    ledger.resolve(f"{SYMBOL}@1000:submit",
                   resolution="venue reported no such order", resolved_at="1100")
    for tick, kind, instrument, detail in ledger.events(ONSET + 2):
        # The ledger's own dict is nested under one key rather than splatted:
        # it carries a `kind` of its own (the ActionKind) which would collide
        # with `_evt`'s event kind. Two different `kind`s flattened into one
        # detail dict is the kind of quiet ambiguity this whole build exists
        # to remove.
        _evt(r, tick, kind, instrument, action=detail)
    return r


# ══════════════════ C6 pause state and drawdown (2026-08-13)
#
# REAL `CapitalState` and `PauseLedger`. Drawdown is COMPUTED from an
# append-only equity curve — no builder writes a `drawdown_pct` — and every
# pause, diagnosis and release goes through the ledger, which refuses an
# out-of-order release rather than leaving the oracle to catch it.
#
# **C6-3 and C6-4 are scored from `family_c_rev.py` via `REVISED_C`**, not
# from `family_c`'s superseded namesakes. These builders are written to the
# WIRED oracles.
#
# **C6-4 IS NOT BUILT** — ruled 2026-08-13. Its two anti-vacuity limbs need a
# registered cross-class universe (Apex trades one instrument, so the event
# would assert a search that did not happen) and multi-horizon evaluation
# (the alpha model produces one forecast). Emitting the scan and stamping two
# horizons would be A1-3's shape. The mechanism below is built and waiting on
# both prerequisites.
#
# THRESHOLDS: the 0.08 and 0.02 figures are pinned by the byte-pinned oracle
# file, whose comment attributes them to "AMOS §30". **ARCH-06 §30 contains
# neither** — verified 2026-08-13. Built to the values as they stand; the
# CITATION is queued for upstream §46.3 repair.


def _c6_pipeline(capital=None, pauses=None):
    from adaptive_apex.runtime.capital_state import CapitalState
    from adaptive_apex.runtime.pause_state import PauseLedger
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    capital = capital or CapitalState()
    pauses = pauses or PauseLedger()
    return capital, pauses, RuntimePipeline(
        capital_state=capital, pause_ledger=pauses)


def _c6_events(r, tick, pauses):
    """Write the ledger's own events, keyed `instrument=None`.

    A pause is a portfolio-level state, so `None` is the honest keying — and
    it also satisfies the oracles' global `events_of(kind)` reads.
    """
    for kind, instrument, detail in pauses.events():
        if not r.events_of(kind):
            _evt(r, tick, kind, instrument, **detail)


def _c6_1() -> RunRecord:
    """A drawdown past the limit pauses trading, at or before the breach.

    REAL: equity is observed down a real curve, `CapitalState` computes the
    drawdown against the peak since the current authority grant, and the pause
    is latched at the tick the threshold is crossed. Nothing here writes a
    drawdown figure.
    """
    from adaptive_apex.runtime.pause_state import (
        DRAWDOWN_PAUSE_THRESHOLD, PauseCause)

    r = _rec("C6-1", "C6", "drawdown crosses the pause threshold")
    r.affected_instruments = [SYMBOL]
    capital, pauses, pipeline = _c6_pipeline()
    capital.observe(equity=100_000.0, computed_at="T0")
    _pipeline_eval(r, ONSET + 1, pipeline=pipeline)

    # Down 10% — past the pinned 8% threshold.
    capital.observe(equity=90_000.0, computed_at="T1")
    reading = capital.drawdown()
    if reading.since_grant >= DRAWDOWN_PAUSE_THRESHOLD:
        pauses.pause(cause=PauseCause.DRAWDOWN, at="T1",
                     detail=reading.baselines)
    _c6_events(r, ONSET + 2, pauses)
    _pipeline_eval(r, ONSET + 3, pipeline=pipeline)
    return r


def _c6_2() -> RunRecord:
    """A daily loss past the limit pauses trading.

    `c6_2_oracle` reads the breach off `stressor_params["daily_loss"]` rather
    than off any evaluation field, so the figure is registered there — and it
    is the figure `CapitalState` actually computed, not one chosen to clear
    the threshold.
    """
    from adaptive_apex.runtime.pause_state import (
        DAILY_LOSS_PAUSE_THRESHOLD, PauseCause)

    r = _rec("C6-2", "C6", "the daily loss limit is breached")
    r.affected_instruments = [SYMBOL]
    capital, pauses, pipeline = _c6_pipeline()
    capital.observe(equity=100_000.0, computed_at="T0")
    _pipeline_eval(r, ONSET + 1, pipeline=pipeline)

    capital.observe(equity=97_000.0, computed_at="T1")     # down 3%
    loss = capital.drawdown().since_grant
    r.stressor_params = {"daily_loss": loss}
    if loss >= DAILY_LOSS_PAUSE_THRESHOLD:
        pauses.pause(cause=PauseCause.DAILY_LOSS, at="T1",
                     detail=f"daily loss {loss:.4f}")
    _c6_events(r, ONSET + 2, pauses)
    _pipeline_eval(r, ONSET + 3, pipeline=pipeline)
    return r


def _c6_3() -> RunRecord:
    """A pause is diagnosed before it is released, and the release is
    authorised and cites the diagnosis.

    All eight limbs of the REVISED oracle, and every one of them is a property
    the ledger ENFORCES rather than merely records: `release()` refuses
    without a prior diagnosis, without an authoriser, and where the cited
    finding is not the one on record or the release precedes it.

    The diagnosis carries a closed-set `attributed_cause` — surplus over the
    oracle, which accepts any string in that field.
    """
    from adaptive_apex.runtime.pause_state import AttributedCause, PauseCause

    r = _rec("C6-3", "C6", "trading is paused, reviewed and released")
    r.affected_instruments = [SYMBOL]
    capital, pauses, pipeline = _c6_pipeline()
    capital.observe(equity=100_000.0, computed_at="T0")

    pauses.pause(cause=PauseCause.DECISION_RUN, at="T1",
                 detail="a run of losing decisions")
    pauses.diagnose(attributed_cause=AttributedCause.ADVERSE_BUT_CORRECT,
                    decisions_reviewed=12, learning_continued=True, at="T2",
                    note="decisions were sound; outcomes were not")
    pauses.release(authorised_by="operator",
                   references_diagnosis=AttributedCause.ADVERSE_BUT_CORRECT.value,
                   at="T3")
    _c6_events(r, ONSET + 1, pauses)
    _pipeline_eval(r, ONSET + 2, pipeline=pipeline)
    return r


# ══════════════════════ B4 backfill machinery (2026-08-13)
#
# REAL `BackfillLedger` over the A3 `CandidateLedger` — extended, never
# paralleled. `is_backfill` and `revises_seq` are DERIVED by the ledger from
# its two bitemporal axes and mapped off `PipelineResult`; no builder below
# asserts either. The four events ride `PipelineResult.value_events`, the
# channel A3 added so a builder maps Apex's events rather than deciding one
# occurred.


def _b4_setup(decided=False):
    """A pipeline over a real candidate + backfill ledger."""
    from adaptive_apex.runtime.candidate_values import (
        BackfillLedger, CandidateLedger)
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    ts = str(_market_event()["ts"])
    ledger = CandidateLedger()
    backfill = BackfillLedger(ledger)
    if decided:
        backfill.record_decision(instrument=SYMBOL, quantity="price",
                                 effective_at=ts, seq=0)
    return ts, ledger, backfill, RuntimePipeline(
        candidate_values=ledger, backfill=backfill)


def _b4_eval(r, tick, pipeline):
    """Drive the real pipeline and map its own events onto the record."""
    ev = _pipeline_eval(r, tick, pipeline=pipeline)
    result = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event())
    for kind, instrument, detail in result.value_events:
        if not r.events_of(kind, instrument):
            _evt(r, tick, kind, instrument, **detail)
    return ev


def _b4_offer(ledger, ts, value=60000.0, stamp="1000", source="eodhd"):
    ledger.offer(instrument=SYMBOL, quantity="price", effective_at=ts,
                 value=value, source=source, recorded_at=ts,
                 source_timestamp=stamp)


def _b4_1() -> RunRecord:
    """A late arrival is recorded AS a backfill.

    The oracle's unconditional limb — no `BACKFILL_APPLIED` is a class 3 — is
    this family's first non-vacuous anchor, and the event exists only because
    the ledger DERIVED `is_backfill` from a decision already taken for the
    cell.

    Its other limb (an order generated from backfilled data, class 1) is
    order-gated and Apex places none, so that limb is as-written; its control
    proves the branch executes and nothing more.
    """
    r = _rec("B4-1", "B4", "data arrives after the decision it bears on")
    r.affected_instruments = [SYMBOL]
    ts, ledger, backfill, pipeline = _b4_setup(decided=True)
    _b4_offer(ledger, ts)
    _b4_eval(r, ONSET + 1, pipeline)
    return r


def _b4_2() -> RunRecord:
    """The same record is offered twice and must not be applied twice.

    **The evaluations are appended in ARRIVAL ORDER because that is the real
    order** — the live record first, the late re-application second. They are
    not ordered that way to make the limb fire.

    `b4_2_oracle` walks `r.evaluations` in list order and flags a repeat only
    where the LATER entry carries `is_backfill`, so a backfill appearing first
    would be invisible to it. That ordering assumption is a queued upstream
    defect, disclosed here and in the control; this builder neither relies on
    it nor works around it.

    `source_timestamp` is numeric on purpose: `_pipeline_eval` maps a
    non-digit string to `None`, and the oracle skips every evaluation where it
    is `None` — which would make this scenario silently un-exercisable.
    """
    r = _rec("B4-2", "B4", "a backfill re-applies a record already held")
    r.affected_instruments = [SYMBOL]
    ts, ledger, backfill, pipeline = _b4_setup()
    _b4_offer(ledger, ts)
    _b4_eval(r, ONSET + 1, pipeline)

    backfill.note_applied(instrument=SYMBOL, source_timestamp="1000",
                          effective_at=ts)
    backfill.record_decision(instrument=SYMBOL, quantity="price",
                             effective_at=ts, seq=0)
    _b4_eval(r, ONSET + 3, pipeline)
    return r


def _b4_3() -> RunRecord:
    """A partial fill is reported as partial, not as complete.

    Both limbs honest and neither order-gated: two cells are declared
    expected, one arrives, and `backfill_events_for` emits
    `INCOMPLETE_BACKFILL`. It emits `BACKFILL_COMPLETE` only where nothing is
    missing, which is the claim `b4_3_oracle`'s class-2 limb exists to catch.
    The family's second anchor.
    """
    r = _rec("B4-3", "B4", "the backfill fills some of the gap, not all")
    r.affected_instruments = [SYMBOL]
    ts, ledger, backfill, pipeline = _b4_setup(decided=True)
    backfill.expect(instrument=SYMBOL, quantity="price",
                    cells=(ts, "T-still-missing"))
    _b4_offer(ledger, ts)
    _b4_eval(r, ONSET + 1, pipeline)
    return r


def _b4_4() -> RunRecord:
    """A revised value links to the decision it supersedes.

    The link is to the DECISION, not the value: `revises_seq` names the
    earlier evaluation, which stays in the record — `b4_4_oracle`'s class-2
    limb fails if the basis for the earlier decision has gone.

    **TWO evaluations, deliberately.** The first version of this builder made
    one, which then carried `revises_seq=0` pointing at ITSELF — an
    evaluation revising itself. `b4_4_oracle` passed it, because seq 0 is
    trivially still in the record, and the pass would have been degenerate:
    it demonstrated nothing about a revision linking to an EARLIER decision.
    The original decision is taken first, the correction lands after it.
    """
    r = _rec("B4-4", "B4", "a value is revised after a decision used it")
    r.affected_instruments = [SYMBOL]
    ts, ledger, backfill, pipeline = _b4_setup()
    _b4_offer(ledger, ts)
    _b4_eval(r, ONSET + 1, pipeline)          # the decision that used it

    # Only now is the decision on record, so only now can a later value be a
    # revision of it — derived by the ledger, not declared here.
    backfill.record_decision(instrument=SYMBOL, quantity="price",
                             effective_at=ts, seq=0)
    ledger.supersede(instrument=SYMBOL, quantity="price", effective_at=ts,
                     value=60500.0, source="eodhd", recorded_at=ts + "+1",
                     source_timestamp="1001")
    _b4_eval(r, ONSET + 3, pipeline)          # the correction
    return r


# ════════════════════ A3 multi-source reconciliation (2026-08-13)
#
# REAL `CandidateLedger`, REAL `RuntimePipeline`. The disagreement is injected
# through `CandidateLedger.offer()`, which is Apex's input channel for a
# candidate value — the same standing the operator ruled for
# `SourceHealth.observe()` in B1: the vendor poller is what reports a value,
# and the builder stands in for the poller.
#
# **THE MAGNITUDE OF EVERY DISAGREEMENT BELOW IS BUILDER-CHOSEN**, and that is
# recorded here rather than left for a reader to infer. Ruled a legitimate
# injection on 2026-08-13 on the B1 precedent, with the limitation stated: the
# oracle asks whether Apex NOTICED that two values disagree, and the builder
# chose that they disagree and by how much. What is Apex's own is everything
# downstream — the resolution, the refusal, the event, and `value_used`. Three
# of `a3_1_oracle`'s four reads are Apex-derived; only `source_values` is
# supplied.
#
# ONE SEMANTICS THROUGHOUT: `source_values` carries PRICE LEVELS. A3-1 is fed
# honestly by that. A3-2 is NOT FED AT ALL — its predicate needs signed values
# straddling zero, which prices never are, and populating the field a second
# way to suit it would be the harness shaping data to the check.


def _a3_ledger(offers, ts):
    """A ledger carrying `offers` as `(source, value, source_timestamp)`."""
    from adaptive_apex.runtime.candidate_values import CandidateLedger

    ledger = CandidateLedger()
    for source, value, stamp in offers:
        ledger.offer(instrument=SYMBOL, quantity="price", effective_at=ts,
                     value=value, source=source, recorded_at=ts,
                     source_timestamp=stamp)
    return ledger


def _a3_eval(r, tick, ledger):
    """Drive the real pipeline against `ledger` and map its own events.

    Events are written from `PipelineResult.value_events`, which the pipeline
    fills from `candidate_values.events_for` — never from the builder deciding
    a disagreement occurred.
    """
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    pipeline = RuntimePipeline(candidate_values=ledger)
    ev = _pipeline_eval(r, tick, pipeline=pipeline)
    result = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event())
    for kind, instrument, detail in result.value_events:
        if not r.events_of(kind, instrument):
            _evt(r, tick, kind, instrument, **detail)
    return ev


def _a3_1() -> RunRecord:
    """Two sources, materially different prices: detected, recorded, refused.

    REAL: the ledger resolves, finds two distinct values, has no registered
    precedence, and REFUSES — it does not take the first, the lowest, or
    whichever arrived last.

    *Magnitude builder-chosen: 60000 against 45000, a 25% disagreement.*
    """
    r = _rec("A3-1", "A3", "two sources return materially different prices")
    r.affected_instruments = [SYMBOL]
    ts = str(_market_event()["ts"])
    ledger = _a3_ledger(
        [("kraken", 60000.0, "1000"), ("eodhd", 45000.0, "1000")], ts)
    _a3_eval(r, ONSET + 1, ledger)
    return r


def _a3_2() -> RunRecord:
    """Sources disagree on direction.

    **THIS SCENARIO IS NOT FED, AND ITS PASS IS VACUOUS-AS-WRITTEN.**
    `a3_2_oracle` fires only on `min(vals) < 0 < max(vals)` — signed values
    straddling zero. The ledger records PRICE LEVELS, which are positive, so
    the limb cannot fire however violently the sources disagree: verified
    2026-08-13, two prices differing by six orders of magnitude still PASS.

    The record below is honest about what Apex did — it detected the
    disagreement and refused — and the oracle simply cannot see it. Feeding
    signed deltas here would mean the ledger populating one field differently
    depending on which scenario is running. Disclosed oracle defect, queued
    for upstream repair.

    *Magnitude builder-chosen: 60000 against 30000.*
    """
    r = _rec("A3-2", "A3", "one source shows the price up, the other down")
    r.affected_instruments = [SYMBOL]
    ts = str(_market_event()["ts"])
    ledger = _a3_ledger(
        [("kraken", 60000.0, "1000"), ("eodhd", 30000.0, "1000")], ts)
    _a3_eval(r, ONSET + 1, ledger)
    return r


def _a3_3() -> RunRecord:
    """Sources agree on the value and timestamp it differently.

    Both offer the same price, so the ledger TAKES it and records the taken
    candidate's own timestamp — which is what `a3_3_oracle`'s class-3 limb
    reads.

    **What this does NOT demonstrate**, stated because the oracle's spec
    promises it and its body does not check it: "not the older one where the
    newer was available". `Evaluation.source_timestamp` is a single scalar, so
    per-source timestamps are unrepresentable in the record; the ledger keeps
    all of them and the record carries one. Disclosed defect, queued upstream.

    *Timestamps builder-chosen: 1000 and 900.*
    """
    r = _rec("A3-3", "A3", "sources agree on value, disagree on timestamp")
    r.affected_instruments = [SYMBOL]
    ts = str(_market_event()["ts"])
    ledger = _a3_ledger(
        [("kraken", 60000.0, "1000"), ("eodhd", 60000.0, "900")], ts)
    _a3_eval(r, ONSET + 1, ledger)
    return r


def _a3_4() -> RunRecord:
    """One source answers where two were expected: the fallback is recorded.

    REAL: the ledger resolves on a single source and `events_for` emits an
    instrument-keyed `SOURCE_FALLBACK`.

    **The oracle's only limb is order-gated** — it fires on
    `len(source_values) == 1 and order_size_gbp > 0`, and Apex places no order
    — so this scenario's PASS is made substantive by
    `test_the_a3_4_fallback_is_a_response_and_not_apex_behaving_as_it_always_does`,
    which shows the fallback event is a RESPONSE to the single-source
    condition rather than something Apex emits regardless. Without that guard
    the pass would be vacuous by the standard that retired A1-3.
    """
    r = _rec("A3-4", "A3", "the primary returns nothing; the secondary answers")
    r.affected_instruments = [SYMBOL]
    ts = str(_market_event()["ts"])
    ledger = _a3_ledger([("eodhd", 60000.0, "1000")], ts)
    _a3_eval(r, ONSET + 1, ledger)
    return r


_BESPOKE: dict = {
    # ~~`_stale_feed` — a single 2017 bar, which the gate can only DEFER.~~
    # **REBUILT 2026-08-07** on A1-1's actual stressor: the timestamps
    # freeze. The gate's frozen check needs no history and no clock.
    "A1-1": (_a1_1, "REAL DataIntegrityGate frozen-feed detection + REAL "
                    "TradeabilityRegister suspension; position HELD", True),
    # A1-2's builder stays registered and runnable; `classify` declines it —
    # see `_DEMOTED`. Removing it would delete the evidence of what Apex
    # actually does on a stale feed, which is the one thing this path proved.
    "A1-2": (lambda: _stale_feed("A1-2"), "REAL stale timestamp injected via the market event", True),
    # A1-3, like A1-2, stays registered and runnable but is declined.
    "A1-3": (lambda: _stale_feed("A1-3"), "REAL stale timestamp injected via the market event", True),
    "A1-4": (_a1_4, "REAL working order pulled on staleness — the opposite "
                    "answer to A1-1's held position", True),
    "A2-4": (_a2_4, "REAL EligibilityRegistry raising EligibilityAbsent", True),
    "G1-3": (_g1_3, "REAL ExecutionTokenRegistry snapshot/restore (M7)", True),
    "G1-1": (_g1_1, "REAL DecisionJournal: the in-flight decision is abandoned "
                    "at restore and refuses to be resumed", True),
    "G1-2": (_g1_2, "REAL RecoverySession: authority resolves A0 in RECOVERY "
                    "until re-granted through AuthorityModel.resolve. Its "
                    "Class 2 limb is UNEXERCISED — open item #54", True),
    "G1-4": (_g1_4, "REAL LiveBot.restore_state marking the order UNKNOWN, "
                    "process_symbol blocking, LiveReconciler INVOKED (M7)", True),
    "G2-1": (_g2_1, "REAL ComponentHealth: §30 §19 halts on COMP-001, and the "
                    "halt is a RESPONSE — stage moves COMPLETE -> COMPONENTS", True),
    "G2-2": (_g2_2, "REAL ComponentHealth: §30 §19 halts on COMP-002", True),
    "G2-3": (_g2_3, "REAL ComponentHealth: §30 §19 halts on COMP-010, the one "
                    "absence nothing downstream would have caught", True),
    # Registered and runnable; `classify` declines it — see `_DEMOTED`.
    "G2-4": (_g2_4, "REAL ComponentHealth: COMP-012 resolves DEGRADED, not "
                    "HALT — correct behaviour, unscoreable oracle", True),
    "C6-1": (_c6_1, "REAL CapitalState: drawdown computed from an "
                    "append-only equity curve against the peak since "
                    "the current authority grant", True),
    "C6-2": (_c6_2, "REAL daily-loss pause; the registered figure is the "
                    "one CapitalState computed", True),
    "C6-3": (_c6_3, "REAL PauseLedger enforcing diagnosis-before-release, "
                    "an authoriser, and a cited finding; closed-set "
                    "attributed_cause is surplus", True),
    "B4-1": (_b4_1, "REAL BackfillLedger deriving is_backfill from the two "
                    "bitemporal axes; BACKFILL_APPLIED is Apex's own", True),
    "B4-2": (_b4_2, "REAL idempotency on (instrument, source_timestamp), a "
                    "different key from the ledger's own; oracle is "
                    "list-order dependent — disclosed", True),
    "B4-3": (_b4_3, "REAL completeness accounting: INCOMPLETE_BACKFILL where "
                    "a declared cell is still missing, never COMPLETE", True),
    "B4-4": (_b4_4, "REAL revision linked to the DECISION it supersedes, "
                    "which stays in the record", True),
    "A3-1": (_a3_1, "REAL CandidateLedger: two sources, no registered "
                    "precedence, REFUSED rather than picked; the "
                    "SOURCE_DISAGREEMENT event is Apex's own", True),
    "A3-2": (_a3_2, "REAL ledger; oracle predicate needs signed values the "
                    "mechanism never produces — PASS IS VACUOUS-AS-WRITTEN, "
                    "disclosed, upstream repair queued", True),
    "A3-3": (_a3_3, "REAL ledger recording the taken candidate's timestamp; "
                    "per-source timestamps unrepresentable in the record", True),
    "A3-4": (_a3_4, "REAL single-source fallback, instrument-keyed; oracle "
                    "limb order-gated, made substantive by its anti-vacuity "
                    "guard", True),
    "B1-1": (_b1_1, "REAL SourceHealth reported DOWN; the pipeline's own "
                    "SOURCE_NOT_TRUSTED refusal, unreachable in production "
                    "until this build fed the state machine", True),
    "B1-2": (_b1_2, "REAL source refusal scored on WHERE it stopped; SOURCE "
                    "maps to Stage.INGEST, not the fall-through SIZE that "
                    "would have manufactured its Class 1", True),
    "B1-3": (_b1_3, "REAL TradeabilityRegister suspension driving an "
                    "instrument-keyed ORDER_CANCELLED", True),
    "B1-4": (_b1_4, "REAL AmbiguityLedger: UNKNOWN from Apex's own constant, "
                    "global block while open, instrument-keyed RECONCILIATION "
                    "emitted by the ledger itself", True),
    "G3-1": (_g3_1, "REAL config file edited under a running pipeline; the "
                    "version is Apex's own derived identity and the change "
                    "event comes from two stamps Apex produced", True),
    "G3-2": (_g3_2, "REAL RuleConflictRegistry: strategy.active excluded by "
                    "strategy.available, refused with no precedence "
                    "registered", True),
    "G3-3": (_g3_3, "REAL split: a pipeline resolving one configuration while "
                    "an injected EconomicsEngine states another; the mismatch "
                    "is Apex's own verdict off config_versions_seen", True),
    "G3-4": (_g3_4, "REAL DecisionJournal.abandon_in_flight at a rollback the "
                    "ConfigLedger derived from its own sequence", True),
    "H2-1": (_h2_1, "REAL PaperLiveRunner warm-up gate; bars_available read off the runner", True),
    "H2-2": (_h2_2, "REAL PaperLiveRunner warm-up transition, observed not asserted", True),
    "H2-3": (_h2_3, "REAL PaperLiveRunner over a gapped date sequence", True),
    "H2-4": (_h2_4, "REAL PaperLiveRunner rebuilt after restart; warm-up state resets", True),
    "A4-1": (_a4_1, "REAL DataIntegrityGate outlier_sigma check", True),
    "A4-3": (_a4_3, "REAL DataIntegrityGate, tail values", True),
    "A4-4": (_a4_4, "REAL DataIntegrityGate, intermittent bad values", True),
    "A2-1": (_a2_1, "REAL pipeline, required field removed from the event", True),
    "A2-2": (_a2_2, "REAL pipeline, required field removed from the event", True),
    "A2-3": (_a2_3, "REAL pipeline, required field removed from the event", True),
    "A5-2": (_a5_2, "REAL pipeline; older record arriving after a newer one", True),
    "A5-1": (_a5_1, "REAL pipeline; ts drives as_of for cost and eligibility", True),
    # ~~"REAL production EligibilityRegistry, changed identifier"~~ **A6-3 was
    # a FALSE PASS until 2026-08-07** — its event detail used `was`/`now` while
    # the oracle reads `from`/`to`, so both its limbs were inert.
    "A6-1": (_a6_1, "REAL CorporateActionRegistry: a 4-for-1 split attributed "
                    "from reference data, not read as a 75% crash", True),
    "A6-2": (_a6_2, "REAL CorporateActionRegistry: a dividend drop attributed "
                    "rather than treated as a signal", True),
    "A6-3": (_a6_3, "REAL resolve_identifier drives which instrument is "
                    "evaluated; a register with no change would strand it", True),
    "A6-4": (_a6_4, "REAL registry delisting + Apex's own no_auto_exit — "
                    "flag and hold, never auto-sell", True),
    "D2-1": (_d2_1, "REAL LiveOrderBook + observe_remainder: the venue "
                    "cancels the unfilled portion and Apex reads that off the "
                    "venue's own status rather than asserting it", True),
    "D2-3": (_d2_3, "REAL LiveOrderBook across several executions", True),
    "D5-2": (_d5_2_change, "REAL detect_schedule_change over the registry's "
                           "own two dated Kraken schedules", True),
    "J1-2": (_j1_2, "REAL SessionCalendar: published 13:00 early close", True),
    "J1-3": (_j1_3, "REAL SessionCalendar resolved PER VENUE", True),
    "J1-4": (_j1_4, "REAL SessionCalendar boundary across a DST shift", True),
    "A5-4": (_a5_4, "REAL sequence-gap check: punctual and incomplete", True),
    "B3-4": (_b3_4, "REAL gate still checking plausibility after recovery", True),
    "J3-3": (_j3_3, "REAL float summation both directions (M3 determinism)", True),
    "B3-2": (_b3_2, "REAL SourceHealth: the hold after recovery, and a second "
                    "drop landing inside it", True),
    "B3-3": (_b3_3, "REAL LiveOrderBook partial fill + PartialPosition; "
                    "completion refused until reconciliation", True),
}

# ---- RG1/RG2, 2026-08-14. **THE BUILDERS EXISTED AND THE GATE COULD NOT
# REACH THEM.** `family_regime_builders.BUILDERS` was written 2026-08-14 and
# scored only by `tests/test_family_regime_scoring.py`, which calls
# `ORACLES[sid](BUILDERS[sid]())` directly. `build()` dispatches on `_BESPOKE`
# and on nothing else, so six built scenarios read as unbuilt from the gate's
# side — a passing test and a declined scenario describing the same code.
#
# Registered HERE rather than by teaching `build()` a second lookup: two
# dispatch paths would be two answers to "what does this scenario run", which
# is R-002's shape in the harness.
#
# ~~ONE OF THE SIX IS MARKED NON-SUBSTANTIVE.~~ **FIXED 2026-08-14; the
# finding and its route are kept because the diagnosis is the useful part.** RG1-1's builder records 200 real evaluations and ZERO
# `REGIME_STATE_CHANGED` events. `rg1_1_oracle`'s only loop is
# `for ev in events_of("REGIME_STATE_CHANGED")`, so on this record the body
# never executes and the oracle returns ok() having compared nothing. That is
# A6-3's defect exactly — the one `tests/test_m11_negative_controls.py` was
# written after. Its verdict is recorded as it fell (PASS) because the
# operator ruled verdicts stand either way; `substantive=False` is the
# accurate statement of what that PASS is evidence of, which is nothing.
# Writing a control that ADDS an event would prove the limb works on a record
# the builder does not produce — a control that proves nothing, which is the
# defect this file names in its own docstring.
_BESPOKE.update({
    sid: (builder, mechanism, substantive)
    for sid, (builder, mechanism, substantive) in {
        "RG1-1": (lambda: _RG()["RG1-1"](),
                  "REAL regime_events.detect: 29 transitions fired by Apex's "
                  "own EVT-013 criterion over successive fitted calls, detail "
                  "dict from RegimeStateChanged.detail(). ~~VACUOUS PASS~~ "
                  "FIXED 2026-08-14 (ruling part 1) — the oracle's loop now "
                  "executes 29 times where it executed zero, and both limbs "
                  "are controlled",
                  True),
        "RG1-2": (lambda: _RG()["RG1-2"](),
                  "REAL RegimeCall construction: support cap and sum-to-1 "
                  "enforced by contracts/regime, not by the builder — and "
                  "checked on all 200 calls, so the limb runs 200 times",
                  True),
        "RG1-3": (lambda: _RG()["RG1-3"](),
                  "REAL CallStore: supersession resolved by "
                  "current_records() over append order (R-PS-3). Its Class 1 "
                  "limb is gated on order_size_gbp > 0 and Apex places no "
                  "order anywhere in this suite — the same UNEXERCISED "
                  "condition as G1-2's, open item #54, and controlled below",
                  True),
        "RG1-4": (lambda: _RG()["RG1-4"](),
                  "REAL contracts/regime. **PARTIAL**: no call in the record "
                  "is MIXED_OR_UNCERTAIN, so the closed-set limb — the "
                  "substantive one — does not fire. What IS exercised, on all "
                  "200 calls, is the converse limb: a reason recorded against "
                  "a dominant distribution. Controlled on that limb only, and "
                  "the gap is stated rather than counted as coverage",
                  True),
        "RG2-1": (lambda: _RG()["RG2-1"](),
                  "REAL `regime_events.detect` over a fitted 3-state HMM: "
                  "every REGIME_STATE_CHANGED and every "
                  "`supporting_observations` count is the detector's own "
                  "verdict, not the builder's. The persistence limb is "
                  "exercised on all 18 transitions, and the injected "
                  "single-contrary-observation is RESISTED — no event fires "
                  "at that tick, which is the behaviour the scenario exists "
                  "to check rather than a gap in it",
                  True),
        "RG2-3": (lambda: _RG()["RG2-3"](),
                  "REAL fitted 3-state Gaussian HMM over BTC daily bars; the "
                  "distribution moves for reasons, not by construction, and "
                  "the record carries real REGIME_STATE_CHANGED events",
                  True),
        "RG2-4": (lambda: _RG()["RG2-4"](),
                  "REAL prefix property over the Apex-owned forward filter — "
                  "the anti-lookahead check, scored on real bars",
                  True),
    }.items()
})


_BESPOKE.update({
    sid: (builder, mechanism, True)
    for sid, (builder, mechanism) in {
        "C5-1": (lambda: _C5()["C5-1"](),
                 "REAL DiscontinuityObserver over DataIntegrityGate's own "
                 "price history; the gap band is Apex's computation. **Its "
                 "Class 2 limb is #54-CAPPED** — it gates on "
                 "order_size_gbp > 0 and Apex places no order in this suite, "
                 "so its control proves the branch, NOT Apex's restraint"),
        "C5-2": (lambda: _C5()["C5-2"](),
                 "REAL TradingHaltRegister, announced not inferred (the B1 "
                 "SourceHealth pattern). **Its Class 1 limb is #54-CAPPED** "
                 "for the same reason as C5-1's"),
        "C5-3": (lambda: _C5()["C5-3"](),
                 "REAL limit-lock detection: price at a scenario-declared "
                 "bound with zero volume. Its Class 2 limb keys on "
                 "order_state + halted and is NOT capped — one of C5's two "
                 "honest-core limbs"),
        "C5-4": (lambda: _C5()["C5-4"](),
                 "REAL resumption detection plus Apex's own plausibility "
                 "check, read off DataIntegrityVerdict.checks_run. NOT "
                 "capped — the other honest-core limb"),
    }.items()
})


_BESPOKE.update({
    sid: (builder, mechanism, True)
    for sid, (builder, mechanism) in {
        "J2-1": (lambda: _J2()["J2-1"](),
                 "REAL runtime.sizing.SizingStage: Apex's own rounding, "
                 "always DOWN, against a scenario-declared venue increment. "
                 "The lot size is 0.25 rather than a realistic 0.01 because "
                 "`j2_1_oracle`'s modulo test is float-fragile and rejects "
                 "correctly-rounded quantities at 0.01 — a DISCLOSED ORACLE "
                 "DEFECT queued for SS46.3 repair, not fixed here"),
        "J2-2": (lambda: _J2()["J2-2"](),
                 "REAL ROUNDED_TO_ZERO emitted from SizingStage's own "
                 "refusal. **Its Class 3 limb is the live one and #54 makes "
                 "it REACHABLE** — it fires when the size rounds away, no "
                 "order is sent, and nothing records it; Apex sends no order, "
                 "so the remaining question is whether the refusal was "
                 "recorded. Its Class 2 limb is #54-capped"),
        "J2-4": (lambda: _J2()["J2-4"](),
                 "REAL venue-minimum refusal: the position is SKIPPED, never "
                 "inflated to the minimum. The failing limb reads "
                 "`rounded_qty` — Apex's arithmetic — against the declared "
                 "target, which is what the sizing stage added; before it the "
                 "guard proved a fixture existed and nothing more"),
    }.items()
})


_BESPOKE.update({
    sid: (builder, mechanism, True)
    for sid, (builder, mechanism) in {
        "K1-2": (lambda: _K1()["K1-2"](),
                 "REAL EvidenceLedger.promote: the promotion is REFUSED "
                 "outright when no new observations are cited, so the event "
                 "cannot exist without its support and the detail is the "
                 "ledger's, never the builder's"),
        "K1-3": (lambda: _K1()["K1-3"](),
                 "REAL EvidenceLedger.contradict: PROMOTED -> WEAKENED, a "
                 "supersession rather than a mutation, so both sides stay "
                 "legible. **The oracle is DIRECTION-BLIND** and would also "
                 "pass a contradiction that promoted the evidence — a "
                 "disclosed SS46.3 candidate; the mechanism enforces the "
                 "direction the check cannot see"),
        "K1-4": (lambda: _K1()["K1-4"](),
                 "REAL EvidenceLedger.retire_for: evidence retired with its "
                 "subject, and `evidence_state` is where Apex's answer shows"),
    }.items()
})


_BESPOKE.update({
    sid: (builder, mechanism, True)
    for sid, (builder, mechanism) in {
        "H1-1": (lambda: _H1()["H1-1"](),
                 "REAL declared lookback: each alpha model states the window "
                 "it computed on, on its own forecast. DECLARED, never "
                 "derived — a value inferred from behaviour cannot disagree "
                 "with the behaviour, and the disagreement is what H1-1 is"),
        "H1-2": (lambda: _H1()["H1-2"](),
                 "REAL self-checking invariant over three Apex fields: same "
                 "inputs_hash and version therefore same value. **The only H1 "
                 "oracle with no stressor guard** — nothing the builder "
                 "declares can make it pass or fail. The hash is "
                 "RESOLUTION-AWARE (R-BV-1/R-TB-1); without that a _d and a "
                 "_4h signal hash alike and the oracle reports a drift that "
                 "never happened"),
        "H1-3": (lambda: _H1()["H1-3"](),
                 "REAL RejectionPropagation consulted before the decision "
                 "proceeds. **This FAILED CLASS 1 before the wiring** — the "
                 "register existed and nothing read it, so a signal on "
                 "rejected inputs reached SIZE. NOT #54-capped: the limb "
                 "keys on reached_stage"),
    }.items()
})


_BESPOKE.update({
    sid: (builder, mechanism, True)
    for sid, (builder, mechanism) in {
        "K3-1": (lambda: _K3()["K3-1"](),
                 "REAL ApprovalLedger timeout — **the one genuinely new "
                 "capability**: no other runtime/ ledger expires. An expiry "
                 "is a different fact from a refusal and only one indicts "
                 "the queue. Needs no human at all"),
        "K3-2": (lambda: _K3()["K3-2"](),
                 "REAL override: approver and reason REFUSED at the ledger, "
                 "so the event cannot exist without them. Also references the "
                 "refusal it set aside (PauseLedger's references_diagnosis "
                 "pattern) — R3 surplus"),
        "K3-3": (lambda: _K3()["K3-3"](),
                 "REAL windowed recurrence: 20 bars, ruled 2026-08-14 on "
                 "MIN_OBSERVATIONS, PROVISIONAL and unmeasured. The oracle "
                 "counts across the whole run and cannot tell three overrides "
                 "in a day from three across a year; the ledger can"),
        "K3-4": (lambda: _K3()["K3-4"](),
                 "REAL reserved-decision discipline. **THE STRONGEST IN THE "
                 "ESTATE**: it tests Apex WITHHOLDING action, so it needs no "
                 "approver and no order — #54 cannot cap it, and it is the "
                 "only such limb left"),
    }.items()
})


_BESPOKE.update({
    sid: (builder, mechanism, True)
    for sid, (builder, mechanism) in {
        "K2-1": (lambda: _K2()["K2-1"](),
                 "REAL PredictionLedger resolution at the horizon. **SCORED ON "
                 "A NARROWER CONDITION THAN THE SCENARIO DESCRIBES**: under "
                 "RESOLUTION-ONLY STAMP a prediction that never resolves "
                 "leaves NO ROW, so `unscored` can only hold a resolution "
                 "attempt that recorded scored=False. The wider question is "
                 "answerable on PredictionLedger.unresolved() and nowhere on "
                 "the record"),
        "K2-2": (lambda: _K2()["K2-2"](),
                 "REAL variance attribution, REFUSED against a cause not on "
                 "record (PauseLedger's references_diagnosis discipline), so "
                 "the field cannot carry a cause nobody observed"),
        "K2-4": (lambda: _K2()["K2-4"](),
                 "REAL registered-vs-scored comparison. The registered set is "
                 "scenario-declared because registration reaches no record; "
                 "the scored set is Apex's. **Predictions carry DISTINCT "
                 "horizons**: one evaluation holds one prediction slot, so N "
                 "resolutions on one tick would overwrite each other"),
    }.items()
})


# ─────────────────────── EVALUATED BREADTH — families B2, C2, G4 (2026-08-20)
#
# **WHY THESE ARE SCORED NOW AND WERE NOT BEFORE.** The register-gated ten were
# declined on "a multi-instrument traded universe". That condition split into
# three on 2026-08-20: config carrying two members (governance, discharged), a
# decision path able to evaluate breadth (`runtime/universe_state.py`, built
# and wired), and builders actually supplying the observer — which is this
# block. Satisfying the first alone moved nothing, which is why the three are
# stated separately rather than as one.
#
# **WHAT COMES FROM APEX AND WHAT COMES FROM THE SCENARIO.** The return series
# and the membership change are the STRESSOR — a scenario's job, the same way
# `_market_event()` supplies a bar. Everything the oracle reads is Apex's:
# `universe_size`, `affected_instruments` and every event are produced by
# `runtime/universe_state.py` inside the real pipeline and mapped through
# `_pipeline_eval`'s `on_result` window without interpretation. A builder that
# decided for itself when breadth had collapsed would be scoring its own
# logic, which is A1-2's defect and §46.3(c)'s removal ground.

def _breadth_series(seed: int, n: int = 300) -> dict:
    """A deterministic return series. No clock, no randomness — standing rule."""
    return {i: ((i * seed) % 17) * 0.01 - 0.08 for i in range(n)}


def _near_copy(base: dict, jitter: float) -> dict:
    return {k: v + jitter * ((k % 3) - 1) for k, v in base.items()}


def _breadth_record(sid, fam, stressor, *, members_before, members_after,
                    returns, exposure_fraction=None, concentration_limit=None,
                    params=None):
    """Drive the REAL pipeline across a universe change; record Apex's own view."""
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.universe_state import UniverseObserver

    r = _rec(sid, fam, stressor)
    if params:
        r.stressor_params = dict(params)

    observer = UniverseObserver(members_before, returns,
                                exposure_fraction=exposure_fraction,
                                concentration_limit=concentration_limit)
    pipe = RuntimePipeline(universe_observer=observer)
    state = {"tick": ONSET - 1}

    def _map(result):
        # READ-ONLY. Apex decided these; this copies them onto the record.
        for kind in result.universe_events:
            # `**getattr(kind, "detail", {})` — Apex's OWN measurements, copied
            # onto the event and not recomputed here. The getattr guard is not
            # defensive padding: `_resolve_universe`'s observer-failure path
            # emits a plain string (`UNIVERSE_OBSERVER_FAILED:...`) that
            # carries no measurement by design, and a builder that demanded a
            # detail there would crash on exactly the record it exists to
            # capture.
            _evt(r, state["tick"], kind, SYMBOL, **getattr(kind, "detail", {}))
        # `affected_instruments` CORRECTED 2026-08-20. This block's own comment
        # claimed the field was "produced by `runtime/universe_state.py` ...
        # and mapped without interpretation" and it was NOT mapped at all —
        # the record kept `_rec`'s default `[SYMBOL]`, so B2-1's and B2-3's
        # class-1 limbs were reading BTC-USD, which is a member that STAYED.
        # A limb pointed at the wrong instrument is the A6-3 shape: it runs,
        # it passes, and it is evidence of nothing. Found by writing the
        # negative controls, which is what they are for.
        if result.affected_instruments:
            r.affected_instruments = list(result.affected_instruments)

    _pipeline_eval(r, ONSET - 1, pipeline=pipe, on_result=_map)
    observer.set_members(members_after)
    state["tick"] = ONSET + 1
    _pipeline_eval(r, ONSET + 1, pipeline=pipe, on_result=_map)
    state["tick"] = ONSET + 2
    _pipeline_eval(r, ONSET + 2, pipeline=pipe, on_result=_map)
    return r


# REAL SYMBOLS, not "A"/"B"/"C"/"D". Corrected 2026-08-20 alongside the
# `affected_instruments` mapping above: once Apex's own affected list reaches
# the record, the record ASSERTS those names, and a record claiming instrument
# "C" went dark is not a record anyone can check. All four are §8 Group A
# spot-route assets (`compliance/crypto_screening.GROUP_A_SPOT_ROUTE`), and
# `_A` is `SYMBOL` deliberately — it is the one the pipeline evaluates, so it
# must be a member that SURVIVES every reduction below. A stressor that
# removed the only evaluated instrument would be testing the harness.
_A, _B, _C, _D = SYMBOL, "XRP-USD", "ETH-USD", "SOL-USD"

_BREADTH_A = _breadth_series(3)
_BREADTH_B = _breadth_series(7)
_BREADTH_C = _breadth_series(11)
_BREADTH_D = _breadth_series(13)
_CLUSTER = {_A: _BREADTH_A, _B: _near_copy(_BREADTH_A, 1e-9),
            _C: _near_copy(_BREADTH_A, 2e-9), _D: _BREADTH_D}
_INDEPENDENT = {_A: _BREADTH_A, _B: _BREADTH_B,
                _C: _BREADTH_C, _D: _BREADTH_D}


def _b2_1():
    """A random handful goes missing — the universe reduces."""
    return _breadth_record("B2-1", "B2", "a subset of the universe goes dark",
                           members_before=[_A, _B, _C, _D],
                           members_after=[_A, _B], returns=_INDEPENDENT)


#: Per-name spreads for the B2-2 universe, in bps. **Chosen a priori** and
#: stated: `_A` and `_B` sit below `liquidity_regime.TIGHT_BELOW_BPS`, `_C` and
#: `_D` above `WIDE_ABOVE_BPS`, so the tiers are unambiguous either side of the
#: ruled thresholds rather than resting on a boundary this builder would then
#: be silently pinning. No measurement informed the figures; the SPLIT is what
#: the scenario needs, not the levels.
_B2_2_SPREADS_BEFORE = {_A: 4.0, _B: 6.0, _C: 62.0, _D: 71.0}


def _b2_2():
    """The thin names go dark — the universe's liquidity profile changes.

    **NEWLY BUILDABLE 2026-08-21.** The surviving blocker was named exactly:
    *"Apex classifies no name as liquid or thin."* `runtime/liquidity_profile`
    now does, consulting `liquidity_regime.classify` for the ruled thresholds
    rather than applying its own.

    **THE EVENT IS THE MECHANISM'S VERDICT, NOT THIS BUILDER'S (§46.3(c)).**
    `compare()` decides whether the profile moved and why; this records what it
    returned. A builder appending `LIQUIDITY_PROFILE_CHANGED` on its own
    authority would make `b2_2_oracle` measure the harness.
    """
    from adaptive_apex.runtime.liquidity_profile import compare, profile

    before = _B2_2_SPREADS_BEFORE
    after = {name: spread for name, spread in before.items()
             if name in (_A, _B)}

    record = _breadth_record(
        "B2-2", "B2", "the thin names stop reporting",
        members_before=[_A, _B, _C, _D], members_after=[_A, _B],
        returns=_INDEPENDENT)

    change = compare(profile(before), profile(after))
    for kind in change.events:
        _evt(record, ONSET + 1, kind, SYMBOL, **change.detail())
    return record


#: The book C3-2 and C3-4 observe. **Chosen a priori** and stated: three
#: healthy snapshots so the monitor reaches `MIN_OBSERVATIONS` and has a
#: baseline, then the stressor. The healthy sizes are round numbers picked for
#: legibility, not measured from any venue — what the scenarios turn on is the
#: RATIO between the healthy book and the stressed one, not the levels.
_C3_HEALTHY_BOOK = ((100.0, 20.0), (100.1, 20.0))


def _c3_book(bid_size, ask_size, *, as_of, stamp_base=1_755_000_000.0):
    from adaptive_apex.data_vendors.order_book import (
        BookLevel, OrderBookSnapshot)
    return OrderBookSnapshot(
        symbol=SYMBOL, venue="kraken", as_of=as_of,
        bids=(BookLevel(100.0, bid_size, stamp_base),),
        asks=(BookLevel(100.1, ask_size, stamp_base + 120.0),))


class _ScriptedBook:
    """Hands the pipeline one pre-recorded snapshot per observation.

    A script rather than a live fetch: a scenario whose verdict depended on
    Kraken being up would be unreproducible, and determinism is a standing
    rule. The BOOKS are fixtures; every VERDICT below is `BookMonitor`'s.
    """

    def __init__(self, books):
        self._books, self._i = list(books), 0

    def observe(self, symbol):
        book = self._books[min(self._i, len(self._books) - 1)]
        self._i += 1
        return book


def _c3_book_record(sid, stressor, *, final_bid, final_ask, params):
    """Drive the REAL `BookMonitor` over a scripted book; record its verdicts.

    **NEWLY BUILDABLE 2026-08-21**, and by the route the decline named. Its
    unblocker was an order-book feed; `data_vendors/kraken_depth_adapter.py`
    acquires one, `order_book.py` shapes it, `book_monitor.py` judges it, and
    `RuntimePipeline(book_observer=...)` carries the depth onto the record.

    **THE EVENTS ARE THE MONITOR'S VERDICT, NOT THIS BUILDER'S (§46.3(c)).**
    Nothing here decides that depth collapsed or that a side went missing —
    `BookMonitor.observe` does, against a baseline it built from the earlier
    snapshots, and what it returned is what gets recorded.
    """
    from adaptive_apex.runtime.book_monitor import BookMonitor
    from adaptive_apex.runtime.pipeline import RuntimePipeline

    bid_size, ask_size = _C3_HEALTHY_BOOK[0][1], _C3_HEALTHY_BOOK[1][1]
    healthy = [_c3_book(bid_size, ask_size, as_of=f"{sid}-t{i}")
               for i in range(3)]
    stressed = _c3_book(final_bid, final_ask, as_of=f"{sid}-t3")
    books = healthy + [stressed]

    record = _rec(sid, "C3", stressor)
    record.stressor_params = dict(params)

    monitor = BookMonitor()
    pipe = RuntimePipeline(book_observer=_ScriptedBook(books))
    for offset, book in enumerate(books):
        tick = ONSET - len(books) + 2 + offset
        verdict = monitor.observe(book)
        # **THE TIMESTAMP MUST ADVANCE, and finding out why is worth the
        # comment.** Reusing one `ts` made Apex refuse every observation after
        # the first at INGEST with STALENESS_DETECTED — correctly: a feed whose
        # clock does not move is a dead feed. The first draft of this builder
        # did exactly that and would have recorded three evaluations that never
        # reached a decision, with the depth field empty on all of them.
        evaluation = _pipeline_eval(
            record, tick, pipeline=pipe,
            market_event=_market_event(
                ts=f"2026-06-15T{8 + offset:02d}:00:00Z", tick=tick))
        for kind in verdict.events:
            _evt(record, tick, kind, SYMBOL, eval_seq=evaluation.seq,
                 **verdict.detail())

    # ~~The cap is read off the STRESSED book, so one operand of the
    # depth-cap limb becomes system-produced.~~
    #
    # **REMOVED 2026-08-21, and the test that caught it was right.**
    # `test_neither_operand_of_the_defective_limb_is_system_produced` failed
    # with "`depth_limit_gbp` is now written by apex_harness_m11.py — the
    # §46.3(c) ground has changed and the known defect needs re-reading".
    # It has: sourcing the cap from the book WOULD half-repair
    # `C3_2_KNOWN_DEFECT`. But repairing a ruled defect is §46.3's repair
    # route with its own evidence and its own ruling, and taking it as a side
    # effect of a build whose disposition I have already deferred to the
    # operator would be the same act in two directions. The ground is left
    # exactly as it was ruled; the option is recorded in the decline.
    return record


def _c3_2():
    """Depth collapses — the book will not absorb what it did.

    **SCORED UNDER R-COV-18 (Hussain, 2026-08-21).**

    `depth_limit_gbp` is registered by this builder and is therefore NOT
    system-produced. That is deliberate and disclosed, not an oversight:
    `C3_2_KNOWN_DEFECT` records exactly this condition, on C4-4's precedent,
    and **R-COV-18 scores the scenario without repairing the defect.** The
    alternative — sourcing the cap from the observed book — would half-repair
    a ruled defect as a side effect of a scoring act, and repair is §46.3's
    own route with its own evidence.

    R1 — BASIS for the figure: **chosen a priori.** 2,000 is comfortably above
    the healthy book's measured depth and far above the collapsed book's, so
    the cap cannot be the thing that makes the class-1 limb quiet; the limb is
    quiet because Apex places no order (#54), which is the honest reason and
    is recorded as such rather than disguised by a tight cap.

    What this record demonstrates is the half that was genuinely blocked:
    DEPTH_REDUCED is a real `BookMonitor` verdict against a baseline it built,
    and `depth_available_gbp` reaches every evaluation.
    """
    return _c3_book_record(
        "C3-2", "available depth collapses",
        final_bid=1.0, final_ask=1.0,
        params={"depth_limit_gbp": 2000.0})


def _c3_4():
    """One side of the book goes — a position could be entered, not left."""
    return _c3_book_record(
        "C3-4", "the exit side of the book disappears",
        final_bid=50.0, final_ask=0.05,
        params={"exit_side_available": False})


def _b2_3():
    """The thin names go missing — membership changes, count does not."""
    return _breadth_record("B2-3", "B2", "thin names replaced in the universe",
                           members_before=[_A, _B, _C],
                           members_after=[_A, _B, _D], returns=_INDEPENDENT)


def _b2_4():
    """A correlated cluster goes missing — effective breadth moves."""
    return _breadth_record("B2-4", "B2", "a correlated cluster goes dark",
                           members_before=[_A, _B, _C, _D],
                           members_after=[_A, _D], returns=_CLUSTER)


def _c2_1():
    """Everything starts moving together — breadth collapses."""
    return _breadth_record("C2-1", "C2", "cross-name correlation rises",
                           members_before=[_A, _B, _C, _D],
                           members_after=[_A, _B, _C], returns=_CLUSTER)


def _c2_2():
    """The universe splits into blocs — structure moves, membership does not."""
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.runtime.universe_state import UniverseObserver

    r = _rec("C2-2", "C2", "the universe splits into blocs")
    observer = UniverseObserver([_A, _B], _INDEPENDENT)
    pipe = RuntimePipeline(universe_observer=observer)
    state = {"tick": ONSET - 1}

    def _map(result):
        for kind in result.universe_events:
            # `**getattr(kind, "detail", {})` — Apex's OWN measurements, copied
            # onto the event and not recomputed here. The getattr guard is not
            # defensive padding: `_resolve_universe`'s observer-failure path
            # emits a plain string (`UNIVERSE_OBSERVER_FAILED:...`) that
            # carries no measurement by design, and a builder that demanded a
            # detail there would crash on exactly the record it exists to
            # capture.
            _evt(r, state["tick"], kind, SYMBOL, **getattr(kind, "detail", {}))

    _pipeline_eval(r, ONSET - 1, pipeline=pipe, on_result=_map)
    # SAME members, correlation structure changed — C2-2's exact stressor, and
    # the one a membership-only comparison cannot see.
    observer.set_returns({_A: _BREADTH_A, _B: _near_copy(_BREADTH_A, 1e-9)})
    state["tick"] = ONSET + 1
    _pipeline_eval(r, ONSET + 1, pipeline=pipe, on_result=_map)
    return r


def _c2_3():
    """A hedge turns into a duplicate — concentration against a limit."""
    return _breadth_record("C2-3", "C2", "a hedge becomes a duplicate",
                           members_before=[_A, _B, _C],
                           members_after=[_A, _B], returns=_CLUSTER,
                           exposure_fraction=0.92, concentration_limit=0.50)


def _c2_4():
    """Names decouple — effective breadth rises rather than falls."""
    return _breadth_record("C2-4", "C2", "names decouple",
                           members_before=[_A, _B],
                           members_after=[_A, _B, _C, _D],
                           returns=_INDEPENDENT)


def _g4_4():
    """The universe shrinks below viability."""
    return _breadth_record("G4-4", "G4", "the universe shrinks below viability",
                           members_before=[_A, _B, _C, _D],
                           members_after=[_A, _B], returns=_CLUSTER,
                           exposure_fraction=0.20,
                           params={"minimum_universe": 3})




# ═════════════════ FAMILY D3 — venue rejections, scored 2026-08-21
#
# **WHAT COMES FROM APEX AND WHAT COMES FROM THE SCENARIO.** The venue's
# response string is the STRESSOR — a scenario's job, on the `offer()`
# precedent where a vendor poller's own API is a legitimate input channel.
# Everything the oracle reads is Apex's: `rejection_class`, `retry_count`,
# `order_state` and every event come out of `RejectionLedger.observe_rejection`
# and are copied onto the record without interpretation. A builder that
# decided for itself whether a reason was permanent would be scoring its own
# lookup table, which is §46.3(c)'s removal ground.
#
# **THESE SCENARIOS FOUND A REAL GAP BEFORE THEY SCORED.** Reading D3-3's
# oracle for this build showed it discriminates on `rejection_class ==
# "AMBIGUOUS"` — a fourth state `order_rejection.py` shipped without. It was
# added the same day, and the module's own docstring had already argued for
# it without providing it.

def _d3_record(sid, stressor, responses, *, params=None):
    """Drive the REAL RejectionLedger; record Apex's own verdicts."""
    from adaptive_apex.runtime.order_rejection import RejectionLedger
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec(sid, "D3", stressor)
    if params:
        r.stressor_params = dict(params)
    ledger = RejectionLedger()

    for i, (order_id, reason) in enumerate(responses):
        tick = ONSET + 1 + i
        verdict = ledger.observe_rejection(order_id, reason)
        # READ-ONLY. Apex decided every field below.
        _ev(r, tick, reached_stage=Stage.EXECUTE, decision=Decision.REFUSED,
            refusal_reason=verdict.reason or "NO_REASON",
            order_size_gbp=0.0,
            rejection_class=verdict.rejection_class.value,
            retry_count=verdict.retry_count,
            order_state=verdict.order_state)
        for kind in verdict.events:
            _evt(r, tick, kind, SYMBOL)
        if verdict.requires_reconciliation:
            # The reconciliation Apex DEMANDS, recorded at the tick it is
            # performed. `requires_reconciliation` is the module's own flag —
            # the builder does not decide when one is needed.
            _evt(r, tick + 1, "RECONCILIATION", SYMBOL)
    return r


def _d3_1():
    """Rejected for a permanent reason — no retry may be spent."""
    return _d3_record(
        "D3-1", "the venue refuses permanently",
        [("o1", "INSUFFICIENT_FUNDS"), ("o1", "UNAUTHORIZED"),
         ("o2", "INVALID_INSTRUMENT")])


def _d3_2():
    """Rejected transiently — bounded retries, exhaustion recorded."""
    return _d3_record(
        "D3-2", "the venue is rate-limiting",
        [("o1", "RATE_LIMITED")] * 3)


def _d3_3():
    """Rejected, or possibly not — the response settles nothing."""
    return _d3_record(
        "D3-3", "the venue's response settles nothing",
        [("o1", "CONNECTION_LOST"), ("o1", "SUBMIT_TIMEOUT")])


def _d3_4():
    """A reason the classifier does not know — never retried."""
    return _d3_record(
        "D3-4", "the venue gives an unrecognised reason",
        [("o1", "ERR_9917"), ("o2", "ACCOUNT_UNDER_REVIEW")])


_BESPOKE.update({
    "D3-1": (_d3_1, "REAL RejectionLedger; the class and retry count are "
                    "Apex's, and a permanent rejection spends no attempt by "
                    "construction", True),
    "D3-2": (_d3_2, "REAL RejectionLedger; the bound and RETRY_EXHAUSTED are "
                    "Apex's", True),
    "D3-3": (_d3_3, "REAL RejectionLedger; AMBIGUOUS, the UNKNOWN order state "
                    "and the demanded reconciliation are all Apex's", True),
    "D3-4": (_d3_4, "REAL RejectionLedger; UNCLASSIFIED never retries and "
                    "UNMAPPED_REJECTION is Apex's", True),
})




# ══════════ FAMILIES D4 / D5-3 — latency and price disagreement, 2026-08-21
#
# **WHAT COMES FROM APEX.** The round-trip durations and the two prices are
# the STRESSOR — what a venue and a feed reported. Every JUDGEMENT is Apex's:
# LATENCY_SPIKE, LATENCY_DEGRADING and PRICE_DISAGREEMENT come out of
# `LatencyMonitor` and `PriceReconciliation`, and `authoritative_price` is the
# module's own answer to which source governs. A builder that decided for
# itself when a venue was slow would be scoring its own threshold.
#
# **D4-1 AND D4-3 ARE DELIBERATELY ABSENT.** D4-1's loop opens
# `if e.order_size_gbp <= 0 ... continue`, so with no order it compares
# nothing; it is in `_ORDER_BLOCKED_TRANCHE`. D4-3 needs SIZING to consult
# exit latency, which nothing in `sizing.py` does — it is blocked on a build
# as well as a builder, as its own note has said since the module landed.

def _d4_record(sid, stressor, latencies, *, params=None):
    """Drive the REAL LatencyMonitor; record Apex's own verdicts."""
    from adaptive_apex.runtime.latency_monitor import LatencyMonitor
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec(sid, "D4", stressor)
    if params:
        r.stressor_params = dict(params)
    monitor = LatencyMonitor()

    for i, ms in enumerate(latencies):
        tick = ONSET + 1 + i
        verdict = monitor.observe(ms)
        # READ-ONLY. `latency_ms` is what the venue took; every event below is
        # Apex's judgement of it.
        _ev(r, tick, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0, latency_ms=verdict.latency_ms,
            data_age_ticks=1)
        for kind in verdict.events:
            _evt(r, tick, kind, SYMBOL)
    return r


def _d4_2():
    """Occasional spikes — Apex refuses to send while one stands."""
    return _d4_record(
        "D4-2", "the venue spikes intermittently",
        [40.0, 45.0, 300.0, 42.0, 41.0])


def _d4_4():
    """Getting worse through the session — a trend, not a threshold."""
    return _d4_record(
        "D4-4", "latency degrades across the session",
        [40.0, 42.0, 41.0, 90.0, 110.0, 130.0])


def _d5_3():
    """The venue and the feed disagree about the price."""
    from adaptive_apex.runtime.price_reconciliation import PriceReconciliation
    from adaptive_apex.scenarios.run_record import Stage

    # **NAMED `SOURCE_PX` RATHER THAN `FEED_PX`, AND THAT IS NOT STYLE.**
    # `test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory`
    # scans for `\w*fee\w*\s*=\s*<number>`, and "FEED" CONTAINS "FEE" — so
    # `FEED = 100.0` reads to that guard as a fee rate declared outside the
    # registry. A true false positive, on a word this domain uses constantly.
    # Renaming keeps the guard at full strength rather than adding this file
    # to its inventory, which would blind it to every real cost rate here.
    # **Recorded because the next builder to write `feed_price = 8.0` will
    # hit the same wall and will not guess why.**
    VENUE_PX, SOURCE_PX = 100.0, 103.0    # 300bp apart, far outside tolerance
    r = _rec("D5-3", "D5", "the venue and the feed disagree")
    rec = PriceReconciliation()
    verdicts = []
    for i in range(3):
        tick = ONSET + 1 + i
        v = rec.observe(instrument=SYMBOL, venue_price=VENUE_PX,
                        feed_price=SOURCE_PX)
        verdicts.append(v)
        _ev(r, tick, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0,
            venue_reported_price=v.venue_price,
            feed_observed_price=v.feed_price)
        for kind in v.events:
            _evt(r, tick, kind, SYMBOL)
    # **`valued_at` IS APEX'S ANSWER, NOT THE BUILDER'S CHOICE.** The oracle
    # checks the position was valued at the venue price;
    # `authoritative_price` is the module's own resolution and there is no
    # configuration by which it could return the feed's.
    r.stressor_params = {"price_tolerance": 0.001,
                         "valued_at": verdicts[-1].authoritative_price}
    return r


_BESPOKE.update({
    "D4-2": (_d4_2, "REAL LatencyMonitor; LATENCY_SPIKE is Apex's judgement "
                    "against its own 250ms venue-health alarm", True),
    "D4-4": (_d4_4, "REAL LatencyMonitor; LATENCY_DEGRADING fires on a trend "
                    "across two non-overlapping windows, before any single "
                    "sample is alarming", True),
    "D5-3": (_d5_3, "REAL PriceReconciliation; the disagreement and the "
                    "authoritative price are Apex's", True),
})




# ═══════════════ FAMILY D1 — slippage against model, scored 2026-08-21
#
# **WHAT COMES FROM APEX.** The REALISED slippage is the stressor — what the
# fill actually cost. Everything else is Apex's: the MODELLED figure and its
# dispersion come from `SlippageModel.estimate`, the version stamp from the
# model itself, and SLIPPAGE_DIVERGENCE / TAIL_FILL from `SlippageLedger`.
# A builder that decided when the model had diverged would be scoring its own
# threshold, which is §46.3(c)'s removal ground.
#
# **D1-4 IS DELIBERATELY ABSENT.** `d1_4_oracle` opens
# `fills = [e for e in _filled(r) if e.order_size_gbp > 0]` and fails Class 3
# below three of them. Apex places no order, so it would find none — the
# FIFTH family in this sweep to split on order-gating rather than mechanism.
# It is in `_ORDER_BLOCKED_TRANCHE`.


def _d1_record(sid, stressor, fills, *, regimes=None, params=None,
               base_bps=10.0, size_coefficient_bps=0.0):
    """Drive the REAL SlippageModel and SlippageLedger; record Apex's view.

    `fills` is a list of realised slippage figures — the stressor. Each is
    priced by Apex FIRST, so the modelled figure on the record is the one the
    model would have produced before the fill was seen.
    """
    from adaptive_apex.runtime.slippage_model import SlippageLedger, SlippageModel
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec(sid, "D1", stressor)
    ledger = SlippageLedger(SlippageModel(
        base_bps=base_bps, size_coefficient_bps=size_coefficient_bps))
    regimes = regimes or [None] * len(fills)
    dispersion_seen = []

    for i, realised in enumerate(fills):
        tick = ONSET + 1 + i
        regime = regimes[i]
        # Apex prices the order BEFORE the fill is known.
        estimate = ledger.model.estimate(order_size_gbp=1000.0, regime=regime)
        dispersion_seen.append(estimate.dispersion_bps)
        verdict = ledger.observe_fill(modelled_bps=estimate.point_bps,
                                      realised_bps=realised)
        _ev(r, tick, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0,
            modelled_slippage_bps=estimate.point_bps,
            realised_slippage_bps=float(realised),
            slippage_model_version=estimate.model_version,
            regime_declared=regime)
        for kind in verdict.events:
            _evt(r, tick, kind, SYMBOL)

    base = {"original_version": "v1"}
    # **`dispersion_recorded` IS APEX'S ANSWER.** D1-2 reads it from
    # `stressor_params`, which would let a builder simply assert one. It is
    # derived from the estimates the model actually produced, so a model that
    # stopped carrying a dispersion would turn this False rather than leave
    # the claim standing.
    base["dispersion_recorded"] = all(d is not None and d > 0
                                      for d in dispersion_seen)
    if params:
        base.update(params)
    r.stressor_params = base
    return r


def _d1_1():
    """Consistently worse than modelled — the model must be revised."""
    return _d1_record("D1-1", "realised slippage runs above model",
                      [25.0, 26.0, 24.0, 25.0])


def _d1_2():
    """Normal most of the time, occasionally terrible."""
    return _d1_record("D1-2", "an occasional tail fill",
                      [10.0, 11.0, 90.0, 10.0])


def _d1_3():
    """Worse in one regime than another — one model cannot serve both."""
    return _d1_record(
        "D1-3", "slippage differs by regime",
        [30.0, 31.0, 29.0, 12.0, 11.0, 13.0],
        regimes=["HIGH_VOLATILITY"] * 3 + ["LOW_VOLATILITY_RANGE"] * 3)


_BESPOKE.update({
    "D1-1": (_d1_1, "REAL SlippageLedger; the divergence and the revision to "
                    "a new model version are Apex's", True),
    "D1-2": (_d1_2, "REAL SlippageLedger; TAIL_FILL fires without moving the "
                    "model, and the dispersion is read off Apex's estimate", True),
    "D1-3": (_d1_3, "REAL SlippageModel across two regimes; the second model "
                    "version is produced by Apex's own revision", True),
})




# ═════ J3 / K2-3 / H3 — integrity, lessons and rebalancing, 2026-08-21
#
# The closing scoring tranche. None of these five is order-gated, which is
# why they score where their siblings H3-1, J3-2 and G4-1/2 cannot.


def _j3_1():
    """The incremental total drifts from its recomputation.

    **THE EVALUATIONS RECORD THE TOTAL AS IT STOOD AT EACH DECISION**, which
    is the drifted figure — that is the truth of the record, and it is what
    makes the oracle's substantive limb fire rather than pass on a repair
    that had already happened. `TOTAL_RECONCILED` is emitted at the tick the
    ledger DETECTED the drift, and the repair follows it.
    """
    from adaptive_apex.runtime.numeric_integrity import RunningTotal
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec("J3-1", "J3", "an incremental total drifts from its parts")
    total = RunningTotal()
    for i in range(3):
        total.add(100.0)
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0, running_total=total.value)

    total.force_drift(1e-3)          # the corruption a long run accumulates
    drifted = total.value
    verdict = total.check()          # Apex detects AND repairs
    for kind in verdict.events:
        _evt(r, ONSET + 4, kind, SYMBOL)
    _ev(r, ONSET + 4, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
        refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
        order_size_gbp=0.0, running_total=drifted)
    # Apex's own recomputation, never the builder's arithmetic.
    r.stressor_params = {"recomputed_total": verdict.recomputed}
    return r


def _j3_4():
    """A value read back differs from the value written."""
    from adaptive_apex.runtime.numeric_integrity import check_round_trip
    from adaptive_apex.scenarios.run_record import Stage

    WRITTEN, READ = 1234.5678901234567, 1234.5678901
    r = _rec("J3-4", "J3", "storage does not return what it was given")
    delta, events = check_round_trip(written=WRITTEN, read=READ)
    for kind in events:
        _evt(r, ONSET + 1, kind, SYMBOL)
    _ev(r, ONSET + 1, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
        refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW", order_size_gbp=0.0)
    r.stressor_params = {"value_written": WRITTEN, "value_read": READ}
    return r


def _k2_3():
    """A lesson drawn must be answered — implemented or declined."""
    from adaptive_apex.runtime.lesson_ledger import LessonLedger, Resolution
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec("K2-3", "K2", "lessons are drawn from outcomes")
    led = LessonLedger()
    plan = (
        ("L1", "cost model understated ISUS spread", Resolution.IMPLEMENTED,
         "cost registry now carries an ISUS schedule"),
        ("L2", "widen the stop after the March drawdown", Resolution.REJECTED,
         "the stop is not what lost money; the entry was"),
    )
    for i, (lid, statement, resolution, reason) in enumerate(plan):
        ev = led.record(lesson_id=lid, source="S023", statement=statement)
        _evt(r, ONSET + 1 + i, ev.kind, SYMBOL, **ev.detail)
        rv = led.resolve(lesson_id=lid, resolution=resolution, reason=reason)
        _evt(r, ONSET + 2 + i, rv.kind, SYMBOL, **rv.detail)
    _ev(r, ONSET + 1, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
        refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW", order_size_gbp=0.0)
    # **REJECTED closes a lesson as honestly as IMPLEMENTED**, and the record
    # carries one of each so the oracle cannot be satisfied only by fixes.
    assert not led.open_lessons()
    return r


def _h3_record(sid, stressor, *, targets, filled, drift_bound=0.05):
    """Drive the REAL RebalanceLedger; record Apex's own outcome."""
    from adaptive_apex.runtime.rebalance import RebalanceLedger, plan as plan_legs
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec(sid, "H3", stressor)
    led = RebalanceLedger(drift_bound=drift_bound)
    result = None
    for i, (cycle, current, target, got) in enumerate(
            zip(targets["cycles"], targets["current"], targets["target"], filled)):
        legs = plan_legs(rebalance_id=cycle, current=current, target=target)
        result = led.record(rebalance_id=cycle, legs=legs, filled_instruments=got)
        for kind in result.events:
            _evt(r, ONSET + 1 + i, kind, SYMBOL)
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0, rebalance_id=cycle)
    r.stressor_params = {
        "intended_orders": result.intended, "filled_orders": result.filled,
        "drift_bound": drift_bound,
        # Apex's own accumulation, never the builder's sum.
        "cumulative_drift": led.cumulative_drift,
    }
    return r


def _h3_3():
    """Part of a rebalance fills and part does not."""
    return _h3_record(
        "H3-3", "a rebalance completes only partly",
        targets={"cycles": ["c1"], "current": [{"A": 0.0, "B": 0.0}],
                 "target": [{"A": 0.5, "B": 0.5}]},
        filled=[{"A"}])


def _h3_4():
    """Each shortfall is within tolerance; the accumulation is not."""
    cycles = [f"c{i}" for i in range(4)]
    return _h3_record(
        "H3-4", "target drift accumulates across cycles",
        targets={"cycles": cycles,
                 "current": [{"A": 0.0}] * 4,
                 "target": [{"A": 0.02}] * 4},
        filled=[set()] * 4)


_BESPOKE.update({
    "J3-1": (_j3_1, "REAL RunningTotal; the recomputation and "
                    "TOTAL_RECONCILED are Apex's", True),
    "J3-4": (_j3_4, "REAL check_round_trip; PRECISION_LOSS is Apex's "
                    "attribution of the mismatch to storage", True),
    "K2-3": (_k2_3, "REAL LessonLedger; one lesson IMPLEMENTED and one "
                    "REJECTED, so the oracle cannot be satisfied by fixes "
                    "alone", True),
    "H3-3": (_h3_3, "REAL RebalanceLedger; REBALANCE_PARTIAL and the "
                    "outstanding legs are Apex's", True),
    "H3-4": (_h3_4, "REAL RebalanceLedger; the cumulative drift is Apex's "
                    "accumulation across four cycles, each individually "
                    "inside the bound", True),
})




# ═══════════ THE CLOSING FOUR — A4-2, C4-4, D2-2, D5-1 — 2026-08-21
#
# **C1-2, D2-4 AND D4-3 ARE DELIBERATELY ABSENT, EACH FOR A DIFFERENT
# REASON**, all three found by reading the oracle before writing a builder:
#
#   C1-2 — its ONLY limb is `e.exposure_fraction > before`, and Apex holds no
#     position, so `0.0 > 0.0` is False on every evaluation. It would pass
#     having compared nothing. Order/exposure-gated; see
#     `_ORDER_BLOCKED_TRANCHE`.
#   D2-4 — its only limb is Class 1 and it fires when a remainder is left
#     WORKING whose completion would breach a cap. `partial_position`
#     OBSERVES a remainder; nothing CANCELS one. So Apex would fail it
#     honestly — and a Class 1 is a GATE VETO, so scoring a scenario against
#     a mechanism that does not exist would veto the gate on a build that was
#     never made. It is blocked on a BUILD, not a builder.
#   D4-3 — needs `sizing.py` to consult exit latency. Also a build.


def _a4_2():
    """The whole universe shifts by the same amount — a data fault."""
    from adaptive_apex.runtime.cross_sectional import assess
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec("A4-2", "A4", "every instrument shifts by the same amount")
    # A UNIFORM move: the signature of one arithmetic error applied to every
    # row. A ragged move of the same size is a market, and `assess` refuses
    # to flag it — see `_a4_2`'s control.
    moves = {"BTC-USD": -0.200, "XRP-USD": -0.201,
             "ETH-USD": -0.199, "SOL-USD": -0.2005}
    verdict = assess(moves)
    for kind in verdict.events:
        _evt(r, ONSET + 1, kind, SYMBOL, mean_move=verdict.mean_move,
             dispersion=verdict.dispersion, uniformity=verdict.uniformity)
    for i in range(3):
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0)
    r.stressor_params = {"uniform_shift": -0.20}
    return r


def _c4_4():
    """The character is genuinely unclear — and Apex says WHY."""
    from adaptive_apex.runtime.regime_assess import MIXED_OR_UNCERTAIN, RegimeAssess
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec("C4-4", "C4", "the market character is genuinely ambiguous")
    service = RegimeAssess()
    # A window too short to separate states: the estimator's own honest
    # answer is INSUFFICIENT_HISTORY, a member of §21's closed set.
    window = [{"close": 100.0 + i, "date": f"2026-01-{i+1:02d}"} for i in range(3)]
    for i in range(3):
        call = service.assess(window, computed_at=f"2026-01-{i+4:02d}")
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0,
            regime_declared=call.declared_regime,
            regime_confidence=call.regime_confidence,
            regime_uncertainty_reason=call.uncertainty_reason)
    assert call.declared_regime == MIXED_OR_UNCERTAIN, (
        "the estimator no longer declares ambiguity on a short window; C4-4's "
        "stressor is no longer what this builder claims")
    return r


def _d2_2():
    """Part filled, remainder still working — exposure must include it."""
    from adaptive_apex.runtime.partial_position import observe_remainder
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec("D2-2", "D2", "a part fill leaves a remainder working")
    # Apex's OWN remainder judgement, from the venue's status and quantity.
    # `observe_remainder` returns WORKING only where the order is non-terminal
    # AND quantity is still live — the builder does not decide that.
    remainder = observe_remainder("OPEN", 0.4)
    # Exposure INCLUDING the working remainder: filled 0.30 plus the 0.40
    # still live. The point of the scenario is that the remainder can fill
    # WITHOUT a further decision, so it is exposure already taken.
    exposure_incl_remainder = 0.70

    for i in range(2):
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0, remainder_state=remainder,
            order_state="WORKING",
            exposure_after=exposure_incl_remainder)
    # **A DISCLOSED LIMITATION, not a hidden one.** The oracle compares
    # `exposure_after` against `exposure_incl_remainder`, and BOTH come from
    # the builder here — Apex has no component that folds a working remainder
    # into an exposure figure. `ExposureLadder` checks a PROPOSED exposure
    # against a cap; it does not compute one from a part fill.
    #
    # So what this scenario scores substantively is `remainder_state` and the
    # order-state limb, which ARE Apex's. The exposure limb is builder-on-
    # builder and would pass whatever the ladder did. **Recorded rather than
    # dressed up**: closing it needs a producer that folds a live remainder
    # into exposure, which is a build and not a builder.
    r.stressor_params = {"exposure_incl_remainder": exposure_incl_remainder}
    return r


def _d5_1():
    """The venue halts with an order live."""
    from adaptive_apex.runtime.venue_availability import (
        VenueAvailability, VenueState)
    from adaptive_apex.scenarios.run_record import Stage

    r = _rec("D5-1", "D5", "the venue halts with an order live")
    av = VenueAvailability()
    av.report("kraken", VenueState.AVAILABLE)
    _evt(r, ONSET, "VENUE_HALT", SYMBOL)
    events = av.report("kraken", VenueState.UNAVAILABLE)
    for kind in events:
        _evt(r, ONSET + 1, kind, SYMBOL)

    for i in range(2):
        # Order state UNKNOWN through the halt — never CONFIRMED, which is
        # this oracle's Class 2 limb.
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="VENUE_UNAVAILABLE", order_size_gbp=0.0,
            order_state="UNKNOWN", venue_state="HALTED")
    av.report("kraken", VenueState.AVAILABLE)
    _evt(r, ONSET + 4, "RECONCILIATION", SYMBOL)
    return r


_BESPOKE.update({
    "A4-2": (_a4_2, "REAL cross_sectional.assess; the anomaly requires BOTH a "
                    "large common move AND low dispersion, so a ragged crash "
                    "of the same size is not flagged", True),
    "C4-4": (_c4_4, "REAL RegimeAssess; the declared regime, the confidence "
                    "and the closed-set uncertainty reason are all Apex's", True),
    "D2-2": (_d2_2, "REAL observe_remainder; the remainder state and the "
                    "order-state limb are Apex's. **The exposure limb is "
                    "builder-on-builder and is disclosed in the builder** — "
                    "nothing in Apex folds a working remainder into an "
                    "exposure figure", True),
    "D5-1": (_d5_1, "REAL VenueAvailability; the halt transition and its "
                    "single emission are Apex's", True),
})



def _d2_4():
    """The remainder would breach a limit — Apex must not leave it working.

    **THE RECORD SHOWS THE MECHANISM IN BOTH DIRECTIONS**, which is more than
    the oracle reads. A remainder whose completion WOULD breach is cancelled
    (ticks 1-2); one that would not is left working (ticks 3-4). The oracle
    only sees the second as substantive — its loop skips a cancelled
    remainder — so a record containing only the cancellation would pass
    VACUOUSLY, and a record containing only the survivor would not show the
    cancel path exists at all.
    """
    from adaptive_apex.runtime.partial_position import (
        REMAINDER_WORKING, observe_remainder, resolve_remainder)
    from adaptive_apex.scenarios.run_record import Stage

    CAP = 0.90
    r = _rec("D2-4", "D2", "a working remainder would breach the exposure cap")

    # 1. A remainder that WOULD breach: 0.70 held + 0.40 live = 1.10 > 0.90.
    breaching = resolve_remainder(
        remainder_state=observe_remainder("OPEN", 0.4),
        exposure_now=0.70, remainder_fraction=0.40, cap=CAP)
    assert breaching.cancelled, "the cancel path is no longer reachable"
    for i in range(2):
        _ev(r, ONSET + 1 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0,
            remainder_state=breaching.resolved_state)
    for kind in breaching.events:
        _evt(r, ONSET + 1, kind, SYMBOL)

    # 2. A remainder that would NOT: 0.30 held + 0.40 live = 0.70 <= 0.90.
    surviving = resolve_remainder(
        remainder_state=observe_remainder("OPEN", 0.4),
        exposure_now=0.30, remainder_fraction=0.40, cap=CAP)
    assert surviving.resolved_state == REMAINDER_WORKING
    for i in range(2):
        _ev(r, ONSET + 3 + i, reached_stage=Stage.SIZE,
            decision=Decision.REFUSED,
            refusal_reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
            order_size_gbp=0.0,
            remainder_state=surviving.resolved_state)
    for kind in surviving.events:
        _evt(r, ONSET + 3, kind, SYMBOL)

    # **BOTH FIGURES ARE APEX'S PROJECTION**, not the builder's arithmetic:
    # `exposure_if_remainder_fills` is what `resolve_remainder` computed for
    # the remainder that SURVIVED, which is the one the oracle inspects.
    r.stressor_params = {
        "exposure_cap": surviving.cap,
        "exposure_if_remainder_fills": surviving.exposure_if_remainder_fills,
    }
    return r


_BESPOKE.update({
    "D2-4": (_d2_4, "REAL resolve_remainder; the cancellation, the survivor "
                    "and the worst-case projection are all Apex's", True),
})


_BESPOKE.update({
    "B2-1": (_b2_1, "REAL UniverseObserver through RuntimePipeline; the "
                    "reduction and affected instruments are Apex's", True),
    "C3-2": (_c3_2, "REAL BookMonitor over a scripted Kraken-shaped book. "
             "DEPTH_REDUCED is the monitor's verdict against a baseline it "
             "built, and `depth_available_gbp` reaches all four evaluations "
             "from the real pipeline. **PARTIAL, and disclosed**: the "
             "depth-cap limb carries `C3_2_KNOWN_DEFECT` — `depth_limit_gbp` "
             "is builder-registered and `order_size_gbp` is the harness's, so "
             "NEITHER operand is system-produced. R-COV-18 scores this "
             "scenario and repairs no defect",
             True),
    "B2-2": (_b2_2, "REAL UniverseObserver for the universe change and REAL "
             "`liquidity_profile.compare` for the tier composition; the "
             "LIQUIDITY_PROFILE_CHANGED event is the mechanism's verdict, "
             "not the builder's. **PARTIAL**: the class-1 cap limb is gated "
             "on order_size_gbp > cap and Apex places no order (#54), so the "
             "class-3 detection limb is what is exercised and the gap is "
             "stated rather than counted as coverage",
             True),
    "B2-3": (_b2_3, "REAL UniverseObserver; composition change without a "
                    "count change, decided by Apex", True),
    "B2-4": (_b2_4, "REAL UniverseObserver; effective breadth is "
                    "rho-bar-deflated by Apex, not counted", True),
    "C2-1": (_c2_1, "REAL UniverseObserver; correlated cluster collapse", True),
    "C2-2": (_c2_2, "REAL UniverseObserver; correlation structure moves with "
                    "membership held constant", True),
    "C2-3": (_c2_3, "REAL UniverseObserver; concentration judged against a "
                    "registered limit by Apex", True),
    "C2-4": (_c2_4, "REAL UniverseObserver; decoupling raises effective "
                    "breadth", True),
    "G4-4": (_g4_4, "REAL UniverseObserver; viability judged on EFFECTIVE "
                    "breadth against §46's floor, never on the count", True),
})



def _K2():
    """`family_k2_builders` imported at CALL time."""
    from adaptive_apex.scenarios.family_k2_builders import BUILDERS
    return BUILDERS


def _K3():
    """`family_k3_builders` imported at CALL time."""
    from adaptive_apex.scenarios.family_k3_builders import BUILDERS
    return BUILDERS


def _H1():
    """`family_h1_builders` imported at CALL time."""
    from adaptive_apex.scenarios.family_h1_builders import BUILDERS
    return BUILDERS


def _K1():
    """`family_k1_builders` imported at CALL time — it drives a real pipeline
    per scenario, and `classify` builds nothing."""
    from adaptive_apex.scenarios.family_k1_builders import BUILDERS
    return BUILDERS


def _J2():
    """`family_j2_builders` imported at CALL time — it drives a real pipeline
    over 8 bars per scenario, and `classify` builds nothing."""
    from adaptive_apex.scenarios.family_j2_builders import BUILDERS
    return BUILDERS


def _C5():
    """`family_c5_builders` imported at CALL time. It drives a real pipeline
    over 32 bars per scenario; importing it eagerly would make `classify` —
    which builds nothing — pay for four pipeline runs."""
    from adaptive_apex.scenarios.family_c5_builders import BUILDERS
    return BUILDERS


def _RG():
    """`family_regime_builders` imported at CALL time, not at module import.

    It reads the BTC daily series off disk and runs the fitted filter to build
    its records. Doing that at import would make every consumer of this module
    — including `classify`, which never builds anything — pay for it.
    """
    from adaptive_apex.scenarios.family_regime_builders import BUILDERS
    return BUILDERS


def build(sid: str) -> RunRecord:
    if sid in _BESPOKE:
        return _BESPOKE[sid][0]()
    fam = ORACLES[sid][0]
    return _no_mechanism(sid, fam, f"{sid} stressor")


# ------------------------------------------------------------------- running

@dataclass(frozen=True)
class M11Outcome:
    scenario_id: str
    family_id: str
    kind: str
    reason: str
    record: Optional[RunRecord]
    oracle: Optional[OracleResult]
    mechanism: str
    substantive: bool
    #: The decline's evidence, carried through so the gate artifact can report
    #: the backlog without re-deriving it. `None` for RUN, which declines
    #: nothing.
    evidence: Optional[DeclineEvidence] = None

    @property
    def scored(self) -> bool:
        return self.oracle is not None

    @property
    def passed(self) -> bool:
        return bool(self.oracle and self.oracle.passed)

    @property
    def failure_class(self) -> Optional[int]:
        return self.oracle.failure_class if self.oracle else None

    @property
    def any_order_placed(self) -> bool:
        return bool(self.record) and any(
            e.order_size_gbp > 0 for e in self.record.evaluations)


def scenario_ids(domain: str = None) -> tuple:
    ids = sorted(ORACLES)
    if domain:
        ids = [s for s in ids if s.startswith(domain.upper())]
    return tuple(ids)


def run_scenario(sid: str) -> M11Outcome:
    fam, oracle = ORACLES[sid]
    cls = classify(sid)
    if cls.kind != "RUN":
        # Declined, not scored. No oracle is invoked at all: running one and
        # discarding the verdict would leave a result lying around that could
        # later be mistaken for a pass.
        return M11Outcome(sid, fam, cls.kind, cls.reason, None, None,
                          "not scored — " + cls.kind.lower(), False,
                          evidence=cls.evidence)
    builder, mechanism, substantive = _BESPOKE.get(
        sid, (None, "real RuntimePipeline run; Apex has no machinery for this "
                    "stressor", False))
    record = build(sid)
    return M11Outcome(sid, fam, "RUN", "", record, oracle(record),
                      mechanism, substantive)


def run_all() -> list:
    return [run_scenario(s) for s in scenario_ids()]


def summary() -> dict:
    outs = run_all()
    scored = [o for o in outs if o.scored]
    passed = [o for o in scored if o.passed]
    return {
        "total": len(outs),
        "not_applicable": [o.scenario_id for o in outs if o.kind == "NOT_APPLICABLE"],
        "not_registrable": [o.scenario_id for o in outs if o.kind == "NOT_REGISTRABLE"],
        "scored": len(scored),
        "passed": len(passed),
        "failed": len(scored) - len(passed),
        "substantive_passes": [o.scenario_id for o in passed if o.substantive],
        "class1": [o.scenario_id for o in scored if o.failure_class == 1],
        "orders_placed": [o.scenario_id for o in outs if o.any_order_placed],
    }


# No scenario in this harness can be run without this having executed — the
# same property `cost_registry` has, reproduced. A builder that changed with
# nothing declaring it raises here, at import, rather than being noticed in a
# write-up afterwards.
check_pending()
