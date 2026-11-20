# R-CL837-1 — which live-state tests a builder runs before landing, and what a red there does

F234-LIVE-LANE-UNCHECKED, row CL-837. Session A12, worktree wt-A12,
2026-11-20. Four steps, one commit each. amos-assistant, 2026-11-20 ~14:45Z,
on Hussain's word (ledger 6d451fde): R-CL837-1 stays in force as built but was
sent back for not running the four steps; run them in a new note.

## The question

R-CL837-1 is the PROVISIONAL self-resolved at the F234 build (3e4ef7b5,
addendum 1387), carried in `FIX_DRILL.md`'s dated addition of 2026-11-20:
*"the focused run now also runs the live-state tests of its own set, and the
hand-off reports them as a second count."* The build's research is
`research/R-CL837-live-lane-before-landing.md` (the gap, the route, the replay
on d6118f40 and c4767934).

**The question for Hussain:** before a change lands, which of the live-state
tests (`tests/live_state_tests.json`) should its builder run, where, and what
should a red there do?

What is not in question: §28.F (a worktree carries no link onto the live
stores), CL-378 (the live-state tests are kept and run in their own lane), and
the nightly promotion's whole live lane, which stays under every option.


## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| A | As before CL-837: the hermetic lane deselects the live-state tests by name and nothing runs them before landing; the nightly promotion's live lane is the first reader. |
| B | As built (provisional R-CL837-1): `focused --run` and `select --run` run the live-state nodes of their OWN set in the sealed live lane on a snapshot of the tree; a second count; a red is read again at the unchanged commit and labelled; blocks nothing; `--no-live` declines and names every node. |
| C | Run the WHOLE live lane (every declared node) before every landing. |
| D | B, and a red labelled as this change's (or an INCOMPLETE lane) REFUSES the landing in `tools/safe_commit.py`. |
| E | No builder leg: the close runs the live-state nodes of the cluster's paths. |
| F | Fewer live-state tests: rewrite them onto fixtures so the hermetic lane runs them. |
| G | B, but the live leg reads the live-state nodes of the CLOSURE set of the change's paths, while the hermetic count stays the focused set. |

### The store, and the measurement

Measured on this tree and the live stores, read-only, 2026-11-20, wt-A12 at
de0c324a, by `research/measure_r_cl837_1_options.py` (derived from data). The
store is `data/governance/promotion_acts.jsonl`: every promotion_fail row
carries the sealed record of the commit it read, and
`record.sealed.lanes.live.failing` names each live-state node red that night.
Fifteen rows, 2026-10-29 to 2026-11-18. The run logs
(`data/governance/promotion_runs/`) add 2026-11-19 (1 red) and 2026-11-20
(0 red), counts only.

* **Episodes:** a node red on consecutive recorded nights. There are **18**.
  Six were already red on the first recorded night (left-censored: no window
  to read). Twelve have a window, in **three files**:
  * `tests/test_cost_coverage.py` (1 node), red 2026-11-17 to 2026-11-19,
    *"assert 50 == 18"*. A CODE red: d6118f40 registered 32 schedules
    (CL-823). Window 633 commits.
  * `tests/test_f132_t2_reads_and_journal.py` (10 nodes), red 2026-11-10 and
    11-11, *"AttributeError: module 't2_head' has no attribute
    '_await_fill'"*. A LANE red: 117b3378 (2026-11-09) declared these nodes
    in `tests/live_state_tests.json`, which put them into a lane where they
    failed; 50873ba9 (*"the F132 gate runs in either sealed lane"*) cleared
    it. Window 47 commits.
  * `tests/test_availability_verdict.py` (1 node), red 2026-11-06 only,
    *"json.decoder.JSONDecodeError: Expecting value: line 1 column 1"*. A
    STORE red: an empty store file, cleared the next night with no code
    change bearing on it. Window 249 commits.
* **Reach, by today's index applied to each window** (LIMIT: today's index
  and manifest; reach is not proof of cause):

  | Episode file | window commits | focused set holds it | closure set holds it | the commit that caused it, and is it reached |
  |---|---|---|---|---|
  | test_cost_coverage | 633 | 12 | 45 | d6118f40: focused YES |
  | test_f132_t2_reads_and_journal | 47 | 0 | 1 | 117b3378: closure only |
  | test_availability_verdict | 249 | 0 | 3 | none (a store) |

* **Repeat readings** (the same commit read on more than one night): 760a4ae2
  three nights, 694423ee three nights. **0 nodes differed** across the 4
  repeat pairs (183 to 184 nodes a reading, about 735 node-pair readings, a
  day apart).
