# R-CL1029 — the nightly was cut at PT3H and nothing recorded which step grew (F120)

Session A6, worktree wt-A6, 2026-12-02. Register row CL-1029 (vault
`05-build/open-items.md`), joined to F120-NIGHTLY-OVER-ITS-LIMIT. The row came
from the register, not from the checker, so `scripts/fix_loop.py take CL-1029`
refuses it ("not a live row in the queue"). The drill's sections are kept here
in full.

## Route (R4)

**The claim.** The 2026-12-01 health nightly was cut at its task's limit
mid-step, and the estate cannot say which step grew. FILE and QUOTE:
`data/health/runner.log` line 360, verbatim: "NIGHTLY ENDED AT ITS OWN LIMIT
(CL-726): the task's limit PT3H was reached after receipt
HC.cost.fixed_fee_parity (280 so far)".

1. **Our own cached data.** `data/health/nightly_task/task_results.jsonl`
   carries the 12-01 row: `"last_run": "2026-12-01T02:30:04"`,
   `"result": "TERMINATED AT THE LIMIT (0x41306)"`. `harness_ledger.jsonl`
   has 2 rows for run_on 2026-12-01 and 1,296 to 1,408 for each other night,
   so the cut night's receipts were never appended. No store records any
   step's time: `harness_ledger` rows carry no time field, `harness_runs`
   carries one `started` per run, and runner.log has no timestamped line.
2. **The failing thing's own docstring.** `adaptive_apex/health/nightly_task.py`,
   verbatim: "it cannot say how long a completed run took: the scheduler records
   the start only." The bound's own words name a receipt, not a step or a time.
3. **Provenance and its scope.** CL-726's bound (`arm_bound`) was built to end
   the run cleanly and name where it was. It was never scoped to timing.
4. **Who consumes the value.** `HC.nightly.task_result`, in SHADOW, reads the
   cut the next night. The page `alerts/rules.py` `nightly_task_failing` reads
   the same store. R-CL880-1 B7 (held) budgets the forward record from "what
   this run has left of its task's limit", and its comment cites the 12-01 cut.
5. **The store that records what happened.** This is the measurement in
   "Measured on this tree" below: the night's length is bounded, but no step
   inside it is timed.
6. **The ledger.** No addendum records a per-step time for the nightly.
   CL-434 (addendum 954) and CL-726 (addendum 1242) are the bound and its
   receipt.
7. **External research.** See "Research (graded)".

**The step that answered: 1 together with 2.** The absence of the
measurement is the defect. Clause (c): a cut explains why receipts were lost,
never which step grew.

## Differential

- **H1, one step grows with the estate.** `assignment_health.assignments_receipts`
  (6za) re-verifies every handed cluster with `run_tests=True`, a pytest run
  per cluster through `handoff_check.verify`. It checked 213 clusters on
  2026-12-02 (`data/health/assignments_health.json` "checked"), and that count
  rises with every hand. The 12-01 cut fell inside it: the last receipt
  appended came from 6zf, which runs just before 6za.
- **H2, contention.** The whole run slows while other work shares the machine:
  the ruled-behaviour renewal (started detached at 6t-c), the promotion
  attempt, closes on the close queue, and the cost loops. Night length is
  noisy: 12-01 was over 180 min and 12-02 was 121 min.
- **H3, a different step grew on a different night.** On 12-02 there is a
  1 h 39 min stretch with no store write, between 02:44:15 (6t-c,
  `ruled_behaviour/rerun.log`) and 04:23:42 (6za, `assignments_health.json`).
  That stretch covers 6t-d to 6za, about twelve steps, and two of them
  (`commit_route`, `artifact_records`) also run git.

**What would separate them:** each step's own time on each night, which no
store has. With stamps, H1 predicts 6za holds most of the stretch and grows
with the "checked" count. H2 predicts every step stretches together on a slow
night. H3 predicts the longest step changes from night to night. **The
differential cannot be closed from the record, and that is the gap.**

## Gap (R3)

**Missing:** a record of each nightly step's time, and a cut that names the
step it fell in.

**What the system does today without it:** the run is one block of up to
three hours. CL-726 ends it at the limit and names the last receipt appended,
and the watcher sees only its start and its end, to within five minutes.
When the nightly overruns, which step grew is a guess from store mtimes.
Those mtimes exist for the newest night only, because each night overwrites
them. That is why CL-1029's row says "Which step grew is NOT measured".

