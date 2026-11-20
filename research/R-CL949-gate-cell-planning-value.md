# R-CL949-1 — on what basis does the data gate read a regime cell CAN-TEST? (CL-949, F258-DATA-GATE-CAN-TEST-CONSTANT), four steps

Session A14, worktree wt-A14, 2026-11-20 (`date -u`). Cluster F258-DATA-GATE-CAN-TEST-CONSTANT, row CL-949 (logged by A14 from R-CL895-1 F2, split from R-CL895-1, which asked the unit only), handed by amos-assistant for the FOUR STEPS, then the ask R-CL949-1. The row reads *"needs_ruling YES - the basis of the per-cell planning value (the cross-family minimum, a per-family reading, or the cell's family when known); four steps owed before it is asked"*.

**Nothing is changed by this note.** `scripts/loop_background.py`, `adaptive_apex/research/data_gate.py` and `adaptive_apex/research/creation_feedback.py` stay as they are until Hussain rules. Research needs no hand on the code, so no claim is taken.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

The row's claim, with its file and quote: `scripts/loop_background.py` `prepare_instrument` hands `data_gate.evaluate` *"`family_trips_per_bar=GATE_TRIPS_PER_BAR`"*, which is *"`_completed_trips_prior(min(TURNOVER.values()))`"* (0.0012 completed round trips per bar since F254), so a daily cell needs 25,000 bars to read testable, and on R-CL895-1's step-1 reconstruction 2,990 of 2,991 daily cells read CANNOT-TEST at the old 0.0024 and 2,991 of 2,991 at 0.0012.

The route, step by step:

1. **Our own cached data.** R-CL895-1 step 1 (`artifacts/cl895_1_gate_prior/step1_run1.json`) already measured the constancy; this note's own leg (1.1) measures what the families actually do per cell.
2. **The failing thing's own docstring.** `data_gate.evaluate`: *"The gate, for one instrument against one family's turnover."* The station was written to be asked per family. Its module docstring: *"the estimate is `bars x family a-priori turnover`, no rule is bound at this station, and the pilot verifies the actual count later."*
3. **The provenance and its scope.** Ledger addendum 99 §1.4, the measurement the prior descends from, says what the reading was FOR: *"Several families are structurally unreachable here, and the data gate will correctly mark them "cannot test" rather than test them thinly."* That is a per-FAMILY marking. The loop's own record text says why it collapsed to one figure: *"can_test is the conservative reading across families"* (`data_gate.turnover_basis`). **Two owners disagree (R4 (a)): the gate's docstring and its provenance ask per family; the caller hands one cross-family figure.** That contradiction is the finding, not a question of which owner is right.
4. **Who consumes the value.** Every reader at this tree's head:
   - `creation_feedback.data_gate_record` writes `untestable_cells` (labels) and `cells` (a count) onto `data/loop_state/bg_data_gate.json`;
   - `prospecting/handoff.gate_finding` prints the untestable cells only on a NOT-READY record (*"gate: not-ready (hard ...; untestable cells ...)"*);
   - `reporting/failure_learning.data_gate_line` counts untestable cells over not-ready records and says *"the budget goes elsewhere by construction (the gate refuses the cell)"*, which the gate does not do: `ready = not hard_failures`, and no cell reading enters `ready` or `data_gate.decide`;
   - `health/drill_real` reads `GATE_TRIPS_PER_BAR` for its drill;
   - `scripts/loop_kk_queue.py` and `scripts/loop_first_pass.py` DO call the gate per family (`completed_trips_prior(TURNOVER[family])`), but R-CL955 step 1 F5 found neither has run since 2026-08-28.
   So the standing loop's cell reading reaches a person only as text, and one of its two text readers states a consequence that does not happen.
5. **The store of what happened.** The loop does not test regime cells at all: a hunt cell is (instrument, family, interval), `dated = [(d, r) ... if d in labels]` pools every labelled bar, and the regime label JOINS a trial only as a description of its window (`trial_registry.join_regime_label`; the loop's own comment at the join, *"Never an input to the screen itself (v21)"*). The trades a cell needs are checked where they are measured: `loop_background` refuses a cell with *"no completed round trip in the development span"* and *"infeasible window ex ante"* from the family's OWN development positions (F198). R-CL895-1 F3 stands: no verdict reads a data-gate cell.
6. **The ledger.** CL-39 (vault register, FOLDED 2026-10-12 as `CR-DATA-GATE`) recorded the same reading on 4,447 records, *"the estimate uses the most demanding family turnover (0.0024, `log_corridor`) so it is maximally pessimistic by stated design"*, and its rulings (ledger addendum 665) made station 1 gate through `config/data_gate_checks.yaml` without touching the cell reading. **No disposition of the cell's planning value exists** (R2 checked: CL-39's sub-rulings 1 to 7 and its data-requirement key say nothing of it). But addendum 665's data-requirement key is RULED and constrains the answer: *"Data requirements are set PER CELL from: the fields read; the instrument's measured noise share at that bar size; how fast the edge acts ... and whether we can execute that fast"*, put to Hussain as *"data requirements shouldn't be set by shape; they should be set per strategy"*, *"yes"*. A cross-family constant is the opposite of "per strategy".

