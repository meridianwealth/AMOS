# R-CL135 — the re-judge's regime-lag dial is a race between workers (F38 / CL-135)

Session A2, worktree wt-A2, 2026-11-13. Base 36f92422. Row CL-135 (class K00:design, cluster
F38-REJUDGE-DIAL-RACE, logged by the F31 fold of CL-118, ledger addendum of 2026-10-07).
`scripts/fix_loop.py take CL-135` refused ("not a live row in the queue (state absent); only the checker
opens rows"): CL-135 is a door row, not one the checker opened, so the fix-loop verbs have no row to act
on. This note carries their sections, as R-CL708 did.

## Route

**The claim, with its file and quote.** `scripts/counterfactual_cost_rejudge.py` runs the creation loop's
judge in a `multiprocessing.Pool`. Every worker's `redirect_loop_paths(lb, scratch_dir)` points the loop's
`DIALS` at ONE scratch file, and `scripts/loop_background.py` `_class_dial_measure` says of the dial:
*"The class's regime-lag dial: measured once, counted (R-CL-19)."* Its trial basis says it is *"measured on
the class's first instrument in the background sweep"*. In a pool there is no sweep order, so the
instrument is whichever worker's cell reaches `judge_survivor` first.

R4's steps, in order:

1. **Our own cached data.** Measured below (Own measurement): the dial is 0.0 on every candidate
   instrument-interval today.
2. **The failing thing's own docstring.** `_class_dial_measure`: "measured once"; the trial basis: "the
   class's first instrument in the background sweep". `loop_sandbox.py` (I49): *"a learned store (the
   regime dials) starts empty and is measured on the planted series the way the loop measures it on a
   fresh estate."* Neither says what "first" means in a pool. **Silence, clause (b): the defect claim
   survives.**
3. **The provenance and its scope.** R-CL-19: one estimator config per instrument class, counted. Its scope
   is the single-process loop, where "first" is fixed. It does not cover a pool.
4. **Who consumes the value.** `judge_survivor` passes the dial to `assemble(median_lag_bars=dial)`, gate
   1's regime_lag door. The re-judge's rows feed the weekly cost-sensitivity curve.
5. **The store that records what happened.** The re-judge's summaries record no dial at all, so no run can
   say which instrument its dial came from. The live loop's `bg_regime_dials.json` holds 15 keys, all 0.0.
6. **The ledger.** The F31 addendum (2026-10-07) logged the row as latent: 0.0 on all 626
   instrument-intervals. Addendum 623 (CL-03): the median lag is zero and rejects nothing.

**The step that answered: 2 → 3.** The docstrings are silent on the pool, and R-CL-19's scope stops at
one process. The claim stands as a defect.

## Differential

- **G1, the one in the row: a shared store with no order.** Every worker reads and writes one scratch
  `bg_regime_dials.json`. The first cell to arrive fixes the dial. The read-modify-write is also
  unguarded, so two workers can each measure a different dial and the later write wins (a lost update).
  **Evidence that separates:** the MC's no-seed arm breaks I2 (the schedules disagree) in 60 of 60 worlds
  on every seed. It also breaks I1 (two cells of one class in ONE run judged against different dials) in
  60 of 60, which only a lost update produces.
- **G2: the dial is the wrong object, a per-class figure where the instrument's own is needed.** The
  stale-share research (ledger, the CL-03 shadow) measured the stale share within one class running
  0.010 to 0.185, so a class figure passes or fails a whole class on its first instrument. **Separates:**
  G2 is a property of the loop, single process or not. G1 exists only in the pool. Repairing G1 leaves G2
  as it is. Changing G2 is a change to the loop's gate-1 statistic, which ruling R-15 keeps out of a
  harness repair and which the CL-03 shadow's ruling already handles (shadow on the instrument's own
  series, the median door untouched).
