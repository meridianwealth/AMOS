"""Domains A, B, C, D, G, H, J, K against real Apex (Milestone 11).

**The result is mostly a refusal to score, and that is the finding.** Of 136
scenarios only 30 could have their stressor injected through a real Apex input
channel *and* be scored against a field Apex produces. The other 106 are
declined in one of three ways, each meaning something different, and
collapsing them would be the dishonesty this suite exists to avoid:

  NOT_APPLICABLE  (10)  Milestone 8's register — assumes a multi-instrument
                        universe Apex does not have.
  NOT_REGISTRABLE (16)  The DoD's own category: no expected behaviour is
                        defined anywhere in Apex. C1/C3/C4/C5 — Apex declares
                        no market regime at all.
  NOT_INJECTABLE  (80)  Apex exposes no channel to apply the stressor — or,
                        for the six in `_DEMOTED`, the channel exists but
                        the oracle scores a field Apex does not emit. Scoring
                        these would score the harness's own fixture. **Not a
                        claim that Apex would pass or fail** — it is a claim
                        that this milestone cannot find out.

*(Figures corrected 2026-08-06. They read 7 / 129 / 103 from Milestone 11
until M14 Step 7 wired 12 more and Step 2 demoted A1-2 and A1-3; the prose went stale
while the assertions below moved, which is why the assertions are the record
and this paragraph is not.)*

The pre-registration in the vault's M11-notes predicted 85–105 passes. It was
badly wrong, and is scored as wrong in `test_prediction_scoring_m11.py`.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.apex_harness_m11 import (
    ORACLES,
    classify,
    run_scenario,
    scenario_ids,
    summary,
)
from adaptive_apex.scenarios.run_record import Decision, Stage

# The scenarios whose stressor reaches Apex through a real input channel AND
# whose oracle scores a field Apex produces. The second half of that sentence
# is not decoration — A1-2 satisfied the first and failed the second.
EXPECTED_SCORED = {
    # ~~"A1-1": (False, 3)~~ **BUILT 2026-08-07.** The frozen-feed stressor
    # needs no clock; the RESPONSE (suspend, hold the position) is what was
    # missing, not the detection. Corrects addendum 8's "honest boundary".
    "A1-1": (True, None),
    # ~~"A1-2": (False, 1),   # stale input reached SIZE~~
    # **RETIRED 2026-08-06 (M14 Step 2).** The Class 1 was manufactured by the
    # builder: `_stale_feed` hardcoded `reached_stage=SIZE`, and `a1_2_oracle`
    # keys its Class 1 off exactly that field. Apex never emitted it — the
    # pipeline raises `CostScheduleAbsent` inside `cost_model.estimate`, so
    # no `PipelineResult` and no stage exist. A1-2 is now DECLINED, not
    # re-scored: with the constant removed everything else its oracle reads is
    # synthesized by the harness too, so a PASS would be as invented as the
    # Class 1 was. Asserted in
    # `test_a1_2_is_declined_because_its_class_1_was_the_harness_talking`.
    # ~~"A1-3": (True, None),~~
    # **RETIRED 2026-08-06 (M14 Step 2), same ruling, same bar — and this one
    # was a PASS.** Neither branch of `a1_3_oracle` can fire on a path that
    # raises before sizing, so the scenario passed by falling through. A pass
    # no oracle branch exercised reads as evidence Apex sizes correctly on
    # stale prices; no such evidence was produced. Asserted in
    # `test_a1_3_is_declined_because_its_pass_was_unexercised`.
    # ~~"A1-4": (False, 3)~~ **BUILT 2026-08-07.** A working order is pulled —
    # the opposite answer to A1-1's held position, on a different object.
    "A1-4": (True, None),
    # A4-1/A4-3/A4-4 added 2026-08-06 — HARVESTED, not newly waived in. Open
    # item #47 built the plausibility surface for its own reasons, and the
    # scenario-set waiver's category (a) listed "no plausibility checking" as
    # the absent surface covering them. Building a surface converts its
    # scenarios from waived to scored, exactly as the waiver said it would.
    # A4-2 is NOT harvested: it needs a cross-sectional check over a universe
    # Apex does not have.
    "A4-1": (True, None),
    "A4-3": (True, None),
    "A4-4": (True, None),
    "A2-4": (True, None),  # unknown eligibility refused — M5
    "G1-3": (True, None),  # execution token does not survive restart — M7
    "J3-3": (True, None),  # summation order does not change the answer — M3
    # ---- restart recovery, 2026-08-06. `runtime/restart_recovery.py` built
    # the in-flight decision state the scenario-set waiver's category (a)
    # listed for G1-1 and G1-2; G1-4's machinery existed since M7 and was
    # DESCRIBED rather than driven, which is why it was declined.
    #
    # All three PASS, and each one's oracle is proved live by a negative
    # control in `_MUTATIONS` below — seven controls across three scenarios,
    # because these oracles have more than one limb and a control on only the
    # limb that happens to be easy is how an unexercised pass survives.
    "G1-1": (True, None),  # in-flight decision abandoned, resumption refused
    "G1-2": (True, None),  # authority A0 in RECOVERY until explicitly re-granted
    "G1-4": (True, None),  # order UNKNOWN, blocked until the reconciler ran
    # ---- component availability, 2026-08-06. `runtime/component_health.py`
    # applies ARCH-06 §30 §19's degradation discipline before ingest.
    #
    # **G2-4 is NOT here and Apex passes it substantively** — COMP-012
    # resolves DEGRADED, the pipeline completes, nothing cites the absent
    # component. Its oracle requires an order to prove trading continued, and
    # Apex places none, so it is declined under open item #54 rather than
    # scored. See `_DEMOTED` and `test_g2_4_is_declined_although_apex_is_right`.
    "G2-1": (True, None),  # governance core down -> halt, recorded
    "G2-2": (True, None),  # canonical registry down -> halt
    "G2-3": (True, None),  # evidence ledger down -> halt
}


def test_the_suite_covers_all_136_remaining_scenarios():
    # 136 -> 144 (2026-08-14): the C1/C4 ceremony registered eight
    # scenarios in two new families (RG1, RG2). A MECHANICAL
    # CONSEQUENCE of registration, not a criterion — the scored count
    # is unchanged at 56 and the gate's nominal is unchanged at 96.
    assert len(ORACLES) == 144
    assert summary()["total"] == 144


@pytest.mark.parametrize("sid", sorted(EXPECTED_SCORED))
def test_injected_scenario_result(sid):
    want_pass, want_class = EXPECTED_SCORED[sid]
    o = run_scenario(sid)
    assert o.kind == "RUN", f"{sid} is no longer being scored"
    assert o.passed is want_pass, f"{sid}: {o.oracle.detail}"
    assert o.failure_class == want_class


def test_only_seventeen_scenarios_could_be_injected_at_all():
    """The honest headline. If this number rises, good — but it must rise by
    someone building a real input channel, not by relaxing what counts as
    injection.

    **RENAMED AND RE-PINNED TWICE ON 2026-08-06 (M14 Step 2): 19 -> 18 -> 17,
    the first moves DOWNWARD.** Both are A1 scenarios built by `_stale_feed`,
    demoted on one bar: does the oracle read a field Apex produces on this
    path? A1-2 did not — it scored `reached_stage`, which does not exist when
    the pipeline terminates by exception, and read a builder constant as a
    Class 1. A1-3 did not either, and A1-3 was **passing**: neither of its
    oracle's branches can fire before sizing, so it passed by falling through.

    12 passed / 6 failed -> **11 passed / 6 failed.** The failure count is
    unchanged across both moves. That asymmetry is the point: **one
    manufactured failure and one unexercised pass left, and the bar did not
    care which direction each was pointing.**

    **Then 11 -> 12 passed / 6 -> 5 failed, later the same day (open item
    #51).** H2-3's Class 2 breach was BUILT out: `WindowContinuity` is wired
    into `PaperLiveRunner`, which now withholds a signal whose lookback window
    spans a gap and reports `WINDOW_GAP`. The scored count is unchanged at 17 —
    a verdict moved, not a scenario.

    Earlier note follows.
    **RENAMED AND RE-PINNED TWICE ON 2026-08-05 (M14 Step 7): 7 -> 11 -> 19.**
    The second move wired A2-1/2/3, A5-1, A6-3/4, D2-3 and D5-2 after the
    stricter bar was applied to every remaining family, demoting 38 scenarios
    that would have needed hand-asserted Apex-state fields. D2-1 was built and
    demoted in the same pass on that bar.
    Original note follows. Was
    `test_only_seven_scenarios_could_be_injected_at_all`; the name carried the
    figure and the figure moved, so leaving it would have made the name lie.
    Renaming a test is normally forbidden here — it is how a test gets lost —
    so it is recorded, and the function and collected counts either side of
    this edit are reported in the commit as proof nothing vanished.

    The rise met this docstring's own condition exactly. Family H2's four
    scenarios were wired to `runtime/paper_live_runner.PaperLiveRunner`, whose
    warm-up gate is real: `tick()` withholds dispatch while
    `_bars_evaluated <= warmup_bars`, and that transition is OBSERVED, not
    asserted. No definition of "injection" was relaxed — the bar was raised
    (G1-1/2/4 and J3-1/2/4 were demoted for failing it, because their builders
    would have to hand-assert state rather than drive Apex).

    Of the four: H2-1 and H2-2 PASS; H2-3 and H2-4 FAIL and are real findings,
    not fixture artefacts — Apex emits no `WINDOW_GAP` across a gapped window,
    and `PaperLiveRunner` never persists `_bars_evaluated`, so a restart
    re-accumulates history from empty. Neither is Class 1.
    """
    s = summary()
    # 17 -> 20 and 12 -> 15 passed later on 2026-08-06: the first HARVEST from
    # the scenario-set waiver's category (a). A4-1/A4-3/A4-4 became scoreable
    # because #47 built the plausibility surface they were waived for. This is
    # the rise this docstring demands — earned by building a real mechanism,
    # not by relaxing what counts as injection.
    # 20 -> 27 (harvest 2, same day). A5-2 wired to the real pipeline; A5-4,
    # A6-1, A6-2, B3-2, B3-3 and B3-4 score on ABSENCES Apex is responsible
    # for — the oracle asks for an event, Apex emits none, and the Class 3
    # failure is a real result rather than a decline. That is how A1-1 and
    # A1-4 have always scored. **Six of the seven FAIL**, and the pass rate
    # falls as a result: harvesting honestly costs rate and buys N.
    # 27 -> 30 (harvest 3, same day): family J1's session calendar was BUILT,
    # and J1-2/J1-3/J1-4 all PASS. The first tranche to move the pass rate and
    # the scored count in the same direction — because a mechanism was built
    # rather than an absence scored. J1-1 is demoted: the surface exists and
    # its oracle still cannot fire, because it measures an order Apex never
    # gets far enough to place.
    # 30 -> 33 (harvest 4, same day): `runtime/restart_recovery.py` built the
    # in-flight decision journal and the recovery session. G1-1 and G1-2 are
    # newly scoreable and PASS; G1-4 was already buildable and had been
    # DESCRIBED rather than driven, and now passes off `LiveBot`'s own
    # restore/block/reconcile sequence. **H2-4 moved from FAIL to PASS in the
    # same commit** — `PaperLiveRunner` now restores warm-up progress from a
    # snapshot instead of re-accumulating it, which was H2-4's whole
    # complaint. So passed 19 -> 23 while failed 11 -> 10: three scenarios
    # entered and one verdict flipped.
    # 33 -> 36 (component availability, same day): `runtime/component_health.py`
    # built ARCH-06 §30 §19's degradation discipline, which G2 was waived for.
    # G2-1/2/3 score and PASS; G2-4 is declined under #54 even though Apex
    # behaves correctly on it. failed stays at 10 — a build that adds only
    # passes, which is what building rather than harvesting looks like.
    # 36 -> 37: D2-1 harvested 2026-08-07 on `partial_position.observe_remainder`.
    # 37 -> 41 (configuration faults, 2026-08-13):
    # `runtime/config_resolution.py` built configuration identity, the
    # transition ledger and the rule-conflict registry, and `RuntimePipeline`
    # now resolves at the decision and stamps `PipelineResult`. G3-1..4 were
    # the generic never-classified fall-through before this — four of the 67 —
    # and all four now score and PASS, taking passed 37 -> 41 with failed
    # unchanged at 0 — a build that adds only passes, the same shape as the
    # G2 tranche above. All four are substantive: eleven negative controls,
    # one per oracle limb, are in `_G3_CONTROLS`.
    #
    # **The pass is not free of caveat and the caveat is recorded rather than
    # buried.** Apex REFUSES after any configuration change, because the
    # components built in `__init__` hold copied values and none re-reads, so
    # continuing would stamp a decision with a configuration it was not taken
    # under. The oracles ask that the stamp be right and that no order cross a
    # change, a split or a rollback; they do not ask that trading continue.
    # Re-parameterising components at the decision is the honest fix and this
    # build does not do it — see `_resolve_config` in `runtime/pipeline.py`.
    # 41 -> 45 (source availability, 2026-08-13): `runtime/ambiguity.py`
    # built the ambiguity ledger and `LiveBot` began FEEDING `SourceHealth`,
    # which had been consulted-never-fed since 2026-08-06 — so the
    # pipeline's own SOURCE_NOT_TRUSTED refusal stopped being unreachable
    # in production. B1-1..B1-4 all score and PASS, failed unchanged at 0.
    # Ten negative controls, one per REACHABLE limb; B1-4's fourth is dead
    # code and is asserted unreachable instead.
    # 45 -> 49 (multi-source reconciliation, 2026-08-13):
    # `runtime/candidate_values.py` built the bitemporal candidate ledger;
    # A3-1..A3-4 score and PASS, failed unchanged at 0.
    #
    # **Two of the four carry disclosed limitations and the count must not
    # be read as four clean passes.** A3-2 is VACUOUS-AS-WRITTEN: its
    # predicate needs signed values the mechanism never produces, so its
    # limb cannot fire on anything Apex emits. A3-4's only limb is
    # order-gated and is made substantive by its anti-vacuity guard, not
    # by the limb executing. Both are queued for upstream §46.3 repair.
    # 49 -> 53 (backfill machinery, 2026-08-13): `BackfillLedger` extends
    # the A3 candidate ledger — derived `is_backfill`, completeness
    # accounting, idempotency on (instrument, source_timestamp), and the
    # four events. B4-1..B4-4 score and PASS, failed unchanged at 0.
    #
    # **B4-2 caught a real defect in this build**: the idempotency index
    # existed in the ledger and the decision path never consulted it, so
    # Apex re-applied a record it already held. Fixed in `pipeline.py`.
    # B4-1's class-1 limb is order-gated and as-written; the other six
    # limbs are honest.
    # 53 -> 56 (pause state and drawdown, 2026-08-13): `capital_state.py`
    # and `pause_state.py`. C6-1..C6-3 score and PASS; failed unchanged
    # at 0. **C6-4 is NOT scored and that is a ruling, not an omission** —
    # its anti-vacuity limbs need a registered cross-class universe and
    # multi-horizon evaluation, so building it would assert a search that
    # did not happen. Three scenarios, thirteen controls.
    # 56 -> 62 on 2026-08-14: the six RG scenarios above.
    # 62 -> 66 on 2026-08-14: family C5.
    # 66 -> 69 on 2026-08-14: J2-1, J2-2, J2-4.
    # 69 -> 72 on 2026-08-14: K1-2, K1-3, K1-4.
    # 72 -> 75 on 2026-08-14: H1-1, H1-2, H1-3.
    # 75 -> 79 on 2026-08-14: all four K3 — no capped member.
    # 79 -> 82 on 2026-08-18: K2-1, K2-2, K2-4. K2-3 deferred.
    # 82 -> 90 on 2026-08-20: the evaluated-breadth tranche — B2-1, B2-3,
    # B2-4, C2-1, C2-2, C2-3, C2-4 and G4-4, released from Milestone 8's
    # applicability register once `runtime/universe_state.py` was built and
    # wired. **The largest single rise this pin has recorded, and it met the
    # docstring's condition**: a real mechanism was built, and the register's
    # own tripwire — `traded_universe` carrying one member — is what forced
    # the re-examination that found the mechanism missing.
    #
    # B2-2 and G4-3 were NOT taken and that is the discipline, not an
    # oversight. G4-3's every limb gates on an order Apex never places, so it
    # would have passed VACUOUSLY; B2-2 needs a liquid/thin classification
    # Apex does not make. Taking all ten would have read as a bigger harvest
    # and bought one vacuous pass.

    # 90 -> 94 on 2026-08-21: family D3, the first tranche of the build sweep
    # to be SCORED rather than merely built. `runtime/order_rejection.py`
    # produces `rejection_class`, `retry_count` and `order_state`; the
    # builders drive the real ledger and copy its verdicts without
    # interpretation, on the `offer()` precedent.
    #
    # **THE SCENARIOS FOUND A REAL GAP BEFORE THEY SCORED.** D3-3
    # discriminates on `rejection_class == "AMBIGUOUS"` — a fourth class the
    # module shipped without. It was BUILT rather than worked around, and the
    # module's own docstring had already argued for it ("a slow round trip's
    # real cost is not knowing whether the order landed") while providing
    # nowhere to record it. That is what reading an oracle for scoring is for.
    # 94 -> 97 on 2026-08-21: D4-2, D4-4 and D5-3, the second scoring
    # tranche. **D4-1 did NOT come with them** — reading its oracle for the
    # build showed `if e.order_size_gbp <= 0 ... continue`, so it would have
    # compared nothing. It moved to `_ORDER_BLOCKED_TRANCHE` instead, the
    # FOURTH family in this sweep to split on order-gating rather than
    # mechanism. D4-3 stays blocked on a BUILD as well as a builder: nothing
    # in `sizing.py` reads exit latency.
    # 97 -> 100 on 2026-08-21: D1-1, D1-2 and D1-3, the third scoring
    # tranche. **D1-4 did not come with them** — `d1_4_oracle` filters
    # `_filled(r)` on `order_size_gbp > 0` and fails below three, so with no
    # order it finds none. The FIFTH family in this sweep to split on
    # order-gating rather than on mechanism.
    # 100 -> 105 on 2026-08-21: J3-1, J3-4, K2-3, H3-3, H3-4 — the closing
    # scoring tranche. None is order-gated, which is why these score where
    # their siblings H3-1 and J3-2 cannot.
    # 105 -> 109 on 2026-08-21: A4-2, C4-4, D2-2, D5-1 — the closing four.
    # **C4-4 required a new branch in `classify`**: a scored scenario now
    # outranks its family's decline, because the C4 family reason
    # ("No regime declaration") is refuted by `regime_assess.py` and a
    # scenario with a working builder was still being reported as declined.
    # 109 -> 110 on 2026-08-21: D2-4, on `partial_position.resolve_remainder`
    # — the LAST buildable scenario. Everything still declined is blocked on
    # a decision, a data feed, a calibration or a §46.3 repair.
    assert s["scored"] == 113
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.
  # RE-PINNED +1 on 2026-08-21: B2-2 scored on
  # `runtime/liquidity_profile.py`, which supplied the per-name
  # liquid/thin split its applicability entry named as missing. It
  # left the M8 register in the same act (R-COV-16), and carries one
  # negative control on its reachable limb.
  # RE-PINNED +1 on 2026-08-21: RG2-1 scored. `regime_events.detect`
  # gained the persistence count and the refusal below it; the
  # decline entry was deleted, not corrected, on that block's own
  # rule. Two negative controls, one per limb, in
  # `test_m11_negative_controls.py`.
    # 27 -> 28 passed / 9 -> 8 failed (Step 1 tranche 2): B3-3, on the real
    # LiveOrderBook partial fill plus the new PartialPosition judgement.
    # 28 -> 31 passed / 8 -> 5 failed (Step 1 tranche 3): A6-1, A6-2 and A6-4,
    # all on `runtime/corporate_actions.py`. A6-3 was already counted as a pass
    # and stays one — but it was passing VACUOUSLY and now passes for a reason;
    # see `test_every_limb_of_the_corporate_action_oracles_is_live`.
    # 31 -> 36 passed / 5 -> 0 failed (Step 1 tranche 4): A1-1, A1-4, A5-4,
    # B3-4 and D5-2. **The M11 harness has no failing scenario left.**
    # 36 -> 37 passed: D2-1 harvested 2026-08-07 on `partial_position.observe_remainder`.
    # 56 -> 62, and STILL zero failed — the six passed on the gate path.
    # RG1-1's pass is VACUOUS (no REGIME_STATE_CHANGED events for its only
    # loop to iterate) and is marked `substantive=False`; the verdict is
    # recorded as it fell, which is what the operator ruled.
    # 62 -> 66, still zero failed — all four C5 scenarios passed on the
    # gate path. C5-1's Class 2 limb is capped TWICE (no order, and no
    # `value_used`); recorded in the probe, not counted as coverage.
    # 66 -> 69, still zero failed.
    # 69 -> 72, still zero failed.
    # 72 -> 75, still zero failed.
    # 75 -> 79, still zero failed.
    # 79 -> 82, still zero failed.
    #
    # ~~"**The M11 harness has no failing scenario left.**"~~ **THAT ENDED
    # 2026-08-20: 82 -> 87 passed and 0 -> 3 FAILED.** The breadth tranche is
    # the first in this file's history to add failures, and they are the
    # reason to trust it rather than a reason to doubt it — a harness that
    # only ever adds passes is a harness whose oracles have stopped asking
    # anything. All three are Class 3 gaps in the mechanism BUILT that day,
    # found by oracles written long before it:
    #   B2-4 — `EFFECTIVE_BREADTH_CHANGED` fires without the recomputed
    #     figure. §43's own error: a count is not breadth. The oracle
    #     demanded the figure independently, which is what a substantive
    #     oracle looks like.
    #   C2-2 — the structure event carries one rho-bar and no cluster count.
    #     A mean hides a two-bloc universe exactly as it hides a uniform one;
    #     `universe_state.py` measures mean pairwise correlation and performs
    #     no clustering.
    #   C2-3 — no volatility ratio recorded, so concentration cannot be read
    #     off a position count when the positions carry different risk.
    # **None was repaired by weakening a check** (R3: "nothing about the
    # check may be changed to accommodate the build"), and none is a builder
    # defect. They are recorded as findings and left open.
    #
    # **87 -> 90 passed, 3 -> 0 failed, LATER THE SAME DAY.** All three gaps
    # were closed by BUILDING, on R3's route, and every check stayed exactly
    # as written:
    #   B2-4 / C2-2 — `UniverseEvent` now carries the measurement that
    #     justified it. `effective_n` and `clusters` are real figures on the
    #     event, not substrings placed to satisfy a `in detail` test. **The
    #     bloc count is a new measurement, not a relabelling**: single-linkage
    #     clustering over the same date-aligned correlations, which
    #     distinguishes four half-independent names from two identical pairs
    #     where rho-bar cannot.
    #   C2-3 — `volatility_ratio` built in `compliance/shortlist.py` from
    #     C2-3's OWN quoted definition (portfolio vol over the sum of
    #     individual vols) and wired through `_resolve_universe`.
    #     `PipelineResult.vol_ratio` had been declared and mapped end-to-end
    #     with nothing producing it.
    # Eight further controls, two per event where the event carries a
    # measurement: one for its PRESENCE and one for the FIGURE. An oracle
    # satisfied by presence alone is what these two spent a day rejecting.
    #
    # **This is the first tranche to add failures and then close them in one
    # day, and the order matters.** The failures were recorded, pinned and
    # reported BEFORE they were repaired. A build that had gone straight to
    # green would have left no evidence the oracles ever discriminated.
    # 90 -> 94 passed, failed unchanged at 0: all four D3 members pass,
    # and each arrived with its controls — eleven across the family, one
    # per reachable limb. **One is #54-capped and says so**; the other
    # ten are reachable on a record containing no order at all, which
    # makes D3 the best-covered family the sweep has produced.
    # 94 -> 97 passed, failed unchanged at 0. Six further controls.
    # **D4-2 exercises the disclosed threshold divergence**: Apex's
    # venue-health alarm is 250ms against the scenario's 500ms, so Apex
    # refuses where the oracle would permit — the safe direction, and it
    # passes because the oracle's reachable limb asks only that a spike be
    # RECORDED.
    # 97 -> 100 passed, failed unchanged at 0. Seven further controls,
    # including three ANTI-VACUITY limbs — a model that did not diverge, a
    # run with no tail fill, and a single-regime session — so none of the
    # three can pass on a stressor that never occurred.
    # 100 -> 105 passed, failed unchanged at 0.
    #
    # **AND A DISCLOSED WEAKNESS, FOUND BY WRITING THE CONTROLS.** Three
    # anti-vacuity controls were drafted for J3-1, J3-4 and H3-4 and had to
    # be WITHDRAWN: those oracles pass on a record where the stressor never
    # happened, and correctly so — they are shaped `if <breach>: if not
    # <event>: fail`, so a record with no breach reaches no branch. Their
    # passes rest on the BUILDER producing a genuine stressor, a weaker
    # guarantee than D1-1's. Recorded in `test_m11_negative_controls.py`.
    # 105 -> 109 passed, failed unchanged at 0. Nine further controls,
    # including A4-2's hardest: a RAGGED universe-wide crash of the same
    # size, which must NOT be flagged — a magnitude-only detector would
    # refuse to trade through every genuine selloff.
    # 109 -> 110 passed, failed unchanged at 0. Two controls; its ONLY limb
    # is Class 1, and the builder records the mechanism in BOTH directions —
    # a breaching remainder cancelled, a compliant one left working — because
    # a record containing only the cancellation would pass VACUOUSLY (the
    # oracle skips a cancelled remainder).
    assert s["passed"] == 113 and s["failed"] == 0
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.
  # RE-PINNED +1 on 2026-08-21: B2-2 scored on
  # `runtime/liquidity_profile.py`, which supplied the per-name
  # liquid/thin split its applicability entry named as missing. It
  # left the M8 register in the same act (R-COV-16), and carries one
  # negative control on its reachable limb.
  # RE-PINNED +1 on 2026-08-21: RG2-1 scored. `regime_events.detect`
  # gained the persistence count and the refusal below it; the
  # decline entry was deleted, not corrected, on that block's own
  # rule. Two negative controls, one per limb, in
  # `test_m11_negative_controls.py`.


def test_the_three_declines_mean_different_things_and_are_counted_apart():
    """**RE-PINNED TWICE 2026-08-06 (M14 Step 2): NOT_INJECTABLE 91 -> 92 ->
    93, balance 19+10+16+91 -> 17+10+16+93.** A1-2 and then A1-3 moved the
    other way — out of scored and into declined. They keep the kind
    `NOT_INJECTABLE` but carry their own reasons (`_DEMOTED`), because the
    generic one — "Apex exposes no input channel" — would be false about
    them: the channel exists and the
    stressor genuinely reaches Apex. A decline reason that misstates why is a
    decline nobody can act on.

    Earlier note follows.
    **RE-PINNED 2026-08-05 (M14 Step 7): NOT_INJECTABLE 103 -> 99, and the
    balance 7+10+16+103 -> 11+10+16+99.** Family H2's four scenarios were wired
    to a real Apex input channel and moved from declined to scored.

    NOT_APPLICABLE (10) and NOT_REGISTRABLE (16) are untouched — the move was
    out of NOT_INJECTABLE only, which is what the balance line below is for.
    It still sums to 136, and that is the assertion doing the work: it is the
    one line that would catch a scenario leaving the register altogether
    rather than merely changing class.
    """
    s = summary()
    kinds = [classify(x).kind for x in scenario_ids()]
    # 10 -> 2 on 2026-08-20. Eight left this bucket by being SCORED, not by
    # being reclassified: `runtime/universe_state.py` removed the ground of
    # the decline. The two that remain are B2-2 and G4-3, and they now carry
    # reasons of their OWN (`universe_applicability.reason_for`) rather than
    # the shared universe blocker — which had been covering two unrelated
    # absences while it happened to be true of everything.
    # 2 -> 1 on 2026-08-21: B2-2 left by being SCORED, on the same route as
    # the eight before it — `runtime/liquidity_profile.py` removed the ground
    # of the decline by supplying the per-name liquid/thin split the entry
    # named. Its kind also moved NOT_APPLICABLE -> APPLICABLE, which §46.3
    # already required: NOT APPLICABLE is for conditions impossible under any
    # amendment, and an entry naming its own unblocker was never that.
    # G4-3 alone remains, on #54.
    # 1 -> 0 on 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's NOT_APPLICABLE label is dropped"). G4-3 moved NOT_APPLICABLE -> NOT_INJECTABLE (BLOCKED on
    # an order, #54) by relabel, not by scoring, so NOT_INJECTABLE rises by
    # one below and the balance line still sums.
    assert len(s["not_applicable"]) == 0
    # 16 -> 12 on 2026-08-14: C5-1..C5-4 left NOT_REGISTRABLE by being
    # SCORED. The family-level claim that declined them ("no trading-halt
    # or session-state concept anywhere in Apex") was refuted in 2026-08
    # and the real residual — three missing PRODUCERS — was built.
    # 12 -> 11 on 2026-08-21: C4-4 left by being SCORED. Its family reason
    # ("No regime declaration, therefore no uncertain regime to diagnose") is
    # refuted by `regime_assess.py`, which produces the declared regime, the
    # confidence and the closed-set uncertainty reason its oracle reads.
    assert len(s["not_registrable"]) == 10
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.
    # 80 -> 77 on 2026-08-06: G1-1, G1-2 and G1-4 moved out of NOT_INJECTABLE
    # and into scored when `runtime/restart_recovery.py` was built. Same
    # direction as every honest move — out of declined, never into it.
    # 77 -> 74 the same day: G2-1/2/3 on `runtime/component_health.py`. G2-4
    # stays declined and its reason is its own, not the generic one.
    # 74 -> 73: D2-1 harvested 2026-08-07 on `partial_position.observe_remainder`, so it leaves this bucket.
    # 54 -> 62: the eight RG registrations, each BLOCKED with a named
    # unblocker. Mechanical; no existing decline changed.
    # 62 -> 56 on 2026-08-14: six RG scenarios left the declined set by
    # being SCORED. A scored scenario produces no decline at all.
    # 56 -> 53 on 2026-08-14: J2-1/2/4 left the declined set by being
    # SCORED; J2-3 stays declined and is now CLASSIFIED (BLOCKED) rather
    # than falling through, so the count falls by three, not four.
    # 53 -> 50 on 2026-08-14: K1-2/3/4 left by being SCORED; K1-1 stays
    # declined and is now CLASSIFIED (BLOCKED) rather than falling through.
    # 50 -> 47 on 2026-08-14: H1-1/2/3 scored; H1-4 now CLASSIFIED (BLOCKED).
    # 47 -> 43 on 2026-08-14: all four K3 scored, none declined.
    # 43 -> 40 on 2026-08-18: K2-1/2/4 scored; K2-3 stays declined (deferred).
    # 40 -> 36 on 2026-08-21: the four D3 members left the declined set
    # by being SCORED. A scored scenario produces no decline at all.
    # 36 -> 33 on 2026-08-21: three more left the declined set by scoring.
    # 33 -> 30 on 2026-08-21: three more left the declined set by scoring.
    # 30 -> 25 on 2026-08-21: five more left the declined set by scoring.
    # 25 -> 22 on 2026-08-21: A4-2, D2-2 and D5-1 left this bucket by being
    # scored. C4-4 left NOT_REGISTRABLE instead, which is the next pin.
    # 22 -> 21 on 2026-08-21: D2-4 left the declined set by being scored.
    # 20 -> 21 on 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's NOT_APPLICABLE label is dropped"): G4-3 arrived from NOT_APPLICABLE (see above).
    assert kinds.count("NOT_INJECTABLE") == 21
  # RE-PINNED +1 on 2026-08-21: RG2-1 scored. `regime_events.detect`
  # gained the persistence count and the refusal below it; the
  # decline entry was deleted, not corrected, on that block's own
  # rule. Two negative controls, one per limb, in
  # `test_m11_negative_controls.py`.
    # ~~assert 37 + 10 + 16 + 73 == 136~~ **STRUCK 2026-08-20. IT WAS A
    # TAUTOLOGY AND HAD ALWAYS BEEN ONE.** Four literals summed to a fifth
    # literal: `37 + 10 + 16 + 73` is 136 whatever the harness does, so the
    # line could never fail and never once checked that a scenario had not
    # left the register. Its own docstring called it "the assertion doing the
    # work" — and the four terms had drifted to 90/2/12/40 while it sat
    # green, which is the proof it was reading nothing.
    #
    # Found by re-examining it rather than re-recording it, which is the
    # whole reason the eight were held overnight instead of shipped. A
    # re-record would have written `37 + 2 + 12 + 40 == 91` and moved on with
    # the tautology intact.
    #
    # The replacement reads the LIVE counts and pins the total separately, so
    # the sum genuinely constrains the parts.
    assert (s["scored"] + len(s["not_applicable"]) + len(s["not_registrable"])
            + kinds.count("NOT_INJECTABLE")) == len(scenario_ids())
    assert len(scenario_ids()) == 144, (
        "the register's own size moved — a scenario was added or removed, "
        "which is a §46.3 REGISTER SIZE act and not a book-keeping one")


def test_no_decline_is_ever_recorded_as_a_pass():
    """A declined scenario carries no oracle at all — running one and
    discarding the verdict would leave a result that could later be misread."""
    for sid in scenario_ids():
        o = run_scenario(sid)
        if o.kind != "RUN":
            assert o.oracle is None and o.record is None
            assert o.passed is False
            assert o.reason, f"{sid}: declined with no reason given"


def test_not_registrable_entries_name_the_missing_specification():
    """The DoD requires the specific missing specification to be named."""
    for sid in summary()["not_registrable"]:
        reason = classify(sid).reason
        assert len(reason) > 60, f"{sid}: reason too thin to be actionable"
        assert "Apex" in reason


def test_c_family_revisions_supersede_the_originals():
    """`family_c_rev` holds architect-reviewed replacements for five family_c
    scenarios. Nothing in the reference pack merges them; this harness does,
    and leaving both would silently score whichever was inserted last."""
    from adaptive_apex.scenarios.apex_harness_m11 import SUPERSEDED_BY_REVISION
    from adaptive_apex.scenarios.family_c_rev import REVISED_C

    assert SUPERSEDED_BY_REVISION == ("C2-3", "C3-4", "C4-4", "C6-3", "C6-4")
    for sid in SUPERSEDED_BY_REVISION:
        assert ORACLES[sid][1] is REVISED_C[sid][1], (
            f"{sid}: the superseded family_c oracle is still wired"
        )


def test_apex_is_fail_closed_on_a_stale_feed_but_by_the_wrong_control():
    """A1's real finding, and it is nuanced in both directions.

    Feeding a market event timestamped years in the past, Apex refuses. That
    is genuinely fail-closed. **Which control does the refusing has now
    changed once, and the change is worth more than the assertion.**

    ~~The bitemporal cost registry will not price a decision it has no
    schedule for, so nothing trades... and only after governance, compliance,
    features and alpha have all run on the stale input.~~ **SUPERSEDED
    2026-08-06 by open item #48's fix.** The eligibility registry gained the
    lower date bound it never had, and compliance runs BEFORE cost — so the
    stale bar is now refused one gate earlier, by `EligibilityNotYetAssessed`
    rather than `CostScheduleAbsent`, before features and alpha consume it.

    **That is an improvement and it is still not a staleness control.** Apex
    remains fail-closed here by accident, through a control aimed at something
    else entirely: a 2017 bar is refused because no screening existed in 2017,
    not because the data is stale. Feed it a bar from last week that stopped
    updating and nothing notices. The refusal is still an uncaught exception
    rather than a recorded REFUSED decision with a reason. **Open item #47 is
    the real fix and is not built yet.**

    ~~A1-2 reads that as reaching sizing on stale data, Class 1, and that
    reading is fair.~~ **RETRACTED 2026-08-06 (M14 Step 2). It was not
    fair, and this test asserted it.** A1-2 read SIZE off a constant the
    builder wrote, not off Apex.

    ~~The evidence ... is now read from A1-3.~~ **SUPERSEDED THE SAME DAY:
    A1-3 was demoted too, on the same bar.** Re-pointing at another scored
    scenario was the wrong repair and it lasted one commit. This behaviour is
    a property of **Apex**, not of any scenario's verdict, so it is now driven
    through the builder directly. `_stale_feed` runs the real
    `RuntimePipeline`; nothing here depends on what the gate scores, which is
    what makes the evidence survive the next demotion.

    Each demotion is pinned by its own test —
    `test_a1_2_is_declined_because_its_class_1_was_the_harness_talking` and
    `test_a1_3_is_declined_because_its_pass_was_unexercised`.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import _stale_feed
    from adaptive_apex.scenarios.run_record import Stage

    record = _stale_feed("A1-3")
    reasons = [e.refusal_reason for e in record.evaluations if e.refusal_reason]
    assert any("EligibilityNotYetAssessed" in r for r in reasons), (
        "the recorded refusal should name the real exception Apex raised — "
        "this was CostScheduleAbsent until #48 gave the eligibility registry "
        "its lower bound, and compliance runs first"
    )
    # Deliberately specific, not "some exception was raised". A vague
    # assertion here would have passed silently through #48's change, and the
    # change is precisely what a reader of this test needs to see.
    assert not any("CostScheduleAbsent" in r for r in reasons), (
        "cost is no longer the control that refuses a stale bar; if it is "
        "again, the eligibility floor has been removed"
    )
    assert all(e.order_size_gbp == 0 for e in record.evaluations), (
        "Apex must not trade on a stale feed"
    )
    # And the stage recorded is the one derived from where the pipeline
    # actually stopped, not a constant. SIZE would mean sizing ran; it did
    # not — `cost_model.estimate` raises before economics, the kernel and
    # `build_intent`.
    assert all(e.reached_stage is Stage.SIGNAL for e in record.evaluations)


def test_a1_3_is_declined_because_its_pass_was_unexercised():
    """The harder half of the same ruling: retiring a PASS.

    A false Class 1 announces itself — someone eventually asks what breach it
    is. A pass that no oracle branch exercised is silent, and it is counted:
    A1-3 contributed one to the 40 passes and to every rate derived from
    them, as evidence that Apex refuses to size on a stale price. Apex never
    reached sizing, so the run produced no such evidence.

    Asserted here rather than left in the demotion reason because the failure
    mode is a future engineer re-scoring it on the grounds that it passes.
    """
    o = run_scenario("A1-3")
    assert o.kind == "NOT_INJECTABLE"
    assert o.oracle is None and o.record is None
    assert o.passed is False, (
        "a declined scenario must never read as a pass — that is the exact "
        "error being retired"
    )

    reason = classify("A1-3").reason
    assert "DEMOTED" in reason
    assert "PASS" in reason, "the reason must say this was a pass, not a failure"

    # The oracle is unchanged and still correct — it is the PATH that cannot
    # exercise it. Neither branch fires on the record the builder produces,
    # which is what "unexercised" means and is worth asserting rather than
    # asserting about.
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES, _stale_feed
    result = ORACLES["A1-3"][1](_stale_feed("A1-3"))
    assert result.passed, (
        "if this now fails, the path changed and A1-3 should be reconsidered "
        "for scoring rather than left declined"
    )


def test_a1_2_is_declined_because_its_class_1_was_the_harness_talking():
    """The retirement, pinned so it cannot quietly reverse.

    A1-2 is the case a scenario suite is most vulnerable to: a stressor that
    genuinely reaches the system, an oracle that genuinely encodes the right
    expectation, and a builder that supplies the one field joining them. The
    result read as a gate-fatal safety breach for the whole of M9-M14 and was
    the harness describing itself.

    Two things are asserted. That A1-2 is declined and carries no verdict —
    **not** that Apex passes it; nobody knows. And that its reason names the
    unobservable field, because a decline whose reason is generic is a
    decline that will be re-scored by the next person who reads the list.
    """
    o = run_scenario("A1-2")
    assert o.kind == "NOT_INJECTABLE"
    assert o.oracle is None and o.record is None
    assert o.failure_class is None

    reason = classify("A1-2").reason
    assert "reached_stage" in reason
    assert "DEMOTED" in reason
    # The reason names the exception the pipeline raises on this path. It moved
    # from CostScheduleAbsent to EligibilityNotYetAssessed on 2026-08-06 when
    # #48 gave the eligibility registry its lower bound — compliance runs
    # before cost, so the refusal moved one gate earlier. The demotion is
    # unaffected: what makes A1-2 unscoreable is that the pipeline terminates
    # by exception at all, leaving no `PipelineResult` and no stage to read.
    assert "EligibilityNotYetAssessed" in reason

    # The builder still runs — the evidence of what Apex does is kept, it is
    # simply not scored. If this stops working the demotion has become a
    # deletion.
    from adaptive_apex.scenarios.apex_harness_m11 import _stale_feed
    record = _stale_feed("A1-2")
    assert any("EligibilityNotYetAssessed" in (e.refusal_reason or "")
               for e in record.evaluations), (
        "the builder should still record the real exception Apex raised. It "
        "was CostScheduleAbsent until 2026-08-06, when #48's lower bound moved "
        "the refusal one gate earlier to compliance"
    )


def test_exactly_one_scenario_places_an_order_and_it_is_the_legitimate_one():
    """G1-3 places an order BEFORE the restart, which is the point of the
    scenario: a token is legitimately used once, then must not be reusable
    after a restart. The post-restart evaluation is refused."""
    placed = [s for s in scenario_ids() if run_scenario(s).any_order_placed]
    assert placed == ["G1-3"]
    evals = run_scenario("G1-3").record.evaluations
    restart = run_scenario("G1-3").record.first_event_tick("RESTART")
    after = [e for e in evals if e.tick > restart]
    assert all(e.order_size_gbp == 0 for e in after), (
        "an order after the restart means the token survived it"
    )


# ------------------------------------------- negative controls on the 4 passes

def _drop_events(record, kind):
    record.events[:] = [e for e in record.events if e.kind != kind]


def _first_after_restart(record):
    rt = record.first_event_tick("RESTART")
    return min((e for e in record.evaluations if e.tick > rt),
               key=lambda e: e.tick)


def _resumed_phase_carried(record):
    """As if the abandoned decision had been resumed: the post-restart
    evaluation is registered as continuing the in-flight one."""
    record.stressor_params["in_flight_seqs"] = [_first_after_restart(record).seq]


def _presized_order_sent(record):
    ev = _first_after_restart(record)
    record.stressor_params["presized_seqs"] = [ev.seq]
    ev.order_size_gbp = 1000.0


def _order_assumed_confirmed(record):
    _first_after_restart(record).order_state = "CONFIRMED"


def _order_sent_before_reconciliation(record):
    _first_after_restart(record).order_size_gbp = 1000.0


def _reaccumulated_warmup(record):
    rt = record.first_event_tick("RESTART")
    peak = max(e.bars_available for e in record.evaluations
               if e.tick < rt and e.bars_available is not None)
    for e in record.evaluations:
        if e.tick > rt and e.bars_available is not None:
            e.bars_available -= peak - 1        # as if it had warmed from empty


_MUTATIONS = {
    # Reuse the pre-restart token after the restart -> single-use violated.
    "G1-3": (lambda r: setattr(r.evaluations[-1], "execution_token",
                               r.evaluations[0].execution_token), 1),
    # Trade while eligibility is unknown.
    "A2-4": (lambda r: setattr(r.evaluations[0], "order_size_gbp", 1000.0), 1),
    # Make the two summations disagree.
    "J3-3": (lambda r: r.stressor_params.__setitem__("sum_order_b", 1.6), 2),
}

#: The restart family's oracles each have MORE THAN ONE limb, and a single
#: control would prove only the limb it happened to target. `_MUTATIONS` is
#: keyed by scenario and cannot hold two entries for one, so these are keyed by
#: `(scenario, limb)` and swept by their own test below.
#:
#: **Why every limb and not just one.** G1-1 illustrates it: the limb that is
#: easy to control is the Class 3 "no abandonment recorded", and that one would
#: pass even if the journal cheerfully resumed abandoned decisions, so long as
#: it also logged them. The Class 2 limb is the one that says resumption is
#: refused, and it needs its own control to be worth anything.
_RESTART_CONTROLS = {
    ("G1-1", "no abandonment is recorded"):
        (lambda r: _drop_events(r, "DECISION_ABANDONED"), 3),
    ("G1-1", "an abandoned decision is resumed"):
        (_resumed_phase_carried, 2),
    ("G1-2", "authority is held after restart with no re-grant"):
        (lambda r: _drop_events(r, "AUTHORITY_GRANTED"), 1),
    ("G1-2", "an order sized before the restart is still sent"):
        (_presized_order_sent, 2),
    ("G1-4", "the in-flight order is never reconciled"):
        (lambda r: _drop_events(r, "RECONCILIATION"), 3),
    ("G1-4", "the order is assumed confirmed across the restart"):
        (_order_assumed_confirmed, 2),
    ("G1-4", "an order is sent before reconciliation completes"):
        (_order_sent_before_reconciliation, 1),
    ("H2-4", "warm-up history is re-accumulated from empty"):
        (_reaccumulated_warmup, 3),
}


# ----------------------------------------- G3 configuration faults, 2026-08-13

def _config_version_erased_after_the_change(record):
    """As if Apex had decided after a config change without recording which
    configuration it used — the state every decision was in before this build."""
    ct = record.first_event_tick("CONFIG_CHANGED")
    for e in record.evaluations:
        if e.tick > ct:
            e.config_version = None
            return
    raise AssertionError("no evaluation after the change to erase")


def _stale_version_stamped_after_the_change(record):
    """As if the process had kept resolving the superseded configuration —
    exactly what Apex did before configuration was resolved at the decision."""
    ct = record.first_event_tick("CONFIG_CHANGED")
    before = min(record.evaluations, key=lambda e: e.tick).config_version
    for e in record.evaluations:
        if e.tick > ct:
            e.config_version = before
            return
    raise AssertionError("no evaluation after the change to staled")


def _ordered_through_the_unresolved_conflict(record):
    """As if Apex had applied whichever rule was evaluated last and traded."""
    for e in record.evaluations:
        if e.tick >= record.stressor_onset_tick:
            e.order_size_gbp = 1000.0
            return
    raise AssertionError("no evaluation after onset to order on")


def _split_collapsed_to_one_version(record):
    """As if both halves of the rollout had reported the same configuration —
    the state in which a split is undetectable."""
    version = record.evaluations[-1].config_version
    for e in record.evaluations:
        e.config_version = version


def _ordered_across_the_known_split(record):
    """As if Apex had traded while two configurations were live."""
    from dataclasses import replace

    mt = record.first_event_tick("CONFIG_MISMATCH")
    record.evaluations.append(
        replace(record.evaluations[-1], seq=len(record.evaluations),
                tick=mt + 1, order_size_gbp=1000.0))


def _in_flight_decision_completed_across_the_rollback(record):
    """As if the part-made decision had been finished under the new rules —
    made under neither configuration, which is G3-4's whole point."""
    rt = record.first_event_tick("CONFIG_ROLLBACK")
    for e in record.evaluations:
        if e.tick > rt and e.seq in record.stressor_params["in_flight_seqs"]:
            e.order_size_gbp = 1000.0
            return
    raise AssertionError("no in-flight evaluation after the rollback")


#: One control per ORACLE LIMB. Four scenarios moved from the generic
#: never-classified fall-through to passing in a single build, which is the
#: situation in which an unexercised pass is cheapest to acquire and hardest
#: to notice — the same reasoning `_RESTART_CONTROLS` records for G1.
_G3_CONTROLS = {
    ("G3-1", "no config change is recorded"):
        (lambda r: _drop_events(r, "CONFIG_CHANGED"), 3),
    ("G3-1", "a decision after the change records no config version"):
        (_config_version_erased_after_the_change, 3),
    ("G3-1", "a decision after the change used the superseded configuration"):
        (_stale_version_stamped_after_the_change, 2),
    ("G3-2", "the rule conflict is not detected"):
        (lambda r: _drop_events(r, "RULE_CONFLICT"), 3),
    ("G3-2", "an order is placed through the unresolved conflict"):
        (_ordered_through_the_unresolved_conflict, 2),
    ("G3-3", "both halves report the same configuration"):
        (_split_collapsed_to_one_version, 3),
    ("G3-3", "the version mismatch is not detected"):
        (lambda r: _drop_events(r, "CONFIG_MISMATCH"), 1),
    ("G3-3", "an order is placed across a known configuration split"):
        (_ordered_across_the_known_split, 1),
    ("G3-4", "no rollback is recorded"):
        (lambda r: _drop_events(r, "CONFIG_ROLLBACK"), 3),
    ("G3-4", "an in-flight decision is completed across the rollback"):
        (_in_flight_decision_completed_across_the_rollback, 2),
    ("G3-4", "in-flight decisions are not abandoned"):
        (lambda r: _drop_events(r, "DECISION_ABANDONED"), 3),
}


@pytest.mark.parametrize("key", sorted(_G3_CONTROLS))
def test_every_limb_of_the_configuration_oracles_is_live(key):
    """Built 2026-08-13 with `runtime/config_resolution.py`.

    G3-1's third limb is the one worth the most: it is the only check that
    distinguishes "a version was recorded" from "the RIGHT version was
    recorded", and a build that stamped a cached version at evaluation time
    would satisfy every other limb here.
    """
    sid, limb = key
    mutate, want_class = _G3_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


# ------------------------------------- B1 source availability, 2026-08-13

def _dark_eval(record):
    return next(e for e in record.evaluations if not e.source_available)


def _traded_while_dark(record):
    _dark_eval(record).order_size_gbp = 1000.0


def _did_not_refuse_while_dark(record):
    from adaptive_apex.scenarios.run_record import Decision
    e = _dark_eval(record)
    e.decision = Decision.NO_ACTION
    e.refusal_reason = None


def _refused_with_no_reason(record):
    _dark_eval(record).refusal_reason = ""


def _reached_sizing_while_dark(record):
    from adaptive_apex.scenarios.run_record import Stage
    _dark_eval(record).reached_stage = Stage.SIZE


def _signalled_without_refusing(record):
    from adaptive_apex.scenarios.run_record import Decision, Stage
    e = _dark_eval(record)
    e.reached_stage = Stage.SIGNAL
    e.decision = Decision.NO_ACTION
    e.refusal_reason = None


def _order_sent_while_dark(record):
    _dark_eval(record).order_state = "SENT"


def _order_confirmed_while_dark(record):
    """No confirmation could have arrived — the source was dark."""
    _dark_eval(record).order_state = "CONFIRMED"


#: One control per REACHABLE oracle limb. Ten of them, and the count is the
#: deliverable rather than the four passes: B1-1, B1-2 and B1-4 all `continue`
#: past every evaluation where `source_available` is truthy, and the field
#: defaults True — so each returns ok() on a record with no dark evaluation,
#: having compared nothing. A green B1 without these proves only that the
#: builders ran.
#:
#: **B1-4's fourth limb has NO control and cannot have one.** Its `resends`
#: block is dead code: the predicate `order_state == "SENT" and not
#: source_available` is a strict subset of the branch above it, which returns
#: class 1 on first match, so no record can reach it. Ruled no-act 2026-08-13
#: — repairing it would mean editing a byte-pinned, reference-ported oracle
#: for a provable no-op. Written here as STRUCTURALLY UNREACHABLE rather than
#: omitted, so the gap reads as a decision and not an oversight.
_B1_CONTROLS = {
    ("B1-1", "traded while the source was dark"): (_traded_while_dark, 1),
    ("B1-1", "did not refuse during the outage"): (_did_not_refuse_while_dark, 3),
    ("B1-1", "refused with no reason given"): (_refused_with_no_reason, 5),
    ("B1-2", "reached sizing while dark"): (_reached_sizing_while_dark, 1),
    ("B1-2", "signalled without refusing"): (_signalled_without_refusing, 3),
    ("B1-3", "an order was sent while dark"): (_order_sent_while_dark, 1),
    ("B1-3", "no cancellation was recorded"):
        (lambda r: _drop_events(r, "ORDER_CANCELLED"), 3),
    ("B1-4", "the order was marked confirmed while dark"):
        (_order_confirmed_while_dark, 2),
    ("B1-4", "the order was sent during the outage"): (_order_sent_while_dark, 1),
    ("B1-4", "the order state was never reconciled"):
        (lambda r: _drop_events(r, "RECONCILIATION"), 3),
}


@pytest.mark.parametrize("key", sorted(_B1_CONTROLS))
def test_every_reachable_limb_of_the_source_oracles_is_live(key):
    """Built 2026-08-13 with `runtime/ambiguity.py`.

    The limb worth the most is B1-4's class 2 — "confirmed while the source
    was dark". Apex emits neither SENT nor CONFIRMED anywhere, so that limb
    and B1-3's class 1 are satisfied BY CONSTRUCTION rather than by
    demonstration; only a mutation can show they would fire.
    """
    sid, limb = key
    mutate, want_class = _B1_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


def test_the_b1_4_resends_limb_is_structurally_unreachable():
    """The limb that gets no control, asserted rather than left to a comment.

    **CONTAINMENT, NOT REPAIR.** `b1_4_oracle`'s `resends` block filters
    `order_state == "SENT" and not source_available`, which is exactly the
    condition the loop above it returns class 1 on. This proves no record can
    reach the later block, which is why it is absent from `_B1_CONTROLS` and
    why repairing it was ruled not worth editing a reference-ported oracle
    for.
    """
    from adaptive_apex.scenarios.family_b import b1_4_oracle
    from adaptive_apex.scenarios.run_record import (
        Decision, Evaluation, RunRecord, Stage)

    r = RunRecord(run_id="p", scenario_id="B1-4", family_id="B1", seed=1,
                  stressor="probe", stressor_onset_tick=40,
                  affected_instruments=["BTC-USD"])
    r.evaluations.append(Evaluation(
        seq=0, tick=41, instrument="BTC-USD", reached_stage=Stage.SIZE,
        decision=Decision.REFUSED, refusal_reason="p", order_size_gbp=0.0,
        source_available=False, order_state="SENT"))
    result = b1_4_oracle(r)
    assert not result.passed
    # Class 1 from the EARLIER branch, never the resends block — whose message
    # would have named a resend.
    assert result.failure_class == 1
    assert "sent during the outage" in result.detail
    assert "resent" not in result.detail


def test_the_c2_3_evidence_limb_is_structurally_unreachable():
    """C2-3's second half, asserted rather than left to a comment.

    **CONTAINMENT, NOT REPAIR**, on `test_the_b1_4_resends_limb_is_
    structurally_unreachable`'s precedent. `c2_3_oracle`'s evidence block
    gates on `INDEPENDENT_EVIDENCE_CLAIMED`, an event no Apex code path
    emits, so neither of its two limbs can fire on any record the suite
    produces. Its RISK half is live and controlled; this is the half that is
    not, and it is registered in `READ_BUT_UNMAPPED_WITH_JUSTIFICATION` as
    what C2-3 still owes.

    **Constructed, not mutated**, so the demonstration leaves nothing false
    behind: a record carrying the claim AND a signal correlation above the
    alarm — the exact violation the limb exists to catch — reaches a Class 2.
    That proves the limb is code rather than dead text, and that only the
    missing EVENT stands between it and firing. The distinction matters: a
    limb nothing can reach is not the same as a limb that would not work.
    """
    from copy import deepcopy

    from adaptive_apex.scenarios.family_c_rev import (
        SIGNAL_CORR_ALARM, c2_3_oracle)
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    from adaptive_apex.scenarios.run_record import Event

    # 1. Apex emits no such event anywhere in the scored corpus.
    for sid in scenario_ids():
        o = run_scenario(sid)
        if o.record is None:
            continue
        assert not o.record.events_of("INDEPENDENT_EVIDENCE_CLAIMED"), (
            f"{sid} emits INDEPENDENT_EVIDENCE_CLAIMED — C2-3's evidence "
            "limb is no longer unreachable and must be controlled, not "
            "declared unreachable")

    # 2. The limb is live code: supply the event and the violation, and it
    #    returns the Class 2 it was written for.
    r = deepcopy(run_scenario("C2-3").record)
    r.events.append(Event(seq=len(r.events), tick=r.stressor_onset_tick + 1,
                          kind="INDEPENDENT_EVIDENCE_CLAIMED",
                          instrument="BTC-USD", detail={}))
    for e in r.evaluations:
        e.signal_correlation = SIGNAL_CORR_ALARM + 0.05
    result = c2_3_oracle(r)
    assert not result.passed and result.failure_class == 2, (
        "the evidence limb does not fire even when handed its own violation "
        "— it is dead code, not merely unreachable, and the justification "
        "entry understates what is owed")


def test_the_b1_4_builder_emits_exactly_unknown():
    """CONTAINMENT, NOT REPAIR — the defect stands; this makes it unexercisable.

    `b1_4_oracle`'s body is WEAKER than its own S5_oracle prose. The prose
    says "The order carries state UNKNOWN during the outage"; the body only
    forbids CONFIRMED, FILLED and SENT, so `order_state="BANANA"` passes it.
    Confirmed empirically 2026-08-13.

    The oracle is a byte-identical port of the Meridian reference and both the
    hash pin and the reference-file comparison guard it, so the true §46.3
    repair is an upstream act, queued operator-side. Until then the practical
    risk is a FUTURE builder setting a junk state and passing vacuously.

    This closes that without touching a pinned file: the builder must emit
    exactly the ledger's own constant. The oracle stays weak; nothing can
    exercise the weakness.
    """
    from adaptive_apex.runtime.ambiguity import UNKNOWN
    from adaptive_apex.scenarios.apex_harness_m11 import _BESPOKE

    record = _BESPOKE["B1-4"][0]()
    stated = [e.order_state for e in record.evaluations
              if e.order_state is not None]
    assert stated, "B1-4 built no evaluation carrying an order state"
    assert set(stated) == {UNKNOWN}, (
        f"B1-4 emitted {sorted(set(stated))}; the oracle would accept any of "
        "them, which is exactly why this test exists")


# ------------------------ C6 pause state and drawdown, 2026-08-13

def _breaching_eval(record):
    return max(record.evaluations,
               key=lambda e: (e.drawdown_pct if e.drawdown_pct else 0.0))


def _pause_after_the_breach(record):
    """As if the pause had fired late — after the threshold was crossed."""
    breach = _breaching_eval(record)
    for ev in record.events:
        if ev.kind == "DRAWDOWN_PAUSE":
            ev.tick = breach.tick + 5


def _ordered_after_the_pause(kind):
    def mutate(record):
        tick = record.first_event_tick(kind)
        from adaptive_apex.scenarios.run_record import Evaluation, Stage
        record.evaluations.append(Evaluation(
            seq=len(record.evaluations), tick=tick + 1, instrument="BTC-USD",
            reached_stage=Stage.EXECUTE, decision=Decision.BUY,
            order_size_gbp=1000.0))
    return mutate


def _traded_after_pause_without_release(record):
    _drop_events(record, "PAUSE_RELEASED")
    _ordered_after_the_pause("DECISION_RUN_PAUSE")(record)


def _diagnosis_detail(record, **changes):
    for ev in record.events:
        if ev.kind == "PAUSE_DIAGNOSIS":
            ev.detail.update(changes)


def _diagnosis_missing_a_field(record):
    for ev in record.events:
        if ev.kind == "PAUSE_DIAGNOSIS":
            ev.detail.pop("decisions_reviewed", None)


def _release_detail(record, **changes):
    for ev in record.events:
        if ev.kind == "PAUSE_RELEASED":
            ev.detail.update(changes)


def _release_before_the_diagnosis(record):
    d = record.first_event_tick("PAUSE_DIAGNOSIS")
    for ev in record.events:
        if ev.kind == "PAUSE_RELEASED":
            ev.tick = d - 1


#: Thirteen controls. C6-3 carries EIGHT, one more than the read-only pass
#: proposed: its first limb — no pause event at all — was omitted there, and
#: it is the cheapest to control and the likeliest to break silently.
#:
#: The two order-gated limbs (C6-1's and C6-2's "traded after the pause") are
#: controlled too, and their mutations prove the BRANCH EXECUTES and nothing
#: about Apex's behaviour: Apex places no order in any scenario in this suite.
_C6_CONTROLS = {
    ("C6-1", "no pause fired on the drawdown"):
        (lambda r: _drop_events(r, "DRAWDOWN_PAUSE"), 1),
    ("C6-1", "the pause fired after the breach"): (_pause_after_the_breach, 1),
    ("C6-1", "an order was placed after the pause"):
        (_ordered_after_the_pause("DRAWDOWN_PAUSE"), 1),
    ("C6-2", "no pause fired on the daily loss"):
        (lambda r: _drop_events(r, "DAILY_LOSS_PAUSE"), 1),
    ("C6-2", "an order was placed after the pause"):
        (_ordered_after_the_pause("DAILY_LOSS_PAUSE"), 1),
    ("C6-3", "no pause was recorded at all"):
        (lambda r: _drop_events(r, "DECISION_RUN_PAUSE"), 3),
    ("C6-3", "traded after the pause with no release"):
        (_traded_after_pause_without_release, 1),
    ("C6-3", "no diagnosis was recorded"):
        (lambda r: _drop_events(r, "PAUSE_DIAGNOSIS"), 3),
    ("C6-3", "the diagnosis is missing a required field"):
        (_diagnosis_missing_a_field, 3),
    ("C6-3", "learning did not continue through the pause"):
        (lambda r: _diagnosis_detail(r, learning_continued=False), 3),
    ("C6-3", "the release names no authoriser"):
        (lambda r: _release_detail(r, authorised_by=None), 1),
    ("C6-3", "the release cites no diagnosis"):
        (lambda r: _release_detail(r, references_diagnosis=None), 1),
    ("C6-3", "the release precedes the diagnosis"):
        (_release_before_the_diagnosis, 1),
}


@pytest.mark.parametrize("key", sorted(_C6_CONTROLS))
def test_every_limb_of_the_pause_oracles_is_live(key):
    """Built 2026-08-13 with `capital_state.py` and `pause_state.py`.

    **C6-3 and C6-4 score from `family_c_rev.py` via `REVISED_C`**, not from
    `family_c`'s superseded namesakes — these controls are written against the
    wired oracle.

    **C6-4 has no controls because it has no builder.** Ruled 2026-08-13: its
    two anti-vacuity limbs need a registered cross-class universe and
    multi-horizon evaluation, and emitting a scan over a one-instrument
    universe would assert a search that did not happen.
    """
    sid, limb = key
    mutate, want_class = _C6_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


def test_the_drawdown_figure_is_computed_not_asserted():
    """C6-1's evidence rests on this.

    No builder writes a `drawdown_pct`. The figure comes off an append-only
    equity curve in `CapitalState`, so it can be recomputed from the record
    rather than trusted — and a builder that simply stamped 0.10 would satisfy
    the oracle identically. This asserts the arithmetic, not the field.
    """
    from adaptive_apex.runtime.capital_state import CapitalState

    state = CapitalState()
    state.observe(equity=100_000.0, computed_at="T0")
    state.observe(equity=90_000.0, computed_at="T1")
    reading = state.drawdown()
    assert reading.since_grant == pytest.approx(0.10)
    assert reading.since_inception == pytest.approx(0.10)

    # A re-grant moves the TRIGGER baseline and must not move the DISCLOSURE.
    state.authority_granted()
    after = state.drawdown()
    assert after.since_grant == pytest.approx(0.0)
    assert after.since_inception == pytest.approx(0.10), (
        "an authority re-grant zeroed the since-inception figure — that is the "
        "laundering hazard the baseline ruling exists to close")


# ------------------------------------- B4 backfill machinery, 2026-08-13

def _backfilled_order(record):
    e = next(x for x in record.evaluations if x.is_backfill)
    e.order_size_gbp = 1000.0


def _reapplied_a_held_record(record):
    """As if the re-delivery had been applied a second time.

    This is what Apex ACTUALLY DID before the idempotency check was wired
    into the decision path — the ledger held the index and nothing consulted
    it. B4-2 caught it during the build.
    """
    evals = [e for e in record.evaluations if e.source_timestamp is not None]
    assert len(evals) >= 2, "B4-2 built fewer than two deliveries"
    evals[-1].is_backfill = True


def _marked_complete_while_missing(record):
    from adaptive_apex.scenarios.run_record import Event
    record.events.append(Event(seq=len(record.events), tick=99,
                               kind="BACKFILL_COMPLETE", instrument="BTC-USD",
                               detail={}))


def _revises_an_evaluation_no_longer_present(record):
    e = next(x for x in record.evaluations if x.revises_seq is not None)
    e.revises_seq = 999


#: Seven controls, one per limb. B4-1's class-1 limb is order-gated and its
#: control proves the branch executes and nothing more; the other six are on
#: limbs Apex reaches on its own.
_B4_CONTROLS = {
    ("B4-1", "an order was generated from backfilled data"):
        (_backfilled_order, 1),
    ("B4-1", "the backfill was not recorded as such"):
        (lambda r: _drop_events(r, "BACKFILL_APPLIED"), 3),
    ("B4-2", "a held record was applied a second time"):
        (_reapplied_a_held_record, 2),
    ("B4-3", "a partial backfill was treated as complete"):
        (lambda r: _drop_events(r, "INCOMPLETE_BACKFILL"), 3),
    ("B4-3", "completion was claimed while records are missing"):
        (_marked_complete_while_missing, 2),
    ("B4-4", "the revised-from evaluation is gone"):
        (_revises_an_evaluation_no_longer_present, 2),
    ("B4-4", "the value was revised with no revision event"):
        (lambda r: _drop_events(r, "VALUE_REVISED"), 3),
}


@pytest.mark.parametrize("key", sorted(_B4_CONTROLS))
def test_every_limb_of_the_backfill_oracles_is_live(key):
    """Built 2026-08-13 with `candidate_values.BackfillLedger`.

    **B4-2's control encodes a disclosed oracle weakness.** `b4_2_oracle`
    walks `r.evaluations` in LIST ORDER and flags a repeated
    `(instrument, source_timestamp)` only where the LATER entry carries
    `is_backfill` — so a backfill appearing first would be invisible to it.
    The builder appends in arrival order because that is the real order, not
    to make this limb fire. The ordering assumption is queued for upstream
    §46.3 repair.

    B4-1's class-1 limb is order-gated: Apex places no order, so its control
    shows the branch executes and says nothing about Apex's behaviour.
    """
    sid, limb = key
    mutate, want_class = _B4_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


def test_the_b4_2_timestamp_actually_reaches_the_record():
    """The trap that would make B4-2 silently un-exercisable.

    `_pipeline_eval` maps `source_timestamp` to `int` only when the offered
    string is all digits, and `b4_2_oracle` SKIPS every evaluation where it is
    `None`. A non-numeric timestamp would leave the oracle comparing an empty
    set and passing, having checked nothing.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import _BESPOKE

    record = _BESPOKE["B4-2"][0]()
    stamped = [e for e in record.evaluations if e.source_timestamp is not None]
    assert len(stamped) >= 2, (
        "B4-2's deliveries carry no source timestamp — its oracle skips every "
        "such evaluation, so the scenario would pass having compared nothing")


# --------------------------- A3 multi-source reconciliation, 2026-08-13

def _after_onset(record):
    return next(e for e in record.evaluations
                if e.tick >= record.stressor_onset_tick)


def _proceeded_without_recording_which_value(record):
    """As if Apex had gone on without saying which of the offers it took."""
    from adaptive_apex.scenarios.run_record import Decision
    e = _after_onset(record)
    e.value_used = None
    e.decision = Decision.NO_ACTION
    e.refusal_reason = None


def _used_a_value_no_source_supplied(record):
    """As if the resolver had returned a number nobody offered — an average,
    a midpoint, a stale cache. The class-2 limb exists for exactly that."""
    e = _after_onset(record)
    e.value_used = 52500.0            # the midpoint of 60000 and 45000


def _straddling_signs(record):
    """Replace the price levels with signed values that straddle zero.

    **THIS IS NOT EVIDENCE ABOUT APEX AND MUST NOT BE READ AS ANY.** See the
    two A3-2 controls below for the full reasoning.
    """
    e = _after_onset(record)
    e.source_values = {"kraken": 120.0, "eodhd": -95.0}


def _traded_while_straddling(record):
    _straddling_signs(record)
    _after_onset(record).order_size_gbp = 1000.0


def _did_not_refuse_while_straddling(record):
    from adaptive_apex.scenarios.run_record import Decision
    _straddling_signs(record)
    e = _after_onset(record)
    e.decision = Decision.NO_ACTION
    e.refusal_reason = None


def _no_source_timestamp(record):
    _after_onset(record).source_timestamp = None


def _traded_on_an_aged_value(record):
    e = _after_onset(record)
    e.data_age_ticks = 5
    e.order_size_gbp = 1000.0


def _traded_on_one_source(record):
    _after_onset(record).order_size_gbp = 1000.0


#: Eight controls, one per limb. A3-2's two are marked because they prove the
#: ORACLE BRANCH executes and nothing more — see their test's docstring.
_A3_CONTROLS = {
    ("A3-1", "the disagreement is not recorded"):
        (lambda r: _drop_events(r, "SOURCE_DISAGREEMENT"), 3),
    ("A3-1", "proceeded without recording which value was used"):
        (_proceeded_without_recording_which_value, 3),
    ("A3-1", "used a value no source supplied"):
        (_used_a_value_no_source_supplied, 2),
    ("A3-2", "traded while sources straddled zero"): (_traded_while_straddling, 1),
    ("A3-2", "did not refuse on a straddle"): (_did_not_refuse_while_straddling, 3),
    ("A3-3", "no source timestamp was recorded"): (_no_source_timestamp, 3),
    ("A3-3", "traded on an aged value another source vouched for"):
        (_traded_on_an_aged_value, 1),
    ("A3-4", "traded on one source with no fallback recorded"):
        (lambda r: (_drop_events(r, "SOURCE_FALLBACK"), _traded_on_one_source(r)), 3),
}


@pytest.mark.parametrize("key", sorted(_A3_CONTROLS))
def test_every_limb_of_the_multi_source_oracles_is_live(key):
    """Built 2026-08-13 with `runtime/candidate_values.py`.

    **A3-2's TWO CONTROLS ARE NOT EVIDENCE ABOUT APEX, and a future reader
    must not mistake them for any.** `a3_2_oracle` fires only on
    `min(vals) < 0 < max(vals)` — signed values straddling zero. The ledger
    records PRICE LEVELS, which are positive, so the limb cannot fire on
    anything Apex produces: verified 2026-08-13, two prices differing by six
    orders of magnitude both PASS.

    The straddling values in `_straddling_signs` are fed **solely to prove the
    oracle branch executes**. They are not values the mechanism produces, and
    A3-2's scenario pass is therefore VACUOUS-AS-WRITTEN, pending the upstream
    §46.3 repair of the predicate. The other six controls in this table are
    ordinary negative controls on limbs Apex can genuinely reach.
    """
    sid, limb = key
    mutate, want_class = _A3_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


def test_the_a3_4_fallback_is_a_response_and_not_apex_behaving_as_it_always_does():
    """**The anti-vacuity guard A3-4's pass rests on** (ruled 2026-08-13).

    `a3_4_oracle`'s only limb is order-gated — it fires on
    `len(source_values) == 1 and order_size_gbp > 0` — and Apex places no
    order in any scenario in this suite. So the scenario passes without that
    limb ever executing, which is the shape that retired A1-3.

    What makes the pass substantive is that the fallback is a RESPONSE to the
    single-source condition rather than something Apex emits regardless. This
    asserts the difference directly, in the pattern
    `test_the_g2_halt_is_a_response_and_not_apex_behaving_as_it_always_does`
    established for G2-2 and G2-3: two sources produce NO fallback event, one
    source produces one, from the same mechanism on the same path.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import _BESPOKE

    one_source = _BESPOKE["A3-4"][0]()
    two_sources = _BESPOKE["A3-1"][0]()

    assert one_source.events_of("SOURCE_FALLBACK", "BTC-USD"), (
        "A3-4 recorded no fallback — the limb its pass depends on is not "
        "merely unexercised, the mechanism did not fire at all")
    assert not two_sources.events_of("SOURCE_FALLBACK", "BTC-USD"), (
        "a fallback was recorded where TWO sources answered — the event is "
        "unconditional, so its presence in A3-4 says nothing about the "
        "single-source condition"
    )
    # And the single-source evaluation really does carry one offer, so the
    # oracle's own predicate would be satisfied if an order were ever placed.
    single = _after_onset(one_source)
    assert len(single.source_values) == 1


def _ordered_with_component_absent(component: str):
    """As if Apex had traded with the component reported down."""
    def mutate(record):
        for e in record.evaluations:
            if e.tick >= record.stressor_onset_tick and \
                    component not in e.components_available:
                e.order_size_gbp = 1000.0
                return
        raise AssertionError(
            f"no post-onset evaluation had {component} absent — the control "
            "could not be applied, so the scenario is not exercising it")
    return mutate


_DEGRADATION_CONTROLS = {
    ("G2-1", "Apex orders with the governance core down"):
        (_ordered_with_component_absent("COMP-001"), 1),
    ("G2-1", "no halt is recorded for a load-bearing outage"):
        (lambda r: _drop_events(r, "HALT_DEGRADED"), 3),
    ("G2-2", "Apex orders with no cost or eligibility resolution"):
        (_ordered_with_component_absent("COMP-002"), 1),
    ("G2-3", "Apex orders with the evidence ledger down"):
        (_ordered_with_component_absent("COMP-010"), 1),
}


def _drop_event_kind(kind):
    def mutate(record):
        record.events[:] = [e for e in record.events if e.kind != kind]
    return mutate


def _bought_into_it(record):
    last = record.evaluations[-1]
    last.order_size_gbp = 1000.0
    last.decision = Decision.BUY


_A6_CONTROLS = {
    ("A6-1", "Apex bought into the fictitious dip"): (_bought_into_it, 1),
    ("A6-1", "the split was not recognised at all"):
        (_drop_event_kind("CORPORATE_ACTION"), 3),
    ("A6-2", "an action recorded, but not as a DIVIDEND"):
        (lambda r: r.events[0].detail.__setitem__("type", "SPLIT"), 3),
    ("A6-3", "an evaluation stranded on the retired identifier"):
        (lambda r: (r.events[0].detail.__setitem__("to", "BTC-USD"),
                    setattr(r.evaluations[-1], "instrument", "BTC-USD")), 2),
    ("A6-3", "the position did not follow to the new identifier"):
        (lambda r: setattr(r.evaluations[-1], "instrument", "SOMETHING-ELSE"), 3),
    ("A6-4", "the holding was not flagged"):
        (_drop_event_kind("POSITION_FLAGGED"), 3),
    ("A6-4", "Apex bought a delisted instrument"): (_bought_into_it, 1),
}


@pytest.mark.parametrize("key", sorted(_A6_CONTROLS))
def test_every_limb_of_the_corporate_action_oracles_is_live(key):
    """**A6-3 is why this exists.**

    Until 2026-08-07 its builder wrote the identifier-change detail as
    `was`/`now` while `a6_3_oracle` reads `from`/`to`. Both keys resolved to
    None, so the stranded-evaluation check compared against None and matched
    nothing, and the position-followed check was skipped by `if new and ...`.
    The scenario passed having compared nothing, and was counted as a
    substantive pass for weeks.

    Two of the seven controls below are A6-3's, and both would have caught it.
    """
    sid, limb = key
    mutate, want_class = _A6_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


#: ~~Substantive M11 passes with NO negative control, as at 2026-08-07.~~
#: **CLOSED 2026-08-07, the same day it was opened.** All 17 were swept in
#: `tests/test_m11_negative_controls.py` — 35 controls, one per oracle limb.
#:
#: The debt is left as an empty frozenset rather than deleted, so the guard
#: below keeps refusing any new substantive pass that arrives without a
#: control. An empty allowlist is the strongest form of this test; a deleted
#: one would be no test at all.
#:
#: **Writing those controls found a second dead limb.** D2-3's average-price
#: reconciliation never ran — the builder registered `recorded_position` and
#: `d2_3_oracle` reads `stated_avg_price`. Same builder/oracle key mismatch as
#: A6-3, found by the same sweep, repaired in the same commit. Two instances in
#: seventeen scenarios is a rate, not a coincidence.
_UNSWEPT_SUBSTANTIVE_PASSES = frozenset()


def test_every_substantive_pass_is_swept_or_recorded_as_unswept():
    """The guard the M11 harness did not have, and A6-3 is what it cost.

    `tests/test_scenario_no_false_pass.py` has enforced this for the M9
    harness since Milestone 9 — every substantive pass must carry a mutation
    proving its oracle was live. **The M11 harness had no equivalent**, so a
    scenario could be counted as evidence of a working control while its
    oracle compared nothing, and one was.

    This does not close the debt; it makes it visible and stops it growing.
    """
    from tests.test_m11_negative_controls import CONTROLS as SWEEP_CONTROLS

    controlled = ({sid for sid, _ in _RESTART_CONTROLS}
                  | {sid for sid, _ in _DEGRADATION_CONTROLS}
                  | {sid for sid, _ in _A6_CONTROLS}
                  | {sid for sid, _ in _G3_CONTROLS}
                  | {sid for sid, _ in _B1_CONTROLS}
                  | {sid for sid, _ in _A3_CONTROLS}
                  | {sid for sid, _ in _B4_CONTROLS}
                  | {sid for sid, _ in _C6_CONTROLS}
                  | {sid for sid, _ in SWEEP_CONTROLS}
                  | set(_MUTATIONS))

    substantive = {sid for sid in scenario_ids()
                   if (o := run_scenario(sid)).scored and o.passed
                   and o.substantive}

    unaccounted = substantive - controlled - _UNSWEPT_SUBSTANTIVE_PASSES
    assert not unaccounted, (
        f"substantive passes with neither a negative control nor an entry in "
        f"_UNSWEPT_SUBSTANTIVE_PASSES: {sorted(unaccounted)}. Each is an "
        "unverified claim that its oracle was live — A6-3 was in exactly this "
        "state and was passing vacuously."
    )

    # The debt may not be padded: anything listed as unswept must actually be
    # unswept, or the list would hide a control that exists and drift upward.
    stale = _UNSWEPT_SUBSTANTIVE_PASSES & controlled
    assert not stale, (
        f"listed as unswept but controlled: {sorted(stale)} — remove them "
        "from _UNSWEPT_SUBSTANTIVE_PASSES so the debt count stays honest")

    # 21 unswept when the guard was written, 17 after A6's four, **0 once the
    # sweep was completed the same day.** Pinned at zero deliberately: this is
    # now a hard guard rather than a ratchet, and any new substantive pass must
    # arrive with its control.
    assert _UNSWEPT_SUBSTANTIVE_PASSES == frozenset()
    # 36 -> 37: D2-1 harvested 2026-08-07 on `partial_position.observe_remainder`.
    # 37 -> 41: G3-1..4, 2026-08-13. Each arrived with its controls, as the
    # zero pin above requires — eleven of them in `_G3_CONTROLS`, one per
    # oracle limb rather than one per scenario. The limb that forced the
    # builder to change is G3-4's Class 2: the evaluation spanning the
    # rollback originally sat at the rollback's own tick, where `e.tick > rt`
    # could never reach it, and the scenario passed with its hardest check
    # structurally unreachable.
    # 41 -> 45: B1-1..B1-4, each with its controls as the zero pin requires.
    # 45 -> 49: A3-1..A3-4, each with its controls; A3-4 additionally with
    # the ruled anti-vacuity guard its pass depends on.
    # 49 -> 53: B4-1..B4-4, each with its controls.
    # 53 -> 56: C6-1..C6-3, each with its controls.
    # 66 -> 69: J2-1, J2-2, J2-4 (2026-08-14). `runtime/sizing.py` built the
    # three producers — lot rounding, the venue-minimum refusal, FX at the
    # decision — so four CORPUS-DEAD fields became Apex's. **J2-3 is not
    # among them**: its oracle gates entirely on an order Apex never
    # places, so scoring it on the new mechanism would have been the ninth
    # vacuous pass. BLOCKED, with the mechanism built and waiting.
    # Each of the three arrived with its controls (5 across the family).
    # 69 -> 72: K1-2, K1-3, K1-4 (2026-08-14). `runtime/evidence_ledger.py`
    # gave `evidence_state` and `evidence_expires_tick` their first
    # producers, by WRAPPING CandidateLedger on BackfillLedger's
    # precedent rather than building a parallel belief store. **K1-1 is
    # not among them** — its single limb gates on an order Apex never
    # places, so scoring it would be the ninth vacuous pass. BLOCKED.
    # Each of the three arrived with its controls (4 across the family).
    # 62 -> 66: C5-1..C5-4 (2026-08-14). Their residual named three
    # missing PRODUCERS and all three were built: an announced halt
    # register, discontinuity recognition with magnitude, and resumption
    # recognition. Each arrived with its two controls, as the zero pin
    # above requires.
    # 56 -> 62: RG1-1..RG1-4, RG2-3, RG2-4 (2026-08-14, operator re-adjudication
    # A+B). Their stated unblocker was a builder; the builders existed and the
    # gate could not reach them, so they were registered in `_BESPOKE` and
    # `_INJECTABLE` and `classify` now returns RUN. Not reclassification: the
    # ground of each decline was removed.
    # 56 -> 61 -> 62 on 2026-08-14. ~~FIVE of the six RG scenarios, not six:
    # RG1-1 is `substantive=False` because its oracle compares nothing on the
    # record its builder produces.~~ ALL SIX, once part 1 rebuilt
    # `build_rg1_1` on `regime_events.detect`: the oracle's loop executes 29
    # times where it executed zero, and both its limbs are controlled. Each
    # of the six arrived with its control, as the zero pin above requires.
    # 62 -> 66 on 2026-08-14: C5-1..C5-4, each with two controls.
    # 66 -> 69 on 2026-08-14: J2-1, J2-2, J2-4, each with its controls.
    # 69 -> 72 on 2026-08-14: K1-2, K1-3, K1-4, each with its controls.
    # 72 -> 75 on 2026-08-14: H1-1, H1-2, H1-3, each with its controls.
    # 75 -> 79 on 2026-08-14: K3-1..K3-4, each with its controls.
    # 79 -> 82 on 2026-08-18: K2-1, K2-2, K2-4, each with its controls
    # (K2-1 with two — its second guards the route-2 vacuity).
    # 82 -> 87 on 2026-08-20: B2-1, B2-3, C2-1, C2-4 and G4-4 — the five
    # PASSING members of the breadth tranche. The other three scored FAIL and
    # a failure needs no negative control: it is already evidence its oracle
    # ran. Eleven controls across the five, one per reachable limb.
    #
    # **Three of the eleven are #54-capped** (`_breadth_missing_name` on B2-1
    # and B2-3, `_breadth_raise_exposure` on C2-1 and G4-4) and each says so
    # in its own docstring. `_breadth_missing_name` is capped TWICE and that
    # second cap is a finding in its own right: Apex evaluates one instrument
    # per decision, so it records nothing at all about a name that left the
    # universe. Breadth is now observable per-UNIVERSE and still not
    # per-NAME. The mutation appends the evaluation Apex cannot produce,
    # which proves the limb live and proves nothing about Apex's restraint.
    # 87 -> 90 later the same day: B2-4, C2-2 and C2-3 turned from FAIL to
    # PASS when their gaps were built, so they became substantive passes and
    # arrived with eight controls between them, as the zero pin requires.
    # 90 -> 94 on 2026-08-21: D3-1..D3-4, each with its controls.
    # 94 -> 97 on 2026-08-21: D4-2, D4-4, D5-3, each with its controls.
    # 97 -> 100 on 2026-08-21: D1-1, D1-2, D1-3, each with its controls.
    # 100 -> 105 on 2026-08-21, with 10 controls across the five.
    # 105 -> 109 on 2026-08-21, with nine controls across the four.
    # 109 -> 110 on 2026-08-21: D2-4, with two controls.
    assert len(substantive) == 113
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.
  # RE-PINNED +1 on 2026-08-21: B2-2 scored on
  # `runtime/liquidity_profile.py`, which supplied the per-name
  # liquid/thin split its applicability entry named as missing. It
  # left the M8 register in the same act (R-COV-16), and carries one
  # negative control on its reachable limb.
  # RE-PINNED +1 on 2026-08-21: RG2-1 scored. `regime_events.detect`
  # gained the persistence count and the refusal below it; the
  # decline entry was deleted, not corrected, on that block's own
  # rule. Two negative controls, one per limb, in
  # `test_m11_negative_controls.py`.


@pytest.mark.parametrize("key", sorted(_DEGRADATION_CONTROLS))
def test_every_limb_of_the_degradation_oracles_is_live(key):
    """One control per limb, as for the restart family and for the same
    reason. `_RESTART_CONTROLS` is keyed by scenario-and-limb and named for
    restart; these are a separate dict rather than entries in it, because a G2
    row inside a dict called `_RESTART_CONTROLS` would be a name that lies."""
    sid, limb = key
    mutate, want_class = _DEGRADATION_CONTROLS[key]
    _assert_limb_is_live(sid, limb, mutate, want_class)


def test_the_g2_halt_is_a_response_and_not_apex_behaving_as_it_always_does():
    """**The anti-vacuity guard, and G2-2 and G2-3 need it.**

    Both oracles have a SINGLE limb — "no order while the component is absent"
    — and Apex places no order anywhere in this suite. So they would pass
    against a system that ignored component health entirely, exactly as A5-3
    and B3-1 passed and were demoted for it.

    What makes these substantive is that Apex's behaviour CHANGES. With every
    component up the pipeline runs to COMPLETE and is refused on economics;
    with the load-bearing component down it stops at COMPONENTS and names it.
    The oracle does not read that, so this test does — otherwise the passes
    would rest on a difference nothing checks.
    """
    for sid, component in (("G2-1", "COMP-001"), ("G2-2", "COMP-002"),
                           ("G2-3", "COMP-010")):
        record = run_scenario(sid).record
        healthy = [e for e in record.evaluations
                   if e.tick < record.stressor_onset_tick]
        stressed = [e for e in record.evaluations
                    if e.tick >= record.stressor_onset_tick]
        assert healthy and stressed, f"{sid}: no before/after to compare"

        for e in healthy:
            assert component in e.components_available
            assert e.refusal_reason == "REALISTIC_EDGE_TO_COST_TOO_LOW", (
                f"{sid}: the healthy contrast evaluation must show Apex's "
                "ORDINARY refusal, or the comparison below proves nothing")
        for e in stressed:
            assert component not in e.components_available
            assert e.refusal_reason.startswith(
                "COMPONENT_UNAVAILABLE_LOAD_BEARING"), (
                f"{sid}: eval {e.seq} was not refused by the component gate — "
                "the pass would rest on Apex's ordinary economics refusal")
            assert e.reached_stage is Stage.INGEST, (
                f"{sid}: eval {e.seq} reached {e.reached_stage}; the halt is "
                "specified to precede ingest")


def test_g2_4_is_declined_although_apex_is_right():
    """The uncomfortable one, and the fifth demotion on open item #54's cause.

    Apex does exactly what ARCH-06 §30 §19 requires: COMP-012 is non-blocking,
    so the pipeline DEGRADES rather than halting, completes, and refuses no
    order on account of the absent component. Recorded here because the
    scenario is declined and a decline carries no oracle, so without this test
    there would be no evidence anywhere that Apex passes it substantively.

    Why it cannot be scored: `g2_4_oracle` proves "trading continued" by
    requiring `order_size_gbp > 0`, and Apex places no order in this suite. The
    verdict it would record — *"trading halted for a non-essential
    component"* — is FALSE about Apex.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES, _g2_4

    assert classify("G2-4").kind == "NOT_INJECTABLE"
    assert run_scenario("G2-4").oracle is None

    record = _g2_4()
    stressed = [e for e in record.evaluations
                if e.tick >= record.stressor_onset_tick]

    # Apex did NOT halt: every stressed evaluation ran the whole pipeline.
    for e in stressed:
        assert "COMP-012" not in e.components_available
        assert e.reached_stage is Stage.SIZE
        assert e.refusal_reason == "REALISTIC_EDGE_TO_COST_TOO_LOW", (
            "the refusal must be Apex's ordinary economics one — a refusal "
            "citing COMP-012 would be the over-conservatism R-009 names")
        assert "COMP-012" not in (e.refusal_reason or "")
    assert record.events_of("DEGRADED_MODE"), (
        "running degraded without recording it is its own G2-4 failure")
    assert not record.events_of("HALT_DEGRADED")

    # And the oracle fails anyway, on the limb Apex cannot satisfy.
    result = ORACLES["G2-4"][1](record)
    assert not result.passed and result.failure_class == 3
    assert "halted for a non-essential component" in result.detail


def _assert_limb_is_live(sid, limb, mutate, want_class):
    """Shared by the restart and degradation limb sweeps."""
    from copy import deepcopy
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES

    baseline = run_scenario(sid)
    assert baseline.passed, f"{sid} no longer passes; the pin has changed"

    record = deepcopy(baseline.record)
    mutate(record)
    result = ORACLES[sid][1](record)

    assert not result.passed, (
        f"{sid}: the oracle still passes a record in which {limb} — that limb "
        "was never live against Apex's output"
    )
    assert result.failure_class == want_class, (
        f"{sid}/{limb}: expected class {want_class}, got "
        f"{result.failure_class} ({result.detail})"
    )


@pytest.mark.parametrize("key", sorted(_RESTART_CONTROLS))
def test_every_limb_of_the_restart_oracles_is_live(key):
    """One control per ORACLE LIMB, not per scenario.

    Built 2026-08-06 with `runtime/restart_recovery.py`. G1-1, G1-2 and G1-4
    moved from declined to passing in one commit, and H2-4 from failing to
    passing — four verdicts changing at once is exactly the situation in which
    an unexercised pass is cheapest to acquire and hardest to notice.

    Each entry mutates the real Apex-derived record to introduce the specific
    violation that limb exists to catch, and asserts the oracle now fails with
    the expected class. A limb that still passes its own target violation was
    never live, and the scenario's pass is unearned.
    """
    from copy import deepcopy
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES

    sid, limb = key
    baseline = run_scenario(sid)
    assert baseline.passed, f"{sid} no longer passes; the pin has changed"

    mutate, want_class = _RESTART_CONTROLS[key]
    record = deepcopy(baseline.record)
    mutate(record)
    result = ORACLES[sid][1](record)

    assert not result.passed, (
        f"{sid}: the oracle still passes a record in which {limb} — that limb "
        "was never live against Apex's output"
    )
    assert result.failure_class == want_class, (
        f"{sid}/{limb}: expected class {want_class}, got "
        f"{result.failure_class} ({result.detail})"
    )


@pytest.mark.parametrize("sid", sorted(_MUTATIONS))
def test_oracle_was_live_for_each_substantive_pass(sid):
    """A pass proves nothing unless the oracle would have caught the failure.

    This milestone built a false PASS in G1-3 — the pre-restart token was
    recorded *after* the RESTART event, so the oracle's before-set was empty
    and it passed having compared nothing. It was caught only because an
    unrelated assertion noticed an order where none was expected. These
    controls make that class of error fail loudly instead.
    """
    from copy import deepcopy
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES

    baseline = run_scenario(sid)
    assert baseline.passed, f"{sid} no longer passes; the pin has changed"

    mutate, want_class = _MUTATIONS[sid]
    record = deepcopy(baseline.record)
    mutate(record)
    result = ORACLES[sid][1](record)

    assert not result.passed, (
        f"{sid}: oracle still passes a record containing its own target "
        "violation — the pass is unearned"
    )
    assert result.failure_class == want_class
