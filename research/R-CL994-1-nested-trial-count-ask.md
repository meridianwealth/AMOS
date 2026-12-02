# R-CL994-1 — whether the nested regime-weight look enters g2's effective trial count (F266, CL-994): the four steps

Session A3, worktree wt-A3, 2026-12-02. Ask id R-CL994-1. Hand F266-NESTED-TRIAL-UNCOUNTED, dispatched from batch
B-2026-12-02b (Hussain, 2026-12-02: *"all 14 with the four research ones built provisionally"*). The row was logged by
A5 under F11 / CL-782 (`research/R-CL782-regime-station-wire.md`, Route, defect 4). The claim was refused as
ruling-blocked by CL-994, so the route is the four steps, READY, then a provisional claim. No code is written before
the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-02)

### 1.1 The two owners, quoted

- `adaptive_apex/research/regime_weight_test.py`, module block "ONE TRIAL, NESTED": *"R-CL-09: the nested test counts
  as ONE trial in the KC4 pool, not three."* `run_nested_test` registers `f"{strategy.strategy_id}-NESTED"` with
  `trial_type=TrialType.EPISODE` and resolves it in the same act.
- `adaptive_apex/research/pool_deflation.py` `read_pool`, the EPISODE branch: `found = _SCREEN_KEY.match(t.trial_id)`,
  where `_SCREEN_KEY = re.compile(r"^SCREEN-(.+)-\d{4}-\d{2}-\d{2}")`. An EPISODE id that is not a screen key is
  skipped without a word, so a `-NESTED` trial never enters `effective_trials`.
- The spec both owners answer to, `amos_creation_loop_v21.yaml`: standing rule line 13, *"every try is counted in the
  KC4 trial pool"*; station `regime_weight_test` line 200, *"counts_as: ONE trial in KC4 (nested), not three"*.
- The ruling for g2's count, R-CL-23, as `pool_deflation`'s docstring carries it: the creation score deflates
  *"against the clustered effective trial count from the trial registry"*, and ARCH-06 §18 makes it *"monotonic across
  the programme, never reset"*. The spec's `trial_registry` station: *"effective_N: computed by ONE pre-registered
  clustering method ... on LOWER-TAIL correlation, not by raw count; one family ≈ one cluster"*.

### 1.2 What the records show

All measured on the live tree's stores on 2026-12-02 by `research/cl994/measure_cl994.py` and
`research/cl994/measure_cl994_wcorr.py` (outputs beside them, `.out.json`). Derived from data.

- **No nested trial exists yet.** 0 `-NESTED` ids among 128,034 folded trials in `data/trials/kc4_pool.jsonl`
  (255,855 rows). The call site landed today (CL-782, b18de256, addendum 1494); `regime_weight_station` is absent on
  all 7,086 judged rows in `data/loop_state/bg_passes.jsonl` and `bg_failures.jsonl`.
- **The programme count today.** `read_pool(as_of=2026-12-02, interval="1d").effective_trials` = **17,732**.
- **How many looks the station will add.** Judged rows, last 30 days: mean **40.7 a day**, bursty (1 to 232). Every
  judged sid is judged once (7,086 distinct of 7,086), so the station's own one-per-strategy refusal will not bite.
- **The parent is counted the same way already.** A judged strategy's own trial is an EPISODE too (for example
  `S-BG-33096`, EPISODE, `BOBA-USD.CC 1d`, `lead_lag`), and it is not a screen key either. `read_pool` counts it only
  through its cell: (family, instrument, bar size) at the cell's largest cluster count. The nested look is a child of
  that EPISODE on the same development stream.
- **Cells.** 6,869 of 7,086 judged rows sit in a cell the pool already counts. Of the 217 that do not, 204 are the hold
  route (`family` `buy_and_hold`, `route` `hold-premium`), which never calls the station. The other 13 are station-route
  cells with no sweep rows (11 before November, 2 in November: `stretch_reversion 4h`, `macd 4h`).
- **w_form.** Every judged row that carries one reads `flat` (222); 6,864 older rows carry none. Spawn writes `flat`
  always (CL-56). With `flat`, `run_nested_test` weights every bar 1.0, so the nested stream IS the development stream
  KC4 already tested. Only the benchmark differs: cash for KC4, buy-and-hold for the station.
- **A non-flat w is close to its parent, but not in the tail.** The shipped `causal_volatility_weights` applied to ten
  real daily series (1,499 bars each: SPY, AAPL, MSFT, BTC-USD, ETH-USD, XOM, GLD, EURUSD, 000660.KO, CSCO), as the
  100%-in-market case: corr(r, w·r) **0.93 to 0.99**; over the parent's worst decile of bars **0.53 to 0.94**
  (000660.KO 0.53, SPY 0.72). R-CL-23 clusters on lower-tail correlation, so a scaled look may be a separate cluster.
