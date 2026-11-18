# R-CL653 — a test kept out of a parallel pool was graded by no gate that kept it out (F157, CL-653)

Session A5, 2026-11-11, handed by Hussain at A5's terminal and recorded by
amos-assistant. One row, CL-653. Build method: addendum 411; drill: FIX_DRILL.md.

## Route (R4)

**The claim, with its file and quote.** `tools/release.py:81-83` (at dd96c089):
*"SUITE_ARGV = [... "-n", "16", ... "--deselect",
"tests/test_l_metamorphic.py::test_same_inputs_build_byte_identical_l_except_seq"]"*,
and its comment *"one metamorphic test deselected because it is run serially"*.
Nothing in `tools/release.py` runs it after.

1. **Our own data first.** `data/governance/promotion_acts.jsonl`, all 12
   promotion attempts 2026-10-29..11-11: the sealed LIVE lane collected 183-195
   tests and never listed this node as failing. Its sibling
   (`test_a_loop_writing_between_the_two_builds_cannot_move_a_key`) is listed on
   every attempt. So the promotion RAN the node, and it did not fail.
2. **The thing's own docstring.** `sealed_suite.BASE_ARGV`: *"The suite exactly as
   the release gate runs it, less the paths"*. It carries no `--deselect`, and
   `lane_argv` adds `-n 16` and no deselection either. The same harness that
   claims to mirror the release gate runs the node in the pool the release gate
   excludes it from.
3. **Provenance and its scope.** The literal arrived in 3ced892e (F22 / CL-244,
   2026-10-17) with the basis *"memory: xdist"*. No measurement is cited. R1 asks
   for a measurement, a priori reasoning or a primary source, and it has none.
   `handoff_check.SERIAL_ONLY` (CL-554) is *"what `tools/release.py` SUITE_ARGV
   deselects, for the same reason"*: it is a copy of a basis that was never stated.
4. **Who consumes it.** Three runners: the release build's compared suite
   (`_compared_suite` → `suite_compare.run_compared`, both sides), the release's
   single-side `run_suite`, and the close (`handoff_check.run_pytest`). The
   promotion's sealed lanes (`tools/promote.py` → `sealed_suite.run`) do not
   consume it.
5. **The record of what happened.** Measured below: the promotion's live lane
   passed it in the pool (junit `C:\t\a5\sl1\junit_live.xml`, 23.7 s, at
   dd96c089).
6. **The ledger.** Addenda 307/312 (2026-09-18): the original flake was the
   loops writing stores between the two builds, fixed by F25's `frozen_stores`
   (2026-09-22). CL-112 (2026-10-09) struck the counter assertion. No addendum
   records a parallel-only failure mechanism after F25.

**Clause (a) answers it: two owners contradict.** `tools/release.py` keeps the
node out of the pool and grades nothing in its place. `sealed_suite` runs it in
the pool. `handoff_check` keeps a third, hand-copied list, and the close's
hermetic lane empties it (CL-648). The row's words, *"graded by no automated
run"*, are **too strong**: the nightly promotion grades it, but in the very
condition the other two exclude it from. The defect claim survives in a
corrected form. A deselection the release gate makes has no tail, so the gate
reads PASS without the test. And the one gate that does run it runs it in the
pool.

## Differential

