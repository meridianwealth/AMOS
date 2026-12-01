# R-CL978: the forward expectation's walk-forward test is still the development figure (F184-FORWARD-EXPECTATION-BASIS)

- **Session:** A6, worktree wt-A6, 2026-11-20.
- **Row:** CL-978 (K05, F184), logged by amos-assistant from live-review batch 6 (vault 07b04a90, door lines 9f1417bf), marked needs-a-ruling: no.
- **Read at:** HEAD f24c219f.

- **State of this note:** IN PROGRESS, before step 1's results (the marker above admits the note under CL-863 while the four steps run). The route, the differential and the classification are done. The four steps (options, research, recommendation, gate) are owed, and nothing is built.

## Route (R4)

**The claim:** `adaptive_apex/research/forward_expectation.py` `Figures.parts` line 136 sets `"walk_forward": self.dev - g`, and line 242 records `"carried_as": {"walk_forward": "dev (the gate's wf = dev)"}`. Since CL-697, though, every judged row carries a measured walk-forward reading, so one of Hussain's five tests is the in-sample development figure counted twice.

**Step 2 (the failing thing's own docstring), and the gate it ships:** `scripts/mc_rl023_forward_expectation.py` line 19 says: *"wf: the walk-forward fold mean: folds INSIDE dev with parameters chosen on all of dev, so its mean is the dev figure (recorded as such)"*. Line 123 has `wf = dev.copy()`. A7's research (`research/R-L023-forward-expectation.md` §1) says the same: *"walk-forward folds: inside dev, with parameters chosen on all of dev, so in-sample."* So "wf = dev" was a TRUE modelling of the walk-forward as it ran on 2026-11-16, not a shortcut.

**Step 3 (provenance and its scope):** CL-697 (F176, RULED f5c169cc) changed the fact the model stood on. The walk-forward now REFITS per fold on its training span only (`adaptive_apex/research/fold_refit.py`, `READING = "walk_forward_refit_plus_holdout"`), with purge and embargo at the maximum holding period. Its fold test windows are now out-of-sample to the selection that traded them. The basis of `wf = dev` has expired. This is the overturned-assumption cause of addendum 411.

**Step 4 (who consumes the value):** `expectation()` writes `eb_hc` into the forward judge's verdicts as T1's forward expectation. The stop-out basis stays frozen (`forward_judge.STOPOUT_BASIS`), and the prediction of record (CL-722 P1, RULED (a)) is the first `measured` verdict row. **No decision reads it today.** But each new strategy's prediction of record is fixed by the figure written now.

**Step 5 (the store that records what happened):** measured on the live judged stores (`forward_expectation.judged_rows`, read only, 2026-11-20 ~18:50Z):
- 6,933 judged rows; 69 carry `sample_reading.reading == "walk_forward_refit_plus_holdout"`; 66 of those carry dev, holdout and a replay (`figures` state `measured`).
- **What the recorded reading IS:** `scripts/loop_background.py` around line 2731 sets `_sample_reading["sharpe_per_bar"] = sharpe(_wr)`, where `_wr = list(_rr.returns)` is the walk-forward out-of-sample returns PLUS the holdout returns, concatenated (`fold_refit.refit_reading`; the record carries `oos_bars` and `holdout_bars` separately). It is per bar, not annualised. **A walk-forward-only Sharpe is not recorded.**
- Medians over the 66, annualised by `sqrt(bars_per_year)`: dev 0.27, walk-forward plus holdout 0.11, holdout -0.04. In two rows `oos_bars = 0` (no fold read), so the reading there is the holdout alone.

**The step that answered:** steps 2 and 3 together. The defect claim survives: the figure's basis expired when CL-697 landed.

**Clause (a), a contradiction between two owners IS the finding.**
- The register row says **needs-a-ruling: no**.
- The ledger says EB_HC is a RULED estimator: *"CL-722 RULED by Hussain, 'a': R-L02-3's option (a), EB_HC as T1's expectation and stop-out basis"* (dated note under addendum 1222). Addendum 1260 BUILT it *"as R-L02-3 (a) ruled"*. The ruled EB_HC is the GATED one, and the gate built `wf = dev`.
- EB_HC's own variance term encodes that: `c_dev = (2 + n_dev/n)/5` counts the dev noise TWICE (dev and wf) and once more through full history. A real walk-forward carries different noise and a different selection bias, so `v`, and with it the shrinkage, changes too. Changing the input is therefore not a transcription: it changes the estimator that was ruled.

## Differential

- **G1: the input is stale; the estimator is right.** Replace `wf` with a walk-forward-only Sharpe, keep `v`. Against: `v` is derived from wf = dev, so the shrinkage would be mis-sized. This is rejected as a whole fix; it is one leg of G2.
- **G2 (taken): the estimator's walk-forward leg, and its noise model, both rest on an expired fact.** A fix needs:
  - (i) a walk-forward-only reading on the row (not recorded today);
  - (ii) EB_HC's `v` re-derived for the new noise structure: the walk-forward's test bars lie inside the dev span (they share market noise with dev) but were traded by fold-selected variants, so they carry no selection on their own window;
  - (iii) a re-gate: A7's gate world gains a real walk-forward. EB_HC with it must be scored against EB_HC with wf = dev and against the other candidates, on MAIN, SPARSE, NOBOUNCE and DECAY.
- **G3 (rejected): use the recorded `sharpe_per_bar` as the walk-forward.** It is walk-forward PLUS holdout. As a fifth test it would count the holdout's noise a third time (holdout, full history and this), which is the same defect moved from dev to the holdout.
- **G4 (rejected): leave it, and correct the docstring.** "the gate's wf = dev" would stay true of the GATE but false of the system, and the row records it as a defect for that reason.

## Classification

**Engineering in substance, but it re-opens a settled ruling.** The change alters the ruled estimator EB_HC (R-L02-3 (a), CL-722): both its fifth input and its variance. The break-test's item *"a settled ruling it re-opens"* applies, and FIX_DRILL step 6 parks such a change for the sitting. So this goes as an ASK (four steps, `R-CL978-1`), not a silent build. Things that lower the stakes, stated for the ask:
- the expectation reaches no decision today (the stop-out basis is frozen);
- the change touches no money, order, universe or compliance;
- it may qualify as a provisional build under ledger 0766b79b; that is the assistant's and Hussain's call, and this note does not decide it.

## Pre-mortem (for any build that follows)

1. The walk-forward-only Sharpe, reconstructed from the concatenated reading and the holdout, is biased. It is recorded rather than reconstructed for exactly that reason.
2. Rows read before the build (holdout-only readings, or `oos_bars = 0`) need a declared fallback. Without one, `figures` silently mixes two definitions of the fifth test.
3. The re-gate shows the real walk-forward does not beat wf = dev in some world (it is noisier with few folds). Then that is the finding, recorded, and the recommendation may be to drop the fifth test's weight rather than swap it.
4. Predictions of record already written stay as they were (P1). The change applies to new verdict rows only, and the version string must change so a reader can tell them apart.

## Owed next (the four steps, in order, each committed alone)

1. **Step 1: options, each broken on our stores.** At least: (a) the walk-forward-only Sharpe recorded and EB_HC re-derived; (b) four tests (drop wf); (c) the concatenated reading used, with the holdout's weight corrected; (d) keep wf = dev and say so in the record.
2. **Step 2: research at the breaks, graded.** Walk-forward versus in-sample as forecasts of out-of-sample Sharpe (Bailey, Borwein, Lopez de Prado and Zhu on backtest overfitting; Lopez de Prado on purged walk-forward; at least one source arguing that walk-forward adds little over a single holdout).
3. **Step 3: a recommendation.**
4. **Step 4: a pre-registration, then the gate,** extending A7's world with a refit walk-forward (each fold's variant chosen on its training bars, read on its test bars inside dev), scored on all four worlds at fixed and fresh seeds.