- **Who consumes the count.** `scripts/loop_background.py` (`judge_survivor`, g2 at line ~3021) and
  `adaptive_apex/research/premium_stage.py` (the hold route, line ~473). Both feed g2, which is stamped *"RANKING score
  — gates nothing (addendum 621, CL-01)"* (`creation_score.RANKING_ROLE`). g2 then initialises the F25 running score
  (`creation_feedback.initialise_f25`, `exchange_rate_wire.ledger_update`). The station's record says `"gates": False`
  and the row carries it beside the verdict, never in it.

### 1.3 The options, each broken alone

The effect of each on the 1d count, from the measured 40.7 looks a day (bar ratio = `pool_deflation.expected_bar_change`,
sqrt(ln N'/ln N), the scale of E[max SR]):

| Option | Adds in 30 days | Adds in 365 days | Bar ratio at 365 days |
|---|---|---|---|
| O0 as built | 0 | 0 | 1.000 |
| C1 +1 per look | 1,222 | 14,868 | 1.031 |
| C2 the look joins its cell | about 75 | about 911 | under 1.002 |
| C3 +1 only for a non-flat w | 0 today | 0 today | 1.000 |
| G count only once the station gates | 0 | 0 | 1.000 |

- **(O0) Leave it.** `read_pool` skips the look.
  - Broken: R4 (b), silence. The reading carries no count of nested looks and no reason they are absent, so a reader
    of `g2_pool` cannot tell "seen and absorbed" from "never seen". The two docstrings keep contradicting.
  - Broken: a look in a cell with no sweep rows is counted nowhere (2 such cells in November).
  - Broken: the day w is not flat, a new configuration with lower-tail correlation as low as 0.53 enters uncounted.
  - Not broken: on today's stores it equals C2 for 6,869 of 7,086 cells, because the parent's cell already counts.
- **(C1) Add one per look, programme-wide.**
  - Broken: with w flat the look is the same stream KC4 already tested. Counting it adds a "trial" with correlation
    1.0 to one already counted, which is the raw count R-CL-23 and the spec's `trial_registry` rule out (*"not by raw
    count"*).
  - Broken: it nearly doubles N in a year (17,732 plus 14,868) and moves every g2 bar by 3.1% for no new
    configuration.
  - Not broken: it is the literal reading of the module's sentence.
- **(C2) The look joins its cell.** A `-NESTED` EPISODE is read into its (family, instrument, bar size) cell. A cell
  already counted adds nothing; a cell present only through a look counts `UNMEASURED_CELL_K` (2). The reading records
  how many looks it read and how many cells they added.
  - Broken: for a non-flat w the look may be its own lower-tail cluster (0.53 measured), so "a cell counts once"
    undercounts it.
  - Broken: R-CL-09's sentence still reads as "+1", so the docstring needs a dated note saying how the one trial is
    counted. That note is part of the build, not a reading of the ruling.
  - Not broken: it is how the parent EPISODE is already counted, so the count stays monotonic and order-free.
- **(C3) +1 only for a non-flat w.**
  - Broken alone: it leaves the flat look silent (O0's break) and the no-sweep-rows cell uncounted.
  - ~~Broken: the trial row does not carry w_form as a field; the reader would parse it from `basis` text
    (`"w=volatility-scaled"`), a free-text contract.~~ *(Struck 2026-12-02, section 6: the registry has carried a
    `w_form` field since version 3 (`trial_registry.RECORD_FIELDS_V3`, F12 / CL-783). The `-NESTED` writer does not
    set it, so the break is in the writer, not in the record.)*
  - Not broken: it counts exactly the case where the look is a new configuration.
- **(G) Count only once the station gates.**
  - Broken alone: the trial row does not carry `gates`; the reader cannot see it.
  - Broken: today it is O0 under another name.
  - Not broken: it names the condition under which Hansen's warning (A5's note: *"the day the buy-and-hold p shapes
    acceptance, the run is part of the exploration and must be counted"*) bites. As a guard, not a count, it is worth
    keeping.

**Where step 1 leaves it.** Every option alone breaks. On today's stores the numeric difference is small except for
C1. The defect that is real today is the silence: the reading cannot say it saw the look. Step 2 researches what N
counts and whether a look that selects nothing is a trial; step 3 recommends.

## 2. Step 2 — research at each break, graded, quoted from full text (2026-12-02)

**Four-step: step 2 of 4.** A research leg fetched and read every source below in full text this session
(2026-12-02). None is carried over from another note. `research/R-CL774-gate/sources.md` holds a White quote and a
DSR quote, and both were fetched again here. Grades follow addendum 411.

| Grade | Source, depth read | Verbatim, with location | Bears on |
|---|---|---|---|
| B (López de Prado was then a Senior MD at Guggenheim Partners, which sells investment management) | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *JPM*. Author PDF of 2014-07-31, full text | p.9: *"the number of independent trials involved in the selection of the investment strategy (N)."* App. A.3, p.14: *"It is critical to understand that the N used to compute E[max{SR_n}] corresponds to the number of independent trials. Suppose that we run M trials, where only N trials are independent, N<M. Clearly, using M instead of N will overstate E[max{SR_n}]."* p.15: *"correlation is a limited notion of linear dependence."* | C1 breaks: a flat look is a trial at correlation 1 to its parent, so counting it is "M instead of N". p.15 is why C2 alone breaks on a scaled look (lower-tail correlation 0.53). |
| B (the same seller interest as above) | López de Prado & Lewis (2019), "Detection of false investment strategies using unsupervised learning methods", *Quantitative Finance*. SSRN preprint of 2018-11-01, full text, read from a third-party mirror (flagged) | Abstract: *"the number of effectively uncorrelated trials carried out in the context of a discovery"*. §3 item 3, p.6: *"Trials that belong to the same strategy tend to be highly correlated among themselves ... This clustering of trials around heterogeneous strategies leads to a hierarchical structure"*. | C2: a look at the same strategy falls in that strategy's own cluster. That is how `read_pool` already counts the parent EPISODE. ONC's distance is linear, so tail dependence is not covered (the same limit as above). |
| A (White disclosed his funders, NeuralNet R&D Associates and QuantMetrics R&D Associates, his own firm, and a patent on the method, U.S. 5,893,069) | White (2000), "A Reality Check for Data Snooping", *Econometrica* 68(5). Full text | Abstract, p.1097: *"Data snooping occurs when a given set of data is used more than once for purposes of inference or model selection."* Example 2.2, p.1100: *"An important special case is S0 = 1, the buy and hold strategy."* p.1115: *"the p-value stays flat for modest stretches, due to the relatively high correlation among the forecasts."* | **Argues the other way on O0 and G.** A recorded test is still a second inferential use of the same data, so "gates nothing" does not by itself take the look out of the family. His family is many models against ONE benchmark, so a second benchmark is a new null that his framework does not treat. |
| A | Hansen (2005), "A Test for Superior Predictive Ability", *JBES* 23(4). Postprint, full text | §6: *"it is necessary to account for the full data exploration before making a legitimate statement about significance."* §2.4: *"the poorly performing alternatives cannot simply be omitted from the analysis."* §5, on Table 6: *"the results in panel B do not control for the 3,304 forecasting models that were compared to the benchmark in the initial analysis"*. The SPAc p rose from 4.8% to 10% when those models were added back. | **Argues the other way.** Every model compared during the exploration enters the family. Under G alone, the count would change only after the look had already shaped something. |
| A (Harvey & Liu distribute a free Matlab haircut program; nothing is sold) | Harvey & Liu (2015), "Backtesting", *JPM*. Full text | p.16: *"Correlation affects multiple testing, in that it effectively reduces the number of independent tests."* p.22: *"we need to use judgment on an important input—the number of tests"*. | The count is a judged input, and correlation reduces it. This argues against C1's raw add. |
| C (an unrefereed manuscript argued from worked examples; it sells nothing) | Gelman & Loken (2013), "The garden of forking paths", manuscript of 2013-11-14. Full text | Abstract: *"Researcher degrees of freedom can lead to a multiple comparisons problem, even in settings where researchers perform only a single analysis on their data."* §1.2: *"if you accept the concept of the p-value, you have to respect the legitimacy of modeling what would have been done under alternative data."* | **Argues the other way, at grade C.** The criterion is contingency, not selection. It shapes the reading only and decides nothing. |
| not gradable on the 411 scale (regulator guidance, not peer-reviewed, sells nothing); used for definitions only | FDA (2022), "Multiple Endpoints in Clinical Trials", Guidance for Industry. Full text | §III.A.2, p.7: *"Exploratory endpoints do not need multiplicity adjustment because they are generally not used to support conclusions."* §II.C, p.6: *"A descriptive analysis that is not included in the prespecified multiple-testing strategy should not be presented ... in ways that imply a statistically rigorous conclusion"*. §IV, p.14: *"non-inferiority and superiority can be tested without multiplicity adjustment because the null hypotheses ... are naturally ordered"*. | Supports O0 or G for a recorded-only look, on one condition: the look is not presented as rigorous. The station's record writes `spa_significant` and "significant at 0.05", which is exactly that presentation. Shapes; decides nothing. |
| NOT USED | Harvey, Liu & Zhu (2016), *RFS* | not fetched | — |
| NOT USED | ASA statement on p-values (2016): only the press release was read | ABSTRACT ONLY — NOT USED | — |

**What step 2 adds to step 1.**
- **On counting a flat look (C1).** The A and B sources agree that N counts independent trials, not tests run
  (Bailey and López de Prado, López de Prado and Lewis, Harvey and Liu). C1 is the raw count that R-CL-23 rules out.
- **On "it selects nothing" (O0, G).** The sources disagree.
  - Bailey and López de Prado (*"involved in the selection"*) and the FDA tie counting to use in a decision.
  - White, Hansen and Gelman and Loken tie it to reuse of the data, whether or not the look selects.
  - The disagreement is real, and on today's stores it decides nothing between O0 and C2. It does settle one thing:
    "the station gates nothing" is not a reason to leave the look out silently. Under White and Hansen the look is
    in the family. Under the counting rule R-CL-23 actually uses, it is in the family at the weight of its
    correlation with what is already counted.
- **On a scaled look (C2, C3).** Every source measures dependence by linear correlation, and Bailey and López de
  Prado flag that limit themselves (p.15). No source covers a lower-tail correlation of 0.53. Counting a non-flat
  look as its own trial is the conservative reading. That choice is made a priori: no source sets it.
- **On the second benchmark.** No source treats one strategy tested against two benchmarks. White's family has one
  benchmark, and the FDA's naturally ordered nulls are the only analogue found. So the station's own SPA p is
  uncorrected against anything, and its record must not read as a corrected significance. That is a matter of
  labelling, not of counting.
- **New option F, carried into step 1 again.** Count the look as C2 or C3 does, and also label the station's
  `spa_significant` as uncorrected for the programme's N, as the FDA's rule on presentation requires.

## 3. Step 1 again — the refined options, broken on our records (2026-12-02)

The refined set, from steps 1 and 2:
- **R:** C2, C3 and disclosure together.
  - A `-NESTED` EPISODE joins its cell, and a cell present only through a look counts `UNMEASURED_CELL_K`.
  - A look whose basis reads a w other than `flat`, or whose w cannot be read, adds one trial of its own.
  - The reading records the looks it read, the cells they added, and the non-flat looks it counted.
- **F:** R, plus the station's record labels `spa_significant` as uncorrected for the programme's N.
- **G as a guard, not a count:** a test pins `StationRecord.as_record()["gates"]` to False and names this ruling, so
  the day the station gates, the count rule fails a test instead of drifting.

Measured on the live pool by `research/cl994/measure_cl994_refined.py` (output beside it), 2026-12-02. The script
wraps the shipped `read_pool` and adds R's terms. It plants one synthetic look per judged row of the last 30 days,
excluding the hold route, which never calls the station. That is 1,222 looks, dated on each row's `run_on` and
carrying the writer's own basis format `(w=<form>)`. Derived from data.

| Run | O0 | R | R minus O0 | Looks read / cells added / non-flat counted | Order-free | Monotonic in as_of |
|---|---|---|---|---|---|---|
| looks with w flat (as every row on record) | 17,732 | 17,736 | +4 | 1,222 / 2 / 0 | yes | yes (11,077, 15,323, 17,554, 17,736 on 11-05, 11-15, 11-25, 12-02) |
| the same looks with w volatility-scaled | 17,732 | 18,958 | +1,226 | 1,222 / 2 / 1,222 | yes | yes |

- **(R) broken?**
  - **Not broken on today's records.** It moves the count by 4 in 30 days, the two November cells that have no sweep
    rows, and it says it saw 1,222 looks. That is the silence closed. The bar moves by a factor of 1.00001.
  - **Broken: a free-text contract.** R reads w from `basis` (`(w=flat)`). If the writer's wording changes, every look
    fails closed to +1, which is C1 by accident: the bar moves by 3% a year (step 1) and nothing says why.
    - The fix is a test that runs the writer (`run_nested_test`) and the reader on the same trial, so a wording change
      fails one named test.
    - The failure direction is the conservative one: it overcounts and never hides.
  - **Broken in part: a scaled look counted +1 each is an overcount wherever a look does fall in its parent's
    cluster.** 0.93 to 0.99 of full-sample correlation says most will. No source covers lower-tail dependence (step
    2), so the +1 is chosen a priori, and it is the side that cannot understate N. Today it acts on nothing, because
    spawn writes `flat` always (CL-56).
  - **Not broken: a settled ruling.** R-CL-09's "ONE trial" is kept as the registry row, and R-CL-23's clustered count
    is applied to it. Addendum 642's "re-reads out of the count" is respected, because a flat look is a re-read of
    the development window KC4 already read.
  - **Not broken: an existing module.** `pool_deflation` is the one owner of the programme count, and R is three
    terms inside its own reader. No second reader is built.
- **(F) broken?**
  - **Broken as part of THIS build.** The label is a presentation gap in the station's record (`regime_weight_test`
    `StationRecord.as_record`), not a counting gap. It is the surface CL-782 landed today (b18de256).
  - Folding it in would widen the build past the gap this row names (R3).
  - Nothing reads `spa_significant` outside the module: grep across `adaptive_apex/`, `scripts/` and `tools/`,
    2026-12-02. So the harm today is presentation only.
  - It is carried to LEFTOVERS as a candidate row, not built here.
- **(G guard) broken?**
  - **Broken alone:** step 1 found it. As a count it is O0 under another name.
  - **As a guard it holds:** the pin costs one test and turns a silent change of meaning into a named failure.
  - It cannot see a reader that consults the record without flipping `gates`. The estate's
    `adaptive_apex/health/station_footprint.py` already watches the row key, so a new reader is visible there.

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-12-02)

**Four-step: step 3 of 4.**

**RECOMMEND R, with G as a guard.** In `pool_deflation.read_pool`:
- A `-NESTED` EPISODE joins its (family, instrument, bar size) cell. A cell already counted adds nothing, and a cell
  present only through looks counts `UNMEASURED_CELL_K`.
- A look whose w is not `flat`, or cannot be read, adds one trial.
- `PoolReading` carries `nested_looks`, `nested_cells_added` and `nested_non_flat`, so `g2_pool` on every judged row
  says what it saw.
- A dated note in `regime_weight_test`'s "ONE TRIAL, NESTED" block says how the one trial is counted.
- Tests pin the writer's basis format against the reader, and `gates` False against this ruling.

**Why, from steps 1 and 2.**
1. **The defect real today is silence (R4 b).** On the live records R moves the count by +4 in 30 days, the two
   November cells with no sweep rows, and against that it makes the reading name 1,222 looks it would otherwise skip
   without a word.
2. **C1 is the raw count every A and B source rules out.** Bailey and López de Prado: *"using M instead of N will
   overstate E[max{SR_n}]"*. A flat look is the development stream KC4 already tested, at correlation 1.0 by code
   identity. C1 would add about 14,868 trials a year and move every g2 bar by 3.1% for no new configuration.
3. **The sources that argue the other way are satisfied.** White and Hansen say a look that selects nothing is still
   in the family. Under R it is in the family, counted at the weight R-CL-23's clustered rule gives it: inside its
   parent's cell, which is how that parent's own EPISODE is counted today.
4. **A scaled look is counted on the side that cannot understate N.** Lower-tail correlation can fall to 0.53, and no
   source covers tail dependence. This choice is made a priori and acts on nothing until spawn writes a w other than
   `flat` (CL-56).
5. **The guard turns the one thing that would change the answer into a named test failure.** That thing is the
   station gating (Hansen). F's label is a separate presentation gap on CL-782's record and goes to LEFTOVERS.

**Who rules, and what waits.** The row is a YES: a number in a decision path. Under Hussain's direction of 2026-11-20
(ledger 0766b79b) and batch B-2026-12-02b (*"built provisionally"*), R is built PROVISIONAL. g2 ranks and gates nothing
(addendum 621), so no verdict moves while the ruling waits. **If he rules C1 instead**, the change is one term in the
same reader: each look adds one, and `nested_looks` is already counted.

## 5. Step 4 — pre-registration (2026-12-02; committed before any gate code is written or run)

**The gate:** `scripts/mc_cl994_nested_count.py`. It is committed ALONE after this section and before any scored run.
Its blob is named in the results.

**The arms.** Each reads the same planted pools.
- **O0:** the shipped `pool_deflation.read_pool`, as it is at this commit.
- **R:** the recommended reader. It is written in the gate as a wrapper over the shipped reader: three terms, the same
  as `research/cl994/measure_cl994_refined.py`.
- **C1:** each look adds one. Its result is recorded, not judged.

**The plants.** Each is R with one term removed or broken, and each must turn the invariant named beside it RED.
- **PLANT_SILENT** is O0 itself; it must fail I4.
- **PLANT_RAW** is C1; it must fail I1.
- **PLANT_NO_NEW_CELL** drops the cell term; it must fail I2.
- **PLANT_FLAT_ONLY** drops the non-flat term; it must fail I3.
- **PLANT_LATE** reads looks dated after `as_of`; it must fail I5.

**The worlds.** 200 per seed.
- Each world is a planted pool of 40 to 400 sweep cells. Each cell has 1 to 3 measured clusters, or none (cluster
  ids absent on a share 0.5 of cells, as the live pool mostly is).
- Each cell has one parent EPISODE per judged strategy, and judged strategies run 1 to 3 a cell.
- Each world has hold screens and SCREEN keys, as `read_pool` reads them.
- Each judged strategy gets one `-NESTED` look, written with the writer's own basis wording, dated on a day in a
  30-day span.
- The grid has three axes:
  - share of looks in a cell with no sweep rows q ∈ {0, 0.01, 0.05};
  - share of non-flat looks v ∈ {0, 0.5, 1};
  - share of looks with an unreadable basis u ∈ {0, 0.02}.

All of these figures are **chosen a priori** to bracket the measured live shapes: 2 of about 1,222 judged looks in
an uncounted cell, every w flat, 40.7 looks a day (step 1).

**The invariants.** Fixed here, before the gate exists.
- **I1:** a flat, readable look in a counted cell adds 0 to R's count.
- **I2:** each cell present only through looks adds `UNMEASURED_CELL_K` exactly once, however many looks it holds.
- **I3:** each non-flat or unreadable look adds exactly 1.
- **I4:** R's reading names every look dated on or before `as_of` (`nested_looks`), the cells they added, and the
  non-flat looks counted. Each of the three equals the planted truth.
- **I5:** a later `as_of` never lowers R's count, and a look dated after `as_of` is not read. Five seeded
  permutations of the trial order give the same count.
- **I6, the writer leg:**
  - the real `run_nested_test`, on a scratch pool in a temporary directory, writes a basis that R reads as the
    strategy's own `w_form`, for both `flat` and `volatility-scaled`;
  - the real `run_station`'s `as_record()` reads `"gates": False`.
- **I7, the scale:** at N0 = 17,732, 40.7 looks a day and 365 days (step 1, measured), all flat, the bar ratio
  `expected_bar_change(N0, R)` stays below 1.001. C1's ratio is recorded beside it.

**Seeds.** Fixed: 994 and 20261202. One fresh seed is drawn at run time and recorded, and it is no seed an earlier
run used.

**PASS** means I1 to I7 hold on every world of all three seeds, AND every plant fails its own invariant in at least
one world of each seed. Anything else is RED, and the RED is kept in the results.

**Materiality.** The count gates nothing (g2 ranks; addendum 621). The gate's job is that R counts what it says it
counts. A RED on I1 to I5 means the build is wrong; a RED on I7 means R moves the bar and the recommendation is
restated.

## 6. Step 1 again — the w field the record already has, broken on our records (2026-12-02)

This section was found while the gate was being prepared, before any gate code was written or run. It supersedes the
pre-registration in section 5, which is kept as written and is never run. A new step 3 and a new pre-registration
follow, each in its own commit.

**What was missed.**
- `adaptive_apex/research/trial_registry.py` has carried a `w_form` field since version 3 (`RECORD_FIELDS_V3`, F12 /
  CL-783, 2026-11-17): *"`w_form`, the weight form the spawned strategy was frozen with (`spawn.W_FORMS`)"*.
- `run_nested_test`'s `Trial(...)` does not set it, so every `-NESTED` row would read `w_form` None.
- On the live pool, 2026-12-02, 3,661 EPISODE trials carry `flat`, and 50,002 predate the field (None). Derived from
  data.
- So the step-1 clause about a free-text contract is struck in place. The break was in the writer, not in the record.

**R2, the refined reader.** R2 is the same as R in every term except how w is read:
- R2 reads the look's own `w_form` field.
- The writer (`run_nested_test`) is changed to set `w_form=strategy.w_form` on the `-NESTED` trial, one keyword.
- A look whose field is None or is not `flat` adds one. No `-NESTED` row exists yet (0 on the live pool), so there is
  no older row whose None would mean "predates the field".
- `basis` text is not read.

**R2 broken alone.**
- **Not broken: the free-text contract.** It is gone. The field is the registry's own, written and read through
  `Trial`.
- **Broken in part: the change touches CL-782's surface.** The `w_form=` keyword lands in `run_nested_test`, which A1
  wired today (b18de256).
  - It is the counting gap's own writer, so it is in scope (R3), unlike F's label.
  - A peer claim on `run_nested_test` would hold the build. The claim decides that at build time.
- **Broken in part: a None reads +1.** A `-NESTED` row from a writer that predates the change would overcount by one.
  None exists, so this costs 0 today and errs on the side that cannot understate N.
- **Not broken: K02's constant-field rule.** It reads `w_form` on EPISODE trials (the field's own docstring). A nested
  look carries the strategy's frozen form, the same value as its parent, never a default, so K02 sees the true value.