The route stopped at step 3 with a contradiction (R4 (a)); steps 4 to 6 measured how much it matters.

### 1.1 What the measurement found before any option is weighed

**Method.** `research/measure_cl949_cell_planning_value.py`, read-only. Record `artifacts/cl949_cell_planning/step1_run1.json`, measured 2026-11-20 against the live cache `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`. For each of the 24 families in both `TURNOVER` and `run_specifications`, the GRID candidate is walked over the series (`pilot_test.rule_positions`), and each COMPLETED round trip (`pilot_test.round_trips`'s definition) is credited to the regime label of the bar it opened on (the loop's `filtered_labels`). A cell is TRULY testable for a family when its credited trips reach 30 (`MIN_TRADES`). Each option's reading (`bars x prior >= 30`) is scored against that truth for every (instrument, family, cell). Three legs:

- **daily basket:** F198's ten instruments, 30 cells, 720 (instrument, family, cell) rows;
- **daily sample:** 30 of the store's 992 other daily records, seeded (seed 20261120, size 30, both chosen a priori in the script), 90 cells, 2,160 rows;
- **hourly basket:** F198's ten instruments' 1h files, 30 cells, 720 rows.

Bars per cell: daily basket 249 to 6,844 (median 1,398), daily sample 11 to 7,034 (median 797), hourly 1,539 to 56,745 (median 7,918). No family raised an error on any series.

**Declared limits.** The GRID candidate stands for the family, where the loop runs the cell's convention candidate. A trip is credited whole to the cell it opened in. Truth is hindsight by design: it scores the options and is never offered as one.

**F1. The families disagree about almost every cell, so no single figure can carry the reading.** In truth, the families split, some testable and some not, in 30 of 30 basket cells, 84 of 90 sampled daily cells and 30 of 30 hourly cells. No cell anywhere is testable for every family. Six sampled cells (of 11 to ~150 bars) are testable for none. Any planning value that is the same for every family gives one answer per cell, and the true answer per cell is "for some families".

**F2. The shipped cross-family minimum (SQ, 0.0012) misses every testable cell on daily bars.** It reads CANNOT-TEST on every daily row (25,000 bars needed, more than any cell holds). It is never wrong in the direction of calling a cell testable that is not. But it misses 320 of 320 truly testable rows on the basket and 636 of 636 in the sample. Its accuracy (0.56 and 0.71) is exactly the share of rows that were untestable anyway.

**F3. At 1h, the shipped figure is not even conservative.** At 1h, SQ reads testable on 96 rows, and 18 of them (5.9% of the truly untestable rows) are cells the family cannot test. That is R-CL895-1 E1 seen per cell: the daily-measured minimum is not the minimum at 1h, which `data_gate.turnover_basis` already writes on every 1h record.

**F4. Each family's own prior (PF) reads the daily cells right about nine times in ten.** Accuracy is 0.865 on the basket and 0.892 in the sample. False-testable is 60 of 400 (15%) and 125 of 1,524 (8.2%) of the truly untestable rows. Missed is 37 of 320 (11.6%) and 109 of 636 (17.1%) of the truly testable rows. Its errors run both ways, as the sources' planning-value errors do (step 2).

**F5. PF on hourly bars is wrong in the dangerous direction.** It reads testable on 553 of 720 rows (76.8%), and 177 of the 306 truly untestable rows (57.8%) are among them. `TURNOVER` is measured on daily bars, so at 1h it carries a daily rate into a bar that is 1/7 to 1/24 of a day.

**F6. The two other single figures are worse than PF on every leg.** ANY (the cross-family maximum, 0.3232, 93 bars) reads nearly every cell testable: daily false-testable 100% and 90.7%, accuracy 0.44 and 0.36. MED (the median family, 0.0183, 1,637 bars) misses 46% to 48% of the truly testable daily rows, and at 1h its false-testable share is 90.5%.

**F7. Who reads the figure today (route step 4, repeated as a finding).** No verdict, no `ready` and no refusal reads a cell. The two text readers print the cells only on not-ready records. `failure_learning.data_gate_line` says the gate *"refuses the cell"*, which it does not. So any option changes what a record SAYS and what one health line claims, not what the loop does.

| leg | option | accuracy | false-testable / truly untestable | missed / truly testable | reads testable |
|---|---|---|---|---|---|
| daily basket | SQ | 0.556 | 0 / 400 | 320 / 320 | 0.0% |
| daily basket | PF | 0.865 | 60 / 400 | 37 / 320 | 47.6% |
| daily basket | ANY | 0.444 | 400 / 400 | 0 / 320 | 100% |
| daily basket | MED | 0.700 | 68 / 400 | 148 / 320 | 33.3% |
| daily sample | SQ | 0.706 | 0 / 1,524 | 636 / 636 | 0.0% |
| daily sample | PF | 0.892 | 125 / 1,524 | 109 / 636 | 30.2% |
| daily sample | ANY | 0.359 | 1,382 / 1,524 | 2 / 636 | 93.3% |
| daily sample | MED | 0.780 | 172 / 1,524 | 304 / 636 | 23.3% |
| hourly basket | SQ | 0.508 | 18 / 306 | 336 / 414 | 13.3% |
| hourly basket | PF | 0.701 | 177 / 306 | 38 / 414 | 76.8% |
| hourly basket | ANY | 0.575 | 306 / 306 | 0 / 414 | 100% |
| hourly basket | MED | 0.589 | 277 / 306 | 19 / 414 | 93.3% |

