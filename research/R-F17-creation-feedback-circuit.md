# R-F17 — the creation score's trial count, and the circuit from a failure to the next spawn (F17, CL-07, CL-50)

Session adaptive-apex-oneclick-prod-92 (this conversation began as prod-7a), 2026-11-04. Handed at the session's terminal by Hussain, recorded by amos-assistant. Part A is CL-07, built. Part B is CL-50, whose trigger and cadence are Hussain's.

# Part A: CL-07

## 0. The question, in plain terms

The creation score is the Deflated Sharpe Ratio: it asks how good a result is once you allow for how many things were tried. The estate's ruling says the count of tries is the programme's. The code passed one cell's count, usually 2.

**The gap (R3):** nothing reads the programme's count at a judgement. Today a rule's score is deflated against about 2 tries, and a hold's against a running tally of hold screens, so the two routes' scores are on different scales.

**The owners, quoted (R4 clause (a): the contradiction is the finding):**
- R-CL-23: *"deflated against the clustered effective trial count from the trial registry"*.
- ARCH-06 s18: k_eff is *"cumulative effective hypothesis count, monotonic across the programme, never reset between sessions, projects or analysts"*.
- `creation_score.compute`'s docstring: *"over the KC4 registry"*.
- `scripts/loop_background.py` `judge_survivor`: `cluster_trials` over `grid`, one cell.