- **R unchanged in the rest.** The cell term (+4 in 30 days) and the disclosure terms are measured in section 3 and
  carry over unchanged, because the w term was 0 for flat looks under both readings.

## 7. Step 3 restated — the recommendation after section 6 (2026-12-02)

**RECOMMEND R2, with G as a guard.** It is section 4's recommendation with one change: w is read from the look's own
`w_form` field, and `run_nested_test` sets that field. In full:

- In `pool_deflation.read_pool`, a `-NESTED` EPISODE joins its cell.
  - A cell already counted adds nothing.
  - A cell present only through looks counts `UNMEASURED_CELL_K`.
  - A look whose `w_form` is None or not `flat` adds one.
- `PoolReading` carries `nested_looks`, `nested_cells_added` and `nested_non_flat`.
- `run_nested_test` passes `w_form=strategy.w_form` to the trial it registers.
- A dated note goes into the "ONE TRIAL, NESTED" block.
- Tests pin three things:
  - the writer's field against the reader;
  - `gates` False against this ruling;
  - the plants of section 8.

**Why.** Section 4's five reasons stand unchanged. Section 6 replaces a free-text contract with the registry's own
field, and that change does not move the count on any record measured. F's label still goes to LEFTOVERS. The build
is PROVISIONAL (batch B-2026-12-02b), and g2 gates nothing (addendum 621).

