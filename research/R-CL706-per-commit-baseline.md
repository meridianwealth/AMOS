# R-CL706: the per-commit baseline record (F140-CLOSE-COST, session A9, 2026-11-16)

CL-706 part 3. The ruling is the ledger note under addendum 1184, "WHAT A BUILD OWES BEFORE LANDING" (Hussain: "RECOMMENDATION TAKEN"). Its (3) reads: *"the builder's before-run is replaced by one recorded baseline per commit, read by every session building on it, failures attributed at the close by red_cause.py."* Parts 1 and 2 are the `focused` verb (addendum 1222) and FIX_DRILL's dated rule. The second LEFTOVER of addendum 1222, how often the closure set caught a red the focused set misses, is already answered by A1's break test, `research/R-FOCUSED-RULE-breaktest.md` (2115398e). Its result was 4 of 68 closes, 5.9% (Wilson 2.3 to 14.2), and the decision was KEEP. That measure is cited here and is not run again.

## Route (R4)

The claim: *a builder who sees a red in its focused run cannot tell, without running it again, whether that red was already red at the commit it built on.*

**Step 2, the docstrings.** `adaptive_apex/governance/test_durations.py` describes its row as *"A per-FILE rollup of every test (count and seconds), and each test at or above `SLOW_S` by node id"*.
- It records time and nothing about outcome.
- `conftest.py` `pytest_runtest_logreport` reads only `report.duration`.

**Step 5, the store.** In `data/governance/test_durations.jsonl` (live tree, read 2026-11-16):
- 2,740 rows over 480 distinct commits;
- in the last three days, 801 rows over 174 commits, of which 58 rows ran 200 tests or more, on 44 commits.

Runs at a commit are already happening and being recorded. Their outcomes are thrown away.

**Step 6, the ledger.** The ruling above names the record as still to be built. The FIX_DRILL dated rule of 2026-11-13 says *"the baseline recorded once per commit are the rest of CL-706, still to be built"*.

The claim survives as a gap, not a defect.

## Check what exists

| Module | What it does | Why it is not the baseline |
|---|---|---|
| `tools/capability_inventory.py --check` (baseline, per-commit, failing tests) | Searched for a baseline | — |
| `governance/gate_verdicts.py` | The GATE analogue: one verdict per (gate, commit, digest) | It records gates, not tests |
| `promotion.failing_nodes` | Reads one record a night | One commit a day, the promotion's |
| `tools/known_failures.py` | A declared list, verified by running | A list, not a record |
| `red_cause.py` | Runs probes at the close | It runs tests; it does not record them |

None of these records test outcomes per commit. `test_durations` is the seam: every pytest controller already writes one row keyed by commit.

## Differential

- **G1: no outcome is kept.** The runs exist, but their reds are discarded. *Evidence for:* the row schema above. *What separates G1 from G2:* if G1 alone were the gap, adding `failed` would be enough.
- **G2: a row cannot say it is OF its commit.** A builder's run is HEAD plus uncommitted edits, yet the row records only HEAD. Its reds would be read as reds of the base, and that read is wrong in the dangerous direction: a builder's own break would be recorded as the base's state. *Evidence:* `head_commit()` is `git rev-parse HEAD`, with no look at the working tree. The live tree has 211 dirty paths, and builders' trees are dirty by definition while they build.
- **G3: a partial run cannot vouch for a test it did not run.** `-k`, `--deselect` or node ids select part of a file. "Its file ran and the test is not among the failures" would then claim NOT RED for a test that never ran.

All three are real, and the build closes them together. G2 is the one a narrow build would miss.

## Gap (R3)

**What is missing:** a durable record of which tests were red, from runs whose tree was exactly a commit, and a reader that answers "at commit C, was test X red?".

**What happens today in its absence:** the builder re-runs X at its base. That needs a second worktree, or a stash, and stashing is forbidden in this tree. Or the builder guesses, or waits for the close's `red_cause` to say so hours later.

## Classification

Engineering. The record never changes a verdict: the close never reads it, and a red is excused only by an exact-node fault row (R-F91-7). It moves no money, places no venue order, and touches neither the universe nor compliance. It makes no §51 or §46.3 amendment and rewrites nothing append-only. There is no new number in a decision path. The one cap below bounds the size of a display record.

