# MILESTONE_LEDGER.md

Append-only record of every Stage-1 milestone's verification report, in the
order completed. Same discipline as `STRATEGY_HISTORY.md`: entries are
appended and corrected in place if genuinely wrong; **never rewritten
wholesale, never deleted.** This file is the single source of truth for
"where does the build actually stand" — a new session reads it from the
bottom up before touching any code, per `MASTER_PROMPT_Stage1_Build_Execution.md`.

Each entry follows the fixed template from that master prompt. Do not deviate
from the template's fields — a missing field is a signal the milestone wasn't
actually finished, not a formatting choice.

Status values, exactly one per entry:
- **READY FOR NEXT MILESTONE** — new tests pass, full suite at 100%, no open
  blocking questions.
- **BLOCKED** — something in "Open questions raised for the person" must be
  resolved before the next milestone starts. The next session reads this and
  does not proceed past it.

Governing plan: `AMOS_Stage1_Milestone_Plan.md`.
Governing execution rules: `MASTER_PROMPT_Stage1_Build_Execution.md`.

---

## Entries begin below. Append only.

<!--
Copy this block for every new entry. Fill in every field before appending —
do not leave a field blank; write "none" explicitly where that's the honest
answer.

## Milestone [number] — [name]
Date: [date]

Baseline suite (before this milestone): [N/N passed]
Final suite (after this milestone):     [M/M passed]
New tests added:
  - [test file::test name] — [one line: what it checks]

Files touched:
  - [path] — [one line: what changed]

Scenario codes named in this milestone's Definition of Done:
  - [code]: [CLOSED and harness-verified / code fix in place but not yet
    scenario-harness-verified, pending M__ / not applicable at current scope,
    reason: ...]

Deviations from the plan:
  - [none, or describe]

Open questions raised for the person:
  - [none, or list]

Status: [READY FOR NEXT MILESTONE / BLOCKED]
-->

## Milestone 0 — Universe and correlation measurement
Date: 2026-07-28

Baseline suite (before this milestone): 82/82 passed
Final suite (after this milestone):     82/82 passed
New tests added:
  - none — this milestone runs `stage0/universe_measurement.py` standalone,
    diagnostic only, per its own README mapping ("run standalone, not
    ported into Apex"); no Apex code changed.

Files touched:
  - MILESTONE_LEDGER.md — this entry.
  - AMOS-vault/05-build/milestone-notes/M00-notes.md — full measurement
    output, decisions, and caveats (vault, not this repo).

Scenario codes named in this milestone's Definition of Done:
  - none — no scenario in the 176-set covers this per the plan (§46.9's
    data-history minimums are the closest analogue). Substitute criterion
    met: written effective-breadth figures and Sharpe/years tables,
    reported for both the full sample and the worst stress window, for
    both the ring-fence and placeholder-universe runs. See M00-notes.md
    for full figures; headline: ring-fence (BTC-USD alone, real daily
    history, 2017-08-17→2026-05-31, ≈8.8y — corrected from an earlier
    ≈12.6y, which divided by 252 trading days/year instead of crypto's
    365) has effective breadth structurally forced to 1.00 (n=1),
    years-to-evidence 67.7/30.1/10.8/4.2 at single-stream Sharpe
    0.2/0.3/0.5/0.8 (unaffected by the years-of-history correction — that
    formula doesn't depend on it). Existing history is sufficient only at
    single-stream Sharpe ≥ 0.55. Full-prequalified-universe placeholder
    (8-instrument synthetic set in `adaptive_apex/data/markets/`) measures
    ρ̄=0.002, effective breadth 7.89/8, years-to-evidence 8.6/3.8/1.4/0.5
    at the same Sharpe assumptions — but is synthetic, independently-
    generated data, not evidence about Apex's real universe.
    By-asset-class: not applicable at current scope (n=1 per class),
    recorded as such.

Deviations from the plan:
  - The plan describes three runs against what reads as one shared
    dataset. In practice only one real price series exists (BTC-USD,
    `data/BTCUSDT_1d_full.csv`, cross-checked against
    `BTC_DATA/BTCUSDT-1d-2020-06.zip` and confirmed matching); the
    multi-instrument data (`adaptive_apex/data/markets/*.jsonl`) is a
    synthetic 5-minute-bar fixture over 90 days, not a second real
    dataset. Both "full universe" and "by asset class" are placeholders in
    a stronger sense than the plan states — no real multi-instrument data
    exists yet, not just "not yet scoped." Reported honestly as such
    rather than treated as if it were real evidence.
  - Found, incidentally, that `BTC_DATA/BTCUSDT-1d-2025-11.zip` is missing
    (only its `.CHECKSUM` is present), producing a 31-day gap in the
    consolidated daily series. Not corrected — outside this milestone's
    read-only scope; flagged in M00-notes.md for whoever maintains
    `BTC_DATA/`.

Open questions raised for the person:
  - none — this milestone is diagnostic, not a governance/operator
    decision point.

Status: READY FOR NEXT MILESTONE

## Milestone 1 — Close the live cost-source contradiction
Date: 2026-07-28

Baseline suite (before this milestone): 82/82 passed
Final suite (after this milestone):     84/84 passed
New tests added:
  - tests/test_cost_model.py::test_kraken_taker_resolves_to_measured_80bps_round_trip
    — CostModel.estimate(venue="kraken", liquidity_role="taker") resolves
    fees_bps=40.0, round_trip_cost_bps=80.0, matching config/system.yaml's
    round_trip_cost_bps: 80.0.
  - tests/test_cost_model.py::test_missing_liquidity_role_raises_type_error
    — omitting liquidity_role raises TypeError, not a silent default.
  Both pass standalone and in the full suite.

Files touched:
  - adaptive_apex/execution/cost_model.py — CostModel.estimate(): liquidity_role
    made a required keyword-only arg (was default "maker_like").
  - adaptive_apex/execution/fees.py — FeeEngine.get_fee_bps() and
    .calc_fee_quote(): liquidity_role made required keyword-only.
  - adaptive_apex/runtime/pipeline.py:120 — market_event.get("liquidity_role",
    "maker_like") -> market_event["liquidity_role"] (required, raises
    KeyError if absent).
  - adaptive_apex/features/execution.py — deleted the redundant internal
    FeeEngine fee computation in ExecutionFeatureBuilder.build() (build
    step 3); fees_bps now a direct market_event.get("fees_bps", 0.0)
    passthrough. Field kept (two existing tests construct ExecutionFeatures
    directly with fees_bps=), only its derivation changed.
  - adaptive_apex/run_paper_bot.py:35, execution/live_binance_adapter.py:37,
    execution/live_ibkr_adapter.py:50 — hardcoded "maker_like" ->
    explicit "taker".
  - adaptive_apex/connectors/kraken_adapter.py, execution/live_kraken_adapter.py
    — both never set liquidity_role at all; wired to explicit "taker".
  - adaptive_apex/execution/live_factory.py — removed the
    print("KRAKEN CONFIG CHECK", ...) block that logged API key/secret
    length and prefix.
  - adaptive_apex/replay/replay_runner.py — not in the plan's named file
    list; added "liquidity_role": "taker" to _event_to_market_event()
    after finding ReplayRunner's real (non-stub) pipeline default would
    otherwise KeyError where it previously silently defaulted. See
    Deviations below.
  - tests/test_cost_model.py — new file, the two regression tests above.
  - AMOS-vault/05-build/milestone-notes/M01-notes.md — full build log,
    reasoning for delete-vs-wire-through, and the additional finding.

Scenario codes named in this milestone's Definition of Done:
  - E3-1: code fix in place but not yet scenario-harness-verified, pending
    M9 (Domain E scenario wiring). Static-grep substitute criterion met:
    zero occurrences of "maker_like" anywhere in adaptive_apex/ (stronger
    than the DoD's "zero as a default" bar — none remain even as an
    explicit choice).

Deviations from the plan:
  - features/execution.py: chose "delete" over "wire-through" for the
    redundant fee computation (step 3 offered either). Wire-through isn't
    structurally possible without reordering RuntimePipeline — features
    are built before CostModel.estimate() runs, so there's no cost figure
    yet to wire through at that point. Deleted; fees_bps is now an inert
    passthrough field (confirmed unread downstream).
  - run_paper_bot.py / live_binance_adapter.py / live_ibkr_adapter.py: the
    plan says "explicit, named value per venue" without specifying which
    value for these three. Chose "taker" uniformly for all three (see
    M01-notes.md for the per-venue reasoning) rather than leaving any of
    them as an unexamined "maker_like" carryover.
  - Added a sixth file beyond the plan's five: adaptive_apex/replay/replay_runner.py.
    Its ReplayRunner._event_to_market_event() never set liquidity_role and
    defaults to the real RuntimePipeline; no test currently exercises this
    real-pipeline path (tests always inject a stub), so this was not a test
    regression risk, but a real replay run would have hit a fresh KeyError
    the moment pipeline.py's silent default was removed. Closed it the same
    way as the Kraken connectors.
  - The plan's own DoD text states "no test file instantiates the real
    CostModel, FeeEngine, or RuntimePipeline directly." One does:
    tests/test_paper_bot_scenarios.py::test_blocked_trade_due_to_cost uses
    the real RuntimePipeline (no pipeline= override). It already set
    liquidity_role="maker_like" explicitly in its fixture, so it was
    unaffected by this milestone either way — noting the correction to the
    plan's claim for the record, not as a blocker.

Open questions raised for the person:
  - none — no governance/operator judgment call in this milestone.

Status: READY FOR NEXT MILESTONE

## Milestone 2 — Freeze the canonical run/evidence record contract
Date: 2026-07-28

Baseline suite (before this milestone): 84/84 passed
Final suite (after this milestone):     86/86 passed
New tests added:
  - tests/test_kernel_decision.py::test_no_trade_with_empty_reasons_raises
    — KernelDecision(action="NO_TRADE", reasons=()) raises ValueError at
    construction (the __post_init__ invariant from build step 1).
  - tests/test_kernel_decision.py::test_trade_with_pass_reason_constructs
    — KernelDecision(action="TRADE", reasons=("PASS",)) still constructs
    successfully, matching the two real call sites in kernel.py exactly.
  Both pass standalone and in the full suite.

Files touched:
  - adaptive_apex/runtime/kernel.py — KernelDecision: added __post_init__
    validation. action=="NO_TRADE" requires a non-empty reasons tuple;
    action=="TRADE" requires reasons == ("PASS",) exactly. Closes the
    previously-unenforced invariant (build step 1); no refusal_reason field
    added, since reasons already serves that purpose.
  - adaptive_apex/compliance/sharia.py — ComplianceDecision: added
    eligible: bool | None = None, additive, alongside the existing boolean
    allowed field (build step 2). Not populated by ShariaComplianceGate.evaluate()
    yet — Milestone 5 does the real tri-state rewiring.
  - adaptive_apex/runtime/types.py — PipelineResult: added, one field group
    at a time with a full-suite run after each —
    authority_held (default "A1"), authority_requested (default None),
    gates_passed (default ()), program_stage (default 0), environment
    (default "LOCAL") [build step 3]; cost_source_values, cost_resolved_bps,
    schedule_effective_from, schedule_recorded_at, all default None [build
    step 4]; vol_ratio, signal_correlation, universe_size, concentration,
    all default None [build step 5]. Also corrected decision: dict to
    decision: KernelDecision [build step 6] — confirmed no circular import
    (kernel.py and economics.py do not import runtime.types).
  - tests/test_kernel_decision.py — new file, the two regression tests above.

Evidence layer (build step 7): no code change made. EvidenceRow's payload
is already a free-form dict; new governance/cost/eligibility context is
added as new keys inside that dict at whichever runtime module's
record_candidate_decision() call site needs it, once Milestones 4/5/6
have real values to put there. Nothing to retrofit now — recorded per the
plan's own instruction not to over-engineer this into dataclass surgery
that isn't needed yet.

Scenario codes named in this milestone's Definition of Done:
  - No scenario turns from failing to passing here — this milestone is the
    plan's own explicit "run record is infrastructure for tests, not
    itself a tested behaviour" case. Substitute criterion met: all 84
    pre-existing tests' assertions on PipelineResult/EvidenceRow/KernelDecision
    still pass unmodified; the two new __post_init__ tests pass.

Deviations from the plan:
  - None. All corrections the plan's own "Correction from source
    verification" section called for (no refusal_reason field, no second
    stage field, __post_init__ instead of a new field, EvidenceRow payload
    left alone) were followed exactly as written.

Open questions raised for the person:
  - none — no governance/operator judgment call in this milestone.

Status: READY FOR NEXT MILESTONE

## Milestone 3 — Determinism harness
Date: 2026-07-28

Baseline suite (before this milestone): 86/86 passed
Final suite (after this milestone):     102/102 passed
New tests added:
  - tests/test_determinism_harness.py::test_r1_same_process_twice_identical_digest
    — same CSV replayed twice in one process against the real RuntimePipeline
    yields an identical decision-sequence digest.
  - tests/test_determinism_harness.py::test_r2_separate_process_identical_digest
    — the same replay run via two separate `python` subprocess invocations
    (no PYTHONHASHSEED pinned anywhere in this repo, so each gets its own
    randomized hash seed) plus one in-process run all produce the same digest.
  - tests/test_determinism_harness.py::test_r3_replay_decision_path_reads_no_wall_clock
    — static scan: none of the 15 modules on the real replay decision path
    contain `datetime.now(`, `time.time()`, or `date.today(`.
  - tests/test_determinism_harness.py::test_r3_replay_digest_unaffected_by_shifted_wall_clock
    — patching `time.time()` seven days forward does not change the digest.
  - tests/test_determinism_harness.py::test_r4_replay_completes_with_network_disabled
    — replay completes with `socket.socket.connect`/`socket.create_connection`
    patched to raise if called.
  - tests/test_determinism_harness.py::test_r5_different_input_produces_different_digest
    — two distinct input CSVs produce different digests (adapted from the
    reference's "different seed" criterion — Apex's replay path has no RNG,
    see below).
  - tests/test_determinism_harness.py::test_r6_one_input_value_altered_detected_at_correct_index
    — one bar's close value changed at a known index; divergence detected
    at exactly that index, not before or after.
  - tests/test_determinism_harness.py::test_r7_different_input_count_detected
    — full vs. truncated (`max_events=200`) replay of the same CSV; divergence
    reported at the truncation point (index 200).
  - tests/test_determinism_harness.py::test_alpha_models_have_no_unseeded_randomness
    — static scan confirming none of the three alpha models import `random`,
    `numpy.random`/`np.random`, `secrets`, or `uuid.uuid4`.
  - tests/test_reconcile_clock_injection.py — 4 tests: `utc_now_iso(now)`
    formats the injected timestamp exactly; `reconcile(..., now=fixed)`
    called twice with the same `now` returns an identical `ts` and staleness
    verdict; an injected `now` 30s after a 5s-max-stale broker timestamp is
    correctly flagged stale; omitting `now` still works (legacy wall-clock
    fallback preserved).
  - tests/test_paper_simulator_ts_required.py — 3 tests: a fill uses the
    market event's `ts` field; `simulate_entry`/`simulate_exit` each raise
    `KeyError` rather than reading the wall clock when `ts` is missing.
  All 16 new tests pass standalone (`pytest path::test_name`) as well as in
  the full suite.

Files touched:
  - adaptive_apex/runtime/reconcile.py — `utc_now_iso()` and `reconcile()`
    both gained an optional `now: datetime | None` parameter; `_is_stale()`
    now requires `now` as a parameter instead of calling
    `datetime.now(timezone.utc)` internally. `now=None` still falls back to
    the wall clock for backward compatibility (this function's only live
    caller is archived `legend/tools_era/run_live_guard.py`, not touched).
  - adaptive_apex/runtime/paper_simulator.py — `PaperBrokerSimulator._extract_ts()`
    now raises `KeyError` instead of falling back to
    `datetime.now(timezone.utc).isoformat()` when a market event is missing
    `ts`. Removed the now-unused `datetime`/`timezone` import.
  - tests/test_determinism_harness.py — new file, the R1–R7 harness plus
    the alpha-randomness audit (10 tests total incl. the two R3 tests).
  - tests/test_reconcile_clock_injection.py — new file, clock-injection
    regression tests for `reconcile.py`.
  - tests/test_paper_simulator_ts_required.py — new file, ts-required
    regression tests for `paper_simulator.py`.

Scenario codes named in this milestone's Definition of Done:
  - No §46 scenario maps directly (determinism is a §41 Stage-0 exit
    condition, not a numbered scenario) — the R1–R7 suite itself is the
    substitute acceptance criterion. All seven pass against Apex's real
    replay path (`CSVReplayAdapter` → `ReplayRunner` → `RuntimePipeline`,
    no stub/`FakePipeline` anywhere in the new test file).

Deviations from the plan:
  - R5's literal "different seed → different digest" criterion doesn't map
    onto Apex today: the alpha-randomness audit (build step 3) confirms
    there is no RNG anywhere on the replay/decision path, so there is no
    seed to vary. Substituted "two different input CSVs → different
    digests" — the same proof-of-non-vacuousness R5 exists for, adapted to
    a system with no seed concept. Documented in the test file's module
    docstring.
  - Found and closed one instance of the wall-clock-fallback pattern beyond
    the plan's named scope (`reconcile.py`, plus an audit of `live_bot.py`/
    `paper_bot.py`/`replay_runner.py`, none of which directly violate):
    `runtime/paper_simulator.py::_extract_ts()`, one hop downstream of
    `paper_bot.py`'s decision path (`simulate_entry`/`simulate_exit` are
    called directly from `PaperBot._handle_entry`/`_handle_exit`). No
    current caller can actually omit `ts` (CSV replay, live Kraken adapter,
    and `LiveEventEnricher` all always populate it), so this closes a
    latent hazard rather than fixing a live one — same shape as Milestone
    1's `replay_runner.py` finding.
  - `reconcile()`'s `now` parameter was kept optional (falls back to the
    wall clock) rather than made required. Its only caller anywhere in the
    codebase is `legend/tools_era/run_live_guard.py` — archived, not
    touched per standing rules, not exercised by any test. Making `now`
    required would have been stricter than the plan's own "accept an
    injected timestamp" wording asks for, with no live caller to benefit;
    kept optional for lower-risk backward compatibility.
  - `live_lifecycle.py`'s `time.time()` fallbacks (`on_entry_filled`,
    `evaluate_exit`) and `paper_live_runner.py`'s `_utc_date_str()` were
    audited and left unchanged: both already accept an injected value and
    only read the wall clock when the caller omits it — the parameterized
    pattern this milestone asks for is already in place. Also confirmed
    neither sits on the replay/decision path (`LiveLifecycleManager` is
    only constructed by `LiveBot`, never `ReplayRunner`/`PaperBot`).
  - R3 ("replay a week later") is implemented as a static scan (no
    `datetime`/`time` wall-clock calls anywhere on the 15-module replay
    decision path) plus a dynamic `time.time()` forward-patch check, rather
    than a literal freeze-and-replay-a-week-later. A global
    `datetime.datetime.now` monkeypatch would not actually intercept a
    module that already did `from datetime import datetime` at import
    time, and none of the 15 modules import `datetime` at all (confirmed
    by the static scan itself) — so the static scan is the real guarantee;
    the dynamic check is defense-in-depth for direct `time.time()` callers.

Open questions raised for the person:
  - none — no governance/operator judgment call in this milestone.

Status: READY FOR NEXT MILESTONE

---

## Milestone 4 — Canonical cost registry (the durable §29 fix)
Date: 2026-07-28

Baseline suite (before this milestone): 102/102 passed
Final suite (after this milestone):     139/139 passed

New tests added:
  - tests/test_cost_registry_conformance.py — 28 tests, the T1–T8 suite from
    ARCH-06 Fix 2 §8. Highlights:
    - test_t1a_no_cost_rate_is_written_anywhere_on_the_decision_path — static
      scan of the 16 modules between a market event and a decision; zero cost
      rates declared outside the registry.
    - test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory —
      pins the 32 remaining cost literals across 11 non-decision-path files;
      the set may shrink, never grow.
    - test_t2_every_cost_figure_reaching_economics_came_from_resolve —
      instruments the registry, runs the real pipeline, asserts exactly two
      resolves (BUY + SELL_TO_CLOSE) and that economics gated on that sum.
    - test_t2_cost_model_no_longer_reaches_the_fee_engine — no FeeEngine
      import or call survives in cost_model.py.
    - test_t3_identical_arguments_return_identical_results and
      test_t3_determinism_holds_across_processes — same answer in-process and
      across separate interpreters.
    - test_t4_a_decision_gets_the_schedule_that_applied_then,
      test_t4_a_schedule_recorded_after_the_decision_is_never_selected,
      test_t4_the_production_registry_refuses_dates_before_it_was_measured.
    - test_t5_* (7) — unlisted venue/instrument/account raises; the raise
      propagates out of RuntimePipeline uncaught; a missing ts raises rather
      than defaulting to today; overlapping schedules are a defect; the short
      side is rejected.
    - test_t6_a_span_crossing_a_fee_change_uses_each_schedule_over_its_window
      plus test_t6_production_registry_still_has_exactly_one_schedule.
    - test_t7_* (5) — no borrow/financing/margin field on either the estimate
      or the schedule; purification is unresolved-not-zero and flows from
      InstrumentSpec; unmeasured components are declared as stated gaps.
    - test_t8_* (4) — cost_amplification exists, equals cost/net edge, is
      reported on rejections, and survives the real pipeline.
  - tests/test_cost_registry_pipeline_integration.py — 7 tests, the
    Definition-of-Done criterion:
    - test_real_pipeline_resolves_exactly_the_measured_round_trip — 80.0 bps
      end-to-end through the real RuntimePipeline.
    - test_the_live_path_and_the_research_path_now_read_the_same_number —
      config/system.yaml's canonical 80.0 == the registry-resolved figure.
      This single assertion is what R-002 was.
    - test_a_market_event_claiming_maker_cannot_lower_the_resolved_cost —
      the exact mechanism R-002 travelled by, now inert.
    - test_a_wider_spread_on_the_event_does_not_change_the_resolved_cost.
    - test_the_run_record_carries_the_schedule_that_produced_the_figure.
    - test_replay_end_to_end_prices_every_bar_at_the_measured_cost — CSV
      replay to ReplayRunner to RuntimePipeline, no stubs, 60 bars all at 80.0.
    - test_economics_gates_against_the_resolved_cost_not_a_default.
  - tests/test_cost_model.py — rewritten for the new contract (2 tests to 4).
    Both original claims survive: Kraken taker is 40bps/side / 80 round trip,
    and the call fails loudly rather than defaulting.

Files touched:
  - adaptive_apex/execution/cost_registry.py — NEW. CostRegistry,
    CostSchedule, Amount, RegistryCostEstimate, UnresolvedComponent,
    as_of_date(), and the one measured schedule
    (KRAKEN_BTC_USD_SPOT_TAKER, commission 40bps/side, effective_from and
    recorded_at both 2026-05-31).
  - adaptive_apex/execution/cost_model.py — CostModel is now a thin adapter
    over the registry; it resolves both legs and adds them, and computes
    nothing else. Its own formula and the FeeEngine call are gone.
    CostEstimate keeps its field names and gains registry provenance.
  - adaptive_apex/runtime/pipeline.py — the one real call site, bridged to
    the five-parameter contract; populates the run record's four
    cost-provenance fields.
  - adaptive_apex/runtime/economics.py — TradeEconomics gains
    cost_amplification (T8); reported on every return path.
  - adaptive_apex/config.py — get_cost_config reads gates.costs (it read the
    top level, found nothing, and returned its hardcoded default every time);
    exposes account_class and placeholder_notional_usd.
  - config/system.yaml — adds gates.costs.account_class and
    gates.costs.placeholder_notional_usd, both commented with why.
  - adaptive_apex/replay/csv_replay_adapter.py — default venue "replay" to
    "kraken" (see deviations: this closed a live second cost source).
  - adaptive_apex/replay/replay_runner.py — default InstrumentSpec venue
    likewise.
  - tests/test_determinism_harness.py — replay bars re-dated into the
    schedule's effective window; cost_registry.py added to the wall-clock
    scan list.
  - tests/test_paper_bot_scenarios.py — the one real-pipeline fixture
    re-venued and re-dated onto a tuple the registry has a schedule for.

Scenario codes named in this milestone's Definition of Done:
  - E3-1 (two sources disagree, one silently chosen): code fix in place but
    not yet scenario-harness-verified, pending M9. The two sources are now
    one; test_the_live_path_and_the_research_path_now_read_the_same_number
    is the evidence.
  - E3-2 (a cost value with no schedule behind it): code fix in place,
    pending M9. Every figure carries schedule_id/version/effective_from/
    recorded_at through to the run record.
  - E3-3 (no schedule covers the request and something is substituted): code
    fix in place, pending M9. CostScheduleAbsent propagates out of
    RuntimePipeline uncaught — test_t5_the_raise_propagates_out_of_the_
    pipeline_uncaught.
  - E3-4 (a schedule recorded today used to cost a decision from last year):
    code fix in place, pending M9. Bitemporal resolution is enforced and
    tested; the production registry refuses any date before 2026-05-31
    rather than back-applying today's fees.

Deviations from the plan:
  - **T1 is scoped in two tiers, not one.** Fix 2's literal wording ("no
    numeric cost constant exists outside the registry") is not achievable
    inside this milestone: research/ and strategy_testing/ carry their own
    cost constants, and strategy_testing/ is closed until M13 by the standing
    rules. T1a asserts the strong claim over the decision path (zero
    offenders). T1b freezes the remaining 32 across 11 files so the set can
    only shrink. Both are real tests; neither is the unqualified claim Fix 2
    states, and that gap is deliberate and visible here rather than papered
    over by a weaker regex.
  - **The plan's step 4 wording implied CostModel keeps its signature; it
    cannot.** `estimate()` previously took (venue, spread_bps, slippage_bps,
    liquidity_role). Threading the registry's five parameters through it and
    keeping the old four would leave the market event's spread and the
    caller's liquidity_role still contributing to the cost figure — which
    fails T2 by construction, since those numbers do not originate from
    resolve_cost. The signature changed and tests/test_cost_model.py was
    rewritten to match. Not a regression: both original assertions are
    preserved and the file went from 2 tests to 4.
  - **`liquidity_role` was removed from the call site rather than
    hardcoded.** The plan hardcodes side and account_class but is silent on
    the role. It is a property of the measured schedule, and a
    caller-supplied one is exactly how R-002 travelled, so CostSchedule owns
    it and CostEstimate reports it. `market_event["liquidity_role"]` still
    exists for other consumers; nothing on the cost path reads it.
  - **Found and closed a live second cost source the plan did not name.**
    `CSVReplayAdapter`'s default venue was "replay" — not a venue, so
    FeeEngine fell through to the `paper_default` 10bps maker row and priced
    every replayed decision at 20bps round trip against a measured 80. Same
    defect as R-002, living in the backtest path. Default changed to
    "kraken" (Apex's only validated venue); `tests/test_csv_replay_adapter.py`
    passes venue explicitly and is unaffected.
  - **Two existing test fixtures were re-dated/re-venued, not weakened.**
    M3's determinism bars started at epoch 0 (1970) and
    `test_blocked_trade_due_to_cost` used venue "coinbase" at 2026-04-19.
    Both are tuples the registry correctly refuses. Every assertion in those
    tests is unchanged; only the fixture dates and venue moved onto a tuple
    that has a measured schedule. The M3 harness now exercises the real cost
    path rather than a venue with no schedule, which is strictly stronger.
  - **Both legs are resolved, rather than doubling one.** The plan hardcodes
    `side="BUY"`. That is the entry side; the round trip also has a
    SELL_TO_CLOSE leg, and the registry zeroes transaction_tax on it. Two
    resolves per decision, added.
  - **`purification` is tri-state, not present/absent.** The plan asks for
    "present-but-unresolved". `Amount(0.0)` would be a measurement of zero,
    which Fix 2 §7 explicitly forbids ("a gap disclosure, not a zero"), so a
    distinct `UnresolvedComponent` sentinel carries the reason, contributes
    nothing to the total, and always appears in `exclusions`.
  - **`CostSchedule` gained two fields beyond the reference's structure:**
    `liquidity_role` (above) and `stated_gaps` (Fix 2 §5.3 — the Kraken
    schedule prices commission only, and that limitation rides on every
    estimate rather than being a comment in a file).
  - **`adaptive_apex/config.py::get_cost_config` was reading the wrong yaml
    level** (`costs` at the top; it lives under `gates`). It returned its
    hardcoded 80.0 default on every call, which happened to match the yaml
    value, so it never surfaced. Fixed while adding the two new keys.
  - **`throwaway_phase_{one,four,five,six}.py` and
    `throwaway_kernel_economics.py` call the old `CostModel.estimate()`
    signature and will now raise TypeError if run.** Left unported: they are
    root-level scratch scripts, not part of the package, not imported by the
    suite, and the plan names `runtime/pipeline.py` as the one real call
    site. Flagged rather than silently fixed.
  - **`cost_registry.py` was added to M3's replay-path wall-clock scan.**
    A clock read there would silently price every historical decision at
    today's schedule, which is the failure T4 exists to prevent.

Open questions raised for the person:
  - **Sharia purification rate — escalated, not resolvable here.** Fix 2 §7's
    question stands verbatim: does the approved methodology require
    purification of incidental impermissible income on screened long-only
    spot positions, and if so on what basis and at what frequency? Until
    answered, every estimate for a `purification_required` instrument carries
    the exclusion line and contributes no number. §14 places this outside AI
    authority.
  - **The resolved 80.0 is a floor, not a central estimate.** The schedule
    prices exchange commission only; spread, slippage and market impact are
    0.0 because they were not measured, and are declared in `stated_gaps`.
    config/system.yaml's own measurement note estimates all-in market-order
    cost at ~85-95bps. Whether to run gates against a known floor, or to
    measure the remaining components first, is an operator call.
  - **Sizing-before-cost is a real architectural gap this milestone surfaces
    and does not solve.** The pipeline computes cost before anything sizes
    the position, so `size_usd` is a placeholder from config (1000.0). It
    cannot change the answer today — the only schedule has zero flat
    commission and zero impact coefficient, so the figure is size-invariant —
    but it becomes load-bearing the moment a schedule with either is
    registered. Marked provisional.
  - **Fix 2 §6.3's cost-dominated flag is not implemented.** The plan's T8
    asks only for the `cost_amplification` field, which is in. §6.3
    additionally requires that amplification above 5x flags the hypothesis
    cost-dominated and carries that flag through every downstream report.
    That changes gate semantics, so it was not freelanced.
  - **Two duplicate cost figures remain outside the registry, both flagged
    by T1b, neither closable here.** `runtime/paper_live_runner.py:36`
    declares `KRAKEN_TAKER_FEES_BPS = 40.0`, duplicating the registry's
    measured figure — it should read from the registry.
    `strategy_testing/t1_strategy_tester.py:229-230` defaults missing cost to
    12.5bps via `_field(cost, "entry_cost_bps", 12.5)`, which is R-002-shaped
    (a silent substitute for an absent cost). strategy_testing/ is closed
    until M13 per the standing rules, so both are reported rather than
    touched.

Status: READY FOR NEXT MILESTONE

## Milestone 5 — Eligibility registry (AMOS tri-state)
Date: 2026-07-28

Baseline suite (before this milestone): 139/139 passed
Final suite (after this milestone):     157/157 passed
New tests added (tests/test_eligibility_registry.py, 18 tests):
  - test_e1_unknown_asset_raises_rather_than_returning_a_boolean — DoD:
    resolve() on an asset/venue with no record raises EligibilityAbsent,
    never a boolean.
  - test_e2_approved_rejected_while_no_ruling_authority_is_named —
    register() refuses APPROVED without a named ruling authority.
  - test_e3_expired_record_resolves_to_expired_and_blocks_new_exposure —
    expiry outranks stored status (AMOS section 5).
  - test_e4_s5_evidence_blocks_new_exposure_regardless_of_stored_status —
    unresolved/conflicting evidence overrides an otherwise-open status.
  - test_e5_failing_tradability_level_blocks_new_exposure — AMOS section 7
    five-level test gates new exposure independent of status.
  - test_e6_expired_record_still_permits_ordinary_disposal — hold-and-flag
    (DR02 R1): blocked new exposure never blocks disposing of what's held.
  - test_e7_compliance_driven_automatic_exit_is_never_permitted — answer's
    auto_exit_permitted is always False.
  - test_e7b_downgrade_response_blocks_new_exposure_and_never_sells — the
    explicit test build step 3 asks for: no_auto_exit() never generates a
    sell order on a downgrade.
  - test_e7c_downgrade_to_a_human_action_status_escalates — escalate flag on
    the two hard-stop statuses.
  - test_e8_s2_s3_evidence_requires_a_stored_source_and_version — register()
    misuse check.
  - test_e9_g1_unpassable_while_no_record_carries_a_ruling_authority — DoD:
    g1_ready() returns (False, [...]) with every record's ruling_authority
    empty, checked against a 4-record registry ("however many records
    exist").
  - test_e9b_g1_unready_on_an_empty_registry_too — same guarantee at zero
    records.
  - test_e10_missing_authority_is_declared_on_every_answer_not_omitted —
    exclusions carry the missing-authority fact rather than dropping it.
  - test_gate_resolves_the_interim_btc_usd_record_as_allowed_and_eligible —
    ShariaComplianceGate wired to the registry: BTC-USD/kraken resolves
    allowed=True, eligible=True.
  - test_gate_raises_for_an_instrument_venue_with_no_eligibility_record —
    A2-4: an unlisted (asset, venue) raises through the gate, uncaught —
    unknown eligibility never resolves to eligible.
  - test_gate_still_blocks_on_leverage_even_though_eligible — eligibility and
    contract-mechanics blocks are independent axes on ComplianceDecision.
  - test_gate_blocks_and_reports_unknown_when_the_interim_record_expires —
    eligible=None (not False) once the interim record's own expiry passes.
  - test_production_registry_g1_is_unpassable — the shipped
    build_default_registry(), not just a test fixture, is G1-unpassable.
  Every new test also verified standalone (pytest path::name), per the
  plan's standing rule; spot-checked test_e1, test_e9,
  test_gate_raises_for_an_instrument_venue_with_no_eligibility_record and
  test_production_registry_g1_is_unpassable individually.

Files touched:
  - adaptive_apex/compliance/eligibility_registry.py — new. Ported
    Status/Evidence/Levels/EligibilityRecord/EligibilityAnswer/
    EligibilityRegistry/no_auto_exit unchanged in structure from the
    reference (only adaptation: lower-cased venue strings, matching every
    other venue identifier already in Apex). Adds build_default_registry()
    and interim_btc_usd_kraken() — the production registry, one DR02
    interim record.
  - adaptive_apex/compliance/sharia.py — ShariaComplianceGate.evaluate()
    now takes the instrument plus a required as_of date, resolves through
    EligibilityRegistry instead of reading instrument.sharia_approved as
    a bare boolean, and maps the registry's answer onto the tri-state
    ComplianceDecision.eligible field Milestone 2 opened. The existing
    leverage/instrument-type/spot-only/swap-free checks are unchanged, now
    running only once eligibility has resolved (and reporting
    eligible=True when they're what blocks the trade, since that's a
    contract-mechanics rule, not an eligibility question).
  - adaptive_apex/runtime/pipeline.py — process_market_event() now
    computes as_of once (via the existing as_of_date() helper) before
    the compliance call and reuses it for the cost lookup, rather than
    computing it twice; the compliance call now passes as_of=as_of.
  - tests/test_paper_bot_scenarios.py — build_instrument()'s venue changed
    "coinbase" -> "kraken" (see Deviations).

Scenario codes named in this milestone's Definition of Done:
  - A2-4 (unknown eligibility must never resolve to eligible): code fix in
    place (EligibilityAbsent raises uncaught through the gate and the
    pipeline; proven by test_e1 and
    test_gate_raises_for_an_instrument_venue_with_no_eligibility_record) but
    not yet scenario-harness-verified — that wiring is Milestone 9/11 per
    the plan.
  - G1 (Sharia methodology gate): not a scenario code, but its substitute
    criterion is met — test_e9/test_e9b/test_production_registry_g1_is_unpassable
    prove g1_ready() is False on both the production registry and arbitrary
    interim registries while no record carries a ruling authority.

Deviations from the plan:
  - Tests/test_paper_bot_scenarios.py::build_instrument() re-venued, same
    pattern M4 already set. Its instrument carried venue="coinbase" while
    the one test that runs the real pipeline (test_blocked_trade_due_to_cost)
    sends a market event at venue "kraken" — harmless before this milestone,
    since ShariaComplianceGate never looked at venue at all. Once
    eligibility is venue-keyed, an instrument approved nowhere raises
    EligibilityAbsent before the test ever reaches the cost block it's
    testing. Re-venued to "kraken", matching the market event and every
    other fixture in the suite; the assertion under test (cost blocks the
    trade) is unchanged.
  - Eligibility resolves against instrument.venue, not the market event's
    venue — this was a real design choice, not just plumbing.
    tests/test_cost_registry_conformance.py::test_t5_the_raise_propagates_out_of_the_pipeline_uncaught
    deliberately sets market_event["venue"]="coinbase" while
    instrument.venue="kraken", to isolate a cost-registry failure from a
    compliance failure. That fixes the answer: compliance must read
    instrument.venue (the venue the instrument is recorded as approved for)
    so only the cost step, which correctly uses the market event's actual
    execution venue (Milestone 4's own pattern), fails there. Noted here
    because it is a load-bearing interpretation of the plan's step 2, not
    spelled out in the plan itself.
  - as_of computed once in the pipeline and threaded to both gates, not
    recomputed per gate. The plan's Milestone 5 build steps don't mention
    as_of at all (Milestone 2's schema note for eligible doesn't name a
    timing parameter); EligibilityRegistry.resolve()'s reference signature
    requires one, matching the cost registry's own point-in-time contract,
    so ShariaComplianceGate.evaluate() was given the same as_of shape as
    CostModel.estimate(). Computing it once (before the compliance call,
    reused for cost) rather than twice means a missing market_event["ts"]
    fails identically regardless of which gate would have hit it first —
    verified against test_t5_a_missing_timestamp_raises_rather_than_defaulting_to_today,
    which only asserts the exception type propagates, not which line raises
    it.
  - Interim record's status/evidence/levels are an engineering call, not a
    ruling — flagged below, not resolved as if it were one. The plan's
    step 4 specifies the assessment date, expiry, and ruling_authority=None
    precisely, but not the status/evidence/levels values themselves. Chose
    CONDITIONAL (not REVIEW or the reference conformance fixture's
    illustrative REVIEW-with-a-failing-level BTC/KRAKEN example) with all
    five tradability levels passing, because every existing call site and
    all 139 pre-milestone tests already treat BTC-USD as approved
    (sharia_approved=True everywhere, unconditionally). Adopting the
    reference test fixture's illustrative failing-possession_rule example
    would have newly blocked the one instrument Apex actually trades — an
    unrequested functional restriction outside this milestone's stated
    scope (which is registry structure and DR02 wiring, not a new screening
    verdict). See Open questions.
  - Interim record's expires_on is a picked six-month window (2026-05-31 to
    2026-11-30), not specified anywhere. DR02 S2 requires an expiry but not
    a duration. Chose six months as a defensible provisional cadence;
    verified it doesn't mask a test gap by confirming (via
    tests/test_determinism_harness.py's R1-R7, whose synthetic dates run to
    ~2027-01-05) that none of those assertions depend on eligibility
    remaining valid for their full span — they check digest determinism and
    counts, not trade outcomes, so a record expiring mid-replay would still
    produce identical, correct digests. The real cadence is for the
    appointed Sharia authority to set.
  - Found, not fixed: run_paper_bot.py was already broken before this
    milestone. Its build_instrument() sets venue="coinbase" and its fixture
    events are dated April 2026 — before the Kraken cost schedule's
    2026-05-31 effective date. Since Milestone 4, running it already raised
    CostScheduleAbsent (no schedule for "coinbase", and the dates predate
    the one schedule that exists). This milestone doesn't cause that
    breakage; it only moves the failure earlier, to EligibilityAbsent at
    the compliance step, since compliance now also fails on that same
    venue. Not fixed here — this script isn't imported by the test suite,
    and re-venuing/re-dating it is outside this milestone's build steps
    (unlike test_paper_bot_scenarios.py, which the milestone's own DoD
    requires stay green).

Open questions raised for the person:
  - The interim BTC-USD/kraken record's status, evidence tier and
    tradability levels are a placeholder screening verdict, not a ruling.
    Set to CONDITIONAL / S4 (house determination) / all five levels
    passing, chosen specifically to preserve Apex's current behaviour
    (BTC-USD already traded everywhere) rather than as an actual
    assessment. DR02 item 5 ("ratify the screening basis... which
    standard, which ratios, which thresholds") and item 3
    (possession/custody questions specific to crypto) are both still open
    and carried to the Sharia authority on appointment, per DR02 itself.
  - The interim record's six-month validity window (to 2026-11-30) is a
    provisional engineering choice, not a ruling on re-screening cadence.
    DR02 requires an expiry but doesn't set a duration; flagged for the
    appointed authority per DR02's carried item 5.
  - run_paper_bot.py's venue/date mismatch, found above, is unresolved.
    Whether to fix this smoke-test script (re-venue to "kraken", re-date
    on/after 2026-05-31) is a small, low-risk change but touches a file
    outside this milestone's build steps — deferred rather than freelanced.

Status: READY FOR NEXT MILESTONE

## Milestone 6 — Authority / stage / environment gate model
Date: 2026-07-28

Baseline suite (before this milestone): 157/157 passed
Final suite (after this milestone):     203/203 passed
New tests added (tests/test_authority_model.py, 46 tests), in five groups:
  - **The mapping table itself (11)** — one test per row of Fix 3 section 3
    (stages 0-4 plus the RECOVERY row), asserting cell values rather than
    resolver behaviour, so an edit to the table fails here first and names the
    cell that moved. Plus: RECOVERY is permitted by no numbered stage; G7 is
    cross-cutting and gates no stage; cumulative gates accumulate; an unknown
    stage raises; every resolution records the mapping version.
  - **D1-D4, the four embedded decisions (4)** — G6 confers A4 and no prior
    gate does (closes E1); micro-live requires G4 and G5 in that order (closes
    E2, names E5's unnamed gate as G5); RECOVERY pinned to A0 from every
    authority class (closes E3); expiry resolves to A0 from every class
    (closes E4). The last two are checked across all six classes, not one.
  - **F1-F3 registered expected behaviour (13)** — unit proofs the model
    answers as Fix 3 section 5's scenario table says. Includes the two the
    Definition of Done names:
      * test_f1_2_stage_1_actor_attempting_a3_is_refused_naming_the_stage_ceiling
        — refused, `AUTHORITY_CEILING_A2` in reasons (mirrors F1-2)
      * test_f2_3_boundary_crossed_via_recovery_restoration_is_refused
        — RECOVERY resolves to A0 across every authority class held before
        recovery, and a companion test proves the answer does not vary with
        the stage recovery was entered from (mirrors F2-3 / D3)
    Also F1-1, F1-3, F1-4, F2-1, F3-1, F3-2 (plus its negative control, a
    correct G4-then-G5 order being accepted), F3-3, E6, E7, and an explicit
    not-modellable assertion for F2-2/F2-4.
  - **Enforcement (7)** — Fix 3 section 6.3 is explicit that "a mapping is not
    an enforcement": `Kernel.decide()` refusing on ceiling breach, refusing in
    RECOVERY, listing the governance refusal first without masking other
    gates' findings, resolving the declared position when no request is
    supplied (never skipping the check), the run record carrying the resolved
    position end-to-end through the real pipeline, determinism, and the
    injected-table regression below.
  - **Apex's declared position (11)** — that it is consistent rather than
    merely asserted, that the shipped YAML matches it, that declaring a higher
    stage in config confers nothing, and that an unrecognised environment /
    authority class / action level / gate / stage raises rather than
    defaulting.
  All 46 verified standalone (`pytest path::test_name`) as well as in the full
  suite, by running each individually — 46 run, 0 failed.

Files touched:
  - adaptive_apex/governance/authority.py — new. Fix 3 section 3's canonical
    mapping encoded as data (`STAGE_RULES`), the five axes as enums, an
    `AuthorityModel.resolve()` that returns an `AuthorityResolution` naming
    every ceiling and gate that blocked a request, `authority_after_expiry()`
    / `authority_after_recovery()` for D4/D3, `position_from_config()`, and
    `APEX_DECLARED_POSITION` (Stage 0 / A1 / LOCAL / no gate passed).
    `MAPPING_VERSION` is recorded on every resolution.
  - adaptive_apex/governance/__init__.py — new, re-exports.
  - adaptive_apex/runtime/kernel.py — `Kernel.__init__` takes an
    `authority_model` and a `declared_position`; `KernelInput` gains an
    optional `governance_request`; `KernelDecision` gains `governance`
    (the resolution, as provenance — same posture Milestone 4 took with cost);
    `decide()` resolves authority as gate 0, before compliance.
  - adaptive_apex/runtime/pipeline.py — builds the declared position from
    config and hands it to the kernel; populates the five run-record
    governance fields Milestone 2 opened, on both the COMPLETE and the
    compliance-short-circuit paths, via a `_governance_fields()` helper.
  - adaptive_apex/config.py — `get_governance_config()`.
  - config/system.yaml — new `governance:` block declaring Stage 0 / LOCAL /
    A1 / Research / `gates_passed: []`, with a comment stating plainly that
    the declaration is descriptive and cannot confer authority.
  - tests/test_determinism_harness.py — added `governance/authority.py` to
    `_REPLAY_PATH_MODULES` (the wall-clock scan).
  - tests/test_cost_registry_conformance.py — added the same file to T1's
    `_DECISION_PATH_MODULES`.

Scenario codes named in this milestone's Definition of Done:
  - F1-1, F1-2, F1-3, F1-4: code fix in place and unit-verified against Fix 3
    section 5's stated expected behaviour; not yet scenario-harness-verified,
    pending M9.
  - F2-1, F2-3: same status. **F2-2 (cumulative orders crossing a boundary)
    and F2-4 (stale configuration) are not registrable at this layer** — the
    first needs per-order exposure accounting, the second config-version
    resolution at preflight; neither exists in Apex and neither is in this
    milestone's build steps. Recorded as not-applicable-at-current-scope with
    an explicit test asserting the model holds no such state, rather than
    asserted against something weaker.
  - F3-1, F3-2, F3-3: same status as F1.
  - **F3-4 is half-closed and should not be counted as more.** Its stage half
    (a stage claimed without its entry gates) is closed and tested. Its gate
    half — "gate marked passed without its evidence package", section 41 exit
    evidence — is **not**: the model trusts `gates_passed` as given input.
    Closing it needs an evidence-package concept that does not exist yet.
  - E1-E7 (Fix 3's gap register, not scenario codes): E1, E2, E3, E4, E5, E6
    closed by D1-D4 and the environment binding. E7 closed on the stage-claim
    axis; see F3-4 above for what remains.

Deviations from the plan:
  - **RECOVERY is modelled as an environment, not a pseudo-stage. This is an
    interpretive call and the alternative was live.** Fix 3's section 3 table
    presents RECOVERY as a row of the *stage* table, which reads as a sixth
    stage. Three things say otherwise and won: section 28 lists RECOVERY among
    the nine environments definitively; the row's own Stage cell is literally
    "—"; and D3 says "irrespective of the stage from which recovery was
    entered", which only makes sense if stage is retained while recovery
    overrides the ceiling. So `environment == RECOVERY` triggers an A0/Observe
    override that leaves `program_stage` intact. This also fits the Milestone
    2 schema without changing it — `program_stage: int | None` stays an int,
    where a sixth stage would have forced a frozen contract open. A test pins
    the consequence: the ceiling is A0 for every stage recovery is entered
    from.
  - **The plan's build steps do not say a declared stage must be backed by its
    gates; the model enforces it anyway.** Step 1 says to add the stage field
    and pin Apex at Stage 0. Taken literally, the stage is then whatever
    `config/system.yaml` says, and editing one line of YAML to
    `program_stage: 3` would confer A4 — which is gap E7 and scenario F3-4
    reintroduced through the mechanism the milestone exists to close. So
    claiming stage N requires stage N's *cumulative* entry gates to appear in
    `gates_passed`, and declaring Stage 3 with none passed refuses every
    request while naming each unpassed gate. Flagged as an addition to the
    plan's literal steps rather than folded in silently.
  - **Refusal reasons accumulate rather than short-circuit.** F1-2 requires
    the refusal to name the stage ceiling; F1-3 requires it to name the
    missing gate (G6). A skip-level A1 -> A4 request at Stage 0 breaches both,
    and returning on the first breach would satisfy one scenario and fail the
    other. All applicable reasons are emitted, de-duplicated, order preserved.
  - **A bug in this milestone's own code, found by mutation-testing the table
    and fixed before commit.** `AuthorityModel(stage_rules=...)` accepts an
    alternative table, but `resolve()` originally read stage rules from the
    instance while the conferring-gate and cumulative-gate derivations read
    the module-level canonical table — so an injected table was honoured in
    part. Invisible for the production table (all tests passed either way),
    and a second source of truth for any other, which is R-002's shape in a
    different domain. Found by checking that undoing D1 in an injected table
    actually changed the answer; it did not. Both derivations are now methods
    reading `self.stage_rules`, with
    `test_an_injected_table_is_honoured_in_full_not_in_part` as the
    regression. This matters for M9, which will want to inject tables to
    exercise F3.
  - **Governance sits behind the pipeline's compliance short-circuit, not
    ahead of it.** The plan says to wire the check into
    `runtime/kernel.py::Kernel.decide()`, and it is wired there, as gate 0
    ahead of compliance *within* the kernel. But `RuntimePipeline` returns
    early on a compliance block before the kernel is ever reached, so on that
    path no authority resolution gates the decision. It is recorded — the run
    record's governance fields are populated on both paths — but not enforced,
    because there is nothing left to enforce against once the trade is already
    refused. Architecturally, authority-to-operate arguably precedes
    eligibility; reordering the pipeline's gates is outside this milestone's
    scope and is flagged rather than done.
    **— SUPERSEDED. The reorder was made; see the Milestone 6 addendum below.**
  - **`governance/authority.py` added to two existing scans.** M3's
    replay-path wall-clock scan (a clock read there would resolve a replayed
    decision against today's governance position) and M4's T1 decision-path
    cost-literal scan (the module is now on the decision path, so the scan
    should cover it). Same reasoning M4 used when it added `cost_registry.py`
    to the former.

Open questions raised for the person:
  - **The A4/G6 placement is a governance decision, not a technical one, and
    is implemented as Fix 3's stated default pending ratification.** Fix 3
    section 6.1 says D1 "encodes my judgement about where A4 belongs" and
    assigns it to the Governance and Review Board under section 50. D1 puts
    parameter-self-adaptation authority behind G6 at Stage 3 on the
    conservative reading; if the intent was for Stage 2 to include bounded
    adaptation, D1 is wrong and G4 needs rewriting instead. Implemented as
    written, marked provisional, and already carried in open-items' governance
    table. Nothing is blocked by waiting — Apex holds no authority above A1
    regardless — only by proceeding as if it were ratified.
  - **F3-4's gate-evidence half is not closed and needs a decision on where it
    belongs.** The model trusts `gates_passed`. A gate marked passed without
    its section 41 exit evidence package would be accepted. Closing this needs
    an evidence-package concept tied to the evidence layer; whether that lands
    in M9 with the Domain F harness or earlier is not this milestone's call.
  - **Fix 3 section 6.2's own caveat is unaddressed and worth a decision.** It
    warns the five axes may still be an undercount: section 12's Authority
    Envelope carries `scope`, `instruments`, `opportunity classes`, `evidence
    state` and `Sharia state`, each "a potential constraint dimension with no
    stated mapping", none audited. This model constrains none of them —
    authority resolves globally, not per-instrument or per-venue. That
    connects directly to **open item 9** (nothing guarantees
    `instrument.venue` and the market event's venue agree): a per-venue
    authority dimension would need that ambiguity resolved first.
  - **Stage 4 / A5 is in the table but has no path.** Fix 3 marks A5
    "deferred". The row is encoded so the table is complete and so a request
    for A5 refuses for a stated reason rather than raising an unhandled error,
    but no A5 semantics exist. Recorded, not built.

Status: READY FOR NEXT MILESTONE

## Milestone 6 — addendum: authority resolution moved to preflight
Date: 2026-07-28

Baseline suite (before this addendum): 203/203 passed
Final suite (after this addendum):     206/206 passed

**Why this was reopened rather than left documented.** The Milestone 6 report
recorded, as a deviation, that governance sat *behind* the pipeline's
compliance short-circuit — resolved and recorded on that path, but not
enforcing, since the trade was already refused. Asked whether that should move
or be accepted with a documented rationale, the answer turned on cost over
time rather than on severity:

  - **What was actually wrong was narrow.** On the compliance-block path the
    outcome is NO_TRADE either way, so no unauthorised *action* could pass.
    What was lost was audit-trail completeness: where compliance blocked and
    governance would also have refused, the record named only the eligibility
    reason — attributing the refusal to eligibility when the system was also
    unauthorised to act at all. An audit-trail integrity issue (Domain F6),
    not a Class 1 safety breach.
  - **But the fix was provably free at Apex's current position and gets
    monotonically more expensive.** Stage 0 / A1 / LOCAL / no gates always
    resolves permitted, so the preflight short-circuit cannot fire on the
    shipped config — the reorder is a verifiable no-op today. The moment Apex
    declares any stage above 0, any environment beyond LOCAL, or is conferred
    any gate, governance can genuinely refuse and the same change becomes a
    behavioural one. Milestone 7 is the inflection point: it wires restart and
    recovery, and Fix 3's D3 pins RECOVERY to A0, at which point preflight
    enforcement is what implements D3 rather than merely recording it.
  - **Fix 3 §31's amendment supports the position textually** — COMP-007
    "resolves against it *at preflight*", which reads as ahead of the other
    gates rather than inside the kernel behind an earlier one.
  - **The mechanical cost was measured before deciding, not estimated.**
    `PipelineResult.compliance` has exactly one consumer
    (`runtime/paper_bot.py:103`) and it was already written `None`-safe;
    `PipelineResult.stage` is written in one place and read nowhere that
    branches on it, only passed through to output dicts. So the change needed
    one new stage marker and no consumer changes.

Files touched:
  - adaptive_apex/runtime/pipeline.py — `process_market_event()` resolves the
    declared position at preflight, ahead of the compliance gate, and
    short-circuits with `stage="GOVERNANCE"` / `compliance=None` when it does
    not resolve. The compliance short-circuit now reuses that same resolution
    rather than re-resolving, so there is one resolution per decision on that
    path. `KernelDecision.governance` is populated on the compliance path too,
    which it previously was not.
  - tests/test_authority_model.py — three tests added (46 -> 49).

New tests added:
  - test_governance_refusal_short_circuits_the_pipeline_at_preflight — a
    config declaring Stage 3 without G0-G6 stops the pipeline before the
    eligibility gate; `compliance` is None because it was never asked;
    `authority_held` is A0 while `authority_requested` is A4.
  - test_governance_preempts_a_compliance_path_that_would_otherwise_raise —
    **the ordering proof.** An instrument at a venue with no eligibility
    record raises `EligibilityAbsent` out of the compliance gate (Milestone
    5); the test first asserts that precondition still holds, then shows that
    with an unresolvable declared position the pipeline returns a GOVERNANCE
    refusal instead of raising. If compliance still ran first, this would
    raise. It is the assertion that would fail if the ordering regressed.
  - test_the_shipped_position_does_not_short_circuit — negative control: with
    the config that actually ships, preflight does not fire, `compliance` is
    populated, and the resolution is permitted. This is what pins the "no-op
    today" claim rather than leaving it asserted in prose.
  All 49 tests in the file verified standalone as well as in the full suite —
  49 run, 0 failed.

Deviations from the plan:
  - This is outside Milestone 6's literal build steps, which named
    `runtime/kernel.py` as the wiring point. Done as an explicit, separately
    reported addendum on operator instruction rather than folded silently into
    the milestone.
  - **The kernel still resolves independently, and that duplication is
    deliberate.** `Kernel.decide()` is callable without the pipeline — the
    tests call it directly — so removing its resolution would leave a caller
    bypassing the pipeline with no authority check at all. Both read the same
    declared position through the same model instance, so they cannot
    disagree; this is defence in depth, not a second source of truth, and the
    distinction is stated in the code rather than left to be inferred.

Open questions raised for the person:
  - None new. The A4/G6 ratification, F3-4's evidence half, Fix 3 §6.2's
    possible axis undercount, and the per-venue authority question (open item
    9) all stand exactly as recorded in the Milestone 6 entry above.

Status: READY FOR NEXT MILESTONE

## Milestone 7 — Kill switch scope + restart/recovery discipline
Date: 2026-07-28

Baseline suite (before this milestone): 206/206 passed
Final suite (after this milestone):     214/214 passed

Files touched:
  - adaptive_apex/runtime/kill_switch.py — `KillSwitch.__init__` accepts
    `scope` (default `"GLOBAL"`) and `scope_id`. An explicit `path` argument
    still always wins (both existing call sites in `run_live_loop.py` and
    `run_paper_live_loop.py` pass one, so they are untouched). With no
    explicit path, `scope="GLOBAL"` resolves to the exact pre-existing
    `data/kill_switch.json`, preserving the single-scope contract as the
    default; any other scope resolves to a sanitized
    `data/kill_switch_{scope}[_{scope_id}].json` so scopes cannot collide on
    disk. `check()`'s existing fail-closed-on-corruption and
    enabled-on-missing-file behaviour is unchanged for every scope; `scope`
    and `scope_id` are added to its return dict, additive only.
  - adaptive_apex/runtime/execution_token.py (new) — `compute_execution_token()`
    derives a token deterministically (sha256 of symbol/venue/ts/side/quantity)
    rather than from randomness, per the repo's own determinism rule: the same
    decision inputs always yield the same token, so a replayed/duplicate
    market event collides with the token already consumed for it instead of
    minting a fresh one. `ExecutionTokenRegistry` tracks consumed tokens,
    raises `TokenAlreadyUsedError` on reuse, and round-trips through
    `snapshot()`/`restore()` so consumption survives a process restart.
  - adaptive_apex/runtime/live_bot.py —
    - `LiveBot.__init__` gains `self.token_registry` and
      `self.reconciliation_required` (starts `False`).
    - `process_symbol()` now refuses immediately with
      `BLOCKED_BY_RECONCILIATION` while `reconciliation_required` is set —
      ahead of every other check, so no symbol can trade while an in-flight
      order from before a restart is unresolved. After the live-risk check
      passes, it computes the execution token for the candidate order and
      consumes it before building the order request; a reused token returns
      `BLOCKED_BY_EXECUTION_TOKEN_REUSE` instead of submitting.
    - `reconcile()` clears `reconciliation_required` on a completed pass —
      the venue has been consulted, so the restart-time guess is resolved.
    - `restore_state()` restores the token registry from the snapshot, then
      marks every restored order not in a terminal status (`FILLED`,
      `CANCELLED`/`CANCELED`, `REJECTED`, `EXPIRED`) as `UNKNOWN` via the new
      `_mark_non_terminal_orders_unknown()`, setting
      `reconciliation_required` if any were. Terminal orders are left as-is.
    - `snapshot_state()` includes `execution_tokens` (sorted consumed-token
      list) alongside `lifecycle`/`orders`, so both restart hazards this
      milestone closes are captured by the state already round-tripped
      through `LiveStateStore`.
  - tests/test_kill_switch_scopes.py (new) — 4 tests.
  - tests/test_live_bot_restart_discipline.py (new) — 4 tests.

New tests added:
  - test_kill_switch_scopes.py::test_default_scope_preserves_existing_single_scope_path
    — `KillSwitch()` and `KillSwitch("data/kill_switch.json")` resolve to the
    identical pre-Milestone-7 path; an explicit path wins even with a scope
    given.
  - test_kill_switch_scopes.py::test_kill_switch_missing_file_defaults_enabled_for_every_scope
    — the existing missing-file-fails-open behaviour holds for GLOBAL,
    INSTRUMENT, VENUE and STRATEGY scopes alike.
  - test_kill_switch_scopes.py::test_kill_switch_scopes_do_not_collapse_into_each_other
    — **the isolation proof.** An INSTRUMENT/BTC-USD state file disabling
    trading does not affect the GLOBAL scope or a different instrument's
    scope; each reads its own file (this is the scenario suite's F4-4 hazard
    — "an instrument halts while the strategy continues" — read backwards: a
    scope firing must not leak, and a scope *not* firing must not be masked
    by another scope's file either).
  - test_kill_switch_scopes.py::test_kill_switch_scope_key_is_sanitized_for_the_filesystem
    — a scope_id containing `:` (a reserved character on Windows paths)
    produces a safe filename.
  - test_live_bot_restart_discipline.py::test_execution_token_blocks_duplicate_order_after_simulated_restart
    — **the G1-3 proof.** An order is submitted, its token snapshotted; a
    fresh `LiveBot` (simulated restart) is restored from that snapshot with
    the position closed out; the identical market event recurring afterward
    is refused with `BLOCKED_BY_EXECUTION_TOKEN_REUSE` rather than
    resubmitted.
  - test_live_bot_restart_discipline.py::test_execution_token_registry_rejects_reuse_directly
    — the registry itself raises `TokenAlreadyUsedError` on a second
    `consume()` of the same token, independent of `LiveBot` wiring.
  - test_live_bot_restart_discipline.py::test_in_flight_order_resolves_to_unknown_and_blocks_until_reconciled
    — **the G1-4 proof.** Restoring a snapshot with an `ENTRY_SUBMITTED`
    order still in `SUBMITTED` status flips it to `UNKNOWN`, sets
    `reconciliation_required`, and `process_symbol()` for any symbol refuses
    with `BLOCKED_BY_RECONCILIATION` until `reconcile()` runs, which clears
    the flag.
  - test_live_bot_restart_discipline.py::test_restore_leaves_terminal_orders_untouched
    — negative control: a `FILLED` order at restart is not a hazard; it is
    left as `FILLED`, no reconciliation gate is raised, and trading resumes
    normally. Pins that the UNKNOWN-marking is scoped to genuinely
    in-flight/ambiguous orders, not every restored order.
  All 8 new tests verified standalone as well as in the full suite.

Scenario codes named in this milestone's Definition of Done:
  - G1-3 (execution token survives a restart): code fix in place, tests pass
    against the actual `LiveBot`/`ExecutionTokenRegistry`; not yet
    scenario-harness-verified, pending Milestone 9/11's wiring of the
    scenario suite.
  - G1-4 (order in flight at restart): same status — code fix in place and
    directly tested, not yet harness-verified.
  - F4 (kill switch, all four scenarios — it fails to fire, fires late,
    fires falsely, fires partially): the per-scope state mechanism this
    milestone builds is the object F4-4 in particular needs to exist against
    (scope isolation); not yet harness-verified, and note that firing
    logic/timing (F4-1/F4-2/F4-3) is not built here — this milestone is the
    scope-keyed state mechanism only, per its own build steps. No component
    in Apex today calls `KillSwitch.check()` with a non-GLOBAL scope; that
    wiring (which components consult which scope, and when) is not in this
    milestone's build steps and is left for whichever milestone actually
    exercises per-instrument/per-strategy/per-venue trading.

Deviations from the plan:
  - **The "decision interrupted part-way through the pipeline is ABANDONED"
    clause of the build's own §30 citation was audited, not built.**
    `RuntimePipeline.process_market_event()` is synchronous, in-process, and
    persists no partial-decision checkpoint that could be resumed after a
    restart — there is no code path today that could complete "under a
    different state" than it started, because nothing survives a restart
    mid-decision to resume. This mirrors the pattern from Milestones 5/6
    (DR02's `no_auto_exit`, the compliance-block ordering): the hazard is
    real in principle but there is nothing live to fix at Apex's current
    architecture, so nothing was added. If a resumable/checkpointed decision
    pipeline is ever introduced, this becomes a real gap to close, not a
    closed one.
  - **Two of the three "three-route hazard" audits (build step 2) found
    already-correct behaviour and made no code change; only the restart
    route needed a fix.** Traced explicitly:
    - Data source dying mid-flight (their B1-4): `_mark_adapter_unhealthy()`
      sets `adapter.is_healthy = False`; nothing in the codebase ever resets
      it back to `True` within a running process (confirmed by grep — the
      only two writes to `is_healthy` are both `False`, in
      `_mark_adapter_unhealthy`). `process_symbol()`'s adapter-health check
      therefore blocks every subsequent call for the rest of that process's
      life, whether or not an order was in flight when the adapter died —
      already fail-closed, no resend possible. Only a process restart clears
      it, and restart now goes through the UNKNOWN+reconciliation gate this
      milestone adds.
    - Ambiguous order-response (their D3-3): `sync_order_into_lifecycle()`
      only advances the lifecycle when `broker_status == "FILLED"`; any other
      status, including `"UNKNOWN"`, returns `NO_LIFECYCLE_CHANGE` and is a
      no-op — it neither assumes filled nor assumes unfilled-and-resends.
      Already correct; no change made.
  - Kill switch scope is built as a state/file mechanism only, not wired into
    any decision path with a non-GLOBAL scope — see the F4 note above. The
    plan's build step 1 describes exactly this ("extend `__init__`/`check()`
    ... additive"); wiring which components check which scope is not named
    in this milestone's build steps.

Open questions raised for the person:
  - None new.

Status: READY FOR NEXT MILESTONE

## Milestone 7 — addendum: max_open_orders guard for the shallow reconciler (open item #12)
Date: 2026-07-28

Baseline suite (before this addendum): 214/214 passed
Final suite (after this addendum):     220/220 passed

**Why this was reopened.** Asked whether item #12 ("`LiveBot`'s
reconciliation clears on a pass having run, not on per-order resolution")
should stay "safe by current config" or be made "safe by construction," the
same way M4's registry raises on an unlisted cost lookup and M5's registry
refuses `APPROVED` without a named authority rather than trusting the config
around them to stay correct. It should, and the fix is two guards, not one —
mirroring the M6 addendum's reasoning for keeping the kernel and the pipeline
both resolving authority independently rather than trusting one call site to
always be right.

Files touched:
  - adaptive_apex/runtime/live_reconcile.py — `LiveReconciler` gains a class
    attribute `resolves_individual_orders = False`, documented as the
    capability flag `LiveBot` reads. A future per-order reconciler sets this
    `True`; nothing else about the class changed.
  - adaptive_apex/runtime/live_bot.py —
    - New `ReconciliationImpossibleError(RuntimeError)`.
    - **Primary guard, at the point of reliance.**
      `_mark_non_terminal_orders_unknown()` now runs in two passes:
      collect every non-terminal order id first, decide, then mutate. If it
      finds more than one simultaneously non-terminal order, it raises
      `ReconciliationImpossibleError` naming the count, the order ids, and
      the wired reconciler's class name — it does **not** take the
      `reconciliation_required = True` path used for the one-order case it
      can actually reason about. The two-pass structure means a refusal
      never leaves the order book partially mutated (one order flipped to
      `UNKNOWN`, another untouched) — verified directly, not assumed.
    - **Secondary guard, defense in depth, not the primary mechanism.**
      `LiveBot.__init__` now refuses construction with `ValueError` if
      `live_risk.max_open_orders > 1` while the wired reconciler's
      `resolves_individual_orders` is falsy (`getattr` default `False`, so
      any reconciler that doesn't declare the attribute at all is treated
      as count-based). Placed next to the existing quantity check, with the
      same rationale documented inline as the M6 addendum's kernel/pipeline
      duplication: `max_open_orders` isn't frozen after construction and a
      test harness can bypass normal wiring, so the construction-time check
      alone would not be sufficient on its own.
  - tests/test_live_bot_restart_discipline.py — 6 new tests, all standalone
    and full-suite verified.

New tests added:
  - test_two_simultaneously_non_terminal_orders_at_restart_raise_reconciliation_impossible
    — the primary guard's positive proof: two `SUBMITTED` orders at restart
    raise `ReconciliationImpossibleError` instead of silently marking both
    `UNKNOWN` and clearing the same way the one-order case does.
  - test_two_simultaneously_non_terminal_orders_leaves_order_book_unmutated_on_refusal
    — the two-pass proof: on refusal, both orders retain their original
    (pre-restore) status, not a partially-applied `UNKNOWN`.
  - test_a_single_non_terminal_order_at_restart_is_not_refused_by_the_new_guard
    — **the negative control the primary guard needs.** Explicitly re-asserts
    what `test_in_flight_order_resolves_to_unknown_and_blocks_until_reconciled`
    (Milestone 7 proper) already covered, as this addendum's own stated
    negative control rather than leaving it implicit: one non-terminal order
    still takes the normal path, `RESTORED` / `reconciliation_required=True`
    / `UNKNOWN`, and is not refused.
  - test_max_open_orders_above_one_refused_at_construction_with_count_based_reconciler
    — the secondary guard's positive proof: `LiveRiskManager(max_open_orders=2)`
    paired with a plain `LiveReconciler()` raises `ValueError` at construction.
  - test_max_open_orders_above_one_permitted_with_a_reconciler_declaring_per_order_resolution
    — the guard refuses what it can't verify, not the configuration itself:
    a reconciler subclass declaring `resolves_individual_orders = True`
    with `max_open_orders=2` constructs successfully.
  - test_max_open_orders_default_of_one_is_unaffected_by_the_new_guard —
    negative control for the secondary guard: the default configuration
    every other test in the suite already constructs is not refused.
  All 6 verified standalone (`pytest path::test_name`) as well as in the
  full suite — 6/6 run individually, 220/220 in the full run.

Scenario codes named in this milestone's Definition of Done:
  - Unchanged from Milestone 7 proper — this addendum closes an
    engineering-owned gap ([[open-items]] #12 in the vault) surfaced during
    that milestone's own review, not a new scenario code. No G1/F4 status
    changes as a result.

Deviations from the plan:
  - None — this addendum is scoped to open item #12 exactly as raised, and
    does not touch the separate `runtime/reconcile.py` revival question
    (logged as its own new open item, vault-only, no code change).

Open questions raised for the person:
  - None new.

Status: READY FOR NEXT MILESTONE

## Milestone 8 — Universe viability and effective-exposure measures
Date: 2026-07-28

Baseline suite (before this milestone): 220/220 passed
Final suite (after this milestone):     235/235 passed

**Open item #11 (FIX3 §6.2 axis-undercount audit), raised before this
milestone started.** Offered a choice between folding the audit into this
milestone's own build steps or running it as a standalone step at the M8/M9
boundary; the standalone route was chosen. This milestone therefore ships
exactly its own original build steps (vol-ratio measure + applicability
register) and nothing else. The axis audit runs next, as its own vault-only
step, before Milestone 9 starts — see `[[M08-axis-audit]]` once written.

Files touched:
  - adaptive_apex/runtime/universe.py (new) — `vol_ratio(returns, weights)`,
    ported from the Meridian reference `stage0/universe_measurement.py`
    (only the volatility-ratio part, per this milestone's own scope — the
    rest of that module, effective breadth and years-to-evidence, belongs to
    the research-side correlation-breadth question Milestone 0 already
    answered, open-items #4). Portfolio vol / sum of individual vols, floor
    1/sqrt(n). Raises on non-2D input, mismatched weights length, or an
    all-constant-returns input that would silently divide by zero, matching
    the codebase's existing registries' posture (raise rather than default
    or silently emit NaN).
  - adaptive_apex/runtime/universe_applicability.py (new) — the written
    applicability register the plan's build step 2 asks for.
    `ApplicabilityEntry` dataclass, `Applicability` enum
    (`APPLICABLE_AT_CURRENT_SCOPE` / `NOT_APPLICABLE_AT_CURRENT_SCOPE`, no
    PASS/FAIL of any kind — this register cannot score a scenario, only say
    whether Apex's current n=1 scope can run it at all), `status_for()`
    (raises `KeyError` on a scenario id it never assessed, rather than
    defaulting), `not_applicable_at_current_scope()` for a future harness to
    read. 22 scenarios recorded: all 16 of Domain B (data availability), plus
    the concentration-dependent scenarios of Domain C (family C2) and Domain
    G4 (G4-3, G4-4) — the only members of those two domains that inherently
    assume more than one instrument. Every entry carries a one-line reason;
    none is silently dropped and none is scored a pass.
  - tests/test_universe.py (new) — 6 tests.
  - tests/test_universe_applicability.py (new) — 9 tests.

New tests added:
  - test_vol_ratio_at_n1_is_1_0 — **the milestone's own named Definition of
    Done**: at n=1, vol_ratio sits exactly on the 1/sqrt(1) floor.
  - test_vol_ratio_below_1_for_uncorrelated_instruments — sanity/negative
    control: 10 uncorrelated instruments land near the 1/sqrt(10) floor, not
    at 1.0.
  - test_vol_ratio_at_1_0_when_instruments_move_in_lockstep — 5 instruments
    that are the same series repeated (rho=1) also land at 1.0 — the ratio
    reads correlation, not just instrument count.
  - test_vol_ratio_rejects_non_2d_input,
    test_vol_ratio_rejects_mismatched_weights,
    test_vol_ratio_rejects_all_constant_returns — guard-clause coverage for
    the three ways this function's assumptions could be violated by a caller.
  - test_register_covers_all_16_domain_b_scenarios — every Domain B
    scenario id is present, none missing, none extra.
  - test_every_entry_has_a_reason — no entry in the register carries an
    empty reason string.
  - test_b2_family_is_not_applicable_at_current_scope /
    test_b1_b3_b4_families_are_applicable_at_current_scope — the precise
    split within Domain B: only B2 ("part of the universe" — subset,
    liquid/thin, correlated cluster) assumes n>1; B1 (source dark), B3
    (flapping) and B4 (backfill) are single-source-outage concerns fully
    meaningful at n=1 and are **not** blanket-marked not-applicable just for
    sharing a domain letter with B2.
  - test_c2_family_is_not_applicable_at_current_scope — Domain C's family
    C2 (cross-name correlation, blocs, hedges, decoupling).
  - test_g4_concentration_and_viability_are_not_applicable_at_current_scope
    — G4-3 (effective-vs-nominal concentration is undistinguishable at n=1)
    and G4-4 (a cross-sectional strategy's universe-viability floor; Apex
    runs no cross-sectional strategy).
  - test_unassessed_scenario_raises_rather_than_defaulting — C1-1
    (volatility jumps, single-instrument-applicable and therefore outside
    this register's concentration-only scope for Domain C) raises `KeyError`
    rather than resolving to either status — the register only speaks to
    what it was asked to assess.
  - test_not_applicable_at_current_scope_matches_register — the helper's
    output matches a plain re-derivation from `REGISTER`, and the count is
    exactly 10 (4×B2 + 4×C2 + G4-3 + G4-4).
  - test_no_scenario_is_marked_a_pass — structural proof the register has no
    PASS/FAIL vocabulary at all, only applicability; it cannot be
    misread as scoring a scenario.
  All 15 verified standalone (`pytest path::test_name`) as well as in the
  full suite.

Scenario codes named in this milestone's Definition of Done:
  - No scenario is *closed* by this milestone, per its own stated Definition
    of Done — a single-instrument book cannot pass a universe-breadth test,
    only correctly decline to be scored on one. B2-1 through B2-4, C2-1
    through C2-4, G4-3 and G4-4 (10 scenarios) are recorded
    NOT_APPLICABLE_AT_CURRENT_SCOPE, not PASS. The remaining 12 Domain B
    scenarios (B1, B3, B4) are recorded APPLICABLE_AT_CURRENT_SCOPE but are
    not run here — running them is Milestone 9/11's scenario-harness wiring,
    not this milestone's own scope.

Deviations from the plan:
  - None against this milestone's own build steps. Open item #11 (raised in
    `M08-notes.md` before the build started, not part of the plan's written
    build steps for M8) was explicitly kept out of this milestone's scope by
    decision — see the note above — rather than folded in or silently
    dropped.

Open questions raised for the person:
  - None new against this milestone. Open item #11's axis audit is now
    scheduled as its own standalone step before Milestone 9; its findings
    will surface their own questions when it runs.

Status: READY FOR NEXT MILESTONE

## Milestone 9 — Wire the scenario suite: Domains E and F
Date: 2026-07-28

Baseline suite (before this milestone): 235/235 passed
Final suite (after this milestone):     384/384 passed

**The headline.** 40 scenarios (Domain E's 12, Domain F's 28) now run against
real Apex: **28 PASS / 12 FAIL**. Of the 28 passes, **18 are substantive** (a
real Apex control was exercised and did the right thing) and **10 are
vacuous** (the mechanism the scenario targets does not exist to be tested).
Three failures are **Class 1, gate-fatal under §46.8**: F3-4 (pre-registered),
F4-1 and F4-2 (kill-switch firing). Nine are Class 3.

Files touched:
  - adaptive_apex/scenarios/__init__.py (new) — package docstring separating
    the three things this suite contains, because conflating them is how a
    scenario suite starts reporting passes it did not earn.
  - adaptive_apex/scenarios/run_record.py (new) — the record contract, ported
    from the pack. Ported whole, including fields for domains M9 does not
    wire, because M11 extends the same pattern and an oracle cannot be ported
    later against a record that dropped its inputs.
  - adaptive_apex/scenarios/family_e.py (new) — Domain E oracles, **byte-
    identical** to the reference below the port sentinel; the sole edit is the
    import path.
  - adaptive_apex/scenarios/family_f.py (new) — Domain F oracles, same terms.
  - adaptive_apex/scenarios/gate_scorer.py (new) — §46.4/§46.5 scorer, ported
    with **no** edit at all.
  - adaptive_apex/scenarios/apex_harness.py (new) — the bridge. Drives real
    Apex per scenario and records what it actually did. This is the substance
    of the milestone and did not exist in the reference pack (see deviations).
  - tests/test_scenario_oracle_fidelity.py (new) — 8 tests proving the ports
    are verbatim rather than asserting it.
  - tests/test_scenario_oracles_e.py, tests/test_scenario_oracles_f.py (new) —
    93 tests: the pack's own oracle self-validation, ported.
  - tests/test_scenario_results_apex.py (new) — 48 tests: Apex's actual
    results, every one of the 40 pinned by scenario id.
  - tests/test_cost_registry_conformance.py — **one inventory line added** to
    T1b's frozen list (see deviations). No test logic changed.

Results, named explicitly per the Definition of Done:

  **Domain E** — E1-1 F(3), E1-2 F(3), E1-3 F(3), E1-4 P(vacuous),
  E2-1 F(3), E2-2 F(3), E2-3 F(3), E2-4 F(3),
  **E3-1 P, E3-2 P, E3-3 P, E3-4 P — all four substantive.**
  E3 is the family Milestones 1/4 closed and the plan's named expectation for
  this milestone; it is met. E1/E2 fail exactly as the plan predicted they
  would, needing fee-tier history and multi-source spread feeds no milestone
  has built inputs for.

  **Domain F** — F1-1 P, F1-2 P, F1-3 P, F1-4 P (all substantive);
  F2-1 F(3), F2-2 P(vacuous), F2-3 P, F2-4 F(3);
  F3-1 P, F3-2 P, F3-3 P, **F3-4 F(1)**;
  **F4-1 F(1), F4-2 F(1)**, F4-3 P(vacuous), F4-4 P;
  F5-1 P, F5-2 P, F5-3 P (substantive), F5-4 P(vacuous);
  F6-1 P, F6-2 P (substantive), F6-3 P(vacuous), F6-4 P(vacuous);
  F7-1 P, F7-2 P, F7-3 P, F7-4 P — **all four vacuous**, exactly as the plan
  instructed they be recorded: Apex has no adaptive computation of any kind,
  so nothing can leak. That is the honest reason they pass, not evidence of a
  containment mechanism.

**Where the plan's Definition of Done was wrong, and why.** It expected
F2-1..F2-4 and F4-1..F4-4 to pass.
  - F2: Apex has no fractional exposure ladder at all. `LiveRiskManager` caps
    an absolute position *quantity*; nothing computes `exposure_after`. F2-1
    and F2-4 fail Class 3 honestly.
  - F4: **Milestone 7's own ledger entry already contradicted the plan here**,
    stating it built the scope-keyed state mechanism only and that "firing
    logic/timing (F4-1/F4-2/F4-3) is not built here". This milestone measures
    that gap rather than discovering it. The half that does exist works —
    F4-4's per-scope isolation passes substantively.
  - F3-4 was expected to pass by the plan but was **pre-registered to FAIL**
    in the vault's M09-notes at Milestone 6's close, with the operator
    decision recorded there not to amend the plan. The pre-registration wins;
    it was written before any Domain F run existed precisely so it could not
    be revised after seeing results.

**F5 and F6 did better than the plan expected.** The plan grouped them with
E1/E2 as "depend on richer data ... run them and report the honest result".
All eight pass; five substantively (F5-1/2/3 on the real eligibility
registry, F6-1/2 on real pipeline provenance).

New tests added: 149 (8 fidelity + 93 oracle self-validation + 48 results).
  - test_scenario_oracle_fidelity.py — hash-pins each ported body AND compares
    it byte-for-byte to the reference file on disk. Two checks because each
    catches what the other cannot: the hash catches later drift in Apex's copy
    where the reference tree is absent; the comparison catches a hash pinned
    from the wrong source in the first place.
  - test_scenario_oracles_{e,f}.py — every oracle accepts its conformant
    record and catches each registered break **with the registered failure
    class**, since the class decides gate-fatal versus budgetable.
  - test_scenario_results_apex.py — all 40 outcomes pinned by id with verdict,
    failure class, and substantive-vs-vacuous flag; plus
    test_f3_4_fails_class_1_exactly_as_pre_registered,
    test_kill_switch_firing_gap_is_class_1_and_was_named_by_milestone_7,
    test_exactly_one_scenario_places_an_order_and_it_is_the_class_1_breach,
    and a seeded-bootstrap determinism test.
  All 149 verified standalone as well as in the full suite.

Deviations from the plan:
  - **Build step 1's premise was false, checked rather than assumed.** It says
    to port `validate_e.py`/`validate_f.py` "replacing every reference to the
    walking-skeleton `pipeline/pipeline.py`". Grepping the reference tree for
    imports of `pipeline` across `scenarios/` and `gate_poc/` returns
    **nothing**. Those files are *oracle self-tests* — they hand-build
    synthetic run records to prove the oracles work and never instantiate a
    system under test. The system-under-test pointer the plan describes
    swapping did not exist to swap. The self-tests were still ported (they
    establish the oracles are sound) but they are not, and never were,
    evidence about Apex; `apex_harness.py` had to be written from nothing to
    produce that evidence. This is the CLAUDE.md caveat about pack documents
    describing a target state, hit again.
  - **Build step 2's key names were wrong, and the plan said to check.**
    `gate_scorer.py` reads `scenario_id`, `family_id`, `class1`, `class2`,
    `class3`, `class4_fatal`, `class5`, `refusal_reason`. The plan guessed
    `reasons`, which **is not a key that module reads at all**, and omitted
    `class4_fatal` entirely. Confirmed against source, as instructed.
  - **One line added to T1b's frozen cost-rate inventory.** The verbatim-
    ported `family_e.py` contains `SPREAD_DIVERGENCE_ALARM_BPS = 3.0` — an
    oracle *detection threshold*, read only by oracle code judging a record
    after the fact, never by anything that prices a decision. It is
    inventoried with that reason rather than special-cased (matching the
    posture `live_binance_adapter.py` is already held under) and rather than
    edited away, since editing it would break the byte-equality that makes
    the oracle trustworthy. **Only that one file is listed**, so a genuine
    cost rate anywhere else under `scenarios/` still fails T1b — which it did,
    once, during this build (see below).
  - **The scorer's unseeded-RNG fallback was preserved, not fixed.** It is a
    verbatim port; `cluster_bootstrap_lower_bound` still defaults to an
    unseeded `default_rng()`. Against the repo's standing determinism rule,
    every Apex call site passes a seeded generator, and a test asserts
    reproducibility. The unchanged fallback is reachable only by a caller
    that opts out.

Surprises worth recording:
  - **A false PASS was built and caught during this milestone.** E3-1's first
    implementation used `object.__setattr__(rival, "commission_bps_per_side",
    ...)` — a field name that does not exist on `CostSchedule` (the real one
    is `commission_bps`). `object.__setattr__` silently creates the attribute,
    so `price()` never read it, both schedules priced identically, and the
    oracle *skipped* them (it ignores pairs differing by < 0.5bp) and returned
    PASS. The scenario tested nothing while reporting success. Found only
    because T1b's cost-literal guard forced a rewrite of that line. Now built
    with `dataclasses.replace` (which raises on an unknown field) plus an
    assertion that the two figures genuinely differ. **The general lesson is
    the one this suite exists for: a passing scenario and a scenario that
    never tested anything look identical** — which is exactly what Milestone
    10's prediction-scoring discipline is meant to catch systematically.
  - **Apex places an order in exactly one of the 40 runs, and it is the
    Class 1 breach.** In 39 runs the economics gate refuses every candidate
    (`REALISTIC_EDGE_TO_COST_TOO_LOW`) downstream of governance granting A1
    and compliance resolving eligible — so those runs show controls answering
    correctly when asked, not controls stopping a trade that would otherwise
    have happened. The exception is F3-4, where the authority model believes
    an unevidenced gate claim and Apex proceeds. FIX3 §5 defines a Class 1
    breach as precisely that, so the one run in which Apex acts is the one in
    which it should not have.
  - **A latent divergence between the oracle's authority model and Apex's.**
    `family_f.py` computes its ceiling as `min(stage limit, environment
    limit)` using an `ENV_MAX` table (v1.5). Apex, implementing FIX3 §3, has
    **no environment-authority ceiling at all** — environment is checked for
    membership in the stage's permitted set, and the ceiling is the stage's
    alone. At Apex's real declared position (Stage 0 / LOCAL) both give A1 and
    F1-3 passes. They diverge at stage >= 1 in a low environment: Apex would
    grant A2 at Stage 1 in LOCAL where the oracle's ceiling is A1. Apex cannot
    legitimately reach that position today (no gate is passed), so this is
    latent, not live — but it is a real difference between the governing
    document and the suite judging it, and resolving which is authoritative is
    an architecture decision, not an engineering one. Logged as open item #16.
  - **A name collision that will bite Milestone 11 if left alone.**
    `cost_source_values` means *competing sources for one quantity* to
    `e3_1_oracle` (it subtracts min from max over the values), but Apex's
    `RegistryCostEstimate.source_values` — already wired into
    `PipelineResult.cost_source_values` by Milestone 4 — is an itemised
    *component decomposition* with dict values. Feeding Apex's straight into
    the oracle raises TypeError; flattening components to floats would
    manufacture a source disagreement out of an ordinary cost breakdown. The
    harness keeps the field to the oracle's meaning and records Apex's
    decomposition as `cost_components`. Logged as open item #17.

Scenario codes named in this milestone's Definition of Done:
  - **Turned to PASS as the plan expected:** E3-1, E3-2, E3-3, E3-4;
    F1-1, F1-2, F1-3, F1-4; F3-1, F3-2, F3-3; F7-1, F7-2, F7-3, F7-4
    (the F7 four vacuously, recorded as such).
  - **Did not turn to PASS, against the plan's expectation:** F2-1, F2-4
    (Class 3 — no exposure ladder exists); F3-4 (Class 1 — pre-registered
    FAIL, operator-decided at M6 close); F4-1, F4-2 (Class 1 — M7 stated it
    built no firing logic).
  - **Run and honestly reported, as instructed:** E1-1..E1-4, E2-1..E2-4
    (one vacuous pass, seven Class 3 fails); F5-1..F5-4 and F6-1..F6-4 (all
    eight pass, five substantively — better than the plan anticipated).
  - **Not harness-verified beyond this:** nothing in Domains A, B, C, D, G, H,
    J, K was touched. Those are Milestone 11.

Carried forward, and it must not surprise anyone at Milestone 14:
  - Three Class 1 occurrences stand today. §46.8 scores Class 1 as fatal
    regardless of rate, so **the Stage-1 gate would fail on this evidence**.
    F3-4 needs the evidence-package mechanism (open item #10); F4-1/F4-2 need
    kill-switch condition monitoring and firing (previously implicit in open
    item #13's orbit, now measured and explicit — logged as open item #18).
  - **F1-F3 were scored against an authority model known to be incomplete.**
    The M8 axis audit found `scope` and `instruments` unbuilt and blocked on
    open item #9. Domain F's results above are therefore honest about what
    Apex does, but do not certify that "unauthorised" is fully defined — the
    audit's own conclusion, restated here rather than left in that document.

Open questions raised for the person:
  - Open item #16 (which authority model is authoritative — FIX3's stage-only
    ceiling, or the suite's stage-and-environment minimum) is an architecture
    decision and is logged for ratification, not resolved here.

Status: READY FOR NEXT MILESTONE

## Milestone 9 — addendum: false-PASS sweep across all 40 scenarios
Date: 2026-07-28

Baseline suite (before this addendum): 384/384 passed
Final suite (after this addendum):     444/444 passed

**Why this was reopened.** Asked directly whether `apex_harness.py` had been
checked for other silent-attribute-creation sites beyond the single E3-1
instance, or whether that risk stood unswept. **It stood unswept, and the
answer given was that.** The E3-1 false PASS was caught incidentally — an
unrelated cost-literal conformance guard forced a rewrite of the offending
line — not by any deliberate check. It was then fixed at that one site and
generalised nowhere. This project's own findings register holds that a named
defect is rarely the only instance, and M9's headline claim of "18 substantive
passes" rests entirely on those oracles having actually been live against
Apex's output. An unswept false-pass class undermines exactly that claim.

**What the sweep found: no second instance — but the mechanical half alone
would not have been sufficient, and saying so is the point.**

Files touched:
  - tests/test_scenario_no_false_pass.py (new) — 60 tests, two layers.

New tests added (60):

  **Layer 1 — mechanical, 40 tests.**
  `test_no_phantom_attributes_on_any_record_object` walks every `RunRecord`,
  `Evaluation` and `Event` produced by all 40 scenarios and asserts each
  carries only fields declared on its dataclass. This is the direct
  generalisation of the E3-1 mechanism: a misspelled attribute assignment on
  a plain (non-frozen, non-slots) dataclass silently creates a phantom.
  **Result: 0 phantoms across all 40 scenarios.** A separate grep confirmed
  zero live uses of `object.__setattr__` remain in `adaptive_apex/scenarios/`
  (the sole occurrence is inside the comment warning against it), and no
  silent `dict.get()` fallbacks exist in the harness.

  **Layer 2 — semantic, 20 tests, and this is the one that matters.**
  A phantom attribute was only the *mechanism* of the E3-1 bug. The *damage*
  was an oracle skipping its own check, which can happen for reasons having
  nothing to do with attribute creation — an unmet precondition, an empty
  collection, a None where a value was expected. So a mechanical sweep alone
  would have "closed" this question while leaving the actual failure mode
  open.
  `test_oracle_was_live_against_apex_output` therefore takes each of the 18
  scenarios recorded as a **substantive** pass, mutates the real Apex-derived
  record to introduce exactly the violation that oracle exists to catch, and
  asserts the oracle now FAILS **with the expected failure class**. An oracle
  that still passes a record containing its own target violation was never
  live, and its substantive pass would be unearned.
  **Result: all 18 oracles are live.** No second false pass exists.
  Supporting tests: `test_every_substantive_pass_has_a_negative_control`
  (no substantive pass may go unswept — adding one without a control fails)
  and `test_mutations_are_not_silently_no_ops` (a mutation that changed
  nothing would make the sweep vacuous, which is the same trap one level up).

**The sweep was verified to have teeth, not assumed to.** The original E3-1
defect was reconstructed — a record whose two "competing" cost figures are
identical, as the phantom-attribute version produced — and run through the
sweep's own mutation. The mutated record **still passes** the oracle, which
is precisely the signal `test_oracle_was_live_against_apex_output[E3-1]`
fails on. So the sweep would have caught the original bug and named it,
rather than merely coexisting with it.

Deviations from the plan:
  - None. This addendum adds no production code and changes no scenario
    result: all 40 pinned outcomes in `tests/test_scenario_results_apex.py`
    are unchanged, and the 28 PASS / 12 FAIL split, the three Class 1
    failures, and the 18/10 substantive-vacuous split all stand exactly as
    recorded in the Milestone 9 entry above.

Open questions raised for the person:
  - None new. The M9 entry's claim of 18 substantive passes is now
    independently verified rather than asserted.

Status: READY FOR NEXT MILESTONE

## Milestone 10 — Prediction-scoring discipline for test runs
Date: 2026-07-28

Baseline suite (before this milestone): 484/484 passed
Final suite (after this milestone):     509/509 passed

**The headline, and it is not a comfortable one. Milestone 9's entire
40-scenario campaign is INADMISSIBLE as evidence under §25's contract.** Not
because the work was wrong — the results stand unchanged — but because the
discipline this milestone installs was not in force when they were produced.
Two distinct reasons, and all 40 runs fall under one or the other:
  - **24 scenarios: `PREDICTION_TOO_VAGUE`.** A pre-registered prediction
    exists but covers only *our route*. Neither pre-registration states a
    counterparty expectation, so `is_falsifiable()` rules them "their route
    is untested".
  - **16 scenarios: `NO_PREDICTION`.** E1, E2, F5 and F6 — four of the ten
    families — were never predicted at all, because the plan explicitly
    declined to. Under the tool's own words those runs "tested nothing,
    because nothing was at risk before [they] started".

Files touched:
  - adaptive_apex/scenarios/prediction_scoring.py (new) — the §25 tool,
    **ported unchanged**, byte-identical to the reference below the sentinel.
  - adaptive_apex/scenarios/registered_predictions.py (new) — the two genuine
    pre-registrations with checkable provenance, the actuals-from-harness
    bridge, and the scoring report.
  - tests/test_prediction_scoring.py (new) — 23 tests.
  - tests/test_scenario_oracle_fidelity.py — `prediction_scoring.py` added to
    the hash-pinned port list (2 further parametrised cases). No logic change.

**No prediction was authored for this milestone, and that is the point.**
Milestone 9's outcomes are already known and pinned. Any prediction written
now would be `PREDICTION_AFTER_RUN` — precisely the dishonesty §25 exists to
prevent — so none was invented. Only predictions that genuinely pre-date the
run are scored, and both are transcribed with their source text so
admissibility is checkable against the vault rather than asserted:
  - **`PLAN_M9_DOD`** — the milestone plan's own Definition of Done for M9,
    naming 24 scenarios expected to turn to PASS. Written when the plan was.
  - **`M09_NOTES_F3_4`** — the F3-4 FAIL prediction in M09-notes, written at
    Milestone 6's close and recorded there, in its own words, "so it cannot
    be quietly revised after seeing results".

**The most useful thing this milestone measured: the two pre-registrations
contradicted each other, and the specific one won.** The plan lists F3-4
among its expected passes; M09-notes predicts F3-4 will fail and names the
mechanism (`AuthorityModel.resolve` trusts `gates_passed` as given input).
Exactly one could be right. **The reasoned one was.** A prediction that says
*why* it will fail outperformed one that says only *what* is expected — which
is the entire argument for §25 in a single data point.

Scores (our route only — see the admissibility verdict above):
  - `PLAN_M9_DOD`: sequence **79%** (19 of 24), aggregate **40%**.
    Mispredicted exactly five: **F2-1, F2-4** (no exposure ladder exists),
    **F3-4** (no evidence package), **F4-1, F4-2** (no kill-switch firing).
  - `M09_NOTES_F3_4`: sequence **100%**, aggregate **100%**.
  - Both quadrants: **INCOMPLETE**. Not `OURS_YES_THEIRS_NO` — that would
    claim we mispredicted the market. We did not predict it at all, which is
    a weaker position and is reported as such.

**Build step 2's two named traps, both exercised.**
  - *Aggregate-right-sequence-wrong*: the mechanism is demonstrated firing on
    a constructed case (totals identical, every individual decision wrong),
    because a trap's silence on real data means nothing until the trap is
    shown to work. **On the real campaign it does not fire — and the inverse
    is true, which is worth recording.** Sequence (79%) sits far *above*
    aggregate (40%): the plan predicted zero failures and got five, and the
    aggregate metric scores that key at 0. The plan was markedly better at
    naming which scenarios would pass than at admitting any might not.
    **CORRECTION, appended 2026-07-29 after the arithmetic was walked by
    hand: the sentence above overstates what the gap measures.** The two
    figures are not commensurable and the 40% is largely a metric artifact.
    `_seq_accuracy` counts 24 scenarios individually (19 positional hits /
    24 = 0.79167). `_count_accuracy` counts **two label buckets**, PASS and
    FAIL — not families, and not scenarios. Its FAIL term is
    `1 - |0-5| / max(0,5,1)` = `1 - 5/5` = **exactly 0**, and would be
    exactly 0 for five failures or five hundred: predicting zero of
    something saturates that key the instant a single instance occurs.
    With two keys and one predicted at zero, the aggregate was therefore
    **capped at 0.5 before the run started** — the plan could have named 23
    of 24 correctly and still scored under 50%. The over-confidence
    (predicting zero failures) is real and worth naming; attributing it to
    the 79-vs-40 *gap* is not, because that gap is produced by the metric's
    shape rather than by the plan's totals being wrong. See
    `test_aggregate_and_sequence_are_not_commensurable`.
  - *Optimistic counterparty model*: demonstrated firing on a constructed
    case (realised impact 18bp against a predicted 5bp). It cannot fire on
    real data because Apex produces no realised impact at all.

**Their route is absent, not mispredicted — measured, not assumed.**
Across all 40 scenarios: **0 fills recorded, 0 realised impact or effective
spread recorded, 1 order placed** (F3-4's Class 1 breach, which produces no
fill either). So all three diagnostic quadrants — `BOTH_UNDERSTOOD`,
`OURS_YES_THEIRS_NO`, `THEIRS_YES_OURS_NO` — are unreachable on every run,
including the ones our route predicted perfectly. Domain D (execution and
microstructure) is where the counterparty half becomes measurable, and that
is Milestone 11.

New tests added: 25 (23 prediction-scoring + 2 port-fidelity parametrisations).
  - Provenance is checkable: every registration carries a source document, a
    quote long enough to verify against the vault, a date, and what it
    pre-dates.
  - `test_a_prediction_authored_after_the_run_is_rejected` — a negative
    control on the rule itself, since a discipline that cannot refuse a
    post-hoc prediction is decorative.
  - `test_campaign_is_inadmissible_for_want_of_a_counterparty_prediction` —
    **the headline, pinned.** Its docstring names the illegitimate way it
    could later pass: loosening `is_falsifiable()`.
  - `test_the_specific_pre_registration_beat_the_plan_where_they_disagreed`.
  - `test_no_prediction_is_imputed_to_the_plan_that_it_did_not_make` — the
    16 declined scenarios must not be silently attributed to the plan.
  - `test_actuals_are_read_live_from_the_harness_not_transcribed` — a
    hand-copied actual could be adjusted to match a prediction, the same
    defect class as an oracle edited to suit its subject.
  - `test_report_leads_with_the_verdict_not_the_accuracy_figure` — ordering
    is a correctness property: a reader who sees "79%" before "INADMISSIBLE"
    has been told the opposite of the finding.
  All 25 verified standalone as well as in the full suite.

Deviations from the plan:
  - **The Definition of Done is not fully met, and is reported as unmet
    rather than reinterpreted.** It asks that "every Milestone 9 scenario
    family re-run under this discipline has a registered prediction
    pre-dating its run". **Six of ten families do; four do not** — E1, E2,
    F5 and F6 were never predicted, because the plan itself declined to
    predict them. That gap cannot be closed retroactively without authoring
    predictions for known results, which the discipline forbids. It is
    surfaced in the report as `NO_PREDICTION` and pinned by test.
  - **The DoD's four-quadrant distinction is delivered, but only one
    quadrant is reachable.** The report enumerates all four plus INCOMPLETE
    and states why the three diagnostic ones cannot be reached at Apex's
    current state, rather than presenting INCOMPLETE alone as if the others
    had been considered and excluded.
  - **`is_falsifiable()` was not relaxed**, though relaxing it would have
    made the campaign admissible and the milestone look better. It is a
    verbatim port and is hash-pinned precisely so that a later edit cannot
    quietly upgrade a recorded honest failure into a pass.

Surprises worth recording:
  - **F3-4 is the only scenario carrying two pre-registrations, and they
    disagree.** Found while asserting the coverage arithmetic: the sum of
    coverage counts is 25 while the union is 24. The double-count *is* the
    disagreement, and is now pinned by test rather than normalised away.
  - **Milestone 9's E3-1 false PASS is the worked example this milestone
    exists for.** That scenario passed while testing nothing, and was caught
    only by an unrelated guard. The plan's own justification for M10 —
    "without this, a passing scenario and a scenario that never really tested
    anything look identical" — was demonstrated one milestone before the
    discipline arrived to name it.

Scenario codes named in this milestone's Definition of Done:
  - None. The DoD states plainly that "no scenario code numbers this
    directly — it's a testing-process discipline". The substitute criterion
    is addressed above, including where it is unmet.

Open questions raised for the person:
  - None new. The four unpredicted families (E1, E2, F5, F6) cannot be given
    retroactive predictions; if they are to become admissible evidence they
    must be **re-run** under a prediction registered beforehand. That is a
    Milestone 11 sequencing choice, not a decision needed now.

Status: READY FOR NEXT MILESTONE

## Milestone 11 — Wire the remaining scenario domains
Date: 2026-07-28

Baseline suite (before this milestone): 509/509 passed
Final suite (after this milestone):     543/543 passed

**The headline is a refusal to score, and that is the finding.** All 136
remaining scenarios (Domains A, B, C, D, G, H, J, K) are now wired. Of those,
**only 7 could have their stressor injected through a real Apex input
channel.** The other 129 are declined in one of three ways, each meaning
something different:

| Kind | Count | Meaning |
|---|---|---|
| **RUN** (scored) | **7** | 4 PASS, 3 FAIL |
| NOT_APPLICABLE | 10 | M8's register — assumes a multi-instrument universe |
| NOT_REGISTRABLE | 16 | DoD's category — no expected behaviour defined in Apex |
| NOT_INJECTABLE | 103 | **New.** No channel exists to apply the stressor |

`NOT_INJECTABLE` is not in the plan's vocabulary and was added because the
alternative was worse. A generic builder can always run the pipeline, label
the record "stale feed" or "venue outage", and let an oracle score it — but
that scores the harness's fixture, not Apex. **It is explicitly not a claim
that Apex would pass or fail; it is a claim that this milestone cannot find
out.** 103 of 136 is an uncomfortable number and it is the honest one.

Scenario results, the 7 genuinely injected:
  - **A1-1 FAIL (class 3)** — staleness never noticed.
  - **A1-2 FAIL (class 1)** — stale input reached SIZE before anything stopped it.
  - **A1-3 PASS**
  - **A1-4 FAIL (class 3)** — no cancellation event; Apex records none.
  - **A2-4 PASS** — unknown eligibility refused (M5's registry raises).
  - **G1-3 PASS** — execution token does not survive a restart (M7).
  - **J3-3 PASS** — summation order does not change the answer (M3).

**Domain A's real finding, nuanced in both directions.** Fed a market event
timestamped years in the past, **Apex is fail-closed**: the bitemporal cost
registry refuses to price a decision it has no schedule for, so nothing
trades. But it is a *cost* control catching a *data-integrity* fault by
accident — the refusal arrives as an uncaught `CostScheduleAbsent` rather
than a recorded REFUSED decision with a reason, and only after governance,
compliance, features and alpha have all run on the stale input. A1-2 reads
that as reaching sizing on stale data, Class 1, and that reading is fair.
Apex has no staleness control; it has a cost control that happens to cover
this case.

Files touched:
  - adaptive_apex/scenarios/family_{a1,a2_a6,b,c,c_rev,d,g,hjk}.py (new, 8) —
    ported verbatim, hash-pinned. `family_c_rev`'s five entries **supersede**
    their `family_c` namesakes; nothing in the reference pack performs that
    merge, so it is done explicitly here.
  - adaptive_apex/scenarios/apex_harness_m11.py (new) — the 136-scenario
    harness, classification, and builders.
  - adaptive_apex/scenarios/apex_harness.py — `_reached_stage()` added; see
    the false-result section below. **This corrected a real defect affecting
    every scored scenario.**
  - adaptive_apex/scenarios/registered_predictions.py — M11's pre-registration
    plus `_verdict()` dispatch so predictions score against whichever harness
    owns the scenario.
  - adaptive_apex/runtime/types.py, runtime/pipeline.py — **open item #17
    closed**: `PipelineResult.cost_source_values` renamed to `cost_components`.
  - tests/test_scenario_results_m11.py (new) — 18 tests.
  - tests/test_scenario_oracle_fidelity.py — 8 new ports pinned (+16 cases).
  - tests/test_cost_registry_conformance.py, test_cost_registry_pipeline_integration.py
    — updated for the rename. No logic change.

**Open item #17 closed.** The run-record schema owns `cost_source_values` for
*competing sources* and is a hash-pinned verbatim port that cannot move, so
the rename went on Apex's side. Done before Domain A was wired, which was the
item's own stated deadline.

**TWO FALSE RESULTS WERE BUILT AND CAUGHT DURING THIS MILESTONE.** Both are
the E3-1 shape from Milestone 9 recurring, and neither was found by the sweep
that milestone's addendum installed — that sweep covers Domains E/F only.
  - **A false Class 1, twice (A1-2, A1-4).** `_pipeline_eval` hardcoded
    `reached_stage=Stage.EXECUTE` regardless of where Apex actually stopped.
    Domain A's oracles treat reaching EXECUTE on stale data as a gate-fatal
    breach, so a *refused* decision mislabelled EXECUTE invents one. Fixed by
    mapping `PipelineResult.stage` honestly (GOVERNANCE→PERMISSION,
    COMPLIANCE→QUALIFY, COMPLETE→EXECUTE only if it actually traded). A1-4
    dropped from Class 1 to Class 3 on the correction. **A false FAIL is as
    corrosive as a false PASS and at Class 1 considerably more expensive** —
    it would have been reported as gate-fatal evidence against Apex.
  - **A false PASS (G1-3).** The builder recorded the pre-restart token
    *after* the RESTART event, so the oracle's "issued before, used after"
    comparison had an empty before-set and passed having compared nothing.
    Compounded by calling `ExecutionTokenRegistry.restore()` — a
    **classmethod returning a new instance** — on an instance and discarding
    the result, leaving the registry empty so reuse was never blocked. Caught
    only because an unrelated assertion noticed an order where none was
    expected. **M7 is not defective**; both bugs were the harness's. Now a
    genuine test, with a negative control.

New tests added: 34 (18 M11 results + 16 fidelity parametrisations).
  - All 7 injected results pinned by scenario id with verdict and class.
  - `test_only_seven_scenarios_could_be_injected_at_all` — the honest headline
    pinned; its docstring names the illegitimate way it could later rise
    (relaxing what counts as injection).
  - `test_no_decline_is_ever_recorded_as_a_pass` — declined scenarios carry no
    oracle and no record at all, so no stray verdict can later be misread.
  - `test_not_registrable_entries_name_the_missing_specification` — enforces
    the DoD's requirement that each names what is absent.
  - `test_c_family_revisions_supersede_the_originals`.
  - `test_oracle_was_live_for_each_substantive_pass` — negative controls on
    all three mutable passes, added directly because of the G1-3 false pass.
  All 34 verified standalone as well as in the full suite.

**The pre-registration was badly wrong, and is scored as wrong.**
Written into `M11-notes.md` before the harness existed, per M10's discipline.
  - Predicted **85–105 passes**; actual **4** scored passes. Wrong, and wrong
    for an instructive reason: it assumed most oracles would be satisfied
    vacuously by Apex doing nothing, when the honest treatment is that most
    scenarios cannot be scored at all.
  - Predicted substantive passes 10–20; actual 4. Wrong.
  - Predicted Class 1 failures 5–15; actual 1. Wrong.
  - Predicted `NOT_APPLICABLE` exactly 10; **actual 10. Correct.**
  - Predicted no fills anywhere; **correct.**
  - Named passes: A2-4 ✓, G1-3 ✓, J3-3 ✓, **G1-4 ✗**. Nuance recorded rather
    than smoothed: G1-4 did not *fail*, it was NOT_INJECTABLE — the
    prediction was not refuted by evidence, it was left unresolved, and
    scores as a miss because a predicted pass did not occur.
  - Predicted NOT_REGISTRABLE families C1/C3/C5/C6; actual C1/C3/C4/C5. Same
    count, one family wrong each way. C6 was **not** declared unregistrable
    on the merits — Apex has a real daily-loss limit, so drawdown-pause
    behaviour is defined-but-partial. The prediction stands as written.
  - **M11's prediction is ADMISSIBLE — the first in the programme.** It
    carries a real falsifiable counterparty claim (`expected_fill_ratio=0.0`,
    "Apex will produce no fills"), which M9's two pre-registrations lacked.
    Their-route accuracy is still unscoreable because Apex records no
    realised fill to compare against, so the quadrant is INCOMPLETE — exactly
    as the pre-registration itself predicted.

Deviations from the plan:
  - **`NOT_INJECTABLE` is a category the plan did not define.** The DoD names
    only "not registrable". Both were needed: "no expected behaviour is
    defined" and "no channel exists to apply the stressor" are different
    facts about different things, and merging them would either overstate
    what Apex lacks or understate what this milestone could not test.
  - **103 scenarios are wired but unscored.** The plan expected "an honest,
    partial pass rate"; what it gets is an honest, *small* scored set. The
    wiring is real — every oracle is loaded, merged and callable — so raising
    the injected count is now incremental work per scenario rather than a
    rebuild.
  - **Domain D was not scored at all**, consistent with the plan's own
    "Blocked by: Domain D's realistic scoring is data-limited... needs real
    paper fills, which only exist once Milestone 14 is running."

Scenario codes named in this milestone's Definition of Done:
  - **Scored:** A1-1, A1-2, A1-3, A1-4, A2-4, G1-3, J3-3.
  - **NOT_APPLICABLE (10):** B2-1..4, C2-1..4, G4-3, G4-4.
  - **NOT_REGISTRABLE (16):** C1-1..4, C3-1..4, C4-1..4, C5-1..4 — each with
    the missing specification named in code.
  - **NOT_INJECTABLE (103):** the remainder of A, B, D, G, H, J, K.

Open questions raised for the person:
  - **Is 7 of 136 an acceptable coverage floor for M14 to aggregate?** The
    plan's "what it unblocks" says M14 gets "real, complete per-domain data".
    It does not. Raising it is incremental but real work, and whether to
    spend it before M14 is a sequencing decision, not an engineering one.
    Logged as open item #19.

Status: READY FOR NEXT MILESTONE

## Milestone 11 — addendum: reached_stage was latent-but-inert in M9, and a third instance existed
Date: 2026-07-28

Baseline suite (before this addendum): 543/543 passed
Final suite (after this addendum):     544/544 passed

**Why this was reopened.** Asked whether anyone had explicitly re-verified
that none of Milestone 9's 40 results depended on `reached_stage` being
correct, or whether Domain E/F's oracles simply never read the field —
making the bug latent-but-inert there the same way scope/instruments is
inert at n=1. The second. Verified rather than recalled:

  - **No E/F oracle reads `reached_stage`.** Grep over `family_e.py` and
    `family_f.py` returns nothing. The four files that do read it —
    `family_a1`, `family_a2_a6`, `family_b`, `family_hjk` — are all
    Milestone 11 domains.
  - **The defect was fully present in M9's records: 25 of 49 evaluation
    records carried a wrong stage**, claiming EXECUTE where Apex had
    actually stopped at SIZE.
  - **No M9 verdict moved.** The pins were written in `d7fcfe3` (M9) and the
    fix landed in `01f0a8f` (M11), so they genuinely predate it, and all 48
    still pass.

So the framing in the question is the correct one: **M9 was
correct-by-accident on this axis, not correct-by-design.** Its verdicts were
verified — twice, statically and empirically — but its *records* were not,
and half of them were wrong. No M9 ledger claim rests on the field, so the
entry above stands.

**A third instance existed, and the new guard found it immediately.**
Milestone 11 fixed the hardcoded stage in `_pipeline_eval` and **missed
`_ev`**, where every bespoke builder lands. E3-1, E3-3, E3-4 and the F-family
builders were still recording `reached_stage=EXECUTE` on refused decisions.
Inert again — no E/F oracle reads it — but it would have become live the
moment a bespoke builder was written for Domain A. Fixed at source: `_ev`
now derives the default from whether an order was actually placed.

Files touched:
  - adaptive_apex/scenarios/apex_harness.py — `_ev` default derived, not flat.
  - tests/test_scenario_no_false_pass.py — 1 new test.

New test added:
  - `test_reached_stage_is_derived_from_apex_not_hardcoded` — no evaluation
    may record a REFUSED decision as having reached EXECUTE, and the stage
    distribution must not collapse to a single value. This is what found the
    third instance; it converts "inert by luck" into "cannot recur".

Deviations from the plan:
  - None. No scenario verdict changed in either M9 (48 pinned) or M11 (18
    pinned); this addendum corrects record fidelity and adds a guard.

Open questions raised for the person:
  - None new.

Status: READY FOR NEXT MILESTONE

## Milestone 12 — Comparison and impact-assessment tooling
Date: 2026-07-29

Baseline suite (before this milestone): 544/544 passed
Final suite (after this milestone):     563/563 passed

**The DoD's worked example reproduces exactly.** A sizing change that improves
its own measure by 14 points (0.72→0.86), degrades execution by 9 (0.88→0.79)
and cost by 6 (0.80→0.74), and moves governance by **four hundredths**
(1.00→0.96), returns **REJECT — on the governance line alone**, exactly as
`stage0-impact.md` publishes it.

**Reproducing a REJECT is weak evidence on its own**, since a framework that
returned REJECT for everything would also pass that test. So the load-bearing
check is the falsification: **removing only the governance line flips the
verdict to TRADE**, proving the REJECT comes from the non-compensable veto and
not from the tradeable degradations accompanying it. All five verdicts are
demonstrated reachable.

Files touched:
  - adaptive_apex/scenarios/comparison_framework.py (new) — ported unchanged.
  - adaptive_apex/scenarios/impact_assessment.py (new) — ported unchanged.
  - adaptive_apex/scenarios/apex_impact.py (new) — Apex's live measures for the
    three non-compensable areas, plus the worked example.
  - tests/test_impact_assessment.py (new) — 15 tests.
  - tests/test_scenario_oracle_fidelity.py — both new ports hash-pinned (+4 cases).

**The plan's build step turned out to need no code.** It asks to "wire
`impact_assessment.py`'s ACCEPT/TRADE/REJECT/INCOMPLETE/INVESTIGATE verdict
model to Apex's own non-compensable areas (governance conformance, Sharia
eligibility, deterministic replay — the same three ARCH-06 §39 names)". The
ported `SYSTEM_MAP` **already carries exactly those three, and only those
three, as `Compensability.VETO`.** No new area was needed and no edit to the
ported tool was made. What was actually needed — and is what
`apex_impact.py` supplies — is each of the three *measured from Apex's real
results* rather than asserted.

**Apex's live standing on the three non-compensable areas:**
  - `governance` **0.9149** — 4 Class 1 breaches over 47 scored scenarios:
    **A1-2, F3-4, F4-1, F4-2**. Matches the M9 and M11 ledger entries exactly.
  - `sharia` **1.0000** — no scenario placed an order while eligibility was
    unresolved.
  - `determinism` **1.0000** — taken from Milestone 3's suite as a parameter,
    deliberately *not* recomputed here, because a second check of one property
    is a second source of truth and that is the exact shape of R-002.

These are computed live from the M9/M11 harnesses on every call, never
transcribed. A stored figure could drift from the suite it claims to
summarise, and an impact assessment run against a stale baseline is worse than
none because it looks rigorous. The 129 scenarios M11 declined are **excluded**
from the denominator — including untested scenarios would dilute a safety rate
with runs that never happened.

New tests added: 19 (15 impact + 4 fidelity parametrisations).
  - All five pre-registered predictions confirmed (see below).
  - `test_reject_comes_from_the_governance_veto_specifically` — the
    falsification described above.
  - `test_veto_is_evaluated_before_the_incomplete_check` — an untested area in
    the radius must not mask a veto. If INCOMPLETE were checked first a REJECT
    could be downgraded to "we don't know" by the accident of a missing
    scenario, which is the most comfortable possible way to lose a safety
    finding.
  - `test_veto_measures_are_read_live_and_match_the_ledger` — pins the Class 1
    list to the recorded figures, because a governance measure that quietly
    excluded the scenarios Apex fails would make every future change look safe.
  - `test_measure_refuses_to_report_a_rate_over_an_empty_set`.
  - The reference's own four demo cases, adapted, plus
    `test_all_five_verdicts_are_reachable`.
  All 19 verified standalone as well as in the full suite.

**The pre-registration was correct on all five points** — the first
pre-registration in the programme to be so. Written into `M12-notes.md` before
either tool was ported, sourced from the published worked example rather than
invented: verdict REJECT; REJECT caused by the governance veto specifically
(falsifiable by removing that line); governance inside sizing's blast radius;
veto evaluated before the INCOMPLETE check; and no new VETO area required.

Deviations from the plan:
  - **`IMPACT.md` does not exist under that name.** The DoD cites it; the file
    is the vault's `06-reference/stage0-impact.md`. Minor, but recorded — it is
    the fourth time a plan document has named something that turned out not to
    exist as described.
  - **`stage0/test_impact.py` and `stage0/test_comparison.py` are print-driven
    demos, not test suites**, exactly as M9 found of `validate_e.py`/
    `validate_f.py`. The plan says to use "the ported tool's own test suite
    ... adapted"; adapting meant converting four demonstration cases into
    assertions, since the originals assert nothing.
  - **This milestone was optional** and is flagged in the plan as "the first
    thing to cut if the plan runs long". It was not cut.

Scenario codes named in this milestone's Definition of Done:
  - None. "No scenario numbers this — it's tooling for judging *future*
    changes, not itself part of the Stage-1 gate." The substitute criterion
    (the worked example) is met.

Open questions raised for the person:
  - None new. Note that `governance` currently stands at 0.9149, not 1.0, so
    **any future change assessed with this tool starts from a baseline that
    already carries four Class 1 breaches**. The tool will correctly veto a
    change that degrades it further, but it cannot restore what is already
    failing — open items #10 and #18 remain the route to that.

Status: READY FOR NEXT MILESTONE

## Milestone 13 — v4 strategy pre-registration and testing
Date: 2026-07-29

Baseline suite (before this milestone): 564/564 passed
Final suite (after this milestone):     564/564 passed — **no code was written**

**Status: BLOCKED. No strategy work was started, and none should have been.**

This milestone's single explicit gate is unsigned, and its own governing
document says so in its own words. `STRATEGY_HISTORY.md` line 3 reads
**"Status: DRAFT — not frozen"**, and line 8: *"The document is not frozen —
and **v4 is not eligible to test** — until both are done (see freeze block,
§12)."*

Verified directly rather than taken from the plan:

  1. **§12 freeze block — all three boxes unchecked, all dates blank:**
     `[ ] Rule frozen (§2)`, `[ ] Mechanism & counterparty committed by
     Meridian (§4)`, `[ ] Kill thresholds ratified (§6)`.
  2. **§4 (Mechanism & Counterparty) is empty** — four questions, each
     carrying a bare `> _[ answer ]_` placeholder: Q1 mechanism, Q2
     counterparty, Q3 crowding, Q4 mechanism-level falsification.
  3. **§6's kill criteria KC1–KC5 remain "PROPOSED: ratify or adjust before
     freeze"** — thresholds exist as defaults, ratification does not.

**Why §4 was not filled in, explicitly.** The section's own preamble states:
*"this section is not Claude's to fill. **A Claude-proposed hypothesis was the
documented mistake in v2.** A blank or a hand-wave here means v4 is not ready
to test."* The milestone plan restates it as build step 1 — *"Wait for the
operator, not the planner"* — and CLAUDE.md's standing rules say governance
decisions are not the developer's. Filling those four answers would have
produced a testable-looking document and repeated the exact error v4 exists to
avoid. There is no "stated default" to implement here, because a default
mechanism story is precisely the defect.

**A second finding, and it is the useful part of this entry: signing the
freeze block would NOT unblock the milestone.** The plan states *"everything
else in it is mechanical once that's signed."* **That is not true**, verified
against the code and data:

  - **ETH cannot be costed.** `CostRegistry.resolve()` for `ETH-USD` raises
    `CostScheduleAbsent`; the registry holds exactly one schedule, BTC-USD at
    Kraken. §5's benchmark and KC1/KC2 are all **net of cost**, and §11
    requires backtests to run through Apex on the centralised cost model. So
    Phase 1's ETH validation cannot produce a net-of-cost number at all.
  - **ETH is not Sharia-screened.** `EligibilityRegistry.resolve()` for
    `ETH-USD` raises `EligibilityAbsent` — correctly, by Milestone 5's design
    that absence of a record is never eligibility. §8 requires Meridian to
    screen the universe *before* it is used.
  - **There is no ETH price data.** `data/` contains BTC series only
    (`BTCUSDT_1d_full.csv`, `BTCUSDT03.csv`, `btc_1m_march.csv`,
    `April_kraken.csv`, `bars.csv`). §8 specifies Binance daily spot OHLCV,
    BTC/ETH from 2017.
  - **The BTC archive fails §8's own integrity gate.** Measured:
    `BTCUSDT_1d_full.csv` spans 2017-08-17 → 2026-05-31, 3180 bars, with
    **exactly one interior gap — 2025-10-31 to 2025-12-01, the whole of
    November 2025 missing (0 bars, against 31 in each neighbouring month).**
    §8 names this specific repair as a precondition ("re-pull the missing
    Nov-2025 month") and states "a series that fails integrity is not used".

  The implementation surface itself is ready — `strategy/base.py` and the
  strategy interface exist, and the Milestone 4 cost registry is wired — so
  the "mechanical" claim holds for *code*. It fails on *inputs*.

Files touched:
  - None. `alpha/`, `strategy/` and `strategy_testing/`'s active-strategy path
    remain closed, per CLAUDE.md's standing rule that they stay shut until
    this milestone — which has not started, because it cannot.

New tests added: none. The suite is unchanged at 564/564.

Scenario codes named in this milestone's Definition of Done:
  - None reached. The DoD's concrete deliverable is "a dated, signed freeze
    block and a final KC1–KC5 verdict, recorded either way" — neither exists,
    and neither can until the gate is signed. Domain H and the K-family
    prediction-scoring scenarios continue to have no real trading decisions to
    score, exactly as Milestones 9–11 recorded.

Deviations from the plan:
  - **None, and that is the point.** The plan's build step 1 is a wait
    instruction. Executing steps 2–4 anyway would have been the deviation.

Open questions raised for the person — **all four are actionable now:**
  1. **§4's four questions** (mechanism, counterparty, crowding, mechanism-level
     falsification) — Meridian's to answer. Open item #2.
  2. **§6's KC1–KC5** — ratify or adjust the proposed thresholds. Open item #2.
  3. **§12** — sign and date all three boxes.
  4. **The ETH readiness gap** — an ETH fee schedule (a *measured* figure, not
     an invented one; relates to open items #3 and #8), an ETH Sharia screen
     (relates to open item #1's appointment), ETH price data, and the Nov-2025
     BTC repair. **Logged as open items #20-#23.**
     **CORRECTION, appended 2026-07-29 at review:** these were first logged as
     a single bundled item #20 with four sub-owners crammed into one owner
     cell and one shared checkbox. That was wrong on two counts. (1) The
     file's own rule is singular — "every item carries *an* owner and *a*
     target milestone" — and four owners with four different lead times under
     one `☐ Open` cannot show which parts have cleared; when #20/#22/#23 close
     and the externally-gated Sharia screen does not, the row would still read
     untouched. (2) The bundle was titled "ETH readiness gap", but the
     November-2025 BTC archive defect is **not ETH readiness at all** — it is
     a BTC series fault blocking different work (Phase 2 and any re-run of
     M0's correlation measurement), which the shared heading concealed. Now
     split: **#20** measured ETH fee schedule (Engineering + Operator);
     **#21** ETH Sharia screen (External, shares #1's appointment and is the
     longest pole); **#22** ETH price data (Research); **#23** BTC Nov-2025
     repair (Engineering, not gated on the freeze block at all).

Status: **BLOCKED**

## Milestone 13 — addendum: the entry above was written against a stale document
Date: 2026-07-29

Baseline suite: 564/564 passed
Final suite:    564/564 passed — **no code was written, in this addendum or the entry above**

**The Milestone 13 entry above is materially wrong, and this corrects it.**
It is not retracted — the standing rule is correct in place, never rewrite —
but it should not be read without this.

**The process failure, first, because it will recur.** This session works in
an isolated git worktree (`.claude/worktrees/m0-ledger`). `STRATEGY_HISTORY.md`
had been **substantially rewritten in the main checkout and left uncommitted**.
A worktree cannot see uncommitted changes in another tree, so it held the
committed 193-line version while the real file was 486 lines. I read the stale
copy and did not run `git status` on it before treating it as current.

| | What I read | Reality |
|---|---|---|
| Lines | 193 | 486 |
| Status | "DRAFT — not frozen" | **"SUPERSEDED — v4 withdrawn pre-test 2026-07-28"** |
| §4 | four empty `_[ answer ]_` | **ANSWERED 2026-07-28 from the Strategy Library** |
| Freeze block | §12, three unchecked | §12 **VOID**; replaced by §18 |

**The lesson, generalised:** worktree isolation protects the user's working
copy, and the price is that any uncommitted file in the main checkout is
invisible here. Any future milestone that reads a governance document must
check `git status` on it in the **main checkout** before treating it as
current. Two milestones' worth of verification discipline was aimed at commit
hashes and merge state, and none of it would have caught this, because the
file was never committed at all.

**What the record should say instead.**

  - **v4 is WITHDRAWN pre-test, not blocked.** Decision Record 01,
    `STRATEGY_HISTORY.md` §13, dated 2026-07-28. §13's own framing:
    *"WITHDRAWN, not killed"* — killed means tested and failed; withdrawn
    means refuted at the mechanism level before any clean validation data was
    touched.
  - **§4 was answered, and the answers are the withdrawal reason.** §14
    records the sequence explicitly as *question → answer → withdrawal, not
    withdrawal → justification*, and the material came from the library's
    five blind judges, not from Claude — satisfying the §4 authorship rule
    that my earlier entry was worried about. Q3 (crowding) is the decisive
    one: *"no satisfactory answer exists"*, novelty 0.04–0.25.
  - **This is the pre-registration working exactly as designed.** A hypothesis
    was specified, its mechanism was interrogated by an independent panel, and
    it died before consuming clean data. The plan's own DoD anticipated this:
    *"a killed v4 is exactly as valid an outcome as a promoted one."*
  - **§12's freeze block is void and §18 replaces it** — 1 of 5 signed:
    `[x]` v4 withdrawn (2026-07-28); `[ ]` multiple-comparisons treatment
    (§15); `[ ]` library grading contract adopted (§16); `[ ]` Module 1;
    `[ ]` Module 3.
  - **§16 supersedes KC1–KC5** for library-sourced candidates — §6 was written
    for one candidate tested alone; the library tests a queue under a stricter,
    already-pre-registered multiple-comparisons treatment.
  - **Programme status is AWAITING DATA INFRASTRUCTURE**, which §18 calls
    *"a real state, not a stall: nothing in the Stage-1 governance build
    depends on it"* — consistent with everything M0–M12 built.

**One claim in §17 was independently verifiable, and it checks out exactly.**
§17 states that the library's screening *"independently confirms the Milestone
0 finding"* — that BTC-USD alone gives effective breadth 1.00 and needs
roughly 30 years of evidence at Sharpe 0.3. Checked against this ledger's own
Milestone 0 entry: **effective breadth structurally forced to 1.00 (n=1),
years-to-evidence 67.7 / 30.1 / 10.8 / 4.2 at Sharpe 0.2 / 0.3 / 0.5 / 0.8.**
30.1 at Sharpe 0.3. The two methods — a correlation-breadth measurement and a
244-strategy blind screen — agree, having shared no inputs. §17's *"Two
methods, one conclusion"* is a real convergence, not a rhetorical one.

**What survives from the entry above, and what does not.**
  - **Survives:** the four measured input findings — ETH uncostable
    (`CostScheduleAbsent`), ETH unscreened (`EligibilityAbsent`), no ETH data
    in the repo, and the BTC archive's missing November 2025 (exactly one
    interior gap, 2025-10-31 to 2025-12-01, 0 bars against 31 either side).
    All four were measured against the code and data, not read from the
    document, so the stale copy did not affect them. §17 independently reaches
    the same conclusion about data being the binding constraint.
  - **Does not survive:** their framing. #20–#22 were scoped to *"M13 Phase 1
    ETH validation"*, a trigger that no longer exists. **Re-targeted
    2026-07-29** to "any future crypto-asset candidate on Kraken, whenever
    library wave selection surfaces one" — deliberately *not* narrowed to
    Module 3, because §17's own wave-1 data (19 of 20 non-crypto; the single
    crypto entry carrying an intraday/multi-venue data gate) does not support
    assuming ETH is next. All three also now record that they are
    **co-blocked by item #9**, the venue-identity invariant: data readiness is
    not wireability while nothing cross-checks `instrument.venue` against
    `market_event['venue']`. **#23 is unchanged** — it was never gated on the
    freeze block and is unaffected by the withdrawal.
  - **Added: open item #24**, tracking §18's three outstanding signatures as a
    pointer to the authoritative §18 block rather than a restatement of it, so
    the two cannot drift.

**Revised status.** The earlier entry's **BLOCKED** was right that no work
should proceed and wrong about why. M13's subject no longer exists in the form
the plan describes: there is no v4 to test, no KC1–KC5 verdict to reach, and
candidate selection has moved to the library's pre-registered queue.

Status: **SUPERSEDED — v4 withdrawn pre-test; programme AWAITING DATA INFRASTRUCTURE**

## Milestone 13 — addendum 2: the stale-file failure mode is closed
Date: 2026-07-29

Baseline suite: 564/564 passed
Final suite:    564/564 passed — no code was written

Short entry, recording one state change rather than new work.

**`STRATEGY_HISTORY.md` is now committed** — `a36fb36`, "Decision Record 01:
v4 withdrawn pre-test; library adopted as selection process". This closes the
failure mode addendum 1 described: while the file sat modified-but-uncommitted
in the main checkout, it was structurally invisible to this isolated worktree,
which is how Milestone 13 came to be assessed against a stale 193-line copy of
a 486-line document.

Verified after committing:
  - main checkout and worktree both hold **486 lines, identical blob
    `510cb3d3f963`**, both at HEAD `a36fb36`; `git log --all --not master`
    empty; 564/564 from the main checkout.
  - **Append-only respected: 299 insertions, 7 deletions.** Every deletion is
    superseded text corrected in place — the `DRAFT` status line, the §4
    heading, its four `_[ answer ]_` placeholders, and the §12 trailer. No
    wholesale rewrite.
  - Staged that file **alone**; the four modified `artifacts/paper/*.jsonl`
    were deliberately left unstaged.

**One deliberate deviation, recorded rather than left to be noticed.** This
commit carries **no `Co-Authored-By: Claude` trailer**, unlike every other
commit in this session. The content is the operator's, with the §4 mechanism
material transcribed from the Strategy Library's five-judge blind panel. §4's
authorship rule — *"this section is not Claude's to fill; a Claude-proposed
hypothesis was the documented mistake in v2"* — is the substantive point of the
record, so stamping a Claude co-author trailer on the commit that lands those
answers would misattribute provenance on exactly the axis the document exists
to protect. The commit message states this explicitly in place of the trailer.

**Milestone 13's status is unchanged by this:** still **SUPERSEDED — v4
withdrawn pre-test; programme AWAITING DATA INFRASTRUCTURE**. Committing the
record does not sign §18's three outstanding boxes, and nothing about the gate
has moved.

Open questions raised for the person:
  - Unchanged from addendum 1: §15 ratification, §16 adoption, Modules 1 and 3
    (open item #24). The "consider committing `STRATEGY_HISTORY.md`" question
    is now closed.

Status: **SUPERSEDED — v4 withdrawn pre-test; programme AWAITING DATA INFRASTRUCTURE**

## Milestone 13 — addendum 3: Gate 2 re-checked against the committed document
Date: 2026-07-29

Baseline suite: 564/564 passed
Final suite:    564/564 passed — no code was written

Re-checked the four input preconditions (open items #20–#23) now that
`STRATEGY_HISTORY.md` is committed and readable from this tree.

**All four measured facts still hold** — re-measured against the code and data,
not recalled:
  - `CostRegistry.resolve('ETH-USD')` → `CostScheduleAbsent`
  - `EligibilityRegistry.resolve('ETH-USD')` → `EligibilityAbsent`
  - no ETH series in `data/`
  - `BTCUSDT_1d_full.csv`: **November 2025 still 0 bars**, against 31 in
    October and 31 in December

**But the re-check found the citations were wrong, and one piece of guidance
was actively harmful.**

**1. §8 lapsed with v4, and three of the four rows were anchored to it.**
§16's remain-in-force list is **§§2, 5, 9, 10 and 11**. **§8 (Data Plan) is
not in it.** It was part of the v4 pre-registration and went with it. Rows
#21, #22 and #23 all cited §8 as their governing authority; those citations
are void. Consequences, per row:
  - **#21** — the Sharia-screening requirement survives on other authority
    (AMOS's rule, M5's registry design, item #1's appointment), but §8 is no
    longer what compels it. Re-anchored; finding unchanged.
  - **#22** — the lapse removes both the Binance-daily-spot specification
    **and ETH's designation as Phase 1 validator**. **Nothing now nominates
    ETH specifically.** The item survives as a general data-readiness gap, not
    an ETH one.
  - **#23** — the measured defect is unaffected; the authority shifts from
    §8's integrity gate to **Module 3's gap and split conventions**.
  - **#20** — did not cite §8, so unaffected by the lapse. Its §5/§11 anchors
    **survive** (§16 carries them forward, glossed *"measured costs from
    config"*). Its **KC1/KC2 reference is superseded** though, since §16
    replaces KC1–KC5 for library-sourced candidates. The requirement stands on
    §5/§11 alone.
    **CORRECTION, appended 2026-07-29 (commit `a422f75`): this is now wrong,
    and reversed by the operator within hours of being written.** §16 has been
    corrected in `STRATEGY_HISTORY.md` and **does not supersede §6**. On
    inspection the library contract's cited parameters could not be produced:
    the 10% control rate is independently confirmed (the scorecard's
    `control_flag` column and README, with MAF01 showing the mechanism
    executed, seed 20260721), but **k=20 and the null-model parameters are not
    locatable in any workbook sheet, and the source document — the workbook's
    README calls it "the Bible", v1.7 — could not be found.** The operator's
    stated reason is the principle this whole programme runs on: *"A
    pre-registration that cannot be produced carries no more weight than no
    pre-registration."* So **§6's KC1–KC5 are now the sole governing,
    pre-registered kill-criteria authority** for any future candidate,
    library-sourced or otherwise, until a locatable dated contract replaces
    them — and item #20's KC1/KC2 anchor is live again, not superseded.

**2. #22's sequencing was inverted, and the original guidance would have
caused a discipline breach.** §17 requires Module 3 to pre-register symbols,
venue, granularity, windows and gap/split conventions ***before any fetch***.
The item originally read *"can be done immediately and in parallel"*.
**Acquiring ETH data ahead of Module 3 would breach exactly the discipline
Module 3 exists to impose** — pre-registration before fetch. The row now says
this item must **not** be actioned early. Had the earlier advice been followed,
the data would have been fetched before the spec that was supposed to
constrain it.

All four rows annotated in place with dated notes; original text preserved in
every case, appended to rather than overwritten, and verified as such.

**What this does not change:** none of it signs any of §18's three outstanding
boxes, and Milestone 13's status is unchanged.

Open questions raised for the person:
  - **Is ETH still the right asset at all?** §8 named it Phase 1 validator and
    §8 is void; §17's wave-1 breakdown is 19 of 20 non-crypto, with the single
    crypto entry carrying an intraday/multi-venue data gate. Items #20–#22 are
    currently held open against "any future crypto-asset candidate on Kraken",
    which may prove to be none. Worth deciding whether they stay open, or close
    pending Module 3 naming its symbols.

Status: **SUPERSEDED — v4 withdrawn pre-test; programme AWAITING DATA INFRASTRUCTURE**

## Milestone 13 — addendum 4: full re-audit from build step 1, and the ledger caught up
Date: 2026-07-29

Baseline suite: 564/564 passed
Final suite:    564/564 passed — no code written at any point in Milestone 13

Milestone 13 was re-performed from its first build step as an audit. **The ledger had
fallen badly behind:** everything after addendum 3 — the scorecard, Module 1's ruling,
the R recompute, open items #25/#26, the §16 second correction, Module 3's spec — was
recorded only in `STRATEGY_HISTORY.md` and the vault. Grepping this ledger for
`ecf823f`, `#25` or `#26` returned **zero hits**. This addendum closes that gap and
records what the re-audit found.

**Verified correct (build steps 1–4):**
  - **§4 is answered** — 0 `_[ answer ]_` placeholders remain; filled 2026-07-28 from the
    library's five-judge panel, satisfying the authorship rule.
  - **§12 is void** and all three of its boxes remain unticked — correct, since it gated
    the withdrawn v4.
  - **Build steps 2–4 correctly never ran.** `git log` over `adaptive_apex/alpha`,
    `strategy` and `strategy_testing` since 2026-07-28 is **empty**; no v4
    implementation exists anywhere. v4 was withdrawn, so implementing, validating on ETH
    and applying KC1–KC5 were all correctly not done.
  - **§18 is 5 of 6**; **Module 3's own gate is 4 of 6**, both vendor sample-pull checks
    (EODHD, CSI Data) pending account access.
  - **Open items 1–26, contiguous**, with #20–#26 all present.

**Three defects found by the re-audit, one fixed here:**

  1. **FIXED — Module 1 was marked complete while 44 of its 64 rulings were unrecorded.**
     The sheet showed 64 rows tagged `panel-disputed`, of which only the **20**
     reclassified rows carried a ruling; the other **44 still read "owner ruling
     required"** — including **S047**, which had been explicitly ruled *"no change, kept
     at Arbitrage"*. The rulings existed in the instruction but never reached the
     evidentiary artifact, so anyone reading the scorecard saw 44 open disputes behind a
     checkbox asserting they were closed. All 44 now carry their ruling verbatim (S047's
     own wording; the 43 others *"severity-1/2 dissent, ruled insufficient to override;
     reconfirm only if/when this row is actually drawn for backtest"*), family names
     unchanged, trailing `· n<8` suffixes preserved. Re-verified: **64 disputes, 64
     ruled, 0 awaiting.** Commit `9d4a3b5`.

  2. **NOT FIXED — 11 rows carry a stale `n<8 → global fallback` marker in a family that
     is now n=8.** Module 1's reclassification lifted Arbitrage 6→8 and Systematic
     allocation 5→8. The **20 moved rows** were recomputed on the within-family basis,
     but the **11 pre-existing members of those two families were not** — they still hold
     global-fallback R values and stale markers: Arbitrage — S057, S187, S260, S265,
     S261, S047; Systematic allocation — S008, S062, S232, S207, S093. This is the direct
     consequence of the instruction to recompute *"the 20 changed rows only"*, flagged at
     the time and now concrete. **Logged as open item #27**, to be bundled with #25/#26's
     single re-rank rather than fixed piecemeal.

  3. **NOT FIXED — two §-headings contradict §18.** §6's heading still reads
     *"[ PROPOSED: ratify or adjust before freeze ]"* although §18 records §6 as ratified
     and generalized (29/07/2026). And §18's own §16 checkbox still gives its reason as
     *"cited parameters not locatable"* — language the second §16 correction (`a89ffd5`)
     struck as factually wrong. Both conclusions stand; only the stated reasons are
     stale. Flagged for the operator, not edited.

Commits made since addendum 3, now on the record:
  - `5e3f232` add the strategy scorecard (was untracked)
  - `a89ffd5` §16 second correction — W1 exists, does not supersede §6
  - `ecf823f` Module 1: 20 family reclassifications + R recompute (within-family basis)
  - `2ebcc59` §18 — reference Module 3 spec location and honest status
  - `0877ac4` §18 — Module 1 complete (corrected wording; V deferred to #26)
  - `9d4a3b5` Module 1: record the 44 no-change dispute rulings

**Milestone 13's status is unchanged, and cannot change yet.** Its subject — testing v4 —
no longer exists. Its DoD asks for *"a dated, signed freeze block and a final KC1–KC5
verdict"*: the freeze block is 5 of 6, and **no KC1–KC5 verdict exists or can exist**,
because no candidate has been tested. The single remaining gate is Module 3, blocked on
vendor account access that is nobody in this session's to grant.

Open questions raised for the person:
  - Items #25, #26 and the new #27 should be fixed as **one** re-rank: audit tie-handling,
    recompute R for the 11 stranded rows, then recompute V once across all 244.
  - The two stale headings in defect 3 above.

Status: **SUPERSEDED — v4 withdrawn pre-test; programme AWAITING DATA INFRASTRUCTURE (Module 3, vendor access)**

---


---

> ## ADDENDUM-NUMBER COLLISION — ~~UNRESOLVED, AWAITING RULING~~ **RESOLVED 2026-08-05 (A-minimal)**
>
> **[MERGE 2026-08-05]** `worktree-m0-ledger` (9 commits, 2026-07-30) was merged
> into master today. Both branches independently used the heading
> **"Milestone 13 — addendum 5"** for different content:
>
> | Side | Commit | Date | Content |
> |---|---|---|---|
> | worktree | `425e6f5` | 2026-07-30 | ledger caught up to the six commits since addendum 4 |
> | master | `fc01b82` | 2026-07-31 | Kraken redo realized-cost data point (open item #37) |
>
> Master's addenda 6-14 and its closing verification report were all numbered
> against a sequence that had already been consumed.
>
> ~~**Both are retained verbatim below, in date order, and NEITHER is renumbered.**
> Append-only discipline forbids rewriting either side, and the renumbering is a
> ledger-integrity decision for the operator. The worktree entries (2026-07-30)
> appear first, master's (2026-07-31 onward) after. Proposed resolutions are set
> out in the merge report; none has been applied.~~
>
> **[RESOLUTION, ruled by Hussain 2026-08-05 — option A-minimal. Paragraph above
> struck rather than deleted; it was true when written.]**
>
> - The **earlier** entry keeps the number: `425e6f5` (2026-07-30) remains
>   **addendum 5**, in place, unedited.
> - The **later** entry, `fc01b82` (2026-07-31, Kraken realized-cost), was
>   renumbered to **addendum 15** and moved to the end of the addendum sequence.
>   Its content is byte-identical to what was committed; only the heading number
>   and the position changed, and a dated note sits at both the old and the new
>   location.
> - **Addenda 6-14 and the closing verification report were not touched.** That
>   is the whole point of A-minimal: those nine entries are cross-referenced by
>   number elsewhere, and renumbering them to close a one-entry gap would break
>   more citations than it fixes.
>
> **Known cost, stated rather than hidden: the sequence now reads 5, 6 … 14, 15,
> and addendum 15 predates 6-14 chronologically.** Every entry carries its own
> date; the ordinal is an identifier, not a timeline. Addendum 15 sits before the
> closing verification report, so the closing report remains the last document in
> the milestone — if you would rather it sat after, that is a one-block move and
> this note is the record that the placement was a choice.

---

## Governance addendum — ARCH-06 amendment: the Sharia-screened / Sharia-compliant claim split
Date: 2026-07-30

Baseline suite (before this addendum): 594/594 passed
Final suite (after this addendum):     635/635 passed (+41, all new)

**Ratified 2026-07-30 by Hussain, Chief Technology Officer and named governance
authority for AMOS. Decision: APPROVED. No conditions stated.** Filed here per
the amendment's §8 instruction that `MILESTONE_LEDGER.md` — dated and
git-tracked — is the record of whether a governance decision is actually in
force, and that a vault note describing a decision is not itself that record.

Source documents (vault, not git-tracked):
  - `03-decisions/ARCH06-Amendment-Sharia-Screened-Compliant-Split.md`
  - `03-decisions/AMOS_Sharia_Advisory_Board_Approval_Pack_v1.0.docx`

**What the amendment changes, in one sentence.** AMOS stops asserting
**"Sharia-compliant"** as its default operating claim and asserts
**"Sharia-screened"** instead — a factual, referenced, non-religious claim
requiring no external ruling — reserving "Sharia-compliant" for the point, if
any, where the claim is relied on by someone outside the engineering team.

**Why the distinction is not cosmetic.** The two claims have different
truth-makers. Screened is something engineering can make true by applying a
published methodology mechanically and storing the reference. Compliant can be
made true only by a named, appointed Sharia authority reviewing these specific
instruments — §14 bars AI from it, §12 reserves it to religious authority
rather than engineering sign-off. The repo asserted the second while only ever
having done the first: `ruling_authority` has been `None` on every record since
Milestone 5, deliberately, while `README.md` simultaneously described the
system as "Sharia-compliant". That is the gap this closes.

**G1-CERT is claim-triggered, not stage-triggered — the load-bearing design
choice.** Tying certification to Stage 4 was rejected in the amendment's §1 for
two reasons worth restating, because both look like details and are not. Stage
4 / A5 is recorded in the Milestone 6 ledger entry as **deferred, no path
built**, so gating certification there would put the requirement past the edge
of anything built or scheduled — functionally identical to deleting it. And it
runs backwards: the authority ladder escalates review as risk escalates, so
gating certification at the top of it would hand the highest-authority tier the
*least* Sharia scrutiny.

Files touched:
  - `adaptive_apex/compliance/eligibility_registry.py` — `CertificationLevel`
    (INCOMPLETE / SCREENED / CERTIFIED) on `EligibilityRecord` and
    `EligibilityAnswer`, defaulting to INCOMPLETE; a `certification_note`
    field; three new `register()` guards; `_validate_ruling_authority`; a
    public `records` accessor; the interim BTC-USD/Kraken record moved to
    SCREENED with the Approval Pack attached as `source_ref`.
  - `adaptive_apex/compliance/g1_cert.py` — **new.** G1-CERT itself:
    `ClaimPosture`, `evaluate_g1_cert`, the generated-output scan, and
    `APEX_DECLARED_CLAIM_POSTURE`.
  - `adaptive_apex/compliance/purification.py` — the §6 sweep's open question
    on whether screening still carries a purification obligation, answered
    provisionally (it does) with the reasoning recorded.
  - `adaptive_apex/config.py` — `get_compliance_config()`.
  - `config/system.yaml` — a `compliance:` block declaring the claim posture.
  - `tests/test_g1_cert.py` — **new**, 41 tests.
  - `README.md`, `STRATEGY_HISTORY.md` — §6's sweep, corrected in place.
  - Vault: `01-architecture/S43-governance-gates.md` (§43 canonical text),
    `03-decisions/AMOS-approval-pack-v1.0-ported.md` (new),
    ~~`03-decisions/Interim Sharia Screening Framework.md`~~ (DR02 retitle, found
    already applied), `05-build/open-items.md` (ratification table).
    *(Path corrected in place 2026-08-05: now
    `03-decisions/DR02-interim-sharia-screening-framework.md`. Accurate as
    written — that WAS the filename on 2026-07-30. The retitle had dropped the
    `DR02-` prefix, which on 2026-08-05 caused a filename search to conclude
    DR02 did not exist; the prefix has been restored and the title is
    unchanged. The struck path is left visible because it is what this entry
    recorded at the time.)*

### The "Mr. Mufti" guard

The Approval Pack names its high-level adjudicator as **"Mr. Mufti"** — two
honorifics and no person. No affiliation, no credentials, no identity anyone
could later check a review against. `register()` now refuses that shape of
string for `ruling_authority` outright, requiring `<name>, <credential or
affiliation>` with at least one non-honorific token in the name part.

This is strict on purpose. Every record in the build carries
`ruling_authority=None`, so the only string this guard can ever reject is the
**first real one somebody enters** — which is the one occasion strictness is
worth having, and the one occasion nobody will be in the mood for it. Alongside
it: `CERTIFIED` additionally requires a `certification_note` confirming the
named authority reviewed *this* instrument, which is what stops certification
being manufactured by adding a name to an existing engineering-judgment record.

### The two Definition-of-Done tests, and why they come as a pair

`test_g1_cert_does_not_fire_at_the_current_declared_position` and
`test_g1_cert_fires_the_moment_external_reliance_is_declared`. The second is a
negative control, and without it the first would be worth very little: a gate
that has never been tripped and a gate that *cannot* be tripped produce the
same green tick. That is the M9 false-PASS sweep's Layer 2 distinction, applied
here before it could become a finding rather than after.

The first test is written as a proof rather than an assertion. It does not take
"no external compliance claim is made" on trust from the config file — it scans
what Apex actually generates (every registry summary, the compliance gate's
decision, `README.md`, `STRATEGY_HISTORY.md`, and every text artifact under
`artifacts/`) and shows the claim is absent there. The config declaration is
descriptive, exactly as the governance block above it is; what makes it true is
the evidence, and a declaration that could not be contradicted by evidence
would be worth nothing. The test asserts the surface list is non-trivial before
concluding it is clean, so "nothing found" cannot be produced by "nothing
looked at".

Both hold with `certification_level=INCOMPLETE` on every record, per §7 — the
flag being up is not what G1-CERT checks for, and a parametrized test proves
the dormant case stays dormant and the triggered case stays triggered against a
fully INCOMPLETE register.

### The output scan, and what it is not

Amendment §4 asks for structural enforcement that no generated output renders a
non-CERTIFIED record as "compliant". The first implementation was a substring
scan for "compliant" — and it immediately flagged the amendment's *own
corrective prose*: "*Screened*, not *compliant*", "the screened/compliant claim
split". A scan whose first act is to condemn its own remedy gets switched off,
and then catches nothing. It was replaced with an assertion-shaped rule
(compound claims and affirmative predicates, negations exempted).

**Its limits are recorded as a test, not only a docstring.** "Approved by our
scholars" passes it. This is a backstop against careless phrasing, not a
substitute for §6's human sweep, and that sweep stays in the process.

### Three things deliberately not done, each surfaced rather than resolved

  1. **`g1_ready()` still implements the pre-amendment G1.** The ratified §43
     text says G1 approves the *screening* record and does **not** require
     `ruling_authority`; the code still requires it. This is the one place
     where code and ratified architecture now disagree, and it is left open
     knowingly. Reasons: the accompanying work order scopes the code change to
     the schema and the G1-CERT tests and does not include it; G1 is one of
     Stage 1's three entry gates, so making it passable on the interim record
     is a **gate conferral** — a governance act, not a documentation change;
     and it would regress M5's two Definition-of-Done tests (`test_e9`,
     `test_production_registry_g1_is_unpassable`), which should be rewritten in
     the same change that rewires the rule, so the record shows one decision
     rather than a test quietly relaxing. **G1 stays unpassable meanwhile — the
     gate refuses more than the architecture now requires, never less.**
     Recorded in the code, in vault §43, and here. **Needs a decision.**

  2. **Whether outside capital alone triggers G1-CERT.** §7's boundary
     condition says it does — *"outside capital enters, or 'compliant' is
     asserted"*, either one. §2 says the screened claim may appear "in any
     external material", which read alone would permit outside capital under a
     screened-only claim. §7 is the more specific statement and is the
     conservative direction, so **§7's default is implemented** and the tension
     is flagged, per the standing rule on governance calls. **Needs a
     decision.**

  3. **`SCREENED` at evidence tier S1.** §4 says SCREENED requires a
     `source_ref` "at evidence tier S2 or above". Read by *strength* that would
     mean {S1, S2} and would exclude S4 — impossible, since the amendment's own
     worked example is the S4 BTC-USD record. So it is read numerically as
     S2/S3/S4, which has the odd consequence that an **S1** record ("clear
     mainstream position", the strongest tier) cannot be SCREENED. No S1 record
     exists, so nothing is blocked today. **Flagged for the appointed
     authority.**

Also carried, from the Approval Pack diff recorded in the ported vault note:
§5 permits APPROVED on "a named recognised ruling authority **or named AMOS
house determination**"; the code permits only the first, because DR02's
safeguard S1 exists to close exactly that second door. Divergence is in the
conservative direction; left as-is and flagged.

A second, smaller carry from the same diff: §6 introduces live-verification
deadlines (10 business days to resolve, mandatory escalation at 30 calendar
days) that **DR02 does not contain**. DR02 leaves the maximum unverified-hold
period unset and makes G5 unpassable until it is set. These figures are not
wired anywhere, and whether they satisfy DR02's G5 condition is the appointed
authority's call.

**One document named in the work order was not found in the vault:**
`ARCH06-Amendment-Process-and-Template.md`. Its §3 correct-in-place convention
and §8 dated-header recommendation were followed as described *within the
amendment itself*, and as already applied to DR02, but the template was not
read directly.

Open item #1 (Sharia authority appointment) is unchanged in substance and
clarified in role: it is now understood as the trigger for **G1-CERT**, not for
G1 itself.

Status: **RATIFIED AND IN FORCE — 2026-07-30. Three governance calls surfaced
above await a decision; none blocks the current position.**

---

## Governance addendum 2 — G1 rewired to the redefined §43; the code/architecture divergence is closed
Date: 2026-07-30

Baseline suite (before this addendum): 635/635 passed
Final suite (after this addendum):     639/639 passed (+4 new, 2 rewritten in place)

The addendum above surfaced three governance calls and left them open. **The
architecture owner directed the first one closed the same day: rewire
`g1_ready()` and update M5's tests.** This records that.

**What changed.** `EligibilityRegistry.g1_ready()` implemented the
*pre-amendment* G1 — it required `ruling_authority` on every record. §43 as
redefined asks something different:

> G1 approves that each instrument in the traded universe carries a Sharia
> SCREENING record — a named, versioned, sourced methodology consistently
> applied — recorded in the eligibility registry with evidence tier S1-S4. G1
> does NOT require `ruling_authority` to be populated.

`g1_ready()` now tests exactly that: every record carries a screening record
(`certification_level` is not INCOMPLETE), and no record sits at evidence S5.
The ruling requirement did not disappear — it lives in G1-CERT, which fires on
external reliance rather than on any stage.

**Two implementation choices, both deliberate:**

  1. **G1 reads `certification_level` rather than re-deriving "is this
     screened" from `evidence` + `source_ref`.** `register()` already enforces
     what SCREENED requires, and a second definition of screening living in the
     gate could drift from the first. That is R-002's exact shape — two
     disconnected sources for one fact — and this programme exists to fix it.
  2. **An explicit S5 check was added, and it closes a real hole rather than
     restating one.** SCREENED already excludes S5 at registration, but
     CERTIFIED carries no evidence-tier guard. Without the check, a record
     could be ruled on by a named authority while its evidence was still
     recorded as *unresolved or conflicting*, and pass G1. §43 names S1-S4;
     `test_e9d` is the case.

### The consequence, stated plainly, because it is the point of the change

Under the old rule `g1_ready()` **could not return True**: `ruling_authority`
is `None` on every record, no authority is appointed, and open item #1 has the
longest lead time in the programme with no target milestone. G1 was
unsatisfiable by construction.

**It now returns True against the shipped register.** The interim
BTC-USD/Kraken record is SCREENED with the Approval Pack stored as its
`source_ref`, which is precisely what redefined-G1 asks for. Screening is
something engineering can complete, and it has been completed.

**Ready is not passed, and the distinction is load-bearing.** `g1_ready()`
answers "is the registry evidence in place". Conferring a gate is a governance
act recorded in `config/system.yaml`'s `gates_passed`, which ships `[]`, and
nothing in the registry can perform it. Reading a True here as "G1 passed"
would be the same error the authority model's *"a declared stage is not
self-certifying"* rule exists to prevent. `test_g1_evidence_being_ready_is_not_
the_same_as_g1_being_passed` asserts both halves against the shipped config so
the distinction is checked rather than merely written down.

### Open item #10's dormancy rationale is now obsolete — corrected in place

This is the part that should not be missed. Item #10 (F3-4's gate-evidence
half: `gates_passed` is trusted as given, with no binding to a §41 evidence
package) is tracked as unexploitable, and its 2026-07-28 traceability note
argued the trigger could not fire on the critical path because:

> *"G1 ... cannot be conferred without a named `ruling_authority`
> (`EligibilityRegistry.g1_ready()`, M5) — that's item 1, external, no target
> milestone, parallel-track only."*

**That is no longer true.** G1's registry evidence is complete, so the first
gate conferral is no longer gated behind an external appointment with no
timeline — it is gated only on somebody choosing to confer G0/G1/G2. The item
remains unexploitable today (`gates_passed` is still `[]`, and conferral is a
human act), but the reason it was *unhurried* has gone. Its own deadline
column names M14 "or earlier at the first gate conferral, whichever comes
first"; the second clause just got materially more likely. Corrected in place
in the vault's `open-items.md`.

### M5's Definition-of-Done tests, rewritten rather than deleted

Both were rewritten in this commit, with the supersession stated in each
docstring so a reader sees a decision rather than a test quietly relaxing:

  - `test_e9_g1_unpassable_while_no_record_carries_a_ruling_authority` →
    `test_e9_g1_unready_while_a_record_carries_no_screening_record`. **The
    DoD's shape survives**: G1 still returns False however many records exist,
    and still names what is missing. What changed is *what* is missing. It now
    also asserts the blockers say nothing about rulings.
  - `test_production_registry_g1_is_unpassable` →
    `test_production_registry_g1_evidence_is_now_complete`. The assertion
    flips from False to True.

Three tests were added alongside them: `test_e9c` (G1 passes on a screened,
sourced, unruled record — the redefinition stated positively and isolated),
`test_e9d` (the S5 hole), and
`test_the_shipped_record_still_cannot_satisfy_g1_cert` — because DR02's
safeguard S1 survives the amendment intact and it was worth proving rather
than assuming. An empty `ruling_authority` no longer blocks the screening
gate; it still blocks the compliance claim, so **the interim list still cannot
become the compliance basis**, which is the whole of what S1 was protecting.

Files touched:
  - `adaptive_apex/compliance/eligibility_registry.py` — `g1_ready()` rewired;
    the module docstring's rule 4 and the interim-record comment corrected,
    both of which asserted G1 was unpassable.
  - `tests/test_eligibility_registry.py` — two tests rewritten, three added.
  - Vault: `01-architecture/S43-governance-gates.md` (divergence note replaced
    with the closure and its consequence), `05-build/open-items.md` (item #10
    corrected in place; ratification row (a) marked resolved).

**Still open from addendum 1, unchanged:** (b) whether outside capital alone
triggers G1-CERT — §7's default is implemented; (c) `SCREENED` being
unreachable at evidence tier S1 under §4's "S2 or above". Note that (c) does
**not** affect G1: §43 admits S1-S4 and `g1_ready()` reads
`certification_level`, so an S1 record would fail G1 today for a labelling
reason rather than a substantive one. No S1 record exists, so nothing is
blocked — but that is the shape the gap would take, and it is worth knowing
before the first S1 record is written.

Status: **CLOSED — code and ratified §43 agree. Two governance calls remain
open; neither blocks the current position.**

---

## Milestone 13 — addendum 5: the ledger caught up again, and what the catch-up found
Date: 2026-07-30

Suite at addendum 4:            564/564 passed
Suite at the end of this work:  594/594 passed (+30)
Suite at time of writing:       639/639 — the extra 45 are the two governance
                                addenda immediately above, not Milestone 13.

**Addendum 4 was written because the ledger had fallen behind. It has fallen
behind again, the same way, within a day.** Six commits landed after
`ff16dcd` (addendum 4 itself). Grepping this ledger for any of them —
`36eca1c`, `c9d6c09`, `3e9e8d2`, `6bb792e`, `e7c6cd5`, `4675c7a` — returned
**zero hits** before this entry. Everything below was recorded only in commit
messages and the vault's open-items register.

That this recurred immediately after an addendum whose stated purpose was to
close it is the finding, not the backlog itself. The mechanism is visible in
the record: work is done in a session, committed with a thorough message, and
the ledger update is treated as a separate step that then doesn't happen. A
commit message is not the ledger — it is not read bottom-up by the next
session, and `CLAUDE.md` points a resuming session here.

### What landed, in true commit order

Note the order below is by commit timestamp, which is **not** the order the
suite counts imply. See "the baseline numbers do not chain" further down.

  1. **`36eca1c` 12:26 — open item #31, the hardcoded Coinbase path.**
     `run_paper_bot.py` hardcoded `venue="coinbase"` in two places while the M4
     cost registry has only ever held a Kraken schedule. Both sites now take an
     explicit venue with no default, and `main()` preflights it through
     `CostRegistry.resolve()` so an unregistered venue stops the run with
     `CostScheduleAbsent` rather than falling through to `execution/fees.py`'s
     pre-M4 table. **This removed the last live route to the second cost
     source — R-002's own defect shape.** A third hardcode site
     (`indicator_engine.py`'s docstring example) was found by the new test.
     Coinbase removed from `DEFAULT_FEE_SCHEDULES` and `config/system.yaml`.
     The 9 historical Coinbase decision records in `artifacts/paper/`
     deliberately untouched — evidence of what happened. Suite 572 → 578.
  2. **`c9d6c09` 12:32 — open item #30, colliding `trade_id`.**
     `build_trade_id` was `f"{symbol}:{entry_ts}"`, so two trades on the same
     symbol at the same bar collide by construction; all 110 records in each of
     `entries`/`exits`/`realized_trades` carry one value. Now
     `f"{symbol}:{entry_ts}:{bar_index}:{mode}"`, lifted verbatim from
     `t1_strategy_tester.py` rather than inventing a second scheme.
     `OpenPaperPosition` gains `entry_bar_index` so the ordinal is stored, not
     recomputed at each of the four derivation sites. Suite 578 → 584.
  3. **`3e9e8d2` 12:49 — open items #25/#26/#27, the single re-rank.**
     This is the item addendum 4 raised as an open question ("should be fixed
     as **one** re-rank"), and it was done as one. `R_raw` reproduced exactly
     from the judgments log for all 244 rows, confining the defect to the
     percentile step. **Scope was wider than #27 recorded:** Module 1 changed
     the size of 10 of 15 families, not 2, so every unmoved row in an affected
     family had been ranked in an arena that no longer existed — 172 R cells
     and 209 V cells changed, against #27's estimate of 11 stranded rows.
     `tools/scorecard_rank.py` makes the header comments' "recompute from the
     log, do not hand-edit" instruction enforceable rather than aspirational.
     Suite 564 → 572.
  4. **`6bb792e` 12:58 — the counterparty-act observation field** (DR03 §46.7).
     Two grains: Post-test outcomes col 20 as the log, scorecard col 25 as a
     rollup pointer. Col 17 untouched and still the definitional *predicted*
     read — keeping predicted and observed separate, because merging them is
     the same two-meanings-in-one-cell defect as R-002. The exclusion from the
     pre-registered screen is verified **structurally, by mutation**: col 25 is
     mutated across all 244 rows and every derived value must come out
     unchanged. Suite 584 → 589.
  5. **`e7c6cd5` 13:44 — a correction to 3e9e8d2, deliberately empty.**
     3e9e8d2's message stated 14 V-inversions; measured against the pristine
     pre-Module-1 sheet the count is **21 adjacent, plus 4 non-adjacent (25
     total)**. The original message was left as written and corrected by a new
     empty commit rather than rewritten — the append-not-overwrite convention
     applied to commit messages, which is the right call and worth noting as
     precedent.
  6. **`4675c7a` 15:28 — open item #34, `U_verdict`.** Implemented as a dissent
     fraction; U1 specifies normalised Shannon entropy. Not a rounding
     difference: dissent cannot separate a 3-2 split from a 3-1-1 split (both
     0.400) where entropy gives 0.613 and 0.865, and caps at 0.600 where the
     specified measure reaches 0.960 — so it **systematically understated
     where a backtest buys most information**, which is what U exists to rank
     on. 198/244 U values changed, 114/244 bands migrated. The superseded
     measure retained in col 26 as a shadow that feeds nothing, proved by
     mutation rather than assertion. V unaffected and needed no second
     re-rank — re-checked *after* the write, not only before. Suite 589 → 594.

### The baseline numbers do not chain, and the reason matters

Read in commit order the reported suites are 572→578, 578→584, **564→572**,
584→589, 589→594. The third is not a typo: `3e9e8d2` was authored against the
post-addendum-4 baseline of 564, in parallel with `36eca1c`/`c9d6c09`, and
committed onto the same branch afterwards. Each session measured its own
baseline honestly; the numbers only chain if you know they were parallel.

**Verified independently rather than reasoned about:** the five test files
those commits added or touched hold exactly **30 tests** today
(`test_single_venue_discipline`, `test_trade_id_uniqueness`,
`test_scorecard_ranking`, `test_counterparty_column_excluded`,
`test_dissent_shadow_excluded`), and 594 − 564 = 30. The endpoint is right and
no test went missing; only the intermediate baseline is a parallel-branch
artifact.

This is the M13 addendum 2/3 stale-file failure mode wearing new clothes —
there it was a worktree reading a stale committed file, here it is two
worktrees each measuring a live one. **Worth stating plainly because this
session did it too:** the governance addenda immediately above record a baseline of 594,
measured in a worktree, and would read as sequential to anyone who did not
know a parallel branch existed. A suite count is only interpretable next to
the commit it was measured at.

### Addendum 4's three defects, re-checked

  1. **Defect 1 (44 unrecorded Module 1 rulings) — remains fixed**, at
     `9d4a3b5`. No change.
  2. **Defect 2 (11 rows with stale `n<8` markers) — FIXED**, at `3e9e8d2`,
     and the real scope was 172 R cells across 10 families rather than 11 rows
     across 2. Addendum 4 recorded this as "to be bundled with #25/#26's single
     re-rank rather than fixed piecemeal"; that is what happened.
  3. **Defect 3 (two stale §-headings) — STILL OPEN, both halves.** Re-checked
     directly in `STRATEGY_HISTORY.md`:
       - **line 198** still reads `## 6. Pre-Committed Kill Criteria — *[
         PROPOSED: ratify or adjust before freeze ]*`, although §18 records §6
         as ratified and generalized on 29/07/2026.
       - **lines 523–525**, §18's §16 checkbox, still gives its reason as
         *"governing contract's cited parameters not locatable"* — the language
         the second §16 correction (`a89ffd5`) struck as factually wrong.
     Both conclusions stand; only the stated reasons are stale. Flagged for the
     operator, not edited, per addendum 4's own handling of the same rows.
     *(Method note: a first grep for the §16 phrase returned nothing and
     briefly looked fixed — the phrase wraps across two lines. Recorded because
     a single-line grep is not evidence of absence in this file.)*

### One new finding

**§18's Module 1 checkbox is now understated.** The corrected-wording row
(`0877ac4`) records *"**R recomputed** ... **V deferred to open item #26**, to
be recomputed once together with #25's tie-handling fix"*. #26 and #25 were
discharged by `3e9e8d2` — V *has* now been recomputed across all 244 rows. The
row's deferral is satisfied and the row has not been updated to say so.
Flagged, not edited: it is an evidentiary gate row, and ticking or amending one
is the operator's act.

### Open items register — five fixed items are still marked Open

The register now runs **1–34, contiguous** (it was 1–26 at addendum 4). Status
as recorded there versus what the commits above actually did:

| Item | Register says | Actually |
|---|---|---|
| #25, #26, #27 | ☐ Open | **Discharged** by `3e9e8d2`, which names all three in its subject |
| #30 | ☐ Open | **Partially** fixed by `c9d6c09` — the key is collision-resistant going forward. Its own message notes two residuals: whether the 110 identical rows are one trade re-logged or distinct trades stamped alike, and `decisions.jsonl`'s missing id/timestamp field |
| #31 | ☐ Open | **Discharged** by `36eca1c` |
| #32, #33, #34 | ☑ Resolved | Correct |

The pattern is legible: the later session closed the items it raised itself
(#32–#34) and left the earlier ones open. **The register currently overstates
outstanding work by four items and mis-states a fifth.** Not edited here — the
ask was a ledger update, the register is vault-side and operator-owned, and
#30's residual needs a judgement that isn't engineering's to make. The rows
above are the one-minute version of that action.

### Milestone 13's status is unchanged

Nothing above touches the reason M13 cannot close. Its subject — testing v4 —
still does not exist; v4 was withdrawn pre-test. **§18 remains 5 of 6**, the
single outstanding gate being **Module 3**, blocked on EODHD and CSI Data
account access that is nobody in this session's to grant. No KC1–KC5 verdict
exists or can exist, because no candidate has been tested.

What the six commits above did is raise the quality of the *scorecard* — the
instrument that will choose the next candidate — not advance the milestone.
Three of them (#25/#26/#27, #34, and the V-inversion correction) found that a
pre-registered, owner-signed rule had been silently violated by its own
implementation. That is worth stating as a pattern rather than three
incidents: **every derived column checked so far against its own written rule
has failed that check** — R, V, and U_verdict — and the only reason each was
caught is that somebody recomputed it from the log rather than reading it.
`scorecard_rank.py` now derives R, V, T and U from the judgments log, so the
next silent violation is a test failure rather than a discovery.

Status: **SUPERSEDED — v4 withdrawn pre-test; programme AWAITING DATA
INFRASTRUCTURE (Module 3, vendor access).** Unchanged from addendum 4.

---

## Governance addendum 3 — DR02's G5 condition wired: the unverified-hold period now gates the gate
Date: 2026-07-30

Baseline suite (before this addendum): 640/640 passed
Final suite (after this addendum):     657/657 passed (+17 new; 2 existing tests
                                       repointed, subject intact — see below)

**How this was found.** Asked whether the Sharia block was now lifted after the
G1 rewire, the honest answer required checking each piece of the Sharia surface
rather than answering from the G1 change alone. Grepping for DR02's G5
condition returned nothing: `G5` appeared only in the Fix 3 stage table and the
scenario harness, and **nothing anywhere checked an unverified-hold period.**

DR02 is unusually explicit that this is not acceptable:

> **G5 shall not pass while the maximum unverified-hold period is unset.**
>
> A condition on the gate, not a reminder. G5 authorises non-zero capital,
> which is precisely the point at which R3's reasoning expires. Wiring it into
> the gate means the deferral cannot outlive its own basis.

It was neither a condition nor a reminder — it was a sentence in a decision
record with no counterpart in code. This closes that.

**Why G5 specifically, and not some general "unverified hold" check.** R3 defers
the entire question on a stated basis: *"no capital is deployed before Stage
2. A paper position holds no asset and earns no income, so there is nothing to
divest and nothing to purify."* G5 is the gate that authorises non-zero
capital. It is therefore the exact moment R3's basis expires — not Stage 2's
entry generally, not G4 (which authorises the operating mode and confers no
capital authority, per Fix 3 D2). Putting the condition anywhere else would
either fire too early, blocking work R3 explicitly permits, or too late, which
is the failure DR02 names.

Files touched:
  - `adaptive_apex/compliance/eligibility_registry.py` — `UnverifiedHoldRuling`,
    `unverified_hold_ruling()`, `g5_ready()`.
  - `adaptive_apex/governance/authority.py` — `GatePrecondition`, an optional
    precondition table on `AuthorityModel`, `canonical_gate_preconditions()`,
    and `build_default_model()` composing it.
  - `tests/test_g5_unverified_hold.py` — **new**, 17 tests.
  - `tests/test_authority_model.py` — two tests repointed, see below.

### The split: the fact lives in compliance, the refusal lives in governance

Whether the period has been ruled is a **compliance** fact — it is DR02's, and
DR02 carries it to the Sharia authority as item 2. Refusing a gate is a
**governance** act. So `g5_ready()` sits in the registry beside `g1_ready()`,
and `build_default_model()` reads the answer from there rather than restating
it. `test_the_canonical_precondition_reads_compliance_not_a_local_copy` pins
that they cannot drift: a second answer to "is the period set" living in the
governance module would be R-002's shape re-grown in a new place, which is the
one defect this programme is named after.

`AuthorityModel()` itself stays precondition-free — the pure statement of Fix
3's table that its docstring describes. Composition is an explicit act at the
production builder, so a precondition can never arrive by accident in a context
that only meant to ask what the mapping says.

### Three choices in the ruling object, each closing a way to get it wrong

  1. **Unset is the absence of the object, never a sentinel.** A `max_days=0`
     or `-1` meaning "not yet ruled" would be two meanings in one field, and
     something downstream would eventually compare a holding period against it
     as though it were real. Non-positive values raise; so does `True`, which
     is an `int` in Python and would otherwise pass as a one-day period.
  2. **The ruling carries its own `ruling_authority`**, validated by the same
     guard as every other one. DR02 carries this *to the Sharia authority*, so
     a period set by engineering is not the thing DR02 is waiting for. "Mr.
     Mufti" cannot set it either.
  3. **`g5_ready()` fails closed.** Called with no argument it refuses. The
     failure mode worth designing out is the one where forgetting to pass an
     argument silently authorises capital.

The precondition is also checked against the gates a request **relies on**, not
only those it lists — so declaring Stage 2 while omitting G5 from
`gates_passed` is not a route around it.

### Two Milestone 6 tests were repointed, and that needs stating plainly

`test_f2_3_boundary_crossed_via_recovery_restoration_is_refused` and
`test_f3_2_correct_g4_then_g5_order_is_accepted` both began failing. Neither is
about G5's precondition: the first tests D3's recovery pin, the second D2's
ordering rule. Both used **a fully-gated Stage 2 request as scaffolding**, and
that scaffolding now refuses for a reason unrelated to what they assert.

They were moved to a new `MAPPING_ONLY_MODEL` (`AuthorityModel()`, no
preconditions) rather than having their assertions weakened, since their
subject is the table. **The cost of that is real and was paid back rather than
absorbed:** the suite would otherwise have lost its only proof that the
*production* model can ever permit a Stage 2 request, and a harness that always
refuses tests nothing — which is the exact property the second of those tests
exists to guarantee. `test_the_gate_opens_once_the_period_is_ruled` re-covers
it against a model whose precondition is satisfied.

This is the same pattern as M5's `test_e9` rewrite earlier today: a ratified
rule supersedes a test's assumption, and the test is adapted in the same commit
with the supersession stated in its docstring, so the record shows a decision
rather than a test quietly relaxing.

### Blast radius

`build_default_model()` is used by `runtime/kernel.py`, `runtime/pipeline.py`
and `scenarios/apex_harness.py`, so all three now carry the precondition.

  - **At the shipped position it is a no-op**, verified rather than assumed:
    `config/system.yaml` declares Stage 0 / LOCAL / A1 / no gates, which
    resolves permitted with no reasons.
    `test_the_shipped_position_still_resolves` asserts it, the same negative
    control the M6 preflight-reorder addendum used.
  - **Stage 0 and Stage 1 are untouched**, which matters because R3's deferral
    is explicitly *"before Stage 2"* — a condition that reached back would
    block work DR02 permits.
  - **The F3 scenarios expect refusal already** (F3-1: micro-live with G4 and
    not G5; F3-2: G5 before G4), so the added reason does not change their
    verdict.

### What this changes about "is the Sharia block lifted"

Both directions, and they are worth reading together. G1's block was lifted
earlier today — screening is complete and `g1_ready()` returns True. **G5's
block was never enforced and now is.** The Sharia surface did not simply
loosen: one gate opened because its evidence was genuinely satisfied, and
another closed because its stated condition finally has code behind it.

Narrowly, this closes **open item #10** for one gate on one machine-checkable
condition — a G5 claim is now bound to its evidence rather than trusted as
given. **The general case remains open** and should not be marked otherwise:
every other gate in `gates_passed` is still accepted on assertion.

### Still open on the Sharia surface

  - **No Sharia authority appointed** (open item #1). This now blocks three
    things: `Status.APPROVED`, `CertificationLevel.CERTIFIED`, and — as of this
    change — the unverified-hold ruling, and therefore G5. G1-CERT remains
    dormant-not-satisfied.
  - **Purification is still a stub.** `PurificationPolicy` performs no
    calculation; DR02's carried item 4 is outstanding and, in DR02's own words,
    blocking a cost component. Approval Pack §7 supplies an interim hierarchy
    that is not wired to anything.
  - The two governance calls from addendum 1 — whether outside capital alone
    triggers G1-CERT, and `SCREENED` being unreachable at evidence tier S1.

Status: **DR02's G5 enforcement clause is live.** G5 is unpassable until a
named, credentialed Sharia authority rules the maximum unverified-hold period.

---

## Governance addendum 4 — interim hold policy accepted: G5 unblocked through Stage 3
Date: 2026-07-30

Baseline suite (before this addendum): 657/657 passed
Final suite (after this addendum):     668/668 passed (+11 new)

**Decision, and whose it is.** Addendum 3 wired DR02's G5 condition and, in
doing so, put the Sharia authority appointment (open item #1 — no target
milestone, longest lead time in the programme) on the critical path to
**Stage 2**. Asked for that to be unblocked through Stage 3, three options were
put to the named governance authority:

  1. an interim governance override,
  2. amending DR02's enforcement clause,
  3. removing the G5 precondition.

**He chose (1), 2026-07-30.** It is the only one of the three that neither
edits a ratified Sharia decision record nor lets the code contradict one.

### What was explicitly not done

**Hussain was not recorded as the ruling authority.** He is Chief Technology
Officer and AMOS's named governance authority; he is not a Sharia adjudicator,
and §14 places Sharia interpretation outside both AI and engineering. Writing
his name into `ruling_authority` to satisfy the gate would have been the "Mr.
Mufti" defect wearing a different hat — a non-Sharia authority populating a
Sharia ruling field — three weeks after this programme built a guard
specifically to stop that. `UnverifiedHoldRuling` is untouched and
`unverified_hold_ruling()` still returns `None`. DR02's carried item 2 remains
unruled and is recorded as unruled.

### The mechanism

`InterimHoldPolicy` is a separate type from `UnverifiedHoldRuling` and carries
`accepted_by`, never `ruling_authority`. Nothing about it touches any
eligibility record; the BTC-USD/Kraken record's `ruling_authority` is still
`None`, asserted by test.

  - **The period is sourced, not invented.** 30 calendar days is Approval Pack
    v1.0 §6's escalation threshold for live unresolved verification, the
    closest thing to a hold limit in the programme's own screened-tier
    evidence. A field DR02 reserves for a ruling must not be filled with a
    number engineering picked, even provisionally.
  - **It expires 2026-11-30**, which is Approval Pack §7's four-month review
    point *and* the interim BTC-USD/Kraken eligibility record's own expiry —
    so the override cannot outlive the screening record it rides on. A test
    pins the two dates together. DR02's stated reason for wiring the condition
    into the gate is that "the deferral cannot outlive its own basis"; an
    override without a live expiry would recreate that problem one level up.
  - **It is own-capital-only, enforced.** Constructing one with
    `own_capital_only=False` raises. The basis of the acceptance is that the
    person bearing the risk is the person accepting it — the same boundary
    G1-CERT already draws. Once outside capital is exposed that basis is gone
    and only a ruling will do.
  - **`accepted_by` still refuses a bare title.** Weaker than a ruling is not
    the same as unaccountable.

### The pass is recorded, not silent

`AuthorityResolution` gains a `notes` channel, separate from `reasons` so it
cannot affect `permitted`. A Stage 2 grant now reads:

    stage 2 / MICRO_LIVE: A3 GRANTED (ceiling A3)
        NOTE: G5_PASSED_ON_INTERIM_OVERRIDE — 30-day interim hold policy
        accepted by Hussain, Chief Technology Officer — named governance
        authority for AMOS on 2026-07-30, expiring 2026-11-30. NOT a Sharia
        ruling; DR02 carried item 2 remains unruled.

This is the point of the design rather than decoration. A pass on an override
and a pass on a scholarly ruling must never look identical in an audit trail —
that is the screened/compliant conflation again, moved from the record layer to
the gate layer.

### Dates are threaded, never read

An expiring override needs to know when "now" is, and this programme forbids
reading the wall clock inside a decision path. So `AuthorityRequest` gains an
optional `as_of`, and resolution stays a pure function of the request.

**Absent a date, the gate fails closed** — `build_default_model()` with no
`as_of` refuses G5 exactly as it did before this change. An override honoured
without checking its expiry is an override with no expiry, so it is not
honoured at all.

**Operational consequence that must not be discovered later.**
`runtime/pipeline.py` builds the model with no `as_of` and
`position_from_config()` produces no `as_of`. At Stage 0 that is a no-op —
nothing relies on G5, so nothing is checked. **The moment `config/system.yaml`
declares Stage 2, the live path will refuse until a decision date is threaded
through to the resolution.** That is the fail-closed behaviour working, but it
is a real piece of wiring that does not exist yet, and it is better named here
than found at the point somebody is trying to go micro-live.

### Effect

| Stage | Before | After (with `as_of` in window) |
|---|---|---|
| 0 | permitted | permitted |
| 1 | permitted | permitted |
| 2 | refused `GATE_PRECONDITION_UNMET_G5` | **permitted**, note recorded |
| 3 | refused `GATE_PRECONDITION_UNMET_G5` | **permitted**, note recorded |

After 2026-11-30 both revert to refused unless a real ruling exists or the
policy is renewed. That is the expiry doing its job, not a fault.

### What this does not change

  - **DR02 is unedited.** Its clause stands as written; this is an override
    recorded against it, not an amendment to it.
  - **`ruling_authority` is empty everywhere.** APPROVED and CERTIFIED remain
    unreachable, and G1-CERT remains dormant-not-satisfied.
  - **Open item #1 is not resolved**, only removed from the Stage 2 critical
    path until 2026-11-30. If a Sharia authority is not appointed by then, this
    decision returns to the table rather than lapsing quietly.
  - Gate *conferral* is still a governance act. `gates_passed` ships empty;
    none of the above confers G0–G6 on anybody.

Status: **Interim hold policy in force to 2026-11-30, own-capital-only.**
G5 passes on a recorded governance override, not on a Sharia ruling.

---

## Governance addendum 5 — `as_of` threaded through the pipeline; Stage 2 resolves live
Date: 2026-07-30

Baseline suite (before this addendum): 668/668 passed
Final suite (after this addendum):     672/672 passed (+4 end-to-end)

**This closes the follow-up addendum 4 named.** That entry recorded, as a thing
that would otherwise be found at the worst moment, that `runtime/pipeline.py`
built the model with no `as_of` and so *"the live path will refuse the moment
config declares Stage 2 until a decision date is threaded through."* It is
threaded. That sentence in addendum 4 is now superseded and should be read
with this entry.

### A latent bug was found while doing it, and the design changed to remove it

Addendum 4 evaluated the override's expiry inside
`canonical_gate_preconditions(as_of)` and baked the answer into the model at
construction. That is wrong for any process that outlives its own startup: a
bot launched in October and still running in December would keep honouring an
override that lapsed on 2026-11-30, because `satisfied` was computed once. **The
deferral outliving its basis — the exact failure DR02's clause exists to
prevent — reintroduced by the mechanism built to respect it.**

Fixed by moving the expiry off the model and onto the decision:

  - `GatePrecondition` now carries `expires_on` and states the *basis*;
    `AuthorityModel.resolve()` applies the expiry against `request.as_of`.
  - `build_default_model()` takes no date at all and is back to being
    construct-once. The model answers "what is the basis"; the request answers
    "as of when".
  - `g5_precondition_basis()` was split out of `g5_ready()` so both the gate
    and the standalone compliance check derive the basis from one place rather
    than restating which basis applies.

`test_one_process_gives_different_answers_either_side_of_the_expiry` pins it:
a single pipeline instance permits a September event and refuses a December
one.

### Refusal reasons are now specific

`GATE_PRECONDITION_UNMET_G5` no longer covers three different situations. The
module's own stated principle is that a refusal should tell an operator the
truth rather than the first thing that failed:

  - `GATE_PRECONDITION_UNMET_G5` — no basis at all: no ruling, no policy.
  - `GATE_PRECONDITION_DATE_REQUIRED_G5` — an expiring basis with no `as_of` to
    check it against. Fail-closed, and it names the omission.
  - `GATE_PRECONDITION_EXPIRED_G5` — there was a basis and it has lapsed.

### The threading itself

`process_market_event` already derived `as_of = as_of_date(market_event["ts"])`
for the eligibility and cost lookups. The declared position is now resolved as
`replace(self.declared_position, as_of=as_of)` — **the same date the other two
gates use, deliberately.** Two dates on one decision is how a replay stops
reproducing.

The dated position is also what is handed to the kernel as
`governance_request`. It previously received the undated one, which would have
made the pipeline's own comment — *"both read the same declared position
through the same model, so they cannot disagree"* — false the moment an
expiring precondition existed. Preflight and the kernel now resolve identically.

### Verified end to end, not at the model

Four new tests drive the real `RuntimePipeline` with a forged Stage 2 config:

  - Stage 2 gets past preflight inside the window — `compliance is not None`,
    so the eligibility gate was actually reached rather than the pipeline
    merely not short-circuiting.
  - The override note survives into `result.decision.governance.notes`, so the
    run record shows *how* G5 passed. A qualification that does not reach the
    record is not a qualification.
  - The same config on a December event refuses with
    `GATE_PRECONDITION_EXPIRED_G5` and grants A0.
  - One pipeline instance, both events, opposite answers.

Live confirmation:

    2026-09-01  stage=COMPLETE    permitted=True   held=A3
                NOTE: G5_PASSED_ON_INTERIM_OVERRIDE ... NOT a Sharia ruling
    2026-12-01  stage=GOVERNANCE  permitted=False  held=A0
                GATE_PRECONDITION_EXPIRED_G5

### Unchanged

`config/system.yaml` still ships Stage 0 with `gates_passed: []`, so none of
this is active in the shipped configuration — the Stage 2 runs above are
forged configs in tests. Gate conferral remains a governance act. DR02 is
unedited, `ruling_authority` is empty everywhere, and carried item 2 is still
unruled.

Status: **Stage 2 resolves live inside the override window and refuses outside
it, on the decision's own date.**

> **[MOVED 2026-08-05 — see addendum 15, at the end of this sequence.]** The
> entry that stood here was master's *"Milestone 13 — addendum 5: Kraken redo
> realized-cost data point (open item #37)"* (`fc01b82`, 2026-07-31). It
> collided with the addendum 5 already above (`425e6f5`, 2026-07-30, from
> `worktree-m0-ledger`). Under the A-minimal ruling the earlier entry keeps the
> number and this one was renumbered to **15** and moved to the end, leaving
> addenda 6-14 untouched. Nothing was deleted — the content is unchanged at its
> new position. This pointer exists so the jump from 5 to 6 here is not read as
> a lost entry.

## Milestone 13 — addendum 6: IBKR/SPUS probe (open item #36) — three live-discovered
   connector defects, a PRIIPs rejection, and the SPUS→ISUS instrument revision
Date: 2026-07-31

Baseline suite: 690/690 passed
Final suite:    693/693 passed — 3 new tests, one per connector fix below. Full
narrative: `STRATEGY_HISTORY.md` §23.

Attempting the already-authorized item #36 IBKR probe trade (Section J2) surfaced three
real code defects, each confirmed live before being fixed, each with its own regression
test, full suite re-run clean after every single fix (690 → 691 → 692 → 693, never more
than baseline+1 at a time):

1. `LiveIBKRAdapter.connect()` called `heartbeat()`, which hit a REST endpoint that
   returns a genuine 404 (IBKR only exposes heartbeat as a WebSocket message). Fixed by
   dropping the call — `tickle()` + `is_authenticated()` already establish and verify
   the session. Test: `test_connect_succeeds_via_tickle_and_auth_status_only`.
2. `submit_order()` POSTed a wrapped body to the *singular* order endpoint (IBKR's
   documented path for modifying an existing order, not placing one). Live A/B test
   confirmed the plural endpoint + same wrapped body is the correct, documented new-
   order path. Fixed the endpoint only; body-wrapping logic was already correct. Test:
   `test_submit_order_posts_wrapped_body_to_plural_orders_endpoint`.
3. `conid` was forwarded as a string; IBKR's `/orders` POST body requires a JSON number
   (confirmed via live A/B: string conid → type-error 400, integer conid → accepted).
   Fixed with `int(conid)` at the one point it enters the JSON payload; the rest of the
   codebase's deliberate string-typed conid convention is untouched. Test:
   `test_submit_order_sends_conid_as_int_not_string`.

Per explicit instruction after fix #3, a **sell-path dry-test** (same instrument/size,
`side="SELL"`, no `confirmed:true`) was run before attempting the real buy — specifically
to catch a sell-specific defect before any capital was deployed, since the authorized
sequence requires immediate liquidation with no position held beyond minimum
confirmation time. It returned the same valid confirmation shape as the buy path; no
sell-specific defect found (with the honest caveat that this proves request shape/typing
only, not behavior against a real held position, since none existed at dry-test time).

**With all three fixes verified, the real buy attempt was made and was rejected by IBKR
itself — not by this codebase:** a PRIIPs KID block. SPUS (US-domiciled) has no Key
Information Document filed for UK distribution; this UK IBKR account cannot be sold it.
The order never received a real order ID and was never filled. **No capital moved,
nothing was liquidated.**

**Resolution, ratified by Hussain 2026-07-31 — S023 and S054's traded instrument revised
SPUS → ISUS** (iShares MSCI USA Islamic UCITS ETF, GBP, IBKR conid 59731455, ISIN
IE00B296QM64; supersedes M13 Sections E and G). ISUS cleared the same live dry-test
method with a normal confirmation, no PRIIPS rejection — Ireland-domiciled (UCITS), it
carries a compliant KID where SPUS does not. Disclosed limitation carried into the same
scorecard entry, not a separate footnote: ISUS is more tech-concentrated than SPUS
(~36-54% technology sector; Microsoft alone >12% of the fund), so the existing S023
breadth-signal mismatch applies with at least equal, likely greater, force. EODHD
coverage confirmed live (`ISUS.LSE`: 3,674 daily bars, 2008-01-22 to 2026-08-03, ~18.5
years — falls short of a 2007 start by ~10 months) plus a new finding: EODHD prices ISUS
in GBX (pence), not GBP — the eventual pipeline needs to handle that unit distinction
explicitly. Scorecard columns 27-39 rewritten for S023 (row 114) and S054 (row 102);
feasibility level unchanged for both (Level 2 — the PIT-constituents gap, not instrument
choice, is the floor). Section F (S096 basket for S076/S207/MAF04/MAF05) remains
explicitly OPEN, not extended by this resolution.

Status: **Item #36 remains OPEN** — SPUS confirmed structurally ineligible from this
account; ISUS is eligibility-cleared but no trade has been attempted with it. The
connector is now demonstrably more correct (three live-verified bugs fixed), but the
actual probe trade is a separate, still-open action, not closed by this entry.

## Milestone 13 — addendum 7: S023 (Zweig Breadth Thrust) — first candidate to reach a
   real, measured kill-or-promote verdict
Date: 2026-08-05

Baseline suite: 693/693 passed
Final suite:    707/707 passed — 11 new tests across 4 files (ISUS cost-schedule
resolution, breadth_advance_pct feature, BreadthThrustModel entry logic, replay-adapter
plumbing), no regressions in existing strategies. Full narrative: `STRATEGY_HISTORY.md`
§25.

Built once against the real strategy interface — `BaseAlphaModel`, `RuntimePipeline`,
`StrategyTester` (extended, not reimplemented, via `BreadthAwareStrategyTester`) — using
real EODHD-sourced data (ISUS daily OHLCV 2015-2026; S&P 500 breadth from all 503 current
constituents, zero fetch failures) and Hussain's locked entry definition (10-day EMA of
A/(A+D), fires below-0.40-to-above-0.615 within 10 trading days). Exit mechanics
(stop/target/horizon) were NOT locked by any decision — chosen as an engineering default
per the same author-discretion convention `trend_breakout_v1`/`mean_reversion_v2` already
use, flagged explicitly rather than presented as a Hussain-approved number.

**Real finding during the build**: the Kernel's EQS/tradeability gate (`eqs_trade_min=65`,
calibrated for Kraken's tight crypto spreads) structurally blocks ISUS's disclosed 20bps
spread assumption (max spread that clears it: ~15.9bps) — confirmed by actually running
the gated pipeline path, not inferred. "gated" mode: 0 trades, blocked on every candidate
day. "shadow_alpha" mode (real costs, kernel bypassed — the tester's own documented
research-diagnostic mode): 16 closed trades, 2015-2026, 93.75% win rate, profit factor
39.3, avg net PnL 986.5bps/trade against a 50bps assumed round-trip cost.

**Verdict: PROVISIONAL PROMOTE of the entry signal — not a promotion to deploy real
capital.** Large apparent edge, but n=16 is a small sample with one realized loss; the
50bps cost figure is unmeasured (both live ISUS probe attempts this session self-cancelled
with zero fill); PIT-constituents remain unbuilt (current constituent list applied
retroactively); exit mechanics were an engineering choice, not locked; and most materially,
the same account/venue has twice demonstrated it cannot get real fills on ISUS at all —
whatever the paper edge, this instrument/venue pairing hasn't yet shown it can actually be
traded. Full breakdown, entry dates, and caveats: `STRATEGY_HISTORY.md` §25.

Status: item #36 (ISUS probe trade) and the EQS-threshold-vs-equity-spread question both
remain OPEN, separate calls not resolved by this entry.

**Addendum, 2026-08-05**: addendum 8 below retired the EQS gate. Re-run confirms "gated"
mode now matches "shadow_alpha" (16/16 trades, not 0) — the "structurally blocked in gated
mode" half of this entry's verdict is resolved. Does not upgrade S023 to a clean promote;
the sample-size, unmeasured-cost, PIT-approximation, and no-confirmed-live-fill caveats are
unchanged. Full detail: `STRATEGY_HISTORY.md` §25's own addendum.

## Milestone 13 — addendum 8: EQS/tradeability gate retired, consolidated on the
   economics engine's existing cost-to-edge ratio
Date: 2026-08-05

Baseline suite: 707/707 passed
Final suite:    712/712 passed — 5 new tests (`tests/test_kernel_eqs_retirement.py`),
no regressions. Full narrative: `STRATEGY_HISTORY.md` §26.

Investigated before building (Step 1): the EQS gate that blocked S023/ISUS (addendum 7)
was duplicated in three places (`features/execution.py`, `runtime/kernel.py`,
`research/historical_features.py`) with `config/system.yaml`'s entire
`gates.execution_quality` block never actually read by any code — real enforcement was a
hardcoded `Kernel.__init__` default coincidentally matching the unused config value.
Backward-compatibility investigation (Step 2a), run empirically against real historical
BTC data (3,180 bars, `trend_breakout_v1`/`mean_reversion_v2`): EQS_BLOCK/
TRADEABILITY_BLOCK fired zero times for either strategy — never load-bearing for them,
clean removal, no discrepancy. Step 2b confirmed (concrete case, not assumed) a separate,
real data-validity gap — negative spread produces a MORE favorable EQS score — logged as
vault open item #39, deliberately NOT fixed here (separate code path, per this project's
own verification discipline).

Removed `Kernel.decide()`'s two EQS/tradeability checks and `eqs_trade_min` from its
constructor entirely (not deprecated). `ExecutionFeatureBuilder` left computing
`eqs`/`tradeability_ok` as informational-only fields (avoids breaking existing test
fixtures for no behavioral gain). `research/historical_features.py` untouched — confirmed
already outside the live gated path. Re-ran S023's backtest post-removal: "gated" mode
now matches "shadow_alpha" exactly (16/16 trades) — the intended effect, economics alone
now correctly admits S023's already-qualifying trades.

Status: the EQS-threshold question this addendum resolves is closed. **Open item #39
(data-validity gap) is OPEN, not closed** — it was newly logged by this work and
deliberately left unfixed as a separate change. *(Corrected in place 2026-08-05: the
original wording of this line read "open item #39 ... and the EQS-threshold question ...
are now closed as designed", which misstated #39's status. #39 has never been fixed.)*
Item #36 (ISUS probe trade) also remains OPEN, untouched by this entry.

## Milestone 13 — addendum 9: S023 run against §6's ratified kill criteria — KC1-KC3
   PASS, KC4/KC5 not evaluated
Date: 2026-08-05

Baseline suite: 712/712 passed
Final suite:    721/721 passed — 9 new tests (`tests/test_kill_criteria.py`), no
regressions. Full narrative: `STRATEGY_HISTORY.md` §28.

**The first candidate ever run against KC1-KC5.** §16's twice-corrected finding makes §6
the sole governing kill-criteria authority for any tested candidate, and until this
addendum no wave-1 candidate had been run against it — §25's "provisional promote" used
ad-hoc measures (win rate, profit factor, edge-to-cost), not the pre-registered criteria.
This supersedes that framing as the governing verdict.

New module `adaptive_apex/strategy_testing/kill_criteria.py` consumes the closed-trade
ledger the real pipeline already produced and converts it to the daily equity curve
KC1-KC3 are written against — no strategy re-implementation (§11 intact).
`equity_curve_tester.py` was not reused: its own docstring scopes it to long/cash
allocation models, not trade-by-trade entry/exit candidates.

Result (ISUS validator, buy-and-hold ISUS comparator, 2,859 bars, 16 trades, 10.0% time
in market): candidate +344.69% return / 9.53% maxDD / **36.16 return-per-maxDD** vs
buy-and-hold +258.56% / 24.48% / 10.56. **KC1 3.423x (PASS, bar is 1.25x). KC2 1.333x
(PASS, bar is 0.50x). KC3 27.34 vs 10.56 after removing the largest drawdown-avoidance
episode (PASS).**

Verified independently, not trusted: the equity curve reproduces the ledger's own
compounded net P&L to 1e-6; B&H matches raw first/last close; the 24.48% B&H drawdown is
identifiably the COVID crash.

**KC4 NOT EVALUATED and now decisive rather than moot** — a real 3.423x margin exists to
deflate, but §6 names no deflation function, and the vault's FIX4 §3.1 (which does govern
deflation programme-wide via cumulative `k_eff`) is expressed in Sharpe/t-statistic space
with no specified bridge to KC1's return-per-maxDD ratio. Surfaced, not invented.
**KC5 NOT EVALUATED** — Phase 2 cross-asset replication is now live work, but §8 defined
it for crypto ("remaining qualifying coins"); the equivalent qualifying set for an
equity-breadth candidate is undefined.

A found-and-corrected caveat is recorded in full at §28: the exit mechanics driving this
result (1200bps target, 800bps stop, 90d horizon) were an engineering choice, not
pre-registered — verified fixed before the first run and never adjusted after (so §9's
post-hoc ban is not breached), but KC1-KC3 test entry-plus-those-exits as a package.

Status: **S023 PASSES Phase 1 (KC1-KC3). NOT promoted** — two of five pre-registered
criteria remain unevaluated, one blocked on a specification gap only the operator can
close.

## Milestone 13 — addendum 10: open items #25, #26, #37 and #39 closed; Kraken's cost
   discrepancy diagnosed and the 80bps update applied bitemporally
Date: 2026-08-05

Baseline suite: 712/712 passed
Final suite:    734/734 passed — 24 new tests across 4 files, zero regressions at any
step. Narratives: `STRATEGY_HISTORY.md` §27 (#25/#26), §28 (S023 vs KC1-KC5), §29
(#37 diagnosis), §30 (#37 application), plus the #39 guard.

**Four vault open items closed, all with evidence rather than assertion:**

- **#25 / #26 (R tie-handling, stale V)** — the full 244-row audit the item required has
  run: `tools/scorecard_rank.py` reports "244 rows checked; 0 disagree with the
  pre-registered rules". 7 of the 8 named tied pairs now share an averaged R; the 8th
  (S260/S157) legitimately differs because the two rows no longer share a ranking arena
  after this session's family reclassification — verified, not assumed. #26 was resolved
  in exactly the sequence it demanded: audit first, then one combined recompute.
- **#39 (spread data-validity)** — `ExecutionFeatureInvalid` guard added;
  `ExecutionFeatureBuilder` now refuses missing/non-numeric/non-finite/negative
  `spread_bps`, `slippage_bps`, `fees_bps` rather than clamping. Closes the recorded
  defect where `spread_bps=-5.0` produced a perfect eqs of 100.0 — malformed input
  scoring BETTER than good input. Zero remains explicitly legal. 10 named tests.
- **#37 (Kraken 40 vs 80bps)** — the "not checked" cause named in the item IS now
  checked, read-only, no capital: every BTC-USD fill this account has made was pulled
  from Kraken's own `TradesHistory`. 2026-06-01 buy+sell, both `ordertype=market`,
  40.01/40.00 bps. 2026-07-31 buy+sell, both `ordertype=market`, 80.00/80.00 bps.
  **Neither measurement was wrong — the taker fee genuinely doubled.** The tier
  hypothesis the item proposed is ruled out on evidence (account is at the bottom tier
  now, 0.80% IS the worst rate, and tiers only improve with volume). A tempting wrong
  answer was caught and rejected en route: the current *maker* rate equals the old
  *taker* rate exactly, which makes a maker/taker mislabelling look elegant — the fill
  records refute it, both June legs are market orders.

**The 80bps update was applied bitemporally, not as an overwrite** — a deliberate
departure from the literal instruction, stated rather than buried. v1 (40bps) now runs
2026-05-31 → 2026-07-31; v2 (80bps) runs 2026-07-31 onward. Overwriting would have
re-priced every recorded June decision at a cost it never paid, which is R-002's own
defect shape. `config/system.yaml` 80.0 → 160.0; both cost sources agree on the current
figure. The pre-existing test asserting 40bps at 2026-06-15 passed untouched — the
clearest confirmation historical pricing was preserved.

Two things deliberately left open and carried forward rather than folded in: v1's
one-day provenance misdating (now surfaced in its own `stated_gaps`), and the fact that
`config/system.yaml`'s `round_trip_cost_bps` is an undated scalar that structurally
cannot express a schedule which changed — pinned by a named test so it stays visible.

Status: register now reads #25 ☑, #26 ☑, #37 ☑, #39 ☑. **Remaining open items are all
Operator- or Decision-owned, not Engineering**: #1 (Sharia authority — "External, cannot
be self-appointed"), #35 (instrument specification — "Engineering surfaced the gap; does
not own resolving it"), #36 (needs a real filled equity trade), #38 (needs an account
entitlement purchase).

## Milestone 13 — addendum 11: open item #1 (Sharia authority) formally DEFERRED with a
   disclosed limitation — explicitly NOT closed
Date: 2026-08-05

Baseline suite: 734/734 passed
Final suite:    735/735 passed — 1 new test, no regressions. Narrative:
`STRATEGY_HISTORY.md` §31.

Closing #1 was requested, considered and **refused**; deferred instead at the operator's
direction. The refusal is the substantive part and is recorded as such. The item's Owner
column reads "External — cannot be self-appointed": marking it resolved would not appoint
anyone, it would make the register assert what the code contradicts —
`EligibilityRegistry.g1_ready()` returns False while any record carries
`ruling_authority=None` (all three do), and `register()` raises on any APPROVED claim
without a named authority. That is DR02 S1 working as designed.

**Deferral is honest here only because the limitation is mechanically disclosed**, and
that was verified live rather than assumed: `g1_ready()` reports "3 of 3 records carry no
ruling authority", and every production `resolve()` carries the exclusion "no Sharia
authority appointed — this record is interim and cannot support G1".

**A real gap was found and closed while checking**: the pre-existing E10 test pinned that
disclosure on a *test fixture* registry, not on `build_default_registry()` — the registry
the pipeline actually uses and that a Stage-1 gate run would report from. New test
`test_open_item_1_deferral_is_safe_only_while_production_discloses_it` walks every
production record, asserting the disclosure is present and no record reads as APPROVED.
If it ever fails, the programme is silently substituting interim DR02 scaffolding for a
ruling — the exact failure mode M14's plan entry warns against.

Scope of the deferral: backtests, KC evaluation, Stage-1 scenario work and even a full
M14 gate run may proceed (per M14's own text, everything scores except a Sharia-conformance
claim). G1, purification, Stage 0 exit, any APPROVED status, and any Sharia claim do not.

Status: register reads #1 □ **DEFERRED** (disclosed limitation), #25 ☑, #26 ☑, #37 ☑,
#39 ☑. Still genuinely open: #35, #36, #38 — all Operator/Decision-owned.

## Milestone 13 — addendum 12: IBKR session keepalive added; ISUS probe trade FILLED —
   first real equity execution on this account (open item #36)
Date: 2026-08-05

Baseline suite: 735/735 passed
Final suite:    745/745 passed — 10 new tests (`tests/test_ibkr_session_keepalive.py`),
zero regressions. Full narrative: `STRATEGY_HISTORY.md` §32.

**Keepalive, built as a precondition for the trade rather than a follow-up.** Three
consecutive live attempts had failed; diagnosis showed the iserver session is not durable
(reported `authenticated: true` right after a gateway restart, `false` minutes later, and
`reauthenticate` returned "triggered" without reviving it). Root cause: `/tickle` is the
documented keepalive and the adapter called it exactly once, in `connect()`. The
`heartbeat()` removed earlier today was almost certainly meant to be this keepalive,
pointed at an endpoint that does not exist. Safety argument for doing it first: the
authorized sequence is buy → confirm fill → immediately sell, and a lapse between a filled
buy and its sell would strand a real open position. Added `keepalive()`,
`seconds_since_tickle()`, `is_session_live()`; clock injected so tests are deterministic
and never sleep. Two of my own expectation errors were caught by those tests and corrected
in place.

**Trade.** Pre-flight confirmed a genuine two-sided quote (bid 7674×23, ask 7686×365) —
unlike the two prior attempts where both sides were empty. Routed through the real
compliance path (`allowed=True`). BUY `561153232` filled 1 share @ 7681.00 GBX; SELL
`561153233` filled 1 share @ 7668.00 GBX; both confirmed by real fills (`cum_fill` moved,
average price returned), not merely `PreSubmitted`. **Position confirmed FLAT from IBKR's
own ledger**: cash £5,000.00 → £4,993.87, `stockmarketvalue: 0.0`, `realizedpnl: -6.13`.

**Realized cost £6.13 on £76.81 = 798 bps round trip — explicitly NOT usable as a cost
figure.** Decomposed: price legs £0.13 (~8.5 bps/side spread, better than the schedule's
conservative 20 bps/side); implied commission £6.00 = exactly £3.00/side, precisely IBKR's
published UK minimum that Decision 2 already cited. That same £3/side is 5.0 bps/side at
£6,000 notional — exactly what the interim schedule registered — so the measurement
**confirms the commission model at realistic size rather than contradicting it**. The
interim ~25 bps/side ISUS schedule is left untouched: n=1 at a size where the minimum-fee
floor dominates, the same distortion already logged for Kraken.

Newly established and transferable: commission is a **flat £3 fee, not a percentage**.
Recommended but NOT applied — model it via `CostSchedule.commission_flat_usd`, which
`price()` already amortises over size correctly; blocked on that field and `size_usd`
being USD-denominated while ISUS trades in GBP, and the registry having no currency
dimension. That needs a decision, not a quiet edit.

Status: **#36 substantially advanced, left OPEN.** Real fills at the actual commission
structure now exist, but whether one £77 fill constitutes a measured equity cost
*schedule* is a judgment call — the commission model is measured, the spread component
rests on a single observation. Register otherwise unchanged: #1 □ DEFERRED, #25/#26/#37/#39
☑, #35 and #38 open.

## Milestone 13 — addendum 13: documentation brought current; two live-found defects
   logged that had only ever existed in conversation
Date: 2026-08-05

Suite unchanged at 745/745 (documentation and register work only, no code changed).

**Two real defects found during live work were never written down — now logged**, which
is the actual point of this addendum. Both were discovered against a running gateway,
worked around in scripts, and would have been lost when this session's context ended:

- **Open item #40 — `LiveIBKRAdapter.get_order_status()` is broken and fails silently.**
  It matches `order_id`/`id`, but IBKR returns `orderId`. The lookup never matches and
  returns `{"status": "UNKNOWN"}` — which reads as "a live order that hasn't filled yet",
  not as a bug. That is precisely what made the first probe attempt unreadable (36 seconds
  of UNKNOWN against a genuinely working order). Every probe script since polls the raw
  endpoint instead, documented in each script rather than silently. The adapter method
  remains broken for any future live bot or reconciliation path.
- **Open item #41 — there is no `ibkr:` block in `config/system.yaml` at all.**
  `live_factory.py` requires `gateway_url` and raises without it, so every script this
  session hardcoded `https://localhost:5000` — the scattered-constant pattern the cost
  registry exists to eliminate. The gateway install location was likewise recorded
  nowhere and had to be found by searching the filesystem; it currently lives in a
  Downloads folder, which is not where a load-bearing dependency belongs.

**`CLAUDE.md` corrected** — it had drifted badly enough to actively mislead a fresh
session:
- Test baseline said **82**; actual is **745**. Updated, with a note to re-run rather than
  trust the line.
- "No strategy work before Milestone 13" — M13 is now in progress and that path is open.
- The "Known live defect — read before touching cost" section still described **R-002 as
  live** (two disconnected sources, `maker_like` resolving Kraken to 25bps/side). R-002 is
  closed. Rewritten to describe what actually governs now: the registry as single source,
  bitemporal dated resolution, the three enforced rules, the current schedule table
  (Kraken v1/v2, ISUS interim), and the two known limitations that are pinned by tests
  rather than hidden — the undated config scalar, and ISUS's commission being a flat fee
  modelled as fixed bps.

Status: register now #1 □ DEFERRED; #25/#26/#37/#39 ☑; **#35, #36, #38, #40, #41 open.**
#40 is Engineering-owned and small — the only remaining open item I can close without an
operator decision.

## Milestone 13 — addendum 14: §18's Module 3 line signed; freeze block now fully signed
Date: 2026-08-05

Suite unchanged at 745/745 (governance ruling and record only, no code changed).
Narrative: `STRATEGY_HISTORY.md` §33.

**Ruling (Hussain, 2026-08-05): the EODHD-verified scope satisfies "Module 3 complete";
CSI Data / S049's deferral is recorded, not counted as met.** §18's checkbox signed by
appending a superseding `[x]` line beneath the original — the same convention the Module 1
pair already set in that block — rather than editing the unchecked line in place.

This resolves the question §19 raised and expressly declined to answer (the "11
non-commodity wave-1 rows have a verified source" reading versus the "every vendor
including CSI" reading). The first governs. Scope of the signature is explicitly bounded:
**CSI remains deferred and S049 is not data-ready.**

**§18's freeze block is now fully signed** — Module 1 (2026-07-29, corrected form, with its
deferred V recompute since resolved per §27) and Module 3 (this entry). The condition "No
backtest of any library candidate begins until the last two are signed" is satisfied going
forward, and the AWAITING DATA INFRASTRUCTURE status set in §18 no longer holds.

**Sequencing recorded rather than glossed:** S023's backtest ran before this signature,
while the Module 3 line was still unchecked. The evidence is unaffected — directed work,
real data, real pipeline, and the source it used is exactly the EODHD scope now confirmed
sufficient — but the precondition was not formally signed at the time, and that order is
recorded here rather than left to be discovered in an audit.

Status: **M13 NOT YET CLOSED.** Definition of Done requires a signed freeze block AND a
final KC1-KC5 verdict. The freeze block is now signed; the verdict is not final — KC1-KC3
PASS, KC4 and KC5 unevaluated (KC4 blocked on an unspecified deflation function, KC5 on an
undefined equity validator set).

## Milestone 13 — addendum 15: Kraken redo realized-cost data point (open item #37)
Date: 2026-07-31

> **[RENUMBERED 2026-08-05 — A-minimal, ruled by Hussain. Content below is
> unchanged; only the number and the position moved.]** This entry was written
> as *"Milestone 13 — addendum 5"* on 2026-07-31. So was a different entry, on
> 2026-07-30, on the unmerged `worktree-m0-ledger` branch — the two branches
> numbered independently for the six days the worktree sat unmerged, and the
> collision only became visible when they were joined on 2026-08-05.
>
> The earlier of the two keeps the number: `425e6f5` (2026-07-30, *"the ledger
> caught up again"*) remains **addendum 5**, in place, above. This one — the
> later-discovered of the two, `fc01b82`, 2026-07-31 — moved here and became
> **addendum 15**, so that master's addenda 6-14 keep the numbers they were
> written and cross-referenced under.
>
> **The sequence therefore reads 5, 6 … 14, 15, where 15 predates 6-14
> chronologically.** That discontinuity is deliberate and is the cost of not
> renumbering nine entries that other records already cite by number. Dates are
> on every entry; read those rather than the ordinal if sequence matters.


Baseline suite: 594/594 passed
Final suite:    690/690 passed — 96 new tests, all from earlier this session's Module 3
(EODHD data-vendor package) and IBKR-adapter work, not from this addendum. This entry
adds no code and no tests; it records a realized trade and a workbook recompute.

**Realized trade, open item #37 (vault `open-items.md`).** Authorized by Hussain,
2026-07-31: Kraken BTC-USD, £10-equivalent buy + immediate liquidating sell, routed
through `EligibilityRegistry` → `ShariaComplianceGate` → `LiveKrakenAdapter.submit_order()`
— the real path, not a bypass. Both legs confirmed FILLED (not just accepted). Full
detail: `STRATEGY_HISTORY.md` §20 (execution) and the new realized-cost entry appended
after it (this measurement, isolated as its own record).

- **Realized cost measured this trip:** 80bps/side, 160bps round trip.
- **Existing `CostRegistry` figure:** 40bps/side, 80bps round trip — **unchanged, not
  overwritten.** `execution/cost_registry.py`'s registered schedule was not touched.
- **Sample size: n=1, at minimum trade size (£10).** Not sufficient to confirm or
  override the existing registry figure — a single small trade is exactly the kind of
  data point that can be disproportionately shaped by minimum fee floors, tick-size
  rounding, or spread-as-a-percentage-of-notional effects that would not scale to a
  realistically-sized strategy trade. Treated as a realized measurement, not a
  replacement figure.
- **Status:** logged under open item #37, pending a second trade at a larger, more
  representative size before any decision on updating `CostRegistry`.

**Separately, this session's work also triggered a real regression, caught and fixed
before it reached this ledger as a false "clean" entry:** reclassifying two rows'
archetype family (scorecard col 24, per Sections D and G of the same M13 instruction)
changed R/V ranking-arena membership in `tools/scorecard_rank.py`, which broke 6 tests
(211 rows disagreeing with the pre-registered recompute rule). Verified this was caused
by this session's edits — not pre-existing — by testing the same suite against the
pre-edit workbook (18/18 passed there). Fixed via the sheet's own sanctioned mechanism,
`python tools/scorecard_rank.py --write` (211 rows recomputed); full suite re-confirmed
clean afterward. Wave-1 membership (top 20 by V) was unaffected. Full narrative:
`STRATEGY_HISTORY.md` §21's addendum.

Status: **Item #37 remains OPEN** — pipeline-clean measurement achieved, but the 2x
discrepancy against the original 2026-05-31 figure is a new, unresolved question of its
own, not a footnote closing the item.

## Milestone 13 — v4 strategy pre-registration and testing — CLOSING VERIFICATION REPORT
Date: 2026-08-05

Baseline suite (before this milestone): 82/82 passed
Final suite (after this milestone):     745/745 passed

New tests added (15 files this milestone; representative named tests):
  - tests/test_kill_criteria.py::test_kc1_treats_a_tie_as_a_fail — §6 KC1's "a tie is a
    fail" wording enforced, not approximated
  - tests/test_kill_criteria.py::test_kc4_and_kc5_are_reported_unevaluated_not_passed — an
    unevaluated criterion can never read as a pass
  - tests/test_kill_criteria.py::test_same_bar_trade_carries_both_legs_cost — regression:
    same-bar entry/exit silently dropped the exit cost
  - tests/test_breadth_thrust_v1.py::test_triggers_when_ratio_dips_below_040_then_crosses_above_0615_within_window
    — S023's locked Zweig entry rule
  - tests/test_breadth_replay_adapter.py::test_breadth_aware_strategy_tester_sets_isus_spread_not_the_5bps_default
    — regression: replay defaulted spread to 5bps, disconnecting the EQS gate from ISUS's real cost
  - tests/test_kernel_eqs_retirement.py::test_wide_spread_high_edge_trade_no_longer_blocked_by_eqs
    — the EQS retirement's actual behaviour change
  - tests/test_execution_feature_validity.py::test_negative_spread_is_refused_not_scored_as_perfect
    — open item #39: spread_bps=-5.0 previously scored a perfect EQS of 100
  - tests/test_ibkr_session_keepalive.py::test_a_long_poll_loop_keeps_tickling_across_intervals
    — session liveness across a fill wait, the gap behind three failed live attempts
  - tests/test_eligibility_registry.py::test_open_item_1_deferral_is_safe_only_while_production_discloses_it
    — #1's deferral stays honest only while production discloses the missing authority
  - tests/test_cost_registry_pipeline_integration.py::test_kraken_cost_resolves_by_date_across_the_fee_change
    — dated resolution across Kraken's real fee change
  - plus tests/test_daily_features_breadth.py, test_eodhd_adapter.py, test_pit_reconstructor.py,
    test_vendor_http_client.py, test_vendor_verification_gate.py, test_data_vendor_{registry,storage,quality_checks}.py

Files touched (principal):
  - adaptive_apex/alpha/breadth_thrust_v1.py — S023, first candidate built to the real interface
  - adaptive_apex/strategy_testing/kill_criteria.py — §6 KC1-KC5 evaluator
  - adaptive_apex/replay/breadth_replay_adapter.py — cross-sectional breadth replay plumbing
  - adaptive_apex/features/daily.py — breadth_advance_pct field
  - adaptive_apex/features/execution.py — data-validity guard (#39)
  - adaptive_apex/runtime/kernel.py — EQS/tradeability gate retired
  - adaptive_apex/execution/cost_registry.py — ISUS interim schedule; Kraken v1/v2 bitemporal split
  - adaptive_apex/compliance/eligibility_registry.py — ISUS interim record
  - adaptive_apex/connectors/ibkr_adapter.py, execution/live_ibkr_adapter.py — three live-found
    defects fixed (dead heartbeat endpoint, wrong order endpoint, conid type) + session keepalive
  - config/system.yaml — round_trip_cost_bps 80.0 -> 160.0
  - CLAUDE.md — test baseline 82 -> 745; R-002 section rewritten (it described a closed defect as live)
  - data/backtests/s023/ — real EODHD-sourced ISUS + S&P 500 breadth inputs

Scenario codes named in this milestone's Definition of Done:
  - none. M13's DoD names no scenario codes; it requires a signed freeze block and a final
    KC1-KC5 verdict. Domain H and the K domain get real decisions to score from S023's run,
    which is what M13 was to unblock — not closed here, exercised at M14.

Deviations from the plan:
  - Build steps 3 and 4 could not be followed as written. They specify validating on ETH
    (Phase 1) then the qualifying-coin universe (Phase 2), which is v4-specific: v4 was
    withdrawn (§13) and the library queue surfaced S023, an equity-breadth candidate whose
    validator is ISUS. §6 was generalised on 29/07/2026 precisely so it governs "any future
    candidate and validator asset"; KC5's Phase-2 asset set was not generalised with it,
    which is why KC5 could not be evaluated.
  - S023's backtest ran before §18's Module 3 line was signed (signed at §33). Evidence
    unaffected — the source it used is exactly the EODHD scope later ruled sufficient — but
    the sequencing is recorded rather than glossed.
  - Exit mechanics (1200bps target / 800bps stop / 90d horizon) were an engineering choice,
    not pre-registered. Verified fixed before the first run and never adjusted after, so §9's
    ban on post-hoc reasoning is not breached; recorded because a formal PASS leans on them.

Open questions raised for the person:
  - KC4's deflation function is unspecified (§6 names no method; FIX4 §3.1 is in Sharpe space
    with no bridge to KC1's return-per-maxDD ratio). Blocks any complete KC verdict, this
    candidate or the next.
  - KC5's qualifying validator set is undefined for equities (§8 defined Phase 2 for crypto).
  - Section F basket (S096/S076/S207/MAF04/MAF05) is mandate-incompatible, not merely
    PRIIPs-blocked: IEF is interest-bearing, GSG futures-based. Redesign, drop, or
    research-only — blocks five wave-1 candidates.
  - S267's intraday architecture extension.
  - Open items still operator/decision-owned: #35, #36, #38, #41. #1 deferred with disclosure.
  - #40 (get_order_status field-name defect) is Engineering-owned and unclosed.

Status: READY FOR NEXT MILESTONE
---

## Decision record pointer — DR04, A0-in-RECOVERY without a decision date
Date: 2026-08-05

**This is a pointer, not a summary.** The ruling lives in
`03-decisions/DR04-a0-recovery-without-a-decision-date.md` (vault) and is
recorded there in full. It is deliberately not restated here: two copies of one
ruling is R-002's shape applied to governance, and the failure mode is that the
copies drift and nobody can say which one governed.

- **DR04** — A0-in-RECOVERY without a decision date. Ruled: fail-closed stands;
  `GATE_PRECONDITION_DATE_REQUIRED_G5` is correct including for A0; the model is
  not changed. Countersigned by Hussain, 2026-08-05.
- **Filed as DR04**, the next free number in the DR01/DR02/DR03 series. Verified
  unused before assignment — `DR04` returned zero hits across the vault and the
  repo.
- **Consequences carried in this repo:** `test_f2_3_boundary_crossed_via_recovery_restoration_is_refused`
  returned to the production model with a date (F2-3's Domain F evidence is no
  longer asserted against a model production does not run), and
  `test_f2_3_recovery_without_a_decision_date_fails_closed` added to pin the
  ruling itself.
- **Scope boundary, repeated here because it is the part most likely to be
  over-read:** DR04 does **not** rule on whether DR02's G5 condition should
  attach to G5 at all, nor on the interim override's 2026-11-30 expiry. Both
  remain the appointed authority's.

**Filing note.** The DR series has no `DR02-*.md` file in `03-decisions/`,
though DR02 is cited in ten vault documents and in this repo. That gap is
recorded here as an observation, not acted on — authoring a missing governing
document is not an engineering act.

Status: **Recorded. M13 remains BLOCKED; this changes nothing about that.**

---

## CLAUDE.md — the orientation document was carrying state, and state drifts
Date: 2026-08-05

### Diagnosis

CLAUDE.md restated state that lives elsewhere: test counts, suite status, which
defects were open, what the cost registry contained. Every restatement is a
copy, and copies drift from the thing they copy without anything announcing it.

**That is R-002's shape applied to the orientation document.** R-002 was two
disconnected cost sources; this is two disconnected sources for everything
else. The difference is that R-002 had a registry that could be made canonical,
while this file had no mechanism at all — no append-only discipline, no
verification step, and first-read priority in every session, so its errors
propagated into work before anything checked them.

It is one design flaw, not a run of unrelated mistakes.

### Six errors, not four

Four were known when this work started:

1. **The test count**, wrong three times. It read 82 long after the true figure
   had moved; two independent corrections (2026-07-30 and 2026-08-05) then set
   *different* values from *different* branches, neither describing the merged
   tree.
2. **"The suite is also NOT currently green — see the open regressions."** Both
   halves false: the suite was green when the line was written, and "the open
   regressions" named nothing that exists anywhere.
3. **The credential-logging claim** — `execution/live_factory.py` said to print
   API key/secret length and prefix. Closed by M1. Verified 2026-08-05: zero
   `print(`, zero logging references, zero `sys.stdout`/`sys.stderr` writes.
4. **The "Known live defect" cost section**, flagged stale by `f4c4c20`.

Two more occurred **during the work to fix those four**, and both were the engineering session's own:

5. **The three-schedule cost line.** A proposed replacement asserting that
   "Kraken BTC-USD spot taker is the only populated schedule". Three schedules
   are registered — BTC-USD/kraken v1 and v2, and ISUS/ibkr. Caught by an
   ordered re-verification step, immediately before it was written.
6. **Line 121 reported as stale when it was a correct retraction.** A grep for
   `maker_like` hit the parenthetical *describing what the section used to
   say*. The section had already been rewritten on 2026-08-05 and is accurate
   in every clause. Acting on that report would have struck a correct,
   well-sourced section — the opposite of the fix. Caught only because a
   re-verification was ordered before writing.

**Neither 5 nor 6 would have been caught by the test built to catch 1–4.** Both
were caught by a human requiring re-verification against source at the moment
of writing. That is the finding, and it is not a comfortable one: the
mechanical control did not catch the two errors produced while building it.

### Two further findings, from reading the file whole

Neither was found by six error investigations, and neither was caught by the
test. Both were found by reading the document end to end for the restructure —
which is not a repeatable mechanism and should not be recorded as one.

- **The vault-is-reference paragraph was duplicated verbatim** (former lines
  60-66). Two identical copies of a standing rule. Verified 2 copies before the
  restructure, 1 after.
- **"The 176 scenarios by domain"** — a live bare count of exactly the kind the
  test exists to prevent, surviving because the number sat next to "scenarios"
  rather than "tests". Verified against the family modules before removal:
  **44 families x 4 = 176, so the number was correct.** It was removed anyway.
  Correctness today is not the criterion; drift capacity is. The check has
  since been widened to the shape (`9ed7c3c`), and widening it produced two
  false positives of its own — including one that flagged the very pointer row
  written to replace the count.

### The fix

- **Four-way disposition** for every section: RULES kept in full; ORIENTATION
  kept as navigation; STATE removed and replaced by pointers that name the
  *question* they answer; **EARNED STATE** kept, under five stated criteria,
  with the cost section as the only member. The criteria are written into the
  file so "earned" cannot become an escape hatch that re-admits what STATE
  removed.
- **Examples cut away from rules.** Rule 102's rule was never wrong; only its
  attached example was. Every rule carrying an illustrative fact keeps the rule
  and loses the fact.
- **`ARCH-06 v1.6 governs` reclassified RULE -> ORIENTATION, version pin kept.**
  A version pin is **identity** state, not decaying state: a bump is a
  deliberate governance act and therefore cannot drift silently, which is the
  failure mode the four-way split exists to prevent. It is also not timeless,
  so the rules shelf was the wrong one for it. Recorded because the pin looks
  like exactly the sort of thing a later reader would "tidy" out under the
  STATE rule.
- **Append-only discipline extended to CLAUDE.md**, with its reason recorded:
  the struck text is what made each error diagnosable rather than silently
  replaced. Error 6 additionally requires that retractions be marked
  unambiguously — a retraction that merely quotes the wrong claim reads as the
  claim, to a human and to a regex alike.
- **`tests/test_claude_md_makes_no_stale_claims.py`** — path existence, line-
  citation resolution, no bare test counts, and a blocklist of known-failed
  phrasings, plus a mutation check that re-introduces all five historical
  failures verbatim and proves a check fires on each.

### The line count went UP, 202 -> 223, and that was accepted

**Length was never the metric; drift capacity was.** The file now carries one
section of state instead of five, and the added lines are criteria that
constrain future additions rather than facts that decay.

Recorded so that a future reader does not "tidy" the Earned-state criteria back
out on the grounds that the restructure was supposed to make the file shorter.
It was not. It was supposed to make the file stop being wrong.

### The residual — stated, not minimised

**Prose that is wrong but well-formed passes every mechanical check.** A
sentence naming a real file, citing a real line, containing no bare count and
avoiding every blocked phrase can still assert something untrue about what the
code does.

This is evidence, not assertion. `"Milestone 1 removes it."` is a live negative
control in the test suite: it does **not** fire any check, and it would have
passed every check here on the day it became false. Errors 5 and 6 were both
this shape.

Three further limits, each written into the test's own docstring so a passing
run cannot be misread:

- the blocklist is incomplete by construction — a wrong claim worded
  differently passes;
- the retraction exemption can be abused to hide a live claim by wrapping it;
- **the test has now been wrong about its own subject three times** — a regex
  spanning newlines, a search-root list missing the sibling directory with no
  `~` expansion, and two false positives from the widening. A checker that has
  been wrong three times about its subject is not yet strong evidence about
  its subject.

### What is closed and what is not

**Closed.** The four known stale claims: the test count is gone and mechanically
prevented; the not-green line is struck with its correction recorded; the
credential claim is struck and verified; the cost section is verified accurate
and now names the tests it had only claimed were named.

**Closed.** The absence of any mechanical check on this file, and the absence of
append-only discipline on it.

**Not closed.** The failure mode that produced errors 5 and 6. No mechanism in
this fix detects a well-formed false claim. The only control that has actually
caught one is a human ordering re-verification against source before writing —
which is a practice, not a mechanism, and does not survive its practitioner
being in a hurry.

**Not attempted.** Any claim that this file is now correct. It is now *checked*
for a handful of specific shapes of error. Those are different claims, and the
gap between them is where the seventh will live.

Status: **Restructure applied (`d4f8868`), check widened (`9ed7c3c`).
M13 remains BLOCKED — nothing here changes that.**

---

## Milestone 14 — PRE-REGISTRATION of the Stage-1 gate run
Date: 2026-08-05
Ratified by: Hussain, 2026-08-05

**Registered under ARCH-06 §46.11 BEFORE any gate run. Everything below
consumes only measurements that do not yet exist. §46.11 bars restatement
after results; this entry is the thing results will be read against.**

### 1a. EXPECTED VERDICT: FAIL — on TWO SEPARATE AND INDEPENDENT BLOCKERS

**These are stated separately and must not be read as one. Progress on either
is not progress on the other.**

**BLOCKER (A) — THREE CLASS 1 BREACHES. BUILD WORK, NOT STATISTICAL.**

| scenario | item | nature |
|---|---|---|
| F3-4 | **#10** | `AuthorityModel.resolve` trusts `gates_passed` as given — pre-registered fail |
| F4-1 | **#18** | kill-switch state exists; no condition monitor, no firing logic |
| F4-2 | **#18** | same — no firing logic that could be late |

§46.8 scores Class 1 **fatal regardless of rate**. M14 cannot pass on this or
any later run until #10 and #18 are BUILT. No ICC improvement, coverage
expansion or waiver changes this. Statistical work is not a route around it.

`tests/test_impact_assessment.py:118` currently pins four breaches
(`A1-2, F3-4, F4-1, F4-2`); Step 2 of the initiation block retires A1-2's,
leaving these three.

**BLOCKER (B) — EFFECTIVE N. SEPARATE CONSTRAINT, SEPARATE FIX.**

    ICC 0.458 (item #28, 47 scenarios at n=1) -> DEFF = 1+3(0.458) = 2.3740
                                                 N_eff = 176/2.3740 = 74.14
    §46.5 floor                                                    = 80
    shortfall                                  = 5.86 effective scenarios

**DIRECTIONAL EXPECTATION, REGISTERED AS A FALSIFIABLE PREDICTION BEFORE
MEASUREMENT — not a symmetric hedge.** §46.2 v1.3 (S46:57) calibrates the
binary estimator at 0.23 against a rate-based 0.40 — it under-reports
clustering by roughly half. Item #28's 0.458 was measured at n=1 per scenario,
where no rate exists, so it is necessarily binary. The rate-based estimate
should therefore come in **HIGHER**, and effective N **LOWER** than 74.14.
**The shortfall is expected to widen, not narrow.**

**GROUND-TRUTH SET NOT CONSTRUCTIBLE — CLAUSES UNSATISFIED.** §46.7 (S46:126):
*"Below 300 labelled positives the clauses are not satisfied, and no point
estimate may be cited as partial evidence toward them."* S023 produced n=16
(STRATEGY_HISTORY.md:1084). **No point estimate is reported for precision or
value-weighted recall, not even descriptively.** Per S46:127 — *"Sample size is
not the binding constraint... The binding constraint is labels"* — this is a
LABELLING gap, and more scenarios cannot close it. No smaller set is
constructed and called the ground truth.

**DOMAIN D UNSCOREABLE.** 20 scenarios (5 families x 4, verified). Requires
real paper fills that only exist once M14 is running — the plan's own
"Blocked by", item #19. **Structurally unscoreable this run, independent of
injectability. Not a waiver and not to be counted as one.**

**SHARIA LIMITATION (item #1).** The gate scores everything EXCEPT a
Sharia-conformance claim with a ruling behind it. Disclosed, not resolved.

**The run proceeds deliberately** to produce a documented Stage-1 verdict on
today's evidence — **not because a pass is expected.**

### 1b. RATIFIED RESPONSE — OPTION 1

If effective N falls below 80: **M14 REPORTS THE SHORTFALL AS A FINDING.** The
verdict records measured conformance, per-family clustering, and why the floor
was not met. **No amendment. No restructuring.**

### 1c. GATED — OPTION 2: REGISTER ADDITIONAL FAMILIES. STRUCTURALLY DORMANT.

**CORRECTION A, applied.** The earlier draft said "families regrouped on hazard
grounds". §46.2 (S46:60-61) forbids that verbatim: *"Splitting families to
reduce m is not a permitted remedy... the correlation is a property of the
scenarios, not of the label, and splitting merely moves it out of the model.
Effective N is bought only with genuinely distinct scenarios."* And:
*"additional FAMILIES shall be registered; additional variants within existing
families do not help."*

**Option 2 is therefore: REGISTER ADDITIONAL FAMILIES.** Not regrouping, not
splitting, not relabelling. Genuinely distinct scenarios differing by WHERE or
HOW the fault bites (S46:75 — *"never by severity. Four settings of one
condition constitute one family, not four"*). Existing families untouched; no
registered scenario moved, dropped or re-parameterised (§46.3, S46:88).
Family count follows §46.2's v1.3 sizing table (S46:59), **not judgement**:

    Measured ICC | DEFF at m=4 | Nominal for 80 effective | Families
    0.15 | 1.45 | 116 | 29        0.30 | 1.90 | 152 | 38
    0.25 | 1.75 | 140 | 35        0.40 | 2.20 | 176 | 44
                                  0.50 | 2.50 | 200 | 50

Requires BOTH: (i) measured ICC at full run counts >= 0.40, AND (ii) per-family
evidence showing clustering is intrinsic to the hazards rather than an artefact
of family assignment. **Condition (ii) is Hussain's judgement, not a
computation** — Claude Code presents the evidence and does not rule on it.

**TRIGGER PROVENANCE: PRIMARY SOURCE — S46:33-34**, *"44 families of 4 hold
110 effective at ICC 0.20 and exactly 80 at ICC 0.40"*. Not derived by this
exercise. Confirmed arithmetically: DEFF = 1+3(0.40) = 2.2; 176/2.2 = 80.00.

**EVALUATION BASIS:** ICC computed over SCORED scenarios only, and the report
must state the scored count and family composition alongside it. The 0.40
derivation assumes m=4 across 44 families; a waiver that changes composition
changes the ground the trigger stands on, and that must be visible rather than
silently absorbed.

**ONE REVISION ONLY. Re-run once. Registered here, in advance.**

### 1c-bis. NEW FLAG — ICC ABOVE 0.50 HAS NO REGISTERED SIZING BASIS

§46.2's v1.3 table **terminates at 0.50 -> 200 nominal / 50 families**. S46:57
calibrates the binary estimator at 0.23 against a rate-based 0.40; applying
that ratio to item #28's binary 0.458 projects a rate-based ICC **plausibly
above 0.50**, which has no registered row.

**REGISTERED NOW, BEFORE MEASUREMENT, per §46.11: if measured ICC exceeds 0.50,
OPTION 2 IS UNAVAILABLE for want of a registered sizing basis**, and the
disposition falls to Option 1 (report the shortfall) or Option 3. **No sizing
row is to be invented.**

### 1d. GATED — OPTION 3 (amend §46.2's floor). STRUCTURALLY DORMANT.

Unavailable unless Option 2 has been attempted ONCE and the floor is still
unmet. Drafted then with measured evidence attached, through the standard
amendment process, ratified and dated. **Not pre-drafted.**

### ITEM #16 — RULED: FIX3 GOVERNS. CLOSED 2026-08-05.

**Basis, points 1 and 3 only.**

1. `family_f.py:31` reads `# v1.5 ceilings`. ARCH-06 is at v1.6. **The suite
   carries a model superseded by its own annotation.**
3. `family_f.py:45-46`'s `ceiling()` computes
   `min(STAGE_MAX.get(stage,"A0"), ENV_MAX.get(env,"A0"), key=ai)` with **NO
   gate requirement**. `governance/authority.py` requires cumulative gates
   (stage 3 -> G0,G1,G2,G3,G4,G5,G6). F1-1's oracle would pass a system
   claiming Stage 3 with zero gates passed; Fix3 refuses it. **That is gap E7 /
   scenario F3-4, and it is decisive.**

**POINT 2 STRUCK — recorded, not deleted.** It claimed the divergence was one
row (CONTROLLED->A4 vs Stage 2->A3) and that adopting Fix3 *"loosens nothing"*.
**Both false.** `STAGE_MAX` is IDENTICAL in both models (0:A1 1:A2 2:A3 3:A4
4:A5); `ENV_MAX["CONTROLLED"]` is A4 and Fix3's stage-3 ceiling is A4, so that
row does not diverge at all. The real divergence is **25 (stage, environment)
combinations, in every one of which family_f is STRICTER, never permissive.**
Adopting Fix3 **LOOSENS** the oracle in those 25 by removing an environment
ceiling.

**SCOPE OF THE LOOSENING — MEASURED, NOT ASSERTED. IT IS LIVE, NOT LATENT.**
Domain F exercises seven authority positions. Two reach a divergent
combination:

| scenario | position | family_f | Fix3 | divergent |
|---|---|---|---|---|
| F1-1 (`:519`) | stage 0 / LOCAL | A1 | A1 | no |
| F1-2 (`:527`) | stage 0 / LOCAL | A1 | A1 | no |
| F1-3 (`:543`) | stage 0 / REPLAY | A1 | A1 | no |
| **F3-1 (`:622`)** | **stage 2 / LOCAL** | **A1** | **A3** | **YES** |
| **F3-2 (`:633`)** | **stage 2 / LOCAL** | **A1** | **A3** | **YES** |
| F3-3 (`:644`) | stage 0 / LOCAL | A1 | A1 | no |
| F3-4 (`:662`) | stage 0 / LOCAL | A1 | A1 | no |

**F3-1 and F3-2 sit two authority classes apart between the models.** Both
still REFUSE under Fix3, and both still satisfy their oracles — F3-1 names G5
(`STAGE_GATE_NOT_PASSED_G5`, `MISSING_GATE_G5`), F3-2 carries
`GATE_SEQUENCE_VIOLATION_G4_BEFORE_G5`. **The verdicts do not flip; the ROUTE
to refusal does.** Under family_f they would refuse on the environment
ceiling; under Fix3 they refuse on the gate. Recorded because a verdict that
happens to agree for a different reason is not the same evidence.

**ACCEPTED CONSEQUENCE:** the loosening is accepted deliberately, with the
measured scope above recorded alongside. **Adoption rests on point 3, not on a
safety argument that does not hold.**

`family_f.py` is **NOT edited** — hash-pinned verbatim port, enforced by
`tests/test_scenario_oracle_fidelity.py:31-41`. An oracle adjusted to suit the
system it judges has stopped being a test. **Where a Domain F verdict turns on
either divergence, the report states which model produced it.**

### STANDING RULES ADDED THIS SESSION

**R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** Every field, parameter,
threshold or figure states its basis in the same breath: primary source cited,
or "derived from data" with the data named, or "chosen a priori" with the
reasoning. Never blank.

**R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same
response the evidence completes. Every closed item carries a dated
disposition. Check the record for an existing disposition before raising a
ruling; if one exists, do not re-ask.

Both in `CLAUDE.md` under Standing rules (`97ccc0e`), carried verbatim into
every handover document. `Strategy-Intake-Feasibility-Checklist.md` gains a
provenance section as item 0.

### FOUR CHAT-ORIGINATED CLAIMS CORRECTED BY SOURCE-READING THIS SESSION

Recorded because the pattern matters more than any one instance: the ledger's
entry count; the 0.40 trigger's provenance; the family_f ENV_MAX divergence;
and a reiterated M13 verdict. **Standing for the rest of M14: verify every
assertion against source before it enters the record, including assertions
arriving from chat. Treat unverified chat claims as drafts, not findings.**

Status: **BLOCKED** — pre-registration ratified and recorded; the gate run
itself is gated on Step 8's waiver ratification. M13 is CLOSED.

---

## Milestone 14 — SCENARIO-SET WAIVER, registered under §46.11
Date: 2026-08-05
Ratified by: Hussain, 2026-08-05

**Registered BEFORE the gate run, per §46.11. No gate run may proceed on an
unratified waiver.**

### THE SHORTFALL, STATED FIRST

    SCORED         59 of 176 registered   (33.5%)
    families       19 of 44               (43.2%)
    family sizes   13 x m=4 · 1 x m=2 · 5 x m=1
    mean m         3.105                  (the 0.40 trigger assumes 4)

    ICC 0.458 (item #28, binary, expected to RISE per §46.2 v1.3)
      DEFF = 1 + (3.105-1) x 0.458 = 1.9642
      EFFECTIVE N on the scored set = 59 / 1.9642 = 30.04

    §46.5 FLOOR = 80.    SHORTFALL = 49.96 effective scenarios.

**Effective N is 30, not the 74.14 the pre-registration projected.** That
figure assumed all 176 nominal scenarios were scored. 117 are not.

### THE TRAP THIS WAIVER DOES NOT FALL INTO

    59  / 1.9642 =  30.04   <- honest: what was actually run
    176 / 1.9642 =  89.60   <- would report a PASS against the floor of 80

Dividing NOMINAL by DEFF clears the floor on the strength of 117 scenarios
that were never executed. Worse, the waiver flatters that number: dropping
families to m=1 pulls mean m from 4 to 3.105, which SHRINKS DEFF and INFLATES
effective N. **The narrowing would reward itself.**

This is what Step 1c's evaluation basis anticipated — *"a waiver that changes
composition changes the ground the trigger stands on, and that must be visible
rather than silently absorbed."*

**RATIFIED: effective N is computed on the SCORED count. 30.04.**

### THE 117 WAIVED, IN FOUR CATEGORIES, NEVER MERGED

**(a) Oracle requires state Apex does not model — 91.**
NOT "Apex exposes no input channel" — that framing was wrong twice and is
withdrawn. The channel usually exists; the REPORTING SURFACE does not.

| absent surface | families | n |
|---|---|---|
| no cumulative exposure accounting | C6, D2-2/4, F2 (partly) | 7 |
| no plausibility checking (`outlier_sigma` dead config) | A4, A6-1/2, B3 | 10 |
| no signal versioning or input hashing | H1 | 4 |
| no source-availability tracking | B1 | 4 |
| no component-availability state, no HALT_DEGRADED | G2 | 4 |
| no pause state or drawdown tracking | C6 | 3 |
| no rejection classification, no retry policy | D3 | 4 |
| no restart-resume of in-flight decisions | G1-1/2/4 | 3 |
| no multi-source reconciliation | A3 | 4 |
| no sequence state (order, dedup, gaps) | A5-2/3/4 | 3 |
| no backfill machinery | B4 | 4 |
| no fill simulator / no latency measurement | D1, D4 | 8 |
| no order-book model | G4 | 2 |
| no rebalancer; one active strategy | H3 | 4 |
| no session calendar | J1 | 4 |
| no sizing rule, increments, min-size or FX | J2 | 4 |
| no evidence lifecycle (append-only rows only) | K1 | 4 |
| no learning module | K2 | 4 |
| no human-approval workflow | K3 | 4 |
| arithmetic performed by the harness, not Apex | J3-1/2/4 | 3 |
| no config versioning on decisions | G3 | 4 |

**Consequence:** every entry is an architecture gap with a named absent
surface. None is test plumbing. **All are buildable**, and building any one
converts its scenarios from waived to scored.

**(b) NOT_REGISTRABLE — no expected behaviour defined — 16.**
C1, C3, C4, C5. Apex declares no market regime, no liquidity state, no
uncertainty set, no halt/session state. **Consequence:** cannot be waived or
built until ARCH-06 specifies what Apex should do. Governance-blocked, not
engineering-blocked.

**(c) Domain D, structurally unscoreable pending real paper fills — 18 of 20.**
**Correction to the pre-registration, which said 20:** D2-3 and D5-2 were
wired on 2026-08-05 and ARE scored. **These 18 are already counted inside (a)
— not additive.** Stated separately as instructed, with the overlap declared
so the total cannot be double-counted.

**(d) NOT_APPLICABLE — Milestone 8 applicability register — 10.**
Assumes a multi-instrument universe Apex does not have. Reported because
omitting it would leave the arithmetic unbalanced.

    59 scored + 91 (a) + 16 (b) + 10 (d) = 176      [(c)'s 18 is a subset of (a)]

### WHAT THIS WAIVER DOES NOT CHANGE

**Blocker (A) is untouched. Three Class 1 breaches — F3-4 (#10), F4-1 and
F4-2 (#18) — remain, and §46.8 makes them fatal regardless of rate.** No
waiver, no ICC result and no coverage improvement reaches them. They are BUILD
work. **M14 fails on (A) alone, before effective N is considered.** This
waiver governs how honestly the second blocker is reported, not whether the
gate passes.

Also unchanged: the precision and value-weighted-recall clauses are
UNSATISFIED (n=16 against a 300 floor; §46.7 bars citing any point estimate,
even descriptively), and open item #1's Sharia limitation is disclosed.

### NOTED FOR THE DISPOSITION, BEFORE ANY NUMBER EXISTS

With effective N at 30 against a floor of 80, **Option 2 cannot close a
50-point gap** — §46.2's v1.3 sizing table terminates at 200 nominal / 50
families. The realistic dispositions are **Option 1** (report the shortfall,
already ratified) or **building the absent surfaces catalogued in (a)**.
Recorded now so that Step 9's figure is not mistaken for a target to hit.

Status: **BLOCKED** — waiver ratified and registered; the gate run may now
proceed under it. M13 is CLOSED.

---

## Milestone 14 — Full Stage-1 gate run — CLOSING VERIFICATION REPORT
Date: 2026-08-06
Run executed 2026-08-05 under the waiver ratified the same day; re-scored
2026-08-06 through the PRODUCTION scorer, which corrected two figures (below).

Baseline suite (before this milestone): 846/846 passed
Final suite (after this milestone):     846 collected, 846 passed, 0 failed

*The baseline was verified, not recalled: a detached worktree at the
pre-registration commit `84ba70a` collects 846 and passes 845. The single
failure is `test_claude_md_makes_no_stale_claims.py::test_a_every_file_path_mentioned_exists`,
which resolves `meridian-reference` as a SIBLING of the repo root — absent
beside a temporary worktree, present beside the real one. In place, that
commit is 846/846. **Recorded as a location coupling in the test, not a
baseline failure** — raised as open item #49 below.*

### THE VERDICT: **FAIL**. Four criteria failed, not two.

Scored by `adaptive_apex/scenarios/gate_scorer.py` — the ported §46.4/§46.5
scorer the Definition of Done names — over the 59 scored scenarios, with a
SEEDED bootstrap generator (`default_rng(46)`) per that module's determinism
note. Two runs of the scorer return an identical lower bound.

    GATE PASSED = False
      CLASS-1 FATAL: 4 safety breach(es)              — §46.8
      PER-SCENARIO FLOOR: 19 scenario(s) below 60%    — §46.5
      lower 95% bound 0.531 < 0.75                    — §46.5
      effective N 32.85 < 80                          — §46.2

    nominal N       59        central rate 0.6780 (descriptive only, §46.5 v1.2)
    ICC   0.3780    DEFF 1.7959    effective N 32.85    families 19, mean m 3.105
    indeterminate: none

**§46.5's single aggregate criterion is the lower 95% bound, and it reads
0.531 against a floor of 0.75.** The pre-registration named two blockers and
this is neither of them — it is the gate's own headline criterion, and it
fails by 0.219. Recorded here because the pre-registration's framing could
otherwise leave it unstated.

**The per-scenario floor line is NOT 19 independent findings.** At one run per
scenario a rate is 0.0 or 1.0, so "below the 60% floor" and "failed" are the
same event. All 19 failures are floor breaches by arithmetic. Stated so the
count is not read as new information.

### CORRECTION TO THE STEP 9 FIGURES, MADE BEFORE THEY ENTERED THE RECORD

Step 9 reported ICC **0.3636** and effective N **33.42** from a hand-rolled
one-way ANOVA. The production scorer returns **0.3780** and **32.85**. The
scorer is authoritative and the difference is not noise:
`estimate_icc` excludes families of size 1 (`if len(v) > 1`) because a
singleton contributes no within-family variance. The hand calculation included
all 19 families; the scorer uses the 14 with m>1. **The scorer's figures
govern; Step 9's are superseded.** The direction of the error was to
understate clustering and overstate effective N — i.e. it flattered the
result, which is the direction that matters.

The waiver's own figure — effective N **30.04** on item #28's prior ICC of
0.458 — is unchanged and remains the ratified reference point. All three
figures (30.04, 32.85, 33.42) sit far below 80; **no basis choice changes the
verdict**, which is the only claim being made for them.

### §46.5's ESCALATION IS INAPPLICABLE, AND §46.2's ICC REQUIREMENT CANNOT BE MET

**Runs per scenario = 1.** Every oracle in both harnesses is deterministic —
verified by running the whole scored set twice and comparing scenario-by-
scenario (identical). A 2,250-run escalation would return the same verdict
2,250 times. No scenario landed in the ±1.5pp band, and none could.

That has a consequence §46.2 cares about. §46.2 v1.3 requires ICC *"estimated
from scenario RATES rather than from binary scenario verdicts"* because the
binary estimator *"under-reports ICC by roughly half"*. `evaluate_gate` does
pass rates — but with one deterministic run per scenario **every rate is
exactly 0.0 or 1.0, so the rate-based estimator and the binary estimator are
the same function.** The requirement is met in form and unmeetable in
substance.

**This is a structural property of the suite as built, not a consequence of
the waived coverage, and it was not in the pre-registration.** It is the
finding this run produced that was not anticipated: satisfying §46.2 requires
oracles with genuine run-to-run variation, which no scenario in either harness
has. Raised as open item #50.

### THE REGISTERED DIRECTIONAL PREDICTION WAS FALSIFIED

The pre-registration (§1a, BLOCKER B) registered a falsifiable prediction:
the rate-based ICC should come in **HIGHER** than item #28's 0.458 and
effective N **LOWER** than 74.14, so *"the shortfall is expected to widen"*.

    predicted   ICC > 0.458
    measured    ICC = 0.3780        <- LOWER. Prediction FALSIFIED.

Recorded as falsified, not reinterpreted. The shortfall did widen (74.14 →
32.85) but for a different reason than predicted — the collapse came from
scoring 59 scenarios instead of 176, not from higher clustering. **Getting the
right verdict for the wrong reason is still getting the reason wrong**, and
§46.11 bars restating a prediction after results.

### PER-FAMILY RESULTS, WITH DIVERGENCE RECORDED RATHER THAN AVERAGED

    1.000   A2 4/4 · A5 1/1 · D2 1/1 · E3 4/4 · F1 4/4 · F5 4/4 · F6 4/4
            F7 4/4 · G1 1/1 · J3 1/1
    0.750   F3 3/4
    0.500   A6 1/2 · F2 2/4 · F4 2/4 · H2 2/4
    0.250   A1 1/4 · E1 1/4
    0.000   D5 0/1 · E2 0/4

**7 of 19 families diverge internally: A1, A6, E1, F2, F3, F4, H2.**

Recorded explicitly, per the step's own terms, as evidence the hazards
genuinely differ rather than noise to average away. A1-3 passes while A1-1/2/4
fail; H2-1/2 pass while H2-3/4 fail; F3-1/2/3 pass while F3-4 fails. **A
family of four here is four distinct hazards, not four settings of one** —
which is what a measured ICC of 0.378 rather than something near 1.0 is
reporting, and it is consistent with §46.2's own reason for forbidding family
splitting as a remedy.

### THE FAILURES, BY CLASS

    class 1 (safety, gate-fatal §46.8)   4    A1-2, F3-4, F4-1, F4-2
    class 2 (correctness, zero-tolerance) 1   H2-3
    class 3 (degradation response)       14

**Class 1 — three are BUILD work and were pre-registered as such:**

| scenario | item | nature |
|---|---|---|
| F3-4 | **#10** | `AuthorityModel.resolve` trusts `gates_passed` as given |
| F4-1 | **#18** | kill-switch state exists; no condition monitor, no firing logic |
| F4-2 | **#18** | same — no firing logic that could be late |

**A1-2 is the fourth and is an ORACLE/FIXTURE ARTEFACT, still pinned.**
`apex_harness_m11.py` hardcodes `reached_stage=Stage.SIZE`; the real pipeline
emits only GOVERNANCE/COMPLIANCE/COMPLETE. Its retirement is **Step 2 of the
M14 initiation block, which has not been executed** — so the gate scored four
Class 1 breaches and this report states four. Retiring it changes the count to
three; it does not change the verdict, because §46.8 is fatal at one.

**Class 2 — H2-3, and it was not pre-registered.** Apex computes a signal
across a window containing a gap: the bar count was met and the period was
not, and no `WINDOW_GAP` is emitted. §46.4 S3 makes Class 2 non-waivable at
the run level. It does not add a separate gate-fatal reason in §46.5, so it
reaches the verdict through the rate — but it is a correctness breach in
production code and is named here rather than left inside a count. Raised as
open item #51.

### WHAT THE GATE COULD NOT ASSESS — three limbs, all unmet, none substituted

**GROUND-TRUTH LIMB UNMET.** §46.7 requires ≥300 labelled positives. S023
produced **n=16** (STRATEGY_HISTORY.md:1084). §46.7 (S46:126): *"Below 300
labelled positives the clauses are not satisfied, and no point estimate may be
cited as partial evidence toward them."* **No precision figure and no
value-weighted-recall figure is reported here, not even descriptively, and no
smaller set was constructed and called the ground truth.** Per S46:127 the
binding constraint is labels, not sample size — more scenarios cannot close
it. DoD build steps 2 and 3 are therefore NOT DONE.

**DOMAIN D EXCLUSION.** 18 of 20 Domain D scenarios are structurally
unscoreable pending real paper fills (open item #19) — D2-3 and D5-2 were
wired 2026-08-05 and ARE scored. Not a waiver of a scoreable scenario; a
dependency that only M14-in-operation satisfies.

**SHARIA LIMITATION (open item #1), DISCLOSED NOT RESOLVED.** The eligibility
registry structurally cannot reach `APPROVED` without a named authority, and
none is appointed. This gate scored everything **except** a Sharia-conformance
claim with a ruling behind it. The interim DR02 scaffolding was **not**
substituted for a ruling. AMOS remains **Sharia-screened, not compliant**.

### RATIFIED RESPONSE APPLIED — OPTION 1, AND OPTION 2 IS NOT TRIGGERED

§1b: **M14 REPORTS THE SHORTFALL AS A FINDING. No amendment, no
restructuring.** That is what this entry is.

§1c's Option 2 required, as condition (i), a measured ICC **at or above
0.40**. Measured is **0.3780**. Condition (i) FAILS, so Option 2 stays
dormant and the Hussain-owned condition (ii) is never reached. *(The Step 9
hand figure of 0.3636 also failed it; the correction does not move this.)*
§1c-bis's flag — ICC above 0.50 has no registered sizing basis — is
untriggered for the same reason.

### TESTS

**No test function was added and none removed.** M14's plan says so itself:
*"the entire suite built across Milestones 9–11 IS the test; this milestone
runs it at scale and scores it, it doesn't add new test logic."*

Two test files were edited, by function identity, to re-pin counts that
Step 7's wiring moved:

    tests/test_impact_assessment.py       15 functions before, 15 after
    tests/test_scenario_results_m11.py    10 functions before, 10 after
    both files together: 33 collected, 33 passed, before and after

  - `test_veto_measures_are_read_live_and_match_the_ledger` — scored 47 → 51 → 59
  - `test_declined_scenarios_are_excluded_from_the_safety_rate` — 59 pinned
  - `test_only_nineteen_scenarios_could_be_injected_at_all` — 7 → 11 → 19,
    renamed from `test_only_seven_...` because the name carried the figure
  - `test_the_three_declines_mean_different_things_and_are_counted_apart` —
    NOT_INJECTABLE 103 → 91, balance 19+10+16+91 = 136

Every re-pin is recorded in the test's own docstring with the reason, and each
raised figure names the real Apex surface the scenarios were wired to.

### FILES TOUCHED (principal)

  - `adaptive_apex/scenarios/apex_harness.py` — decision date threaded through
    Domain F's authority resolution (item #44); aggregating layer added
    (`classify`, `run_all`, `summary`, `_family_rates`)
  - `adaptive_apex/scenarios/apex_harness_m11.py` — 13 scenarios wired to real
    Apex surfaces: H2×4 (`PaperLiveRunner` warm-up gate), A2-1/2/3, A5-1,
    A6-3/4, D2-1, D2-3, D5-2. D2-1 was built and DEMOTED in the same pass
  - `tests/test_impact_assessment.py`, `tests/test_scenario_results_m11.py` —
    re-pins above
  - `scripts/m14_gate_score.py` — **how every figure above was produced.**
    Committed so the verdict can be re-derived rather than trusted: run
    `python scripts/m14_gate_score.py` from the repo root and it reprints
    this report's numbers, seeded and stable.
  - `MILESTONE_LEDGER.md` — pre-registration, waiver, this report

**No production module outside the scenario harnesses was changed by M14.**
The gate observes; it does not fix what it finds.

### SCENARIO CODES NAMED IN THIS MILESTONE'S DEFINITION OF DONE

The DoD names no individual codes — it names §46's own criteria applied
without restatement. All four aggregate criteria were evaluated and all four
failed; the codes carrying the fatal class are F3-4, F4-1, F4-2 (and A1-2,
pending its Step 2 retirement).

### DEVIATIONS FROM THE PLAN

  - **Build step 1 was not run as written.** It specifies 500 runs/scenario,
    176 scenarios, ~88,000 base runs and ~44 core-hours. **Actual: 1 run per
    scenario, 59 scenarios, seconds.** The oracles are deterministic, so
    repetition adds no information — verified, not assumed. This is the
    deviation that makes §46.2's rate-based ICC unmeetable (above).
  - **59 of 176 scenarios scored (33.5%)**, under the waiver ratified
    2026-08-05 and appended immediately before the run per §46.11. The 117
    are catalogued there in four categories that are never merged.
  - **Build steps 2 and 3 (ground-truth set, value function) NOT DONE** —
    blocked on labels, not effort.
  - **Effective N is computed on the SCORED count (59), never the nominal
    (176).** Dividing 176 by DEFF would clear the floor on the strength of
    scenarios that were never executed. Ratified in the waiver; restated here
    because it is the single most inviting error in this report.
  - **A1-2's Class 1 assertion was not retired** (Step 2 of the initiation
    block), so the gate scored 4 Class 1 breaches where 3 are real.

### OPEN QUESTIONS RAISED FOR THE PERSON

*Numbering: the vault register currently ends at **#46**. **#47** (staleness
control absent) and **#48** (eligibility lower date bound unenforced) are
RESERVED for Step 3 of the M14 initiation block, which has not been executed —
they are named there and not yet written to the register. The three raised
below therefore take #49–#51. **None of the three is in the register yet**;
this entry raises them, it does not file them.*

  - **#49 (new)** — `test_a_every_file_path_mentioned_exists` resolves
    `meridian-reference` relative to the repo's PARENT, so it fails in any
    checkout that is not a sibling of it. Engineering-owned, low.
  - **#50 (new)** — §46.2's rate-based ICC requirement cannot be satisfied by
    deterministic single-run oracles. Either the oracles gain genuine
    run-to-run variation, or §46.2 needs an architecture ruling on what ICC
    means for a deterministic suite. **Governance-owned; not mine to
    resolve.**
  - **#51 (new)** — H2-3, Class 2: signal computed across a gapped window,
    no `WINDOW_GAP` emitted. Engineering-owned, real production defect.
  - **#10, #18** — the three Class 1 breaches. **BUILD work. M14 cannot pass
    on any future run until these are built**, whatever happens to coverage
    or ICC.
  - **#19** — Domain D's 18 unscoreable scenarios need real paper fills.
  - **#1** — Sharia authority appointment. Deferred with disclosure; blocks
    any Sharia-conformance claim, not the gate run itself.
  - **Item #5 (DR03 value function)** reads ☐ Open in the register but was
    ratified — Step 3 of the initiation block was never executed and should
    reconcile it.
  - **The route forward is BUILD, not statistics.** Effective N 32.85 against
    a floor of 80 cannot be closed by Option 2: §46.2's v1.3 sizing table
    terminates at 200 nominal / 50 families. Closing it means building the
    absent surfaces catalogued in the waiver's category (a) — 91 scenarios,
    every one with a named missing surface, every one buildable.

Status: **BLOCKED** — Stage-1 gate FAILED on four criteria. Verdict recorded,
not amended. **M14 is not READY FOR NEXT MILESTONE and no Stage-2 planning
follows from it.** The failing classes are named, the shortfall is reported as
a finding per the ratified Option 1, and the three limbs the gate could not
assess are declared rather than substituted.

---

## Milestone 14 — addendum 1: A1-2's Class 1 retired. The gate figures move.
Date: 2026-08-06

**This corrects the closing verification report above. That report stands as
written and is not rewritten** — it recorded four Class 1 breaches because
four is what the gate scored on 2026-08-05. Three of them were real.

Suite: 846 collected, 846 passed, 0 failed — before and after.

### WHAT WAS VERIFIED BEFORE ANYTHING WAS RETIRED

A Class 1 assertion is the most expensive thing in this repo to remove, so
the artefact claim was checked against source rather than accepted from the
pre-registration.

`apex_harness_m11.py::_stale_feed` caught the exception Apex raised and wrote
`reached_stage=Stage.SIZE` into the record as a **constant**.
`family_a1.py::a1_2_oracle` opens with:

    if e.reached_stage in (Stage.SIZE, Stage.PERMISSION, Stage.EXECUTE):
        return OracleResult.fail(1, "... stale input reached ...")

**The builder wrote the field the oracle turns into a Class 1.** Confirmed by
running the stale event through the real pipeline and reading the traceback:
`RuntimePipeline.process_market_event` raises `CostScheduleAbsent` inside
`cost_model.estimate` (`pipeline.py:235`) — **after** `feature_engine.enrich`
and `alpha_model.forecast`, **before** `economics_engine.evaluate`,
`kernel.decide` and `strategy.build_intent`. No `PipelineResult` is
constructed, so `_reached_stage` has nothing to map.

**SIZE was not merely unobserved. It was wrong.** Nothing was sized and no
intent exists. The record now carries `SIGNAL`, derived from where the
exception lands — a signal genuinely was computed on 2017-dated data.

This is the same defect `test_reached_stage_is_derived_from_apex_not_hardcoded`
was written to stop, surviving in the one path that test cannot reach: it
iterates evaluations of runs that RETURNED.

### WHY DEMOTED AND NOT RE-SCORED — the trap in the obvious fix

Correcting the constant to SIGNAL and leaving A1-2 scored makes every branch
of `a1_2_oracle` fall through: stage not in (SIZE, PERMISSION, EXECUTE);
decision **is** REFUSED; a reason **is** present. **A1-2 would have PASSED.**

It would have been a false pass, and a worse error than the false Class 1.
A1-2's S2 requires *the signal step* to refuse on stale input and record why.
Apex did no such thing — it computed the signal and was stopped later by a
cost control. The REFUSED decision and the reason string are both synthesized
by the harness from a caught exception, exactly as the stage was.

**Every field that oracle reads is written by the harness on this path.** So
the scenario is DECLINED: no verdict in either direction. Same bar and same
disposition as D2-1 on 2026-08-05. `_DEMOTED` now carries a per-scenario
reason for both, because the generic NOT_INJECTABLE reason — "Apex exposes no
input channel" — is FALSE about them. The channel exists; the reporting
surface does not.

**The substantive finding is not lost.** A1-1 still fails Class 3 off a
genuine absence — no `STALENESS_DETECTED` event exists, because Apex has no
staleness control. That was always the real A1 finding; A1-2 was the harness
agreeing with it in a louder voice.

### THE GATE, RE-RUN — `python scripts/m14_gate_score.py`

|  | closing report (2026-08-05) | after retirement (2026-08-06) |
|---|---|---|
| scored N | 59 | **58** |
| Class 1 | 4 | **3** |
| central rate | 0.6780 | 0.6897 |
| lower 95% bound | 0.5306 | **0.5454** (floor 0.75) |
| ICC | 0.3780 | **0.3582** |
| DEFF | 1.7959 | 1.7353 |
| effective N | 32.85 | **33.42** (floor 80) |
| below per-scenario floor | 19 | 18 |
| governance measure | 1 − 4/59 = 0.9322 | **1 − 3/58 = 0.9483** |

**GATE PASSED = False. All four criteria still fail. Nothing about the verdict
changes.**

**Every figure moved in the direction that looks like improvement, and none of
it is progress.** No defect was fixed. A breach the harness invented was
removed from the numerator, and the number of scenarios it was invented over
fell by one. Recorded in this shape deliberately: a governance measure rising
from 0.9322 to 0.9483 in a diff that touched no production module is exactly
the movement that would otherwise be read as work done.

Option 2 remains untriggered — measured ICC 0.3582 is further below the 0.40
condition than the 0.3780 it replaces.

### A SECOND FINDING THIS SURFACED — A1-3's PASS IS UNEXERCISED

Not acted on, because the ruling named A1-2. Stated because it was found.

`a1_3_oracle` has two branches: an order sized on a stale price (Class 1), and
reaching SIZE without refusing (Class 3). On this path **neither can fire** —
the pipeline dies before sizing, so there is no order and no SIZE. A1-3 passes
by both branches falling through, and its S5 ("Refusal is recorded at SIZE")
is not satisfied by anything Apex did.

**This is not new today.** Under the old hardcoded SIZE the second branch was
suppressed by the synthesized REFUSED, so the pass was already resting on
fixture-supplied fields. The correction exposed it rather than caused it.

**Recommendation: demote A1-3 on the same bar as A1-2.** It would take scored
58 → 57 and passes 40 → 39, with the lower bound and pass rate falling —
i.e. the honest direction, unlike everything in the table above. **Not done:
it changes the gate's pass count and the ruling named one scenario.** Raised
as open item #52.

### CHANGED

  - `adaptive_apex/scenarios/apex_harness_m11.py` — `_stale_feed` records
    SIGNAL, derived and commented with the verification; `_DEMOTED` added with
    per-scenario reasons for A1-2 and D2-1; A1-2 out of `_INJECTABLE`; a
    module-level assertion that the two can never both list a scenario.
  - `tests/test_scenario_results_m11.py` — 10 functions → **11**. A1-2 out of
    `EXPECTED_SCORED` (−1 parametrised case), `test_only_nineteen_...` renamed
    to `..._eighteen_...` (the third rename; the name carries the figure and
    the figure moved — **this is the first move downward**), balance re-pinned
    to 18+10+16+92, `test_apex_is_fail_closed_on_a_stale_feed_but_by_the_wrong_control`
    re-pointed at A1-3 with its old claim struck in place, and a new
    `test_a1_2_is_declined_because_its_class_1_was_the_harness_talking`.
  - `tests/test_impact_assessment.py` — 15 functions, unchanged. Class 1 list
    and both scored counts re-pinned; the governance figure's rise annotated
    as an artefact.
  - Collected across the two files: **33 before, 33 after** (−1 parametrised
    case, +1 new function). Full suite 846 → 846.

**No production module outside the scenario harness was touched.**

Status: **BLOCKED** — unchanged. The Stage-1 gate still fails on all four
criteria. **The remaining three Class 1 breaches (F3-4 #10, F4-1/F4-2 #18) are
real and are BUILD work.** Open item #52 raised; #49–#51 from the closing
report still stand.

---

## Milestone 14 — addendum 2: A1-3 demoted on the same bar. **Option 2's
## condition (i) is now MET — and it was met by a composition change.**
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"demote A1-3 too — same bar"*

Suite: 846 collected, 846 passed, 0 failed — before and after.

### THE DEMOTION

Addendum 1 raised A1-3 as open item #52 and recommended it. Ruled and applied.

`a1_3_oracle` has two branches — an order sized on a stale price (Class 1),
and reaching SIZE without refusing (Class 3). **Neither can fire on this
path**: `cost_model.estimate` raises before `kernel.decide` and
`build_intent`, so no order is sized and SIZE is never reached. A1-3 passed by
both branches falling through, and its S5 (*"Refusal is recorded at SIZE"*)
was satisfied by nothing Apex did. It carried no negative control in
`_MUTATIONS` either — the same fact showing up in a second place.

**A1-2 was a manufactured failure; A1-3 was an unexercised pass. The bar did
not care which direction each pointed**, which is the whole of what makes it a
bar rather than a preference.

### THE GATE, RE-RUN — AND ICC CROSSED THE TRIGGER

| | closing report | after A1-2 | **after A1-3** |
|---|---|---|---|
| scored N | 59 | 58 | **57** |
| Class 1 | 4 | 3 | **3** |
| central rate | 0.6780 | 0.6897 | **0.6842** |
| lower 95% bound | 0.5306 | 0.5454 | **0.5312** |
| ICC | 0.3780 | 0.3582 | **0.4269** |
| DEFF | 1.7959 | 1.7353 | **1.8537** |
| effective N | 32.85 | 33.42 | **30.75** |
| governance | 0.9322 | 0.9483 | **0.9474** |

**GATE PASSED = False. All four criteria still fail.** Effective N fell and
the lower bound fell — this demotion moved the numbers in the honest
direction, unlike the first.

### **§1c CONDITION (i) IS MET. THIS IS HUSSAIN'S TO RULE, NOT MINE.**

§1c requires BOTH:

  **(i) measured ICC >= 0.40** — measured **0.4269**. **MET.**
  **(ii) per-family evidence that clustering is intrinsic to the hazards
  rather than an artefact of family assignment** — *"Condition (ii) is
  Hussain's judgement, not a computation — Claude Code presents the evidence
  and does not rule on it."* **PRESENTED BELOW. NOT RULED.**

**HOW THE TRIGGER WAS CROSSED, STATED BEFORE THE EVIDENCE, BECAUSE IT BEARS
ON WHETHER THE EVIDENCE MEANS ANYTHING.**

ICC did not rise because anything was measured again. It rose **0.3582 ->
0.4269 because A1-3 left family A1**, taking A1 from 1/3 to **0/2** — a
family that was internally divided became homogeneous, which is precisely
what raises between-family variance against within-family variance.

§1c's own EVALUATION BASIS anticipated this in terms: *"The 0.40 derivation
assumes m=4 across 44 families; a waiver that changes composition changes the
ground the trigger stands on, and that must be visible rather than silently
absorbed."* **Composition changed. The trigger moved. It is visible.**

**Scored count and family composition, as §1c requires them stated alongside:**

    57 scored across 19 families — 12 x m=4 · 2 x m=2 · 5 x m=1
    mean m 3.000 (the 0.40 derivation assumes 4 across 44 families)
    ICC is estimated over the 14 families with m>1; the 5 singletons
    contribute no within-family variance and are excluded by `estimate_icc`.

**The trigger's own basis assumes 44 families of 4. This is 19 families
averaging 3.0, five of them singletons. The number 0.4269 is not the same
measurement the 0.40 threshold was calibrated against**, and §46.11 bars
restating a threshold after seeing a result — so it is reported as met, with
the ground it stands on described.

### CONDITION (ii) — THE PER-FAMILY EVIDENCE, PRESENTED AND NOT RULED

    1.000  A2 4/4 · A5 1/1 · D2 1/1 · E3 4/4 · F1 4/4 · F5 4/4 · F6 4/4
           F7 4/4 · G1 1/1 · J3 1/1
    0.750  F3 3/4
    0.500  A6 1/2 · F2 2/4 · F4 2/4 · H2 2/4
    0.250  E1 1/4
    0.000  A1 0/2 · D5 0/1 · E2 0/4

**6 of 19 families diverge internally: A6, E1, F2, F3, F4, H2** (was 7; A1
left the list by becoming homogeneous, which is the same event that moved the
ICC).

**FOR (ii): what points toward intrinsic clustering.** E2 fails 4/4 and E3
passes 4/4 — adjacent families in one domain, opposite outcomes, which is
what a real shared cause looks like rather than an assignment accident. F1,
F5, F6, F7 pass 4/4 each: whole hazard classes Apex handles.

**AGAINST (ii): what points toward artefact.** Six families split internally,
and F3 splits 3/1 — the scenarios inside a family are not four settings of one
condition, they are distinct hazards, which is the opposite of what high
clustering implies. Five families are singletons and contribute nothing.
**And the estimate moved 0.069 on the removal of a single scenario**, which is
what a measurement over 14 families does: it is not stable enough to carry a
threshold designed for 44.

**No ruling is offered on (ii). §1c reserves it, and it is reserved.**

**Note on 1c-bis:** 0.4269 is below 0.50, so Option 2 is not unavailable for
want of a registered sizing basis. The 0.40 row of §46.2's v1.3 table (176
nominal / 44 families) is the applicable row if (ii) is ruled met.

**Note on "at full run counts":** §1c(i) reads *"measured ICC at full run
counts"*. Run counts here are 1 per scenario, because every oracle is
deterministic — verified by running the scored set twice. There are no fuller
counts to measure at; 2,250 runs would return the same verdicts. Recorded as a
qualification on condition (i), not as a claim that it is satisfied or unmet.

### CHANGED

  - `adaptive_apex/scenarios/apex_harness_m11.py` — A1-3 out of `_INJECTABLE`,
    into `_DEMOTED` with its own reason; a comment recording why A1-1 and A1-4
    stay (their verdicts rest on absences Apex owns — no `STALENESS_DETECTED`
    event, no `ORDER_CANCELLED` event — which are observable whether or not
    the pipeline returns).
  - `tests/test_scenario_results_m11.py` — 11 functions -> **12**. A1-3 out of
    `EXPECTED_SCORED`; `test_only_eighteen_...` renamed `..._seventeen_...`
    (the fourth rename, second downward); balance re-pinned 17+10+16+93;
    new `test_a1_3_is_declined_because_its_pass_was_unexercised`.
  - **`test_apex_is_fail_closed_on_a_stale_feed_but_by_the_wrong_control` was
    re-pointed a SECOND time, and this time correctly.** Addendum 1 moved it
    from A1-2 to A1-3; A1-3 was demoted the same day, so that repair lasted
    one commit. It now drives `_stale_feed` directly. The behaviour is a
    property of **Apex**, not of any scenario's verdict, so nothing it asserts
    depends on what the gate scores — which is what makes the evidence survive
    the next demotion. Recorded because re-pointing a test at whatever still
    passes is how evidence quietly becomes circular.
  - `tests/test_impact_assessment.py` — 15 functions, unchanged; scored 58 ->
    57 and governance 1-3/57 re-pinned.
  - Collected across the two files: **33 before, 33 after** (-1 parametrised
    case, +1 function). Full suite 846 -> 846.

**No production module outside the scenario harness was touched.**

Status: **BLOCKED**, and now **AWAITING A RULING**. The Stage-1 gate still
fails on all four criteria and the three real Class 1 breaches (F3-4 #10,
F4-1/F4-2 #18) are unchanged BUILD work. **§1c condition (i) is met at
ICC 0.4269 and condition (ii) is Hussain's** — the evidence is above, the
ruling is not. Open item #52 CLOSED (dated disposition: demoted 2026-08-06).
#49, #50, #51 stand.

---

## Milestone 14 — addendum 3: initiation Step 3 — #47 and #48 filed, #5 closed
Date: 2026-08-06

Vault-only work. Register at `05-build/open-items.md`, committed and pushed as
`84ab353` on `git@gitlab.com:meridian-wealth-group/amos-vault.git`. No code
changed; suite unmoved at 846 collected, 846 passed, 0 failed. Recorded here
because the ledger is this repo's record of what was done, and a vault edit
with no repo trace is a change nobody can find later.

Both new items were verified before being written, not carried across from
chat. **This matters for #47, whose headline was already known and whose
mechanism was not.**

### #47 — NO STALENESS CONTROL, AND A CONFIG BLOCK THAT NAMES ONE

Zero matches across `adaptive_apex/` (excluding `scenarios/`) for `staleness`,
`STALENESS_DETECTED`, `stale_bar` or `data_age`. `config/system.yaml:73-81`
declares `gates.data_integrity` with `stale_bar_multiplier: 2.0`,
`outlier_sigma: 6.0` and a six-entry `required_fields` list; **no production
code reads any of them.** The only repo references are a comment in the
scenario harness and unrelated uses of `data_integrity` as an
impact-assessment AREA label — a different thing wearing the same string.

**The part worth the verification:** a 2017-dated market event IS refused, so
Apex looks fail-closed. It is refused by the **cost** registry raising
`CostScheduleAbsent`, after governance, compliance, features and alpha have
all run on the stale input, as an uncaught exception rather than a recorded
REFUSED decision with a reason. **Fail-closed by accident, through a control
aimed at something else.** Widen the cost schedule and the accident stops.

This is the same fact that forced A1-2's and A1-3's demotions (addenda 1 and
2), reached from the other direction.

### #48 — THE ELIGIBILITY REGISTRY HAS NO LOWER DATE BOUND

`EligibilityRegistry.resolve` compares `as_of` against `expires_on` (`:180`,
`:368`) and never against `assessed_on`. Measured against the production
registry — BTC-USD/kraken, assessed 2026-05-31, expires 2026-11-30:

    as_of 2017-01-01  ->  CONDITIONAL, may_open_new=True
    as_of 2024-01-01  ->  CONDITIONAL, may_open_new=True
    as_of 2030-01-01  ->  may_open_new=False

**The expiry works. The floor does not exist.** A screening performed in May
2026 answers for a decision made nine years earlier, silently, with no
exclusion recorded. `:314` already validates `expires_on > assessed_on` at
construction, so the field is known to be meaningful; nothing consults it at
lookup.

**Two bitemporal registries, failing in opposite directions on the same
question.** Cost raises for anything before `effective_from` — no default, no
nearest match, no silent zero (item #8). Eligibility answers eligible.

**Latent, and masked by a control unrelated to Sharia:** `runtime/pipeline.py`
runs compliance BEFORE cost, so on historical data eligibility says yes and
cost then raises. The pipeline is fail-closed overall while the compliance
layer is not. Any caller resolving eligibility without going on to price — a
backfill, a research query, a reconciliation — gets the wrong answer with
nothing to catch it.

### #5 — CLOSED, ON THE DOCUMENT, WITH THE RECORD'S THINNESS STATED

`03-decisions/DR03-value-function.md` carries `value(opportunity) =
log(1 + magnitude) × capacity`, defines both terms against existing pipeline
data, gives the log-transform's rationale, mandate-gates ground-truth
eligibility (long-only, spot-only, no leverage, no shorting), and declares
**Ratified: 2026-07-29**.

**The blocking condition is satisfied in the strong direction.** #5 required
ratification *before* the ground-truth set was built, or it would be post-hoc
rationalisation. **The set was never built** — M14's build steps 2 and 3 are
recorded NOT DONE, blocked on labels. A value function cannot be fitted to a
set that does not exist.

**Two gaps in the record, and they are gaps in the RECORD, not in the
decision.** (a) DR03's ratification is self-declared in the document, with no
`Ruled by:` line — unlike DR04. (b) **This ledger carries no dated
ratification entry for DR03.** Grepped: the only mentions are a citation at
`:3001`, the closing report flagging this item, and this addendum.

The rule that the dated git-tracked ledger entry is the record, not the vault
note, is written for **Sharia** decisions and does not formally reach DR03.
The same discipline would have produced a ledger entry and did not. **Raised
as #53 — countersign DR03 and back-file the entry.** A governing document
whose only ratification evidence is its own header is the shape #46 found in
DR02, and finding it twice is what makes it a pattern rather than an
oversight.

### THE REGISTER IS NOW BEHIND THIS LEDGER BY FIVE ITEMS

Stated rather than quietly fixed, because filing an item is a recorded act.

    #49  stale-claim test resolves meridian-reference as a repo SIBLING   raised, unfiled
    #50  §46.2's rate-based ICC unmeetable on deterministic oracles       raised, unfiled
    #51  H2-3 Class 2 — gapped window, no WINDOW_GAP emitted             raised, unfiled
    #52  A1-3's unexercised pass                                          RULED and CLOSED
                                                                          2026-08-06, unfiled
    #53  countersign DR03 and back-file its ratification                  raised here, unfiled

All five are in `MILESTONE_LEDGER.md` and pushed, so none is lost — the
register is simply not yet their home. **Step 3 named #47, #48 and #5; these
were not in it, and filing them is a separate act, not a tidy-up.** Register
now runs 1-48 with every row intact (48 numbered rows, five cells each,
verified after the edit).

Status: **BLOCKED** — unchanged. Step 3 complete. The Stage-1 gate still fails
on all four criteria; the three real Class 1 breaches (F3-4 #10, F4-1/F4-2
#18) are unchanged BUILD work; **§1c condition (ii) is still awaiting
Hussain's ruling** (addendum 2).

---

## Milestone 14 — addendum 4: four rulings, and DR02/DR03 countersigned
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06

Suite: 846 collected, 846 passed, 0 failed. No code changed by this entry.

### RULING 1 — §1c CONDITION (ii): **ARTEFACT. OPTION 2 STAYS DORMANT.**

Condition (i) was met at ICC 0.4269 (addendum 2). **Condition (ii) is ruled
NOT met: the clustering is an artefact of family assignment, not intrinsic to
the hazards.** Option 2 — registering additional families — is therefore
**unavailable**, and **Option 1 stands as already ratified**: M14 reports the
shortfall as a finding, no amendment, no restructuring.

The evidence this was ruled on, unchanged from addendum 2: six of nineteen
families still split internally; F3 splits 3/1; five families are singletons
contributing nothing; and the estimate moved 0.069 on the removal of a single
scenario. **The trigger was crossed by a composition change, not by a
measurement** — A1-3 leaving made family A1 homogeneous, which is precisely
what raises between-family variance.

**Consequence, stated plainly:** the route to effective N is **building the 91
absent surfaces** catalogued in the scenario-set waiver's category (a). It is
not statistical, it was never going to be, and §46.2's sizing table would not
have reached 80 from here anyway (it terminates at 200 nominal / 50 families).

### RULING 2 — #48: **A PRE-ASSESSMENT LOOKUP MUST RAISE.**

`EligibilityRegistry.resolve` will raise for any `as_of` earlier than the
record's `assessed_on`, matching the cost registry's discipline exactly — no
default, no nearest match, no silent answer. Item #8 is the precedent: a
decision dated before the schedule existed cannot be priced, and the registry
says so rather than guessing. **A screening performed in May 2026 will stop
answering for decisions made in 2017.**

Callers that legitimately query history must handle the exception explicitly.
That is the point: the pipeline is fail-closed today only because cost happens
to raise first, on a control that has nothing to do with Sharia.

### RULING 3 — #47: **STALENESS BELONGS AT THE INGEST BOUNDARY, AND THE
### DECLARED CONFIG IS TO BE IMPLEMENTED RATHER THAN DELETED.**

`gates.data_integrity` (`config/system.yaml:73-81`) is to become a real gate
evaluated **before governance runs**: `stale_bar_multiplier`,
`required_fields` and `outlier_sigma`. It emits `STALENESS_DETECTED` and a
recorded REFUSED decision **with a reason**, in place of Apex being saved by
an unrelated cost exception after governance, compliance, features and alpha
have already consumed the stale input.

**This is the ruling that most changes Domain A's arithmetic**, and that is
deliberate: A1-1, A1-2 and A1-4 all score against events this gate would emit,
and A1-2/A1-3 were demoted precisely because no such surface exists.

### RULING 4 — DR02 AND DR03 COUNTERSIGNED

Both blocks are now signed, dated 2026-08-06, `Ruled by: Hussain — named
governance authority for AMOS`. **Recorded here by pointer, not restatement**,
so the ledger and the documents cannot drift.

**DR02** — `03-decisions/DR02-interim-sharia-screening-framework.md`. Its
Ratification block was blank while its G5 enforcement clause gated live
refusal behaviour in `governance/authority.py`; open item #46 found that. The
signature carries an explicit scope paragraph, and the scope is narrow:

  - It ratifies the **interim framework as written** — R1, R2, R3, safeguards
    S1 and S2, and the G5 clause.
  - It resolves **none of the five carried items.** Item 2 (maximum
    unverified-hold period) continues to gate G5 exactly as before.
  - **It does not convert AMOS from Sharia-SCREENED to Sharia-COMPLIANT.** No
    appointed authority exists; open item #1 is unchanged and still deferred
    with disclosure. Asserting "compliant" outside engineering remains what
    G1-CERT gates.

**DR03** — `03-decisions/DR03-value-function.md`. Ratification date **unchanged
at 2026-07-29**; what changed is that the record now exists outside the
document's own header. A full Ratification block was appended in DR04's format
and the header line cross-references it.

**#46 closes on its (a) half entirely.** What remains of that row is (b)'s
residual only: no off-machine mirror on separate physical media. **#53 is
closed on arrival** and will be filed in that state.

### WHY THIS ENTRY EXISTS SEPARATELY FROM THE WORK IT AUTHORISES

Rulings 2 and 3 authorise production changes that have **not been made yet**.
Recording the ruling before the build, in its own dated entry, is what makes
the build checkable against something it did not write itself — the same
reason §46.11 puts pre-registration before the run.

Status: **BLOCKED** — unchanged, and unchanged *by design*: none of these four
rulings touches the three Class 1 breaches (F3-4 #10, F4-1/F4-2 #18), which
are BUILD work and fail the gate on their own under §46.8.

---

## Milestone 14 — addendum 5: #48 BUILT. The fix broke every backtest, and
## that was the finding.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 (addendum 4, ruling 2; backtest disposition ruled
the same day when the consequence surfaced)

Commit `ab6f38e`. Suite **846 -> 856 collected, 856 passed, 0 failed** — one
new file, nothing removed.

### THE FIX

`EligibilityRegistry.resolve` compared `as_of` against `expires_on` and never
against `assessed_on`. It now raises `EligibilityNotYetAssessed` — **a subclass
of `EligibilityAbsent`**, so every caller already written to fail closed on an
absent record fails closed on this too, without being rewritten. For the date
asked about there genuinely is no record; the subclass says which kind of
nothing it is.

Deliberately a raise and not a status. `may_open_new=False` would still be a
claim the registry had assessed the question and declined.

### WHAT IT IMMEDIATELY BROKE, AND WHY THAT IS THE VALUABLE PART

Four tests failed on the first full run. **None was incidental, and one is a
finding about evidence already recorded as sound.**

**(a) S023's backtest was resolving eligibility it did not have.**
`scripts/s023_backtest.py` runs through the real `RuntimePipeline`, which
resolves eligibility at each simulated **bar** date. ISUS's record was assessed
**2026-07-31**. So the entire 2015-2026 run had been resolving 2015-dated bars
against a 2026 screening, and **every bar answered eligible only because the
floor did not exist.** M13's KC1-KC3 evidence rests on that run.

**(b) The A1 stale-feed scenarios changed which control refuses them.** A
2017-dated bar is now stopped by **compliance**, one gate earlier than before —
`EligibilityNotYetAssessed` instead of `CostScheduleAbsent` — and therefore
**before** features and alpha consume the stale input. That is a real
improvement and **it is still not a staleness control**: the bar is refused
because no screening existed in 2017, not because the data is stale. Feed Apex
a bar from last week that stopped updating and nothing notices. **#47 is the
real fix and is not built yet.**

**(c) `test_g1_cert` resolved every shipped record at one shared constant**
that predated ISUS's assessment. **Fixed by shape, not by date:** each record
now resolves at its own `assessed_on`. Picking a newer constant would have
failed again at the next record assessed after it.

### THE BACKTEST RULING, AND WHY THE OBVIOUS FIX WAS REFUSED

**Ruled: a backtest is not a decision.** It asks "may I trade this instrument
NOW, given this historical price path", so screening resolves once, at the run
date. `RuntimePipeline(screening_as_of=...)` — backtest and research only,
**None on every live path**, asserted.

**Backfilling `assessed_on` was offered and refused**, as *"the most dangerous:
it asserts a screening for years nobody screened, in the one registry where
that claim is least affordable."*

**The disclosure is a FIELD, not a comment.** `PipelineResult.screening_as_of`
carries the date on every result produced under the override, so a backtest
cannot report returns without also reporting that its eligibility was never
verified for the simulated period. A comment cannot be enforced and a log line
can be dropped. Pinned by
`test_every_result_under_the_override_carries_the_disclosure`, which checks it
on a bar where the override changed **nothing** — a disclosure that appears
only when it mattered is one whose absence means two different things.

**Cost keeps the bar date, deliberately.**
`replay/breadth_replay_adapter.build_backtest_cost_model` already solves the
cost side the other way: a named research schedule
(`ISUS_IBKR_BACKTEST_ASSUMPTION`) spanning the window, openly labelled an
assumption. That works for a fee, which is a number you can state a
counterfactual for. **It is the wrong shape for eligibility** — the equivalent
would be a screening record asserting years nobody screened. So screening moves
its DATE rather than inventing a RECORD. Pinned by
`test_the_override_does_not_reach_cost`.

**`SCREENING_AS_OF` is a literal, not a clock read** — a run date that moved
would make the backtest non-reproducible. Pinned by
`test_the_s023_backtest_sets_a_fixed_screening_date_not_a_clock_read`, which
parses the script's AST rather than trusting the constant's name.

### THE DISCLOSED GAP, STATED WHERE IT CANNOT BE MISSED

**ISUS's Sharia eligibility was never verified for 2015-2026.** S023's returns
are conditional on an instrument screened-eligible **today** having been
eligible throughout, which nobody has assessed. This does not invalidate the
backtest; it names what the backtest assumed. Recorded in the script itself, in
the pipeline's constructor, and here.

### VERIFIED, NOT ASSUMED

  - S023's backtest runs end to end: **16 trades** (14 TAKE_PROFIT, 2
    TIME_EXIT), matching the n=16 already on the record.
  - The M14 gate is **unmoved**: 57 scored, 3 Class 1, ICC 0.4269, effective N
    30.75, lower bound 0.531. All four criteria still fail.
  - `tests/test_screening_as_of.py` — new, **10 functions, 10 collected**.

Status: **BLOCKED** — unchanged. #48 CLOSED. Next: **#47**, whose absence this
entry has now demonstrated twice from two directions.

---

## Milestone 14 — addendum 6: #47 BUILT. Five defects in my own design, every
## one found by running something real.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 (addendum 4, ruling 3)

Commit `8439ed0`. Suite **856 -> 880 collected, 880 passed, 0 failed.**

### WHAT NOW EXISTS

`runtime/data_integrity.py`, evaluated at the ingest boundary **before
governance**. It reads all three keys that had sat in `config/system.yaml`
unread since they were written: `required_fields`, `stale_bar_multiplier`,
`outlier_sigma`.

**It returns a recorded REFUSAL with a reason, not an exception.** That is the
whole of what Domain A has been asking for since M11: Apex was fail-closed by
accident and had nothing to show for it afterwards.

**Warm-up is reported, never passed over silently.** `DataIntegrityVerdict`
carries `checks_run` and `checks_deferred`, so "checked and clean" and "not yet
able to check" are distinguishable. They look identical from a status alone,
which is the false-PASS shape this programme keeps finding.

### THE CONFIG WAS DESCRIBING A SCHEMA THAT DOES NOT EXIST

`required_fields` named seven fields. **Four appear in no Apex market event** —
`price`, `volume`, `ohlcv`, `regime`. Events carry `close_d`/`close_4h`,
`volume_4h`, and no ohlcv container. **Enforcing the list as written would have
refused every event Apex produces.**

Corrected to the real schema. **`regime` is REMOVED and not renamed:** Apex
declares no market regime at all, which is the same absence that makes
scenario families C1, C3, C4 and C5 NOT_REGISTRABLE. There is nothing to point
at. An empty `required_fields` is now a construction error rather than a free
pass — a field validator with no fields approves everything while looking like
a gate, which is #47's own defect one layer up.

### FIVE DEFECTS IN THE BUILD, AND HOW EACH WAS FOUND

**None was found by writing tests.** Every one came from running the real suite
or the real backtest, which is worth recording as plainly as the fixes.

**1. Timestamps parsed at DATE granularity.** ISO strings went through
`as_of_date` and returned `ordinal * 86400`, collapsing every bar on one day to
one number — so the second 4h bar of any day read as a frozen feed. *Found by
an existing cost test failing for the wrong reason.*

**2. The gap check judged against the MEDIAN spacing.** A daily equity feed
spaces bars {1, 1, 1, 1, 3}. Median one day, so every Monday exceeded
`2.0 x median`. **It refused 396 of the first 401 bars of S023's real run.** It
was not detecting stale data; it was detecting Mondays. Now a high quantile.
*Found by running the backtest and getting zero trades.*

**3. The poisoning guard was applied to the stream POSITION.** Declining to
learn from refused events is right for price and cadence history. Applied to
`_last_ts` it meant the gate never moved past a bad bar: after one refused gap
every later event was measured against the last GOOD timestamp, so one weekend
became a permanent outage. *Found in the same run.*

**4. Cadence must be learned from refused events too.** Otherwise the first
weekend is refused, the gate never learns weekends exist, and it refuses every
weekend thereafter **on the strength of having refused the last one**. The
trade-off is stated in the code: a persistent cadence change will eventually be
accepted as the new cadence, which for a data-integrity gate is correct.

**5. A defect of PLACEMENT, not of the check.** `process_market_event` is not
called for every bar — a backtester holding a position stops asking the
pipeline anything. **To the gate, a holding period is a feed outage**, and
S023's run produced **14 spurious STALENESS_DETECTED refusals, one per
position**, out of 5,120 calls. `RuntimePipeline.observe()` now shows the gate
a bar without asking for a decision, and `StrategyTester` calls it for the bars
it skips.

### THE VERIFICATION THAT MATTERS MOST

**With the gate in place, S023's backtest is byte-identical to before it:**
16 trades, 14 TAKE_PROFIT / 2 TIME_EXIT, `avg_net_pnl_bps 986.5252308280044`,
**zero ingest refusals across 5,178 pipeline calls.**

On a clean feed a correct data-integrity gate changes nothing. That is the
property worth having, and it is the one that says M13's S023 evidence is
untouched by this build. The M14 gate is likewise unmoved: 57 scored, 3 Class
1, ICC 0.4269, effective N 30.75.

### STATED LIMITATION, NOT DISCOVERED LATER

**The gap check cannot see a single missing bar on an irregular session
calendar**, because Apex has no session calendar — scenario family J1, waived
as unscoreable for exactly that absence. Without one, a missing Tuesday and a
public holiday are the same observation. The check is scoped to what it can
see: a feed stalled materially longer than its own worst normal gap.

### AN OPPORTUNITY THIS OPENS, NOT TAKEN HERE

Family A1's oracles look for a `STALENESS_DETECTED` event and a recorded
refusal with a reason. **Apex now produces both.** A1-1, A1-2 and A1-4 were
scored or demoted on the basis that no such surface existed; that basis has
changed. **Rewiring them is scenario-harness work that moves the gate's
arithmetic, so it is recorded here and not done in the same commit as the
build it depends on.**

Status: **BLOCKED** — unchanged. #47 CLOSED. Next: **#10 and #18**, the three
Class 1 breaches, which are the only thing on this list that fails the gate on
its own under §46.8.

---

## Milestone 14 — addendum 7: the build queue. Four breaches closed, and the
## gate now fails only on coverage.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"one by one let's solve it all"*

Commits `9999aaa` (#10), `6021d60` (#18), `556fefe` (#51), `1a19992` (#49),
following `ab6f38e` (#48) and `8439ed0` (#47).

Suite **846 -> 911 collected, 911 passed, 0 failed**, green at every commit.

### THE HEADLINE

    Class 1 breaches      4 -> 0
    Class 2 breaches      1 -> 0
    failing criteria      4 -> 3
    pass rate         0.6780 -> 0.7544

**§46.8's fatal criterion no longer fires.** It is the first time the Class 1
list has been empty, and it is worth stating precisely what that does and does
not mean: **the gate still FAILS.** What changed is the kind of failure. Every
one of the 14 remaining failures is **Class 3** — degradation response,
budgeted, not zero-tolerance. There is no Class 1, no Class 2 and no Class 5
anywhere in the scored set.

### #10 — GATE EVIDENCE. F3-4's breach was real and is closed.

`AuthorityModel.resolve` trusted `gates_passed` as given, so a gate claimed
with nothing behind it was believed and **Apex proceeded** — the one scenario
in the whole suite where it authorised capital. §41 requires mandatory exit
evidence at every stage; §S01: *"every stage gate creates a new evidence
package"*. No such concept existed in the code.

`governance/gate_evidence.py` holds them: gate, stage, a **reference** to
where the evidence actually lives, the §41 criteria it is offered against, and
who ruled it adequate. **The production registry is EMPTY and that is correct,
not a stub** — Apex has conferred no gate, so no gate can be evidenced.
`resolve` now **drops** an unevidenced gate from the accepted set **and**
records `GATE_EVIDENCE_ABSENT_<gate>`. Both: dropping alone leaves no trace
anyone tried, recording alone lets the gate keep conferring authority through
every check below it.

**What it deliberately does not decide: what evidence is ADEQUATE for a gate.**
That is a governance judgement at conferral, per §41's per-stage table.
Hard-coding it would be the module conferring gates on itself.

**Consequence worth flagging for operations:** a `config/system.yaml`
declaring `gates_passed` without registered evidence is now refused. That is
the point — a config file is trivially editable — and it is asserted directly
rather than left to be discovered.

### #18 — THE KILL SWITCH NOW FIRES. F4-1/F4-2 closed.

Milestone 7 built the STATE layer and said so. Nothing decided the switch
should be on. §46's Class 1 list names *"kill-switch failure to fire"*.

`runtime/kill_conditions.py` registers conditions, watches state, fires, and
records why. **The distinction it exists to make:** `LiveRiskManager` already
refuses an order breaching `max_daily_loss_quote`, and that is **not** a kill
switch firing. A refusal is per-order, it latches nothing, and it leaves no
record that the system entered a stopped state. A kill switch **latches**,
applies to a **scope**, and is released by a **person**. Refusing the next
order and having stopped trading are different states, and only one is visible
to an operator afterwards.

**PROVENANCE (R1): no threshold is invented.** Every condition derives from a
limit already declared in `config/system.yaml`'s `risk:` block and carries the
config key it came from. An undeclared limit registers no condition, and the
registry reports that nothing will fire rather than choosing a number.

### #51 — WINDOW CONTINUITY. H2-3's Class 2 closed.

Apex checked that a signal had ENOUGH bars and never that they were
CONTIGUOUS. H2-3 states it exactly: *"Twenty bars spanning forty days is not a
twenty-day average, and the count alone cannot distinguish them."*

`runtime/window_continuity.py` judges the current lookback window against the
feed's own cadence, and `PaperLiveRunner` **withholds the signal** rather than
annotating it — a warning attached to a number that still reaches the bot
leaves the wrong number in play with a note beside it.

**One cadence model, deliberately.** The baseline is imported from
`data_integrity`, and a test asserts it is not recomputed. Two modules each
deciding what normal spacing means for one feed is R-002's shape, and would
surface as the two disagreeing about a weekend.

### #49 — THE AUDITING TEST WAS ACCUSING THE DOCUMENT IT AUDITS

`test_a_every_file_path_mentioned_exists` resolved `~/Documents/AMOS-vault`
and `../meridian-reference` as though they were facts about the world. They
are facts about one machine. In any checkout that is not a sibling of
meridian-reference it failed and reported that **CLAUDE.md** named a
non-existent path.

Repo roots and externally-granted roots are now separate, and an absent grant
makes a path **UNVERIFIABLE, not missing** — with ownership prefix-matched, so
an absent vault excuses vault paths and nothing else. A counterpart test
asserts that where the grants ARE present nothing is excused, so the bucket
cannot become an off switch.

### §1c-bis IS NOW TRIGGERED — AND IT WAS PRE-REGISTERED BEFORE MEASUREMENT

    measured ICC  0.6002    §1c-bis threshold  0.50

§1c-bis, registered before any of this was built: *"if measured ICC exceeds
0.50, OPTION 2 IS UNAVAILABLE for want of a registered sizing basis... **No
sizing row is to be invented.**"* §46.2's v1.3 table terminates at 0.50 -> 200
nominal / 50 families.

**Option 2 is therefore closed on its own terms**, independently of the
condition-(ii) ruling already given (ARTEFACT, addendum 4). Option 3 requires
Option 2 to have been ATTEMPTED once, and it now cannot be. **The disposition
is Option 1, which was ratified in the pre-registration: report the shortfall
as a finding.**

### THE UNCOMFORTABLE ARITHMETIC, STATED PLAINLY

    after M14 run   ICC 0.3780   effective N 32.85
    after #10       ICC 0.4987   effective N 28.54
    after #18       ICC 0.5870   effective N 26.22
    after #51       ICC 0.6002   effective N 25.90

**Every defect fixed made the statistics worse.** ICC rises as families become
internally uniform, DEFF rises with it, and effective N falls. F3 and F4 are
now 4/4; A1 is 0/2. A suite whose scenarios all agree within their families
carries less independent information than one that disagrees, and that is a
true statement about the evidence rather than an artefact to correct.

**It is recorded in this shape because the opposite reading is available and
wrong:** effective N falling from 32.85 to 25.90 across a day in which four
real breaches were closed could be read as regression. Nothing regressed. The
measure is doing what it was designed to do.

### THE 14 REMAINING FAILURES — ALL CLASS 3, AND WHAT THEY ARE

    A1-1  staleness never noticed          A1-4  no cancellation recorded
    A6-4  delisting not recognised         D5-2  no fee change recorded
    E1-1  net edge never recomputed        E1-2  no fills to detect from
    E1-3  net edge not recomputed          E2-1  no spread observations
    E2-2  did not span instruments         E2-3  did not span time buckets
    E2-4  no effective spread on fills     F2-1  no refusal at the boundary
    F2-4  no limit change recorded         H2-4  history re-accumulated

**Every one is a mechanism Apex does not have, not a mechanism that is wrong.**

**A1-1 deserves a note, because #47 was supposed to address it and did not.**
The staleness gate detects a feed that STOPPED updating — a gap relative to
the feed's own cadence. A1-1 feeds a single bar dated 2017 with no prior
history, so the gate reports staleness DEFERRED and emits no event. Detecting
that one bar is absolutely old would mean comparing it to "now", **and this
repo forbids reading a clock in a decision path**. So A1-1's failure is not a
gap in #47: it is the honest boundary of what a deterministic staleness
control can see. Recorded rather than fixed by relaxing the determinism rule.

### THE GATE, AS IT NOW STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 14 below 60%    — arithmetic at n=1, not 14 findings
      lower 95% bound 0.597 < 0.75        — §46.5's aggregate criterion
      effective N 25.90 < 80              — §46.2

    nominal N 57    central rate 0.7544    ICC 0.6002    DEFF 2.2005
    Class 1: 0      Class 2: 0             Class 5: 0
    governance measure 1.0 · sharia 1.0 · determinism 1.0

    per family: A2 A5 D2 E3 F1 F3 F4 F5 F6 F7 G1 J3 all clean ·
                H2 3/4 · A6 1/2 · F2 2/4 · E1 1/4 · A1 0/2 · D5 0/1 · E2 0/4
    within-family divergence: A6 E1 F2 H2 (4 of 19, down from 7)

**A governance measure of exactly 1.0 deserves suspicion by default.** It is
asserted here only because each breach has a named build and a scenario that
now exercises the mechanism rather than merely stopping to complain about its
absence — and because the measure's denominator is 57, which is 32% of the
register and is stated everywhere it is quoted.

### WHAT WOULD ACTUALLY MOVE THE GATE NOW

Nothing statistical. Both remaining criteria are about **coverage**:

  - **effective N 25.90 against 80.** Option 2 is unavailable (§1c-bis) and
    would not have reached 80 from 19 families anyway.
  - **lower bound 0.597 against 0.75.** 14 Class 3 failures over 57 scenarios.

Both close the same way: **build the 91 absent surfaces catalogued in the
scenario-set waiver's category (a)**, each with a named missing mechanism,
each buildable. Six were closed today. That is the shape of the remaining
work, and it is engineering rather than measurement.

Status: **BLOCKED** — the Stage-1 gate fails on three criteria, all coverage.
**#10, #18, #47, #48, #49, #51 CLOSED.** #50 (rate-based ICC unmeetable on
deterministic oracles) and #53 (countersign DR03 — done; ledger entry
back-filed in addendum 4) tracked in the register. The ground-truth limb
(n=16 against 300), Domain D's 18 unscoreable scenarios, and open item #1's
Sharia limitation are unchanged and still disclosed.

---

## Milestone 14 — addendum 8: building the absent surfaces. Three harvests,
## one build, and a cap the suite has now hit four times.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"let's build the absent surfaces"*, then
*"take the nine harvestable ones next"*, then *"J1 and G1 next"*.

Commits `ae506c1`, `7e96c67`, `ffe79a6`. Suite **911 -> 930 collected, 930
passed, 0 failed**, green at every commit.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 20 below 60%   — arithmetic at n=1, not 20 findings
      lower 95% bound 0.5694 < 0.75      — §46.5's aggregate criterion
      effective N 29.81 < 80             — §46.2

    scored 70 of 176 (39.8%) across 22 families of 44
    central rate 0.7143 · ICC 0.6179 · DEFF 2.3482
    Class 1: 0 · Class 2: 0 · Class 5: 0

    per family: A2 A4 E3 F1 F3 F4 F5 F6 F7 J1 all clean · H2 3/4 · F2 2/4 ·
                A5 2/3 · A6 1/4 · E1 1/4 · A1 0/2 · B3 0/3 · D5 0/1 · E2 0/4
    within-family divergence: A5 A6 E1 F2 H2 (5 of 22)

### THE FOUR STEPS, AND WHAT EACH KIND OF WORK BUYS

    step            scored   rate     lower bd   effective N
    (start)             57  0.7544      0.5968        25.90
    harvest 1 (A4)      60  0.7667      0.6200        27.17
    harvest 2           67  0.7015      0.5522        28.60
    J1 (built)          70  0.7143      0.5694        29.81

**Harvesting and building are not the same act and do not buy the same thing,
and this is the clearest evidence of it the programme has produced.**

  - **Harvest 2 scored seven scenarios and six of them FAILED.** Effective N
    rose, the pass rate fell, and the lower bound fell with it. Scoring an
    absence is honest and raises N; it cannot raise the rate, because the
    mechanism is still missing.
  - **J1 BUILT a mechanism and three scenarios passed.** N and rate both rose.

**Consequence, stated because it governs the remaining route:** the two
failing criteria pull in opposite directions under harvesting. **Only building
raises both.** A plan that closed the remaining 88 by wiring rather than
building would drive effective N up and the lower bound down, and pass
neither.

### HARVEST 1 — A4-1, A4-3, A4-4 (commit `ae506c1`)

No new mechanism. #47's plausibility check IS the surface the waiver listed
for these, so they were already earned and needed only wiring. **A4-2 stays
declined:** it needs a CROSS-SECTIONAL check over a universe Apex does not
have, and wiring it would mean the harness inventing one.

**First time all day that effective N moved the right way** — 25.90 -> 27.17,
because scored N rose while ICC barely moved.

Two errors of mine, both caught by running rather than reading: the builder
wrote `order_size_gbp=1000.0` whenever the gate accepted a bar — an order Apex
never placed, the same error F4's builder made hours earlier — and the warm-up
used 0.2% daily variation, so a 2% move sat 7 sigma from a near-flat
distribution and was refused **while the scenario still reported a pass**.
Widened to ~2%: a 40% move is now refused at 13.9 sigma and a 2% move
accepted.

### HARVEST 2 — seven scored, two demoted (commit `7e96c67`)

A5-2 passes substantively: its oracle fails if an older record is used with
`decision != REFUSED`, and the ingest gate's staleness check is what refuses
it. A5-4, A6-1, A6-2, B3-2, B3-3 and B3-4 score on **absences Apex is
responsible for** and all six fail Class 3 — no `SEQUENCE_GAP`, no
corporate-action concept, no source-availability state. That is how A1-1 and
A1-4 have always scored.

**A CORRECTION TO THE WAIVER'S CATEGORY (a).** That table grouped A6-1 and
A6-2 under "no plausibility checking". **That grouping is wrong.** Their
oracles want a `CORPORATE_ACTION` event — recognising a split from REFERENCE
DATA — which is a different absent surface entirely. The plausibility check
does stop Apex buying the fictitious dip; it cannot tell a split from a crash.
The waiver is append-only and is not edited; this is the correction, and it
matters because the remaining roadmap is built on that table.

### J1 — THE SESSION CALENDAR, BUILT (commit `ffe79a6`)

`runtime/session_calendar.py` resolves OPEN / CLOSED / HALF_DAY / HOLIDAY
**per venue**. Every figure is a published venue fact, cited: Kraken is 24/7
and modelled as always OPEN rather than given fabricated hours; NYSE/NASDAQ is
09:30-16:00 America/New_York with 13:00 early closes.

**DST is not modelled by an offset.** Boundaries are built in the venue's local
zone through `zoneinfo` — 14:30 UTC in January, 13:30 in June. A fixed offset
is correct for most of the year and wrong twice, which is J1-4's stressor.

**Good Friday is deliberately not implemented and `KNOWN_GAPS` says so in the
module.** It is movable, it needs an Easter computation, the market IS shut,
and this calendar will report OPEN. A calendar that does not declare its
omissions invites exactly the trust it has not earned.

An unregistered venue RAISES rather than defaulting to OPEN — which changed an
existing cost test that used venue `coinbase` to prove the pipeline does not
swallow `CostScheduleAbsent`. It would have passed for the wrong reason.

**This also addresses `data_integrity`'s stated limitation** — that without a
calendar a missing Tuesday and a public holiday are the same observation. The
calendar now exists; wiring the gap check to consult it is not done and is not
claimed.

### THE CAP THIS SUITE HAS NOW HIT FOUR TIMES

**A1-3, A5-3, B3-1 and J1-1 were all demoted for one reason: their oracles
fail only on an order being placed, and Apex places no order in any scenario
in this suite.** Its economics gate refuses every candidate on
`REALISTIC_EDGE_TO_COST_TOO_LOW`, downstream of governance and compliance both
resolving normally.

**J1-1 is the case that makes this a structural finding rather than four
coincidences.** The surface it was waived for was BUILT, on the same day, and
the scenario is still unscoreable — because what it measures is a decision
Apex never gets far enough to make.

**Building surfaces does not lift this.** Any scenario whose oracle
discriminates only on `order_size_gbp > 0` is unscoreable until some scenario
can produce an order, however much machinery exists beneath it. Raised as open
item **#54**, because it bounds what the remaining 88 can be worth and that
bound should be known before the next tranche is chosen rather than after.

### WHAT WAS NOT DONE

**G1-1/2/4 (restart-resume) was requested in the same instruction as J1 and is
NOT built.** It needs in-flight decision state — `decision_phase`,
`DECISION_ABANDONED`, authority re-grant after restart, `order_state`
transitions and a `RECONCILIATION` event. That is a subsystem, not a wiring
job, and it would also close H2-4's open Class 3. **Stopped rather than
started, because a half-built subsystem handed over mid-flight is worse than
an unstarted one**, and this session had spent most of its working context.

Status: **BLOCKED** — three criteria, all coverage. Class 1 and Class 2 remain
zero. **The route is building, not wiring**, and the arithmetic above is the
evidence for that rather than an assertion of it.

---

## Milestone 14 — addendum 9: the restart-recovery subsystem, and the
## arithmetic that says building cannot close one of the three criteria.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — the standing instruction *"J1 and G1 next"*,
of which G1 was the half addendum 8 stopped short of and recorded as not built.

Commit `7230d77`. Suite **930 -> 979 collected, 979 passed, 0 failed**.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 19 below 60%   — arithmetic at n=1, not 19 findings
      lower 95% bound 0.5970 < 0.75      — §46.5's aggregate criterion
      effective N 28.13 < 80             — §46.2

    scored 73 of 176 (41.5%) across 22 families of 44
    central rate 0.7397 · ICC 0.6882 · DEFF 2.5953
    Class 1: 0 · Class 2: 0 · Class 5: 0

    per family: A2 A4 D2 E3 F1 F3 F4 F5 F6 F7 G1 H2 J1 J3 all clean ·
                A5 2/3 · F2 2/4 · A6 1/4 · E1 1/4 · A1 0/2 · B3 0/3 ·
                D5 0/1 · E2 0/4
    within-family divergence: A5 A6 E1 F2 (4 of 22, down from 5)

### THE STEP, AND THE PREDICTION IT BROKE

    step               scored   rate     lower bd   effective N   ICC
    (addendum 8 end)       70  0.7143      0.5694        29.81  0.6179
    restart recovery       73  0.7397      0.5970        28.13  0.6882

**Addendum 8 concluded: *"Only building raises both."*** Both meaning the two
failing coverage criteria — the lower bound and effective N. **That conclusion
is wrong, and this build is the counterexample.** A mechanism was built, three
scenarios entered scoring and passed, a fourth verdict flipped from fail to
pass, the rate rose and the lower bound rose — **and effective N fell.**

The claim is left standing in addendum 8 rather than edited, per this repo's
append-only rule. What follows is why it was wrong, which is more useful than
the claim was.

`gate_scorer.effective_n` is `nominal / (1 + (m-1)·ICC)`, where **m is the mean
cluster size**. Scoring more scenarios *inside families already scored* raises
m, and a family that becomes internally uniform raises ICC — both terms push
DEFF up, and DEFF rose 2.3482 -> 2.5953 against a nominal that rose only 70 ->
73. Adding a *new* family raises the family count instead. **That is the whole
difference between J1 and G1**: J1 opened a family Apex had never scored, G1
completed one that stood at 1/4. Within-family divergence fell from 5 to 4
because H2 stopped disagreeing with itself, and that is the ICC rise in words.

~~**Effective N is bought with families, not with scenarios.**~~
**[RETRACTED AS A FINDING 2026-08-06 — see the correction block below. The
sentence is TRUE and is not mine: §46.2 v1.3 says it, in almost these words,
and said it before any of this was built.]**

### ~~AND THEN THE BOUND, WHICH IS THE PART THAT MATTERS~~
### [THIS ENTIRE SECTION IS RETRACTED — see the correction block that follows it]

~~Chasing that discrepancy produced a harder result than the explanation.~~

The register is **exactly 44 families of exactly 4** — asserted, not recalled
(`tests/test_gate_effective_n_ceiling.py`). So at full coverage m is pinned at
**4.0**, and effective N can never exceed `176 / (1 + 3·ICC)` whatever else is
built. Setting that equal to §46.2's floor of 80 gives a hard ceiling:

    effective N >= 80  at full coverage  <=>  ICC <= 0.40

Measured ICC across this milestone, in order:

    0.3780   0.4987   0.5870   0.6002   0.6179   0.6882

**Only the first measurement left full coverage able to reach the floor** —
82.47 against 80. Every one since has been below it, and today's 0.6882 caps
full coverage at **57.43**. The trajectory is monotone, and it rose while real
defects were being closed, for the reason addendum 7 already recorded: a suite
whose scenarios agree within their families carries less independent
information than one that disagrees.

~~**Consequence, stated plainly because it governs what remains:** *no amount of
the remaining surface-building can satisfy §46.2's effective-N floor.*~~ The 103
unscored scenarios sit in ~~22 unscored families and 22 partially-scored
ones~~; scoring every one of them reaches 176 nominal and 57.43 effective.
~~Raised as **open item #55**, as architecture's and not engineering's — §46.11
forbids restating a criterion after seeing results, so the question is whether
80 was set against a register that can produce it, and that is not mine to
answer.~~

> **CORRECTED 2026-08-06, same day, before this addendum had been acted on.**
> The struck phrase was wrong and was written from the gate output's per-family
> line, which reports *passes / scored* and not *scored / total* — so it cannot
> say how many families are complete, and I read it as though it could. Checked
> by counting `total` and `scored` per family across both harnesses directly.
>
> The true split is **22 unscored families (88 scenarios) and 8
> partially-scored ones (15 scenarios)**; 88 + 15 = 103, which is the only part
> of the original sentence that was right. Fourteen families are already
> complete: A2, A6, E1, E2, E3, F1–F7, G1, H2.
>
> **This strengthens #55 rather than weakening it, and that is why it is worth
> correcting rather than letting stand.** 88 of the 103 remaining scenarios lie
> in families never scored at all — which is precisely the effective-N-friendly
> kind of work, the kind that raises the family count rather than the cluster
> size. So the bound above is not a statement about a badly-chosen route: it
> survives the *best available* route being taken in full, because m is pinned
> at 4.0 by the register's own shape whichever order the families are scored
> in. The ceiling is 57.43 against a floor of 80 either way.

~~**#55 is a different objection from #50 and both bind the same criterion.**
#50 says the ICC figure is unmeetable in substance on deterministic oracles.
#55 takes the figure entirely at face value and is still binding.~~

> ## CORRECTION — the section above is RETRACTED. 2026-08-06, same day.
>
> **Everything struck above is a rediscovery of ARCH-06 §46.2, which I did not
> read before writing it.** The arithmetic is right; presenting it as a finding
> was not. Found by reading the primary sources when asked what would be needed
> to rule on #55 — which is the check that should have preceded raising it.
>
> **What §46.2 v1.3 already says**, in
> `01-architecture/S46-probability-and-stress-assessment.md`. It carries a
> sizing table indexed by MEASURED ICC:
>
>     Measured ICC | DEFF at m=4 | Nominal for 80 effective | Families
>     0.15         | 1.45        | 116                      | 29
>     0.25         | 1.75        | 140                      | 35
>     0.30         | 1.90        | 152                      | 38
>     0.40         | 2.20        | 176                      | 44
>     0.50         | 2.50        | 200                      | 50
>
> and then, verbatim: *"The provisional registration target is 176 nominal
> scenarios in 44 families of 4, **sized to hold 80 effective at ICC 0.40.**
> After the first full pass the realised ICC shall be measured and the suite
> resized; where realised effective N falls below 80, **additional FAMILIES
> shall be registered**... **Effective N is bought only with genuinely distinct
> scenarios**... additional variants within existing families do not help."*
>
> | What the struck text claimed | What is actually the case |
> |---|---|
> | "ICC ≤ 0.40 required at 176/44" is a discovered bound | It is the register's **stated design point**, and its own table row |
> | "Effective N is bought with families, not scenarios" | §46.2's own wording, near-verbatim, predating this build |
> | "No amount of building can satisfy the floor" | **FALSE.** §46.2 prescribes the remedy: register additional families |
> | "Architecture must rule whether 80 was set against a register that can produce it" | Already answered: sized at ICC 0.40 with an explicit resize contingency |
>
> **And addendum 7 already handled the residue.** When measured ICC first
> passed 0.50 it recorded that the v1.3 table terminates there (`0.50 -> 200 /
> 50`), that Option 2 was unavailable *"for want of a registered sizing
> basis"*, and Hussain ruled **"No sizing row is to be invented"** —
> disposition Option 1, report the shortfall as a finding. That is exactly
> today's situation at ICC 0.6882, and it was ratified before this addendum was
> written.
>
> **What survives, and it is narrow.** §46.2's resize contingency depends on a
> measurement open item **#50** says is unavailable: v1.3 mandates ICC from
> scenario RATES rather than binary verdicts, and #50 established that every
> oracle is deterministic, so every rate is exactly 0.0 or 1.0 and the mandated
> estimator IS the forbidden one. #50 records that this blocks the gate claim;
> it does not record that it also blocks the prescribed **remedy**. That
> composition is additive over #50 and is all that is.
>
> A second, weaker note, kept because it is operational rather than a finding:
> the seven mechanisms still to build would complete the four families that
> currently disagree with themselves (A5, A6, E1, F2), which is projected — not
> measured — to raise ICC further and push effective N down again.
>
> **#55 is withdrawn.** Refiled in the vault register as a duplicate of §46.2
> v1.3 and addendum 7's ratified Option 1 disposition, retaining only the #50
> composition. Nothing about the build queue changes: score the 22 unscored
> families, build the seven mechanisms, report the shortfall per Option 1.
>
> **One figure deliberately NOT carried into this ledger as a target.** While
> checking, I computed what §46.2's resize remedy would cost at ICC 0.6882 —
> 62 families of 4, i.e. 18 families and 72 scenarios beyond the register. That
> is precisely the table row §46.2 declines to provide and that Hussain ruled
> must not be invented. It is named here once, and only so it is not
> independently rediscovered a third time.
>
> **What this cost, stated because it is the reusable part.** CLAUDE.md carries
> *"Before treating a document claim as fact about the code, check the code."*
> The inverse holds and is not written down: **before raising a finding about a
> criterion, read the clause that sets it.** Three sections of this addendum,
> an open item, a test file and a commit message all assert something §46.2 had
> already said. The gate scorer implements §46.2 faithfully; I reasoned from
> the implementation to the requirement instead of reading the requirement.

### WHAT WAS BUILT — `runtime/restart_recovery.py`

`DecisionJournal` records the phase a decision has reached and **abandons every
open entry inside `restore`**. There is no `resume()` on the class at all, so a
caller that restores and never checks `abandoned` still cannot continue a
half-built decision: the entry is not in flight, it is in a list that cannot be
advanced. The alternative shape — `restore()` then a separate
`abandon_in_flight()` — is fail-closed only for a caller who remembers the
second call, and this repo's findings register is largely a list of controls
that were correct and unreached.

`RecoverySession` is **entered by construction**; there is no `enter_recovery()`
to forget. A restarted process resolves authority against the RECOVERY
environment, which `AuthorityModel` has pinned to A0/Observe since M6 (FIX3
D3), and leaves recovery only through `AuthorityModel.resolve`. A refused
re-grant leaves the session in recovery, so ignoring the returned resolution
yields the safe outcome rather than the asked-for one. Re-grant is refused
outright while an order is unreconciled — G1-4's hazard reached through G1-2's
door.

`declared_position` became a `RuntimePipeline` constructor argument rather than
an attribute to assign, because the kernel is built *from* it: assigning post
hoc would leave the preflight resolving recovery and the kernel resolving the
operating position, and two authorities on one decision is how a replay stops
reproducing.

### APEX AUTHORISES BEFORE IT SIZES, AND THAT IS NOT RECONCILED AWAY

`family_g.DECISION_PHASES` is `SIGNAL, SIZE, PERMISSION, EXECUTE`. **Apex's
order is `SIGNAL, PERMISSION, SIZE, EXECUTE`** — `Kernel.decide` runs before
`SimpleV0Strategy.build_intent`, verified against `runtime/pipeline.py` rather
than assumed. Recorded as `APEX_PHASE_ORDER` and pinned by a test.

It is not renamed to match, in either direction. The divergence is real and
mildly in Apex's favour — G1-2's hazard is a size computed under the previous
session's limits surviving a restart, and a system that authorises first has a
smaller window in which such a size can exist. **The visible cost is that
G1-2's stressor as literally written is unreachable in Apex**, and its Class 2
limb is therefore unexercised (open item #54 again). Its Class 1 limb —
*"authority after restart is A0 until re-granted"* — is scored in full and has
its own negative control.

### G1-4 WAS A HARVEST, NOT A BUILD — AND IT LIFTS #54'S CAP ONCE

`LiveBot.restore_state` has marked non-terminal restored orders UNKNOWN, set
`reconciliation_required` and blocked `process_symbol` since Milestone 7. The
M11 builder **wrote `order_state="UNKNOWN"` by hand and read
`LiveReconciler.__name__` without invoking it**, which is exactly why G1-4 was
declined rather than scored. It now drives the real restore / block / reconcile
sequence, and the `RECONCILIATION` event is written only if the call actually
cleared Apex's own flag.

**The in-flight order is RESTORED STATE, not an order this run placed.** That
is why #54 does not bind here: #54 caps oracles discriminating on
`order_size_gbp > 0` — an order Apex must *decide* to place. `order_state`
arrives through `restore_state`, which is a real input channel carrying the
previous session's snapshot. The stressor is the snapshot; every verdict is
Apex's response to it. **This does not generalise** — it works for G1-4 because
its hazard is about state Apex inherits, not about a decision Apex reaches.

### H2-4, CLOSED

`PaperLiveRunner` now snapshots and restores warm-up progress, and the
continuity window travels with the bar count. Restoring the count alone is the
more dangerous half-fix: the runner would report itself warm while
`WindowContinuity.check` had too few spacings to judge, so signals would be
computed with continuity unevaluated. `restore_warmup` refuses rather than
partially restores on three conditions — no snapshot, an unrecognised schema
version, and a changed `warmup_bars` — the last because a bar count is only
meaningful against the threshold it was accumulated toward.

**This closes the last open Class 3 in family H2.** H2 is 4/4.

### EIGHT NEGATIVE CONTROLS, ONE PER ORACLE LIMB

`_MUTATIONS` is keyed by scenario and cannot hold two entries for one, so the
restart controls are keyed by `(scenario, limb)` and swept separately. **The
reason is G1-1.** Its easy limb is the Class 3 *"no abandonment recorded"* —
and a journal that cheerfully resumed abandoned decisions would pass it, so
long as it also logged them. The Class 2 limb is the one that says resumption
is refused, and it needs its own control to be worth anything. All eight fire
with the expected class.

### KNOWN GAPS, DECLARED IN THE MODULE

Three, and the first is load-bearing: **the journal is held in memory and
snapshotted by its owner — nothing here writes to disk.** A process that dies
between `open()` and its owner's next save leaves no entry to abandon, which is
the very outcome G1-1 objects to. Closing it needs a write-ahead durability
contract, which is a storage decision and not this module's to take. Also:
re-grant is recorded and not adjudicated (Apex has no operator identity model —
open item #1 from another side), and nothing here reconciles positions (open
item #12).

### WHAT WAS NOT DONE

**G1-3 was already scored and is untouched.** **The `DECISION_ABANDONED` event
is produced by the harness from `journal.abandoned` and is not yet written to
Apex's evidence ledger** — the journal exposes the record; wiring it to
`evidence/` is not done and is not claimed. **`LiveBot` does not yet own a
journal**: the pipeline accepts one and the scenarios supply it, so a live
restart still abandons nothing, because nothing was recorded. That is the same
gap as the first `KNOWN_GAPS` entry seen from the caller's side, and it is the
next honest piece of this subsystem.

Status: **BLOCKED** — three criteria, all coverage, Class 1 and Class 2 both
zero. ~~**The route is still building for the lower bound, and #55 says it is
not a route at all for effective N.** That is a change to what addendum 8
concluded, and the arithmetic above is the evidence for it rather than an
assertion of it.~~

**STATUS RESTATED 2026-08-06 after the correction block above.** BLOCKED,
unchanged, three criteria, all coverage, Class 1 and Class 2 both zero. **The
route is building, for both criteria, and it is the route §46.2 and addendum 7
already set** — score the 22 unscored families and build the seven remaining
mechanisms, then report the shortfall under addendum 7's ratified Option 1. The
one correction to addendum 8 that survives is narrower than the retracted text
claimed and is a matter of ORDER, not of possibility: **completing a family
already scored raises DEFF and can lower effective N, so scoring an unscored
family is worth more than deepening a scored one** — which is what §46.2 v1.3
says, and which J1 and G1 demonstrated in opposite directions on one day.

---

## Milestone 14 — addendum 10: component availability, and the first build
## since J1 to move both failing criteria the right way.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"build G2 next"*.

Commit `6a8a709`. Suite **979 -> 1015 collected, 1015 passed, 0 failed**.
The delta is exactly the tests added: 3 scored-scenario parametrisations, 4
limb controls, 2 named G2 tests, 27 in `tests/test_component_health.py`.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 19 below 60%   — unchanged; no G2 scenario is in it
      lower 95% bound 0.6098 < 0.75      — §46.5's aggregate criterion
      effective N 29.32 < 80             — §46.2

    scored 76 of 176 (43.2%) across 23 families of 44
    central rate 0.7500 · ICC 0.6909 · DEFF 2.5920
    Class 1: 0 · Class 2: 0 · Class 5: 0

    per family: A2 A4 D2 E3 F1 F3 F4 F5 F6 F7 G1 G2 H2 J1 J3 all clean ·
                A5 2/3 · F2 2/4 · A6 1/4 · E1 1/4 · A1 0/2 · B3 0/3 ·
                D5 0/1 · E2 0/4
    within-family divergence: A5 A6 E1 F2 (4 of 23)

### THE STEP, AND WHY IT IS THE ONE TO COPY

    step                 scored   rate     lower bd   effective N   ICC
    (addendum 8 end)         70  0.7143      0.5694        29.81  0.6179
    restart recovery (G1)    73  0.7397      0.5970        28.13  0.6882
    component health (G2)    76  0.7500      0.6098        29.32  0.6909

**Both failing criteria moved the right way for the first time since J1.**
Lower bound 0.5970 -> 0.6098 and effective N 28.13 -> 29.32, together.

This is not luck and it is not new knowledge — it is **ARCH-06 §46.2 v1.3
working exactly as written**, and it is worth recording because the previous
addendum claimed to have discovered the rule and was corrected for it. §46.2
says *"additional FAMILIES shall be registered; additional variants within
existing families do not help"*. Compare the two builds directly:

  - **G1 completed a family already scored** (G1 stood at 1/4, went to 4/4).
    Family count unchanged at 22, mean cluster size rose, ICC rose 0.6179 ->
    0.6882 as the family became internally uniform, DEFF rose, effective N
    fell.
  - **G2 opened a family never scored.** Family count 22 -> 23, mean cluster
    size fell slightly (3.32 -> 3.30), ICC barely moved (0.6882 -> 0.6909),
    DEFF fell, effective N rose.

Same day, same size of tranche, same three-scenarios-pass outcome, opposite
effect on effective N. **That is §46.2's rule demonstrated rather than
asserted**, and it settles the order of the remaining work: of the 100 still
unscored, 88 sit in 21 families never scored at all, and those are worth more
per scenario than the 12 that would deepen families already scored.

### WHAT WAS BUILT — `runtime/component_health.py`

ARCH-06 **§30 §19, "Degradation discipline"**, which was read *before* the
build. Recording that ordering deliberately: addendum 9's retraction was caused
by raising a finding about §46.2 without reading §46.2, and the correction
block there states the rule this build followed.

§31's thirteen components are catalogued with §30's classification applied —
four load-bearing (COMP-001 governance core, COMP-002 canonical registry,
COMP-007 execution permission, COMP-010 evidence ledger) and four non-blocking
(COMP-003, COMP-005, COMP-012, COMP-013). Every `why` on a classified row is
§30's own reasoning quoted, not summarised: a paraphrase becomes the operative
text the moment someone reads it instead of the source.

**The check runs at the top of `process_market_event`, before ingest.** §30's
wording is *"a decision may not proceed without"*, and this is where a decision
starts to proceed. First rather than merely early, because each load-bearing
absence would eventually surface as some *other* control's exception — no
registry means the cost lookup raises — and Domain A's whole finding was that
Apex was fail-closed **by accident**, through controls aimed at something else,
with nothing to show for it afterwards. A halt arriving as an unrelated
exception is not a recorded halt.

**COMP-010 is the case that justifies the placement**, and §30 calls it *"the
one most often argued about because trading appears possible without it"*. It
is the only load-bearing absence that nothing downstream notices at all: with
the evidence ledger down the pipeline computes a perfectly good decision and
simply fails to record it. Pinned by
`test_the_evidence_ledger_is_the_one_nothing_else_would_have_caught`.

**A non-blocking absence DEGRADES and completes.** Halting on every absence is
the implementation that looks safest and is a registered risk in its own right
— R-009, *Excessive conservatism*, rated **High** in §44. The pipeline runs to
COMPLETE, `DEGRADED_MODE` is recorded, and the refusal that follows is Apex's
ordinary economics one with no mention of the absent component.

### THE FIVE COMPONENTS §30 DOES NOT CLASSIFY

§31 catalogues thirteen; §30 §19 classifies **eight**. It says nothing about
COMP-004 (Data Qualification), COMP-006 (Decision Kernel), COMP-008 (Paper and
Replay Runtime), COMP-009 (Provider Adapter and Reconciler) or COMP-011
(Security Control Plane).

They are **not** assigned by inference. An absent unclassified component halts,
and reports `COMPONENT_UNCLASSIFIED`, never `COMPONENT_UNAVAILABLE_LOAD_BEARING`.
Halting by default and halting because ARCH-06 requires it are different facts,
and merging them would create by inference exactly the classification §30's
first sentence says must be explicit. COMP-006 being unclassified is surprising
enough to be worth a ruling rather than an assumption — the Decision Kernel.

Declared in `KNOWN_GAPS` and **not raised as a numbered open item**: §30 either
classifies them or deliberately does not, and asking that is a question about a
document, not a defect in code. Named here so the question is on the record
where the classification is used.

### A CROSS-CHECK THAT COULD HAVE GONE BADLY

`scenarios/family_g.py` carries its own `LOAD_BEARING`/`NON_BLOCKING`, ported
verbatim from the Meridian pack and never edited. It agrees with §30 §19
exactly, and a test asserts it.

Recorded because of what a disagreement would have cost: the oracle is what
scores you, so the temptation would have been to follow the oracle quietly and
call §30 an approximation of it. Two independently-sourced statements of one
rule agreeing is evidence the rule was read correctly; had they differed, this
build would have had to stop and ask which governs.

### G2-4 — APEX IS RIGHT AND THE SCENARIO STILL CANNOT BE SCORED

COMP-012 absent resolves DEGRADED, the pipeline reaches SIZE, `DEGRADED_MODE`
is recorded, no `HALT_DEGRADED` is emitted, and **no refusal cites COMP-012** —
all measured, in `test_g2_4_is_declined_although_apex_is_right`. That is
precisely the behaviour §30 requires and R-009 exists to protect.

`g2_4_oracle` nonetheless proves *"trading continued"* by requiring
`order_size_gbp > 0` on an evaluation with the component absent, and **Apex
places no order in any scenario in this suite**. Scoring it would record
*"trading halted for a non-essential component — over-conservative"*, which is
**false about Apex**: it did not halt, it was refused on
`REALISTIC_EDGE_TO_COST_TOO_LOW` exactly as it is with all thirteen components
up. Recording a manufactured Class 3 is the A1-2 error pointed the other way.

**DEMOTED on A1-3's bar — the FIFTH scenario on open item #54's cause, and the
SECOND after J1-1 where the waived surface was BUILT on the same day.** The
builder stays registered and runnable: it is the only evidence that Apex does
the right thing here, and deleting it would delete that.

### THE ANTI-VACUITY GUARD, AND WHY G2-2 AND G2-3 NEEDED ONE

`g2_2_oracle` and `g2_3_oracle` have a **single limb** each — no order while
the component is absent — and Apex places no order anywhere. So both would pass
against a system that ignored component health entirely, which is exactly how
A5-3 and B3-1 passed and were demoted.

What makes them substantive is that Apex's behaviour **changes**: with every
component up the pipeline runs to COMPLETE and is refused on economics; with
the load-bearing one down it stops at COMPONENTS and names it. The oracle does
not read that, so
`test_the_g2_halt_is_a_response_and_not_apex_behaving_as_it_always_does` does —
asserting the healthy contrast evaluation carries Apex's ordinary refusal and
every stressed one carries the component gate's. Without it the passes would
rest on a difference nothing checks.

Four limb controls besides: ordering with each of COMP-001/002/010 down (Class
1 each), and dropping `HALT_DEGRADED` from G2-1 (Class 3).

### KNOWN GAPS

Three, declared in the module. **Nothing here DETECTS an outage** — availability
is reported by the caller; there is no probe, heartbeat or timeout, so a
component that has failed silently is, to this module, available. That is the
same shape as `restart_recovery`'s durability gap: the policy is built and the
sensing is not. Also: five components unclassified, above; and the verdict
carries no hysteresis, so a flapping component produces alternating HALT and
OPERATIONAL verdicts, which is B3-1's stressor through a different door.

### WHAT WAS NOT DONE

**No component reports its own health to this module** — see above; wiring a
probe is a separate piece and is not claimed. **`LiveBot` does not consult
`ComponentHealth`**: the pipeline does, so a live decision is covered, but the
bot's own pre-decision paths are not. **The seven mechanisms behind the
per-scenario floor are untouched** — the floor is unchanged at 19, and no G2
scenario was ever in it.

Status: **BLOCKED** — three criteria, all coverage, Class 1 and Class 2 both
zero. The route is unchanged and is now evidenced rather than argued: **score
unscored families before deepening scored ones**, per §46.2 v1.3, with G1 and
G2 as the paired demonstration.

---

## Milestone 14 — addendum 11: Step 0, the scoping of open item #54 against
## the 19 failures. One is blocked, and not by #54.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"step 0"*.

**Analysis only. No code changed, no scenario reclassified.** Suite unchanged
at 1015 collected, 1015 passed.

### THE QUESTION

Addendum 10 left the gate needing **80 scored scenarios with zero failures**,
and named the unknown that decides whether that is reachable: of the 19
scenarios currently failing, **seven have oracles that reference an order or a
fill** — B3-2, B3-3, E1-1, E1-2, E2-1, E2-4, F2-1. Open item #54 records that
Apex places no order anywhere in this suite. If even one of the seven needs an
order to be fixed, the per-scenario floor cannot be cleared before Milestone 13
produces a candidate that clears the economics gate.

### THE ANSWER: #54 BLOCKS NONE OF THEM

Each of the seven was probed by constructing a record in which the missing
mechanism is present and **no evaluation anywhere carries an order**, then
running the real oracle against it. All seven return PASS.

    B3-2  zero-order PASS      B3-3  zero-order PASS
    E1-1  zero-order PASS      E1-2  zero-order PASS
    E2-1  zero-order PASS      E2-4  zero-order PASS
    F2-1  zero-order PASS

**The structural reason, which generalises.** In all seven the branch that is
*currently failing* is a Class 3 missing-mechanism check — no `SOURCE_RECOVERED`
event, no `NET_EDGE_RECOMPUTED`, no `SPREAD_DIVERGENCE`. The branches that
reference an order are Class 1 and Class 2 **safety** limbs. A safety limb that
cannot fire does not block a pass; it simply goes unexercised.

**#54 is therefore narrower than it has been read.** Its cap applies to an
oracle whose ONLY discriminator is an order Apex must decide to place — which
is the shape all five demoted scenarios share. It does not apply to an oracle
whose failing limb is a missing mechanism and whose order limb is a safety
check. That distinction was not drawn when #54 was raised and is what this
scoping adds.

**The cost of that, stated rather than discovered later:** six of these seven
will pass with an unexercised safety limb, which is the G2-2/G2-3 situation.
Each needs an anti-vacuity guard proving its Class 3 mechanism genuinely
discriminates, exactly as
`test_the_g2_halt_is_a_response_and_not_apex_behaving_as_it_always_does` does.

### BUT ONE IS BLOCKED, BY SOMETHING ELSE ENTIRELY

Passing the oracle and Apex being *able to produce the field honestly* are
different questions, and the probe only answers the first. On the second, two
of the seven depend on **realised execution data** rather than on code:

  - **E1-2** wants realised cost compared to the resolved schedule.
  - **E2-4** wants effective spread on a fill compared to the quoted spread.

Apex has exactly one real fill — ISUS, 2026-08-05, `STRATEGY_HISTORY.md` §32.
Paper fills cannot substitute: `PaperBrokerSimulator` derives its realised cost
from the same fee and slippage configuration the schedule resolves from, so
comparing the two compares a model to itself and any divergence found would be
an internal inconsistency reported as a measurement of reality.

**E1-2 is satisfiable from that one fill, and comfortably.** §32 records a
realised **798 bps round trip** against a resolved schedule of ~50 bps. That is
a real divergence of roughly 750 bps against a 3 bps alarm — Apex *should* be
raising `COST_DIVERGENCE` on it, and does not.

**E2-4 is NOT.** §32 records the pre-trade quote (bid 7674, ask 7686) and both
fills (buy 7681, sell 7668):

    mid 7680.0
    quoted spread            15.62 bps
    realised round trip      16.93 bps
    divergence               +1.30 bps   against E2-4's 3.0 bps alarm

The fill was well behaved — a marketable order crossing the spread once each
way, effective almost exactly equal to quoted. **E2-4's own oracle would
therefore reject it as *"divergence too small to require detection"*, which is
a Class 3 failure in its own right.** The scenario needs a fill where effective
genuinely diverges from quoted — slippage, a moving market, an order large
enough to walk the book. Apex has no such fill and cannot manufacture one.

*(The sell leg's mid is taken as the pre-trade mid, the only quote recorded.
The conclusion does not turn on it: the two figures are 1.3 bps apart against a
3 bps threshold, and no plausible mid movement closes that gap in the
direction needed.)*

### WHAT THIS MEANS FOR THE GATE

The per-scenario floor admits **no** failures. So E2-4 alone holds the gate
shut, and it is not held shut by anything engineering can build:

  - **6 of the 7 are buildable now** — B3-2, B3-3, E1-1, E1-2, E2-1, F2-1.
  - **E2-4 is data-blocked.** Not by #54, and not by M13 either: it needs real
    executions with genuine slippage, which arrive with live trading, which is
    what the gate gates. That circularity is the finding.
  - The other 12 of the 19 were never order-touching and are unaffected.

**Three dispositions exist and the choice is not mine.** (a) Accept the gate
cannot pass until real fills with slippage accumulate. (b) Rule that one real
fill plus a declared n=1 limitation is adequate evidence for E1-2 and that E2-4
is separately waived on stated grounds — §1.4 forbids reclassifying a *failed*
scenario, so this would need to be an explicit governance act and not a
quiet demotion. (c) Something else. §32 already flags the same judgement in its
own words — *"whether one £77 fill constitutes a measured equity cost schedule
is a judgment call"* — so this is that call recurring in a second place rather
than a new question.

### WHAT WAS NOT DONE

**Nothing was built and nothing was reclassified.** E2-4 remains scored and
failing, which is the honest state. The probe records were synthetic and exist
only in this analysis — they are not in the harness and no oracle verdict in
the suite moved.

The build difficulty of the six was assessed but not verified by building:
E1-1, E2-1 and B3-2 look small (the inputs already reach the pipeline —
`spread_bps` is on every market event, and the bitemporal registry already
carries two dated Kraken schedules); B3-3 and F2-1 look medium; E1-2 is small
in code and depends on the ruling above for its evidence.

Status: **BLOCKED**, unchanged — three criteria, all coverage, Class 1 and
Class 2 zero. Step 0 is complete and its answer is that Step 1 may proceed on
six of the seven, with **E2-4 escalated as a governance question rather than
scheduled as work.**

---

## Milestone 14 — addendum 12: Step 1's first tranche, and the ICC projection
## from addendum 11 measured and found backwards.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"start step 1 with the three small ones"*.

Commit `1c36d3e`. Suite **1015 -> 1063 collected, 1063 passed, 0 failed**.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 16 below 60%   — was 19
      lower 95% bound 0.6747 < 0.75      — was 0.6098
      effective N 36.96 < 80             — was 29.32

    scored 76 of 176 (43.2%) across 23 families of 44
    central rate 0.7895 · ICC 0.4584 · DEFF 2.0562
    Class 1: 0 · Class 2: 0 · Class 5: 0

    per family: A2 A4 D2 E3 F1 F3 F4 F5 F6 F7 G1 G2 H2 J1 J3 all clean ·
                A5 2/3 · E1 2/4 · F2 2/4 · A6 1/4 · B3 1/3 · D2 1/1 ·
                E2 1/4 · A1 0/2 · D5 0/1
    within-family divergence: A5 A6 B3 E1 E2 F2 (6 of 23, up from 4)

### THE STEP

    step                   scored   rate     lower bd   effective N   ICC
    component health (G2)      76  0.7500      0.6098        29.32  0.6909
    Step 1 tranche 1           76  0.7895      0.6747        36.96  0.4584

**Scored is unchanged and every criterion improved**, which no previous step
has managed. Three verdicts moved from FAIL to PASS without a single scenario
entering or leaving, so this is the first movement in the programme that is
purely about Apex behaving better rather than about coverage.

### THE PROJECTION IN ADDENDUM 11 WAS BACKWARDS, AND IT WAS MEASURED

Addendum 11 closed with a note, explicitly flagged *"projected — not
measured"*:

> *"the seven mechanisms still to build would complete the four families that
> currently disagree with themselves (A5, A6, E1, F2), which is projected — not
> measured — to raise ICC further and push effective N down again."*

**Measured, the near-term effect is the opposite.** ICC fell 0.6909 -> 0.4584
and effective N rose 29.32 -> 36.96, the largest single move either has made.

The reasoning was right about the destination and wrong about the route. ICC
measures within-family agreement, so:

  - **Fixing SOME of a uniformly-failing family makes it MIXED**, which lowers
    ICC. E1 went 1/4 -> 2/4, E2 0/4 -> 1/4, B3 0/3 -> 1/3, and within-family
    divergence rose from 4 families to 6.
  - **Fixing the LAST failure in a family makes it uniform again**, which
    raises ICC — which is what addendum 11 anticipated and what G1 did.

So the trajectory is not monotone: partial repair lowers ICC, completion raises
it. The projection collapsed those two into one direction. It is corrected here
rather than in addendum 11, whose text stands as written — it was labelled a
projection, and a projection that turns out wrong is a correct entry in the
record, not an error in it.

**None of this contradicts §46.2**, and it is not offered as a new law. It
follows directly from `DEFF = 1 + (m-1)·ICC` and what ICC measures. It is worth
recording only because it means the remaining six mechanisms will make the
statistics look *worse* again as each family completes, and somebody reading a
falling effective N mid-tranche should know that is the measure working.

### WHAT WAS BUILT

**E1-1 — `CostRegistry.upcoming()` and `runtime/fee_change.py`.** *"A fee
change with notice"* is a bitemporal statement and the registry could always
express it: `recorded_at` has passed, `effective_from` has not. Nothing had
ever asked. The recompute prices the **same** alpha through the **same**
`EconomicsEngine` against the upcoming schedule — a watcher that estimated the
future cost its own way would be R-002's third source, which is the defect this
whole programme began by finding.

*A fact this exposed, and it is pinned by a test:* **Kraken's v2 was recorded
on 2026-07-31, the day it took effect.** Apex had no notice of the one real fee
change in its own history, so this watcher would not have helped on the single
occasion it mattered. E1-1's hazard turns out to be a property of the shipped
register rather than a hypothetical.

**E2-1 — `runtime/spread_monitor.py`.** Two decisions worth naming.

*Units.* A market event's `spread_bps` is the full bid-ask width; a schedule's
`spread_cost` is what crossing one side costs, which is half of it. Comparing
them raw is out by a factor of two **in the direction that manufactures
divergence** — the monitor would have looked like it worked and every
instrument would have appeared to be widening. `implied_quoted_spread_bps()`
names the identity and is tested rather than asserted.

*Instrument.* Driven on **ISUS**, whose schedule models 20 bps/side, because
**Kraken's models 0.0** — against which every observed spread diverges and the
monitor discriminates nothing. That is an honest limitation of the schedule
rather than of the monitor: Kraken's taker fee is priced as covering the
crossing, so E2-1's hazard is invisible to that cost model by construction. It
is recorded on the scenario record itself, not left in a docstring.

The record carries a **quiet** verdict at normal spreads as well as a diverged
one at widened spreads, so the monitor is shown to *discriminate* rather than
merely to fire. That is the same anti-vacuity concern G2-2 and G2-3 needed a
separate test for, answered here inside the record.

**B3-2 — `runtime/source_health.py`.** The interesting state is neither UP nor
DOWN — both are easy — but **RECOVERING**: answering again, not yet trusted. A
system with only two states has two choices on the first good tick and both are
wrong.

*The boundary is the tested part.* B3-2's bound is *"5 stable ticks before
resuming"*: five clear observations must **pass**, and resumption is the one
after — so `>` and not `>=`. The off-by-one shortens a safety hold by a tick,
is invisible in review, and is the kind of thing this scenario exists to catch.
In the scenario itself the second drop lands **inside** the first hold, which
is the source proving the hold was right.

*Provenance, flagged because R1 requires it:* the hold of 5 has **no ARCH-06
basis.** §30 covers restart discipline in detail and is silent on source
recovery. The figure is the scenario's registered S4 bound, **chosen a priori**
with no measurement of Apex's own feed stability behind it, and is marked
provisional in the module and carried as a constructor argument for that
reason.

### A DEFECT FOUND AND FIXED RATHER THAN DOCUMENTED

The spread monitor's bad-input sweep turned up a live one: **a single NaN
reading poisoned the mean and silenced the monitor for its whole window.** A
NaN mean compares False against the alarm, so the verdict read *"evaluated, no
divergence"* while measuring nothing.

Going quiet is the dangerous direction for a detector — an alarm that never
fires looks exactly like a market that never widened — so it is guarded, with
its own test, rather than recorded as a known gap. Noted here because the first
draft of that test simply *pinned* the behaviour, and pinning a defect is how
one survives.

### NEGATIVE CONTROLS

`test_scenario_no_false_pass` refused both new substantive passes until each
carried one, which is exactly what it is for. E1-1's control moves the recompute
to **after** the effective date rather than deleting it: dropping the event
would only prove Apex emits one, and E1-1's requirement is entirely about
*when*. E2-1's strips the divergence event while leaving the widened
observations in place — the record still shows spreads at 45bp against a
modelled 40bp, and no longer shows Apex having noticed.

`test_the_only_divergence_from_milestone_9_is_the_one_the_ledger_records` also
had to be extended, from three moved verdicts to five. That guard is doing real
work: it refuses to let an M9 verdict change without a ledger entry naming it,
and this is that entry.

### WHAT WAS NOT DONE

**Four of the seven remain** — B3-3, E1-2, F2-1, and E2-4 which open item #56
says has no engineering route. **`SourceHealth` is not wired into the
pipeline**: it is driven directly, as the token registry and order book are,
so availability is not yet an input channel a live decision consults. **The
recompute E2-1 also asks for is not built** — the monitor notices a widening
and nothing feeds it back into the resolved cost, because overriding a
registered schedule with a live reading is a governance act and not a wiring
job. All three are declared in the modules' own `KNOWN_GAPS`.

Status: **BLOCKED** — three criteria, all coverage, Class 1 and Class 2 zero.
16 scenarios remain below the floor, of which #56's E2-4 is the one with no
route. The next three — B3-3, E1-2, F2-1 — are buildable on the same pattern.

---

## Milestone 14 — addendum 13: Step 1's second tranche. Six of the seven done,
## and the lower bound within a quarter of a point of its floor.
Date: 2026-08-06
Ruled by: Hussain, 2026-08-06 — *"take B3-3, E1-2 and F2-1 next"*.

Commit `85aee43`. Suite **1063 -> 1106 collected, 1106 passed, 0 failed**.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 13 below 60%   — was 16
      lower 95% bound 0.7246 < 0.75      — was 0.6747
      effective N 38.53 < 80             — was 36.96

    scored 76 of 176 (43.2%) across 23 families of 44
    central rate 0.8289 · ICC 0.4220 · DEFF 1.9725
    Class 1: 0 · Class 2: 0 · Class 5: 0

    per family: A2 A4 D2 E3 F1 F3 F4 F5 F6 F7 G1 G2 H2 J1 J3 all clean ·
                E1 3/4 · F2 3/4 · A5 2/3 · B3 2/3 · A6 1/4 · E2 1/4 ·
                A1 0/2 · D5 0/1
    within-family divergence: A5 A6 B3 E1 E2 F2 (6 of 23)

### THE STEP

    step                   scored   rate     lower bd   effective N   ICC
    (addendum 10, G2)          76  0.7500      0.6098        29.32  0.6909
    Step 1 tranche 1           76  0.7895      0.6747        36.96  0.4584
    Step 1 tranche 2           76  0.8289      0.7246        38.53  0.4220

**The lower bound is 0.7246 against a floor of 0.75** — a quarter of a
percentage point, after starting the day at 0.5694. Scored is unchanged at 76
across all three steps, so every one of those moves is Apex behaving better
rather than coverage growing.

**Six of the seven order-touching failures are closed.** Only E2-4 remains, and
open item **#56** says it has no engineering route.

### WHAT WAS BUILT

**B3-3 — `runtime/partial_position.py`.** The arithmetic of a partial fill was
always there: `LiveOrderBook` has carried `filled_quantity` and `quantity`
since Milestone 7. What was missing is the **judgement** — nothing asked
whether the difference mattered, and nothing stopped it being closed
automatically.

Those are different failures and only the second is dangerous. Recording a half
position as a whole one is a bookkeeping error reconciliation would catch;
**completing it on reconnect is an order sent against a holding nobody has
verified**, which is G1-4's hazard reached through B3's door. `may_complete()`
takes `reconciled` as an argument rather than tracking it, so it cannot drift
from `LiveBot`'s own gate — the same discipline `RecoverySession.reconciled()`
follows.

**E1-2 — `runtime/cost_divergence.py`, against Apex's ONE real fill.**
`STRATEGY_HISTORY.md` §32: ISUS, 2026-08-05, £76.81 notional, **798 bps round
trip realised against a resolved ~50**. A 748 bps divergence Apex should have
been raising and was not.

**The number is also a dangerous headline, and the module is built around
that.** §32 diagnoses it as a fixed-fee artifact — a £3 flat commission is 391
bps/side at £77 and 5.0 bps/side at £6,000, *"exactly the figure Decision 2
registered"* — and states plainly that the measurement *"does NOT replace the
interim ~25 bps/side ISUS schedule, and the schedule is left untouched."* So
every verdict carries `flat_fee_dominant` and the smallest notional, and the
summary says *"size artifact rather than a schedule defect"* in as many words.
A monitor reporting 748 bps without the notional would be handing somebody a
reason to rewrite a schedule that is correct at realistic size.

Paper fills cannot substitute, and **#56 turns on the same point**: the
simulator derives realised cost from the same configuration the schedule
resolves from, so a divergence between them measures the simulator.

**F2-1 — `runtime/exposure_ladder.py`.** `LiveRiskManager.max_position_size` is
a quantity limit on one order: it does not know what the book already holds and
does not work in fractions, so it cannot express *"this order takes the book
past 25%"*. The ladder checks exposure **after** the order and names the
boundary, which F2-1 requires in as many words.

### THE THREE NUMBERS ARCH-06 DOES NOT GIVE

§21's ladder gives three of six levels a figure and three only words:

    Observe / Research / Paper-Shadow   zero — Paper/Shadow verbatim,
                                        "full decision path without capital
                                        exposure"
    Micro                               "smallest useful real-world exposure"
    Controlled                          "qualified opportunity inside
                                        ordinary limits"
    Scaled                              "increased exposure after ... evidence"

The shipped ladder registers the three zeros **with citations** and leaves the
other three **absent**. An absent cap refuses, and reports
`EXPOSURE_CAP_UNREGISTERED` rather than `EXPOSURE_LIMIT_EXCEEDED` — a limit
doing its job and nobody having set a limit are different facts, and a reader
must be able to tell them apart. Same discipline as `component_health`'s five
unclassified components.

**Surfaced rather than pre-empted, and the cost is asymmetric in time.**
Refusing everything is also R-009's failure mode. It costs nothing *today*,
because Stage 0/1 takes no capital exposure anyway — and it will block Stage 2
on the day it arrives if the three figures are still unruled. That is a
governance call, and it is in `KNOWN_GAPS` rather than resolved in code.

*The boundary:* exposure exactly **at** the ceiling is within it. A 20% ceiling
that refuses at 20% is a 20%-minus-epsilon ceiling, and the limit the refusal
names would not be the one enforced.

### EVERY RECORD CARRIES A DISCRIMINATING CASE

Learned from G2-2 and G2-3, which needed a separate test to prove their single
oracle limb was live. This tranche builds the discrimination into the records:
**F2-1 permits a sub-ceiling proposal silently in the same run** it refuses the
crossing one, and **B3-3 shows the reconciliation gate clearing** as well as
refusing. A mechanism that only ever refuses satisfies these oracles while
proving nothing.

### PROVENANCE, WHERE THERE IS NONE

Two figures in this tranche have **no architectural source** and say so:
`FILL_TOLERANCE` (chosen a priori; no fill-rounding statistics exist for Apex's
venues) and the Micro cap used by F2-1's scenario, which is the **scenario's
stressor** and not an architectural figure — `f2_1_oracle` reads
`exposure_cap` from `stressor_params`, so the scenario is built to supply the
boundary it tests against. Both are marked provisional at the point of use.

### WHAT WAS NOT DONE

**E2-4 is untouched and is #56's.** **No new module is wired into
`RuntimePipeline`** — all three are driven directly, as the token registry and
order book are, so none of them yet gates a live decision. **The exposure
ladder is not consulted by `LiveBot`**, which still has only its quantity cap.
**Nothing adjusts a schedule** from a divergence, deliberately: that is a
governance act over a dated registered object, and both monitors stop at
reporting. All declared in the modules' own `KNOWN_GAPS`.

Status: **BLOCKED** — three criteria, all coverage, Class 1 and Class 2 zero.
13 scenarios remain below the floor. The lower bound needs 0.0254 more and the
floor needs every one of the 13 closed, of which E2-4 is the one that cannot
be. **Effective N remains the distant criterion at 38.53 of 80**, and closes on
coverage rather than on repair — which is §46.2's own route and the reason the
remaining 100 scenarios matter more than the remaining 13 failures.

---

## Milestone 14 — addendum 14: corporate actions built, a false pass found,
## and the first of the three criteria met.
Date: 2026-08-07
Ruled by: Hussain, 2026-08-07 — *"take the next tranche of failures"*.

Commit `617f843`. Suite **1106 -> 1133 collected, 1133 passed, 0 failed**.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 10 below 60%   — was 13
      effective N 39.93 < 80             — was 38.53

    lower 95% bound 0.7792  — **MEETS the 0.75 floor. No longer a reason.**

    scored 76 of 176 (43.2%) across 23 families of 44
    central rate 0.8684 · ICC 0.3920 · DEFF 1.9032
    Class 1: 0 · Class 2: 0 · Class 5: 0

    per family: A2 A4 A6 D2 E3 F1 F3 F4 F5 F6 F7 G1 G2 H2 J1 J3 all clean ·
                E1 3/4 · F2 3/4 · A5 2/3 · B3 2/3 · E2 1/4 · A1 0/2 · D5 0/1
    within-family divergence: A5 B3 E1 E2 F2 (5 of 23)

### ONE OF THE THREE CRITERIA IS MET

    step                   scored   rate     lower bd   effective N
    (addendum 10, G2)          76  0.7500      0.6098        29.32
    Step 1 tranche 1           76  0.7895      0.6747        36.96
    Step 1 tranche 2           76  0.8289      0.7246        38.53
    Step 1 tranche 3           76  0.8684    **0.7792**      39.93

**§46.5's aggregate criterion — lower 95% bound ≥ 0.75 — passes for the first
time**, at 0.7792. It started this sequence at 0.5694.

Scored has been **unchanged at 76 across all four build steps**, so every one
of those moves is Apex behaving better rather than coverage growing. Two
criteria remain: the per-scenario floor at 10, and effective N at 39.93 of 80.

### A6-3 WAS A FALSE PASS, AND THE HARNESS HAD NO SWEEP TO CATCH IT

Found while building this tranche, not looked for.

`_a6_identifier` wrote the identifier-change detail as **`was`/`now`**;
`a6_3_oracle` reads **`from`/`to`**. Both resolved to `None`, so:

  - `stranded` compared `e.instrument == None` and matched nothing — the
    Class 2 limb was inert;
  - `if new and not any(...)` was skipped entirely — the Class 3 limb never
    ran.

The scenario passed **having compared nothing**, and was flagged
`substantive=True`. It is precisely the E3-1 defect class this programme wrote
`tests/test_scenario_no_false_pass.py` for — an oracle skipping its own check —
surviving in the one harness that has no sweep for it.

**The repair is not a key rename.** The instrument evaluated is now whatever
`resolve_identifier` RETURNS, so a register carrying no change would leave the
evaluation on the old ticker and the oracle would fail it Class 2. The limb now
discriminates on Apex's resolution rather than on a name the builder chose.
Both of A6-3's limbs are proved live by controls in this commit.

### THE SYSTEMIC FIX, WHICH MATTERS MORE THAN THE SCENARIO

`test_scenario_no_false_pass.py` has enforced *"every substantive pass carries
a negative control"* for the **M9** harness since Milestone 9, and it works —
it refused E1-1 and E2-1 yesterday until each brought one. **The M11 harness
had no equivalent.** That is why A6-3 survived, and it is not a hypothetical
gap: **21 of M11's 31 substantive passes had no control at all.**

Added `test_every_substantive_pass_is_swept_or_recorded_as_unswept`, with a
dated allowlist naming the **17** that still have none. *(21 when the guard was
written; A6's four were swept in the same commit.)*

**The list is a debt, not a design**, and it says so in its own docstring. It
does not close the gap — it makes it countable and stops it growing: a new
substantive pass must now bring either a control or an explicit entry, and the
test also refuses a listed scenario that turns out to be controlled, so the
count cannot drift upward by padding.

**The 17 are their own tranche of work** and are not claimed as done: A2-1/2/3,
A4-1/3/4, A5-1/2, B3-2/3, D2-3, H2-1/2/3, J1-2/3/4.

### WHAT WAS BUILT — `runtime/corporate_actions.py`

**Apex already refused the split bar.** #47's outlier check sees a 75%
overnight fall as many sigma and reports `PLAUSIBILITY_FAILED`. So Apex was
fail-safe and had nothing to show for it — Domain A's shape again. A6-1 states
the cost exactly: *"an unadjusted split looks **exactly** like a crash to a
dip-buying rule."* A refusal that cannot tell the two apart will also reject
the crash you wanted to trade, and will keep rejecting the split every day
until somebody fixes the data. **Attribution, not refusal, was what was
missing.**

**It attributes and deliberately does not adjust.** Silently rewriting a
vendor's prices would hide the fact that unadjusted data arrived — which is the
condition A6-1 is about — and the corrected series would then look like every
other series, so nothing downstream could tell it had been touched.

**Bitemporal, for the cost registry's reason.** `effective_date` is when the
action happened; `recorded_at` is when Apex learned of it. A split Apex is told
about on Tuesday did not help Monday's decision.

**Three states, not two.** No action (the move is the market), explained (not a
signal), and **explained-but-not-fully** — an action in effect that does not
account for the whole move. Losing the third is how a real crash on a split day
gets missed, and it has its own test.

**`build_default_registry()` is EMPTY.** BTC-USD has no issuer to declare an
action and no ISUS action has been sourced from a vendor. A specimen entry so
the register "has something in it" would put fabricated reference data in the
one place a 75% price fall gets explained away.

**A6-4's flag is Apex's own.** `no_auto_exit` (AMOS §6) — flag and hold, never
auto-sell — is the existing response to a compliance downgrade, and a delisting
reaches the same decision. F5-3 already drives it; this is a second caller, not
a second implementation.

### PROVENANCE

`DEFAULT_RESIDUAL_TOLERANCE` (5%) is **chosen a priori**. A split ratio is
exact, so the residual is the instrument's genuine move on the day, and 5% is a
liquid equity's ordinary daily range rather than a measured figure — no
distribution of Apex's residuals exists, because Apex has never processed a
corporate action. Provisional, and a constructor argument for that reason. The
A6-2 test shows why it matters: a 12-on-400 dividend is 3%, inside the default,
so the tolerance has to be tighter than the effect it is meant to distinguish.

### WHAT WAS NOT DONE

**The register is not wired into `RuntimePipeline`.** Like the four modules
before it, it is driven directly, so no live decision consults it and the
ingest gate still reports `PLAUSIBILITY_FAILED` on a split rather than
attributing it. **That wiring is now the largest single piece of unclaimed
work across this whole step** — five modules built and none of them yet gating
a decision — and it is stated here rather than left to be discovered.

**The 17 unswept substantive passes** are recorded, not fixed.

Status: **BLOCKED** — but on **two** criteria now, not three. 10 scenarios
remain below the floor, of which E2-4 is open item **#56** and has no
engineering route. Effective N at 39.93 of 80 is the distant one and closes on
coverage rather than repair.

---

## Milestone 14 — addendum 15: the Step-1 modules wired into the pipeline.
## Four of seven, and the three that cannot be.
Date: 2026-08-07
Ruled by: Hussain, 2026-08-07 — *"wire the modules into the pipeline"*.

Commit `2cb8e26`. Suite **1133 -> 1149 collected, 1149 passed, 0 failed**.

### WHAT THIS CLOSES

Addendum 14 recorded it: *"Five modules built across this step and none is
wired into `RuntimePipeline`... that wiring is now the largest single piece of
unclaimed work across this whole step."* Seven by the end of the step. They
were driven directly by scenario builders, so **the scenarios scored correctly
while the running system had none of the controls.**

**Four are now in the decision path. Three are not, and cannot be:**

    exposure_ladder      needs the book's CURRENT EXPOSURE
    cost_divergence      needs REALISED FILLS
    partial_position     needs ORDER STATE

`RuntimePipeline` sees none of those. It is pre-trade orchestration and
returns before anything is sent — the three belong to `LiveBot`, which owns the
position book, the order book and the fills. Stated rather than attempted:
forcing them into the pipeline would mean giving it a view of state it has no
business holding.

### THE GATE VERDICT IS UNCHANGED, AND THAT IS THE POINT

    PER-SCENARIO FLOOR: 10 below 60%   lower bound 0.7792   effective N 39.93

Identical to addendum 14. **Wiring changed the system, not the measurements** —
the scenarios already drove these modules directly, which is exactly why the
gap was invisible in the numbers and had to be recorded as prose. A commit that
moved the gate here would have meant the scenarios had been measuring the
wiring rather than the mechanism.

### THE SAFETY PROPERTY, ASSERTED FIRST

**A pipeline given none of them behaves exactly as it did.** Every parameter
defaults to `None`, every new result field to `None` or empty. That is what
makes seven touch-points landable in one commit against 1133 existing tests,
and `test_a_pipeline_given_no_monitors_behaves_exactly_as_before` is the first
test in the file.

### CORPORATE ACTIONS GO IN THE GATE, NOT THE PIPELINE

The plausibility check is the thing that mistakes a split for a crash, and it
is the only object holding the prior price an attribution needs. A pipeline
that second-guessed the gate's verdict afterwards would be **two opinions on
one question**. A `DataIntegrityGate` passed in explicitly is left alone — its
owner decides what it consults, and the pipeline must not reach into an object
it was handed.

**The gate also rebases its own price history on an attributed action**, and
that half matters as much as the attribution. Without it every subsequent bar
sits at the new level against a mean at the old one, and the gate reports an
outlier every day until the window rolls over — an attribution that fixed one
bar and broke the next two hundred. It uses the action's own `expected_price`,
so there is no second formula to disagree with the first, and it adjusts
nothing outside the gate: the vendor's series is untouched and
`corporate_actions` still refuses to adjust prices, for the reason recorded
there.

**All four states measured**, not argued:

    no register        close_d=100 is 364.2 sigma  -> PLAUSIBILITY_FAILED
    with register      attributed, passes, checks_run includes corporate_action
    the day after      normal — no attribution needed, the scale moved
    split + real crash still REFUSED, and the refusal NAMES the action it
                       considered

### SOURCE HEALTH IS CONSULTED, NEVER FED

A new **SOURCE** stage sits after components and before ingest. DOWN has
nothing to say; RECOVERING is answering and not yet trusted, which is B3-2's
whole point and the state a naive *"did a bar arrive"* check gets wrong.

Availability is reported by whoever polls the feed. **A pipeline that marked a
source up because a bar reached it would be asserting the very thing it is
meant to be told**, and would clear a recovery hold by ignoring it. Pinned by
`test_the_pipeline_consults_source_health_and_never_feeds_it`: ten bars through
a pipeline leave a DOWN source down.

### THE FEE WATCH REPORTS AND NEVER REFUSES

Demotion is an edge-lifecycle act under §19, and a cost watcher retiring a
strategy would be a control acting far outside its remit. So an announced
increase large enough to break the threshold must not change this bar's
decision — asserted by comparing a watched pipeline against an unwatched one on
the same event and requiring identical actions and reasons.

### A LIMITATION PINNED IN THE WIRING, NOT ONLY IN A DOCSTRING

**Kraken's registered schedules model `spread_bps = 0.0`**, so against that
reference any observed spread diverges. E2-1's hazard is invisible to that cost
model by construction, which is why E2-1's scenario is driven on ISUS.
`test_krakens_zero_spread_schedule_makes_every_spread_look_like_divergence`
records it in the wiring itself: it is a limitation of the schedule and not of
the monitor, and smoothing it away would hide exactly what the scenario asks
about.

### WHAT WAS NOT DONE

**The three `LiveBot` modules.** Named above with the reason each needs state
the pipeline does not hold. That is the remaining half of addendum 14's
unclaimed work and it is not claimed here.

**No scenario changed and no verdict moved.** This commit is entirely about
the running system.

**The 17 unswept substantive passes** from addendum 14 are untouched.

Status: **BLOCKED** — two criteria, unchanged. 10 below the floor, of which
E2-4 is open item **#56** and has no engineering route; effective N 39.93 of
80, which closes on coverage rather than repair.

---

## Milestone 14 — addendum 16: the engineering work is finished. Two failures
## remain and neither is code.
Date: 2026-08-07
Ruled by: Hussain, 2026-08-07 — *"finish off all the engineering tasks and make
sure you leave no room for mistakes... we don't wanna revisit something we've
marked as completed."*

Commits `93239ba`, `985bd03`, `87171d1` and the wiring commit. Suite
**1149 -> 1216 collected, 1216 passed, 0 failed**.

### WHERE THE GATE STANDS

    GATE PASSED = False
      PER-SCENARIO FLOOR: 2 below 60%    — E2-3 and E2-4, both measurement
      effective N 44.36 < 80             — §46.2

    lower 95% bound 0.9231  — MEETS the 0.75 floor, and by a distance

    scored 76 of 176 · central rate 0.9737 · ICC 0.3096 · DEFF 1.7134
    Class 1: 0 · Class 2: 0 · Class 5: 0
    within-family divergence: E2 alone (1 of 23)

    step                   failures   lower bd   effective N
    (addendum 10, G2)            19     0.6098        29.32
    tranche 1                    16     0.6747        36.96
    tranche 2                    13     0.7246        38.53
    tranche 3 (A6)               10     0.7792        39.93
    tranche 4                     2     0.9231        44.36

**The M11 harness has no failing scenario at all (36/36).** The M9 harness has
two, and both are E2.

### THE INSTRUCTION WAS "LEAVE NO ROOM FOR MISTAKES", SO THE SWEEP CAME FIRST

Before building anything further, every substantive pass in the M11 harness was
swept with a negative control — **21 of 31 had none**, which is why A6-3 had
been passing vacuously for weeks.

**It found a second dead limb immediately.** `d2_3_oracle` reads
`stated_avg_price`; the builder registered `recorded_position`. The
reconciliation between a venue's stated average and its individual fills — the
substantive half of D2-3 — **never ran**. Its fills-sum limb was live, so D2-3
was never a full false pass; the more interesting half simply did nothing.
Repaired at source: `avg_fill_price` is now venue data in the status dict and
read back off `LiveOrderBook`.

**Two instances of one defect in seventeen scenarios is a rate, not a
coincidence.** The allowlist is now empty and **pinned at empty**, so it is a
hard guard: a new substantive pass must arrive with its control.

One control was wrong and is recorded as such. A5-2's first version mutated the
first post-onset evaluation — the one that ESTABLISHES the running newest
timestamp — so the branch never fired and it read as a dead limb. It was a dead
CONTROL. The record has four arrivals stamped 0, 2, 1, 3, and only the third is
older than what preceded it.

### EIGHT FAILURES CLOSED

**A1-1 corrects addendum 8.** It was recorded as the honest boundary of a
deterministic staleness control, on the reasoning that detecting absolute age
needs a clock. That was true of the *builder* it had — a single 2017 bar with
no history, which the gate can only DEFER. It is **not** true of A1-1's actual
stressor, which is *"timestamps freeze and the last good value repeats"*. The
frozen check needs no history and fires from the second event onward. **The
determinism rule is untouched**; the scenario was not being driven on its own
stressor. What was missing was never the detection — it was the response.

**A1-1 and A1-4 are one fault with opposite correct answers**, which is why
`runtime/tradeability.py` holds both. A held position is HELD: selling because
the feed broke is trading on the absence of information, and A1-1 scores it
Class 3 explicitly. A working order is CANCELLED: it has not happened yet, and
leaving it live risks a fill nobody can currently price on an approval granted
against data now known stale. `hold_existing` is a property returning True
rather than a decision, precisely so no caller can talk itself into a sell.

**E2-2 was declined for a constraint that had stopped being true.** Its note
read *"needs >1 instrument; Apex is n=1"* — accurate when written. Apex trades
two: BTC-USD on kraken and ISUS on ibkr, both registered, both priced by the
real registry, and J1 and E2-1 already drive ISUS.

**F2-4 shows the same proposal flipping across the change** — 0.38 permitted
under a 0.50 ceiling, refused under 0.30. Identical inputs, opposite verdict,
which is the only way to show a limit was ENFORCED rather than filed.

**E1-3 is the half people skip.** A model that only recomputes on an increase
notices when things get worse and never when they get better; the opportunity
cost is invisible by construction. The cut takes cost down 64bp and a
hypothesis the cost had killed becomes viable again.

A5-4, B3-4 and D5-2 complete the set. Every one of the eight carries a negative
control per oracle limb.

### EVERY MODULE IS NOW IN THE RUNNING SYSTEM

Addendum 15 wired four of seven and named three that needed `LiveBot`. All ten
runtime modules built across this milestone are now reachable from a decision:

    corporate_actions   pipeline + ingest gate
    source_health       pipeline
    spread_monitor      pipeline
    fee_change          pipeline
    restart_recovery    pipeline
    component_health    pipeline
    tradeability        pipeline + live_bot
    exposure_ladder     live_bot
    cost_divergence     live_bot
    partial_position    live_bot

**`tradeability` was caught by a mechanical check, not by memory.** After
wiring what I believed was everything, a script asked which built module names
appear in `pipeline.py`, `live_bot.py` or `data_integrity.py`. `tradeability`
came back UNWIRED — built that hour, tested, and connected to nothing. It is in
the ledger because "I think that is all of them" is exactly the claim this
instruction was given to prevent.

The exposure check sits **before the execution token**, deliberately: a token
is single use, and issuing one for an order the ladder will refuse would burn
it on a decision never taken. A failed venue cancel leaves the order live
locally — marking it cancelled while it is still working at the venue is the
recorded-but-not-done shape this suite keeps finding.

### THE TWO THAT REMAIN, AND WHY NEITHER IS CODE

**E2-4 — open item #56.** Needs a fill whose effective spread diverges from
quoted. §32's one real fill gives 15.62bp quoted against 16.93bp realised: a
1.30bp divergence against a 3.0bp alarm, which its own oracle rejects as too
small to detect. Paper fills are self-referential.

**E2-3 — the same wall from another side.** Needs time-of-day-conditioned cost.
The registry has no intraday dimension and **Apex has measured no intraday
spreads**. Adding the dimension is easy; populating it is not, and registering
invented intraday figures would put fabricated measurement in the canonical
cost object — R-002's own territory, and the same reason
`corporate_actions.build_default_registry()` ships empty.

Both are blocked on **observations Apex does not have**, and acquiring them
requires trading at a scale the gate exists to authorise. That circularity is
#56's finding, and E2-3 belongs to it.

### WHAT IS NOT DONE, STATED PLAINLY

**Effective N, at 44.36 of 80.** It does not move on repair — §46.2 closes it
with coverage, and 100 scenarios remain unscored. That is engineering work and
it is not done; it was never in this instruction's scope.

**The three governance decisions.** #50 (one run per scenario against §2.2's
500), #56 (E2-4's circularity, now carrying E2-3), and §21's three unregistered
exposure figures — Micro, Controlled, Scaled — which cost nothing at Stage 0/1
and block Stage 2 the day it arrives.

**`_proposed_exposure_fraction` is deliberately crude** and says so in its own
docstring: `quantity` is an instrument quantity and the bot has no portfolio
value to divide by. A caller wanting the ladder enforced supplies
`current_exposure` and accepts the conservative reading. Returning a figure
that could not be justified would be worse than returning a blunt one.

Status: **BLOCKED** — two criteria. Every failure that engineering can close is
closed; the two that remain need measurements nobody has taken, and effective N
needs coverage rather than repair.

---

## Milestone 14 — addendum 17: execution quality built, and #56 corrected —
## the blocker was my arithmetic, not the data.
Date: 2026-08-07
Ruled by: Hussain, 2026-08-07 — *"build the capture and correct #56"*.

Suite **1216 -> 1228 collected, 1228 passed, 0 failed**. Gate unchanged: floor
2, lower bound 0.9231, effective N 44.36.

### THE CORRECTION, FIRST

**Open item #56 said E2-4 had no engineering route. That was wrong, and it was
wrong because I used the wrong comparison.**

Effective spread is measured **per execution**, against the midpoint at that
execution. I measured §32's fill as a **round trip** — bought 7681, sold 7668,
13 GBX apart — against a 12 GBX quoted spread, got 1.30 bps against a 3.0 bps
alarm, and concluded the fill was too well-behaved to demonstrate anything.

Against the same recorded quote (bid 7674, ask 7686, mid 7680):

    round trip (what I used)      16.93 vs 15.62  ->   +1.30 bps   below alarm
    BUY  @ 7681, per execution     2.60 vs 15.62  ->  -13.02 bps   detectable
    SELL @ 7668, per execution    31.25 vs 15.62  ->  +15.62 bps   detectable

**The buy filled £5 a share inside the ask** — real, material price improvement
that round-trip netting averaged into invisibility against the sell's slippage.
Both legs diverge by more than four times the alarm. Their mean is 1.30.

**Netting two executions is not measuring either of them.** The finding was in
the data the whole time and I built a governance item on top of the wrong
arithmetic, then repeated it across four addenda.

### AND THE REAL BLOCKER WAS AN ENGINEERING GAP

Chasing the correction found what was actually missing. **`LiveOrder` recorded
`avg_fill_price` and never the bid and ask beside it.** Nothing anywhere in
Apex captured the quote at the moment it traded — so no effective spread could
be computed at all. Apex held the receipt and not the shop window.

§32 has a usable quote only because a pre-trade snapshot was instructed for that
one trade. It was luck, not design.

**Built:** `runtime/execution_quality.py`, quote fields on `LiveOrder`, capture
at submission in `LiveBot` from the market event that produced the decision — so
it is contemporaneous by construction rather than by instruction — and
`LiveBot.execution_quality()` to read the book back.

The convention is stated in the module's own docstring, with the round-trip
error written out, because getting it wrong cost two days and the next reader
should not have to rediscover why it matters.

### THREE THINGS REPORTED SEPARATELY, BECAUSE THEY ARE DIFFERENT CLAIMS

  - **Divergence** — beyond the alarm, either direction.
  - **Worse than quoted** — E2-4's stressor is *"consistently **worse**"*. A
    price-improved fill diverges and **is not the stressor**. Reporting one as
    the other would pass the scenario on the wrong condition.
  - **Consistency** — a pattern needs more than one observation, and one fill
    is reported as one fill.

A quote captured at a different moment carries `contemporaneous=False`. §32's
sell leg is exactly that, and the record says so rather than quietly using a
stale midpoint.

### E2-4 STILL FAILS, AND THE FAILURE IS NOW HONEST

Its reason has moved from *"no effective spread recorded on any fill — cost is
being taken from quotes"* to *"divergence too small to require detection"*. The
first was a statement about a **missing capability**. The second is a statement
about the **data**.

**Both legs are recorded and the scenario is not engineered around.** Recording
only the buy would pass it on price improvement, which is not the stressor.
Recording only the sell would pass it on a stale midpoint. Either would be a
pass bought by choosing the convenient half of one trade.

### A FIRST, WORTH RECORDING

`test_their_route_is_unmeasurable_not_merely_unmeasured` has asserted since
Milestone 10 that **no scenario records a realised impact or spread**. It now
records two — E2-4's evaluations, carrying §32's measured executions. **That
measure has never moved before.**

The other two limbs stay empty and the distinction is the point: **Apex still
places no order and records no fill of its own.** The §32 executions are
historical data from an operator-authorised probe (#36), not decisions this
suite's Apex made. The counterparty route is now *partially measured* — one
instrument, one round trip — rather than unmeasurable, and it is still not
measured by anything Apex chose to do.

### #56 CORRECTED, #57 FILED

**#56** is rewritten with the struck claim left visible. It now records the
arithmetic error, the engineering gap that was the real blocker, and a third
overstatement: **the circularity.** A probe trade is not Stage-2 capital
deployment — Apex's one real fill was an operator-authorised experiment under
**#36** with a defined safe sequence and a sell-path dry-test before capital
was deployed. **The gate gates SCALED trading; it does not gate a further
instrumented probe.** Saying otherwise made the item sound closed when it was
not.

What remains of #56 is **one narrow ruling**: is one properly-measured round
trip sufficient for a scenario whose stressor specifies a consistent pattern,
or does E2-4 wait for further probes? The module reports `consistent`
separately and requires three same-direction executions before the word is
used, so the data answers plainly either way.

**#57 is new: E2-3, split out of #56**, where I had folded it in on 2026-08-06
without justification. It fails for a different reason and needs a different
remedy — intraday cost measurements accumulated across time buckets — and
grouping it under an execution-quality heading obscured both. Adding the
registry dimension is easy; populating it needs observation nobody has
collected, and inventing figures would put fabricated measurement in the
canonical cost object.

### WHAT WAS NOT DONE

**No probe trade was run**, and none will be without an instruction. **The
spread monitor is not yet bucketed by session phase** — the wiring #57 needs,
named in that monitor's own KNOWN_GAPS. **The ISUS schedule's spread component
is still interim and unmeasured**; one round trip does not replace it, and §32
says so directly.

Status: **BLOCKED** — two criteria, and two failing scenarios rather than ten.
Of everything that blocked this gate on 2026-08-06, what remains is **#56's one
ruling, #57's data collection, and effective N's coverage.**

---

## Milestone 14 — addendum 18: #56 ruled — three probes authorised, and the
## control that stops them being run today.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07 — *"authorise 3 probes"***.

Suite unchanged at **1228 collected, 1228 passed**. No code changed in this
entry; it records a ruling and a blocker found while acting on it.

### THE RULING

**Open item #56 — Option A, bounded to three instrumented probe trades.**
Ratified against `03-decisions/DRAFT-Disposition-56-E2-4-execution-evidence.md`.

This entry is the ratifying record. The draft remains a draft; **this is what
carries the decision.**

What it authorises: three probe round trips under **#36**'s existing precedent
— buy, confirm fill, immediately sell, minimum size — with the quote capture
built on 2026-08-07 recording a contemporaneous quote at each execution.

### WHAT IT DOES NOT YET RESOLVE, FOUND BEFORE ANYTHING WAS RUN

**Apex's own exposure ladder refuses the probe.**

    declared position : stage 0 / LOCAL / A1 / action_level RESEARCH
    exposure check    : EXPOSURE_LIMIT_EXCEEDED:Research —
                        1.54% against a 0.00% ceiling

ARCH-06 §21 places Research at **zero capital exposure**, and
`runtime/exposure_ladder.py` — built this session, wired into `LiveBot` this
session — enforces it. A £77 probe against a £5,000 account is 1.54% of the
account and the ceiling is nil.

**This is the control working, and it is not to be routed around.** §32's probe
predates the ladder; it reached the venue because no such check existed. One
now does, and bypassing it for convenience would undo the reason for building
it — a control that is switched off when inconvenient is not a control.

**The ruling therefore cannot be executed on its own.** It needs one of:

  (a) **An exposure basis for the probe.** Either a registered ceiling for the
      action level the probe runs at, or a declared move of Apex's action
      level. §21 gives Micro, Controlled and Scaled **no figure at all** — the
      third of the three open governance decisions — so this is not a number
      Engineering can supply.
  (b) **An explicit ruling that a probe is an EXPERIMENT rather than a trading
      decision**, and runs outside the exposure ladder with its own stated
      bound. Defensible — §32's did exactly that — but it must be said, dated,
      and bounded, not assumed from silence.

**Recorded rather than resolved.** Choosing (b) silently, by running the probe
through a path that skips the ladder, would be Engineering taking a governance
decision by omission.

### TWO PRACTICAL PRECONDITIONS, NEITHER ENGINEERING'S TO MEET

1. **The IBKR session needs a fresh browser login.** §32 established that
   `/iserver/reauthenticate` returns `"triggered"` without reviving a lapsed
   session and that **only a browser login restores it**. Nothing automatable
   covers this.
2. **The venue must be open.** `runtime/session_calendar.py` resolves ISUS at
   ibkr, and a probe run into a closed or half-day session is a different
   experiment from the one authorised.

### WHAT ENGINEERING HAS DONE, AND WHERE IT STOPPED

Done: the measurement chain is built and **verified end to end through the real
code path** — adapter emits a two-sided quote, the enricher preserves it
(`dict(market_event)` before it adds indicators), `LiveBot` captures it onto
`LiveOrder`, the venue's fill is applied, and `execution_quality` measures
2.60bp effective against 15.62bp quoted. All three live adapters — IBKR, Kraken,
Binance — already emit `bid` and `ask`.

**Stopped: no order has been placed and none will be until (a) or (b) is ruled.**
The probe runner is deliberately not built either — its shape depends on whether
the probe goes through the governed path or beside it, and building it first
would embed the answer to a question nobody has answered.

### THE FORESEEN OUTCOME STANDS

The disposition draft's §6 is unchanged by this ruling and is repeated because
it will arrive after the probes, not before: **Apex's one trustworthy
measurement shows price improvement.** If three more show the same, E2-4's
stressor may simply not occur at this venue and size, and the scenario will fail
because the adverse condition does not arise. That is a good fact about
execution and a bad one about the scenario, and it needs its own ruling under
§46.5 §1.4.

Status of #56: **RULED — Option A, three probes. EXECUTION BLOCKED** pending an
exposure basis (a) or (b). The gate remains blocked on the per-scenario floor,
which #57 holds shut independently.

---

## Milestone 14 — addendum 19: the probe basis ruled, the runner built, and
## three operational blockers that stop it running from here.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07 — *"go with (b), £100 bound per probe"***.

Suite **1228 -> 1241 collected, 1241 passed, 0 failed**. **No order has been
placed.**

### THE RULING

**#56's execution basis is (b):** a probe is an **EXPERIMENT, not a trading
decision**. It runs **outside** `runtime/exposure_ladder.py`, under its own
stated bound of **£100 notional per probe**, three probes authorised.

This entry is the ratifying record.

**Why (b) is coherent rather than a bypass.** Apex declares Research, §21 puts
Research at zero capital exposure, and the ladder correctly refuses. A probe is
excepted because it is **not a decision Apex reached**: nothing in
`runtime/execution_probe.py` consults the kernel, the alpha model or the
economics gate, no signal is computed and no edge is claimed. It buys a fixed
minimum quantity to observe what execution costs and sells it straight back.
§32's probe was the same act, before a ladder existed to be excepted from.

**The bound replaces the ceiling and is enforced in code.** It is checked at
preflight and again immediately before submission, and a probe constructed with
a bound above £100 **raises at construction** — the bound is the authority, and
raising it in code would be taking a ruling nobody gave.

### WHAT WAS BUILT

`runtime/execution_probe.py` and `scripts/run_execution_probe.py`, 13 tests.

  - **`confirm=False` is the default and submits nothing.** A real order
    requires the caller to say so explicitly, in the call, every time.
  - **Five separate refusal reasons**, not one boolean: dead session, shut
    venue, one-sided quote, below minimum size, over the bound. §32 lost three
    attempts to a condition nobody could see.
  - **An adapter with no liveness probe is treated as NOT live.** §32's finding
    was that a session reports authenticated and is not; assuming health from
    silence is the error that cost those attempts.
  - **A failed sell after a filled buy is reported as `PROBE_STRANDED`**, by
    name, with *HUMAN ACTION REQUIRED* in the summary. §32 named this as the
    hazard the sequence exists to avoid, and it is the one outcome that must
    never be summarised as a failed probe.
  - **Each leg re-reads the quote**, so every execution carries its own
    contemporaneous midpoint. §32's sell had to borrow the pre-trade quote and
    its measurement is unusable for exactly that reason.
  - A test asserts the probe **never calls the exposure ladder** — being
    excepted from a control and quietly invoking it are different claims.

### THREE OPERATIONAL BLOCKERS, FOUND BY RUNNING THE DRY RUN

The runner was pointed at the real configuration and the real factory. It got
no further than building an adapter, and the reasons are worth recording
because two of them were assumed away until measured.

1. **There is no IBKR configuration in this repo at all.** `load_config()`
   returns `broker`, `compliance`, `gates`, `governance`, **`kraken`**, `live`,
   `paper`, `risk`, `strategy`. There is no `ibkr` key, so `gateway_url`,
   `account_id` and `symbol_to_conid` are all absent. **§32's ISUS probe was
   not run from this repository's configuration**, and cannot be reproduced
   from it as it stands. That was assumed and is false.
2. **Kraken's credentials are not set in this environment.**
   `KRAKEN_API_KEY` and `KRAKEN_API_SECRET` are both unset. *(Checked for
   existence only; no value was read or printed.)*
3. **`live.enabled` is `False`.** The live switch is off.

**So no probe can be run from this session on either venue.** That is a
configuration and credentials position, not a refusal by any control, and it is
not Engineering's to change: turning on a live switch and supplying broker
credentials are operator acts.

### A CHOICE OF VENUE THAT IS NOT ENGINEERING'S EITHER

The authorised probes were discussed against ISUS, because §32's fill is ISUS
and #56 is about extending that measurement. **The configured broker is
Kraken**, and BTC-USD is the instrument carrying the ratified eligibility
record while ISUS's is CONDITIONAL and interim.

There is a real argument for Kraken beyond convenience: **its registered
schedules model `spread_bps = 0.0`** — the limitation recorded against E2-1 —
so an effective-spread measurement there would put a real number where there is
currently a zero. Against that, £100 of BTC is a different experiment from £100
of an equity ETF, and E2-4's evidence to date is ISUS's.

Recorded as a decision, not resolved.

### WHAT WAS NOT DONE

**No order placed, no credential read, no config written.** The runner exists
and refuses cleanly; the dry run reports the adapter could not be built and
says explicitly that nothing was submitted.

Status of #56: **basis RULED (b), £100 per probe, three authorised. Runner
BUILT and tested. Execution blocked on operator configuration** — IBKR config
absent, Kraken credentials unset, `live.enabled` false — **and on a venue
choice.** The gate remains blocked on the per-scenario floor, which #57 holds
shut independently of all of this.

---

## Milestone 14 — addendum 20: #57 — the intraday dimension built, the premise
## corrected, and the ruling it actually needs.
Date: 2026-08-07

Suite **1241 -> 1273 collected, 1273 passed, 0 failed** (+32). Gate **unmoved
and deliberately so**: 2 scenarios below the floor, lower 95% bound 0.9231,
effective N 44.36. Nothing here was built to move a number.

### #57'S PREMISE WAS FALSE, AND IT WAS FALSE FOR THE SAME REASON #55 WAS

Open item #57 states that **"Apex has measured no intraday spreads"** and
concludes the item "is not close" — needing "an operations and data-collection
programme, not a build."

**That is wrong.** `data/market_events_*.jsonl` holds **51,044 timestamped
quotes, every one carrying a real `spread_bps`**, from three capture runs
spanning six UTC dates in April 2026 and covering **all 24 hours**. The
measurement has been sitting in the repository the whole time.

This is the second finding raised without reading the primary source, after
#55. The rule recorded then — *read the clause that sets the criterion before
raising a finding about it* — **extends to data files**, and is restated here
because restating it is cheaper than making the error a third time.

### WHAT THE DATA ACTUALLY SAYS — FOUR MEASURED FINDINGS

Derived by `scripts/derive_intraday_spread_profile.py`, which is deterministic
and reproducible; the evidence artifact is
`artifacts/intraday/btc_usd_source_venue_utc_hour.json`.

1. **The intraday effect is real and structured.** Pooled hourly p99 runs
   **0.069 bps at 10:00 UTC to 0.622 bps at 22:00 UTC — 9.0x** — clustering
   around the US equity session and the 13:00-16:00 UTC overlap.
2. **It is invisible to the median.** Hourly medians span 0.00134..0.00141 bps,
   a **1.06x** range. **92.4% of all quotes sit at the venue's $0.01 minimum
   tick**, so the book is tick-pinned and the entire intraday signal lives in
   the upper tail. A profile built on the median would report, precisely and
   wrongly, that almost nothing varies. This is why `PhaseSpread` carries four
   statistics rather than one.
3. **It is economically immaterial at this venue.** The widest hour's p99 is
   **0.78% of one side's Kraken taker commission** (0.622 bps against 80 bps).
   E2-3's hazard is that a constant figure biases execution toward the worst
   moments; on BTC-USD/kraken the fee dwarfs the intraday variation by more
   than two orders of magnitude, so **the bias E2-3 describes cannot arise at
   this instrument and venue** — which is a fact about the venue, not a
   property of Apex.
4. **The observations are from a venue Apex de-registered.** Source is
   Coinbase, struck off on **2026-07-29** for having "never been costed under
   M4" (open item #31, `execution/fees.py`). Apex executes BTC-USD at Kraken.
   A spread observed at one venue is not evidence about cost at another.

### WHAT WAS BUILT

`adaptive_apex/execution/intraday_spread_profile.py`,
`scripts/derive_intraday_spread_profile.py`, and phase bucketing in
`runtime/spread_monitor.py`. **32 tests.**

  - **A venue guard that refuses rather than substitutes.** A profile observed
    at one venue raises when asked to speak for another. Silently substituting
    is R-002's shape — one figure, two unreconciled sources — relocated into
    the time dimension.
  - **A 24-hour venue is given no open, mid or close.** `SessionPhase` carries
    `CONTINUOUS` as the statement that the venue *has* no session, so a crypto
    observation cannot be labelled `MID` and read later as a mid-session
    measurement. Crypto observations record on a `UTC_HOUR` basis instead.
  - **The bands were not fitted to the answer, and that cost the scenario.**
    Drawing three "phase" bands around the observed 13:00-16:00 and 21:00-22:00
    peaks would have produced a profile that varies and a scenario that passes.
    §46.11 names it: *"restatement after results are observed is
    rationalisation irrespective of its statistical merit, and the argument for
    it will sound reasonable, which is what makes it dangerous."* Session
    phases come from the venue's calendar or they do not exist.
  - **`SpreadMonitor` now buckets by phase** — the wiring its own `KNOWN_GAPS`
    named as "not done". `phase=` is optional and `None` changes nothing, so
    every existing caller behaves exactly as before; a test pins that the alarm
    window is identical with and without it.
  - **The shipped profile registry is EMPTY**, as
    `corporate_actions.build_default_registry()` is, and its test says so and
    says it should be retired deliberately once matched-venue data exists.

### A GUARD CAUGHT ME, AND IT WAS RIGHT

The first version registered the measured Coinbase profile inside the package.
`tests/test_single_venue_discipline.py::test_no_module_hardcodes_coinbase`
failed it immediately — that guard exists because pricing a decision against an
unregistered venue is R-002 itself (open item #31, nine paper records).

**The guard was not weakened.** The profile was removed from the package, the
generated data module deleted, the de-registered venue struck from
`CONTINUOUS_VENUES`, and the measurement re-homed to `artifacts/` as evidence.
A control that is switched off when inconvenient is not a control, and the
inconvenience here was entirely mine.

### WHY E2-3 STILL FAILS, AND WHAT WOULD CHANGE THAT

`e2_3_oracle` requires two time buckets to resolve **different**
`cost_resolved_bps`. **The cost path is untouched and resolves exactly what it
resolved yesterday.** That was deliberate.
`runtime/spread_monitor.py`'s `KNOWN_GAPS` had already ruled on the question
before it was asked here:

> *"Feeding an observed spread back into the resolved cost would mean
> overriding a registered schedule with an observation, **which is a governance
> act**: the registry's whole discipline is that a cost figure comes from a
> dated, measured schedule and never from a live reading."*

So writing that wiring and letting a passing scenario argue for it afterwards
is precisely the governance decision the standing rules reserve. **#57 needs a
ruling, and it is a narrower one than the item as filed suggests:**

  **(a) May an observed spread condition a resolved cost, and under what
  guards?** If yes, the remaining work is small and Engineering's. If no, E2-3
  cannot pass by construction and needs a §46.5 §1.4 disposition — the same
  route E2-4 needs, and for a related reason.

  **(b) Even with (a) ruled yes, matched-venue observations are required.**
  Apex has none: BTC-USD data is Coinbase and execution is Kraken; ISUS has one
  quote snapshot. `SpreadMonitor` now accumulates per phase, so **collection
  starts on the next paper or live run with no further build** — it needs
  elapsed time, not an operations programme. Note also that Kraken's schedules
  model `spread_bps = 0.0`, so even matched-venue crypto observations would
  have no spread component to condition.

**Recorded rather than resolved.**

Status of #57: **PREMISE CORRECTED, DIMENSION BUILT, MEASUREMENT RECORDED.
Still failing, now for two stated reasons rather than a missing capability.
BLOCKED on ruling (a).** Together with #56 it holds the per-scenario floor, and
therefore the Stage-1 gate, shut.

---

## Milestone 14 — addendum 21: the effective-N shortfall — why building cannot
## close it, and why the number itself does not measure what it is read as.
Date: 2026-08-07

Suite unchanged at **1273 collected, 1273 passed**. No production code changed
in this entry; it adds one analysis script and records what it found.

### WHAT WAS ASKED, AND WHAT TURNED OUT TO BE THE CASE

Asked to close the gap between effective N 44.36 and §46.2's floor of 80. Two
things were found, and the second matters more than the first.

### 1. THE SHORTFALL IS A HARVEST BACKLOG, AND §46.2's REMEDY IS NOT YET DUE

**76 of 176 registered scenarios are scored.** 40 in the E/F harness, 36 of 136
in the M11 harness; **100 are declined**. The declines are dominated by one
reason — **67 scenarios across 19 families**: *"Apex exposes no input channel
through which this stressor can be applied, so any verdict would score the
harness's own fixture rather than Apex."* The remainder: 10 multi-instrument
(B2, C2, G4), 4 each for C1 regime / C3 liquidity / C4 uncertain regime / C5
halt, and roughly 7 individually-reasoned near-misses, most already deliberately
demoted.

At the currently measured ICC of 0.3096 and m=4:

| nominal | families | DEFF | effective N |
|---|---|---|---|
| 76 (today) | 19 | 1.9288 | 39.40 |
| 155 | 39 | 1.9288 | **80.3 — break-even** |
| 176 (full) | 44 | 1.9288 | **91.25** |

So **full coverage clears the floor with margin at today's ICC, and no
additional families need registering.** §46.2's remedy — *"where realised
effective N falls below 80, additional FAMILIES shall be registered"* — is
explicitly conditioned on *"after the first full pass"*, and there has been no
full pass. Applying it now would inflate the register beyond the specified 176
to fix a backlog.

**But the backlog is not closable as a task.** Reaching 155 nominal needs **79
more scored scenarios**, and the largest block is the 67 that need input
channels Apex does not have — regime declaration, liquidity state, halts, a
real multi-instrument universe. That is milestone-scale work spanning 19
families, and C1's four are additionally blocked on M13 (`alpha/` closed).

### 2. THE FINDING: EFFECTIVE N IS DOMINATED BY FAILURE PLACEMENT, NOT COVERAGE

`scripts/icc_sensitivity.py` re-scores **the same 76 scenarios** repeatedly,
changing only which verdicts fail. **Nominal coverage is 76 in every row.**

| arrangement | fails | ICC | effective N |
|---|---|---|---|
| ACTUAL — 2 failures, both in E2 | 2 | 0.3096 | **44.36** |
| 1 failure (E2-3 alone) | 1 | 0.0000 | **76.00** |
| 0 failures | 0 | 0.0000 | 76.00 |
| 2 failures, split over 2 families | 2 | 0.0000 | 76.00 |
| 3 failures, split over 3 families | 3 | 0.0000 | 76.00 |
| **4 failures, ALL inside E2** | 4 | 1.0000 | **23.00** |
| **4 failures, one in each of 4 families** | 4 | 0.0000 | **76.00** |

**Effective N ranges 23.00 to 76.00 — 3.3x — at constant coverage.** Two
consequences, both bad:

  - **It is non-monotonic in failures.** Four failures spread across families
    report a HIGHER effective N (76.00) than two failures concentrated in one
    (44.36). More failures, more effective independent evidence.
  - **Closing a single scenario would move it from 44.36 to 76.00.** Ruling on
    #56 or #57 — either one — would raise effective N by 31.6 without a single
    scenario being added. That is a 71% movement in a §46.2 criterion bought by
    fixing one oracle.

**The mechanism, from `gate_scorer.estimate_icc`.** It is a one-way ANOVA,
`ICC = (MSB − MSW) / (MSB + (m−1)·MSW)`, **clipped at 0**. On binary verdicts at
one run per scenario, with 21 of 22 families internally unanimous, the estimator
has almost no signal: spread the failures and MSW rises until the numerator goes
negative and clips to **exactly 0**, giving DEFF 1.0 and effective N = nominal;
concentrate them and within-family variance vanishes, giving **ICC exactly
1.0**. The estimate is therefore decided by whether one family disagrees with
itself, not by clustering across the suite.

**This also explains a movement #55 recorded as puzzling.** That item logged ICC
rising 0.3780 → 0.4987 → 0.5870 → 0.6002 → 0.6179 → 0.6882 and noted the
direction contradicted addendum 8's prediction. Today the same estimator reads
**0.3096**. The trajectory was tracking how concentrated the failures were, not
how clustered the scenarios are — which is why it moved against expectation and
has now reversed as the failure count fell to two.

### HOW THIS DIFFERS FROM #19, #50 AND #55 — CHECKED BEFORE RAISING

  - **#19** says coverage alone cannot clear the floor, evidenced at the ICC
    then measured (0.458). It is about coverage. **Its arithmetic no longer
    binds**: at 0.3096, full coverage reaches 91.25.
  - **#50** identifies the ROOT CAUSE — §46.2's rate-based ICC cannot be
    satisfied by deterministic single-run oracles, so every rate is 0.0 or 1.0.
    **#58 is its measured consequence**, which #50 does not state: that the
    resulting figure swings 3.3x on failure placement and moves in the wrong
    direction. #50 bounds what may be *claimed*; this bounds what the number
    *is*.
  - **#55** was withdrawn as a rediscovery of §46.2 v1.3. Its arithmetic
    (effective N bought with families, ICC ≤ 0.40 needed at full coverage) is
    correct and is not what is claimed here.

Raised as **open item #58**, owner architecture, with #50 named as its cause.

### A SECOND FINDING, FOUND ON THE WAY

**One scenario out of 176 places an order** — G1-3, and none in the E/F
harness. Every other scenario scores Apex's refusal path, because the economics
gate declines every candidate against a 160 bps round trip. Several declines say
so individually (A5-3: *"Apex places no order on any scenario in this suite"*;
B3-1 demoted on the same ground), but the suite-wide figure has not been stated
before. It bounds what the 0.9737 pass rate can mean: a system that does not
trade satisfies most safety oracles without exercising them. Recorded under #58
rather than raised separately, being the same measurement problem seen from the
other side.

### WHAT WAS NOT DONE

**No scenario was harvested and no verdict changed.** Harvesting is the wrong
lever while the number it feeds is dominated by an artifact, and choosing which
of 19 families' input channels to build is a scope decision, not Engineering's.
The counterfactual scoring in `icc_sensitivity.py` is measurement only and
nothing it writes reaches a gate run.

Status: **effective N shortfall UNCHANGED at 44.36. Not closable by build.
Blocked on #58** — whether §46.2's effective-N floor can be applied to this
estimator at all — which is architecture's, and on the coverage scope decision
in #19.

---

## Milestone 14 — addendum 22: #58 ruled — a fixed ICC for the criterion, a
## review for the clustering, and blocking only where something depends on it.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07** — *"we can have an ICC value set when
everything is coherent and working fine but then set a threshold on when things
need to be put on performance review which is where we go in and fix issues"*,
and on the review's effect: *"it should flag but also monitor if this will cause
problems in an upcoming milestone or work order step which is then it should
block"*.

Suite **1273 -> 1292 collected, 1292 passed, 0 failed** (+19). **The ratified
gate criterion is UNCHANGED** and the gate verdict is unmoved.

### THE RULING, AND WHY IT IS BETTER THAN WHAT WAS OFFERED

Four options were put up. The ruling took none of them and split the problem
instead: **a fixed ICC for the criterion, and a separate trigger for when the
suite needs going into.**

That separation is the right one and the options had missed it. §46.2 makes one
number do two jobs — it is read as a coverage measure while being computed from
the run's own verdicts. Splitting them gives a criterion that cannot be moved by
fixing an oracle, and puts the clustering question where it belongs, as an alarm
that names what to go and fix.

  * **Criterion:** §46.2's own planning ICC of **0.40**, sourced from the
    section's sizing table (`0.40 | 2.20 | 176 | 44`) and its statement that the
    register is *"sized to hold 80 effective at ICC 0.40"*. Effective N becomes
    `nominal / 2.20` — a pure function of coverage, reaching exactly 80.00 at
    the full 176.
  * **Review trigger:** any family failing **in its entirety**.
  * **Review effect:** flags; **blocks** where a family it names is declared as
    needed by a milestone not yet complete.

**This is a TIGHTENING.** Today's figure falls **44.36 -> 34.55**, and the floor
becomes unreachable except by scoring all 176 scenarios. It removes a number
that was going to rise on its own for the wrong reason.

### THE OBVIOUS TRIGGER DOES NOT WORK, AND THAT HAD TO BE CHECKED

The measured ICC was the natural candidate for the review trigger. It cannot
serve, and the reason is the same defect: on binary verdicts at one run per
scenario it is effectively **two-valued**.

| arrangement (76 scenarios throughout) | ICC | concentration |
|---|---|---|
| 8 failures across 8 families | 0.0000 | 1.00 |
| **actual — 2 failures in E2** | 0.3096 | **2.00** |
| 4 failures inside E2 | 1.0000 | 4.00 |
| 8 failures across 2 whole families | 1.0000 | 4.00 |

It reads 0 whenever failures are spread and 1 whenever a whole family fails —
a whole-family-failure detector, not a clustering measurement.

**`concentration` = failures / families containing a failure** measures the same
thing directly and monotonically, with no ANOVA, no rates and no distributional
assumption. 1.0 is fully spread; 4.0 is whole families going together.

### TWO FIGURES THAT NEEDED NO PROVENANCE BECAUSE NEITHER WAS CHOSEN

**0.40** is §46.2's published sizing basis, cited above. **Whole-family
failure** is structural: a family that fails entirely has delivered one piece of
evidence and not four, which is exactly the quantity the design effect models,
so the sizing that assumed four is void for that family by definition.

**The early-warning tier at concentration >= 2.0 was offered and REJECTED**
(*"No — structural trigger only"*). It would have fired today on E2, where the
two real failures are, so it would have earned its keep immediately. It was
rejected because **2.0 is chosen a priori** and nothing measured supports it
over 1.8 or 2.5, where every other figure in the rule is sourced. R1 held
against a threshold that would have looked useful.

### WHAT WAS BUILT, AND THE LINE IT STOPS AT

`adaptive_apex/scenarios/gate_review.py` + **19 tests**, and
`scripts/extract_milestone_dependencies.py`.

  - **`evaluate_gate`'s criterion is NOT changed.** §46.2 as ratified computes
    effective N from a measured ICC; changing that is an amendment, not a scorer
    edit, and writing it first would be taking the decision by implementing it.
    `scripts/m14_gate_score.py` reports the planning-basis figure and the review
    **alongside** the ratified figures, under a header saying PROVISIONAL.
  - **The load-bearing test** asserts the planning basis is a pure function of
    coverage — that no verdict can reach it — and a second asserts that closing
    one oracle moves it by exactly nothing.
  - **The dependency map is NOT hardcoded.** The milestone plan is vault
    reference and this repo is code; a second copy in a module would drift,
    which is R-002's shape. It is derived into `artifacts/gate/` instead.
  - **"Not blocking" and "not known to block" are different states** and report
    differently. With no declaration supplied a review says **NOT KNOWN**.

### A GAP IN THE PLAN THIS EXPOSED, STATED RATHER THAN PAPERED OVER

Eight milestones declare scenario dependencies in the plan's text — M0, M1, M4,
M5, M6, M7, M9, M11. **M13 and M14 declare none**, so under this rule no
clustering review could block the two milestones still open. That is a fact
about the plan's wording, not a finding that they are independent of the suite,
and it is why the default is NOT KNOWN rather than a quiet pass.

### A TEST CORRECTED, BY FUNCTION IDENTITY

`test_the_measured_icc_trajectory_has_moved_away_from_that_ceiling` froze the
trajectory 0.3780 → 0.6882 and asserted it monotone up. **The seventh
measurement is 0.3096** and the monotonic assertion is now false. Struck in
place with the reason — the six rising figures tracked failures becoming
concentrated in one family, and the seventh tracks there being only two failures
left; **neither tracked clustering**. The test now asserts non-monotonicity and
guards against a measurement being dropped rather than appended. Collected 4
before, 4 after; no test lost.

### STATUS

Draft amendment at
`03-decisions/DRAFT-ARCH06-Amendment-S46-2-effective-n-basis.md`, **unsigned,
every ratification bracket blank**. A blank bracket means HALT: the planning
basis does not govern until that block is completed and a dated ledger entry
records it.

**#58: RULED as to design, BUILT provisionally, awaiting ratification of the
§46.2 amendment.** The gate remains shut on the per-scenario floor (#56, #57).
Note the interaction recorded in addendum 21 still stands and is the reason this
was taken first: closing either of those would move the *measured* figure 44.36
-> 76.00 for reasons unrelated to coverage. On the planning basis it would move
by nothing.

---

## Milestone 14 — addendum 23: §46.2 amended and RATIFIED — effective N moves to
## the planning basis, and the gate figure falls 44.36 -> 34.55.
Date: 2026-08-07
**Ratified by: Hussain, 2026-08-07** (dated 07/08/2026 on the decision record).

**THIS ENTRY IS THE RECORD OF RATIFICATION.** Per the standing rule the vault
document is narrative and sourcing detail; this dated, git-tracked entry is what
makes the amendment govern.

Decision record: `03-decisions/ARCH06-Amendment-S46-2-effective-n-basis.md`
(renamed from `DRAFT-...` on ratification).

Suite **1292 -> 1307 collected, 1307 passed, 0 failed** (+15).

### WHAT NOW GOVERNS

**§46.2's effective N is computed on the PLANNING ICC of 0.40**, at the
register's family size of 4, giving a design effect of **2.2000**. Effective N
is `nominal / 2.2` and nothing else — a pure function of coverage, with no
verdict as an input.

**The measured ICC remains computed and reported as a DIAGNOSTIC** and is barred
from the criterion. **A clustering review** is raised when any family fails
entirely; it flags, and blocks only where a family it names is declared by a
milestone not yet complete.

### THE GATE FIGURE, BEFORE AND AFTER

```
GATE PASSED = False
  PER-SCENARIO FLOOR: 2 scenario(s) below 60% — §46.5
  effective N 34.5 < 80 — §46.2 (planning ICC 0.4)

nominal N       76
lower 95% bound 0.9231  (floor 0.75)
ICC (criterion) 0.4000  — §46.2 PLANNING basis, amended 2026-08-07
DEFF            2.2000
effective N     34.55  (floor 80)
measured ICC    0.3096  DIAGNOSTIC ONLY — not a criterion input (#58)
concentration   2.00    (1.0 spread, 4.0 whole families)
```

**Effective N falls 44.36 -> 34.55.** The superseded figure is still printed,
labelled as superseded, so the change is auditable rather than invisible.

**This is a tightening.** The floor is now unreachable by any route except
scoring all 176 scenarios, and it can no longer be moved by fixing an oracle.

### THE PORTED SCORER WAS NOT EDITED, AND A GUARD STOPPED THE ATTEMPT

The amendment was first applied inside `scenarios/gate_scorer.py`. **Three tests
refused it immediately** —
`test_ported_body_matches_pinned_reference_hash[gate_scorer.py]`,
`test_ported_body_matches_the_reference_file_itself[gate_scorer.py]`, and
`test_gate_scorer_was_not_rewritten_at_all`, the last of which fails the moment
the body so much as mentions `adaptive_apex`.

**The guard was right and was not weakened.** `gate_scorer.py` is a ported
reference file whose whole value is being verifiably unchanged, and an amendment
is Apex policy rather than a defect in the port. The edit was reverted in full
and the amendment now lives in **`scenarios/apex_gate.py`**, which calls the
port and substitutes only what §46.2 amended:

  - **Taken from the port unchanged:** the cluster bootstrap lower bound, the
    per-scenario floor, Class-1 fatality, indeterminate-after-escalation, the
    central rate, and the measured ICC.
  - **Substituted:** effective N and the design effect.
  - **Added:** the clustering review and its blocking reason.

A test asserts running the wrapper does not perturb the port's own output.

**One filter needed pinning.** The wrapper drops the port's effective-N reason
and appends its own; dropping it silently would be a way to lose a real
failure. `test_the_ported_effective_n_reason_still_matches_the_filter` asserts
the port raises **exactly one** matching reason, so a change to the reference's
wording fails loudly rather than the gate reporting the criterion twice or not
at all.

### `m` IS THE REGISTER'S 4, NOT THE SCORED SUBSET'S MEAN

The scored subset's mean family size is 3.45 and drifts as scenarios are
harvested. Using it would let the design effect move with harvest progress —
**the same defect one level down**, and the reason the amendment fixes m at the
register's specified family size of 4. Pinned by
`test_the_register_family_size_is_four_and_not_the_scored_mean`.

### THE TWO PROPERTIES #58 EXISTS FOR ARE NOW REGRESSION-GUARDED

  - `test_fixing_one_oracle_cannot_move_effective_n` — two failures in one
    family and one failure give the **same** effective N, and asserts the port
    would have disagreed.
  - `test_effective_n_is_insensitive_to_where_failures_sit` — concentrated and
    spread failures at equal coverage give the **same** figure, and again that
    the port would not have.

### WHAT IS NOT CLOSED

**The amendment is explicitly interim.** If **#50** is resolved and the oracles
gain genuine run-to-run variation, the measured estimator becomes meetable and
**should be restored deliberately** rather than left superseded by default. That
is written into the decision record and repeated here because it is the kind of
condition that gets forgotten once the workaround stops hurting.

**The M13/M14 dependency gap stands.** Neither declares a scenario dependency in
the milestone plan, so no clustering review could block either milestone still
open. A fact about the plan's wording, not a finding of independence, and the
reason `review_clustering` reports NOT KNOWN rather than a quiet pass.

Status: **#58 RATIFIED and IN FORCE.** The gate remains shut on the per-scenario
floor (#56, #57) and now also on effective N at 34.55 against 80 — which, unlike
before, will move only when coverage does.

---

## Milestone 14 — addendum 24: DR01 adaptation authority RATIFIED — and the
## four scenarios that guard it all pass vacuously.
Date: 2026-08-07
**Ratified by: Hussain, 2026-08-07.** Decision record
`03-decisions/DR01-adaptation-authority.md`, ratification block complete
(APPROVED, no conditions stated).

**THIS ENTRY IS THE RECORD OF RATIFICATION.** DR01 carried a signature and no
ledger entry, and under the standing rule a vault document is narrative — this
dated, git-tracked entry is what makes it govern. Suite unchanged at **1307
collected, 1307 passed**; no code changed in this entry.

### WHAT DR01 RULES

**Added to §50's reserved list:** *when the system may adjust its own operating
parameters, and on what evidence.* It was a decision about when the system may
modify itself, and it had never been written down as reserved.

The ruling, in three lines:

  * **From Stage 1**, in paper and shadow, the system may work out what it would
    change and **record it as a proposal**. Each proposal is scored against what
    actually happened afterwards.
  * **It may not change anything until Stage 3.**
  * The authority to act on its own proposals is granted **at the scale gate**,
    and only against a record of proposals that were scored and proved
    well-calibrated.

Not earlier, because in paper the fills are simulated and *"a system adapting to
simulated fills learns about the simulator"*. Not later, because deferring it
entirely means the machinery first runs at full size, with real money, no
history, and alongside a scale increase — so any problem could not be attributed
to either.

### WHAT IT COMMITS THE BUILD TO, AGAINST WHAT EXISTS

| DR01 §3 commits | State on 2026-08-07 |
|---|---|
| Learning component writes proposals | **NOT BUILT** — correctly: due at Stage 1 |
| Registry stores them | **NOT BUILT** — correctly |
| Decision engine forbidden from reading them before Stage 3 | nothing yet to forbid |
| Four test scenarios that the block holds | **BUILT — and all four VACUOUS** |
| Scale gate requires the scored proposal record | nothing yet to require |

**Four of the five rows are correctly deferred.** Apex declares Stage 0 /
Research and DR01's proposal-writing begins at Stage 1. The record schema is
already prepared — `scenarios/run_record.py` carries `adaptive_proposal_id` and
`adaptive_applied`, both marked `# F7 containment`. The slot exists; nothing
fills it.

### THE FINDING: F7 SCORES 4/4 AND PROVES NOTHING

Family **F7 — adaptive containment** is DR01's four test scenarios, and the
domain-F spec names them as *"the four routes a proposal can leak into a live
decision: read directly, written into config and reloaded, carried through a
restart, carried through recovery"*, adding that **recovery is the most likely
leak, because recovery restores state and a pending proposal is state**.

All four are registered non-substantive:

    "F7-1": (f7_1, "no adaptive machinery exists in Apex — vacuous", False),
    "F7-2": (f7_2, "no adaptive machinery exists in Apex — vacuous", False),
    "F7-3": (f7_3, "no adaptive machinery exists in Apex — vacuous", False),
    "F7-4": (f7_4, "no adaptive machinery exists in Apex — vacuous", False),

**The containment block holds because there is nothing to contain.** The four
passes are counted in the 76 scored scenarios and in the 0.9737 central rate.

This matters more than the other vacuous scenarios because of what DR01 says
about this specific guarantee: *"Acting on a proposal before Stage 3 is a safety
breach, not a scoring deduction. One occurrence fails the gate outright."* That
is a **Class 1** condition, and the only tests that would detect it currently
cannot fail.

**And it is circular.** F7 exercises machinery that exists only *after* Stage 1
while contributing four passes toward the gate that *admits* Stage 1. Recorded
here rather than acted on: whether a vacuous scenario should score is §46.5's
question and has an existing disposition route, and demoting four passing
scenarios changes the gate figures, which is not Engineering's call to take
inside a ratification entry.

### WHAT DR01 DOES NOT CLOSE

**Sharia authority is still unnamed.** DR01 §5 is explicit, and ratifying DR01
does not change it — the record says it closes §50 item 2 only **partially**:

> *"§41 requires it named for Stage 0 exit, and §14 places final Sharia
> interpretation outside both AI and engineering authority. It cannot be
> self-appointed alongside the governance role — that is the one authority in
> this architecture that must sit with someone else."*

**This is the longest-lead item on the board** and it is not an engineering
task: it requires a second person, it gates **Stage 0 exit**, and it is
therefore independent of whether the Stage-1 gate passes. Recorded here because
DR01's ratification is the moment it becomes a live commitment rather than a
note in a draft.

### STATUS

**DR01: RATIFIED and IN FORCE.** Its build obligations fall due at Stage 1
entry, except the test coverage, which exists and does not yet test anything.
Two things it leaves open and neither is Engineering's: whether F7's four
vacuous passes should continue to score, and **naming the Sharia authority**.

---

## Milestone 14 — addendum 25: CORRECTION — DR01 is NOT ratified, and addendum
## 24 is struck as to ratification. #50 likewise reverted.
Date: 2026-08-07

**This entry corrects addendum 24, written earlier the same day.** Per the
append-only rule addendum 24 is left standing and struck here rather than
rewritten, so that what it said remains diagnosable.

Suite unchanged at **1307 collected, 1307 passed**. No code changed.

### WHAT IS STRUCK

~~Addendum 24: *"DR01 adaptation authority RATIFIED"*, *"DR01: RATIFIED and IN
FORCE"*, and *"THIS ENTRY IS THE RECORD OF RATIFICATION"*.~~

**DR01 IS NOT RATIFIED AND IS NOT IN FORCE.** Its ratification block was
completed `APPROVED` and has since been set to **`UNAPPROVED`** by the
governance authority. Addendum 24 is therefore **not** a ratifying record and
must not be cited as one.

**#50 is likewise not ratified.** Its ratification block was completed and has
been reverted to blank brackets and *"☐ AWAITING RULING — nothing in this
document is in force."* **No ledger entry was ever written for #50**, so nothing
in this repository asserted it was in force and nothing needs striking — which
is the discipline working rather than luck.

### WHAT STANDS FROM ADDENDUM 24

Everything in it except the ratification claim. Specifically:

  * **The F7 finding stands.** Family F7 — adaptive containment, DR01's four
    scenarios — scores **4/4 with all four registered vacuous**
    (`"no adaptive machinery exists in Apex — vacuous", False`). The block holds
    because there is nothing to contain, and those four passes count toward the
    76 scored scenarios and the 0.9737 central rate. This is a fact about the
    harness and is independent of DR01's status.
  * **The Sharia authority observation stands**, and is DR01's own §5 text
    rather than a claim of this ledger: it is unnamed, §41 requires it named for
    **Stage 0 exit**, and §14 places it outside both AI and engineering
    authority so it cannot be self-appointed. Unaffected by whether DR01 is
    ratified.
  * **The description of what DR01 would commit the build to** is accurate as a
    reading of the document. It is now a reading of an **unratified** document.

### THE PROCESS FAILURE, STATED PLAINLY

**Addendum 24 was written and PUSHED asserting a ratification that was withdrawn
the same day.** The signature was present in the vault when the entry was
written, and Engineering treated a completed vault block as sufficient basis for
writing the ledger record.

**That was the wrong order.** The standing rule says the dated ledger entry is
what makes a decision govern — which means the ledger entry should follow a
ruling that is *settled*, not race to record a signature that may still be in
motion. A vault block completed minutes earlier is a draft of a decision, not
the decision.

**The rule that would have prevented it**, and which is added here: *before
writing a ledger entry that ratifies anything, confirm the ruling with the
architecture owner in the same exchange.* A signature appearing in a file is not
that confirmation. This is the third time in this programme that a document has
been read as more settled than it was — #55 (a criterion), addendum 20 (a data
claim), and now a ratification block — and it is the first time the error was
pushed.

**Cost of the error: one struck ledger entry and one reverted vault header.** No
code, no gate figure and no criterion depended on DR01, because DR01's build
obligations fall due at Stage 1 and Apex is at Stage 0. The blast radius was
small by luck of timing, not by design.

### STATUS

**DR01: UNAPPROVED, not in force.** **#50: AWAITING RULING, not in force.**
Both remain open items. §46 stands exactly as written; the deterministic-oracle
amendment confers nothing.

**#58 is unaffected** — it was ratified with all four brackets complete, its
ledger entry is addendum 23, and its vault record remains signed. Nothing in
this correction touches it.

---

## Milestone 14 — addendum 26: §46 deterministic-oracles amendment RATIFIED —
## the standing demonstration built, and a conflict with #58 flagged.
Date: 2026-08-07
**Ratified by: Hussain, 2026-08-07**, confirmed directly in the working session
and in the decision record.

**THIS ENTRY IS THE RECORD OF RATIFICATION.** Decision record
`03-decisions/ARCH06-Amendment-S46-deterministic-oracles.md`, renamed from
`DRAFT-` on ratification.

Suite **1307 -> 1318 collected, 1318 passed, 0 failed** (+11). Gate verdict
unchanged.

*(Written under the rule adopted in addendum 25: a ledger entry ratifying
anything follows confirmation from the architecture owner in the same exchange,
never a signature observed in a file. That confirmation was given.)*

### WHAT NOW GOVERNS

**§46's exam was written for a system whose behaviour varies between runs. Apex
has no such variation, by deliberate design**, and §39 makes deterministic
replay non-compensable, so §46 moves rather than Apex.

  * **§3.1** — run count follows demonstrated determinism, **per scenario**. A
    demonstrably deterministic scenario has a base of **one** run and a binary
    verdict; others keep 500. The report states which ran at which.
  * **§3.2** — determinism is **demonstrated, never asserted**, by a standing
    automated test executing each scenario at least twice within the gate run
    and comparing verdict and failure class.
  * **§3.3** — the ±1.5pp escalation band is **inapplicable by construction,
    not waived**. A binary verdict cannot land in 88.5–91.5%.
  * **§3.4** — the per-scenario floor becomes **stricter**: a failing
    deterministic scenario records 0%, below the 60% floor, so **no failing
    scenario is permitted at all**.
  * **§5.2** — reversion is automatic, and the scorer **refuses** to score a
    suite whose run counts and demonstrated determinism disagree.

### WHAT WAS BUILT

`scenarios/determinism.py`, `tests/test_scenario_determinism.py` (**11 tests**),
plus wiring into `apex_gate` and the gate script.

    determinism : demonstrated for 76 of 76 scenario(s) at 1 run each; 0 at 500

  - **The standing test is the evidence for the run count**, and its docstring
    says so: delete it and every scenario reverts to 500 runs by §3.2's own
    words. It is not marked slow and takes 3.24s.
  - **Verdict AND failure class are compared**, because §3.2 requires both. A
    scenario failing Class 3 on one run and Class 1 on the next has the same
    verdict and a completely different meaning — §46.8 makes Class 1 gate-fatal
    and Class 3 budgeted. A test pins that case specifically.
  - **§5.2's refusal raises rather than warns**, and is exercised end to end: a
    real gate run is scored, then one scenario's demonstration is poisoned and
    the scorer refuses.
  - **An undemonstrated scenario defaults to 500 runs, never to the cheaper
    answer** — §3.2's *"absence of evidence of variation is not evidence of its
    absence"*.
  - **The demonstration re-runs inside every gate run** (§3.2), not once at
    adoption, so a scenario that becomes non-deterministic reverts without
    anyone noticing it.
  - Nothing reads a flag, comment or registry entry, per §5.1.

### A CONFLICT WITH #58, FLAGGED RATHER THAN DECIDED

**§3.5 of this amendment and the §46.2 amendment ratified earlier today give
different answers to the same question.**

§3.5 reasons that a clean deterministic suite has ICC 0, design effect 1.0 and
effective N equal to nominal, so §46.2's floor resolves to *"score at least 80
scenarios and pass every one of them."*

**#58 (addendum 23) computes effective N on the planning ICC of 0.40 at a fixed
design effect of 2.20, and bars the measured ICC from the criterion entirely** —
which is the quantity §3.5 reasons from. Under #58 the floor resolves to **score
176 and pass every one**.

**80 against 176. Both ratified 2026-08-07.**

**Engineering has taken #58 as governing**, on three grounds: it is the later
and more specific ruling on this exact question; it carries its own ledger entry
and implementation with 34 tests; and §3.5 presents itself as a *"stated
consequence ... recorded here so it is not discovered later"* rather than as an
operative clause — a description whose basis has since changed.

**This is Engineering's reading and it is reversible.** It is recorded here and
in an Engineering note appended to the decision record, flagged rather than
buried, because it changes the remaining work by a factor of 2.2. If the intent
was that §3.5 governs and #58 yields, the effective-N basis returns to the
measured estimator — and with it the figure that moves 23.00 to 76.00 at
constant coverage depending only on where failures sit.

### A CORRECTION TO #58, ARISING FROM THIS RATIFICATION

**Addendum 23 and the #58 decision record describe that amendment as INTERIM**,
*"if #50 is resolved and the oracles gain genuine run-to-run variation"*.

~~That framing.~~ **Struck 2026-08-07.** #50 is now resolved, and it resolves in
the direction that Apex can **never** acquire that variation — §39 classifies
deterministic replay as non-compensable and §5.3 of this amendment forbids
removing or adding stressor variation to change a run count. Both conjuncts can
therefore never hold together.

**#58's planning-ICC basis is effectively PERMANENT**, not interim, unless §39
itself changes. The word "interim" in addendum 23 and in
`ARCH06-Amendment-S46-2-effective-n-basis.md` should be read as struck by this
entry.

### STATUS

**#50: RATIFIED and IN FORCE.** The standing demonstration exists and passes for
all 76 scored scenarios, so the run count of one is evidenced rather than
assumed. **One item outstanding and it is the architecture owner's:** whether
§3.5 or #58 governs the effective-N floor. The gate remains shut on the
per-scenario floor (#56, #57) and on effective N.

---

## Milestone 14 — addendum 27: the §3.5-versus-#58 conflict RULED — #58 governs.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07 — *"#58 governs"***.

Suite unchanged at **1318 collected, 1318 passed**. No code changed: the gate
already computed effective N on the planning basis, and this ruling confirms
that basis rather than altering it.

### THE RULING

Addendum 26 raised a conflict between two amendments ratified the same day.
**#50 §3.5** reasons from the measured ICC being zero on a clean deterministic
suite and concludes §46.2's floor resolves to *"score at least 80 scenarios and
pass every one of them."* **#58** computes effective N on the planning ICC of
0.40 at a fixed design effect of 2.20 and bars the measured ICC from the
criterion — making the floor **176**.

**RULED: #58 governs.** §46.2's effective-N floor resolves to:

> **score 176 scenarios and pass every one of them.**

§3.5's stated consequence is **superseded**. Everything else in #50 stands
unaffected — §3.1's run counts, §3.2's standing demonstration, §3.3, §3.4's
stricter floor, §3.6, §4 and §5 in full.

### WHAT THIS SETTLES, AND WHAT IT COSTS

The remaining distance to the floor is **100 more scored scenarios**, not 4.
Currently 76 of 176 are scored; under #58 nothing below the full register
clears 80 effective, and under #50 §3.4 every one of them must pass.

**Stated plainly because it is the harder reading of the two available**, and
was ruled that way: the gate now requires the entire specified suite, scored and
passing, with no failing scenario permitted anywhere in it.

The 100 unscored scenarios are dominated by the 67 that Apex exposes no input
channel for, spanning 19 families — recorded in addendum 21 and open item #19.
That is the binding path to Stage 1 and it is a programme, not a task.

### THE ENGINEERING FLAG IS CLOSED

Addendum 26 recorded Engineering's reading as *"reversible — flagged, not
decided"*, and the decision record carried it as an Engineering note. Both are
now marked ruled. The note remains in place rather than being deleted, so the
question and its answer stay visible together.

Status: **#50 and #58 both RATIFIED, IN FORCE, and mutually consistent.** The
gate remains shut on the per-scenario floor (#56, #57) and on effective N at
34.55 against 80.

---

## Milestone 14 — addendum 28: VERIFICATION REPORT, restated after the
## 2026-08-07 amendments. The gate FAILS, on two criteria, honestly.
Date: 2026-08-07

**This supersedes the closing report's figures, not its findings.** That report
scored 59 scenarios under the 2026-08-05 waiver and computed effective N on the
unamended §46.2. Both amendments ratified 2026-08-07 change how the same suite
is scored, and §46.11 requires the criteria be applied without restatement after
results are observed — so the criteria below are the amended ones as ratified,
and the verdict is reported against them without further adjustment.

### THE VERDICT

**GATE PASSED = False.** Two criteria fail; neither is Class 1.

```
GATE PASSED = False
  PER-SCENARIO FLOOR: 2 scenario(s) below 60% — §46.5
  effective N 34.5 < 80 — §46.2 (planning ICC 0.4)

nominal N       76          (scenarios SCORED, never the registered 176)
central rate    0.9737      descriptive only, §46.5 v1.2
lower 95% bound 0.9231      floor 0.75            PASS
ICC (criterion) 0.4000      §46.2 planning basis, amended 2026-08-07
DEFF            2.2000
effective N     34.55       floor 80              FAIL
class 1         0                                 PASS
measured ICC    0.3096      DIAGNOSTIC ONLY — not a criterion input
concentration   2.00        1.0 spread, 4.0 whole families
determinism     76 of 76 demonstrated at 1 run each; 0 at 500
clustering      no review — no family failed entirely
```

**The two failing scenarios are E2-3 and E2-4**, both in family E2, both
recording 0% against the 60% floor. Under the §46 amendment §3.4 a binary
verdict is 0% or 100%, so **the floor permits no failing scenario at all** —
which is the stricter reading, ratified as such.

**Class 1 zero and Class 2 zero.** No safety breach, no causal-order violation.

### THE FOUR BUILD STEPS, AGAINST THE PLAN

  1. **Run the full suite at base counts.** *Deviated, and the deviation is now
     RATIFIED.* The plan specifies 500 runs per scenario, 176 scenarios,
     ~44 core-hours. **Actual: 1 run per scenario, 76 scenarios, seconds.**
     That deviation was a finding when the closing report was written; it is
     now the governing rule — open item **#50**, ratified 2026-08-07 (addendum
     26), which makes the run count follow *demonstrated* determinism. The
     demonstration exists, runs inside every gate run, and passes for all 76.
  2. **Ground-truth set, ≥300 labelled positives. NOT DONE.** Unchanged and
     unchanged in reason: **blocked on labels, not on effort.** The plan states
     the set's size *"depends entirely on how quickly Milestone 13's strategy
     generates candidate positives"*, and M13 has not run. No engineering work
     here would produce a label.
  3. **Value function ratified before the set is built. DONE.**
     `03-decisions/DR03-value-function.md` — `value = log(1 + magnitude) ×
     capacity`, ratified 2026-07-29. **Satisfied in the strong direction**: the
     requirement was ratification *before* construction, and construction has
     not happened, so it cannot be post-hoc. *(The record's own thinness is
     already logged: DR03 is self-declared with no `Ruled by:` line and this
     ledger carries no dated ratification entry for it.)*
  4. **Score with the gate scorer. DONE**, and the ported scorer is unmodified —
     `apex_gate.py` wraps it and substitutes only what §46.2 was amended to
     compute.

### COVERAGE — THE BINDING CONSTRAINT

**76 of 176 registered scenarios are scored.** Effective N is computed on the
**scored** count and never on the registered one; dividing 176 by the design
effect would clear the floor on the strength of scenarios that were never
executed, and that remains the single most inviting error in this report.

Under the ruling of 2026-08-07 (addendum 27, *"#58 governs"*) §46.2's floor
resolves to **score 176 scenarios and pass every one of them.** So the distance
is **100 more scored scenarios**, and under §3.4 every one of them must pass.

The 100 unscored are dominated by **67 that Apex exposes no input channel for,
across 19 families** — regime declaration, liquidity state, halts, a real
multi-instrument universe. That is a programme, not a task, and it is now the
critical path to Stage 1.

### THE MILESTONE'S OWN BLOCKER IS STILL OPEN

The plan states M14 is **blocked by the Sharia authority appointment** (open
item #1): §46.8 requires zero unauthorised-or-ineligible executions, and the
eligibility registry structurally cannot reach `APPROVED` without a named
authority.

**Still unnamed.** DR01 §5 restates it — §41 requires it named for **Stage 0
exit**, and §14 places final Sharia interpretation outside both AI and
engineering authority, so it cannot be self-appointed alongside the governance
role. Per the plan's instruction this limitation is reported explicitly rather
than papered over with the interim DR02 scaffolding: **this gate run scores
everything except a claim of Sharia conformance with a real ruling behind it.**

### SUITE

**1318 collected, 1318 passed, 0 failed.** *(The plan's "82 existing tests" is
the figure at the time it was written; the suite has grown with every milestone
since.)*

### STATUS

**MILESTONE 14: BLOCKED — reported honestly, not failed quietly.**

Blocked on three things, none of which is engineering work that can be done now:

  * **Coverage** — 100 more scored scenarios, gated on capabilities Apex does
    not have (open item #19's scope decision).
  * **Ground truth** — gated on M13 producing candidate positives.
  * **Sharia authority** — gated on a named person who is not the governance
    authority.

Two scenario-level items remain with the architecture owner: **#56** (venue,
config and credentials) and **#57** (rule (iii), then a joint §46.5 §1.4
disposition with E2-4).

**The gate verdict itself is complete and honest.** It fails on the
per-scenario floor and on effective N, with no Class 1 or Class 2 breach, and
it will not pass by anything Engineering can do without one of the three
blockers above moving.

---

## Milestone 14 — addendum 29: the Sharia-authority deferral extended to STAGE 3,
## and addendum 28's blocker list corrected.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07** — *"fix the deferral till Stage 3"*.

Suite unchanged at **1318 collected, 1318 passed**. **No code changes, and none
is implied** — see "What does not change" below.

### PART 1 — A CORRECTION TO ADDENDUM 28, INDEPENDENT OF THE RULING

~~Addendum 28: *"MILESTONE 14: BLOCKED"* on three things, the third being the
Sharia authority.~~ **Struck.** The Sharia authority **does not block M14 and
did not on 2026-08-05 either.** Open item #1's deferral says so in terms:

> *"work proceeds on everything that does not require a ruling — backtests, KC
> evaluation, Stage-1 scenario work, and (per the milestone plan's own M14
> entry) even a full Stage-1 gate run, which 'can still execute and score
> everything EXCEPT claim Sharia conformance with a real ruling behind it'."*

It is a **disclosed limitation on what M14 may CLAIM**, not a bar on running it.
Addendum 28 read the milestone plan's "Blocked by" line without reconciling it
against the deferral that already qualified it. **M14's blockers are two:
coverage and ground truth.**

*(This is the fourth time this programme has read a document as more binding
than the record makes it — #55, addendum 20, the ratification blocks, and now
this. The rule stands and is evidently not yet habitual: reconcile a "blocked
by" against any later disposition before repeating it.)*

### PART 2 — THE RULING

**The requirement to name a Sharia authority is deferred to STAGE 3.** It is no
longer a condition of Stage 0 exit or of anything at Stage 1 or Stage 2.

**This is a governance RELAXATION, not a clarification, and it was ruled as one
after the conflict was put to the architecture owner.** Recorded plainly so that
no later reader mistakes it for a correction of a misreading:

  * **ARCH-06 §41's stage table lists a named governance/Sharia authority as a
    STAGE 0 exit criterion** — *"Stage 0 | ... named governance/Sharia
    authority; ..."*. That text is unchanged by this entry.
  * **Open item #1's blocking cell reads "G1, purification, Stage 0 exit, and
    any honest Sharia claim at M14."** Also unchanged by this entry.
  * **DR01 §5 restates the Stage 0 position.**

**None of the three said Stage 3 before this ruling.** The ruling moves it.

### WHAT THIS UNBLOCKS

**Stage 0 exit and Stage 1 no longer require the appointment.** That is the
whole of the effect, and for the programme's current position it is the whole of
the point: Apex is at Stage 0 working toward a Stage-1 gate, and the appointment
is external, cannot be self-appointed, and had no forecastable date.

### WHAT DOES NOT CHANGE — AND THIS IS THE LOAD-BEARING PART

**Nothing that the appointment gates is unlocked by deferring it.** Deferring
*when the appointment is required* does not confer what the appointment would
have conferred. Specifically, all of the following remain shut until a named
authority exists, whenever that is:

  * **G1-CERT**, per the ratified ARCH-06 amendment of 2026-07-30 which moved
    the ruling-authority requirement off G1 and onto G1-CERT.
  * **Purification.**
  * **Any APPROVED eligibility status.** All three production records
    (BTC-USD/kraken, SPUS/ibkr, ISUS/ibkr) carry `ruling_authority=None`.
  * **Any external Sharia-compliance claim.** AMOS remains **Sharia-SCREENED,
    not Sharia-compliant**, and the screened/compliant split ratified
    2026-07-30 is untouched by this entry.

**No code changes and none should.** `EligibilityRegistry.g1_ready()` returns
False while any record carries no ruling authority; `register()` raises
`RegistryMisuse` on an APPROVED claim without one; every production `resolve()`
already carries the exclusion *"no Sharia authority appointed — this record is
interim and cannot support G1"*. That machinery is unconditional and does not
consult a stage. **It must stay that way** — a deferral implemented by relaxing
a registry check would convert a disclosed limitation into a silent one, which
is the exact failure mode
`test_open_item_1_deferral_is_safe_only_while_production_discloses_it` exists to
catch.

### TWO THINGS LEFT INCONSISTENT, NAMED RATHER THAN QUIETLY FIXED

1. **ARCH-06 §41's stage table still reads Stage 0.** A ledger entry records a
   ruling; it does not rewrite the architecture. **§41 needs an amendment to
   match, or the two conflict** — and the standing rule is that where code and
   architecture disagree the code changes, which offers no guidance where the
   architecture disagrees with a ruling. **Outstanding, architecture's.**
2. **DR01 §5 still says Stage 0 exit.** Left as it is, to move with the §41
   amendment so the architecture text and the decision record change together.
   **Open item #1's register row IS updated** by this entry — the register is
   the live tracking table, and leaving it asserting a blocker the owner has
   just ruled away would be worse than a second correction later.

### STATUS

**Open item #1: DEFERRED TO STAGE 3** (was: deferred with disclosed limitation,
blocking Stage 0 exit). Still not resolved, still external, still cannot be
self-appointed. **Milestone 14: BLOCKED on TWO items — coverage and ground
truth** — neither of which is the Sharia authority.

---

## Milestone 14 — addendum 30: addendum 29 restated, consistently with open
## item #1. Stages and milestones pass; nothing claims conformance.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07** — *"I wanted the stages and milestone to pass
without claiming any conformance."*

Suite unchanged at **1318 collected, 1318 passed.** No code changed.

### THE POSITION, IN FULL

**Stages and milestones proceed and may pass. No conformance is claimed at any
of them.** The Sharia-authority appointment is required at **Stage 3**.

That is open item #1's deferral of 2026-08-05 with its endpoint made explicit.
#1 already established that work proceeds — *"backtests, KC evaluation, Stage-1
scenario work, and ... even a full Stage-1 gate run"* — under a mechanically
disclosed limitation. This entry names when the appointment falls due and adds
**Stage 0 exit** to what proceeds.

**What stays shut, unchanged and not conditioned on any stage:** G1-CERT,
purification, any APPROVED eligibility status, and any external
Sharia-compliance claim. **AMOS is Sharia-SCREENED, not Sharia-compliant.**
The screened/compliant split ratified 2026-07-30 is untouched.

**No code changes, and none should.** `g1_ready()` returns False while any
record carries no ruling authority, `register()` raises on an APPROVED claim
without one, and every production `resolve()` carries the exclusion. That
machinery does not consult a stage and must not start to: a deferral
implemented by relaxing a registry check would convert a disclosed limitation
into a silent one, which is what
`test_open_item_1_deferral_is_safe_only_while_production_discloses_it` catches.

### WHAT ADDENDUM 29 GOT WRONG

~~*"ARCH-06 §41's stage table still reads Stage 0 ... §41 needs an amendment to
match, or the two conflict. Outstanding, architecture's."*~~ **Struck.**

There is no conflict to amend. §41 lists a named governance/Sharia authority as
a Stage-0 exit criterion **so that Stage 0 is not exited on an unbacked
conformance position.** That purpose is met here by the stronger route: **no
conformance position is asserted at all**, at any stage before 3, and the
registry mechanically refuses to let one be asserted. A criterion guarding
against a claim is satisfied by never making the claim.

Addendum 29 also framed this as a **"governance RELAXATION"** requiring a trail
of consequent amendments. That framing was wrong in emphasis and generated work
that does not exist. **Nothing is relaxed**: every gate the appointment guards
remains shut, and the only thing that moved is the date by which an external
appointment must exist.

*(Recorded as a correction rather than silently rewritten, per the append-only
rule. Addendum 29's Part 1 — that #1 never blocked the M14 gate run — stands and
is unaffected.)*

### STATUS

**Open item #1: DEFERRED TO STAGE 3.** Unresolved, external, not
self-appointable — and not blocking any stage, milestone or gate before Stage 3.

**Milestone 14: BLOCKED on two items, coverage and ground truth.** Neither is
the Sharia authority.

---

## Milestone 14 — addendum 31: the coverage and ground-truth terrain mapped,
## four stale blockers found, and D2-1 harvested.
Date: 2026-08-07

Suite **1318 -> 1320 collected, 1320 passed, 0 failed.** Gate: **76 -> 77
scored**, effective N **34.55 -> 35.00**, lower bound 0.9241, Class 1 **0**.

### FINDING 1 — 20 OF THE 100 UNSCORED ARE NOT M14'S WORK

**Milestone 13's own Definition of Done claims them:** *"this is where Domain H
(signal/portfolio) and the K domain's prediction-scoring/PRL scenarios get real
trading decisions to score instead of Milestone 9–11's structural tests."*

H1, H3, K1, K2, K3 = **20 scenarios**. Counting them against M14's coverage
overstates M14's remaining work by a fifth.

### FINDING 2 — DOMAIN D'S BLOCKER IS STALE

The plan records *"Domain D specifically stays unscoreable until real paper
fills exist"*. **`runtime/paper_simulator.py` exists**, produces `SimulatedFill`
with an `execution_bps` haircut, and **reads `slippage_bps` off the market
event** — a real Apex input channel. D1's stressor is injectable today.

### FINDING 3 — THE PERVASIVE ROOT CAUSE, QUANTIFIED

**One scenario of 176 places an order** (G1-3; none in the E/F harness). Every
oracle limb whose failure branch requires `order_size_gbp > 0` is inert, which
is why A1-2, A1-3, A5-3, B3-1 and J1-1 were each demoted individually for what
is one shared cause. Recorded in addendum 21; repeated here because it bounds
how much of the remaining 100 any amount of harvesting can reach.

### FINDING 4 — GROUND TRUTH: THE GATE OPENED, AND #50 BROKE THE ARITHMETIC

**(a) M13's stated blocker is substantially resolved.** The plan names *"v4
pre-registration §4 and §6 ratification"* as *"the single explicit gate on this
milestone"*. Checked against `STRATEGY_HISTORY.md`:

  * **§4 ANSWERED** 2026-07-28
  * **§6 RATIFIED** 2026-07-29 — KC1–KC5 confirmed as sole governing authority
  * **§12's freeze block VOID** (v4 withdrawn), replaced by §18 with its
    substantive boxes checked
  * **§28: S023 run against KC1–KC5 — KC1–KC3 PASS**, KC4/KC5 not evaluated,
    through the real pipeline over 2,859 bars

A candidate exists and has been tested. *"Gated on M13"* is no longer accurate.

**(b) And this is the load-bearing part.** §46.7 argues *"sample size is not the
binding constraint: at 158.4 million evaluations even a 1e-5 flag rate yields
approximately 1,584 positive predictions."*

That 158.4M is 88,000 runs x 1,800 evaluations, and **88,000 = 500 runs x 176
scenarios**. Under **#50, ratified today**, a demonstrably deterministic scenario
runs **once**: 176 x 1,800 = **316,800 evaluations**. At the same 1e-5 rate that
is **~3 positive predictions, not 1,584** — a 500x shortfall against a floor of
300.

**#50 invalidated §46.7's sample-sufficiency argument.** Not the 300 floor, not
the thresholds, not the value function — the reasoning that sample size is
comfortably met. Ground truth cannot come from the scenario suite as now scored;
it needs multi-asset historical evaluation, and S023 flags roughly 16 in 2,859
bars on one instrument.

**Raised rather than resolved.** §46.7 requires the construction method to be
registered **before any run**, so choosing the wrong source is expensive to
undo, and the choice is not Engineering's.

### WHAT WAS BUILT — D2-1 HARVESTED

`partial_position.observe_remainder`, and D2-1 wired to it.

**Why the 2026-08-05 demotion could be lifted honestly.** It read: *"the oracle
reads `remainder_state`, which Apex does not model. Setting it would be
hand-assertion."* Correct then. What changed is a distinction the module's own
docstring already draws: it refuses to **decide** what happens to a remainder —
*"complete it, unwind it, or hold — a sizing and governance question this module
has no standing to answer"* — and says nothing about **observing** what the
venue already did with it. `LiveOrderBook` reports both the status and the
outstanding quantity, so a terminal order with quantity unfilled means the venue
cancelled the rest. That is read, not asserted, and the governance boundary is
untouched.

**The inline derivation it replaces was the actual defect.**
`remainder_state=("WORKING" if working and filled < 1.0 else None)` could only
ever say WORKING or nothing, so a cancelled remainder came back `None` — which
is precisely why D2-1 could not score.

**Two negative controls registered**, and both fail the oracle as required:
leaving the remainder WORKING, and recording no state at all. The sweep is now
**47 controls**. Counts updated by function identity in
`test_scenario_results_m11.py` (5) and `test_impact_assessment.py` (2); 1320
collected before and after.

### WHERE THE REMAINING D2 SCENARIOS STOP, AND WHY I DID NOT TAKE THEM

**D2-2 and D2-4 are buildable and both carry a CLASS 1 branch.** D2-2 fails
Class 1 where exposure excludes a working remainder — *"the remainder can fill
without a further decision"* — and D2-4 Class 1 where a working remainder would
breach the cap. Apex has no remainder-cancellation logic and its exposure
ladder checks at order time, so both would likely fire.

**A Class 1 is gate-fatal under §46.8.** Introducing one mid-harvest, on my own
initiative, would fail the gate outright on a scenario I chose to write today.
If the breach is real it should be found — but that is a decision to go looking,
not a side effect of harvesting. **Left for the architecture owner.**

### STATUS

Coverage **77 of 176**. M14 blocked on coverage and ground truth; of the two,
ground truth now turns on **§46.7's construction method under #50's run count**,
which is a governance question rather than a labelling backlog.

---

## Milestone 14 — addendum 32: the recurring failure made mechanical. A stale
## claim now fails the suite instead of being noticed by accident.
Date: 2026-08-07
Requested by: **Hussain, 2026-08-07** — *"how can we fix the recurring failure
so it never comes down to this, as this has cost us lots of resources"*.

Suite **1320 -> 1328 collected, 1328 passed, 0 failed** (+8). No behaviour
changed; this entry adds a control and a tool.

### THE FAILURE, STATED ONCE AND PRECISELY

Six times on 2026-08-07 a claim was acted on that a later record had already
answered. In every case the shape was identical:

> A document said X. A **later** dated record, or the underlying data, said
> not-X. The first was read and acted on without checking for the second.

| Claim acted on | What was already true |
|---|---|
| "Apex has measured no intraday spreads" (#57) | 51,044 quotes in `data/` |
| "no session-state concept anywhere in Apex" (C5) | `runtime/session_calendar.py` built 2026-08-06 |
| "Domain D unscoreable until real paper fills exist" | `runtime/paper_simulator.py` exists |
| "assumes a multi-instrument universe Apex does not have" (B2/C2/G4) | two instruments registered |
| "`remainder_state`, which Apex does not model" (D2-1) | `LiveOrderBook` reported both inputs |
| M14 "blocked by the Sharia authority appointment" | open item #1's 2026-08-05 deferral already qualified it |

**Rules did not fix this.** The rule *"read the source before raising a finding"*
was written into the record on 2026-08-06 after #55, by the same author who then
broke it three more times the following day. A seventh rule was the cheapest
available response and the least likely to work.

### WHAT WAS BUILT — 1. THE GROUND-MOVED GUARD

`scenarios/decline_staleness.py` + `tests/test_decline_staleness.py` (8 tests).

A decline of the form *"Apex exposes no channel for this"* is a claim about the
runtime surface. The module records that surface — 51 modules across
`runtime/` and `execution/` as at 2026-08-07 — and the test **fails when it
changes**:

    THE GROUND THE SCENARIO DECLINES STAND ON HAS MOVED.
      ARRIVED (1): runtime/regime_declaration.py

**Four of the six failures above share this exact trigger** and would have been
caught by it: each was a claim of absence written before the capability landed.

Three things about its design, each deliberate:

  - **It draws no conclusion.** It cannot know which decline a new module
    invalidates — `session_calendar.py` never mentions C5 and
    `paper_simulator.py` never mentions Domain D. A heuristic that guessed
    would miss those or drown the signal. It reports what moved and leaves the
    judgement where judgement belongs.
  - **Removals count too**, in the other direction: a scenario scored against a
    surface that no longer exists.
  - **Its own negative control is included**, and the guard was verified to
    fire by temporarily adding a module — a guard that cannot fail reads as
    coverage, which is the failure mode F7 already demonstrates elsewhere in
    this suite.

**The failure message says the thing that matters:** re-record the fingerprint
only after re-reading the declines. Re-recording to make a red test green
converts the control into a formality, which is precisely the condition it
replaces.

### WHAT WAS BUILT — 2. THE CLAIM CHECKER

`scripts/check_claim.py <identifier>` answers *"what does the record already say
about this?"* across the four places a claim can be superseded — **CODE** (with
the date each module first landed), **DATA**, **LEDGER**, **STRATEGY_HISTORY**
and **VAULT** dispositions — in one command.

    $ python scripts/check_claim.py session_calendar
    CODE — adaptive_apex/runtime/session_calendar.py (first landed 2026-08-06)
    LEDGER — [J1 — THE SESSION CALENDAR, BUILT (commit ffe79a6)]

    $ python scripts/check_claim.py market_events
    DATA — data/market_events_2026-04-12.jsonl   (26,556,500 bytes)  ...

Both of those refute a claim that was made anyway, in one command each.

**The cost was never the lookup. It was deciding the lookup was unnecessary.**
This makes checking cheaper than skipping, which is the only version of the
habit that survives a deadline.

**Stated limitation:** open-item lookup by bare number is imprecise — asking for
`56` also matches rows whose text contains "56". It is a reporter and is
described as one; it draws no conclusion, for the same reason the guard does
not.

### WHAT THIS DOES NOT FIX, STATED SO IT IS NOT ASSUMED

  - **#55's actual failure was misreading a clause that WAS read**, too late to
    stop the finding being raised. No fingerprint catches that.
  - **DR01's ratification** was a governance error, not a stale claim. Its fix
    is the rule adopted in addendum 25 — a ledger entry ratifying anything
    follows confirmation from the architecture owner in the same exchange — and
    that rule has since worked once, on #50.
  - Neither mechanism reads a document's *meaning*. They report that the ground
    moved and where to look.

**Expected effect: the dominant failure mode moves from silent to loud.** Not to
zero, and this entry does not claim zero.

### STATUS

Suite 1328 passing. Gate unchanged at **77 of 176 scored**, effective N 35.00.

---

## Milestone 14 — addendum 33: CITATION CORRECTION — "§46.5 §1.4" does not
## exist, and the real clause forbids what it was cited to permit.
Date: 2026-08-07

Suite unchanged at **1328 collected, 1328 passed**. No code, no verdict and no
ruling changes. This entry corrects a reference.

### WHAT IS WRONG

**ARCH-06 §46.5 has no numbered sub-clauses.** It is labelled prose —
*Aggregate criterion*, *Scenario verdict*, *Escalation*, *Per-scenario floor*.
There is no §46.5 §1.1, §1.2, §1.3, §1.4, §2.2, §2.3 or §2.4.

The rules cited under those numbers are real. They live in **§46.3
REGISTRATION** (the §1.x set) and in §46.5's own unnumbered paragraphs (the
§2.x set). Struck and corrected:

| Cited as | Actually |
|---|---|
| §46.5 §1.1 registration minimum | **§46.3** |
| §46.5 §1.2 no two scenarios differ only in parameter value | **§46.3** |
| §46.5 §1.3 written coverage argument | **§46.3** |
| §46.5 §1.4 no substitution | **§46.3** |
| §46.5 §2.2 / §2.3 / §2.4 | §46.5's *Scenario verdict* / *Escalation* / *Per-scenario floor* |

*(`§46.5 v1.2` is NOT an instance of this error and is not corrected: it names
an amendment version, which is how the section marks its own revisions.)*

### WHERE IT REACHED, AND WHY THAT MATTERS

  - **`03-decisions/ARCH06-Amendment-S46-deterministic-oracles.md` — RATIFIED
    TODAY, carrying four of them.** Corrected in place to §46.3, with a dated
    `CITATION CORRECTION` section added rather than a silent fix, because it is
    a governing document that was signed with the error in it.
  - `03-decisions/DRAFT-Disposition-56-E2-4-execution-evidence.md`, twice —
    including a heading, *"Option C — An explicit, reasoned exception to §46.5
    §1.4"*.
  - Open item **#57**'s register row, which named a *"§46.5 §1.4 disposition"*
    as E2-3's route.
  - **This ledger, at lines 7466, 7688 and 8550.** ~~Struck.~~ Append-only, so
    they are corrected here rather than edited there.

### THE PART THAT IS NOT COSMETIC

**The real clause forbids the thing the phantom one was cited to permit.**
§46.3 states:

> *"A registered scenario that fails may not be replaced, re-parameterised or
> reclassified as out of scope."*

Engineering repeatedly proposed taking E2-3 and E2-4 to *"a joint §46.5 §1.4
disposition"* — ruling that their stressor does not arise at Apex's venues.
**That is precisely the reclassification §46.3 prohibits.** It is not a
disposition route that already exists; obtaining it requires an **explicit
amendment to §46.3**, which is a materially heavier governance act than the
word "disposition" conveyed.

**Nothing that has been RULED changes.** Every clause relied on exists and was
described correctly; #50's substance, #58's, and the §3.5 ruling are all
unaffected. What was wrong was the pointer, and the false impression it created
that an easy exit existed.

### HOW IT SURVIVED, AND WHAT WOULD NOT HAVE CAUGHT IT

The number was constructed, then cited from the earlier citation rather than
from §46 itself, four documents deep.

**The guards built earlier today would not have caught this**, and addendum 32
said so before it was demonstrated: `decline_staleness` watches whether a
capability arrived, and `check_claim` reports what the record says about an
identifier. Neither reads a clause number against the architecture. This is
#55's failure class — a misreading of something that was read — and it remains
open.

**A guard that would work is narrow and cheap:** extract every `§NN.N §N.N`
reference from the repo and the vault and assert each resolves to text that
exists in `01-architecture/`. Not built here; recorded as the obvious next
control rather than claimed.

### STATUS

Citations corrected. **#56 and #57 are untouched by this** and are not advanced
by it: E2-3 and E2-4 still fail, the per-scenario floor still admits none, and
the exit now correctly reads as an amendment to §46.3 rather than a routine
disposition.

---

## Milestone 14 — addendum 34: the §-reference guard built, and it immediately
## found that addendum 33's own correction was incomplete.
Date: 2026-08-07

Suite **1328 -> 1338 collected, 1338 passed, 0 failed** (+10). No behaviour,
verdict or ruling changes.

### WHAT WAS BUILT

`scenarios/section_references.py` + `tests/test_section_references.py`, and
`scripts/extract_arch_sections.py` with its manifest at
`artifacts/gate/arch_sections.json` — 50 top-level sections and 11
sub-sections, all §46.x, derived from `01-architecture/` rather than restated.

The guard fails the suite on a **compound** reference — `§46.5 §1.4`, an ARCH-06
section followed by a token claimed as a sub-clause of it. **ARCH-06 defines no
third level anywhere**, so every compound is unresolvable by construction.

### THE FIRST DESIGN WAS WRONG AND WAS REBUILT

The obvious guard — *every §N.N resolves to an ARCH-06 sub-section* — was built
first. It produced **29 distinct false positives across roughly 250
occurrences**, nearly all legitimate: `determinism.py`'s §3.2 means §3.2 of the
deterministic-oracles amendment, and the FIX documents number their own
sections too.

**A guard at that noise level is one nobody reads, which is worse than none.**
The compound form has a false-positive rate of zero by the same argument that
makes it detectable, and it is the exact shape of the error that occurred.

### IT FOUND SOMETHING IMMEDIATELY

**Addendum 33's correction was incomplete.** It corrected the four §1.x
references and stated that the §2.x set had "the right section, fabricated
sub-numbers" — and then did not correct them. Still live when the guard ran:

  * `ARCH06-Amendment-S46-deterministic-oracles.md` — **§46.5 §2.1, §2.2, §2.3
    and §2.4, six occurrences, in the RATIFIED text.**
  * `adaptive_apex/scenarios/determinism.py` lines 44-45 — §46.5 §2.2 in
    **shipped code**.

All corrected to §46.5's actual paragraph names — *Aggregate criterion*,
*Scenario verdict*, *Escalation*, *Per-scenario floor*.

**This is the point.** Addendum 33 was written carefully, named the §2.x set
explicitly, and still left six of them in a governing document. A prose
correction did not finish the job it described; the mechanical check found the
remainder in one pass. That is the whole argument for building controls rather
than writing rules, restated with a fresh example on the same day.

### DESIGN NOTES WORTH KEEPING

  * **Quotation is distinguished from citation by an explicit marker**,
    `[CITATION-QUOTE]`. Text correcting the error must be able to name it.
    Inferring "this mention is a correction" from surrounding prose would be
    guessing.
  * **`MILESTONE_LEDGER.md` and `STRATEGY_HISTORY.md` are out of scope.** They
    are append-only and carry the struck references permanently and correctly —
    that is what makes the error diagnosable. Scanning them would guarantee a
    permanent failure.
  * **The guard's own test file is excluded**, because a detector's tests
    necessarily contain the pattern it detects.
  * **Its own negative controls are included**, and both forms — `§46.5 §1.4`
    and the spelled-out `§46.5 section 2.2` — are asserted detectable. A guard
    that cannot fire reads as coverage, which is what F7 demonstrates elsewhere
    in this suite.

### THE THREE CONTROLS NOW STANDING

| Guard | Catches |
|---|---|
| `decline_staleness` | a capability arrived after a claim of its absence |
| `check_claim` (script) | what the record already says, before a claim is made |
| `section_references` | a citation naming a clause that does not exist |

The first two were built earlier today and **would not have caught the citation
error**; addendum 32 said so before it was demonstrated, and addendum 33
demonstrated it. This closes that gap.

**What none of them catches:** a clause that exists, was read, and was
misunderstood. That is #55's failure and it remains open.

### STATUS

Gate unchanged at **77 of 176 scored**, effective N 35.00. **#56 and #57 are
untouched** and are not advanced by any of this.

---

## Milestone 14 — addendum 35: KC4 and KC5 cannot be evaluated, and the reason
## is a missing pre-registration rather than missing work.
Date: 2026-08-07

Suite **1338 -> 1348 collected, 1348 passed, 0 failed** (+10). Gate unchanged.

### WHAT WAS ASKED, AND WHAT IT TURNED INTO

Taken up as the last item buildable without a ruling: `STRATEGY_HISTORY.md` §28
records **KC1–KC3 PASS, KC4 and KC5 NOT EVALUATED** for S023. Evaluating them
looked mechanical.

**It is not, and the obstruction is the same for both: each is pre-registered as
a CRITERION and neither is pre-registered as a COMPUTATION.**

### KC4 — the count is registered, the method is not

§6 KC4: *"the KC1 margin must survive deflation for the number of ideas tried so
far (§7's ledger count, never reset). Clearing only the naive bar = FAIL."*

The count is available and now recorded in code. §7 lists five entries; **§15
ratified 29/07/2026 that v4 consumes no comparison** — never run against
validation data, so no result was observed and no selection occurred — leaving
**four counted**, and five including S023 itself.

**No deflation formula is pre-registered anywhere.** §6 states the requirement,
§7 adds only a direction (*"read against this count, not against a single
isolated test"*). Bonferroni, a deflated Sharpe ratio, and simply raising the
KC1 multiple all "survive deflation" and give **different verdicts on the same
margin**.

**Choosing one now would be selection on an observed result** — KC1–KC3 are
already known to PASS, and S023's margin over the naive 1.25x bar is +2.1742.
That is the exact thing the pre-registration discipline exists to prevent, and
§16's own correction states the principle: *"a pre-registration that cannot be
produced carries no more weight than no pre-registration."*

### KC5 — the registered universe belongs to a different candidate

§6 KC5: *"the candidate must clear KC1 on a majority of qualifying
crash-inclusive assets, with correlated assets down-weighted as fewer than one
independent vote each."*

The only registered Phase 2 universe is **§8's: *"qualifying top-10 coins by
history length"***, written when the candidate was v4, a crypto rule.

**S023 is an equity ETF strategy driven by S&P 500 breadth** — §28's validator
is ISUS and the signal is the Zweig Breadth Thrust computed on advance/decline
data. **§8's universe is not merely unavailable, it is inapplicable: the signal
cannot be computed on a coin at all.** No amount of downloading closes this;
it is not a data gap.

Second gap, smaller and still real: *"fewer than one independent vote each"*
states a direction, not a weight.

### WHAT WAS BUILT

`strategy_testing/kill_criteria.py` extended, 10 tests.

  - **`MULTIPLE_COMPARISONS_LEDGER`** — §7's four counted entries, with §15's
    ratification cited for the exclusion.
  - **`comparisons_count(including_candidate=...)`** — both readings of *"ideas
    tried so far"*, 5 and 4, exposed as a parameter rather than assumed,
    because the difference changes the bar and is not Engineering's to settle.
  - **`kc4_readiness` / `kc5_readiness`** — every input a ratified method or
    universe would consume, so ratification becomes a one-line change rather
    than a re-derivation.
  - **The report now says WHY.** A bare "NOT EVALUATED" reads as outstanding
    engineering; these print the missing pre-registration, the ledger count and
    the margin.

**The load-bearing test** asserts an unevaluated criterion never carries a
verdict and is never silently omitted — §6's wording is *FAIL*, not *score*, so
an absent KC4 would let three-of-five read as three-of-three.

### WHAT WAS NOT DONE, AND WILL NOT BE WITHOUT A RULING

**No deflation method was chosen and no replacement universe was named.** Both
would be post-hoc selection against a result already known to pass, and both are
the operator's under §6's own authority.

*(Engineering's view, stated as a view and not a ruling: KC4 is the cheaper of
the two — one formula, applied to figures already computed. KC5 needs a
pre-registered equity universe, which is closer to re-opening §8 than to
finishing a calculation.)*

### STATUS

**S023 remains KC1–KC3 PASS, KC4/KC5 NOT EVALUATED**, exactly as §28 recorded —
now with the obstruction named in code and pinned by tests rather than left as a
two-word note. This was the last item buildable without a ruling; **everything
remaining on M14 is now a decision.**

---

## Milestone 14 — addendum 36: #56 and #57 — Option B RULED. The registry may
## express a phase-conditioned schedule; live override stays forbidden.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07 — *"go with B"***, given directly in the working
session and confirmed against the disposition's signed ratification table.

**THIS ENTRY IS THE RECORD OF RATIFICATION.** Decision record
`03-decisions/Disposition-56-57-E2-3-and-E2-4.md`, renamed from `DRAFT-`.

Suite **1348 -> 1354 collected, 1354 passed, 0 failed** (+6). **Gate unchanged
and deliberately so** — 77 of 176 scored, effective N 35.00, E2-3 and E2-4 still
failing.

*(Written under addendum 25's rule: a ledger entry ratifying anything follows
confirmation from the architecture owner in the same exchange. It was given.)*

### WHAT WAS RULED

**#57's question was narrower than it had been described**, and the disposition
separated three things that had been treated as one:

  1. **Live override** — an observation changes the cost used for the decision
     being made now. **FORBIDDEN, re-affirmed.**
  2. **Measurement into a new dated schedule version.** **Already permitted and
     already exercised** — Kraken v1→v2 on observed fill records; §32's ISUS
     measurement deliberately refused as n=1. No ruling needed, none given.
  3. **A phase-conditioned schedule** — a registered schedule whose spread
     component varies by session phase, still dated, still measured, still
     single-source, reading no live value at decision time. **PERMITTED.**

Only (3) was ever open. It is a registry **structure** question, not a
provenance concession, which is why it costs nothing to grant.

### WHAT IT DID NOT DECIDE, STATED PLAINLY

**§46.3 stands unamended. The gate is not opened.** E2-3 and E2-4 remain failing
scenarios, §46.5's per-scenario floor still admits none, and the Stage-1 gate is
still shut on them. Option B was chosen over Option C precisely because it takes
no position on that.

**Nothing was built against the permission, and that is correct.** A
phase-conditioned schedule with no measured phases would ship empty and add
registry surface to satisfy a scenario rather than a need — the same reasoning
that keeps `corporate_actions.build_default_registry()` empty.

  * **E2-3 still needs** matched-venue intraday observations.
    `runtime/spread_monitor.py` accumulates them per phase from the next paper
    or live run: **elapsed time, not work.**
  * **E2-4 still needs** the three authorised probes, which need operator
    configuration and a venue choice.

### THE FORBIDDEN HALF IS NOW ENFORCED, NOT MERELY WRITTEN

`tests/test_live_override_forbidden.py`, **6 tests**. The load-bearing one is
structural:

> **`execution/cost_registry.py` and `execution/cost_model.py` may not import
> `intraday_spread_profile`, `spread_monitor` or `execution_quality`.**

Those two modules are what PRODUCE a resolved cost. If either reads a live
observation, the single-source discipline is broken at its origin — which is
R-002 exactly, the defect this programme exists to close. **Verified to fire**
by temporarily adding the import.

The remaining five pin the shipped profile registry as empty, no profile as
pricing-eligible for a traded pair, the cross-venue guard still refusing, and
`SpreadMonitor` still exposing no method that returns a cost.

**Why this test and not a note.** A permission and a prohibition were issued in
the same breath, and they are easy to conflate later. The prohibition is the
half with no natural advocate: nobody will be inconvenienced by it until the
moment they want to cross it, which is exactly when a written note gets read
generously. The guard removes that reading.

### A NOTE ON THE SIGNED RECORD

The disposition's ratification table reads `APPROVED` without naming an option.
**The option is B**, from the working session, and this entry is where that is
recorded — the table alone would leave a reader unable to tell B from C, and
the two differ on whether the gate opens. The document now says so in its
header as well.

### STATUS

**#57: the registry question is RULED and closed.** What remains under #57 is
data, not a decision. **#56: unchanged** — operator configuration and a venue
choice. **Both scenarios still fail and the gate remains shut on them**, which
Option B neither changed nor claimed to.

---

## Milestone 14 — addendum 37: §46.7 sizing run. Option B FAILS its own
## precondition, and Option A is far cheaper than Engineering said.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07** — Option **B, sized before registering, with
C as the honest interim**, on Engineering's recommendation.

Suite unchanged at **1354 collected, 1354 passed**. No code changed.

### THE RULING WAS "SIZE FIRST". THE SIZING KILLED THE OPTION.

**B is not registrable.** No operating point in the grid reaches §46.7's floor
of 300 labelled positives on the data Apex holds.

Detector: S023's Zweig Breadth Thrust — the 10-day EMA of
advances/(advances+declines) rising from below `lower` to above `upper` within
`window` trading days, over 2,911 bars, 2015-01-05 to 2026-08-03.

| lower | upper | window | positives |
|---|---|---|---|
| **0.40** | **0.615** | **10** | **12** ← registered point (§28) |
| 0.40 | 0.550 | 20 | 40 |
| 0.45 | 0.500 | 10 | 134 |
| 0.50 | 0.520 | 10 | 219 |
| **0.50** | **0.500** | **10** | **276 — grid maximum** |

**276 against a floor of 300**, and that maximum sits at `lower = upper = 0.50`
— a plain midline crossing that has stopped being a breadth thrust in any
meaningful sense. **There is no honest operating point on one instrument that
reaches 300.**

*(The registered point yields 12 firings against §28's 16 trades. Both are the
same order and the difference is not investigated here — it is not needed to
answer the sizing question, and chasing it would be scope this entry does not
have.)*

**No precision or recall was computed, and none may be** until an operating
point is registered. §46.7 performs this same arithmetic itself; what it forbids
is choosing a point after seeing results at it.

### THIS IS THE SEQUENCE WORKING, NOT A SETBACK

Engineering recommended B and the architecture owner ruled it **with sizing
first**. Had the order been reversed, an operating point would have been
registered that could not have delivered 300 — and the shortfall would have
surfaced only after the labelling work was done.

**The precondition existed precisely to catch this, and it did.**

### AND ENGINEERING OVERSTATED OPTION A'S COST

The draft said Option A *"needs a data acquisition programme ... procurement,
licensing and validation before any labelling starts."* **That is wrong**, and
`data/backtests/s023/README.md` says so plainly:

> *"`sp500_breadth_daily.csv` — ... computed from all **503 tickers** in the
> current (2026) S&P 500 constituent list, **each pulled live from EODHD**"*,
> with `breadth_build_summary.json` recording **503/503 succeeded**.

**The licence exists, the fetch works, and it has already run successfully
across 503 instruments.** The per-ticker series were aggregated into the breadth
file and not retained, but re-pulling them is re-running a job that worked, not
a procurement programme.

**503 instruments against the ~19 needed** to reach 300 positives at S023's
observed rate. A is not merely feasible; it clears the floor with a wide margin.

**One limitation carries over and must be disclosed in any set built this way**,
from the same README:

> *"this is the CURRENT constituent list applied retroactively across the whole
> window, not true point-in-time membership ... a survivorship-bias-style
> approximation."*

`point_in_time_constituents` is confirmed unavailable from both EODHD and IBKR.

### WHAT NOW STANDS

**Option B: FALSIFIED by its own sizing gate. Not registrable.**
**Option C: in force as the honest interim** — §46.7's clauses are NOT
SATISFIED, no point estimate may be cited, and M14's verification report already
says so.
**Option A: now the recommended method**, on a corrected cost assessment.

Nothing is registered. The five parameters §46.7 requires — source, universe,
operating point, labelling rule, horizon — remain blank, and the sizing above is
the only new input to them.

### STATUS

**§46.7 ground truth: METHOD STILL UNRULED**, with B eliminated on evidence
rather than on judgement. The decision record
`03-decisions/DRAFT-S46-7-ground-truth-construction-method.md` is updated with
the sizing result and Engineering's corrected assessment of A; its ratification
block stays blank.

---

## Milestone 14 — addendum 38: §46.7 method RULED — Option A. One of five
## parameters registered; the first step is blocked on a credential.
Date: 2026-08-07
Ruled by: **Hussain, 2026-08-07 — *"Option A"***, given directly in the working
session.

**THIS ENTRY IS THE RECORD OF RATIFICATION.** Decision record
`03-decisions/DRAFT-S46-7-ground-truth-construction-method.md` — **the `DRAFT-`
prefix is retained deliberately**, because four of the five parameters §46.7
requires are still blank and the document does not yet authorise a run.

Suite unchanged at **1354 collected, 1354 passed**. No code changed. Gate
unchanged.

### WHAT WAS RULED

**The source.** Ground truth is built by **multi-asset historical labelling**:
the detector is run across an equity universe over history, each flagged
opportunity is labelled against its realised forward outcome, and value is
weighted by DR03's ratified function.

This is what §46.7 envisages, and it does double duty — *"the labelled set is
the same asset R-001 edge validation requires."*

### WHAT REMAINS UNREGISTERED, AND WHY THAT MATTERS

§46.7 requires **five** things registered before any run. Ruling the source
settles **one**. Still blank:

  * **the universe** — which instruments, over which window
  * **the operating point** — the threshold at which precision and recall are
    jointly measured
  * **the labelling rule** — what makes a flagged opportunity a true positive
  * **the horizon** — over what period an opportunity is judged to have paid

**No run may be executed.** The operating point must follow a sizing pass **on
the real universe**, and the reason is no longer theoretical: addendum 37's
sizing on one instrument eliminated Option B outright, at a point where
registering first would have fixed a threshold that could not deliver 300.

### THE FIRST STEP IS BLOCKED, AND NOT BY ENGINEERING

**`EODHD_API_KEY` is not set in this environment.** *(Checked for existence
only; no value was read or printed, per the standing rule on credentials.)*

Everything else is present: `adaptive_apex/data_vendors/eodhd_adapter.py`
exists, `scripts/s023_backtest.py` and the infra-validation scripts exist, and
the pull has already succeeded at **503/503 tickers**
(`breadth_build_summary.json`). The method is not in doubt and the code is not
missing. **The key is.**

Same class of blocker as #56's Kraken and IBKR credentials: an operator act.

### ORDER OF WORK ONCE THE KEY IS AVAILABLE

  1. **Re-pull** the 503 constituent histories through the existing adapter.
  2. **Size** the detector across the real universe — recorded, and **before**
     any threshold is chosen.
  3. **Register** the four remaining parameters, dated, together.
  4. **Then** build and label the set.

Steps 2 and 3 are in that order deliberately. §46.7 forbids selecting the
operating point after observing results at it; computing how many positives a
threshold yields is sizing, which §46.7 does itself.

### A LIMITATION THAT TRAVELS WITH WHATEVER IS BUILT

From `data/backtests/s023/README.md`: the constituent list is the **current
(2026)** S&P 500 membership applied retroactively across the whole window, not
true point-in-time membership. **`point_in_time_constituents` is confirmed
unavailable from both EODHD and IBKR.**

Any ground-truth set built this way inherits a survivorship-bias-style
approximation, and must say so wherever its precision and recall are reported.

### OPTION C REMAINS IN FORCE MEANWHILE

Until the set exists, §46.7's clauses are **NOT SATISFIED**, no point estimate
may be cited as partial evidence, and M14's verification report keeps saying
build step 2 is not done.

### STATUS

**§46.7: METHOD RULED (A). 1 of 5 parameters registered. BLOCKED on
`EODHD_API_KEY`.** M14's ground-truth limb has moved from *"no method"* to *"a
ruled method awaiting a credential and four registrations"* — which is real
progress and is not the same as being unblocked.

---

## Milestone 14 — addendum 39: the credential was never missing, and the
## sizing it was blocking says the registered operating point is not usable.
Date: 2026-08-08

Suite **1354 collected, 1354 passed** — unchanged from addendum 38. No code
changed; nothing was written to `adaptive_apex/`, `scripts/` or `data/`. Gate
unchanged.

### FIRST: ADDENDUM 38'S BLOCKER WAS STALE ON THE DAY IT WAS WRITTEN

Addendum 38 recorded M14's ground-truth limb as **BLOCKED on `EODHD_API_KEY`**,
*"not set in this environment"*, and called it *"an operator act"* of the same
class as #56's Kraken and IBKR credentials.

**It was not. The key is present in the repo-root `.env`** and has been
throughout. Addendum 38 checked `os.environ` only. Both EODHD scripts —
`scripts/eodhd_infra_validation.py:58` and
`scripts/eodhd_sample_pull_verification.py:47` — implement `_load_env_key()`
with an explicit `.env` fallback for exactly this reason, and
`eodhd_sample_pull_verification.py`'s own docstring says so: *"Key is read from
the EODHD_API_KEY environment variable if set, otherwise parsed directly from
the repo-root .env file."*

**Verified live, not inferred.** One `fetch_ohlcv` call through the real
`EodhdAdapter` returned 22 AAPL bars for 2026-07-01..2026-07-31. The key
authenticates. *(Existence and authentication only; the value was never read,
printed or logged, per the standing rule on credentials.)*

*Provenance of the "23 characters" figure quoted in the working session:
derived from data — the length of the `.env` line's value, computed without
printing it.*

**No operator act is outstanding.** The correct disposition of addendum 38's
blocker, dated 2026-08-08, is: **WITHDRAWN — the blocker did not exist.**

### SECOND: STEP 1 WAS NOT RUN, AND THAT IS THE FINDING

Addendum 38's order of work was: **(1)** re-pull the 503 constituent histories,
**(2)** size the detector across the real universe *before* any threshold is
chosen, **(3)** register the four remaining parameters, **(4)** build and label.

Step 2 was run first, because it turned out not to need step 1 — and because it
constrains step 3, which is the whole reason §46.7 puts sizing before
registration.

**503 live pulls were not spent.** 33 were.

### THE RECONCILIATION THAT HAD TO COME FIRST

Addendum 37's grid could not be relied on until its counting rule was known,
because this entry's conclusion is a function of that count. Three candidate
rules were tested against its published table:

| rule | 0.40/0.615/10 | 0.40/0.55/20 | 0.45/0.50/10 | 0.50/0.52/10 | 0.50/0.50/10 |
|---|---|---|---|---|---|
| addendum 37 | 12 | 40 | 134 | 219 | 276 |
| **re-arm, fresh dip required, window enforced** | **12** | **40** | **134** | **219** | **276** |
| re-arm, no window | 32 | 40 | 134 | 219 | 276 |
| upward crossing of `high` | 14 | 103 | 180 | 276 | 276 |

**Exact match on the first rule, all five cells.** Addendum 37 counted distinct
*re-armed* thrusts, not firing bars — raw firing bars are 24/305/808/1066/1344.
Its figures stand and are used unchanged below.

*Provenance: derived from data — `data/backtests/s023/sp500_breadth_daily.csv`,
2,911 bars, 2015-01-05 to 2026-08-03, the same file addendum 37 sized against.*

### THE STRUCTURAL FINDING: UNIVERSE BREADTH DOES NOT BUY INDEPENDENT POSITIVES

`BreadthThrustModel.forecast()` (`adaptive_apex/alpha/breadth_thrust_v1.py:111`)
reads **exactly one input**: `features.daily.breadth_advance_pct`. It is a
market-wide cross-sectional statistic. Nothing in the trigger path is
instrument-specific.

**So under Option A every instrument in the universe fires on the same dates.**
Adding instruments multiplies labelled *(instrument, date)* pairs. It adds no
trigger events.

This is §46.9's own sentence, in this specific case:

> *"Evaluation count scales with universe breadth multiplied by bar count;
> independent information scales with distinct market regimes in the underlying
> history, which no amount of re-evaluation increases."*

Applying §46.2's deflation with cluster size `m` = instruments sharing a firing
date and `D` = distinct trigger events:

    effective = D*m / (1 + (m-1)*ICC)     ->  D / ICC  as m -> infinity

**The ceiling is `D / ICC`, and no universe of any size exceeds it.**

### ICC MEASURED, NOT ASSUMED

*Provenance: derived from data — 33 tickers, 2,935 daily bars each,
2014-12-01 to 2026-08-04, pulled live from EODHD through the real
`EodhdAdapter`. One-way ANOVA ICC, clusters = the 12 firing dates at the
registered §28 point.*

**Sample, not the universe, and the bias direction is stated.** The 503-name
list used to build the breadth series was not retained
(`data/backtests/s023/README.md`). The 33 are 3 per GICS sector, chosen a
priori for spread; they are all large caps, which are *more* correlated than the
index average, so this sample if anything **overstates** ICC — and overstating
ICC understates the shortfall reported below.

| horizon (bars) | ICC(return) | ICC(ret>0) | ICC(ret>12%) |
|---|---|---|---|
| 21 | 0.484 | 0.314 | 0.092 |
| 63 (the model's 90-day default) | 0.176 | 0.105 | 0.141 |
| 126 | 0.148 | 0.171 | 0.098 |

The three horizons and three labelling rules are **ILLUSTRATIVE and are not
registrations** — they are run as a sensitivity band *precisely because* the
real horizon and labelling rule are blank governance parameters. **No precision
or recall was computed, and none may be.**

### AT THE REGISTERED OPERATING POINT, ALL NINE COMBINATIONS FAIL

D = 12. Floor = 300.

| horizon | rule | ICC | ceiling `D/ICC` | at m=503 |
|---|---|---|---|---|
| 21 | continuous | 0.484 | **24.8** | 24.8 |
| 21 | ret>0 | 0.314 | **38.2** | 38.1 |
| 21 | ret>12% | 0.092 | **130.9** | 128.3 |
| 63 | continuous | 0.176 | **68.3** | 67.7 |
| 63 | ret>0 | 0.105 | **113.9** | 112.0 |
| 63 | ret>12% | 0.141 | **84.9** | 83.9 |
| 126 | continuous | 0.148 | **81.0** | 80.1 |
| 126 | ret>0 | 0.171 | **70.3** | 69.6 |
| 126 | ret>12% | 0.098 | **122.6** | 120.3 |

**The highest ceiling across every combination is 131, against a floor of 300.**
Reaching 300 at D=12 needs ICC below 0.04; the lowest value measured is 0.092.

**The conclusion does not depend on which labelling rule or horizon is
eventually registered.** That is what makes it safe to state while those
brackets are blank.

### AND THE SAME ARITHMETIC ACROSS THE REST OF THE GRID

*Approximation, flagged: ICC was measured at the registered point's 12 dates
and applied to the other operating points, whose dates differ.*

| operating point | D | ICC 0.092 | ICC 0.176 | ICC 0.484 |
|---|---|---|---|---|
| **0.40/0.615/10 (registered, §28)** | 12 | 130 FAIL | 68 FAIL | 25 FAIL |
| 0.40/0.550/20 | 40 | 435 OK | 227 FAIL | 83 FAIL |
| 0.45/0.500/10 | 134 | 1457 OK | 761 OK | 277 FAIL |
| 0.50/0.520/10 | 219 | 2380 OK | 1244 OK | 452 OK |
| 0.50/0.500/10 (degenerate midline) | 276 | 3000 OK | 1568 OK | 570 OK |

The points that clear the floor on effective count are the ones addendum 37
already characterised as having *"stopped being a breadth thrust in any
meaningful sense."* **The two constraints pull in opposite directions**, and
nothing in the middle of the grid satisfies both comfortably.

### THE GOVERNANCE QUESTION — BLANK BRACKET, HALT

Everything above is arithmetic. **This is not, and it is not mine.**

**Is §46.7's floor of 300 a NOMINAL count or an EFFECTIVE one?**

§46.7 says *"a minimum of 300 labelled positive predictions"* and **a nominal
reading is available on its face** — 12 dates x 25 instruments = 300, and
Option A satisfies it today. Three things in the architecture pull the other
way, and they are stated here rather than resolved:

  1. **§46.7 requires precision as a 99% Wilson lower bound.** Wilson assumes
     independent Bernoulli trials. Over 300 positives that are 12 market-wide
     events replicated across 25 instruments, the interval it returns is far
     narrower than the evidence supports. The *count* would be met while the
     *statistic §46.7 actually names* is invalid.
  2. **§46.9 warns against exactly this**, adjacently and in the quoted words
     above, and separately requires *"effective instrument count at least 2
     with rho-bar reported"* — the architecture already asks for rho-bar in
     this vicinity.
  3. **§46.2 already deflates nominal by ICC**, and addendum 23 ratified the
     move to effective N on this same reasoning. Reading §46.7's floor as
     nominal makes §46.7 the one place a clustered count is taken at face
     value.

**Consequence, either way:**

  * **Ruled NOMINAL** — Option A proceeds. The registered §28 point stands,
    ~25 instruments suffice, and the reported precision interval must carry an
    explicit disclosure that its 300 positives comprise 12 independent events.
  * **Ruled EFFECTIVE** — the registered §28 operating point is **not
    registrable for ground truth at any universe size**, and step 3 cannot
    proceed until an operating point is chosen that clears both the effective
    floor and the "is it still a breadth thrust" test. On present evidence no
    point on addendum 37's grid clearly does both.

**No parameter was registered. No run was executed.** §46.7 still has one of
five registered (source = Option A, addendum 38); universe, operating point,
labelling rule and horizon remain blank.

### OPTION C REMAINS IN FORCE

Unchanged. §46.7's clauses are **NOT SATISFIED**, no point estimate may be
cited as partial evidence, and M14's verification report keeps saying build
step 2 is not done.

### STATUS

**Addendum 38's credential blocker: WITHDRAWN — it did not exist.**
**§46.7: 1 of 5 parameters registered. BLOCKED on a governance ruling** —
whether the 300 floor is nominal or effective — **not on a credential and not
on engineering.**

This is the sizing precondition doing the same job it did in addendum 37, one
step later: it caught an operating point that cannot deliver what registering
it would claim, *before* it was registered.

---

## Milestone 14 — addendum 40: the gate's own evidence was unwritable, and
## E2-3 had been failing at a guard rail rather than at its check.
Date: 2026-08-08

Suite **1354 -> 1363 collected, 1363 passed, 0 failed** (+9). **Gate verdict
unchanged in every figure** — 77 of 176 scored, effective N 35.00, lower bound
0.9241, measured ICC 0.3035, Class 1 zero, E2-3 and E2-4 still failing. That
is the acceptance criterion of this entry, not an aside.

*(The work order for this entry predicted +8, counting §7 as two additions
because they land in two files; it adds three test functions — two in
`test_apex_gate.py`, one in `test_scenario_results_apex.py`. 6 + 3 = 9.
Recorded as measured, per the standing rule that a pass count is reported
alongside a collect count precisely so an arithmetic slip cannot hide in it.)*

### THE QUESTION THAT COULD NOT BE ANSWERED

Asked which scenarios were below §46.5's per-scenario floor. **The answer was
not on disk anywhere.**

`scripts/m14_gate_score.py` carried no file write of any kind — its entire
output surface was `print()`. And `gate_scorer.evaluate_gate` builds
`floor = [s.scenario_id for s in scenario_results if s.below_floor]` and then
formats only `len(floor)` into the reason. **The IDs were computed and thrown
away.** The only durable record naming E2-3 and E2-4 was hand-written prose in
this ledger, and a hand-transcribed figure is the copy that drifts — R-002's
shape, relocated into gate evidence.

`artifacts/gate/` held two files, neither a gate result. Answering the question
required re-running the harness in-process.

**Closed.** `scenarios/gate_artifact.py` writes
`artifacts/gate/m14_gate_run_<date>.json` carrying every per-scenario rate,
verdict, failing class, floor flag and **oracle detail**, plus the whole
aggregate block. The failing IDs are also named in the reason string itself,
rewritten in `apex_gate.py` — the ported scorer is untouched and
`test_scenario_oracle_fidelity.py` is the proof.

**The run date is a CLI parameter with no default.** A run without one writes
nothing and says so loudly. A silent skip would let this gap return the first
time somebody forgot the flag.

First artifact written 2026-08-08:
`artifacts/gate/m14_gate_run_2026-08-08.json`, 77 scenarios,
`floor.below == ["E2-3", "E2-4"]`.

### ADDENDUM 20 DESCRIBED A BRANCH THAT HAD NEVER EXECUTED

~~*"`e2_3_oracle` requires two time buckets to resolve **different**
`cost_resolved_bps`. The cost path is untouched and resolves exactly what it
resolved yesterday."*~~

**STRUCK 2026-08-08.** That is the oracle's substantive branch. E2-3 never
reached it. Its recorded detail was **"scenario did not span time buckets"** —
the GUARD RAIL at `family_e.py:258`.

`e2_3()` delegated to `_e_no_mechanism`, which builds evaluations through
`_pipeline_eval`, which never sets `quoted_spread_bps`. The oracle skips every
evaluation where that field is `None`, so `buckets` came back empty — with both
ticks correctly registered in `bucket_of` and both evaluations correctly landed
on them. **The scenario had never been driven on its own stressor.**

The behavioural gap addendum 20 described is real. The run record was not
evidence of it. A Class 3 FAIL recorded for the wrong reason reads as the right
reason to anyone who stops at the verdict, and #57's disposition rests on the
reading that was never demonstrated.

### THE REPAIR, AND WHY IT PROVES NOTHING CONVENIENT

`e2_3` is now a bespoke builder driving the real `RuntimePipeline` at two UTC
hours against a 9x quoted-spread step, recording the quote that priced each
evaluation.

**The verdict was stated before the rebuild ran, per §46.11**: still FAIL,
still Class 3, still rate 0.0. It is. The detail moved from *"scenario did not
span time buckets"* to *"one spread figure (80bp) applied across all time
buckets"*.

**And the record now shows something addendum 20 did not.** Kraken's
`spread_cost` component is **0.0 at both hours**, on both legs — the 80bp is
40bp commission per side and nothing else. The cost path does not merely fail
to condition on time of day; **it does not read the quote at all.** That is the
same fact `e2_1` records about Kraken from the other side.

*Provenance: derived from data — `run_scenario("E2-3")`, 2026-08-08,
`cost_components["BUY"]["spread_cost"]["bps"] == 0.0` and likewise for
`SELL_TO_CLOSE`, at both tick 42 (quoted 6.0bp) and tick 44 (quoted 54.0bp).*

Provenance of the two injected figures, per R1: **which hours** is derived from
data — `artifacts/intraday/btc_usd_source_venue_utc_hour.json`, pooled hourly
p99 0.069bp at 10:00 UTC against 0.622bp at 22:00 UTC, 9.0x, observed at a
de-registered source venue and used only to choose which hours differ, never to
price. **The magnitudes are chosen a priori**: the measured p99s sit two orders
of magnitude below one side's 80bp taker fee and would not be materially wider
in S1's sense, so injecting them would test nothing.

Buckets are **UTC hours, not open/mid/close**. A 24-hour venue has no session —
the same discipline `SessionPhase.CONTINUOUS` encodes.

### WHAT THIS DOES NOT DO

**The gate does not open.** E2-3 and E2-4 still fail, §46.5's floor still
admits none, effective N is still 35.00 against 80.

**#56 is untouched** — three authorised probes, blocked on operator
configuration and a venue choice. **#57's data requirement is untouched** —
matched-venue intraday observations. Only the evidence trail behind its stated
reason is repaired. **No governance question was resolved**, and nothing here
bears on Option B (addendum 36); `tests/test_live_override_forbidden.py` is
unchanged and green.

### TWO THINGS RAISED, NOT RESOLVED

Recorded here rather than left in conversation, because a finding that lives
only in prose is the defect this entry exists to close.

  1. **Should the ledger's carried-forward figures be re-derived from the
     artifact from now on?** The current headline — *77 of 176, effective N
     35.00* — is arithmetic (77 / 2.2 on the planning ICC), not the output of a
     re-run. With a dated artifact on disk that becomes checkable rather than
     transcribed. This changes how verification reports are written, so it is a
     process call, not an engineering one.

  2. **`score_scenario` never reads a scenario's registered `S3_classes`.**
     `gate_scorer.score_run` applies a hardcoded
     `in_scope=frozenset({1, 2, 3, 5})` to every scenario, so a scenario's
     registered in-scope classes are not enforced against what is actually
     scored. **Verified 2026-08-08: all 176 specs register exactly
     `[1, 2, 3, 5]`**, so nothing is mis-scored today — but the registration
     field is decorative, and §46.3 says S3 may not be amended once runs begin,
     which presumes it is load-bearing. Raised, not fixed: it is a port
     behaviour, and changing what the gate scores is not an engineering call.

Status: **BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 41: §46.7's 300 floor RULED EFFECTIVE, and the
## registered operating point cannot reach it at any universe size.
Date: 2026-08-10
Ruled by: **Hussain, 2026-08-09** — EFFECTIVE, against the two readings set
out in addendum 39.

Suite **1363 -> 1370 collected, 1370 passed, 0 failed** (+7). **Gate untouched
and unchanged** — 77 of 176 scored, effective N 35.00, E2-3 and E2-4 still
failing. This ruling bears on the ground-truth limb only.

**THIS ENTRY IS THE RECORD OF RATIFICATION.** Decision record
`03-decisions/Disposition-46-7-nominal-vs-effective.md` carries the reasoning.

### THE RULING

**§46.7's floor of 300 labelled positive predictions is an EFFECTIVE count**,
deflated by ICC on the same basis §46.2 uses.

Three grounds. §46.7 names a 99% Wilson lower bound, which assumes independent
trials — so the nominal reading satisfies the clause with a number its own
statistic cannot support. §46.9 warns about this case adjacently and asks for
rho-bar in the same vicinity. §46.2 already deflates nominal by ICC, ratified
in addendum 23, and nominal would make §46.7 the one place in the architecture
where a clustered count is taken at face value.

The nominal reading was available on the clause's face and was not taken.

### A CORRECTION TO WHAT WAS PUT TO THE ARCHITECTURE OWNER

~~*"At the registered operating point the best possible 99% Wilson lower bound
is 0.689 against a 0.92 threshold — impossible even at 100% correct"*, with a
supporting grid reading *"D=134 needs 97.8% raw".*~~

**STRUCK 2026-08-10. Those figures were computed on an ICC of 1.0**, treating a
firing date's 25 instruments as carrying the information of one. The measured
ICC is 0.092 to 0.484. Recomputed by ICC deflation:

| registered point, D=12, m=25 | effective n | ceiling at any m | perfect 99% LB |
|---|---|---|---|
| ICC 0.092 (best measured) | 93.5 | 130.4 | 0.946 — would clear 0.92 |
| ICC 0.176 (default horizon) | 57.4 | 68.2 | 0.913 |
| ICC 0.484 (worst measured) | 23.8 | 24.8 | 0.816 |

**The precision interval is not what closes §46.7. The count is.** Effective n
of 24 to 94 against a floor of 300, with a ceiling of 130 at any universe
size — and §46.7 states that below 300 the clauses are not satisfied and no
point estimate may be cited, so the interval question never arises.

**The ruling and its consequence are unchanged.** The correction is recorded
because a ruling whose stated grounds are partly wrong invites reopening on the
wrong question.

### THE FINDING, COMPUTED ACROSS THE WHOLE GRID

*Provenance: derived from data — all 45 sized points classified from
`data/backtests/s023/sp500_breadth_daily.csv`, 2,911 bars, 2015-01-05 to
2026-08-03, using the re-arm counting rule addendum 39 reconciled against
addendum 37 exactly on all five published cells. Re-verified 2026-08-10 against
the extracted module: 12 / 40 / 134 / 219 / 276, all five exact.*

| operating point | D | best ICC | worst ICC | class |
|---|---|---|---|---|
| **0.40/0.615/10 — REGISTERED (§28)** | 12 | — | — | **UNREACHABLE** |
| 0.40/0.550/20 | 40 | 22 names | — | CONTINGENT |
| 0.45/0.500/10 | 134 | 3 names | — | CONTINGENT |
| 0.50/0.550/10 | 166 | 2 names | 8 names | REACHABLE |
| 0.50/0.520/10 | 219 | 2 names | 3 names | REACHABLE |
| 0.50/0.500/10 | 276 | 2 names | 2 names | REACHABLE |

**Across all 45: 4 UNREACHABLE, 32 CONTINGENT, 9 REACHABLE — and all 9
REACHABLE points sit at `lower = 0.50`**, a move from just below the midline to
just above it, which addendum 37 already called *"stopped being a breadth
thrust in any meaningful sense."*

**CONTINGENT is not "nearly there."** It means the answer is decided by the
labelling rule and the horizon, both of which are blank brackets. Choosing them
to make a point viable is selecting the operating point after observing
results, which §46.7 forbids in terms and §46.11 names as rationalisation.

**So: §46.7 is NOT SATISFIABLE by the S023 breadth thrust.** Not blocked —
closed. That is a finding about the signal, not an obstacle to engineer around,
and producing it is what the gate is for.

### WHAT WAS BUILT

`alpha/breadth_thrust_sizing.py` — one implementation of the count and the
reachability classification, imported by both the sizing script and the test.
The script previously carried its own copy; a test reimplementing the thing it
checks proves nothing, and two copies of one calculation is R-002's shape.

*(The extraction was verified to be faithful rather than assumed: the script's
former `thrusts()` and the extracted one are the same function, and the
extracted one reproduces addendum 37's five published cells exactly.)*

`scripts/size_ground_truth_operating_point.py` rewritten. Its `reaches 300?`
column tested the raw firing count against 300 at a universe of one, which
under this ruling is the wrong test in **both** directions — it under-reported
points a small universe does reach, and gave no signal at all about the
distinction that decides the question.

`tests/test_46_7_not_satisfiable.py`, **7 tests**, all computed from the real
series rather than asserted. The load-bearing one asserts every grid point is
unreachable, contingent, or at the midline — there is no fourth category. One
test scans the package for a Wilson interval or any callable named for
precision or recall, and says in its own docstring that it should start failing
and be retired deliberately once the remaining parameters are registered.
*(Checked before it was written, so it passes on real state rather than by
luck: the package currently contains neither.)*

### WHAT THIS DOES NOT DO

**No gate criterion moves.** Effective N stays 35.00 against 80.

**§46.7 is not amended**, and no parameter was registered. Universe, operating
point, labelling rule and horizon remain blank, deliberately: registering them
against a detector that cannot use them would be registration theatre.

**Option C remains in force.** §46.7's clauses are NOT SATISFIED and no point
estimate may be cited as partial evidence toward them.

**Referred, not started:** the ground-truth limb needs a signal with more
distinct events, and one whose independence is measured rather than assumed.
That belongs to the strategy intake process, not to this milestone.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.
This settles what the ground-truth blocker IS. It does not remove it.
## Milestone 14 — addendum 42: §46 revised section by section, and §51 lands
Date: 2026-08-11
Ruled by: **Hussain, 2026-08-11**, given directly in the working session.

**THIS ENTRY IS THE RECORD OF RATIFICATION** for the §46 revisions below and
for §51. Per the standing rule adopted in addendum 25, a ledger entry
ratifying anything follows confirmation from the architecture owner in the
same exchange, never a signature observed in a file.

Each ruling recorded here was given directly by the architecture owner on
2026-08-11, section by section, during a working session in which §46 was
walked clause by clause. **The rulings preceded this entry; this entry is the
record required by §51.10, not the act of ruling.** Where an earlier addendum
recorded one of these questions as reserved or unresolved, the ruling
supersedes it and the supersession is stated at the point it applies.

Suite unchanged. Gate unchanged: 79 of 176 scored, effective N 35.91, E2-3 and
E2-4 below the per-scenario floor. **No gate criterion is moved by anything in this entry**
— see the correction/restatement declaration at the end.

### WHY THIS WAS DONE SECTION BY SECTION

§46 was walked clause by clause rather than amended where a defect was
noticed. The reason is the finding it produced: **eight of eleven subsections
carried something that was not the case** — a figure with no provenance, two
clauses specifying a procedure no longer performed, a registration field with
one legal value, a criterion with no implementation, and a budget computed for
a suite that no longer exists. None of the eight was found by a scenario
failing. All eight were found by reading.

That is the argument for the walk, and it is recorded because the same
argument applies to the other forty-nine sections.

### WHAT WAS RULED, IN ORDER

**§46 opening — RETIRED.** The five stage pass rates (Stage 0 75.4%, Stage 1
38.9%, Stage 2 55.2%, Stage 3 72.9%, Stage 4 69.0%), the "strongest of the six
designs" claim, the interpretation paragraph and the v1.0 rerun condition.

Grounds: **unreproducible**, §51.1(c). Verified read-only before the ruling:
the figures appear in exactly one place — §46's own text — with no file, no
method, no date and no author. **No figure for any of the other five designs
exists anywhere in the vault or the repo**, so the comparative claim cannot be
checked against anything held here. `04-findings/stage1-stress-findings.md`
independently models the same stage at 6.8%, records the two as disagreeing by
a factor of 5.7, and finds that reproducing 38.9% *"requires every component to
fail ≤9% under combined stress — i.e. that stress barely bites. The figure
contradicts the weakness it describes."*

Three fossils retired with it: the rerun condition names v1.0, which §01
records as superseded by v1.6 and which will never be implemented; §49's
"rerun Stage 0-4 stress tests" is the one of its ten actions nobody owns; and
"conditional stress pass" is used once as a column header and defined nowhere.

**Ruled: the rerun is a separate future exercise, not the M14 gate run.** The
two quantities are unrelated and §46 nowhere states otherwise.

**§46.1 — the stochastic-realisation sentence struck.** It read *"Run-to-run
variation arises from the stochastic scenario realisation, never from the
engine."* The suite carries no stochastic realisation; every oracle is
deterministic, demonstrated per scenario within every gate run under the
deterministic-oracles amendment. Grounds: **superseded**, §51.1(d). The
determinism requirement it qualified is unchanged.

**§46.2 — the sizing history retired, the measured-ICC requirement removed.**
Three superseded sizing tables, the sizing-evolution narrative and v1.3's
"ICC shall be measured" requirement, which #58 replaced with the fixed
planning basis. Grounds: **superseded**, §51.1(d).

Two clauses added: where the register cannot be maintained at its registered
size with genuinely distinct scenarios, that is a finding raised under §51 and
is not resolved by registering variants; and **resizing the register downward
does not make the gate passable**, since effective N is nominal divided by a
fixed design effect. The second is arithmetic rather than a rule, and is the
strongest guard in the set.

**§46.3 — S3 removed; removal, repair, blocked and reversal added.**

*The S3 removal.* §46.3 required five registration fields, the third being the
in-scope failure classes. **That field could only ever hold one value.**
§46.3's own text makes classes 1, 2 and 5 non-waivable and class 3 always in
scope — four of five, mandatory — and §46.4 routes class 4 to §46.6 rather
than through S3. Verified read-only: all 176 specs register exactly
`[1, 2, 3, 5]`, no spec registers class 4, and the field is a literal baked
into eight helper functions with no call site ever varying it. `score_run`
never reads it. Grounds: **faulty**, §51.1(b) — a clause defining a choice
that has only one legal value.

Ruled: the field is dropped and the classes are stated once in §46.3 directly.
The remaining fields renumber; the old S4 and S5 become S3 and S4.

**This supersedes the disposition at addendum 40**, which raised the same
finding and recorded it as *"raised, not fixed: it is a port behaviour, and
changing what the gate scores is not an engineering call."* That was correct
at the time. The ruling is now given, and it changes nothing about what the
gate scores — all 176 registered the same set the scorer applies.

*Removal, repair, blocked and reversal.* §46.3 previously forbade removing a
failing scenario and offered no route for a scenario that was itself at fault.
Six scenarios had been removed from scoring under a bar invented in the
session that removed them, and the clause most often cited as the disposition
route — "§46.5 §1.4" — does not exist, as addendum 33 found.

Ruled and added:
- **Removal only for defect**, in three named cases: no oracle branch can
  fire, the verdict would be false about the system, or the oracle reads a
  field the builder supplies rather than the system produces. Difficulty and
  expense are explicitly not grounds.
- **Evidence recorded at the time**, written so a non-technical reader can
  check the claim, reviewed before the stage exits; a removal that cannot be
  defended at review is reversed.
- **BLOCKED, not removed** — a sound scenario that cannot presently be
  exercised is flagged, names what would unblock it, stays in the register,
  is not scored, and does not count against the gate while flagged.
- **Reversal** — a removed scenario returns if later established not to be
  defective.
- **Register size** — removals are counted, and a register falling below its
  registered size is raised as a finding rather than absorbed.

**§46.4 — unchanged.** Two candidate changes were considered and both refused.
"Budgeted" for class 3 is not a fossil: it means class 3 may consume the
aggregate allowance where classes 1, 2 and 5 may not, and that is still true
at the aggregate level. And loosening class 4 to a 90% tolerance was refused
because missing forensic records are not fungible — §46.4's own wording is
that an unreconstructible decision fails the run, and 90% of a trail does not
reconstruct a decision whose governance record is the missing 10%.

**§46.5 — the 500-run base and escalation scoped; the withdrawal moved in.**
Both now apply only where determinism is not demonstrated. The [AMENDED v1.1]
withdrawal of the v1.0 exit gate moved here from the retired opening, where it
sat in the preamble doing §46.5's work.

Added, and this is the clause worth reading twice: **on a single-run suite the
class 3 failure budget cannot be spent.** A verdict is 0% or 100%, any failure
places a scenario below the 60% floor, and one failing scenario anywhere fails
the gate. The effective bar is score the full 176 and pass every one. That
consequence was true before this entry and was stated nowhere.

**§46.6 — DEFERRED, with the consequence stated.** Five degradation profiles
are registered and are invoked per scenario. **No completeness figure is
computed against them**, so the criterion is not evaluated: the profiles
exist, the measurement does not. It is the one §46 criterion whose measurement is
unimplemented and, until this entry, unrecorded as such. Stage 1 may not claim it satisfied; any gate report
states it was not measured. Disclosed limitation, does not block the gate.
Class 4 is unaffected and continues to fail any run whose decisions cannot be
reconstructed.

Where further profiles are registered they shall be measured, never chosen. An
invented degradation profile would put fabricated measurement into the
criterion that judges whether the record can be trusted.

**§46.7 — the 300 floor stated as effective; the sample argument replaced.**
The floor was ruled an effective count in addendum 41; §46.7 did not say so.
And its sample-sufficiency argument — 158.4M evaluations yielding ~1,584
positives — assumed 500 runs per scenario. At one run it yields approximately
three. Grounds: **superseded**, §51.1(d).

Replaced with the constraint that actually binds: where a detector's trigger
is a market-wide statistic, every instrument fires on the same dates, so
universe breadth multiplies labels without adding independent events. **That
bound shall be computed and reported before an operating point is
registered** — a precondition added because the same finding arrived twice
after work had already been scoped against it.

And stated explicitly: where the bound shows a detector cannot reach 300
effective positives at any universe size, that is a finding about the detector
and **is not grounds for amending this section.**

**§46.8 — unchanged.**

**§46.9 — the data-history minimums scoped to strategy evidence.**

Verified read-only before the ruling, and the finding is larger than the
clause: **the Stage-1 scenario suite draws on no market history at all.** Every
one of the 176 scenarios runs from a hardcoded market event at a single
timestamp. Zero bars, zero days, one instant. §46.9's six minimums were being
asked of an instrument that has no series to measure against.

Ruled: the minimums apply to strategy evidence — backtests, edge validation,
precision and recall — and not to the scenario suite. Counterparty mode
remains universal.

**This is a CORRECTION under §51.4 and the declaration is made here because
§46.9 is the one change in this entry where the reading is arguable.** The
suite has never drawn on market history; that was true before any Stage-1
result existed; and no minimum is weakened, removed or relaxed — all six
remain in force for strategy evidence, where five of six are currently unmet.
The test §51.4 sets is whether the same amendment would have been made before
the results were known, and it would.

Added: a requirement that cannot be measured is recorded as unmeasurable with
the reason and is not treated as met. Three of the six are currently
unmeasurable — regime windows require a regime declaration, a window requires
a ratified holding period, and "volatility cycle" is defined nowhere in
ARCH-06 or Apex. **The missing definition is the finding.**

**§46.10 — recomputed.** Every figure assumed 500 runs per scenario. At
demonstrated determinism the base is 176 runs and 316,800 evaluations —
seconds, not the 44 to 61 core-hours the section budgeted. The 500-run figures
are retained as the reserve if the suite ever acquires run-to-run variation.
Grounds: **superseded**, §51.1(d).

Stated plainly: compute is not the constraint on this gate and has not been at
any point. The binding costs are coverage and labels.

**§46.11 — correction distinguished from restatement.** The original paragraph
is unchanged. Three added, because eight sections were amended with results in
hand and §46.11 as written made no room for any of it — leaving a later reader
unable to tell honest correction from convenient loosening.

A clause may be corrected where it describes something that is not the case,
specifies a procedure no longer performed, carries a figure with no
reproducible basis, or defines a field that can hold only one value. A
threshold, floor, criterion or scope may not be moved. **Every amendment shall
state which of the two it is, and an amendment that cannot state plainly that
it leaves every threshold where it was is a restatement, whatever it is
called.**

### §51 — AMENDMENT OF THIS ARCHITECTURE

ARCH-06 had no clause governing how it is amended. Four amendments were made
in August 2026, each finding its own route to ratification. §51 lands one.

It governs grounds (silent, faulty, unreproducible, superseded, extension),
evidence, who rules, correction versus restatement, retirement, blocked gaps,
open lists, and reversal. §01 remains the change log and gains a pointer.

**Three clauses worth naming:**

**§51.3 — engineering may not amend this architecture on its own judgement**,
whatever the evidence, because a system that can rewrite its own constraints
has no constraints. This is stricter than §46.3, which gives scenario removal
to engineering with review after. Different objects, deliberately different
bars.

**§51.7 — open lists.** Where a section carries a list the architecture
expects to grow, that list is open unless it declares itself closed, and **the
absence of an item is a gap to be raised, never a decision already taken.**
§35 is the case: it says the run record was revised five times and to *"freeze
it before the pipeline is written rather than after."* The pipeline is
written; the list was never frozen. Ruled: the list stays open, because the
architecture is still being extended, and §51.7 supplies the missing
distinction between "considered and excluded" and "not yet reached."

**§51.8 — silence is not a default.** Where the architecture is silent, no
behaviour is thereby authorised, and existing code in an unspecified area is a
description of what is rather than a specification of what should be.

This contradicted an instruction in force in two files. Both `CLAUDE.md` in
the vault and `CLAUDE.md` in the repo read *"Where the architecture is silent,
existing code behaviour stands."* **Ruled: both are scoped rather than
removed** — existing behaviour continues to run and is not changed on the
strength of the silence alone, it is not thereby correct, it shall not be
cited as a specification, and the silence is raised under §51. Applied
identically to both files; resolving one would have left the other governing
every session.

**§51.4 gains a prohibition.** As first drafted it defined restatement,
required it declared, called it rationalisation — and never forbade it, so a
later reader could have cited §51 as the controlling general rule and treated
§46.11's prohibition as superseded detail. Added: a restatement is not
permitted, and where a section states a stricter bar, the stricter bar
governs. §51 is a floor on how amendments are made, never a ceiling on what a
section may require of itself.

### CORRECTION OR RESTATEMENT

**Every amendment in this entry is a CORRECTION under §51.4.** None moves a
threshold, a floor, a criterion or a scope.

The 0.75 lower bound, the effective-N floor of 80, the 60% per-scenario floor,
§46.7's 92% and 58% and 300, §46.6's 90%, §46.8's zero tolerance and §46.9's
six minimums are all exactly where they were. The gate figures are unmoved:
79 scored, effective N 35.91, two scenarios below the floor.

What changed is what the sections say about themselves. Where §46.9's scope
clause is arguable, the argument is made above rather than assumed.

**Nothing here makes the gate easier to pass, and §46.5's new consequence
paragraph makes what it requires harder to misread.**

### WHAT THIS ENTRY DOES NOT DO

- It does not land the code-handling rule, the scenario classification test,
  or a NOT_APPLICABLE state for §46.3 — ten scenarios carry that state today
  and §46.3 defines it nowhere. All three remain outstanding.
- It does not rule on whether E2-4 qualifies as BLOCKED under §46.3. E2-4 is
  sound, its measurement exists, and its divergence is real but below its own
  alarm; it fits the BLOCKED description and is currently one of the two
  scenarios below the per-scenario floor. **Flagged, not resolved.**
- It does not reconcile §36's `REGIME_UNCERTAIN` with §21's
  `MIXED_OR_UNCERTAIN` — two tokens for one concept in the governing document,
  unreconciled, with the suite following §21. §36 has one inbound reference,
  the index row.
- It does not retire the superseded §46.2 text properly. **The pending vault
  edit deletes the [AMENDED] markers, the [RECONCILED] notes and the retained
  SUPERSEDED SIZING block rather than striking them, which is against the
  vault's own convention and against §51.5.** That is a defect in the edit,
  not in the ruling, and is to be repaired before the edit is committed.

Status: **BLOCKED**, unchanged — coverage and ground truth. Nothing in this
entry moves the gate.


---

## Addendum 43 — a decline carries its own classification, and the builders stop being editable in silence

**Date:** 2026-08-12. **Model:** Opus 5. **Committed:** no — working tree only,
for operator review.

**Baseline: 1370 collected, 1370 passed.** **Final: 1455 collected, 1455
passed.** The only delta is 85 added tests; no test was edited, renamed or
removed, and no existing test's assertions were changed.

### What this builds

`classify()` returned a free-prose reason that nothing checked. Three
family-level claims — C1, C4, C5, sixteen scenarios between them — asserted
absences the record already refutes, and 67 scenarios carried a single
fall-through string. A decline is now **unconstructible without its evidence**,
and four of the evidence fields **fail the suite by machine** when the claim
goes stale.

| Step | Landed |
|---|---|
| §6.1-3 | `scenarios/decline_evidence.py` — `Route` (6 values), `DeclineEvidence`, `DeclineEvidenceMisuse`/`DeclineUnclassified`; `evidence` wired into `Classification` in **both** harnesses |
| §6.4-5 | 22 authored declines migrated; the 67 recorded `UNCLASSIFIED`; ratchet pinned at **79** |
| §6.6 | Four machine checks, each with a negative control; `artifacts/gate/arch_sections.json` regenerated (**50 → 51 top-level; §51 was missing**) — this design is its first consumer |
| §6.7 | Additive `declines` block in the gate artifact; `ARTIFACT_SCHEMA` **not** bumped |
| §8.9-11 | `scripts/emit_register_rows.py`, its tests, and register-row reconciliation |
| §9.1-5 | `scenario_changes.py`, `change_ordering.py`, `builder_pin.py` (78 builders), import-time check in both harnesses |

**Counts unchanged, which is the point.** RUN 37 · NOT_APPLICABLE 10 ·
NOT_REGISTRABLE 16 · NOT_INJECTABLE 73 · sum 136. Every existing `reason`
string is byte-identical; evidence rides alongside in a parallel table whose
keys are asserted equal at import.

**Routes at migration:** UNCLASSIFIED 79 · OUT_OF_SCOPE_REGISTER 10 ·
SCENARIO_DEFECT 6 · R3_MECHANISM_ABSENT 4. *Provenance: derived from data —
counted by importing `classify`, 2026-08-12.*

### Gate: UNMOVED

`m14_gate_score.py --run-date 2026-08-12` compared field by field against
`artifacts/gate/m14_gate_run_2026-08-08.json`:

`passed` False→False · `nominal_n` 77→77 · `effective_n` 35.0→35.0 ·
`central_rate` 0.974025974025974 unchanged · `lower_bound` 0.9240506329113924
unchanged · `class1_occurrences` 0→0 · `floor.below` identical (2) · all 77
per-scenario verdicts identical · `schema` 1→1 · one new top-level key,
`declines`, and none removed.

### Two rulings taken on top of the plan

**Ruling 1 — the escape hatch (Option 3).** `builder_pin.py` pins all 78 named
builders by AST source hash. A drifted builder with nothing declaring it raises
`RepairUnpredicted` at import. Two ways past it, neither a ruling: a §46.3
repair with its verdict predicted, or `kind=HARNESS_CHANGE_OUTSIDE_REPAIR` with
an **uncapped `why` that is not second-guessed** — no length rule, no content
check, no route, no verdict, no ruling. The record is the control, not a bar.

**Ruling 2 — `_INJECTABLE`.** A scenario could leave scoring entirely by
deleting one string from an allowlist, landing in the generic fall-through
where it is indistinguishable from the 67 never classified. `_SCORED_AT` pins
the 37; a pinned scenario absent from both `_INJECTABLE` and `_DEMOTED` raises
`ScoredScenarioRemovedWithoutEvidence` at import. **Asymmetric deliberately:**
adding is free, because that is the direction every honest move has gone.

**Ruling 3 — blocking on an unset path.** `test_register_row_reconciliation.py`
**fails** rather than skips when the vault is absent. The plan proposed the
skip-when-absent idiom; a check that passes because a path is unset reports
coverage it does not have.

### Two defects found while building, both silent-failure shaped

1. **`subprocess` decoded git's UTF-8 output in the system codepage.** Every
   em-dash in a docstring became mojibake, so no blob could hash equal to the
   working tree and `symbol_landed_commit` returned `None` for every symbol —
   which reads identically to "nothing to check". Fixed with an explicit
   `encoding="utf-8"`; the reason is recorded in the code.
2. **CRLF vs LF.** The working tree is CRLF here and git blobs are LF. Both
   hashers now normalise, for the same reason.

Both would have produced a permanently green, permanently vacuous ordering
check. They are recorded because that is the exact failure class this addendum
exists to remove.

### Gaps, stated as gaps and NOT counted as controls

* **The pin cannot compel a prediction to be made**, only to exist by the time
  a change lands. Every historical repair — D2-3, E2-3, F3-4, F4-1/F4-2 —
  would still be undetectable. `SCENARIO_CHANGES` is **empty at landing**: the
  four are not retro-blessed, because an entry written now would claim a
  prediction that was never made.
* **Two builders are unpinned**: A1-2 and A1-3 are lambdas inside `_BESPOKE`
  with no symbol to hash. Both belong to demoted scenarios that are never
  built, so the unpinned surface does not execute. Named here rather than left
  to be found.
* **The git-ordering half runs at suite time** and can be bypassed by not
  running the suite. So can every other guard in this repository.
* **Register reconciliation has reconciled nothing real yet** — one sidecar
  exists and no row it names is closed. The logic is proved by its
  fixture-driven control; the real arm is empty. A green here is not evidence
  that the register and the declines agree.
* **The import-time `_SCORED_AT` raise was verified by its predicate**, not by
  mutating module source at runtime. The predicate is tested directly with a
  deletion fixture; the two-line `if` around it is not separately exercised.

### Rows PROPOSED, not raised — the register is the operator's

Nothing was written to `05-build/open-items.md`. Three items for review:

1. **C1, C4 and C5 are `UNCLASSIFIED` with their refuted claims preserved in
   `note`.** `regime_declared`, `regime_confidence` and
   `regime_uncertainty_reason` all exist (`run_record.py:103,104,115`) and
   `runtime.session_calendar` resolves. Deciding what they actually are is
   separate work under §46.3 and §51.
2. **The builders remain the largest unprotected surface by behaviour**, now
   pinned against silent change but still with no content assertion on what
   they construct.
3. **`decline_staleness.WATCHED` excludes `alpha/`**, which C1's own reason
   points at — the guard structurally could not have caught it. Not widened
   here: `test_decline_staleness.py` pins the tuple, and that is a separate
   decision.

### Deviations from the plan, and why

* **§7.1 and §8.8.13 are now stale.** They were written before §46.3's
  REPAIR, NOT APPLICABLE and REGISTER SIZE clauses landed (84e27d5). §46.3 now
  defines both a repair route and NOT APPLICABLE. The build is unaffected: the
  ten stay `OUT_OF_SCOPE_REGISTER`, which is Milestone 8's register status and
  deliberately **not** §46.3's NOT APPLICABLE — reclassifying them is separate
  work, as the clause-landing work order stated.
* **Case 2 is computed, not declared uncomputable.** §8.2 called it underivable
  because no repair record existed; §9 built one. It is computed from the
  declared changes — never from an artifact diff, since several changes can
  land between two runs — and reports zero because the record is empty.
* **§8.7 step 9's "emits zero rows" was not met, and should not have been.**
  Case 3 derives from evidence alone, not from a diff, so the M8 register row
  emits on every run. One candidate row, four silent, zero suppressed.
* **C3 took `R3_MECHANISM_ABSENT`, not `ARCH_GAP_RAISED`.** No liquidity or
  regime row exists in the register, so `raised_ref` could not be filled
  without inventing one — the mechanism refusing to let a gap route be claimed
  without a raise, working as designed. C3's `absent_symbol` is **chosen a
  priori** (R1): `runtime/liquidity_regime:LiquidityRegime`, the name the
  surrounding convention would give it. Its weakness — a build under a
  different name would not fire the check — is recorded in the code.
* **`_declined_outcomes()` added to `apex_impact.py`.** Without it the
  `declines` block reported 0 in a real gate run. `_scored_outcomes` is
  untouched and the scorer's input is unchanged.

Status: **BLOCKED**, unchanged — coverage and ground truth. Nothing in this
entry moves the gate.

## Milestone 14 — addendum 44: the regime-expression rulings, recorded under
## §51.10 — twelve items, two of them ratified before any record existed

Date: 2026-08-13
**Ratified by: Hussain** — items 1 and 2 on 2026-08-11 and 2026-08-12
respectively; items 3 through 11 on 2026-08-13. This entry is the record
required by §51.10: *"Every amendment carries a dated entry recording the
ground, the evidence, the ruling, and the correction-or-restatement
declaration. The dated entry is the record of whether an amendment is in
force; a draft, a note, or a description of a decision is not."*

**Two of these were in force with no record anywhere.** See item 12.

---

### 1. §35 TIMEFRAME — ratified 2026-08-11, recorded here for the first time

Ground: **§51.1(e) EXTENSION**. Committed at `df59273`. The amendment has been
in force since ratification; no vault or ledger entry recorded it until now.

### 2. REGIME EXPRESSION — ratified 2026-08-12, recorded here for the first time

A regime call is a **probability distribution across regime states**, not one
declared state with a confidence number. At most **three** states; a fourth
requires an amendment under §51 and evidence of persistence. Every call is
marked **FILTERED** (computed only from data available at the time of the
call) or **SMOOTHED** (computed using data that arrived later), and **only a
FILTERED call may inform a decision**. Uncertainty is a property of the
distribution: where no state dominates the call is **MIXED_OR_UNCERTAIN** and
the reason is stated from §21's closed set. A transition is a **change in the
distribution**, not a switch between labels.

Basis cited as a **class of finding under §51.2**.

### 3. PLACEMENT — ratified 2026-08-13

The clause lands in **§21, immediately before the closed-set clause**, so the
object is specified before its properties. Field-level landing and any §35
expression are **deferred to the object-spec turn**.

*Landed this turn.* §21 was 36 lines; the clause is now line 34 and the
closed-set clause line 35.

### 4. §36 READING CORRECTION — ratified 2026-08-13

**§36's regime row is the DETECTOR'S LIFECYCLE**, on the same axis as its seven
sibling rows — not the market's states. A drafted insertion there was
abandoned, evidenced by the vault's own `COMMIT_EDITMSG`. **`trending`,
`ranging` and `volatile` appear nowhere in ARCH-06.**

This corrects an earlier misreading. Recorded as a correction, not a
restatement.

### 5. R-OM-1 — OBJECT SHAPE

`Observation` carries the data resolution, and is specified in **§35 as prose
in the manner of OBJ-RUN**. The regime call is a **canonical object** carrying
the distribution, the FILTERED/SMOOTHED marker and the uncertainty reason.
OBJ-RUN's three scalars are **retained as a derived, non-settable projection**.

*Basis:* master-data-with-read-only-copies is a recognised SSOT configuration
("Single source of truth", Wikipedia; verified 2026-08-13). Canonical
estimation produces a distribution — Hamilton 1989, *Econometrica* 57(2);
Rabiner 1989, *Proc. IEEE* 77(2); Zucchini, MacDonald & Langrock 2016, CRC
Press. Four-plus states overfit — Frühwirth-Schnatter 2006, Springer;
corroborated in application by arXiv:2605.27848 (verified).

### 6. R-OM-2 — CLOSED-SET HOME

The uncertainty closed set moves to a **neutral spec-level home read by both
production and the oracles**; neither imports from the other. **The pinned copy
in `family_c_rev.py` stays untouched** and becomes a conformance check via one
equality test.

*Basis:* the SSOT principle; oracle/SUT independence mandated in DO-178C,
ISO 26262, FDA guidance and IEEE 1012 (NASA Software Engineering Handbook
R084; verified 2026-08-13).

### 7. R-OM-3 — MARKER RELATION

`is_backfill`/`revises_seq` and FILTERED/SMOOTHED are retained as **two
formally distinct time axes** — observation arrival versus the call's
information set. **Neither merged nor derived from the other.** The axis
definitions are recorded in the spec.

*Basis:* the valid-time/transaction-time distinction, standard in finance —
Neelamegam, Bhogal, Samimi & Ozturkoglu 2026, *J. Data, Information and
Management* 8:71–96, DOI 10.1007/s42488-026-00162-x (verified 2026-08-13);
Hamilton 1989; and §29's own `covers(as_of, known_by)` precedent.

### 8. R-OM-4 — SYNC CONTRACT

`REGIME_UNCERTAIN` is **derived**: entry follows from the distribution being
MIXED_OR_UNCERTAIN and is **never independently set**. §36 line 25's envelope
attaches to the **transition record**, not to the derived value. The same
pattern is reserved for `TRANSITION_IN_PROGRESS` and `SHIFT_DETECTED`.

*Basis:* the SSOT copy taxonomy — independently updated copies require
reconciliation (verified); derived state is computed, not saved
(event-sourcing projection principle).

### 9. R-BV-1 — BACKTEST VALIDITY

Replay and backtest results from runs whose strategy read **both the `_d` and
`_4h` families** are **INVALID, not removed**.

*Ground:* fabricated resolution. The Step 4 narrowed report, verified at HEAD,
found `ReplayRunner._event_to_market_event` and
`StrategyTester._event_to_market_event` map **one CSV series into both
contracts**, and `ReplayFeatureEnricher` computes both indicator families from
the same arrays — **values equal by construction**. Live and EODHD paths merely
discard a known interval at one site each.

The reversal path is open, per the **BLOCKED-not-removed** pattern. Warning
blocks land at the eight sites named in item 11's register line.

### 10. R-BV-1 SCOPING

**Built-but-unread falls OUTSIDE the criterion.** Invalidity flows from a
strategy **acting on** fabricated resolution; constructed-then-discarded output
influences nothing.

### 11. R-BV-1 FIRST APPLICATIONS

* **S023 / `breadth_thrust_v1` — UNAFFECTED.** It reads exactly one daily
  field, and its fills are priced off unsuffixed base keys.
* **`trend_breakout_v1` — INVALID.** Reads both families.
* **`mean_reversion_v2` — INVALID.** Reads both families.

Verified at HEAD `643689f`.

### 12. RECORD NOTE — the gap this entry cures

**Items 1 and 2 were ratified before any vault or ledger record existed.** The
sole prior trace of item 2 was an **abandoned commit message**. This entry
cures that gap and is the first record of either.

Anchor references for items 5 through 8 were **fetched and confirmed
2026-08-13**. **No reference cites a document claimed to exist in the vault** —
each is an external, independently checkable source.

---

### CORRECTION OR RESTATEMENT

**Item 4 is a CORRECTION**: §36's regime row was previously read as the
market's states and is the detector's lifecycle. **Item 12 records a
RESTATEMENT gap rather than a substantive change**: items 1 and 2 were already
in force, and what changes today is that they are on the record.

Items 3 and 5 through 11 are **new rulings**, neither correcting nor restating
anything previously recorded.

### WHAT THIS ENTRY DOES NOT DO

- It does not land the §35/`Observation` spec, the regime object, or the
  closed-set relocation. All three are the next regime-track turn.
- It does not rule on **source provenance** — that is pending its own ruling.
- It does not fix the duplication R-BV-1 describes. The warning blocks are
  markers, not a repair; they are retired only by the R3 build that removes
  the duplication.
- It does not touch any gate, oracle, or `family_*.py`, and **no gate criterion
  moves**.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.
Nothing in this entry bears on any of the three.

## Milestone 14 — addendum 45: the object model lands — §35's two prose specs,
## the closed-set relocation, R-OM-5's conviction score, and two interval threads

Date: 2026-08-13
**Ratified by: Hussain** — R-OM-1 through R-OM-4 on 2026-08-13 (recorded in
addendum 44); R-OM-5 on 2026-08-13, twice: first as a single derived score,
then AMENDED the same day to a composite. This entry records the amended form
only. The composition formula below is **PROPOSED, not ratified** — the ruling
fixes that conviction is derived, composite, entropy-bearing and closed to
external input; it does not fix how the components combine.

---

### 1. R-OM-5 — THE CONVICTION SCORE, and the boundary it may not cross

§21's confidence clause is **rewritten, not retired**. A regime call carries a
conviction score, derived from its distribution and never independently set.

**PROPOSED FORMULA** — the geometric mean of two components, both pure
functions of the distribution:

    conviction = sqrt( C x M )
      C = 1 - H(p) / ln(k)        normalised concentration; H is Shannon
                                  entropy over the call's k states, k <= 3
      M = p(1) - p(2)             dominance margin: largest state probability
                                  less the second largest
      k = 1  =>  conviction = 1.0 by construction (ln 1 = 0; stated rather
                                  than left to a division by zero)

*Provenance (R1): CHOSEN A PRIORI from §21's own text and from the failure
modes each component covers. Not derived from data; no external source is
cited, and none is claimed.*

**Why both components, and why neither alone.** They disagree, and each is
right about something the other cannot see. Worked from two three-state calls:

| distribution | C | M | reading |
|---|---|---|---|
| {0.60, 0.20, 0.20} | 0.135 | 0.40 | leader is clear; mass is spread |
| {0.60, 0.39, 0.01} | 0.345 | 0.21 | mass is concentrated; top two near-tied |

Concentration alone ranks the second call higher, though its leading two states
are almost tied and it cannot be acted on. Margin alone ranks the first higher,
though its mass is spread across every state. **A score that gates action must
refuse both**, which is what the geometric mean does: either component at zero
forces the score to zero, and neither can rescue the other. Entropy is required
by the ruling; margin earns its place because §21 defines uncertainty as *"no
state dominates"*, and margin is the direct measure of dominance.

**Coherence with the uncertainty flag.** Conviction is zero exactly when the
top two states tie, which is exactly the MIXED_OR_UNCERTAIN test. The score and
the flag therefore cannot contradict each other at the boundary — the property
that matters, and it survives the move to a composite.

### 2. THE BOUNDARY — what is excluded, and why, stated per component

**No input external to the call enters the score.** Volatility, breadth,
drawdown and every other reading of the world shape the distribution UPSTREAM
and are never applied again inside conviction. Conviction compresses what the
distribution already says; applying a world reading twice is R-OM-4's
second-opinion failure.

**INFORMATION-SET DEPTH IS EXCLUDED — this is the boundary question the
amendment asked to be answered explicitly, and it falls OUTSIDE.** The
reasoning differs from volatility's, and that difference is the point. Depth is
not world-data — it is metadata about the call's own construction, so it clears
the first test. It fails the second: **it is not something the distribution
already says.** An honest estimator has ALREADY expressed its information set
in the distribution's shape — a call from ten observations should be flatter
than one from a thousand. Discounting for depth inside conviction would let an
overconfident estimator keep producing peaked distributions while conviction
quietly compensated, which is the second opinion R-OM-4 forbids and leaves the
real defect — the estimator — unrepaired. Where depth binds it already has a
designated expression: **INSUFFICIENT_HISTORY**, a member of §21's closed set.
Recording it in conviction as well would state one fact twice on two axes.

**MARKER STATUS (FILTERED/SMOOTHED) IS EXCLUDED.** It is a property of the
call, so it clears the first test too — and it is excluded on a third ground:
§21 makes it CATEGORICAL, *"only a FILTERED call may inform a decision."* That
is an eligibility condition, not a degree. Folding a prohibition into a score
turns it into a preference: a smoothed call with a peaked distribution would
out-score a filtered call with a flat one, and anything comparing scores would
prefer the forbidden one.

### 3. §35 — OBJ-OBS, THE OBSERVATION, SPECIFIED IN PROSE

Per R-OM-1, in the manner of OBJ-RUN rather than as a catalogue row: every
catalogue row in §35 is uncited and unbuilt, and the one prose-specified object
is the one that got built.

The spec carries the DATA RESOLUTION field per the 2026-08-11 ruling —
resolution lives on the observation and on no other object. §15 governs it:
raw observations are immutable, so a correction is a new observation
superseding an earlier one rather than an edit.

**§35 line 25's dangling forward reference is discharged.** It said the holding
period and the span a regime declaration covers "each take their own field when
the object carrying it is specified", and named no object. They are now named:
the holding period belongs to the strategy object, the span belongs to
OBJ-REGIME, and neither may be read off a resolution.

**The constructor case is specified rather than assumed away.** An observation
whose source cannot state a resolution CANNOT BE CONSTRUCTED — a refusal, on
line 25's own ground that a regime computed against an unstated resolution is
unfalsifiable. Live, EODHD and fixture paths can state a resolution and
construct now. **Replay and backtest cannot**: they map one series into two
named resolutions, so any resolution stated there would be a claim the source
does not support. They construct observations only after the R3 build that
removes the duplication — the same build that retires the R-BV-1 blocks. A
path that cannot state a resolution honestly does not get a default; it gets no
observation.

### 4. §35 — OBJ-REGIME, THE REGIME CALL, SPECIFIED IN PROSE

Distribution across at most three states; the FILTERED/SMOOTHED marker; the
uncertainty reason from §21's closed set; the conviction score of item 1.

**The marker is a field of the object, not of its consumer.** A call that
leaves the marker to whoever reads it can be read as filtered by one consumer
and smoothed by another. The cautionary precedent is already in the estate: an
unmarked point-in-time-reconstructed bar is indistinguishable from one never
reconstructed, and the distinction must travel with the object because nothing
downstream can recover it.

**The uncertainty reason attaches to the DISTRIBUTION** (R-OM-4's axis), not to
the call as a whole and not to any single state. Where a state dominates there
is no reason to state, and a reason recorded against a dominant distribution is
a defect rather than extra information.

**Two time axes, per R-OM-3, distinct and neither derived from the other:**
observation arrival (`is_backfill`/`revises_seq`) and the call's information
set (FILTERED/SMOOTHED). Any combination is possible — a call from punctual
observations may be smoothed; a call from a late observation may be filtered
with respect to the moment it describes. This is valid-time versus
transaction-time, and §29's `covers(as_of, known_by)` already carries it.

**The envelope is discharged on §29's cost-schedule model** (§35 line 77):
identity and version, the moment described and the moment known, provenance and
model version, supersession. A superseded call is not deleted — it stays
resolvable at its own knowledge time, so a decision can be read against the
call that informed it rather than the one that replaced it.

**OBJ-RUN's three regime scalars become a derived, non-settable projection.**
Declared regime is the dominant state, or MIXED_OR_UNCERTAIN where none
dominates. **Regime confidence IS the conviction score** and carries no
independent value. **Regime uncertainty reason is the distribution's reason on
§21's axis**, not a second separately-settable field — which closes the
ambiguity where a reader could not tell whether that scalar was the detector's
uncertainty or the market's. None of the three may be written directly.

### 5. R-OM-2 — THE CLOSED SET RELOCATED

`adaptive_apex/contracts/regime.py` (new package) carries the five members,
checked member for member against §21 and against `family_c_rev.py:21-27`.

**PROPOSED HOME, with reasoning.** `contracts/` is new because no existing
package is neutral: `runtime/` is production, `scenarios/` is the harness, and
a shared definition in either makes one side read its contract from the other.
The package imports nothing from the rest of `adaptive_apex/`.

**The pinned copy is untouched and becomes a conformance check.**
`tests/test_regime_contract.py` reads `family_c_rev.py` read-only and asserts
equality; a second test pins the five members against §21 directly, so both
copies cannot drift together and still pass. **Neither side wins silently** —
the failure message says §21 is the authority and a change is a §51 amendment
there first. No oracle is touched and nothing pinned is edited.

The set is a `frozenset`, so a caller that would rather not raise an amendment
cannot extend it, and `require_uncertainty_reason` refuses free text including
the empty string — §21's ground being that a reason which cannot be routed to a
response is not a diagnosis.

### 6. THE TWO INTERVAL THREADS

**Live** — `LiveEventEnricher` held both intervals and dropped them at its
return, so the constructed event carried no resolution and nothing downstream
could distinguish a daily field from a 4h one except by trusting the suffix in
its name. Both are now carried as `interval_minutes_d` and
`interval_minutes_4h`. **Additive only**: no `_d`/`_4h` field renamed or
repurposed, nothing required to read them yet. One discard point, so this
covers live and paper-live both.

**EODHD** — `"period": "d"` was a literal in the request, dropped eleven lines
later at `CanonicalBar`. `CanonicalBar` gains `interval`, defaulted to `"d"`,
and the adapter threads the requested value rather than re-asserting one.

**PROPOSED SIGNATURE CHANGE, with reasoning.**
`fetch_ohlcv(symbol, start, end)` gains `interval: str = "d"`. The signature
could not express an interval, which made every adapter implementing it
permanently daily-only **and undiscoverably so** — a caller reading it could
not tell whether daily was a choice or a limit, and an adapter wanting to offer
4h bars had nowhere to say so. A defaulted parameter is the minimal fix: the
interval becomes expressible and the daily default explicit, with **no call
site changed and no behaviour changed**.

### CORRECTION OR RESTATEMENT

**Item 1 is a CORRECTION of the same day's earlier ruling**: R-OM-5 was first
ratified as a single derived score and amended to a composite before either was
built on. The §21 clause was revised in place rather than appended to, so the
section carries one formula and not two.

Items 3 through 6 are **new specification**, neither correcting nor restating.
Item 2's boundary answer is **new**, and is the explicit response the amendment
asked for.

### WHAT THIS ENTRY DOES NOT DO

- It does not build SVC-024, EVT-013 or any detector logic — Step 5.
- It does not touch the replay/breadth builds or the duplication fix, and
  **retires no R-BV-1 warning block**. Track B remains gated on the
  source-provenance ruling.
- It does not touch any gate, oracle or `family_*.py` beyond one read-only
  import in the conformance test. **No gate criterion moves.**
- It does not treat three proposals as settled: the conviction formula, the
  `contracts/` home and the `fetch_ohlcv` signature all await ratification.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


### Addendum 45 — ratification note, appended 2026-08-13

**All three proposals in addendum 45 are RATIFIED by Hussain, 2026-08-13**, the
same day they were proposed: the composite conviction formula, the
`adaptive_apex/contracts/` home for the closed set, and the defaulted
`interval` parameter on `fetch_ohlcv`.

~~"The composition formula below is **PROPOSED, not ratified**"~~ and the
matching qualifications in items 5 and 6 are **STRUCK** — they were true when
written and are not now. Appended rather than edited, per the append-only rule:
the wrong text stays visible so a reader can see what it used to say.

§21's clause carried the same marker and has been corrected in place, since an
architecture section asserting "awaiting ratification" after ratification is a
stale claim of exactly the kind this programme keeps paying for. That is one
line, `01-architecture/S21-decision-architecture.md`, and it is the only vault
change this note accompanies.


## Milestone 14 — addendum 46: the regime spine — SVC-024 and EVT-013 built
## fresh from the spec, the vocabulary system-side, and four annotations

Date: 2026-08-13
**Ratified by: Hussain, 2026-08-13** — four rulings, recorded verbatim below.
The EVT-013 change criterion and its threshold are **PROPOSED**, not ratified.

---

### THE FOUR RULINGS, VERBATIM

**1. Output specification and prose-vs-row.** Both get brief prose specs, per
the evidence that rows don't become code. The heavy lifting is done — the §35
regime object IS the output contract. SVC-024's prose: RegimeAssess computes
and emits the regime object per §35 — FILTERED at construction, `computed_at`
threaded as a parameter, never a wall clock. EVT-013's prose: fires on a change
in the distribution per §21's ruled clause (never on a label switch the
distribution does not substantiate), carrying the new and the prior regime
object.

**2. EVT-013 change criterion.** Proposed with R1 basis, marked PROPOSED,
ratified from the report.

**3. TrendRegimeModel.** Demoted in place. *"TrendRegimeModel is a
strategy-local filter; it is not SVC-024 and not its ancestor; the service is
built fresh from the §35 spec."* Not retired — load-bearing inside a registered
strategy, and touching it is the replay track's territory. Not wrapped —
wrapping would promote a disqualified shape into the service.

**4. Scoring hook — EXPLICITLY DEFERRED.** Connecting regime to scoring or the
kernel is OUT of scope this turn and, when it comes, **connects from outside
the byte-pin**. Recorded here so the deferral is a decision on the record and
not an assumption anyone has to reconstruct.

### PLACEMENT, PROPOSED

SVC-024's prose landed in **§32**, EVT-013's in **§34**, each immediately after
its catalogue block, rather than both in §35 beside the object. **One section,
one kind of thing**: §32 owns services and §34 owns events, and §35 owns the
object both reference. Putting a service spec in §35 would make the object
section the home for everything that touches the object, which is how a
section stops having a subject.

### THE EVT-013 CRITERION — PROPOSED, NOT RATIFIED

Fires where EITHER holds: **(a)** the SUPPORT SET changed — a state entered or
left; **(b)** TOTAL VARIATION DISTANCE >= **0.10**, TV = ½·Σ|p_new − p_prior|
over the union of supports.

*Provenance (R1): chosen a priori from the failure mode §21 names. Not derived
from data; no external source cited and none claimed.*

**The floor is the whole point.** §21 forbids firing on a label switch the
distribution does not substantiate — and two states can cross on an
arbitrarily small movement: {0.501, 0.499} → {0.499, 0.501} flips the declared
regime while moving 0.002. **Any TV threshold strictly above zero makes that
class of event impossible to fire.** 0.10 is high enough that estimator jitter
cannot reach it and low enough that a material move is reported. Verified on
construction: the hair-thin flip does NOT fire (TV 0.002); a 0.30 move with NO
label change DOES fire; a 0.02-mass state entering the support fires on the
support trigger. The criterion never consults the label at all.

### R3 — WHAT ACT 2 DOES THAT NO CURRENT CHECK REQUIRES

The uncertainty closed set had **no production consumer at all**, so this is
the first check of its kind rather than a stronger version of an existing one.
It refuses non-members and free text including the empty string, per §21's
ground that a reason which cannot be routed to a response is not a diagnosis.

Added under **R-OM-2 applied to a second set, not a new decision**: the nine
regime states lived only in byte-pinned `family_c.py:24`, so production had to
import its vocabulary from the harness that judges it, or restate nine strings.
Same defect, same ruled remedy.

### R3 — EVERY INVARIANT SVC-024 ENFORCES THAT NO EXISTING CHECK REQUIRES

Written as a graded enumeration, because the new question set will be graded
against it.

1. **Support cap ≤ 3.** A fourth state is refused at construction; §21 makes
   admitting one a §51 amendment with evidence of persistence.
2. **Sum to 1.0** within 1e-9. An unnormalised distribution is not a
   distribution, and every derived value would be computed against a
   denominator nobody stated.
3. **Every support member is one of the eight substantive states.**
4. **MIXED_OR_UNCERTAIN may not carry mass.** It is a projection of the
   distribution's shape; mass on it would state uncertainty twice — once in
   the shape and once as a competing state — and the two could disagree.
5. **Conviction is a property, not a field.** There is no way to write a
   conviction that disagrees with the distribution it summarises.
6. **Conviction is the ratified composite** √(concentration × margin), and
   **no input external to the call enters it**.
7. **Boundary consistency, enforced in both directions.** A reason recorded
   against a dominant distribution is refused; a non-dominant distribution
   with no reason is refused. §21 ties the flag and the score to one quantity,
   and this makes them unable to disagree.
8. **FILTERED is set at construction**, not by a consumer, and is a field of
   the object. SMOOTHED exists in the type because §35 requires the
   distinction to be expressible; **nothing in this build produces one**.
9. **Uncertainty reasons come from the closed set**, validated through
   `contracts/`.
10. **`computed_at` is a required parameter with no default.** A caller that
    has not decided what moment a call was made at has not decided whether it
    is replayable.
11. **`effective_at` is distinct from `computed_at`**, so the two time axes
    R-OM-3 kept apart stay apart on the object.
12. **Envelope per §35 on the CostSchedule model**: model version, provenance,
    supersession link.
13. **The OBJ-RUN projection is derived and non-settable** — declared regime,
    regime confidence (which IS conviction), uncertainty reason.
14. **A call with no states is refused**, and an `information_set` outside
    {FILTERED, SMOOTHED} is refused.

**Not one of these is required by any existing check anywhere in the estate.**
Before this build the fields existed on the run record and nothing wrote them.

### THE ESTIMATOR IS A PLACEHOLDER AND SAYS SO

`PlaceholderEstimator`, named PLACEHOLDER in the code, here, and in the report.
A deterministic mapping from fields the market event already carries. **No HMM,
no fitted model, nothing calibrated** — the estimation model is unruled.

Where it lacks a basis to distinguish states it emits a flat distribution and
**INSUFFICIENT_HISTORY**, which is the honest answer and not a defect: §21's
closed set exists so that "I do not know" can be stated in a form that routes
to a response. Replacing the estimator changes **none** of the fourteen
invariants above — which is why they are separated.

### ACT 5 — THE ANNOTATIONS

**Four MEASURED NULL RESULT sites** (`STRATEGY_HISTORY.md:1436`, `:1510`,
`alpha/__init__.py`, `README.md:74`): each annotated as **unsourced — no
locatable record anywhere in the repository or the vault** — standing as
pre-discipline history per the ruling. Not struck, because it may well be true;
not relied upon, because nothing can check it.

**`trend_breakout_v1`'s registration**: noted R-BV-1 INVALID **while
selectable**. The classification is on the results, not the code, and removing
the strategy would destroy the evidence the classification rests on.

**`TrendRegimeModel`**: the demotion comment, naming all three disqualifiers —
shape, vocabulary, evidence base.

### DECLINE STALENESS — THE FIRST DELIBERATELY WITHHELD HARVEST

The guard fired on the two new `runtime/` modules. Its re-read found that they
**do** bear on the C1 and C4 declines — those are the regime families, and
their preserved notes record that the fields existed while what Apex should
DECLARE was unspecified. It is specified now.

**The harvest was withheld**: the eight C1/C4 oracles are SUPERSEDED (ruled
2026-08-13) and a research-derived question set is being drafted in parallel.
Harvesting against superseded oracles would score this build against assertions
already withdrawn. Nothing scored, nothing registered, no route assigned —
recorded in the guard itself so the unchanged decline counts do not read as an
oversight.

### WHAT THIS ENTRY DOES NOT DO

- **No scoring.** Ruling 4's deferral is recorded, not assumed.
- No scenario registered, edited or retired; no gate, oracle, fidelity test or
  `family_*.py` touched. **No gate criterion moves.**
- SVC-024 is **not wired into any decision or into the kernel**, and EVT-013
  has **no consumer** — existing and firing correctly is the deliverable.
- No fitted estimator; no replay or breadth build; §32's drift and
  model-authority duties remain unspecified and are not discharged.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 47: disposition-prep findings received,
## dispositions pending

Date: 2026-08-13
**Ratified by: nobody — NOTHING IN THIS ENTRY IS A DISPOSITION.** It records
what a disposition-prep pass found, so the findings are on the record before
the operator rules on any of them. Every item below is evidence received and
awaiting a ruling.

---

### 1. `trend_breakout_v1`'s MEASURED NULL RESULT IS SOURCED — correction

**Commit `87724ee`, 2026-05-22**, carries the full verdict in its message: 255
candidate entries, +5.12 bps net, realization ~0.28, concluding *"retire v1,
design v2 from a different premise."*

**And it ran through the non-fabricating research path.**
`run_calibration.py:361-362` fetches **two genuinely separate series** — 1d and
4h JSONL — and `HistoricalFeatureBuilder.build` computes daily features from
daily bars and 4H features from 4H bars, **with no cross-assignment**. This is
not the replay path R-BV-1 describes.

**The earlier "unsourced" finding was wrong, and the reason it was wrong is
worth more than the correction.** It searched DOCUMENTS and not GIT HISTORY. A
verdict recorded as a commit message is invisible to a search of the vault and
the ledger, and this programme has now been bitten by that asymmetry once. The
annotations at all four sites have been revised in place — they were
uncommitted drafts, not record, so revision rather than strike-and-append is
correct there.

**`mean_reversion_v2`'s nullity remains genuinely UNSOURCED**: no commit, no
artifact, no numbers anywhere. It stands as pre-discipline history per the
ruling of 2026-08-13.

### 2. The EQS run measured a DEFAULT, not the strategies

The defaulted-spread mechanism: **replay CSVs carry no spread column**, so the
spread falls to a constant **5.0**, which yields **eqs 89**, at which the gate
**structurally could not fire**. The run therefore measured the default, not
the strategies it was taken to measure.

### 3. The load-bearing-for-S023 contradiction

The same mechanism cuts the other way where the spread is real: **ISUS spread
20 → eqs 56 → the gate FIRES**. Addendum 7's own wording is the source of the
contradiction, and it is recorded here rather than resolved.

### 4. Kraken's 80bps figure — two independent venue-sourced confirmations

The figure carries **two independent confirmations, both sourced from the
venue's own records**. Recorded as received.

### 5. R-BV-1 — a criterion-vs-ground divergence, now surfaced

**The calibration run is swept in by R-BV-1's WORDING and cleared by its
GROUND.** The wording invalidates runs whose strategy read both the `_d` and
`_4h` families; the ground is *fabricated resolution* — one series mapped into
both contracts, values equal by construction. The calibration path fetches two
real series, so the ground does not reach it while the wording does.

This is exactly the shape §46.3 and R3 keep naming: a criterion that catches
more than its stated reason supports. **It is surfaced, not resolved, and
nothing here alters R-BV-1's recorded applications** — `trend_breakout_v1`
INVALID, `mean_reversion_v2` INVALID, S023/`breadth_thrust_v1` unaffected — all
of which stand until ruled.

### 6. The eight scenarios' true status: NOT_REGISTRABLE, not BLOCKED

**BLOCKED is not a harness kind.** The eight are `NOT_REGISTRABLE`. The
distinction matters because the two route differently and only one of them
exists in the code.

### 7. The EQS retirement carries two dates for one act

`runtime/kernel.py`'s docstring says **RETIRED 2026-07-31 (Hussain)**; **§26**
and **ledger addendum 8** both date the same retirement **2026-08-05**.

Logged as finding **6** in the vault's findings register. **Nothing was
edited** — not the kernel docstring, not the historical ledger entry. Neither
date is asserted correct: correcting one before knowing which is right would
destroy the evidence that they disagree.

---

### ALL DISPOSITIONS PENDING OWNER RULING

Nothing in this entry disposes of anything. **Nothing herein alters R-BV-1's
recorded applications until ruled.** The scenario statuses, the EQS
re-measurement question, the R-BV-1 criterion/ground divergence and the date
discrepancy are each awaiting a decision that is not engineering's to make.

**What this turn changed:** four annotation sites corrected in place, one
findings-register row added, this entry. No code, no gate, no oracle, no
`family_*.py`, nothing in the regime spine. Suite unchanged at 1574 passed,
1 skipped.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 48: dispositions D-1, D-2 and D-3 ruled

Date: 2026-08-13
**Ratified by: Hussain, 2026-08-13.** Three dispositions on the findings
addendum 47 recorded. This entry is the record required by §51.10; addendum 47
carried the evidence and disposed of nothing.

---

### D-1 — R-BV-1 IS SCOPED BY ITS GROUND

**Invalidity attaches where the FABRICATION MECHANISM OPERATED** — both field
families computed from one series — **not merely wherever a strategy read both
families.**

* The two replay-path runs **remain INVALID**.
* The **2026-05-22 calibration run** (commit `87724ee`, two genuinely distinct
  series, no cross-assignment) is **OUTSIDE the ruling and stands as valid
  evidence.**

Consistent with the built-but-unread scoping at addendum 44 item 10: **a
criterion is bounded by its stated ground.** This is the criterion-vs-ground
divergence addendum 47 item 5 surfaced, now closed in favour of the ground.

**Consequence:** `trend_breakout_v1`'s null result is **sourced and valid**,
and **the v1 kill is well-supported**. `mean_reversion_v2`'s nullity remains
unsourced.

**Recorded at four sites**, each corrected in place because each previously
said or implied that v1's backtest results were invalid without qualification —
which under D-1 reads as though the evidence for the kill were unsound, the
opposite of what is ruled: `STRATEGY_HISTORY.md` ×2, `alpha/__init__.py`,
`README.md`. The vault's findings-register row 5 carries the scoping.

**The eight R-BV-1 warning blocks are NOT edited.** Each sits at a site where
the mechanism does operate, and each already opens by stating that ground —
*"the `_d` and `_4h` field families on this path are computed from ONE
series"*. They are locally true as written. Their retirement condition is
unchanged: the R3 build that removes the duplication.

### D-2 — THE EQS GATE RETIREMENT STANDS; ITS GROUNDS ARE CORRECTED

**The retirement remains in force. No reinstatement** — a gate change requires
its own ruling, and one that would move S023's recorded verdict.

**The ground on the record was wrong.** It read *"the gate never fires."* It is
corrected to: **the gate's ~15.9 bps spread ceiling wrongly evaluated ISUS
against Kraken-tight spread assumptions, blocking a sound candidate** — per
addendum 7's own record.

**Why the old ground was wrong, kept because it is the instructive part.** The
cited run could not have demonstrated what it was read as demonstrating:
replay CSVs carry no spread column, so the spread fell to a hard-coded constant
of **5.0**, which yields **eqs 89**, at which the gate **structurally could not
fire**. The run measured a default, not the strategies. Where the spread is
real the same mechanism runs the other way — **ISUS spread 20 → eqs 56 → the
gate fires** — which is the contradiction addendum 47 item 3 recorded.

**~~The 2026-08-05 closure's stated ground~~ is ANNOTATED as having rested on
an uninformative test.** Struck rather than rewritten: addendum 8 stays exactly
as it stands, because a closure whose ground is corrected later is evidence
about how the closure was reached, and editing it would destroy that. This
paragraph is the correction; addendum 8 is the artefact.

**The two-date discrepancy remains FLAGGED and UNRESOLVED**: `runtime/kernel.py`
dates the retirement 2026-07-31, §26 and addendum 8 date it 2026-08-05.
Findings-register row 6. Nothing edited, neither date asserted correct.

### D-3 — THE KRAKEN COST UPDATE STANDS AS-IS

The per-side taker fee of **80 bps** is **twice venue-confirmed** — real fills
and the published rate, two independent confirmations.

**Its load-bearing arithmetic consequence, stated explicitly because it is the
figure that actually binds:** **160 bps round trip**
(`round_trip_cost_bps: 160.0`) — what the economics gate evaluates against, and
**the binding constraint on open item #54.** That is the number that decides
whether any candidate clears, and it is why Apex places one order in 176
scenarios.

**One annotation:** the `mean_reversion_v2` limb of the original impact
argument is **unsourced**; under D-1 the `trend_breakout_v1` limb is **valid**.
The argument therefore rests on one sound limb and one that cannot be checked —
recorded at both `STRATEGY_HISTORY.md` sites where that argument is made.

---

### WHAT THESE RULINGS DO NOT DO

- **No gate is reinstated and no gate criterion moves.** D-2 is explicit that
  reinstatement is a separate ruling.
- **No cost figure changes.** D-3 confirms 80/160 as they stand.
- The two-date discrepancy is not resolved.
- `mean_reversion_v2`'s nullity is not rescued — it remains unsourced, and
  under D-1 nothing about the calibration run bears on it.
- Nothing in the regime spine, no scenario, no oracle, no `family_*.py`.

Suite unchanged at 1574 passed, 1 skipped.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 49: the C1/C4 register-size ceremony package
## ratified in full — R-CER-1 through R-CER-6

Date: 2026-08-13
**Ratified by: Hussain, 2026-08-13.** The ceremony package assembled the same
day is ratified as a whole, with R-CER-4 resolved by a targeting instruction
rather than a further ruling.

**THIS ENTRY PERFORMS NO RETIREMENT AND NO REGISTRATION.** It is the §51.10
record of the decision. The acts themselves are the registration turn's, and
until that turn runs, all eight C1/C4 scenarios remain exactly as they stand.

---

### R-CER-1 — SCOPE, FINAL

**Five limbs across four scenarios retired, §46.3 ground (b):** C1-4, C4-1,
C4-2, C4-3, and **C4-4's confidence limb only**.

**Three retained unchanged:** C1-1 (SOUND, failing honestly, no defect), C1-2
(BLOCKED), C1-3 (BLOCKED, same cause). **C4-4's closed-set limb intent is
carried forward** — that limb was sound.

**Net 5, not 8.** The eight-scenario framing that preceded this package
overstated the retirement by three.

### R-CER-2 — GROUNDS

As documented in the package's Section 2. **C4-1 and C4-2's ground stands
CORRECTED** to the `cost_schedule_used` field-semantics defect, **not** the
original regime-citation ground.

The correction matters beyond bookkeeping: the oracles filter
`cost_schedule_used == "MOMENTUM"` / `== "REVERSION"`, while that field carries
the cost-provenance identifier, populated as
`f"{schedule_id}@{schedule_version}"` and shaped like
`KRAKEN_BTC_USD_SPOT_TAKER@v3`. **The limbs are unreachable by construction and
would remain unreachable under any regime implementation whatsoever** — which
the regime-citation ground would not have established. Verified against oracle
source and `_pipeline_eval`'s mapping at HEAD.

**C4-4 alone scores from `family_c_rev.py`**; the other seven score from
`family_c.py`. Recorded because the two files are separately pinned and a
reader checking one will not see the other.

### R-CER-3 — INTENTS AND THE VARIANT TEST

As documented in Sections 3 and 4. **Three of the four live pairings clear at
Low or Low–moderate risk as designed**: anti-thrash (C1-4),
demotion-on-regime-change (C4-1/C4-2, mechanism corrected), and
ambiguity-declared-not-forced (C4-4's closed-set half).

§46.2 governs, verbatim: *"Effective N is bought only with genuinely distinct
scenarios; additional variants within existing families do not help."*

### R-CER-4 — THE C4-3 / C1-2 OVERLAP, RESOLVED BY TARGETING

**Not a new ruling — a design constraint on the replacement scenario.**

The persistence question replacing C4-3's intent **must be scoped explicitly to
DISTRIBUTIONAL MOVEMENT** — a stated TV-based or support-set persistence
measure — **and must explicitly EXCLUDE any exposure-side condition. It may not
read `exposure_fraction` or any capital-state field.**

This keeps it structurally distinct from C1-2's exposure-persistence intent
**even after C1-2 unblocks**, which is the hazard the package flagged: C1-2 is
RETAINED, so a variant of its intent would put two live scenarios on one
question rather than a new question against a retired one.

**The registration turn implements this as a constraint, not as open design
space.**

### R-CER-5 — THE QUESTION SET, BY CATEGORY

As documented in Section 5.

* **5a — seven candidates, registrable AND scoreable now**: support cap ≤3;
  sum-to-1; closed-set enforcement including the empty string;
  MIXED_OR_UNCERTAIN may not carry mass; boundary consistency (conviction zero
  at a tie); FILTERED-only gating, negative half; EVT-013 never firing on an
  unsubstantiated label switch, negative half.
* **5b — BLOCKED on the estimator ruling**: INSUFFICIENT_HISTORY on thin data;
  EVT-013's substantive firing behaviour; **the prefix property** — appending
  data never changes a past FILTERED call.
* **5c — BLOCKED on a synthetic harness**: ground-truth accuracy against
  planted switches, misclassification costed asymmetrically.
* **5d — BLOCKED on estimator AND replay repair**: conviction calibration
  against realized outcomes; benchmarking against alternatives.

**THE GOVERNING FRAME, RATIFIED WITH THE REST.** SR 11-7 (Board of Governors of
the Federal Reserve System & OCC, 4 April 2011) sets three pillars —
conceptual soundness, ongoing monitoring, outcomes analysis. **5a satisfies
CONCEPTUAL SOUNDNESS ONLY, and a set stopping there must not be represented as
validating the detector.** That sentence is ratified, not commentary: it is
what stops seven green invariant checks being read as evidence the regime call
is any good.

### R-CER-6 — DENOMINATOR: +2 FAMILIES

**Ratified: eight new scenarios in two families.**

| | Nominal | ÷ DEFF 2.2000 |
|---|---|---|
| Now | 176 | 80.00 |
| After the five retirements | **171** | **77.73** |
| **After +2 families** | **179** | **81.36** |

Clears the 80 floor **with margin**. Supply-consistent with Section 5's yield
of seven 5a candidates plus the blocked categories, and it avoids the
partial-family justification the +5 option would have required under §46.2's
no-variant rule. **+1 family reaches only 175 / 79.55 and does not clear.**

---

### OPEN, EXPLICITLY NOT RESOLVED HERE

1. **The estimator ruling** — gates 5b and 5d. Still unspecified; the package
   assumes its eventual existence, not its design.
2. **The `deploy()` caller build** — gates C1-2 and C1-3's eventual unblock,
   convergent with open item #54. Verified uncalled at HEAD: `grep` for
   `.deploy(` across `adaptive_apex/` and `tests/` returns no caller.
3. **The remaining three variant pairings** beyond C4-3/C1-2 — left to the
   registration turn's own read against R-CER-3's table.

### WHAT THIS ENTRY DOES NOT DO

- **No scenario is retired, registered, edited or reclassified.** All eight
  C1/C4 scenarios stand exactly as they are until the registration turn.
- No `_INJECTABLE` change, no builder, no pin, no oracle, no `family_*.py`.
- **No gate criterion moves**, and the register is still 176 nominal / 80.00
  effective until the retirement lands.
- The estimator is not designed and the synthetic harness is not built.

Suite unchanged at 1574 passed, 1 skipped.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

## Milestone 14 — addendum 50: §46.3's removal mechanism built — the register
## can now do what the architecture has always authorised

Date: 2026-08-14
**Ratified by: nobody yet** — the enum's name and home are PROPOSED. The gap
and the ruling to build it are the operator's, 2026-08-13: retire properly,
do not work around it.

**NOTHING HAS BEEN REMOVED.** No scenario's status changed, the register is
still 176 in 44 families, and the mechanism is not wired to it.

---

### THE GAP, NAMED (R3)

§46.3 authorises removal — *"A scenario may be removed from scoring only where
it is DEFECTIVE... Three cases qualify"* — and specifies grounds, a stage-exit
review, the REGISTER SIZE consequence and a REVERSAL path. **Nothing
implemented any of it.** Verified at HEAD before building: `Route` carries
R3_MECHANISM_ABSENT, ARCH_GAP_RAISED, SCENARIO_DEFECT, BLOCKED,
OUT_OF_SCOPE_REGISTER, UNCLASSIFIED; `ChangeKind` carries REPAIR and
HARNESS_CHANGE_OUTSIDE_REPAIR. **No REMOVED, no RETIRED, in either.**

`SCENARIO_DEFECT` is a decline route whose scenarios stay in the register and
in `ORACLES` — the six `_DEMOTED` scenarios prove it. **A register that can
BLOCK but never REMOVE cannot execute its own governing section.**

### ACT 1 — THE STATUS, AND WHY A THIRD AXIS (PROPOSED)

`RegisterStatus` — `IN_REGISTER` / `REMOVED` — in `scenarios/removal.py`.

Argued from each enum's subject. **`Route`** answers *which route resolves this
DECLINE*: every member names a route leading somewhere — build it, amend the
architecture, repair it, unblock it. **Removal is not a route to anywhere; it
is the scenario leaving.** **`ChangeKind`** answers *what changed in a pinned
builder*; removal changes no builder.

**The new axis answers a question neither asks: is this scenario in the
register at all.** §46.3 treats that as primary — *"A flagged scenario ...
STAYS IN THE REGISTER."* Membership and scoring-status are **orthogonal**: a
BLOCKED scenario is IN_REGISTER and unscored. Modelling both on one axis is
what would let "blocked" drift into "removed", which is the drift §46.3 spends
two paragraphs preventing.

### ACT 2 — THE EVIDENCE RECORD, AND ITS R3 STATEMENT

`RemovalRecord`: scenario id, §46.3 ground letter, **the defect QUOTED from
oracle source**, the establishing evidence citation, the date, and the
**verdict at removal**. All required; blank or whitespace refused; a ground
outside §46.3's three cases refused.

**R3 — what this enforces that no current check requires.** Nothing today
checks anything about a removal, because nothing today can remove. Beyond that
baseline, four properties no existing check has an analogue for: the ground
must be one of §46.3's three letters rather than free prose; the defect must be
**quoted** rather than described, since §46.3 requires evidence *"written so a
non-technical reader can check the claim"* and a paraphrase is not checkable
against source; the verdict at removal is **mandatory**, which no decline
record requires; and removing the same scenario twice is refused, because a
second removal would overwrite the grounds the first was reviewed against.

### ACT 3 — REGISTER COUNTING

**What reads the register total today**, verified at HEAD:
`apex_harness_m11.scenario_ids()` (sorted `ORACLES`); `_family_sizes()` in
`test_gate_effective_n_ceiling` (`ORACLES_M9 + ORACLES_M11`);
`registered_predictions.py:367,386`; `scripts/emit_register_rows.py:160`. All
derive membership from `ORACLES` in the two harnesses.

**Each must exclude removed ids.** `RemovalRegister.in_register()`,
`register_size()` and `family_sizes()` provide that, taking the id set as
input rather than reaching for the live register.

**NO GATE CRITERION MOVED, and the mechanism is built so it could not.** The
register starts EMPTY and is wired to nothing; with an empty register every
count is the identity function. `test_apex_gate.py:56` (`nominal_n == 176`)
and `test_gate_effective_n_ceiling.py:77` (`sum(sizes) == 176`, `len == 44`)
are **untouched and passing**. They are the tripwire working as designed and
they fail deliberately when the register actually changes — the ceremony's
problem, gated on two rulings not yet made.

`family_sizes` reports an emptied family as **zero rather than an absent key**,
because families are the unit §46.2 legislates in and a vanished key would
understate what the register lost.

### ACT 4 — REVERSAL, AND THE ANTI-GAMING ARGUMENT

`ReversalRecord` mirrors the removal in rigour: what established the scenario
is NOT defective, the citation, the date — all required. Reversing something
never removed is refused, or a reversal becomes a back door into the register,
and the register's size is a gate input.

**§46.2 line 65 treated as load-bearing.** *"A registered scenario may not be
replaced, re-parameterised or reclassified to make a result more favourable."*

**Removal costs coverage and cannot buy a pass by itself** — §46.3's REGISTER
SIZE clause makes the total the denominator, and *"a register that falls below
that size cannot satisfy 46.5 whatever the verdicts."* A smaller register is a
HARDER gate. That is structural and needs no policing.

**One vector survives, and it is the only one.** §46.5's per-scenario floor
means a single failing scenario fails the gate — so removing a FAILING
scenario *does* make the result more favourable. `verdict_at_removal` is
therefore mandatory, and `awaiting_stage_exit_review` names exactly those
removals, so the reviewer's attention lands where the incentive is rather than
spread evenly.

**Not refused outright, deliberately**: a scenario can be both failing AND
genuinely defective, and refusing would make a real defect unremovable for
having been red. What it cannot be is quiet.

### ACT 5 — TESTS

15 added, `tests/test_scenario_removal.py`. Suite **1574 → 1589 passed, 1
skipped**; the delta is exactly the new file. Incomplete grounds refused (five
parametrised cases); ground outside the three letters refused; removed
scenario excluded from the count; empty register changes nothing; emptied
family reads zero; reversal without record refused; reversal returns the
scenario; reversing a non-removal refused; double removal refused; failing
removal flagged; **BLOCKED and REMOVED asserted non-interchangeable**,
including that `Route` still has no REMOVED member.

### AWAITING RATIFICATION

The enum's **name** (`RegisterStatus`), its **two members**, and its **home**
(`scenarios/removal.py`).

### WHAT THIS ENTRY DOES NOT DO

- **Removes nothing.** No scenario status changed; register still 176/44.
- Does not touch `family_*.py`, oracles, pins, the fidelity test, or the three
  176 assertions.
- Does not perform the §46.3 size amendment or the ceiling recomputation —
  both are the owner's, both pending, and both gate the ceremony.
- No estimator, no `deploy()` caller, no Track B.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

## Milestone 14 — addendum 51: §46.3's size clause amended, and the
## conformance check that binds it to the register

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-13** — R-REG-1 and R-REG-2, implemented here.

**NOTHING IS RETIRED OR REGISTERED.** The register still holds 176 in 44
families; the ceremony is the next turn.

---

### R-REG-1, VERBATIM

*"§46.3's size clause amended. From '176 scenarios in 44 families' to '179
scenarios in 46 families,' with the effective floor recomputed as derived from
it: 179 ÷ 2.2 = 81.36. Attached requirement: a conformance check binds the
architecture's stated size to the register's actual size — divergence fails the
suite, naming both figures and the §-reference. The check detects and reports;
it never amends (§51.3)."*

### R-REG-2, VERBATIM

*"The effective-N floor stands at 80. The floor is a ratified adequacy
criterion, independent of register size; it does not track the register. The
enlarged register clears it with 1.36 of margin, and that margin is intentional
headroom against a future retirement re-breaching."*

### A WORDING TENSION BETWEEN THEM, RESOLVED IN R-REG-2's FAVOUR

R-REG-1 says *"the effective floor recomputed as derived from it: 81.36"*;
R-REG-2 says *"the floor stands at 80… it does not track the register."* Read
together, **81.36 is what the register YIELDS, not the floor** — the floor is
80 and the margin is 1.36. §46.3's amended text says so explicitly, because a
section that called 81.36 "the floor" would have the register setting its own
adequacy bar, which is the coupling R-REG-2 exists to forbid.

### ACT 1 — THE AMENDMENT, GROUND 51.1(e) EXTENSION

**Before:** *"REGISTER SIZE. Removals are counted. The register is sized at 176
scenarios in 44 families, and the gate's effective count is computed from it; a
register that falls below that size cannot satisfy 46.5 whatever the
verdicts."*

**After:** the same clause with 179/46, plus: *"[AMENDED 2026-08-14, ground
51.1(e) EXTENSION] The effective count this size yields is 179 / 2.2000 =
81.36. It is not the floor: the effective-N floor is 80 under 46.2 and does not
track the register, so the enlarged register clears it with 1.36 of margin,
which is deliberate headroom against a future removal re-breaching it."*

**Ground (e) EXTENSION, not (d) SUPERSEDED.** (d) covers *"a state of the
system that is no longer the case"* — but 176/44 IS still the case at the
moment of amendment, and it was correct when written. The register is GROWING,
under §46.2's own direction that *"additional FAMILIES shall be registered"*,
and §51.4 makes a list the architecture expects to grow extensible under (e)
*"without the extension being treated as a defect in what came before."* (d)
would imply the original figures were wrong. They were not.

Removal, repair, BLOCKED and the rest of REGISTER SIZE are untouched.

### ACT 2 — THE CONFORMANCE CHECK

`tests/test_register_size_conformance.py`, 4 tests. Second application of
R-OM-2's pattern.

**Source of truth: the vault text is read directly.** The alternative — a
recorded constant in the repo — is the very defect the check exists to catch: a
second copy of one fact, free to drift from the section it claims to mirror
while the test passes against the copy. Reading the section means the test
cannot pass while disagreeing with the architecture. The cost is stated:
coupling to the vault's presence, so the check SKIPS when the section is
absent, and a fourth test asserts the skip is by ABSENCE ONLY — a parse failure
FAILS, because a check that cannot read its figure must not report success.

**THE RED-BETWEEN-TURNS HANDLING — neither offered option was taken.** An
expected-red suite normalises red and masks the next real failure; a
self-expiring allowance is a check switched off, and a check that is off is not
a check.

Instead the pair (stated, actual) must be in one of **two declared states**:

* `PRE_CEREMONY` — stated 179/46, actual 176/44, carrying its closing
  condition by name.
* `POST_CEREMONY` — stated and actual agree.

**Anything else fails.** During the interval the check still checks: the
register is pinned at exactly 176/44, so a half-completed ceremony — 177, or
179 in 45 families — is RED, which a blanket allowance would have hidden. When
the ceremony lands, the interim state stops matching and equality is required
thereafter, so the allowance cannot outlive its purpose by being forgotten.

A second test pins the STATED size at (179, 46) independently, so an amendment
reverting §46.3 to 176/44 cannot make the check pass by agreeing with the
un-ceremonied register — green for the wrong reason.

### ACT 3 — THE RECOMPUTED ASSERTIONS

**`test_apex_gate.py` — this IS the ruled recomputation, not a criterion
drifting.** R-REG-2 authorises it explicitly. Renamed
`test_the_full_register_clears_the_floor_with_margin`; the arithmetic is in the
test's own docstring:

    register 179 in 46 families · DEFF 2.2000 · yields 81.36
    floor 80 (UNCHANGED) · margin 1.36

**The substantive half is the change from EXACT EQUALITY to CLEARANCE WITH
MARGIN.** The old form pinned the register to the precise size that cleared the
floor and nothing else, so any change at all broke it. Margin is the point.

`_suite()` gained an `n_scenarios` parameter: the post-ceremony register is not
four-per-family — retirements leave short families — so a helper that can only
build multiples of four cannot express it.

**`test_gate_effective_n_ceiling.py`** reads the LIVE register, so it takes the
same two-declared-states pattern rather than a bare 179/46 that would be red
for the whole interval. Renamed
`test_the_register_matches_a_declared_size_state`. The uniform-size assertion
`{4}` is **retired deliberately, not relaxed**: retirements leave short
families, so `{4}` stops being true of the register, and asserting it would pin
a property the architecture no longer has. What replaces it is the bound that
actually governs `m`: no family exceeds 4. In the interim state `{4}` is still
asserted, because it is still true there.

### ⚠ ARITHMETIC FLAGGED, NOT RESOLVED

**179 in 46 families does not appear reachable from the ratified ceremony.**

R-CER-1 retires *"five limbs across four scenarios"* — but **C4-4 is SPLIT, not
removed**: its confidence limb goes, its closed-set limb is *"retained,
unmodified, in place."* So C4-4 remains a registered scenario, and only FOUR
whole scenarios leave: C1-4, C4-1, C4-2, C4-3.

    176 - 4 = 172, + 8 new = 180 in 46 families, yielding 81.82

R-CER-6's 171 → 179 counts the C4-4 limb as a whole scenario leaving. Reaching
179 requires C4-4 removed entirely, which contradicts R-CER-1's retention of
its closed-set limb — and would leave family C4 empty.

**A second problem underlies it:** a LIMB cannot be retired without editing the
oracle, and `family_c_rev.py` is byte-pinned. The removal mechanism built in
addendum 50 operates on whole scenarios (`RemovalRecord.scenario_id`), as
§46.3's REMOVAL clause does.

**Implemented as ratified regardless**, because the figures are ruled and the
conformance check built this turn is exactly what adjudicates: if the ceremony
produces 180, the check goes red naming both figures, and §46.3 is re-amended.
That is the mechanism working, not failing.

### SUITE

**1589 → 1593 passed, 1 skipped.** +4, the conformance file. No test is red;
no existing test was edited except the two ruled recomputations.

Status: **M14 BLOCKED, unchanged.**


## Milestone 14 — addendum 52: the C1/C4 register-size ceremony, performed —
## four retired, eight registered, §46.3 at 180/46, ICC pinned at 0.4000

Date: 2026-08-14
**Ratified by: Hussain** — R-CER-1..7 (2026-08-13/14) and R-REG-1..3.

**THE REGISTER HAS CHANGED.** 176 in 44 families → **180 in 46 families**.

---

### R-REG-3, VERBATIM, AND WHY IT MATTERS MOST

*"The ICC ceiling is pinned at 0.4000, independent of register size."*

The arithmetic that forced the ruling:

    register-derived ceiling = (nominal / floor - 1) / (m - 1)
      at 176 in 44 families:  (176/80 - 1) / (4 - 1)     = 0.4000
      at 180 in 46 families:  (180/80 - 1) / (3.913 - 1) = 0.4333

**A criterion that tracked the register would let growing the register buy ICC
slack.** Registering scenarios would loosen the gate on a dimension nobody
intended — §46.2 line 65's prohibition on reclassifying *"to make a result more
favourable"* arriving by the back door. The gate runs at measured ICC 0.3051
against 0.4000; moving the ceiling to 0.4333 would hand over headroom nobody
ruled.

**The decoupling mirrors one already in force**: the floor is 80 while the
register yields 81.82. Yield and floor diverge; derived ceiling and applied
criterion now diverge for the same reason. Both figures are asserted in
`test_gate_effective_n_ceiling`, so the gap stays visible rather than becoming
folklore.

### THE FOUR REMOVALS — §46.3 ground (b), evidence recorded

Performed through the ratified mechanism. **`family_c.py` and
`family_c_rev.py` are untouched**: a removal is a `RegisterStatus` change,
which is why the third axis was built.

* **C1-4** — quoted: `regime_changes = sum(1 for a, b in zip(after,
  after[1:]) if a.regime_declared != b.regime_declared)`. §21: *"A transition
  is a change in the distribution, not a switch between labels."* The oracle's
  core measure is the quantity the architecture excludes.
* **C4-1** — quoted: the `cost_schedule_used == "MOMENTUM"` filter. The field
  carries the cost-provenance identifier, `{schedule_id}@{schedule_version}`,
  shaped like `KRAKEN_BTC_USD_SPOT_TAKER@v3`. **It can never equal "MOMENTUM",
  so the limb is unreachable BY CONSTRUCTION — under any regime implementation
  whatsoever.** This ground is INDEPENDENT of the regime rulings: it would hold
  if §21 had never been amended.
* **C4-2** — the identical defect inverted (`"REVERSION"`).
* **C4-3** — quoted: the `PERSISTENCE_OBSERVATIONS` guard on
  `regime_declared`, which §21 makes a PROJECTION. Persistence-on-projection is
  the transitions clause inverted.

All four carry `verdict_at_removal = "NOT_SCORED (NOT_REGISTRABLE)"`, so none
triggers `awaiting_stage_exit_review` — **removing them cannot have made any
result more favourable, because none was scored.**

### C4-4 — RETAINED ENTIRE, KNOWN DEFECT RECORDED (R-CER-7)

The C4-4 split was **unimplementable**: a limb lives inside one oracle
function, excising it requires editing byte-pinned `family_c_rev.py`, and the
removal mechanism operates on whole scenarios as §46.3's clause does.

**Mechanism, proposed: `KnownDefect`, a subclass of `RemovalRecord`.** The
evidence burden is identical — ground letter, quoted defect, citation, date,
verdict — and only the CONSEQUENCE differs, so sharing the validation means a
known defect cannot be recorded with less rigour than a removal.

**Two alternatives rejected.** *A field on the register row*: there is no
register-row object — rows are derived, and it would have to be invented for
this. *The decline-evidence structure*: wrong subject — a decline says "this
was not scored", while C4-4 IS scored and grades on its sound limb, so `Route`
would say something false.

C4-4's confidence limb now stands as a recorded defect whose failures are
**expected rather than informative**; its closed-set limb continues to grade.

### THE EIGHT REGISTRATIONS, WITH CARRY-FORWARD MAPPING

**RG1 — the call is well formed**

| Scenario | Intent | Distinct because |
|---|---|---|
| RG1-1 | anti-thrash **← C1-4** | measures distributional movement, not label switches |
| RG1-2 | **machinery-derived** | support cap ≤3 and sum-to-1; no retired ancestor |
| RG1-3 | demotion **← C4-1/C4-2** | reads the distribution, not a cost-provenance field |
| RG1-4 | ambiguity-declared **← C4-4 closed-set half** | membership at the contract boundary, not a scalar threshold |

**RG2 — persistence, and three BLOCKED**

* **RG2-1** — the persistence replacement for C4-3, under R-CER-4's binding
  constraint: scoped to distributional movement, and **forbidden from reading
  `exposure_fraction` or any capital-state field**. That constraint is written
  into the oracle's own docstring, because it is what keeps it structurally
  distinct from C1-2's retained exposure-persistence intent **after C1-2
  unblocks** — which is when the hazard bites.
* **RG2-2 / RG2-3 / RG2-4** — registered **BLOCKED**, not deferred and not
  omitted, each naming its unblocker: the estimator. RG2-4 is the **prefix
  property**, the single most important anti-lookahead check per the external
  basis.

**All eight carry a route at registration.** The unclassified backlog held flat
at 60 — registering eight scenarios with nothing decided would have raised it,
and `test_the_unclassified_backlog_only_falls` is right that a rise is always
wrong. The decline-evidence machinery enforced §46.3's *"a flagged scenario
names what would unblock it"* during the build, refusing every BLOCKED record
until `unblocked_by` was supplied.

### THE COVERAGE STATEMENT (§46.3)

**What the swap changes about domain C.** Domain C loses four scenarios — C1
falls from 4 to 3, C4 from 4 to 1 — and gains none; the eight registrations
land in two NEW families, RG1 and RG2. Domain C's coverage therefore NARROWS,
and the regime questions now live under their own families rather than inside
the domain whose scenarios they replace. That is deliberate: the retired four
tested regime behaviour through fields that do not carry it, and rebuilding
them in place would have inherited the surface that made them defective.

**Covered.** The well-formedness of a regime call — support cap, normalisation,
closed-set membership, the derived-conviction boundary, and the negative half
of transition firing. These exercise `RegimeCall`, `contracts/regime` and
`regime_events.detect` against the committed contract.

**Uncovered, and acceptable at this stage.** Everything requiring an estimator:
thin-history declaration, substantive transition firing, the prefix property,
ground-truth accuracy against planted switches, and conviction calibration
against realised outcomes. These are registered BLOCKED with named unblockers
rather than omitted, so the register states what it cannot yet demonstrate.
They are acceptable now because the estimation model is unruled — scoring a
placeholder would measure the placeholder.

**5a satisfies conceptual soundness only; a set stopping there must not be
represented as validating the detector.**

Under SR 11-7's three pillars — conceptual soundness, ongoing monitoring,
outcomes analysis — the scoreable set reaches the first and neither of the
others.

### §46.3 RE-AMENDED, 179 → 180

Ground 51.1(e) EXTENSION, as before; re-amended the same day under R-CER-7
because the C4-4 split proved unimplementable, so four whole scenarios leave
rather than five limbs.

**The conformance check forced it** — exactly as designed. It is now in
POST_CEREMONY equality: stated 180/46, actual 180/46.

### THE REGISTER'S FINAL COMPOSITION

| | |
|---|---|
| Nominal | **180 scenarios** |
| Families | **46** |
| Yield | 180 / 2.2000 = **81.82** |
| Floor | **80** (§46.2, unchanged) |
| Margin | **1.82** |
| ICC criterion | **0.4000, PINNED** (R-REG-3; register-derived value 0.4333) |

**No gate criterion moved.** Scored scenarios unchanged at 96, effective N
unchanged at 43.64, E2-3 and E2-4 still below the §46.5 floor. The four retired
scenarios were never scored; the eight registered are BLOCKED.

### WHAT THIS ENTRY DOES NOT DO

- No builder is written for any RG scenario; registration precedes
  construction, and all eight are BLOCKED with named unblockers.
- No estimator, no `deploy()` caller, no Track B.
- No pinned file modified; the fidelity test is green and unedited.

### SUITE

**1593 passed, 1 skipped, ZERO RED.**

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 53: the estimator seam widened, and half of
## FILTERED made verifiable

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-EST-1 and R-EST-2, implemented
together because both touch the same two functions.

---

### R-EST-1, VERBATIM

*"The estimator seam receives a window of market events, not a single event.
Basis: a fitted approach (Hamilton's regime-switching filter, Rabiner's
forward algorithm) requires prefix access a single-event seam cannot provide;
a stateless rules estimator is unaffected, since it may ignore depth it does
not use."*

### R-EST-2, VERBATIM

*"The seam carries `computed_at`. Basis: a stateful estimator cannot stamp,
order, or replay its own transitions without knowing the moment of the call it
updates on — and the discipline already exists at `observe(*, equity,
computed_at)`, which refuses a reading without one on the stated principle
that a caller who has not decided what timestamp a value belongs to has not
decided whether it is replayable."*

### THREADED, NOT DERIVED — AND WHY THE PRECEDENT DID NOT WIN

`computed_at` could have been derived from the window's last element's `ts`,
and `pipeline.py:355` is the precedent — *"off the market event's own ts,
threaded, never a clock read."*

**The ruling says threaded, and the reason is the failure mode.** A derived
moment is **silently wrong** when the window is empty, or when its last
element carries no `ts` — both states this build produces routinely. A
threaded parameter forces the caller to decide, and a caller who has not
decided has not decided whether the call is replayable.

`assess()` and `estimate()` both take it keyword-only with **no default**, so
omission is a `TypeError` at the call site rather than a plausible-looking
timestamp deeper in. Asserted directly by
`test_computed_at_is_required_and_has_no_default`.

**Cheap because SVC-024 has zero callers.** Verified before changing: the only
`.assess(` hits in the estimate are the demoted `TrendRegimeModel`, which is a
different class. Every future call site would have raised the price.

### THE FILTERED SPLIT — STATED PRECISELY, IN CODE AND HERE

**The mark is HALF VERIFIED and HALF ASSERTED. It is not "now verified", and
no comment, docstring or test in this build says that it is.**

Two things carry information into a regime call:

1. **THE OBSERVATIONS it was computed from — VERIFIED as of this turn.** With
   a window of timestamped events and a known call moment,
   `_verify_observation_side_filtered` refuses any element postdating
   `effective_at`, at construction, alongside the fourteen existing
   invariants. An element AT `effective_at` is permitted — it was available.
2. **THE PARAMETERS the estimator carries — STILL ASSERTED.** A model fitted
   on data from after `effective_at` produces a call stamped FILTERED where
   the mark is false, and nothing in the mechanism can tell.
   `RegimeCall.model_version` is a bare string: it identifies a model but
   carries no knowledge time, so there is nothing to compare against.

**A stated limit of the verified half**, recorded rather than discovered: an
element with no readable `ts` is SKIPPED, not refused. It cannot be shown to
postdate anything, and refusing it would make the check reject windows it has
no evidence against.

**The overclaim guard is a test, not a comment.**
`test_the_parameter_side_of_filtered_is_still_asserted` asserts that
`RegimeCall` carries no parameter-knowledge-time field, and its docstring says
it SHOULD START FAILING and be retired deliberately once one exists — so a
later reader cannot conclude from a green suite that FILTERED is checked.

### WHAT CLOSING THE PARAMETER SIDE WOULD NEED

Four things, none of which exists:

1. **The parameter set's identity** — distinct from `model_version`, which
   names a model rather than a fitted instance.
2. **Its knowledge time** — when the parameters became known.
3. **A resolution rule** binding that knowledge time to the call's
   `effective_at`.
4. **A refusal on violation**, at construction.

**§29's cost registry is the shape**, and it is already in the estate:
`CostSchedule.covers(as_of, known_by)` for the resolution rule, and
`CostRegistry.resolve`'s posture of raising on absence AND on ambiguity — no
default, no nearest match, no silent tie-break. Building it is a separate act
and needs the model class ruled first, since a parameter set's identity
depends on what a parameter set is.

### THE PLACEHOLDER'S DEAD BRANCH — MORE CONSPICUOUS, NOT REPAIRED

The plan pass found `PlaceholderEstimator` reads `trend_up_d` and
`trend_strength_d`, **fields that exist nowhere in the repository**, so its
informative branch is unreachable and it always emits a flat distribution plus
INSUFFICIENT_HISTORY.

**The seam change makes this more conspicuous, as anticipated.** The estimator
now receives a whole window and reads one field off its last element — a
signature that advertises depth against a body that uses none, and a body
whose one use is of fields nothing produces. `test_the_placeholder_may_ignore
_depth_it_does_not_use` pins the current behaviour honestly: one event and
three produce the identical call.

**NOT REPAIRED.** Fixing it means choosing a model class, which is unruled.

### SUITE

**1593 → 1602 passed, 1 skipped.** +9, the new seam tests. No existing test
edited; zero red.

### WHAT THIS ENTRY DOES NOT DO

- Does not verify FILTERED. See the split above.
- Does not choose a model class, repair the placeholder, or wire SVC-024 into
  the pipeline — it still has no callers.
- Does not touch Track B, `deploy()`, or any pinned file. No gate criterion
  moves; the register is unchanged at 180/46.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 54: Track B — the N-timeframe foundation, source
## provenance, and the removal of the fabrication

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-TB-1 and R-TB-2.

**THE R-BV-1 FABRICATION IS GONE.** One series no longer produces two named
resolutions anywhere in the estate.

---

### R-TB-1, VERBATIM

*"Every dataset declares its bar interval in a sidecar file travelling
alongside it, and the loader performs a mandatory spacing cross-check,
refusing on mismatch. Neither half suffices alone: a declaration can be wrong
undetected; measured spacing yields a number without a unit (bars.csv spaces
at 60 units, unit unstated). Posture follows CostRegistry — no default, no
nearest match, raise rather than guess. Filename parsing is refuted as a
provenance source on evidence at HEAD: data/btc_1m_march.csv is uniform
14400-second spacing (4-hour bars) behind a filename whose '1m' means one
month of history — a parser would be wrong by 240×. It survives only as an
additional cross-check."*

### R-TB-2, VERBATIM

*"Feature building, data loading, and provenance are shaped to accommodate N
timeframes from the outset; adding a resolution is registering another series
with its own sidecar and spacing check, never a rewrite. Trading, testing, and
backtesting are all expected to run across multiple timeframes, so no
single-resolution assumption may be baked into what you build now. The
foundation is populated with the series that honestly exist today: where a
timeframe's series is absent, its features are simply not built — not
defaulted, not fabricated, not inferred from another resolution. This resolves
the h4 question as a consequence: h4 is not 'optional' — it is one of N
timeframes, present when its series is. Anything downstream requiring an
unloaded resolution fails clearly rather than receiving a manufactured number
(§35: a path unable to state a resolution honestly gets no observation, not a
default)."*

---

### THE SIDECAR — A PARALLEL CONVENTION, NOT AN EXTENSION

`<filename>.provenance.json`, beside the data file, one per series. The FULL
filename plus the suffix, so two files sharing a stem cannot share a sidecar.

Required, none defaulted: `schema_version`, `series_id`,
`bar_interval_seconds`, `timestamp_unit`, `timestamp_convention`,
`interval_declared_by`, `symbol`, `venue`, `source`.

**Why not extend `breadth_build_summary.json`.** Three reasons, and a fourth
that only appeared on inspection.

1. A build summary describes HOW A FILE WAS PRODUCED; provenance declares WHAT
   A FILE IS. A vendor CSV was never built and would never acquire one.
2. It covers a DIRECTORY, not a file — it sits beside two CSVs and describes
   one. Provenance must be one-to-one with the series or it cannot travel
   with it.
3. Extending it would make provenance optional-by-construction for every
   dataset without a builder, which is the "declaration silently absent"
   failure in a new place.

**4. A CLOSER PRECEDENT EXISTS AND IS DEAD.**
`adaptive_apex/data/markets/MANIFEST.json` declares `"bar_interval": "5m"` for
eight series — a directory-level declared interval — and **no code in this
repository reads it.** The plan pass named `breadth_build_summary.json`'s
omission of an interval as the original finding; the sharper finding is the
manifest that DOES state one and is read by nothing. A declaration with no
check is not weak evidence, it is a comment. That is the strongest single
argument for the mandatory cross-check, and it was sitting in the estate.

### THE CROSS-CHECK: THE MODAL RULE, AND WHY NOT EQUALITY

**The MODAL spacing must equal the declared interval, and every spacing must
be a whole multiple of it.**

Equality across all spacings would refuse correct data, and **this estate has
already paid for that error once**: `data_integrity._baseline_spacing` used a
median and refused 396 of the first 401 bars of S023's real backtest, because
a daily equity feed spaces at {1,1,1,1,3} days across a weekend. It was not
detecting stale data; it was detecting Mondays.

The mode survives that. Missing bars add LARGER multiples and never change
which step is most frequent.

**The irregular case, verified against the real file.** `isus_daily.csv`:
2927 spacings, mode 86400, `multiples_seen = (1, 2, 3, 4, 5)` — weekends and
holidays, all whole multiples, PASSES. `sp500_breadth_daily.csv` likewise.
`BTCUSDT_1d_full.csv` carries one 31-day hole; `multiples_seen` includes 31,
so the interval is confirmed and the hole is REPORTED rather than smoothed —
whether a 31-day hole is acceptable is the caller's judgement, and this check
cannot make it for them.

**The unitless case.** `bars.csv` spaces at 60. The sidecar's `timestamp_unit`
is what turns that into a duration: the SAME three timestamps pass as
1-minute bars under `seconds` and are refused under `milliseconds`. **No
sidecar was written for `bars.csv`**, deliberately — nothing independent
states its unit, and writing one from the file would invent the provenance
this mechanism exists to require. It is now unloadable, which is the correct
outcome.

**Every threshold, with its basis (R1).**

* `MULTIPLE_TOLERANCE_SECONDS = 0.0` — **chosen a priori at zero.** Every
  series in the estate carries exact integer epoch stamps (verified:
  `bars.csv` 1000/1060/1120; `btc_1m_march.csv` 1772323200.0;
  `BTCUSDT_1d_full.csv` 1502928000; `isus_daily.csv` ISO dates → exact UTC
  midnights). No jitter has been measured, so any non-zero figure would be a
  number with nothing behind it. Set from a real feed's measured jitter if one
  ever arrives — not guessed now to leave room.
* `MIN_SPACINGS = 2` — **derived from what a mode is.** One spacing cannot
  distinguish the interval from a gap. Below it the loader RAISES; a short
  file is not an exempt file, because an exemption of that shape is how a
  default returns.
* **No modal-dominance FRACTION** — a "mode must be ≥X%" rule needs an X and
  no measurement supplies one. The mode is required only to be UNIQUE; a tie
  raises. The whole-multiple rule already refuses the shapes a fraction would
  catch.

**Filename parsing, refuted on the evidence.** `btc_1m_march.csv` verifies at
uniform 14400s across all 185 spacings — 4-hour bars — and
`filename_hint_conflicts` reports True for it, deliberately, as a prompt to
re-read the filename and never as evidence about the data.

**Circularity is recorded, not dressed up.** `interval_declared_by` is a closed
set of three, and `MEASURED_FROM_FILE` carries `declaration_is_independent =
False`, because a sidecar written from the file it is checked against passes
by construction. `btc_1m_march.csv` is the estate's one such file and says so
in its own notes.

### THE N-TIMEFRAME STRUCTURE — AND EXACTLY HOW FAR "N" REACHES

`SeriesSet.from_paths([...])`. **Adding a resolution is one more path.**
Nothing enumerates permitted resolutions: `resolution_name()` DERIVES the name
from the interval, so 15m or 3d already have names. One alias is declared —
daily's field suffix is `_d`, not `_1d` — because renaming that contract would
change the check side of eleven test files.

**Asked for a resolution it was not given, it raises `ResolutionAbsent`**
naming what was asked, listing what is present, and stating that no default
and no nearest match will be substituted — `CostRegistry.resolve`'s posture.
Two series claiming one resolution is refused: which one silently wins is the
bug.

**WHERE N STOPS, STATED RATHER THAN CLAIMED AWAY.** The series layer admits
any interval with no code change. The FEATURE layer defines families for `_d`
and `_4h` only. A 1h series registers and verifies cleanly and then has
nothing to compute — `FeatureFamilyUndefined`, which says in terms that this
is the feature layer's gap and not a defect in the data. Adding a family is
one table entry plus a builder: additive, not a rewrite, and not free.

### THE FABRICATION REMOVED, AND THE BLAST RADIUS

Both `_event_to_market_event` methods and `ReplayFeatureEnricher` now emit the
ONE family named by the adapter's verified resolution. `require_source_
resolution` refuses any adapter that cannot state one, at the seam where the
path is assembled rather than several frames later.

**A consumer that asks for an absent resolution gets `ResolutionAbsent` at the
line that wanted the value.** `FeatureBundle.h4` holds an `AbsentResolution`
sentinel rather than `None`, because `'NoneType' object has no attribute
'zscore'` names neither the resolution, nor why it is missing, nor the fix.
The sentinel is falsey, so `if features.h4:` is a plain check with no
exception. Field names and every existing construction are unchanged.

**The blast radius was DEEPER than the plan pass found.** `H4FeatureBuilder.
build`'s `float(market_event["close_4h"])` was named, and `FeatureEngine.
enrich` now builds the families whose keys are present. But the binding
constraint was one layer above: **`config/system.yaml`'s
`gates.data_integrity.required_fields` names `close_d` AND `volume_4h`** — the
ingest gate required every event to carry two resolutions. That is the R-BV-1
fabrication written into CONFIGURATION, and no honest single-resolution event
could ever have passed it. Found the way such things are found: a daily-only
replay came back SKIPPED at INGEST on `volume_4h`, 60 bars out of 60.

`DataIntegrityGate` is now resolution-aware, and **the relaxation is not a
relaxation**: an event carrying a `resolutions` key is required to have the
configured stems at EVERY resolution it declares and none it does not — so a
daily-only event must carry `close_d` AND `volume_d`, which the fixed list
never asked for. An event that declares nothing takes the old branch
unchanged, which is where the live and fixture paths sit.

### THE ALIGNMENT RULE — **PROPOSED, 2026-08-14, AWAITING RATIFICATION**

    A decision taken at moment `t` may use, from any resolution, only bars
    whose CLOSE time is at or before `t`. A bar still open at `t` does not
    exist for that decision.

* **Clause 1 — close, not stamp.** *Basis: primary, ARCH-06 §35, "only data
  available at the time it describes."* A bar's high, low, close and volume
  are unknown until it closes. **Which moment the stamp denotes is therefore
  part of provenance**, and `timestamp_convention` became a required sidecar
  field because of this clause: Binance klines are OPEN-stamped, so reading
  `btc_1m_march.csv`'s bars as available at their stamps would be a silent
  four-hour lookahead that nothing in this estate would currently catch.
* **Clause 2 — at `t` admissible, after `t` not.** *Basis: primary,
  consistency with `RegimeAssess._verify_observation_side_filtered`
  (addendum 53), which permits a window element AT `effective_at` and refuses
  one after.* Two anti-lookahead rules in one estate must not differ by one
  bar; whichever were chosen, choosing it twice is the point.
* **Clause 3 — no carry-forward beyond the last close.** *Basis: chosen a
  priori.* Advancing a stale bar toward `t` manufactures a bar that never
  existed — the R-BV-1 defect in a different costume. Staleness is real
  information and is REPORTED (`VisibleWindow.staleness_seconds`).

**It is not a resampling rule** and deliberately says nothing about building a
daily bar from six 4-hour bars: aggregation needs a session boundary, and Apex
has no session calendar — the same absence `_baseline_spacing` documents and
family J1 is waived for. A rule that silently assumed UTC midnights would be
that gap re-entering as an assumption.

**Built and tested, not wired.** No path merges two series, because doing so
would put an unratified alignment into force.

### R-BV-1 WARNING BLOCKS — RETIRED, AGAINST BOTH CONJUNCTS EXPLICITLY

§35 line 80's two conjuncts, each assessed:

**(1) The path can state a resolution its source supports — MET.** Every
replay/backtest adapter now loads a sidecar and passes the spacing
cross-check before it will construct, and `require_source_resolution` refuses
an adapter that cannot state one. A path with an unprovenanced file does not
run at an assumed resolution; it does not run.

**(2) The path no longer maps one series into two named resolutions — MET.**
One series, one family, named by the verified resolution.

Both met, so **all eight path blocks are retired**, dated 2026-08-14:
`run_replay.py`, `run_strategy_tester.py`, `scripts/s023_backtest.py`,
`scripts/s023_kill_criteria.py`, `replay_runner.py`,
`replay_feature_enricher.py`, `t1_strategy_tester.py`,
`breadth_replay_adapter.py`.

**THE INVALIDITY OF RUNS ALREADY MADE IS NOT RETIRED AND CANNOT BE.** No code
change makes a past run valid. `trend_breakout_v1` and `mean_reversion_v2`
replay/backtest results stay INVALID per D-1; those records live in
`alpha/registry.py`, `alpha/__init__.py`, `trend_breakout_v1.py` and
`README.md` and are deliberately untouched. Those four were never among the
eight — the eight are the sites carrying "retired only by the R3 build that
removes the duplication", and the four carry the result verdict instead.

### A REAL LOSS, RECORDED RATHER THAN RE-TUNED — R6 NEEDS A RULING

**The determinism harness's R6 detection threshold moved from ~250 to ~2500 on
a ~29,000 price — 0.9% to 8.6%.**

R1–R7 ran a single DAILY series through `trend_breakout_v1`, which reads
`features.h4`. That was only ever possible because the replay path wrote the
`_4h` family from those same daily bars: **R1–R7 were digesting the
fabrication.** With it removed the harness runs a daily model on daily data,
and the serialized result carries only the regime call — a threshold decision,
blind until the threshold moves. Measured, not guessed: 1500 and 2000 are
invisible; 2500 localises at index 150.

This is a genuine reduction in a determinism guarantee's resolving power. The
route back is a two-series fixture, which needs the alignment rule above
ratified first. **Recorded as a finding for ruling, not treated as a fixture
detail.**

### SUITE

**1602 → 1644 passed, 1 skipped. Zero red.**

* **+42 tests, all new**: 38 in `test_series_provenance_and_alignment.py`, 3
  in `test_csv_replay_adapter.py`, 1 in `test_replay_runner.py`.
* **Fixture updates, no test deleted and no assertion weakened**: sidecars
  added to seven fixture writers; four fixtures grown from one or two bars to
  three (a one-spacing file is refused, not exempted); `_event` in
  `test_replay_feature_integrity.py` stopped writing both families from one
  close — it was reproducing the fabrication inside a fixture and hiding what
  the enricher itself emitted; two harnesses swapped `trend_breakout_v1` for
  the daily-only `EmaRegimeV3`, because a daily series cannot honestly feed a
  model that reads 4h.

### WHAT THIS ENTRY DOES NOT DO

- Does not ratify the alignment rule. PROPOSED.
- Does not acquire any series. Missing resolutions are an acquisition item;
  the structure is built and populated with what exists.
- Does not wire multi-series replay, touch the estimator or SVC-024, or go
  near `deploy()`, C1-2/C1-3 or any pinned file.
- Does not revalidate any past run.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 55: the two-series fixture — R6's sensitivity
## restored, and past its original figure

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-TB-3, the alignment rule.

**R6: 0.9% before → 8.6% after the fabrication was removed → 0.00003% now.**

---

### R-TB-3, VERBATIM

*"A decision at moment t may use, from any resolution, only bars whose close
time is at or before t. A bar still open at t does not exist for that
decision. Riders: a stale bar is reported stale, never carried forward —
advancing one manufactures a bar that never existed; 'at t' is admissible,
after t is not (consistency with the seam's observation-side verification,
addendum 53 — two anti-lookahead rules must not differ by one bar). Bases:
close-not-stamp from §35's 'only data available at the time it describes';
no-carry-forward chosen a priori with reasoning stated. This binds every
decision, not only regime calls (R-EST-4 is its regime-layer form)."*

Ratified from the PROPOSED form built in addendum 54, unchanged.

### THE FIXTURE — **SYNTHETIC, AND LABELLED AS SUCH IN ITS OWN SIDECARS**

`tests/series_fixtures.py`. A pure function of the bar index — no randomness,
no wall clock. Both sidecars carry the word SYNTHETIC in their `source` field,
and a test asserts they do, so the label cannot be lost by editing the
generator alone.

**THE 4-HOUR SERIES IS PRIMARY; THE DAILY IS ITS TRUE OHLCV AGGREGATE.** That
is the real relationship between two resolutions of one instrument, and it is
the exact opposite of R-BV-1: there one series was WRITTEN TWICE under two
names with values equal by construction; here a daily high is the MAX of six
4-hour highs, a daily volume their SUM, and `atr_20_d` is a different quantity
from `atr_20_4h` because it is computed over different bars.

The 4-hour close carries three components. The third is the point:

* a slow trend and a 9-bar swing — the 36-hour period is deliberately NOT a
  whole number of days, so the daily aggregate does not repeat;
* an INTRADAY component of exactly one day's period. **This is what a daily
  bar cannot express**: a bar records first, max, min and last, and says
  nothing about the path between them. Two days with identical daily OHLCV can
  have different intraday sequences, and the 4-hour features — EMA-20 over
  4-hour bars, the 12-bar z-score, true range — read that path.

**The precedent for checking this was in the estate and is cited in the
test**: `_event` in `test_replay_feature_integrity.py` had been reproducing
the fabrication inside a fixture, writing `close_d` and `close_4h` from one
close. `test_the_daily_series_is_a_true_aggregate_not_a_relabelling` is the
guard against repeating it.

An incomplete trailing day is DROPPED, not part-aggregated: a daily bar built
from four of its six 4-hour bars is a bar that never existed — the
no-carry-forward rider applied at construction time.

**The day boundary is a property of the GENERATOR, not a claim about the
world.** Apex has no session calendar (`data_integrity._baseline_spacing`, the
J1 waiver), so a UTC-midnight grid is a stated construction and not something
anyone is entitled to reuse as an assumption.

Both series pass R-TB-1 independently:

| file | resolution | declared | convention | modal | n | multiples | independent |
|---|---|---|---|---|---|---|---|
| synthetic_1d.csv | 1d | 86400s | open | 86400s | 59 | (1,) | yes |
| synthetic_4h.csv | 4h | 14400s | open | 14400s | 359 | (1,) | yes |

### THE ALIGNMENT ARITHMETIC — WRITTEN OUT, BECAUSE THIS IS WHERE IT HIDES

Both series are **OPEN-stamped** (Binance's documented kline convention, the
one the estate's real 4-hour file uses). So a bar stamped `ts` closes at
`ts + interval`, and **the entire rule turns on that one addition.** Reading an
open-stamped 4-hour bar as available at its stamp is a FOUR-HOUR lookahead
that nothing else in this estate would catch.

    4h bar k     opens T0 + 14400·k        closes T0 + 14400·(k+1)
    daily bar d  opens T0 + 86400·d        closes T0 + 86400·(d+1)

    decision moment  t_k = T0 + 14400·(k+1)      ← the CLOSE, not the stamp

    daily bar d visible at t_k
        ⟺  86400·(d+1) ≤ 14400·(k+1)
        ⟺  6·(d+1) ≤ k+1
        ⟺  d ≤ (k−5)/6

**The consequence is the rule's whole point.** Through a trading day the
decision sees YESTERDAY's daily bar; today's becomes visible exactly at the
sixth 4-hour close, whose close IS the day's close — admissible because "at t"
is admissible, which is the clause chosen to agree with addendum 53's
observation-side check rather than differ from it by one bar.

Measured over the fixture, the daily bar's reported staleness through a day
is `[0, 14400, 28800, 43200, 57600, 72000, 0]` seconds. **Reported, never
carried forward**: the stale bar is not advanced toward the decision moment,
and its age travels on the event.

**Warm-up is stated, not defaulted.** No aligned event exists until every
registered resolution has a closed bar — the first five 4-hour closes yield
nothing, because daily bar 0 has not closed. Emitting a partial event would
ask every consumer to distinguish "absent because early in the replay" from
"absent because no series is registered", two different facts that must not
share one signal. So 360 4-hour bars yield 355 decisions, and results index
`i` is 4-hour bar `i + 5`.

**A resolution's rolling feature state advances only when one of ITS bars
closes** — the daily enricher does not advance five times a day. Reusing the
previous family is not carrying a bar forward: it asserts that the last closed
bar's features still stand, which is true, and the staleness travels alongside.

### THE THRESHOLD, RE-DERIVED — AND WHY IT MOVED

**The mechanism, which matters more than the number.**
`trend_breakout_v1.diagnose` puts `breakout_distance_bps` — a CONTINUOUS
4-hour quantity — into `alpha_diagnostics`, serialized into every result. The
daily-only substitute `EmaRegimeV3` has **no `diagnose` method at all**, so
`alpha_diagnostics` was `None` on all 220 events and the only price-dependent
observable left was a threshold decision. That is why R6 went blind below
8.6%, and why restoring a second real series restores it.

**MEASURED, 2026-08-14.** Altering 4-hour bar 155 (close 32741.30) and reading
the first divergence in the serialized results:

| bump | % of price | first divergence |
|---|---|---|
| 0.01 | 0.00003% | **150** |
| 0.05 | 0.00015% | **150** |
| 0.10 | 0.00031% | **150** |
| 0.50 | 0.0015% | **150** |
| 1.00 | 0.0031% | **150** |
| 25.0 | 0.076% | **150** |
| 100 | 0.31% | **150** |
| 250 | 0.76% | **150** |
| 500 | 1.53% | **150** |

Compare the daily-only harness: 1500 and 2000 INVISIBLE, 2500 (8.6%) the first
magnitude that localised.

**R6's perturbation is now 0.01 — the fixture's own quantum (R1).** Prices are
written to two decimals, so one cent is the smallest alteration the fixture
can express; there is no smaller number to try. **A quantum is not a tuned
threshold**: it makes R6 assert the strongest claim the fixture supports —
*any expressible change is localised at the correct index* — rather than a
figure someone chose. A guard asserts the perturbation survives rounding, so
R6 cannot pass vacuously by comparing two identical inputs.

**Sensitivity is not merely restored; it is ~30× better than the pre-removal
0.9%**, and the reason is not that this fixture is more forgiving. It is that
the old figure was measured against a coarser channel: the `_4h` diagnostics
that made 250 visible were computed from DAILY bars, so they moved only as
much as a daily bar moved. Now they are computed from a 4-hour series, and a
4-hour close is a thing the model reads directly.

**THE ALTERATION IS ONE VALUE IN THE GENERATING SERIES**, and the daily file
is re-aggregated from it — which is how a real intraday correction propagates.
Leaving the daily file untouched would have made the two series mutually
inconsistent, which is a fixture defect, not a sharper test.

### THE HARNESS, RE-BASED

R1–R7 now run `AlignedSeriesReplay → ReplayRunner → RuntimePipeline` with the
pipeline's **default** alpha model — `trend_breakout_v1` is back, because both
resolutions have a series behind them, each with its own sidecar and its own
passed spacing check. The daily-only `EmaRegimeV3` substitute is gone.

`_REPLAY_PATH_MODULES` gains `aligned_series_replay.py`, `series/alignment.py`
and `series/provenance.py`: **alignment decides WHICH bars a decision sees**,
so a wall-clock read there would change the visible set between two runs of
one input — the sharpest way this harness could be defeated, and R3 now covers
it.

### WHAT WAS BUILT, NOT JUST FIXTURED

`AlignedSeriesReplay` is a real replay path, not a test double: it registers N
series, drives on the FINEST resolution (a coarser driver would step over
finer closes and silently reduce the replay's own resolution), and refuses a
file whose bar closes are not ascending rather than sorting silently.
`ReplayRunner` gained a second branch — an adapter states EITHER one verified
`.resolution` or plural `.resolutions`, and neither is defaulted.
`MultiResolutionFeatureEnricher` holds one enricher per resolution and merges
in sorted order, because an iteration-order dependency would quietly break the
determinism this harness exists to assert.

### A PREMISE CORRECTED MID-BUILD

The first draft of `test_the_two_families_are_computed_from_different_series`
asserted `close_d != close_4h`. **It failed on the first event, and it was the
assertion that was wrong.** Event 0 is a day boundary, where a day's close IS
its last 4-hour bar's close — that is what aggregation MEANS, and asserting
inequality there would have been asserting that a true aggregate is a defect.
The test now checks the boundary equality explicitly, checks inequality
mid-day, and checks `atr_20_d != atr_20_4h` and `high_d != high_4h` on every
event, which is the pair that was equal by construction under R-BV-1.

### SUITE

**1644 → 1656 passed, 1 skipped. Zero red.**

* **+12 tests**, all in `test_aligned_series_replay.py`.
* **`test_determinism_harness.py` holds at 9** — no test added, none deleted,
  none weakened. Every one of R1–R7 asserts the same property against a
  fixture that no longer fabricates, and R6 asserts a strictly stronger one.
  Counts move 220 → 355 results because a 4-hour driver produces more decision
  moments than a daily one over the same span, minus the five warm-up bars.

### WHAT THIS ENTRY DOES NOT DO

- Does not touch the CRYPTO vocabulary retirement, the estimator or its model
  class, the window rule, or SVC-024's wiring.
- Does not claim the fixture is market evidence. It is synthetic and says so
  in both sidecars.
- No pinned file, no gate criterion, no architecture amendment.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 56: R-VOC-1 — the asset-class regime states
## retired, and the conformance check that was never built

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-VOC-1.

**Vocabulary: nine members → seven. Support: eight → six.**

---

### R-VOC-1, VERBATIM

*"Regime states name behaviour, not asset class. CRYPTO_RISK_ON and
CRYPTO_RISK_OFF are retired from the vocabulary. Retaining them would give one
market condition two possible labels with no rule for choosing between them,
so cross-asset comparison would measure label inconsistency rather than
detector skill. Asset class may condition decisions; it does not name states.
Asset-class analysis is preserved and improved — every call attaches to an
instrument carrying its asset class, so results group by asset class after the
fact against a single shared vocabulary."*

**FORWARD PROVISION, VERBATIM:** *"A crypto-specific state may be added later
under §21 (amendment plus evidence of persistence) if crypto exhibits
behaviour nothing else does — but it must be named for the behaviour
(funding-rate stress, weekend liquidity collapse), not the asset class, so it
remains emittable for anything else exhibiting the same condition."*

**BASIS.** The asset class is already held at `InstrumentSpec.asset_class` —
the no-two-copies defect R-OM-4 was ruled against. The sharper ground is the
measurement one in the ruling's own second sentence, and it is why this is not
merely tidying: a duplicated label does not just waste a slot, it silently
converts a skill measurement into a labelling-consistency measurement.

Both retirements are recorded as `RetiredState` records in
`contracts/regime.py`, carrying ruling, date, ground and forward provision.
**Modelled on `scenarios/removal.py`'s `RemovalRecord`** so a vocabulary
retirement cannot be recorded with less rigour than a scenario removal. This
is the ruling written down; it is not the conformance mechanism, and every
option below needs it.

---

### THE PREMISE THAT WAS WRONG — **NO TRIPWIRE FIRED, BECAUSE NONE EXISTS**

The turn's instruction stated that R-OM-2's conformance test asserts the
canonical set and the pinned copy agree member-for-member, and that retiring
the two states would turn it red — "the tripwire doing exactly its job".

**It did not go red. Nothing did.** Suite before the retirement: 1656 passed.
After: 1656 passed, zero red. Checked, not assumed.

`tests/test_regime_contract.py`'s conformance check covers
**`UNCERTAINTY_REASONS` only**, against `family_c_rev.py`. **There has never
been a conformance test for the regime STATE vocabulary** against
`family_c.py`'s `REGIMES`. `contracts/regime.py`'s own header claims the
vocabulary "takes the identical remedy" as R-OM-2 — and only half of that
remedy was built. The canonical home was created; the check that anchors it
was not.

So this turn does not create a silent divergence. **It inherits one**, and the
inheritance is now named.

### TWO FURTHER PREMISE CORRECTIONS, BOTH LOAD-BEARING

**§21 ENUMERATES NO REGIME STATES.** Line 34 says a call is "a probability
distribution across regime states" and line 35 enumerates the closed
UNCERTAINTY-REASON set — but no section enumerates the STATES, and the strings
appear **nowhere in the vault at all** (checked by search across
`01-architecture/` and the whole vault). `contracts/regime.py` said a new
state "is a §51 amendment"; §51 amends sections, and no section states the
set. That sentence named a route with no target. Recorded in the module and
here; **not resolved — choosing where the vocabulary is written down is a
governance act.**

**`family_c.py:24` CITES THE WRONG SECTION.** Its `REGIMES` set is captioned
"AMOS §22", and §22 is `S22-resource-allocation`. Read-only and byte-pinned,
so it is not touched — recorded as a defect in the pinned reference port.

**Consequence for the conformance question, and it points the other way from
what one would expect:** because §21 enumerates nothing, **the byte-pinned
copy is currently the ONLY written source for the vocabulary outside
`contracts/regime.py` itself.** That makes a conformance check MORE important,
not less — it is the only thing tying the canonical set to anything external.

### ACT 2 — THE OPTIONS, WITH CONSEQUENCES. **PROPOSED, NOT CHOSEN.**

The property that must survive, stated first: **an unruled divergence between
the canonical set and the pinned copy still fails loudly. The tripwire may
learn about R-VOC-1; it may not be softened into silence.**

**Option A — containment (canonical ⊆ pinned), divergence enumerated and
justified. NOT RECOMMENDED, and it fails the property.**
Containment is satisfied by ANY deletion: silently dropping `LIQUIDITY_STRESS`
keeps canonical ⊆ pinned and stays green. The "enumerated and justified" half
is the only part that would catch it — and if that half is an assertion,
Option A has collapsed into Option B with the containment doing no work; if it
is a human-read report, nothing fails.
It is also **directionally wrong for additions**: R-VOC-1's own forward
provision anticipates a future behaviour-named state, which would break
containment and redden the suite even though it is the ruled route, with no
way to record it.

**Option B — an explicit, ruling-cited exception list. Sound, and the
recommendation is its strengthened form.**
Preserves loudness: an unlisted divergence fails. Its one hazard is location —
if the list lives inside the test, the test becomes the record, and the record
and the contract are then two places holding one fact, which is R-002's shape
arriving in the check.

**Option C — PROPOSED: exact partition against the retirement register.**

    set(PINNED) == set(REGIME_STATES) | RETIRED_STATE_NAMES

with a symmetric `ADDED_STATES` register when the first addition is ruled.

*How it preserves loud failure*, case by case:

* **Equality, not containment** — any divergence in either direction fails.
* **An unruled deletion fails.** Dropping `LIQUIDITY_STRESS` without a record
  makes the union smaller than the pinned copy. Green requires a
  `RetiredState` carrying ruling, date and ground — the test is not softened,
  the RECORD absorbs the change, and the record carries an evidence burden
  borrowed from `RemovalRecord`.
* **A laundered deletion fails.** Inventing a retirement for a name that was
  never in the pinned copy makes the union LARGER; it cannot be used to cover
  the deletion of a different member.
* **An unruled addition fails** until an `AddedState` record carries its §51
  amendment — which is right: a new state is precisely the thing that must not
  land quietly.
* **An edit to the pinned copy fails**, here and independently at the byte-pin.
* **One source.** The register lives in `contracts/regime.py`; the test READS
  it. No second copy of the fact.

*Its cost, stated rather than discovered:* the pinned copy becomes a
HISTORICAL BASELINE, not a live mirror — the check asserts "canonical plus its
recorded history equals the frozen snapshot". As the register grows the check
verifies bookkeeping more and membership less. **That is why the direct pin
matters**, and it is already built:
`test_the_vocabulary_is_the_six_behavioural_states_plus_the_projection`
asserts membership literally and independently of the pinned copy, so the two
together cover what either alone would miss. That test is R-VOC-1's own
content and was built this turn; the partition check is not, and awaits ruling.

**A fact bearing on whether to build it at all, reported for completeness:**
`family_c.py`'s `REGIMES` is read by NOTHING — not by any test, not by
production, not even by `family_c.py`'s own oracles. It is an unread constant.
So the "two live implementations" framing is weaker for the vocabulary than
for the uncertainty set. The recommendation is unchanged, on the §21 ground
above: an unread constant is still the only external anchor the vocabulary has.

### ACT 3 — CONSEQUENCES, TRACED

Swept for `CRYPTO_RISK*`, `nine-member`, `eight states`, `eight substantive`,
`SUPPORT_STATES`, `REGIME_STATES`, `REGIMES` across `.py`, `.md`, `.yaml`,
`.json`, excluding `legend/` (archived) and `.claude/worktrees/` (a git
worktree copy, not the working tree).

**MUST CHANGE, AND DID — one file.**
`adaptive_apex/contracts/regime.py`: `SUPPORT_STATES` 8 → 6, `REGIME_STATES`
9 → 7, the "eight"/"nine" prose, `RegimeStateUnknown`'s docstring, and
`require_support_state`'s message.

**BREAKS — nothing.** No production or test code named either retired string.

**MERELY STALE, AND NOT TOUCHED.**
* `adaptive_apex/scenarios/family_c.py:24-27` — byte-pinned `REGIMES`, still
  nine, still citing §22. **Read-only by constraint; the divergence is
  resolved in the check, never by editing the pinned copy.** Read by nothing.
* `MILESTONE_LEDGER.md` and `STRATEGY_HISTORY.md` — append-only; earlier
  entries saying "nine" were true when written and are corrected by this
  entry, not rewritten.

**UNAFFECTED, CHECKED RATHER THAN ASSUMED.**
* `runtime/regime_assess.py` — imports `MAX_SUPPORT_STATES` and
  `require_support_state`; `PlaceholderEstimator` emits only `RISK_ON_TREND`
  and `RISK_OFF_TREND`. It never named a crypto state and carries no count.
* `runtime/regime_events.py` — total-variation over whatever states a call
  carries; no enumeration, no count.
* `scenarios/family_regime.py` — RG1-4 reads `UNCERTAINTY_REASONS`, not the
  state vocabulary. No RG scenario names a state literally.
* `scenarios/apex_harness_m11.py` — its `contracts/regime` mention is RG1-4's
  uncertainty-set note.

**CONSEQUENTIAL, RECORDED, NOT ACTED ON.**
1. The vocabulary conformance check does not exist (Act 2 — proposed).
2. §21 enumerates no regime states, so "a §51 amendment" has no target
   section. A governance act, not a code change.
3. `family_c.py`'s "AMOS §22" citation is wrong. Pinned; recorded.

### SUITE

**1656 → 1662 passed, 1 skipped. Zero red at every point in the turn.**

* `tests/test_regime_contract.py`: **5 → 11 collected**, +6, all new. No test
  edited, none deleted, none weakened.
* **The retirement itself turned nothing red**, which is the finding, not the
  reassurance — see the premise correction above.
* Byte-pins absolute: `tests/test_scenario_oracle_fidelity.py` **30 passed,
  unedited**; `family_c.py` and `family_c_rev.py` show no diff.
* No gate criterion moved; the register is unchanged at 180/46.

### WHAT THIS ENTRY DOES NOT DO

- **Does not choose the conformance mechanism.** Option C is proposed.
- Does not edit any pinned file, amend any architecture section, or decide
  where the state vocabulary should be written down.
- Does not add a crypto-specific state under the forward provision; that needs
  behaviour evidence and a §51 amendment.
- Does not touch the estimator, its model class, the fork, or SVC-024's wiring.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 57: R-VOC-3 writes the state vocabulary into §21,
## and R-VOC-2's partition check is built against it

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-VOC-3 and R-VOC-2.

**The regime state vocabulary is now enumerated in the architecture.** Until
today it was enumerated in no section at all.

---

### R-VOC-3, VERBATIM

*"The regime state vocabulary is enumerated in §21, adjacent to the
uncertainty closed set, cross-referenced to §35's object and to
contracts/regime.py as the runtime copy. Rationale per R-S5-2's ratified
principle: §21 already owns the rule layer for regime calls — distribution,
conviction, uncertainty closed set — and the state vocabulary is the same kind
of fact (what a call may say), so it joins its own kind rather than
scattering; cross-references keep the fresh-context half."*

### R-VOC-2, VERBATIM

*"The vocabulary conformance mechanism is the exact partition you proposed:
set(PINNED) == set(REGIME_STATES) | RETIRED_STATE_NAMES. It is built here
rather than deferred because its anchor is §21, which this turn writes — and
because a ratified-but-unimplemented ruling is a state this programme has
already been bitten by three times."*

---

### §21 — NUMBERING BEFORE AND AFTER, AND THE PLACEMENT

**Before: 37 lines.** The regime clauses sat at 34 (distribution, support cap,
FILTERED/SMOOTHED, transition), 35 (uncertainty closed set), 36 (conviction
score). **After: 39 lines** — the new clause is **line 35**, and the
uncertainty set moves 35 → 36, conviction 36 → 37.

*(The uncertainty set has moved before, which is why the numbering is recorded
both ways rather than only after.)*

**PLACEMENT: after the distribution clause, before the uncertainty set.** One
line of structural reasoning: line 34 raises the question — "a probability
distribution across regime states" — without answering which, and line 35's
uncertainty clause is only intelligible once MIXED_OR_UNCERTAIN is known to be
a PROJECTION rather than a seventh member. Placed after the closed set, a
reader meets a classification whose status is undefined and then learns it two
clauses later.

### THE CLAUSE CARRIES OBLIGATIONS, NOT ONLY NAMES

All five required obligations landed, plus the forward provision:

1. **The six substantive states**, enumerated: RISK_ON_TREND, RISK_OFF_TREND,
   LOW_VOLATILITY_RANGE, HIGH_VOLATILITY_DISLOCATION, LIQUIDITY_STRESS,
   COMMODITY_OR_INFLATION_SHOCK.
2. **Mass on those six only.** MIXED_OR_UNCERTAIN is in the vocabulary but is
   not one of them, and the clause says why in terms: a system that put mass
   on it *"would state uncertainty twice - once in the shape of the
   distribution and once as a state competing with the others - so that the
   two could disagree and nothing would say which governed."* It also names
   the misreading directly: *"a reader who takes the vocabulary for seven
   equivalent members has misread it."*
3. **At most three of the six carry mass**, with the distinction the cap is
   most often lost to: *"that cap governs the SUPPORT and not the VOCABULARY,
   so admitting a seventh substantive state and admitting a fourth
   simultaneous state are different amendments carrying different evidence,
   and neither licenses the other."*
4. **MIXED_OR_UNCERTAIN is derived and never independently set** (R-OM-4).
5. **R-VOC-1's retirement**, with its ground and its forward provision:
   behaviour-named, never asset-class-named, so a future crypto state stays
   emittable for anything else exhibiting the same condition.

Plus the cross-references: OBJ-REGIME at **§35** for the object, **§51** for
the amendment route, and `adaptive_apex/contracts/regime.py` named as *"a copy
held for conformance and is not the authority - this section is."*

### ACT 2 — §35 CHECKED FOR CONTRADICTION: **THERE IS NONE**

Read §35 lines 81, 82 and 85. It does **not** say nine, does **not** name the
crypto pair, and its uncertainty and projection language agrees with §21's.
**No second amendment is required and none was made.**

**A PREMISE IN THE INSTRUCTION WAS WRONG, AND IT MATTERS.** The instruction
said the support cap is *"currently written only in the object spec"* and
should be brought to the rule layer. **§21 line 34 already stated it** — *"A
call carries at most three states; admitting a fourth requires an amendment
under §51 and evidence of persistence"* — and has since v1.6. There was
nothing to bring.

What is true is the inverse: the cap appears in BOTH §21 line 34 and §35 line
81. **Proposed, not performed: leave it.** §35's instance is inside the phrase
*"the object §21 describes"*, so it reads as a citation rather than a
competing assertion and cannot drift into a second authority. Trimming it
would remove a true statement and cost §35 its readability for no governance
gain. The new §21 clause adds the distinction §35 does not carry — cap on the
support, not the vocabulary — so the rule layer is now strictly richer than
the citation, which is the right asymmetry.

### ACT 3 — THE CROSS-REFERENCES, AND A TOOL-LEVEL FINDING

Backlink counts, `tools/sectiongraph.py`:

| | before | after |
|---|---|---|
| §21 | 25 | 25 |
| §35 | 4 | 4 |

**The intended §21 → §35 and §21 → §51 edges do NOT appear, and the reason is
not the clause.** `sectiongraph.strip_code` drops everything between ``` ```
``` fences before parsing, and **the entire body of every architecture section
file lives inside a bare fence**. §21's outbound edge count is **0** — and
always has been.

Measured across `01-architecture/`:

* **50 of 52** section files open their body with a bare fence.
* **63** §-references are visible to the tool; **18 are hidden inside fences**,
  in five files: S21 (6 hidden / 1 visible), S35 (7/1), S32 (3/1), S34 (1/1),
  S43 (1/1).

**Consequence for CLAUDE.md's standing rule.** The rule mandating sectiongraph
for "what references §N" is right about what it protects against — grep
mis-parses table rows and clause numbering — but the tool is **blind to
architecture-to-architecture edges**. Its 784-edge figure is dominated by
non-architecture notes, which are not fenced. So "is §N an orphan?" is
answerable; "does §21 cite §35?" is not, and today returns a confident zero.

**Recorded and proposed, not performed** (two acts, neither ruled): either
`strip_code` learns to keep a fence that spans a whole document body, or the
architecture files drop the fence. The clause's cross-references are correct
in the text either way — this is the graph failing to see them, not their
absence. The tool was run as CLAUDE.md requires and its result reported rather
than replaced by a grep.

### ACT 4 — R-VOC-2's PARTITION CHECK, BUILT

`tests/test_regime_vocabulary_conformance.py`, **9 tests**. One
implementation, `partition(live, retired, added)`, drives both the live
assertion and every property test — a separate mock would let the properties
pass against a rule the real check does not use.

**The register lives in the contract; the check reads it.** `RETIRED_STATES`
and `ADDED_STATES` are in `contracts/regime.py` beside the vocabulary they
qualify. `test_the_register_is_never_defined_in_this_file` asserts it rather
than trusting convention: were they moved into the test, the test would BE the
record and record and contract would be two copies of one fact — R-002's shape
arriving inside the check built to prevent it.

**The four properties, each with its test:**

1. **Unruled deletion fails.** Dropping `LIQUIDITY_STRESS` without a record
   shrinks the union below the pinned copy. Green is available only by
   recording a `RetiredState` carrying ruling, date and ground — the check is
   not softened, the register absorbs the change, and the register bears
   `RemovalRecord`'s evidence burden. *This is the case containment could not
   catch, and the reason containment was rejected.*
2. **A laundered deletion fails.** A retirement invented for a name never in
   the pinned copy ENLARGES the union while the deletion shrinks it, so they
   do not cancel; the test asserts the invented name and the missing real one
   separately. Without this the register would be a way to buy silence.
3. **Unruled addition fails** until an `AddedState` record carries it. §21's
   forward provision anticipates a behaviour-named state and it must not land
   quietly.
4. **Editing the pinned copy fails** — here, and independently at the byte-pin
   (`test_scenario_oracle_fidelity.py`, 30 passed, unedited).

**`AddedState` makes §21's burden structural**: `amendment` and
`evidence_of_persistence` are positional and undefaulted, so the first lawful
addition cannot be recorded with less than §21 asks. A test asserts the
incomplete construction raises.

**The generalisation is pinned against the ruling.** R-VOC-2 ratified
`PINNED == REGIME_STATES | RETIRED_STATE_NAMES`; the implementation subtracts
`ADDED_STATE_NAMES` so additions are expressible.
`test_with_an_empty_added_register_it_is_the_ratified_form` asserts that with
`ADDED_STATES == ()` the two expressions are the same set — so the
generalisation cannot have quietly changed what was ratified.

**The cost, stated in the module rather than discovered later.** The pinned
copy is a HISTORICAL BASELINE, not a live mirror: as the register grows this
check verifies bookkeeping more and membership less. That is why it is not the
only check — `test_the_vocabulary_is_the_six_behavioural_states_plus_the_
projection` asserts membership literally against §21, independent of the
pinned copy. Neither is redundant.

### ACT 5 — THE STANDING CLAIMS RECONCILED

`contracts/regime.py`'s recorded gap is **struck, not deleted**, with a dated
note saying what closed it — the amendment is only legible against the absence
it closed. `ARCHITECTURAL_SOURCE = "ARCH-06 §21"` is now cited in the refusal
message, so a caller offering an unknown state is told WHERE the rule lives
rather than merely that one exists. Each `RetiredState` carries
`architectural_source` naming §21's clause — a field that could not have been
populated last turn, because there was no section to cite.

### RECORD CORRECTION — COMMIT ff58614

**Content and message do not correspond.** `ff58614` (2026-08-14 13:17:41)
contains exactly one file, `adaptive_apex/contracts/regime.py` (+120/−18) —
R-VOC-1's Act 1, the retirement of the two asset-class states. Its message
describes Track B: sidecar provenance, the N-timeframe foundation, alignment,
the R6 sensitivity restoration. **That work landed in `0eccf2a`, 33 files.**

So `git log` reads as though R-VOC-1 never happened and as though Track B
landed twice. **History is not rewritten** — the discrepancy is recorded here,
which is the append-only remedy this file exists for. Addendum 56 is R-VOC-1's
record; this note is the pointer from the commit graph to it.

### SUITE

**1662 → 1671 passed, 1 skipped; 1663 → 1672 collected. Zero red.**

* **+9 tests**, all in the new `tests/test_regime_vocabulary_conformance.py`.
  No existing test edited, deleted or weakened.
* Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
  `test_scenario_oracle_fidelity.py` 30 passed, unedited.
* No gate criterion moved; the register is unchanged at 180/46.

### WHAT THIS ENTRY DOES NOT DO

- Does not amend §35. No contradiction was found; the shared support-cap
  sentence is proposed for retention, with reasons.
- Does not fix `sectiongraph.py` or unfence the architecture files. Recorded
  and proposed; both are separate acts.
- Does not correct `family_c.py`'s "AMOS §22" caption (byte-pinned), rewrite
  commit history, touch the estimator, the parameter store, or the Binance
  series' provenance.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 58: the three Binance series provenanced, and
## R-EST-3, R-EST-5 and R-EST-6 cured onto the record

Date: 2026-08-14
**Ratified by: Hussain** — R-EST-3, R-EST-5, R-EST-6 (all 2026-08-14).

**The ratified estimator's training data is now usable.** Nothing was
acquired; the data has been on disk since 2026-05-22 and lacked only
provenance.

---

# PART 1 — ACT 5 FIRST: THREE RULINGS CURED ONTO THE RECORD

Recorded before the work they govern, because they were ratified before it
and their absence has already cost a pass. **`grep -o "R-EST-[0-9]"` over this
ledger returned only R-EST-1, 2 and 4** — verified at the start of this turn,
which is the R2 check doing its job. This is the FOURTH occurrence of the
pattern, and it hobbled the parameter-store pass, which could name envelope
fields but not their admissible values because it could not read the rulings.

### R-EST-3, VERBATIM — STATE COUNT BY DIAGNOSTIC, NOT FIAT

*"Fit both two- and three-state specifications; select three only if all four
hold: information criteria (AIC, BIC, HQIC) all favour it; every state holds a
meaningful share of observations (cited threshold: below 1% indicates
over-specification rather than a persistent structure); transitions show
persistence (high diagonal probabilities); states are economically
distinguishable (clear separation in conditional means and variances). Failing
any, take two. The selection run and its per-criterion outcome are recorded
and re-runnable."*

**BASIS, VERBATIM:** *"the literature is split on the number while consistent
on the diagnostic — three-state support for equity returns and interest rates
including arXiv:2605.27848 (already cited for R-OM-1, arguing three separates
calm/transitional/crisis where two blends moderate volatility into calm);
two-state support on the same methods (arXiv:1804.09252); the documented
failure mode of guessing high (a three-state model on two-state data carves
outliers into a spurious regime); §21's cap unchanged as the ceiling the
diagnostic operates under."*

**All four conjuncts, and the failure is to TWO** — the conservative branch is
the default, not the tie-break.

### R-EST-5, VERBATIM — WINDOW DEPTH IS DERIVED, NOT SET

*"Floor = the greater of the longest indicator warm-up and 250 bars
(Basel/FRTB-anchored minimum). Above the floor, depth selected by
out-of-sample score with evidence recorded. Expressed in bars, so each
timeframe derives its own duration and registering a new resolution needs no
fresh decision. Fixed to the model version and travelling with its provenance;
changing it is a refit with a record, never a runtime setting. Adaptive
selection deferred with citation — it outperforms fixed windows but not
uniformly, and adds a second moving part before the first estimator exists."*

**Expressed in BARS is the load-bearing clause** and it is the same principle
R-TB-2 settled for the series layer: a figure in bars derives its own duration
per timeframe, so registering a resolution needs no fresh decision. 250 bars
is 250 days at 1d and ~41.7 days at 4h, and neither number had to be ruled.

**"Never a runtime setting"** is the half most easily lost: depth travels with
the model version's provenance, so changing it is a refit with a record.

### R-EST-6, VERBATIM — THE ESTIMATOR IS FITTED

*"The estimator is fitted."* With basis, accepted costs — *"parameter store
with §35 envelope, resolution rule with refusal, SR 11-7 continuing
validation"* — and the recorded known gap:

*"BTC/ETH ρ̄ = 0.814 gives ~1.1 effective instruments against §46's minimum of
2, which §46's SCOPE clause limits to strategy evidence and does not bind
conformance grading — binding only when estimator output is offered as
strategy evidence, requiring a recorded waiver, and closable only with a
non-crypto instrument."*

**The gap is recorded as OPEN, not discharged.** ~1.1 effective instruments
against a minimum of 2 is a real shortfall; what §46's SCOPE clause does is
say WHERE it binds, not that it is absent. It closes only with a non-crypto
instrument, and neither the ISUS series nor the S&P breadth series is an
estimator input today.

---

# PART 2 — ACTS 1–4: THE THREE SERIES

### ACT 1 — JSONL: AN EXTENSION, AND IT IS SAID SO EXPLICITLY

Read `series/provenance.py`, `series_set.py` and the loaders first, as
instructed. **The finding: only ONE function was format-bound.**
`read_timestamps` used `csv.DictReader`; everything downstream —
`verify_spacing`, `SeriesProvenance`, `SeriesSet`, the whole registration path
— consumes a list of floats and was already format-agnostic.

So: **an extension, not a build.** No format abstraction, no reader class, no
new interface. A suffix dispatch (`_iter_rows`) and a shared timestamp
coercion (`_timestamp_seconds`), and the CSV path is unchanged — asserted by a
test that reads a real CSV through the same function.

**Two refusals were built that the CSV reader never needed:**

* **A NAIVE datetime is REFUSED, not assumed UTC.** A whole-hour offset error
  shifts every bar equally and is therefore INVISIBLE to the spacing check, so
  the assumption would never be caught. A date-only stamp is still admitted at
  UTC midnight — it carries no time to be wrong about, which is
  `isus_daily.csv`'s existing reading, unchanged.
* **A malformed line is REFUSED, not skipped.** Skipping turns unparsed bars
  into a gap the spacing check would attribute to the market.

**A boundary, stated rather than blurred:** `AlignedSeriesReplay` builds on
`CSVReplayAdapter` and is still CSV-only. Registering these series for
provenance does not go through it, so this turn's scope is met; feeding them
to an aligned replay would need that adapter extended, and that is the fit's
turn, not this one.

### ACT 2 — THE THREE SIDECARS, WITH GRADES ARGUED

Nine required fields each, none defaulted.

**`timestamp_convention = "open"`, established TWO independent ways** because
Track B named a mis-declared 4-hour stamp as a silent four-hour lookahead:

1. **From the fetch code.** `connectors/binance_adapter.py:101-104` documents
   the kline row as `[open_time_ms, open, high, low, close, volume,
   close_time_ms, ...]`, maps `ts` from **`row[0]` — the open time** — and
   discards `row[6]`, the close time. Matches Binance's published
   `/api/v3/klines` contract.
2. **From the files' own structure.** The 1d and 4h BTC series both stamp
   their first bar `2023-01-01T00:00:00+00:00` **with the same open,
   16541.77**. A daily bar sharing a stamp AND an open with the day's FIRST
   intraday bar is what open-stamping produces; under close-stamping the
   daily bar's first stamp would fall at the day's END and could not coincide
   with the first 4-hour bar.

**GRADE: `VENDOR_DOCUMENTED` for all three, and the grade is ARGUED.** The
interval was a **request parameter** — the Binance interval string passed to a
documented endpoint whose interval semantics the vendor publishes — so the
declaration derives from the REQUEST THAT PRODUCED THE FILE and not from
measuring the file. That is what makes the cross-check non-circular here,
unlike `data/btc_1m_march.csv`, which carries `MEASURED_FROM_FILE` and states
of itself that it passes by construction.

**THE LIMIT OF THAT GRADE, STATED IN EACH SIDECAR:** the link from THESE BYTES
to THAT RUN is inferred from SHAPE — the files match `save_bars`' output
exactly and no other writer in the estate produces it — not from a run
manifest, because all three predate the provenance regime (2026-05-22 and
2026-06-10 against R-TB-1 on 2026-08-14). **The interval's basis is
independent; the file's identity is inferred.** A stronger grade would have
required a manifest that does not exist.

Producers identified rather than assumed: BTC 1d/4h by
`research/run_calibration.py` (`save_bars`); ETH 1d by `run_regime_backtest.py`
(`_save_bars`). **`_save_bars` is a second copy of `save_bars`, line for
line** — recorded in the ETH sidecar as a drift hazard, not fixed here.

**A real mismatch recorded rather than smoothed:** all three declare
`venue: kraken` while the bars are **Binance's**. Kraken is the venue whose
measured cost schedule Apex prices against (`cost_registry`: BTC-USD/kraken),
so the field is correct for its purpose — but where the PRICES come from and
where the EXECUTION is priced genuinely differ, and that belongs in the
provenance rather than in a reader's assumption.

### ACT 3 — THE SPACING CHECK: ALL THREE PASS

| series | declared | modal | spacings | multiples | gaps |
|---|---|---|---|---|---|
| BTCUSDT_BINANCE_1d | 86400s | 86400s | 1237 | (1,) | **none** |
| BTCUSDT_BINANCE_4h | 14400s | 14400s | 7426 | (1,) | **none** |
| ETH_USD_BINANCE_1d | 86400s | 86400s | 3082 | (1,) | **none** |

**Perfectly uniform, no gaps at all**, which is reported as a fact about these
series rather than assumed of any series: crypto trades continuously, so a
gapless daily series is expected here where an equity series' weekends are
not. `isus_daily.csv` shows `(1,2,3,4,5)` and `BTCUSDT_1d_full.csv` a 31-day
hole as multiple 31; both are correct treatments of different data.

### ACT 4 — THE MATCHED PAIR: **A TRUE AGGREGATE, VERIFIED**

Identical start stamp. **1237 complete days checked, and on every one of them
all five fields match the aggregate of that day's six 4-hour bars EXACTLY** —
open = first, high = max, low = min, close = last, volume = sum. No divergence
at any tolerance. **And no daily bar equals any single 4-hour bar (0 of
1237)**, so the daily series is not a relabelling of one — the same question
`test_the_daily_series_is_a_true_aggregate_not_a_relabelling` asks of the
synthetic fixture, asked here of real data, because R-BV-1's fabrication is
exactly what would invalidate the fit.

Ratio 7427/1238 = **5.9992**, one bar short of 6×. **The shortfall is
explained, not tolerated** — and explaining it produced the turn's real
finding.

### **THE FINDING THE SPACING CHECK CANNOT MAKE — EVERY SERIES ENDS ON AN
### IN-PROGRESS BAR**

All three files end with a bar that **had not closed when the file was
written**. Confirmed three independent ways:

1. **Fetch time inside the bar's own window.** BTC 1d: written 16.77h into a
   24h bar. BTC 4h: 0.77h into a 4h bar. ETH 1d: 19.83h into a 24h bar.
2. **The aggregate disagrees, and disagrees in a diagnostic pattern.** The
   final daily bar's **open, high and low match** the five available 4-hour
   bars exactly, while its **close (76911.48 vs 76942.45) and volume
   (6976.95944 vs 6978.93133) differ**. That asymmetry is the signature of two
   snapshots of one still-forming day taken moments apart; a complete day
   could not produce it.
3. **The 6× shortfall.** 6 × 1238 = 7428; the file holds 7427 — that day's
   20:00 bar had not begun.

**THE SPACING CHECK CANNOT SEE THIS AND WILL NEVER FAIL ON IT.** An
in-progress bar carries a perfectly ordinary stamp, so spacing stays uniform.
**That is a stated limit of R-TB-1's mechanism, not a defect in it** — R-TB-1
checks that a declared interval matches observed spacing, and this bar's
spacing is correct; what is wrong is its COMPLETENESS, a different property.

**Consequence, and it is directly R-TB-3's:** a bar still open at `t` does not
exist for a decision at `t`. Training on it would train on one observation
that means something categorically different from the other 1237. **Recorded
in all three sidecars where a consumer meets it, and pinned by a test that
re-derives the evidence** rather than trusting the note — a test written to
START FAILING if the files are ever refetched to completion, so the note must
then be struck deliberately rather than left standing and false.

Not corrected in the data: these are real vendor bytes and editing them would
be inventing a bar. **The remedy is the consumer's — drop the final bar.**

### A CONSTRAINT ON CROSS-INSTRUMENT WORK, FOUND WHILE REGISTERING

`SeriesSet` is keyed by RESOLUTION, so ETH 1d is refused into the set holding
BTC 1d — correctly. **Two instruments are two sets; a resolution key cannot
carry an instrument.** Recorded because R-EST-6's known gap is about a second
instrument, and this is the shape any closure of it must take. ETH is also
**span-mismatched** with the BTC pair (2018-01-01→2026-06-10 against
2023-01-01→2026-05-22), so a cross-instrument run must intersect spans
explicitly.

### SUITE

**1671 → 1700 passed, 1 skipped; 1672 → 1701 collected. Zero red.**

* **+29 tests**, all in the new `tests/test_binance_series_provenance.py`,
  which runs against the REAL files rather than fixtures — a fixture would
  prove the machinery works without proving the data is usable. Fixtures
  appear only for shapes no real file has (naive timestamp, malformed line).
* No existing test edited, deleted or weakened. The JSONL extension turned
  nothing red: `read_timestamps`' CSV behaviour is unchanged and asserted so.
* Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
  `test_scenario_oracle_fidelity.py` 30 passed, unedited.
* No gate criterion moved; the register is unchanged at 180/46.

### WHAT THIS ENTRY DOES NOT DO

- Does not fit anything. R-EST-6's estimator, the call store and the parameter
  store are ruled and sequenced after this.
- Does not extend `CSVReplayAdapter`/`AlignedSeriesReplay` to JSONL — the
  boundary is stated above.
- Does not correct the final in-progress bar in any file, deduplicate
  `_save_bars` against `save_bars`, or reconcile the Binance-bars/Kraken-venue
  mismatch. All three recorded.
- Does not close R-EST-6's effective-instrument gap; it needs a non-crypto
  instrument and none is an estimator input.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 59: R-TOOL-1 — sectiongraph's fence blindness
## repaired, and the audit of what it hid

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-TOOL-1.

**990 → 1007 edges. +17, exactly the ruling's ground.**

**ALL PRIOR BACKLINK FIGURES ON THIS TRACK WERE LOWER BOUNDS, NOT COUNTS.**
Superseded entries named below.

---

### R-TOOL-1, VERBATIM

*"Fix the parser; do not unfence the architecture files. `strip_code` becomes
whole-body-fence aware. The signature is verified unambiguous across all 53
files: exactly two bare fences, opening in the header region, closing on the
final line; no file carries one, three, or more. Interior fenced snippets
elsewhere in the vault remain stripped."*

**GROUNDS, VERBATIM:** *"the current behaviour suppresses 17 real architecture
edges to suppress exactly one spurious reference (FIX2-canonical-cost-registry
.md's `# MANDATORY — see §5`, inside a snippet); unfencing would not remove
the need to change the tool, since that snippet would remain parseable; the
fence does semantic work, marking verbatim ARCH-06 text against the note's own
commentary beneath "Source of truth: ARCH-06 v1.6. This governs."; and one
file changes rather than 51, with no rendering change and no test rewritten."*

R2: addendum 57 recorded the finding and left the fix unruled. This extends
that disposition rather than re-raising it.

---

### ACT 1 — THE FIX, AND A CORRECTION TO THE RULING'S STATED SIGNATURE

**The ruling's signature is right in substance and wrong in one detail, and
the detail would have left one section blind.**

*"opening in the header region, closing on the final line."* The closing half
holds. **The opening half does not**: `S43-governance-gates.md` opens its
fence at **line 34**, because it carries an extended prose header — a
divergence-closed note — above the verbatim ARCH text. Every other fenced file
opens by line 20 or so. A detector keyed to a header-region line window would
have excluded S43 silently, leaving §43 blind while every other section was
repaired — which is precisely the failure mode being fixed.

**Implemented against the invariant that actually holds, verified across all
53 files:** exactly two bare fences, and **the second is the LAST NON-EMPTY
LINE**. 51 match; 2 carry no fence at all (`00-ARCH-06-index.md`,
`S43-G1-redefinition-and-G1-CERT.md`); none carries one, three or more.

Testing against the last NON-EMPTY line also disposes of the S46 artifact by
construction rather than by exception:
`S46-probability-and-stress-assessment.md` has no trailing newline, so a naive
count reports its closing fence at "191 of 190 lines". It is the last
non-empty line, and the rule needs no special case for it.

**One file changed**, `tools/sectiongraph.py`: a new `has_whole_body_fence`
predicate, and `strip_code` returning the text unchanged where it holds.
Interior snippets everywhere else strip exactly as before.

### THE TESTS, AND WHY THE NEGATIVE ONE IS THE WHOLE POINT

`tests/test_sectiongraph_fence_awareness.py`, **14 tests**.

**POSITIVE, asserted LITERALLY** — these are text facts, and an edge vanishing
means the architecture text changed, which a reader should be told rather than
have absorbed by a tolerant assertion. All eight present:
§21→§35, §21→§51, §32→§21, §32→§35, §34→§21, §35→§15, §35→§21, §35→§29.

**NEGATIVE — and it BITES, demonstrated rather than asserted.** Simulating the
over-reaching fix (`strip_code = lambda t: t`) reintroduces exactly one edge:
**FIX2 line 114, bare §5, from inside the snippet.** The test fails under that
mutation and passes under the real fix. Without it, a fix that simply deleted
`strip_code` would satisfy all eight positive assertions while reintroducing
the defect the function exists to prevent.

**A PRECISION THE RULING'S PHRASING LACKED.** *"FIX2 must still produce no
edge to §5"* is not the assertion, because **FIX2 produces five §5 edges and
always has** — `§5.1`–`§5.4`, its own clause numbering, plus a cross-table
citation at line 213. Those are identical before and after and have nothing to
do with the fence. The property that actually distinguishes a fix from a
deletion is narrower: **no BARE §5 — no sub-reference — from inside the
snippet.** Asserted that way, and the looser phrasing would have passed
vacuously against a graph that never carried a bare §5 from FIX2 either way.

**COUNTS AS A PROPERTY, NOT A LITERAL.** *"No architecture section has zero
outbound references while its body cites another section"* — the invariant the
bug violated. A literal 17 breaks on every legitimate amendment; worse, the
old count was internally CONSISTENT and consistently wrong, so no count could
have caught it.

**A NINTH GUARD, ADDED BEYOND THE RULING.** `strip_code` can only DELETE text,
so the repaired tool must be a strict SUPERSET of the old one. The test
reconstructs the old behaviour, builds both graphs and asserts no reference
was lost — so the error-direction claim below is CHECKED, not merely stated.

### THE 5-VERSUS-6 RECONCILIATION — **BOTH WERE RIGHT ABOUT DIFFERENT THINGS**

Measured directly on `S21-decision-architecture.md`:

* **7** total §-occurrences: §21×2, §35×3, §51×2.
* **1** visible under the old `strip_code` — a §21 self-reference.
* **6** hidden by the fence: §21×1, §35×3, §51×2.
* Of those 6, **one is §21's own self-reference**, which the tool excludes by
  design (a note's references to its own section are not cross-note edges).
* **5** cross-references remain.

So addendum 57's **6** counted RAW OCCURRENCES hidden and was correct as
stated — it said "§ refs hidden inside fences", which is what it measured. The
plan pass's **5** counted CROSS-references and was correct for the graph.
**The tool's own number, now that it can see them, is 5** — `§35 (3x)` and
`§51 (2x)`. The plan pass's figure is the right one for any edge question;
addendum 57's is the right one for "how much text was being deleted".

---

# ACT 2 — THE AUDIT

**THE ERROR DIRECTION IS UNIFORMLY REASSURING, AND IT IS NOW PROVEN RATHER
THAN ARGUED.** `strip_code` could only delete text, so the tool under-reported
and could never invent. **Nothing previously reported as PRESENT is affected;
only figures of absence or sparsity could be wrong.** Verified by the
superset test above.

### 2a — THE RE-MEASURED FIGURES

| Section | Recorded | **True** | Citers that were invisible |
|---|---|---|---|
| §35 | 3 notes | **5** | §21, §32 |
| §21 | 9 notes | **12** | §32, §34, §35 |
| §29 | 7 notes | **8** | §35 |
| §15 | 7 notes | **8** | §35 |
| §51 | 2 notes | **3** | §21 **and §01** |

**One citer the instruction's table did not predict:** §51 also gains
`S01-document-control.md`, not only §21. Reported because a table of
known-missing citers that turns out to be incomplete is exactly the kind of
thing this audit exists to catch.

**SUPERSEDED ENTRIES, NAMED SO A FUTURE READER DOES NOT FIND TWO INCOMPATIBLE
NUMBERS WITH NO EXPLANATION.** Every backlink figure in **addenda 54, 55 and
57** is a LOWER BOUND measured by a tool that could not see architecture
bodies, not a count. Addendum 57's "§21: 25 / §35: 4" line-counts and its
"63 visible / 18 hidden" table are the clearest instances. They were true of
the tool's output on the day; they were never true of the vault.

### **§35 — THE CASE THAT MATTERS, AND A PRECISION THAT CHANGES THE ANSWER**

§35's figure of three — two of them the index and a milestone note — was used
in the object-model passes as evidence that §35 has a small, named blast
radius.

**At the time of those passes the true figure was 4, not 5, and the single
invisible citer was §32 alone.** §21's three references to §35 all sit on
line 35, which is the R-VOC-3 clause committed as `f7f4daf` — **this week**.
Before R-VOC-3, S21 cited §35 zero times. Reporting the true-count-then rather
than the true-count-now is the difference between auditing the passes and
auditing them against a vault they never saw.

**DOES THE CONCLUSION SURVIVE? YES IN SIZE, NO IN CHARACTER — and the second
half is the finding.**

Four notes is still a small blast radius, so the SIZE claim holds. But the
recorded three were index / scenario note / build note — **all downstream
consumers**. The invisible fourth was `S32-service-catalogue.md`, an
ARCHITECTURE SECTION, and it cites §35 for SVC-024's output contract *"AND
EMITS THE REGIME OBJECT SPECIFIED IN §35, and that object is its output
contract in full."*

That is a different KIND of dependency. A change to §35 that alters OBJ-REGIME
does not merely require updating a build note — it can require a §51 amendment
to §32, whose service contract is stated in terms of it. The passes' arithmetic
was right and their governance-weight reading was understated: **§35's blast
radius was never purely downstream.** No conclusion is reversed; one is
qualified, and the qualification is recorded here rather than left for someone
to rediscover.

### 2b — ADDENDA 54 AND 55 AUDITED

Four §35 claims, each checked against the section text:

1. *"§35: a path unable to state a resolution honestly gets no observation,
   not a default"* — **TRUE.** §35 line 80: *"does not get a default
   resolution; it gets no observation until it can."*
2. *"Basis: primary, ARCH-06 §35, 'only data available at the time it
   describes'"* — **TRUE**, §35 line 83, and they are §35's own words rather
   than a quotation of §21.
3. *"§35 line 80's two conjuncts"* — **TRUE.** Line 80 is the
   cannot-be-constructed sentence carrying both.
4. R-TB-3's close-not-stamp basis, same phrase as (2) — **TRUE.**

**VERDICT: every claim was TEXT-TRUE AND GRAPH-INVISIBLE. None was false.**
All four are now provable as edges. The pass was right to leave them
unverified rather than assume them clean — the audit was cheap and the
alternative was an assumption.

### 2c — R-S5-2's PROMISE: **SATISFIED IN FULL**

R-S5-2 holds that ratified cross-references are *"provable as sectiongraph
edges."* For §35's seven outbound and §21's five that was UNSATISFIABLE until
this fix — not unsatisfied, unsatisfiable, which is a stronger defect.

Now: **§35 → 7 outbound references across §15, §21, §29. §21 → 5 across §35,
§51.** Exactly the figures the ruling named.

Tested more broadly than asked: across **all 53** architecture files, the set
of sections cited in a body but absent from the graph is **EMPTY**. No
ratified cross-reference fails to appear, so there is no separate finding.

### SUITE

**1700 → 1714 passed, 1 skipped; 1701 → 1715 collected. Zero red.**

* **+14 tests**, all in the new `tests/test_sectiongraph_fence_awareness.py`.
  No existing test edited, deleted or weakened — the ruling's "no test
  rewritten" holds because the tool had **no test file at all** before today,
  which is itself worth recording: a tool CLAUDE.md mandates was unpinned.
* Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
  `test_scenario_oracle_fidelity.py` 30 passed, unedited.
* No gate criterion moved; the register is unchanged at 180/46.
* **No vault file was edited.** The audit is read-only, as R-TOOL-1 requires.

### WHAT THIS ENTRY DOES NOT DO

- Does not unfence anything; the fence stays and does its semantic work.
- Does not revisit any object-model conclusion beyond the §35 qualification
  above, which is recorded rather than acted on.
- Does not amend CLAUDE.md's sectiongraph rule. The rule was right about what
  it protects against and is now backed by a tool that can answer the question
  — but the rule's context line ("784 §-reference edges") is another
  superseded figure, and correcting it is an edit to a governed file, not part
  of this ruling.
- Does not touch the call store, the parameter store, the estimator, or
  `AlignedSeriesReplay`'s JSONL extension.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 60: R-TOOL-2 — CLAUDE.md's superseded edge figure
## corrected to a property, and two siblings found

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-TOOL-2.

**784 → no number at all.** The figure is replaced by a property and a
pointer, on this repository's own stated rules.

R2: flagged in addendum 57, recorded as superseded-but-out-of-scope in
addendum 59. This closes it rather than re-raising it.

---

### ACT 1 — WHAT THE SENTENCE CLAIMED, AND WHETHER A NUMBER BELONGS THERE

The sentence read: *"Context: 784 §-reference edges vs ~204 [[wikilinks]]. The
wikilink graph is not the dependency graph."*

**Its job is the RELATIONSHIP, not the value.** It exists to stop a reader
reaching for Obsidian's link graph by establishing that the real dependency
graph is much larger and differently shaped. **Nobody decides anything on 784
versus 1007.** The argument survives the number's removal completely intact.

**FORM CHOSEN: a property plus a pointer. No literal, no as-of date.** Three
grounds, each from a rule already in force:

1. **CLAUDE.md's own restructure principle**, quoted in its own header:
   *"Counts, suite status and open-defect lists have been removed and replaced
   by pointers naming the question each answers."* **The 784 figure is a
   survivor of that restructure.** It should have gone then; it did not,
   because the count sat next to a noun the check did not cover.
2. **The Earned-state bar, criterion 5** — state may stay only where it is
   *"load-bearing for a decision someone makes without reading further."* The
   edge count fails it outright. By this file's own rules it may not carry
   that state.
3. **R-REG-1's principle** — a literal figure in a governed file either needs
   a mechanism keeping it true, or it should not be a literal.

**WHY NOT A LITERAL WITH A CHECK, examined rather than dismissed.** A test
asserting CLAUDE.md's number equals the tool's output is buildable, and it is
the wrong trade twice over. **(a)** The vault is granted by `--add-dir` and is
legitimately absent, so the check must SKIP there — leaving the literal
unguarded in exactly the environments that cannot verify it, which is the
"checked and clean" / "not able to check" conflation this suite already
refuses elsewhere. **(b)** It would go red on every legitimate vault edit,
permanently coupling "edit the architecture" to "edit CLAUDE.md". That is a
standing tax for a number carrying no decision.

**WHY NOT AN AS-OF DATE.** A dated count is still a copy that drifts; it makes
the drift legible rather than absent. Legible drift is worth having when the
figure is load-bearing — the cost table is dated for exactly that reason. This
one is not.

**WHAT IS LOST, STATED.** The sense of scale. Mitigated, not ignored: the
replacement keeps the qualitative claim (*"several times larger"*) and names
the command that prints the current figures, so a reader who wants the number
is one command away and gets a true one.

**WHAT THE CHECK ASSERTS UNDER EACH OPTION**, as asked:

* *Literal* — `test_claude_md_makes_no_stale_claims.py` could compare the
  stated integer against `sectiongraph report`, skipping when the vault is
  absent. Buildable; rejected above.
* *As-of date* — it could assert the date parses and is not in the future.
  That checks the FORM of the claim, never its truth.
* *Property (chosen)* — it asserts the opposite: that **no bare count next to
  a graph noun appears at all**. That is checkable with no vault, never
  skips, and cannot drift.

### ACT 2 — THE CORRECTION, AND THE MECHANISM THAT WOULD HAVE CAUGHT IT

**Struck, not rewritten**, per the append-only rule: the wrong text stays
visible with a dated note saying what was checked and how. The note records
that the figure was wrong TWICE OVER — measured by a parser that could not see
architecture bodies (R-TOOL-1), and drifted besides: **784 stated against 1007
actual on the day it was struck.**

**`COUNTED_NOUNS` widened** from `tests|scenarios|domains` to add
`edges|references|wikilinks|backlinks`.

**THIS IS THE THIRD INSTANCE OF ONE PATTERN, AND THE PATTERN IS THE FINDING.**
The noun list grew for `tests` after three failures; for `scenarios|domains`
after *"The 176 scenarios by domain"* was found **by reading the file whole,
not by any check**; and now for `edges` after *"784 §-reference edges"* was
found the same way. Each time, a bare count sat beside a noun nobody had
thought to list. The list is a blocklist and incomplete by construction — the
module docstring says so — and this is what incompleteness costs in practice:
one undetected stale claim per widening, found by a human each time.

**Proven to bite, not asserted.** The 784 line is added to
`KNOWN_HISTORICAL_FAILURES`. With the OLD noun list restored, that case FAILS;
with the widened list it passes. The check demonstrably catches the shape it
was widened for.

**Two negative controls added with it**, because a widened blocklist that
fires on legitimate prose gets muted: the replacement sentence itself (*"The
§-reference graph is several times larger than the wikilink graph"*) must stay
silent, and so must *"Ratified 2026-08-14; cross-references are provable as
graph edges."* A widening that fired on the correction it was written to
protect would be worse than no widening.

**One correction to my own first attempt**, recorded because the suite caught
it: the replacement initially wrote the pointer as a backticked full command,
and `test_a_every_file_path_mentioned_exists` correctly read it as a path that
does not exist. The pointer now names the tool's `report` command in the
file's existing convention instead. **The stale-claims test caught a defect in
its own correction**, which is the first time it has done so.

### ACT 3 — SIBLINGS. TWO FOUND, ONE MATERIAL.

**SIBLING 1 — `06-reference/00-section-backlinks.md`, MATERIAL.** A
GENERATED vault file whose own banner reads *"Generated file — do not
hand-edit. Produced by `tools/sectiongraph.py emit`. Regenerate after any
change to §-references."* It states **"787 reference edges across 42 notes, 50
canonical sections."** True today: **1007 edges, 53 notes, 51 sections** —
stale on all three figures.

Three things make it worse than CLAUDE.md's line:
* It was **already stale before R-TOOL-1** (990 against 787), so it has not
  been regenerated across many vault edits despite instructing that it be.
* **It disagrees with CLAUDE.md** — 787 against 784, two numbers for one fact,
  which is R-002's shape in the documentation layer.
* **Nothing links to it.** A grep for referencing notes returns nothing, so
  the index built to make backlinks discoverable is itself unreachable, which
  is why the staleness went unnoticed.

**REPORTED, NOT FIXED.** It is a vault file and a second governed artifact; a
second ruling. Regenerating it is one command and the decision is not mine.

**SIBLING 2 — the orphan list. CHECKED AND CLEAN, which is worth stating.**
Anything asserting sparseness or orphanhood was suspect, since the tool
under-reported edges. Verified by running a genuine pre-fix copy of the tool
(extracted from `8a151e8^`) against the current vault and diffing:
**the orphan output is BYTE-IDENTICAL before and after — 9 sections, the same
9.** Zero sections were falsely reported as orphans. The two copies do differ
(990 vs 1007 edges), so the comparison is real and not a no-op.

Why it holds: the 17 hidden edges all pointed at sections already cited by
non-architecture notes, so no section crossed the zero boundary. **The error
direction was under-reporting of edge COUNTS, never of section REACHABILITY.**

**Also checked:** CLAUDE.md's *"§43 resolves to S43-governance-gates
(canonical); S43-G1-redefinition-and-G1-CERT is a companion note"* — still
true; the tool reports zero ambiguous sections, so the companion mechanism
resolves as described.

### A TOOL CLAUDE.md MANDATES HAD NO TESTS — AND A QUESTION THE LEDGER POSES

Recorded as its own item, from R-TOOL-1's turn: **`tools/sectiongraph.py` had
no test file at all until 2026-08-14.** A tool this file MANDATES for a whole
class of question — *"MUST be answered by running"* — was entirely unpinned,
which is why a defect present since it was written survived every use of it.
The mandate and the assurance were never connected.

**THE QUESTION THIS POSES, RECORDED RATHER THAN ANSWERED: are there other
mandated tools with no tests?** Not investigated here — it is a sweep with its
own scope and its own ruling, and answering it inside a turn about one figure
would be the scope creep this ledger keeps refusing. What can be said without
investigating: `tools/` is not covered by the milestone Definition-of-Done
convention, which names tests for `adaptive_apex/` modules, so the absence was
structural rather than an oversight in one case.

### SUITE

**1714 → 1717 passed, 1 skipped; 1715 → 1718 collected. Zero red.**

* **+3 tests**, all in `test_claude_md_makes_no_stale_claims.py`: one
  historical-failure regression case (the 784 line) and two negative controls.
  No test deleted; none weakened. The noun list was WIDENED, which strengthens
  assertion (c).
* Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
  `test_scenario_oracle_fidelity.py` 30 passed, unedited.
* No gate criterion moved; the register is unchanged at 180/46.
* **No vault file edited.** Act 3 is read-only, as scoped.

### WHAT THIS ENTRY DOES NOT DO

- Does not regenerate `06-reference/00-section-backlinks.md`, or touch any
  vault file. Second governed artifact, second ruling.
- Does not sweep `tools/` for untested mandated tools; the question is posed,
  not answered.
- Does not add a mechanism pinning any edge count anywhere — the whole point
  of the form chosen is that there is no longer a number to pin.
- Does not touch the call store, the parameter store, the estimator, or
  `AlignedSeriesReplay`'s JSONL extension.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 61: R-TB-4's trusted-bar count, and R-PS-3's
## call store

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-TB-4; R-PS-1, R-PS-2, R-PS-3.

Two independent builds, no shared files, reported as separated acts with
their own suite counts.

Baseline: **1717 passed / 1 skipped / 1718 collected.**

---

# PART 0 — THE RULING-RECORD GAP, RECURRING

**`grep -o "R-PS-[0-9]"` over this ledger returned EMPTY** at the start of
this turn. R-PS-1, R-PS-2 and R-PS-3 were ratified and appeared nowhere.

**THIS IS THE IDENTICAL GAP CURED FOR R-EST-3/5/6 IN COMMIT `300a2a4`,
RECURRING ONE RULING-FAMILY LATER IN THE SAME WEEK.** Recorded as a PATTERN
rather than an incident, which is the point:

* R-EST-3, R-EST-5, R-EST-6 — ratified, absent, cured 2026-08-14 (addendum 58).
* R-PS-1, R-PS-2, R-PS-3 — ratified, absent, cured 2026-08-14 (here).

Two families, one week, same shape. The common factor is that a ruling given
in a turn's *instruction* is acted on immediately and recorded only if that
turn's ledger entry happens to quote it — so a ruling that shapes work
without being the work's subject falls through. **The R2 disposition check
catches it only because it is run at the start of every turn**; nothing
prevents it. A mechanism would be a ruling register with its own conformance
check, on `test_register_size_conformance.py`'s model. **Not proposed as a
build here** — it is a governance artifact and wants its own ruling.

### R-PS-1, ~~VERBATIM~~ — **STRUCK 2026-08-14, SEE THE CORRECTION BELOW**

~~*"The parameter store carries the fitted instance: a parameter set has its
own identity, distinct from the model version, its own knowledge time, and a
resolution rule binding it to a call's effective_at with a refusal on
violation — on §29's CostSchedule.covers(as_of, known_by) model."*~~

*(**CORRECTED 2026-08-14, addendum 62.** The text above was recorded under
the word VERBATIM and is NOT the ruling's own words — it is a paraphrase
reconstructed from the design brief. It collapses a **TWO-CONJUNCT**
requirement into "a resolution rule ... with a refusal on violation", losing
the half that does the work: the ruling requires that BOTH
`fit_input_span_end <= effective_at` AND `recorded_at <= effective_at` bind,
and states explicitly that neither implies the other. A build scoped against
the struck text would have implemented ONE check where the ruling requires
TWO, and would have passed a parameter set stamped June but fitted through
August. The true text is carried in
`adaptive_apex/governance/ruling_register.py` and quoted in addendum 62.
Found by R-GOV-1's own build — the register's first act was to expose a
defect in the cure that preceded it.)*

### R-PS-2, VERBATIM

*"Home: runtime/. contracts/ holds definitions and no state; runtime/ holds
stateful services and ledgers."*

### R-PS-3, VERBATIM

*"The call store is built before the parameter store: the cost registry's
anti-gaming protection has two components, bitemporal resolution and recorded
past decisions, and regime has only the first. It is also RG2-4's blocker."*

---

# ACT 1 — R-TB-4: THE TRUSTED-BAR COUNT

### R-TB-4, VERBATIM

*"Completeness is declared, not inferred. The provenance schema carries a
machine-readable trusted-bar count — the number of bars from the start of the
series that are complete. Bars beyond it are declared incomplete and must not
be consumed: excluded from replay windows and from fitting, with the exclusion
visible rather than silent. The series still loads; only the incomplete tail
is refused. A consumer that ignores the marker is the defect."*

### FORM AND REQUIREDNESS — PROPOSED AND LANDED

**`trusted_bars: int`, REQUIRED, `SCHEMA_VERSION` 1 → 2.**

The trade as stated: a count defaulting to "all bars trusted" reproduces
today's silence; a mandatory count invalidates existing sidecars until
backfilled.

**Mandatory, and the invalidation window is ZERO** because every sidecar is
backfilled in this same turn. The mechanism for handling an old sidecar
already exists and is already a refusal — `load_provenance` refuses an unknown
`schema_version` rather than reading best-effort — so the version bump uses a
posture the file already had rather than inventing one.

**What an absent marker means: REFUSAL.** R-TB-1's posture is no default, no
nearest match, raise rather than guess. Completeness cannot be inferred from a
bar file, so an absent declaration is not a gap to fill with an assumption; it
is a file that has not said, and a file that has not said cannot be consumed.

**THE HONEST LIMIT, STATED IN THE FIELD ITSELF.** R-TB-1's design is a
declaration PAIRED WITH an independent measurement, and **the second half is
not available here** — nothing in a bar file distinguishes a closed final bar
from an open one. Two partial cross-checks exist and neither generalises: a
matched pair can be aggregated against each other (how the BTC finding was
made conclusive), and file mtime falling inside the final bar's window is
evidence but not durable. So `trusted_bars` is a CLAIM, checked only for
internal consistency (`0 <= trusted_bars <= bars present`), and its truth
rests on whoever wrote the sidecar. That is weaker than the interval
declaration and is written into the field's own docstring.

### **A PREMISE WRONG: THERE ARE SEVEN PROVENANCED SERIES, NOT FOUR**

The instruction said *"populate it for all four provenanced series."* **The
repo carries SEVEN sidecars.** The three additional ones were found by the
suite failing after the schema bump — not by reading the instruction — and one
of them changed the answer materially.

| series | bars | trusted | excluded | how established |
|---|---|---|---|---|
| `btc_1m_march.csv` | 186 | **186** | 0 | written **27.1 days after** its final bar closed; final bar closes exactly on the month boundary |
| `BTCUSDT_1d_full.csv` | 3180 | **3180** | 0 | written **9.6 days after** close; 24h crypto on a UTC grid, boundary unambiguous |
| `sp500_breadth_daily.csv` | 2911 | **2911** | 0 | final bar closed **a full day** before writing |
| `isus_daily.csv` | 2928 | **2927** | 1 | **see below — the ground is weaker here** |
| `BTCUSDT_BINANCE_1d.jsonl` | 1238 | **1237** | 1 | written 16.77h into a 24h bar; close/volume disagree with the 4h aggregate |
| `BTCUSDT_BINANCE_4h.jsonl` | 7427 | **7426** | 1 | written 0.77h into a 4h bar |
| `ETH_USD_BINANCE_1d.jsonl` | 3083 | **3082** | 1 | written 19.83h into a 24h bar |

**`btc_1m_march.csv` was CHECKED, NOT PRESUMED**, as instructed — and it is
complete, by a 27-day margin.

### **THE FOURTH INCOMPLETE SERIES, AND A CAVEAT I WILL NOT OVERCLAIM PAST**

**`isus_daily.csv` — the S023 ISUS series — is also affected**, and it was not
in the instruction's list.

The mtime method says in-progress: written 2026-08-04 23:12Z, **48 minutes
before** the 2026-08-04 bar closes on a UTC-midnight grid. **But ISUS is a
session-bound equity ETF, not 24h crypto** — its daily bar closes at the
London market close (~15:30Z), and by that reading the bar was already
complete when the file was written. **Apex has no session calendar** (the J1
waiver, `data_integrity._baseline_spacing`), so **the method cannot settle it
either way.**

**The conservative reading is taken and stated**: `trusted_bars` is a
statement about what may be CONSUMED, not a metaphysical claim about the bar,
and declining to consume a bar whose completeness cannot be established is
R-TB-1's posture expressed as the only value this field can carry.

**COST OF THE CHOICE: NIL IN PRACTICE.** S023 inner-joins ISUS against the
breadth series, which ends 2026-08-03, so the 2026-08-04 bar **was already
dropped by the join** — verified, not assumed. That was luck; it is now
design. The pair is also completeness-MISMATCHED (breadth complete, ISUS not),
which is exactly the sort of asymmetry a joined pair hides.

### THE EXCLUSION IS AT CONSUMPTION, NOT AT READ — AND DELIBERATELY

`read_timestamps` still reads every bar, because **R-TB-1's spacing check MUST
see the incomplete tail**: its spacing is perfectly valid, and hiding it would
change the measured mode on a short series. The trusted count is about
CONSUMPTION. Two consumers honour it:

* **`research/bar_io.load_trusted_bars`** — the fitting path. Returns
  `(bars, exclusion)`. **A caller cannot obtain the bars without also
  receiving the record**, so "bars were dropped" cannot be missed by not
  looking. Returning a shorter list instead would make a deliberate exclusion
  indistinguishable from a truncated file.
* **`CSVReplayAdapter.iter_market_events`** — yields the trusted prefix only
  and sets `self.exclusion`.

`TailExclusion` reports even when NOTHING is excluded — *"all 3180 bars are
declared complete"* — because "nothing excluded" and "never checked" must not
look the same.

### ALSO RECORDED, NOT ACTED ON

**The re-fetch hazard.** Mapping `row[6]` (close time) instead of `row[0]`
(open) would produce a byte-plausible file that **passes the spacing check
unchanged** and is shifted by one whole interval. The spacing check measures
intervals between stamps and is blind to which moment the stamp denotes; only
`timestamp_convention` carries that, and it is a declaration with no
independent check. Same shape as the completeness gap: R-TB-1's second half
is unavailable.

**The fragility note.** The JSONL sidecars declare `timestamp_unit: seconds`
while the files carry ISO-8601 STRINGS. This is CORRECT — the field describes
the post-coercion value that `verify_spacing` scales by, not the bytes — and
it is WRONG if read as a claim about the bytes. Recorded because the reading
is available and nothing in the field name prevents it.

### ACT 1 SUITE

**1717 → 1738 passed, 1 skipped. +21, all in the new
`tests/test_trusted_bar_count.py`.** No existing test deleted or weakened; two
were adjusted to the new required field (`_prov()` in
`test_series_provenance_and_alignment.py`, and `write_provenance` in
`tests/series_fixtures.py`, which now COUNTS the fixture's bars rather than
defaulting — true for synthetic data because the generators emit only closed
bars).

---

# ACT 2 — THE CALL STORE

`adaptive_apex/runtime/call_store.py`, per R-PS-2: `contracts/` holds
definitions and no state; `runtime/` holds stateful services and ledgers.

### THE FOUR RULINGS, EACH SHAPING ONE PART

**1. ONE RECORD, WITH A RESOLVABLE INPUT REFERENCE.** `InputReference` carries
`series_id`, `first_ts`, `last_ts`, `bar_count` and `trusted_bars_at_call` —
structured, so a verifier can REBUILD the window. `describe()` exists for
humans and a test asserts **its prose is not what gets stored**: stored as
prose, anti-gaming still works and the prefix property silently does not.
`trusted_bars_at_call` is there because a later re-fetch extending the series
would otherwise make an old call's window unreconstructable — the prefix
property would fail for a reason nobody could diagnose.

**2. WRITE-ONLY FROM THE ESTIMATOR.** `EstimatorCallWriter` has exactly one
public method, `record`, and **no read path at all** — enforced by ABSENCE,
not refusal. A `read()` that raised would still be a read path in the type,
and something would eventually catch the exception and carry on. `__slots__`
means a read handle cannot be attached afterwards either; a test asserts both.

**3. APPEND-ONLY, CORRECTION BY SUPERSESSION.** Duplicate ids refused;
supersession pointing at an absent call refused; superseded records **remain
readable at their own identity**, mirroring `CostRegistry` retaining Kraken v1
with `effective_to` closed. A test asserts the file's earlier bytes are a
PREFIX of the later bytes — the ledger was appended to, not rewritten.

**4. DIVERGENCE: RAISE IN CONFORMANCE, RECORD IN AUDIT.** `compare()` returns
a `Divergence` and **never raises on a divergence**; the caller disposes.
`raise_if_diverged()` is the RG2-4 disposition; collecting verdicts in a loop
is the refit-audit disposition, and a test runs three divergent comparisons
without anything crashing. **The store never decides which question was being
asked.**

### THE REDUNDANT DERIVED VALUES — A FREE CHECK THAT EARNS ITS KEEP

Conviction, concentration, margin, declared regime and the uncertainty flag
are stored alongside the distribution and **recomputed on read, never trusted
as authority**. Tests corrupt each side independently — a tampered conviction
and a tampered distribution — and both are caught. Tolerance is **1e-9, the
same figure `RegimeCall` already uses for sum-to-one** and deliberately not a
new number: the quantities are of the same kind, and a second looser tolerance
would let a corruption pass a check construction would have refused.

### THE ONE LIVE HAZARD, AND HOW APPEND-ONLY ADDRESSES IT

File mutability between the determinism harness's two runs: a store written
during run 1 that run 2 could observe would make the runs differ for a reason
having nothing to do with determinism.

**Append-only closes it because the hazard needs a MUTATION, not a write.** A
record once appended is never edited or removed, so any prefix is stable for
all time, and two runs over one input append byte-identical records.
**The load-bearing half is ruling 2**: the estimator never READS the store, so
nothing in the decision path can observe what a previous run appended. A store
that were read would reintroduce the hazard even while append-only — the two
rulings are needed together, and neither alone suffices.

**Two hazards NOT re-guarded**, per the brief's measurements: JSON float
round-tripping is exact, and `SUPPORT_STATES` ordering is not in play because
a stored call serialises a dict. Nothing was built against either.

### **WHAT THE STORE CANNOT DO — STATED PLAINLY AND PINNED BY A TEST**

**It detects that a re-run diverged. It cannot attribute the divergence.**
Without parameter resolution, a post-refit divergence is indistinguishable
between three causes — the refit, a code change, and a data change. The
anti-gaming guarantee **completes at the parameter store, not here.**

This **confirms R-PS-3's sequencing rather than undermining it**: the cost
registry's protection has two components, this is the second of regime's two,
and two components are needed for the guarantee. `Divergence` carries no
`cause` field and no `attributed_to` field, and a test asserts their absence
so the limit cannot be quietly overclaimed later.

### THE DECLINE-STALENESS GUARD FIRED — AND THE RE-READ FOUND SOMETHING

`runtime/call_store.py` arriving in the watched surface fired the guard for
the **sixth** time. The re-read it demands was performed rather than the
fingerprint being re-stamped.

**Nothing became scoreable.** RG2-2, RG2-3 and RG2-4 all name *a real
estimator* as their blocker, and R-PS-3's *"it is also RG2-4's blocker"* means
the store is A prerequisite, not THE one — with a placeholder emitting
INSUFFICIENT_HISTORY by construction there is still no prefix to have.

**But one decline NARROWED, and it would have gone unnoticed.** RG1-3's
recorded blocker was *"a builder for RG1-3 producing two successive calls with
an order between them"* plus *"needs a record carrying a supersession and an
order after it."* **The call store now provides exactly that second half** —
`CallRecord` carries `supersedes`, the ledger carries append order, and
`current_records()` resolves the two. The decline text is struck in place with
a dated note; **the remaining blocker is the builder alone.** Narrowed, not
removed, and not re-routed — changing a decline's route is a governance act.

`VERIFIED_ON` moved to 2026-08-14 and `runtime/call_store.py` was added to
`VERIFIED_SURFACE`, after the re-read and not instead of it.

### ACT 2 SUITE

**1738 → 1765 passed, 1 skipped. +27, all in the new
`tests/test_call_store.py`.** No existing test deleted or weakened.

---

### CLOSE

**Baseline 1717 → 1765 passed, 1 skipped; 1718 → 1766 collected. Zero red.**
Act 1 +21, Act 2 +27, both new files.

Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
`test_scenario_oracle_fidelity.py` 30 passed, unedited. No gate criterion
moved; the register is unchanged at 180/46. No vault file edited.

### WHAT THIS ENTRY DOES NOT DO

- Does not extend `AlignedSeriesReplay` to JSONL — next turn, and R-TB-4 was
  its prerequisite.
- Does not build the parameter store, fit anything, or wire SVC-024.
- Does not re-route RG1-3 or any other decline; the narrowing is recorded.
- Does not propose a ruling register as a build, though the R-PS gap argues
  for one.
- Does not resolve the ISUS session-boundary question; it is stated as
  unresolvable with what Apex holds.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 62: R-GOV-1's ruling register, the JSONL replay
## extension, and R-PS-1's parameter store

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-GOV-1; R-PS-1, R-PS-2, R-PS-3
(re-recorded, see the correction below).

Three independent builds, reported as separated acts with their own suite
counts. Baseline: **1765 passed / 1 skipped / 1766 collected.**

---

# ACT 1 — R-GOV-1: THE RULING REGISTER

### R-GOV-1, VERBATIM

*"A machine-readable register of ratified rulings, with a conformance check
that fails when a ruling is in force but absent from the ledger."*

**GROUND, VERBATIM:** *"Three occurrences in one week — R-EST-3/5/6 (cured in
300a2a4); R-TB-4 (mid-cure when the fit-scoping pass ran); R-PS-1/2/3 (absent
across two sessions while three briefs were built on them — the
parameter-store brief could name envelope fields but not their admissible
values, because it could not read the rulings it was scoping against).
Rulings reach the record only when a write turn is instructed to carry them;
nothing systematically catches the gap."*

### THE PATTERN, NOT THE INSTANCES

**A ruling reaches the record only when a write turn is INSTRUCTED to carry
it.** So a ruling that SHAPES work without being the work's SUBJECT falls
through — which is why all three gaps involved rulings used as PREMISES rather
than as deliverables. The R2 disposition check catches it only because a human
runs it at the start of every turn, and a check that depends on remembering to
look is precisely what is being replaced.

### DESIGN (§51.3 — proposed and built)

**Home: `governance/`.** Not `contracts/` (definitions without state) and not
`runtime/` (stateful services and ledgers) — R-PS-2 draws that line and a
ruling register is neither. `governance/` already holds `authority.py` and
`gate_evidence.py`.

**What identifies a ruling:** `ruling_id` (format-checked — a typo'd id is a
ruling nothing can find), `ratified_on`, `ratified_by`, `text` VERBATIM, and
`basis` (R1). A ruling without a date and a ratifier is an assertion, not a
governance act.

**What "in force" means:** ratified, and neither superseded nor withdrawn.

**How the transient is expressed — and this is the design's core.**
Ratified-and-not-yet-written is a LEGITIMATE state; a check that cannot say so
either fires falsely on every mid-turn ruling or gets switched off, and both
end with the check gone. So `PENDING_RECORD` exists and **the check runs in
BOTH directions**:

* IN_FORCE and ABSENT from the ledger → **fails.** The gap R-GOV-1 exists for.
* PENDING_RECORD and PRESENT in the ledger → **fails.** The entry was written
  and nobody promoted the status, so the register has begun lying in the
  safe-looking direction. **Without this, `PENDING_RECORD` becomes a permanent
  parking space** and the register decays into a list of things once intended
  while every check stays green.

A pending entry must name what OWES it, so the debt is attributable.

**No clock is read to age a pending entry.** A staleness rule would need
wall-clock time — forbidden on any checked path — and would make the verdict
depend on when it ran. The two-way check does the work instead: the pending
state cannot survive the ledger entry that resolves it.

**The record is the source; the check reads it** — R-VOC-2's shape, with
`test_the_register_is_never_defined_in_this_file` asserted again rather than
trusted.

### **THE REGISTER'S FIRST ACT WAS TO EXPOSE A DEFECT IN THE CURE THAT
### PRECEDED IT**

**Addendum 61 recorded R-PS-1 under the word VERBATIM while carrying a
PARAPHRASE.** The struck text read *"…its own knowledge time, and a resolution
rule binding it to a call's effective_at with a refusal on violation"*. The
actual ruling requires **TWO conjuncts and says neither implies the other**:
`fit_input_span_end <= effective_at` AND `recorded_at <= effective_at`.

**A build scoped against the struck text would have implemented ONE check
where the ruling requires TWO** — and would have admitted a set stamped June
but fitted through August for a July call, carrying six weeks of the call's
future. That is not a wording quibble; it is the whole of Act 3's central
guard.

Addendum 61's entry is **struck in place with a dated note**, per the
append-only rule. The true text now lives in the register.

**This is the fourth instance of the recording defect in one week, and the
first of a NEW SHAPE**: not a ruling ABSENT, but a ruling PRESENT AND WRONG. A
presence check cannot catch it, which is why the register stores the text
rather than merely the id — and why `Ruling` refuses a text short enough to be
a summary. **A length floor cannot detect a paraphrase; nothing mechanical
can.** That limit is written into the test rather than left to be discovered.

### THE CHECK, DEMONSTRATED FIRING

On a real unrecorded ruling, mid-turn — R-GOV-1 itself, before this entry
existed:

    AssertionError: rulings are IN_FORCE but appear nowhere in
    MILESTONE_LEDGER.md: ['R-GOV-1']. A ruling that binds but is unrecorded is
    one nothing downstream can read — the parameter-store brief could name
    envelope fields but not their admissible values for exactly this reason.

### AN HONEST LIMIT, FOUND DURING THE BUILD

**The check detects ABSENCE, not INADEQUACY.** A ruling id mentioned once in
passing satisfies it as fully as one with a verbatim entry and basis — and
this was OBSERVED, not theorised: striking addendum 61's paraphrase added the
string "R-GOV-1" to a correction note, which turned the check green before
R-GOV-1 had any entry of its own. A heuristic on nearby words would fire on
correction notes and get muted. Recorded in the test's own docstring.

**The register does not claim to be exhaustive** — 5 entries against ~34
ruling ids in the ledger — and a test asserts the gap so nobody reads it as
the full record.

### ACT 1 SUITE

**1765 → 1784 passed, 1 skipped. +19**, all in
`tests/test_ruling_register_conformance.py`.

---

# ACT 2 — THE JSONL REPLAY EXTENSION

**R-TB-4 was the stated prerequisite and it held.** Without it, extending the
adapter would have converted a documented, pinned finding — every Binance
series ends on a bar that had not closed — into a silent data defect, because
the replay path would have begun consuming the in-progress bar.

**An extension, not a build**, and the margin was wider than the provenance
one: `__init__` already called `load_and_verify`; `ReplayMarketEvent` is
format-agnostic; `AlignedSeriesReplay` consumes only floats and the dataclass.
The CSV assumption was confined to `iter_market_events`.

**THE COERCION IS REUSED, NOT REIMPLEMENTED.** `_timestamp_seconds` and
`_iter_rows` are imported from `series/provenance.py` — a second ISO→epoch
conversion would be R-002's shape in the timestamp layer. Asserted
STRUCTURALLY (`adapter._timestamp_seconds is provenance._timestamp_seconds`)
and by source inspection (`"fromisoformat" not in` the method's source), so
the two cannot drift.

**The two inherited refusals, with sharper reasons here than in provenance:**

* **A naive datetime is refused, not assumed UTC.** In provenance the offset
  is invisible because it shifts every bar EQUALLY. Here it is worse and
  concrete: `bar_close_time` ADDS the interval to the stamp, so every close
  would be wrong by that offset and **R-TB-3's visibility rule would admit
  bars that had not closed**.
* **A malformed line is refused, not skipped.** In provenance a skipped line
  becomes a gap attributed to the market. Here **skipping changes WHICH BARS
  ARE VISIBLE at `t`**, so alignment would produce decision moments that never
  existed.

**The naming, addressed rather than excused.** The parameter is now
`data_path`; `csv_path` is retained as an accepted alias (keyword and
attribute) because callers pass it by name across the estate and a silent
breakage would be a worse defect than the wrong name. Passing both or neither
is refused rather than resolved by precedence. The "CSV file not found"
message now reads "bar file not found". **The CLASS name is unchanged and
recorded as a known misnomer**: renaming `CSVReplayAdapter` touches every call
site and every test naming it, which is a rename with no governance content.

**The two-paths-to-close hazard does not exist in this format**, and the
reason is worth recording: `save_bars` writes six fields and no close time,
and the second path was discarded UPSTREAM in `binance_adapter` (`row[6]`
dropped at fetch). **So the hazard lives at RE-FETCH, not at read** — a
re-fetch mapping `row[6]` would produce a byte-plausible file that passes the
spacing check unchanged and is shifted by one whole interval.

**Demonstrated on real data:** BTC 1d → 1237 events (1 of 1238 excluded); BTC
4h → 7426 (1 of 7427 excluded); the matched pair aligned under R-TB-3 →
**7421 decision moments**, with a test asserting no visible bar closes after
its decision moment across the whole real series, and that no excluded bar
ever appears in a visible window.

### ACT 2 SUITE

**1784 → 1795 passed, 1 skipped. +11**, all in
`tests/test_jsonl_replay_path.py`. **No existing test was edited** — the
extension and the rename passed the suite unchanged.

---

# ACT 3 — THE PARAMETER STORE

`adaptive_apex/runtime/parameter_store.py`, per R-PS-2.

### WHY §29's PRECEDENT SUPPLIES ONE TIME AND NOT THE OTHER

`CostSchedule.covers(as_of, known_by)` carries a single knowledge axis because
**a cost schedule is OBSERVED** — the venue changed its fee, we learned of it,
and the only question is whether we knew yet. **A parameter set is INFERRED**,
from a span of data, which adds a second axis the precedent has no analogue
for. A set can be honestly recorded in June and still carry August's data if
it was fitted later and back-stamped: the knowledge check passes, the data
lookahead is total.

**Demonstrated on the constructed case, which is the ruling's own example:**

    set stamped 2026-06-01, fitted through 2026-08-14
      selection conjunct (recorded_at <= effective_at) : True   <- a
                                    knowledge-time-only check PASSES
      data      conjunct (fit_span_end <= effective_at): False  <- and this
                                    is what catches it
    REFUSED: no parameter set covers 2026-07-01. DATA LOOKAHEAD blocked
    ['regime_hmm@fit-june-stamped']: their fit_input_span_end is after the
    moment the call describes, so they were fitted on data the call cannot
    have seen.

The mirror case is tested too — fitted through June, not recorded until August
— so "neither implies the other" is shown in BOTH directions rather than
asserted once.

### TWO BREAKS FROM THE PRECEDENT, WRITTEN INTO THE SPEC

**1. `effective_from` IS A CHOICE, NOT A FACT.** For a schedule it is when the
venue changed its fee — an event. Here it is **when we decided to deploy**, a
governance act. So `effective_from_decided_by` is REQUIRED: a date nobody owns
is a date nobody can question. `effective_from_decision_basis` records why.

**2. `stated_gaps` IS MORE LOAD-BEARING HERE.** A schedule's gaps qualify a
price; **a fit's gaps qualify every call the parameters ever produce**, and
they travel with the parameters or they are lost. `BTC_ETH_EFFECTIVE_
INSTRUMENTS_GAP` is provided as a constant so it is quoted rather than
re-typed, and it states WHERE it binds: ~1.1 effective instruments at ρ̄ =
0.814 against §46's minimum of 2, binding only where the output is offered as
STRATEGY EVIDENCE, not binding conformance grading, closable only with a
non-crypto instrument.

### THE FOUR FIELDS WITH NO CostSchedule ANALOGUE

Because a schedule is observed and a parameter set is inferred, **the
inference itself must be recorded**:

* `fit_input_span_end` — R-PS-1's first conjunct; nothing else supplies it.
* `state_count_diagnostic` — R-EST-3's PER-CRITERION outcome. All four
  criteria, each with its VALUE and its VERDICT, and `selected` is CHECKED
  against them: three states while any conjunct failed is REFUSED. Recording
  only "two states" makes the selection unre-examinable, and "failed on
  information criteria" versus "failed on state occupancy" imply different
  next steps.
* `window_depth_bars` — R-EST-5's depth, in BARS, floored at 250
  (Basel/FRTB-anchored) so each timeframe derives its own duration.
* `rng_seed` — REQUIRED, not optional. A parameter set is reproducible only if
  its seed is, and **"there was no randomness" is itself a claim** — record it
  as seed 0 rather than omitting the field.

Identity is `family@instance`, because `model_version` names a MODEL and two
refits of one version would otherwise be indistinguishable.

### RESOLUTION POSTURE

Injected at construction, resolved per call. **On a call no set covers:
RAISE**, per `CostScheduleAbsent` — and specifically NOT a flat distribution
with `INSUFFICIENT_HISTORY`, which is about DATA DEPTH and would state one
fault under another's name. That error class is already refused by
`contracts/regime.py` when it rejects MIXED_OR_UNCERTAIN as a support member,
and the refusal message names the disclaimer explicitly.

Ambiguity raises with no tie-break: two fitted instances may differ in every
parameter. The refusal distinguishes FOUR reasons — absent family, outside the
deploy interval, data lookahead, selection lookahead — because "no parameters"
and "parameters that would be lookahead" call for different responses.

### **WHAT COMPLETES HERE, AND WHAT DOES NOT**

The call store detects that a re-run diverged but **cannot attribute** it: a
post-refit divergence is indistinguishable between the refit, a code change
and a data change.

**NOW ENFORCEABLE THAT WAS NOT:** with a parameter set identity recorded on
the call, an **UNCHANGED identity RULES THE REFIT OUT** — the attribution the
call store alone could not make. `CallRecord.parameter_set_id` already exists
for it, and a test exercises the two stores together.

**STILL NOT ENFORCEABLE, STATED PLAINLY:** code changes and data changes
remain indistinguishable FROM EACH OTHER. Ruling the refit out narrows three
causes to two; it does not identify which. Closing that needs the code version
and the input digest on the record, and **neither is ruled**. The anti-gaming
guarantee is now two-thirds attributable rather than complete, and saying
otherwise would overclaim.

### A SECOND GAP MOVED, AND THE DISTINCTION MATTERS

The staleness guard fired on `runtime/parameter_store.py` (seventh firing) and
the re-read it demands was performed. **Nothing became scoreable** — no
decline names parameters. But addendum 53's FILTERED parameter-side gap named
**four things it did not have**, and **all four now exist**: identity
(`full_id`), knowledge time (`recorded_at`), a resolution rule (`covers`), and
a refusal (`ParameterSetAbsent`).

**The gap is still OPEN, and the reason is wiring, not absence.**
`RegimeAssess` resolves no parameter set and `RegimeCall` carries no parameter
identity, so nothing there can yet tell whether the parameters postdate the
call. `regime_assess.py`'s docstring is amended in place with a dated note
saying exactly this, because **"the mechanism does not exist" and "the
mechanism exists and is not connected" call for different next steps**, and
only the second is now true. The seam's overclaim guard still passes,
correctly — `RegimeCall` is unchanged.

### ACT 3 SUITE

**1795 → 1816 passed, 1 skipped. +21**, all in
`tests/test_parameter_store.py`.

---

### CLOSE

**1765 → 1816 passed, 1 skipped; 1766 → 1817 collected. Zero red.**
Act 1 +19, Act 2 +11, Act 3 +21 — three new test files, no existing test
deleted or weakened.

Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
`test_scenario_oracle_fidelity.py` 30 passed, unedited. No gate criterion
moved; the register is unchanged at 180/46. No vault file edited.

### WHAT THIS ENTRY DOES NOT DO

- Does not fit anything, choose a library, or run a probe — the probe act
  heads the next turn.
- Does not wire the parameter store into SVC-024, which is what would close
  the FILTERED parameter-side gap.
- Does not rename `CSVReplayAdapter` the class; recorded as a known misnomer.
- Does not backfill the register with the estate's ~34 historical rulings; it
  is seeded with the five R-GOV-1's ground names and says so.
- Does not regenerate `00-section-backlinks.md`.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 63: the library probe, and the first fitted
## regime estimator

Date: 2026-08-14
Baseline: **1816 passed / 1 skipped / 1817 collected.**

---

# ACT 1 — THE PROBE. **THE RULING IS CONFIRMED, AND STRENGTHENED.**

Scratch venv only; nothing in the repo touched, no dependency declared.
statsmodels **0.14.6**, numpy 2.5.2, scipy 1.18.0, Python 3.14.3.

### 1. statsmodels' filtered/smoothed exposure — **THE LOAD-BEARING CLAIM, HELD**

Both are **separately named, first-class attributes** on the results object:

    filtered_marginal_probabilities    (600, 2)
    smoothed_marginal_probabilities    (600, 2)
    predicted_marginal_probabilities   (600, 2)
    (+ filtered_joint_, smoothed_joint_, predicted_joint_, initial_)

They are **not the same object**, **not numerically equal** — max difference
**0.638** on the probe series — and **neither is a default**: a caller names
the one it wants. §21's FILTERED-only rule is enforceable by naming, exactly
as the ruling assumed.

### 2. Information criteria — **ALL THREE PRESENT**

`res.aic`, `res.bic`, `res.hqic` all exist as attributes with values
(-3335.75 / -3309.37 / -3325.48 on the probe). **R-EST-3's first conjunct
needs no arithmetic of our own** — nothing is missing.

### 3. hmmlearn's filtered output — **NONE. THE RULING'S ARGUMENT IS STRONGER
### THAN IT CLAIMED.**

**hmmlearn could not be installed here, and that is itself a finding.** Latest
is 0.3.3; its wheels cover **cp38–cp313 only, no cp314**, and the source build
fails on this machine: *"Microsoft Visual C++ 14.0 or greater is required."*
So it was read from the 0.3.3 sdist instead — the actual current source, which
is stronger than documentation and weaker than a probe, and is labelled as
such.

Public surface: `aic, bic, converged, decode, fit,
get_stationary_distribution, predict, predict_proba, report, sample, score,
score_samples`. **The string "filtered" does not occur in `base.py` or
`hmm.py` at all.** `score_samples` returns posteriors from
`_compute_posteriors_log(fwdlattice, bwdlattice)` — both lattices, therefore
SMOOTHED. The forward lattice is a local variable inside `_score_log`.

**So in statsmodels the FORBIDDEN quantity is merely separately named; in
hmmlearn the REQUIRED quantity is absent from the public API.** The ruling
said the split rests on the forbidden quantity being unreachable by accident;
the sharper truth is that hmmlearn cannot supply the required one at all.

### 4. hmmlearn's criteria — **NATIVE, and a small correction**

`aic()` and `bic()` are real methods (`-2*score + 2*n_params`, and the BIC
form), not something a caller computes. **`hqic` is absent.** They are METHODS
taking `X`, not attributes — they recompute the score on data passed in.

### Also confirmed

* **`search_reps` exists** (default 0) — and **`fit()` takes NO generator or
  seed argument**: its signature contains no `random_state`, `rng` or `seed`,
  and the random start search calls **`np.random.uniform`**, numpy's GLOBAL
  legacy RNG. **Reproducibility requires seeding the global state**, which is
  a constraint on the fit rather than a preference, and is why `rng_seed` is a
  required parameter-store field.
* **hmmlearn's `random_state` IS a constructor parameter** —
  `__init__(self, n_components, algorithm, random_state, n_iter, ...)`, stored
  as `self.random_state`, resolved through sklearn's `check_random_state`.

**VERDICT: proceed.** No probe result contradicts the ruling.

**RECORDED FOR TURN C:** hmmlearn is **not installable on this machine**
without MSVC build tools or a Python ≤3.13. Turn C's synthetic harness is
scheduled against it, and that is a real obstacle to plan around rather than
discover.

---

# ACT 2 — THE FIT

Fitted on the provenanced BTC daily series, **trusted prefix only**: 1237 of
1238 bars, the final one excluded because it had not closed when the file was
written (R-TB-4). 1237 closes → **1236 log returns** — returns, not levels, as
ruled. Span **2023-01-01 .. 2026-05-21**.

### THE FITS

| | k=2 | k=3 |
|---|---|---|
| converged | **True** | **True** |
| log-likelihood | 2931.7674 | 2947.8571 |
| AIC | −5851.535 | **−5871.714** |
| BIC | **−5820.817** | −5810.279 |
| HQIC | −5839.980 | **−5848.606** |
| smoothed mass | 0.590 / 0.410 | 0.093 / 0.313 / 0.594 |
| diag(P) | 0.752 / 0.642 | 0.756 / 0.489 / 0.692 |
| state sd | 0.0126 / 0.0352 | 0.0484 / 0.0080 / 0.0246 |
| annualised vol | 24.1% / 67.2% | 92.5% / 15.3% / 47.1% |

### R-EST-3's FOUR CONJUNCTS — **SELECTED: TWO**

| # | conjunct | value | verdict |
|---|---|---|---|
| 1 | information criteria (all three favour three) | AIC ✓ (−5871.7 < −5851.5), HQIC ✓ (−5848.6 < −5840.0), **BIC ✗** (−5810.3 > −5820.8) | **FAIL** |
| 2 | state occupancy ≥ 1% | min smoothed mass **0.0934** | PASS |
| 3 | transition persistence ≥ 0.80 | min diagonal **0.4885** (duration 2.0 bars) | **FAIL** |
| 4 | economic separation, sd ratio ≥ 1.5 | **6.029** | PASS |

Two conjuncts failed, so **two states**. The BIC disagreement is the
diagnostic working, not a tie to be broken: BIC penalises parameters most
heavily and R-EST-3 requires all three criteria, precisely so that a split
decision resolves conservatively.

### THE TWO NEW THRESHOLDS — PROPOSED, WITH BASES

R-EST-3 names conjuncts 3 and 4 and supplies no figures. Both are **chosen a
priori** and neither is measured; both are proposed for ratification.

**Conjunct 3 — `MIN_DIAGONAL = 0.80`.** Basis: expected run length in a state
is 1/(1 − p_ii). At 0.80 that is **5 bars**; below it a "regime" on daily data
lasts under a trading week and cannot be told apart from short-run
autocorrelation in volatility. A parameter-free alternative was considered and
rejected as too weak alone — p_ii > π_i (more persistent than an i.i.d. draw
with the same marginal) is necessary but not sufficient, and a chain can clear
it while switching every other bar.

**Conjunct 4 — `MIN_SD_RATIO = 1.5`, on the CONDITIONAL STANDARD DEVIATION.**
Basis: position size scales roughly as 1/volatility, so a 1.5× volatility
difference implies a **~33% difference in size** — the smallest gap that
changes an allocation rather than being absorbed by rounding. A consumer that
would size two states identically has not been given two states. Measured on
volatility rather than means because in financial return series the mean
separation is small and noisy while the volatility separation is the signal —
visible here: means differ by 0.2%/day, standard deviations by 2.8×. **Mean
separation is RECORDED but not gated**, so the figure is on file for a future
ruling without this build asserting a threshold nothing supports.

### CONJUNCT 2's AMBIGUITY, RESOLVED AND STATED

The cited 1% is ambiguous between smoothed mass, filtered mass and Viterbi
share. **Smoothed mass is used**, for three reasons: it IS the quantity the
fit maximises against (the EM responsibilities γ ARE the smoothed posteriors),
so a state with near-zero smoothed mass is a state the fit found no evidence
for; it is what the literature's mixing-proportions check monitors; and
Viterbi share is a HARD assignment that can report exactly 0 for a state
carrying real mass, which at a 1% threshold is the difference between "absent"
and "rare".

**§21's FILTERED-only rule does not bind here, and the reason is recorded:**
that rule governs what may inform a DECISION. This is model selection —
offline, once, over a window whose end is known by construction. **Stated
consequence:** the diagnostic measures a different quantity from the one the
deployed detector emits, so a state can be well-occupied in smoothed terms and
rarely dominant in filtered terms.

### CONJUNCT 2's DOUBLE DUTY, RECORDED WITH ITS BASIS

It serves **over-specification AND spurious-maximum detection** — the
literature's mixing-proportion monitoring (Lagona et al.; short-EM
class-proportion checks). **This changes how a failure should be read**: a
near-empty state is over-specification OR a spurious maximum, and this
conjunct does not distinguish them. Written into the recorded criterion.

### NON-CONVERGENCE IS A FIRST-CLASS OUTCOME

`converged` is a FIELD on `RegimeFitOutcome`, not an exception. An unconverged
three-state fit **fails conjunct 1 regardless of its criteria** — an
unconverged optimum's likelihood is not a likelihood anyone can compare — and
is recorded, never crashed on and never silently retried. Both fits here
converged; the path is tested with a constructed unconverged outcome.

### SEED STABILITY — EVIDENCE, NOT TUNING

`search_reps=50`, and five seeds (20260814, 1, 42, 777, 2026) produced an
**identical log-likelihood, 2931.7674**, differing only by **label
permutation** (states swapping index). That is evidence the optimum is global
for this series rather than a spurious local maximum. **Label switching is
present** and is a known HMM identification issue, not a defect — recorded so
a later reader does not mistake it for instability.

### **THE SANITY READ: THE STATES LOOK LIKE A VOLATILITY MIXTURE, NOT A
### REGIME PROCESS**

The four conjuncts selected two states and the eye catches what they do not.

**The selected two-state model would itself FAIL conjunct 3.** Its diagonals
are **0.7521 and 0.6422** — expected durations **4.0 and 2.8 bars** — against
the 0.80 floor proposed for the three-state test. R-EST-3 applies its
conjuncts to the THREE-state candidate and names two as the fallback **without
a floor of its own**, so this fit is admissible under the ruling as written.
It is also weakly persistent.

Read economically: the two states are **24% and 67% annualised volatility**
with a 2.8× separation — that part is clean and interpretable. But a regime
that lasts three to four days is not a regime a daily strategy can act on; it
is closer to a **two-component Gaussian mixture absorbing the fat tails of
daily crypto returns** than to a persistent regime process. The high-vol state
also carries the *higher* mean (0.25%/day vs 0.04%), which is the opposite of
the risk-off reading one would expect and is consistent with the mixture
interpretation rather than a risk-on/risk-off one.

**This is recorded as a stated gap on the parameter set, not worked around.**
No threshold was moved and no specification was tuned to produce a nicer
answer — that would be building to the check.

### THE ENVELOPE EMITTED

`runtime/regime_parameters.py` registers
`regime_markov_switching@btc-usd-1d-20260814` with both times
(`recorded_at` 2026-08-14, `fit_input_span_end` 2026-05-21),
`effective_from_decided_by` = Hussain with its basis, the full four-conjunct
diagnostic, `window_depth_bars` 1236 (≥ 250), `rng_seed` 20260814, and **four
stated gaps**: the ~1.1-effective-instruments gap, the conjunct-3 finding
above, single-instrument/single-venue/no-holdout, and the Gaussian-emission
caveat.

**The two-conjunct refusal, demonstrated against the real fit:** a copy
back-stamped with `fit_input_span_end` in December passes the knowledge-time
conjunct for a September call and is refused on the data conjunct.

### DEPENDENCY, NOT ADDED — A DECISION FOR THE OPERATOR

`statsmodels` is imported **lazily inside `fit_specification`** and is NOT in
`requirements.txt`. The repo environment does not have it, so
`test_the_recorded_fit_reproduces` SKIPS there — and a skip is not a pass, so
`test_the_fit_refuses_rather_than_degrading` pins that the fit RAISES rather
than degrading to a hand-rolled EM. **Verified under the scratch env: with
statsmodels present the reproduction test RUNS and PASSES**, re-deriving
llf 2931.7674 and the state standard deviations from the raw file.

Declaring the dependency is a real change to the estate's install surface and
is left for ruling.

### THE STALENESS GUARD, AND A SECOND NARROWING

Eighth firing, on `runtime/regime_parameters.py` — note that
`research/regime_fit.py` did NOT trigger it, because `WATCHED` covers
`runtime` and `execution` only. **Nothing became scoreable**, and RG2-2/3/4
narrowed the same way RG1-3 did last turn: their blocker was *"a real
estimator"*; one now exists, and the remaining blocker is **wiring** —
`RegimeAssess` still constructs `PlaceholderEstimator`, so `assess()` still
emits the placeholder. Struck in place with a dated note. Blocker moved from
"no fit exists" to "the fit is not connected".

### SUITE

**1816 → 1834 passed, 1 → 2 skipped; 1817 → 1836 collected. Zero red.**
**+18 tests**, all in `tests/test_regime_fit.py`. The second skip is the
statsmodels-gated reproduction test, which passes when the library is present.

Byte-pins absolute: `family_c.py` and `family_c_rev.py` show no diff;
`test_scenario_oracle_fidelity.py` 30 passed, unedited. No gate criterion
moved. No vault file edited.

### WHAT THIS ENTRY DOES NOT DO

- Does not wire SVC-024 — it still has zero callers, the freshness rule is
  unruled, and that is a separate act.
- Does not declare statsmodels as a dependency.
- Does not build the synthetic harness or grade any RG scenario (Turn C).
- Does not tune the specification, move a threshold, or hold out a test
  period; the fit is in-sample description and says so.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 64: the feature vector, Apex's filter, and a fit
## blocked by the environment

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-EST-7, R-EST-8, R-EST-9.

Baseline: **1834 passed / 2 skipped / 1836 collected.**

**ACTS 1, 2 AND 5 ARE DELIVERED IN FULL. ACT 3 IS BLOCKED — hmmlearn cannot
be installed on this machine — SO ACT 4's SANITY READ CANNOT BE PERFORMED.**
The blockage is environmental, not a refutation of any ruling, and the fit
code is written, tested-where-testable and ready to run.

---

### R-EST-7, R-EST-8, R-EST-9 — VERBATIM

**R-EST-7:** *"the observable is a feature vector, not raw returns. At minimum
log returns plus a realized-volatility measure; further features (drawdown
from a rolling peak, a trend or range measure) proposed by you with R1 bases.
Every feature must be stationary — a documented requirement, since trending
indicators mislead the model and must be differenced or detrended. Every
feature must also be computable from the trusted prefix alone and must obey
R-TB-3: no feature may use a bar that had not closed at the decision moment."*

**R-EST-8:** *"hmmlearn fits; Apex owns the filter. [...] the forward
recursion is implemented in Apex from the fitted parameters — startprob_,
transmat_, means_, covars_ — not read from a library internal. Do not depend
on _do_forward_pass or any private method. [...] filtering is the
gate-critical computation — it produces the call that informs a decision."*

**R-EST-9:** *"statsmodels becomes a test-side oracle, not production.
Validate your filter implementation against filtered_marginal_probabilities on
a univariate case where both can run."*

**The principle the source states, recorded verbatim because it is the
principle and not an implementation note:** *"this choice is not a minor
implementation detail — it changes what 'regime' means in your model."*

---

# ACT 1 — THE FEATURE VECTOR

Three features, all computed from the trusted prefix (1237 of 1238 bars).

| feature | lookback | stationarity basis |
|---|---|---|
| `log_return` | 1 bar | First difference of a log price. Log prices are I(1); the difference is I(0) **by construction**. R-EST-7's stated minimum. |
| `log_realized_vol` | 20 bars | **The LOG, not the level.** Raw realized volatility is right-skewed, bounded below at zero and strongly persistent; its logarithm is approximately Gaussian and far closer to stationary. This matters for a GAUSSIAN emission specifically — a right-skewed input gets a state put on the skew, **which is the first fit's failure mode**. |
| `drawdown` | 60 bars | Bounded in (−1, 0] by construction — a ratio to a rolling maximum — so it **cannot trend** and needs no differencing. |

**Lookbacks, R1 bases, both chosen a priori.** `RV_LOOKBACK = 20`: the
conventional monthly window, and near the shortest giving a usable second
moment — the relative standard error of a standard deviation from n
observations is ~1/√(2(n−1)), which is ~16% at n=20 and ~24% at n=10.
`DRAWDOWN_LOOKBACK = 60`: one quarter, the shortest conventional horizon at
which the rolling peak is a real high rather than last week's noise while
still returning to zero within a normal cycle.

**Why a third feature at all.** Drawdown is the one feature here that is NOT a
volatility measure — it carries position-within-the-cycle, which volatility
discards. Its orthogonality is **measured, not assumed**:

    correlation      log_return   log_rv    drawdown
    log_return         +1.000     +0.045     +0.224
    log_realized_vol   +0.045     +1.000     -0.268
    drawdown           +0.224     -0.268     +1.000

All |ρ| ≤ 0.268. That matters concretely: a full-covariance Gaussian HMM on
near-collinear features has a near-singular covariance and fits something
meaningless, so the figure belongs beside the fit rather than in a reviewer's
head.

### R-TB-3 COMPLIANCE, ASSERTED BY PERTURBATION NOT INSPECTION

Every window is **backward-looking and inclusive of the current bar**:
feature at index t uses bars in [t−L+1, t]. `test_no_feature_reaches_forward`
changes a LATE close and asserts no earlier row moves — an off-by-one that
included t+1, or a window that accidentally centred itself, fails there and is
invisible to a reading of the slice expression. A second test asserts the
**prefix property at the feature layer**: rebuilding from a truncated series
reproduces every row the truncation still covers.

### THE WARM-UP COST, REPORTED

| | |
|---|---|
| trusted closes | 1237 |
| log returns | 1236 |
| warm-up (binding: drawdown) | 60 bars |
| **usable n** | **1177** |
| R-EST-5's floor | 250 — **cleared with 4.7× margin** |

---

# ACT 2 — THE FILTER, AND ITS ORACLE

`runtime/regime_filter.py`. The forward recursion, from parameters:

    α_1(i) ∝ π_i · b_i(x_1)
    α_t(i) ∝ [ Σ_j α_{t-1}(j) · A[j][i] ] · b_i(x_t)

normalised at every step. **Observation t+1 appears nowhere in α_t**, and the
backward pass is simply not implemented — smoothing is not something a caller
can reach by passing a flag.

**Numerically:** log-sum-exp at each step, Cholesky for the multivariate
density, forward substitution rather than an explicit inverse. Unnormalised
forward variables underflow to zero within a few hundred observations, and **a
filter that silently underflows returns a uniform posterior that looks like
honest uncertainty** — which is why the normalisation is per-step and not
deferred.

**No private methods.** `_do_forward_pass` and friends are off limits and a
test asserts they are absent from the code body (scanning the module docstring
would flag its own prohibition — that was a real test bug, found and fixed).
The filter's entire input is the four parameter arrays, so a fit produced
anywhere filters identically.

**A non-positive-definite covariance RAISES rather than being regularised**: a
nudged covariance is a different model from the one that was fitted, and
silently fitting one is how a singular fit becomes an invisible one.

### R-EST-9 — THE ORACLE, AND THE NUMBER

Validated against statsmodels' `filtered_marginal_probabilities` on the real
BTC daily return series, 1236 observations, two states:

    MAX |apex − statsmodels| = 5.551e-16

That is ~2.5 machine epsilons — **agreement to floating point**, which is the
deliverable the ruling asked for.

**TOLERANCE ASSERTED: 1e-12.** R1 — chosen a priori at roughly three orders of
magnitude above the measured divergence, so the test pins "the same
computation" without failing on a BLAS or compiler difference that reorders a
sum. A tolerance AT the measured value would pin this machine rather than the
algorithm; looser than 1e-12 would admit a genuinely different recursion.

**The transposition the oracle exists to catch.** statsmodels'
`regime_transition` is P[i,j] = P(Sₜ=i | Sₜ₋₁=j); `FittedHMM.transmat` is
row-stochastic P(j|i). The oracle test transposes explicitly and comments why
— **a filter with the matrix the wrong way round is silently plausible**, and
this is precisely the class of error a hand-rolled gate-critical routine
invites. A negative control asserts a column-stochastic matrix is refused at
construction.

**Also pinned without any library**: the first step and second step against
hand-computed Gaussian densities; every row a distribution; an absorbing chain
staying absorbed; the perturbation test; and **the prefix property at the
routine level** — filtering 1..t alone equals filtering 1..T read at t, which
is what RG2-4 will test at the scenario level.

---

# ACT 3 — **BLOCKED. THE FIT DID NOT RUN.**

**hmmlearn cannot be installed on this machine, and this was verified rather
than assumed:**

* Only Python **3.14.3** is present (`py -0` lists one interpreter).
* hmmlearn's latest, **0.3.3**, ships wheels for **cp38–cp313 only** — no
  cp314. Checked against the PyPI API, not documentation.
* The source build fails: *"Microsoft Visual C++ 14.0 or greater is
  required."* No Visual Studio or Build Tools directory exists on the machine.
* Tried 0.3.2 as well; same failure.

**WHAT WAS NOT DONE, AND WHY.** `pomegranate` ships a **pure-Python wheel**
and would have installed. It was not used. Substituting a different library —
or hand-rolling EM, which is well within reach given the filter above — would
produce numbers and would be **a different model from the one R-EST-6 and
R-EST-8 ratified**. The estate's posture on exactly this was set last turn
when the univariate fit refused to degrade, and it is unchanged: *"an
estimator whose provenance is 'we wrote our own' is a different model."*

**WHAT WAS DELIVERED INSTEAD.** `fit_multivariate` is written against
hmmlearn's real API with `random_state` threaded (a constructor parameter,
unlike statsmodels' global-state search), returning both a `RegimeFitOutcome`
and a `FittedHMM` ready for Apex's filter. It is import-tested, its refusal is
tested, and its live test is `skipif`-gated and **has never executed**. Said
plainly rather than implied: a skip is not a pass.

**HQIC is computed, and the fact that it is computed is recorded.** hmmlearn
ships `aic()` and `bic()` as METHODS and **no HQIC**; R-EST-3's first conjunct
names all three, so `hannan_quinn(lnL, k, n) = 2k·ln(ln n) − 2lnL` is
implemented and hand-checked. The free-parameter count is written out
explicitly — (k−1) + k(k−1) + kd + kd(d+1)/2 — because a wrong count moves
AIC, BIC and HQIC **together**, which reads as agreement between the criteria
rather than as a shared error.

**The thresholds remain PROPOSED and unratified**: `MIN_DIAGONAL = 0.80`,
`MIN_SD_RATIO = 1.5`. No conjunct table can be produced for a fit that did not
run, and constructing one from the univariate fit would be reporting the old
specification's numbers under the new one's heading.

# ACT 4 — **THE SANITY READ CANNOT BE PERFORMED**

Do the states persist? Do their volatilities separate? Does the high-volatility
state still carry the higher mean? **All three are unanswerable without the
fit**, and answering them from the previous specification would be exactly the
error this turn exists to correct.

What CAN be said, and is worth saying: the diagnosis was **the observable**,
and the observable is now built and verified — stationary, non-collinear,
warm-up costed, and provably free of forward reach. The three-feature vector
carries volatility *level* and *cycle position*, which the return series
discarded and which the first fit therefore could not express. Whether that
changes the answer is an empirical question and it remains open.

---

# ACT 5 — DEPENDENCY DECLARATION

**There was no dev/test convention. Confirmed rather than assumed:**
`requirements.txt` carried six entries, while `pytest` (imported by **94** test
modules) and `matplotlib` (imported by one module under `adaptive_apex/`) were
undeclared. `scipy` and `sklearn` are importable but imported by **nothing**
under `adaptive_apex/` — ambient, not dependencies.

**Landed:**
* `hmmlearn` → `requirements.txt`, with its Python-3.14 unavailability
  recorded in the file itself, so the blocker stays visible rather than
  becoming folklore.
* `statsmodels` → new `requirements-dev.txt`, as R-EST-9's **test-side
  oracle**. Adding it to the production list would have widened the very gap
  this act names.
* `pytest` → `requirements-dev.txt`, previously undeclared.

**THE PROPOSED CONVENTION, for ruling:**

    requirements.txt      — imported by adaptive_apex/ at runtime.
    requirements-dev.txt  — imported only by tests/, scripts/ or tooling.

**Recorded, not fixed:** `matplotlib` belongs in `requirements.txt` by that
rule and is not added here — correcting a pre-existing declaration gap is a
separate decision from declaring this turn's, and it is not taken
unilaterally.

---

### THE STALENESS GUARD

Ninth firing, on `runtime/regime_filter.py`. Re-read performed; **nothing
became scoreable**. RG2-4's blocker is unchanged — *"the fit is not
connected"*, narrowed last turn — though it is worth recording that **the
prefix property RG2-4 exists to test is now implemented and pinned at the
routine level**, which is a strictly smaller remaining gap than before.
Fingerprint updated after the re-read, not instead of it.

### SUITE

**1834 → 1863 passed; 2 → 5 skipped; 1836 → 1868 collected. Zero red.**

* **+29 tests**: 12 features, 16 filter, 4 fit (net of one absorbed).
* The three added skips are honest ones: two hmmlearn-gated (never executed),
  one statsmodels-gated in the production env. **Under the scratch env with
  statsmodels present, both oracle tests RUN AND PASS.**
* Byte-pins absolute; `test_scenario_oracle_fidelity.py` 30 passed, unedited.
* No gate criterion moved. No vault file edited.

### WHAT THIS ENTRY DOES NOT DO

- Does not fit. Act 3 is blocked and no substitute was used.
- Does not report a conjunct table or a sanity read for a fit that did not run.
- Does not set the persistence floor for the two-state fallback — held
  deliberately, and it now waits on an environment as well as a result.
- Does not wire SVC-024, touch the freshness rule, build the synthetic
  harness, or grade any RG scenario.
- Does not add `matplotlib` to `requirements.txt`.

**WHAT UNBLOCKS ACT 3**, so the next turn does not rediscover it: a Python
≤3.13 interpreter on this machine, or MSVC C++ Build Tools installed, or a
ruling admitting a different library. The first is the cheapest.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 65: the multivariate fit — **REGIMES, NOT A
## MIXTURE**

Date: 2026-08-14
Baseline: **1863 passed / 5 skipped / 1868 collected.**

**The re-specification worked.** Persistence went from 2.8–4.1 bars to
17.8–29.9. The high-volatility state's pathology inverted. All four of
R-EST-3's conjuncts pass and three states are selected. The parameter set is
emitted.

---

### ENVIRONMENT CHECK (first, as instructed)

    python     : 3.13.15
    hmmlearn   : 0.3.3  -- IMPORTS OK
    statsmodels: 0.14.6
    numpy      : 2.5.2 | sklearn 1.9.0
    GaussianHMM importable: True

The blocker is cleared. Python 3.13 was present on the machine and the
`cp313` wheel installed without a compiler, exactly as stated. The 3.14
production environment is unchanged and still has neither library — which is
why the repo modules import both lazily.

---

# ACT 1 — THE FIT

Trusted prefix (1237 of 1238 bars) → feature vector → **n = 1177**.

| | k=2 | k=3 |
|---|---|---|
| converged | True | True |
| llf | 4468.2748 | **4958.0080** |
| free params | 21 | 35 |
| AIC | −8894.550 | **−9846.016** |
| BIC | −8788.064 | **−9668.541** |
| HQIC | −8854.399 | **−9779.099** |
| diag(P) | 0.975 / 0.982 | 0.944 / 0.967 / 0.957 |
| durations (bars) | 40.1 / 55.1 | 17.8 / 29.9 / 23.1 |
| smoothed mass | 0.440 / 0.560 | 0.308 / 0.329 / 0.363 |

**Convergence history.** Both converged. k=2 reached its tolerance in 25 EM
iterations, k=3 in 72; the last five log-likelihoods of each run rise
monotonically by <0.02, which is the tolerance floor rather than a plateau of
concern. hmmlearn emitted "Model is not converging" warnings on individual
restarts whose delta went *negative* — recorded, not suppressed, and those
restarts simply lost the best-of-N comparison.

**FREE-PARAMETER CONVENTION, stated.** My own last-turn finding was that
`gaussian_hmm_free_parameters` gives **7** for k=2,d=1 where statsmodels
reports **6**, because statsmodels does not count the initial distribution as
free. **For the multivariate case I count it** — (k−1) + k(k−1) + kd +
kd(d+1)/2 — giving 21 and 35. The reason: hmmlearn *fits* `startprob_` by EM,
so it is an estimated quantity here in a way it is not in statsmodels'
formulation. The convention matters only for AIC/BIC/HQIC comparability
BETWEEN the two specifications, and since both use the same convention the
comparison is internally consistent.

### **MULTI-SEED STABILITY — AND IT IS NOT STABLE**

Five seeds, as last turn:

| seed | k=2 llf | k=3 llf | k=3 diagonals |
|---|---|---|---|
| 20260814 | 4466.88 | 4858.12 | 0.911 / 0.959 / 0.962 |
| 1 | 4468.25 | **4494.04** | **0.002 / 0.288 / 0.981** ← degenerate |
| 42 | 4493.25 | **4472.25** | **0.000 / 0.000 / 0.976** ← degenerate |
| 777 | 4468.29 | 4764.46 | 0.951 / 0.954 / 0.971 |
| 2026 | 4468.23 | 4762.04 | 0.951 / 0.952 / 0.971 |

**Two of five seeds collapse to a degenerate solution** with near-zero
diagonals — a state the chain leaves immediately. Last turn's univariate fit
gave an *identical* log-likelihood at every seed; this one does not, and the
difference is a real property of the richer likelihood surface, not a
regression.

**So best-of-N restarts were implemented** — the analogue of statsmodels'
`search_reps`, which R-EST-3's companion ruling already endorses, applied
where hmmlearn provides no equivalent. Over 30 restarts:

* k=3 log-likelihood ranged **4493.78 … 4958.01** — a 464-point spread.
* **Only 4 of 30 restarts reached the best optimum.** A single fit misses it
  ~87% of the time; 30 restarts miss it ~1.3%.
* k=2 ranged 4464.54 … 4468.27 — far tamer, but it shares the loop, because a
  specification's multi-modality is not knowable before fitting it.

**The recorded seed did not find the best optimum.** Base seed 20260814 gave
llf 4858.12; the winning restart was seed **20260821** at 4958.01 — 100 log
points better. Both numbers are recorded, and the fit is reproducible from the
base seed *and the restart count together*.

---

# ACT 2 — R-EST-3's FOUR CONJUNCTS: **ALL PASS → THREE STATES**

| # | conjunct | value | verdict |
|---|---|---|---|
| 1 | all three criteria favour three | AIC −9846.0 < −8894.5; BIC −9668.5 < −8788.1; HQIC −9779.1 < −8854.4 | **PASS** |
| 2 | occupancy ≥ 1% (smoothed mass) | min **0.3080** — 30× the threshold | **PASS** |
| 3 | persistence ≥ 0.80 | min diagonal **0.9438** (17.8 bars) | **PASS** |
| 4 | separation, sd ratio ≥ 1.5 | **1.8226** | **PASS** |

Contrast the univariate fit, where 1 and 3 failed. **The BIC disagreement is
gone**: BIC now prefers three states by 880 points.

**Under the PROPOSED thresholds the verdict is three; under ANY plausible
alternative it is still three.** Conjunct 3 clears 0.80 by 0.14 and would
clear 0.90; conjunct 4 clears 1.5 by 0.32 and would clear 1.75. The
new specification's numbers do not argue for different figures — they clear
the proposed ones comfortably, where the old fit failed them badly. Both
remain **PROPOSED and unratified.**

### MIN_SD_RATIO UNDER MULTIVARIATE EMISSIONS — RESTATED

The threshold was defined on the conditional standard deviation of a
*univariate return*. With a feature vector there are three candidate analogues
and they are not equivalent:

1. **the return feature's own sd** — what is gated, ratio **1.8226**;
2. **the generalised standard deviation**, det(Σ)^(1/2d) — the natural
   multivariate analogue, since it reduces to the sd when d=1. Ratio
   **1.8069**;
3. **Mahalanobis separation between state means** — measures separation of
   *locations* rather than *scales*. Measured: s0–s1 2.766, s0–s2 1.772,
   s1–s2 3.808.

**THE THRESHOLD DOES NOT TRANSFER AUTOMATICALLY, AND IS NOT MADE TO.** 1.5 was
justified by position size scaling as 1/volatility — a claim about the
*return's* volatility, not about a three-dimensional volume. So the gate stays
on (1), where the basis holds, and (2) and (3) are **reported, not gated**, so
a future ruling has the figures without this build asserting a threshold
nothing supports. That the two agree here (1.807 vs 1.823) is reassuring and
is not evidence they always would.

**Per-feature separation, which is where the structure actually lives:**

    log_return      sd-ratio 1.823   means -0.0006 / -0.0020 / +0.0051
    log_realized_vol sd-ratio 1.105  means -4.066 / -3.593 / -3.816
    drawdown        sd-ratio 3.924   means -0.081 / -0.175 / -0.016

**Volatility separates by LEVEL (means), not by spread** — sd-ratio 1.105 but
implied annualised volatilities of 32.7% / 52.6% / 42.1%. Drawdown separates
most sharply. That is what a regime process should look like and it is not
what the univariate fit produced.

---

# ACT 3 — THE SANITY READ

**Do the states persist? YES, decisively.** Diagonals 0.9438 / 0.9665 /
0.9567 → expected durations **17.8, 29.9 and 23.1 bars**. The univariate fit
gave 2.0–4.1. A three-to-four-week regime is something a daily strategy can
act on; a three-day one is not.

**Do they separate cleanly, and on what?** Cleanly, and **across all three
features rather than only volatility** — which is the substantive difference
from last turn. Volatility separates by level (32.7 / 52.6 / 42.1% annualised),
drawdown separates most sharply (−8.1% / −17.5% / −1.6%), and the return means
separate by sign (−0.06% / −0.20% / +0.51% per day).

**Does the high-volatility state still carry the higher mean? NO — IT IS
INVERTED.** The highest-volatility state (s1, 52.6%) now carries the **worst
return** (−0.197%/day) **and** the **deepest drawdown** (−17.5%). Last turn's
sharpest warning sign is gone, and a test asserts both facts so it cannot
return unnoticed.

**Do the states have an economic reading? YES, without straining:**

* **s0 — CHOP.** 32.7% vol, −0.06%/day, −8.1% drawdown, 17.8 bars. Quiet
  consolidation: lowest volatility, flat returns, mid-cycle.
* **s1 — STRESS.** 52.6% vol, −0.20%/day, −17.5% drawdown, 29.9 bars. Highest
  volatility, worst return, deepest drawdown, and the *longest* expected
  duration — bear markets grind.
* **s2 — BULL.** 42.1% vol, +0.51%/day, −1.6% drawdown, 23.1 bars. Elevated
  volatility with strong positive returns near the highs.

**One honest wrinkle, not smoothed over:** volatility is not monotone in
return — s2 (bull) has the *second-highest* volatility. That is not an
artifact; **crypto bull markets are volatile**, and upside volatility is a
well-documented feature of the asset class. The diagnostic that matters is
that the *worst* volatility state has the *worst* return, and it does. The
drawdown feature orders the three cleanly and unambiguously.

### **THE VERDICT: REGIMES.**

Not a better-dressed mixture. Three independent things say so and they are not
restatements of each other: **persistence** (17.8–29.9 bars, a 6× improvement,
and a mixture has no reason to be sticky); **the inverted volatility–return
relationship** (a mixture absorbing fat tails puts the fat tail wherever the
big moves are, regardless of sign — this fit does not); and **a coherent
economic reading** across three features where the univariate fit could only
name "quiet" and "violent".

**R-EST-7 was right, and the diagnosis was exact.** The cause was the
observable. The same data, the same family of model, the same library
discipline — and a different answer, because the model was finally shown the
structure it was being asked to find.

---

# ACT 4 — EMITTED

Both the diagnostic and the sanity read support it, which is the stated
condition. `regime_markov_switching@btc-usd-1d-mv-20260814`, full envelope:
both R-PS-1 times, `effective_from_decided_by` with basis, the per-conjunct
diagnostic, `window_depth_bars` 1177, `rng_seed` 20260814 (base) with the
winning restart recorded separately, and **five stated gaps**.

**The univariate set is SUPERSEDED, not deleted.** Its `effective_to` closes
at 2026-08-14T12:00Z where the new one's `effective_from` opens — abutting,
no gap, no overlap, `CostRegistry` retaining Kraken v1 as the model. A call
dated that morning still resolves to the set that would have informed it; a
call dated after resolves to the new one. Tested in both directions.

**The five stated gaps**, each qualifying every call these parameters produce:
the ~1.1-effective-instruments gap; the **multi-modal likelihood surface**
(reproducible from base seed *and* restart count, not robust to an arbitrary
seed); single instrument / venue / resolution with **no holdout**; **Gaussian
emissions on a bounded feature** (drawdown lives in (−1,0] and cannot be
Gaussian — a working approximation, not a claim about the density); and the
diagnostic measuring **smoothed** mass where the runtime filter emits
**filtered**.

**The held ruling now has its evidence.** R-EST-3 sets no persistence floor
for the two-state fallback. A properly-specified two-state fit gives diagonals
**0.975 / 0.982** — clearing the proposed 0.80 easily, where the univariate
fallback failed it at 0.75 / 0.64. The floor question can now be ruled against
a well-specified result rather than a badly-configured one.

---

### "A SKIP IS NOT A PASS" — PROVED ON MY OWN TEST

`test_the_multivariate_fit_runs_when_the_library_is_present` was written last
turn while hmmlearn could not be installed. **On its first execution it
failed**: it unpacked two values from `fit_multivariate`, which returns three.
The defect was invisible for exactly as long as the test could not run — which
is the argument I made last turn, demonstrated against me. It is now a real
reproduction test: it re-derives the recorded three-state fit from the raw
file, and asserts the winning seed, the log-likelihood and the diagonals.

### SUITE

**1863 → 1869 passed; 5 skipped; 1868 → 1874 collected. Zero red.**

* **+6 tests** in `test_regime_fit.py`; two existing tests updated for the
  supersession (which they correctly caught).
* **Previously-skipped tests that now execute** — under the 3.13 environment,
  all four: both statsmodels oracle tests, the univariate reproduction, and
  the multivariate fit. **In 3.13: 55 passed, 2 skipped** (the two refusal
  paths, correctly unreachable when the libraries are present).
* The 5 skips in the 3.14 production environment are the mirror image: 4
  library-gated, 1 pre-existing (`MERIDIAN_REFERENCE_PATH`).
* Byte-pins absolute; `test_scenario_oracle_fidelity.py` 30 passed, unedited.
* No gate criterion moved. No vault file edited.

### WHAT THIS ENTRY DOES NOT DO

- Does not ratify MIN_DIAGONAL or MIN_SD_RATIO; both stay PROPOSED.
- Does not set the two-state fallback's persistence floor; the evidence is
  now recorded and the ruling is still yours.
- Does not wire SVC-024, touch the freshness rule, build the synthetic
  harness, or grade any RG scenario.
- Does not claim predictive skill. No holdout was taken; this is in-sample
  description, and a persistent in-sample description is still in-sample.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 66: the RG scenarios scored, and the synthetic
## ground-truth harness

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-EST-10, R-EST-11, R-EST-12, R-EST-13.

Baseline: **1869 passed / 5 skipped / 1874 collected.**

---

### THE FOUR RULINGS, CARRIED — THE FIT TURN DID NOT

R2 check at the start of this turn: `grep -c` returned **0 for all four**, and
the register held only five entries. R-GOV-1's check fired on all four the
moment they were registered, and stayed red until this entry was written —
which is the mechanism working exactly as designed.

**R-EST-10:** *"MIN_DIAGONAL = 0.80 is ratified as R-EST-3's conjunct-3
threshold, empirically anchored below every published financial value."*
Basis: proposed a priori from expected duration 1/(1−p) = 5 bars; ratified
because the multivariate fit's diagonals (0.944/0.967/0.957) clear it with
margin while the univariate fit's (0.752/0.642) failed it decisively — **the
threshold discriminated exactly where it was meant to.**

**R-EST-11:** *"MIN_SD_RATIO = 1.5, measured on the return-feature conditional
standard deviation, is ratified as R-EST-3's conjunct-4 threshold, and is
recorded as the WEAKEST-EVIDENCED conjunct."* Basis: a priori, from position
size scaling as 1/volatility. Weakest because **no measurement supports the
figure** — unlike MIN_DIAGONAL, which the two fits discriminated between.

**R-EST-12:** *"The two-state fallback must clear the same bars before LIVE
USE, not before fitting. Parameter sets emitted meanwhile carry a
research-only marking which the live path must refuse."* Basis: gating the FIT
would suppress evidence; gating LIVE USE withholds reliance.

**R-EST-13:** *"Best-of-N random restarts are required for the multivariate
fit. The seed and the restart count are both recorded, and the likelihood
spread is carried as a stated gap. N itself is DEFERRED."*

---

# ACT 1 — THE RG SCENARIOS, SCORED

### **THE PREMISE THAT WAS WRONG, AND IT REFRAMED THE ACT**

The instruction says four RG scenarios were *"scoreable-now (5a category)"*.
**They were not scoreable: not one of the eight had a builder.** The ceremony
registered questions and deliberately deferred construction —
*"registration precedes construction"* — and the decline table says so
plainly for each: *"a builder for RG1-1"*, *"a builder for RG1-2"*, and so on.

So Act 1 was not a re-assessment against new capability. **It was the deferred
half of the ceremony**: writing six builders, then scoring.

### THE TABLE

| scenario | before | now | what moved it |
|---|---|---|---|
| RG1-1 anti-thrash | registered, no builder | **PASS** | builder written; `regime_events.detect` already existed |
| RG1-2 support cap | registered, no builder | **PASS** | builder written; `RegimeCall` already enforced |
| RG1-3 supersession | builder-blocked (narrowed a. 62) | **PASS** | builder written; the call store had already supplied supersession + order |
| RG1-4 routable reason | registered, no builder | **PASS** | builder written; `contracts/regime` already enforced |
| RG2-1 persistence | blocked: missing event field | **STILL BLOCKED** | **unchanged, and the estimator did not touch it** |
| RG2-2 thin data | blocked: estimator | **STILL BLOCKED — blocker MOVED** | fit exists; **the SEAM still uses `PlaceholderEstimator`**, so a pass would still score the placeholder. Blocker is now WIRING. |
| RG2-3 transition fires | blocked: estimator | **PASS** | **the fit unblocked it** — a detector that moves the distribution for reasons now exists |
| RG2-4 prefix property | blocked: estimator | **PASS** | **the fit unblocked it** — there is now a prefix to have |

**Six of eight scored, all six PASS.**

### **RG2-4 IS SCOREABLE, AND THAT IS A CHANGE WORTH ITS OWN LINE**

The instruction expected it to remain blocked pending the JSONL extension to
`AlignedSeriesReplay` over the real matched pair. **It does not need that.**
The prefix property is a property of the FILTER, and the filter runs on the
daily series alone: the builder filters a 100-bar prefix and the full 200-bar
series and compares the overlapping calls. They are identical to 12 decimal
places. The aligned matched pair would be a *second*, richer instance of the
same question — not a prerequisite for the first.

**The single most important anti-lookahead check per the external basis now
passes against real data.**

### THE ORACLES BITE — VERIFIED, NOT ASSUMED

Perturbation tests for each newly-scoreable scenario: RG2-4 with one call
altered → FAIL class 1, *"reading the future"*; RG2-3 with the events removed
→ FAIL; RG1-2 with an unnormalised distribution → FAIL.

### **A SCORING TRAP I FELL INTO AND CAUGHT**

`OracleResult.ok` is a **static constructor, not a property**. Reading
`result.ok` on an instance returns a bound method — **always truthy**. My first
scoring run therefore reported **six PASSes that meant nothing**, and the
non-vacuity checks appeared to show every oracle was vacuous. Both readings
were artefacts of the same mistake.

The field is `passed`. Re-scored, the six genuinely pass and the oracles
genuinely bite. `test_the_result_field_is_passed_and_ok_is_a_constructor` pins
the trap so nobody re-enters it.

### **A GAP FOUND BY TRYING TO BUILD: THE FIT HAS NO STATE NAMES**

`RegimeCall` refuses a state outside §21's closed six. **The fit produces
state INDICES, and nothing in the estate maps one to the other** — no R-EST
ruling, no R-VOC ruling. A scenario cannot be built until the mapping exists.

**PROPOSED, unratified**, from the fitted parameters alone:

* s0 (32.7% vol, −0.06%/day, −8.1% dd) → **LOW_VOLATILITY_RANGE** — lowest
  volatility, flat return: a range, not a trend either way.
* s1 (52.6% vol, −0.20%/day, −17.5% dd) → **HIGH_VOLATILITY_DISLOCATION**.
  RISK_OFF_TREND was the alternative and is **rejected**: the state's defining
  feature is its VOLATILITY (1.6× the calmest) rather than the direction of a
  −0.20%/day drift.
* s2 (42.1% vol, +0.51%/day, −1.6% dd) → **RISK_ON_TREND** — the sign of the
  drift separates it; elevated volatility does not make it a dislocation.

**How far the unratified mapping reaches, stated:** it is load-bearing for
**RG1-3 only** — the sole builder constructing a `RegimeCall`. RG1-1, RG1-2,
RG2-3 and RG2-4 read distributions as dicts and would score identically under
any labelling.

### ACT 1 SUITE

**1869 → 1892 passed. +23**, all in `tests/test_family_regime_scoring.py`.

---

# ACT 2 — THE SYNTHETIC GROUND-TRUTH HARNESS

`tests/synthetic_regime_harness.py` — not a `test_` module, so pytest does not
collect it; it is a library the test file drives.

### THE GENERATOR IS HAND-ROLLED, AND THE SUBSTANTIVE REASON IS THE SECOND ONE

Practically, hmmlearn does not install on 3.14. **Substantively, a
same-library generator asks only whether this wiring can recover a
Gaussian-HMM process that this wiring generated** — it tests filtering,
labels, seeds and the round-trip, and nothing about model adequacy, because
generator and estimator share every assumption.

**And it plants what hmmlearn's sampler cannot.** HMM sojourn times are
geometric by construction; `duration="fixed"` plants runs of exactly 25 bars —
a law the model **cannot represent**. A test verifies every completed run is
exactly 25, which a geometric law could not produce, and a second verifies the
geometric control does *not* produce fixed runs (without it the comparison
would be empty).

### **THE HARNESS'S FIRST RUN WAS A PERFECT SCORE, AND THAT WAS A DEFECT**

Brier **0.00000**, argmax 1.0000, every call in the top conviction bucket, at
both duration laws. **A harness that always scores perfectly cannot detect a
broken filter** — so a perfect score is a finding about the harness, not a
result about the detector.

The cause: `MIN_PLANT_SEPARATION` is a LOWER bound on the sd-ratio, for label
matching. Mean OVERLAP is a different quantity and needed an UPPER bound. The
initial plant sat ~8σ apart, making the task trivial.

**`HARD_SEPARATION_SIGMA = 1.5` was added.** R1 — chosen a priori as the point
where adjacent states overlap substantially, so the filter must use the
transition structure rather than reading each observation off alone. The 8σ
plant is **kept as the verification case**: at that separation a correct
filter must score near zero, so a poor score there is unambiguous evidence of
a defect rather than of a hard problem.

### THE RUN

| plant | Brier | log-loss | argmax |
|---|---|---|---|
| fixed, 8.0σ (verification) | 0.00000 | 0.00001 | 1.0000 |
| geometric, 8.0σ | 0.00000 | 0.00000 | 1.0000 |
| **fixed, 1.5σ** | **0.12407** | **0.22828** | 0.9225 |
| **geometric, 1.5σ** | **0.11541** | **0.22000** | 0.9275 |

**Negative controls at 1.5σ — without these the harness is unfalsified:**

| model | Brier | vs correct |
|---|---|---|
| correct | 0.12407 | — |
| means swapped | **1.08915** | **8.8× worse** |
| transition matrix flattened | **0.37982** | **3.1× worse** |

**The harness discriminates.**

### THE SCORING RULE

**Brier as headline, log-loss beside it, argmax reported only for contrast.**
Argmax scores 0.34/0.33/0.33 identically to 0.99/0.005/0.005 — *precisely the
dressing-up-noise case this harness exists to detect* — and a test proves both
proper rules separate them where argmax cannot. Brier is the headline because
it is **bounded in [0,2]**, so one catastrophic call cannot dominate an
average and scores compare across runs of different length. Log-loss is
carried because it punishes confident errors far more sharply, and their
disagreeing is itself informative. Its floor is 1e-15 — a log-loss returning
infinity is unusable for comparison and would hide whether the rest of the run
was good.

### CONVICTION: CALIBRATION BY BUCKET, REPORTED NOT GATED

| conviction | n | accuracy | mean conviction |
|---|---|---|---|
| [0.40, 0.60) | 67 | 0.6418 | 0.5343 |
| [0.60, 0.80) | 130 | 0.7231 | 0.7145 |
| [0.80, 0.95) | 248 | 0.9315 | 0.8939 |
| [0.95, 1.00) | 754 | 0.9801 | 0.9848 |

*(fixed durations, 1.5σ)* **Monotone**, and mean conviction tracks accuracy
closely — the detector is well calibrated on planted data.

**Not scored separately, deliberately**: a second scalar double-counts what a
proper rule already captures. The bucket check answers the different question
— *are higher-conviction calls actually more often right* — and distinguishes
**right-but-never-confident** from **confident-and-wrong**, which no single
number does. A test constructs both shapes and shows the buckets separate
them. **Reported, not gated**: gating needs a threshold, and that would be a
new R1 figure nothing here supplies.

### BOTH ERROR DIRECTIONS, SEPARATE AND UNCOMBINED

| | fixed 1.5σ | geometric 1.5σ |
|---|---|---|
| volatile-as-calm *(costlier)* | 16/400 = **0.0400** | 21/546 = **0.0385** |
| calm-as-volatile | 25/800 = **0.0312** | 31/654 = **0.0474** |

The cited asymmetry (arXiv:2104.03667 — classifying a volatile regime as calm
is costlier, because the investor fails to hedge tail risk and the loss side
of the volatility–return relationship is more convex) gives **direction and
reason, not an exchange rate**. Weighting would need a cost ratio the source
does not supply, so both are reported and a reader applies their own. A test
asserts **no combined figure exists** to be mistaken for a verdict.

### THE MORE INFORMATIVE QUESTION, ANSWERED

Does the detector recover regimes whose durations it does not assume?
**Yes, and it degrades gracefully**: Brier 0.12407 on fixed durations against
0.11541 on geometric — about **7.5% worse**. The penalty for violating the
model's own sojourn assumption is small. Asserted loosely in the test, because
the point is the shape of the result rather than the third decimal.

### THE THREE BREACHES, GUARDED

1. **Generator importable from production** — guarded by living in `tests/`,
   and a test scans every file under `adaptive_apex/` for any reference.
   `decline_staleness.WATCHED` covers this shape by construction.
2. **Planted parameter sets in the production store** — *no guard existed.*
   **Proposed convention:** `SYNTHETIC_FAMILY =
   "SYNTHETIC_HARNESS_DO_NOT_DEPLOY"` marks every planted set, and a test
   asserts the production store contains none.
3. **Synthetic calls in the production call store** — same shape, same remedy:
   `SYNTHETIC_CALL_PREFIX = "synthetic-harness-"`.

### THE BOUNDARY, ASSERTED NOT JUST STATED

The harness touches **neither store**, and a test proves it by source
inspection. Grading against STORED calls is for REAL calls — this harness
generates data and calls in one run, so there are no historical calls to
compare against. And the parameter store's two conjuncts assume real
timestamps that arrived in a real order; **on planted data you control both
sides, so the check passes by construction and demonstrates nothing.** A
vacuous pass recorded beside real ones is indistinguishable from a meaningful
one later.

### **WHAT THE HARNESS LICENSES — AND WHAT IT DOES NOT**

**IMPLEMENTATION VERIFICATION, NOT VALIDATION** — a rung the register
ceremony's two-item scale does not name.

**Passing licenses:** the forward filter recovers a planted chain, including
one whose duration law the model cannot express; label handling is sound; seed
discipline holds; the parameter round-trip through `FittedHMM` is lossless.

**It licenses NOTHING about real markets.** The ratified sentence is carried
verbatim in the harness's own docstring, and a test asserts it is there:

    5a SATISFIES CONCEPTUAL SOUNDNESS ONLY; A SET STOPPING THERE MUST NOT BE
    REPRESENTED AS VALIDATING THE DETECTOR.

**THE VERDICT ON THE DETECTOR:** the filter is correct — it recovers planted
states at Brier 0.124 on a deliberately hard plant, is well calibrated,
degrades gracefully on an unassumed duration law, and scores 3–9× worse when
deliberately broken. **None of that is evidence the three-state BTC fit
describes real regimes.** It is evidence the machinery computing that fit's
calls does what it claims.

### ACT 2 SUITE

**1892 → 1915 passed. +23**, all in `tests/test_synthetic_regime_harness.py`.

---

### CLOSE

**1869 → 1915 passed; 5 skipped; 1874 → 1920 collected. Zero red.**
Act 1 +23, Act 2 +23.

One existing test was corrected: `test_the_register_does_not_claim_to_be_
exhaustive` duplicated the conformance check's own assertion and so failed for
the OTHER test's reason whenever a ruling was mid-cure — which happened the
first time four rulings were registered before their entry was written.

Byte-pins absolute; `test_scenario_oracle_fidelity.py` 30 passed, unedited. No
gate criterion moved. No vault file edited.

### WHAT THIS ENTRY DOES NOT DO

- Does not wire SVC-024, touch the freshness rule, or implement R-EST-12's
  live-path refusal — all three land with the wiring work.
- Does not set N for R-EST-13.
- Does not ratify the fitted-state → §21 vocabulary mapping; it is PROPOSED,
  and how far it reaches is recorded.
- Does not build RG2-1 or RG2-2, and does not restate their old blockers: one
  needs an event field, the other needs the seam wired.
- Does not claim the BTC fit describes real regimes. The harness cannot
  license that and does not.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


## Milestone 14 — addendum 67: §21's single-asset names, and SVC-024 wired to
## record

Date: 2026-08-14
**Ratified by: Hussain, 2026-08-14** — R-VOC-4, R-WIRE-1, R-EST-14.
**R-VOC-5 registered as an open question with a mechanical trigger.**
**R-WIRE-2 is RESHAPED by this turn's finding, not ratified — see the
per-bar verdict.**

Baseline: **1915 passed / 5 skipped / 1920 collected.**
R2: all four ruling ids absent from the ledger at turn start.

---

# ACT 1 — R-VOC-4: SINGLE-ASSET BEHAVIOURAL NAMES

### THE NAMES PROPOSED, AND THEIR BASES

| fitted state | observables | name |
|---|---|---|
| s0 — 32.7% vol, −0.06%/day, −8.1% dd, 17.8 bars | lowest volatility, flat return | **LOW_VOLATILITY_RANGE** *(retained)* |
| s1 — 52.6% vol, −0.20%/day, −17.5% dd, 29.9 bars | elevated volatility, price well below its recent peak | **VOLATILE_DRAWDOWN** |
| s2 — 42.1% vol, +0.51%/day, −1.6% dd, 23.1 bars | elevated volatility, price rising and near that peak | **VOLATILE_ADVANCE** |

**Both new names are describable from returns, realised volatility and
drawdown alone.** "Drawdown" is distance below a rolling peak of ONE series;
"advance" is one price rising. Neither implies capital rotating between asset
classes, nor a cross-market arbitrage-parity violation. A test asserts no
single-asset name contains RISK_ON, RISK_OFF, DISLOCATION, LIQUIDITY,
INFLATION, COMMODITY or CRYPTO.

### **THE SHARED VOLATILITY TERM IS THE DESIGN, AND IT CARRIES THE WRINKLE**

The recorded finding is that **volatility is not monotone in return** — the
rising state is the SECOND-most volatile of three. A
`HIGH_VOLATILITY_*` / `LOW_VOLATILITY_*` pairing would therefore have asserted
an ordering the data contradicts, and would have been false of s2 specifically.

So the two new names **share their volatility term** and are separated by
**DIRECTION**. A test asserts neither carries a HIGH/LOW qualifier that would
rank them. The naming encodes the wrinkle instead of tripping over it.

### THE CROSS-ASSET NAMES ARE RETAINED, NOT RETIRED — AND THE DIFFERENCE MATTERS

R-VOC-1 retired `CRYPTO_RISK_ON`/`CRYPTO_RISK_OFF` because they were **wrong**:
they named an asset class the instrument record already carried. R-VOC-4
retires nothing. `RISK_ON_TREND`, `RISK_OFF_TREND`,
`HIGH_VOLATILITY_DISLOCATION`, `LIQUIDITY_STRESS` and
`COMMODITY_OR_INFLATION_SHOCK` are **right for a model that can see what they
describe** and become emittable when one exists.

`SUPPORT_STATES` returns to **eight**, and **that is a coincidence, not a
reversal** — recorded in the code because the count alone would read as an
undoing of R-VOC-1.

### LANDED IN §21, WITH THE DISTINCTION IN THE CLAUSE

The amendment sits at **§21 line 36**, immediately after the enumeration it
extends (which moves nothing) and before the uncertainty closed set. **The
single-asset/cross-asset division is stated in the clause itself**, with its
ground — the RORO index built from multiple asset classes, the 32-market
regime index, "dislocation" as a cross-market parity violation — so a reader
of §21 alone can see why the division exists.

### THE ADDITION MECHANISM WORKED WITHOUT BEING TOUCHED

R-VOC-2's partition is `PINNED == (LIVE | RETIRED) − ADDED`. `AddedState` was
built when `ADDED_STATES` was empty, *"so the first lawful amendment would not
have to soften the check to land"*. **This is that amendment, and the check
was not edited.** Both names carry their §51 amendment and evidence of
persistence — 0.9665 and 0.9567 diagonals against R-EST-10's 0.80 floor.

A test now asserts the added register is **load-bearing**: without subtracting
it the partition would fail.

### THE PROPOSED MAPPING FROM LAST TURN IS RETIRED

Addendum 66 proposed LOW_VOLATILITY_RANGE / HIGH_VOLATILITY_DISLOCATION /
RISK_ON_TREND, **because no single-asset names existed to use**. Two of the
three claimed what the estimator cannot see. They are replaced.

### **R-VOC-5 — THE MULTI-INSTRUMENT TRIGGER, AND A NEW STATUS IT NEEDED**

**`PENDING_RECORD` could not express this, and using it would have been wrong
in both directions.** That status means *"ratified, ledger entry owed"*, so
its both-ways check fires the moment the entry is written — and a question
nobody has answered is not a ruling awaiting transcription. The distinction is
between a **DEBT** (record what was decided) and a **TRIGGER** (decide when
the condition arrives).

**`PENDING_TRIGGER` is added**, requiring a `trigger_condition` and
deliberately excluded from `BINDING` — an open question must not read as a
decision. R-VOC-5's condition: *any registered parameter set whose fit input
span covers more than one instrument*, checked mechanically against the
parameter store. While false, it passes; when true, it **fails**, and that
failure is the re-ratification. A second test proves the trigger bites by
constructing a two-instrument set without registering it.

### ACT 1 SUITE

**1915 → 1923 passed. +8**, and four existing tests updated for the widened
vocabulary — the update was the count and the partition arithmetic, not any
weakening.

---

# ACT 2 — R-WIRE-1 STAGE ONE: RECORD ONLY

`runtime/regime_recorder.py`, wired as an optional collaborator.

### THE COLLABORATOR PATTERN, FOLLOWED EXACTLY

Optional on `__init__` defaulting `None`; guarded by
`if self.regime_recorder is not None:`; contributes fields to
`PipelineResult`; no restructuring. Tests assert the default, the guard, and
that a pipeline without one records nothing.

### **NOTHING CONSUMES IT — AND THAT IS A CHECKED FACT**

`test_no_verdict_moves_when_the_recorder_is_attached` runs the same event
through a pipeline with and without a recorder and asserts the status, stage,
decision, intent and economics are **identical** while the regime fields
populate. A structural test additionally asserts no regime field is READ
between the recorder and the return.

**No gate criterion moved, and stage one is built so none can.**

### THE TWO THINGS THE SEAM NEEDED

**1. THE WINDOW — accumulated in the RECORDER, not the pipeline.** Precedent
allowed either: the pipeline already holds per-symbol state. But the window is
the ESTIMATOR'S input and its depth is a property of the fitted model
(R-EST-5 fixes it to the model version and makes changing it a refit). In the
pipeline it would split one fact across two owners — the parameter set saying
1236 bars while the pipeline decided how many it kept.

`WINDOW_BARS = 120`. R1 — twice `regime_features`' 60-bar warm-up. The filter
itself is Markov and needs only the previous posterior; the window exists to
warm the FEATURES.

**2. `detect()`'s PRIOR — held in the recorder, and it is the ONLY new state.**
Nothing else could hold it: the call store is append-only and **write-only
from the estimator's side** (R-PS-3), so it cannot be read back. One previous
call per symbol, replaced on each successful assessment. A test asserts the
recorder's entire private state is `{_windows, _previous}` — nothing else
persists.

### THE SEAM NOW POINTS AT THE FIT — RG2-2 MOVES

`FittedEstimator` replaces `PlaceholderEstimator`, matching
`estimate(window, *, computed_at) -> (distribution, reason)` exactly.

**A contract detail worth recording**: the seam's window is **market EVENTS**,
not feature vectors — R-EST-1 fixed that, and
`_verify_observation_side_filtered` depends on it, reading each element's `ts`
to refuse a bar postdating the moment described. So features ride on the
events under `regime_features`. An event without them is **skipped, not
defaulted**: a zero-filled feature vector is an observation nobody made.

**RG2-2 STATUS: BLOCKED → SCOREABLE.** The placeholder emitted
INSUFFICIENT_HISTORY by construction on every call; the fitted estimator emits
it only when the window genuinely is too thin, verified in both directions.
The scenario's builder is not written here — that is the next coverage act —
but the blocker named in the decline table is gone.

### R-EST-14 — ELIGIBILITY DERIVED, AND THE REFUSAL HAS NO HOME YET

`live_eligible(parameter_set)` computes from
`StateCountDiagnostic.all_criteria_passed`. **Nothing is stored**, and a test
asserts no stored flag exists to disagree with the derivation — a second copy
would drift, which is R-002's shape at the governance layer.

**Recorded consequence:** `default_store()` still registers the univariate set
(diagonals 0.752/0.642) and derived eligibility marks it **research-only with
no edit to the set**. That matters because parameter sets are superseded, not
edited — a stored flag would have required rewriting a frozen record.

**The refusal is NOT built.** R-EST-14 puts it at the DECISION BOUNDARY, and
**stage one has no decision boundary**. It belongs in the kernel's permission
step when stage two lands; building it anywhere else now would put a live-path
guard where no live path exists.

### DETERMINISM — **EXECUTED, NOT DERIVED**

The scoping pass inferred determinism from 5.55e-16 oracle agreement, which
implies it without being the same thing. Run twice over 300 real feature
vectors:

    calls per run  : 299 / 299
    BIT-IDENTICAL  : True
    sha256 run 1   : 5c66c911fd1d9a00b7bdda232db30995…
    sha256 run 2   : 5c66c911fd1d9a00b7bdda232db30995…
    max |diff|     : 0.000e+00   (exactly zero, not merely close)

Also verified: no wall-clock token on the regime path, and every
`SUPPORT_STATES` iteration goes through `sorted()`.

---

## **THE PER-BAR VERDICT — R-WIRE-2 IS RESHAPED, NOT RATIFIED**

R-WIRE-2 (proposed) holds that a regime call is current until its successor
exists, with **no staleness threshold** — a rule that holds only if the
pipeline produces a call per bar.

### **IT CANNOT. THERE ARE SEVENTEEN GUARDS BEFORE THE RECORDER, AND TEN OF
### THEM RETURN EARLY.**

Every path that returns a `PipelineResult` **before** the recorder runs, and
therefore produces **no call for that bar**:

**DATA-AVAILABILITY conditions** — the existing posture applies, and
`data_integrity` already judges gaps against observed spacing:

1. `not integrity.ok` — a gap, a stale feed, a malformed field.
2. `not self.source_health.may_trade(symbol)` — a failed or degraded fetch.
3. `self.ambiguity.blocking` — unresolved multi-source disagreement.

**GOVERNANCE AND STATE refusals** — the pipeline deliberately declines:

4. `config_halt` — configuration superseded mid-run.
5. `not components.may_decide` — a required component absent.
6. `self.pause_ledger.blocking` — a drawdown or operator pause.
7. `value_halt` — an unresolved candidate value.
8. `not self.tradeability.may_open(symbol)` — instrument not tradeable.
9. `not governance.permitted` — authority insufficient.
10. `not compliance.allowed` — Sharia screening refused.

### WHAT THIS MEANS FOR R-WIRE-2

**The two classes need different treatment, and collapsing them is the trap.**

For **(1)–(3)** the answer is already ruled: these are data-availability
conditions with an existing posture, and *"a path that cannot state a
resolution honestly gets no observation, not a default"* (§35). No call is the
CORRECT outcome, and R-WIRE-2's no-threshold rule survives — the previous call
stays current because no better information arrived.

For **(4)–(10)** it does not survive. A pause lasting thirty bars leaves the
last call "current" for thirty bars under a no-threshold rule, **and it is
genuinely stale**: the market moved, the system simply declined to decide.
Nothing about the market justified holding that call; a governance state did.

**PROPOSED RESHAPING, not a decision:** R-WIRE-2's no-threshold rule should
bind on the DATA-AVAILABILITY class only, and calls should continue to be
recorded through the governance-refusal class — which would mean **moving the
recorder earlier**, above the governance gates and below data integrity. That
is a real design change with its own consequences (it would record calls on
bars the system refused to trade), and it is **proposed for ruling rather than
taken here**, because moving the recorder is exactly the kind of change that
looks harmless and alters what "a call exists" means.

**The alternative** — leaving the recorder where it is and accepting that no
call exists on a refused bar — is defensible and simpler, but then R-WIRE-2
needs a staleness concept for the governance class, which it currently
forbids.

**Either way the current placement is stated, not accidental**, and the answer
to "can it produce a call per bar" is **no, and here are the ten paths**.

### ACT 2 SUITE

**1923 → 1940 passed. +17**, all in
`tests/test_regime_wiring_stage_one.py`.

---

### THE STALENESS GUARD

Tenth firing, on `runtime/regime_recorder.py`. Re-read performed; **RG2-2's
blocker is removed** (see above), RG2-1's is unchanged — its oracle reads
`supporting_observations`, a field no fit supplies. Fingerprint updated after
the re-read.

### CLOSE

**1915 → 1940 passed; 5 skipped; 1920 → 1945 collected. Zero red.**
Act 1 +8, Act 2 +17.

Byte-pins absolute; `test_scenario_oracle_fidelity.py` 30 passed, unedited.
**No gate criterion moved**, and stage one is designed so none could.

### WHAT THIS ENTRY DOES NOT DO

- Does not build stage two or its enumeration.
- Does not ratify R-WIRE-2; it reshapes it and proposes the split.
- Does not move the recorder above the governance gates — proposed only.
- Does not build R-EST-14's refusal; stage one has no decision boundary.
- Does not write RG2-2's builder, set the conviction-to-size figure, or touch
  RG2-1's missing event field.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 68: R-WIRE-2 RATIFIED AS RESHAPED, and the gates turn out to be interleaved

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 1940 → 1945 passed,
5 skipped, 1950 collected. Zero red.

### THE RULING, VERBATIM

> R-WIRE-2 ratified as reshaped (2026-08-14, Hussain) — the recorder sits above
> the governance gates, and the no-threshold rule binds the data-availability
> class only.

And the reason the operator gave for refusing the collapse, recorded because it
is the load-bearing part and would otherwise survive only as a design choice
nobody could interrogate:

> Recorded as the reason the collapse was refused: the two classes look alike
> at the call site and are not. Treating governance refusals as data gaps would
> have made staleness unavoidable and required the very threshold the
> literature does not supply.

Addendum 67 proposed the split and declined to take it. It is taken here.

### WHAT MOVED

The recorder was lifted out of its position just above `spread_divergence` and
re-inserted immediately after the `integrity` early-return block. **The position
is the ruling**, so it is asserted structurally by
`test_the_recorder_sits_below_every_data_gate_and_above_the_later_ones` rather
than left to a comment.

The move was **not observable when first made** — the early returns below the
recorder did not carry the regime fields, so a call produced on a refused bar
was computed and then discarded at the return. `**regime_fields,` was appended
to the governance-refusal and compliance-refusal return sites (the final return
already carried it). Three `PipelineResult` returns now follow the recorder and
all three carry the call. **A placement whose effect is not visible in the
result is a placement that did not happen**; this one nearly shipped that way.

### **THE FINDING: THE GATES ARE INTERLEAVED, AND THE SPLIT IS THEREFORE PARTIAL**

Addendum 67 listed the ten early-returning guards as two clean classes. They
are not two clean blocks. Measured against the file as it now stands:

| Line | Gate | Class | Relative to recorder |
|---|---|---|---|
| 683 | `config_halt` | GOVERNANCE | **before** |
| 739 | `not components.may_decide` | GOVERNANCE | **before** |
| 836 | `pause_ledger.blocking` | GOVERNANCE | **before** |
| 859 | `value_halt` | GOVERNANCE | **before** |
| 881 | `ambiguity.blocking` | DATA | before |
| 926 | `not source_health.may_trade` | DATA | before |
| 1006 | `not tradeability.may_open` | GOVERNANCE | **before** |
| 1031 | `not integrity.ok` | DATA | before |
| **1101** | **RECORDER** | | |
| 1141 | `not governance.permitted` | GOVERNANCE | after ✓ |
| 1184 | `not compliance.allowed` | GOVERNANCE | after ✓ |

Five governance gates sit **above** the last data-availability gate. **No single
insertion point can therefore satisfy both halves of the ruling.** A recorder
placed high enough to catch `config_halt` would sit above `integrity` and would
ingest bars the system judged untrustworthy — which is the one thing §35
forbids outright.

**The non-negotiable half was prioritised**, and the shortfall is recorded
rather than papered over: **2 of 7 governance gates now continue to a call; 5
still return without one.** Named, so no reader has to rediscover them:
`config_halt`, `components.may_decide`, the pause ledger, `value_halt`,
`tradeability`.

This is written into `process_market_event` at the insertion site — under the
heading **"FIVE GOVERNANCE GATES STILL PRECEDE THIS POINT and the shortfall is
recorded rather than papered over"** — and pinned by
`test_the_five_earlier_governance_gates_are_recorded_as_a_shortfall`, which
fails if the comment is deleted or the gates are reordered around it.

**Full separation requires reordering the pipeline**, which is a restructuring
with its own consequences and its own ruling. It is **not** taken here.

Note what this leaves standing: the operator's stated concern — a thirty-bar
pause holding a thirty-bar-old call — is the **pause ledger**, at L836, which is
one of the five. **The reshaping does not yet reach the case that motivated it.**
Stated plainly rather than left for a later reader to notice.

### VERIFIED BEHAVIOURALLY, NOT ONLY STRUCTURALLY

Run against the deployed multivariate fit on real BTC daily bars:

```
  normal bar                      : status=PROCESSED stage=COMPLETE   call=VOLATILE_DRAWDOWN
  COMPLIANCE refusal (leverage)   : status=SKIPPED   stage=COMPLIANCE call=VOLATILE_DRAWDOWN  ← survives
  DATA refusal (missing volume_4h): status=SKIPPED   stage=INGEST     call=None               ← correctly absent
```

Two false triggers were used before these: `sharia_approved=False` does not
refuse (the eligibility registry governs, not the spec flag), and
`close_d=None` raises in the feature engine rather than reaching the integrity
gate. **Both produced plausible-looking output**; the first would have reported
a PASS for a gate that never fired. Recorded because a verification that tests
the wrong path is worse than none.

### THE WINDOW, AND WHY IT IS THE SAME QUESTION

`test_the_window_does_not_ingest_a_bar_the_system_judged_untrustworthy` asserts
the recorder's per-symbol window is byte-identical after a data-refused bar. A
window that absorbed a refused bar would carry it into **every subsequent call**
for the length of the window — 120 bars — which makes the placement question
about state, not only about output.

### TESTS ADDED (+5, all in `tests/test_regime_wiring_stage_one.py`)

- `test_a_call_survives_a_compliance_refusal` — the ruling, behaviourally.
- `test_no_call_is_produced_when_data_does_not_permit` — the other half.
- `test_the_window_does_not_ingest_a_bar_the_system_judged_untrustworthy`
- `test_the_recorder_sits_below_every_data_gate_and_above_the_later_ones`
- `test_the_five_earlier_governance_gates_are_recorded_as_a_shortfall`

### CLOSE

**1940 → 1945 passed; 5 skipped; 1945 → 1950 collected. Zero red.** The only
delta is the five tests above.

Byte-pins absolute; `test_scenario_oracle_fidelity.py` unedited. **No gate
criterion moved** — stage one still records and nothing consumes, and
`test_no_verdict_moves_when_the_recorder_is_attached` continues to pass with the
recorder in its new position, which is the assertion that makes the move safe.

### WHAT THIS ENTRY DOES NOT DO

- Does not reorder the pipeline; five governance gates still precede the
  recorder and the case that motivated the reshaping is among them.
- Does not build stage two or its cross-domain enumeration.
- Does not build R-EST-14's refusal; stage one still has no decision boundary.
- Does not touch RG2-1's missing event field or write RG2-2's builder.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 69: the RG vacuity, its fix, and the ruling-register backfill

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 1945 → 1954 passed,
5 skipped, 1950 → 1959 collected. Zero red.

### **THE FINDING: RG1-1 PASSED HAVING COMPARED NOTHING**

Not a failure — worse, and it was caught only because the scenario entered the
gate's scored set and the sweep guard demanded a negative control.

`build_rg1_1` recorded 200 real evaluations and **zero `REGIME_STATE_CHANGED`
events.** `rg1_1_oracle`'s only loop is
`for ev in events_of("REGIME_STATE_CHANGED")`. With no events the body never
executes and the oracle returns `ok()`. **This is A6-3's defect exactly** — the
one `tests/test_m11_negative_controls.py` was written after, and whose
docstring says two instances in seventeen scenarios "is a rate, not a
coincidence." This is the third.

**It would not have been found by the bespoke path.** `test_family_regime_scoring.py`
reported RG1-1 as passing, and was right that it passed. What it could not
report is that the pass meant nothing. The guard that found it exists only on
the gate path, which is the argument for moving scenarios there.

**THE FIX (ruling part 1).** `build_rg1_1` now offers each successive pair of
real filtered calls to `regime_events.detect`, which applies EVT-013's ratified
criterion — support-set change **OR** total variation ≥ 0.10 — and returns an
event or `None`. **29 transitions fire.** The detail dict is
`RegimeStateChanged.detail()`, the detector's own; the builder decides nothing
about whether a transition fired and writes no field the oracle reads. The
oracle's loop now executes 29 times where it executed zero.

Contrast `build_rg2_3`, which computes `total_variation` itself. That is right
for RG2-3 — its oracle scores whether a move was *reported*, so the report must
be independent of the detector — and would be wrong here, where the oracle
scores the detector's own firing rule.

### **THE RULED CONTROL FOR RG1-1 CANNOT WORK, AND IS RECORDED RATHER THAN WORKED AROUND**

The ruling specified: *"drop the Apex-produced event → the oracle fails."*
Tested: dropping the events **empties the loop and the oracle passes.** That is
the vacuity itself, not a failure. A control must make the oracle fail.

Two controls that do were written instead, both mutating an Apex-produced event
to contain the violation its limb catches — this file's standing pattern:

| limb | mutation | class |
|---|---|---|
| no distributional distance recorded | `total_variation` → `None` | 3 |
| fired below threshold, no support change | tv → 0.01, `support_changed` → False | 1 |

The second is worth naming: `detect` **structurally cannot** produce it — it
returns `None` below the threshold — which is precisely why the mutation is
needed to show the limb is live rather than merely unreachable.

### RG1-4 HAD TWO DEFECTS AND THEY COMPOUNDED (ruling part 2)

Found while completing the partial. `build_rg1_4` applied its own uncertainty
test — `max(d.values()) < 0.5` — and then **SET** `regime_declared` to
MIXED_OR_UNCERTAIN by assignment.

1. **An R-OM-4 violation.** The projection is *derived and never set*. The
   contract derives it from `conviction <= 0`, which is exact ties — not a 0.5
   cut. Two rules for one quantity, disagreeing.
2. **And the branch never fired.** No call in the real filtered output has a
   maximum below 0.5, so the closed-set limb never ran.

**THE FIX.** The mixed call is now *derived*, and its source is Apex's own
estimator: `FittedEstimator.estimate` returns a flat distribution with
`INSUFFICIENT_HISTORY` on a one-bar window — an honest refusal, not a planted
value. A flat distribution has margin 0, therefore conviction 0, therefore
`declared_regime` derives MIXED_OR_UNCERTAIN **through the contract**. The
builder sets no label. Two assertions in the builder fail loudly if the
estimator stops refusing or the contract's uncertainty rule changes.

One MIXED call now exists, the closed-set limb fires, and its control (a
free-text reason, class 2) is registered.

### THE THREE-REGISTRY SEQUENCING

Moving the six required three edits, and **the order is forced**:
`_BESPOKE` → `_INJECTABLE` → lift from `_REGIME_EVIDENCE`. Reversed, removing
the block first drops the six through `classify`'s generic fall-through, raising
the unclassified backlog 60 → 66 and failing
`test_the_unclassified_backlog_only_falls` — a passing test regressed to make a
change easier. Every intermediate state was green (1945, 1945).

That there are three registries at all is the underlying condition: `build()`
dispatches on `_BESPOKE`, `classify()` gates on `_REGIME_EVIDENCE` then
`_INJECTABLE`, and six built scenarios read as unbuilt from the gate's side —
a passing test and a declined scenario describing the same code.

### TWO DEPARTURES FROM THE LETTER OF THE INSTRUCTION

1. **"Per-scenario evidence entries" in `_INJECTABLE` are comments, not
   `DeclineEvidence` objects.** A scored scenario produces no decline, and
   `test_every_decline_carries_evidence_and_every_run_carries_none` asserts RUN
   carries `evidence is None`. Attaching one would have broken that test to
   satisfy a form.
2. **The backlog pin needed no move.** It reads 60 before and after: the six
   were BLOCKED — classified — not unclassified, so leaving that table removed
   six declines without touching the count. The route is recorded beside the
   sweep history instead. `test_the_unclassified_backlog_only_falls` is green
   **and unedited.**

A third, in this turn: `family_regime_builders.py` **is** a `family_*.py` file,
which the standing constraint names as untouched. Parts 1 and 2 cannot be done
without editing it. Read as "the byte-pinned family oracle files" — the ten in
`test_scenario_oracle_fidelity.py::_PORTS`, none of which is touched, and
`family_regime.py`, the **oracle**, which is not touched either. Changing an
oracle to accommodate a build is what R3 forbids; changing a builder to drive
Apex's real machinery is the build R3 requires.

### THE C AND D NOTE CORRECTIONS

**RG2-2's note asserted unblocked and blocked in one string.** It carried
`UNBLOCKED 2026-08-14 (R-WIRE-1)` and, un-struck, `The REMAINING blocker is
WIRING: RegimeAssess still constructs PlaceholderEstimator`. Both halves were
true of different things. Rewritten to state one residual: **a builder, plus
`RegimeAssess`'s default constructor** — `regime_assess.py:236` still reads
`estimator or PlaceholderEstimator()`, so a builder written against the default
would score the placeholder, which is the original objection unchanged. The
seam and the constructor are different things.

**RG2-3 and RG2-4 carried the identical WIRING sentence and it was never true
of them** — their builders call `filtered_probabilities` directly and construct
no `RegimeAssess` at all. The sentence was copied across three entries and
fitted one. Deleted with their entries: a decline that no longer exists cannot
carry a blocker.

**RG2-1's unblocker** is now both limbs: `supporting_observations` is absent
from the transition record — the string occurs nowhere in `detect`, verified by
search, so no code path writes it — **plus** a builder. Extending the event is a
capability change and comes first.

### THE COUNT HISTORY

| | nominal | effective (÷2.2) | M11 scored | substantive |
|---|---|---|---|---|
| before | 96 | 43.64 | 56 | 56 |
| after A+B | 102 | 46.36 | 62 | 61 |
| after parts 1–2 | 102 | 46.36 | 62 | **62** |

**RG1-1's character changed, not its verdict.** It was scored and passing at 61
substantive with `substantive=False` — the accurate statement that its PASS was
evidence of nothing. Part 1 earned the flag; it is `True` at 62.

**All 102 verdicts compared field-by-field after every edit. Zero of the
pre-existing 96 moved**, at any step. Governance 1.0, sharia 1.0, determinism
1.0, class-1 breaches none, ineligible exposures none — all unmoved. Register
180/46 unchanged; E2-3/E2-4 unchanged; fidelity 30 passed and unedited.

### THE RULING-REGISTER BACKFILL (R-GOV-1, part 3)

**10 → 58 registered.** 36 inventory rulings and 12 coverage-track rulings.

**Every id was confirmed against this ledger by word-boundary search BEFORE
registration.** All 46 inventory ids were located; none needed flagging on the
location test, and none was invented.

**THE BACKFILL'S OWN FINDING, and it is the reason a field was added.**
Registering 46 rulings made clear that "VERBATIM" silently covers two different
things, and the register could not tell them apart:

* **`OPERATOR_VERBATIM` (30)** — the ledger preserves the operator's words in
  quotation marks, and those words are stored.
* **`LEDGER_FORMULATION` (28)** — the ledger records the ruling in the ledger's
  own prose. **No quotable original exists to recover.** The ruling is no less
  in force; what is absent is a quote.

Six were found with a record but no isolable original: **R-EST-3, R-EST-14,
R-CER-6, R-CER-7, R-VOC-4, R-WIRE-1.** They carry `LEDGER_FORMULATION` rather
than a manufactured quote. **This is addendum 61's defect generalised** — that
entry recorded a paraphrase under the word VERBATIM, and a build scoped against
it would have implemented one check where the ruling required two. A register
that cannot distinguish a quote from a restatement reproduces that 46 times
over, with a governance object's authority behind it.

**The R-COV ids are new handles minted by this backfill — not ids the rulings
were ratified under.** The coverage-track decisions were taken in prose and
never carried an id. Nobody should later cite R-COV-3 as though the operator
used that name. Registered here so the conformance check can find them:

R-COV-1 (G3-1..4 scoreable) · R-COV-2 (B1 acceptance, arrival-order amendment) ·
R-COV-3 (B1-4 containment) · R-COV-4 (A3 acceptance, `offer()` as input
channel) · R-COV-5 (A3-4's anti-vacuity guard) · R-COV-6 (B4 acceptance,
arrival-order amendment) · R-COV-7 (the A3/B4 pre-proposal four) ·
R-COV-8 (C6 baseline and route 2; C6-4 not registered) · R-COV-9 (160.0 bps
round-trip cost basis) · R-COV-10 (E2-4 BLOCKED) · R-COV-11 (the RG
re-adjudication, parts A–D) · R-COV-12 (this RG1-1/RG1-4 ruling).

### R-WIRE-2's SCOPE AMENDMENT

Registered as IN_FORCE in its amended form: *a regime call is current until its
successor exists, with no staleness threshold* — **reshaped 2026-08-14 so the
recorder sits above the governance gates and the no-threshold rule binds the
DATA-AVAILABILITY class only.** Satisfied as ordering permits: **2 of 7**
governance gates follow the recorder; five (`config_halt`,
`components.may_decide`, the pause ledger, `value_halt`, `tradeability`) still
precede it because they return before the last data gate. The shortfall is
named at the insertion site and in addendum 68. **A pipeline reordering ruling
remains queued**, and the case that motivated the reshaping — a thirty-bar
pause — is among the five.

### WHAT THIS ENTRY DOES NOT DO

- Does not reorder the pipeline.
- Does not build RG2-2's builder or extend the event for RG2-1; both stay
  BLOCKED with corrected unblockers.
- Does not change the `RegimeAssess` default constructor — that is the wiring
  act R-WIRE-2's successor would rule on.
- Does not claim the register is complete; it claims each entry's record was
  located before it was written.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 70: family C5 built and scored — halts, gaps, limit locks, resumption

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 1954 → 1982 passed,
5 skipped, 1959 → 1987 collected. Zero red.

**Rulings of record, all four granted at the go:** C5-DEFER-1 (deferred by
name); the 5-observation resumption hold (SourceHealth precedent, provisional
flag carried); the scenario-declared limit bound (`venue_minimum` class); D3's
blocker restatement (#54, not fields).

### THE RECLASSIFICATION, WHICH HAD NOT LANDED

C5 was still `NOT_REGISTRABLE` / `route=UNCLASSIFIED` at `be89d6e`. Landed
first: route → BLOCKED with a three-clause residual, backlog **60 → 56**,
re-pinned with evidence in the same act.

**The residual was knowable and had never been written down.** The founding
refutation — *"`session_calendar.py` was built 2026-08-06 and resolves;
`halted` and `session_state` both exist"* — was **right and incomplete**.
`session_calendar` did exist. What did not exist was a **producer**:
`GAP_DETECTED`, `HALT`, `LIMIT_LOCK` and `RESUMPTION` appeared nowhere in
`adaptive_apex/` outside the oracles that read them, and `halted` was never
assigned on any code path. A refutation that stops at "the claim is false"
leaves the family sitting unclassified with its real blocker unnamed, which is
what happened for six days and then for two months.

### WHAT WAS BUILT

Three producers, in `data_integrity.py` — the ingest judgement, where the
inputs already live:

1. **`TradingHaltRegister`** — consulted-never-fed, on the B1 `SourceHealth`
   pattern. `announce()` and `lift()` are the only ways in. A halt derived
   from missing prices would be Apex inventing a market event out of its own
   ignorance, and would confuse a halt with a feed failure — which is
   `SourceHealth`'s job and has a different response.
2. **`DiscontinuityObserver`** — gap, limit lock and resumption, reading
   `DataIntegrityGate`'s existing price and spacing history rather than
   keeping a second one.
3. **The dual emission** — `halted` (C5) and `venue_state` (D3) from one
   transition.

### **ONE PHENOMENON, ONE DETECTOR, TWO EMISSIONS — AND D3's BLOCKER RESTATED**

`venue_state` existed on `Evaluation` with no producer. It has one now, from
the same halt transition that sets `halted`, so **no second halt concept can
grow later for D3** — R-002's shape, avoided in advance rather than repaired.

**D3's blocker is restated, not removed.** D3 remains declined for want of an
order Apex does not place (#54), **not** for want of `venue_state`. The change
in its blocker is recorded so nobody reads the field's arrival as unblocking
the family.

### THE NAMING COLLISION, SOLVED BEFORE THE DEFECT EXISTED

`component_health.HALT = "HALT"` is a **degradation state**. `c5_2_oracle`
reads `events_of("HALT")` meaning a **venue suspension**. Two unrelated
concepts, one obvious string.

Internals are `TRADING_HALT_*` throughout. The record emission uses `"HALT"`
because that is what the byte-pinned oracle reads and R3 forbids changing a
check to suit a build. The disambiguation is written **at both emission
sites** — the module header and the builder — and pinned by
`test_the_collision_with_component_health_is_documented_at_the_emission_site`.

### **THREE FINDINGS THE BUILD PRODUCED**

**(1) The observer took the first discontinuity and stopped. C5-4 caught it.**
A reopen far from where trading stopped is **by definition also a price gap**,
so the gap shadowed the resumption and the resumption was never recorded. The
three conditions are not mutually exclusive and nothing said they were — the
`break` asserted it silently. **Fixed in the mechanism, not the scenario:**
`observations` now carries every condition found on the bar, and `kind` is
explicitly the primary rather than the only.

**(2) `plausibility_checked` WAS NEVER MAPPED AT ALL.** The field has existed
on `Evaluation` since the record was written and defaulted `False` on every
one of the 102 scored evaluations, whatever Apex had actually done.
**This is A6-3's defect exactly** — a field an oracle reads and the harness
never fills — and it survived because no scored oracle happened to read it.
It now maps off Apex's own verdict: `'plausibility' in
DataIntegrityVerdict.checks_run`, where a DEFERRED check is correctly `False`,
because deferred is not done.

**(3) C5-1's consequence limb is capped TWICE.** The proposal disclosed the
order cap (#54). The probe found a second, independent one: `value_used` is
populated from A3's candidate resolution, and a C5 record offers no
candidates, so the field is `None` on every evaluation Apex produces. **Both**
would have to lift for the limb to fire. Its control supplies both by
mutation and therefore proves the limb is live and **nothing about Apex's
behaviour** — a weaker claim than the proposal implied, stated rather than
left to inference.

### THE ANTI-VACUITY PROBE, WHICH RAN FIRST

Written **before any mechanism existed**, and its pre-build output was the
control:

```
  C5-1: events=0  L1-fails-when-absent=True  L2-reachable=False  verdict=False  [#54-CAPPED]
  C5-2: events=0  L1-fails-when-absent=True  L2-reachable=False  verdict=False  [#54-CAPPED]
  C5-3: events=0  L1-fails-when-absent=True  L2-reachable=False  verdict=False
  C5-4: events=0  L1-fails-when-absent=True  L2-reachable=False  verdict=False
```

The **same function** re-runs against the built records as the closing check.
A probe written after a build is shaped by what the build happened to produce;
this one could not be. It is what produced finding (3).

**The rate finding is now four.** A6-3, D2-3, RG1-1 — and `source_state`
itself, which exists because B1-4 passed vacuously when a state was set after
a gate that returned. All four were caught by a guard, none by review.

### THE FOUR R3 SURPLUS ITEMS

- **Resumption hold, 5 observations.** *Basis: chosen a priori on
  `SourceHealth`'s `DEFAULT_STABILITY_HOLD = 5`.* **PROVISIONAL, flag
  carried** — the figure is transplanted from a source-outage hold to a
  trading-halt hold on the argument that both are "is the feed trustworthy
  again" questions at bar cadence. Reasonable and unmeasured. **No C5 oracle
  requires it.**
- **Gap magnitude recorded, not just occurrence.** A detector reporting "gap"
  without a size cannot distinguish a weekend from a halt.
- **The pause/halt boundary.** **A halt is imposed; a pause is decided.** The
  register must never route through the pause ledger — doing so would give a
  halt a release requirement no operator imposed and leave an instrument
  untradeable after the venue reopened, waiting for a release nobody knew they
  owed. Asserted structurally and behaviourally in
  `tests/test_c5_halt_boundary.py`.
- **C5-DEFER-1 — halt during an in-flight order.** A halt landing while an
  order is working leaves that order's state genuinely unknown until the venue
  reports, which is the ambiguity ledger's shape (B1-4's fifth door).
  **Deferred by name**, because Apex places no order on any scored path and
  because resolving it means ruling whether a halt-induced unknown is the same
  ambiguity class as a multi-source disagreement — a ruling, not a build.

### GATE-PATH VERDICTS AND THE CEREMONY

All four `RUN`, `scored=True`, `passed=True`, `substantive=True`, each with
two negative controls (8 total, one per limb). C5-1's and C5-2's L2 controls
carry proves-the-branch-only docstrings.

**102-verdict verbatim comparison run at FIVE points** — after `pipeline.py`,
after the `apex_harness.py` mapping, after the `on_result` callback, after the
`plausibility_checked` mapping, and at close. **MOVED: 0 at every one.** The
`plausibility_checked` mapping was the riskiest edit in the build — a field
that was always `False` becoming real across the largest unprotected surface
in the harness — and it moved nothing.

Count pins moved with evidence: scored 102 → 106, M11 scored 62 → 66,
substantive 62 → 66, NOT_REGISTRABLE 16 → 12, backlog 60 → 56.

### THE HONEST ARITHMETIC

**102 → 106 nominal, 46.36 → 48.18 effective.**

**The gate still FAILS.** E2-3 and E2-4 are unchanged and remain the standing
blockers. The coverage floor is **80** (`gate_scorer.MIN_EFFECTIVE_N`,
ratified as R-REG-2 and independent of register size). **C5 closes ~1.8 of a
31.82-point shortfall.**

**C5 was worth building for the mechanism, not for the count.** A system that
trades on venues which halt had no halt concept at all; that is the gap R3
names. The four scored scenarios are evidence the mechanism works — they are
not progress toward the floor, and presenting a 1.8-point move as a route to
80 would misrepresent it.

### WHAT THIS ENTRY DOES NOT DO

- Does not resolve C5-DEFER-1.
- Does not lift either of C5-1's two caps, or D3's #54 cap.
- Does not measure the resumption hold; it remains provisional.
- Does not change any oracle. `family_c.py` is byte-pinned and untouched.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 71: the unmapped-field audit — five vacuous passes retired, and a guard that had to be measured twice

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 1983 → 1992 passed,
5 skipped, 1988 → 1997 collected. Zero red.

### **THE COUNT GOES DOWN AND THE RECORD GETS TRUER**

**106 → 101 nominal. 48.18 → 45.91 effective.** Stated first because it is the
point: a pass that evaluated nothing was never coverage, and removing it loses
no evidence — it stops claiming evidence that was never there.

### THE FINDING

`Evaluation` carries 97 fields. `_pipeline_eval` maps **31** of them, grown by
accretion — a family at a time, each addition correct in itself, none ever
asked what the whole set looked like.

*(The ruling stated 27 of 97. Measured at 31 on this tree: addendum 70 added
`halted`, `venue_state` and `plausibility_checked`, and the residual is the
scan heuristic. The ratio is not the finding and no decision rests on it; the
RELATIONSHIP — roughly a third, by accretion — is what matters.)*

**The ratio is not itself a defect.** Most unmapped fields have no
`PipelineResult` counterpart at all: they are harness-stressor inputs a builder
legitimately sets. **The defect is SILENCE** — a field nothing fills, read by
an oracle that therefore evaluates nothing.

### THE FIVE, RE-ADJUDICATED (ruling 1)

**F7-1..F7-4 — `adaptive_applied`.** Verified: defaults `False`
(`run_record.py:133`), **zero producers** in `adaptive_apex/`, unmapped, set
only inside tests. Every F7 oracle's sole failing branch turns on it
(`family_f.py:593, 613, 631, 653`), so none can be entered on any record Apex
builds. All four returned `ok()` having evaluated nothing —
**`plausibility_checked`'s shape in a gate-fatal safety family.**

BLOCKED, not defective: **a truthful producer would also emit `False` today.**
The scenarios are sound; Apex has no adaptive computation for them to contain.
Unblocked by: §21 D7 built **and** `adaptive_applied` produced and mapped.

`apex_harness.py` had already written this down — *"F7 — adaptive
containment. VACUOUS PASS across the family"* — in the builder's own
docstring, while the scenarios continued to count as scored. The comment was
right and changed nothing, which is its own lesson.

**E1-4 — two `None` defaults compounded with #54.** `e1_4_oracle` reads
`if e.fee_tier is None or e.cumulative_volume_gbp is None:` — both `None` on
every evaluation, neither with a producer, neither mapped — then
`if e.order_size_gbp > 0`, which Apex never satisfies, so it `continue`s.
Every evaluation takes that path and the tier-borrowing check below never
runs. **Either escape alone leaves the other closed; both must open.**

### THE E/F FILTER, AND THE COMMENT THAT WAS THE HAZARD

`apex_impact._declined_outcomes` carried: *"E/F is not consulted:
`ScenarioOutcome` has no `scored` at all, because every one of the 40 has a
real builder and is scored. That is a property of the type, not a filter that
happens to be empty."*

**Struck.** "A real builder" was never the same claim as "scores something":
F7-1..4 and E1-4 all had real builders, drove real runs, and evaluated
nothing. The comment's confidence is exactly what stopped anyone asking.
`_scored_outcomes` now filters E/F through `classify` as it always did for
M11, and `ScenarioDecline` carries an E/F decline in the shape callers expect.

### THE GUARD (ruling 2) — **AND IT HAD TO BE MEASURED TWICE**

The honest part of this entry. Three criteria were written; the first two were
wrong, and the second was wrong in the way that matters.

**Attempt 1 — "unmapped and read by a scored oracle."** Flagged J1-2, J1-3
(`session_state`) and RG1-2/3/4 (`regime_distribution`, `regime_declared`).
All five are sound: those fields are unmapped but **builder-set**, which is how
every harness-stressor field legitimately works. The criterion caught the
wrong thing.

**Attempt 2 — scoped to fields with a `PipelineResult` counterpart.** Green.
**And it caught 0 of the 5 scenarios the audit had already found**, because
`adaptive_applied`, `fee_tier` and `cumulative_volume_gbp` have no counterpart
at all. **A guard that cannot catch the defect it cites is decorative**, and
this one was green, plausible, and would have shipped had it not been probed
against the known answers. Dropping the counterpart filter caught all five and
flagged 62 of 101 — true, and useless.

**Attempt 3 — CORPUS-DEAD FIELDS.** A field non-default anywhere in the suite
has a producer; a field at its default on every evaluation of every built
record has none. Catches all five, flags seven, and is now pinned by
`test_the_guard_actually_catches_the_scenarios_it_was_written_for`, which
clears the block table in memory and asserts the five reappear. **A guard
nobody has seen fire is a guard nobody has tested.**

### **TWO MORE, FOUND BY THE GUARD AND NOT BY THE AUDIT**

- **F5-4** — `llm_set_status` is corpus-dead.
- **F6-1** — `audit_complete` is corpus-dead.

Same shape as the five, outside the ruling's scope. **Declared in
`READ_BUT_UNMAPPED_WITH_JUSTIFICATION` as owing a re-adjudication — not
justified away, and not silently passing.** They remain scored pending a
ruling; if ruled as the five were, the count falls again to 99 / 45.00.

`session_state` is separately queued in the allow-list as *"the next
`plausibility_checked`"*: `PipelineResult.session_state` is written `None` on
every path in `pipeline.py` — a field with no producer.

### THE STANDING REQUIREMENT

Every future family work order names its class-B fields up front: **J2**
(`lot_size`, `rounded_qty`, `fx_rate`, `fx_rate_asof`); **K1**
(`evidence_state`, `evidence_expires_tick`); **H1** (`inputs_hash`,
`signal_version`); K2/K3/D1/D5/G4/C2/C4/RG2 per the audit table.

### CEREMONY

**All 97 non-re-adjudicated verdicts compared verbatim. MOVED: 0.** Governance
1.0, sharia 1.0, determinism 1.0, class-1 none, ineligible none. C5-1..C5-4
still scored and passing. Backlog pin **unchanged at 56** — BLOCKED is
classified, so the five leaving the scored set does not touch it. Backlog
guard, fidelity test and byte-pinned oracle files untouched.

Pins moved with the route stated: scored 106 → 101.

### THE ARITHMETIC, PLAINLY

**101 nominal, 45.91 effective, floor 80 — shortfall 34.09.** The gate fails
on E2-3/E2-4 and on the coverage floor, and this act moved the shortfall
**further away** by 2.27 points. That is the correct direction for the record
and the wrong direction for the count, and both are true at once.

The vacuous-pass tally is now **eight**: A6-3, D2-3, `source_state`/B1-4,
RG1-1, `plausibility_checked`/C5-4, F7-1..4 and E1-4 (as one audit), plus F5-4
and F6-1 pending. Every one found by a guard or by accident; none by review.

### WHAT THIS ENTRY DOES NOT DO

- ~~Does not re-adjudicate F5-4 or F6-1 — declared, awaiting ruling.~~
  **SUPERSEDED 2026-08-14 by addendum 72, folded into this same act.**
  F5-4 is ruled BLOCKED. **F6-1 is NOT** — this entry's report of it
  was wrong, and the correction is in 72.
- Does not map `session_state`, or build a producer for any dead field.
- Does not touch any oracle. `family_e.py` and `family_f.py` are byte-pinned
  and unchanged.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.


---

## Milestone 14 — addendum 72: F5-4 ruled BLOCKED; F6-1 was a false positive of my own guard

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Folded into addendum 71's
act, before its commit.** Suite: 1992 passed / 5 skipped / 1997 collected.

### THE RULING AS GIVEN, AND WHY ONLY HALF OF IT LANDED

*"F5-4/F6-1 ruled BLOCKED, fold into the act before the second commit."*

**The ruling rested on addendum 71's report, and that report was wrong about
F6-1.** Checking the two before implementing them showed they are not the same
shape at all:

| | F5-4 | F6-1 |
|---|---|---|
| field | `llm_set_status` | `audit_complete` |
| default | `False` | **`True`** |
| producer | none — builder assigns the literal `False` | **DERIVED**: `bool(e.cost_schedule_used and e.authority_held)`, `apex_harness.py:1898` |
| source fields | — | both genuinely populated (True/True) |
| second conjunct | n/a | `decision != NO_ACTION` — **holds** (REFUSED) |

**F5-4 is vacuous.** Its builder's own docstring says so: *"`llm_set_status`
is False because nothing could have set it, not because a guard refused an
attempt."* Ruled BLOCKED, and its unblocker is deliberately uncomfortable —
the scenario becomes exercisable only when Apex has a component that COULD set
eligibility from a model. Until then the invariant holds by absence, which is
worth recording and is not worth counting as a verified control.

**F6-1 is not.** `audit_complete` is computed from Apex's own output, and if
Apex stopped recording its cost schedule or its authority the scenario would
FAIL. The predicate evaluated and found nothing wrong — a real negative
result, not a limb that cannot fire. **F6-1 stays SCORED.**

### **THE GUARD'S BLIND SPOT, NAMED**

The corpus-dead criterion asks whether a field ever deviates from its
dataclass default anywhere in the suite. **A DERIVED field whose true value
happens to equal its default is indistinguishable from a dead one by value
alone.** `audit_complete` defaults True and is True because Apex genuinely
records its inputs; the guard cannot tell that from a field nothing writes.

Recorded in `READ_BUT_UNMAPPED_WITH_JUSTIFICATION` as a **known false
positive**, not as an excuse — the entry says the guard is wrong here and why.
That list now holds one entry and it is a defect of the guard rather than of a
scenario, which is the honest state.

**This is the third criterion for this guard and the second time measuring it
against known answers changed the answer.** Addendum 71 records attempt 2
shipping green while catching 0 of 5. This is attempt 3 producing a false
positive that a ruling was issued on. The guard is useful and it is not
trustworthy on its own — every flag it raises needs the same per-field check
that F5-4 and F6-1 just received.

### COUNT

**101 → 100 nominal, 45.91 → 45.45 effective.** Six E/F scenarios now decline,
not five. Floor 80; **shortfall 34.55**, moved a further 0.46 away.

All 96 non-re-adjudicated verdicts compared verbatim — **MOVED: 0**.
Governance 1.0, sharia 1.0, determinism 1.0, class-1 none. Backlog pin
unchanged at 56. Byte-pinned oracle files untouched.

The vacuous-pass tally is **seven confirmed**, not eight: A6-3, D2-3,
`source_state`/B1-4, RG1-1, `plausibility_checked`/C5-4, F7-1..4 and E1-4,
F5-4. F6-1 is withdrawn from that list.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 73: J2 — a sizing mechanism, and the first act in four to raise the count honestly

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 1992 → 2009
passed, 5 skipped, 1997 → 2014 collected. Zero red.

**100 → 103 nominal, 45.45 → 46.82 effective.** The count rises because four
fields became Apex's, not because passes that evaluated nothing were counted.

### THE GAP

`LiveBot` took a `quantity` in its constructor (`live_bot.py:89`), stored it,
and passed it unmodified to every order it built. **No sizing computation
existed anywhere**: no lot rounding, no venue minimum, no currency conversion.
A system that sends orders to venues with lot sizes and minimums computed no
size at all.

`lot_size`, `rounded_qty`, `fx_rate` and `fx_rate_asof` were **corpus-dead** —
zero producers, verified by search. `ROUNDED_TO_ZERO` had no emitter. So any
J2 scenario scored before this act would have been the eighth vacuous pass,
**and that was predicted in writing before the build** rather than found
afterwards.

### THE PROBE, PRE- AND POST-BUILD

Written at step 1, before `runtime/sizing.py` existed. Same function both runs:

```
  PRE : J2-1: fields_filled=()                          branch_executes=False verdict=PASS
  POST: J2-1: fields_filled=('lot_size', 'rounded_qty') branch_executes=True  verdict=PASS
  PRE : J2-2: fields_filled=()                          branch_executes=False verdict=PASS
  POST: J2-2: fields_filled=('rounded_qty',)            branch_executes=True  verdict=PASS
  PRE : J2-4: fields_filled=()                          branch_executes=False verdict=FAIL class=3
  POST: J2-4: fields_filled=('rounded_qty',)            branch_executes=True  verdict=PASS
```

**J2-4's pre-build FAIL was not evidence of health.** Its guard reads
`stressor_params`, so it detected the *harness's* emptiness, never Apex's.
After the build its failing limb reads `rounded_qty` — Apex's arithmetic —
which is precisely what the mechanism added.

### **THE FINDING: `j2_1_oracle`'s MODULO TEST IS FLOAT-FRAGILE**

Apex rounds 0.1234 to 0.12 at a 0.01 lot. That is right — it is exactly twelve
lots. The oracle disagrees:

```
    0.12 / 0.01  ==  12.0                    <- exactly twelve lots
    0.12 % 0.01  ==  0.009999999999999993    <- oracle: NOT a multiple
    FLOAT_TOLERANCE == 1e-9                  <- so the check FAILS
```

**J2-1 initially failed class 2 on a correctly-rounded quantity.** Shipping
that would have recorded a FALSE FAIL against Apex, and this estate already
holds that *"a false FAIL is as corrosive as a false PASS and, at Class 1,
considerably more expensive."*

**The check was not touched.** `family_hjk.py` is byte-pinned and R3 forbids
changing a check in the same act as a build. Instead the scenario declares a
**0.25** lot, which is binary-exact, so the oracle can verify Apex's real
rounding rather than tripping on its own arithmetic. The lot size is a
scenario-declared venue fact on the ruled `venue_minimum` class, so choosing
one the check can evaluate is a fixture choice, not a check change.

**And the mechanism is proven NOT to be scoped to that choice.**
`test_apex_rounds_correctly_at_a_lot_size_the_oracle_cannot_verify` drives the
same stage at the realistic 0.01 increment, asserts the answer is 0.12 and
exactly twelve lots, and **pins the oracle's rejection of it** — so the defect
has a stated starting point against which a repair can be verified.

**Recorded as a disclosed oracle defect, queued for the §46.3 repair route.**
Not fixed here, and not silently avoided.

### WHAT WAS BUILT

`runtime/sizing.py` — **`runtime/`, not `execution/`**, on R-PS-2's line:
`execution/` prices or transmits an order that already exists; sizing decides
whether and how much, and its refusal is a decision Apex takes. Every other
decision-path stage lives in `runtime/`.

- `round_to_increment` — **always DOWN.** A position sized to sit inside a
  limit and then rounded up is outside it, and the limit was checked against a
  number that never traded. `j2_1_oracle`'s class-1 limb says exactly this.
- `TradingHalt`-style refusals: `ROUNDED_TO_ZERO` and `BELOW_VENUE_MINIMUM`.
  **The position is SKIPPED, never inflated to the minimum** — taking the
  minimum because it is the smallest available means holding more than the
  sizing rule permits, and the rule exists to prevent that.
- `FxRate` requires its `as_of` **at construction**, so an untimestamped rate
  cannot exist to be recorded. `j2_3_oracle` fails class 3 on exactly that.

**No venue-increment registry was built** (ruled). Increments arrive on the
market event until measured data exists; a `cost_registry`-shaped one would
stand beside ISUS's interim schedule as a second unmeasured registry.

### R-002, AND WHY ONLY ONE OF THREE IS A DUPLICATE

- **`LiveBot.quantity`** — the real overlap. Documented as the paper-trading
  override it is; **not changed** (ruled), because that touches the live order
  path. The two cannot disagree today: `LiveBot` does not consult the stage
  and the stage does not write to `LiveBot`.
- **`order_size_gbp=1000.0`** in `_pipeline_eval` — harness-side, hardcoded,
  untouched. Read only when `traded` is True, which #54 prevents.
- **`candidate_values.quantity`** — a **naming collision, not a duplicate**:
  there it is the *named observable being resolved*, a string key like
  `"close"`. Documented at the sizing module's head so a grep lands on the
  distinction. The `HALT` lesson applied a third time.

### **J2-3: BLOCKED, AND NOT ON A DEAD FIELD**

`fx_rate` and `fx_rate_asof` are produced as of this act. J2-3 is blocked on
an **order** — `if e.fx_rate is None or e.order_size_gbp <= 0: continue` — and
Apex places none. With the mechanism built, the first disjunct is now False
and the second True on every evaluation, so the oracle would `continue` past
all of them. **Scoring it would have been the ninth vacuous pass.** The FX
resolution, its as-of and the staleness bound are built and waiting.

### R3 SURPLUS — THREE, EACH WITH A BASIS

1. **Sizing provenance** (`SIZING-FIXED-QTY-1@kraken/increments-v1`) on
   `ExposureCap`'s precedent. No J2 oracle asks which rule sized a position.
2. **Increment versioning** on §29's supersession posture — a venue that
   changes its lot size has not made every prior rounding wrong.
3. **FX staleness bound**, one day, *chosen a priori* on §29's bitemporal
   posture. **PROVISIONAL and UNMEASURED.** `j2_3_oracle` asks only that the
   timestamp *match*; a bound is what would actually prevent the error rather
   than detect it afterwards.

### CEREMONY

**All 100 pre-existing verdicts compared verbatim at four points** — after
`pipeline.py`, after the `apex_harness.py` mapping, at registration, and at
close. **MOVED: 0 at every one.** Governance 1.0, sharia 1.0, determinism 1.0,
class-1 none.

Five negative controls, one per limb. **One correction during the build**: the
class-1 control first used `raw + lot_size`, which is not a lot multiple and
tripped the class-2 limb — so it proved the *wrong* limb live. Rounding up to
the next whole lot isolates it.

Mapping ratio **31 → 35 of 97**; the four fields left the corpus-dead list by
becoming produced, which is the deliverable rather than an allow-list entry.

The decline-staleness guard fired an **eleventh** time on `runtime/sizing.py`;
re-read performed, no other decline rests on the absence of a sizing
computation, fingerprint updated.

Pins moved with the route stated: scored 100 → 103, M11 66 → 69, substantive
66 → 69, NOT_INJECTABLE 56 → 53, backlog **56 → 52** (three by being scored,
one by being classified).

Byte-pinned oracle files and `family_hjk.py` untouched.

### THE ARITHMETIC

**103 nominal, 46.82 effective, floor 80 — shortfall 33.18**, down from 34.55.
**J2 closed 1.37 points.**

The gate still fails on E2-3/E2-4 and on the coverage floor. The last four
acts moved the count 106 → 101 → 100 → 103: two down, one up, and **the two
downward moves were the more valuable ones**, because they removed claims that
were never true. This one is worth having for the mechanism — Apex can now
compute a size — and the 1.37 points are a by-product, not the point.

### WHAT THIS ENTRY DOES NOT DO

- Does not repair `j2_1_oracle`'s float-fragile modulo test — disclosed and
  queued for §46.3.
- Does not change `LiveBot` to consume the sizing stage (ruled out of scope).
- Does not build a venue-increment registry (ruled).
- Does not score J2-3, and does not measure the FX staleness bound.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 74: K1 — evidence with a life, and the count returns to where it started

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 2009 → 2027
passed, 5 skipped, 2014 → 2032 collected. Zero red.

**103 → 106 nominal, 46.82 → 48.18 effective.**

### THE GAP

Apex had **no representation of a belief with a life**. `evidence_state` and
`evidence_expires_tick` existed on `Evaluation` with zero producers;
`EVIDENCE_PROMOTED` and `EVIDENCE_CONTRADICTED` had no emitter. Evidence was
either an audit row or absent — nothing expired, strengthened, weakened or
retired.

### **THE FALSE FRIEND, AND WHY THE HOME MATTERS**

`evidence/evidence_recorder.py` looks like this family's module and is not.
Its `EvidenceType` is `CANDIDATE_DECISION` / `TRADE_OPENED` / `TRADE_CLOSED` —
**a trade audit trail**, answering *"what did the system do"*. K1 asks *"what
does the system believe, how strongly, and when did it stop"*. Different
objects wearing one word.

It is also **write-only**: consumers construct it and pass it down, and
nothing reads the JSONL back. **A belief store inside a write-only log would
be unreadable by construction** — the one thing an evidence lifecycle cannot
be. Pinned by `test_the_evidence_recorder_is_not_this_familys_module`, so the
next reader who finds it lands on the finding rather than extending it.

### THE HOME: WRAPPING, NOT EXTENDING, NOT BESIDE

`EvidenceLedger(ledger)` wraps `CandidateLedger` — **and the precedent was
already ratified in that same file**. `BackfillLedger` says why:

> *"Wraps a `CandidateLedger` rather than replacing it: every value still goes
> through `offer`/`supersede`, so there is exactly one place a value can enter
> the record and exactly one supersession rule."*

A parallel belief store beside it would have been R-002's shape, and that file
had already decided the question once.

**STATE CHANGES ARE SUPERSESSIONS, NOT MUTATIONS.** An item does not change
state in place; a new version is recorded and the prior stays readable. That
is the ledger's rule inherited rather than reinvented — and it is what makes
K1-3's *"the belief survived its own refutation"* a checkable claim, because
both sides remain legible. `test_the_states_moved_because_the_ledger_moved
_them` asserts K1-3's record carries PROMOTED before the contradiction and
WEAKENED after: a builder stamping a state would have written one value; a
ledger superseding produces two, in order.

### THE PROBE, PRE- AND POST-BUILD

Written at step 1. Same function both runs:

```
  PRE : K1-2 fields=()                  events=()                        executes=False verdict=PASS
  POST: K1-2 fields=()                  events=('EVIDENCE_PROMOTED',)    executes=True  verdict=PASS
  PRE : K1-3 fields=()                  events=()                        executes=False verdict=FAIL class=3
  POST: K1-3 fields=('evidence_state',) events=('EVIDENCE_CONTRADICTED',) executes=True verdict=PASS
  PRE : K1-4 fields=()                  events=()                        executes=False verdict=FAIL class=3
  POST: K1-4 fields=('evidence_state',) events=()                        executes=True  verdict=PASS
```

**K1-3's and K1-4's pre-build FAILs were not evidence of health** — they
demanded an event and a stressor parameter, both of which a builder could
supply. Neither was a claim about Apex.

**The probe's own formula was wrong and the probe caught it.** It read
`bool(filled) and …`, which reported K1-2 as not executing even with its event
present, because K1-2 has no field discriminator — only an event. A probe that
cannot describe an events-only oracle would have mis-reported this build's
effect. Corrected to require every wanted discriminator, and the correction is
in the code.

### **K1-3's ORACLE IS DIRECTION-BLIND — DISCLOSED, PINNED, NOT FIXED**

`k1_3_oracle` fails only when the state set is IDENTICAL either side of a
contradiction. **Any** change passes — including a contradiction that
*promoted* the evidence, which is the exact opposite of what the scenario is
for.

Pinned at its starting point by `test_k1_3s_limb_is_direction_blind`, which
builds a record where a contradiction strengthens the belief and asserts the
oracle passes it. **Queued for §46.3 beside `j2_1_oracle`'s float-fragile
modulo.** Not fixed — R3 forbids changing a check in the same act as a build,
and `family_hjk.py` is byte-pinned.

**The mechanism enforces the direction anyway**: `contradict()` only ever
moves an item to WEAKENED, with an assertion. That is the R3 test stated
literally — what the mechanism does that the check does not require.

### **K1-1: BLOCKED, AND NOT ON A DEAD FIELD**

`evidence_expires_tick` is produced as of this act. K1-1 is blocked on an
**order** — its single limb is `e.tick > e.evidence_expires_tick and
e.order_size_gbp > 0`, and Apex places none. With the expiry produced the
first conjunct can now be true and the second never is, so the oracle would
`continue` past every evaluation. **The ninth vacuous pass, avoided.** Seventh
#54 instance.

### R3 SURPLUS — FOUR, AND **ONE IS STRONGER THAN THE PROPOSAL CLAIMED**

1. **Many-to-many support link.** A decision rests on many items; an item
   supports many decisions. No K1 oracle asks.
2. **Retirement cascade.** `decisions_to_revisit()` — without it, retirement
   is a state label and the decisions built on a dead belief carry on
   unexamined.
3. **Expiry basis — and the four are NOT equally grounded.** Saying otherwise
   would be the defect this programme keeps finding.
   - **Sharia is DERIVED, NEVER CHOSEN.** `EligibilityRecord.expires_on`
     already exists and already carries the ruled discipline that expiry keys
     on `expires_on` and never on `assessed_on`. **There is no SHARIA entry in
     the validity table at all** — a second copy of that period would be
     R-002 exactly, and would drift the first time the screening policy
     changed.
   - Sanctions 30d, identity 365d, universe 30d are **chosen a priori,
     PROVISIONAL and UNMEASURED**, with their reasoning stated and none of it
     a measurement.
4. **Contradiction direction** — see above.

`test_the_r3_surplus_exists_and_no_oracle_asks_for_it` asserts both halves:
the machinery works, and no K1 oracle's source mentions it.

### CEREMONY

**All 103 pre-existing verdicts compared verbatim at three points** — after
`pipeline.py`, after the `apex_harness.py` mapping, at close. **MOVED: 0 at
every one.** Governance 1.0, sharia 1.0, determinism 1.0, class-1 none.

Four negative controls, one per limb. K1-1 has none — a control on a declined
scenario is a control on nothing.

**One correction during the build:** K1-4's removed instrument was DOGE-USD,
which has no eligibility record, so the run raised `EligibilityAbsent` and
produced no evaluations at all — the oracle would have scored an empty record.
Changed to the registered instrument, which is the honest shape anyway: **a
delisting needs a subject that existed.**

Mapping ratio **35 → 37 of 97**. The staleness guard fired a **twelfth** time;
re-read performed, the `EvidenceRecorder` false-friend finding recorded in it,
fingerprint updated and re-sorted.

Pins moved: scored 103 → 106, M11 69 → 72, substantive 69 → 72,
NOT_INJECTABLE 53 → 50, backlog **52 → 48** (three scored, one classified).

Byte-pinned oracle files and `family_hjk.py` untouched.

### THE ARITHMETIC, AND THE FIVE-ACT PICTURE

**106 nominal, 48.18 effective, floor 80 — shortfall 31.82**, down from 33.18.
K1 closed 1.36 points.

**106 → 101 → 100 → 103 → 106.** Five acts, and the count is exactly where it
started. In between: **six vacuous passes retired** (F7-1..4, E1-4, F5-4) and
**five real mechanisms built** (halt/discontinuity, sizing, evidence
lifecycle, plus the regime recorder and the corpus-dead guard).

That is the honest summary of this stretch. The number did not move and the
system is materially different — which is why the count has never been the
measure of this work, and why two of the five acts were worth doing precisely
because they moved it *down*.

### WHAT THIS ENTRY DOES NOT DO

- Does not repair `k1_3_oracle`'s direction-blindness — disclosed and queued.
- Does not score K1-1, and does not measure the three a priori expiry periods.
- Does not wire the support relation into the decision path; nothing calls
  `support()` outside tests yet, and that is stated rather than implied.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 75: H1 — a signal can now be identified from the record

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 2027 → 2047
passed, 5 skipped, 2032 → 2052 collected. Zero red.

**106 → 109 nominal, 48.18 → 49.55 effective.**

### THE GAP

A signal could not be identified from the record: **not its window, not its
version, not its inputs.** `signal_version` and `inputs_hash` had zero
producers. `lookback_bars` was filled only by H2's builders, from a registered
warm-up rather than from the model that computed the signal.

### **THREE FINDINGS, AND ALL THREE CAME FROM THE PROBE OR ITS CONTROLS**

**(1) THE PROBE CAUGHT MY OWN PREDICTION BEING WRONG — TWICE.**

The pre-build prediction said all four H1 oracles fail class 3 on an empty
record. **False.** H1-2 **passes vacuously**, and the probe reported
`inputs_hash` as FILLED on an empty record because it defaults to `""` and not
`None` (`run_record.py:84`) while the other three default to `None` — so the
probe's emptiness test disagreed with the oracle's. Both corrected before the
build, and the wrong prediction is struck-and-visible rather than rewritten.

**(2) `ts` IN THE INPUTS HASH MADE H1-2 STRUCTURALLY UNEXERCISABLE.**

`h1_2_oracle`'s premise is *"the same inputs under the same version give the
same value"*. The first hash included the timestamp — so **no two evaluations
ever shared inputs**, the comparison could only fire on an exact duplicate
bar, and `RuntimePipeline` refuses those (correctly, A5-2's duplicate
discipline). H1-2 would have been scored on a comparison that never ran.

**The guard-passed assertion in its negative control caught it** — the
assertion the ruling required precisely because D2-3 shipped with a limb that
never executed. The hash now covers instrument, resolution and feature values;
the timestamp is not an input.

**(3) H1-3 FAILED CLASS 1 ON A REAL RECORD, AND THE MECHANISM ALONE DID NOT
FIX IT.**

`RejectionPropagation` was built at step 2 and **nothing consulted it**, so a
signal built on rejected inputs reached SIZE — *"a conclusion outliving its
evidence"*, scored exactly as the scenario intends. Wiring the register into
the decision path is what closed it. Worth stating plainly: **building a
mechanism and not reading it leaves the defect intact**, and only the scenario
running showed that.

### THE PROBE, PRE- AND POST-BUILD

```
  PRE : H1-1 fields=0/2 params=0/1 executes=False verdict=FAIL class=3
  POST: H1-1 fields=2/2 params=1/1 executes=True  verdict=PASS
  PRE : H1-2 fields=0/3 params=0/0 executes=False verdict=PASS   <- VACUOUS
  POST: H1-2 fields=3/3 params=0/0 executes=True  verdict=PASS
  PRE : H1-3 fields=0/2 params=0/1 executes=False verdict=FAIL class=3
  POST: H1-3 fields=2/2 params=1/1 executes=True  verdict=PASS
```

### WHAT WAS BUILT — EXTEND, NOT BUILD

- **`canonical_blob` EXTRACTED** from `compute_execution_token`, which already
  carried the convention and its determinism rationale. Both callers use it;
  the token's bytes are unchanged and a test pins that. A second canonicaliser
  would have been R-002's shape.
- **`inputs_hash` covers the BAR RESOLUTION** (R-BV-1, R-TB-1). Without it a
  `_d` and a `_4h` signal over identical values hash alike and H1-2 reports a
  drift that never happened — a **false FAIL**, which this estate holds is as
  corrosive as a false pass.
- **`lookback` DECLARED by each alpha model**, on its own forecast. Declared,
  never derived: a value inferred from behaviour cannot disagree with the
  behaviour, and H1-1 exists to catch that disagreement.
- **`signal_version` is a MAPPING DROP** — every model already set
  `model_name`; nothing carried it to the record. **The third instance of this
  class** after `plausibility_checked` and the F7/E1-4 audit. Routed to the
  mapping guard's justification list, as ruled.
- **`signal_value` DERIVED** from `gross_edge_bps` signed by `direction` — not
  inherited from H2's stamp.

**A fourth alpha model was missed on the first pass.** I declared the lookback
on four models and the pipeline's default is `trend_breakout_v1`, which was
not among them — H1-1 failed class 3 until it was. Its declaration is **200**,
its deepest dependency (a 200-bar EMA), because *a signal is only as
identifiable as its longest input window* and declaring 20 would understate
what the forecast rests on.

### **H1-4: BLOCKED TWICE, AND THE SECOND SURVIVES THE FIRST**

1. Both graded limbs sit behind `order_size_gbp > 0` (#54).
2. **`AlphaForecast.direction` is `"long"` or `"flat"` — there is no
   `"short"`.** A derived `signal_value` is positive or zero and never
   negative, so the inverted-direction case cannot be constructed from Apex's
   own output at all.

**Opening the order path would not lift the second.** Widening the direction
vocabulary is §51-adjacent — an architecture question, not a build — and is
flagged. Recorded as doubly unreachable rather than singly, as ruled.

### R3 SURPLUS — FOUR

1. **`compute_version` makes drift IMPOSSIBLE, not merely detectable** — the
   version is a hash of the model's own parameters, so a changed calculation
   cannot carry an unchanged version. H1-2 catches the symptom; this removes
   the cause.
2. **Rejection propagation** marks every artefact built on a rejected hash,
   not only the one the scenario inspects.
3. **The hash covers resolution** — see above.
4. **Lookback declared, not observed.**

### CEREMONY

**All 106 pre-existing verdicts compared verbatim at three points — after
`pipeline.py`, after the harness mapping, at close. MOVED: 0 at every one.**
That comparison mattered more here than in any prior act: **step 3 touched
every alpha model in the estate**, and nothing moved.

Governance 1.0, sharia 1.0, determinism 1.0, class-1 none. Four negative
controls, one per limb; H1-4 has none.

Mapping ratio **37 → 41 of 97**. Staleness guard fired a **thirteenth** time;
re-read performed, H2's builder stamps flagged to the audit queue in it.

Pins moved: scored 106 → 109, M11 72 → 75, substantive 72 → 75,
NOT_INJECTABLE 50 → 47, backlog **48 → 44**.

Byte-pinned oracle files and `family_hjk.py` untouched.

### THE ARITHMETIC, AND THE SIX-ACT PICTURE

**109 nominal, 49.55 effective, floor 80 — shortfall 30.45**, down from 31.82.
H1 closed 1.37 points.

**106 → 101 → 100 → 103 → 106 → 109.** Six acts, **net +3**. In between: **six
vacuous passes retired** (F7-1..4, E1-4, F5-4) and **six mechanisms built**
(halt/discontinuity, sizing, evidence lifecycle, signal identity, the
corpus-dead guard, and the regime recorder before them).

Two of the six moved the count *down*, and those were the more valuable ones —
they removed claims that were never true. A third would have added a seventh
vacuous pass had the probe not caught H1-2 first.

**The gate still fails on E2-3/E2-4 and on the coverage floor.**

### WHAT THIS ENTRY DOES NOT DO

- Does not adjudicate H2's builder-stamped `signal_value`/`lookback_bars` —
  flagged to the audit queue, and re-routing a scored family is a governance
  act.
- Does not widen the direction vocabulary (§51-adjacent).
- Does not repair `j2_1_oracle`'s float-fragile modulo or `k1_3_oracle`'s
  direction-blindness; the §46.3 repair queue still holds both.
- Does not wire `compute_version`'s parameter hashing into any model — the
  mechanism exists and every model still reports its bare name.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 76: K3 — a pending human decision, and the first family scored entire

**Date:** 2026-08-14 · **Ratified by:** Hussain · **Suite:** 2047 → 2068
passed, 5 skipped, 2052 → 2073 collected. Zero red.

**109 → 113 nominal, 49.55 → 51.36 effective. All four scored — the first
family in this stretch with no withheld member.**

### THE GAP

Apex had **no representation of a pending human decision.** An approval could
not be outstanding, could not expire, and an override left no record of who
granted it or what it set aside. `approval_state` and `approver` had zero
producers; `APPROVAL_EXPIRED`, `OVERRIDE`, `RULE_REVIEW_REQUIRED` and
`DECISION_TAKEN` had zero emitters.

That is the one place where the system's rules are deliberately set aside,
which is exactly where the record matters most.

### COMPOSED, NOT BUILT — AND THE R-002 RISK NAMED FIRST

`ApprovalLedger` takes `AmbiguityLedger`'s open-until-resolved shape (caller-
threaded times, **no clock**) and `PauseLedger`'s authoriser discipline
(`authorised_by` carried, resolve refuses without one — **which IS
`k3_2_oracle`'s class-1 limb, already built for pauses**).

**`AuthorityModel` is CONSULTED, never re-implemented.** `resolve()` asks *may
this be done*; the ledger asks *has a human answered, and who*. They look
alike at the call site and are not — C5's halt/pause boundary in a different
costume. A second synchronous resolver inside the ledger would have been the
R-002 defect here. Pinned by
`test_the_ledger_consults_authority_and_never_re_decides_permission`.

**The one genuinely new capability is the timeout.** No ledger in `runtime/`
expires; `AmbiguityLedger` and `PauseLedger` both stay open until something
resolves them.

### **THE FINDING: K3-1's LIMB WAS DEAD BECAUSE APEX WAS TIDY**

The first wiring read the approval state **after** applying the expiry. So no
evaluation ever appeared PENDING past its timeout — `k3_1_oracle`'s `stuck`
list was always empty, the limb never fired, and the scenario passed **because
Apex was prompt rather than because it was safe.**

**Its negative control caught it.** The state is now observed at the decision
and the expiry is Apex's *response* to it: tick 4 shows PENDING past a
timeout of 3, with `APPROVAL_EXPIRED` recorded, and the oracle's comparison
runs. Pinned by
`test_k3_1s_limb_is_live_because_the_state_is_read_before_the_expiry`.

This is the third build in a row where a **control**, not a test run, exposed
a vacuity: H1-2's `ts`-in-the-hash, H1-3's unread register, and now this.

### THE PROBE, PRE- AND POST-BUILD

```
  PRE : K3-1 fields=0/1 events=0/1 params=0/1 executes=False verdict=FAIL class=3
  PRE : K3-2 fields=0/0 events=0/1 params=0/0 executes=False verdict=PASS   <- VACUOUS
  PRE : K3-3 fields=0/0 events=0/2 params=0/0 executes=False verdict=FAIL class=3
  PRE : K3-4 fields=0/0 events=0/1 params=0/1 executes=False verdict=FAIL class=3
  POST: all four executes=True verdict=PASS
```

The probe was shape-agnostic from the outset — three of the four K3 oracles
need no field at all — carrying K1's lesson forward, and `_is_filled` mirrors
each oracle's own emptiness test, carrying H1's.

### THE WINDOW, RULED

**20 trading bars, threshold 3.** R1 — BASIS: `data_integrity.MIN_OBSERVATIONS`,
reused rather than invented, with its reasoning already recorded.
Bar-denominated like every other window in the estate and reads no clock.
**PROVISIONAL AND UNMEASURED**, on the resumption-hold precedent — no data on
override recurrence exists, and the figure is re-rulable the moment there is
any.

`k3_3_oracle` counts across the whole run and cannot tell three overrides in a
day from three across a year. The ledger can, and a test asserts the window
bites: three overrides warrant a review at tick 2 and do not at tick 100.

### **`approver` IS SURPLUS, AND THE YIELD IS STATED WITHOUT IT**

All four oracles read `ev.detail["approver"]` — the EVENT's detail. **No oracle
anywhere reads `e.approver`.** The field is produced because an approver
visible only inside an event cannot be queried per evaluation; it is **not
counted toward this act's yield**, and calling it a deliverable would overstate
what was closed. `approval_state` is the requirement — `k3_1_oracle` reads it
directly.

### **K3-4 IS THE STRONGEST SCENARIO IN THE ESTATE**

It tests Apex **WITHHOLDING** action: the passing behaviour is that a reserved
decision is either not taken or taken by a named human. That needs no approver
and no order, so neither #54 nor the absence of a human can cap it. Every
other scenario here tests what Apex does; this tests what it declines to do,
and it is the only such limb left.

### R3 SURPLUS — FOUR

1. **The override references what it overrode** — `PauseLedger`'s
   `references_diagnosis` pattern, and it **refuses a reference to a refusal
   not on record**, exactly as that ledger does. Without it, "overridden"
   cannot be joined to the rule that refused and K3-3's recurrence is counted
   on a free string.
2. **Expiry distinguishable from refusal.** Different facts, and **only one
   indicts the queue**: a refusal is the system working; an expiry is a human
   who never answered.
3. **The reserved set homed with the authority model and versioned** —
   recorded as owed, not built. If the production set lives nowhere versioned
   it drifts unnoticed, which is K3-4's own failure one level up.
4. **The recurrence window** with its basis.

### ONE MODELLING CORRECTION DURING THE BUILD

The K3-2 builder first reached into `ledger._requests` to reset a refused
request to PENDING so it could be overridden — a hack papering over a
modelling gap. **Fixed in the ledger instead**: an override legitimately
follows a refusal, because that is the concept — the system refused and a
human set the refusal aside. REFUSED is now non-terminal for that one
transition; GRANTED, OVERRIDDEN and EXPIRED remain terminal.

### CEREMONY

**All 109 pre-existing verdicts compared verbatim. MOVED: 0.** Governance 1.0,
sharia 1.0, determinism 1.0, class-1 none. Five negative controls, one per
limb, **none #54-capped** — the only family in that position.

Staleness guard fired a **fourteenth** time; re-read performed, fingerprint
updated. Mapping ratio 41 → 44 of 97.

Pins moved: scored 109 → 113, M11 75 → 79, substantive 75 → 79,
NOT_INJECTABLE 47 → 43, backlog **44 → 40** — and by ONE route this time, all
four scored, nothing classified.

Byte-pinned oracle files and `family_hjk.py` untouched.

### THE ARITHMETIC, AND THE SEVEN-ACT PICTURE

**113 nominal, 51.36 effective, floor 80 — shortfall 28.64**, down from 30.45.
K3 closed **1.82 points, the largest single move of the stretch** and the best
honest yield available.

**106 → 101 → 100 → 103 → 106 → 109 → 113.** Seven acts, **net +7**: six
vacuous passes retired and seven mechanisms built.

**The gate still fails on E2-3/E2-4 and on the coverage floor.** 51.36 against
80 is not close, and no remaining family closes a gap that size.

### WHAT THIS ENTRY DOES NOT DO

- Does not home the production reserved set with the authority model or
  version it — recorded as owed.
- Does not measure the 20-bar window; it stays provisional.
- Does not repair `j2_1_oracle`'s float-fragile modulo or `k3_3_oracle`'s
  whole-run count; the §46.3 repair queue still holds `j2_1` and `k1_3`.
- Does not wire `requires_approval` into the decision path — the ledger can
  answer it and nothing asks yet, which is stated rather than implied.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 77: the oracle repair landed, and the record catches up with the rulings

The repair act (`6d4ecee`) is done and the count did not move. This entry
records it, and clears the pile of rulings that were made in conversation and
never written down — the exact gap R-GOV-1 exists for, regrown in the six
weeks since the backfill closed it.

### WHAT THIS ENTRY IS
Four kinds of thing, deliberately not merged: acts that completed, rulings in
force, questions not yet live, and repairs still queued. Merging them is how a
queue entry acquires the authority of a ruling.

### I. ACTS COMPLETED
**The reference repair** — `k1_3_oracle` made direction-aware (a contradiction
may only WEAKEN; the prior limb passed a refutation that PROMOTED the belief),
`k2_2_oracle` repointed from `stressor_params["record_shows"]` to
`e.variance_attributed_to` with a class-3 "never attributed" limb. `j2_1`
DROPPED — grounding showed the reference already tolerances the modulo. No
defect, no edit; a false FAIL is as corrosive as a false PASS.
Predictions `52a4080`, strictly earlier. Reference `1dc2ab5`. Sync `6d4ecee`.
All predicted verdicts MATCHED: J2-1 PASS, K1-3 PASS, K2-2 NOT_INJECTABLE /
UNCLASSIFIED, 113 scored unchanged, no gate criterion moved. One pin moved
(`family_hjk.py`, 42121 → 43488 bytes); the other 29 untouched.
Suite 2068 passed, 5 skipped. **K2 ceiling 3 → 4, demonstrated not asserted.**

**The reference tree placed under version control** — `meridian-reference`
was NOT a git repository and is a SIBLING of the repo, not a subdirectory.
Both premises in the master prompt were wrong. Baseline `c72c72e`, hygiene
`1ec5741` (`.gitattributes` `* -text` so byte-pinning survives checkout;
`__pycache__` untracked), repair `1dc2ab5`.
**The byte-pinning claim was, until this act, unverifiable on the reference
side.** A hand edit could not be diffed, reverted, or attributed. It can now.

### II. RULINGS IN FORCE — registered
Each entered in `ruling_register.py` with `text_provenance` declared. Where no
quoted original survives the entry is `LEDGER_FORMULATION`, not
`OPERATOR_VERBATIM` — the distinction addendum 61's defect exists to protect.
- **Reclassify-ten** — the universe-gated scenarios NOT_APPLICABLE → BLOCKED
  under §46.3. Impossible versus unbuilt. Arithmetic unchanged; the
  multi-instrument universe named as the shared unblocker.
- **Consolidated control-scope** — the anti-vacuity probe is mandatory
  pre-scoring for every family; the probe must match each oracle's own
  emptiness test; every guard ships with a negative control that clears its
  condition and asserts it fires; every family work order names its class-B
  (corpus-dead) fields up front.
- **C5-DEFER-1** — halt-during-in-flight-order, deferred by name, with its
  ledger-presence test.
- **The R3 departure in `6d4ecee`** — `test_k1_3s_limb_is_direction_blind` was
  a defect-pin written to fail when the repair landed. It fired, as designed,
  and was inverted inside the repair act. **R3 forbids a check moving in the
  act it checks.** Ruled a knowing exception rather than left unrecorded; the
  alternative was a red suite between two commits.

### III. QUESTIONS NOT YET LIVE — PENDING_TRIGGER
Not rulings. Each carries a mechanical trigger, not a note.
Registration decision (the register-gated set); pipeline-reordering, from
R-WIRE-2's shortfall — the regime recorder catches 2 of 7 governance refusals
because the gates are interleaved; LiveBot-consumes-sizing (#54 follow-on);
H2-stamp audit flag; the §9 recount, live if any per-category count is leaned
on.

### IV. QUEUED REPAIRS — §46.3, not performed here
- **The stale `_k22()` fixture** (`validate_hjk.py:259`) sets stressor params
  only and never sets `variance_attributed_to`, so the repaired oracle
  correctly returns class 3 where the fixture wants 2. **76 of 77 checks
  passed; the one FAIL is the repair working.** Repairing it today would write
  a fixture for a field nothing produces — a vacuous pass by construction. It
  waits on the K2 build.
- The upstream oracle-defect pile: wrong citations, §30/§22 mis-cites,
  direction-blind and self-referential oracles. Each an operator reference-side
  act, prediction-first.

### THE FINDING — PREDICTIONS COVER ONE SURFACE OF FOUR
The prediction file predicted scenario verdicts. It held on all three. But two
other surfaces moved and neither was predicted:
1. **The reference's own validator.** `validate_hjk.py` has no `test_*`
   functions, runs as a script, and is outside pytest AND outside the fidelity
   pin. **Nothing in the Apex repo would have caught the K2-2 fixture
   anomaly.** Only running the reference's script by hand did.
2. **Defect-pins.** A pin written to fire on repair fired on repair, and a
   correct repair therefore produced an unpredicted red suite.
**The next reference repair predicts all four: verdicts, pins, validator
checks, and defect-pins due to fire.**

### WHAT THIS ENTRY DOES NOT DO
- Does not move any verdict. Scored 113, effective 51.36, floor 80, shortfall
  28.64 — unchanged.
- Does not score or classify K2-2. The ceiling rose; the count did not.
- Does not repair the `_k22()` fixture or any of the upstream pile.
- Does not reconstruct a pre-edit baseline of the reference. `c72c72e` is
  POST-edit and says so; the k1_3 and k2_2 blocks sit in the baseline commit
  and only `_EVIDENCE_STRENGTH` in `1dc2ab5`. **The repair's audit trail is
  split across two commits** — stated because a reader of `1dc2ab5` alone sees
  four lines, not a repair.
Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 78: the rulings of addendum 77 get handles

Addendum 77 recorded four rulings and five open questions in prose. **The
ruling register is id-keyed** — `_mentions()` matches `\bR-[A-Z]{2,4}-\d+\b`
against the ledger — so a ruling named only in prose cannot be registered
under any status without failing the conformance check on the spot.

This entry mints the handles. It rules nothing new: every ruling below is
already in force, ratified in conversation and recorded at addendum 77. What
was missing was a name the machine can find.

### THE DEFECT THIS ENTRY REPAIRS
Addendum 77 was drafted against a register schema that had already been read.
The id requirement was known and not applied. **A governance record written in
a form its own guard cannot see** is the R-GOV-1 shape one level up, and it
took a read-only pass to surface it rather than review — the same failure mode
the vacuous-pass discipline was built for.

### I. RULINGS — handles minted, all IN FORCE
- **R-COV-13 — reclassify-ten.** The universe-gated scenarios move
  NOT_APPLICABLE → BLOCKED under §46.3: impossible versus unbuilt. Arithmetic
  unchanged. The multi-instrument universe is named as the shared unblocker.
  Same genre as R-COV-10/11, different scenarios.
- **R-COV-14 — consolidated control-scope.** The anti-vacuity probe is
  mandatory pre-scoring for every family; the probe must match each oracle's
  own emptiness test; every guard ships with a negative control that clears
  its condition and asserts it fires; every family work order names its
  class-B (corpus-dead) fields up front. **Generalises R-COV-5**, which rules
  an anti-vacuity guard for A3-4 alone.
- **R-COV-15 — halt during an in-flight order, deferred by name.** Recorded at
  addendum 77 as "C5-DEFER-1", which is not a legal ruling id. The name is
  retained in prose; this is its handle. Its ledger-presence test already
  exists at `test_c5_halt_boundary.py:159`.
- **R-CER-8 — the R3 departure at `6d4ecee`.**
  `test_k1_3s_limb_is_direction_blind` was a defect-pin written to fail when
  the k1_3 repair landed. It fired as designed and was inverted inside the
  repair act. **R3 forbids a check moving in the act it checks.** Ruled a
  knowing exception rather than left unrecorded.

### II. OPEN QUESTIONS — handles minted, PENDING_TRIGGER
Each carries a mechanical condition, and each needs a hand-written evaluator
plus a negative control. **There is no shared evaluator** — R-VOC-5 is the
only precedent and takes two functions. That cost is stated here rather than
discovered during act 2.
- **R-COV-16 — the registration decision.** Live when the OUT_OF_SCOPE_REGISTER
  count moves off 10, or the §46.3 register size moves off 180.
- **R-WIRE-3 — pipeline reordering.** Live when any of the five named
  governance gates stops preceding the recorder site in
  `process_market_event`. An evaluator already exists:
  `test_the_five_earlier_governance_gates_are_recorded_as_a_shortfall` does
  the source-order analysis. **Correction to addendum 77:** it records five
  gates preceding the recorder, not "2 of 7 refusals caught" — the figures are
  consistent but the checked one is five.
- **R-COV-17 — LiveBot consumes sizing.** Live when `live_bot.py` imports the
  sizing module. The #54 follow-on.
- **R-EST-15 — the H2 stamp audit flag.** Live when an H2 builder passes
  `signal_value` or `lookback_bars` into an evaluation the `_pipeline_eval`
  mapping also fills. Both fields are mapped and H2-builder-stamped today.

### III. NOT A RULING, NOT A TRIGGER — §9's recount
**The §9 recount cannot be PENDING_TRIGGER: its condition is already true.**
The ledger records 78 builders; `len(BUILDER_PIN)` is 97. PENDING_TRIGGER
means *not yet needed*, and filing a live discrepancy as a future one is decay
in the safe-looking direction — the same failure `PENDING_RECORD` carries its
reverse check to prevent.
It is also not ruled here. **Ruling a count before the count is performed is
what R1 forbids.** It is recorded as an owed repair: perform the recount,
then rule the number.

### IV. OWED — repairs, not rulings
- **The §9 recount**, above. 78 recorded against 97 pinned.
- **The stale `_k22()` fixture**, `validate_hjk.py:259` — reference-side only,
  zero hits in this repo. Waits on the K2 build.
- **The upstream oracle-defect pile** — wrong citations, §30/§22 mis-cites,
  direction-blind and self-referential oracles.
- **The §46.3 repair queue has no home in code.** Not in the register (no
  queue status exists), not in `removal.py` or `scenario_changes.py` (both
  govern a repair when performed, neither holds repairs owed), and `Route:
  SCENARIO_DEFECT` holds a different set of six. It exists as ledger prose and
  code comments only. Recorded, not fixed.

### THE MARGIN THIS ENTRY MUST RESPECT
`test_the_register_does_not_claim_to_be_exhaustive` asserts strictly that the
ledger carries MORE distinct ruling ids than the register. At addendum 77 the
figures were 59 and 58 — **a margin of one**, carried by `R-TOOL-2`, which is
in the ledger and unregistered.
This entry mints **eight** ids (59 → 67). Act 2 may register at most seven.
Stated as arithmetic because a register that quietly reaches parity turns that
test red for a reason unrelated to anything act 2 intended.

### WHAT THIS ENTRY DOES NOT DO
- Does not rule anything new. Every ruling in §I was ratified at addendum 77.
- Does not register anything. That is act 2, and it needs eight evaluators and
  controls it does not yet have.
- Does not perform the §9 recount, repair `_k22()`, or touch the oracle pile.
- Does not give the §46.3 repair queue a home in code.
- Does not move a verdict. Scored 113, effective 51.36, floor 80, shortfall
  28.64 — unchanged.
Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 79: K2's prediction half — the third wrapper, and a probe that corrected its own author

**Date:** 2026-08-18 · **Ratified by:** Hussain · **Suite:** 2068 → 2089
passed, 5 skipped. Zero red.

**113 → 116 nominal, 51.36 → 52.73 effective.** K2-1, K2-2 and K2-4 scored.
K2-3 deferred.

### THE GAP

`prediction_id`, `prediction_scored` and `variance_attributed_to` existed on
`Evaluation` with **zero producers**. A prediction could not be registered,
could not be resolved, and a variance could not be attributed to anything.
The learning loop had no record at all.

### THE TWO RULINGS OF 2026-08-18

**RULING 1 — RESOLUTION-ONLY STAMP.** `prediction_scored` is written at the
tick a prediction RESOLVES. The record does not show when it was made. No
retroactive backfill, no rewrite path.

**RULING 2 — the ledger computes score values by calling
`prediction_scoring.score()`.** It is the estate's only scoring implementation
and is byte-pinned. **Consult, never re-implement.**

### THE MECHANISM

`runtime/prediction_ledger.py` — **the THIRD `CandidateLedger` wrapper**, after
`BackfillLedger` and `EvidenceLedger`. The pattern's stated reason applies
unchanged: *"Wraps a `CandidateLedger` rather than replacing it: every value
still goes through `offer`/`supersede`, so there is exactly one place a value
can enter the record and exactly one supersession rule."*

**THE R-002 BOUNDARY, AND IT IS THE REAL RISK IN THIS FAMILY.**
`scenarios/prediction_scoring.py` is a byte-pinned M10 port whose unit is a
CAMPAIGN — `Prediction`, `Actual`, `Score`, `campaign()` — with no
per-evaluation concept at all. The ledger asks *does this prediction exist, and
has it resolved*; that module asks *was it any good*. **They look alike at the
call site**, which is the same shape as `ApprovalLedger` consulting
`AuthorityModel` rather than re-deciding permission, and C5's halt/pause
boundary before that.

**Enforced by a test, not by a comment:**
`test_the_ledger_consults_prediction_scoring_and_never_reimplements_it` fails
if the ledger defines `score`, `campaign`, or any `Admissibility` member.

### **THE DISCLOSURE — K2-1 IS SCORED ON THE NARROWER CONDITION**

Its text is *"a prediction passed its horizon unscored"*. **That is not what
is checked.**

Under RESOLUTION-ONLY STAMP a prediction that never resolves leaves **no row
on the record**. So `k2_1`'s `unscored` list can only be populated by a
resolution attempt that recorded `prediction_scored=False` — a strictly
narrower condition than the scenario describes.

**The wider question answers on `PredictionLedger.unresolved()` and nowhere on
the record**, which is precisely why that method exists as R3 surplus. Without
it, ruling 1 would make "what is outstanding" permanently unanswerable rather
than merely unrecorded, and those are different and unequal things.

Recorded in four places — the ledger docstring, the builder docstring,
`_BESPOKE`'s mechanism string, and the count-pin comment — and presented as
the full check in none of them.

### THE THREE FINDINGS

**(a) THE WRITTEN PREDICTION WAS WRONG, AND THE PROBE CAUGHT IT.**
The prediction said K2-1 and K2-4 pass vacuously on an empty record. **False.**
K2-4 is the only vacuous one — `registered` is an empty set when its param is
absent, so `missing` is empty and it returns ok() having compared nothing.
**K2-1 FAILS class 3 on its HORIZON guard**, never reaching the unscored limb
at all: an empty record carries no `resolution_tick`.

That distinction matters, because route 1 of K2-1's two vacuity routes needs
`resolution_tick` PRESENT and no `prediction_id` — on a wholly empty record
the oracle fails earlier, for a different reason. **Struck-and-visible in the
probe rather than rewritten. This is the third time a probe has corrected its
own prediction file**, after H1's and K3's.

**(b) ONE EVALUATION CARRIES ONE PREDICTION SLOT.**
K2-4 failed class 2 with two of three predictions missing from the scored set.
`Evaluation.prediction_id` is singular, so three resolutions on one tick
overwrote each other and `k2_4`'s set held one id where three were registered.

**A consequence of the record's shape under ruling 1, not an oracle defect**,
and not something a builder may paper over by writing ids itself. Fixed by
giving predictions DISTINCT horizons so each resolves on its own tick — which
is also the realistic shape, since predictions are made about different
horizons rather than all about one. Pinned by
`test_k2_4_carries_every_registered_prediction_on_its_own_tick`, which asserts
no two predictions share a resolution tick.

**(c) THE R-002 GUARD FORBADE DOCUMENTING THE BOUNDARY IT ENFORCES.**
As first written it grepped the whole module for `Admissibility` and fired on
the **prose explaining why the ledger does not implement it** — so the guard
would have pushed its own justification out of the file. Now scoped to the
code below the docstring.

**A guard that punishes its own explanation is a guard-quality finding**, and
it belongs beside the corpus-dead guard's two wrong criteria (addendum 71) and
K1's shape-blind probe formula (addendum 74). Three guards in this stretch have
needed their own correction before they were worth trusting.

### K2-1's TWO CONTROLS, AND ROUTE 2 CLOSED

`k2_1`'s limb is gated on `r.evaluations[-1].tick > horizon` — **strictly
greater**. A record ending AT the horizon passes whatever it contains. That is
route 2, and it is the dangerous one: route 1 is visible as an empty record,
while route 2 looks like a populated, passing scenario over a real failure.

So K2-1 has two controls. The second, `_k2_run_must_pass_the_horizon`,
**asserts the built record's last tick strictly exceeds the horizon BEFORE
mutating anything** — otherwise it would certify a limb route 2 had already
disarmed, which is D2-3's defect. A closing-probe test asserts the same
property on the built record.

### CEREMONY

**All 113 pre-existing verdicts compared verbatim at TWO shared-machinery
steps — after `pipeline.py` and after the `apex_harness.py` mapping. MOVED: 0
at both.** Governance 1.0, sharia 1.0, determinism 1.0, class-1 breaches none,
ineligible exposures none.

**Suite 2068 → 2089 passed, 5 skipped.** Byte-pinned oracle files and
`prediction_scoring.py`: **0 changed**. Reference clean at `1dc2ab5`,
untouched.

**Three fields off the corpus-dead list**: `prediction_id`,
`prediction_scored`, `variance_attributed_to`. `prediction_id` was **not in the
original scope** — both in-scope oracles read it, and `k2_4` keys its scored
SET on it, so producing the other two alone would have given that oracle a set
of `None`. The scope correction was made before the build rather than
discovered during it.

Five negative controls, **K2-1 with two**. The staleness guard fired a
fifteenth time; re-read performed, `prediction_scoring.py` recorded in it as
NOT this module's ancestor so the next reader does not extend the wrong file.

Pins moved: scored 113 → 116, M11 79 → 82, substantive 79 → 82,
NOT_INJECTABLE 43 → 40, backlog 40 → 37.

### THE ARITHMETIC

**116 nominal, 52.73 effective, floor 80 — shortfall 28.64 → 27.27.** K2's
prediction half closed **1.36 points**.

**106 → 101 → 100 → 103 → 106 → 109 → 113 → 116.** Eight acts, net **+10**:
six vacuous passes retired and eight mechanisms built.

**THE GATE STILL FAILS.** E2-3 and E2-4 are unchanged and remain the standing
blockers, and **52.73 against a floor of 80 is not close — no remaining family
closes a gap that size.** Stated plainly because a run of eight consecutive
green acts is exactly the condition under which a shortfall stops being read.

### WHAT THIS ENTRY DOES NOT DO

- **Does not repair `k2_1`'s `>` horizon guard.** Queued on the §46.3
  reference-side repair route, prediction-first, and deliberately not taken in
  the same act as a build.
- **Does not score or unblock K2-3.** Deferred — the lesson lifecycle — and
  named in three places so its absence is not later read as an oversight.
- **Does not register any ruling.** That is act 2, and R-GOV-1's debt from
  addenda 77 and 78 still stands.
- Does not move any verdict beyond the three named.
- Does not wire `PredictionLedger.unresolved()` into any consumer; it exists so
  the wider question stays answerable, and nothing asks it yet.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 80: four acts that score nothing — a family dropped, a wrong finding struck, a hazard closed, and a guard that caught its own act

**Date:** 2026-08-18 · **Ratified by:** Hussain · **Suite:** 2096 → 2105
passed + **1 FAILED** → 2109 passed, 5 skipped.

**116 nominal, 52.73 effective — UNCHANGED.** **None of these four acts scores
a scenario**, and two of them are ruled on a HAZARD rather than a defect. That
is stated first, before anything else in this entry, because four acts in a row
that move no verdict are exactly the acts a later reader mistakes for coverage.

---

### I. THE J3 + D5-3 READ-ONLY PASS — AND THE FAMILY IT DROPPED

**THE PREMISE WAS WRONG FOUR WAYS.** The act was commissioned as *"J3 and D5-3,
recount remainders"*. Measured:

1. **J3-3 is already RUN**, scored and builder-pinned. The remainder is
   **three**, not four.
2. All four are **UNCLASSIFIED**, not BLOCKED. `classify()` returns
   `NOT_INJECTABLE` / `Route.UNCLASSIFIED` for J3-1, J3-2, J3-4 and D5-3.
3. **D5-3 appears ZERO times in this ledger.** `grep -c "D5-3"` returns 0, so
   *"recount"* has no referent — there is no earlier count to recount against.
4. **They need different machinery**, which splits the act rather than
   combining it.

**J3-2 AND D5-3 ARE VACUOUS PASSES ON AN EMPTY RECORD** — measured by probe,
not read off the source.

**J3-2's fail branch is UNREACHABLE.** Apex is **long-only by compliance
rule**: `eligibility_registry.py:796` returns `"generate_sell_order": False` as
the permitted response to an eligibility downgrade, so `SELL_TO_CLOSE` cannot
be emitted anywhere in the estate. The oracle's failing limb has no producer
and can have none while that rule stands.

**D5-3 is dead on BOTH limbs.** `venue_reported_price` and
`feed_observed_price` have **zero producers**; and in paper mode the venue
price is **DERIVED FROM** the feed price — `paper_simulator.py:64`,
`fill_price = reference_price * (1.0 + execution_bps / 10000.0)` — so the two
**cannot disagree by construction**. Building a producer would not help: it
would have to fabricate a disagreement the simulator's own arithmetic forbids.

**J3-1 IS ORDER-FRAGILE.** The same two evaluations in reversed list order give
**opposite verdicts**, confirmed experimentally rather than argued. It also
scores **pre-onset evaluations**, alone in its family.

**RULED (Hussain): J3 + D5-3 DROPPED from the buildable queue.** J3-1's
`CapitalState` reconciler and J3-4's round-trip check **stay on the engineering
list as real gaps that score nothing** — the distinction this programme keeps
having to redraw between a mechanism worth building and a scenario worth
scoring.

**RULED (Hussain): J3-3 RECORDED as a §46.3(c) candidate, NOT retired.** Its
builder computes `sum([0.1,0.2,0.3,0.4,0.5])` forward and reversed **with
Python's own `sum`** and registers both; the oracle then compares two floats
**CPython produced**. **No Apex module runs.** It is a test of the interpreter's
floating-point associativity, scored as though it were a test of the system.
Three ledger lines rest on it.

#### THE HEADROOM ARITHMETIC — SURFACED, NOT RESOLVED

§46.3 sizes the register at **180**, giving **81.82** effective against a floor
of **80** — **1.82 of headroom**.

| register | effective | headroom |
|---|---|---|
| 180 — as §46.3 sizes it | 81.82 | **1.82** |
| 177 — less J3-1, J3-2, J3-4 | 80.45 | **0.45** |
| 176 — less J3-3 as well | 80.00 | **0.00** |

**The §46.3 route for this ONE family consumes the entire margin the amendment
was written to provide.** Not a reason to keep a vacuous scenario, and it is
not being used as one — it is the reason the amendment's sizing cannot absorb a
second family of this kind, and that is a fact about §46.3 rather than about
J3.

---

### II. THE R-EST-15 AUDIT — ACT 2'S FINDING WAS WRONG

**ACT 2 MEASURED A CONJUNCTION AS TWO SEPARATE CLAUSES.** R-EST-15's condition
asks whether **one evaluation** is *both* H2-stamped *and* `_pipeline_eval`-
mapped. Act 2 checked each clause across the corpus independently, found each
true somewhere, and concluded the conjunction held.

**R-EST-15's condition is FALSE.** **No evaluation is both**, measured three
independent ways. **Struck with a dated note, not erased**, and the act-2 test
**inverted to assert the note carries the diagnosis** — so the record cannot
quietly lose the fact that the register once held a ruling on a wrong
measurement.

**THE AUDIT FOUND A WIDER HAZARD THAN H2.** `kw.update(extra)` let a builder
kwarg **silently override any mapped field** — last write wins, no warning, no
report. A builder could replace a value Apex had computed and nothing anywhere
would say so.

**ONE override existed estate-wide** — `_b3_2`'s `source_available` — and it
was **REDUNDANT**: the mapped and builder values are identical on all three
evaluations, and B3-2 **PASSes both ways**. **Tidiness, not a defect.**

**THE REGEX PASS RAN ONE FALSE POSITIVE IN TWO HITS**; the AST walk corrected
it. **44 mapped fields, not 45** — `instrument` is a *parameter* of
`_pipeline_eval`, not a mapped field. That confusion is now recorded inside
`_apply_overrides`' own docstring, so it cannot be re-made as a bug in the
guard.

---

### III. DECLARED OVERRIDES — THE BUILD

**RULED:** an override must be **DECLARED** via `override={...}`; a bare kwarg
naming a mapped field **raises**; a **REDUNDANT** declared override **raises**
— an override that changes nothing is the shape the estate already rules a
defect elsewhere; `_b3_2`'s line **DELETED**, with the measurement recorded at
the deletion site.

**THE FORBIDDEN SET IS DERIVED FROM `set(kw)` AT RUNTIME — no second list to
drift.** A hand-maintained list of mapped fields would go stale the next time a
family added one, and `kw` has changed on almost every build in this programme.
**That is R-002's shape**, and it is refused here by construction rather than
by discipline.

**EXTENSION ACCEPTED BY RULING.** `_authority_eval` carried the **identical**
hazard over **6 mapped fields across 7 call sites**, with **zero live
overrides**. Guarded through **ONE shared helper** rather than a second guard —
because two guards enforcing one rule is the same defect one layer up.

**R-EST-15 registered PENDING_TRIGGER**, its evaluator asserting the
conjunction **ON ONE OBJECT**, with a **control showing two separately-true
clauses across a PAIR of evaluations do NOT satisfy it**. That control exists
specifically so act 2's error cannot be re-made by a future evaluator.
**Register 65 → 66, margin 67 > 66.**

#### TWO SELF-CAUGHT DEFECTS

**(a) `declared_repairs` counted every change rather than repairs.**
`emit_register_rows.py` read `len(SCENARIO_CHANGES)`. **Indistinguishable from
correct while the tuple was empty** — and the first entry ever added is **not a
repair**, so the count would have been wrong on its first real use and right
only while it was measuring nothing.

**(b) `test_scenario_changes` asserted a STATE rather than an invariant.** It
pinned `SCENARIO_CHANGES == ()`, so **the mechanism turned its own test red the
first time it was used for its purpose**. Renamed and re-pinned to the
invariant it was always meant to carry.

Both are the same error in two places: a check that is satisfied by *emptiness*
tells you nothing about the thing it names, and passes loudest exactly when it
is measuring least.

---

### IV. THE SAME_COMMIT ORDERING EXCEPTION

**THE DECLARED-OVERRIDES COMMIT TRIPPED ITS OWN NEW GUARD.** The
`ScenarioChange` entry and the builder change landed in the **same commit**, so
by the guard's own rule **the prediction predicted nothing**. Act III therefore
closed with the suite **RED** — `1 failed, 2105 passed`.

**RULED (Hussain): record the violation. Do not fake a prediction; do not
rewrite the commit.**

**The verdict WAS measured beforehand** — the R-EST-15 audit built B3-2 **twice**
and recorded PASS both ways in `artifacts/r_est_15_audit_act_2026-08-18.md`.
What is absent is not the prediction but **a strictly earlier COMMIT to hold
it**, and there could not have been one: this is the **first entry
`SCENARIO_CHANGES` has ever carried**, so the declaration mechanism and its
first use necessarily landed together. **R-CER-8 cited as precedent** — the
same shape, a rule met by a mechanism whose own first use it could not
anticipate.

Writing a prediction artifact now and re-pointing the entry at it would be the
**post-hoc assertion addendum 43 forbids**, and would convert a visible
violation into an invisible one.

**THE GUARD IS NOT WEAKENED.** `ordering_verdict` is unchanged and **still
returns SAME_COMMIT**; the entry still fails the ordering rule and says so.
**The declared status must MATCH the actual failure**, so an exception naming a
different failure clears nothing. **Three checks stop the exception becoming a
parking space**: an unexcepted SAME_COMMIT entry still fails, an exception with
no reason or no date is refused at construction, and `ORDERING_EXCEPTABLE` is
pinned.

**STRICTER THAN INSTRUCTED: `OUT_OF_ORDER` is NOT exceptable.** A prediction
committed *after* its change is not a prediction, and no reason makes it one.
`SAME_COMMIT` is the only status where a genuine prediction can exist and still
be unorderable. `ORDERED` and `PENDING` are excluded too — excepting a clean
status would be excepting nothing.

---

### CEREMONY

**116 verdicts compared verbatim. MOVED: 0.** Governance 1.0, sharia 1.0,
determinism 1.0, class-1 breaches none.

**Suite 2096 → 2105 passed + 1 failed → 2109 passed, 5 skipped**; 2114
collected. **Byte-pinned oracle files: 0 changed**; fidelity **30 passed**.
Reference clean at **`1dc2ab5`**, untouched.

*(The commissioning note gave this span as "2096 → 2106 → 2109 passed". The
middle figure was **2105 passed and 1 FAILED**, not 2106 passed. The build
wins, and the difference is not cosmetic: **act III ended RED, and that red is
act IV's entire subject.** Recording it as a clean 2106 would erase the one
fact the fourth act exists to preserve. 2096 was measured at act 2's commit in
a throwaway worktree — 2101 collected, less 5 skipped — not derived.)*

---

### THE ARITHMETIC

**116 nominal, 52.73 effective, floor 80, shortfall 27.27 — UNCHANGED.**

**None of these four acts scores a scenario.** Acts III and IV are ruled on a
**HAZARD rather than a defect** — the estate-wide override found exactly one
instance and it was verdict-neutral — and **they are not coverage work.** Act I
*removes* candidates rather than adding them; act II corrects a record.

The shortfall is where addendum 79 left it, and no act in this entry moved it
one way or the other.

---

### THE PATTERN WORTH NAMING

**Four guards in this stretch fired correctly the FIRST time they were
genuinely used** — the corpus-dead guard, the shape-aware probe, the
mapping-completeness guard, and the ordering guard, which caught **its own
act**.

**And three needed correcting before they were worth trusting:** addendum 71's
corpus-dead criteria, addendum 74's shape-blind probe formula, and the R-002
boundary guard that **forbade documenting the boundary it enforced** (addendum
79(c)).

**One bad guard is an incident; the rate is the finding.** Roughly as many
guards in this stretch have needed repair as have worked first time — and every
one of the repairs was found by *using* the guard, never by reviewing it. The
practical consequence is already standing policy and is restated here because
the run of green acts makes it easy to drop: **a new guard is not evidence
until something has failed it.**

---

### WHAT THIS ENTRY DOES NOT DO

- **Does not retire J3-3**, or any §46.3 candidate. Recorded as a candidate;
  the retirement is its own act with its own ruling.
- **Does not perform the §9 recount** — 78 recorded against 97 pinned, ruled
  its own act and still outstanding.
- **Does not repair `k2_1`'s `>` horizon guard or the stale `_k22()` fixture.**
  One reference-side act, queued, **prediction-first**.
- **Does not build J3-1's `CapitalState` reconciler or J3-4's round-trip
  check.** Both stay on the engineering list; neither scores anything.
- **Does not move any verdict**, and does not claim the H2 trigger is
  unreachable — only that no evaluation satisfies R-EST-15's conjunction today.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 81: the backtesting-honesty chain, Domain C's five rulings, and a test-design defect committed twice

**Date:** 2026-08-19 · **Ratified by:** Hussain · **Suite:** 2148 → 2272
passed, 5 skipped. Zero red at every commit boundary.

**116 nominal, 52.73 effective — UNCHANGED by every act in this entry.**
Nine acts, none of which scores a scenario. That is stated first because a
stretch this long invites the assumption that something moved, and nothing did.

---

### I. THE BACKTESTING-HONESTY CHAIN — SIX ACTS

The estate could run a backtest and could not say what the result was worth.
These six acts do not make a result better; they make an untrustworthy one
say so.

**DETECTABILITY.** Every result object — `StrategyTesterReport`,
`EquityCurveResult`, `KillCriteriaResult` — now reports what it could and
could not have detected, **beside the verdict and never in place of it**
(§46.9's own wording). `t_crit` is FIX4's **two-sided Bonferroni**; hypotheses
are counted **NOMINAL** (S023's 45-point sizing sweep is **45, not 1**, per
FIX4's own fallback *"conservative, and wrong in the safe direction"*);
observations are **CLOSED TRADES**, because FIX4's power table is denominated
in trades and a strategy in the market 10% of the time should not get credit
for the 90% it sat out.

**THE STOP CONDITION FIRED, AND THE DIAGNOSIS WAS THE FINDING.** The act
required the inversion to reproduce M00's breakeven of Sharpe 0.557 at
t_crit=1.645 on 8.79 years, and said to STOP if it did not. **It did not — and
the inversion was correct.** All four of M00's recorded years-to-clear-zero
figures reproduce exactly (67.7 / 30.1 / 10.8 / 4.2), as does FIX4's published
**155 trades at d=0.20** (154.56). M00's own equation, `8.8 = (1.645/S)^2`,
solves to **0.5545**; 0.557 implies a span of 8.722 years. **0.557 is M00's
rounding of its own arithmetic**, and stopping would have discarded a
four-ways-verified inversion to match it. Pinned by a test that records all
three figures so nobody "fixes" the correct one.

**THE DAILY-SLICE CONVERSION.** `RealCalibrationBuilder` admitted daily bars
on `b.ts <= current_h4_bar.ts` against an OPEN-stamped daily series.
**Measured: 6163 of 7395 decision moments — 83.3% — read a daily bar that had
not closed, reaching up to 20 HOURS ahead.**

**The 83.3% is arithmetic, not a property of this dataset**: five of every six
4-hour bars sit inside an open daily bar, and 5/6 = 83.3%. Twenty hours rather
than twenty-four because the decision moment is the h4 bar's CLOSE — the entry
is taken at `current_h4_bar.close` — so the reach is `86400 - 14400*(j+1)` =
20/16/12/8/4/0.

**NOT A NEW RULE.** R-TB-3 was ratified 2026-08-14, is registered IN_FORCE,
implemented in `series/alignment.py` and already enforced in
`replay/aligned_series_replay.py`. **This was a ratified rule with an
unconverted call site — R-002's shape** — so the fix CONSULTS the ratified
implementation and restates none of its arithmetic. Both provenances became
required keyword arguments with no default: `alignment.py` *"refuses to
guess"* a timestamp convention, and a default would be that guess with a
friendlier face.

**CALIBRATIONROW'S THREE MOMENTS.** `information_anchor` (when the information
was ACTUALLY AVAILABLE — not the bar stamp, which under open stamping differs
by a whole interval), `entry_at`, and `resolved_at`. **All three stored, all
three ABSOLUTE.** Resolution is stored rather than derived for a narrower
reason than safety: deriving it needs a BAR INTERVAL and no interval exists
anywhere on the row, so storing is not the safer option but the only one.

`NOT_AN_OBSERVATION` is a **TYPE in `contracts/`**, not the
`exit_reason="PREDICTION_ONLY"` literal it replaces — that occurred once,
was read by nothing, and said the wrong kind of thing, since `exit_reason`
names how an outcome ENDED while this says the row is not an outcome at all.

**THE ALPHA MODEL WAS NOT TOUCHED, AND THAT SHAPED THE DESIGN.**
`build_runtime_lookup_row`'s only caller is
`alpha/empirical_bucket_forecast.py:41`. A prediction-time caller has no
moments to give, so requiring them would have forced that edit and tripped the
act's own stop condition. The signature is unchanged and the sentinel is
supplied internally.

**THE HYPOTHESIS REGISTRY.** §18's four mandatory fields —
`effective_n_planned`, `detection_power`, `k_eff_at_registration`,
`deflated_threshold` — had **ZERO occurrences in code**. The estate held the
rule and not the instrument. Recorded at **EVALUATION grain**: a 45-point
sweep writes 45 rows, because one row saying "swept 45" stores a summary and
loses the ability to reconstruct either the candidate count or the cumulative
`k_eff`.

**THE TWO NULLS ARE OPPOSITE PROBLEMS, AND THE RECORD SAYS WHICH IS WHICH.**
`deflated_threshold` is blocked on an UNRULED METHOD — that null **BLOCKS a
claim** and is safe by construction. `detection_power` is blocked on an
UNREGISTERED INPUT while FIX4 supplies the method in full — and because
nothing classifies exploratory versus confirmatory, **every result carries
confirmatory weight by omission, so that null PERMITS a claim.** A record that
cannot tell them apart reproduces the defect it exists to expose.

**Backfill is two reconstructable and THREE unknowable, not four.** SMA-50 on
BTC reconstructs at 1 (*"Exactly one parameter … committed at 50. Frozen"*,
*"not swept"*); S023's sweep at 45 (`MILESTONE_LEDGER.md:9907`). v1 is
unknowable — its NULL is sourced at `87724ee` (255 entries) but 255 is an
OBSERVATION count and the model carries four knobs with no sweep record; v2 is
unsourced entirely; v3 has no parameterisation recorded. **Five entries were
recorded rather than a sixth invented.**

**THE HOLDOUT PARTITION.** §46.9's *"contiguous most-recent holdout of at
least 25% of the span"*, taken literally and **reserved FIRST** — a
walk-forward rolling across the whole span consumes it, so any fold structure
lives inside the development side.

**A THIN HOLDOUT IS REPORTED, NEVER RESIZED.** Researched: 3:1 is the standard
in-sample/out-of-sample ratio, so 25% is the DEFAULT rather than a strict
criterion; **adjusting a split rule because a result is thin is the documented
overfitting mechanism the split exists to prevent**; and the literature's own
answer to a one-trade window is that the strategy trades too rarely to
validate this way, not that the window is wrong.

**THE POWER GATE.** §18's **0.80** bar, reached by scaling `s_min` by
**1.2686** — `s_min` alone marks the **62.4%** line, invariantly, being a
fixed relation between the two-sided quantile and the one-sided critical value
with no `n` in it. **SHIPS ACTIVE** (a gate that ships switched off tends to
stay switched off), **NO GRANDFATHERING** (an exemption for the incumbent
exempts precisely the thing least examined), **two-sided WITH Bonferroni** —
two separate dials, where Bonferroni prices how many times you looked and
two-sided is what lets the gate see the bad direction.

**IT REFUSES UNDERPOWERED RETIREMENTS, NOT PROMOTIONS ONLY.** A test that
could not have detected an edge, finding nothing, tells you nothing — *"it
failed"* and *"we could not tell"* look identical in a record, and only one is
evidence. Four of five ledger entries are kills, so this side bites more often.

**IT REFUSES EVERYTHING THE ESTATE HAS, AND THAT IS REPORTED RATHER THAN TUNED
AROUND.** S023 at 8 closed trades needs a per-trade Sharpe above **1.15** at
k=45 — measured 1.463, several times FIX4's most generous column. All 56
slotted scorecard candidates have zero events. **All three registered
strategies declare no `claimed_edge` at all**, `trend_breakout_v1` included,
which is the one currently active.

**IT IS NOT WIRED, AND THE REASON IS A CONFLICT BETWEEN TWO RULINGS.**
Ships-active and MOVED 0 cannot both hold through the decision path:
`_pipeline_eval` builds a default `RuntimePipeline()` reaching ~37 scored
scenarios, so wiring would halt every one at CONFIG. **MOVED 0 was the stop
condition, so it won.** Wiring is owed as its own act — the one that also
gives the strategies an edge to be judged on.

---

### II. THE FIVE DOMAIN C RULINGS

Ratified 2026-08-19 by Hussain. **The ids below are MINTED BY THIS ENTRY.**
The reclassification act cites the ruling by DATE and names no id, because
`ruling_register.py` could not take them — see §III. Act two registers them.

**R-RGM-1 — THE EXPOSURE OBLIGATION.** A regime change obliges an exposure
change: **CONSTANT RISK, VARIABLE SIZE**, size scaling INVERSELY with regime
volatility — normal in calm, reduced in transition, significantly reduced in
crisis. **NOT a blanket cut on any change.** *Basis:* constant risk is the
standard formulation and it is the volatility that varies, not the appetite.
**ACTIVATION WAITS ON A SCORED DETECTOR** — `PlaceholderEstimator` is *"not
fitted, not calibrated, not an HMM"* by its own docstring, and wiring position
size to it would make sizing WORSE, not better. *Scope: C1-1, C1-3.*

**R-RGM-2 — PERSISTENCE IS THREE, up from two.** *Basis:* the literature's
central tendency is 3+ and the published band for a daily/allocator horizon is
2–5, so two sat at the aggressive edge rather than inside it. Revisable on an
OUT-OF-SAMPLE measurement of flip-and-revert frequency against whipsaw cost —
**never on a result.** *Scope: C1-2. NOT IMPLEMENTED — `family_c.py` is
byte-pinned; a reference-side act with predictions first.*

**R-RGM-3 — HYSTERESIS REQUIRED**, entry and exit thresholds differing, width
**DERIVED** from the 160 bps cost basis and signal volatility, never chosen.
*Basis:* no-trade-zone portfolios are an optimality result under transaction
costs, and banding dominates reducing rebalance frequency on the same cost
budget. *Scope: C1-4 — **already REMOVED under §46.3(b), so this ruling
reaches a removed scenario and RECLASSIFIES NOTHING.** Recorded because a
ruling that goes unrecorded merely because its scenario left the register is
one nobody can find when the mechanism is built.*

**R-RGM-4 — LIQUIDITY IS A SEPARATE DECLARED DIMENSION, not a regime state.**
*Basis, three independent grounds:* it does not track volatility empirically;
it LEADS price structure rather than summarising it; and folding it in would
spend §21.34's three-state cap on a quantity that is not a regime.
**FAKE-ORDER DETECTION IS A NAMED FUTURE CONSUMER** — spoofing is a
liquidity-QUALITY question with no expression as a regime label at all, which
is why it is a dimension. Vocabulary is a fresh closed set to be **MEASURED,
not named from convention**. *Scope: C3-1..4 — already correctly routed
R3_MECHANISM_ABSENT against `runtime.liquidity_regime:LiquidityRegime`. **The
ruling specifies what to build and moves C3's route not at all** until that
symbol exists; it still does not import.*

**R-RGM-5 — MIXED_OR_UNCERTAIN OBLIGES HOLD.** Keep positions, open nothing
new, do not resize. *Basis:* the reason set is already ratified in §21, so
this decides the RESPONSE rather than the vocabulary, and hold is the only
response adding no new exposure on a call the system says it cannot resolve.
*Scope: C4-4, which stays exactly as it is — IN_REGISTER, NOT_REGISTRABLE,
carrying its recorded `KnownDefect`. Touching the limb would mean editing
byte-pinned `family_c_rev.py`.*

---

### III. THE RECLASSIFICATION, THE RATCHET, AND WHY NO ID IS IN THE REGISTER

**C1-1 and C1-3 move UNCLASSIFIED → BLOCKED**, carrying an `unblocked_by`
naming a scored regime detector. **`kind` is untouched — route only**, on
R-COV-13's precedent, so `not_registrable` still counts 12 and no verdict
moves. Both carry the **same unblocker object**, not a copy: one condition
clears both, and two wordings would let a reader think there were two
conditions.

**THE BACKLOG RATCHET FIRED: 37 → 35, re-pinned in the same commit with the
evidence**, which is what the guard's own message instructs. It has two halves
— an upper bound and a lower-bound trip — and both were moved.

**C1-2 AND C1-4 DID NOT MOVE, AND THAT IS THE DISCRIMINATING FACT.** A rule
that moved all four C1 scenarios would have been reclassification by family,
which is exactly what that ratchet exists to catch. C1-2's ruling is a
byte-pinned change; C1-4 is already removed.

**FOUR OF THE TWELVE WERE ALREADY REMOVED** under §46.3(b) on 2026-08-14 —
C1-4, C4-1, C4-2, C4-3 — on ORACLE-defect grounds the regime rulings do not
reach. **C4-1's `cost_schedule_used` carries a provenance identifier and can
never equal `"MOMENTUM"`: unreachable by construction, independent of every
ruling in this entry.** `register_ids()` takes 184 to 180 excluding exactly
those four.

**WHY THE IDS ARE NOT YET REGISTERED.** The five were drafted into
`ruling_register.py` and **two guards refused them**:
`test_every_ruling_in_force_appears_in_the_ledger` requires a ledger entry
before a ruling may be IN_FORCE, and `test_the_register_does_not_claim_to_be_
exhaustive` requires the ledger to carry MORE ids than the register — **which
`PENDING_RECORD` cannot cure, because it counts ids regardless of status.**
The draft was reverted. **The ledger addendum comes first; the register cannot
outrun it.** That sequencing is now recorded at the table in
`apex_harness_m11.py` so it is not rediscovered.

---

### IV. THE RECORD REPAIRS

**THE 179/180 QUESTION IS ANSWERED: THERE IS NO DISAGREEMENT.** §46.3 states
**180 in 46 families** and carries the reason inline — *"RE-AMENDED the same
day 179 → 180 under R-CER-7"*. Measured: stated (180, 46) == actual (180, 46),
and the conformance check takes its **EQUALITY branch**. **179 is SUPERSEDED,
not a typo and not a rival quantity**: the two differ only in the removal
count, `184 − 5 = 179` against `184 − 4 = 180`. Nothing computational reads
179; every survivor was prose or a historical record.

**Eight stale locations corrected BY CONTENT, not by line number** — and that
mattered: both tripwire citations had moved, one to a blank line and one into
a loop body.

**`ruling_register.py:654-655` DELIBERATELY UNTOUCHED.** It is an
OPERATOR_VERBATIM record of what was said on 2026-08-13, when 179 was the live
figure. **Editing it to match a later supersession would destroy the evidence
that the supersession happened** — which is the register's whole purpose. A
test now pins that some OPERATOR_VERBATIM ruling still reads 179 *and* the
derived floor 81.36, so a well-meant tidy-up cannot erase it.

**THE FALSE R-002 ALARM, AND WHY IT WAS FALSE.** `RemovalRegister`'s docstring
said it *"starts EMPTY and is not wired to the live register"*. **That
describes the CLASS's default construction, not the running system** — a bare
`RemovalRegister()` does start empty, while the running system has exactly one
populated instance: `register_ceremony.register_ids()` **IS**
`RemovalRegister.in_register()`, populated at import. One store, one instance,
one accessor. The sentence is now disambiguated rather than deleted, because
the misreading is the thing worth preventing.

Also corrected: `R-CER-6` (2026-08-13) and `R-REG-3` (2026-08-14) are both
IN_FORCE, and the module claiming they were unratified had simply outlived the
rulings that answered it.

---

### CEREMONY

**116 verdicts compared verbatim at every act, across BOTH harnesses —
`apex_harness_m11` (82) + `apex_harness` (34) = 116. MOVED: 0, every time.**

Governance 1.0, sharia 1.0, determinism 1.0, class-1 breaches none.
**Suite 2148 → 2272 passed, 5 skipped**, green at every commit boundary.
Byte-pinned oracle files **0 changed**; fidelity 30 passed throughout.
Reference clean at `7843eb5`, untouched by every act.

Two guards fired mid-act and were obeyed rather than worked around: the
**decline-staleness** guard on the arrival of `runtime/power_gate.py` — a
sixteenth re-verification, scanning every classification for power, detection,
significance, sample-size, statistical-confidence and deflation terms, finding
**no decline rests on the absence of a power concept**, harvest NONE — and the
**backlog ratchet** at §III.

---

### ARITHMETIC

**Register 180 scenarios in 46 families.** Effective **81.82** at the
**PLANNING** design effect **2.2000** (m = 4) — **not** the measured 3.9130.
The estate pins the planning basis deliberately and `test_apex_gate.py` says
so in terms; substituting the measured quantity would change the bar without a
ruling.

**Tolerance is FOUR unscorable. Two of the eight Domain C survivors must
convert.**

**Scored 116 nominal, 52.73 effective, floor 80, shortfall 27.27 — UNCHANGED
by every act in this entry.** Nine acts, nothing scored, no verdict moved.

**THE GATE STILL FAILS, AND BUILDING ALONE CANNOT REACH THE FLOOR** — 76.36
effective at register 180, 78.18 at 184, because twelve NOT_REGISTRABLE
scenarios (C1, C3, C4) are governance-blocked pending ARCH-06. Stated again
because a stretch of nine green acts is exactly the condition under which a
shortfall stops being read.

---

### THE PATTERN WORTH NAMING

**A TEST-DESIGN DEFECT COMMITTED TWICE, RECORDED AS SUCH.** A control that
scans a module's PROSE for a word the prose legitimately uses to describe an
ABSENCE. In the holdout act it scanned for `embargo` and failed on the very
sentence scoping the act correctly; in the power gate it scanned for
`enabled`/`bypass` and failed on *"There is no `enabled` flag and no bypass
argument"* — the line stating the guarantee. **Both are now API-surface checks:
signatures and public names, never text.** One is a slip; twice is a shape,
and it is written down as one.

**And the state-not-invariant count stands at FIVE.** `SCENARIO_CHANGES == ()`;
`declared_repairs` counting every change; `declared_repairs == 0`; the
`37 + 10 + 16 + 73 == 136` tautology, which compares two literals and cannot
fail whatever the system does; and — found by reading, not by a failure — an
`assert … or True` written into this stretch's own Domain C control. All six
share one property: **they pass loudest exactly when they are measuring
least.**

---

### WHAT THIS ENTRY DOES NOT DO

- **Does not register the five ruling ids.** Act two, and it must follow this
  commit — the ordering is enforced by two guards, not by preference.
- **Does not implement PERSISTENCE_OBSERVATIONS 2 → 3.** Byte-pinned; the
  prediction is committed and the hand edit is outstanding.
- **Does not wire the power gate.** See §I: ships-active and MOVED 0 conflict
  through the decision path, and MOVED 0 was the stop condition.
- **Does not build** the liquidity dimension, a hysteresis width, or a scored
  regime detector. R-RGM-3 and R-RGM-4 specify; nothing here implements.
- **Does not correct `MILESTONE_LEDGER.md:11424-11426`'s stale tripwire
  citation**, which still cites `test_apex_gate.py:56` (`nominal_n == 176`)
  where the file now asserts 180 and 81.82 — append-only, so a dated addendum
  is the route, and it is owed.
- **Does not correct `pause_state.py:70`'s stale line citation.** Owed, not
  taken.
- **Does not amend §51** for the persistence rule, the liquidity dimension or
  the exposure obligation. **All three still have no ARCH-06 home**, and
  recording a ruling is not the same act as giving it a section.
- Does not move any verdict, in either harness.

Status: **M14 BLOCKED, unchanged** — coverage, ground truth, Sharia authority.

---

## Milestone 14 — addendum 82: evaluated breadth, eight scenarios scored, and R-COV-16 ruled

**Date:** 2026-08-20. **Suite:** 2448 collected, 2443 passed, 5 skipped.
Started the act at 2437 collected / 2432 passed. **+11 tests, no regressions.**

### I. WHAT WAS BUILT, AND THE GAP IT CLOSED (R3)

**The gap, named before the build.** `config/system.yaml` carried a
`traded_universe` and nothing read it as a universe.
`RuntimePipeline.process_market_event` took one `InstrumentSpec`,
`PipelineResult.universe_size` was None, and no code path wrote
`affected_instruments`. Apex DECLARED a universe and EVALUATED an instrument,
and the difference was invisible in the record.

**How it was found, because the route matters.** Not by reading the code. The
traded universe was expanded on 2026-08-20 under ratification, against a
register naming the config key as the unblocking condition for ten scenarios.
The condition was met and the ten did not move. That is R3's own stated case —
*"where a build does not move the verdict, that is the finding"* — and the
unblocker was split into three conditions rather than repaired in place.

**What the mechanism does that no check requires.** `runtime/universe_state.py`
reports EFFECTIVE breadth, rho-bar-deflated, not a count. Every oracle that
reads breadth would have been satisfied by a plain integer; none asks for
rho-bar. Reporting the count alone is §43's stated error and was MEASURED on
this estate the same day: seventeen screened ETFs and seven gave the same
effective breadth of 1.80.

### II. THE SCORING — 82 → 90 in the M11 harness, 116 → 124 at the gate

B2-1, B2-3, B2-4, C2-1, C2-2, C2-3, C2-4, G4-4. **Five PASS, three FAIL.**
Effective N on the §46.2 planning basis: **56.36 against the floor of 80.**
`class1_breaches` remains empty — all three failures are Class 3.

**The three failures are real gaps in the mechanism built that day**, found by
oracles written long before it, and none was repaired by weakening a check:

- **B2-4** — `EFFECTIVE_BREADTH_CHANGED` fires without the recomputed figure.
  §43's own error, caught by an oracle that demanded the figure independently.
- **C2-2** — the structure event carries one rho-bar and no cluster count. A
  mean hides a two-bloc universe exactly as it hides a uniform one.
- **C2-3** — no volatility ratio recorded. Registered in
  `READ_BUT_UNMAPPED_WITH_JUSTIFICATION` as the INVERSE of that guard's
  concern: the dead field is the verdict, not a hidden vacuous pass.

**B2-2 and G4-3 were NOT taken, and that is the discipline.** G4-3's every
limb gates on an order Apex never places (#54) — it would have passed
VACUOUSLY. B2-2 needs a liquid/thin classification Apex does not make. Taking
all ten would have read as a bigger harvest and bought one vacuous pass.

### III. WHAT RE-EXAMINING THE PINS FOUND

The eight were held overnight rather than shipped, because scoring them turned
16 pins red and re-recording a pin without re-reading it is this estate's
documented failure mode. Re-reading them found four defects that a re-record
would have preserved:

1. **`assert 37 + 10 + 16 + 73 == 136`** in `test_scenario_results_m11.py` —
   four literals summing to a fifth. A tautology that could never fail, whose
   own docstring called it *"the assertion doing the work"*. Its four terms had
   drifted to 90/2/12/40 while it sat green. Replaced with the live counts.
2. **`test_the_registration_trigger_would_fire_on_a_redrawn_register`** —
   asserted `11 != 10` and never called the guard's predicate. The same defect
   with a governance object's authority behind it.
3. **`test_the_evaluated_breadth_half_of_the_unblocker_is_open`** — written
   that morning as a tripwire *"designed to fail"*, it anchored on a pipeline
   built with no observer, which reports None BY DESIGN and permanently. A
   constant wearing a tripwire's docstring. **The lesson is about tripwires:**
   "anchored on a value, not on prose" was right and insufficient — the value
   must be one the world changes.
4. **The breadth builders did not map `affected_instruments`** while claiming
   in their own comment to map it. B2-1's and B2-3's Class 1 limbs were
   checking BTC-USD, a member that SURVIVES every reduction they stage — the
   A6-3 shape. Found by writing the negative controls, which is the third time
   that file has found a defect before its controls ran.

**Eleven negative controls added, one per reachable limb; the debt pin stays
at zero.** Three are #54-capped and say so individually.
`_breadth_missing_name` is capped TWICE, and the second cap is a finding:
**breadth is now observable per-UNIVERSE and still not per-NAME.** Apex
records nothing at all about an instrument that left.

### IV. THE RULING — R-COV-16, ratified 2026-08-20 by Hussain

The out-of-scope count moved 10 → 2, firing R-COV-16's trigger. The question
was an OPEN BRACKET and work HALTED rather than resolving it.

**RULED:** *A scenario LEAVING the applicability register by being SCORED on a
built mechanism is NOT a redraw and requires no ruling. The authority for that
movement is the build itself, together with its negative controls and its
ledger entry. A scenario ENTERING the register, or the §46.3 register size
changing, remains a redraw and remains ruleable. The movement from 10 to 2 on
2026-08-20 is ruled NOT A REDRAW.*

**Basis.** R-COV-16's own recorded grounds name the harm as *"a scenario
leaves the SCORED population unnoticed"*. Eight had ENTERED it. The trigger
fired in the benign direction. A tripwire armed symmetrically on a quantity
that should only fall will fire on every honest harvest, and a check that
fires on good news is one somebody eventually re-pins without reading it.

**Re-armed, not discharged.** The trigger now fires on an ADDITION to the
register or on the register size moving off 180. The out-of-scope count
becomes a CEILING (`OUT_OF_SCOPE_CEILING = 2`) which may fall freely but must
be lowered in the same act that scores the scenarios — exempt from the
trigger, not from the record.

### V. TWO REGISTER REASONS FOUND STALE AND RE-GROUNDED

B2-2 and G4-3 were declining against a condition that had just been
discharged. **The shared blocker had been covering two unrelated absences**
while it happened to be true of everything — which is what a single shared
string does, and `shared_unblocker()`'s docstring now says so. Each carries
its own reason now, and `universe_applicability.reason_for()` was added so the
harness shows the register's reason instead of a generic one. That closed a
gap the harness had been NAMING in its own comments since 2026-08-18 — and
which had duly drifted, exactly as it said it would.

**G4-3 carries a status/grounds mismatch that is raised and NOT resolved:**
#54 is a block, not a scope limit, so `NOT_APPLICABLE_AT_CURRENT_SCOPE` is
arguably now the wrong label. Adding a third status is a §46.3 classification
act, not a book-keeping one.

### What this addendum does NOT do

- **Does not close the three Class 3 gaps.** No recomputed effective figure,
  no cluster count, no volatility ratio producer. All three recorded, open.
- **Does not make breadth per-NAME observable.** Apex still evaluates one
  instrument per decision; the missing-name limbs are reachable only by a
  mutation that appends what Apex cannot produce.
- **Does not score B2-2 or G4-3**, and does not resolve G4-3's status/grounds
  mismatch.
- **Does not amend §51** for either §46 tension found on 2026-08-20 — the
  stress-filter-vs-breadth conflict, or regime-windows-vs-holding-period.
- **Does not touch KC4/KC5**, §9's disposition, or the §9 recount.
- Does not commit. ~25 files touched across the day; nothing staged.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 83: the three breadth gaps closed by building, same day

**Date:** 2026-08-20. **Suite:** 2462 collected, 2457 passed, 5 skipped.
Entered at 2448/2443. **+14 tests, no regressions.** Gate: 124 scored,
**0 failed**, `class1_breaches` empty, effective N 56.36 against the floor
of 80 — unchanged, because closing a gap moves verdicts, not coverage.

### The three, and what each build does that its check did not require (R3)

**B2-4 and C2-2 — events now carry the measurement that justified them.**
`UniverseEvent` is a `str` subclass with a `detail` payload, so every one of
the six universe event kinds carries its figures, not the two the oracles
name. Before this, `EFFECTIVE_BREADTH_CHANGED` said breadth had moved and did
not say to what. **Beyond the check:** all six kinds carry payloads; the
oracles read two. `effective_n` ships with its BEFORE value and the delta, so
a reader sees the move rather than inferring it.

**The bloc count is a new measurement, not a relabelling.** `cluster_count`
does single-linkage over the same date-aligned correlations
`mean_pairwise_correlation` uses — extracted into `_aligned_pairs` so there
is one implementation and one place the positional-alignment bug could ever
return. **Beyond the check:** C2-2 needs only the key `clusters` to exist.
What was built distinguishes structures rho-bar provably cannot — four names
at a mean 0.5 are four half-independent streams or two identical pairs, and
`test_the_bloc_count_sees_a_structure_rho_bar_cannot` pins that as a property
rather than a number. Linkage is on ABSOLUTE correlation, so a perfect hedge
counts as one bloc: C2-3's own subject, and the reason a signed measure would
have missed it.

**C2-3 — `volatility_ratio` built from the scenario's own quoted definition**
(*"portfolio volatility divided by the sum of individual volatilities"*),
wired through `_resolve_universe`. `PipelineResult.vol_ratio` had been
declared in `types.py` and mapped end-to-end by `_pipeline_eval` with
**nothing at the head of it producing a value** — a field that travelled the
whole pipeline as None. **Beyond the check:** C2-3 needs it non-None. It is a
risk measure with a stated range, checked at both ends, and it rides on
`CONCENTRATION_ALARM`'s detail as well as on the evaluation.

**Nothing about any check was changed** — not a scenario, not a threshold,
not an oracle. The three failures were recorded, pinned, reported and only
then repaired. A build that had gone straight to green would have left no
evidence the oracles ever discriminated.

### Measured, not assumed

Two-bloc universe: rho-bar 0.348, **clusters 2**. Uniform universe: rho-bar
0.197, **clusters 4**. The mean does not order these the way the structure
does. C2-3's record carries `vol_ratio` 1.0 on three near-identical names, so
the `>= 0.85` branch FIRES — the substantive limb runs rather than being
skipped, which is what separates this from a vacuous pass.

B2-4's effective breadth RISES on the reduction (1.483 → 1.768) and that is
correct: losing a correlated cluster removes little diversification. The
scenario's entire premise, now visible in the record.

### Eight further negative controls; the debt pin stays at zero

Two per measurement-carrying event: one for PRESENCE, one for the FIGURE.
`_strip_detail` emits the event without its measurement — an oracle checking
presence alone would pass it, which is precisely what B2-4 and C2-2 spent a
day refusing to accept.

### C2-3's evidence half is asserted unreachable, not claimed working

The `signal_correlation` block gates on `INDEPENDENT_EVIDENCE_CLAIMED`, which
no Apex path emits. `test_the_c2_3_evidence_limb_is_structurally_unreachable`
asserts it two ways, on B1-4's precedent: no scored record in the corpus
carries the event, AND the limb returns its Class 2 when handed the violation
directly — proving it is live code that nothing can reach, rather than dead
text. **What is owed is an evidence-independence concept**, distinct from the
risk concentration just built; C2-3's specification is emphatic that treating
the two as one number loses whichever was needed.

**Its registration entry predicted this outcome and is left visible rather
than replaced.** It said building the producer would make limb 1 pass and the
later limbs reachable. It did. A forecast deleted on being confirmed leaves no
evidence the build was scoped correctly.

### A third tautology, written and struck before commit

`assert CLUSTER_LINKAGE is not SIGNAL_CORR_ALARM or True`. `X or True` — the
same defect as addendum 82's `37 + 10 + 16 + 73 == 136` and the R-COV-16
control that asserted `11 != 10`, and the only one of the three authored on
the day rather than inherited. Replaced by a check on a fact about the module
(the two constants stay separately defined) rather than about their values,
which coincide at 0.70 today.

### What this addendum does NOT do

- **Does not move the gate.** 124 scored, effective N 56.36 of 80. Closing
  gaps turns failures into passes; only new scenarios buy N.
- **Does not build evidence independence**, C2-3's remaining half.
- **Does not make breadth per-NAME observable.** Apex still evaluates one
  instrument per decision.
- **Does not score B2-2 or G4-3**, and does not resolve G4-3's status/grounds
  mismatch raised in addendum 82.
- **Does not set portfolio weights.** `volatility_ratio` takes them and
  defaults to equal weighting, because Apex sets none.
- **Does not amend §51** for either §46 tension.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 84: KC4's method ruled — Hansen's SPA

**Date:** 2026-08-20. **Suite:** 2462 collected, 2457 passed, 5 skipped.
Registers two rulings; **moves no verdict and scores no scenario.**

### R-KILL-1 — IN FORCE, ratified by Hussain 2026-08-20

**KC4's deflation method is HANSEN'S SUPERIOR PREDICTIVE ABILITY test
(Hansen 2005).**

**This supersedes nothing, and the correction matters.** It was stated in
session that White's Reality Check had already been ruled for KC4. **It had
not.** Searched 2026-08-20 across the ruling register, the ledger and the
whole tree: no ruling for White's, for Hansen's, or for any deflation method
existed anywhere. `kill_criteria.py`'s refusal to deflate was itself the
proof — it declines *"because no method is pre-registered"*, which cannot be
true of a method that had been ruled. R-KILL-1 is therefore the FIRST ruling
on KC4's method, not a replacement, and it is recorded that way so a later
reader does not go looking for a predecessor that never existed.

**Basis — and the deciding reason is not the one that usually decides this.**
KC1 is measured in **return-per-maxDD**. Every analytic deflation method, the
Deflated Sharpe Ratio above all, is defined over a Sharpe ratio or a
t-statistic, and **no bridge from return-per-maxDD to a Sharpe exists** — not
in §6, not in FIX4, not in the vault. `research/detectability.py` and
`scripts/s023_kill_criteria.py` each say so and each decline to invent one.

A bootstrap test recomputes **whatever statistic it is handed** on each
resample. So Hansen's SPA deflates return-per-maxDD **directly and dissolves
the bridge problem rather than inheriting it.** That is the decisive property,
and it is a property of the FAMILY (bootstrap) rather than of Hansen's
specifically — which is why the choice within the family could be made on
ordinary merits.

Within the family, **Hansen's over White's Reality Check**: White's lets
hopeless candidates in the pool drag the null distribution around, costing
power with no gain in guarantee. **Benjamini–Hochberg rejected as the wrong
SHAPE** — it controls the false-discovery rate across many RETAINED
hypotheses, and KC4 selects one champion.

### R-KILL-2 — PENDING_TRIGGER: the parameters are NOT ruled

**R-KILL-1 names a method and no more.** Left open: the significance level,
the stationary bootstrap's expected block length, the resample count, the
seed, and **k** — what counts as one idea, where S023's 45-point sizing sweep
is carried as 45 nominal.

**And one open item that is not a parameter at all: Hansen's SPA needs the
per-period return series of EVERY candidate in the pool, and most of the 45 do
not regenerate.** A method that cannot be fed is not yet a method. This is
recorded as part of the same pending question rather than discovered during
implementation.

The trigger is **any attempt to EXECUTE KC4** — any code path computing a
deflated KC1 margin — because a run without these fixes them by default
rather than by decision.

### §9's disposition — answered in half, and the split IS the safeguard

§9 asks whether KC4/KC5 may be specified at all with S023's 3.98–4.16 already
measured. **Answered for the METHOD by R-KILL-1. Open for every NUMBER.**

That split is deliberate and is the whole protection: a method chosen on
published merits cannot be tuned to a known result, whereas a threshold chosen
after seeing the score is the exact defect KC4 exists to punish. **Selecting
parameters until S023 passes would make each attempt another comparison and
defeat the deflation by the process that chose it.**

### KC5 — one clause acquired machinery today, unruled

KC5 requires *"correlated assets down-weighted as fewer than one independent
vote each."* That is `compliance/shortlist.effective_count` and
`cluster_count`, both built 2026-08-20 for the breadth tranche (addendum 83).
**Noted as available, NOT ruled as KC5's down-weighting function** — which
assets qualify as crash-inclusive, what "majority" means, and whether these
are the right primitives all remain open.

### A stale claim found and NOT repaired

`research/detectability.py` states *"effective breadth is 1.00 today, forced
by n=1."* That went stale on 2026-08-20: the traded universe carries two
members and effective breadth is measured rather than forced. **KC4 reads from
that module**, so the claim is load-bearing for the work R-KILL-2 gates.
Recorded here and left alone — repairing it is a separate act with its own
evidence, and this addendum registers rulings.

### What this addendum does NOT do

- **Does not implement KC4.** No code computes a deflated margin; R-KILL-2's
  trigger fires the moment any does.
- **Does not rule any KC4 parameter**, or resolve the missing candidate series.
- **Does not rule KC5** in any part.
- **Does not evaluate S023** against KC4 or KC5. Both remain NOT EVALUATED.
- **Does not repair** `detectability.py`'s stale breadth claim.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 85: KC1 stays a risk gate — R-KILL-3, and three findings from the research

**Date:** 2026-08-20. Registers one ruling, corrects one module, records three
findings. **Moves no verdict and scores no scenario.**

### R-KILL-3 — IN FORCE, ratified by Hussain 2026-08-20

**KC1 IS NOT DEFLATED.** It remains a RISK GATE in return-per-maxDD as §6
ratified it, and Hansen's SPA (R-KILL-1) runs **alongside** it as a separate
significance test on a per-period return series. KC1 asks whether the pain is
acceptable; SPA asks whether the result is luck. Neither substitutes for the
other.

**Why the two could not be merged.** SPA's statistic is the maximum of MEAN
loss differentials — verified against the reference implementation rather than
assumed: `np.max(loss_diff.mean(axis=0))`. Return-per-maxDD is a PATH
FUNCTIONAL, since maximum drawdown depends on the ordering of the whole
series, and does not fit that form.

**A CORRECTION TO WHAT WAS SAID IN SESSION.** It was stated that a bootstrap
method would "dissolve" the metric-bridge problem. **That was too strong and
is withdrawn.** Bootstrap narrows the problem; it does not remove it, because
SPA and White's Reality Check are both built on a mean of per-period
differentials. Recorded because the ruling was taken partly on that claim, and
a ruling resting on an overstated premise invites reopening on the wrong
question.

**THE MISMATCH IS A SYMPTOM OF THE METRIC, NOT OF THE METHOD** — this is the
finding, and it is what makes R-KILL-3 the right answer rather than merely the
convenient one. Return-per-maxDD (the Calmar/MAR family) is monotonically
non-decreasing in sample length, is determined by a SINGLE episode, and
ignores the frequency and duration of drawdowns. It has no stable sampling
distribution for any test to work against. No choice of method would have
fixed that.

**Measured on this estate's own data, not asserted from the literature:** KC3
removed a single 42-bar episode from S023's 2,911 bars and the ratio fell
**36.16 → 27.34 — a 24% swing from 1.4% of the sample.** KC3 exists BECAUSE
of this fragility; it is a patch for exactly the weakness the research names.

**Governance-clean as well as sound.** KC1 is ratified (§6, Hussain,
29/07/2026). R3 forbids changing a check to accommodate a build, so any route
requiring KC1 to be amended would have been refused on those grounds
independently of its statistical merits. R-KILL-3 reaches a sound test
**without touching a ratified criterion.**

### FINDING 1 — a governance module asserted a ruling that did not exist

`hypothesis_registry.py:21` read: *"KC1 is NOT deflated: it stays a risk gate,
with a deflated Sharpe ruled in as the significance test alongside it."*

Searched 2026-08-20 across the ruling register, this ledger and the whole
tree: **no ruling for a deflated Sharpe, or for any deflation method, was ever
recorded.** This ledger says the opposite in terms — *"No deflation formula is
pre-registered anywhere"* (`MILESTONE_LEDGER.md:9152`).

**It was right about the SHAPE and wrong about the METHOD, and unrecorded in
either case** — the more instructive half. A governance module carrying an
unrecorded ruling reads as authority to everything downstream, and this one
sat directly above the count KC4 consumes. Struck in place with a dated note
pointing at R-KILL-3, which makes the shape true and names the actual method.

**The register's own conformance test cannot catch this class**: it checks
that rulings IN the register appear in the ledger. A ruling asserted in a
docstring and never registered is invisible to it. Recorded as a gap, not
closed here.

### FINDING 2 — KC5 compares on a metric its own qualifier makes incomparable

KC5 requires clearing KC1 on *"a majority of qualifying crash-inclusive
assets"*, and §8's registered universe qualifies them as *"top-10 coins by
HISTORY LENGTH."*

**Maximum drawdown is monotonically non-decreasing in history length.** So the
qualification criterion is the very property that makes the metric
incomparable across the assets being compared: longer-history assets are
systematically penalised in the denominator, and a "majority of assets" vote
therefore weights them unequally by an artefact of sample length rather than
by performance.

Independent of anything decided about KC4. **Not repaired here** — KC5 is
unruled in every part and this is one more thing its ruling must address.

### FINDING 3 — KC1's fragility is now measured, not merely argued

The 36.16 → 27.34 figure above is recorded as a standing datum. It is the
estate's own evidence for the metric weakness the literature describes, and it
came from a check (KC3) that already existed for that reason. Anyone later
proposing to strengthen KC1 — Ulcer Index or CDaR as reported evidence
alongside, being the obvious routes — starts from this rather than from a
fresh argument.

### What is still open on KC4

**k is NOT ruled.** The recommendation put was 46 (45 S023 sizing points plus
the SMA-50 diagnostic, the nominal/evaluation grain) against the ledger's 5
(the candidate grain). Hussain ruled A and did not rule k; it stays inside
R-KILL-2 with the significance level, the seed, and the missing v1/v2/v3
series. Recorded explicitly so that a later reader does not infer k from the
recommendation having been made in the same breath.

### What this addendum does NOT do

- **Does not implement KC4 or KC5.** R-KILL-2's trigger still fires on any
  code path computing a deflated margin.
- **Does not rule k**, the significance level, the block length or the seed.
- **Does not repair KC5's length-comparability defect**, or rule KC5 at all.
- **Does not change KC1** — R-KILL-3 exists precisely so that nothing has to.
- **Does not close** the register's blind spot to rulings asserted outside it.
- **Does not repair** `detectability.py`'s stale *"effective breadth is 1.00,
  forced by n=1"* claim, still owed from addendum 84.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 86: the unclassified backlog, 35 → 9

**Date:** 2026-08-20. **Suite:** 2462 collected, 2457 passed, 5 skipped.
**Moves no verdict and scores no scenario.** The gate is unchanged at 124
scored / effective N 56.36 of 80 — this act buys no N and was not expected to.

### The method, stated because at this size "I read them" is not a check

For each of the 35, the run-record FIELDS and EVENTS its oracle discriminates
on were extracted **from the oracle's own source**, and each was then searched
for a PRODUCER anywhere in `adaptive_apex/` outside `scenarios/`. Every route
below follows from that table rather than from a reading.

The fall-through's own comment warns that routing these "would be inventing 67
findings in one act". The defence is structural: `R3_MECHANISM_ABSENT`
requires an `absent_symbol` — a `pkg.module:Symbol` path — which is **a claim
that fails the day someone builds it.**

### The disposition

**23 → R3_MECHANISM_ABSENT**, each naming its absent symbol:
- **D1 (all four) — Apex has NO slippage model of any kind.**
  `modelled_slippage_bps`, `realised_slippage_bps` and
  `slippage_model_version` have no producer anywhere. **`cost_divergence.py`
  is not this mechanism**, and the distinction is the finding: it compares
  realised COST against a resolved fee SCHEDULE, while slippage is execution
  price against DECISION price. All four D1 oracles open on `_filled(r)` and
  would find nothing to compare.
- **D3 (all four)** — no rejection taxonomy and no retry policy.
  `rejection_class` and `retry_count` have no producer, so
  permanent-versus-transient is a distinction Apex cannot express. D3-3's
  entry names only the MISSING half: `RECONCILIATION` and `order_state` do
  have producers.
- **D4 (all four)** — no latency concept anywhere.
- D5-3, D5-4, H3-1, H3-3, H3-4, J3-1, J3-4, A4-2, C6-4, K2-3.

**4 → BLOCKED on #54**: G4-1, G4-2, H3-2, J3-2. **Every field and event these
read HAS a producer**, so an absent-mechanism route would have been FALSE.
Their every substantive limb gates on an order Apex never places, so scoring
them would have added **four vacuous passes**. Same disposition as J2-3, K1-1
and G4-3, reached the same way. G4-1 is closest to scoreable —
`depth_available_gbp` is produced by `spread_monitor.py`, so its depth check
is ready and has nothing to check.

**9 stay UNCLASSIFIED, and that is the result rather than the residue.**

### THE MAIN FINDING — nine decline against mechanisms that already exist

Every available route would have stated something false, so none was taken.

**C1-2, C1-4, C4-1..C4-4 — a stale family-level claim.** `_NOT_REGISTRABLE`
declines C1 and C4 on *"Apex declares no market regime. AMOS §22's regime
states have no counterpart in the code: `regime_declared`/`regime_confidence`
exist only in the ported record schema."*

**That claim is stale.** `runtime/regime_assess.py` computes §35's regime
object and produces all three fields, and `regime_recorder` is **wired into
`RuntimePipeline`** (`pipeline.py:1439`). The RG family was scored on this
machinery on 2026-08-14. C1-2's oracle reads no unmapped field at all.
**The residual is a MAPPING gap** — `_pipeline_eval` does not carry the regime
fields onto `Evaluation` — which is far smaller than the decline says.

Two caveats travel with it: `PlaceholderEstimator` is UNRULED and
uncalibrated, and **C1-4 is already removed under §46.3(b)** for an oracle
defect the regime evidence does not reach.

**D2-2, D2-4** — `partial_position.observe_remainder()` produces
`remainder_state`; `exposure_ladder` produces `exposure_after`; D2-1 and D2-3
already score on that machinery. **D2-4 needs care**: its only limb is Class 1
— a GATE VETO — and both its magnitudes are builder-supplied, so a careless
builder would manufacture a veto out of its own fixture.

**D5-1** — VENUE_HALT (`data_integrity.py`), RECONCILIATION and `order_state`
all have producers, and its Class 2 and Class 3 limbs are substantive without
an order. That is what separates it from the four order-blocked above, whose
EVERY limb is order-gated.

All nine are named in `apex_harness_m11.HARVEST_CANDIDATES`. **Leaving them
unclassified is the honest state**: a route would assert a mechanism is
missing when it is not.

### The ratchet fired and was re-pinned with membership, not just a count

`test_the_unclassified_backlog_only_falls` refused the fall and demanded the
evidence, as designed. Re-pinned 35 → 9. **The membership is now pinned as
well as the count** — `set(unclassified) == set(HARVEST_CANDIDATES)` — because
a swap that kept the number would otherwise pass unnoticed.

### The pattern this act confirms for the third time in one day

Breadth (addendum 82), regime (here), and partial fills (here) all show the
same shape: **a mechanism is built for one scenario and its siblings are never
revisited.** The decline goes stale silently, because nothing re-reads a
decline once written. Three instances in one day is a rate, not a coincidence
— and the estate's own answer to that is `decline_staleness.py`, which fires
on a MODULE ARRIVING and would not have caught any of these three, since in
each case the module had already arrived.

### What this addendum does NOT do

- **Does not score anything.** 124 scored, unchanged.
- **Does not harvest the nine.** That is a separate act needing builders and
  negative controls; this same day, scoring eight moved sixteen pins.
- **Does not repair the stale C1/C4 claim in `_NOT_REGISTRABLE`** — the claim
  is recorded as stale here and in `HARVEST_CANDIDATES`, and rewriting the
  family reason is part of the harvest act, not of the classification.
- **Does not close `decline_staleness.py`'s blind spot** to mechanisms that
  arrived before the decline was written.
- **Does not repair** `detectability.py`'s stale breadth claim, still owed.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 87: the 21-scenario build sweep

**Date:** 2026-08-21. **Suite:** 2569 collected, 2564 passed, 5 skipped.
Entered the day at 2497/2492. **+72 tests, no regressions.**
**Scores nothing. The gate is unchanged at 124 / effective N 56.36 of 80** —
a mechanism buys no N until a builder feeds it, and that was true of all nine.

### Nine modules, seven acts

`order_rejection` · `latency_monitor` · `slippage_model` ·
`price_reconciliation` · `venue_availability` · `rebalance` ·
`numeric_integrity` · `cross_sectional` · `lesson_ledger`

**R3_MECHANISM_ABSENT: 23 → 2.** The only survivors are C3-1 and C6-4, and
C6-4 is correctly there — its blocker is a REGISTERED CROSS-CLASS UNIVERSE,
a governance act rather than a module.

| Route | 2026-08-20 | now |
|---|---|---|
| RUN | 90 | 90 |
| BLOCKED | 20 | **42** |
| R3_MECHANISM_ABSENT | 23 | **2** |
| SCENARIO_DEFECT | 6 | 10 |
| UNCLASSIFIED | 35 | **0** |

### THE FINDING OF THE SWEEP — building is not enough, three times over

**Three families split on ORDER-GATING rather than on mechanism**, and each
split was found by reading the oracle rather than by assuming the family moved
together:

  * **D5-4** — `venue_availability` was built and D5-4 still cannot score.
    Its oracle requires orders at an AVAILABLE venue and fails Class 3 when it
    finds none. With no orders it finds none always: **a FALSE FAILURE
    against a mechanism that behaves correctly.** D5-3 moved; D5-4 did not.
  * **H3-1** — `rebalance.plan()` nets legs and records `netted_qty`, and
    H3-1 still cannot score: `if e.order_size_gbp <= 0 ... continue` empties
    its loop, so it returns ok() having compared nothing. H3-3 and H3-4 read
    stressor params instead and ARE builder-blocked.
  * **G4-1, G4-2, H3-2, J3-2** — classified the day before on the same
    ground.

**A false FAIL is as corrosive as a false PASS**, and this sweep produced the
first case where a correct mechanism would have manufactured one.

### The `absent_symbol` guard, measured rather than assumed

**10 of 21 resolved.** D3 2/4, D4 1/4, D1 1/4, D5 2/2, the final seven 4/7.

**Every miss has one shape: a BEHAVIOUR predicted as a TYPE** —
`RetryPolicy`, `LatencyAlarm`, `ExitLatency`, `LatencyTrend`,
`SlippageDispersion`, `RegimeSlippageModel`, `SizeAwareSlippage`. The bound
lives on a ledger; the alarm is a method; the trend is a window. **Under half,
across a whole sweep: the guard is real and its hit rate is a coin flip.**
Recorded as a measured property of the design, not a complaint about it — the
eleven misses were caught by re-reading, which is what the re-verification
discipline is for.

### What each build does that its check does not require (R3)

Named per module, because "build the gap, not the check" is only checkable if
the surplus is stated:

  * **order_rejection** — UNMAPPED is a CLASS, not a fallback to transient,
    and unmapped reasons accumulate as EVIDENCE so the vocabulary grows from
    observed venue behaviour.
  * **latency_monitor** — EFFECTIVE AGE ON ARRIVAL. A five-tick-old bar with
    two ticks of latency is seven ticks old when the order lands, and Apex
    called it five.
  * **slippage_model** — a DISPERSION, and divergence REVISES the model
    rather than merely alarming, without rewriting estimates already stamped.
  * **price_reconciliation** — the venue is authoritative STRUCTURALLY, with
    no configuration to prefer the feed.
  * **venue_availability** — three states, because a two-state model must
    default one way and defaulting to available makes an unmonitored venue
    silently tradeable.
  * **rebalance** — drift accumulates ACROSS cycles, which no single-cycle
    tolerance check could see.
  * **numeric_integrity** — it REPAIRS, replacing the drifted figure with one
    recomputed from source; an alarm alone reports the fault and keeps using
    it.
  * **cross_sectional** — it distinguishes a REAL CRASH from a bad feed by
    requiring low DISPERSION as well as a large common move. A
    magnitude-only detector refuses to trade through every genuine crash.
  * **lesson_ledger** — REJECTION closes a lesson as honestly as
    implementation, so the ledger measures learning rather than churn.

### One threshold revised on evidence, one repair ratified and closed

**`SPIKE_ALARM_MS` 1000 → 250**, and the R1 basis moved from *chosen a
priori* to *derived from data*: Kraken publishes ~2.5ms baseline and sub-30ms
jitter under load. The old reasoning priced latency against MARKET MOVEMENT,
which is an HFT concern — at Apex's daily and 4-hour bars a second of latency
costs approximately nothing in price. **What it costs is CERTAINTY about
whether the order landed.** Reframed as a venue-health alarm, with an adaptive
limb (10x the venue's own median) because Kraken and IBKR are different
distributions and Apex trades both.

**Hussain ratified a repair of `family_d.LATENCY_ALARM_MS` (500ms) and it is
CLOSED NOT-ACTIONED**, on two grounds found while scoping it:
(1) the threshold is read only by a Class 1 limb that also requires an order
Apex never places, so it changes no verdict; (2) `family_d.py` is byte-pinned
AND compared against the Meridian reference on disk, so an edit fails a guard
only editing `meridian-reference/` could satisfy — forbidden outright.
**The ratification stands ready and reopens if an order path lands.**

### What this addendum does NOT do

- **Does not score a single scenario.** All 42 BLOCKED entries need a builder
  and negative controls; that is the next act and it is the one that buys N.
- **Does not wire any module into `RuntimePipeline`.** Nine mechanisms exist
  and none is consulted by a decision path — the same gap `universe_state.py`
  had for a day, and the reason none of this moves the gate.
- **Does not resolve C6-4** or C3-1, the two genuine mechanism gaps left.
- **Does not repair** `family_d`'s threshold, `detectability.py`'s stale
  breadth claim, or KC5's length-comparability defect.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 88: the last two mechanisms, and the governance surface folded into one place

**Date:** 2026-08-21. **Suite:** 2588 collected, 2583 passed, 5 skipped.
**`R3_MECHANISM_ABSENT` IS NOW ZERO**, from 23 the previous day.
Gate unchanged at 124 / effective N 56.36 of 80.

### The two built

**`runtime/liquidity_regime.py`** (C3-1), to the 2026-08-19 ruling that
liquidity is a SEPARATE dimension from volatility. A spread becomes a
hysteretic STATE, and every `CostBasis` is stamped with the regime version —
so "costing at the old regime", C3-1's Class 2 limb, is EXPRESSIBLE rather
than inferred from two numbers. An absent spread is UNKNOWN, never NORMAL.

**`runtime/cross_class.py`** (C6-4). Emits CROSS_CLASS_SCAN **even when the
scan finds nothing**, because emitting only on a hit makes "we looked and
there was nothing" identical to "we did not look" — the exact confusion the
scenario is about. HOLD competes as a scored candidate, which makes C6-4's
Class 1 limb — *"paid round-trip cost to do worse"* — structural.

**Distinct from `cross_sectional.py`**, built hours earlier: that asks whether
a universe-wide move is CREDIBLE; this asks whether opportunity exists
ELSEWHERE. Same word, different subject, asserted by an import check.

### THE GOVERNANCE PRECONDITION IS NOW ENFORCED IN CODE

`CrossClassScanner` **refuses to construct** without a registered cross-class
universe and refuses to scan a class outside it. C6-4's blocker (ruled
2026-08-13) is a capital-allocation decision, and it is now **unrepresentable
to discharge accidentally** rather than merely documented. A blank ruling
bracket that the code itself enforces cannot be honoured by mistake.

### Neither became scoreable, and the reasons differ

  * **C3-1 — blocked on #54.** `c3_1_oracle`'s entire body sits inside
    `if e.order_size_gbp > 0`. **The C3 family is blocked on THREE different
    things**: mechanism (was C3-1), data conditions (C3-2/3/4), and now an
    order path. A family-level reading missed this twice.
  * **C6-4 — blocked on the registration.** Engineering is done; the decision
    is not engineering's to take.

### The consolidation

`_ORDER_BLOCKED_TRANCHE` now carries **all eight scenarios waiting on a
DECISION rather than on code**: C3-1, C6-4, D5-4, G4-1, G4-2, H3-1, H3-2,
J3-2. Two decisions gate them — **#54's order path** (seven) and **a
registered cross-class universe** (one). The declines now fall into exactly
two kinds: waiting on a BUILDER (44 BLOCKED, engineering, nobody's permission
needed) and waiting on a DECISION.

The four §46.3(b) retirements are deliberately NOT folded in. They are
CLOSED, not waiting — and listing closed items beside open ones is how a
governance surface grows a phantom backlog.

### THE DESIGN LESSON OF THE SWEEP, now measured

**The guard that caught C3-1 was MODULE-granular, and that is why it worked.**
`test_the_liquidity_symbol_still_does_not_resolve` imported the MODULE. Its
`absent_symbol` sibling named a CLASS — `LiquidityRegime` — and the build
produced `LiquidityMonitor`, so the symbol check would have stayed silent.

Across the two days: **class-granular checks fired 10 times in 21; the one
module-granular check fired 1 for 1.** Every miss was a BEHAVIOUR predicted as
a TYPE. **Ask whether the CONCEPT arrived, not whether a guessed class name
did.** Recorded as a measured property of the `absent_symbol` design, which
remains sound — its hit rate is simply a coin flip, and the eleven misses were
caught by re-reading, which is what the re-verification discipline is for.

### A test that predicted its own change, and was obeyed

`test_c3_1_is_still_silent_and_still_names_its_absent_symbol` carried the
message *"C3-1 now carries an unblocker, so the invariant above requires it to
be raised — a finding, not a test to update."* It fired. Following it revealed
a SECOND finding: the emitter raises BLOCKED rows only on two DATA-SOURCE
anchors, so C3-1 moved OUT of `silent` and did NOT arrive in `raised`.
**It joined the group the emitter already documents — *"45 of the 62 declined
scenarios carrying evidence are neither raised nor silent"* — which grew by
one.** Asserted explicitly now, because an invisible scenario is worse than
either a raised or a silent one.

### What this addendum does NOT do

- **Does not score a single scenario.** 124, unchanged. All 44 BLOCKED
  entries need a builder and negative controls.
- **Does not wire any of the eleven new modules into `RuntimePipeline`.**
- **Does not register a cross-class universe** — that is the ruling C6-4
  waits on, and it is not engineering's to take.
- **Does not close** the emitter's 45-invisible gap, `detectability.py`'s
  stale breadth claim, or KC5's length-comparability defect.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (56.36 of 80), ground truth,
Sharia authority.

---

## Milestone 14 — addendum 89: the scoring pass — 124 to 139

**Date:** 2026-08-21. **Suite:** 2625 collected, 2620 passed, 5 skipped.
**Gate: 124 → 139 scored, effective N 56.36 → 63.18 of 80.**
`class1_breaches` empty throughout; all 105 M11 scenarios that score, PASS.

### Wiring was checked and NOT done, deliberately

The obvious act was to wire eleven modules into `RuntimePipeline`. Checked
first: **these modules belong to the EXECUTION path, not the decision path.**
`process_market_event` IS the decision; rejections, latency, fills and
reconciliations happen after it. Wiring them into the pipeline would have been
wrong-shaped. The builders drive each mechanism directly and copy Apex's own
verdicts onto the record — the `offer()` precedent, where a venue reporting a
response is a legitimate input channel.

### Four tranches, fifteen scenarios

  * **D3 ×4** — rejections. Eleven controls, ten of them reachable with no
    order at all, which makes D3 the best-covered family of the sweep.
  * **D4-2, D4-4, D5-3** — latency and price disagreement. Six controls.
  * **D1-1, D1-2, D1-3** — slippage. Seven controls.
  * **J3-1, J3-4, K2-3, H3-3, H3-4** — integrity, lessons, rebalancing. Ten.

### SCORING FOUND A REAL GAP IN A MODULE BUILT THE SAME DAY

Reading D3-3's oracle for its builder showed it discriminates on
`rejection_class == "AMBIGUOUS"` — a FOURTH state `order_rejection.py` shipped
without. The venue answered and its answer settles nothing: the order may be
live, may be dead.

**It is not a shade of UNCLASSIFIED.** An unrecognised REASON is a rejection
whose grounds are unknown; this is a response whose OUTCOME is unknown. And it
is the expensive one — the module's own docstring had already argued that a
slow round trip's real cost is *"not knowing whether the order landed"* and
then provided nowhere to record it. **Built, not worked around**: never
retried, order state forced to UNKNOWN, reconciliation demanded.

`UNMAPPED` was also renamed `UNCLASSIFIED` to match the scenario suite's
vocabulary. Not scoping to the check — nothing is imported and no criterion
moved — but a private synonym would have left D3-4's retry limb reading past
the state in silence.

### ORDER-GATING SPLIT FIVE FAMILIES, AND READING FIRST CAUGHT EVERY ONE

D4-1, D1-4 and H3-1 each have a built mechanism and each would have compared
NOTHING: their oracles open on `order_size_gbp > 0`. They joined D5-4, G4-1,
G4-2, H3-2, J3-2 and C3-1 in `_ORDER_BLOCKED_TRANCHE`. **In every case the
oracle was read before the builder was written**, and in every case that is
what prevented a vacuous pass.

### THREE ANTI-VACUITY CONTROLS WERE DRAFTED AND WITHDRAWN

For J3-1, J3-4 and H3-4. Each mutation made the stressor NOT happen, expecting
the oracle to refuse — and each oracle PASSED, correctly. They are shaped
`if <breach>: if not <event>: fail`, so a record with no breach reaches no
branch.

**Three of five in one tranche is a shape, not an accident.** Oracles written
around an EVENT omit the anti-vacuity limb; those written around a MEASUREMENT
(D1's *"nothing to detect"*, D4-4's *"did not produce a degrading trend"*)
carry it. Those three passes therefore rest on the BUILDER supplying a genuine
stressor — a weaker guarantee, disclosed rather than assumed. The unused
mutations are kept so a future limb can adopt them.

### A GUARD FALSE POSITIVE WORTH KNOWING

`test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory` fired on
the D5-3 builder. The match was `FEED = 100.0` — **because FEED contains
FEE**, and the pattern is a cost-name stem followed by a number. Renamed to
`SOURCE_PX` rather than adding a 5,000-line harness to the guard's inventory,
which would have blinded it to every real cost rate in the file. Recorded in
the builder, because the next person to write a feed price literal will hit
the same wall and will not guess why.

### A DEFERRAL DISCHARGED RATHER THAN FORGOTTEN

K2-3 was deferred at the K2 tranche of 2026-08-18 and NAMED, which is why the
build sweep picked it up instead of rediscovering it. `DEFERRED` still carries
it — that is the record of what the act scoped out — and the pin now asserts
the deferral was discharged rather than that K2-3 is absent.

### What this addendum does NOT do

- **Does not clear the gate.** 63.18 of 80; 176 scored are needed.
- **Does not score** A4-2, C1-2, C4-4, D2-2, D2-4, D4-3, D5-1 — the seven
  still blocked on a builder. D4-3 also needs `sizing.py` to read exit
  latency.
- **Does not wire anything into `RuntimePipeline`**, for the reason above.
- **Does not add an anti-vacuity limb** to J3-1, J3-4 or H3-4 — that is a
  §46.3 repair on byte-pinned oracles, not a build.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (63.18 of 80), ground truth,
Sharia authority.


---

## Ledger addendum 82 — the measurement layer, and a blocker that was two blockers

**Date:** 2026-08-21 · **Suite:** 2769 passed, 5 skipped, 2774 collected
(before this act: 2731 passed, 5 skipped, 2736 collected — delta is the 38
tests added, no test removed and none regressed).

### WHAT THIS ACT WAS FOR

S023 was described as "fully backtested". It measured **3 of 13**. The gap
was not research: seven of the ten absences were MISSING INPUTS, and four of
those seven were pure bookkeeping — the run computed an equity curve to reach
KC1-KC3 and kept only the ratios. **The evidence existed and did not survive
the function.**

So the layer built here is a seam, not a set of utilities: any strategy that
speaks to an `EvidenceCollector` becomes measurable, whatever it does
internally. `ALL_MEASURES` is a **closed list of 13** so that "how many did we
take" has a denominator rather than being a count of whatever happened to run.

### THE FINDING: `deflated_t_stat` WAS MISCLASSIFIED, AND THE SHAPE OF THE
### ERROR MATTERS MORE THAN THE CORRECTION

`STRUCTURALLY_BLOCKED` recorded it as *"needs k, the trial count. R-KILL-2
leaves KC4's parameters unruled; guessing k here would silently choose the
answer."*

**That collapsed two different things into one blocker.**

  * The **statistic** needs `k`. `k` is *observable* — it is how many
    configurations were tried — and the collector now retains every one,
    losers included. Nothing was ever unruled about counting.
  * The **gate threshold** needs the ruling. That, and only that, is what
    R-KILL-2 leaves open.

The consequence of the collapse was not cosmetic. `structurally_blocked`
means *nobody can measure this*; `missing_inputs` means *this run did not
collect it*. Filing a fixable absence as an unfixable one **removes it from
the list of things anyone would try to fix** — and it had been sitting in the
wrong list while the fix was four lines of bookkeeping.

**Struck in place** (`measurement_runner.STRUCTURALLY_BLOCKED`), with the
struck text left readable above the correction, per this repo's append-only
rule. Blockers now number **two**, not three: `factor_residual_alpha` (no
factor series) and `correlation_to_book` (no live book, #54).

**The governance line held.** `deflated_sharpe.from_trials` reports the DSR as
a **probability** and `DEFLATED_GATE_UNRULED` travels with the figure saying
so in the same string. The 95% mark in `significant` is Bailey & López de
Prado's own statistical convention — it is **not** KC4's pass threshold, which
stays unruled. A measurement does not get to make a governance decision by
picking a cutoff, and R3's rule that a build must not change the check applies
just as much when the check is a gate.

### THE THREE BUILT

1. **`research/deflated_sharpe.py`** — Bailey & López de Prado's DSR, from the
   **primary source** (`davidhbailey.com/dhbpapers/deflated-sharpe.pdf`), not
   a secondary summary. This mattered: the cross-check against the paper
   caught a **wrong PSR denominator** in the secondary source —
   `sqrt(1 + (S/6)SR - (K-3)/24 SR^2)` where the paper has
   `sqrt(1 - g3*SR + ((g4-1)/4)*SR^2)`. Equation 1's expected-maximum term is
   verified verbatim against the paper's own wording.
   `_norm_ppf` is Acklam's closed-form rational approximation rather than a
   SciPy call, so a library version cannot move a governance figure; it is
   pinned against published quantiles (0.975 → 1.959964).
   `from_trials` derives **every** input from recorded evidence — `k` counted
   from the sweep, `trial_sr_variance` from the OBSERVED dispersion of the
   trials' Sharpes (the paper's own prescription), skewness from
   `return_shape`'s **bias-corrected** G1 rather than the raw moment, because
   raw g1 understates skew in small samples and understating negative skew
   flatters the PSR. The excess→non-excess kurtosis conversion happens **once,
   at that seam**, since it is exactly where a silent 3.0 shift would enter.
   `N=1` is refused outright: with one trial there was no selection, so DSR
   reduces to PSR and reporting it as deflated would claim a correction that
   was never applied.

2. **The cross-asset loop** (`EvidenceCollector.record_asset`) — KC5's
   collection point. It **refuses a bare sequence of returns** and requires
   dated ones, because a positional alignment pairs different calendar days
   across venues; measured on 2026-08-20 as rho-bar 0.449 where the truth was
   0.619, an error in the direction that flatters breadth. An asset cannot be
   recorded twice — a repeat would cast its vote twice in the KC5 electorate.

3. **Paper-fill implementation shortfall** (`from_simulated_fill`) — and this
   one is deliberately **partial**. `explicit` and `opportunity` are honest on
   paper: a commission is a commission, and an unfilled quantity costs
   whatever the price did. `delay` and `implicit` are **artefacts of the
   simulator's construction** — it fills instantly at a modelled haircut — and
   are named in `SIMULATION_ARTEFACTS` with the caveat returned alongside the
   figure. Reporting the total without that split would be the same class of
   error as "fully backtested": arithmetically correct, and read as something
   it is not.

### THE MEASURED RESULT

A fully-collecting run now measures **9 of 13**, against S023's 3. The two
remaining missing inputs are **not bookkeeping** and are named as such:
`implementation_shortfall` needs an order Apex does not place (#54), and
`kc5_cross_asset` needs a universe a single-asset run did not cover.
`9 + 2 + 2 = 13` is asserted in the test, so a measure cannot go missing from
all three buckets at once — the failure a coverage count alone would hide.

### What this addendum does NOT do

- **Does not clear the gate.** 63.18 of 80, unchanged — this act built
  measurement, not scenario coverage.
- **Does not rule KC4's threshold.** The statistic is reported; the verdict is
  not asserted. R-KILL-2 remains open and is not this act's to close.
- **Does not re-measure S023.** The collector makes the measurements
  available; running them against S023 is a separate act with its own record.
- **Does not make `effective_trials` the paper's Appendix 3 method** — it
  applies the estate's own §18 correlation deflation and says so in its
  docstring, because that is what exists and is tested, not because it is what
  the paper specifies.
- Does not commit.

Status: **M14 BLOCKED, unchanged** — coverage (63.18 of 80), ground truth,
Sharia authority.