**What the build does that the row's check does not require:**
1. Every numbered step is stamped, including steps added later.
   `nightly_phases.unmarked_steps` reads main's source, and
   `test_every_numbered_step_of_the_nightly_is_marked` fails on any numbered
   step with no mark.
2. A cut night names its own grower: the open step, how long it had run, and
   the longest finished steps.
3. Each following night, the nightly's receipt reads the last ended night:
   its length, its longest steps, the open step's floor at a cut, and the step
   that grew most against the previous stamped night.

**Not built: the per-step budget.** That half of the row is a new number in a
decision path. It is R-CL1029-1, below.

## Classification

The build is a record and a reading: stamps printed to runner.log, words
added to a SHADOW receipt, and a read-only tool. It moves no money, places no
venue order, and changes nothing in the universe, compliance or any number in
a decision path. **Inside the delegation interval.**

A per-step budget (cut or skip a step at N seconds) WOULD be a new number in
a decision path. It is parked as **R-CL1029-1**: PROVISIONAL default "no
per-step budget until at least 7 stamped nights exist, then a budget derived
from each step's measured spread". It is not built, and nothing about it is
held behind a flag.

## Pre-mortem

Assume the fix failed a month from now. Why?

- **The stamps never ran.** The nightly runs from `releases\current` (CL-244),
  so nothing changes until a release carrying this commit is adopted. Stated
  in LEFTOVERS. The receipt reads "steps UNMEASURED", never 0, until then.
- **A step was added without a mark.** The source test fails in the closure
  set, as planted.
- **The stamps lie about the cause.** Wall time includes contention (H2). The
  reader says elapsed, not CPU, in its docstring. Separating H1 from H2 needs
  the stamps of several nights, read together.