## 1. Step 1 — every option broken alone on our stores

Session A6, 2026-11-30, at 0708476d. Measured with `research/measure_rcl978_1_options.py` on the live
judged rows, read only. That script is committed with this step, and it measures; it decides nothing.

**The stores, now:**
- 7,067 judged rows. 203 of them carry the replay that `figures` needs (the measured state).
- All 203 carry `sample_reading.reading == "walk_forward_refit_plus_holdout"`. On 2026-11-20 it was
  69 of 6,933.
- Taking the earliest measured row per strategy (the cells EB_HC's prior is fitted on) gives 183
  cells. 27 of them read `oos_bars = 0`, so their reading is the holdout alone.
- **A walk-forward-ONLY Sharpe is recorded on 0 rows.** `sample_reading` carries only the
  concatenation of walk-forward and holdout returns (route step 5).

**The options, each against (d) as shipped, over the 183 cells.** Same prior fit (moments,
`fit_prior`'s rule), same conversion.

| Option | Prior m | tau2 | eb_hc median [IQR] | Cells > 0 | Cells moving > 0.1 vs (d) | Sign flips vs (d) | Spearman vs (d) |
|---|---|---|---|---|---|---|---|
| (d) wf = dev, as shipped | 0.298 | 0.134 | 0.290 [0.148, 0.382] | 159 | — | — | — |
| (b) four tests (wf dropped, v re-weighted) | 0.240 | 0.449 | 0.215 [-0.064, 0.489] | 124 | 120 | 35 | 0.962 |
| (c) wf := the recorded wf+holdout reading | 0.233 | 0.0145 | 0.232 [0.210, 0.244] | 183 | 103 | 24 | 0.946 |
| (a) wf := a walk-forward-only Sharpe | not computable: recorded on 0 rows | | | | | | |

**(d) Keep wf = dev, and say so in the record.**
- **Broken:** it counts the in-sample figure twice (2 of 5 weights).
- On our cells, its prior mean (0.298) is the highest of the three options, and it reads 159 of 183
  cells positive.
- The development Sharpe is the figure most inflated by selection. On the 66 rows of 2026-11-20 the
  medians were dev 0.27, wf+holdout 0.11 and holdout -0.04 (route step 5).
- So (d) holds every new strategy's prediction of record nearer its in-sample figure than the
  measured out-of-sample readings support.
- Its basis expired with CL-697 (route step 3).
- **Holds where:** it re-opens nothing ruled. Today it reaches no decision (route step 4).

**(b) Drop the walk-forward test (four tests).**
- **Broken:** it moves 120 of 183 cells by more than 0.1 and flips the sign of 35.
- It changes the estimator that R-L02-3 (a) ruled, both its tests and its v. That is the settled
  ruling it re-opens, and it is an ask, not a build.
- Its larger tau2 (0.449 against 0.134) shrinks less, so the spread of expectations triples (IQR
  0.55 against 0.23).
- **Holds where:** it uses only figures the rows already carry, and no test is double-counted.

**(c) Use the recorded wf+holdout reading as the walk-forward.**
- **Broken:** the reading contains the holdout's own bars, so the holdout's noise enters H three
  times (holdout, full history, this).
- Carried in v, that collapses tau2 to 0.0145. Every cell is then shrunk to about 0.23 (IQR 0.034),
  and all 183 read positive, which erases the differences between strategies that the estimator
  exists to rank.
- In 27 cells the "walk-forward" is the holdout alone (`oos_bars = 0`).
- This is G3 of the differential, measured.
- **Holds where:** nothing.

**(a) Record a walk-forward-ONLY Sharpe and re-derive EB_HC.**
- **Broken today:** the figure does not exist on any row.
- It needs a change to `scripts/loop_background.py`'s reading (`fold_refit.refit_reading` keeps
  the walk-forward returns before they are concatenated), and new rows to accumulate.
- It needs v re-derived for a reading whose bars lie inside dev but were traded by fold-selected
  variants.
- And it needs a re-gate (differential G2 (iii)).
- Until enough rows carry it, the fifth test needs a declared fallback for older rows (pre-mortem
  2).
- **Holds where:** it is the only option that gives the fifth test the meaning Hussain's five tests
  give it.

**What step 1 settles.**
- (c) is dropped: it cannot be made honest, by the break-test's own rule.
- (d) is the do-nothing baseline, and it is measured as biased toward in-sample.
- (a) and (b) are the live candidates. (a) costs a build plus accumulation time; (b) is available now.
- A combination is the obvious refinement for step 3: (b) now, and (a) when its rows exist.
- The size of the bias in (d) against a TRUE walk-forward cannot be measured on our stores, because
  (a)'s figure is absent (R4 (c): an absence of measurement places no bound). That needs step 4's
  simulation.

## 2. Step 2 — the sources, fetched and quoted in full text

A research leg of session A6 fetched these on 2026-11-30. Every quote below is from a full text
fetched in this run. Grades follow addendum 411: **A** peer-reviewed and replicated; **B**
practitioner-measured and self-published, with the seller named; **C** marketing or anecdote;
**E** worth pre-registering.

| Grade | Source | Used |
|---|---|---|
| A | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", *J. Computational Finance* 20(4), 2017, escholarship.org qt4w1110bb | yes |
| A | Harvey & Liu, "Backtesting", *J. Portfolio Management*, Fall 2015, 13-28, people.duke.edu/~charvey (graded B elsewhere in our records, see 2.4) | yes |
| B | Wiecki, Campbell, Lent & Stauth, "All that glitters is not gold", SSRN 2745220, 2016 (Quantopian sold the platform the strategies ran on, and allocated capital from it) | yes |
| A | Efron, "Tweedie's Formula and Selection Bias", *JASA* 106, 2011 | yes |
| A | Valassi & Chierici, "Information and treatment of unknown correlations in the combination of measurements using the BLUE method", *Eur. Phys. J. C*, arXiv 1307.4003 (100k of 141k characters read) | yes |
| B | Rej, Seager & Bouchaud, "How should you discount your backtest PnL?", arXiv 1902.01802, 2019 (Capital Fund Management sells fund management) | yes |
| C | Palomar, *Portfolio Optimization*, §8.4, Cambridge UP online edition (the author's stated opinion, no measurement) | yes |
| C | Nguyet, Chan & Anh (AlgoXpert Lab), arXiv 2603.09219, 2026 (a vendor lab; one case, no significance test) | yes |
| — | Suhonen, Lennkh & Perez 2017 (alphaarchitect returned 403; its figures reached us second-hand) | **NOT USED** |
| — | López de Prado, *AFML* ch. 11-12 (O'Reilly returned 403) | **NOT USED** |
| — | Arian et al., *Knowledge-Based Systems* 2024 (SSRN returned 403; only a search summary was seen) | **NOT USED** |
| — | Bailey & López de Prado, "The Deflated Sharpe Ratio" 2014 (downloaded, not read) | **NOT USED** |

### 2.1 Against leaning on the in-sample figure (bears on (d))

**Wiecki et al.** (B), measured on 888 algorithms, all US equities, backtested 2010-2015 with at
least 6 months out of sample:
- *"Sharpe ratio IS was positively correlated with Sharpe ratio OOS (Pearson R²=0.02; p < 0.0001)"*
- *"using only the last backtest year to compute IS Sharpe ratio increased predictability of OOS
  Sharpe ratio suggesting a recency effect (Pearson R²=0.05...)"*
- *"the more backtests a quant ran, the higher the IS Sharpe ratio, the lower the OOS Sharpe ratio,
  and the larger the shortfall."*
- Scope: no walk-forward, one regime change, platform users.

**Rej, Seager & Bouchaud** (B):
- *"In-sample overfitting is a drawback of any backtest-based investment strategy."*
- *"the discounting factor is ≃2, which is in line with our experience and seems to be the industry
  standard"*
- This is a model plus their experience. They show no data.

**Harvey & Liu** (A): their haircut *"is almost always more than and sometimes much larger than 50%
when the annualized Sharpe ratio is less than 0.4"*.

No fetched source supports giving an in-sample figure double weight. Our own medians agree with the
decay these sources measure: dev 0.27, walk-forward plus holdout 0.11, holdout -0.04 (route step 5).

### 2.2 On walk-forward and holdout as test windows (bears on (a) and (b))

**Bailey et al.** (A):
- *"Standard statistical techniques designed to prevent regression overfitting, such as hold-out,
  tend to be unreliable and inaccurate in the context of investment backtests."*
- *"Van Belle and Kerr [33] point out the high variance of hold-out estimation errors. If one is
  unlucky, the chosen hold-out section may be the one that refutes a valid strategy or supports an
  invalid strategy."*
- *"If the OOS is taken from the end of a time series, we are losing the most recent observations,
  which often are the most representative going forward."*
- *"The hold-out method does not take into account the number of trials attempted before selecting a
  particular strategy configuration."*

**Harvey & Liu** (A):
- *"an OOS test may not be truly out of sample... This trial and error approach is not truly OOS, but
  the difference is hard for outsiders to see."*
- *"given that the researcher has experienced the data, there is no true OOS that uses historical
  data."*
- *"the shorter out-of-sample period provides too little information to truly discriminate among
  the factors that are found significant in-sample."*

**The other way: walk-forward is one path, and noisy** (Palomar, C):
- *"It still represents a single backtest, in the sense that a single historical path is evaluated"*,
  with *"the danger of overfitting"*.
- *"It is not uncommon to make some mistake with the time alignment and generate leakage."*

**AlgoXpert** (C):
- *"WFA is truly useful for deployment decisions only when accompanied by leakage-control rules"*.
- Its one case shows three walk-forward fold Sharpe ratios of 3.81, 1.36 and 6.20, mean 3.79,
  against an in-sample 2.12 and a holdout 2.34. With few folds, the fold mean is dispersed.

**Not measured by any source fetched:** how much a purged walk-forward adds over a single holdout
when forecasting live Sharpe. That is grade E, and step 4's experiment is owed for it.

### 2.3 On weighting correlated tests and shrinking them (bears on v in every option)

**Valassi & Chierici** (A):
- Weights *"are determined as those that minimize its variance"*, *"using as weighting matrix the
  input covariance matrix of the measurements"*.
- *"assuming fully correlated systematic uncertainties is not a truly conservative choice"*
- *"determining the correlation with high accuracy is mandatory so as not to bias the combination"*
- Scope: unbiased measurements of one quantity. Our tests are biased by different amounts.

**Efron** (A):
- *"The largest few of the zi's are likely to substantially overestimate their corresponding µi's,
  this being an example of selection bias"*
- *"Bayes rule is immune to selection bias"*
- In the James-Stein form *"E{µ|z} = (1 − 1/V)z"*, the shrinkage depends on each case's noise.
  So a v that over-counts the noise drives tau2 toward 0 and shrinks every cell to the prior. That
  is the collapse measured for option (c) in step 1 (tau2 0.0145).
- Remark C, *"the empirical Bayes information per 'other' observation is reduced by correlation"*,
  concerns correlation ACROSS cells. It is a separate matter from the tests within one cell.

**Reading (ours, not a source's):**
- The variance of a weighted mean Σwᵢxᵢ is w′Σw.
- EB_HC's `c_dev = (2 + n_dev/n)/5` treats dev's two appearances as perfectly correlated. That is
  exact for (d), where the second dev is a duplicate.
- A true walk-forward (a) shares market bars with dev, so its covariance with dev is partial and
  unknown. Valassi says that covariance must be measured, not assumed.

### 2.4 Contradictions between owners inside our own records (R4 clause (a)), recorded

- Suhonen et al. 2017 is graded A in `research/R-CL242-sitting-reach.md` line 42 and B in
  `research/R-L023-forward-expectation.md` line 53.
- Harvey & Liu 2015 is graded A in R-L023 line 51 and R-CL242, and B in
  `research/R-CL246-CL247-breadth-ruling-words.md` line 118 (*"Harvey advises an asset manager
  (Man Group)"*). This note grades it A, as peer-reviewed, and names the interest.
- Wiecki is summarised in R-L023 line 54 as "R² 0.01 to 0.02". The full text read today gives 0.02
  over the full in-sample period and 0.05 for the last year.

None of these changes this ask. They are left for their notes' owners.

### 2.5 What step 3 takes from this

- **(d):** contradicted by every source on in-sample decay. Nothing supports it.
- **(b):** no source addresses four tests against five. Every remaining input stays. The dev figure
  keeps one weight plus its share of full history.
- **(a):** supported in direction (more out-of-sample bars), and warned against on two counts:
  - selection bias at the strategy level remains in folds inside dev;
  - walk-forward is one path and noisy with few folds.
  Its covariance with dev must be measured, not assumed. Step 4 should measure the information it
  adds.

## 3. Step 3 — the options refined from the sources, each broken again on our stores, and the recommendation

### 3.1 The options, refined

- **(d)** keep wf = dev. Unchanged.
- **(b)** four tests now. The walk-forward test is dropped from H, and v is re-weighted to four tests
  (`c_dev = (1 + n_dev/n)/4`, `c_ho = (1 + n_ho/n)/4`). VERSION changes, so new verdict rows can be
  told apart (pre-mortem 4).
- **(b+a)** (b) now, plus a recording build. `fold_refit.refit_reading` keeps the walk-forward
  returns before they are concatenated, so a walk-forward-only Sharpe and its bar count go onto the
  row's `sample_reading`. The recording reaches no decision.
  - A fifth test is NOT re-admitted until enough rows carry the figure and its covariance with dev is
    measured (Valassi, 2.3). That re-admission is a later ask with its own four steps.
- **(b-BLUE)** four tests weighted by inverse covariance instead of equally (from Valassi).
- **(c)** dropped in step 1: it cannot be made honest.

### 3.2 Each broken again on our stores

**(d)**
- Broken in step 1: it reads 159 of 183 cells positive and has the highest prior mean, because the
  in-sample figure carries two weights.
- Every fetched source on in-sample decay is against it (2.1), and none supports it.

**(b)**
- **Broken where:** it moves 120 of 183 cells by more than 0.1 and flips 35. It changes a RULED
  estimator (R-L02-3 (a)), so it is the settled ruling it re-opens. That is why this is an ask.
- **Measured now: the move costs nothing already recorded.**
  - `forward_expectation.predictions_of_record` on the live stores reads 49 strategies, every one
    `no_prediction`: *"no verdict row of this strategy carries a measured expectation yet"*.
  - So no prediction of record (CL-722 P1) stands on (d) today. Each week (d) stays shipped risks
    fixing new predictions on the biased figure for good.
- **Holds where:** it uses only figures every row carries, and no test is counted twice.
- **Its own weakness:**
  - With wf gone, H is dev, holdout, replay and full history. The holdout and replay are the two
    shortest and noisiest windows (Bailey et al., *"the high variance of hold-out estimation
    errors"*).
  - tau2 rises from 0.134 to 0.449 and the IQR widens from 0.23 to 0.55. That is less shrinkage, so
    each cell's own noise reaches its expectation more.
  - It is the honest reading of what the four figures support. It is not a defect of (b).

**(b+a)**
- **Broken where:** the recording build touches `scripts/loop_background.py`, a shared standing
  loop, and `fold_refit`. It adds a field and changes no reading.
- The fifth test stays off until a later ask, so this ask cannot settle the full design.
- **Holds where:** it starts the accumulation now, without which (a) can never be measured (R4 (c)).
  It is engineering inside the interval: a recorded figure, no decision path.

**(b-BLUE)**
- **Broken:**
  - Valassi's scope is unbiased inputs, and ours are selection-biased by different amounts (2.3).
  - Smith & Wallis, already in the estate, find equal weights often beat fitted weights.
  - The weights would be new numbers in a decision path, fitted on 183 cells.
- **Dropped:** the break-test's rule says drop a fix that cannot be made honest at this sample.

### 3.3 The recommendation

**(b+a), asked as R-CL978-1.**

1. **The ruling asked: EB_HC's walk-forward test is dropped.**
   - EB_HC becomes the mean of four tests (dev, holdout, replay, full history), with v re-weighted
     to four.
   - VERSION changes, and new verdict rows only are affected.
   - This amends R-L02-3 (a)'s estimator because its walk-forward input's basis (wf = dev, true of
     in-sample folds) expired when CL-697 made the walk-forward refit per fold.
2. **Engineering, no ruling:**
   - the walk-forward-only Sharpe and its bar count are recorded on each new row;
   - when at least PRIOR_MIN_CELLS (30, the estate's existing floor) cells carry it, a separate ask
     brings its four steps for re-admitting a fifth test, with its covariance with dev measured.

**Why now:**
- 0 of 49 predictions of record are fixed yet, so the change re-writes nothing recorded.
- Nothing supports double-counting the in-sample figure.

**What would overturn it:** step 4 extends A7's gate world (`scripts/mc_rl023_forward_expectation.py`)
with a refit walk-forward. If EB_HC over four tests scores WORSE than EB_HC with wf = dev on the
pre-registered criterion in any of the four worlds, the recommendation is (d) with the record
corrected. That would make the double weight an accidental good regulariser, and it would be the
finding.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**The question.** Step 3 recommends dropping EB_HC's walk-forward test, option (b). Does EB_HC
over four tests forecast a pass's true forward engine Sharpe at least as well as EB_HC as shipped,
with wf = dev, once the world has a REAL refit walk-forward? The fifth test with a true walk-forward
(option (a)) is scored as well. It is reported for the later ask and does not decide this one.

**The gate:** `scripts/mc_rcl978_1_walk_forward_basis.py`. It is committed in a commit of its own
after this section and before the results.

**The world.** A7's gate world (`scripts/mc_rl023_forward_expectation.py`), with its constants
reused unchanged:
- N_DEV 750, N_HO 250, K 10 and RHO 0.6;
- the judge: dev above 1.0 and held-out t above 1.65;
- the four worlds MAIN, SPARSE, NOBOUNCE and DECAY;
- the target: the pass's true forward engine Sharpe.

**The one change: dev is built from F = 5 folds of 150 bars.**
- Each fold f carries a noise e[f, j] for each variant j, with sd sqrt(252/150). Across variants it
  has correlation RHO, from one common part per fold.
- A variant's development Sharpe is s + b + eta_j + mean_f e[f, j]. Its noise therefore has
  exactly A7's sd, sqrt(252/750).
- The selected variant is argmax over j, as A7 selects it.

**The walk-forward is purged and refit, with an expanding window:**
- For each test fold f = 2..5, the variant is chosen as argmax over j of its training-span estimate
  s + b + eta_j + mean_{g<f} e[g, j].
- That variant is read on fold f: s + b + eta_{j_f} + e[f, j_f].
- wf is the mean over the 4 test folds.
- Its bars lie inside dev, it carries the backtest bounce b, and each fold's choice is out of sample
  to the fold it trades.

Holdout, replay and full are A7's, built from this dev.

**The candidates.** Each is convention-converted by the replay's measured gap
(gap = holdout - replay), as EB_HC is, and each is shrunk by `_eb` with a prior fitted on ALL cells:
- **D**, EB_HC as shipped: tests dev, holdout, replay, wf := dev and full. The v is A7's:
  c_dev = (2 + n_dev/n)/5 and c_ho = (2 + n_ho/n)/5, plus 0.01.
- **B**, four tests: dev, holdout, replay and full. v uses c_dev = (1 + n_dev/n)/4 and
  c_ho = (1 + n_ho/n)/4, plus 0.01.
- **A**, five tests with the REAL wf, and v as gated, the same as D's. Reported only.

**The criterion (PRIMARY, A7's):** the RMSE of each candidate against the true forward engine
Sharpe over the passes, per world and per seed. Bias and Spearman are reported.

**The decision.**
- **(b) stands** iff, on every seed:
  - in MAIN, RMSE(B) ≤ RMSE(D); and
  - in no world does RMSE(B) exceed 1.05 × RMSE(D).
- **Otherwise the recommendation is overturned to (d)**, with the record corrected.
- **The basis of the 1.05 band:** A7's own tie band, *"A candidate within 5% of the winner on
  every seed ties"*. It is reused, not chosen anew.

**The plants.** Each must read as stated, or the run is void (GATE UNSOUND):
- **P-SAME (the twin, GREEN).**
  - Inputs: A7's `world()` figures with wf = dev.
  - This gate's D function must equal A7's `candidates()["EB_HC"]` on them to 1e-12.
  - That proves D is the shipped estimator, on the same path.
- **P-DEV3 (RED).**
  - Input: a candidate that counts dev three times (dev, wf := dev, and dev again in place of full).
  - In MAIN it must score a HIGHER RMSE than B on every seed.
  - That proves the world punishes in-sample weight. If it did not, the world could not tell (b)
    from (d).
- **P-FOLDS (RED).**
  - Check: the wf this world builds must differ from dev on more than 99% of passes.
  - Check: its correlation with dev must be below 1.
  - That proves the walk-forward is real, not wf = dev again.

**The seeds:**
- Fixed: 978 and 9781.
- Fresh: the run day as YYYYMMDD, passed with `--seed`.
- **The gate refuses a fresh seed equal to a fixed one** (CL-1004).
- Cells: 20,000 per world per seed, A7's default.

**R24 literal:** the gate carries one, naming the red (P-DEV3, P-FOLDS), the green (P-SAME), the
decision and the seeds.

**The limit, stated before the run.** This world is A7's stylisation.
- The fold noise is independent across folds.
- Real walk-forward folds share regime and drift, and selection at the strategy level (the creation
  loop's) is not modelled beyond K variants.
- So a (b)-stands verdict says the double weight is not a hidden regulariser IN THIS WORLD. It is
  not a measurement on our stores, which is impossible until option (a)'s figure is recorded.

## 5. Step 4c — results, against the pre-registration at a7351cbf

**The run.**
- Command: `scripts/mc_rcl978_1_walk_forward_basis.py --seed 20261130`, 20,000 cells per world per seed.
- The gate was committed alone at 2b30e4fa, after the pre-registration a7351cbf.
- Seeds were 978 and 9781 (fixed) and 20261130 (fresh).
- Record: `research/R-CL978-1-gate/run_counted.json`, sha1 e83f158593fa. This is the single counted run.
- One uncounted smoke run came before it, on the uncommitted script with 2,000 cells. It showed the
  same direction. It is declared here, and nothing was changed after it.

**The gate's own words:** *"plants {'P-SAME': True, 'P-DEV3': False, 'P-FOLDS': True} (P-SAME max
diff 0.00e+00)"*, then *"GATE UNSOUND: a plant failed; no verdict is read"*.

**By the pre-registered rule, no verdict is read.** P-DEV3 failed. Its premise was that the world
punishes extra in-sample weight, so a dev-three-times candidate must lose to B. The premise is
false in this world: DEV3 beat B on every seed in MAIN (0.611, 0.610 and 0.581 against 0.757, 0.755
and 0.727). Why is in the finding below. The plant was mis-specified, and that is recorded rather
than re-run.

**The figures, read as figures, not as a verdict** (RMSE against the true forward engine Sharpe over
the passes):

| Seed | World | Passes | D (shipped) | B (four tests) | A (real wf) | B/D | A/D |
|---|---|---|---|---|---|---|---|
| 978 | MAIN | 1282 | 0.4288 | 0.7567 | 0.4147 | 1.76 | 0.967 |
| 978 | SPARSE | 896 | 0.3769 | 0.7875 | 0.3599 | 2.09 | 0.955 |
| 978 | NOBOUNCE | 791 | 0.4287 | 0.7798 | 0.4310 | 1.82 | 1.005 |
| 978 | DECAY | 1287 | 0.3631 | 0.8667 | 0.3051 | 2.39 | 0.840 |
| 9781 | MAIN | 1284 | 0.4249 | 0.7549 | 0.4108 | 1.78 | 0.967 |
| 9781 | SPARSE | 985 | 0.3863 | 0.8201 | 0.3641 | 2.12 | 0.943 |
| 9781 | NOBOUNCE | 791 | 0.4266 | 0.7847 | 0.4258 | 1.84 | 0.998 |
| 9781 | DECAY | 1321 | 0.3748 | 0.8792 | 0.3165 | 2.35 | 0.844 |
| 20261130 | MAIN | 1197 | 0.4268 | 0.7273 | 0.4238 | 1.70 | 0.993 |
| 20261130 | SPARSE | 904 | 0.3835 | 0.7858 | 0.3715 | 2.05 | 0.969 |
| 20261130 | NOBOUNCE | 773 | 0.4344 | 0.7996 | 0.4332 | 1.84 | 0.997 |
| 20261130 | DECAY | 1265 | 0.3716 | 0.8843 | 0.3145 | 2.38 | 0.846 |

**Biases in MAIN:**

| Seed | D | B | A |
|---|---|---|---|
| 978 | +0.099 | +0.643 | +0.018 |
| 9781 | +0.096 | +0.645 | +0.014 |
| 20261130 | +0.035 | +0.611 | -0.045 |

**P-FOLDS held:**
- the real walk-forward differs from dev on every pass;
- its correlation with dev is 0.75 to 0.80;
- its mean over the passes sits about 0.5 below dev's (MAIN, seed 978: dev 1.565, wf 1.049).

### 5.1 The finding (R3: a build that does not move the verdict is the finding)

**The step-3 recommendation (b) is contradicted.** It would have failed its own pre-registered
rule by a wide margin: B's RMSE is 1.70 to 2.39 times D's in every world on every seed, against the
1.05 band. B's bias is about +0.6 to +0.9. So the four-test EB_HC overstates a pass's forward Sharpe
far more than the shipped one does.

**Why.** EB_HC corrects selection bias through its shrinkage, and the shrinkage is set by v.
- D's v counts dev's noise twice (c_dev = (2 + n_dev/n)/5), so it shrinks hard.
- B's four-test v is smaller, so tau2 is larger and the shrinkage weaker. The passes, selected on a
  high dev, keep their inflation.
- The "double count" in D is therefore not only a weight on the in-sample figure. Through v it is
  the estimator's main defence against selection bias.
- Step 1 saw the same thing on our stores and read it the wrong way: B's tau2 rose from 0.134 to
  0.449 and its IQR widened. Step 3 called that "the honest reading of what the four figures
  support". It is under-shrinkage of a selected sample.

**The real walk-forward with the shipped v (A) is at least as good as D in 11 of 12 world-seeds.**
- A/D runs from 0.840 to 1.005, and it is best in DECAY at 0.84.
- Its MAIN bias is near zero (+0.018, +0.014, -0.045).
- This is reported, not decided: A was pre-registered as reported only.

**Which step was skipped (FIX_DRILL step 23).** Step 3 broke (b) on its spread and its sign flips,
but never asked what v does in the EB form. That is the question Efron's shrinkage factor answers
(2.3, *"E{µ|z} = (1 − 1/V)z"*). The source was quoted, and its consequence for (b) was not drawn.

### 5.2 What follows (no ask is sent on this round)

- R-CL978-1 is NOT READY to ask. Its recommendation was contradicted and its verdict is unreadable.
- **The next round, in order, each step committed alone:**
  1. A restated step 3. Candidates:
     - (d) as the interim: keep wf = dev, and correct the record's words;
     - plus (a) recorded on new rows;
     - plus the re-admission of the real walk-forward with the shipped v, once 30 cells carry it.
     - (b) is dropped.
  2. A round-2 pre-registration on fresh seeds. P-DEV3 is replaced by a plant whose premise holds in
     this world: an UNSHRUNK H must lose to D. The decision compares A against D.
  3. The gate, then the results.
- **The register row:** CL-978's defect stands, since wf = dev is still not what the system's walk-forward is. Its fix is now (a), not (b).

## 6. Step 3 (round 2) — the recommendation restated after the round-1 results

Round 1's results (523f2976) contradict the round-1 recommendation (b). This step restates the
options in that light. Steps 1 and 2 stand as written; their measurements were not wrong, only
their reading of (b) was (5.1).

### 6.1 Each option, broken again

**(b) four tests: DROPPED.**
- In A7's world with a real walk-forward, its RMSE is 1.70 to 2.39 times the shipped estimator's in
  every world on every seed, with a bias of about +0.6 (5).
- On our stores, its tau2 rose from 0.134 to 0.449 (step 1). That is the same under-shrinkage, seen
  on our own cells.
- It cannot be made honest without a new v, and that new v would be a new estimator, not this
  option.

**(d) keep wf = dev: the INTERIM.**
- In the world it is beaten by (a) in 11 of 12 world-seeds, but only by 0 to 16%. It is far ahead
  of (b).
- Its v, with dev counted twice, is what does the shrinking.
- Its record says *"dev (the gate's wf = dev)"*, which is true of the gate and false of the system
  since CL-697. Interim fix: the words change to say that wf is the development figure standing in
  for a walk-forward reading the rows do not yet carry. No figure moves.
- **Holds where:**
  - it re-opens nothing ruled;
  - 0 of 49 predictions of record are fixed, so nothing yet stands on it;
  - and it is what the world scores second best.

**(a) the real walk-forward with the shipped v: the TARGET.** Three parts:
- **Recording (engineering, no decision path).**
  - `fold_refit.RefitReading.oos` already holds the folds' out-of-sample returns apart from the
    holdout's.
  - `scripts/loop_background.py` (around line 2736) concatenates them (`_wr = list(_rr.returns)`)
    and records only the concatenation.
  - The build records `sharpe(_rr.oos)` and `len(_rr.oos)` beside it on each new row. That is a
    field added, no reading changed.
- **Re-admission (an ask):** once at least PRIOR_MIN_CELLS (30, the estate's existing floor) cells
  carry the figure, EB_HC's fifth test reads it, with v unchanged.
- **Broken where:**
  - In the world, (a)'s gain over (d) is small. A/D is 0.967 in MAIN on two seeds and 0.993 on the
    third, and the gain comes mostly from DECAY (0.84).
  - Its v assumes the walk-forward's noise equals dev's (perfect correlation). The world measured
    the correlation at 0.75 to 0.80. Valassi says assuming full correlation is not conservative.
    Round 2 measures whether that matters.
  - 27 of 183 cells read `oos_bars = 0` today, so a fallback is owed: on such a row, wf = dev, and
    the row is labelled as such (pre-mortem 2).

### 6.2 The recommendation (round 2)

**(d) now, with the record's words corrected; (a)'s recording built now; (a)'s re-admission asked
when 30 cells carry it.**

**Asked of Hussain:** nothing changes the ruled estimator this round. R-CL978-1 becomes a ruling
on the PLAN:
- keep EB_HC as ruled, interim;
- record the true walk-forward;
- re-admit it, with v unchanged, at 30 cells.

**Round 2's simulation decides whether "v unchanged" is good enough.**
- In A7's world: does A, with the shipped v, beat D in MAIN on every fresh seed?
- And does A, with a v that carries the walk-forward's measured correlation, do no better than A
  with the shipped v, within A7's 5% band?
- If the correlation-aware v is materially better, the re-admission carries it instead, and the
  correlation becomes a measured figure owed with the recording.

**What would overturn it:** if A with the shipped v loses to D in MAIN on any fresh seed, then (a)
is not worth re-admitting in this world. The recommendation becomes (d) alone, with the words
corrected and the walk-forward recorded for later study only.

## 7. Step 4a (round 2) — pre-registration (committed before the round-2 gate script exists)

**The question.** In A7's world, extended with the real refit walk-forward (round 1's world,
unchanged), does EB_HC with the real walk-forward and the SHIPPED v (A) forecast at least as well
as EB_HC as shipped (D) in MAIN, on fresh seeds? And does a correlation-aware v (AC) improve on A
materially?

**The gate:** `scripts/mc_rcl978_1_round2.py`. It is committed alone after this section. It imports
round 1's world and estimators unchanged from `scripts/mc_rcl978_1_walk_forward_basis.py`
(committed 2b30e4fa), and adds only AC and the round-2 plant.

**The candidates:**
- **D:** EB_HC as shipped (wf = dev).
- **A:** five tests with the real wf, shrunk with the shipped v.
- **AC:** the same mean as A, but with v carrying the walk-forward's own noise and its correlation
  with dev. The noise shares are:
  - dev: c_dev = (1 + n_dev/n)/5, with variance 252/n_dev;
  - walk-forward: weight 1/5, with variance 252/(4 × 150);
  - their covariance term: 2 × c_dev × (1/5) × rho_w × sqrt(v_dev × v_wf);
  - holdout: c_ho = (2 + n_ho/n)/5, with variance 252/n_ho;
  - plus 0.01.
- **rho_w is MEASURED** in each world as the correlation of wf and dev over ALL cells, before
  selection. It is the figure our recording would let us measure.

**The decision**, each part read once:

| Outcome | Condition (in MAIN) | Recommendation |
|---|---|---|
| (a) stands | RMSE(A) ≤ RMSE(D) on every seed | re-admit the real walk-forward with the shipped v |
| (a) with AC | as above, and RMSE(AC) ≤ RMSE(A) / 1.05 on every seed | the re-admission carries AC's v; rho_w becomes a figure owed with the recording |
| overturned to (d) alone | RMSE(A) > RMSE(D) on any seed | (d) alone, the walk-forward recorded for study only |

The 1.05 is A7's tie band, reused. The other worlds are reported and decide nothing: MAIN is A7's
primary.

**The plants.** Each must read as stated, or no verdict is read:
- **P-SAME (GREEN):** D equals A7's shipped EB_HC on A7's own figures, to 1e-12. Unchanged.
- **P-UNSHRUNK (RED):** D's mean of five tests, left UNSHRUNK, must score a higher RMSE than D in
  MAIN on every seed. That proves the world rewards the shrinkage this question turns on. This
  replaces round 1's P-DEV3, whose premise was false.
- **P-FOLDS (RED):** the real wf differs from dev on more than 99% of passes and correlates below 1.
  Unchanged.

**The seeds are FRESH to this question**, because round 1's three are spent:
- fixed: 9782 and 9783;
- fresh: the run day as YYYYMMDD plus 1, passed with `--seed`;
- the gate refuses a seed that equals a fixed seed, or any of round 1's seeds (978, 9781 and
  20261130).

**Cells:** 20,000 per world per seed.

**The limit:** the same as round 1's. This is A7's stylised world, with fold noise independent
across folds. It is not a measurement on our stores.

## 8. Step 4c (round 2) — results, against the pre-registration at 55bc7f84

**The run:**
- the command: `scripts/mc_rcl978_1_round2.py --seed 20261201 --out research/R-CL978-1-gate/run_round2.json`;
- the gate was committed alone at fa651908, after the round-2 pre-registration 55bc7f84;
- seeds: fixed 9782 and 9783, fresh 20261201 (the run day + 1);
- 20,000 cells per world per seed;
- record sha1 243220f8ad3e;
- this is the single counted run, and no smoke run came before it.

**The plants held.** The gate prints *"plants {'P-SAME': True, 'P-UNSHRUNK': True, 'P-FOLDS': True}
(P-SAME max diff 0.00e+00)"*. The unshrunk mean scored RMSE 1.13 to 1.14 in MAIN against D's
0.43, so the world rewards the shrinkage.

**The gate's verdict, verbatim:** *"VERDICT: (a) stands, shipped v (A<=D by seed [True, True,
True]; AC beats A by 5% by seed [False, False, False])"*.

**RMSE / bias / Spearman, MAIN and DECAY** (the record carries all four worlds):

| Seed | World | D (shipped) | A (real wf, shipped v) | AC (correlation-aware v) |
|---|---|---|---|---|
| 9782 | MAIN | 0.4314 / +0.111 / 0.480 | 0.4144 / +0.031 / 0.472 | 0.4146 / +0.028 / 0.472 |
| 9783 | MAIN | 0.4298 / +0.094 / 0.475 | 0.4160 / +0.014 / 0.464 | 0.4165 / +0.010 / 0.464 |
| 20261201 | MAIN | 0.4335 / +0.084 / 0.479 | 0.4221 / +0.001 / 0.472 | 0.4226 / -0.003 / 0.472 |
| 9782 | DECAY | 0.3716 / +0.283 / 0.415 | 0.3147 / +0.203 / 0.399 | 0.3125 / +0.199 / 0.399 |
| 9783 | DECAY | 0.3659 / +0.266 / 0.447 | 0.3102 / +0.185 / 0.437 | 0.3084 / +0.182 / 0.437 |
| 20261201 | DECAY | 0.3583 / +0.258 / 0.446 | 0.3035 / +0.178 / 0.437 | 0.3018 / +0.174 / 0.437 |

**Read against the pre-registered rule:**
- A's RMSE is at or below D's in MAIN on every seed, 2.6 to 3.9% lower. So **(a) stands**.
- AC is never 5% better than A. The measured correlation rho_w is 0.852 to 0.858, which moves v
  only from 0.3158 to about 0.3170. So **the shipped v is carried**.

**Reported, not decided:**
- A cuts D's bias in MAIN from about +0.09 to about +0.02, and D's DECAY RMSE by about 15%.
- A's Spearman is about 0.01 below D's on every seed. It ranks marginally worse while erring less,
  which is the expected price of a noisier fifth input.

**Agreement:** the three legs agree.
- **Code:** `fold_refit.RefitReading.oos` already holds the walk-forward returns, and only the
  recording discards them.
- **Vault and ledger:** R-L02-3 (a) ruled the gated EB_HC, and "wf = dev" was true of the folds when
  it was ruled.
- **Research:** in-sample decay is measured (Wiecki, B), and a walk-forward adds out-of-sample bars
  (PBO, A; Harvey & Liu, A). Efron's shrinkage factor explains round 1's failure of (b).

Where they disagree: Palomar (C), arguing the other way, warns that walk-forward is a single noisy
path. That shows here as A's slightly lower Spearman. It does not outweigh the RMSE and bias gains,
and it is stated in the ask.

**Simulation leg:** scripts/mc_rcl978_1_round2.py

### 8.1 The ask, as it goes to Hussain (R-CL978-1)

**Question.** The forward expectation, EB_HC (your R-L02-3 (a), CL-722), counts its walk-forward
test as the development Sharpe ("wf = dev"). That was true when you ruled it. Since CL-697 the
walk-forward refits per fold, but the rows record only walk-forward plus holdout together, so a
true walk-forward-only figure does not exist yet.

**Recommendation, a plan in three parts:**
1. **Interim, no ruling needed:** keep EB_HC exactly as ruled, and correct its record's words, which
   say wf is "the gate's wf = dev". No figure moves.
2. **Engineering, no ruling needed:** record the walk-forward-only Sharpe and its bar count on every
   new judged row. The figure already exists inside the loop, and only the record drops it.
3. **The ruling asked:** once 30 cells carry the walk-forward-only figure (the estate's existing
   prior floor), EB_HC's walk-forward test reads it, with v unchanged. VERSION changes, and new rows
   only are affected. A row with no folds (oos_bars 0, 27 of 183 today) keeps wf = dev and is
   labelled so.

**Why:**
- In A7's world with a real walk-forward, on fresh seeds, the change lowers RMSE in MAIN by 2.6 to
  3.9% and in DECAY by about 15%.
- It cuts the bias from about +0.09 to about +0.02.
- No prediction of record stands on the current figure yet (0 of 49).

**Rejected, with the reason measured:** dropping the walk-forward test altogether (four tests).
Round 1 showed its RMSE at 1.7 to 2.4 times the shipped estimator's, because its smaller v
under-shrinks a selected sample. That was my round-1 recommendation, and the record keeps the
failure (section 5).

## 9. Build — PROVISIONAL (R-CL978-1 option (a), parts 1 and 2 live, part 3 built OFF)

**The authority.** Hussain's standing rule, relayed by amos-assistant on 2026-12-01: *"a ruling
never parks a build. Build the recommendation as PROVISIONAL, send me the provisional with its
break-test, and only the live act waits."* F184 was handed to A6 the same day with the order:
*"Build R-CL978-1 option (a) PROVISIONAL under F184: words fix, record the walk-forward-only
Sharpe, re-admit at 30 cells as its own act."* The claim is recorded as a provisional build on
this note (READY on `tools/ask_readiness.py`, ledger 0766b79b). Read at HEAD 4e461d65.

### 9.1 Check what exists

- `tools/capability_inventory.py --check walk_forward_only` and `--check "walk-forward sharpe"`:
  no module. A Grep for `walk_forward_only|wf_only|oos_sharpe` over `adaptive_apex/`, `scripts/`
  and `tools/` finds only this build's two files.
- `fold_refit.RefitReading.oos` already holds the folds' out-of-sample returns apart from the
  holdout's, and `scripts/loop_background.py` `judge_survivor` writes `_rr.record()` onto the row as
  `sample_reading`. So the recording belongs in `RefitReading.record()`, and the loop needs no edit.
  Nothing is duplicated.

### 9.2 Gap (R3)

**Missing:** the walk-forward-only Sharpe on the judged row, and a forward expectation whose record
says what its walk-forward test stands on.

**What the system does today in its absence:** the loop records only walk-forward PLUS holdout
(`sharpe_per_bar`). EB_HC's walk-forward test is dev, and its record says *"dev (the gate's wf =
dev)"*, which is true of the gate and false of the system since CL-697.

**What the mechanism does that the check does not require:**
- The figure is `None`, never 0, on a row with fewer than two fold bars.
- The prior counts the cells that carry it (`prior.walk_forward.cells`), so the 30-cell condition is
  visible on every reading before anyone rules the switch.
- With the switch on, the prior and the reading are fitted on the SAME `hc`, so the two definitions
  never mix.
- A row with no fold keeps dev and is labelled so.
- A reading that read the walk-forward carries `VERSION_WF`, so a prediction of record says which
  estimator made it (pre-mortem 4).

### 9.3 What was built

- `adaptive_apex/research/fold_refit.py`: `RefitReading.walk_forward_only()` uses the judge's own
  estimator (mean over sample sd, ddof 1, per bar, `performance_profile.CONVENTION`). It is written
  into `record()` as `walk_forward_only`.
- `adaptive_apex/research/forward_expectation.py`:
  - `Figures.wf` and `Figures.wf_bars` hold the walk-forward-only figure, annualised by
    `sqrt(bars_per_year)` exactly as dev and holdout are.
  - `parts(read_wf)` and `hc_at(read_wf)`; `hc` is unchanged, and is `hc_at(False)`.
  - `Prior.wf_cells` and `Prior.wf_read`, and `fit_prior(..., readmit=None)`.
  - `WALK_FORWARD_READMITTED = False` and `VERSION_WF`.
  - The record's words are corrected, and the record carries a `walk_forward_only` block.
  - `v` is unchanged, as round 2 recommended.

**PROVISIONAL, and OFF.** `WALK_FORWARD_READMITTED = False`. Turning it on changes the RULED
estimator (R-L02-3 (a)), and that act is Hussain's: R-CL978-1 part 3, once 30 cells carry the
figure. Parts 1 (the words) and 2 (the recording) move no figure.

### 9.4 Measured on our stores

Measured on this tree, read only, against the live judged stores (`data/loop_state/bg_passes.jsonl`
and `bg_failures.jsonl` under the live tree, 2026-12-01 ~12:10Z), by
`research/measure_cl978_build_unmoved.py --base 4e461d65 --live <live tree>`. The HEAD module and
the built module were each run on the same rows:
- 210 rows carry a replay, giving 190 cells.
- The prior is IDENTICAL (m, tau2, mean_v).
- EB_HC, the parts and the version differ on **0 of 210** strategies.
- **0 cells** carry the walk-forward-only figure today, so even forced on the switch reads dev
  (wf_cells 0 < floor 30). New rows begin carrying it at the first creation cycle on a release that
  contains this build.

### 9.5 Reconciliation

- **Code:** the figure existed in the loop (`RefitReading.oos`) and was dropped at recording.
- **Vault and ledger:** EB_HC is ruled as gated (wf = dev), and the ruling stands untouched while
  the switch is off.
- **Research:** round 2's gate (29be24a8) scores the real walk-forward with the shipped v at or
  below D's RMSE in MAIN on every seed.

The three agree on building the recording now and holding the read for the ruling.

### 9.6 Break-test before adopting

- **Reused holdout:** the walk-forward-only figure EXCLUDES the holdout by construction, and the
  plant asserts it differs from the concatenation.
- **Hindsight labels:** none. The figure is the fold's refit read on bars after its own training
  span (CL-697).
- **Small N per cell:** fewer than two fold bars gives `None`, and the re-admission waits for 30
  cells.
- **Uncounted trials:** none. No threshold or figure was tuned here; the 30 is the estate's existing
  PRIOR_MIN_CELLS.
- **Cost differences:** the fold returns are the station's NET returns (`station_net_on`), the same
  convention as dev and holdout, and the gap converts all three alike.
- **A settled ruling it re-opens:** R-L02-3 (a). It is NOT re-opened while the switch is off, and
  turning it on is the ruling asked (R-CL978-1 part 3).
- **An existing module it duplicates:** none (9.1).

**Simulation leg (planted run):** tests/test_cl978_walk_forward_recorded.py

On HEAD 4e461d65 the plants fail: 5 failed and 1 passed (the passing one is the gated-EB_HC twin).
After the build, 6 of 6 pass, and with `tests/test_cl722_forward_expectation.py` and
`tests/test_cl697_fold_refit.py` the total is 28 of 28. The figure's simulation is round 2's gate,
`scripts/mc_rcl978_1_round2.py` (results 29be24a8). This build moves no figure while OFF.

**Agreement:** code, vault and research agree. The one disagreement stands as in section 8: Palomar
(C) warns that the walk-forward is a single noisy path, and that is why the read waits for 30 cells
and a ruling.