## Pre-mortem: assume it failed in a month — why?

1. **A flaky test was recorded RED once and read as "red at base".** The builder then ignored a real break of its own. *Answer:* the reader never gives a single verdict. It gives "RED in k of n clean runs at C", with each row's time and lane. Bazel's default is the same caution: it caches passing results and re-runs failures (B, below). And the close still runs T and attributes the red.
2. **A dirty tree was recorded as its commit** (G2). *Answer:* the row carries `clean`, and the reader reads only clean rows. A tree counts as clean when `git status --porcelain` shows no entry outside the live-store junctions `data/` and `artifacts/` (`release.JUNCTIONS`), lock files aside. This is conservative: a stray untracked file costs a record, never makes a wrong one.
3. **A partial run vouched for an unrun test** (G3). *Answer:* the row carries `whole_files`, which is false when the session selected node ids, `-k`, `-m` or `--deselect`. NOT RED is claimed only from whole-file rows.
4. **A broken run wrote 5,000 ids.** *Answer:* `failed` is capped at `FAILED_CAP` = 500. This is chosen a priori: the largest red count a close has reported is far below it, and a run past it is broken wholesale and answers nothing per test. The row says `failed_n` and `failed_cut`. The reader reads a cut row as RED for the ids it lists and UNKNOWN for every other test.
5. **Live state differs between runs** (data/, vault). *Answer:* this is stated as a LIMIT. The key is code. The lane is shown, so a test in the live-state lane reads with that label. `red_cause`'s ENV label exists for the same reason.

## Research, graded

| # | Source | Grade | What it says here |
|---|---|---|---|
| 1 | Memon, Gao, Nguyen, Dhanda, Nickell, Siemborski, Micco, "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017, pp. 233-242, doi 10.1109/ICSE-SEIP.2017.16 | **A** (peer-reviewed industrial study; its central finding, that few tests ever fail, is widely replicated in the test-selection literature) | Google stores per-change test results and reads them, rather than re-running, to cut CI lag. *"Very few tests ever fail"*: a record of reds is small. |
| 2 | Gligoric, Eloussi, Marinov, "Practical regression test selection with dynamic file dependencies" (Ekstazi), ISSTA 2015, doi 10.1145/2771783.2771784 | **A** (SIGSOFT Distinguished Paper; adopted by Apache developers; 615 revisions of 32 projects) | A test's earlier result can be trusted only while its dependencies are unchanged, which is why the key here is an exact commit and a CLEAN tree. |
| 3 | Luo, Hariri, Eloussi, Marinov, "An empirical analysis of flaky tests", FSE 2014, pp. 643-653, doi 10.1145/2635868.2635920 | **A** (the founding study, replicated by the later flaky-test literature) — **argues the other way** | A recorded outcome is not a fact about the code. 78% of flaky tests were flaky from the start, and async wait, concurrency and test order dominate. A single recorded RED can be noise. That is why the reader reports k of n and never excuses. |
| 4 | Bazel, `--cache_test_results` (default `auto`: cache PASSING results, re-run failures), from secondary guides; the official flag reference was not reached | **B**: build-tool documentation; remote-cache vendors (EngFlow, BuildBuddy) sell the caching it describes | Shapes the reader: a recorded red is the weaker fact. |

Decided on A (1-3), shaped by B (4). Nothing leans on C.

## Reconciliation

- **The code** records every controller run, with the commit and no outcome.
- **The vault and ledger** rule a baseline once per commit, read by every builder.
- **The research** says to reuse results keyed by exact inputs (1, 2) and to distrust a recorded failure (3, 4).

They do not disagree. The ruling's "once per commit" is met by recording every clean run, not by scheduling a run. That reading is chosen because 44 commits a day already get a run of 200 tests or more, and a scheduler would add load the ruling was made to remove (A1's §2.5: about 113 serial test-minutes a build). Where no clean run exists at C, the reader says UNRECORDED and names the nearest recorded ancestor. A builder who needs the answer then runs the test once in a clean tree (`--run`, only on a clean tree at C), and that run is recorded for everyone after.