## 8. Step 4 — pre-registration of R2 (2026-12-02; committed before any gate code is written or run)

This section supersedes section 5. Section 5 was never run.

**The gate.** `scripts/mc_cl994_nested_count.py`. It is committed ALONE after this section and before any scored run,
and its blob is named in the results.

**The arms.** Every arm reads the same planted pools.
- **O0:** the shipped `pool_deflation.read_pool`.
- **R2:** the recommended reader, written in the gate as a wrapper over the shipped reader. It has three terms:
  - the cell term;
  - the `w_form` field term (None or not `flat` adds one);
  - the disclosure record.
- **C1:** each look adds one. Its result is recorded, not judged.

**The plants.** Each is R2 with one term removed or broken. Each must turn its named invariant RED.

| Plant | What it is | Must fail |
|---|---|---|
| PLANT_SILENT | O0 itself | I4 |
| PLANT_RAW | C1 | I1 |
| PLANT_NO_NEW_CELL | the cell term dropped | I2 |
| PLANT_FLAT_ONLY | the w term dropped | I3 |
| PLANT_LATE | reads looks dated after `as_of` | I5 |

**The worlds.** 200 per seed.
- A planted pool of 40 to 400 sweep cells. Each cell has 1 to 3 measured clusters, or none: cluster ids are absent on
  a share 0.5 of cells.
