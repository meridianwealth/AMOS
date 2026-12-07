# R-CL1080 (2026-12-05): what toll multiple survives the development-to-held-out shrink, what it costs in admitted cells, and a pre-registered test on replays nobody has seen

**Row.** CL-1080, cluster F10-LOOP-COST-INPUT, session A13, worktree wt-A13. RESEARCH (S9): **nothing in `config/hunt_config.yaml` changes**; the multiple is Hussain's to set (the row's ruling cell: *"the toll multiple is Hussain's to set, after the four steps measure what survives the held-out shrink"*). Opened at his word, 2026-12-04, "tyes" to taking the admission multiple through the four steps.

**The row's four steps** (vault `05-build/open-items.md`, CL-1080): (1) what multiple survives the development-to-held-out shrink, (2) what it costs in admitted cells, (3) the recommendation, (4) a pre-registration, the gate alone, and results on replays nobody has seen. The ruled four-step order (break every option alone on our stores, graded full-text sources, recommendation, pre-registration then gate then results, each its own commit) is kept; the row's (1) and (2) are measured in step 1 below.

~~Four-step: step 1 of 4~~ (the note has since reached step 2)

~~Four-step: step 2 of 4~~ (the note has since reached step 3)

~~Four-step: step 3 of 4~~ (the note has since reached step 4: pre-registration 37f2ab4f, gate de3b9dd7, results section 5)

(That line was kept, as declared, until the results landed: R-24 (c) admits the note on it while its gate does not yet exist.)

## 0. Frame

**Route (R4).** The claim, with its file and quote: `config/hunt_config.yaml:62`, `min_capture_toll_multiple: 1.0`, *"R1 — BASIS: chosen a priori at 1.0, the arithmetic floor; anything below funds the venue, not the estate"*, read by `scripts/loop_background.py` (`if capture_per_trip < toll_multiple * cost:` refuses the cell) on the DEVELOPMENT span (`fold_refit.capture_per_trip(series, posmap, iidx, [d for d, _ in dated[:dev_n]], ...)`). Step 1 of the routing (our own cached data) answers what the floor does: every judged row records the gate's own figure as `f28.cost_dial_bps` (`creation_feedback.f28_block(capture_per_trip_bps=...)`, fed `capture_per_trip * 1e4` at the gate) beside `cost.round_trip_bps`, and every replayed window can be re-run through the shipped engine (A12's `research/measure_r_cl1076.py`). Step 2 (the docstring) states the floor's own scope: *"the arithmetic floor"*, a break-even bar on the span it is read on. Step 3 (provenance and its scope): **chosen a priori**, and its scope is the development span; clause (c): the declared basis explains why the number is 1.0, never what 1.0 admits held out. That is what this note measures.

**Check what exists (S3).** `capability_inventory.py --check`: `toll_multiple` 4 modules (`research/cost_sensitivity.py`, the standing toll-curve measurement: *"every toll row on bg_progress records the cell's gross capture per trip, which is cost-independent, so 'cells clearing the toll at cost x' is a count"*; three mc_ cost gates, none on the multiple's held-out calibration); `capture_per_trip` 4 (`fold_refit.capture_per_trip`, the ONE copy of the statistic, reused here, not copied); `haircut` 16 (`research/creation_score.py` carries Harvey and Liu's NONLINEAR Sharpe haircut, *"high Sharpes are trimmed modestly, marginal ones heavily — which is precisely why a flat 50% haircut"* is wrong); `shrinkage` 14 (prospecting and taxonomy shrinkage, none on the toll); `selection_decay` none. Our own notes read first: `research/R-CL1076-swing-heldout-lessons.md` (A12: held-out capture per trip median 0.96x cost on 107 ADMISSIBLE windows; its K3 is this row's measurement, descriptive only there), `research/R-CL695-3-pit-capture.md` (development S about twice held-out), `research/R-F198-pilot-trade-unit-wiring.md` (the trade unit is completed round trips).

**Settled rulings this must not re-open.** R-CL695-1 (no core-plus-overlay). R-L02-2 (a replay is never forward evidence for SIZING; this note sizes no position, it calibrates an admission bar). F198 (the trade unit). The F176 / CL-697 rule that the fold refit re-asks the SAME toll statistic (`_fold_select(..., _mult=toll_multiple, ...)`): whatever multiple is set binds the folds too, so a recommendation is for one number used in both places.

**Differential.** Three candidate readings of "admitted cells earn about break-even held out":
- (D1) **flat selection shrink**: held-out capture is a roughly constant fraction s of the development capture the gate read, so a multiple of 1/s restores break-even. Separated by: the ratio held-out / development per window is roughly flat across the development figure.
- (D2) **nonlinear shrink (regression to a mean near zero)**: marginal admits (development just above 1x) shrink most, strong ones least or not at all, as Harvey and Liu's haircut predicts for Sharpe. Separated by: held-out capture against development capture has a slope well below 1 and an intercept near or below zero; a flat multiple then over-cuts strong cells and under-cuts marginal ones less than it seems.
- (D3) **no information**: the development figure does not predict the held-out figure at all (a slope near zero), so no multiple helps; raising it only spends fewer trials at the same held-out mean. Separated by: rank correlation between development and held-out capture near zero, and held-out medians flat across multiples.

**Gap (R3).** Missing: any calibration of the admission multiple against held-out evidence. Today the loop admits a cell at 1.0x its round-trip cost read on the span the rule is tuned on, and nothing measures what that bar means on a window the cell has not seen, so the bar's meaning is "break-even on a flattering span".

**Classification.** Research only. Changing the multiple is a NEW NUMBER in a decision path (FIX_DRILL step 6): parked for Hussain; this note measures, recommends and pre-registers. No config, code path, store or universe changes.

**Pre-mortem.** Assume this fails in a month. Why? (a) **Selection on the y-axis**: the replayed windows are only cells that passed the toll AND the rest of the pipeline and were judged; raising m is read on a population already filtered, and nothing can be said about multiples below 1.0 (no refused cell is ever replayed). Declared, not curable from this store. (b) **Object mismatch**: the gate reads the cell's base candidate; the replay is the judged rule (a selected point or the family's station). Measured both ways in step 1. (c) **Spent windows**: steps 1-3 read windows already looked at; the number is decided only on replays appended after the step-4 pre-registration. (d) **Crypto dominates the answer**: crypto's held-out capture is negative (A12), so a pooled multiple could be driven by one class; reported per class. (e) **Small N**: about 3 to 10 ADMISSIBLE replays a day; the pre-registration fixes N by simulated power or says the read cannot be made.

