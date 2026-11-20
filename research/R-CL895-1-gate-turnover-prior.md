# R-CL895-1 — on what basis does the data gate's turnover PRIOR count round trips? (CL-937, F254-DATA-GATE-TURNOVER-PRIOR)

Session A14, worktree wt-A14, 2026-11-20 (date -u). Cluster F254-DATA-GATE-TURNOVER-PRIOR (pooled), row CL-937, split out of CL-895 at the F240 build (`research/R-CL895-pilot-unit-other-callers.md` G5). Handed as research by amos-assistant on 2026-11-20. Research needs no hand, so no claim is taken.

**Nothing is changed by this note.** `scripts/loop_background.py`, `adaptive_apex/research/data_gate.py`, `scripts/loop_kk_queue.py`, `scripts/loop_first_pass.py` and `adaptive_apex/health/drill_real.py` stay as they are until Hussain rules.

**Four-step: step 1 of 4**

## 0. The question

CL-937's row (vault `05-build/open-items.md`): *"the data gate's turnover PRIOR is still in position FLIPS: `prepare_instrument` hands the gate `min(TURNOVER.values())`, `loop_kk_queue` and `loop_first_pass` hand it `TURNOVER[family]` / `TRIPS_PER_BAR`, and `drill_real.TURNOVER_FLOOR` mirrors 0.0176; the gate reads it as round trips"*. Its ruling cell asks: *"R-CL895-1: the basis of a round-trip prior (a measured completed-trip table on the Phase 1 basket, or the instrument's own measured minimum)"*.

The gate's arithmetic (`adaptive_apex/research/data_gate.py`, `evaluate`): *"estimated = bars * family_trips_per_bar"* and *"ok = estimated >= minimum_trades_per_cell"*. The ruled wording it implements, from the module docstring: *"R-CL-22's wording is implemented literally: the estimate is `bars x family a-priori turnover`, no rule is bound at this station, and the pilot verifies the actual count later."* The pilot verifies in COMPLETED trades (ledger: *"fewer ACTUAL completed trades than the family minimum (the a-priori sizing was bars x turnover; the pilot is where the real count is verified — R-CL-22's division of labour)"*). The minimum is in completed trades, so the prior that multiplies bars has to be in completed trades too.

## 1. Step 1: each option broken alone on our stores

**Method.** `research/measure_cl895_1_gate_prior.py`, read-only, record `artifacts/cl895_1_gate_prior/step1_run1.json` (measured 2026-11-20, live tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`). It reads three things:

- F198's 280 cells (`artifacts/f198_wiring/run1.json`: 10 instruments x 28 families, each cell's flips and completed round trips);
- the live gate store `data/loop_state/bg_data_gate.json` (run_on 2026-11-20, 4,213 records);
- every one of the 1,001 `@1d@` records' daily series from the live cache. Each series is re-labelled with the loop's own `filtered_labels`, and every option's prior goes through the gate's own arithmetic.

**The reconstruction is exact.** On 1,000 of the 1,001 daily records (one has no cache series), the status quo's cannot-test set equals the set the loop wrote: 0 differ. The limit is declared in the script: intraday records (3,212) are not re-labelled, so their cells are read only as written.

### 1.1 What the measurement found before any option is weighed

**F1. The loop's prior is 0.0024, not 0.0176.** `min(TURNOVER.values())` is `log_corridor`'s 0.0024, which has been in the table since 8529976b (2026-09-01). `drill_real.py` says *"TURNOVER_FLOOR = 0.0176          #: min(TURNOVER.values()) — ts_momentum"* (landed 44714850, 2026-10-03), so it has mirrored the wrong figure from the day it landed. CL-937's row inherits that reading (*"`drill_real.TURNOVER_FLOOR` mirrors 0.0176"*). The two owners disagree, and that disagreement is a finding under R4 (a). It moves no drill verdict: `drill_real.real_gate`'s `gate_fn` returns on hard checks and waivers only (*"if hard: return False, "data_gate." + hard[0]"*), and cells are never read there.

**F2. The cell reading is close to a constant.** On the daily records, 2,990 of the 2,991 regime cells read CANNOT-TEST at 0.0024. A cell needs 12,500 bars to be testable (30 / 0.0024). Bars per cell are p05 85, median 1,062, p95 6,292, max 13,155. In the whole store, 9,883 of 11,380 cells are untestable, in 3,529 of the 4,213 records. Taking the most demanding prior across all families means only the long intraday series ever clear it.

**F3. No verdict reads the cells.** `evaluate` sets *"ready = not hard_failures"*, so cells take no part. The loop's own call says it *"changes no verdict here"* (`creation_feedback.data_gate_record`, *"use": "recorded, gates nothing here (item 14 S2)"*). There are two readers:

- `prospecting/handoff.gate_finding` prints *"untestable cells"* only on a NOT-ready record;
- `reporting/failure_learning.data_gate_line` counts cells over `not_ready` records only.

Of the 3,529 records with an untestable cell, 2,926 are READY, and nothing reads their cells. On the other 603, the cells appear only as text and a count. `loop_kk_queue` gates on `verdict.ready` and records `cannot_test` without reading it. `loop_first_pass` does the same.

**F4. The flips-to-trips ratio is 2.00 to 2.05 in every family that completes a trip** (Phase 1 basket of six series, F198's cells: `log_corridor` 2.04, `ma_crossover` 2.05, every other family 2.00 or 2.01). A long-or-flat rule makes two flips per round trip, so this ratio is exact arithmetic. Against the TRUE completed rate of the same family (`log_corridor`) on each of F198's 10 instruments, today's 0.0024 is too large by a median of 2.17 (min 1.55 XOM, max 2.32 ETH).

**F5. The table itself is stale for several families.** Re-measured on F198's longer series, in flips per bar (recorded / now):

- `rsi_reversion` 0.0125 / 0.0214
- `stretch_reversion` 0.0207 / 0.0357
- `breakout` 0.0271 / 0.0442
- `seasonality` 0.0483 / 0.0892

The binding minimum is still current: `log_corridor` reads 0.0024 / 0.0024.

**F6. Two families complete NO trip on any daily close series:** `intraday_momentum` (table 0.0399) and `nr7_close` (table 0.1314), at 0 of 10 instruments. `dead_cat` completes none on EURUSD, ISUS and SPY.

### 1.2 The options, each broken alone

| | The prior the gate multiplies bars by | Figure (completed trips per bar unless named) |
|---|---|---|
| SQ | as built: `min(TURNOVER.values())`, in FLIPS | 0.0024 flips (`log_corridor`) |
| A0 | a per-family COMPLETED-trip table measured on the Phase 1 basket; the gate reads its minimum, as the row's first basis states it | 0.0 |
| A | A0 with the minimum over families that complete at least one trip | 0.00120 (`log_corridor`) |
| B | the instrument's OWN measured minimum over the families, on its development span (the row's second basis) | per instrument 0.0, or 0.00015 to 0.00118 over nonzero families |
| C | the flips table divided by the measured unit ratio, 2 (no new measurement) | 0.0012 |
| D | no a-priori prior: the gate reports bars per cell and the pilot alone counts trips | none |
| M | (a contrast, not a proposal) align the loop to the drill's mirror, 0.0176 | 0.0176 flips |

Daily cells testable, out of 2,991 (from the record): SQ 1, A0 0, A 0, B (at the basket's least nonzero own-minimum) 0, C 0, M 723.

**SQ, as built.**
1. The unit is wrong. The estimate claims *"estimated trades"* and runs 1.55 to 2.32 times the true completed count of its own family (F4).
2. The drill's mirror disagrees with it (F1).
3. On daily data the reading is constant at cannot-test (F2), so the record's stated basis, *"can_test is the conservative reading across families"*, is true but says nothing.
4. The table is stale in four families (F5). This does not bite yet, because the minimum is current.
5. **What survives:** no verdict moves (F3), and R-CL-22's division of labour holds, because the pilot verifies in completed trades.

**A0, the measured table, read at its minimum.**
1. The minimum is 0.0 (F6), because a family that completes no trip on closes enters the minimum. Every cell of every instrument becomes cannot-test whatever its depth, so the cell reading becomes literally constant.
2. Repairing that needs a scope rule (which families enter the minimum on which bar size). That is a new decision, not a measurement.
3. It is a NEW table in a gate's path, the delegation interval's *"NEW NUMBER in a decision path"*, and goes stale the way F5 shows the current table has.

**A, A0 with the zero families dropped.**
1. 0.00120 equals C (0.0012) to 0.2%, because the ratio is 2 by arithmetic (F4). The new measurement buys nothing C does not already have.
2. All 2,991 daily cells read cannot-test, so it is still constant (F2).
3. The per-bar rate is measured on DAILY bars and applied to 15m, 1h, 4h and 8h records (3,212 of 4,213). A rule's trips per bar are not invariant to bar size, so this applies to every table option (SQ, A, C, M).
4. The re-measured table would itself go stale (F5).
5. Which families are dropped is a scope rule again.

**B, the instrument's own minimum.**
1. The raw minimum is 0.0 on all 10 instruments (F6). Even over nonzero families it is set by one rule's thinness: XOM's is `dead_cat` at 0.00015, which needs 200,000 bars per cell, so nothing on XOM is ever testable. The spread across instruments is about 8x (0.00015 to 0.00118).
2. It runs every family's position pass on every record each night: 24+ families x 4,213 records, against one pass today. It also binds rules at the gate, which R-CL-22's wording forbids (*"no rule is bound at this station"*). That re-opens a settled ruling.
3. Measured on the development span (to keep holdout out, F198 G3) and applied to cells counted on the WHOLE labelled series, it mixes spans.
4. What it fixes that A and C do not: the bar-size mismatch, because it is measured on the instrument's own bars.

**C, the flips table halved.**
1. No new measurement. The factor is F198's measured unit ratio (derived from data, 237 cells, median 2.00) and is exact for a long-or-flat rule.
2. It inherits F5's staleness and the bar-size mismatch.
3. On daily data the reading stays constant at cannot-test (F2).
4. It is still a figure in the gate's path, but a unit conversion of a figure already there, not a new number.
5. **What it fixes:** the record's *"estimated trades"* becomes true in its unit, the drill can mirror it, and the gate's estimate stops claiming twice the depth the pilot will find.

**D, no a-priori prior.**
1. It re-opens R-CL-22, whose wording is *"bars x family a-priori turnover"* at this station. That is a settled ruling.
2. `failure_learning.data_gate_line`'s *"untestable cell(s) counted"* would read 0 on every record. The answer would read "no cell is untestable", which a reader takes as depth, not as "not asked": a silent zero.
3. **What survives:** the pilot already measures every cell's own completed trips (F198, F240), so no verdict depends on the prior.

**M, the 0.0176 mirror (contrast only).** It is `ts_momentum`'s flips, not the minimum, so the record's stated basis (*"the most demanding family turnover prior"*) would become false. It is still in flips (x2). It is the only figure under which daily cells read testable (723), and only because it is both the wrong family and the wrong unit.

### 1.3 What step 1 leaves for steps 2 and 3

- Every basis the row names (A0, B) reads 0.0 on our stores as stated, and neither can be used without a scope rule the row does not name.
- No option moves a verdict (F3). What the options decide is whether the record tells the truth in its own unit (*"estimated trades"*) and whether the drill tests the figure the loop uses.
- The per-cell reading is near-constant under every round-trip basis (F2). That is a property of taking a cross-family minimum on daily bars. It is not settled by any of these options, and step 3 has to say whether it is in this ruling's scope.
- The bar-size mismatch affects every table option and only B escapes it, at the cost of a settled ruling. Step 2 owes the sources on whether a per-bar turnover measured at one bar size transfers to another.

**Four-step: step 2 of 4** (step 1 committed 490e0b24)

## 2. Step 2: the sources, fetched and quoted from full text

**How they were read.** A research leg fetched each source on 2026-11-20. Every quote below is from the full text unless it is marked ABSTRACT ONLY, and an abstract-only source is NOT USED to carry any weight here. The fetch tool cuts a quote at 125 characters, so each quote below is as short as its source sentence allowed. Four texts could not be read because the fetch tool reads no compressed PDF: Brock, Lakonishok & LeBaron 1992; Sullivan, Timmermann & White 1999; the Form N-1A PDF itself; and Schulmeister 2008. They are named so that nobody reads their absence as a search that came back empty.

The earlier notes (`research/R-CL37-38-pilot-trade-unit.md`, `research/R-F198-pilot-trade-unit-wiring.md`) cited the round-turn definition through a secondary copy, and noted that the CFTC page *"truncates before R"*. This time the CFTC's own page was read past that point. Nothing is carried over from those notes unread.

| # | Source | Grade (A/B/C/E) | Question | Verbatim (full text unless marked) | Location | Used? |
|---|---|---|---|---|---|---|
| S1 | CFTC Glossary, https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/CFTCGlossary/index.htm | A (regulator definition) | unit | *"A completed transaction involving both a purchase and a liquidating sale, or a sale followed by a covering purchase."* | entry "Round Turn" | yes, decides the unit |
| S2 | SEC Form N-1A Item 13 Instr. 4(d)(i), quoted in an SEC staff letter (2011), https://www.sec.gov/Archives/edgar/data/0000701804/000089418911000069/filename1.htm | A text, read SECOND-HAND (the form returned 404) | unit, the OTHER WAY | *"Divide the lesser of amounts of purchases or sales"* ... *"of portfolio securities for the fiscal year by the monthly average of the value of the portfolio securities"* | letter quoting 4(d)(i) | shapes only (second-hand) |
| S3 | Tharavanij, Siraprapasiri & Rajchamaha 2015, *SpringerPlus* 4:552, https://link.springer.com/article/10.1186/s40064-015-1334-7 | A- (peer-reviewed, one study, not replicated) | unit, both ways | *"estimated round-trip transaction costs (including both buying and selling stocks)"*. The break-even formula divides by buy plus sell signals, and the tool returned it rendered, not verbatim | Data; methodology | shapes |
| S4 | Rink 2023, *Financial Markets and Portfolio Management* 37:403-456, https://link.springer.com/article/10.1007/s11408-023-00433-2 | A- (peer-reviewed, one study) | unit, the OTHER WAY | *"single-trip transaction costs of 0, 10, 25, and 50 basis points"*; *"a 5 day moving average that emits more than 70 trades per year"* (a "trade" is never defined) | §7; §6.1 fn 24 | shapes |
| S5 | Hudson & Urquhart 2021, *Annals of Operations Research* 297, https://link.springer.com/article/10.1007/s10479-019-03357-1 | A- (peer-reviewed) | unit | *"The number of new trades generated by the technical trading rules"* (never defined; daily data only) | Table 6 caption | shapes (silence) |
| S6 | Mroziewicz & Ślepaczuk 2026, arXiv:2602.10785, https://arxiv.org/html/2602.10785v1 | not refereed: E at most | unit OTHER WAY; bar size | *"A single long-to-short turnaround with the default cost of 0.1% incurs a total cost of 0.2% (entry + exit)."*; *"Higher frequency timeframe (1-15) might be unprofitable due to 0.1% transaction costs"* | §4.5; §5.1 | shapes |
| S7 | Schulmeister 2008, WIFO WP 323, https://wifo.ac.at/?p=111781 | working paper | bar size | *"when based on 30-minutes data the same models produce an average gross return of 7.2 percent per year"* | ABSTRACT ONLY | NOT USED |
| S8 | Wittes & Brittain 1990, *Statistics in Medicine* 9:65-71 | A (much cited) | a priori, then verify | *"investigators recompute preselected parameters and recalculate required sample size."* | ABSTRACT ONLY | NOT USED |
| S9 | Brinton, Ringham & Glueck 2015, *Trials* 16:458, https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4604650/fullTextXML | A- (peer-reviewed) | a priori, then verify | *"the sample size depends on the prevalence of disease in the study population."*; *"If N+ ≤ N_min then set N+ = N_min."*; *"for prospective cancer screening trials, being conservative is reasonable."* | Abstract; Methods; Discussion | yes, shapes |
| S10 | Whitehead, Julious, Cooper & Campbell 2016, *Statistical Methods in Medical Research* 25(3), https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4876429/fullTextXML | A- (peer-reviewed) | conservative planning value | *"Pilot trials are often small; therefore, they tend to imprecisely predict the true variance."*; *"Browne recommends an 80% upper confidence level."* | §2; §2.1.1 | yes, shapes |

**Grading note.** A single peer-reviewed study not yet replicated is marked A- here. Under addendum 411's scale it falls short of A (*"peer-reviewed and replicated"*), so it shapes and does not decide.

### 2.1 What the sources say at each break of step 1

**The unit (SQ, C, M).** S1 is the one A source that decides, and it defines the unit our pilot already counts: a purchase and its liquidating sale. The literature is split, though.
- S4 charges cost per side.
- S6 counts each transaction.
- S2 defines turnover one-sided.
- S3 uses both units in one paper.
- S5 never says what a trade is.

**Where they disagree, why.** The one-sided and per-side counts measure turnover for COST: each side pays a commission. S1 defines a TRADE: a completed position. Our minimum of 30 is a count of completed outcomes (R-CL-22: *"fewer ACTUAL completed trades than the family minimum"*), so S1's object is ours. The per-side sources are not wrong; they count a different thing. It follows that a prior in flips is not wrong in itself. It is wrong when compared with a minimum counted in completed trips. That is the SQ break of step 1, now with its source.

**The basis (A, B, D).** S9 and S10 describe the design R-CL-22 already rules: plan with an a-priori value, then verify on the realised count (the pilot, F198). That supports keeping an a-priori prior at the gate (against D) and verifying later (against B, which measures at the gate). S8 says the same thing, but only in its abstract, so it is NOT USED.

**"Conservative" depends on the error being guarded against.** S10 recommends an UPPER confidence level for a VARIANCE, because a larger variance plans a larger sample and protects power. S9 sets a floor (*"If N+ ≤ N_min then set N+ = N_min"*).
- The gate's error is false TESTABILITY: calling a cell testable that will not yield 30 trips. The value that guards against it is the LOWEST plausible turnover, so the loop's cross-family minimum is conservative in this sense, and S10 agrees with it in direction.
- Neither source endorses a planning value that makes the decision constant. S9's floor is on the sample, not on the planning value.
- So step 1's F2 (2,990 of 2,991 daily cells read cannot-test) is a different question from the unit. Conservatism, pushed to the cross-family minimum on daily bars, leaves the plan nothing to distinguish.

**Bar size (A, C, SQ, against B).** No source measures how a rule's trades per bar change with bar size. S7 suggests that the same models behave differently at 30-minute and daily frequency, but it is ABSTRACT ONLY and about profit, so it is NOT USED. S6 links higher frequency to more position changes without counting them. **Graded E: worth pre-registering as an experiment.** Step 4 measures it on our own intraday records instead of assuming that a daily per-bar rate carries over.

**The zero families (A0, B).** No source covers a planning value of zero. Under S9's logic a planning value of zero makes any sample infinite. That is step 1's finding for A0 and B, with nothing in the literature against it.

### 2.2 What step 2 leaves for step 3

- The unit is decided on A (S1): the prior must be in COMPLETED round trips. The sources against it count cost sides, which is not what the minimum counts.
- An a-priori value verified later is the standard design (S9, S10), which matches R-CL-22 as ruled. B and D lose their support.
- The bar-size transfer is open (E). C and A both carry it, and step 4 measures it.
- The constant cell reading is a question about the choice of planning value, separate from the unit. Step 3 states whether it belongs to this ruling.

**Four-step: step 3 of 4** (step 2 committed 9cb6a49e)

## 3. Step 3: the options refined, and the recommendation

**No option is added here.** Every option weighed below was broken on our stores in step 1. One possibility was raised and deliberately not taken: recording the cells per family instead of at the cross-family minimum. That would answer F2, not the unit question. It is set out of scope below, and would need its own step 1 if it were ever proposed.

### 3.1 The options after steps 1 and 2

| | Unit (S1) | Basis (S9, S10, R-CL-22) | Breaks that stand | New number? |
|---|---|---|---|---|
| SQ | wrong: flips against a minimum in completed trips (x1.55 to x2.32, F4) | a-priori value, verified by the pilot | unit; the drill tests 0.0176 while the loop uses 0.0024 (F1) | no |
| A0 | right | a-priori, measured | reads 0.0, so every cell is cannot-test (F6) | yes, a table |
| A | right | a-priori, measured | equals C to 0.2% (F4); needs a scope rule on which families count; stale over time (F5); daily rate on intraday bars (E) | yes, a table and a scope rule |
| B | right | measured at the gate: binds rules there, which R-CL-22 forbids; loses the support of S9 and S10 | reads 0.0; spans mixed; 24+ passes per record | yes, a changed basis |
| C | right | a-priori, verified by the pilot, as ruled | inherits staleness (F5) and the daily-rate-on-intraday question (E) | a unit conversion of a figure already there, by a ratio measured on our stores (F198, 2.00) |
| D | none | re-opens R-CL-22; the readers' count reads a silent 0 | settled ruling | no |
| M | wrong (flips) | not the minimum, so the record's stated basis becomes false | contrast only | no |

### 3.2 Recommendation: C, with three parts that make it honest

**Recommended: C.** The gate's prior is `min(TURNOVER.values()) / 2` in completed round trips per bar, the one figure for the loop, the drill and every caller. Three reasons:

1. It fixes exactly the break the unit source decides (S1, grade A). The estimate becomes the count the pilot verifies, in the pilot's own unit.
2. It keeps R-CL-22's division of labour, which S9 and S10 support (an a-priori value at the gate, verified later), and adds no rule pass at the gate.
3. It adds no new measured table. A would add one and buy nothing, because A equals C to 0.2% (F4).

**Three parts the build owes, or C is not honest:**

1. **One figure, no mirrors.** `drill_real.TURNOVER_FLOOR` reads the loop's figure from where it is computed, not a literal copy. Step 1 F1 found the literal had been wrong since it landed (0.0176 against 0.0024). `loop_first_pass.TRIPS_PER_BAR` and `loop_kk_queue.TURNOVER` are per-family priors on the same table and are halved by the same conversion, named once.
2. **The conversion is pinned to its own condition.** The factor 2 is exact only for a long-or-flat rule, where one completed trip takes two flips. A family that reverses long-to-short makes one flip per completed trip, so for it C would be wrong by x2 the other way. Every family measured is 2.00 to 2.05 (F4), but nothing stops a reversing family being added. The build owes a test that fails when a family in `TURNOVER` is not long-or-flat. Step 4's simulation plants such a family to show the test catches it.
3. **The record says what it is.** The record's text becomes "completed round trips (the flips table halved, unit ratio measured at 2.00 on F198's cells)", replacing *"estimated trades (bars x a-priori turnover)"*, which currently claims trades while counting flips.

**What C moves (measured, step 1).** No verdict moves (F3). On daily records the cannot-test cells go from 2,990 to 2,991 of 2,991. The intraday records (3,212) are not yet measured; step 4 measures them.

**Fallback if C is refused: SQ with its record text corrected to say "flips".** Nothing numerical moves under it. But it leaves a minimum in trades compared with an estimate in flips, which S1 decides against, so it is only a fallback.

### 3.3 Not in this ruling, and routed instead

- **F2, the near-constant cell reading.** The cross-family minimum on daily bars leaves 1 of 2,991 cells testable under SQ and none under C. That is a property of the choice of planning value (S9, S10: conservative, but never to the point of a constant), not of the unit. It is a check that cannot answer its own question, which is the open register cluster CR-CHECK-CAN-ANSWER's shape (CL-20). It goes to amos-assistant as a candidate fault row for the door. It is not decided here, and no option above depends on it.
- **F5, the stale table** (four families re-measure at 1.6 to 1.8 times their recorded flips). It does not bind today, because the minimum (`log_corridor`) re-measures unchanged. A re-measure is a separate act on a separate figure.

### 3.4 The seven-item break-test, run on C before step 4

- **Reused holdout:** none. The ratio is F198's whole-span unit, and no returns are read.
- **Hindsight labels:** none. The gate still counts FILTERED labels only.
- **Small N per cell:** the ratio rests on 237 cells (median 2.00) and on 22 families at 2.00 to 2.05. That holds.
- **Uncounted trials:** none. No rule is selected on this figure.
- **Cost differences:** none. The prior carries no cost.
- **A settled ruling it re-opens:** none. It implements R-CL-22's *"bars x family a-priori turnover"* in R-CL-22's own unit. The F198 and L01 records (*"Rulings: none"* for the unit correction) are not re-asked.
- **An existing module it duplicates:** none. It reuses `TURNOVER` and F198's measured ratio; no new table is built.

**Four-step: step 4 of 4** (step 3 committed f2c4206b)

## 4. Step 4a: pre-registration (committed before the gate script exists)

The gate is `scripts/mc_cl895_1_gate_prior.py`. It will be written after this commit and committed ALONE before any scored run, and its blob is pinned in the results. Seeds: fixed 8951 and 89512, and fresh 202611209. Record: `artifacts/cl895_1_gate_prior/step4_run1.json`, through `gate_report.write_record`. Every number in this section is chosen a priori, with its reason, before any run (R1).

### Leg S: simulated cells, where the true count is known

**Worlds.** In each seed, 400 cells. A cell's length in bars is drawn log-uniform on [200, 30000], which spans step 1's daily p05 of 85 up to the intraday depths. A cell's positions come from a two-state chain (flat, in):
- the chance of entering per bar is drawn log-uniform on [0.0005, 0.02];
- the chance of exiting per bar is drawn uniform on [0.01, 0.2].

That puts completed trips per bar around the range step 1 measured (0.00015 to 0.31). The family's prior is measured on a separate calibration run of 20,000 bars of the same chain:
- SQ: flips per bar;
- C: SQ / 2;
- A: completed per bar.

**Truth.** The cell's own completed round trips (`pilot_test.trade_unit`), against the minimum of 30. The gate's arithmetic is applied as written: `can_test = bars x prior >= 30`.

**The base world is long-or-flat.** Two plant worlds:
- **P-REV:** the family REVERSES (long to short to long, never flat). One flip opens one trip and completes another, so flips per completed trip is about 1.
- **P-ZERO:** the table carries one family that completes no trip (exit chance 0), and the gate reads the minimum over families, as A0 does.

**Clauses (each with its materiality, chosen a priori):**

- **W1, the unit.** In the base world, in every seed: the median of C's `estimated / true completed` lies in [0.8, 1.25], and the median of SQ's is at least 1.8.
  - Basis: S1 makes the true completed count the target. A median within 25% is an estimate with no unit error.
  - Materiality: 1.8 is step 1's lowest measured instrument (XOM, 1.55) rounded up to the theory's 2. SQ must show the unit error for C's fix to mean anything.
- **W2, false testability.** In the base world, in every seed: the share of cells C calls testable whose true count is under 30 is at most SQ's share, and lower than SQ's by at least 2 percentage points.
  - Basis: false testability is the error the gate guards against (section 2.1). Two points is chosen a priori as the smallest difference worth a ruling at 400 cells.
- **P1, the reversal plant.** In P-REV, in every seed: the long-or-flat guard flags the family, and C's median `estimated / true` is at most 0.6.
  - The guard is the test section 3.2 part 2 owes. It flags a family whose flips per completed trip on its calibration run lies outside [1.9, 2.1].
  - If the guard does not flag, the guard is unsound. If C's median ratio is above 0.6, the plant did not plant anything. Either way the gate is unsound.
- **P2, the zero plant.** In P-ZERO, in every seed: A0 calls 0 cells testable while at least 10% of the cells truly hold 30 trips or more. This reproduces step 1's break of A0 inside the worlds. If it fails, the world does not carry the break.

### Leg E: our own stores, the bar-size question graded E in step 2

**What it measures.** On the 10 F198 instruments, it reads each `<SYM>_1h.csv` cache file from the live tree (`date,value`; the 1h file, not resampled). It runs each family in `TURNOVER` that is also in `run_specifications.GRIDS`, with its GRID candidate (`GRIDS[f][1]`), its `SINGLE` function and `WARMUP`, exactly as F198 ran them on daily. It counts completed round trips per bar with `pilot_test.trade_unit` over the whole series. It reads no returns and no holdout boundary, and the counts are positions only.

**Clauses:**

- **E1, is C conservative at 1h?** For each instrument, take the least NONZERO completed-trips-per-bar over the families at 1h. E1 holds where that is at least 0.0012 (C's figure) on at least 8 of the 10 instruments.
  - Basis: C is a lowest plausible rate. If a family's 1h rate falls below it, C claims more trades at 1h than that family yields.
  - Materiality: 8 of 10, chosen a priori, allows one or two thin series.
  - If E1 fails, C is NOT conservative at intraday bar sizes. The finding goes to the ask as a limit on C (a per-bar-size figure would be needed), not as a reason to build again.
- **E2, recorded and not judged.** Per family, the ratio of its 1h completed-per-bar to its daily completed-per-bar (from F198's cells), as a median over instruments. This answers step 2's open question with a number. No threshold, because no source gives one.

**What the result does to the ask.** All of W1, W2, P1 and P2 holding is required for leg S to support C. A failed plant makes the gate unsound, and that is reported as such. Leg E bounds where C is honest, whichever way it reads. Nothing about these clauses changes after the gate is written (R3).

## 5. Step 4b: results of the pre-registration (b18f2e6e): leg S holds in every seed, and E1 FAILS

The gate `scripts/mc_cl895_1_gate_prior.py` was committed alone at c8e8dbe3 (blob f8ce8f4f) and run unchanged on seeds 8951, 89512 and fresh 202611209. Record: `artifacts/cl895_1_gate_prior/step4_run1.json`. No clause, threshold or world was changed after the run.

| Clause | Verdict | Measured (seeds 8951 / 89512 / 202611209) |
|---|---|---|
| W1 unit | HOLDS | median estimate / true: C 1.01 / 0.99 / 0.99; SQ 2.02 / 1.98 / 1.97 |
| W2 false testability | HOLDS | share of cells called testable that hold fewer than 30: C 0.018 / 0.015 / 0.025; SQ 0.140 / 0.117 / 0.105 |
| P1 reversal plant | FIRES as required | the guard flagged 400 of 400 reversing families in each seed and 0 of the base families; C's median there 0.51 / 0.50 / 0.50 |
| P2 zero plant | FIRES as required | A0 called 0 cells testable while 23.7% / 26.8% / 24.0% truly held 30 trips or more |
| E1 C conservative at 1h | **FAILS** | 3 of 10 instruments hold (MSFT, XOM, EURUSD); 8 were needed |

A is indistinguishable from C in every base seed (same estimate ratio and same false-testable share), as step 1's F4 predicted.

**E1, why it fails.** The least nonzero completed-trips-per-bar at 1h is set by:

- `dead_cat` on AMD (0.00009), BTC (0.00004), ETH (0.00007) and XRP (0.00008);
- `martingale_dca` on SPY (0.00026) and ISUS (0.00058);
- `log_corridor` elsewhere, at 0.00103 (AAPL, just under 0.0012) to 0.00129.

E2 (recorded) separates two kinds of family:

- **Bar-counted families** transfer. Their parameters are counted in bars, and their 1h-over-daily rate is 0.87 to 1.24. That covers `log_corridor` 1.16, `ts_momentum` 1.14, `rsi_reversion` 1.24, `macd` 0.96 and the rest.
- **Calendar-defined families** do not. Their rule is defined by the day or the event, so on 1h bars they trade 8 to 100 times less often per bar: `dead_cat` 0.01, `martingale_dca` 0.10, `seasonality` 0.12, `opex_week` 0.12.
- **Four families complete no trip on 1h at all:** `abnormal_day_momentum`, `abnormal_rise_fx`, `intraday_momentum` and `nr7_close`.

**What the results do to the ask, as pre-registered.** The pre-registration said a failed E1 *"goes to the ask as a limit on C (a per-bar-size figure would be needed), not as a reason to build again"*. So:

1. **On daily bars, C is supported.** The unit error is removed (W1), false testability falls from 10.5–14.0% to 1.5–2.5% (W2), and the guard the build owes catches a reversing family (P1).
2. **On intraday bars, C is NOT conservative.** At 1h the cross-family minimum belongs to a calendar family, not to `log_corridor`, and is up to 30 times below C's figure. 3,212 of the store's 4,213 records are intraday.
   - SQ was not conservative there either: its 0.0024 is twice C's.
   - So C still strictly improves on SQ at 1h; it does not reach the conservatism the record claims.
   - The record text must not say *"conservative across families"* for an intraday record under C. The build states the limit on the record instead.
3. **The honest scope of the recommendation.** Recommended: **C, with the three parts of section 3.2, and a fourth: the record states that the figure is measured on daily bars and is not conservative for intraday records** (E1, measured).
   - A per-bar-size figure is a NEW measured table, the shape step 1 broke for A. It is not built here and not asked for here.
   - It is named as the open limit, so that a later ruling can ask it with its own four steps.
4. **Nothing moves a verdict.** Step 1 F3 still stands, so the stakes of this ruling are the truth of a record, not any verdict.