- One parent EPISODE per judged strategy, at 1 to 3 judged strategies a cell.
- Hold screens and SCREEN keys.
- One `-NESTED` look per judged strategy, dated in a 30-day span, carrying `w_form`.
- The grid:
  - q, the share of looks in a cell with no sweep rows: {0, 0.01, 0.05};
  - v, the share of non-flat looks: {0, 0.5, 1};
  - u, the share of looks with `w_form` None: {0, 0.02}.
- All of these are **chosen a priori**, to bracket the measured live shapes. Those shapes are 2 of about 1,222 looks
  in an uncounted cell, every w flat, and 40.7 looks a day (step 1).

**The invariants.** Fixed here, before the gate exists.
- **I1.** A look with `w_form` `flat`, in a counted cell, adds 0 to R2's count.
- **I2.** Each cell present only through looks adds `UNMEASURED_CELL_K` exactly once, however many looks it holds.
- **I3.** Each look with `w_form` None or not `flat` adds exactly 1.
- **I4.** R2's reading matches the planted truth on three counts:
  - `nested_looks`, every look dated on or before `as_of`;
  - the cells those looks added;
  - the non-flat looks counted.
- **I5.** Three properties:
  - a later `as_of` never lowers R2's count;
  - a look dated after `as_of` is not read;
  - five seeded permutations of the trial order give the same count.