### 1.2 The options, each broken alone

| | The per-cell planning value |
|---|---|
| SQ | the cross-family minimum, one figure for every family (shipped; F254 made it completed trips) |
| PF | per family: each family's own completed-trip prior, one reading per (cell, family); the record carries the cells each family can test |
| WK | the cell's family when known: no per-cell reading at the gate; the reading is asked where a family meets a cell |
| ANY | the cross-family maximum: a cell is testable if any family's prior clears it |
| MED | one central figure, the median family's prior |
| NONE | no planning reading: the record carries bars per cell only, and says the trade count is the pilot's |

**SQ.**
1. Constant on daily bars (F2): every daily cell reads cannot-test, so the reading answers nothing. It misses every testable cell.
2. Not conservative at 1h (F3), which the record already admits.
3. Its stated basis, *"the conservative reading across families"*, contradicts the gate's own docstring (*"against one family's turnover"*) and addendum 99's per-family intent (route step 3, R4 (a)).
4. It is at odds with addendum 665's ruled data-requirement key, *"set PER CELL ... per strategy"*.
5. **What survives:** it is never false-testable on daily bars, and it is a single number already on the record.

**PF.**
1. On daily bars it reads 0.87 and 0.89 right (F4). That is the only option that both varies across cells and tracks truth.
2. On hourly bars it is false-testable on 58% of the untestable rows (F5), so alone it would put a wrong "testable" on most hourly records. `TURNOVER` has no per-bar-size figure; that table is CL-955's (F260) open question and is named as R-CL895-1's open limit. **PF holds only where its table was measured.** At any other bar size the honest reading is "no figure at this bar size", or a table that does not exist.
3. It is a wider record: 24 families x 3 cells per instrument, against 3 labels today. The store holds 4,213 records.
4. It halves `TURNOVER` per family with `completed_trips_prior`. CL-965 (R-CL955 F4) found six entries are Phase-1 run starts, not flips, so PF would halve those six twice. **PF inherits CL-965** until the table's unit is true of every entry.
5. It is a NEW per-family figure in what the gate WRITES. No decision reads it today (F7), so this is the delegation interval only if a reader is later given the power to act on it.
6. **What survives:** it is the reading the gate was written to give, and addendum 665 asks for it.

**WK, the cell's family when known.**
1. Where a family meets a cell in the standing loop, the loop already measures that family's own development trips and refuses *"no completed round trip in the development span"* and *"infeasible window ex ante"* (F198; route step 5). A gate reading at that point would **duplicate an existing check** with a worse figure (an a-priori table against the family's own positions).
2. The gate runs once per instrument, before any family is chosen (`prepare_instrument`), so "when known" is never true there. Moving the call into the family loop changes where the station sits, which is R-CL-22's wording (*"no rule is bound at this station"*) read the other way.
3. `loop_kk_queue` and `loop_first_pass` already do WK (one `evaluate` per family), and neither has run since 2026-08-28 (R-CL955 F5).
4. **What survives:** the question it answers is already answered, better, one station later.

**ANY.**
1. It reads 93% to 100% of cells testable (F6). That is a constant the other way, and false-testable on 90% to 100% of untestable rows.
2. The question it would honestly answer is "is this cell testable by SOME family", a fair budget question. But it answers it from the most permissive family's prior: `martingale_dca`, a family filed for review (addendum 665's shape ruling) whose turnover dominates the maximum.

**MED.**
1. It still gives one answer per cell where the truth splits (F1).
2. On daily bars it misses half the testable rows. At 1h it is false-testable on 90%.
3. A median over families has no meaning a reader can act on: it is no family's figure.

**NONE.**
1. It removes a reading that is wrong today (F2, F3) and says nothing false. The pilot already measures every cell's own trips (F198, F240).
2. It drops the one place an a-priori screen could keep budget off a cell no family can test. In the sample that is 6 cells of 90, all under ~150 bars, which `MIN_HISTORY_BARS` (504) and the loop's own refusals reach anyway.
3. It re-opens nothing ruled. R-CL-22's wording is "the data gate ESTIMATES trades as bars x family turnover", so removing the estimate is a change to a ruled wording and would need its own ruling.
4. **What survives:** it is the only option with no figure that can be wrong.

### 1.3 What step 1 leaves for steps 2 and 3

- The gap is real, and it is the one the row names. The shipped figure makes the reading constant on daily bars (F2). A cross-family figure of any size cannot represent cells whose families disagree (F1), and they disagree in 144 of 150 cells measured.
- PF is the measured best on daily bars, but it is wrong at 1h (F5) and inherits CL-965. So PF alone is not a whole answer: it needs a per-bar-size scope, a refusal where no figure exists, or CL-955's table.
- WK duplicates the loop's own per-family refusals (F198). NONE removes the reading.
- A text defect stands whatever is ruled: `failure_learning.data_gate_line` says the gate refuses the cell, and it does not (F7). That is a candidate door row, offered not logged.
- Step 2 owes sources on: per-group against pooled or worst-case planning values; how conservative a planning value should be; and event-driven designs, where the event count is fixed and each group's rate sets its duration.

