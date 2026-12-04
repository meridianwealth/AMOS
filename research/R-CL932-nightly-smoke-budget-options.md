# R-CL932 — what bounds the nightly smoke test's nightly, and on what basis (F118, session A7, 2026-11-20)

The row: CL-932 (F118, logged by A7 through the door at amos-assistant's word; vault fc2c7b5e, door
de73cbb7). `NIGHTLY_BUDGET_S = 1105` in `tests/test_health_nightly_smoke.py` was set as 3x one run of
368 s, which the durations store records as 2026-11-16's fastest, and nothing re-reads it against the
run times the suite records. CL-909 (27ace47f, addendum 1394) cut the nightly itself; this note decides
the bound. Nothing here is built and nothing is asked until step 3 recommends and step 4 has tested.

**Four-step: step 2 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

What should bound the nightly subprocess inside `test_the_real_nightly_runs_clean_in_an_estate_copy`?
And on what basis, given three things measured in R-CL909: the run time varies about 2x with load; it
grows with the stores; and it is about 1.7x longer in a close's linked layout than in an unlinked worktree?

What constrains the answer (carried, not re-litigated):
- Addendum 984 (CL-423, RULED): a budget is three times a measured solo runtime, never widened to pass a
  particular run, and "the first TIMEOUT under a three-times budget re-opens this".
- R-CL720 / F140: a close already carries a per-test hang deadline of 3,600 s (`DEADLINE_S`), as a separate mechanism.
- CL-726 (addendum 1242): the real 02:30 nightly ends itself at its own scheduled limit. So this test's
  bound protects closes and suites, not the live task.

### Measured (derived from data, 2026-11-20; `research/measure_cl932_budget_options.py`)

The store is `data/governance/test_durations.jsonl` in the live tree, read-only: 481 rows for this test,
2026-11-04 to 2026-11-20. Three rows under 120 s are left out as skips (38-40 s).
- **Which rows are post-fix.** A row counts as post-fix only when its commit contains 27ace47f; time is
  not used. On that rule, **0 rows are post-fix**. Rows after the landing came from trees on older commits
  (977-1,262 s at ee572821, ead87605 and 31d02c64).
- **The commit label.** A row's commit is its tree's HEAD, so a run over uncommitted edits is labelled
  with the commit under them. A7's own focused run of the fix (354 s) reads as de73cbb7.
- **Whole test against nightly.** A row's seconds are the WHOLE test. The nightly part is estimated by
  taking out 90 s for the copy and the clone; that is the live-store layout's 73-92 s, chosen a priori as
  the larger. So the nightly estimates are low, and an exceedance count is a floor.

**Spread within a day** (pre-fix, whole test; day: n, min / median / max, max/min):
- 11-04: n 10, 455 / 861 / 907, 2.00
- 11-10: n 66, 365 / 847 / 885, 2.43
- 11-13: n 60, 374 / 608 / 901, 2.41
- 11-14: n 48, 440 / 456 / 529, 1.20
- 11-16: n 11, 368 / 531 / 771, 2.10
- 11-19: n 14, 583 / 941 / 1,208, 2.07
- 11-20: n 26, 354 / 994 / 1,337, 3.77

Over days with three or more rows, max/min has a median of 2.08 and a maximum of 3.77. Rows per day: median 18, minimum 1, maximum 71.

**Post-fix single runs** (R-CL909, nightly subprocess only):
- unlinked: 351 s;
- a copy of the live tree (the close's layout): 605.6 s.

### O1. Keep 1,105 s

- **Measured, pre-fix:** 12 of 478 rows (2.5%) have a nightly estimate over 1,105 s, all on 11-19 and 11-20.
- **The break.** In the close's layout the fixed nightly took 606 s once. A within-day spread of 2.08 (the
  median day) puts that day's slowest run near 1,260 s, over the budget. So timeouts in closes are reduced,
  not removed. It also stands on the one-run base this row names, and it holds only 1.8x of the
  live-layout run, not addendum 984's 3x.
- **Survives?** Only as "no change": it settles nothing CL-932 names.

### O2. 3x one measured solo run (addendum 984's rule, applied as written)

- **Measured.** The budget depends on which run is drawn. 3x a day's fastest nightly estimate ranges
  792-1,558 s across days, and 3x its median 1,097-2,712 s. Post-fix, the layout alone moves it: 3x 351 s
  is 1,053 s unlinked, and 3x 606 s is 1,817 s in the close's layout.
- **The break.** This is the mechanism CL-932 logged. One run from a distribution whose max/min is about 2
  sets a budget anywhere in a 2x range. Which run gets drawn, and in which layout, decides whether closes
  time out.