- **G1 — the release gate lacks a serial tail** (the row's reading). Evidence for:
  the literal, and no tail in `run_suite` or `_compared_suite`. Reproduced on
  HEAD: `run_compared` given HEAD's argv reads **PASS** over a candidate whose
  serial test FAILS, with the node absent from its outcomes.
- **G2 — the serial-only status is stale, and the node is parallel-safe** (the
  promotion's 12 parallel passes). Evidence against: 48 reruns under concurrent
  load gave 9 failures, every one a `MemoryError` (below). Gruber et al.
  estimate about 170 reruns for 95% confidence that a passing test is not
  flaky, so 13 parallel passes do not establish safety.
- **G3 — the set has no owner** (two hand copies, a third runner that knows
  neither). Evidence for: steps 2-4.

**What separates them:** the load measurement refutes G2 and keeps the serial
status. G1 and G3 are one gap: no owner whose entries every runner must honour
with a tail.

## Gap (R3)

**What is missing:** one declared serial-only set with a stated basis, honoured
by every runner as *keep it out of the pool, then run it serially in the same
lane, on the same verdict*.
**What the system does today in its absence:**
- The release build deselects the test and reads PASS without it.
- The promotion runs it inside the 16-worker pool.
- The close's copy is emptied by its lane.
- Nothing says why the test is serial-only, so nothing can retire it either.

**What the mechanism does that the check does not require:**
- `suite_lanes.SERIAL_ONLY` carries each entry's measured basis (R1).
- `serial_census` refuses an entry with no basis, or one naming no collected
  test, so the set cannot rot silently (Fowler's quarantine bound, in our form).
- `serial_tail` owes the tail only in the lane that keeps the test, so it
  composes with §28.F's partition.
- A serial SUSPECT is retried serially. Before, a retry in the pool argv would
  have deselected it and counted it unretried.
- A tail with no result file voids its side (INCOMPLETE), never PASS.
- A runner's own `--deselect` literal is refused by test.

## Classification

Test-harness governance. It sends no money and no order, does not touch the
universe or compliance, makes no §51 or §46.3 amendment, and rewrites no
append-only record. **No new number in a decision path:** the serial set is a
list of test ids with their basis, and none of it is a trading decision. Not a
HALT class. Self-resolved; no provisional ruling is needed (see Break-test,
item 6).

## Pre-mortem

"Assume this failed in a month — why?"
1. The serial tail OOMs too, because the machine's commit charge is near its
   limit in any order. The run reads RED for memory, not code. Mitigated, not
   removed: the tail runs after the pool's 16 workers have exited. The hazard
   itself is logged as its own fault (see LEFTOVERS).
2. A new serial entry is added for a test an older release base lacks. Handled:
   exit 4 (id not found) at base measures nothing, and the comparison names it
   as a new item. It does not void the gate.
3. The deselect changes what the conftest's lane report lists as collected, and
   the partition check breaks. Handled by applying the deselection to EVERY
   lane alike. Proved on the real sealed run below.
4. Someone re-adds a `--deselect` literal in a runner. Refused by
   `test_no_runner_carries_its_own_deselect_of_a_test`.

## Research, graded

| # | Source | Finding | Grade |
|---|---|---|---|
| 1 | Gruber, Lukasczyk, Kroiß, Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021 (DOI 10.1109/ICST49551.2021.00026; arXiv 2101.09077) | 59% of 7,571 flaky Python tests are order-dependent and 28% come from test-infrastructure problems; about 170 reruns are needed for 95% confidence that a passing test is not flaky | A |
| 2 | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 | taxonomy incl. concurrency, resource leak and test-order dependency; resource-dependent failures are a named class | A (replicated by #1) |
| 3 | Kim et al., *How Disabled Tests Manifest in Test Maintainability Challenges?*, ESEC/FSE 2021 | 3,111 test-disabling changes in 15 Java systems; 41% of disabled tests are never brought back | A (one study, peer-reviewed; the "never returns" shape is what happened here) |
| 4 | Fowler, *Eradicating Non-Determinism in Tests* (martinfowler.com/articles/nonDeterminism.html) | quarantine non-deterministic tests, but bound the quarantine by number and time, or tests are "thrown into quarantine and forgotten" | B — practitioner; Thoughtworks sells consulting |
| 5 | Airtable Engineering, *How Airtable Manages Flaky Tests in a Large-Scale Monorepo* (Medium) | quarantined tests "languished ... even after they became more reliable" | B — company engineering blog (recruiting/brand) |
| 6 | **Contrary:** vendor guidance, e.g. Trunk (trunk.io/blog/eradicating-flaky-tests) and TestCafe's *Quarantine Mode* | quarantine/skip flaky tests automatically and keep the pipeline green; excluding a test is the cure | C — they sell the quarantine tool; used only as the case to refute |

**Decided on A:**
- Resource and infrastructure failures are a real flake class (#1, #2), so keeping
  the test out of the pool is justified.
- A test excluded with no way back is commonly lost (#3).
- A pass count in the pool is not evidence of safety (#1's rerun bound).

**B shaped it:** every exclusion needs a bound and an owner (#4, #5), here a
stated basis and a census. **C argued the other way and was refuted:** a green
pipeline with the test excluded is exactly the vacuous PASS this row found.

## Reconciliation

- **Code** (what runs): release excludes with no tail; promotion runs in the
  pool; close excludes by lane.
- **Vault / ledger** (what was intended and ruled): §28.F puts live-state tests
  in the live lane, reached only through the sealed export. That is the
  promotion, so the promotion is the gate meant to grade this test. CL-554
  intended a serial tail and built one only in the close.
- **Research:** serialising a resource-sensitive test is sound; excluding it
  with no exit is how tests are lost.

**Why they disagreed: an unbuilt intent plus an unstated basis.** The serial
status was a sound instinct, now confirmed by measurement. But it was recorded
as a bare literal in one runner, and copied by hand into a second. The runner
the ruling routes live-state tests to (the sealed lanes) was written separately
and never learned of it. **The reconciled picture:** keep the status, give it one
owner and a basis, and make every runner that excludes it run it after.

## Measured on this tree

Derived from data, 2026-11-11, session A5:
- **Promotion record** `data/governance/promotion_acts.jsonl`: 12 attempts. The
  live lane never failed this node and failed its sibling every time.
- **Sealed live lane at dd96c089 with HEAD's runner** (`tools/sealed_suite.py
  --lanes live --workers 16`): 185 collected; the node PASSED inside the pool
  (23.7 s).
- **Load reruns:** 48 runs of the node, 8 concurrently, in the live tree, while a
  16-worker full suite ran. 39 passed and **9 failed, every one `MemoryError`**
  in `tests/frozen_stores.py` (lines 136 and 151) holding a whole store:
  `data/trials/kc4_pool.jsonl` is 122,631,565 bytes and
  `data/loop_state/bg_progress.jsonl` is 94,814,958 bytes. All 9 failures fell in
  the first two rounds, while the full suite was still running. The machine's
  commit charge stood at 218,757 of 225,437 MB (`systeminfo`). **No completed run
  mismatched.** The hazard is memory under concurrent load, never the
  determinism the test pins.
- **Alone:** 1 passed in 44.75 s.

## Simulation

No figure, threshold or policy NUMBER in a decision path moves, so no `mc_`
gate is owed (drill step 13). The policy that moves is which runner runs which
test, under what condition. It is tested on the real harness rather than a model
of it:
- **Plant, on HEAD's code:** `run_compared` with HEAD's argv over a candidate
  whose serial test fails reads **PASS** and omits the node. Fixed: **FAIL**,
  naming the node, retried serially.
- **Twin:** healthy, it reads PASS with the node MEASURED (3 collected).
- **The real sealed live lane with the fixed runner:** see the dated note under
  the addendum.

The research's scenarios are all covered:
- order dependency: the tail runs alone, after the pool;
- resource exhaustion: measured;
- the forgotten quarantine: the census.

## Break-test before adopting (addendum 411's seven)

1. **Reused holdout:** none. Nothing is fitted.
2. **Hindsight labels:** each failure is classed by its own traceback
   (`MemoryError`), read once and not relabelled.
3. **Small N per cell:** 48 load runs. 0 of 39 completed runs mismatched, so the
   rule-of-three upper bound on a mismatch rate is about 7.7%. That is not proof
   of determinism. **The fix does not rely on it:** it runs the test, and never
   declares it safe.
4. **Uncounted trials:** every run is reported here (48 load runs, 2 sealed
   lanes, 1 alone, the plant worlds). None is discarded.
5. **Cost differences:** one serial pytest process per runner and side, about
   24-45 s measured. The release comparison pays it twice (base and candidate),
   and the promotion once. That is negligible against gates that take hours.
6. **A settled ruling it re-opens:** none.
   - §28.F is unchanged: the close still does not run a live-state test, and the
     lane that keeps it is the live lane, through the sealed export.
   - CL-648's R-F91-3 reading is unchanged.
   - R-CL244-12's quarantine is a different mechanism (it excuses an outcome;
     this sets the run condition) and is untouched.
7. **An existing module it duplicates:** it REMOVES a duplicate. Two hand copies
   become one owner in `suite_lanes`, the lane owner every runner already
   imports. It reuses `suite_compare.run_side` and `_retry_argv` rather than
   adding a runner.

## Suite

See the addendum. `suite_lanes.py` is harness (`conftest.py` imports it), so the
closure set is the whole suite (`test-select-4`: 807 of 807 files).

## Agreement

**Agreement:** code, ruling and research agree that the test is serial-only for
a real, measured reason (memory under concurrent load) and that a test excluded
from a pool must be run after it. They DISAGREE on the row's own words: the
nightly promotion did grade the test, in the pool. The fix gives the set one
owner with its basis, and makes the release gate, the sealed lanes and the
close each run what they exclude.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Gruber, Lukasczyk, Kroiß, Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021 (DOI 10.1109/ICST49551.2021.00026; arXiv 2101.09077) (line 121) |
| A | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 (line 122) |
| A | Kim et al., *How Disabled Tests Manifest in Test Maintainability Challenges?*, ESEC/FSE 2021 (line 123) |