- **G3: per-worker stores.** `scripts/mc_cost_wiring_proposal.py` gives each worker its own scratch, so
  each worker measures its own first cell. **Separates:** the same order dependence, with no shared file.
  The MC's per-worker arm breaks I1 in 60 of 60 worlds. The helper built here covers it
  (`install_class_dials`), but that script is a dated research gate (2026-10-08) that nothing schedules
  (`grep` of scripts, tools, adaptive_apex and config: only `gate_report`'s registries name it), so it
  is not edited. It is named in LEFTOVERS as a LIMIT.

**Chosen: G1**, with G3 covered by the same helper. G2 is a separate question that is already ruled.

## Gap

**Missing:** any rule, in a harness that runs the judge in a pool, for WHICH series a learned class dial
is measured on, and any record of the series it was measured on.

**What the system does today in its absence:** the dial is measured on whichever cell's worker arrives
first. Under contention, a later worker's write can replace an earlier one, so two cells of one class in
one run can be judged against different dials. The summary records neither the value nor its basis.
Because the dial is 0.0 on every series today (CL-03), this moves no verdict now.

**What the mechanism does that the check does not require** (R3): it records each dial's basis on the
summary (instrument, bars, span, transitions, unresolved, and every instrument passed over with its
reason). It chooses the instrument from the UNIVERSE, not the cells, so every cost point of one weekly
curve judges against the same dials. A worker refuses, rather than measures, a cell whose class was not
seeded. And `install_class_dials` serves the per-worker shape a second harness has.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an
append-only rewrite, not an external send. **No new number in a decision path:** the live loop is not
edited, and the dial's value and statistic are the loop's own. The re-judge is a counterfactual harness
whose verdicts are never counted. `MIN_SERIES_BARS = 504` names the harness's existing literal; it is
not a new figure. Engineering, no ruling.

## Pre-mortem

*Assume this failed in a month. Why?*

1. **The loop's statistic changed and the seed did not follow.** For example, CL-715 moves the dial to the
   development window and the seed keeps measuring the whole series. **Guard:** the seed calls
   `loop_dial_statistic`, and `test_the_seed_measures_with_the_loops_own_function` runs the loop's own
   `_class_dial_measure` on a redirected copy and asserts the same median, transitions and unresolved
   count. A change to either side turns it red.
2. **The loop's class key changed** (a new class, a new interval form). **Guard:**
   `test_the_class_key_is_the_loops_own_two_lines` reads the loop's source for both lines.
3. **The loop starts writing the store even for a kept class**, so workers write the shared file again.
   **Guard:** `test_the_loop_reads_a_kept_dial_without_writing_...` pins the early return before the write.
   `store_held_at_end` on every summary catches a write that gets through.
4. **The seed cannot read a class at seed time** (a cache file locked by a peer). **Behaviour:** that
   class is unseeded and its cells are refused (`dial_unseeded`, counted in neither judged nor passed).
   A run with refusals says so in its tally rather than judging against a raced dial.
5. **The universe changes week to week** (discovery adds a .CC that sorts first). **Behaviour:** the dial
   instrument moves between weeks. It is fixed within one run, and the summary's basis names it. Stated
   as a LIMIT.
6. **The seed is slow.** Measured: 9.9 s for all five crypto keys on today's population, and 6.8 s for the
   15m key alone (a 300,081-bar series). A weekly run takes hours.

## Research (graded)

| Source | Grade | What it says | Used for |
|---|---|---|---|
| Lu, Park, Seo, Zhou, "Learning from Mistakes: A Comprehensive Study on Real World Concurrency Bug Characteristics", ASPLOS 2008 | A (peer-reviewed; its taxonomy is replicated across later studies) | Most non-deadlock concurrency bugs are **atomicity violations** or **order violations**. | The first-arrival dial is an order violation (the code assumes an order the pool does not give). The lost update is an atomicity violation (an unguarded read-modify-write). The fix removes both: no worker writes a seeded key. |
| Lamb & Zacchiroli, "Reproducible Builds: Increasing the Integrity of Software Supply Chains", IEEE Software 39(2), 2022 | A (peer-reviewed) | Identical inputs must give identical outputs. Ordering and parallelism are named sources of nondeterminism, removed at the source rather than tolerated. | The row's own citation; the target property, I2. |
| Sandve, Nekrutenko, Taylor, Hovig, "Ten Simple Rules for Reproducible Computational Research", PLoS Comput Biol 9(10), 2013 | A (peer-reviewed) | Record how every result was produced; record seeds and intermediate inputs. | The dial's basis is recorded on the summary, so a run can say which series its dial came from. |
| Python documentation, `multiprocessing.Pool.imap` / `map` | B (practitioner, self-published by the PSF, which sells nothing) | Results come back in input order; the order in which tasks RUN is not specified. | Confirms CL-118's `imap` orders the rows but not the execution, so it cannot order the dial. |
| **Arguing the other way:** National Academies of Sciences, Engineering, and Medicine, *Reproducibility and Replicability in Science*, 2019 | A (consensus report, peer-reviewed process) | Computational reproducibility asks for consistent results. Bitwise identity of every intermediate is not always required where the result is invariant to it. | The F31 session's own reading: every dial is 0.0, so the race changes no result, and "a fix now would change nothing measurable". |
| **Arguing the other way (own record):** the CL-03 stale-share measurement (within-class stale share 0.010 to 0.185) | D (our own measurement) | A per-class dial is the wrong object. Making it deterministic makes a bad statistic reproducible, not right. | Kept as G2 and not built here. That statistic is the loop's, and its ruling stands. |

**Decide on A:** Lu et al. and Lamb & Zacchiroli say to remove the order dependence at its source, not
to rely on invariance. The National Academies' tolerance applies when the result is invariant **by
construction**. Here it is invariant only **by accident**: the median cannot fail (CL-03), and the day the
statistic changes, the race goes live. So the counter-argument does not survive. The D measurement shapes
the scope: G2 is not this build's question.

## Reconciliation

- **Code (what runs):** a pool whose workers share one store, a dial measured on first arrival, no record
  of it, and an unguarded read-modify-write.
- **Vault (what was intended and ruled):** R-CL-19 counts one estimator config per class, measured on the
  class's first instrument in the sweep. R-15 fixes harness leaks on the harness side, with the loop not
  edited. I49 says the sandbox's dials start empty and are measured "the way the loop measures it on a
  fresh estate". The row asks for the dial to be measured in the parent, in sorted order, before the pool.
- **Research (what is known):** remove order dependence at the source, and record provenance.

**Where they disagree, and why:** I49's "the way the loop measures it on a fresh estate" assumed one
measurement per run. In a pool there are as many candidate "firsts" as workers. That is an **unbuilt
intent**, not a stale document. I49's rule (start empty, measure on the run's own series, copy nothing
live) is kept: the seed starts from an empty scratch, measures with the loop's statistic, and copies no
live file. The row says "sorted order"; this build sorts the **universe** rather than the cells,
because the cells change with the cost point (the MC's from-cells arm breaks I3 in 41 to 44 of 60
worlds). That refines the row; it does not reverse it.