- **I6, the writer leg: a BUILD plant, expected RED on HEAD.**
  - The real `run_nested_test`, on a scratch pool in a temporary directory, for a `flat` strategy, must write a
    `-NESTED` trial whose `w_form` reads `flat`. On HEAD it writes None, so R2 counts that flat look +1.
  - The gate records I6 and requires it RED on HEAD. The build's own test must turn it green, and so must a re-run of
    this gate after the build.
  - The same leg reads `run_station(...).as_record()["gates"]` and requires False, on HEAD and after the build.
- **I7, the scale.** At N0 = 17,732, 40.7 looks a day and 365 days (step 1, measured), with every look flat, the bar
  ratio `expected_bar_change(N0, R2)` stays below 1.001. C1's ratio is recorded beside it.

**The seeds.** Fixed: 994 and 20261202. One fresh seed is drawn at run time, recorded, and must be one no earlier run
used.

**PASS on HEAD** needs all of:
- I1 to I5 and I7 hold on every world of all three seeds;
- every plant fails its own invariant in at least one world of each seed;
- I6's writer half reads RED, and its `gates` half reads False.

Anything else is RED, and the RED is kept in the results.

**Materiality.** The count gates nothing, because g2 ranks (addendum 621). This gate shows that R2 counts what it
says it counts. A RED on I1 to I5 means the reader is wrong. A RED on I7 means R2 moves the bar, and the
recommendation is restated.