## 1. Step 1: every option broken alone on our stores, with the row's (1) what survives the shrink and (2) what it costs in admitted cells

**Measured on this tree's live stores, 2026-12-05** (derived from data). `research/measure_cl1080_toll_shrink.py` (read-only), two passes:
- **The engine pass** (`--root LIVE --out`): every row of `data/trials/pit_replays.jsonl` (248, replay_on 2026-11-18 to 2026-12-04) re-run through the shipped engine by A12's `measure_r_cl1076.measure` (imported, not copied), plus, per window: `x_gate` = the judged row's `f28.cost_dial_bps` / `cost.round_trip_bps` (the ratio the toll gate read on the development span, the cell's base candidate); `x_rule` = the same statistic recomputed on the replayed rule's own development span; `y` = the same statistic (`posmap.get(i-1)` truthy, gross log return per COMPLETED round trip, `trade_unit`) on the held-out window of the replayed rule, over the same cost. 247 served (S-BG-30939 not in the cache), **221 usable**: the rebuilt net within 1e-6 of the recorded `paper_net_return` (A12's fidelity rule), with x and y defined.
- **The fast pass** (`--positions-only`): no engine; the per-trip dispersion on each span (for O6) and `cell_effective_trials`.
- All 248 replayed strategies carry `f28.cost_dial_bps`; all are judged FAILED. Population for the cost leg: the 1,433 judged rows in `data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl` (run_on 2026-10-12 to 2026-12-04) that carry both figures; every one has x >= 1.00, the gate's floor, as it must.
- **The windows are spent** (R-CL695-3 O8d): everything below is descriptive and chooses nothing; the number is read only on replays appended after the step-4 pre-registration.

### 1.1 What survives the shrink (the row's (1))

| Set | n | x_gate median | y median | median y / x_gate | Spearman(x_gate, y) | Spearman(x_rule, y) |
|---|---|---|---|---|---|---|
| ADMISSIBLE | 108 | 2.15 | 0.82 | **0.35** | +0.30 | +0.17 |
| ADMISSIBLE equity | 93 | 2.61 | 1.59 | **0.51** | +0.26 | +0.15 |
| ADMISSIBLE crypto | 15 | 1.55 | -1.19 | -0.71 | (n 15) | |
| CONTAMINATED | 113 | 2.77 | 0.32 | 0.14 | | |

Held out, by the development ratio the gate read (ADMISSIBLE; median y with a 95% bootstrap interval, 2,000 resamples, seed 1080, chosen a priori):

| x_gate bin | n | median y | 95% interval | y >= 1 |
|---|---|---|---|---|
| [1, 1.5) | 21 | 0.51 | -0.37 to 1.43 | 9 |
| [1.5, 2) | 31 | 0.24 | -1.33 to 1.59 | 11 |
| [2, 3) | 14 | 0.31 | -1.81 to 3.10 | 6 |
| [3, 5) | 23 | 2.93 | 1.83 to 6.48 | 16 |
| [5, inf) | 19 | 3.11 | -1.98 to 6.63 | 11 |

**What it says against the differential (section 0).** The median cell keeps about a third of its development capture held out (equity about a half): **the shrink is about 2x for equity and about 3x pooled, not the 1x the floor assumes.** It is not flat (D1): cells below x = 3 keep almost nothing (median y 0.2 to 0.5), cells from 3 up keep about 3x cost, and the top bin regresses again (its interval reaches below zero). It is not "no information" (D3) either: x ranks y at +0.30 on ADMISSIBLE windows, and the gate's x ranks better than the selected rule's own x_rule (+0.17), so selection between the gate and the judge adds inflation the gate's figure does not carry. **D2 (nonlinear, marginal admits shrink most) fits best**, which is Harvey and Liu's direction (step 2), on our own object. **Crypto has no information at all**: 0 of 15 ADMISSIBLE crypto windows positive after cost at ANY multiple (the whole column), x itself spans only 1.05 to 2.24.

### 1.2 What it costs in admitted cells (the row's (2))

Share of judged cells a multiple m would still admit (1,433 judged rows; the toll is cost-independent per cell, so this is a count, as `research/cost_sensitivity.py` says of the toll leg):

| m | all (1,433) | non-crypto (1,359) | crypto (74) |
|---|---|---|---|
| 1.5 | 0.86 | 0.88 | 0.53 |
| 2.0 | 0.74 | 0.77 | 0.26 |
| 2.5 | 0.66 | 0.68 | 0.14 |
| 3.0 | 0.58 | 0.61 | 0.12 |
| 4.0 | 0.44 | 0.46 | 0.04 |

**No pass on record is lost at any m**: none of the 57 rows in `bg_passes.jsonl` (2026-08-28 to 2026-10-29: early swing passes and the buy-and-hold rows) carries `f28.cost_dial_bps`, so none has an x to fall below a raised floor; the 1,433 with an x are all FAILED. The cost of a higher m is therefore trials not spent (cells refused earlier, before screen and pilot) and the held-out winners among the removed cells, counted per option below. Cells refused at 1.0 are never replayed, so **nothing on the store says what a multiple BELOW 1.0 would admit**: a declared limit, not curable here.

### 1.3 Each option broken alone

Read on the 108 usable ADMISSIBLE windows (y: held-out capture over cost; "net > 0": the engine's net return after the judge's cost).

| Option | Admits (judged pop.) | ADMISSIBLE kept | median y kept (95% int.) | y >= 1 kept | net > 0 kept | Removed: n, median y, y >= 1 | The break |
|---|---|---|---|---|---|---|---|
| **O1** keep 1.0 | 1.00 | 108 | 0.82 | 53 (49%) | 53 (49%) | none | **Break-even by construction**: the held-out median sits below 1x cost and net > 0 is a coin flip. The a-priori basis ("the arithmetic floor") holds on the development span only (clause (c), section 0). |
| **O2** flat 1.5 | 0.86 | 87 | 1.46 | 44 (51%) | 46 (53%) | 21, 0.51, 9 | Moves the median but barely the hit rate: 1.5 removes the [1, 1.5) bin only, and the [1.5, 3) bins it keeps earn 0.24 to 0.31 held out. Under-cuts the measured shrink. |
| **O3** flat 2.0 (the "2x" of R-CL695-3) | 0.74 | 56 | 2.25 (0.71 to 4.54) | 33 (59%) | 34 (61%) | 52, 0.35, 20 | Better, but keeps the [2, 3) bin (median 0.31). The 2x figure was the selected rule's Sharpe ratio dev/held-out, not the gate's per-trip x, whose pooled shrink is about 3x (1.1). Loses 20 removed cells that cleared 1x held out (38% of those removed). |
| **O4** flat 3.0 | 0.58 | 42 | 3.02 (1.33 to 5.31) | 27 (64%) | 28 (67%) | 66, 0.35, 26 | The only flat value whose kept median interval clears 1x on these windows, and it sits where 1.1's bins change. **Breaks:** it costs 42% of admitted cells (39% of ADMISSIBLE windows) and loses 26 removed cells that cleared 1x held out (39% of the removed); the [5, inf) bin regresses, so "more x is better" does not hold past 5; and the choice of 3 is READ OFF these spent windows (the bin edge), so it is a hypothesis for step 4, not a finding. |
| **O5** a per-class multiple (crypto separate) | crypto 0.26 at 2, 0.12 at 3 | crypto 15 | -1.19 at 1.0; -1.35 at 2.0 | 2, then 0 | 0 at every m | | **No crypto multiple works**: 0 of 15 positive after cost at any m, and x carries no information there. A crypto-only multiple is a crypto exclusion under another name, which is a universe decision and A12's K8 finding (CL-1076), not a toll calibration. Equity alone: m = 2 kept 53 (median y 2.66), m = 3 kept 41 (3.11). |
| **O6** a confidence bound instead of a multiple: admit when the development per-trip mean minus z standard errors clears 1x cost | (fast pass) | z = 1: 30; z = 1.645: 15 | 1.52; 0.83 | 15; 7 | | | **Broken**: it cuts harder than O4 and keeps worse cells (z = 1.645 keeps a median 0.83). The trip dispersion available is the selected rule's (the gate's base candidate's is not recorded), so this reads a proxy; on that proxy, per-trip noise does not separate held-out winners. Measured with 114 development trips at the median: the standard error is small beside the shrink, which is selection and period, not sampling noise. |
| **O7** a multiple rising with trials (Bailey et al.'s expected-max inflation) | | | | | | | **Broken on this store**: `cell_effective_trials` is 2 to 4 on every usable window (2: 76, 3: 26, 4: 6), and the shrink does not grow with it (median y / x 0.32 at 2, 0.45 at 3 to 4). And the gate reads the cell's BASE candidate, which no grid selected, so the inflation the theory prices is not in the gate's figure; it enters after the gate (x_rule ranks worse than x_gate, 1.1). |

**What step 1 settles and what it does not.** Settled on the store: the 1.0 floor admits cells whose held-out capture is below cost at the median; the shrink is nonlinear (marginal admits shrink most); crypto is outside any multiple's reach; a confidence bound and a trials-scaled multiple do not survive. Not settled: which flat value. 2.0 and 3.0 both lift the held-out median above 1x on these spent windows with intervals that overlap, and 3.0's edge is a bin boundary read off the same windows. That is the question step 4 tests, on windows nobody has seen.

## 2. Step 2: sources, graded, read in full text

Read by a research leg on 2026-12-05; every quote below was fetched and read in full text in that run (page, table or figure named), none carried from another note. Prior readings on record, not relied on: R-CL242 line 42, R-CL978 lines 143-250 (which records Suhonen et al. NOT USED, 403), R-CL880 line 160. **The metric caveat governs every row:** each study measures decay in SHARPE or MEAN RETURN; the toll gate reads per-trade gross edge over round-trip cost, which also moves with trade count. Only Bajgrowicz & Scaillet measures anything per trade against cost, and no source measures a cost hurdle m directly.

| Grade | Source | Depth | Finding, verbatim | Scope / what it does not cover |
|---|---|---|---|---|
| A | Harvey & Liu (2015), "Backtesting", JPM Fall 2015, 12-28. https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF | FULL TEXT | p.12: "Our results show that the multiple testing haircut is nonlinear. The highest Sharpe ratios are only moderately penalized, while the marginal Sharpe ratios are heavily penalized." p.19: "the haircut is almost always more than and sometimes much larger than 50% when the annualized Sharpe ratio is less than 0.4. On the other hand, when the Sharpe ratio is greater than 1.0, the haircut is at most 25%." p.18: "When there are more trials, the haircut is even larger." Exhibit 1: E/P (SR 0.43) haircut 26.6/50.0/61.6% at N=10/50/100; BAB (SR 0.78) 4.6/7.9/9.3%. | A significance-equivalent transformation, NOT a measured OOS outcome; US long-short factors, before costs; Sharpe only. |
| A | McLean & Pontiff (2016), J. Finance 71(1):5-32. https://Www.Gwern.net/doc/economics/2016-mclean.pdf | FULL TEXT | Abstract: "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication. The out-of-sample decline is an upper bound estimate of data mining effects." p.7: "The decay in portfolio returns is larger for predictor portfolios with higher in-sample returns and higher in-sample t-statistics." Table II col 3: post = 0.157 (s.e. 0.103) - 0.532 x in-sample mean (s.e. 0.221). | 97 cross-sectional equity predictors, monthly, no costs; one spec per paper, trials unknown. |
| B | Falck, Rej & Thesmar (2021), arXiv:2105.01380v1 (authors at Capital Fund Management, which sells fund management). https://arxiv.org/pdf/2105.01380 | FULL TEXT (arXiv v1; the QF version not read) | p.12: "OOS Sharpe is well approximated by a linear function of IS Sharpe with slope .57." p.5: "Contrary to our expectations, we find that the in-sample t-stat is only a weak predictor of performance decay." p.4: "model flexibility ... predicts OOS performance decay." | 72 US anomalies, beta-hedged, no costs; selection by publication, not grid search. |
| B | Wiecki, Campbell, Lent & Stauth (2016), SSRN 2745220 (Quantopian sold the platform and allocated capital from it), via a mirror carrying the SSRN footer: https://c.mql5.com/forextsd/forum/208/All%20that%20Glitters%20Is%20Not%20Gold%20-%20Comparing%20Backtest%20and%20Out-of-Sample%20Performance%20on%20a%20Large%20Cohort%20o.pdf | FULL TEXT | Abstract: "commonly reported backtest evaluation metrics like the Sharpe ratio offer little value in predicting out of sample performance (R² < 0.025)". p.8: "the more backtests a quant ran, the higher the IS Sharpe ratio, the lower the OOS Sharpe ratio, and the larger the shortfall." | 888 US-equity platform algorithms; one regime change; correlation, not a decay ratio by IS level. |
| A (contrary) | Jensen, Kelly & Pedersen (2023), J. Finance 78(5) (Kelly and Pedersen at AQR, which sells funds). https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf | FULL TEXT | p.31: "in-sample alphas contain something 'real' rather than being the outcome of pure data mining, as factors that performed better in-sample also tend to perform better out-of-sample." p.32: "there is evidence that the dots in Figure 8 have a concave shape ... the highest in-sample alphas may be data-mined or arbitraged down." Fig. 8 Panel B: OOS alpha = 0.03 + 0.26 x IS alpha. | Factors, CAPM alpha, gross; a prior fitted across 153 factors. |
| A | Bailey, Borwein, Lopez de Prado & Zhu (2014), Notices AMS, preprint. https://carmamaths.org/jon/backtest.pdf | FULL TEXT | p.9: "if the researcher tries only N = 10 alternative configurations ... he or she is expected to find a strategy with a Sharpe ratio IS of 1.57, despite the fact that all strategies are expected to deliver a Sharpe ratio of zero OOS". p.11: "the more independent configurations a researcher tries (N), the more likely she is to overfit, and therefore the higher should the acceptance threshold should be". | Theory and simulation; independent trials; Sharpe; no costs. |
| A | Bajgrowicz & Scaillet (2012), JFE 106:473-491. https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Bajgrowicz_Scaillet.pdf | FULL TEXT | Abstract: "an investor would never have been able to select ex ante the future best-performing rules. Moreover, even in-sample, the performance is completely offset by the introduction of low transaction costs." p.481: "Trading rules that survive the inclusion of transaction costs are often not among those that perform best before costs. Transaction costs must be treated as endogenous and not exogenous to the selection process." Table 4: reselected portfolio IS Sharpe 3.41-5.34 vs OOS 0.47 to -0.74. | 7,846 single-instrument technical rules, DJIA daily 1897-2011, per-trade cost: the nearest object. One index; one-month IS windows. |
| NOT USED | Suhonen, Lennkh & Perez (2017), JPM | SECONDARY (co-author's blog; SSRN 403) | "median haircut of 72%" (blog) | Not read in full; not used. |

Derived by me from the sources' own numbers: McLean-Pontiff Table II col 3 gives retention about 0.99 / 0.74 / 0.63 at IS mean 0.3 / 0.58 / 1.0 %/mo (proportional decay RISES with strength); JKP Panel B about 0.41 / 0.32 / 0.29 at 0.2 / 0.5 / 1.0. Bailey et al.'s inflation is additive in Sharpe (about sqrt(2 ln N)/sqrt(years)), so proportionally largest for marginal rules.

What step 2 changes: (a) size: measured Sharpe/mean decay 26% (mining upper bound) to 43-74%; none per trade over cost. (b) flat vs nonlinear: the sources CONFLICT: theory (Harvey-Liu, Bailey) says marginal rules shrink most; published-factor data (McLean-Pontiff, JKP, Falck) say flat or strongest shrink most. Plausible reason, untested: near-noise grids vs real but arbitraged factors; our grids are the former. Our own store decides it for our object (step 1). (c) trials: theory supports, empirics weak; E. Bajgrowicz-Scaillet: cost must be endogenous to selection, which is what a toll gate is.

**Against our own store (step 1).** The sources' conflict on shape is settled for OUR object by step 1.1, not by choosing a source: on the gate's per-trip figure, marginal admits (x < 3) keep about 0.2 to 0.5x cost held out and x from 3 to 5 keeps about 2.9x, the theory's direction (Harvey and Liu; Bailey et al.), not the published-factor data's. That fits the plausible reason above (our grids are near-noise rules, not published factors). Step 1's O7 break also bears on (c): the gate reads an unselected base candidate, so the trial-count inflation the theory prices enters after the gate, which is consistent with the weak empirical trial evidence and gives no basis for a trials-scaled multiple at the gate.

## 3. Step 3: the options reconciled, and the recommendation

### 3.1 Reconciliation: code, vault and research

- **The code (what runs).** One multiple, `min_capture_toll_multiple: 1.0`, read on the development span of the cell's BASE candidate (`scripts/loop_background.py`, `if capture_per_trip < toll_multiple * cost`), and re-asked by every fold refit through `_fold_select(..., _mult=toll_multiple, ...)` (F176 / CL-697). `max_trips_per_year: null`, because *"the toll gate below already prices frequency honestly"*.
- **The vault (what was ruled).** The 1.0 is *"chosen a priori at 1.0, the arithmetic floor"* (`config/hunt_config.yaml:62`); ~~no ruling has ever calibrated it.~~ *(struck 2026-12-07, A13: wrong; CL-14 was RULED on 2026-10-12, "the toll multiple stays 1.0", on `scripts/mc_f10_rulings.py`, under addendum 624; found by the claim verifier, section 6.)* CL-1080's ruling cell: the number is Hussain's after the four steps. CL-1076 (A12) found the floor lands held-out capture at break-even and named it K3, descriptive only.
- **The research (step 2).** In-sample edge shrinks out of sample by 26% (mining alone, an upper bound) to 43-74% on factor data; theory puts the largest proportional shrink on marginal rules; no source measures a per-trade cost hurdle.

**Where they disagree, and why.** The code and the vault say 1.0 is break-even; the store (step 1) says 1.0 on the development span is about 0.82x cost held out at the median (equity 1.59x, crypto -1.19x), and that marginal admits keep almost nothing. **Why: an assumption the store has since overturned**: the floor's basis assumes the development figure is the held-out figure, and it is about 2x (equity) to 3x (pooled) too high, more so near the floor. The turnover cap's comment rests on the same assumption. Research and store agree on the direction and the shape; they disagree only on size, because the sources measure Sharpe or mean return on factors and we measure per-trip gross edge on single-instrument rules.

### 3.2 The options after steps 1 and 2

| Option | After steps 1 and 2 |
|---|---|
| O1 keep 1.0 | **Rejected**: break-even held out by construction (1.3), and its basis is overturned (3.1). |
| O2 1.5 | **Dropped**: under-cuts the measured shrink; keeps the [1.5, 3) bins that earn 0.24 to 0.31x held out. |
| O3 2.0 | **Recommended** (3.3). |
| O4 3.0 | **Kept as the alternative arm in step 4**, not recommended: its edge over 2.0 rests on a bin boundary read off spent windows, and it costs 42% of admitted cells. |
| O5 per-class | **Dropped as a toll option**: no crypto multiple makes crypto pay (0 of 15 at any m). Crypto is a FINDING for the universe question (A12's K8), routed, not decided here. |
| O6 confidence bound | **Dropped** (broken, 1.3). |
| O7 trials-scaled | **Dropped** (broken, 1.3; step 2's (c)). |

No option was added in this step, so nothing new needs breaking (the four-step rule: a step-3 option is broken alone on the stores in its own commit).

### 3.3 Recommendation

*(Superseded 2026-12-07 by section 6: this recommendation re-opens CL-14, ruled 2026-10-12, which the break below missed. The restated recommendation is to keep 1.0. The text is kept as written.)*

**Raise `min_capture_toll_multiple` from 1.0 to 2.0, PROVISIONALLY, and only once step 4's read on unseen replays holds; until then change nothing (S9, S10; the row's ruling cell).** Reasons, from steps 1 and 2:

1. **2.0 is the reciprocal of the measured equity shrink** (median held-out / development 0.51, derived from data, step 1.1), and equity is 93 of the 108 usable ADMISSIBLE windows and 1,359 of the 1,433 judged cells. It also sits inside the research's measured range: 43-58% decay on factor data (McLean and Pontiff; Falck et al.; Jensen et al.) is a retention of 0.42-0.57, a multiple of 1.8-2.4.
2. **On the spent windows it moves the held-out median from 0.82x to 2.25x cost** and net > 0 from 49% to 61%, at a cost of 26% of judged cells (step 1.2), with no pass on record lost.
3. **3.0 reads better on the same windows but is not recommended**: the improvement comes from the [2, 3) bin (14 windows, median 0.31x, interval -1.81 to 3.10), which is too few windows to set a number on, and 3.0 costs a further 16 points of admitted cells and 6 more held-out winners. Step 4 carries 3.0 as its alternative arm, so the unseen read can overturn this.
4. **Crypto is not fixed by any multiple** and must not be read as fixed by this one: under 2.0, 26% of crypto cells are still admitted, and on the spent windows none of them paid. Stated to Hussain beside the number.
5. **One number in both places**: the fold refit reads the same multiple (F176 / CL-697), so 2.0 raises the folds' bar too. That is intended (one statistic, one bar), and it is said so that the change to fold verdicts is not a surprise.

### 3.4 Seven-item break of the recommendation (FIX_DRILL step 14)

| Item | Reading |
|---|---|
| Reused holdout | Steps 1-3 read the 221 spent windows. The number is decided only on replays with `replay_on` after the step-4 pre-registration's commit, `look_number` 1. A12's CL-1076 pre-registration also reads windows from 2026-12-05 (K3, descriptive). Those are a different question on the same windows; both are named, and this note's read uses its own date floor. |
| Hindsight labels | x is the gate's own recorded figure, written at judgement (`f28.cost_dial_bps`); ADMISSIBLE is `pit_replay`'s label. Neither is chosen here. |
| Small N per cell | Bins hold 14 to 31 windows; that is why 3.0 is not recommended off a bin edge. Step 4 fixes N by simulated power. |
| Uncounted trials | Counted: 7 options, 8 multiples tabled, 5 bins, 2 passes. ~~The confirmatory test in step 4 is one per arm (2.0 primary, 3.0 secondary)~~ *(corrected 2026-12-07: three tests, T1 and T2 on 2.0 and T3 on 3.0, section 4.1)*, with the split stated there. |
| Cost differences | Every figure is at the judge's charged round trip (`cost.round_trip_bps`), the same cost the gate reads. |
| A settled ruling it re-opens | ~~None.~~ *(struck 2026-12-07, A13: wrong; raising the multiple re-opens CL-14 (ruled 2026-10-12: stays 1.0) and leans against addendum 624 (CL-65: the backtest hurdle leans toward not missing real edges); section 6.)* It sizes no position (R-L02-2), adds no overlay (R-CL695-1), keeps F198's trade unit and F176's one statistic. Changing the 1.0 is the open ruling CL-1080 itself asks. |
| An existing module it duplicates | None. The statistic is `fold_refit.capture_per_trip`'s; the engine re-run is A12's; `research/cost_sensitivity.py` measures the toll curve against COST, not against held-out evidence, and is cited for the count. |

**Prediction, declared before step 4** (chosen a priori from step 1's 0.51 and step 2's 43-58%): on unseen replays, cells at x >= 2 earn a higher held-out capture than cells at 1 <= x < 2 (about 0.7 probability), and the median of the kept cells is above 1x cost (about 0.6).

## 4. Step 4: pre-registration (committed alone, before any gate code is written or run)

**Simulation leg:** `scripts/mc_r_cl1080_toll_multiple.py` (a gate with an R24 literal; committed alone after this section, run only after its own commit).

Every number below is **chosen a priori** with its reason (R1), or **derived from data** where it says so (the spent windows of step 1, used ONLY to shape the power world, never to judge).

### 4.1 What is tested

The recommendation (3.3): a cell's held-out capture per trip over cost, y, is higher when the gate's development ratio x is at least 2.0, and the cells 2.0 keeps earn more than their cost held out. The alternative arm 3.0 is tested beside it.

- **T1 (primary, 2.0 separates):** one-sided Mann-Whitney U, H1: y(x >= 2) stochastically greater than y(1 <= x < 2).
- **T2 (primary, 2.0 pays):** one-sided exact sign test on the kept cells (x >= 2), H1: P(y > 1) > 0.5.
- **T3 (secondary, 3.0 over 2.0):** one-sided Mann-Whitney U, H1: y(x >= 3) greater than y(2 <= x < 3).
- **Levels:** family-wise 0.05 split Bonferroni over the three tests, **0.0167 each** (chosen a priori: three confirmatory tests, no ordering assumed).
- **Materiality:** T1 counts only if the median y of the kept cells minus the median y of the removed is at least **0.5** (half a round-trip cost per trip, chosen a priori as the smallest gap that changes whether a typical cell pays); T2 only if the kept median y is at least **1.0**; T3 only if its median gap is at least **0.5**.
- **Verdict on the read:** 2.0 is SUPPORTED if T1 and T2 both reject and are material. 3.0 is put instead only if, in addition, T3 rejects and is material. Anything less resolves to the DEFAULT: **keep 1.0 and report the measured figures** (a test that fails to reject never moves the number; materiality memory, addendum 892's rule).

### 4.2 The worlds (all synthetic; the R24 literal carries every number)

x is drawn lognormal with log-median ln 2.15 and log-sd 0.77 (derived from data: step 1.1's ADMISSIBLE quantiles 1.20 / 8.51 at 10% / 90%), redrawn below 1.0 (the gate's floor). y = mu(x) + 2.9 e, e Student-t with 3 degrees of freedom (scale derived from data: step 1.1's ADMISSIBLE interquartile range of y, -1.22 to 3.17, over the t3 interquartile width 1.53).

| World | mu(x) | Plants | What it checks |
|---|---|---|---|
| W0 null | 0.82 for every x | no link from x to y (step 1's pooled median) | C1: T1 rejects at most 0.07; C2: T2 rejects at most 0.07 (kept median 0.82 < 1) |
| W0b T2 edge | 1.0 for every x | kept median exactly at cost | C3: T2 rejects at most 0.07 |
| W1 power | 0.35 below 2, 2.25 at 2 and above (step 1.3's removed and kept medians, derived) | the recommendation's world | C4: T1 and T2 each reject at least 0.80 |
| W2 harm | 2.25 below 2, 0.35 at 2 and above | the multiple removes the winners | C5: T1 rejects at most 0.07; the verdict never reads SUPPORTED |
| W3 T3 power | 0.35 below 2, 0.31 for 2 to 3, 2.93 at 3 and above (step 1.1's bins, derived) | 3.0 is the better floor | reported, no criterion (T3 is secondary) |

Fixed seeds **1080** and **20261207**; one fresh seed **20261208** reported, not judged. **1,000 worlds** per cell (chosen a priori: a rejection rate's Monte Carlo standard error is at most 0.016).

### 4.3 N

**N** is the smallest of **{30, 45, 60, 90, 120}** usable windows at which C1-C5 all hold on both fixed seeds. If none does, the confirmatory read is NOT run, and that is the result.

### 4.4 The confirmatory read (declared now, run later, once)

- **Rows:** `data/trials/pit_replays.jsonl` rows with `admissibility.state` ADMISSIBLE, `look_number` 1, `replay_on` on or after **2026-12-08** (strictly after this commit's date), measured by `research/measure_cl1080_toll_shrink.py` at its step-1 blob (eb4b1314) and usable by step 1's rule (rebuilt net within 1e-6 of the recorded figure; x and y defined); the first N in ledger order. A12's CL-1076 read draws on windows from 2026-12-05 for a different, descriptive question (its K3); the overlap is declared, and this read uses only its own floor.
- **Read once,** by a script committed before the read, after N such rows exist. At step 1's rate (108 usable ADMISSIBLE windows over 2026-11-18 to 2026-12-04, about 6 a day, derived from data) N = 60 takes about 10 days.
- **What each outcome means:** SUPPORTED: the recommendation goes to Hussain as 2.0 (or 3.0 under 4.1's rule) with the read's figures; it is his number (the row's ruling cell). Not supported: the default, keep 1.0, with the read's figures; the measured shrink stays on record for him.
- **Predictions** (3.4, unchanged): T1 about 0.7; kept median above 1x about 0.6.

## 5. Step 4: results, against the pre-registration 37f2ab4f

**Gate.** `scripts/mc_r_cl1080_toll_multiple.py`, committed alone at de3b9dd7 after the pre-registration and run after that commit: 1,000 worlds a cell, fixed seeds 1080 and 20261207, fresh seed 20261208 reported. Before the scored run, a 2-world execute-only smoke run (output discarded) checked only that it runs; nothing was scored before de3b9dd7. Record: `research/cl1080_runs/mc_r_cl1080_run.json` and `.txt`.

### 5.1 The criteria

Rejection rates (T1, T2) at N = 30 / 45 / 60 / 90 / 120:

| World | seed 1080 | seed 20261207 | fresh 20261208 | Criterion |
|---|---|---|---|---|
| W0 T1 | 0.014 / 0.019 / 0.019 / 0.013 / 0.008 | 0.018 / 0.016 / 0.018 / 0.020 / 0.023 | 0.015 / 0.017 / 0.023 / 0.012 / 0.019 | C1 <= 0.07: **PASS** |
| W0 T2 | 0.005 / 0.008 / 0.005 / 0.007 / 0.003 | 0.001 / 0.003 / 0.008 / 0.005 / 0.005 | 0.006 / 0.007 / 0.005 / 0.008 / 0.004 | C2 <= 0.07: **PASS** |
| W0b T2 | 0.014 / 0.009 / 0.015 / 0.016 / 0.013 | 0.013 / 0.010 / 0.011 / 0.013 / 0.018 | 0.005 / 0.010 / 0.011 / 0.008 / 0.008 | C3 <= 0.07: **PASS** |
| W1 T1 | 0.194 / 0.282 / 0.389 / 0.552 / **0.702** | 0.200 / 0.318 / 0.398 / 0.594 / **0.715** | 0.200 / 0.323 / 0.397 / 0.561 / 0.670 | C4 >= 0.80: **FAIL at every N** |
| W1 T2 | 0.134 / 0.236 / 0.343 / 0.547 / **0.666** | 0.156 / 0.247 / 0.351 / 0.571 / **0.679** | 0.137 / 0.243 / 0.346 / 0.538 / 0.682 | C4 >= 0.80: **FAIL at every N** |
| W2 T1; SUPPORTED | 0 to 0 at every N; 0 | 0; 0 | 0 to 0.001; 0 | C5 <= 0.07: **PASS** |
| W3 T3 (no criterion) | 0.219 / 0.319 / 0.443 / 0.640 / 0.786 | 0.224 / 0.339 / 0.465 / 0.614 / 0.785 | 0.207 / 0.333 / 0.427 / 0.622 / 0.782 | reported |

**Verdict, as section 4.3 wrote it:** C1, C2, C3 and C5 hold on both fixed seeds at every N; **C4 holds at no N in the grid, so the confirmatory read is NOT run, and that is the result.** Nothing about the gate, the worlds or the criteria is changed to accommodate it (R3).

### 5.2 What the result means

1. **The tests are honest and the read is too small.** Size is ~~0.001 to 0.027~~ 0.001 to 0.023 *(corrected 2026-12-07: 0.027 was W0b's T1, not a C1-C3 cell)* against 0.0167 (C1-C3), and the harm world never reads SUPPORTED (C5). But in the recommendation's own world, built from step 1's medians (removed 0.35x, kept 2.25x cost), held-out y per cell is so noisy (scale 2.9 cost units, t3 tails, derived from step 1's spread) that 120 windows detect the separation only about 70% of the time. Step 1's gap is real on the spent windows; a confirmatory read that would see it again needs more windows than the grid allowed.
2. **By the pre-registration's own rule the default stands: keep 1.0 for now**, with the measured figures on record. The recommendation (3.3, 2.0 provisionally) is NOT confirmed. It is not refuted either; it is untested at a feasible size.
3. **The next act, not taken here:** a NEW pre-registration, committed alone and disclosed as made after this gate, with a larger N grid (the W1 power curve, derived from this gate, reaches about 0.80 a little beyond 150 windows; at about 6 usable ADMISSIBLE windows a day that is about 4 weeks), or a pooled read that also counts CONTAMINATED windows, which A12's admissibility rule would have to allow. A pre-registration is not edited after its gate reads (R3). Whether to wait 4 weeks for the read, or to set the number now on the spent evidence, is Hussain's call (the row's ruling cell; S10).
4. **T3 (3.0 over 2.0)** reaches 0.79 power at 120 in its world, so it is no more decidable than T1.
5. **Predictions (3.4):** not read; the read did not run.

**Agreement:** the three legs agree on the DIRECTION. The code's 1.0 floor is read on the development span; the store (step 1) shows that span overstates held-out capture about 2x for equity and 3x pooled, with marginal admits shrinking most; the research (step 2) measures 26-74% decay and, in theory, the largest proportional shrink on marginal rules. They agree that **crypto is outside any multiple's reach**. They DISAGREE on whether the evidence is enough to set a number: the spent-window figures favour 2.0 (or 3.0), and the simulation shows that a fresh read of the size the replay rate allows within about 3 weeks could not confirm either. **Why they disagree: per-cell held-out capture is noisy and the fresh-window supply is slow**, so evidence that is suggestive in aggregate cannot be confirmed in a few weeks. Resolving it (wait, or set the number now on spent evidence) is Hussain's.

## 6. Correction after the results (dated 2026-12-07, session A13): a settled ruling the step-3 break missed

The results of section 5 stand unchanged against the pre-registration 37f2ab4f and its gate de3b9dd7; this section corrects the record around them.

**What was checked and how.** `tools/verify_claims.py` read two claims WRONG against `MILESTONE_LEDGER.md`: section 3.1's *"no ruling has ever calibrated it"* and section 3.4's *"A settled ruling it re-opens: None"*. Both are wrong. The ledger's dated note of 2026-10-12 under addendum 665 (the rulings sitting; addendum 685 dispositions CL-14 as closed by it) reads: *"CL-14 CLOSED as answered (RULED) ... the toll (`config/hunt_config.yaml` `min_capture_toll_multiple: 1.0`) stays at break-even, screening out only cells that cannot pay their own trading cost; the edge bar stays where it is ruled, R-ECON-1 at four times cost at the deployed size (addenda 619 and 665) with the judge's existing three-times cost door before it; raising the toll loses more than one real edge per bad strategy stopped at every step above 1x (1.2 to 3.6 under the 60%-null prior, 4.7 to 12.9 uniform ...), which addendum 624 ruled against"*, and Hussain answered *"yes"*. Addendum 624 (CL-65), his words: *"what I dont want is us missing real edges because we were being too careful. things get proven after backtests in forward as well"*. Both are struck in place above, and the size figure the verifier also caught (0.027) is corrected. **Drill step skipped: R2's "check the record for an existing disposition", and FIX_DRILL step 14's "a settled ruling it re-opens", which I answered without searching the ledger for `toll`.**

**What it changes.**
1. **The step-3 recommendation (raise to 2.0) re-opens CL-14 and leans against 624.** CL-1080 was opened at Hussain's word to take the multiple through the four steps, so asking again is his act, not a re-ask made by a session. But the ask must carry CL-14's grounds beside the new evidence, and it now does.
2. **What is new since CL-14.** CL-14 was decided on a simulation under priors (grade D, a 60%-null prior E), before any held-out replay existed. Held-out replays were first measured after CL-14 (A15's R-CL695-3, addendum 1624; A12's CL-1076, addendum 1635, both 2026-12-04); step 1 is the first to read them per cell against the gate's own x. On it, at 2.0 the toll would stop 52 ADMISSIBLE cells, 32 below 1x cost held out and 20 at or above: about 0.6 cells at or above cost lost for each one stopped below. CL-14 simulated 1.2 to 3.6. But one window's y at or above 1 is not a "real edge" (a single noisy look, step 4's scale 2.9 cost units), so the two figures measure different objects, and neither settles the other.
3. **The toll is not the only cost bar.** Downstream, the judge's three-times cost door and R-ECON-1 (four times cost at the deployed size) already stand, and every replayed strategy was judged FAILED (the 248 step 1 read, and all 256 in `data/trials/pit_replays.jsonl` on 2026-12-07). So, on this record, raising the toll would change which cells spend trials, not what passes. That is the strongest reading of CL-14's *"screening out only cells that cannot pay their own trading cost"*.
4. **The restated recommendation: KEEP 1.0. CL-14 and 624 stand, and step 4 could not confirm a change.** The held-out shrink (step 1) is put to Hussain as a FINDING: the development figure overstates held-out capture about 2x (equity) to 3x (pooled). Two options go with it, and he chooses: (a) a new pre-registration at about 150 windows, about 4 weeks of replays, before any change; or (b) leave the toll and read the shrink where it bites, at the judge's cost doors, which this note did not examine. No config change in either case. Crypto stays a finding for CL-1076's K8.

*Dated note, 2026-12-07 (A13), on a verifier reading of section 3.3's "43-58% decay on factor data (McLean and Pontiff; Falck et al.; Jensen et al.)":* in one run the claim verifier read it WRONG, giving as its reason that the ledger records Jensen et al.'s decay as "about a third". Searched: no ledger line pairs Jensen with "about a third". The ledger's Jensen citation (addendum 713, L26) is about replication of signs, not a decay size. Checked instead against the primary sources as read in full text in step 2: McLean and Pontiff, 58% lower post-publication (abstract); Falck et al., an OOS-on-IS slope of 0.57 (p.12), a 43% decay; Jensen et al. p.30, in-sample alpha 0.49%/mo against 0.26%/mo post-sample, a 47% decay. The claim stands on its primary sources as stated.
