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
