# R-CL1557: the fault door asks the break-test lens (F231 hand #3, session A12, 2026-12-22)

Row: CL-1557 (K03, cluster F231-BREAKTEST-LENS-UNWRITTEN). It was found while re-scoring CL-881's build (R3:
every mechanism built in a stage is re-scored). Measurements are in `research/cl881_h3/`.

## Route (R4)

The claim. `adaptive_apex/governance/fault_intake.py` `FaultDraft` has no field about a break test, and
`tools/log_fault.py` `run` calls nothing in `breaktest_record`. The only writer of a later catch is
`tools/breaktest_register.py` `caught` (*"`later` for a fault found afterwards by anyone, which is what the
misclassification rate counts"*), and it runs only when someone runs it by hand.

1. Our own cached data answered first. The live lens record holds 161 rows over 70 tests. Since the CL-881
   build it holds 67 PRESCRIBED, 66 PERFORMED and 9 CAUGHT, all `in_test`, and **0 found `later`**
   (`research/cl881_h3/measure_later_finds.txt`). `HC.governance.lens_record` reads misclassification
   *"UNMEASURED (13 of 30 needed)"*.
2. The writer's own docstring confirms it, quoted above.
5. The door's record: 521 door rows from CL-1034 onward, 239 of which name a causing build or regression.

No step explains the zero. By clause (b), silence is not an explanation.

## Differential

- **G1, no writer on the path.** Later finds exist, but nothing on the door's path records them. Evidence for
  it: 239 rows name a causing build, and 156 have an owner module in the files of a cluster that registered a
  break test (`measure_candidates.txt`).
- **G2, there were no later finds on break-tested builds.** In that case a zero is the truth. Evidence against
  it: by name match, 3 rows name a tested cluster (CL-1431, CL-1432, CL-1439). All 3 were read, and none is a
  later find on that cluster's test (two are in-test catches, one names the cluster as data). So the name
  match cannot separate G1 from G2.
- **Separating evidence:** under G2 the door's question would return "unrelated" on almost every ask. Under G1
  it returns misses. The build makes this measurable, and the separation can only be measured after it ships.
  That is recorded as the contract below, not claimed now.

`fix_loop.py diagnose` was not run: CL-1557 is a door row found mid-hand, not a queue row taken at step 1.

## Gap (R3)

**Missing:** at the moment a fault is logged, nothing asks whether a performed break test covered its module
and missed it. **Today:** a later find reaches the lens only from memory. That leaves the 20% misclassification
limit that Hussain kept (R-CL881-1 choice (1), addendum 1542) unmeasurable.

**What the mechanism does that the check does not require:** it names WHICH tests to ask about (from the
record and the clusters' files, never guessed). It refuses an unanswered candidate the same way the door
refuses an undeclined cluster. It writes the CAUGHT row with the issued CL id as `fault`, so each catch links to
its row. It also keeps planted estates off the live record.

## Classification

Engineering. No money, venue order, universe, compliance or amendment is involved. No new number enters a
decision path: the reason floor reuses `NOT_JOINED_MIN_CHARS` (20, chosen a priori and already in the door).
No ruling is needed.

## Pre-mortem

Assume it failed within a month. Why?

1. **Finders answer "unrelated" by reflex**, so the rate stays empty, or is biased low. This is the same
   burden-and-boilerplate failure Ancker 2017 measured for alerts. Watch: the share of "unrelated" answers.
2. **The cluster `files` lists are founding files, not the files a build changed.** F231's own list is
   (`FIX_DRILL.md`, `breaktest_record.py`), so a fault in `fault_intake.py` is not asked about F231#1. That is
   a coverage limit, stated as a LIMIT in the addendum.
3. **Friction.** 156 of 521 recent rows would have been asked about 1 to 7 clusters.

## Research

| Grade | Source | Read | Bears on |
|---|---|---|---|
| A | Sari, Sheldon, Cracknell & Turnbull 2007, "Sensitivity of routine system for reporting patient safety incidents in an NHS hospital: retrospective patient case note review", BMJ 334:79, doi 10.1136/bmj.39031.507153.ae (PMC1767248), with the direction replicated by Westbrook et al. 2015 below | full text, PMC HTML sha256 10a9f3357086bc0c, Methods, Results and Discussion read | a route that waits for the finder to report captures a small fraction: *"110 admissions (10.9%; 9.0% to 12.8%) had at least one patient safety incident resulting in patient harm, all of which were detected by the case note review and six (5%) by the reporting system"*; *"relying on voluntary reporting may not be sufficient"* |
| A | Westbrook, Li, Lehnbom, Baysari, Braithwaite, Burke, Conn & Day 2015, "What are incident reports telling us? ...", Int J Qual Health Care 27:1, doi 10.1093/intqhc/mzu098 (PMC4340271), two hospitals | full text, PMC HTML sha256 6e97d4f561f340c9 | the replication: *"A total of 12 567 prescribing errors were identified at audit. Of these 1.2/1000 errors (95% CI: 0.6–1.8) had incident reports"*; *"Reported incidents do not reflect the profile of medication errors which occur in hospitals or the underlying rates"* |
| E | Ancker et al. 2017, BMC Med Inform Decis Mak 17:36 (PMC5387195); peer-reviewed single cohort, an analogue | full text (read for R-CL881-1, its table row 148) | the other way: added prompts are worn down by repetition (pre-mortem 1) |

Decided on A: a route that waits for the finder to report records a few percent of what an asked route finds.
Let E shape the design: the door asks only where the record names a candidate, not on every row.

## Reconciliation

- **Code:** the door does not ask, and `caught --found later` exists unused.
- **Vault:** R-CL881-1's design said "catches by whoever finds a fault later" (`research/R-CL881-1-breaktest-lens-record-four-steps.md`),
  and Hussain kept the 20% limit (addendum 1542).
- **Research:** a finder-initiated route under-records by one to two orders of magnitude (A).

Why they disagree: an **unbuilt intent**. The ruling assumed finders would write, and the build gave them a
tool but no occasion to use it. The door is the occasion.

## Own measurement

Measured on this tree and on the live stores, read-only:

- `research/cl881_h3/measure_later_finds.py` gives L1-L4 above.
- `research/cl881_h3/measure_candidates.py` replays the door's question over CL-1034 onward: 156 of 521 rows
  are asked, with 1 to 7 candidates per ask.
- A live dry run on a module of F101 asks about F101-SIZER-OMITS-DEPLOYED-FLAT#1 and refuses
  (`research/cl881_h3/live_dry_run_asks.txt`).

## Simulation leg

**Simulation leg (planted run):** tests/test_cl1557_door_asks_the_lens.py

No figure, threshold or policy moves, so no Monte Carlo is owed. The planted run stands in for it
(`tests/test_cl1557_door_asks_the_lens.py`, a planted estate and a planted lens), together with the replay of
the door's question over 521 real rows above.

## Contract

- **Goes quiet:** a later catch appears in the live lens record within 30 days of landing, or the share of
  "unrelated" answers is reported. Either way, G1 is separated from G2.
- **Must not move:** the skim rate's inputs, and every older door test (a planted estate reads no live lens).

## Break test F231-BREAKTEST-LENS-UNWRITTEN#1
- attack the check's own claim :: `research/R-CL1557-door-asks-the-lens.md` Pre-mortem 2: the claim "names every performed test covering the module" holds only over the clusters' `files` lists; F231's own list omits `fault_intake.py`, so a fault there is not asked about F231#1 (LIMIT, carried to the addendum)
- include files I did not write :: `research/cl881_h3/live_dry_run_asks.txt` (a live dry run on F101's module, written by another session, asks F101-SIZER-OMITS-DEPLOYED-FLAT#1)
- vary the world size :: `research/cl881_h3/measure_candidates.txt` (521 real rows; 1 to 7 candidates per ask)
- try the obvious fix and show it is wrong :: `research/cl881_h3/measure_later_finds.txt`: the obvious fix is an advisory reminder, and CL-881 already shipped one (handoff_check's BREAK TEST line), with 0 later catches in 20 days
- run it where I did not write the tests :: `research/cl881_h3/focused_after_fix.txt` (test_fault_intake, test_cl1420, test_external_intake, test_f27_door_and_views, test_cl834, test_cl912, test_cl881, test_breaktest_record and others: 167 passed)
- reproduce on the unchanged code first :: `research/cl881_h3/plants_on_head_8b7896ec.txt` (6 RED on the code at 8b7896ec0; the no-lens twin and the cluster-coverage check pass)
- walk it on the AST, not on a string :: `adaptive_apex/governance/fault_intake.py` `cluster_files` reads `fold_clusters.py` by `ast.literal_eval`, and the test re-reads it by its own ast walk (`tests/test_cl1557_door_asks_the_lens.py` `_files_of`)

**Agreement:** All three legs agree that a finder-initiated route records almost nothing. The research
measures a few percent, the store shows 0 of 239 candidate rows, and the replay shows that asking would have
reached 156 rows. They disagree on one point that only the shipped door can settle: whether those 156 hold real
misses (G1) or are unrelated (G2). The contract measures it.

## CL-1560, found by this door's first real catch (F231 hand #3, A12, 2026-12-22)

A15 logged CL-1560 (K07) through the door and answered F231's question: F231's break test #1 MISSED it, *"run it where I did not write the tests"* would have caught it. That is the first later catch in the lens record, the mechanism above working on its own author.

**Route.** `tests/test_cl544_nul_tail_readers.py` `test_no_standing_loop_reads_a_row_store_unguarded` reads `breaktest_record.py` `_read` as a finding: *"guarded True, declared None"*. CL-881's build (f1f527a8) put `_read` on a standing loop's reach, the nightly's `HC.governance.lens_record`. The per-line `json.loads` sat in a `try` but not over `jsonl_rows.lines`, so a row a restarted writer appended onto a hard stop's NUL run was dropped with the residue (CL-672). Step 2 answered: the census's own docstring requires *"inside a loop over `jsonl_rows.lines(...)`"*.

**Differential.** G1: a real row-store read without the NUL-tail reader. G2: a site that is not a row store, owed a `DECLARED_SITES` entry. `_read` parses `data/research/break_tests.jsonl` line by line, so G1 holds. Declaring it would be the obvious fix, and it is wrong, because a declaration is reserved for *"the items parsed are not lines of a store"*.

**Gap.** The lens record's reader did not survive crash residue. **Fix:** `_read` loops over `jsonl_rows.lines(text.splitlines(), path=...)`. **What it does that the check does not require:** it keeps the appended row, and the census only asks for the form.

Measured on the live store, read-only: the old and new `_read` give 164 rows each, identical, and the store holds 0 NUL bytes (`research/cl881_h3/cl1560_live_unmoved.txt`).

### Break test F231-BREAKTEST-LENS-UNWRITTEN#2
- attack the check's own claim :: `research/cl881_h3/cl1560_vary_nul_run.txt` (the census checks the form; this checks the row survives, with and without a torn fragment before the run)
- include files I did not write :: `tests/test_cl544_nul_tail_readers.py` (the census and its plants, not mine) in `research/cl881_h3/cl1560_focused.txt`
- vary the world size :: `research/cl881_h3/cl1560_vary_nul_run.txt` (NUL runs of 1, 7, 512 and 65,536 bytes; 8 of 8 kept the appended row)
- try the obvious fix and show it is wrong :: `adaptive_apex/governance/store_read_census.py` DECLARED_SITES is for *"the items parsed are not lines of a store"*; `_read` parses a store, so a declaration would hide the dropped row
- run it where I did not write the tests :: `research/cl881_h3/cl1560_focused.txt` (test_cl544, test_breaktest_record, test_cl781: 68 collected, 68 passed)
- reproduce on the unchanged code first :: `research/cl881_h3/cl1560_plants_on_head.txt` (the plant is RED at 7c125cf03, the twin passes)
- walk it on the AST, not on a string :: `research/cl881_h3/cl1560_census.txt` (`store_read_census.census`, an AST walk over every loop's reach: 0 findings, 0 stale)
