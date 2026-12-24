# R-CL1676-1 — what population the CL-554 replay scores the selector on (F139 / CL-1676, session A14, 2026-12-24)

Row CL-1676 (logged by A14 through the door, 2026-12-24): the CL-554 replay pools the fixed 200-commit
co-change history with the nightly pairs read from the LIVE `data/governance/promotion_acts.jsonl`, which grows;
at test-select-5 the pre-registered arm rule picks `all` where the selector ships `tests`, and the whole change
is the nightly stream. The question for Hussain: on what population the ruled arm and regex rules (CL-554,
`research/R-SUITE-TIME-modular-tests-one-runner.md` §4, `research/R-CL554-suite-time-build.md` §2 at ae245438)
score the shipped selector. It is a repair of a ruled check (§46.3's route), never taken with a build (R3).

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4 under way (pre-registration landed; the gate and results follow, each in its own commit)**

**Four-step: step 4 of 4, round 2 (section 7 pins the gates by blob; round 1 stands on the record)**

**Four-step: step 4 of 4, round 3 (section 9 names its own gate; rounds 1 and 2 stand on the record)**

Companion: `research/R-CL1659-1660-selector-gate-records.md` (the build that wrote the record this reads).

## 1. Step 1 — each option broken ALONE on our stores

Measured 2026-12-24 at fcbad6b27, read-only: `research/data/R-CL1676/break_options.py`, output
`research/data/R-CL1676/break_options.out`. Inputs: `artifacts/mc_cl554_suite_time/replay_test-select-5.json`,
the gate's own `nightly_events()` over the live `promotion_acts.jsonl` (23 pairs, 117 events), and
`tests/live_state_tests.json`. The arm is the SHIPPED `tests` arm; the bar is the ruled one (recall >= 0.95 and
one-sided 95% Clopper-Pearson lower bound >= 0.90).

| Option | What it scores | n | hits | recall | lower | passes |
|---|---|---|---|---|---|---|
| O1 as ruled | co-change + every live nightly event | 412 | 372 | 0.903 | 0.876 | no |
| O2 | co-change only; nightly read beside, never pooled | 295 | 282 | 0.956 | 0.931 | yes |
| O3 | O1 frozen at a snapshot of the stream | = O1 today | | | | no |
| O4a | nightly less live-lane tests | 404 | 369 | 0.913 | 0.887 | no |
| O4b | O4a, pairs of at most the median span (240 files) | 354 | 319 | 0.901 | 0.871 | no |
| O4c | nightly on pairs whose diff touches a `.py` under the roots (21 of 23) | 402 | 372 | 0.925 | 0.900 | no |
| O4d | O4c less live-lane tests | 395 | 369 | 0.934 | 0.910 | no |

**What breaks each, alone:**
- **O1** breaks on its own input: the misses sit on the SMALLEST pairs, not the large anchor jumps (every pair of
  span 76 files or more has 0 misses). `be4a4175e9..2b0dafe951` changed ONE file,
  `research/R-CL946-close-queue-backlog.md`, and the nightly logged 7 new failures on it (6 in
  `tests/test_cl616_szz_challenges.py`, 1 in `tests/test_cl304_vault_route.py`), all missed. No diff-driven
  selector can select a test for a change that is no code; O1 scores the selector on events it cannot reach by
  construction, and its verdict moves with a store that grows nightly (9 events at test-select-4, 117 now)
  while the selector's code-history reading is identical at -4 and -5.
- **O2** breaks on what it throws away: the nightly stream is the only input that sees failures the co-change
  history cannot (a test that fails without being edited in the same commit). Under O2 a real reach miss the
  nightly caught is silently unscored. `481c7dfe8b..26d5ab34fd` changed only `tools/rollback_drill.py` and was
  followed by new failures in `tests/test_adopt_authority.py` and `tests/test_release_promotion.py`, both missed:
  that pair may be exactly such a miss, and O2 would never read it.
- **O3** fixes reproducibility only: a frozen snapshot replays the same verdict, and the verdict is O1's.
- **O4a-d** break on the same thing in turn: each filter is a proxy for "the diff caused this failure", and none
  reaches the bar; O4d still reads 0.934. A proxy chosen after seeing which filter passes would be a hindsight
  label (the break-test's own item), and no filter tested here passes anyway.

**What step 1 establishes:** the replay's nightly events mix two populations the record cannot tell apart, failures
the diff caused and failures it did not (history-reading tests, live state, order or timing). The variable that
separates them is not a property of the diff but of the failure: whether it REPRODUCES, failing at the later
commit and passing at the earlier one, on a clean tree with the live stores sealed. No option above reads that.

## 2. Step 2 — sources, fetched and read in full, quoted

Read 2026-12-24 by a research leg of this session (full text of each PDF; Lam et al. 2020 was fetched, not
read, and is NOT USED). Grades on the A/B/C/E scale (addendum 411).

| Source | Read | Grade | Verbatim | Scope |
|---|---|---|---|---|
| Luo, Hariri, Eloussi, Marinov 2014, "An empirical analysis of flaky tests", FSE, doi 10.1145/2635868.2635920 | full text, mir.cs.illinois.edu | A | §4: "rerun the failing test multiple times on the same code to find whether it will pass (and thus is definitely flaky) or will not pass (and thus may be a real deterministic failure or might be still a flaky test that did not manifest in a pass in those multiple runs)". Table 1, F.12: "Some fixes to flaky tests (24%) modify the CUT, and most of these cases (94%) fix a bug in the CUT." | 201 fixed-flaky commits, 51 Apache (Java) projects; no RTS recall |
| Gligoric, Eloussi, Marinov 2015, "Practical regression test selection with dynamic file dependencies" (Ekstazi), ISSTA, https://users.ece.utexas.edu/~gligoric/papers/GligoricETAL15Ekstazi.pdf | full text, author page | A | §1: "RTS is safe if it guarantees that the subset of selected tests includes all tests whose behavior may be affected by the changes." §2: "when tests depend not only on the code under test but also on external files [17, 43], collecting only the classes is not safe, and hence Ekstazi uses files as dependencies." | 615 revisions, 32 Java projects; safety argued, recall against failures not measured |
| Memon et al. 2017, "Taming Google-scale continuous testing", ICSE-SEIP, doi 10.1109/ICSE-SEIP.2017.16 | full text, course-hosted copy | peer-reviewed, proprietary data, unreplicated (not A, not B: nothing sold) | §IV-A: "There are two sources of noise ... The first is due to the presence of flaky test targets". §I: "we could not rely on regression test selection heuristics such as 'rerun tests that failed recently' ... as we would end up mostly re-running flaky tests" | Google TAP, ~500K changelists, one month |
| Bell, Legunsen, Hilton, Eloussi, Yung, Marinov 2018, "DeFlaker", ICSE, doi 10.1145/3180155.3180164 | full text, author page | A | abstract: "marks as flaky any newly failing test that did not execute any of the changes." §3.1: "this approach only resulted in 23% of test failures eventually passing ... even if we allowed for up to five reruns!" §2.3: "If any non-code files changed since the last run, DeFlaker warns that the failing test might be flaky and that the non-code changes may have caused the failure." | 26 Maven projects, 5,966 commits, 5,328 new failures; reruns escalated same JVM / fresh JVM / reboot |
| Machalica, Samylkin, Porth, Chandra 2019, "Predictive Test Selection", ICSE-SEIP, arXiv 1810.05286 | full text | peer-reviewed, proprietary data, unreplicated | §V: "we consider a failure that is not caused by the change as one caused by test flakiness ... every failed test target is exercised up to ten times or until it reports a successful result". §V: "our estimate on the number of test failures that are not related to the underlying code change should be treated as lower-bound." §VI-C: "TestRecallWithFlakes(sB) ≈ 0.9 but TestRecall(sB) ≈ 0.7" | Facebook mobile monorepo |
| ARGUES THE OTHER WAY on reruns as proof: Gruber, Lukasczyk, Kroiß, Fraser 2021, "An Empirical Study of Flaky Tests in Python", arXiv 2101.09077v1 | full text | A-pending (preprint as read; venue unverified) | §III-D2: "infrastructure flakiness often appears in failure bulks, where all runs executed on the same machine within a short period of time fail." Abstract: "A 95 % confidence that a passing test case is not flaky on average would require 170 reruns." | 22,352 PyPI projects (pytest); 59% of flaky tests order-dependent, 28% infrastructure |

**What the sources settle (A):** scoring a selector's recall on raw CI failures mixes in failures the change did not
cause, and the mixture moves recall by a large margin (Machalica: 0.9 against 0.7 at one selection rate). The
literature's discriminator is the one step 1 found: whether the failure is tied to the change, by rerun (Luo,
Machalica) or by whether the failing test executed the changed code (DeFlaker).

**What argues the other way, and must shape step 3:**
- a REPEATED failure is not proof the change caused it: same-environment reruns keep most flakes failing (DeFlaker,
  77% still failing in the same JVM), and infrastructure failures come in bulk on one machine (Gruber). A
  reproduction test must therefore rerun at BOTH commits, in a fresh process each, and count only fail-at-c1 AND
  pass-at-c0;
- excluding flaky failures can drop real bugs (Luo F.12: 24% of flaky fixes changed the code under test);
- a non-code change CAN cause a failure when the test reads that file (Ekstazi §2, DeFlaker §2.3). Our one-note
  pair is such a case only if a missed test reads that note or the history it lands in; `test_cl616_szz_challenges`
  reads git history, so a commit of any file can move it.

**Not covered by any source:** recall scored on co-change events; Python file-dependency selection. Every RTS
source is Java or a build graph. **Graded leg: decide on A** (Luo, Ekstazi, DeFlaker), let the industrial pair shape.

## 3. Step 3 — options refined, and the recommendation

Steps 1 and 2 agree on the variable (is the failure tied to the change) and disagree with every option of step 1,
none of which reads it. Refined:

- **O5 — score on co-change events plus the nightly events that REPRODUCE, and freeze the event set in the record.**
  For each nightly (c0, c1, test) event, extract both trees clean (as `replay_one` does), seal the live stores
  (`AMOS_NO_LIVE_CLAUDE`, the sealed lane's environment), and run the test in a FRESH process at c0 and at c1,
  interleaved c0, c1, c0, c1, c0, c1 so an infrastructure bulk cannot sit on one commit (Gruber §III-D2). The
  event counts if it fails all 3 runs at c1 and passes all 3 at c0. **3 is chosen from Gruber §IV-C** ("For OD
  flakiness, 3 reruns are needed"; 1 for NOD); it is not tuned on our data. Every event that does NOT reproduce is
  written into the record with its runs, never silently dropped, so a real bug hidden behind flakiness (Luo F.12)
  stays visible to a reader. The record pins the nightly pairs it read (commits and the chain's digest), so the
  same version replays the same verdict (what O3 alone could not give).
- **O2' — co-change only, with the nightly stream read beside as a REPORT** (its misses listed, never pooled). It
  passes today (0.956, lower 0.931) and needs nothing built, but it throws away the one input that sees a failure
  not edited in the same commit (step 1), and the literature does not support discarding confirmed failures.
- **O1 — keep the rule as ruled and ship `all`.** Step 1 shows the verdict moves with a growing store on events no
  diff selector can reach (a one-note pair, 7 missed); Machalica §VI-C measured exactly this inflation. Shipping
  `all` would raise every close's median selected fraction from 0.20 to 0.77 on that evidence.

**Break-test of O5 (the seven items):**
- reused holdout: the co-change set is the same 200 commits from `e9d17888` every version has used; no new tuning
  is done on it. Holds.
- hindsight labels: "reproduces" is decided by reruns fixed before they run, not by which events the selector
  missed. Holds only if every nightly event is rerun, hit or miss; the gate will plant that.
- small N per cell: after filtering, the nightly cell may be small (117 events, maybe far fewer reproduce); the
  bar is applied to the POOLED set as ruled, and the record states the nightly cell's own n. Stated, not fixed.
- uncounted trials: this note counts one design (O5) and the four filters of step 1 as trials already run; none
  is adopted.
- cost differences: roughly 117 events x 6 runs of one test file each, minutes; `--replay` is already a long mode.
- a settled ruling it re-opens: **yes** — it amends the population of CL-554's ruled replay (R-SUITE-TIME §4,
  ae245438). That is why this is an ask, by §46.3's route, and not a build.
- an existing module it duplicates: `adaptive_apex/governance/sealed_suite.py` is the sealed run; O5 must CALL it
  rather than re-implement sealing.
- also from step 2: tests that read git history (`test_cl616_szz_challenges`) cannot reproduce on an extracted tree
  with no `.git`; they will pass at neither commit or fail at both, and will not count. No diff selector reaches
  them either; the record lists them by name.

**RECOMMENDATION: O5**, because it is the only option that scores the selector on failures the change caused,
which is what the ruled bar measures, while keeping and showing every failure it does not count. **Until he rules:
nothing changes** — `test_select.ARM` stays `tests`, `handoff_check.REGEX_RETIRED` stays True, and the CL-554 gate
reads RED on the record committed with this row, which is the honest reading of the rule as ruled.

## 4. Step 4 — pre-registration (committed alone, before the gate exists)

**Gate:** `scripts/mc_cl1676_reproduce.py` (to be committed alone, after this section). It simulates nightly event
streams with a PLANTED truth and asks whether each option's recall estimate recovers the selector's true recall on
change-caused failures. No live store is read; the shipped selector is not run.

**World (each figure with its basis, R1):**
- events per world: 117, the nightly count measured in step 1 (derived from data);
- the fraction of events the change caused, drawn per world from {0.5, 0.7, 0.9}: chosen a priori to span the
  unknown; step 1's 90 of 117 hit sits inside it;
- the non-caused kinds and their weights, from Gruber 2021 (scope: pytest, PyPI): order-dependent 0.59 and
  infrastructure 0.28 (primary source cited), the rest 0.13 split between non-order flaky and history-reading
  tests (chosen a priori, the remainder of Gruber's split, with history-reading added because step 1 found it);
- non-order flaky: fails each run with probability 0.5 (chosen a priori, the coin-flip worst case for a k-run
  filter); order-dependent: fails in the nightly order and passes alone, at both commits (Gruber §IV-C's kind);
  infrastructure: a bulk window failing every run in it, which covers one commit's three runs with probability 0.5
  if not interleaved and 0.125 if interleaved (chosen a priori: a window that covers adjacent runs);
  history-reading: fails at both commits;
- caused but intermittent (Luo F.12's real bugs behind flakiness): 0.1 of caused events fail each run at the later
  commit with probability 0.7 (chosen a priori; Luo gives the existence, not a rate);
- the selector's true recall on caused events, drawn per world from {0.90, 0.93, 0.95, 0.97, 0.99} (chosen a priori
  to straddle the ruled 0.95); its recall on non-caused events 0.4 (derived from data: step 1, the small-pair
  misses, about 0.6 missed);
- co-change events: 295 per world, all caused (the replay's own definition), at the same true recall.

**Arms:** O1 pooled raw; O2 co-change only; O5 co-change plus events that fail 3 of 3 at the later commit and pass
3 of 3 at the earlier, interleaved; plant **P-O5k1**: O5 with 1 run per commit and no interleave.

**Criteria (each with its materiality):**
- **G1** O5's recall estimate is within 0.02 of the true caused-event recall in at least 95% of worlds. 0.02 is the
  ruled tie band `TIE_POINTS` (`scripts/mc_cl554_suite_time.py`), the smallest recall difference the ruled rule
  treats as a difference; 95% is the conventional level the ruled lower bound already uses.
- **G2** O5's verdict on the ruled bar (recall >= 0.95) equals the truth's verdict in at least 95% of worlds whose
  true recall is at least 0.02 from 0.95 (worlds inside the tie band are excluded: no rule can call them).
- **G3** O1 fails G1 (its error exceeds 0.02 in more than 5% of worlds): the plant that the step-1 defect is real in
  the model. If O1 passes G1, the model does not carry the defect and the gate reads FAIL.
- **G4** P-O5k1 fails G1 or G2: the filter's 3 interleaved runs are load-bearing. If it passes both, the gate
  reports that 3 runs are not needed (a finding), and the gate reads PASS on G1 and G2 alone.
- **Reported, not gated:** the share of caused events O5 drops (the intermittent real bugs, Luo F.12), and O2's
  G1 and G2.

**Seeds:** 1676 (fixed) and 1677 (fresh), 2,000 worlds each; both must pass. One trial; the four filters of step 1
are counted as trials already run and not adopted.

**What would make me drop O5 (decided now):** G1 or G2 failing on either seed.

## 5. Results, against the pre-registration at 97382c91 (gate b8becd49, one run, both registered seeds)

Output `research/data/R-CL1676/gate_2026-12-24.txt`, rc 0, **PASS**. 2,000 worlds per seed.

| Arm | seed 1676: within 0.02 / verdict agrees | seed 1677: within 0.02 / verdict agrees |
|---|---|---|
| O1 (as ruled) | 0.2685 / 0.6733 | 0.2600 / 0.6913 |
| O2 (co-change only) | 0.9940 / 1.0000 | 0.9950 / 1.0000 |
| **O5 (reproduce, 3 interleaved)** | **1.0000 / 1.0000** | **1.0000 / 1.0000** |
| P-O5k1 (plant: 1 run, not interleaved) | 0.9325 / 0.9975 | 0.9450 / 0.9929 |

- **G1, G2 PASS** for O5 on both seeds.
- **G3 holds:** O1 fails G1, so the model carries step 1's defect. Pooling raw nightly failures misreads the
  selector in about three worlds in four, and calls the wrong side of the 0.95 bar in about one in three.
- **G4 holds, narrowly:** the plant fails G1 on both seeds (0.9325 and 0.9450 against 0.95). The three interleaved
  runs are load-bearing, but with a small margin on seed 1677.
- **Reported:** O5 drops 0.066 of caused events, the intermittent real bugs (Luo F.12); the model's expected value
  is 0.1 x (1 - 0.7^3) = 0.066. It keeps about 1.25 non-caused events per world.

**What this does NOT show, stated plainly:** O2 passes as well. By the registered design, the model gives
co-change and nightly caused failures the same true recall, so it cannot separate O2 from O5. The case for O5 over
O2 is step 1's and step 2's, not this gate's: the nightly stream is the only input that sees a caused failure not
edited in the same commit. If the selector reaches those worse than co-change failures, O2 overstates recall and O5
does not. That is the honest limit of the simulation leg.

## 6. The legs, graded

| Grade | Source | Bearing |
|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov 2014, FSE (full text) | reruns separate flaky failures; 24% of flaky fixes are real bugs, hence O5's report of dropped events |
| A | Bell et al. 2018, DeFlaker, ICSE (full text) | a newly failing test that executed none of the change is flaky; same-environment reruns miss most flakes, hence fresh processes |
| A | Gligoric, Eloussi, Marinov 2015, Ekstazi, ISSTA (full text) | safety is defined over tests whose behaviour the change may affect, which is the population O5 scores |

**Simulation leg:** scripts/mc_cl1676_reproduce.py

**Agreement:** step 1's own measurement, the three A sources and the gate agree on two things. Scoring a selector on
raw nightly failures misreads it (O1: step 1's 0.903 on our store; Machalica's 0.9 against 0.7; the gate's 0.27).
Reproduction at both commits, in fresh interleaved runs, recovers the true recall (the gate's 1.000 on both seeds).
They disagree on one point. Gruber argues that a repeated failure is not proof of cause. The gate carries that risk as
infrastructure bulk and NOD flakes, and O5 still keeps about 1.25 non-caused events per world; in this model that is
too few to move the estimate. The gate cannot separate O2 from O5. That choice rests on steps 1 and 2.

**RECOMMENDATION (restated after the results): O5.** Until he rules, nothing changes.

## 7. Round 2 pre-registration (committed alone; the gate is unchanged)

**Why a round 2.** `tools/ask_readiness.py` read round 1 NOT READY on G1. Section 4 names
`scripts/mc_cl554_suite_time.py`, only as the home of the ruled `TIE_POINTS` (0.02), so the check reads that file as
a gate of this test, and that file was committed long before section 4. Round 1's results (section 5, b80d0dce)
stand on the record unchanged. This round pins each file by its blob, as the check provides for an existing file
the test stands on (F249 / CL-1060), and re-runs the unchanged gate.

Pins, one per line, read at this commit:
- `scripts/mc_cl1676_reproduce.py` at blob `c9e6fd6a1b613c0177fea20891c97c5804888c95` (the gate under test, as committed at b8becd49)
- `scripts/mc_cl554_suite_time.py` at blob `9cbae5a98b3647838688f31bcb317b900416f6e5` (not run; cited only for `TIE_POINTS` = 0.02)

**Criteria:** G1 to G4 exactly as section 4, every figure unchanged.

**Seeds:** the registered 1676 and 1677 (an identity check: the gate is deterministic, so they must reproduce
section 5 to the digit), plus **fresh 1678 and 1679**, 2,000 worlds each. All four must pass G1 and G2, and G3 and
G4 must hold on all four. **Trials counted:** round 1 (one run, two seeds) and round 2 (one run, four seeds); the
four filters of step 1 were run and not adopted.

**What would make me drop O5:** G1 or G2 failing on any of the four seeds.

## 8. Round 2 results, against the round-2 pre-registration at 61919217 (gate blob c9e6fd6a, unchanged since b8becd49)

Output `research/data/R-CL1676/gate_round2_2026-12-24.txt`, every seed rc 0, **PASS on all four**.

| Seed | O5 within 0.02 / agrees | O1 within 0.02 | P-O5k1 within 0.02 |
|---|---|---|---|
| 1676 (registered) | 1.0000 / 1.0000 | 0.2685 | 0.9325 |
| 1677 (registered) | 1.0000 / 1.0000 | 0.2600 | 0.9450 |
| 1678 (fresh) | 1.0000 / 1.0000 | 0.2705 | 0.9460 |
| 1679 (fresh) | 1.0000 / 1.0000 | 0.2665 | 0.9430 |

- **Identity check:** the two registered seeds reproduce section 5 line for line (a diff of the per-arm lines is empty).
- **G1, G2 PASS** for O5 on every seed. **G3 holds:** O1 fails G1 on every seed. **G4 holds:** the plant fails G1 on
  every seed, 0.9325 to 0.9460 against 0.95, a margin no wider than 0.018.
- The limit stated in section 5 stands unchanged: the model cannot separate O2 from O5.

**RECOMMENDATION, restated: O5.** Until he rules: `test_select.ARM` stays `tests`, `handoff_check.REGEX_RETIRED`
stays True, and the CL-554 gate reads RED on the record committed at 072021a4.

## 9. Round 3 pre-registration (committed alone, before its gate exists)

**Why a round 3.** Round 2 pinned every file it named, so the test had no gate of its own committed after its
pre-registration (ask_readiness G1). Rounds 1 and 2 stand on the record unchanged.

**The test's own gate:** `scripts/mc_cl1676_round3.py`, to be committed alone after this section. It reads the
gate under test's git blob and refuses to run if it differs from the pin. It then runs the gate under test's `main`
on each seed below, and passes only if every seed passes and the registered seeds reproduce section 5's per-arm
lines exactly.

The gate under test, pinned on its own line:
- `scripts/mc_cl1676_reproduce.py` at blob `c9e6fd6a1b613c0177fea20891c97c5804888c95`

**Criteria:** G1 to G4 exactly as section 4. The materiality 0.02 is the ruled tie band `TIE_POINTS` of the CL-554
gate, unchanged.

**Seeds:** 1676 and 1677 (registered; identity against section 5), 1678 and 1679 (round 2's fresh seeds), and
**fresh 1680**, 2,000 worlds each. **Trials counted:** rounds 1, 2 and 3, each a run of the same unchanged gate.

**What would make me drop O5:** G1 or G2 failing on any seed.

## 10. Round 3 results, against the round-3 pre-registration at 549ec06f (its gate `scripts/mc_cl1676_round3.py` at 4fa9512e)

Output `research/data/R-CL1676/gate_round3_2026-12-24.txt`, rc 0, **PASS**. The gate under test read at its pinned
blob c9e6fd6a. The registered seeds 1676 and 1677 reproduce round 1 exactly. Fresh seed 1680: O5 within 0.02 in 1.0000
of worlds and agreeing in 1.0000 of 1212 callable worlds; O1 within 0.02 in 0.2680; the plant within 0.02 in 0.9450.
Seeds 1678 and 1679 read as in round 2.

**Across five seeds and three rounds,** O5 is within 0.02 of the true caused-event recall in every world, and calls
the 0.95 bar as the truth does in every callable world. The rule as ruled (O1) is within 0.02 in 26 to 27% of
worlds. One run per commit falls short on every seed, by at most 0.018. The model cannot separate O2 from O5
(section 5).

**RECOMMENDATION: O5.** Until he rules, nothing changes.