**Four-step: step 2 of 4**

## 2. Step 2: sources, graded, on the planning value a per-group feasibility reading should use

A research leg read the sources below on 2026-11-20. Grades are on addendum 411's scale. "A-" means peer-reviewed but one study, so short of "replicated". A quote marked NOT VERIFIED was not read verbatim by the leg, and **no verdict below stands on such a quote**. Clinical sources are the only primary literature on planning values. None tests a feasibility screen over trading-rule families, so every row carries its scope.

| # | Source | Read | Grade | Verbatim | Scope |
|---|---|---|---|---|---|
| S1 | Whitehead, Julious, Cooper & Campbell 2016, *Stat Methods Med Res* 25(3) | full text to char 100,000 of 127,185 | A- | *"The UCL approach uses an 100X% UCL for the estimated value of the variance from the pilot trial to plan the main trial."*; *"the inflation factors for the UCL approach when X is 80 or 95% are much higher"*; *"Conversely, if the sample size is too large, resources may be wasted"* | a variance in a two-arm continuous RCT, one population; no multi-group planning |
| S2 | Sim & Lewis 2012, *J Clin Epidemiol* 65(3):301-308 | abstract | A- | *"an "efficient" pilot size can be determined to minimize the combined size of the pilot and main RCT."* | one pilot SD |
| S3 | Brinton, Ringham & Glueck 2015, *Trials* 16:458 | full text | A- | *"The sample size for the trial proposed by Lingen et al. depended on the prevalence of disease in the population."*; *"if the prevalence of lesions was 0.2 %"* ... *"116,100 participants, a 47-fold increase."*; *"One critical step for designing an internal pilot study is choosing Nmin and Nmax."* | one population, prevalence uncertain |
| S4 | ICH E9 (1998), 63 FR 49583, §3.5 | Federal Register HTML to char 100,000 of 141,576 | A (multi-agency guidance) | *"assumptions should normally be based on published data or on the results of earlier trials."*; *"the sensitivity of the sample size estimate to a variety of deviations from these assumptions"* (fragment) | confirmatory trials; silent on pooling across groups |
| S5 | Friede, Häring & Schmidli 2019, *Pharm Stat* 18(1):54-64 | full text to char 100,000 | A- | *"event numbers are commonly monitored in event driven trials with time-to-event endpoint."*; *"the trials tend to stop earlier with higher relapse rates."* | recurrent-event RCTs, pooled over arms of one population |
| S6 | Schoenfeld 1983, *Biometrics* 39:499-503 | SECONDARY (CBU statistics wiki); the paper was not read | carrier C; the paper itself is not graded here | wiki: *"In particular from Schoenfeld (1983) the total number of events, d, required is"* d = (z + z_b)^2 / [p(1-p)(log hr)^2] | events-driven size; shapes only |
| S7 | Tavernier & Giraudeau 2015, *PLoS ONE* 10(7):e0132578 | full text | A- | *"a substantial number of trials are underpowered or overpowered because of imprecise knowledge of nuisance parameters."*; *"the planned sample size was 25% greater than would be necessary."* | published RCTs |
| S8 | Charles, Giraudeau, Dechartres, Baron & Ravaud 2009, *BMJ* 338:b1732 | full text | A- | *"Assumed values were fixed at a higher or lower level than corresponding data in the results sections"*; *"we could not directly assess whether assumptions had been manipulated to obtain feasible sample sizes."* | two-arm RCTs, five journals, 2005-06 |
| S9 | **Argues the other way.** Vickers 2003, *J Clin Epidemiol* 56(8):717-720 | abstract | A- (direction disputed by S8) | *"Sample SD was greater than predicted SD for 80% of endpoints."*; *"About one quarter of trials required five times as many patients as specified in the sample size calculation."* | continuous endpoints, SD only |
| S10 | Cunanan et al. 2017, *Stat Med* 36(10):1568-1579 | abstract; full text refused | A- | NOT USED. The per-basket quote came from a search snippet (NOT VERIFIED); only the abstract's paraphrase was read: pooling across baskets follows an interim test of homogeneity | phase II oncology baskets |
| S11 | Schmitt & Baumann 2024, arXiv:2409.10318 | full text, preprint | E at most | *"If all groups are heterogeneous, separate analysis is appropriate; if they are homogeneous, pooling is the optimal strategy."* | analysis-stage pooling, not planning |

NOT USED, not read: Browne 1995, Kieser & Wassmer 1996, Julious 2005, Freedman 1982, Kirby, Gebski & Keech 2002. Also NOT USED: S1's inflation factors (1.400 at 80%, 1.917 at 95%), which the leg read only in a search summary, and ICH E9 §4.4, which came back as a paraphrase.