- **Survives only with two conditions:** state which layout the run is taken in (the close's), and state
  how many runs. That is O3's shape.

### O3. A budget from the distribution of recorded runs

The shape is Berndt, Baltes and Bach 2024's: mean + k·sd, with k from Cantelli's one-sided bound for a
stated tail probability p.

**Measured on the pre-fix rows** (nightly estimates):

| Sample | n | mean | sd | budget at p = 0.05 (k 4.36) | budget at p = 0.01 (k 9.95) |
|---|---|---|---|---|---|
| all days | 478 | 594 | 195 | 1,443 s | 2,531 s |
| 11-19 and 11-20 only | 40 | 890 | 234 | 1,910 s | 3,220 s |

No row exceeds either budget, so Cantelli is conservative here, as a distribution-free bound is.

**The breaks:**
- (a) **No post-fix distribution exists yet.** 0 rows. At a median of 18 rows a day, a sample of 30
  needs about two days of the estate's own runs.
- (b) **The store does not record the layout.** Linked and unlinked runs are mixed in one distribution,
  and R-CL909 measured the two 1.7x apart. The fitted budget is then set by whichever layout ran more.
- (c) **It absorbs a regression.** A budget re-fitted from runs that include a slowdown widens with it.
  That is the hiding the row's own "why" warns of, and Daly et al. 2020's point (graded in R-CL909).
- (d) **A test reading the live store at run time is a live-state test.** It cannot run in the hermetic
  lane (`tests/live_state_tests.json`). So the budget would have to be fitted once and written down, and
  that brings back a dated literal.

**Survives** as a way to DERIVE the literal, if (b) is fixed or the sample restricted to one layout, and
if (c) is answered by tracking the run time apart from the bound.

### O4. Keep 1,105 s and cut the nightly until 3x fits

- **Measured.** 3x within 1,105 s needs a nightly of 368 s or less. In the close's layout it is now 606 s,
  so about 238 s more would have to go. R-CL909's profile names import_closure (175 s), spec
  requirements (101 s) and the capability light pass (about 110 s). All of these were measured on the
  UNFIXED run in an UNLINKED copy; their size in the linked layout is UNMEASURED.
- **The breaks:**
  - It changes health-checker code beyond this row's mechanism.
  - The stores keep growing (Eck et al. 2019's named cause), so it re-opens with the data.
  - It still rests on one-run bases unless O3's derivation is used to check it.
- **Survives** as separate work, not as the bound.

### O5. The subprocess bound is a hang guard only, aligned with the close's per-test deadline

The run time is tracked apart from the bound.
- **Measured.** The slowest pre-fix row (1,337 s, whole test) is 0.37 of R-CL720's 3,600 s.
- **The breaks:**
  - (a) A run outside a close (a plain `pytest`) loads no per-test deadline, so the subprocess bound is
    its only bound. A hang then costs up to that bound before anything is said.
  - (b) The test stops detecting a slowed nightly at all, so a reader of the run time must exist, or the
    slowdown CL-909 found is found next time by a failed close again. The durations store has the data,
    and no reader compares this test's run time with its own history (CL-932's "Today").
  - (c) The bound becomes a number unrelated to any measurement of this test, which addendum 984's rule
    does not allow for a declared budget. Whether that rule governs this test at all, or only
    `release_gates.GATE_BUDGETS_S` (its text), is a SCOPE question. Step 2 must read the ruling for it,
    not assume.
- **Survives** if (b) is built and (c) is settled from the record.

### What step 1 leaves for the later steps

- **Step 2** reads the sources in full text: Berndt et al. 2024 for the derivation and its sample size;
  Luo et al. 2014 and Eck et al. 2019 for raising bounds; Daly et al. 2020 for tracking run time apart
  from a bound. It also reads addendum 984 and CL-597 (addendum 1255) for whether the 3x rule's scope
  includes test budgets.
- **Before step 3, the post-fix rows.** About two days of the estate's own runs give a post-fix
  distribution, tagged by layout if the store can be made to say it. The leaning in step 3 cannot be
  made on pre-fix rows.
- **Not yet broken, and owed to step 1 if step 3 proposes it:** recording each row's layout
  (linked/unlinked) in the durations store.

### Sources this step leans on (graded in R-CL909; re-read in full text in step 2)

| Grade | Source | Used here for |
|---|---|---|
| A | Eck, Palomba, Castelluccio, Bacchelli, ESEC/FSE 2019 | growth as the named cause of timeouts (O4's break) |
| B | Berndt, Baltes, Bach, ICSE-SEIP 2024 (SAP sells the database under test) | O3's shape (mean + k·sd) |
| B | Daly et al., ICPE 2020 (MongoDB Inc. sells a database) | O3(c) and O5(b): a static bound misses changes below it |

No simulation in step 1: the leg here is the replay of the durations store above, and the simulation is
step 4's, against a pre-registration.

**Agreement:** the store and the record agree that no one-run base is stable: the within-day spread is
about 2x and the layout moves a run 1.7x. They disagree on what governs. The record has a ruled 3x rule
whose scope may not include this test, and the store shows no layout, which the rule's "solo runtime"
needs. That disagreement is step 2's.

## 2. Step 2 — every source in full text, graded, and the record read for the rule's scope

*Added 2026-11-20, its own commit. A research-leg agent read sources 1-6 below in full, as PDFs, on
2026-11-20, and quoted from that text. Quotes it marked machine-extracted are not relied on and are
listed under NOT USED. Grades are addendum 411's scale; B names what the reporting company sells.*

### Sources used

| Grade | Source (full text) | Finding, with its quote | Bears on |
|---|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 | about sleeps inside tests, not whole-test bounds: 60% of sleep fixes lengthened an existing sleep, "only decreasing the chance of a flaky failure: running tests on different machines may make the sleep calls time out and trigger the flaky failures again"; and a test-level timeout "is practically useful for preventing a single test from hanging the entire test suite forever" | O1, O2 (raising recurs); O5 (a hang guard's purpose) |
| A | Eck, Palomba, Castelluccio, Bacchelli, "Understanding Flaky Tests: The Developer's Perspective", ESEC/FSE 2019 | Test Case Timeout is where "the size of a single test grew over time without adjusting the max runtime value" (18 tests, 8%); "finding the right timeout is unexpectedly hard"; raising the timeout was the fix in 85% of cases; for suite timeouts, 75% of fixes made the suite faster. Whether raised timeouts recurred is NOT reported | O4 (cut the run); growth as the cause |
| A | Kalibera, Jones, "Rigorous Benchmarking in Reasonable Time", ISMM 2013 (author's accepted manuscript) | "If measurements are not i.i.d., the variance and confidence interval estimates will be biased"; an uncontrolled variable fixed through most of an experiment causes bias, and should be made "either controlled or random"; "20 may be a good choice but use 30 if possible" runs, for a MEAN; "any major change to the system would necessitate re-dimensioning" | O3 (its assumptions; the two-layout mixture) |
| B | Berndt, Baltes, Bach, "Taming Timeout Flakiness: An Empirical Study of SAP HANA", ICSE-SEIP 2024 (SAP sells HANA, the database whose tests these are) | the bound is "Tolhurst's adaption of Cantelli's inequality", a FINITE-sample bound, not mean + k·sd; the search is capped: "the new max duration cannot be larger than twice the value of the highest previous execution time"; about 80 runs per fit; re-derivation NOT built ("the execution time distribution of a test might change over time", a "'cold start' problem"); and against its own optimiser, "a static timeout value of 120 minutes eliminates 99.5 % of flaky timeouts" against its 80%, which SAP adopted as easier "to communicate". Its figures disagree inside the paper (25% against 30%; 50% against 65%) | O3 (method and cap); O5 (a static generous bound beat the fitted one there) |
| B | Lam, Muşlu, Sajnani, Thummalapenta, "A Study on the Lifecycle of Flaky Tests", ICSE 2020 (Microsoft; its own projects) | for four of five sampled tests where a wait or timeout was raised as the fix, lowering it again left the failure rate unchanged: "these time values actually have no effect on the tests' flaky-test-failure rates"; "Microsoft does not encourage developers to fix their Async Wait tests by increasing the time value" (5 tests) | O1, O2 (a raise is not shown to fix) |
| B | Daly, Brown, Ingo, O'Leary, Bradford, "The Use of Change Point Detection to Identify Software Performance Regressions in a Continuous Integration System", ICPE 2020 (MongoDB Inc. sells the database) | a static threshold "led to a lot of alerts for changes on noisy tests"; replaced by change-point detection over 100-500 results per series, which "contrasts with processing results for correctness tests in which the pass/fail result is determined at run time"; it "cannot tell you anything about the most recent test run", and handles IID noise "but not ... correlated noise" | O5 (b): run time tracked apart from pass/fail, and that tracker's limits |
| C | pytest-timeout README (its maintainers; nothing measured) | "designed to catch excessively long test durations like deadlocked or hanging tests", "not designed for precise timings or performance regressions" | O5, as design intent only |
| C | Bazel Test Encyclopedia (Google's spec of its own tool; nothing measured) | fixed classes 60 / 300 / 900 / 3,600 s; "you should generally set your timeout as tight as you can without incurring any flakiness" | against O3; the static-class view of O5 |

**Against, as step 2 requires.** Berndt argues against its own fitted bound and for a static generous
one. Bazel argues for tight, coarse classes. Daly argues against using any single-run threshold to
detect slowing.

### NOT USED (not read in full text, or machine-extracted only; nothing above rests on them)

- Stellato, Van Parys, Goulart 2017 (the finite-N Chebyshev bound): its text came only through the fetch tool's extraction.
- Saw, Yang and Mo 1984: paywalled; citation only.
- Berndt et al. ESEM 2024, Laaber et al. EMSE 2019, Bulej et al. ICPE 2020, Fowler 2011: read for R-CL909 by extraction, not re-read in full text this step.
- Lam et al. ISSRE 2020, Xia et al. ICSE 2023, Georges et al. OOPSLA 2007: not fetched.

### The record, read for the 3x rule's scope

- **Addendum 984's heading.** "the budgeted simulation gates run at most TWO at a time across every
  session, and each declared budget becomes THREE times its measured solo runtime". Its reading:
  "`release_gates.GATE_BUDGETS_S` entries become three times each gate's recorded solo measurement". The
  rule's text governs gate budgets and does not name a test's subprocess timeout.
- **Who carried it to this test.** CL-597 under addendum 1255 (session A7, me), by analogy. My own
  station-3 note says "a declared budget by addendum 984's rule (3x solo). No ruling needed"
  (`research/R-F118-station3-2026-11-16.md`, line 15).
- **What the record already held then.** Addendum 1105's LEFTOVERS line, recorded before that base was
  taken: "the recorded runs swinging 346 s to 928 s under load". So the record held the spread when the
  single-run base was chosen.

### What step 2 changes in step 1

1. **O3's method was wrong in step 1.** I used the asymptotic Cantelli multiplier (k = √((1−p)/p))
   on mean + k·sd. The full text's method is Tolhurst's finite-sample bound, with a cap at twice the
   highest recorded run. That is a method fault, so the next commit goes back to step 1 and recomputes O3.
2. **A new option, O6 (Berndt's cap): twice the highest recorded run.** It must be broken alone on the
   store in that same return to step 1.
3. **O3's assumptions are testable on our store, and step 1 did not test them.** Kalibera's i.i.d.
   condition and the two-layout mixture are both open: a lag-1 autocorrelation and a split by day are
   owed in the return to step 1.
4. **O1 and O2 are weakened, not refuted.** No source measures how often a raised timeout recurs. Lam's
   five tests and Berndt's re-adjustment counts are the nearest.
5. **O5 is strengthened on purpose and weakened on mechanism.** Purpose: Luo, pytest-timeout, Daly, and
   Berndt's adopted static bound. Mechanism: Berndt records that about half the timeouts left "were not
   interrupted after reaching the configured timeout value", so whether a Windows `subprocess.run`
   timeout ends the nightly's process tree is UNMEASURED here.
6. **Scope.** Addendum 984's text does not reach this test's bound, and I carried it there. Whether the
   bound is governed by that rule at all is put in step 3 as a question, not assumed either way.

## 3. Step 1, returned to after step 2 — O3 recomputed by its source's method, O6 broken alone, and the i.i.d. condition measured

*Added 2026-11-20, its own commit, because step 2 found a method fault in step 1 (O3) and added an
option (O6). Same store, same script (`research/measure_cl932_budget_options.py`, its new
`return_to_step1`), same rule for post-fix rows (still 0). Step 1's own O3 lines are left as they were
printed; this section supersedes them.*

### The i.i.d. condition (Kalibera and Jones), measured

- **Not independent.** The lag-1 autocorrelation of the 478 nightly estimates, in time order, is
  **0.665**; a white series would sit inside about ±0.091.
- **Not identically distributed.** Day medians move 366 to 904 s across 16 days:
  771, 500, 590, 652, 549, 757, 762, 583, 518, 366, 409, 441, 471, 496, 851, 904.
- **What follows.** Every distribution bound read in step 2 assumes i.i.d. runs, and this series fails
  both halves, on unfixed code and with the layouts mixed. Kalibera's words apply: the estimates "will be
  biased".

### O3, recomputed by Tolhurst's finite-sample bound (Berndt et al. 2024, equation 1)

| Sample | n | budget at p = 0.05 | budget at p = 0.01 |
|---|---|---|---|
| all days | 478 | 1,459 s (λ 4.44) | 2,712 s (λ 10.87) |
| 11-19 and 11-20 | 40 | 1,900 s (λ 4.26) | unreachable |
| 11-14, one quiet day | 48 | 479 s (λ 4.70) | unreachable |

Step 1's asymptotic figures were close at large n (1,443 and 1,910 s at p = 0.05). The difference is at
small n: the bound's floor is 1/(n+1). A tail of p = 0.01 is unreachable below 99 runs, and p = 0.05
below 20.

**Out of sample** (fit on one day's rows, score the next day's):
- **Fit at all:** 7 of 14 day pairs only. The other seven have fewer than 20 rows (8 to 18).
- **Where it fit and held:** six of the seven fits held, 0 over on the next day.
- **Where it broke:** the fit on the quiet day 11-14 (479 s) had **22 of 48** of 11-15's rows over it.
  This is the autocorrelation in practice: a budget fitted on a quiet stretch fails on the next busy one.

**O3's break, completed.** Fitted on our series, the bound is either loose enough to be unremarkable
(1,459 s from all days) or wrong the next day (479 s from a quiet one). Its own assumption fails, and a
fit needs 20 runs or more before p = 0.05 even exists. It survives only as a check on a figure chosen
otherwise, never as the source of the figure.

### O6, new: Berndt's cap, twice the highest recorded run

- **Out of sample**, using only the rows BEFORE each day: the cap ran 1,634 to 2,235 s, and **0 rows
  of any later day exceeded it** (0 of 467).
- **On the post-fix single runs:** 2 × 351 = 702 s unlinked; 2 × 606 = 1,212 s in the close's layout.
- **The breaks:**
  - (a) It only rises: one slow run sets it for good, so a slowed nightly widens its own bound (Daly's
    and the row's point).
  - (b) It is a max, so it rests on the one slowest run and not on a single typical one. That makes it
    stable, but sensitive to one bad sample: 2,235 s comes from one 1,337 s whole-test row.
  - (c) Taken on post-fix rows only, it would need its own history first, about 2 days (step 1).
  - (d) Berndt used it as a SEARCH CAP for the optimiser. Adopting it as the bound itself is our
    extension, untested in the source.

### What the return to step 1 leaves for step 3

The distribution-based options (O3 and O6) are not sound sources for a number on this series as it
stands. One is broken by the i.i.d. failure, the other by ratcheting. That points step 3 toward bounds
whose basis does not need a stable distribution: a hang guard set from purpose (O5), with the run time
tracked apart. Whether the 3x rule governs this test at all (step 2, item 6) also stays open for step 3.
The post-fix rows still decide the layout question.

**Agreement:** the store and step 2's sources now agree that the series breaks the distribution
methods' i.i.d. assumption (lag-1 0.665; day medians 366-904 s). The sources disagree with each other
on tight against generous. The store shows a quiet-day fit failing 22 of 48 the next day, which is
evidence against tight fitted bounds here.

## 4. Step 1, returned to again — the post-fix rows, what grew, and the 203 s failure

*Added 2026-12-04, its own commit, before step 3, because step 1 said the leaning could not be made on
pre-fix rows. Measured on this tree (05c166c0); the stores named per line. Read-only on every live store.*

### The post-fix rows (derived from data: `data/governance/test_durations.jsonl`, live tree; `research/measure_cl932_step3_postfix.py`, its output committed at 05c166c0)

- 82 post-fix rows (commit contains 27ace47f). Whole test: median 968 s, p90 1,168 s, max 1,335 s.
  **18 of 82 over 1,105 s.** Day medians rose from 580 s (11-20) to 1,158 s (12-03).
- 3 post-fix FAILED rows: 1,335 s and 1,308 s (whole test over the bound by the copy and clone time,
  consistent with a timeout of the nightly), and 203 s (below).
- **Solo rows** (a session that ran this one test, `tests` 1): day medians 749 s (12-02) and 985 s
  (12-03). The growth is not only suite load.

### What grew (measured: `research/R-CL932-stamped-run-2026-12-04.txt`)

The test throws the nightly's stdout away, so its step stamps (F120 / CL-1029, `health/nightly_phases.py`)
were never kept. A scratchpad harness that mirrors the test and keeps stdout ran once at 05c166c0:
- **copy 182.6 s, clone 22.9 s, nightly 930.7 s, rc 0: whole 1,136 s, over 1,105 s.** The nightly's
  930.7 s is under the bound alone (the bound is on the subprocess), with 16% left.
- Step 1 took 90 s a priori for copy and clone; measured 205.5 s here (and 216.8 s in the second run).
  So step 1's nightly estimates (whole minus 90 s) were HIGH, not low, by about 115 s on today's stores.
  Its exceedance counts are corrected in that direction, not the other.
- Longest steps: **8 (the capability light pass) 221 s**, 6j (HC-REACH) 179 s, **6t-c 94 s**, 6s 70 s,
  6v 47 s. Step 8 was about 110 s in R-CL909's profile (1,092.5 s run, pre-fix): about 2x.
- **Steps added since 27ace47f:** 6t-c, 6t-d and 10, together 113 s (6t-c 94, 6t-d 19, 10 0).
- **Not separable on one day's stores.** The same copy with 27ace47f's code checked out stops at start:
  `TypeError: SuiteRecord.__init__() got an unexpected keyword argument 'carried_from'`. The old code
  cannot read today's stores. So "code grew" and "stores grew" are not split by experiment; the 113 s of
  added steps is code, step 8's doubling is UNATTRIBUTED between the two.
- **Ruled out: step 6za.** In the LIVE nightly of 12-04 (the one stamped night, `data/health/runner.log`)
  6za took 4,153 s of 5,131 s: it re-verifies every CLOSED assignment with its tests (59 today, 45 on
  11-20). In the estate copy it is not among the ten longest steps. It is the live nightly's grower,
  not this test's, and it is outside this row (it bears on the live nightly's PT3H, CL-726).

### The 203 s failure (the row: 2026-12-04 13:29Z, commit dd7350f1, lane hermetic, 12 workers)

- The row failed FOUR tests together: this one, `test_health_benchmark.py::test_every_logged_fault_has_a_class_and_no_class_is_invented`,
  `test_cl577_rule_programme.py::test_the_bound_holds_when_the_f04_state_could_not_be_built` and
  `test_spawn_provenance_gate.py::test_plant_a_shape_only_drive_refuses_the_rule_convention_families`.
- The store keeps no failure text, so its cause is **UNREAD** (R4 (b): silence is not an explanation).
- What is measured: HEAD contains dd7350f1, and the run at HEAD above was rc 0. It does not reproduce on
  the code. At 203 s it is no timeout. A failure that fast, beside three unrelated reds in one run, reads
  as the state of that tree at that moment, not as this bound; that is an inference, not a finding.
- What it shows for this row: **a red of this test carries no reason anyone can read later.** The
  assertion message holds the nightly's last 1,500 characters of stderr, and the durations row holds
  none of it.

### A mechanism finding the bound depends on (read in code; `governance/release_gates.py` `_default_runner`)

- The test runs the nightly with `subprocess.run(..., capture_output=True, timeout=NIGHTLY_BUDGET_S)`.
- `release_gates._default_runner` records, measured 2026-10-20: *"a gate that leaves a child holding its
  output pipe hung `subprocess.run(timeout=...)` for three days, because the timeout kills only the direct
  child and then waits on the pipe."* Its cure: output to a FILE, a new process group, and `kill_tree`.
- So this test's bound is a hang guard that may not end a hang: if the nightly leaves a child holding the
  pipe, the timeout fires and the test still waits. Whether the nightly does so in an estate copy is
  UNMEASURED; step 4 must plant it.
- The per-test deadline (`pytest_plugins/amos_test_deadline.py`, 3,600 s) ends the whole pytest process
  with `faulthandler` `exit=True`. If it fires here, the nightly child and the estate copy are left behind
  (nothing in the test's `finally` runs).

### What this return leaves for the next step

1. O1 (keep 1,105 s) is refuted on post-fix data: 2 timeouts in 82 runs, and the nightly alone at 931 s
   today, 84% of the bound, while its steps keep being added (113 s since the fix).
2. O4 (cut until 3x fits) is infeasible: 3x within 1,105 s needs 368 s; the nightly is 931 s.
3. The growth is real, in this test's own nightly, and partly added code. Detecting it is a per-step
   budget on the nightly's stamps. That is drafted as its own row, F275-NIGHTLY-STEP-BUDGET (ledger,
   addendum 1566's second dated note), held by amos-assistant. This row must not build a second one.
4. Any bound must end what it bounds: the pipe-holding hazard above applies to the bound as written.

**Agreement:** the store (post-fix rows) and the stamped run agree that the nightly grew and that 1,105 s
no longer holds it under load. They disagree with step 1 on the copy time (205-217 s measured against
90 s assumed), and step 1 is corrected here. The code reading (release_gates' measured three-day hang)
adds what neither store shows: the bound as built may not end a hang.

## 5. Step 3 — the options refined from steps 1 and 2 and section 4, and the recommendation

*(2026-12-04, at step 3:)* **Four-step: step 3 of 4**

### Where each option stands after section 4

- **O1, keep 1,105 s: REFUTED** on post-fix data (section 4, item 1).
- **O3 and O6, a bound fitted to the series: REFUTED as a source of the figure** (section 3: lag-1 0.665,
  a quiet-day fit failing 22 of 48 the next day; O6 ratchets with every slow run). Kept as checks only.
- **O4, cut the nightly until 3x fits: INFEASIBLE** (368 s needed, 931 s measured).
- **O2, 3x one measured run:** 3 × 930.7 s = 2,792 s today. It still draws one run from a 2x spread
  (section 1), it has to be re-measured as the nightly grows, and each re-measure widens it. It is a
  SPEED claim the test cannot keep: the nightly has gained 113 s of steps in two weeks.
- **O5, a hang guard set from purpose, with the run time tracked apart:** strengthened by section 4. The
  speed claim has an owner being drafted (F275-NIGHTLY-STEP-BUDGET, on the nightly's own stamps). But
  section 4 found two defects O5 must answer, or it is no guard at all:
  - (a) the pipe hazard: `subprocess.run(timeout=)` waits on a pipe a surviving child holds;
  - (b) the deadline hazard: if the per-test deadline fires first, nothing cleans the copy or the child.

### Refinement: O5', the guard ends what it guards and says where it was

O5 refined, and the only new option this step adds. It was broken alone in section 4's terms before
being written here:
1. **The figure is read, not written.** The nightly's bound is the time left under the per-test deadline,
   less a cleanup allowance:
   `bound = test_deadline.deadline_s() − (seconds this test has already used) − CLEANUP_S`.
   - `deadline_s()` is the plugin's own reading (3,600 s, or `AMOS_TEST_DEADLINE_S`), imported, never
     copied, so the guard moves with the deadline.
   - With today's 205 s of copy and clone, the bound is about 3,600 − 205 − CLEANUP_S.
   - `CLEANUP_S` is the ONE new number: the time to kill the tree, read the output and remove the copy.
     It is **derived from data in step 4**, as 2x the measured worst of those three acts. Chosen a priori
     for the factor of 2, from Berndt's cap (section 2), which is the only multiplier on a maximum the
     sources support. If the measured cleanup cannot fit (bound under 1,200 s, about 1.3x today's nightly),
     O5' is dropped, not tuned.
2. **The guard ends the whole tree.** Run the nightly as `release_gates._default_runner` does: output to a
   FILE, never a pipe, in a new process group, `p.wait(timeout=bound)`, then `release_gates.kill_tree`
   (imported, not copied; checklist item 7).
3. **A red names where the hours went.** On a timeout or a non-zero exit, the assertion message carries
   `nightly_phases`'s reading of the nightly's own stamps: the step open at the cut (a floor) and the
   longest finished steps. A red of this test then says which step grew, without anyone re-running it.
   That is what the 203 s red lacked.

**What it does that the check does not require (R3):** it ends the nightly's whole process tree and the
copy on every path; it moves with the per-test deadline instead of being re-measured; it names the step on
a red. The test's assertions are unchanged.

**What it gives up, stated:** this test no longer says "the nightly got slow" below about 3,000 s. That
claim moves to F275's per-step budget on the live nightly's stamps, which run the same step code every
night. Until F275 is built, a slowing nightly is visible in the live nightly's receipt
(`nightly_phases.report_line`, the step that grew most against the previous night), and alarms nowhere.
That is a LIMIT carried to the addendum, not hidden.

### Settled rulings it touches (checklist item 6)

- **Addendum 984's 3x rule.** Step 2 read its text: it governs `release_gates.GATE_BUDGETS_S`, not this
  test. O5' sets no speed budget, so it neither applies nor re-opens 984. The figure 1,105 s carried
  984's form ("3x a solo run"); O5' retires that form here, and says so in the test's own dated note.
- **CL-597 (addendum 1255)** set the 1,105 s literal. O5' replaces it; CL-597's reason (a close timing out
  on unchanged code) is the reason for the change.
- **R-CL720 / F140, the per-test deadline:** read, not changed.

### The recommendation: O5'. Reasons, from the steps

1. It is the only option that survives section 4. O1 and O4 are refuted, O3 and O6 are refuted as
   sources, and O2 makes a speed claim that grows out of date as steps are added.
2. Its one new number is a cleanup allowance, measured in step 4. It is not a guess at the nightly's
   speed.
3. It closes the hang the bound exists for: the pipe-holding child that hung a gate for three days
   (release_gates, 2026-10-20), and the orphaned copy if the per-test deadline fires.
4. It duplicates nothing: the kill, the deadline and the stamp reader are imported. And it builds
   nothing that F275 owns.

### The pre-registration's form, fixed here before step 4 runs anything

Step 4 commits its pre-registration before any gate script or test. It must contain at least:
- **P-hang (RED plant):** a stand-in nightly that leaves a child holding stdout and sleeps.
  - Under the shape as built (`subprocess.run`, `capture_output`, `timeout`), the call does NOT return by
    `timeout + 60 s`. This is the hazard, expected RED.
  - Under O5', the guard returns by `bound + 60 s`, and no process of the tree survives.
- **P-slow (RED plant):** a stand-in that stamps three steps and sleeps in the third. The red message names
  the third step as open, with its floor.
- **Twin (GREEN):** a stand-in that exits 0 at once. Clean, no kill.
- **CLEANUP_S measured:** kill, read and removal of a real estate copy, timed on this tree. The figure is
  2x the worst of N ≥ 3 runs, and N is stated in the pre-registration.
- **Replay on the 82 post-fix rows:** with each row's nightly estimate taken as whole − 205 s, the count
  that would have hit O5's bound. Expected 0. It is reported whatever it is.
- **Not reached by step 4:** the real nightly hanging. No hang has been observed; the plants stand in.

## 6. Step 4 — pre-registration of the R-CL932-1 break-test (committed before the gate script and before any build)

*(2026-12-04, at step 4:)* **Four-step: step 4 of 4**

**Simulation leg (planted run):** scripts/mc_r_cl932_1_hang_guard.py

**Gate.** `scripts/mc_r_cl932_1_hang_guard.py`. It does not exist at this commit. It is committed ALONE, in a
commit carrying nothing but itself, after this pre-registration, and it is not edited before the results.
- It judges the PROVISIONAL build of O5': a function `guarded_run` in
  `adaptive_apex/governance/test_deadline.py`, built after the gate is committed. The gate imports it, and
  the build's commit is recorded in the result.
- The "as built" shape is the test's call as it stands at 579d8b7f: `subprocess.run(..., capture_output=True,
  text=True, timeout=T)`. The gate carries it literally.
- **No randomness and no seed.** The plants are deterministic processes. The R24 literal's seeds field
  records "none" with that reason. There is no fixed/fresh pair because nothing is drawn.

**The stand-ins, written by the gate into its own scratch:** one Python script with three modes.
- `hang`: start a child (`sleep 600` in Python) that INHERITS stdout and stderr, then sleep 600 s itself.
- `slow`: stamp steps `s1`, `s2`, `s3` with `nightly_phases.Steps` on the real clock (sleeping 1 s in each
  of s1 and s2), then sleep 600 s inside s3.
- `ok`: print one line and exit 0.

**Criteria. Each passes or fails; the break-test PASSES only if H2, H3, H4 and C1 all hold:**
- **H1 (the hazard, expected RED):** with the `hang` stand-in and T = 20 s, the as-built call has NOT
  returned by T + 60 s (the gate gives up on it at 80 s, from a watcher thread, and then kills the tree by
  PID). Reported either way.
  - *Materiality:* H1 holding is the evidence for O5' item 2.
  - If H1 fails (the call returns), item 2 stays as defence, with that reason struck, and the ask says so.
- **H2:** `guarded_run` with the `hang` stand-in and bound 20 s returns by 80 s with a timeout reading.
  Afterwards, NO process of the tree is alive: the stand-in's PID and the child's PID, which it prints
  first, are each checked with `tasklist /FI "PID eq n"`.
- **H3:** `guarded_run` with the `slow` stand-in and bound 20 s returns a timeout reading. The message built
  from its output names `s3` as the step open at the cut, and `s1` and `s2` as finished.
- **H4 (the twin):** `guarded_run` with `ok` returns rc 0, no timeout, within 30 s, and its output holds the
  line.
- **C1, CLEANUP_S, derived from data:** three times, on this tree, the gate:
  - makes a real estate copy with `benchmark.make_estate_copy` and `git_env.private_clone`, exactly as the
    test does;
  - times (i) `kill_tree` on an exited `ok` stand-in, (ii) reading a 1 MB output file, and (iii) the test's
    own `_remove` of the copy, summed.
  - CLEANUP_S = 2 × the largest of the three sums, rounded up to 10 s. The factor is a priori, from Berndt's
    cap (section 5).
  - The bound today = 3,600 − 205 − CLEANUP_S, with 205 s the copy and clone measured in section 4.
  - **C1 passes if that bound is ≥ 1,200 s.** If it does not, O5' is DROPPED, not tuned (section 5).
- **R1 (replay, reported, not a pass/fail):** over the 82 post-fix rows, the count with
  (whole − 205 s) > the bound. Expected 0.

**What would withdraw the recommendation:** H2, H3, H4 or C1 failing. The ask then goes back to step 3, with
the failure as its first line. Nothing is re-run to change a reading.

## 7. Step 4 — results, against the pre-registration at 158137c0, gate d0f7bc5a

*(2026-12-04.)* One run of record: `py -3.14 scripts/mc_r_cl932_1_hang_guard.py --copies 3`, at HEAD
97dd9d79 (the PROVISIONAL `guarded_run` build, committed before the run). Its whole output:
`research/R-CL932-1-gate-result-2026-12-04.txt`. **Verdict: PASS** (H2, H3, H4, C1 all hold).

- **H1, the hazard: REPRODUCED.** The as-built call (`subprocess.run`, `capture_output`, timeout 20 s), on
  a stand-in whose child holds stdout, had NOT returned at 80 s. It returned only after the gate killed the
  tree by PID; what it then raised was the `TimeoutExpired` it owed 60 s earlier. So the test's bound as
  built does not end what it bounds when a child holds the pipe. O5' item 2 stands on evidence, not as
  defence only.
- **H2: PASS.** `guarded_run`, same stand-in, bound 20 s: returned at 21.6 s with a timeout reading. Both
  PIDs (2620, 69388) were dead afterwards.
- **H3: PASS.** The cut run's reading: *"last stamped night 2026-12-04T15:35:11Z CUT after 0 min; longest
  steps: s1 1 s, s2 1 s; open at the cut: s3 at least 0 s"*. It names s3 open, s1 and s2 finished.
  - Disclosed: the gate calls `guarded_run` without `wall`, so the cut is stamped at the last stamp the
    run printed. The floor therefore reads 0 s, a LOWER bound as the docstring says.
  - The test passes `wall=time.time`, and `tests/test_cl932_guarded_run.py` plant 3 checks the reading
    with a real cut stamp.
- **H4: PASS.** The `ok` stand-in: rc 0, no timeout, 0.7 s, its line read.
- **C1: PASS.** Three real estate copies of this tree. Kill + read + remove took 69.9 s, 58.6 s and 59.3 s;
  removal is almost all of it (57.5-68.8 s), and nothing was left behind.
  - CLEANUP_S = 2 × 69.9, rounded up to 10 s = **140 s**.
  - Bound today = 3,600 − 205 − 140 = **3,255 s**, which is ≥ 1,200 s.
- **R1 (replay, reported):** 82 post-fix rows, **0** over the bound. The two timeouts under 1,105 s would
  not have timed out.

**Agreement:** the gate, the store and the code agree.
- The hazard is real (H1), and the built guard ends it (H2).
- The cleanup allowance is small beside the deadline (C1).
- None of the 82 recorded post-fix runs comes near the new bound (R1).

The one disagreement is disclosed, not resolved by the gate: the new bound no longer detects a slowed
nightly. That stays a LIMIT carried to F275-NIGHTLY-STEP-BUDGET (section 5).

**What the ask is.** R-CL932-1, PROVISIONAL and built: retire the 1,105 s budget's form (3x a solo run) for
this test. In its place, a hang guard read from the per-test deadline less CLEANUP_S = 140 s (derived from
data). The run goes through `guarded_run`, and a red names the step the nightly was in.