* **Red nights per episode:** 1, 2 (x11), 6, 7, 14 (x4). The four 14-night
  episodes are left-censored, so their start is unknown.
* **Cost, measured today on this tree** (`live_lane_check.run`, sandbox off):
  * the whole live lane (67 files, 137 declared ids, 186 collected): GREEN,
    **360 s wall** (lane 246 s, the rest the snapshot and export);
  * a median closure-set leg (7563a569's paths: 7 files, 12 nodes): GREEN,
    **90 s wall** (lane 6.8 s);
  * the F234 note's one-file leg: 81 s. The export is a fixed ~80 s.
* **How often a set holds a live-state node** (last 300 commits): focused 33%
  (the F234 note), closure 50% (150 of 300 today; median 7 files, max 61).
* **Landings per day** (non-merge commits on this branch's history): 171,
  9, 235, 246, 214, 285, 300 for 2026-11-13 to 11-20 (11-15 none).
* **Close lag** (`data/governance/close_queue.jsonl`, 112 closes with a
  submit and a finish): median **10.0 h**, p90 71.4 h, max 85.5 h. F128's
  close, the cluster of d6118f40, was submitted at 19:26Z on 11-16, cancelled
  twice and has not finished.

### Each option broken

| Option | What breaks it, measured |
|---|---|
| A | All 18 episodes landed. Median 2 red nights, up to 14. The cost_coverage red (d6118f40) hid every assert after its first, so its meeting set did not run while it was red (CL-823, carried from the F234 note's Gap). The red is carried by whoever lands next and is not theirs. |
| B | Reaches **1 of the 3** windowed episode files (cost_coverage, at d6118f40, which the F234 replay read RED WITH THIS CHANGE). It misses f132: the change that caused it changed only the MANIFEST, and a manifest change selects no test in the focused set. It misses availability, which no pre-landing leg prevents. Cost: ~80-90 s on 33% of landings, about 70-100 runs a day at today's rate. Carried from the F234 note's Pre-mortem: `--no-live` returns state A with the nodes named; a store moving between the two readings mislabels a red (0 flips in ~735 day-apart node-pair readings, so the rate is small but unmeasured at a two-minute gap); ten sessions exporting at once is unmeasured. |
| C | Reaches all three episode files at the first landing after the break, whoever makes it. Cost: **360 s on every landing**, 210-300 a day: 21 to 30 machine-hours a day on one machine already running ten sessions. A red found at another builder's landing is labelled carried by the second reading, so it reaches no one who owns it. |
| D | Reach as B (1 of 3). It adds a REFUSAL to the commit route on a lane that reads stores the builder does not own. An INCOMPLETE lane (export failure, timeout) would block every landing in the set; no export failure rate is measured. It turns the focused set, a check under the 2026-11-13 ruling ("RECOMMENDATION TAKEN"), into a gate, which re-opens that ruling: the close is the full gate. |
| E | Finds a red only after it has landed, a median 10 h later and in the worst case never: the cluster of d6118f40 has not closed in four days. The close's check T records these tests as not run by design (CL-648), and `handoff_check.verify` is under another session's claim (the F234 note). It is B moved to after the harm. |
| F | Re-opens CL-378 (*"kept, never deleted or rewritten onto fixtures"*). The cost_coverage red WAS a live-content mismatch (50 targeted names against 18): on a fixture it reads whatever the fixture says. 137 declared ids in 67 files would each need a fixture that tracks a live store. |
| G | Reaches **2 of the 3** episode files: cost_coverage (focused and closure), and f132 at 117b3378, because the closure of a manifest change holds the files it declares. Availability is still not prevented (a store). Cost: ~90 s at the median on 50% of landings; the widest closure (61 files) costs about the whole lane. Breaks: closure reach is broad and mostly not cause (cost_coverage in 45 window commits, 12 focused); and it ADDS tests to what a builder runs, which the 2026-11-13 ruling's set does not hold, so it touches that ruling where B does not. |

### What step 1 leaves for step 2

* Is a pre-landing run of tests that read live stores worth its cost, or is it
  the "unreliable tests presubmit" the F234 note's contrary sources warn
  against? (A, B, C, G)
* Does a refusal on such a lane help or harm (D)?
* Is re-reading at the parent a sound way to attribute a red (B, C, D, G)?
* Is a whole-suite run at a later point (E, the nightly) the known remedy?

## 2. Step 2 — graded sources, full text, at each break

Read on 2026-11-20 by a research leg for this note. Memon 2017, Luo 2014,
Parry 2021, Gligoric 2015 and Legunsen 2016 were read as whole PDFs. The SWE
book ch. 23, the Chromium CQ document and Machalica 2019 (arXiv HTML) came
through a fetch tool that returns extracts: their quotes are verbatim as
returned, marked (extract), and should be re-read whole before more weight is
put on them. A quote marked (trunc.) is cut by the tool mid-sentence.

**Two scope limits on every row.** No source studies tests that read LIVE
production stores; the nearest says so itself (Gligoric 2015, §7: *"At the
moment, Ekstazi offers no special support for dependencies other than files
(e.g., databases and web services)."*). None is Python at our scale: the
corpora are Java open source, Google TAP and Facebook mobile.

### At the breaks of A, C and E: a run before landing, or only after?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | Google TAP team with UMD; peer-reviewed ICSE-SEIP, one company; interest reputation and compute | Memon et al. 2017, "Taming Google-Scale Continuous Testing", static.googleusercontent.com/media/research.google.com/en//pubs/archive/45861.pdf, §I | *"in the best case, a developer who submitted code has to wait for at least one milestone before being notified of test failures."* and *"we have observed unacceptably large delays of up to 9 hours."* | Post-submit batching at one commit a second. The cost of finding late, which is E's break (median 10 h). The authors: *"Our hypotheses are supported by our preliminary data but not yet fully tested."* (§VI) |
| B | Facebook authors; peer-reviewed ICSE-SEIP 2019, one company; interest reputation | Machalica et al. 2019, "Predictive Test Selection", arxiv.org/html/1810.05286v2, §II-B4 (extract) | *"Less thorough testing at diff- and land-time would cause developers to learn about errors that need to be corrected at a later time, in the extreme case at the stabilization phase."* | Argued, no figure. Bears on A and E |
| B | Google practitioners; O'Reilly sells the book, Google's interest reputation | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 23 "Presubmit versus post-submit", abseil.io/resources/swe-book/html/ch23.html (extract) | **Argues the other way:** *"Our general rule of thumb is: only fast, reliable ones."* and *"On post-submit, you can accept longer times and some instability, as long as you have proper mechanisms to deal with it."* | Argued. Its remedy for live backends is hermeticity (F): *"The cleanest option to achieve a presubmit-worthy integration test is with a fully hermetic setup"*. It also says *"this varies by team."* Against C at 360 s, and against any leg if our tests are unreliable |

What this settles: the sources on both sides condition a run before landing on
the tests being FAST and RELIABLE. Our cost is measured (step 1); our
reliability is not. The 0 flips in ~735 day-apart readings is the only figure,
and it is day-apart, not run-to-run (E1 below).

### At the break of D: should a red refuse the landing?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| A | academic (UIUC; NSF and DARPA); its root-cause categories re-measured by Vahabzadeh 2015, Eck 2019 and Lam 2020 (Parry 2021, Table 5), proportions differ | Luo, Hariri, Eloussi, Marinov 2014, FSE, "An Empirical Analysis of Flaky Tests", mir.cs.illinois.edu/marinov/publications/LuoETAL14FlakyTestsAnalysis.pdf, §1 and Table 1 | *"flaky tests waste time when they fail even unaffected by the recent changes"*; and, **against dropping a red:** *"Flaky tests should not simply be removed or disabled because they can help uncover bugs in the CUT."* | 201 fix commits, 51 Apache projects |
| A | academic survey of peer-reviewed work; funded by a Facebook Testing and Verification award (stated p. 1) | Parry, Kapfhammer, Hilton, McMinn 2021, TOSEM, "A Survey of Flaky Tests", o-parry.github.io/papers/2021a.pdf, Table 7 (second-hand from Durieux 2020 and Lam 2019) | *"Projects with restarted builds experienced a slow down of their pull request merging process of 11 times compared to projects without."* and *"Of the 3,871 distinct builds sampled from Microsoft's distributed build system, 26% failed due to flakiness."* | Travis open source; Microsoft CloudBuild. The cost of BLOCKING on reds that are not the change's |
| A | same | same, §4.1.3 (second-hand from Rahman & Rigby 2018) | **Argues the other way:** *"These results suggest that ignoring test failures, even if they are flaky, can lead to a higher incidence of crashes"* | Firefox, correlational. Against a leg whose reds are only read |
| B | Google (as above) | Memon 2017, §I | *"it is impossible to weed out all flaky tests"* | 5.5M test targets, one month of 2016 |
| B | Google book (as above) | SWE-book ch. 23 "Flaky tests" (extract) | *"it's expensive for engineers to be blocked on presubmit by failures arising from instability or flakiness"* (trunc.) | Argued |

What this settles: A-grade evidence on both sides. Blocking on reds a change
did not cause is measured as costly (11x, 26%); reading reds and ignoring them
is measured as harmful (crashes) and argued as wasteful of what the test can
find. Neither measures a live-store lane. D's break (a refusal on stores the
builder does not own) is the first; B's risk is the second.

### At the label of B, C, D and G: is a re-reading at the parent sound?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| C | the Chromium project's specification of its own tool, no measurement | Chromium CQ, "What exactly does the CQ run?", chromium.googlesource.com/chromium/src/+/main/docs/infra/cq.md (extract) | *"If the retry fails, then the fail is ignored, as it's assumed that the test is broken/flaky on tip of tree."*; and, the other way, *"Attempting to retry the failing test in isolation often produces different behavior."* | The nearest precedent to B's label. No misattribution rate |
| A | Parry 2021 (as above) | Parry 2021, §4.1.1 and Table 7 (second-hand from Lam et al. ISSRE 2020) | **Argues the other way:** *"Of 107 tests identified as flaky by repeatedly executing whole test suites, only the flakiness of 50 could be reproduced by repeatedly executing them in isolation."* | 26 Java modules. A pass at the parent may be the flake passing |
| A | Parry 2021 (as above) | same, §5.1.2 (Kowalczyk et al., Apple) | a version is *"a series of test runs where the source code, program data, configuration, and any other artifact that may be expected to affect test outcomes, remains unchanged."* | Under it, a parent re-reading against a store that moved is not the same version. The mechanism of B's mislabel |
| B | Google (as above) | Memon 2017, §IV-A | *"Any of the N changelists between the P and F may have caused the breakage"* | Batched attribution after landing (E) is ambiguous; the paper finds the culprit certain for 77% of edge targets |
| E | none: our own proposal | a with-patch and without-patch reading against a store that moves between the two | none found | E2 below |

### At the break between B and G: one hop, or the closure with non-code files?

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| A | academic (UIUC), the authors' own tool; replicated by Legunsen et al. 2016 (64-68% of RetestAll over 985 revisions) and adopted by Apache CXF | Gligoric, Eloussi, Marinov 2015, ISSTA, "Practical Regression Test Selection with Dynamic File Dependencies", users.ece.utexas.edu/~gligoric/papers/GligoricETAL15Ekstazi.pdf, §1 and §2 | *"RTS is safe if it guarantees that the subset of selected tests includes all tests whose behavior may be affected by the changes."* and *"when tests depend not only on the code under test but also on external files [17, 43], collecting only the classes is not safe, and hence Ekstazi uses files as dependencies."* | 615 revisions, 32 Java projects. A manifest change that moves a test's lane is such a file: f132 at 117b3378 is this case. Safety has *"no formal proof"* (§3) |
| B | academic (UIUC, UT Dallas); Google Faculty awards acknowledged; one peer-reviewed study, its ground truth Ekstazi | Legunsen et al. 2016, FSE, "An Extensive Study of Static Regression Test Selection in Modern Software Evolution", mir.cs.illinois.edu/~marinov/publications/LegunsenETAL16StaticRTS.pdf, §1 and §4.2.2 | the safe static baseline *"selects to re-run any test class that transitively depends on any changed class in the dependency graph."*; and *"any RTS technique can be simply made faster by not selecting to run some tests, but then it risks missing regressions."* | 22 Java projects. A one-hop selection, which is our focused set, was studied by no source found |
| B | Google (as above) | Memon 2017, §IV-A | *"most of our non-flaky edge test targets have MinDists between 5 and 10."* | The tests that broke sat 5 to 10 edges from the change, not 1. A Bazel edge is not a Python import, so the figure does not carry; the direction does |
| B | Google (as above) | same, §IV-A | **Argues the other way (cost):** *"we could save 42% and 55% resources if we executed only test targets within MinDist=10 and MinDist=6, respectively. We also note that for this simulation we did not miss a single breakage or fix."* | One month, one simulation. A depth cap was cheaper with no miss there |
| A | Parry 2021 (as above) | Table 7 (second-hand from Lam et al. ISSTA 2020) | *"Across the developer-written test suites of 11 Java modules, 23% of previously passing order-dependent tests failed after applying test prioritization, 24% after applying test selection and 5% after parallelizing tests."* | Any SUBSET run (B, D, G) can itself produce reds the whole lane does not |

### The combined shape: a subset before, the whole after

| Grade | What the author sells, or their interest | Source | Finding, verbatim | Scope |
|---|---|---|---|---|
| B | Facebook (as above) | Machalica 2019, §II-B4 and §III-A (extract) | *"Note that any faulty change that makes it into the master branch will be detected in the stabilization stage."* and *"our approximation needs not be conservative, in a sense that it may miss some of the impacted tests, yet it can still be applied in diff- and land-time testing."* | The shape every option but C keeps: our nightly whole lane is the stabilization run. Its 95% and 99.9% figures are for a learned selector and do not carry |
| B | Google book (as above) | SWE-book ch. 23 (extract) | *"You can accept some loss of coverage on presubmit, but that means you need to catch any issues that slip by on post-submit"* | Its 95%+ figure is said "Empirically" with no data, and is not used here |

**NOT USED:**
* Micco 2016, Google Testing Blog, "Flaky Tests at Google and How We Mitigate Them": fetched twice, the article body did not render. Its figures are not given here.
* Luo 2014's footnote figure from Micco (4.56% of TAP failures flaky): a personal communication, not a measurement; not used.
* Rothermel & Harrold 1996, TSE: the PDF returned 403; not read.
* Nanda et al. 2011, ICST, "Regression testing in the presence of non-code changes": abstract-only read, NOT USED.

### What step 2 gives step 3, by option

* **A:** argued against by both sides (late finding, Memon §I; Machalica §II-B4). No source defends finding a red only after it lands when it could be found before at ~90 s.
* **B:** the one-hop set is a selection no source studies; the safe baseline is the transitive closure with files (Gligoric, A; Legunsen, B). Our own record shows the miss (f132).
* **C:** against the cost rule ("only fast, reliable ones"); at 360 s on every landing it is not fast.
* **D:** blocking on reds a change did not cause is measured costly (Parry, A). Our live lane reads stores a builder does not own, and the label is unmeasured (E2). No source supports a refusal on such a lane.
* **E:** the late finding is costly and its attribution ambiguous (Memon, B).
* **F:** the only remedy the SWE book offers for live backends, but CL-378 is ruled and the cost_coverage red was a live-content mismatch a fixture would hide. Not a source question.
* **G:** the closure with non-code files is the safe selection (Gligoric, A); a subset run can itself redden (Parry, A); cost is the contrary (Memon's depth cap, B).

**Worth pre-registering (E):**
* **E1:** the run-to-run flake rate of the 137 live-state ids on an unchanged commit. Every source's advice is conditioned on "reliable".
* **E2:** the misattribution rate of the parent re-reading when a store moves between the two readings.
* **E3:** on our own history, the reds the focused set misses and the closure with the manifest catches, and at what cost.

## 3. Step 3 — refine, and the recommendation

### Dropped, with the step that dropped them

* **C (whole lane at every landing):** step 1, 360 s on 210-300 landings a day (21-30 machine-hours); step 2, *"only fast, reliable ones"* (SWE book, B). A red found at someone else's landing reaches no owner.
* **D (refuse on a red):** step 1, a refusal on stores the builder does not own, and an INCOMPLETE lane would stop landings; it turns a ruled check into a gate. Step 2, blocking on reds a change did not cause is measured costly (Parry 2021, A: 11x merge slowdown, 26% of builds), and the label it would refuse on is unmeasured (E2). No source supports it.
* **E (at the close):** step 1, a median 10 h after landing and in one case never; step 2, late finding and ambiguous attribution (Memon 2017, B). It is A with a delay.
* **F (fixtures):** step 1, re-opens CL-378 and hides the very mismatch cost_coverage caught. Not a source question.

### Kept, and what refining them found

* **A** stays as the baseline every option is measured against.
* **B** (as built) is kept as the standing provisional.
* **G** is kept unchanged. Refining it found one fact, measured on this tree today (derived from data): the closure of a change to `tests/live_state_tests.json` is the whole suite (`test_select.select(["tests/live_state_tests.json"])` = 1,068 files, 67 live-state files), so under G a manifest change runs the whole live lane, ~360 s. That happened in **1 of 1,512** landings since 2026-11-13 (`git log -- tests/live_state_tests.json`). f132's nodes were declared at 117b3378 (20 lines naming it) and are not declared today (0), so G reads the manifest of the tree being landed, not today's. No new option was added in this step, so none is owed a step-1 break.

### The recommendation

**Recommend G**: the live leg reads the live-state nodes of the change's CLOSURE set (which includes a manifest change), on a snapshot, in the sealed live lane; the hermetic count stays the focused set; a red is read again at the unchanged commit and labelled as this change's or carried; a skip is named; an unfinished lane reads INCOMPLETE; it **blocks nothing**; `--no-live` declines and names every node.

**The reason, from steps 1 and 2:**
* Reach on our own record: G reaches 2 of the 3 windowed red episodes, B 1 of 3 (step 1). The one B misses came through a non-code file.
* The safe selection in the literature is the transitive closure with files (Gligoric 2015, A; Legunsen 2016, B). The focused set is a one-hop selection no source studies.
* Cost: ~90 s at the median, on ~50% of landings, against B's ~80-90 s on 33% (step 1). The fixed ~80 s export dominates both, so the closure's extra files cost seconds, not minutes, except on the rare manifest change.
* It blocks nothing because the evidence on blocking for reds a change did not cause is against it (Parry 2021, A), and because the evidence on ignoring reds is also against dropping them (Luo 2014, A; Rahman & Rigby via Parry, A): a read, labelled count is between the two.

**What it costs that B does not:** about 50% of landings pay the leg instead of 33%; and G ADDS tests to what a builder runs beyond the focused set ruled on 2026-11-13 ("RECOMMENDATION TAKEN"), where B adds none. So G touches that ruling and is Hussain's to rule; B stays in force as built until he does.

**What it does not fix:** a store red (availability) is prevented by no option; the label's error is unmeasured (E2); a subset run can itself redden (Parry 2021, A).

### The criteria's form, fixed now, before any prediction

The step-4 simulation scores A, B and G (D is reported as a plant). Each criterion is read **per world, in every world, on every seed**: none is pooled across worlds, so a world where G fails cannot be averaged away.
* **K1, reach:** the share of code-caused reds caught before landing is at least B's, in every world.
* **K2, cost:** the mean added wall time per landing stays within a stated budget, in every world.
* **K3, attribution:** the share of labelled reds that are labelled as this change's when a store caused them stays within a stated bound, in every world.
* **K4, no block:** no landing is refused (true by construction for A, B, G; D is the plant that fails it).

The thresholds are set in the pre-registration with their reasons, before the gate is written.

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_r_cl837_1_live_leg.py`, committed alone after this section. It
prints to stdout only and writes no file. Nothing in it may differ from this
section; where it must, the results say so and why.

**THE WORLD (grade E: a proxy of the estate's landings, not the estate).**
Time is landings; 250 landings make a day (step 1: 171-300 a day). For each
landing, every policy reads the SAME draws (common random numbers).

* **Which set holds a live-state node.** One uniform u per landing: the
  focused set holds one when u < 0.33, the closure set when u < pc, so the
  focused set is inside the closure (as in the code). pc in {0.50, 0.60}
  (step 1: 50% of the last 300 commits today, 60% in the F234 note's 300).
  Derived from data.
* **How many live-state files a run reads.** Focused: 1 (p 0.6), 3 (0.3), 10
  (0.1). Closure: 1 (0.5), 7 (0.35), 20 (0.10), 61 (0.05). Chosen a priori to
  match step 1's measured shapes (focused median 1 node; closure quartiles 1,
  1, 7, 7, max 61). A manifest change (p 1/1512, step 1, derived from data)
  makes the closure all 67 files. 2.8 collected nodes per file (186 / 67,
  measured).
* **Cost of a run** = 80 s + 3.7 s per file, when the leg runs (export ~80 s;
  246 s of lane over 67 files; both measured in step 1). A red adds a second
  reading at the parent at the same cost.
* **Code-caused reds.** Each landing breaks one live-state test with
  probability r in {0.0004, 0.002}: 0.0004 is about the rate on record (two
  code-window episodes over ~4,000 landings, derived from data); 0.002 allows
  for the six left-censored episodes. The broken test sits in the focused set
  (class F), only in the closure (class C), or outside both (class O, an edge
  the index misses), with (F, C, O) in {(0.8, 0.15, 0.05), (0.5, 0.4, 0.1),
  (0.2, 0.7, 0.1)}, chosen a priori: the record has one F and one C (step 1),
  and Memon 2017 finds breaks mostly 5 to 10 edges away (step 2). A code red
  is deterministic: it fails every reading with the change and passes at the
  parent unless the parent reading flakes.
* **Flakes.** Each node in a run fails at random with probability phi in {0,
  0.001, 0.01, 0.05}, independently per reading. 0 and 0.001 bracket step 1's
  0 flips in ~735 day-apart readings; 0.01 and 0.05 are stress worlds, chosen
  a priori.
* **Store reds.** Store events at tau in {0, 2} per day, each reddening one
  random live file for an exponential time of mean 12 h (the availability red
  cleared within a night; chosen a priori). A run that reads that file sees
  it red at both readings, unless the event ends inside the ~90 s gap between
  them, which labels it this change's.
* **INCOMPLETE.** An export fails with probability 0.01 per run, chosen a
  priori and unmeasured; it matters only to D.

That is 2 x 2 x 3 x 4 x 2 = 96 worlds.

**THE POLICIES:** A (no leg); B (the focused set's live nodes); G (the
closure set's live nodes, a manifest change included); and D (B, refusing the
landing on a red labelled this change's or an INCOMPLETE run), scored as a
plant. Each labels a red THIS CHANGE when the reading with the change is red
and the parent reading is green, else CARRIED.

**SEEDS AND SIZE.** Fixed seeds 8371, 4402 and 20261120, plus one fresh seed
through `--seed`, not equal to a fixed one. 20,000 landings (80 days) per
world and seed. Rates carry Wilson 95% intervals where they are proportions.

**THE MEASURES, per world and seed:**
* reach = code reds caught before landing AND labelled THIS CHANGE, over all
  code reds;
* cost = mean added wall seconds per landing (the leg and any second
  reading);
* false label share = THIS CHANGE labels on reds the landing did not cause,
  over all THIS CHANGE labels (0 when there are none);
* refusals = landings refused.

**CRITERIA, for G. Each holds per world, in every world, on every fixed seed
and on the fresh seed (fixed in step 3; never pooled):**
* **K1, reach:** G's reach >= B's. Chosen a priori: the recommendation exists
  to reach more.
* **K2, cost:** G's cost <= 60 s per landing. Chosen a priori: a quarter of
  the measured focused run with its leg (4 min 5 s, the F234 note), so the
  leg cannot become the larger part of a builder's pre-landing wait.
* **K3, attribution:** G's false label share <= 0.10. Chosen a priori: a
  label wrong one time in ten still points the builder right nine times;
  beyond that it becomes the ignored noise Luo 2014 warns of (step 2).
* **K4, no block:** G refuses no landing.

**THE PLANTS (R24):**
* **RED:** A fails K1 in every world (reach 0, below B's wherever F > 0).
  D fails K4 in every world (an INCOMPLETE run refuses).
* **GREEN twin:** G in the worlds with phi = 0 and tau = 0 has false label
  share 0, reach >= B's and no refusal. Same `simulate()` path, same draws.

**THE DECISION RULE, stated now:**
* If G meets K1 to K4 in every world, the recommendation G stands.
* If G fails a criterion that B meets in the same worlds, the recommendation
  changes to B, and the results say so.
* If G and B fail the same criterion in the same worlds, G stands as
  recommended, the failing criterion and the worlds go into the ask with E1
  (measure phi) as the owed measurement, and nothing is re-tuned to pass.

**A PREDICTION, stated before the gate exists:** K3 is expected to fail for
both B and G where phi >= 0.001 and r = 0.0004, because a flake read red with
the change and green at the parent is labelled this change's, and flakes then
outnumber real breaks. If it does, the label's worth rests on E1.

**WHAT THIS DOES NOT TEST:** the real index's edges (class O is a proxy);
order-dependent reds of a subset run (Parry 2021, step 2); contention when
several sessions export at once; the builder's reading of a label.

## 5. Step 4 — results, against the pre-registration 102d089c

**The run.**
* Pre-registration: **102d089c**.
* Gate: `scripts/mc_r_cl837_1_live_leg.py`, committed alone at **1e892423**.
  Scored run 1 on it found a harness defect in one print: the summary line
  read "FAILS in X of N" where X was the count of world-seeds where the
  criterion HOLDS. Fixed alone at **bba57c12**, changing only that print.
  Run 2 on bba57c12 printed per-world lines byte-identical to run 1's
  (compared with diff); the counts below are run 2's.
* Seeds: fixed 8371, 4402 and 20261120, fresh **51137**. Each world's draws
  use seed x 1000 + the world's index, so the 96 worlds do not share draws;
  the pre-registration did not state this derivation, and it changes no rule.
* 96 worlds x 4 seeds = 384 world-seeds, 20,000 landings each. It ran in
  about 2 s.

**The plants behave.** RED: A fails K1 in every world-seed where B caught at
least one code red (in 10 world-seeds B caught none, so A's 0 could not fall
below it; those are not scored, as the run prints). RED: D refuses landings
in every world-seed (56 to 156 refusals per 20,000 landings at seed 8371,
most of them an INCOMPLETE run or a flake). GREEN: G at phi = 0, tau = 0 has
false label share 0, reach >= B's and no refusal.

**The criteria for G, per world and seed:**

| Criterion | Holds in | Fails in |
|---|---|---|
| K1 reach >= B's | 384 of 384 | 0 |
| K2 cost <= 60 s a landing | 48 of 384 | **336** |
| K3 false label share <= 0.10 | 69 of 384 | **315** |
| K4 no refusal | 384 of 384 | 0 |

* **K1.** G reaches what B does and more: at seed 8371, with r = 0.002 and
  placement (0.2, 0.7, 0.1), B caught 8 of 42 code reds (Wilson 95%
  [0.100, 0.333]) and G 34 of 42 ([0.667, 0.900]).
* **K2.** G's mean added wall time per landing, range over seeds:

  | closure share | phi | tau 0 | tau 2 |
  |---|---|---|---|
  | 0.5 | 0 | 55.6-57.2 s | 63.6-67.7 s |
  | 0.5 | 0.001 | 57.3-59.2 s | 65.4-67.9 s |
  | 0.5 | 0.01 | 69.7-71.9 s | 73.6-76.5 s |
  | 0.5 | 0.05 | 86.7-89.9 s | 87.5-90.2 s |
  | 0.6 | 0 | 66.8-67.9 s | 74.0-80.0 s |
  | 0.6 | 0.001 | 69.1-71.0 s | 78.0-82.3 s |
  | 0.6 | 0.01 | 83.5-86.0 s | 88.4-90.7 s |
  | 0.6 | 0.05 | 104.3-107.1 s | 105.6-108.2 s |

  G holds K2 only where the closure share is 0.5, no store red is open and
  flakes are rare. B costs 29.3 s to 38.9 s in every world-seed. The fixed
  ~80 s export on half or more of all landings, plus a second reading on
  every red, is what G pays.
* **K3.** As predicted before the gate existed: wherever phi >= 0.001 and
  r = 0.0004, a flake read red with the change and green at the parent is
  labelled this change's, and such labels outnumber real breaks (seed 8371,
  phi = 0.001: G 242 false against 5 true). B fails K3 in 297 of 384. A store
  red that ends inside the ~90 s gap also fails it where code reds are rare
  (phi = 0, tau = 2, r = 0.0004). In **20** world-seeds G fails K3 and B
  does not, because G reads more nodes and so meets more flakes.

**The decision rule, applied as written.** G fails K2 in 336 world-seeds
where B meets the same budget, and K3 in 20 where B meets it. By the second
clause, **the recommendation changes from G to B**. Where both fail K3 (295
world-seeds), the third clause applies to B as it would have to G: the
failure and its worlds go into the ask, E1 (measure phi) is the owed
measurement, and nothing is re-tuned.

### The recommendation after the results

**B, as built (R-CL837-1 as it stands):** the focused run's live-state nodes,
run in the sealed live lane on a snapshot, counted apart, labelled, blocking
nothing, with `--no-live` naming what it declines.

What the ask carries with it:
* **What B misses, measured:** a red caused through a file the focused set
  does not hold. On our record that is f132 at 117b3378 (a manifest change);
  in the simulation, every class-C break (reach B 8 of 42 against G 34 of 42
  in the worst placement). The nightly whole live lane stays the reader of
  those.
* **The label is a hint, not a verdict:** in any world with phi >= 0.001 most
  THIS CHANGE labels are flakes. B's labels must be read that way until E1 is
  measured, and nothing may refuse on them (D's break, and K4).
* **Owed measurement E1:** the run-to-run flake rate of the live-state ids on
  an unchanged commit. It decides whether the label can ever carry weight.
* **Named, not an option here:** a manifest change selecting the nodes it
  declares (1 of 1,512 landings) would close the f132 case at little cost. It
  was not broken in step 1, so it is not recommended here; it needs its own
  four steps.

**Simulation leg:** scripts/mc_r_cl837_1_live_leg.py

**Agreement:** the three legs agree that a red should be read before
landing and not refused on (step 1: A let 18 episodes land; step 2: Parry
2021 and Luo 2014, both A, against blocking and against ignoring; step 4: D
refuses in every world). They DISAGREE on the selection. The research (Gligoric
2015, A) and our record (step 1: f132) favour the closure, and the
simulation's reach agrees; the simulation's cost and attribution, read by the
pre-registered rule, favour the focused set, because the fixed export is paid
on every run and every extra node read is another chance of a flake. The cost
figures are measured; the flake rate is not (E1), and it decides both the
label's worth and G's attribution failure.