**A scope correction to an earlier note of this session's.** R-CL895-1 section 2's row S9 quotes Brinton 2015, *"for prospective cancer screening trials, being conservative is reasonable"*, beside the word "conservative". The leg read the full text. The sentence follows *"the method may be overly conservative, and result in a Type I error rate lower than nominal"*, so the conservatism it calls reasonable is the **Type I error rate**, not a planning value. R-CL895-1 did not decide on it. But CL-949's own register row cites *"Whitehead et al. 2016, Brinton et al. 2015"* for conservatism in the planning value, and Brinton supports the other reading: S3 above, a 47-fold oversizing from planning on the low end, answered by an internal pilot rather than the worst case. **Whitehead (S1) stands for that row; Brinton does not.** The vault cell is corrected by dated note when the ask is recorded, not here.

### 2.1 What the sources settle, and what they leave open

**(a) Per group against one pooled or worst-case value. Settled, on A-grade sources only by convergence; no single A source states it as a rule for a feasibility screen.**
- Planning values are taken from the population being planned: *"based on published data or on the results of earlier trials"* (S4, grade A); *"depended on the prevalence of disease in the population"* (S3).
- Pooling across groups is conditioned on their being alike (S10's abstract; S11, E). Step 1 F1 measured that our groups are not alike: the families split on 144 of 150 cells.
- No source read uses one group's extreme rate as every group's planning value, and the leg's searches for one found none. That is an absence over the searches named, not proof that none exists.
- **Bears on:** PF over SQ, ANY and MED.

**(b) How conservative. Settled in shape, open in degree.**
- Conservatism in the sources is a confidence level on a pilot estimate of the SAME group's parameter (S1, S2), traded against total size. Over-sizing is a named cost (S1, S3, S7).
- The remedy for an uncertain planning value is re-estimation inside the study (S3's internal pilot, S7, S4's sensitivity range), not a more extreme value.
- S9 argues for conservatism because planning values ran optimistic in 80% of endpoints. S8 found the errors two-sided, at *"roughly even proportions"*.
- None states where conservatism stops being useful, beyond minimising total size (S1, S2) and a cap (S3's Nmax).
- **Bears on:** SQ's stated basis. Conservatism pushed to a value that reads every daily cell cannot-test is conservatism with no cost counted. Within PF, a family's prior could itself be read conservatively, say a lower bound of its own rate; that would be a new number, and step 3 must say whether it is in scope.

**(c) Event-driven designs. Settled in shape (S5 full text; S6 second-hand).**
- The required EVENT count is fixed, here the 30 completed trips. Each group's rate sets how long it needs (S5: *"the trials tend to stop earlier with higher relapse rates"*), not whether it can be planned at all.
- **Bears on:** a reading that states, per family, the bars needed (30 / the family's prior) against the cell's bars, rather than a yes/no from one figure.
- And on the 1h problem (F5): a rate measured on daily bars is not *"the results of earlier trials"* for an hourly design (S4).

### 2.2 Options the sources add, each broken on step 1's record before step 3

Neither added option needs a new measurement. Each is a reading of quantities step 1 already scored, so its break cites step 1's numbers.

**PF-S, PF scoped to where its table was measured (S4).** On daily bars, the reading is PF's. At any other bar size, the record says "no a-priori figure at this bar size" and marks no cell either way.
1. Daily accuracy is PF's: 0.865 and 0.892, with false-testable at 15% and 8.2% (F4).
2. At 1h it gives no answer on 720 of 720 rows. That removes PF's 177 false-testable rows (F5) and SQ's 18 (F3), and it also drops PF's 376 correct "testable" rows.
3. It still inherits CL-965 for six families (PF, point 4).
4. It writes nothing that is false at any bar size. The 1h answer waits on a per-bar-size table, which is CL-955's question or a successor's.

**PF-D, PF stated as a duration (S5, S6).** Per family, the record carries the bars needed (30 / prior) beside each cell's bars. The yes/no is derived from that and no longer stored as the primary field.
1. Every can-test it implies is PF's, so its error rates are F4's and F5's. This changes the presentation, not the accuracy.
2. A reader sees how far short a cell is: the 47-fold reading of S3, in our units. A bare boolean hides that.
3. The record is larger again (24 numbers per instrument, plus 3 cell counts).

**Not added:** a conservative lower bound on each family's prior (from (b)). It is a new number per family. Its basis would be the spread of each family's rate across instruments, which step 1 did not measure. It is left as a named possibility, not an option weighed here.

**Four-step: step 3 of 4** (step 2 committed 5dbd1e97)

## 3. Step 3: the options refined, and the recommendation

**No option is added here.** Every option weighed below was broken on our stores in step 1, or on step 1's record in section 2.2.

### 3.1 The options after steps 1 and 2

| | Daily (F2, F4, F6) | 1h (F3, F5, F6) | Sources (section 2) | Breaks that stand | New number? |
|---|---|---|---|---|---|
| SQ | constant cannot-test; misses 100% of testable rows | false-testable 18 / 306 | (a) no source plans every group on one group's extreme; (b) conservatism with no cost counted | constant; contradicts the gate's docstring and addendum 665's key | no |
| PF | 0.865 / 0.892 accuracy | false-testable 177 / 306 | (a) per group, as S4 and S3 do | wrong at 1h; inherits CL-965 | no new table: each family's existing prior, by the existing conversion |
| PF-S | as PF | no can-test reading (0 false, 0 right) | (a), and (c) S4: a figure measured on daily bars is not evidence for an hourly design | inherits CL-965; 1h gets no answer | as PF |
| PF-D | as PF | as PF | (c) event-driven: the count is fixed, the rate sets the duration | as PF | as PF |
| WK | not read at the gate | not read at the gate | (b) re-estimation inside the study: that is what the loop's F198 refusals already do | duplicates the F198 refusals; moves the station | no |
| ANY | false-testable 100% / 90.7% | false-testable 306 / 306 | none | constant the other way | no |
| MED | misses 46% to 48% | false-testable 90.5% | none: it is no group's figure | no meaning a reader can act on | no |
| NONE | no reading | no reading | none against; R-CL-22's wording is "estimates" | removes the one a-priori screen; changes a ruled wording | no |

### 3.2 Recommendation: PF-S, written in PF-D's form, with four parts that make it honest

**Recommended: PF-S in PF-D's form.** Three things change in what the gate writes:
- **Per family.** The gate's per-cell reading is made per family: each family's own completed-trip prior, `completed_trips_prior(TURNOVER[family])`, the conversion `loop_kk_queue` and `loop_first_pass` already use.
- **As bars needed.** The record carries, per family, the bars that family needs (30 / its prior), next to each cell's bars, and the families each cell can test.
- **On daily bars only.** Only on daily bars does it say CAN-TEST or CANNOT-TEST. At any other bar size the per-family estimate is still written, as R-CL-22's *"bars x family a-priori turnover"* requires, but marked *"measured on daily bars: not a can-test reading at this bar size"*, and no cell is marked either way.

Four reasons:

1. It is the reading the gate was written to give (route step 3: *"against one family's turnover"*; addendum 99: the gate *"will correctly mark them"*, the families), and the one addendum 665's ruled key asks for (*"per strategy"*). It **implements a ruling's intent rather than re-opening one.**
2. It is the measured best on daily bars, the only bar size its table was measured on: 0.865 and 0.892 accuracy, against 0.556 and 0.706 for the shipped figure, which marks every daily cell the same way (F2, F4).
3. It stops writing a wrong answer at 1h. PF's 177 false-testable hourly rows and SQ's 18 become no reading (F3, F5). That follows S4's rule that a planning value comes from evidence about the design being planned.
4. It adds no table and no measured figure. It reads the existing `TURNOVER` per family through the existing conversion, where the loop today reads only its minimum.

**Four parts the build owes, or PF-S is not honest:**

1. **The six run-start entries (CL-965).** Six `TURNOVER` entries are Phase-1 run starts, not flips (R-CL955 F2): `breakout`, `ma_cross`, `rsi_reversion`, `seasonality`, `stretch_reversion` and `ts_momentum`. `completed_trips_prior` halves them a second time. Until CL-965 or CL-955 makes the table's unit true of every entry, those six families get **no can-test reading**, with the reason *"turnover unit in dispute (CL-965)"*. The build must not quietly halve them. Step 4 plants a run-start entry to show the guard catches it.
2. **The two readers keep their meaning, stated.** `untestable_cells` becomes the cells **no family** can test, which is the one question the field's readers (`handoff.gate_finding`, `failure_learning.data_gate_line`) can act on. The per-family detail goes on new keys. The record names the change, so a row read across the change is not misread. In step 1's sample, 6 of 90 daily cells are untestable for every family in truth. Under PF, 6 cells also read so (ANY's 144 cannot-test rows are 6 cells x 24 families), but they are not exactly the same 6: 2 of those rows are truly testable.
3. **The drill follows.** `health/drill_real` reads `GATE_TRIPS_PER_BAR`. It must exercise the per-family reading, or it tests a figure the loop no longer uses. That is the mirror R-CL895-1 F1 found once already.
4. **The record says what it is.** The record states that the reading is a-priori, measured on daily bars, verified by the pilot (F198), and that it gates nothing. `turnover_basis`'s *"can_test is the conservative reading across families"* is struck, because it is no longer the reading.

**What PF-S moves (measured, step 1).** No verdict, no `ready` and no refusal (F7). On the daily sample, the rows read testable go from 0 to 30.2%, with false-testable at 8.2% and missed at 17.1% (F4). On 1h records, the 96 rows SQ reads testable, 18 of them wrongly, become no reading. The cost of the change is the record's size and the drill. **No decision anyone makes today moves.** The change is to whether the record can be believed.

**Open, and carried as the limit of this recommendation:** how conservative a family's own prior should be (section 2.1 (b)). PF-S uses each family's point prior, which is false-testable on 8% to 15% of truly untestable daily rows. A lower bound per family is a new number, and its basis (each family's spread across instruments) was not measured. It is named, not built.

**Fallback if PF-S is refused: SQ with its record text made true.** Nothing numerical moves. The record says the reading marks every daily cell under 25,000 bars cannot-test (it does not distinguish cells) and is not conservative at 1h. `turnover_basis` already says the second; the first is new text. It leaves the constant reading, which no source supports.

### 3.3 Not in this ruling, and routed instead

- **`failure_learning.data_gate_line` claims the gate refuses cells** (F7: *"the budget goes elsewhere by construction (the gate refuses the cell)"*). The gate does not refuse cells. That text is wrong under every option, so it goes to amos-assistant as a **candidate door row**, not logged here.
- **A per-bar-size turnover table.** It is what would let 1h cells read can-test honestly. It is CL-955's (F260) open question and R-CL895-1's named limit, and it is not built here.
- **CL-949's vault row cites Brinton 2015 for conservatism** (section 2's scope correction). That is corrected by dated note on the row when the ask is recorded.

### 3.4 The seven-item break-test, run on PF-S before step 4

- **Reused holdout:** none. No return is read, and the prior is a turnover.
- **Hindsight labels:** none. The gate still counts FILTERED labels only. Step 1's TRUTH uses whole-series positions, but that scores the option and is never part of it.
- **Small N per cell:** 150 cells, 40 instruments and 24 families, 2,880 daily rows, scored on GRID candidates (a declared limit). Step 4 re-runs the store leg on a FRESH seeded sample, so the 0.89 is not a property of one sample.
- **Uncounted trials:** none. No rule is selected on this reading.
- **Cost differences:** none. The prior carries no cost.
- **A settled ruling it re-opens:** none found. It implements R-CL-22's *"bars x family a-priori turnover"* per family as written, and addendum 665's *"per strategy"* key. It keeps the estimate at every bar size and withholds only the can-test mark where the figure was not measured. R-CL895-1 (option C, the unit) is not touched: PF-S uses C's conversion per family.
- **An existing module it duplicates:** none. It reuses `TURNOVER`, `completed_trips_prior` and the per-family call pattern `loop_kk_queue` and `loop_first_pass` already have. WK, the option that would duplicate the loop's F198 refusals, is not recommended.

**Four-step: step 4 of 4** (step 3 committed dcce36ee)

## 4. Step 4a: pre-registration (committed before the gate script exists)

The gate is `scripts/mc_cl949_cell_planning.py`. It will be written after this commit and committed ALONE before any scored run. Its blob is pinned in the results. Seeds: fixed 9491 and 94912, and fresh 202611201. Record: `artifacts/cl949_cell_planning/step4_run1.json`, through `gate_report.write_record`. Every number in this section is chosen a priori, with its reason, before any run (R1).

### Leg S: simulated families and cells, where the truth is known

**Worlds.** In each seed there are 24 families, as in step 1.
- **Family rates.** Each family's true completed-trip rate per bar is drawn log-uniform on [0.0005, 0.3], which spans step 1's PF priors (0.0012 to 0.3232).
- **Cells.** 120 cells, each with a length in bars drawn log-uniform on [50, 20,000]. That spans step 1's cells, 11 to 56,745, trimmed at both ends where every option agrees.
- **Trips.** A family's completed trips in a cell are Poisson(rate x bars x m). The multiplier m is drawn log-normal(0, 0.5) per (family, cell), the cell's own departure from the family's rate. Step 1 measured that real cells depart from the table; the sd 0.5 is chosen a priori, about a 1.6x factor at one sd.
- **Priors.** Each family's prior is its rate times a table error log-normal(0, 0.3) per family, since the table is measured, not known.
- **The options' arithmetic is the gate's:** `can_test = bars x prior >= 30`.
  - SQ: the minimum prior.
  - PF: each family's own prior.
  - ANY: the maximum.
  - MED: the median.
- **Truth:** trips >= 30.

**Criteria, base world, every seed:**
- **S1.** PF accuracy >= SQ accuracy + 0.10. *Basis:* chosen a priori at more than three times the gap between step 1's two daily legs for PF (0.865 against 0.892, 0.027), so a pass is not sampling noise.
- **S2.** SQ reads testable on <= 5% of rows. *Basis:* the constancy F2 measured, reproduced from the mechanism alone. It shows the simulation is the same problem, not that SQ is wrong.
- **S3.** PF accuracy >= MED accuracy and >= ANY accuracy. *Basis:* step 1 F6, on any world drawn from these ranges.

**Plants. Each must turn its named criterion RED, or the gate cannot see what it claims.**
- **P-HOMOG.** Every family has the SAME rate (one draw per seed). The advantage of PF comes only from families differing (F1). In a homogeneous world PF and SQ differ only by table error, so **S1 must FAIL**. If S1 passes here, the gate is rewarding something other than heterogeneity.
- **P-BAR.** The world is read at "1h": each family's true rate is its daily rate times r, with r drawn log-uniform on [1/30, 1] per family. That is R-CL895-1 E1's range: calendar families up to 30x fewer trips per bar. The prior stays the daily one. A new criterion **S4: the false-testable share of truly untestable rows is <= 0.20** must FAIL for PF. Under PF-S, which writes no reading at 1h, it is vacuous and recorded as such. *Basis:* 0.20 is chosen a priori above step 1's worst daily PF false-testable (0.15) and well below its 1h figure (0.578).
- **P-UNIT.** Six of the 24 families' table entries are run starts: the prior is the true rate, not twice it. The build's conversion then halves them anyway, so their prior is half the truth. A new criterion **S5: PF's missed share of truly testable rows, on the six, is <= 0.20** must FAIL. Under the guard (part 1 of the recommendation: no reading for the six), those six give no answer, recorded as such. *Basis:* 0.20 is chosen a priori, near step 1's daily PF missed shares (0.116 and 0.171).

### Leg T: our stores, a fresh sample

`research/measure_cl949_cell_planning_value.run_leg` (step 1's code, unchanged) on 30 daily records drawn with the fresh seed 202611201 from the same 992, excluding step 1's 30. Same truth and options.
- **T1.** PF accuracy >= 0.80, and PF accuracy minus SQ accuracy >= 0.10. *Basis:* 0.80 is chosen a priori below step 1's 0.865 and 0.892, by a margin for a new sample; 0.10 as S1.
- **T2.** PF false-testable share <= 0.20 (as S4's basis).
- **T3.** The families disagree in truth in >= 80% of cells. *Basis:* step 1 measured 144 of 150 (96%); 80% is chosen a priori as clearly short of "almost every cell".

### Verdict rule, fixed now

The recommendation stands if S1, S2 and S3 pass in all three seeds of the base world; each plant turns its named criterion RED in all three seeds; and T1, T2 and T3 pass. Any other outcome is written as it falls, and step 3's recommendation is re-read against it, not re-fitted. Nothing above is changed after the first scored run.

## 4. Step 4b: results, as they fell

Gate `scripts/mc_cl949_cell_planning.py`, committed alone at a4a525bc (blob f9b95ffe0d71b7cbc2444ada4b8c5fb02fd01919) after the pre-registration (d25873f7). One scored run, record `artifacts/cl949_cell_planning/step4_run1.json`. Nothing in section 4a was changed.

**Pre-registered verdict: the recommendation does NOT stand as registered.** One plant failed to turn its criterion RED in one seed. Every criterion on the recommended option itself passed.

| criterion | seed 9491 | seed 94912 | seed 202611201 (fresh) | result |
|---|---|---|---|---|
| S1 PF >= SQ + 0.10 (BASE) | 0.947 vs 0.640 | 0.936 vs 0.575 | 0.922 vs 0.472 | PASS |
| S2 SQ reads testable <= 5% (BASE) | 0% | 0% | 0% | PASS |
| S3 PF >= MED and ANY (BASE) | 0.947 vs 0.701, 0.471 | 0.936 vs 0.735, 0.474 | 0.922 vs 0.811, 0.667 | PASS |
| P-HOMOG turns S1 RED | 0.903 vs 0.904 | 0.927 vs 0.887 | 0.942 vs 0.951 | RED in all three, as required |
| P-BAR turns S4 RED (PF false-testable > 0.20) | 0.2415 | **0.19992** | 0.2530 | **RED in 2 of 3: FAILED as registered** |
| P-UNIT turns S5 RED (missed on the six > 0.20) | 0.376 | 0.379 | 0.306 | RED in all three, as required |
| T1 PF >= 0.80 and >= SQ + 0.10 (stores) | | | | PASS: 0.862 vs 0.617 |
| T2 PF false-testable <= 0.20 (stores) | | | | PASS: 0.105 (138 of 1,318) |
| T3 families disagree in >= 80% of cells | | | | PASS: 86 of 89 cells (96.6%) |

Leg T read 30 of 30 fresh daily records (89 cells, 2,136 rows; no family raised an error). There, SQ again read every row cannot-test and missed all 818 truly testable rows. PF missed 156 of 818 (19.1%).

**What failed, and what it means.** P-BAR's simulated 1h harm is milder than the harm measured on our stores. In seed 94912 PF's false-testable share was 499 of 2,496 = 0.19992, inside the 0.20 line by 0.00008, so the plant did not turn S4 red there. On our own 1h files step 1 F5 measured 177 of 306 = 0.578. The simulation's range for r ([1/30, 1], R-CL895-1 E1) spreads the 1h slowdown over all families. On the stores it falls hardest on the slow calendar families, which the uniform draw does not reproduce. **So the failure is in the plant's power, not in the option.** The gate cannot show the 1h guard is needed in every simulated world. The guard rests on F5's store measurement, which is direct.

**Step 3's recommendation re-read against the result, not re-fitted.**
- The per-family reading on daily bars is supported on every leg: S1, S3, T1 and T2.
- Its advantage comes from the families differing, as P-HOMOG shows: with one rate, PF and SQ are within 0.01 to 0.04.
- The run-start guard (part 1) is needed: P-UNIT's six families are missed 31% to 38% of the time without it.
- The 1h part (no can-test reading off daily bars) rests on store evidence (F5: 0.578; F3: SQ 18 false at 1h). In the simulation PF's 1h false-testable share is 0.20 to 0.25, so harm is shown, not its size. In P-BAR, SQ's accuracy is higher than PF's in two seeds (0.835 against 0.793, 0.867 against 0.822). At 1h neither figure is a measurement of that bar size, which is the reason to withhold the mark rather than pick between them.
- **The recommendation is unchanged: PF-S in PF-D's form, with its four parts.** The ask must say that the gate's verdict as registered is NOT STANDS, and why.

**Agreement:** code, record and research agree that the per-cell reading was meant per family: `evaluate`'s docstring, addendum 99, addendum 665's "per strategy" key, and S3/S4. They agree that the shipped minimum makes it constant on daily bars (F2, T: 0 of 2,136 testable). They disagree on how much the 1h reading misleads: the stores say 58% false-testable, the simulation 20% to 25%. That disagreement is recorded rather than resolved. Only the stores are evidence about our 1h series.