## Own measurement

Measured on this tree's code, against a scratch COPY of the live cache (1,746 files copied read-only from
`Adaptive_Apex_OneClick_Prod/data/cache`), and today's candidate population read from the live
`data/loop_state/bg_progress.jsonl` and `bg_failures.jsonl` at cost 0 (the widest set). Scripts and outputs
are in this session's scratchpad (`cl135/measure.py`, `dials.json`, `analysis.json`, `real_seed.json`).

- **Population:** 5,231 candidate cells, 320 instruments; 1,114 distinct crypto instrument-intervals, every
  one with a usable series (1d 199, 1h 242, 4h 223, 8h 196, 15m 254).
- **The dial on each:** median lag **0.0 on all 1,114**, over the whole series. Also 0.0 on all 1,114 over
  the development window only (this is what CL-715 asks about). Nothing raised.
- **So the race moves no verdict today**, which confirms the F31 measurement (626 then, 1,114 now).
- **The shipped seed on real series** (`_seed_class_dials`, real `get_bars` on the copy, the write fence
  armed): 5 keys seeded (`24-7`, `24-7@1h`, `@4h`, `@8h`, `@15m`), all 0.0, none unseeded, fence hermetic,
  9.9 s. The store holds exactly the seed. Run again on the 15m cells only, reversed: the same instrument
  and the same dial.