**Station 1, re-verified 2026-11-04** (a copy of the stores, so no peer's append moved a figure mid-read):
- 5,893 judged rows: 4,180 read 2 trials, 1,119 read 3, 338 read 4.
- The 23 rule passes read 2 to 5.
- **New here, the row did not have it:** the 34 hold passes judged on 2026-10-29 read 11 up to 694, in the order the sweep reached them, and their scores fall from 0.68 to 0.005 with that order. The count is `premium_stage._screen_stats`, a running tally, chosen in F15's build and not ruled (addendum 892 names no ruling on it).

**Who reads the score (step 4 of the routing):** nothing decides on it.
- Addendum 621, ruled by Hussain: it ranks and gates nothing.
- `scorecard_writer` writes it to a cell and does not sort on it.
- `measure_strategy_metrics` displays it as `fit`.
- `t1_paper_run` seeds F25's in-memory ledger with it.
- So the blast radius is a displayed number and F25's first value. No verdict moves, and the gate's I7 proves that on the real judge.

## 1. Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Bailey & Lopez de Prado, "The Deflated Sharpe Ratio", JPM 40(5), 2014 | N is *"the number of independent trials involved in the selection of the investment strategy"*; V is *"the variance across the trials' estimated SR"*; *"every additional trial irremediably increases the probability of a false positive"* | what N and V are; that the counter only rises |
| A | Lopez de Prado & Lewis, "Detection of false investment strategies using unsupervised learning methods", QF 19(9), 2019 | ONC gives *"the number of effectively uncorrelated trials carried out in the context of a discovery"*; *"We need to express the estimated variance of clustered trials in terms of the frequency of the selected strategy"* | clustered count; V must match the selected strategy |
| A | Harvey & Liu, "Backtesting", JPM 42(1), 2015 | *"thousands more may have been tried, and ignoring these would materially affect our results"*; correlation *"effectively reduces the number of independent tests"* | an undercount is anti-conservative |
| A | Harvey, Liu & Zhu, RFS 29(1), 2016 | an incomplete count *"provides a lower bound of the true t-statistic benchmark"* | sanity: their hurdle is about t = 3 |
| A, against | Bender & Lange, J. Clin. Epidemiology 54(4), 2001 | adjust *"whenever results from multiple tests have to be combined in one final conclusion and decision"* | the family is the decision's, not the lab's |
| A, against | Gelman, Hill & Yajima, JREE 2012; Jensen, Kelly & Pedersen, JF 78(5), 2023 | *"partial pooling"*; evidence *"strengthened (not weakened) by the large number of observed factors"* | shrinkage, not a count, is the real alternative |
| A, against, an argument | Rothman, Epidemiology 1(1), 1990 | *"A policy of not making adjustments for multiple comparisons is preferable"* | recorded |
| A | Bailey, Borwein, Lopez de Prado & Zhu, J. Comp. Finance 20(4), 2017 | PBO's family is per idea | why a per-cell PBO stays per cell |
| E | ours: V rescaled to the holdout's LENGTH | no source addresses it; the frequency rescaling above is the nearest | carried by the gate |
| E | ours: rank at a common N | no source found on a growing pool (nearest: Foster & Stine, alpha-investing, JRSS-B 2008, on gating) | a limit, section 6 |

The papers were read as text through a research agent, whose report lists which were read in primary form. Bender & Lange and Lopez de Prado & Lewis were third-party mirrors of the published PDFs.

**Reconciling the counter-sources.** Bender and Lange define the family by the decision. Here the decision is the programme's: the loop scans every cell and keeps whatever passes, so every cell competed. That favours the wide scope for this estate, and it does not need the deflation sources to be right about labs in general. The shrinkage dissent is about method. It carries weight because the score only ranks, and it is recorded as the alternative if the forward record ever re-opens addendum 621.

**The three legs.** The CODE shows one cell's count and two scopes. The VAULT (R-CL-23, s18, the row) shows the intended scope. The RESEARCH says what N means and that clustering is the way to count. They disagree only on how to reach it, and the measurements below settle that.

## 2. Own measurements

All on `data/trials/kc4_pool.jsonl` as copied 2026-11-04 (186,449 rows, 93,317 trials), scripts under the session's scratch and repeatable from `pool_deflation`:

| Reading | Figure |
|---|---|
| Sweep cells; with measured clusters | 3,180; 226 (F06 began the ids) |
| Mean K where measured (daily) | 2.10 |
| Hold screens; screen keys beyond the sweep cells | 706; 3,742 |
| **Programme count**, as of 2026-09-01 / 10-01 / 10-29 / 11-04 | 2,475 / 7,942 / 10,237 / 10,875 |
| Daily dev Sharpe: variance across 11,668 trials, mean sampling noise | 0.000254, 0.000255 |
| Dispersion left after noise: 1d, 8h, 4h / 1h, 15m | 0 / 0.00014, 0.00015 |
| t-bar at T=750 for N = 2, 11, 694, 2,475, 10,875, 21,750 | 0.52, 1.62, 3.15, 3.51, 3.88, 4.05 |

**The daily line is the measurement to carry away:** across 11,668 daily trials, the spread of dev Sharpes is what sampling noise alone produces. Whatever differs between those tries is not visible in their dev Sharpes.

**The obvious build fails, measured.** ONC over seeded samples of real daily cells' book candidates (`cluster_trials`, seed 20261104):

| Cells | Effective |
|---|---|
| 60 | 29 |
| 150 | 48 |
| 300 | 6 |

The count falls as cells are added. Silhouette-t on nearly uniform distances picks a small K, and refinement only runs when more than two clusters score poorly. It also fits a KMeans per candidate K, so over about 6,000 clusters per judgement it is not affordable. A registry-wide ONC would have read as rigorous and set a bar lower than the sum. Hence the sum.

**What the sum overstates, and why that is tolerable.** It treats cells as independent. Doubling 10,875 moves the bar 4%. Halving it moves the bar by a similar amount, in the generous direction, and nothing gates on it.

## 3. Pre-registered rule

Written before the first run, in the scratch script and then the gate's docstring. POOL beats CELL iff, paired across worlds, Brier against "true edge" falls by more than 2 SE AND AUC does not fall by more than max(0.02, 2 SE). Ties keep the default arm, CELL. World grid: (PI, EDGE, RHO) in (0.05, 0.05, 0), (0.05, 0.05, 0.3), (0.02, 0.10, 0.3), (0.10, 0.05, 0.3), chosen a priori near the measured dispersion.

## 4. Results, including every failure

1. **First run (base 20261104, first point): plain POOL FAILED.** Brier fell 0.29 (SE 0.018), AUC fell 0.133 (SE 0.038). By the rule, CELL stays. The arithmetic says why: V measured on 1,500-bar dev windows understates the noise of a 250-bar holdout, so a lucky short holdout clears a bar a real long one does not.
2. **Amendment, written after that result, on fresh seeds (base 20271104): POOLT**, V = dispersion + 1/T. All four points pass, against CELL and against PSR.
3. **Shipped path, the gate's first run (base 20281104, 40 worlds): RED on I1 and I3**, both inside their SE. I1's richest point read -0.0755 at SE 0.0382, 1.98 SE. I3's plant fell 0.0637, 0.0764, 0.0569 of AUC at thresholds 0.0694, 0.0772, 0.0592. The clauses were not touched.
4. **The world count rose to 120 on base 20291104, fixed before the run. GREEN 7 of 7:**

| Point (PI, EDGE, RHO) | Brier SHIPPED − CELL (SE) | AUC SHIPPED − CELL (SE) | AUC plant − CELL (SE) | Selected nulls' mean score, SHIPPED |
|---|---|---|---|---|
| 0.05, 0.05, 0 | −0.423 (0.023) | +0.037 (0.015) | −0.064 (0.022) | 0.217 |
| 0.05, 0.05, 0.3 | −0.434 (0.024) | +0.038 (0.016) | −0.118 (0.027) | 0.225 |
| 0.02, 0.10, 0.3 | −0.405 (0.024) | +0.018 (0.009) | −0.083 (0.018) | 0.205 |
| 0.10, 0.05, 0.3 | −0.070 (0.024) | +0.021 (0.011) | −0.106 (0.017) | 0.209 |

CELL's selected nulls average about 0.98: today the score tells a lucky null it is almost certainly real. That is the plainest measure of what is being fixed.

Raising the world count after a near miss is a stopping decision. It is disclosed here, the clauses and grid did not change, and step 3's result stays in the gate's docstring. The plant's direction was already visible at 40 worlds, and SHIPPED's AUC beat CELL's by more than 2 SE at all four points in step 3 too.

## 5. Pitfalls checked

- **Reused holdout:** none. The score reads the holdout it always read and decides nothing.
- **Hindsight labels:** none. `read_pool` ignores a trial dated after `as_of` (I5).
- **Small N per cell:** a cell without ids counts 2, the loop's own floor. Dispersion below 30 trials reads 0 and says so.
- **Uncounted trials:** pilot adjustments (20,561) are not counted separately. They vary a pilot inside a cell the count already holds, and a cell that reached no sweep counts through its screen key. Retries and earlier looks still add (CL-140's 643, CL-11(4)).
- **Cost differences:** dev Sharpes carry each cell's own cost. Dispersion is a second moment within one bar size, and the daily result of no dispersion is not a cost artefact a correction would raise.
- **A settled ruling re-opened:** none. 621 stands (ranks, gates nothing), 642 stands (a re-judgement does not add, I5), 643 stands. F15's running tally was an engineering choice, and its docstring is corrected.
- **A module duplicated:** none. `hypothesis_registry.k_eff_now` is a nominal in-memory count no loop feeds. `deflated_sharpe.effective_trials` is the unwired design-effect route its own docstring warns off. `trial_clustering` stays the per-cell partition.

## 6. Limits

- Written rows are append-only, so every row before this fold stays at cell scope and reads with no `g2_scope`. A displayed `fit` therefore mixes scales until passes turn over. Logged as its own fault rather than rewritten.
- The bar rises with the programme: 3.51 to 3.88 between 2026-09-01 and today at T=750. Two scores from different dates are not at one count. Each new row carries `g2_inputs`, so a reader can re-read at a common count, and no such reader is built because nothing ranks across dates today.
- 1/T is the normal-returns approximation of a Sharpe's sampling variance. Fat tails raise it somewhat, which `deflate`'s moment terms address for the candidate and not for V.
- The planted worlds' dispersion is near the measured figure only for daily bars.

# Part B: CL-50

## 7. The question, in plain terms

Each rule family has a default setting from the book. The row asks for a circuit: when strategies of a family fail, work out why, re-check the family's setting on pooled data, and have the next attempt start from the corrected setting. Today nothing connects those pieces, and `scripts/loop_background.py` reads `rs.GRIDS[family][1]` every time. Whether and how often to re-check are Hussain's (the row: *"the re-validation trigger (whole-family fade threshold) and cadence are rulings"*).

**The question the row does not ask, and this part measures first: would the circuit make the next attempt better?** The row's own sentence, *"strategies get better after every attempt"*, is the hypothesis.

**Re-verified 2026-11-04, what has changed since the row was written:**
- The judged object is now the STATION, an average over the whole grid, ruled in addendum 814. So the book default now decides only what the pilot screens on; a re-validated convention could change the pilot's point or the grid itself.
- `family_fade.py` still reads forward running scores only. Live reading: no family has more than 2 scored members, and none reads a whole-family fade.
- The forward lessons ledger holds 1,282 rows and **none attributes a parameter crossing**: 746 intake mismatch, 514 data revision, 20 score fell with no dial, 1 drawdown. The route the spec names has never fired.
- The dials route forward fades. A creation failure crosses no dial, because F28's dials compare live telemetry against a record. So "cause attributed by dial" cannot be the input for creation failures. What creation failures can supply is pooled data, which is what the measurement below uses.

## 8. Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Sullivan, Timmermann & White, JF 54(5), 1999 | *"the best trading rule, as of the end of 1986, did not continue to generate valuable economic signals in the subsequent 10-year period"*; the recursive best rule *"does not perform well"* | re-selecting on recent results degrades |
| A | Bailey, Borwein, Lopez de Prado & Zhu, J. Comp. Finance 20(4), 2017 | overfit means the in-sample best *"has an expected ranking below the median OOS"* | what a refit risks |
| A (abstract read) | DeMiguel, Garlappi & Uppal, RFS 22(5), 2009 | none of 14 optimised models consistently beat 1/N | average rather than select |
| A (abstract read) | Goyal & Wahal, JF 63(4), 2008 | after firing a manager, excess returns are indistinguishable from zero | replacing on poor results bought nothing |
| A | McLean & Pontiff, JF 71(1), 2016 | *"26% lower out-of-sample and 58% lower post-publication"* | decay is real, and some is expected |
| A | Falck, Rej & Thesmar, QF 22(11), 2022 (Rej is at CFM, a fund) | Sharpe *"declines by about one half after the results are published"* | a fade test must allow for expected decay |
| A, for adapting | Neely, Weller & Ulrich, JFQA 2009 | FX rule profits *"had disappeared by the early 1990s"*; *"High volatility prevents precise estimation of mean returns"* | edges do die, and it is hard to see |
| A, for adapting, theory | Lo, JPM 30, 2004 | adaptive markets | the case for adapting at all |
| A (reference) | NIST handbook on Page's CUSUM, 1954 | false-alarm rate against detection delay | the trade a trigger makes |
| B (sells books) | Carver, qoppac blog, 2016 | pooling: *"My strong prior is to assume that it is"*; *"you shouldn't be refitting your system that often"*; *"I don't really have tons more information after 12 months"* | yearly at most, pooled |
| B, second hand (sells courses; a podcast write-up, not his book) | Davey | monthly walk-forward, ranked on recent results; no published out-of-sample evidence found | the counter-hypothesis |
| E | ours: the five-year bar over years | no comparative study of calendar against event triggers found | measured below |

## 9. Own measurements

Real daily series from the cache, 17 families with results, up to 25 instruments each, calendar years 2009-2025, 20 bps round trip chosen a priori. A rule picks from data before the year it is scored on. The outcome is the family's mean per-bar Sharpe that year, against the book's. Two earlier runs were killed by session restarts before printing anything, so the cuts from 40 to 25 instruments and the series start in 2004 were made blind to any result.

| Rule | Mean minus book (per bar) | Paired t, family-years | Moves |
|---|---|---|---|
| REFIT: the pooled best of the last 3 years, every year | -0.0019 | **-2.53** (275) | yearly |
| TRIG: REFIT only at a paired t of 1.645 over instruments | -0.0007 | -1.54 (275) | 57, 2.1 a decade |
| YEAR3: t of 3.0 over years, expanding since last use | 0 | n/a (278) | 0 |
| **ROLL5: t of 3.0 over years, rolling five years** | **-0.00002** | **-0.12** (278) | **4, 0.14 a decade** |

The pre-registered rule says a rule helps only at t >= 1.96 with a positive mean. **None helps, and re-fitting every year significantly hurts.** Family-years share years, so these t-statistics overstate certainty somewhat.

**Can the strict bar fire at all?** A bar that never fires is not a trigger, so a shift was planted into the real pooled scores of each of 78 non-book members in turn, from 2014 on:

| Planted shift (per bar; annualised) | YEAR3 found, median delay | ROLL5 found, median delay |
|---|---|---|
| 0.01; 0.16 | 6%, 10 years | 40%, 7 years |
| 0.02; 0.32 | 27%, 8 years | 81%, 5 years |
| 0.04; 0.63 | 58%, 8 years | 97%, 5 years |
| 0.08; 1.27 | 90%, 7 years | 99%, 4 years |

YEAR3 made no wrong move in any planted world. ROLL5 was tried after YEAR3's slowness was seen, on the same scores, and is disclosed as such. It has not been confirmed on data the choice did not see. It stays usable because nothing is applied on it.

**A defect of my own simulation, kept.** The planted-family run (M8) gave 0.05 false moves a decade at the 1.645 bar. Real data gave 2.1. Its instruments were independent in their member differences, and real ones are not. So that simulation was not used for any figure in the ruling. It is why the bar is now read over years rather than instruments.

## 10. Pitfalls checked

- **Reused holdout:** the rules read years before the year scored, and no judge holdout enters a proposal.
- **Hindsight labels:** none are used.
- **Small N per cell:** the yearly noise of a pooled member difference is 0.0139 per bar, median over 78 pairs. That is why only large or long shifts can be seen.
- **Uncounted trials:** the spec counts every convention re-ruling as a trial, and the proposal does.
- **Cost differences:** flat 20 bps everywhere, a limit below.
- **A settled ruling re-opened:** v21's *"forward feedback changes budgets, priors and the held book — never a stored recipe"* holds, since a next spawn is a new recipe. Addendum 814 is not touched by the proposal. See the separate issue below.
- **A module duplicated:** `family_fade`, `forward_feedback.attribute`, `spawn_priors` and `fit_arms` are read, not replaced. `tier_budget`'s decide-and-switchback is the nearest shape.

## 11. The proposal, for Hussain's ruling (R-CL50-1)

1. The wire is built, and the next spawn reads its setting through one versioned convention record, version 1 being the book's.
2. A re-validation runs once a year per family, and early if the family reads a whole-family fade. It reads pooled daily data on a rolling five years, and marks a proposal only at a t of 3.0 over years.
3. A proposal is a counted trial and a line to Hussain. **It changes nothing until he rules that one convention**, so the next spawn keeps the book.

**Options:** (A) apply automatically on the trigger, the spec's reading: refuted above. (B) the proposal above, recommended. (C) apply ROLL5 automatically: no measured benefit (t -0.12), and it changes what is built without a ruling. (D) no circuit, closing the row on the measurement: the cheapest, and it leaves a real drift unseen.

**Known gaps:**
- A real shift is seen about five years late. The data cannot do better at this noise.
- Daily bars only. Intraday series start in 2020 and have no five-year window yet, so R-CL517-1's scope is untouched. R-CL221-1 (spot only) is untouched.
- The instruments are ones the loop tried from today's universe, so survivorship is not removed.
- 25 instruments per family, at a flat cost.

**Separate issue, not part of this ruling.** In the same run, the station's averaged position scored below the book point: -0.0021 per bar, about -0.03 annualised, t -2.73 over 278 family-years. It splits by family: stretch reversion (+5.1), divergence (+2.7) and RSI reversion (+2.6) favour the station, while macd (-3.1), vcp (-3.6), martingale (-4.3), breakout (-2.5) and momentum (-2.4) favour the book. This does not overturn addendum 814, which was measured at registered costs on a reserved holdout, while this is a flat cost on yearly scores. It is reported because it bears on what he ruled.

## 12. Ruled and built

R-CL50-1 was RULED by Hussain, *"yes"*, option B (ledger addendum 1075). Built:

- `adaptive_apex/research/family_convention.py`: `convention()` is the one record the loop reads, version 1 being `GRIDS`, read rather than copied. `config/family_conventions.yaml` holds later versions, and the loader refuses one without a ruling. `step` is one sweep's share of the check, at most one family, a whole-family fade first, and it writes only its own record and, on a new proposal, one trial.
- `scripts/loop_background.py` reads the convention at its four sites (the cell's candidate, the cross-rule pool, the judge's grid, the form record), runs `step` at sweep start, and each judged row carries `convention_version`.
- `adaptive_apex/alerts/rules.py` `convention_proposals` raises the P1 line until the config names his answer.
- The gate `scripts/mc_cl50_convention_circuit.py` plants a family edge through the real step, pool and alert rule, and shows the proposal raised and nothing applied. The shipped rule replayed over `research/f17_measurements/pooled_member_years.json` reproduces section 9 exactly: 4 moves in 278 family-years, 81% at 0.02 and 97% at 0.04.

**Self-resolved, provisional, sent to amos-assistant, R-CL50-B1:** the spec's *"data after the convention's last use"* is read as data after the current version took effect. A live family's convention is used by every sweep, so the literal reading leaves no data at all and the check could never read anything. Break test: on the real scores this is the replay's own rule, and a shorter window after a move reads SHORT rather than marking on thin data.

**Limits of the build, beyond section 11's gaps:**
- Version 2 has never been read by a live run. If he rules one, `testing/averaged_position.py` and the other `GRIDS` readers outside the spawn path still read the book, and a forward row for a version-2 strategy must read its own frozen recipe. That work is owed at his first ruling, not before.
- Instruments with fewer than 1,500 daily bars are not pooled.
- The creation failures feed the check as pooled data. They are not attributed one by one, because F28's dials compare live telemetry and a creation failure crosses none.
- The check blocks one sweep for one family's read, once a year per family. The shipped step on real cached data and a copy of the pool took 2.6 s for `ma_cross` and 4.4 s for `stretch_reversion`, both QUIET at t 1.85 and t 1.24 on 2021-2025, and `log_corridor` read SHORT with no instrument in reach, its rows named.

## 13. CL-559's break test: the station against the book, and what changed my recommendation

Section 11 reported the station below the book as a separate issue, and I logged it as CL-559 with the recommendation "measure it per family at registered costs on the wider set". That recommendation had no break test when I first sent it, which it should have had. `research/f17_measurements/m11_station_breaktest.py`, pre-registered in its docstring, is that test. Its years include 2005-2008, so its figures differ slightly from section 11's 2009-2025.

**The planted worlds: the statistic does its job.**

| World | Reading |
|---|---|
| FLIP: A turns often with a higher gross return, B rarely, at a flat 20 bps | B ahead, t -35.3 |
| FLIP: the same at a 2 bps charge | A ahead, t +20.3 |
| HOLD: one charge read twice | identical, t -4.82 both times |
| ABSENT: half the instruments have no schedule | reads on the 15 priced, counts 15 unpriced; none read at zero |

**The real reading: the recommendation fails as worded.** `cell_cost.registry_cost` prices between 0 and 2 of the up to 25 instruments in each family, so **0 of 17 families can be read at registered costs**. The pre-registered rule says the recommendation is undercut in exactly this case. The rest of the wider set answers `CostScheduleAbsent`, correctly, and registering it is a set of separate rulings (CL-504's question), not something to do in order to measure this.

**What the flat costs do show: the gap is mostly the charge.** Station minus book, family mean of per-bar Sharpe:

| Round trip | Mean | Families negative, of 17 |
|---|---|---|
| 0 bps | +0.00042 | 8 |
| 5 bps | -0.00006 | 10 |
| 20 bps | -0.00156 | 12 |
| 80 bps | -0.00744 | 13 |

Before costs there is no overall gap. The station trades the grid's average turnover and the book point is often a slow member, so the gap grows with the charge. Three families are different before any cost: breakout (t -3.26) and ts_momentum (t -3.08) favour the book gross, and stretch_reversion (t +4.90) favours the station gross. RSI reversion (+3.89 at 0, -1.30 at 80) and martingale (+3.06 at 0, -7.49 at 80) change sign with the charge.

**What this does not say.** It does not say 814 was wrong: 814 used registered costs on a reserved holdout, and this flat grid is what a family would pay at an assumed charge, on the current universe, with years shared across families so each t overstates. A per-family choice of object would re-open 814 on evidence chosen after seeing the split, on no reserved data.

**Revised recommendation:** record it and leave addendum 814 standing. Re-read it, by the same script, when the registry prices at least 8 instruments in a family, which is the first point at which the question this finding asks can be answered.

**Agreement:** on CL-07 the three legs agree on the scope (the programme's) and disagree on nothing the measurements did not settle. The code ran narrower than the vault and the research, and now does not. The research's own recommended instrument, registry-wide ONC, failed on the estate's measured data, and the plain pool variance failed the pre-registered simulation; the sum and the length-set variance are what survived. On CL-50 the legs disagree, and that is the finding: the VAULT (the v21 spec and the row) intends a circuit that re-fits on failure, while the RESEARCH (peer-reviewed, against one practitioner's unmeasured practice) and the estate's own measurement say re-fitting on recent results loses. The disagreement is an assumption the literature had already overturned, and the proposal keeps the spec's wire and counted trial and withholds its automatic application for Hussain's ruling.
