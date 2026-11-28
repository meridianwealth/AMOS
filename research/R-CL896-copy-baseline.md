# R-CL896 — an estate copy carries a five-store append-only baseline, so `ARCH.append_only` cannot fail in any copy (F20)

Session A8, worktree wt-A8, 2026-11-20. Researched at 20e09eec. Cluster F20-HEALTH-ESTATE (dispatched
from batch B-7, Hussain 2026-11-19 "yes"). Found by pre-registration 2 of
`research/R-CL812-aimed-plants.md` (results 649125e8); logged through the door as CL-896 (vault f372dfac,
repo a323b93c).

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/checkers/architecture.py`,
`AppendOnlyMonitor._out_of_tree_baseline`: *"an estate COPY run under the real git dir (the smoke test,
the benchmark) keeps its baseline in its own tree, as before — it must neither read nor write the live
tree's"*. The in-tree baseline a copy inherits is the one-time migration seed
`data/health/append_only_snapshots.json`, and `make_estate_copy` (`adaptive_apex/health/benchmark.py`)
copies `data/` and nothing from git's common directory. So the copy's nightly reads almost every watched
store as *"first sight in this format — snapshot taken"* and snapshots it as it stands, planted or not.

1. Our own cached data: results 649125e8, two seeds, the target ASKED and GREEN/SKIPPED after a rewritten
   history row (`bar_ticks.jsonl`, `fetch_memory.jsonl`).
2. The failing thing's own docstring: the quote above. It says where a copy's baseline is kept; it says
   nothing about what that baseline holds. `store_liveness.py` calls the in-tree file *"a one-time
   migration seed"*.
3. Provenance and scope: the seed is dated 2026-10-12 (F58 / CL-167, the day the live baseline left the
   tree). Its scope is the migration, not a copy's nightly.
4. Who consumes the value: the copy's nightly (`scripts/run_health_checker.py` `run_arch_light`) through
   `AppendOnlyMonitor()`; and the benchmark's `_rebase_tamper_snapshot`, which returns at
   *"if rel not in table: return"* for every store outside the five.
5. The store: measured below.

**Answered at step 5. The defect claim SURVIVES**, and it is a defect of the COPY HARNESS: the live
check is not shown dead (R4 (c): the copy's SKIPPED explains the absence of a measurement in a copy, not
the live check's value).

## Check what exists (S3)

`tools/capability_inventory.py --check` on `tamper`, `estate copy`, `append_only baseline` (2026-11-20):
`health/benchmark.py` (`make_estate_copy`, `_rebase_tamper_snapshot`, `_write_births`),
`governance/estate_copies.py` and `governance/gate_copy.py` (they own a copy's lifetime, not its
contents), `governance/live_tree.py` (`home`, `is_live_tree`). No module seeds a copy's baseline. CL-871's
`_write_births` is the precedent: the copier carrying one live fact a copy cannot rebuild.

## Own measurement (drill step 10) — derived from data, the store named

Measured on the live tree, read only, 2026-11-20 ~11:00Z:
- The live out-of-tree baseline (`<git common dir>/amos-live-stores/1e8b05291ab5/append_only/
  append_only_snapshots.json`, written 2026-11-20T03:20:10Z by the nightly): **109 stores**, all format 2,
  all keys repo-relative, with `append_only_prev/MILESTONE_LEDGER.md.gz` beside it.
- The in-tree seed `data/health/append_only_snapshots.json`: **5 stores**, 725 bytes.
- `live_stores.on_disk(".", SNAPSHOT)` filtered to `.jsonl` (the nightly's own list): 105 stores, **104**
  of them in the live baseline, so a seeded copy can ask 104 where today's copy can ask at most 4.
- The live nightly's own `ARCH.append_only.*` receipts (`data/health/harness_ledger.jsonl`): 2026-11-17
  94 GREEN + 5 SKIPPED; 11-18 99 GREEN; 11-19 99 GREEN + 4 SKIPPED; 11-20 103 GREEN + 2 SKIPPED. No RED
  or AMBER in four nights: the SKIPPED are stores born that day.
- Measured on this tree, `adaptive_apex/health/benchmark.py` at 20e09eec: `_rebase_tamper_snapshot` is
  called at 9 planter sites (K01 twice, K02, K07, K08, K10 twice, K16, and K01's shared path); the
  planters K05, K06, K12, K14, K15 and one branch of K01 rewrite or cut store rows with no re-base. With a
  five-store baseline that omission cost nothing; with a whole baseline each would turn the tamper check
  RED on its own planting.

## Differential (drill step 4)

- **D1, the copy carries a stale baseline.** Evidence: 5 against 109; both seeds of pre-registration 2
  ASKED and not flipped. **Holds.**
- **D2, the monitor itself misses a rewritten row.** Evidence against:
  `tests/test_cl812_aimed_plants.py::test_plant_the_append_only_aim_is_caught_by_the_real_monitor_on_its_store_only`
  gives the real monitor a first sight, then the aimed rewrite, and reads RED. Not the gap.
- **D3, the copy should take its own baseline at copy time** (hash the copied bytes, no live read).
  It would let a plant flip, but the control would read GREEN on a store the live tree's baseline calls
  rewritten: the copy would stop answering for the estate it copies. Separated from D1 by the control
  copy: under D1's fix the control reproduces the live verdict, under D3 it cannot. Not taken.

The gap is D1, with the planters' missing re-bases as its second half: seeding alone would move the
benchmark's grades for the wrong reason.

## Gap (R3)

**Missing:** nothing carries the estate's append-only baseline into a copy. **Today, in its absence:**
every copy-run nightly (the benchmark, the aimed plants, the release gate's copy, the nightly smoke test)
reads about 100 `ARCH.append_only` ids as first sight, snapshots whatever the copy holds, and cannot turn
RED on a rewritten row; `question_proof` therefore counts 102 ids of that family UNPROVEN with no plant
able to prove them.

**What the mechanism does that the check does not require.** The check (the aimed plant flipping its
target) needs only the baseline entry of the one planted store. The mechanism (a) seeds the WHOLE live
baseline and the ledger's last-seen text, so a copy's control run reproduces the live tree's verdict on
every store, a sanctioned ledger correction included; (b) reads the live baseline BEFORE it copies the
stores, so a live nightly landing mid-copy cannot leave a baseline longer than the copied bytes (a false
RED on the control); (c) re-bases, in `benchmark.plant` itself, every file a K-class plant wrote, so the
FOOTPRINTS rule holds for all eighteen planters and not for the nine sites that remembered it; (d) leaves
a tree with no out-of-tree baseline (a test fixture, a non-git export) copying exactly as before.

## Classification (drill step 6)

Not a HALT class. Test-harness code that writes only inside a temporary copy; it READS the live baseline
and writes nothing to the live tree (pinned by
`test_the_live_baseline_is_never_written_by_a_copy`). No money, venue, universe or compliance; no
amendment; no append-only record rewritten (the copy's baseline file is not a record of the estate); no
external send; no new number in a decision path. Self-resolved under Hussain's 2026-10-05 word that
health-checker upgrades need no ruling.

## Pre-mortem (drill step 7)

Assume this failed in a month:
1. A copy made while a live nightly runs gets a baseline ahead of its stores and every control reads RED.
   Mitigation: (b) above, pinned by `test_the_live_baseline_is_read_before_the_stores_are_copied`.
2. The release gate's copy starts reading a true live rewrite as RED and a release is refused. That is
   the live nightly's own verdict, a night early; it is the check working. Named, not mitigated.
3. A K-class planter writes a file it does not list in `Plant.files`, the central re-base misses it and
   the tamper check takes the credit. Mitigation: the planters' own nine re-bases stay; the limit is
   stated; the benchmark's `judge` already requires the alarm to NAME the plant's tokens.
4. The seeded baseline lets the benchmark's grades move and a class reads CAUGHT by the tamper check.
   Mitigation: (c); and the pre-registration below states the benchmark is NOT re-run in this act.
5. The live baseline's location changes (`live_tree.home`) and the seed silently stops. Mitigation: the
   seed is read through `home` itself, and `test_plant_the_copy_carries_the_live_baseline_whole...` fails.

## Research, graded (drill step 8)

Research leg run 2026-11-20 (research-leg agent, external literature only). Depth is stated per row; a row
marked unread or second-hand carries no verbatim quote and decides nothing.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | Niedermayr, Juergens & Wagner (2016), "Will My Tests Tell Me If I Break This Code?", CSED workshop at ICSE (arXiv 1611.07163) | full text | a pseudo-tested method is executed, but "none of the covering test cases fails" "when the whole logic of the method is removed"; "The mean ratio was 11.41% for unit tests and 35.48% for system tests" (14 Java projects) | names the class: a check that runs and cannot fail. Scope: code methods; the analogy to a monitor's baseline is ours |
| A | Vera-Perez, Danglot, Monperrus & Baudry (2018), "A Comprehensive Study of Pseudo-tested Methods", *Empirical Software Engineering* (arXiv 1807.05030) | full text (last 3% unread) | replicates the row above on 21 projects: "The PS_RATE varies from 1% to 46%"; "pseudo-tested methods reveal weaknesses in the oracles of the test suite"; of eight issues examined "seven can be linked to oracle issues and one to an input problem" | the fault sits in the oracle's state (here the baseline), not in the check's code: fix the harness, leave the monitor |
| A — **argues the other way** | Eck, Palomba, Castelluccio & Bacchelli (2019), "Understanding Flaky Tests: The Developer's Perspective" (arXiv 1907.01466; venue not verified in this run) | full text | test order dependency "occurs mostly due to tests not properly cleaning up after themselves"; "11% of the flaky tests are due to this reason" | inherited state is a measured source of false verdicts. Why the baseline is read BEFORE the stores, and why the control copy's alarms are scored beside the plant's |
| A (venue) — **argues the other way**, SECOND-HAND | Natella, Cotroneo, Duraes & Madeira (2013), "On Fault Representativeness of Software Fault Injection", *IEEE TSE* 39(1) | abstract through a search listing only, second-hand | second-hand: most injected faults are of the kind regression tests already catch | a caught plant says little about faults that survive. Shapes the limit; decides nothing (not read) |
| C — **argues the other way** | Basiri et al. (2016), "Chaos Engineering", *IEEE Software* 33(3) (Netflix; sells streaming, not test tooling; an argument, no measurement) | full text (reprint) | "it's never possible to fully reproduce all aspects of the system in a test context" | a seeded copy narrows one difference from the live tree and does not remove the class. Not leaned on |
| C | Graves (2020), "Larger Testing", ch. 14 of *Software Engineering at Google* (Google; sells cloud and advertising; no measurement) | full text | on hermeticity and fidelity: "Often these two factors are in direct conflict"; "It might be possible to directly write to a datastore, but doing so might bypass triggers and checks"; "Test data copied from production is much more faithful to reality" | cuts both ways: the seed is the monitor's OWN file copied whole, never a hand-written one. Not leaned on |
| E | (none found) seeding a tamper monitor's baseline from production at copy time, read before the files; re-basing after plants of other classes; stale golden or snapshot baselines | — | no primary study found | pre-registered on our own stores below |

Named and NOT used (unreadable in this run, bibliographic only): Barr et al. (2015) *IEEE TSE* 41(5), the
oracle-problem survey; Luo et al. (2014) *FSE*, flaky tests; Papadakis et al. (2019), mutation testing advances.

Decide on A: a check that executes and cannot fail is common and replicated, and its cause is the oracle's
state. The opposing rows set the limit: a PROVEN verdict here is evidence about a seeded COPY, on a planted
rewrite of one row, and is reported as that.

## Reconciliation (drill step 9)

- **Code:** a copy keeps its baseline in its own tree, and that baseline is the five-store migration
  seed; nine planter sites re-base it, the rest do not.
- **Vault / ledger:** F58 / CL-167 (2026-10-12) moved the baseline out of the tree so a whole-tree rewind
  could not take it back; the benchmark's FOOTPRINTS rule (addendum 504's module) says a plant that
  rewrites rows under the tamper check re-bases it. Neither says a copy must be blind.
- **Research:** a check that executes and cannot fail is a replicated class (1% to 46% of methods over 21
  projects), caused by the oracle's state in seven of eight examined cases.

**Where they disagree, and why:** an unbuilt intent. CL-167 moved the baseline for the live tree and
left the copy on the seed (*"as before"*), which was whole on 2026-10-12 only for the four stores then
watched; the same act widened the watch to every D and E store, and nothing widened the copy's baseline
with it. The FOOTPRINTS rule is stated for every planter and built for nine sites: a stale document
inside the code.

## Simulation leg (drill step 13)

No figure, threshold or policy moves: the monitor, its verdict rule and the scoring are unchanged. What
is owed is the re-run of the aimed plant on the fixed harness, pre-registered below; the mechanism is
pinned by RED plants and GREEN twins in `tests/test_cl896_copy_baseline.py` (on 20e09eec: 8 RED, 2 GREEN).

## Break-test (drill step 14)

- Reused holdout: the seeds of pre-registrations 1 and 2 are not re-used (below).
- Hindsight labels / small N per cell / uncounted trials: this is the THIRD aim at `ARCH.append_only`.
  Pre-registration 2 said *"no third aim in the same act"*; this is a separate act, after a logged fault
  and its fix, and all three attempts are named wherever the family's verdict is reported.
- Cost differences: none.
- A settled ruling it re-opens: none. CL-167's *"neither read nor write the live tree's"* governs the
  copy's NIGHTLY; the copier reading the live tree is `make_estate_copy`'s own contract
  (*"Reads ``live`` only"*).
- An existing module it duplicates: none; `_rebase_tamper_snapshot` is reused, `live_tree.home` is the
  one reader of the location.

**Agreement:** the code's own measurement (5 against 109 stores; two seeds asked and not flipped), the
record (CL-167 moved the live baseline and left the copy's behind) and the research agree that a harness
which cannot fail says nothing about the check. They DISAGREE on whether a copy should inherit live state
at all: the hermetic-test sources say no, the docstring says the copy must not read the live baseline,
and the build reads it ONCE, at copy time, into the copy. That limit is stated in the Research section.

## Pre-registration 3 (2026-11-20, A8; committed ALONE, before the fix is written) — H1''

Basis: results 649125e8. The planter (6d374dc9), the scoring rule, the twin rule and the PROVEN definition
are UNCHANGED from pre-registration 1 (ba1ecb9f). Only the harness moves: the CL-896 fix, committed after
this section and before the run.

- **H1''** (`ARCH.append_only`): on a copy made by the fixed `make_estate_copy` from the live tree, the
  aimed plant's target id goes RED ("MUTATION"), no other `ARCH.append_only` id goes non-GREEN, and no
  `ARCH.append_only` id is non-GREEN on the control. PROVEN iff 1 / 0 / 0 on BOTH seeds.
- **C1, the harness claim, scored on the control copy alone:** at least 100 `ARCH.append_only` ids read
  GREEN on the control (derived from data: 104 of the 105 watched stores are in the live baseline today,
  and the live nightly read 94 to 103 GREEN over the last four nights; 100 is chosen a priori as the floor
  that the stale baseline, at most 5, cannot reach). Fewer than 100 is a FAIL of the fix, whatever H1''
  reads.
- A control alarm (a family id RED or AMBER on the unplanted copy) FAILS H1'' by the unchanged rule and is
  routed (R4) before any claim: it may be a true rewrite of a live store since the last nightly.
- Seeds: 20261123 and 20261124 (chosen a priori: the next two unused). No other seed is run before the
  result commit. `H38a.chain` is NOT run: its condition is unreachable in today's estate (results
  649125e8), and that stands as recorded.
- The rows carry `prereg` = this section's commit, passed to the runner as `--prereg` (the hard-coded
  field of the first two runs is corrected in the same commit as the fix, before the run).
- NOT run in this act: the K-class benchmark on seeded copies. The central re-base is pinned by a test,
  not by a benchmark run; the first benchmark run after this lands is where a moved grade would show, and
  the addendum says so.

### What would make this registration wrong

- The target is NOT ASKED again: a third mis-aim. Recorded as such; the family stays UNPROVEN.
- The copy's nightly does not exit 0: nothing is scored (VOID).
- The planter draws a store that is not in the live baseline (born today): the target reads SKIPPED.
  That is a FAIL with the reason named, not a re-draw.

## Build (2026-11-20, session A8; claim at 684f238f, extended at 9b6448c8; pre-registration 3 = 9b6448c8)

`adaptive_apex/health/benchmark.py`:
- `_seed_tamper_baseline(live)` (new) reads the live out-of-tree baseline and the ledger's last-seen text
  and returns the writer; `make_estate_copy` calls it BEFORE `os.makedirs(dest)` and runs the writer last.
- `plant` re-bases the tamper snapshot for every file the planter lists (FOOTPRINTS, for all planters).
- `_rebase_tamper_snapshot` writes the entry the monitor itself writes (line-ending-normalised, format 2).
  **Found while building, by the plant
  `test_plant_a_k_class_plant_that_rewrites_rows_is_never_credited_to_the_tamper_check`:** the entry it
  wrote before carried no `format`, which the monitor reads as *"first sight in this format"*, so a
  re-based store read SKIPPED on the planted copy. That was invisible while the control read SKIPPED too;
  on a seeded copy the control reads GREEN and the difference would have been the planting's own.

`scripts/run_aimed_plants.py`: `--prereg` is required and written to each row (the literal "ba1ecb9f" is
gone; the four rows of run 2 keep it, as recorded in R-CL812's results).

Plants and twins, `tests/test_cl896_copy_baseline.py`: on 20e09eec 8 RED, 2 GREEN; after the build 10 of
10, with `tests/test_cl812_aimed_plants.py` and `tests/test_cl871_estate_births.py` 24 of 24 together.

**Limits, stated.** (1) The K-class benchmark was not re-run on seeded copies in this act; a grade that
moves on its next run is read against this change first. (2) A planter that writes a file it does not
list in `Plant.files` is re-based only where it does so itself. (3) A copy of a tree whose live nightly
has never run seeds nothing and is as blind as before.

## Results of pre-registration 3 (2026-11-20, A8; fix ff02173d committed BEFORE the run; prereg 9b6448c8)

Run 11:26Z to ~15:05Z on the committed fix, `--prereg 9b6448c8`; estate copied from the live tree in 74 s;
control 3,817.1 s, 1,013 receipts. Two rows appended to `artifacts/aimed_plants/history.jsonl`, each carrying
`prereg` "9b6448c8".

| Family | Seed | Planted | target / others / control | Verdict |
|---|---|---|---|---|
| ARCH.append_only | 20261123 | data/gate/refresh_log.jsonl (watched) | 1 / 0 / 0, target ASKED | **PROVEN** |
| ARCH.append_only | 20261124 | data/loop_state/fetch_memory.jsonl (watched) | 1 / 0 / 0, target ASKED | **PROVEN** |

**H1'' PASSES on both seeds.** The same planter (6d374dc9) and the same scoring rule that FAILED on both seeds of
pre-registration 2 (649125e8, a five-store baseline) now flip the target and nothing else, with no family alarm
on the unplanted control. The harness moved and nothing else did, so the earlier FAIL was the copy's blindness
(CL-896), as routed.

**C1, measured SEPARATELY, and said so.** The runner records a family's non-GREEN ids and not its GREEN count, so
run 3's record cannot answer C1. Measured at 15:08-15:09Z on a FRESH copy made by the same fixed
`make_estate_copy` from the live tree, with the append-only monitor built exactly as `run_arch_light` builds it
(`C:/t/a8f20/c1_measure.py`, not committed: a scratch reading): **105 GREEN, 2 SKIPPED, 0 RED of 107**
(`data/governance/session_notices.jsonl` and `data/tester/stage_events.jsonl` SKIPPED, both absent from the live
baseline, i.e. born since the last live nightly). 105 >= 100: **C1 PASSES**. It is a second copy, minutes later,
not run 3's control; a reader who needs run 3's own count must re-run with the count recorded (a runner change,
not made here).

**What is now shown, and what is not.**
- `ARCH.append_only` is PROVEN as a FAMILY on two seeds: a rewritten history row in a watched store turns its id
  RED in a copy, and nothing else in the family moves. Under R-CL812-1 this proves the 102-id family's deciding
  code path, not each store.
- `H38a.chain` is still VOID: no work order has ever reached REMEDIATION_APPLIED (649125e8 stands).
- The K-class benchmark has still not run on seeded copies; its next run is the first.