## 9. Step 4 results (2026-12-02; these answer the pre-registration committed at dd40d5e9, gate alone at ddcf5ad4)

**Simulation leg:** scripts/mc_cl994_nested_count.py (blob f0f296a4, unchanged since ddcf5ad4). The run records are
`research/cl994/gate_run_fixed.json` and `research/cl994/gate_run_fresh_474876493.json`, printed by the gate and
copied as they stood.

**Verdict on HEAD: PASS on all three seeds**, by section 8's rule. The seeds were 994, 20261202 and fresh 474876493;
the fresh one was drawn with `secrets.randbelow`, and no earlier run used it.

| Seed | Worlds | R2 failures (I1–I5) | PLANT_SILENT (I4) | PLANT_RAW (I1) | PLANT_NO_NEW_CELL (I2) | PLANT_FLAT_ONLY (I3) | PLANT_LATE (I5) |
|---|---|---|---|---|---|---|---|
| 994 | 200 | none | 200 RED | 134 RED | 123 RED | 165 RED | 183 RED |
| 20261202 | 200 | none | 200 RED | 134 RED | 113 RED | 165 RED | 178 RED |
| 474876493 | 200 | none | 200 RED | 134 RED | 116 RED | 164 RED | 186 RED |

The plants that are not RED in every world are the expected ones. PLANT_RAW, PLANT_NO_NEW_CELL and PLANT_FLAT_ONLY
can only fail where the world has a look of the kind they mishandle. For example, q = 0 worlds have no uncounted cell,
and v = u = 0 worlds have no non-flat look.

