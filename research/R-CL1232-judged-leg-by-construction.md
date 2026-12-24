# R-CL1232 — CL-1232: the weekly cost-sensitivity judged leg is censored by construction (F287, session A1, 2026-12-24)

**The row.** `05-build/open-items.md` CL-1232: *"The weekly cost-sensitivity run's JUDGED leg cannot resolve a zero
at any grid point by its own rule: `judged_point` needs RULE_OF_THREE / reference pass rate = 3 / 0.008 = 375 judged
cells to read a zero as RESOLVED, and the runner's fixed two-hour budget judges 7 to 17 per point"*, and *"Either
size the sample to the needed count at the points that matter (descending or registry-first order), or retire the
judged leg and keep the exact toll leg."*

**Simulation leg:** scripts/mc_cl1232_judged_leg.py (R24 literal; run 1 RED, research/data/R-CL1232/mc_gate_run1_RED.txt; replication GREEN on fixed seeds 1232, 20261224 and fresh 4242, research/data/R-CL1232/mc_gate_run2.txt).

## 1. Route (R4)

The claim: `adaptive_apex/research/cost_sensitivity.py` `judged_point`: *"needed = RULE_OF_THREE / float(reference_pass_rate)"* and *"status = RESOLVED if (final_pass > 0 or judged >= needed) else CENSORED"*; `scripts/cost_sensitivity_weekly.py`: *"per_point = int(budget_s * tp["judged_per_s"] / max(1, len(grid)))"*, *"for cost in grid:"* over the ascending ruled grid, and every call passes the same *"sample_seed"*.

1. **Own cached data** answered first and enlarged the claim. Read-only, the live tree's stores (research/data/R-CL1232/live_pooled_read.txt):
   - 36 dated runs (2026-09-19 to 2026-12-17) judged 29 to 137 cells in total per run, 0.0005 to 0.003 judged/s/worker.
   - Every run used `cells_per_point` 20 and seed 20260916. Across the ten points they judged 3,704 rows but only about 1,450 distinct cells, and one cell was re-judged up to 31 times. At 160 bps the runs judged 330 rows but only 112 distinct cells.
   - Over the same runs, 160 bps was judged in 21 runs and skipped (budget exhausted) in 15, including 7 of the last 9.
   - The reference rate is every class's: 57 / 7,220. **By class: equity 49 / 3,890, fx 7 / 1,102, crypto 1 / 2,228.** The leg re-judges crypto only (`counterfactual_cost_rejudge.candidate_cells`), and crypto's own rate is 4.49e-4, eighteen times below the reference.
2. **The function's own docstring:** *"CENSORED when no pass was seen AND the sample is smaller than the rule of three demands at the REFERENCE pass rate (the loop's own judged pass rate ...)"*. The loop's own rate for the class judged is what the docstring means. The weekly script feeds the all-class rate.
3. **Provenance and its scope:** `DEFAULT_BUDGET_S` is *"CHOSEN A PRIORI, UNRULED"*. The reference is *"derived"*, but its scope is every class, while the leg's scope is crypto. Under R4 clause (c), the declared censoring explains why each run lacks a value. It does not justify a design that guarantees the absence.
4. **Consumers:** `adaptive_apex/health/full_assurance.py` `_cost_sensitivity` prints `one_line` and grades only on the pool witness and the summary's age. No allocator or decision reads the judged leg (addendum 320, loose end 4). It is a measurement with no decision path.
5. **Store of what happened:** see step 1.
6. **Ledger:** addendum 320, loose end 3: *"raise the budget or the worker count by ruling if a resolved judged leg is wanted sooner (the rule of three needs ~608 judged a point today)"*. R-CL778 §15 measured the same leg: *"680 sampled reaches 373 judged only about 50% of the time"*.
Step 1 answered: the defect is real and larger than the row says.

## 2. Differential

