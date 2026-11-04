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