- **runner.log grows.** Each night adds about 108 short lines (53 marks, each started and finished, plus the run's own two), about 2.5 MB a
  year. Accepted, and stated as a limit.
- **A stamp raised inside the run.** `Steps` swallows every print failure.
  Planted: `test_a_stamp_that_cannot_print_never_ends_the_run`.

## Research (graded)

The research leg ran 2026-12-02 and fetched each source this run.

| # | Source | Grade | Finding and scope |
|---|---|---|---|
| 1 | Brooker, "Timeouts, retries, and backoff with jitter", AWS Builders' Library, 2019 | B (AWS sells cloud services) | Budgets come from measured history: "start with the latency metrics of the downstream service" and pick "an acceptable rate of false timeouts". Against short timeouts: "Increased small backend latency leading to a complete outage". Scope: RPC clients with retries, not a sequential batch with no retry. |
| 2 | Google SRE Book, "Addressing Cascading Failures", 2016 | B (Google sells cloud) | "Short deadlines can cause some more expensive requests to fail consistently." Prefers one absolute deadline propagated down the tree. Scope: multi-tier RPC serving. |
| 3 | Apache Airflow docs, "Tasks" | C as evidence (vendor spec) | Per-task `execution_timeout` exists. The SLA feature "has been removed in 3.0". A design choice, not an outcome. |
| 4 | Bazel docs, "JSON trace profile" | C as evidence (vendor spec) | Per-action start and duration are recorded to find "individual slow actions". In a sequential run every step is on the critical path. |
| 5 | OpenTelemetry, "Traces" concept | C (spec) | "A span represents a unit of work". Start and end timestamps per span, and nothing on budgets. |
| 6 | pytest docs, `--durations` | C (spec) | Per-test timing is kept separate from any timeout. |
| 7 | Dean and Barroso, "The Tail at Scale", CACM 2013 | not graded (abstract only; full text 403) | No figure from it is relied on. |
| 8 | **AGAINST:** Pei, Sohn, Habchi, Papadakis, arXiv 2305.08592, 2023 | C pending (preprint, peer review not checked) | "it is challenging to choose a proper timeout". Developers "tend to set a large new timeout". Timeouts set without data give false failures that are then widened by hand. Scope: web UI tests. |
| 9 | Our own per-step stamps over N nights | E | Worth pre-registering: each step's spread, before any budget. |

The same rows by grade (the form `tools/r24_conformance.py` reads; added
2026-12-03 when the commit route refused the note for want of it, no grade
changed):

| Grade | Rows | Seller named |
|---|---|---|
| B | #1, #2 | AWS and Google, each selling cloud services |
| C | #3, #4, #5, #6, #8 (pending) | vendor or project specs; #8 a preprint |
| E | #9 | none: our own record, to pre-register |

**Decision basis.** No A-grade source covers this case. The B sources and the
AGAINST source agree on the order: measure first, then derive any budget from
the measured distribution. A budget set without data fails healthy-but-slow
work (#1, #2, #8). That backs the build of the record now, and R-CL1029-1's
default of no budget until the stamps exist.

## Reconciliation

- **Code** (what runs): one whole-run bound (CL-726). No step is timed, and
  the bound names a receipt.
- **Vault** (what was ruled): CL-434 (A), the PT3H limit, is Hussain's act.
  CL-726 is the bound. CL-1029's row asks for a per-step budget and a per-step
  record.
- **Research:** record first, and set budgets from measured history (#1, #2,
  #8).
- **Disagreement:** the row names both halves together, and the research says
  they cannot be built in the same act honestly. A budget needs the record's
  data first. This is an unbuilt intent (the record) plus an assumption the
  research overturns (that a budget can be set now). The reconciled picture is
  to build the record and park the budget as R-CL1029-1.

## Measured on this tree

Derived from data: `data/health/nightly_task/task_results.jsonl`, live tree,
read 2026-12-02 ~22:30Z. The watcher's `observed_at` minus `last_run` is an
UPPER bound on each night's length, to within the watcher's 5 minutes:

| night | result | ≤ minutes |
|---|---|---|
| 11-20 | 0x0 | 56 |
| 11-21 | 0x0 | 76 |
| 11-22 | 0x0 | 86 |
| 11-23 | 0x0 | 91 |
| 11-24 | 0x0 | 96 |
| 11-25 | 0x0 | 101 |
| 11-26 | 0x0 | 136 |
| 11-27 | 0x0 | 116 |
| 11-28 | 0x0 | 106 |
| 11-29 | 0x0 | 126 |
| 11-30 | 0x0 | 146 |
| 12-01 | 0x41306 | 181 (the cut) |
| 12-02 | 0x0 | 121 |

These 13 nights rose from 56 to 146 minutes, then hit the cut, then fell back
to 121. Earlier, 10-29 to 11-04 were also cut, at the scheduler's own limit
before CL-726.

Store mtimes of the 12-02 night, from the live tree's `data/`: the steps up
to 6q finished by 02:37:28. Then 02:40:47 `milestone_scores.jsonl`, 02:44:15
`ruled_behaviour/rerun.log`, and **no write until 04:23:42
`assignments_health.json`** (6za). The rest of the run took 04:23 to 04:29.
**One night's mtimes are all the record holds, and they bound a stretch of
about twelve steps, not a step.**

`assignments_health.json` (12-02): 213 clusters checked, 75 half finished.

## Simulation

**None.** No figure, threshold or policy moves: the build records and reads,
and the one number it could set (a per-step budget) is parked as R-CL1029-1.
Drill step 13 applies "where a figure, threshold or policy moves". The
research's scenario, a step slowed by contention rather than grown, is
covered by stating that stamps measure elapsed time, and by the reader
comparing nights rather than reading one.

**Simulation leg (planted run):** tests/test_cl1029_nightly_phases.py — no figure moves, so the leg is the planted run: a cut night, an unstamped night and an unmarked step each read RED-shaped words, with a healthy twin for each.

## Break test (before adopting)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:**
  not applicable. Nothing is fitted or chosen from data.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. CL-434 (A), the PT3H limit, is left
  untouched. CL-726's bound keeps its exit and its tree-kill, and only its
  words change (it still names the last receipt). The receipt stays in SHADOW
  and its colour is unchanged (`test_the_nightlys_own_receipt_carries_the_step_reading`).
- **An existing module it duplicates:** `governance/close_phases.py` (F237 /
  CL-891) is REUSED, not duplicated. The stamp line and the reader are its
  own (`stamp_line`, `split`), so the close and the nightly share one stamp
  format and one tested reader.
- **What broke while building:** the operator tool first imported a
  `live_root` that `live_stores` does not have. It now uses
  `governance/live_root.live_root`, with a test.

**Agreement:** the code (no step timed), the record (a 1 h 39 min unstamped
stretch on 12-02 and a cut inside 6za on 12-01) and the research (measure
before any budget) agree that the record comes first. They DISAGREE with the
row's own wording, which asks for a per-step budget in the same breath. That
half is parked as R-CL1029-1 and not built.

## Limits

- The stamps exist only once a release carrying this build is adopted
  (CL-244). Until then the receipt says UNMEASURED.
- Elapsed wall time, one-second resolution, includes contention.
- A run killed by something other than the bound (no CUT line) reads
  "unended", and its open step has no floor.
- runner.log grows by about 108 lines a night.
- Which step grew on 12-01 is NOT recovered. That night's evidence was
  overwritten.

## RULINGS

R-CL1029-1 (PROVISIONAL, self-resolved under Hussain's 2026-12-01 standing
rule, ledger 0766b79b): **no per-step budget until at least 7 stamped nights;
then a budget derived from each step's measured spread, under its own four
steps.** The basis for 7 is chosen a priori: one week, so each weekday's load
and the Sunday weekly-heavy tier each appear at least once. The break-test is
the research above (#1, #2, #8: a budget set without data fails healthy-but-slow
steps). Nothing is built for it.

## Dated section, 2026-12-23 (session A9, worktree wt-A9, F120 hand #4): the stamped nights now exist, and the differential is read from them

*Appended, nothing above changed. Hand #4 re-handed F120 for its close
(batch B-2026-12-22c); CL-1029 is DONE on the fold note and the board. The
hand was held by the build order (F21 ALONE), so this is research only.*

**Measured on this tree.** Derived from data: the live tree's
`data/health/runner.log`, read with `py -3.14 tools/nightly_phases.py --last 30
--top 60` on 2026-12-23 ~19:00Z; the full output is committed at
`research/data/R-CL1029/nightly_phases_2026-12-23.txt`. f68850b1 is an ancestor
of the running release r20261207-0ba5bb7, so the stamps reach the nightly.

- **17 stamped nights**, 2026-12-04 to 2026-12-23, all FINISHED, 63 to 125 min
  (none cut). No stamped night for 12-15 to 12-17: `task_results.jsonl` has no
  row for 12-15 or 12-16 and reads "non-zero result 0x1" for 12-17, the
  window of the unclean reboot that CL-1467 owns. 53 to 55 steps marked a night.
- **Step 6za** (`assignment_health.assignments_receipts`) is the longest step
  on **all 17** nights: median 3885 s, range 2965 to 5049 s, median **78%** of
  the night. The next are 8 (218 to 858 s), 6g and 6j.
- **The longest night**, 2026-12-23, took 125 of PT3H's 180 min; its 6za took
  5049 s.

**The differential of 2026-12-02, read against the stamps.** H1 said one step
grows with the estate; H2 said contention stretches everything; H3 said the
longest step moves night to night.

- H3 is **refuted**: the longest step is 6za on every night.
- H1's **locus** holds (6za carries the night), but its **mechanism** is weak
  on this record: Spearman rank correlation of 6za's seconds with the clusters
  on the board before each night (229 to 308, counted from
  `data/governance/assignments/assignments.jsonl`, a proxy for 6za's
  "checked", which only the newest night records: 305 on 12-23) is **0.23**.
  The per-cluster cost ranges 9.8 to 18.4 s at almost the same count (12-21:
  304 clusters, 2981 s; 12-23: 308, 5049 s).
- H2 is **supported**: 6za's seconds rank-correlate **0.59** with the rest of
  the same night. Long nights are long everywhere (12-23: step 8 at 858 s,
  its median about 290 s).
- The honest limit: n = 17, one proxy count, wall time only. The record
  separates the three hypotheses better than the 12-02 mtimes did; it does
  not prove H2.

**What this changes.** R-CL1029-1's own precondition, "at least 7 stamped
nights", is met (17). Its successor row, the door draft for
F275-NIGHTLY-STEP-BUDGET held by amos-assistant since 2026-12-03
(`C:/dev/AdaptiveApex/_drafts/A6_fault_nightly_step_budget.json`), was never
logged. A dry run on 2026-12-23 of a refreshed copy
(`research/data/R-CL1029/F275_draft_refreshed.json`, its evidence and its
"today" cell updated to the figures above, nothing else) is refused by the
door for three fixable reasons: no owner (`assign_to`), and two break-test
questions (F120#2, F245#1). The owner is amos-assistant's to name; it is
asked, not decided here. Two readings for the budget's own four steps,
recorded and not decided: (a) the night's margin is set by one step, so a
per-step budget is in practice a 6za budget; (b) since 6za's spread follows
the rest of the night more than its own count, a budget derived from its
spread would fire on contention, which is the false-failure mode #1, #2 and
#8 above warn of.

**Agreement:** the code (stamps on every step), the record (17 nights, 6za
dominant, no cut since 12-01) and the research (measure, then derive) agree
that the record half is done and that the budget is now measurable. They
disagree with the 12-02 expectation that 6za grows with the cluster count;
on this record it does so only weakly.