## Own measurement

Measured on this tree, from the live store `data/governance/test_durations.jsonl` (2026-11-16 12:5xZ):
- 2,740 rows over 480 commits;
- 3-day window: 801 rows over 174 commits, 58 rows of 200 or more tests over 44 commits;
- lanes: hermetic 2,272, unset 464, live 2, all 2.

Today's rows carry no `clean` flag. So the share of runs that will be of their commit cannot be measured until rows carry it: the next measure, stated rather than guessed.

## Simulation

No figure, threshold or policy in a decision path moves. `FAILED_CAP` bounds a display record. So no `mc_` gate is owed under step 13.

The reader's logic is pinned by plants instead:
- RED at a clean commit;
- a dirty run ignored (G2);
- a partial run not vouching (G3);
- a cut row reading UNKNOWN;
- k of n reported.

## Break test (step 14)

- **Reused holdout:** none; no data fits anything.
- **Hindsight labels:** none.
- **Small N:** the reader reports n itself.
- **Uncounted trials:** none.
- **Cost differences:** one `git status` per controller session, measured at under a second. It runs at session finish and never raises.
- **A settled ruling it re-opens:** none. It never excuses (R-F91-7), and the close is unchanged (ruling (2)).
- **A module it duplicates:** none. `gate_verdicts` is for gates, and `known_failures` declares instead of recording. It extends `test_durations` rather than adding a store.

**Agreement:** the three legs agree on the shape: record what already runs, key it by an exact clean commit, and report a red as k of n, never as a verdict. **Disagreement:** the ruling's words could be read as a scheduled run once per commit. The store shows the runs already happen, so the build records them, and runs only on demand.

## Build (2026-11-16, session A9)

- `governance/test_durations.py`:
  - `Collector.add(..., failed=)` records a failure in any phase.
  - The row gains `failed` (capped at `FAILED_CAP`), `failed_n`, `failed_cut`, `clean` and `whole_files`.
  - New: `tree_clean`, `porcelain_now`, `whole_files` and `baseline_at` (RED / NOT_RED / UNKNOWN / UNRECORDED, with k of n).
- `conftest.py`, three hooks:
  - `pytest_sessionstart` keeps the config;
  - `pytest_runtest_logreport` passes `report.failed`;
  - `_write_durations` writes `clean` and `whole_files`.
- `tools/suite_time.py baseline [--commit SHA] NODE... [--run]` reads the record. `--run` runs the unrecorded tests' whole files, and only in a clean tree at that commit; elsewhere it refuses with exit 2.

**What it does that the plants do not require (R3):**
- every controller session on every commit now contributes, not only the runs a builder asks for;
- the k-of-n count exposes a flaky test as a flake, not as a red.

**Plants:** `tests/test_cl706_baseline_record.py`, 13 tests. 11 were RED on b6c9dcfd and all 13 are green after. The 2 verb tests were added with the verb.

**Live check:** a run from this dirty tree wrote `clean: False, whole_files: True, failed_n: 0` on commit b6c9dcfd, which is G2 holding on the real hook. `baseline --commit 820763e3` reads UNRECORDED, because the rows from before this build carry no `clean`.

**Tests:**
- focused (3 files) plus every test naming conftest or test_durations and the F98 census: 139 collected, 137 passed, 2 failed.
- The 2 failures are `tests/test_f98_store_writes.py::test_no_standing_loop_rewrites_a_store_in_place` and `::test_the_census_reaches_what_the_loops_launch`. Both are RED on HEAD's bytes with this build swapped out (33 passed, 2 failed). The census reads the alerts and executor loops as reaching `handoff_check`, `release` and `sealed_suite`. This is a PEER red, routed and not touched here.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Memon, Gao, Nguyen, Dhanda, Nickell, Siemborski, Micco, "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017, pp. 233-242, doi 10.1109/ICSE-SEIP.2017.16 (line 65) |
| A | Gligoric, Eloussi, Marinov, "Practical regression test selection with dynamic file dependencies" (Ekstazi), ISSTA 2015, doi 10.1145/2771783.2771784 (line 66) |