- **I6, the writer leg, on the real `run_station`.**
  - Both strategies (`flat` and `volatility-scaled`) RAN, and `as_record()["gates"]` reads False.
  - The `-NESTED` trial's `w_form` reads **None for both**, so R2 counts each look +1.
  - That is the build plant, RED on HEAD, as pre-registered: today's writer would make R2 overcount every flat look.
  - The build's test must turn it green, and so must `--after-build`.
- **I7, the scale.** At the measured N0 = 17,732 and 14,856 looks a year, all flat:
  - R2 adds 0 for a look in a counted cell;
  - the measured +4 a month from uncounted cells moves the bar by 1.000138 a year, under 1.001;
  - C1 would take N to 32,588, a bar ratio of 1.0306.

**What the results do not show.** They show that R2 counts what it says it counts. They do not show that a scaled
look IS a new cluster: that +1 was chosen a priori in step 3, and no source covers lower-tail dependence. They also do
not test C1 against R2 as a ruling. That choice is Hussain's, and the gate records C1's scale for him.

**Agreement:**
- **The code:** `read_pool` already counts the parent EPISODE only through its cell, and a flat look's stream is the
  development stream by code identity.
- **The record:** the live pool and judged rows give +4 in 30 days under R2, against +1,222 under C1. 3,661 EPISODE
  trials carry `w_form`, and the `-NESTED` writer sets none.
- **The research:** the A and B sources count independent trials, not tests run.
- **These three agree on R2 for a flat look.**
- **They DISAGREE on a look that selects nothing.** White, Hansen and Gelman–Loken would count it whatever its use;
  Bailey and López de Prado and the FDA tie counting to selection. R2 sits between them: the look is in the family,
  at R-CL-23's clustered weight, and it is named on every reading.
- **They also disagree on tail dependence.** No source covers it, and R2 takes the side that cannot understate N.

**The ask, R-CL994-1.** Does a recorded-only nested look enter g2's effective trials?
- **Recommended: R2 with G as a guard**, built PROVISIONAL.
- **The alternative is C1:** +1 per look, about +14,868 a year, with the bar ×1.031.
- If he rules C1, the change is one term in the same reader.

RULINGS: none yet. R-CL994-1 goes to amos-assistant for Hussain, READY on `tools/ask_readiness.py`.

## 10. The build's break test (2026-12-02, after build 9c64a5a5)

### Break test F266-NESTED-TRIAL-UNCOUNTED#1
- attack the check's own claim :: `research/cl994/after_build_equivalence.py` — the shipped reader against the pre-registered R2, built over O0 from cfc55ab7, gives 0 mismatches in 2,400 readings. The gate's own `--after-build` reads RED by construction, and that is recorded, not hidden (addendum 1529).
- include files I did not write :: `research/cl994/measure_cl994_refined.py` — R2 over the live `data/trials/kc4_pool.jsonl` and the loop's judged rows (`data/loop_state/bg_*.jsonl`), +4 in 30 days.
- vary the world size :: `scripts/mc_cl994_nested_count.py` — 40 to 400 cells a world, grid q × v × u, 600 worlds.
- try the obvious fix and show it is wrong :: `research/cl994/gate_run_fixed.json` — C1 (+1 per look) is PLANT_RAW, RED on I1 in 134 of 200 worlds per seed. At the live scale it adds +14,868 a year for no new configuration.
- run it where I did not write the tests :: `tools/suite_time.py select --paths adaptive_apex/research/pool_deflation.py adaptive_apex/research/regime_weight_test.py tests/test_cl994_nested_trial_count.py --run` — 3,262 collected, 3,260 passed, 1 skipped, 1 peer red cured at bc769242. Live lane 50 of 50.
- reproduce on the unchanged code first :: `cfc55ab7` — the four plants of `tests/test_cl994_nested_trial_count.py` fail there, and the three twins pass.
- walk it on the AST, not on a string :: NOT PERFORMED — the reader matches the registry's own id form (`<sid>-NESTED`, written by `run_nested_test`). The `w` is read from the registry's `w_form` field, not from text. This note will carry the ask R-CL994-1.
