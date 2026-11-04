# R-CL554 — the build behind R-SUITE-TIME: which tests a change owes, and what a close need not repeat

Session prod-2f, 2026-11-04, cluster F139-SUITE-TIME-ONE-RUNNER (handed by Hussain,
relayed by amos-assistant). The measurements of where the time goes, the three gaps and
the proposal are `research/R-SUITE-TIME-modular-tests-one-runner.md`; this note is what
the build added to them. **§2 was committed before the replay ran.**

## 1. Sources, graded

| Grade | Source | Says | Use here |
|---|---|---|---|
| A | Gligoric, Eloussi & Marinov 2015, *Practical regression test selection with dynamic file dependencies*, ISSTA, DOI 10.1145/2771783.2771784 | tracks each test's dependencies on FILES; on 615 revisions of 32 projects, testing time fell 32% on average and 54% on long-running suites (as reported in Gligoric's 2015 dissertation) | the file as the unit, and a dynamic measurement as the ground truth for §2's sample |
| A | Shi, Hadzi-Tanovic, Zhang, Marinov & Legunsen 2019, *Reflection-aware static regression test selection*, OOPSLA | **argues the other way**: "reflection-unaware static RTS can potentially miss many tests"; evaluated on 805 revisions of 22 Java projects | the reason string-named files are edges here, and the reason a replay is owed before anything relies on the closure |
| A | Machalica, Samylkin, Porth & Chandra 2019, *Predictive test selection*, ICSE-SEIP | **argues the other way on cost**: running every test that transitively depends on the change is infeasible at scale; their deployed learned selector caught over 95% of individual test failures and over 99.9% of faulty changes | the 0.95 recall figure in §2, as what a deployed system accepted; the warning that a closure can select too much, which §2's arms measure |
| A | Memon et al. 2017, *Taming Google-scale continuous testing*, ICSE-SEIP | very few tests ever fail, and failures cluster in tests closer to the code they cover | why a closure set is a reasonable place to look first (abstract only was read) |
| A | Luo, Hariri, Eloussi & Marinov 2014, *An empirical analysis of flaky tests*, FSE | test-order dependency is one of the named causes of flaky tests | a red seen under xdist is confirmed serially before it counts |
| B | pytest source, `--durations` and the junitxml fix for issue #1064 | under xdist, reports reach the logreport hook interleaved, so they are tracked by node id | how the durations store sums a test's phases |
| B | Bazel test-caching guides (secondary; the official page was not read) | a passing test is cached on its inputs and re-run when they change; a failure is re-run by default | the gate record reads only a GREEN |

## 2. The pre-registration

Committed before the replay ran, so that the figure cannot be chosen from the result.

