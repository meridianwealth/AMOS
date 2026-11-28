# R-CL724 — retire the re-judge's class-dial seed and its DIAL_UNSEEDED refusal (F38 / CL-724)

Session A2, worktree wt-A2, 2026-11-16. Dispatched from batch B-3c (Hussain, 2026-11-16: "yes").
Built at base 6d096d6d. Research on record before this note: `research/R-CL135-rejudge-dial-race.md`
(the seed's own build), `research/R-CL719-regime-lag-door.md` (the ruling that retired the dial),
`research/R-CL715-class-dial-holdout.md` (the holdout read).

## Route

The claim, with its file and quote: **the weekly re-judge seeds a dial nothing reads, and refuses cells
for it.** The quotes:

- `scripts/counterfactual_cost_rejudge.py` at 6d096d6d, `_rejudge_in`: `dial_seed = _seed_class_dials(lb, out_dir, cells, run_on)`.
  `_one_cell`: `if not _sb.dial_seeded(cell[0], cell[2], _W.get("dials") or {}): return DIAL_UNSEEDED, ...`.
- `scripts/loop_background.py:2470-2473`, `judge_survivor`: *"the class dial is no longer measured or
  read here (CL-715: it read the holdout). ~~`dial = class_dial(cls ..., series, run_on, pool_ids)`~~
  struck; `class_dial` stays defined, retired, for the record it wrote."*

R4, in order:

1. Own cached data: the newest weekly re-judge record is `artifacts/counterfactual/2026-11-10/`. It
   predates CL-135 (13 Nov), and its summaries carry no `dials` record and no `dial_unseeded` tally.
   So the seed has never run in a weekly run.
2. The failing thing's own docstring: `_seed_class_dials` says it exists so that *"scheduling [no longer]
   chose the instrument the regime_lag door read"*. Its purpose is a READ by the judge.
3. Provenance and its scope: CL-135 (addendum 1214) was built while the judge read the dial.
4. **Who consumes the value: nobody.** The answering step. `judge_survivor` does not call `class_dial`
   (CL-719's plant `test_plant_the_judge_no_longer_measures_or_reads_the_class_dial`), and no function it
   reaches reads `DIALS` (walked transitively in the new guard test). The only readers of the seeded
   store were the seed's own worker check and the refusal.

Answered at step 4. The claim survives: the seed is wired to a consumer that was removed.

## Differential

- **G1: the seed is dead code that also reads the holdout and can refuse cells (the row's reading).**
  Separated by step 4: no consumer.
- **G2: the judge still reads the dial through another path, so the seed is still needed.** Evidence
  against: a transitive AST walk of every `loop_background` function reachable from `judge_survivor`
  reaches neither `class_dial` nor `_class_dial_measure`, and none names `DIALS`. That walk is now a test.
  If G2 were true, removing the seed would bring back the CL-135 race.
- **G3: the seed is harmless; only the refusal matters.** Separated by its cost: each run loads one series
  per class over the whole series (the CL-715 read) inside the write fence. It measures a statistic that
  is written to a scratch store and to the summary, and read by nothing. Keeping it keeps an apparatus that
  reads the holdout and has no reader. The row names that as part of the gap.

G1 stands. G2 is refuted by the walk. G3 is part of G1.

## Gap

**What is missing:** the re-judge's retirement of the dial apparatus that CL-719 retired from the judge.
**What the system does today in its absence:** before every weekly pool, the parent loads the first usable
instrument of each class over its whole series. It measures the loop's dial statistic, writes a store,
and records it in the summary. Every worker then checks the store, and any cell of a class that could not be
seeded is withheld as `dial_unseeded`, a verdict withheld for an input the judge does not take. On today's
crypto-only population nothing has been withheld (5 keys seeded, 0 unseeded, R-CL135 own measurement),
so the refusal is latent. A new instrument class in the population would make it fire.

## Classification

Not in the delegation interval. It touches no money, no venue order, no universe and no compliance, it amends
nothing in §51 or §46.3, and it rewrites nothing append-only (`artifacts/mc_cl135_dial_seed.json` stays).
It sends nothing externally and adds no new number to a decision path. The re-judge is a research harness.
Removing a refusal widens the judged set only by cells that the judge itself would accept. The ruling it
carries out is settled: CL-719 option (A), ledger 37c72257, *"Retire the class dial"*. Engineering.

## Pre-mortem

Assume that in a month this proves wrong. Why?

1. **The judge reads the dial again** (someone restores `class_dial` in `judge_survivor`, or a helper starts
   measuring it). The race returns with no seed. Mitigation: `test_guard_the_judge_reaches_no_class_dial_through_any_loop_function`
   walks the reach, so that change fails a test before it lands.
2. **A reader of the weekly summary expected `summary["dials"]` or the `dial_unseeded` tally key.**
   Checked: a grep of the `.py` files across `adaptive_apex`, `scripts`, `tools` and `tests` finds no reader
   outside the retired code and its tests. The cost-sensitivity readers take `judged` and `final_pass`
   only.
3. **The retired gate is still cited** (the ledger's addendum 1214, the R-24 ratchet). The ledger is history
   and keeps citing what was true then. The newest R-24 ratchet record (`artifacts/r24_ratchet/2026-10-19-01.json`)
   predates CL-135 and does not list the gate, so the ratchet does not move (`tests/test_r24_two_way.py`
   5/5 after).
4. **A gate census misses the deletion.** Checked: `test_cl303_census_keys`, `test_cl390_census_key` and
   `test_cl699_hermetic_aux` were run. The one red (`mc_cl04_regime_sizing`, A5's) predates this build and is
   not on this surface. A second red in the same test, `mc_cl721_replay_gate`, was this session's own
   (F01), and is fixed here (see Tests).

## Research (graded)

| Source | Grade | What it says | Used for |
|---|---|---|---|
| Romano, Scanniello, Sartiani, Risi, "A Multi-Study Investigation into Dead Code", IEEE TSE 46(1), 2020 | A (peer-reviewed; a family of experiments, replicated within the study) | Dead code harms comprehensibility and maintenance. Developers spend effort on code nothing executes for a purpose, and it is rarely removed. | The seed is reachable but purposeless: it executes, and its output is read by nothing. That is worse than unreachable code, because it also costs a holdout read and can refuse cells. |
| Haas, Niedermayr, Roehm, Apel, "Is Static Analysis Able to Identify Unnecessary Source Code?", ACM TOSEM 29(1), 2020 | A (peer-reviewed) | Static reachability finds candidate unnecessary code, but it needs a human check of its purpose, because "reachable" is not "needed". | The route: static reach (the AST walk) plus the purpose (the docstring at step 2) together, not either alone. |
| Fowler, *Refactoring* (2nd ed., 2018), "Remove Dead Code" | B (practitioner, self-published in the trade sense; he sells the book and consulting) | Delete it, because version control is the record. | Shapes the choice to delete rather than keep "for the record". The text stays at 6d096d6d, and R-CL135 describes it. |
| **Arguing the other way:** Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975, *fail-safe defaults* | A (peer-reviewed, foundational) | When in doubt, deny. A refusal is the safe default. | The refusal was fail-closed. It survives only while there is doubt about whether the judge takes the dial. The guard test turns that doubt into a checked fact, and a refusal for a fact known false is not fail-safe, only wrong. |
| **Arguing the other way (own record):** CL-719's own precedent: *"`class_dial` stays defined, retired, for the record it wrote"* | D (our own ruling text) | Keep retired code defined. | It is distinguished, not overturned. `class_dial` wrote a LIVE store (`bg_regime_dials.json`) that the record still reads. The seed wrote only scratch stores, deleted with each run, so it has no live record to explain. |

**Decide on A:** remove it. Romano et al. and Haas et al. support removal once purpose and reach are both
checked. Saltzer & Schroeder's default holds only under doubt, and the guard removes the doubt.

## Reconciliation

- **Code** (what runs): the judge reads no dial, yet the re-judge seeds one and refuses cells for it.
- **Vault and ledger** (what was ruled): CL-719 (A) retired the class dial (ledger 37c72257). The CL-724 row
  names this exact residue. The vault agrees with the ruling, and the code lags it.
- **Research**: remove purposeless reachable code once purpose and reach are checked.
- **Why they disagree:** **an unbuilt intent.** The CL-719 build retired the dial in the judge and logged
  the harness side as its own row (CL-724) rather than widening the build. That gap is now closed.

## Own measurement

Measured on this tree against the estate's stores, read only:

- `artifacts/counterfactual/2026-11-10/rt20|rt33|rt50|rt66/summary.json`: 20 cells each, judged 13/12/12/12.
  No `dials` key and no `dial_unseeded` tally. **The seed has never run in a weekly run** (CL-135 landed
  2026-11-13).
- R-CL135's own measurement (2026-11-13, a copy of the live cache): the shipped seed seeded 5 keys and left
  0 unseeded on today's 5,231-cell population. So the refusal has withheld nothing to date, and retiring it
  changes no verdict on today's population (derived from data: that population).
- On the plants, the HEAD parent loads `AAA` at `1d` and at `1h` before any worker exists, for two cells
  of other instruments. After the build it loads nothing.

## Simulation

**No Monte Carlo is owed.** No figure, threshold or decision policy moves. The judge's verdict
function is untouched. The only behaviour change is that a cell the refusal would have withheld now reaches
the judge, and the judge decides it exactly as it decides any other cell. A simulation of the judge would
be CL-719's, already run. The scenario-coverage check is the plant set below. The race scenario that
R-CL135's simulation covered is kept by the guard test, which fails if the judge ever reads the dial again.

## Break-test before adopting

- **Reused holdout:** the retirement REMOVES a holdout read (the whole-series measurement). It adds none.
- **Hindsight labels:** none read.
- **Small N per cell:** not applicable. No statistic is computed.
- **Uncounted trials:** the seed registered no trial. The loop's `_class_dial_measure` did, and it is
  untouched and unreached.
- **Cost differences:** none. Cost enters only through the judge, which is unchanged.
- **A settled ruling it re-opens:** none. It completes CL-719 (A). R-15 ("fix the leak on the harness side,
  the loop is not edited") holds: the loop is not edited.
- **An existing module it duplicates:** none. It deletes. `tools/capability_inventory.py --check "dial seed"`
  found no other module.

**Agreement:** the three legs agree. The code shows no consumer. The ruling (CL-719 A) retired the dial.
The research says to remove purposeless reachable code once reach and purpose are both checked. They
disagreed only in time: the harness lagged the ruling. The one tension, fail-safe defaults against
removal, resolves because the guard test converts "does the judge read it?" into a checked fact.

## What the mechanism does that the check does not require (R3)

The plants require that a cell is not refused and that the parent loads nothing. The build also retires the
eight sandbox helpers and the CL-135 gate, so no harness can seed a dial again. It also adds a
**transitive** reach guard over the judge. CL-719's plant pins only `judge_survivor`'s own body; the guard
covers any helper it calls. That guard is what makes the retirement safe rather than merely green.

## Tests

- New: `tests/test_cl724_rejudge_dial_retired.py`, 5 tests. Plants RED on 6d096d6d: `test_plant_a_cell_whose_class_was_never_seeded_is_judged_not_refused`
  (`DIAL NOT SEEDED`), `test_plant_the_weekly_run_loads_no_series_and_writes_no_dial_store` (`[('AAA', '1d'),
  ('AAA', '1h')] == []`), `test_plant_the_dial_apparatus_is_gone_by_name`. Twin GREEN on both:
  `test_twin_a_cell_whose_class_was_seeded_is_judged_the_same`. Guard GREEN on both:
  `test_guard_the_judge_reaches_no_class_dial_through_any_loop_function`.
- Retired by identity (11 tests, the whole of `tests/test_cl135_dial_seed.py`), each pinned the retired
  apparatus: `test_plant_the_dial_a_cell_is_judged_against_does_not_depend_on_which_cell_runs_first`,
  `test_plant_the_dial_does_not_depend_on_which_cells_a_cost_point_judges`,
  `test_plant_the_summary_names_the_instrument_each_dial_was_measured_on`,
  `test_plant_a_worker_without_the_seed_judges_no_cell_that_needs_a_dial`,
  `test_plant_a_class_with_no_usable_series_is_left_unseeded_not_guessed`,
  `test_twin_one_instrument_per_class_judges_the_same_dial_in_either_order`,
  `test_the_class_key_is_the_loops_own_two_lines`,
  `test_the_loop_reads_a_kept_dial_without_writing_and_reads_session_from_the_file`,
  `test_the_seed_measures_with_the_loops_own_function`,
  `test_install_writes_a_per_worker_store_once_and_never_the_live_one`,
  `test_the_gate_declares_r24_and_its_record_is_green_with_every_plant_red`.
- Changed: `tests/test_counterfactual_fence.py` `worker` (no `dials` key);
  `tests/test_cl699_hermetic_aux.py` `PRICE_ONLY` gains `mc_cl721_replay_gate` (F01's own gate. It draws
  only `ts_momentum` and `stretch_reversion`, and was left out of the census when it landed at b5fd4a1d).
- Focused before (the files reaching the re-judge or the sandbox, plus CL-719's): 183 collected, 181 passed,
  2 deselected. After: 177 collected, 175 passed, 2 deselected (-11 retired, +5 new).
- Focused per the CL-706 line, over the changed paths: 135 collected, 135 passed.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Romano, Scanniello, Sartiani, Risi, "A Multi-Study Investigation into Dead Code", IEEE TSE 46(1), 2020 (line 91) |
| A | Haas, Niedermayr, Roehm, Apel, "Is Static Analysis Able to Identify Unnecessary Source Code?", ACM TOSEM 29(1), 2020 (line 92) |
| B | Fowler, *Refactoring* (2nd ed., 2018), "Remove Dead Code" (line 93) |
| A | **Arguing the other way:** Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975, *fail-safe defaults* (line 94) |
