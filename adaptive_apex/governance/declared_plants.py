"""The DECLARED plants of `adaptive_apex/health/ruled_behaviour.py` (F246 / CL-920, session A13, 2026-11-20).

A declared plant is an exact text edit at a named site that breaks the behaviour a binding ruling states, for a
ruling whose generic plant (the citing function's body gutted) is the wrong break, or whose enforcing test does not
cite the ruling. Each one QUOTES its ruling's own words; `ruled_behaviour.refused` refuses one whose quote is not in
the register's text, or whose ruling no longer binds, and a refused plant is never run.

WHY THIS IS NOT IN THE HEALTH PACKAGE. Each plant names its ruling by id. The health package is the scope that
`ARCH.orphans` and `tests/test_cl115_cited_rulings.py` measure as blind to two economics rulings (CL-115); a plant
held there made that measurement read otherwise. `governance/orphan_exemptions.py` is held here for the same reason.

ADDING ONE. Name the ruling, quote its words from the register, give an `old` that occurs exactly once in the site
and a `new` that breaks the ruled behaviour, say WHY the generic plant does not serve, and name any enforcing node
that does not cite the ruling. Then run `scripts/run_ruled_behaviour.py --only <id>` and record the row.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class DeclaredPlant:
    ruling_id: str
    quote: str                        #: the ruling's OWN words that this break contradicts
    path: str                         #: repo-relative, forward slashes
    old: str                          #: text that must occur EXACTLY once in the file
    new: str                          #: what the plant puts there
    why: str                          #: why the generic gut is the wrong break, or which link was missing
    nodes: Tuple[str, ...] = ()       #: enforcing nodes that do not cite the id; run beside the citing ones


@dataclass(frozen=True)
class Reading:
    """F256 / CL-943: a reader's verdict that a survivor's ruling governs NO code behaviour a test can reach
    (a test-writing rule, a governance act), so no plant can stand. It quotes the ruling's own words and names
    the citing SITES (path, function) and NODES it was made on; it lapses when either set changes, and it
    never hides a kill (`ruled_behaviour.status`)."""
    ruling_id: str
    quote: str
    why: str
    sites: Tuple[Tuple[str, str], ...] = ()
    nodes: Tuple[str, ...] = ()

    @property
    def path(self) -> str:            #: for the refusal message, which names a plant by its path
        return "a reading"


DECLARED: Tuple[DeclaredPlant, ...] = (
    DeclaredPlant(
        "R-EST-2", "The seam carries `computed_at`",
        "adaptive_apex/runtime/regime_assess.py",
        "                 computed_at: str) -> tuple[dict, Optional[str]]:",
        "                 computed_at: str = \"\") -> tuple[dict, Optional[str]]:",
        "the ruled behaviour is the SIGNATURE (a required keyword); gutting the body leaves it intact "
        "(pilot 2026-11-20: 2 sites gutted, 0 kills, while the citing test does enforce it)"),
    DeclaredPlant(
        "R-ECON-1", "at least four times what it costs to trade",
        "adaptive_apex/testing/capital_framework.py",
        "    return ((gross_bps / cost_bps) * h >= rule[\"min_edge_to_cost\"]\n            and ",
        "    return (True\n            and ",
        "no citing test exercises the conjunct (pilot: 17 citing functions gutted, 0 kills), and no test in the "
        "estate failed under this plant either (CL-934, 9 files, 210 nodes); tests/test_cl934_econ_four_times_cost.py "
        "was written for it and cites the ruling"),
)


#: F256 / CL-943 (2026-11-20, session A1): the 17 survivors read by hand whose ruled behaviour a test DOES assert,
#: where the generic gut was the wrong break (V1: the behaviour lives in a function, a constant or a config value
#: that does not cite the id, or the enforcing test cites it only in prose) or crashed instead of asserting (V4).
#: Each was run on an export of 363ca9e4 and killed by ASSERTION (research/R-F256-ruled-behaviour-residue.md).
DECLARED = DECLARED + (
    DeclaredPlant(
        'R-CER-1', 'Five limbs across four scenarios retired, SS46.3 ground (b): C1-4, C4-1, C4-2, C4-3',
        'adaptive_apex/scenarios/apex_harness_m11.py',
        '    if fam in _NOT_REGISTRABLE and sid in _RETIRED_46_3_B:',
        '    if fam in _NOT_REGISTRABLE and sid in ():',
        'gutting classify returns None and every caller crashes; disabling only the retired branch keeps classify well-typed and drops the four retirements back to UNCLASSIFIED',
        ('tests/test_domain_c_rulings.py::test_c1_4_stays_removed_and_the_hysteresis_ruling_reaches_it_anyway',)),
    DeclaredPlant(
        'R-CL-12', 'Live failures are attributed to the FIRST dial crossed',
        'adaptive_apex/research/forward_feedback.py',
        '        if observed >= limit:',
        '        if observed < limit:',
        'the enforcing router tests do not cite the id, so gutting attribute was never run against them; a flipped crossing attributes to a dial not crossed while returning a well-typed Attribution',
        ('tests/test_forward_feedback.py::test_the_first_dial_in_f28_order_wins_not_the_worst_breach', 'tests/test_forward_feedback.py::test_each_route_matches_the_specs_table', 'tests/test_f68_forward_cost_basis.py::test_t_r7_compares_in_round_trips')),
    DeclaredPlant(
        'R-CL-15', 'pass/fail only, with values written to F28',
        'adaptive_apex/research/robustness_gate.py',
        '            "sample_sufficiency", passed=observations >= min_track_record,\n            value=float(observations), threshold=min_track_record,',
        '            "sample_sufficiency", passed=observations >= min_track_record,\n            value=None, threshold=min_track_record,',
        'the door values that go to F28 are assembled in robustness_gate.assemble, which cites the id only at module level'),
    DeclaredPlant(
        'R-CL-17', 'an embargo of one maximum holding period separates adjacent windows',
        'adaptive_apex/research/selection_overfit.py',
        '                        embargo=int(max_hold_bars))',
        '                        embargo=5)',
        'gutting fold_block crashes its callers; a hardcoded embargo keeps the record well-formed and breaks the ruled figure'),
    DeclaredPlant(
        'R-CL-17', 'an embargo of one maximum holding period separates adjacent windows',
        'adaptive_apex/research/holdout_discipline.py',
        '    embargo = latest.max_hold_bars\n',
        '    embargo = latest.max_hold_bars or 0\n',
        'a missing maximum hold read as zero embargo allows a retry across open positions instead of refusing, without crashing'),
    DeclaredPlant(
        'R-CL-19', 'closed-form quantiles are cross-checked against block-bootstrap quantiles and the WORSE is used',
        'adaptive_apex/research/drawdown_limit.py',
        '        if bootstrap_p95 > loss:',
        '        if bootstrap_p95 < loss:',
        'the worse-of comparison lives in drawdown_limit.calculate, which does not cite the id'),
    DeclaredPlant(
        'R-CL-19', 'closed-form quantiles are cross-checked against block-bootstrap quantiles',
        'adaptive_apex/testing/stopout_distance.py',
        '        lim = calculate(lrets, bootstrap_p95=risk.maxdd_p95)',
        '        lim = calculate(lrets, bootstrap_p95=None)',
        'gutting stopout_for_leg crashes the node; dropping the bootstrap half breaks the cross-check while the record stays well-typed'),
    DeclaredPlant(
        'R-CL-22', 'the data gate ESTIMATES trades as bars x family turnover',
        'adaptive_apex/research/data_gate.py',
        'estimated = bars * family_trips_per_bar',
        'estimated = bars * family_trips_per_bar * 2',
        'the estimate is computed in data_gate.evaluate, which does not cite the ruling; the gutted estimate is a wrapper no enforcing node calls'),
    DeclaredPlant(
        'R-CL-22', 'the pilot permits no parameter change and its only outcomes are continue or kill',
        'adaptive_apex/research/pilot_test.py',
        '    outcome = "kill" if kills else "continue"',
        '    outcome = "adjust" if kills else "continue"',
        'the two-outcome rule lives in run_pilot, which does not cite the id',
        ('tests/test_pilot_test.py::test_one_regime_kills_regardless_of_trade_count',)),
    DeclaredPlant(
        'R-CL-30', 'the judge cannot read them',
        'adaptive_apex/research/judge.py',
        'from adaptive_apex.research.creation_score import CreationScore',
        'from adaptive_apex.prospecting.condition_stamps import stamps_for  # noqa: F401\nfrom adaptive_apex.research.creation_score import CreationScore',
        'the ruled behaviour is that no judge module reaches the stamps; gutting the spawn-side producers leaves the judge untouched'),
    DeclaredPlant(
        'R-ECON-2', "Until then it stays at 0.5, because the haircut is still doing KC4's job of guarding against lucky backtests.",
        'config/system.yaml',
        '    edge_realization_haircut: 0.5',
        '    edge_realization_haircut: 1.0',
        'the ruled behaviour is a config value no citing function reads or sets, so gutting the citing functions never reaches it'),
    DeclaredPlant(
        'R-EST-1', 'The estimator seam receives a window of market events, not a single event.',
        'adaptive_apex/runtime/regime_assess.py',
        'dist, reason = self.estimator.estimate(window, computed_at=computed_at)',
        'dist, reason = self.estimator.estimate(window[-1:], computed_at=computed_at)',
        'the window is handed over in RegimeAssess.assess, which does not cite the id; gutting the citing estimators crashes the caller instead of cutting the window',
        ('tests/test_regime_assess_seam.py::test_computed_at_reaches_the_estimator', 'tests/test_regime_wiring_stage_one.py::test_the_seam_can_be_pointed_at_the_fitted_model')),
    DeclaredPlant(
        'R-EST-14', 'live-eligibility is DERIVED from the state-count diagnostic and never stored',
        'adaptive_apex/runtime/regime_recorder.py',
        'return bool(diagnostic.all_criteria_passed)',
        'return bool(diagnostic)',
        'the nodes that enforce the derivation cite the ruling only in a section comment, so the lens never ran them',
        ('tests/test_regime_wiring_stage_one.py::test_live_eligibility_is_derived_from_the_diagnostic_not_stored', 'tests/test_regime_wiring_stage_one.py::test_the_failing_univariate_set_is_marked_research_only_without_editing_it')),
    DeclaredPlant(
        'R-EST-5', 'Floor = the greater of the longest indicator warm-up and 250 bars',
        'adaptive_apex/runtime/parameter_store.py',
        'self.window_depth_bars is not None and self.window_depth_bars < 250:',
        'self.window_depth_bars is not None and self.window_depth_bars < 0:',
        'the test that enforces the floor names the ruling as r_est_5s, never as a whole id, so the lens never ran it',
        ('tests/test_parameter_store.py::test_the_window_depth_respects_r_est_5s_floor',)),
    DeclaredPlant(
        'R-EST-5', 'Floor = the greater of the longest indicator warm-up and 250 bars',
        'adaptive_apex/runtime/regime_estimator.py',
        '    if depth < MIN_THRESHOLD_DEPTH_BARS:',
        '    if depth < LOOKBACK:',
        'the enforcing test cites the ruling only in its module docstring, and the gut of _check_depth returns a valid-looking None',
        ('tests/test_f60_regime_window.py::test_a_depth_below_the_ruled_floor_or_not_in_bars_is_refused',)),
    DeclaredPlant(
        'R-EST-9', 'Validate your filter implementation against filtered_marginal_probabilities on a univariate case where both can run',
        'adaptive_apex/runtime/regime_filter.py',
        'previous[j] * model.transmat[j][i]',
        'previous[j] * model.transmat[i][j]',
        'the validated forward recursion is filtered_probabilities, which does not cite the id; a transpose is the mistake the oracle exists to catch',
        ('tests/test_regime_filter.py::test_the_second_step_propagates_through_the_transition_matrix', 'tests/test_regime_filter.py::test_the_filter_matches_the_statsmodels_oracle_to_floating_point')),
    DeclaredPlant(
        'R-GIT-4', 'the routes refusing any other tree',
        'adaptive_apex/governance/session_binding.py',
        '    if canon(b.tree) != here:',
        '    if False:',
        'the tree refusal lives in session_binding.check, which does not cite the id, and the matrix tests that enforce it cite it only in module prose',
        ('tests/test_session_binding.py::test_right_session_in_a_peers_tree_is_refused', 'tests/test_session_binding.py::test_a_peer_sitting_in_the_sessions_tree_is_refused', 'tests/test_session_binding.py::test_a_new_session_committing_from_the_shared_tree_is_refused', 'tests/test_session_binding.py::test_a_worktree_moved_without_a_rebind_is_refused', 'tests/test_session_binding.py::test_a_rebind_moves_the_binding')),
    DeclaredPlant(
        'R-KILL-1', "KC4's deflation method is HANSEN'S SUPERIOR PREDICTIVE ABILITY test (Hansen 2005)",
        'adaptive_apex/research/hansen_spa.py',
        '            z = max([0.0] + [studentised(boot_means[k][b] - g[rule][k], k)',
        '            z = min([studentised(boot_means[k][b] - g[rule][k], k)',
        'the method is spa_test, which does not cite the id; the citing functions are a diagnostic and one caller, so gutting them never touched the test statistic',
        ('tests/test_hansen_spa.py::test_pure_noise_is_not_significant',)),
    DeclaredPlant(
        'R-OM-4', 'entry follows from the distribution being MIXED_OR_UNCERTAIN and is never independently set',
        'adaptive_apex/runtime/regime_assess.py',
        '            return MIXED_OR_UNCERTAIN',
        '            return max(self.distribution, key=self.distribution.get)',
        'the projection is derived in RegimeCall.declared_regime, which does not cite the id; gutting the builders that cite it leaves the derivation intact',
        ('tests/test_regime_assess_seam.py::test_an_empty_window_yields_a_well_formed_uncertain_call',)),
    DeclaredPlant(
        'R-TB-3', "'at t' is admissible, after t is not",
        'adaptive_apex/data_vendors/bar_completeness.py',
        '    moment = _utc(observed_at)',
        '    moment = _utc(observed_at) - _dt.timedelta(microseconds=1)',
        'gutting completeness returns None and the node crashes; moving the moment 1 microsecond earlier makes a bar closing exactly at t inadmissible while the result stays well-typed',
        ('tests/test_bar_completeness.py::test_a_bar_closing_exactly_at_the_moment_is_admissible',)),
    DeclaredPlant(
        'R-TB-3', 'a stale bar is reported stale, never carried forward',
        'adaptive_apex/replay/aligned_series_replay.py',
        '        return {r: self.ts - c for r, c in self.latest_close.items()}',
        '        return {r: 0.0 for r, c in self.latest_close.items()}',
        'the staleness report is computed in a function that does not cite the id',
        ('tests/test_aligned_series_replay.py::test_staleness_is_reported_rather_than_carried_forward',)),
    DeclaredPlant(
        'R-VOC-4', 'because a single-instrument estimator cannot evidence a cross-asset claim',
        'adaptive_apex/runtime/regime_estimator.py',
        '    volatile = "VOLATILE_DRAWDOWN" if falling else "VOLATILE_ADVANCE"',
        '    volatile = "RISK_OFF_TREND" if falling else "VOLATILE_ADVANCE"',
        'the single-asset names are literals inside _distribute; gutting it crashes its callers instead of placing mass on a refused cross-asset name, and the enforcing test cites the id only in a section comment',
        ('tests/test_regime_estimator.py::test_it_emits_only_single_asset_states',)),
    DeclaredPlant(
        'R-CL-12', 'Live failures are attributed to the FIRST dial crossed',
        'adaptive_apex/research/forward_feedback.py',
        'DIAL_ORDER = ("cost", "delay", "parameter", "regime_lag")',
        'DIAL_ORDER = ("regime_lag", "parameter", "delay", "cost")',
        'CL-959: the order that resolves "first" was pinned by no test (reversed, every router test passed); '
        'tests/test_forward_feedback.py::test_when_two_causal_dials_are_crossed_the_earlier_in_f28_order_names_the_cause '
        'was written for it and cites the ruling'),
    # F256 / CL-1296 (session A9, 2026-12-21; research/R-CL1296-ruled-behaviour-residue.md, V1): two rulings read
    # UNREACHED whose ruled line is pinned by a test that does not cite the id as its own.
    DeclaredPlant(
        'R-EST-16', 'shrunk toward a base rate',
        'adaptive_apex/runtime/regime_forecast.py',
        '        p_exit = max(0.0, min(1.0, base + haircut * (raw - base)))',
        '        p_exit = max(0.0, min(1.0, raw))',
        'the arithmetic lives in RegimeForecaster.forecast, whose citing nodes (register-text tests) never call it; '
        'tests/test_forecast_haircut.py pins 0.95 -> 0.725 and does not cite the id in a node',
        ('tests/test_forecast_haircut.py::test_a_loud_alarm_is_shrunk_toward_the_base_rate',
         'tests/test_forecast_haircut.py::test_a_caller_may_supply_its_own_base_rate')),
    DeclaredPlant(
        'R-LAW-2', 'refuses the forbidden act',
        'adaptive_apex/governance/shell_law.py',
        '    return REFUSE if on >= ENFORCE_FROM else REPORT',
        '    return REPORT',
        'the one citing function is shell_law._in_trees (a path helper); the ruled refusal after the report-only '
        'week is mode_on, pinned by tests/test_shell_law.py nodes that cite the id only in module prose',
        ('tests/test_shell_law.py::test_the_ruled_week_reports_then_refuses',
         'tests/test_shell_law.py::test_the_hook_refuses_from_the_enforcement_day_with_the_clause')),
)


#: F256 / CL-943: the two survivors read as governing NO code behaviour a test can reach (V3). Each stands only on
#: the citing sites and nodes named here, and never hides a kill.
READINGS: Tuple[Reading, ...] = (
    Reading(
        "R-GOV-1", "a conformance check that fails when a ruling is in force but absent from the ledger",
        "the ruled behaviour IS a test: tests/test_ruling_register_conformance.py holds the check and its own negative "
        "control (test_the_check_fires_on_a_deliberately_omitted_ruling); ruling_register.py says the check in tests/ "
        "reads it and never defines it. Breaking it means editing the check (R3). The citing code is a comment and a "
        "spec row, pointers only",
        sites=(("adaptive_apex/health/spec_requirements.py", "requirements_report"),
               ("scripts/run_health_checker.py", "run_arch_light")),
        nodes=("tests/test_cl115_cited_rulings.py::test_the_estate_carries_no_orphan_citation_today",
               "tests/test_health_judgment_checkers.py::test_dod_rest3_collision_class_caught",
               "tests/test_health_judgment_checkers.py::test_enforcement_gaps_reads_real_test_corpus",
               "tests/test_health_ledger_and_finding.py::test_finding_with_locator_roundtrips_and_is_actionable",
               "tests/test_ruling_register_conformance.py::test_every_ruling_in_force_appears_in_the_ledger")),
    Reading(
        "R-COV-14", "every guard ships with a negative control that clears its condition and asserts it fires",
        "the ruling governs how tests are WRITTEN (an anti-vacuity probe and a negative control per guard); the citing "
        "nodes are instances of the rule, not tests of it, and apex_harness._f7_record cites it as a pointer to a "
        "test-side probe that never touches the byte-pinned oracle",
        sites=(("adaptive_apex/scenarios/apex_harness.py", "_f7_record"),),
        nodes=("tests/test_c3_1_anti_vacuity_probe.py::test_the_emptiness_test_is_the_oracles_own_read_from_its_source",
               "tests/test_filtered_labels_are_causal.py::test_the_hindsight_labeller_fails_that_same_test",
               "tests/test_forecast_haircut.py::test_the_argmax_cannot_see_the_ruling_at_all",
               "tests/test_monte_carlo.py::test_a_signal_with_no_information_does_not_beat_chance",
               "tests/test_no_shared_backtest_results.py::test_the_repair_still_catches_an_actual_revival",
               "tests/test_register_survives_concurrent_writes.py::test_the_old_wholesale_write_still_loses_it")),
)