- **G1 — budget too small (the row's reading).** Evidence for: about 10 judged per point. Evidence against it as the whole story: even a larger budget, with these runs, re-judges the same cells (fixed seed), leaves 160 at the end of the queue (ascending order), and reads each run alone. A larger budget would still waste most of its spend.
- **G2 — the leg's design cannot accumulate or prioritise.** Evidence: 3,704 rows over about 1,450 distinct cells, the skip pattern at 160 bps, and each run's summary reading only that run.
- **G3 — the censoring reference is the wrong population.** Evidence: 57/7,220 all-class against 1/2,228 for crypto. If the leg were ever given enough budget to reach the all-class need of 375, it would read crypto zeros as RESOLVED with P(0 | n = 375, p = 4.49e-4) = 0.845.
What separates them: G2 and G3 hold whatever the budget is, and G1 is a spend question already routed (addendum 320, loose end 3). **The gap is G2 + G3. G1 is surfaced, not built.**

## 3. Gap (R3)

**Missing:** a judged leg that (a) reads a zero against the judged class's own pass rate, (b) spends each run on cells not yet judged, (c) judges the cost the loop actually pays before any other point, and (d) adds each run to what earlier runs judged.
**Today, in its absence:** about 16 worker-hours a week re-judge mostly the same ~10 crypto cells per point. Each run is read alone against an equity-dominated reference. The registry point is skipped in most recent runs. The nightly line says "censored at N point(s)" without saying the design guarantees it.
**What the mechanism does that the check does not require:** it pools every past run's distinct cells per point; it states per point how many more judged cells the rule of three needs and how many runs that is at the current pace; it names the releases a pooled count spans; and it puts the registry point's pooled state on the nightly line. None of this is needed to turn the plants green.

## 4. Classification (drill step 6)

This is an engineering build on a measurement no decision reads (route step 4). The changes are:
- **No money, venue order, universe or compliance change.**
- **No new number in a decision path.** The ruled grid is unchanged, the budget is unchanged, and the rule-of-three threshold is unchanged.
- **The reference keeps its definition** ("the loop's own judged pass rate"); it is now scoped to the class judged.
- **The order is a priori, stated.** The ruled grid is unchanged; only the order the budget spends it in moves.

**Not built, surfaced:** whether to raise the budget or retire the leg. Addendum 320, loose end 3 already routes a budget raise to a ruling. Retiring the leg would re-open addendum 293's item-10 text. Both go to Hussain as information, with section 6's numbers (R2: the route exists, so nothing is re-asked).

## 5. Pre-mortem — "this failed in a month: why?"

- **Pooling across releases hides a judge change.** A release that changes the judge makes old rows a different experiment. Section 7's sources say pooling across drift inflates error. Mitigation: each point names `pooled_releases`, so a reader sees the span. This is stated, not solved (LIMIT).
- **The crypto rate rests on 1 pass.** One more pass halves the need, and the need moves weekly. The basis string shows both counts.
- **Seed rotation draws overlapping samples.** Expected overlap is small (C2 0.98 to 1.03 of the without-replacement coverage), and the pool de-duplicates by cell.
- **Folders that are not run days get pooled.** `_RUN_DAY` admits only `YYYY-MM-DD`, and `2026-10-08-partial-rerun` and `rt33_full` are named in `ignored`. Pinned by the green twin.
- **The leg still never resolves.** That is the finding (section 6). It is surfaced, not hidden.

## 6. Own measurement (measured on this tree's code over the live tree's stores, read-only, 2026-12-24)

research/data/R-CL1232/live_pooled_read.txt: crypto rate 1 / 2,228 = 4.49e-4, **need 6,684 judged per point**. Pooled (distinct) to 2026-12-17:

| Point (bps) | Judged | Pass | Runs | Releases |
|---|---|---|---|---|
| 160 | 114 | 0 | 21 | 2 |
| 140 | 120 | 0 | 22 | 2 |
| 200 | 80 | 0 | 16 | 1 |
| 120 | 131 | 0 | 26 | 3 |
| 100 | 158 | 0 | 32 | 5 |
| 80 | 170 | 0 | 33 | 5 |
| 66 | 164 | 0 | 34 | 5 |
| 50 | 157 | 1 | 36 | 5 |
| 33 | 160 | 1 | 36 | 5 |
| 20 | 189 | 0 | 35 | 5 |

At the measured pace, 60 to 130 judged per run in total, the 160 point would resolve in roughly 70 weeks with the whole budget on it, and about 600 weeks with the budget spread over ten points. **Where a build does not move the verdict, that is the finding (R3):** the build makes the leg honest and non-redundant, but at today's budget it does not make it resolve. Whether that is worth paying for is the spend question addendum 320 routes to a ruling.

## 7. Research (graded; addendum 411's scale)

A research leg, run 2026-12-24, read full text only; anything it read at abstract level or could not fetch is marked NOT USED. The estate's own notes were checked first: R-CL588-1, R-CL467-1 and R-CL1298 carry Hanley & Lippman-Hand as NOT USED. R-CL14-TIER-FLOOR grades it A with no depth given, which is flagged here and not relied on.

| Grade | Source | Depth | Verbatim | Bears on |
|---|---|---|---|---|
| B | (preprint; sells nothing) Bofill Roig et al., "On the use of non-concurrent controls in platform trials: a scoping review", arXiv:2211.09547 | full text, main body | "when using the pooled approach, the type I error (T1E) might be strongly inflated if there are positive time trends"; "none of these approaches control the type 1 error in all the scenarios" | **Argues the other way:** pooling across periods is biased under drift. This is the pre-mortem's first item. |
| B | (preprint; sells nothing) Menssen et al., arXiv:2603.11730 | full text §§1-6 | "it is explicitly assumed that the historical and current controls originate from a *common* data generating process"; FWER "can inflate towards 100% if pooling approaches ... are applied and the amount of drift is large enough"; "frequentist pooling ... leads to the highest APP gains" | For and against: pooling buys power at the price of the common-process assumption. Hence `pooled_releases` is named. |
| B | (preprint; sells nothing stated) Agius-D'Arrigo et al., "SignalCount", arXiv:2611.30779 §4.5 | section | "Drawing without replacement makes an empty sample slightly less likely than (1-r)^n, so the bound errs on the safe side." | For disjoint draws: the binomial zero bound is conservative for a finite population. |
| B | (preprint; sells nothing) George 2024, arXiv:2405.06722 | full text | finite-population bounds are "slightly tighter" (Serfling) | The same direction, marginal. |
| D | own derivation | — | (1 - p)^n <= 0.05 gives n >= ln 20 / p, about 3 / p | The rule-of-three threshold the code already uses: exact arithmetic, no literature leaned on. |
| A | Hanley & Lippman-Hand 1983; Jovanovic & Levy 1997; Ibrahim et al. 2015; Viele et al. 2014; Aslam et al. 2007 | abstract only or not fetched | — | **NOT USED.** Full text is asked for in the W6. |

**Settled:** pooling trades bias for power and is safe only under a common data-generating process; disjoint draws make the zero bound conservative. **Not settled:** no source read addresses taking the reference from another population (all classes for one class). G3 rests on R4 clause (a), our own rule, and on the store.

## 8. Reconciliation (code, vault, research)

- **Code against vault.** The code reads every class's rate, and the vault row names 0.008. Addendum 320's text says "the loop's own judged pass rate" and does not say which class. The cause is an **unbuilt intent**: the leg was crypto-only from day one (loose end 2), and the reference was never scoped to it.
- **Code against research.** The fixed seed contradicts the leg's own premise of a weekly sample. The cause is an **assumption the build never checked**: one seed was taken as reproducibility, but it is repetition.
- **Vault against store.** The row says the leg resolved two points. Pooled, those are the same two passes (33 and 50 bps). The row says "skipped in 18 runs"; the measurement here counts 15 skips at 160 over 36 runs. The row's count included three zero-judged runs (2026-10-03 to 10-05). Both counts are stated; neither moves the gap.

## 9. Step 4 gate (pre-registered in the gate's docstring before run 1)

Run 1 was RED on its own plant P1 (research/data/R-CL1232/mc_gate_run1_RED.txt): a fixed seed did not fail C2. The a-priori 2% weekly churn re-shuffled the sorted candidate list, so a fixed seed rotated anyway, and the store denies that (live coverage 0.246).
The replication, decided after the RED and stated as such, sets the weekly churn from data to 1 cell. That is the bracket of the live 0.246 that favours HEAD; 0 cells gives 0.044. The bars were unchanged.
GREEN on 1232, 20261224 and fresh 4242:
- P1 C2 0.63 to 0.68 (live 0.246) < 0.90;
- P2 C3 0.5 < 1.0;
- P3 C1 0.79 to 0.81 > 0.10;
- SHIPPED: C1 0.0, C2 0.98 to 1.03, C3 1.0.

**Agreement:** the store (crypto 1/2,228 against all-class 57/7,220; 112 distinct of 330 rows at 160; 160 skipped in 15 of 36 runs), the gate (each plant fails its check and the shipped leg passes all three) and the sources (disjoint draws are conservative; pooling is safe only under a common process) agree on the four mechanisms. They DISAGREE on pooling: the sources warn of drift, and the build pools across releases. The disagreement is named on every point (`pooled_releases`), not resolved. And none of the three makes the leg resolve: 114 of 6,684 at 160 is the finding, sent to Hussain under addendum 320's existing route.

### Break test F287#1 (drill step 14, the seven items)

- **Reused holdout:** none. Nothing is fitted; the judge's dev/holdout split is the runner's and is untouched.
- **Hindsight labels:** the gate's churn was set after run 1's RED, from the store. This is stated in section 9, and the bars were unchanged.
- **Small N per cell:** the crypto reference is 1 pass. This is named in the basis string and in the pre-mortem. The need moves as passes land.
- **Uncounted trials:** two gate runs, both recorded. The weekly leg writes scratch pools only; the pool witness is unchanged.
- **Cost differences:** none. The budget, workers and grid are unchanged; only the order and the draws change.
- **A settled ruling it re-opens:** none. Addendum 293's grid stands, and addendum 320's budget stands with its ruling route. Retiring the leg is not done.
- **An existing module it duplicates:** none. `capability_inventory --check cost_sensitivity` lists the library, the runner and mc_cl778, and all three are reused (`judged_point`, the runner's seeded draw).

## 10. LEFTOVERS

- LIMIT: pooling spans releases. `pooled_releases` names them; it does not separate them.
- LIMIT: the leg resolves no crypto point at today's budget (6,684 need against 114 at 160). Raising the budget or retiring the leg is Hussain's, under addendum 320's route.
- LIMIT: `measured_throughput` still reads rt33_full (0.0036 judged/s/worker), while recent runs measure 0.0005 to 0.003, so `cells_per_point` 20 buys about 10 judged. Stated, not built here.

### Break test F287-SENSITIVITY-LEG-UNRESOLVABLE#1

*Dated addition, 2026-12-24 (session A1, appended after the build and the addendum; nothing above changed). The break test was registered in the lens record (`tools/breaktest_register.py prescribe`) after addendum 2054 landed. These are its seven lens items; section 9's seven pre-adoption items stand beside them.*

- attack the check's own claim :: the row's check is "the needed count". The plants go past it: `tests/test_cl1232_judged_leg.py::test_red_a_crypto_zero_is_censored_by_the_crypto_rate_not_the_all_class_rate` shows 400 judged reading CENSORED, where the all-class need is 330, so reaching the old need is not enough. `test_red_a_point_reads_the_pooled_count_with_a_twice_judged_cell_once` shows the pooled count does not double-count.
- include files I did not write :: the neighbours `tests/test_cl245_weekly_cadence.py`, `tests/test_pool_witness.py` and `tests/test_f66b_scratch_and_sites.py` at b5e60dc23: 65 passed, 1 deselected.
- vary the world size :: the gate at three seeds, 4,000 worlds each, pooled n drawn from 100 to 3,000 (`research/data/R-CL1232/mc_gate_run2.txt`), and the live read over all ten points and 36 runs (`research/data/R-CL1232/live_pooled_read.txt`).
- try the obvious fix and show it is wrong :: the obvious fix is the row's own, "size the sample to the needed count". At crypto's rate the need is 6,684 judged a point. At the measured 60 to 130 judged per run, that is about 70 weeks for one point (section 6). It is also wrong without the rate fix: at the all-class need of 375 it reads a crypto zero RESOLVED in 0.79 to 0.81 of worlds (gate P3, `research/data/R-CL1232/mc_gate_run2.txt`).
- run it where I did not write the tests :: the focused set over the seven paths, 100+ files mostly not mine: 1,500 collected, 1,496 passed, 2 PEER (`research/data/R-CL1232/focused_build.txt`). A peer's focused run (A10) found the T1c literal, fixed at edb8f4b32.
- reproduce on the unchanged code first :: the plants on f1192fc9: 7 failed, 1 passed (`research/data/R-CL1232/plants_on_head_f1192fc9.txt`). The fixed seed and the skip pattern were reproduced on the live store before any code (section 1).
- walk it on the AST, not on a string :: `ast.walk` over `scripts/cost_sensitivity_weekly.py` at b5e60dc23: the one `rj(...)` call (line 163) passes `cs.point_seed(sample_seed, run_on, cost)`; `summarise` (line 192) passes `pooled_by_cost`; `judging_order` orders the grid (line 136).