**Events.** Two sets, reported separately and pooled.
- **E_N (the note's B1):** a test that FAILED in a promotion chain row and did not fail in the
  previous row, against the commits between the two rows. Evaluated on the later row's tree.
  The chain holds six rows, so N is small and may be nothing.
- **E_C (the co-change proxy):** walking the working line's first parent back from e9d17888, the
  newest 200 commits that MODIFY at least one existing `tests/test_*.py` and MODIFY at least one
  `.py` under `adaptive_apex/`, `scripts/` or `tools/`. One event per modified test file. The test
  files themselves are removed from the changed set (a changed test trivially selects itself), and
  the selector reads the PARENT's tree, so a test that gained its import in the same commit does
  not count for the closure. A test edited for an unrelated reason in the same commit counts as a
  miss if unreached: the proxy's noise falls against the closure.

**Arms.** `none`: imports only. `tests`: imports, plus files a TEST names in a string. `all`:
imports, plus files any module names in a string. `regex`: today's `select_tests`, alone.

**The accepted recall, chosen now: 0.95.** Basis: Machalica et al.'s deployed figure for individual
failures, as a figure a production system accepted. It is not derived from this estate.

**Rules, fixed now.**
1. The ARM shipped is the arm with the smallest median selected fraction of the suite among the
   arms whose recall on pooled E_N and E_C is at least 0.95. Two arms within 2 percentage points of
   median fraction are a tie, and the tie goes to the arm with more edges. If no arm reaches 0.95,
   the arm with the highest recall ships and rule 3 cannot pass.
2. The gate is RED when the SHIPPED selection (the arm plus any regex still additive) reads below
   0.95 on the pooled events.
3. The regex is retired only if the arm alone reads at least 0.95 AND its one-sided 95%
   Clopper-Pearson lower bound is at least 0.90 AND N is at least 29 (the smallest N at which zero
   misses reach that bound: 0.05^(1/29) = 0.902) AND it misses no E_N event. Otherwise it stays
   additive, and the addendum says so.
4. **The dynamic sample.** 60 test files, drawn with seed 554 from the sorted list, each run alone in
   a fresh interpreter recording the repo's `.py` files it loaded, the files it opened and the scripts
   it spawned. Every miss against the shipped arm is named. It carries no threshold: it is the ground
   truth for what the closure cannot see, and a reader of the recall figure needs it beside the figure.

**What this cannot show.** A co-changed test is a proxy for a test that would have failed. It has no
measure of a test that would have failed and was NOT edited, which is the failure that matters most;
only E_N and the nightly itself see that.

**Agreement:** written after the replay, in §5. The legs are the graded sources above, the measurement
on this estate's own history (§3), and the simulated plants of `scripts/mc_cl554_suite_time.py` (§4).

## 3. The replay, read against §2

Three runs, all on record under `artifacts/mc_cl554_suite_time/`. Version 1 of the selector was shown blind to relative imports by the dynamic sample (§4). Version 2 fixes that. Version 3 also reads an `adaptive_apex/` path a test names as a string, the class amos-assistant measured (R-SUITE-TIME §7, Rothermel and Harrold 1996). §2's figures and rules did not move between the runs; the amendment is the selector, and every reading is kept.

Measured on 200 landed commits walked back from e9d17888, 295 co-change events, each on the parent's tree. **E_N has no events:** the promotion chain's six rows hold the same failing test nodes from row to row, so the note's own preferred measure had nothing to measure. Everything below is the co-change proxy, whose limit §2 states.

| Arm (version 3) | Recall | One-sided 95% lower | Median share of the suite selected |
|---|---|---|---|
| `none` (imports only) | 0.9254 (273 of 295) | 0.8952 | 14.6% |
| `tests` (imports, and strings in tests) | 0.9525 (281 of 295) | 0.9268 | 19.4% |
| `all` (strings everywhere) | 0.9695 (286 of 295) | 0.9474 | 100% |
| `regex` (today's selection, alone) | 0.9322 (275 of 295) | 0.9030 | 6.4% |

**Rule 1 picks `tests`.** It clears 0.95. `all` selects the whole suite at the median, which is no selection: once a module's string names a module, the closure reaches nearly everything.
**Rule 2 is GREEN.** The shipped selection, `tests` plus the regex, reads 0.9661 (285 of 295).
**Rule 3 passes on its face, and the regex is NOT retired.** Recall, the lower bound and N all clear it, but its last clause, "misses no E_N event", passes only because there are no E_N events. That is a vacuous pass, so the regex stays additive until the nightly has supplied real events. It costs little: 4 more events for a set whose median is under a third of the closure's. The rule says "only if", so keeping it breaks nothing.

The size of what a build now owes (arm `tests`, 200 commits): 10th percentile 5.1% of the suite, median 19.4%, 75th 27.2%, 90th 74.2%; 17 of 200 commits select the whole suite, because they touch the harness or a hub. That is correct by the note's B2, and it is why this is a saving at the median and not at the tail. Per module on today's tree: `adaptive_apex/research/premium_stage.py` 85 of 748 files, `adaptive_apex/research/judge.py` 89, `adaptive_apex/governance/handoff_check.py` 40.

**The misses, read by hand.** 7 of the 14 are one commit, dbb40bf0 (F100), which rewrote how 45 files spell the vault's path: those tests changed because a census told them to, not because a change reached them. The other 7 are single events. The proxy's noise falls against the closure by design, so this does not raise the figure; it says what the figure is made of.

## 4. The dynamic sample: what the closure could not see

60 test files, seed 554, each alone in a fresh interpreter, recording the repo files it loaded, opened and spawned (the file-level dynamic dependency of Gligoric et al.).

**On version 1 of the selector, 23 of 60 tests loaded `venue_fee_*` and `fee_ladder` modules no closure held**, and several more loaded health modules the same way. The cause: `release_gates.gate_modules` reads `ImportFrom` at level 0 only, so `from .sibling import X` is not an edge, and 132 of 723 modules under `adaptive_apex/` import that way. **The recall replay could not see this:** v1 and v2 read the same recall on every arm, because a co-changed test is usually the near one. Selection grew (the `tests` arm's median went 15.0% to 19.3% between versions 1 and 2) with no event to show for it. Without the dynamic sample the shipped selector would have kept the hole and read GREEN.

The same reader serves the GATE selector, which this build does not change (`release_gates.py` is held by F118, and the fix is a trade). Measured: a change to `adaptive_apex/execution/fee_ladder.py` selects 1 gate where 298 of 346 reach it, and the (gate, module) reach is 13,155 pairs as read today against 33,727. Fault CL-560, which needs Hussain.

**On version 3 and the shipped arm:** 60 of 60 ran. Two real misses: `tests/test_health_benchmark.py` loads `adaptive_apex/governance/id_registry.py`, and `tests/test_health_monitors.py` loads `adaptive_apex/health/checkers/__init__.py`, each by a route the analysis does not see. Version 2's reading on the same seed was a different pair (`tests/test_ruling_anchor.py` loading `tools/fold_clusters.py`, and one test with no reading inside 600 s), because a test's modules depend on what else ran in that process: a sample of 60 is not a census. Data files the selector would not connect: the health masters `amos_health_checker_v*.yaml` (read by a glob), `requirements-dev.txt`, and one artifact. These are the LIMIT the docstring states, and the nightly is their backstop.

## 5. The build, and what it does that no check requires

**Build 3, the close stops repeating work.**
- `adaptive_apex/governance/test_durations.py` and `conftest.py`: every controller session writes one row, a per-file rollup plus each test at or above 1.0 s (chosen a priori). `tools/suite_time.py` `slow` reads it.
- `handoff_check.run_pytest` takes `workers`; the close runs at 8 (a priori, half the nightly's 16, because several closes run at once). A red is re-run by node id, serially, as the note's B5 and Luo et al. require. The metamorphic test `tools/release.py` deselects is run serially after.
- `adaptive_apex/governance/gate_verdicts.py`: a gate's result read from the record, keyed on (gate, commit, gate file digest, the date if it takes one, the interpreter).

**Where the break test changed the proposal.** The note said a base-side "verdict" is read from the record. A cached RED is refused: `read_fold_gates` excuses a head RED whose base was RED, so a stale RED would excuse a real regression. Only GREEN is read, because a cached GREEN can only send a head RED on to the per-commit attribution, which really runs. A gate declaring live state is never read, because the key cannot hold its input. A TIMEOUT says only how loaded the machine was.

**Beyond the note, and named as such:** the same record is read on the HEAD side too, bounded at 2 days against the base's 14. Tonight's restarts killed this session's close twice and every gate it had finished was lost; the head's verdict for the same bytes is the same proof. A side wholly on record takes not even an export. The bounds are chosen a priori: a stale GREEN at the base can only cause a real rerun, and a stale GREEN at the head would be believed, so it gets the short one.

**Build 1, selection.** `adaptive_apex/governance/test_select.py` over `release_gates.module_graph`'s own `gate_modules` and `closure`, read by `select_tests` and `scripts/run_module_selftest.py`; the regex stays additive. What it does that no check requires: `tools/suite_time.py` gives a builder the set before a commit exists, a test reached through a second import no longer reads as untested in the component lab's self-test, and a file the harness reads selects the whole suite.

**Build 2, the words.** `FIX_DRILL.md` step 18 and the report's SUITE section, by strike. Hussain approved the proposal as presented, including that word (R-SUITE-TIME §4; it is on the presentation list). It is his and is not self-resolved. `CLAUDE.md` carries one pointer and a dated note on its own "How work proceeds".

## 6. The break test (the drill's step 14)

- **Reused holdout.** The replay's commits chose nothing but the arm, by a rule fixed first. No later figure is fitted on them.
- **Hindsight labels.** A co-changed test is a label from the future of the change, which is the measure's definition; §2 states what it cannot see. The selector reads the PARENT's tree.
- **Small N.** 295 events, but 7 share one commit, and E_N is empty. The lower bound treats them as independent, so it is too kind by an unknown amount. Rule 3's result was not relied on, for that reason among others.
- **Uncounted trials.** Two selector versions and three arms, all on record. The first version's reading is kept.
- **Cost differences.** No money figure moves. The cost this build moves is testing time, and §7 says it was not measured.
- **Rulings re-opened.** None. CL-557 is raised, not resolved.
- **A module duplicated.** The closure and the import reader are `release_gates`'s; the inventory found no second selector. `gate_verdicts` keeps a record the release gates do not.

## 7. What this cannot show

The saving is not measured. The note's B6 is an inference, and the durations store has no history until this lands. The store and the gate record are what will measure it. The first close on any commit still pays in full, because the nightly and the release gate do not feed the gate record (their tools are outside this build). If sessions keep running the full suite by habit, nothing here stops them: the drill stopped owing it, and that is all.

**Agreement (the line §2 promised; §5 became the build, so it is here):** the three legs agree that an import closure is a usable selection, and disagree in the place that mattered. The sources warned that static selection hides dependencies (Shi et al.), and the dynamic measurement (§4) found exactly that, at a scale the recall replay could not see, because the proxy's events sit close to their code. The simulated plants prove the mechanism's parts and say nothing about recall. So the figure to quote is 0.95 on a proxy, with its hole found by another route, and the nightly stays the proof.

## 8. The regression this build shipped, found after landing

The build landed at b12fbaad with `tests/test_health_nightly_smoke.py` red: the real nightly, in an estate copy, ran past its 840 s budget. The full suite before landing did not show it, on a less loaded hour. Three runs of that one test, alone, under the same evening's load:

| Commit | Result |
|---|---|
| e4602f30, before this build | passed, 643 s |
| 359d913e, with one index per process | failed at the 840 s budget, 863 s |
| 359d913e, with the nightly back on the regex selection | passed, 531 s |

**My first explanation was wrong and the measurement refuted it.** I said the cost was the 20 s index rebuilt once per cluster, and told amos-assistant so before proving it. Caching the index did not cure it. The larger cause is that the nightly's `handoff_check.verify` RUNS each open cluster's selected tests, so the closure's size landed on the nightly as well as on the close: the note's B2 hub cost, in a caller the proposal never named. The index cache stays, because it is real and tested.

**What changed.** `select_tests(closure=False)` is the nightly's per-cluster look, `adaptive_apex/health/assignment_health.py` passes it, and that look selects as it did before this build. A close and a builder still owe the closure. **The live nightly was slowed between b12fbaad and the fix, and gave no wrong verdict by this route.** The one figure above for the fix beating the old commit is not a saving claim: one run under an uncontrolled load.