- **The instrument depends on the universe the run reads:** the worktree's `config/` gives ADA-USD.CC first
  (the live tree's synced and discovered universe files are not in a worktree). The live universe's sorted
  head is 0G-USD.CC at the four intraday intervals and 1INCH-USD.CC at 1d. Within a run the instrument is
  fixed; across weeks it follows the universe, and the summary names it.

## Simulation

`scripts/mc_cl135_dial_seed.py` (R24 literal; fixed seeds 7 and 11, fresh seed 739933 = the ordinal of
2026-11-13; 60 worlds per seed, chosen a priori). It uses a REAL `multiprocessing.Pool`: one worker
forward, one worker reversed, four workers with jitter, at three nested cost points per world. Every
instrument-interval has its own dial (0 to 6 bars), so the race can show. Record:
`artifacts/mc_cl135_dial_seed.json`, published through `gate_report.write_record`.

| Arm | I1 one dial | I2 schedule | I3 cost | I4 data | Verdict |
|---|---|---|---|---|---|
| **shipped** | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | **GREEN** on all three seeds |
| no-seed (the old shape) | 54 / 52 / 59 | 60 / 59 / 60 | 53 / 52 / 54 | 60 / 60 / 60 | RED |
| from-cells (seed from the cells) | 0 | 0 | 41 / 44 / 43 | 46 / 52 / 49 | RED |
| per-worker (the wiring gate's shape) | 60 / 60 / 60 | 60 / 60 / 60 | 53 / 52 / 54 | 60 / 60 / 60 | RED |
| no-refusal (judge an unseeded class) | 4 / 1 / 1 | 7 / 4 / 5 | 4 / 3 / 0 | 12 / 12 / 12 | RED |

The counts under four workers come from real scheduling, so they vary between runs of the same seed. An
earlier run of this gate read no-seed I1 60 / 60 / 60 and no-refusal I1 7 / 4 / 6. The verdicts do not
vary: the shipped arm is 0 everywhere, and each plant is RED on every seed. No-refusal's I4 count is
exactly the 12 seed-read-failure worlds (one in five, chosen a priori), as designed.

Four defects in the gate's own stand-in were fixed before the record. None touched a rule or a
threshold.
1. Windows refuses a read that meets another process's write, so the stand-in retries its reads. The race
   under test is which dial is kept, not whether a read collides.
2. The stand-in returned a re-read value where `_class_dial_measure` returns its own in-memory dict.
   Corrected to the loop's form, the no-seed arm showed the lost update as I1.
3. The stand-in first wrote the store through `durable_replace`. The commit route's census counts that as a
   new in-place write site, so both writes now go through `gate_report.write_record`, which writes a path
   outside `artifacts/` plainly.
4. Plain writes from four processes interleaved and tore the file. The write alone is now held under
   `locked_append.pair_lock`, so it is whole, as the loop's atomic write is. The read-modify-write stays
   unlocked, as in the loop, so the lost update is kept.

**Scenario coverage against the research:** order violation (I2: one-worker forward and reversed),
atomicity violation (I1 under four workers), cost-point dependence (I3), the second harness's shape
(per-worker), and seed-time read failure (I4). The research names no other shape: the pool's task order,
the store's write and the seed's input are the three nondeterminism sources, and each has an arm.

## Break-test before adopting

- **Reused holdout:** none. The seed reads the series the judge would read anyway. No label or holdout
  boundary moves. CL-715 is the holdout question, and it is the loop's, logged.
- **Hindsight labels:** the statistic is the loop's own (smoothed labels are hindsight by its design;
  CL-715). The seed adds no label.
- **Small N per cell:** the dial is measured on one series, exactly as the loop does. The MC runs 180
  worlds per arm across three seeds.
- **Uncounted trials:** the loop registers an `ESTIMATOR-CONFIG-*` trial in the pool when it measures. The
  re-judge's pools are scratch and never counted, and with the seed no worker measures, so no scratch
  pool carries that row. The summary's `dials.basis` records what the trial row would have said.
  `scratch_commitment`'s pool line count can move by the rows that are no longer written. That figure is
  a commitment, not a count.
- **Cost differences:** about 10 s per run (measured). It also removes a cost: the worker that won the race
  used to measure the dial inside a cell.
- **A settled ruling it re-opens:** none. R-15 (harness side, loop not edited) is kept, the loop is
  untouched, and R-CL-19's one-config-per-class is kept. I49's hermetic scratch is kept: nothing live is
  copied, and the store starts empty and is filled by measurement.
- **An existing module it duplicates:** `capability_inventory --check` for class_dial, dial_seed,
  regime_lag_dial and bg_regime_dials finds only the loop and `mc_regime_lag_statistic.py` (a statistic
  choice, not a seed). The helper lives in `research/loop_sandbox.py`, the module whose job is a harness's
  isolation of the loop. The measurement calls the loop's estimator functions, and a parity test pins it
  to `_class_dial_measure`.

Nothing broke that needed a fix to the design.

**Agreement:** the three legs agree. The measurement shows the race moves nothing today because every dial
is 0.0. The simulation shows that once dials differ by instrument, the old shape breaks every invariant
in every world, and the shipped seed breaks none. The research says order dependence is removed at the
source, not tolerated because today's result happens to be invariant. **Where they disagree:** the
National Academies' tolerance and our own 0.0 measurement say no fix is needed today. The A sources and
the MC say the invariance is an accident of a statistic that cannot fail (CL-03). The build follows A
because the race goes live the day the statistic changes, and CL-715 is a candidate for that change.

## Tests

`tests/test_cl135_dial_seed.py`, 11 tests.

- **The plant** (`test_plant_the_dial_a_cell_is_judged_against_does_not_depend_on_which_cell_runs_first`):
  RED on 36f92422 with `[3.0, 3.0] == [5.0, 5.0]`, the race itself.
- **The twin** (`test_twin_one_instrument_per_class_judges_the_same_dial_in_either_order`): GREEN on
  36f92422 and after.
- **Also RED on 36f92422:** the cost-point plant (`{3.0} == {5.0}`), the record plant (`KeyError: 'dials'`)
  and the fail-closed plant (no refusal; the cell reached the judge).
- **Unit tests of the new helpers,** which are absent on 36f92422: the unseeded-class plant and the
  install test.
- **Pins on the loop:** the class key's two lines, the early return before the write, and parity with
  `_class_dial_measure`.
- **The gate record:** R24 declared, verdict GREEN, every plant RED.

`tests/test_counterfactual_fence.py`'s `worker` fixture gains `"dials": {"24-7": 0.0}`, the field a real
worker now carries. It was edited by function identity: 8 collected before, 8 after.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Lu, Park, Seo, Zhou, "Learning from Mistakes: A Comprehensive Study on Real World Concurrency Bug Characteristics", ASPLOS 2008 (line 114) |
| A | Lamb & Zacchiroli, "Reproducible Builds: Increasing the Integrity of Software Supply Chains", IEEE Software 39(2), 2022 (line 115) |
| A | Sandve, Nekrutenko, Taylor, Hovig, "Ten Simple Rules for Reproducible Computational Research", PLoS Comput Biol 9(10), 2013 (line 116) |
| B | Python documentation, `multiprocessing.Pool.imap` / `map` (line 117) |
| A | **Arguing the other way:** National Academies of Sciences, Engineering, and Medicine, *Reproducibility and Replicability in Science*, 2019 (line 118) |
