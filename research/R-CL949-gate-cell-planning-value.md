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
