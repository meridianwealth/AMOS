# R-HORIZON-RESOLUTION-2026-12-11 — trading horizon and data resolution per strategy in the creation loop

**Four-step: step 4 of 4** (complete: pre-registration 8bccc1f2, gate 20c9c2f4, results below)

Session live-review, 2026-12-11. Asked by Hussain (verbatim): "what i'm trying to establish here is 1) the frequency we
trade with for which rules and strategy would be varied. 2) Data depth requirement per strategy. So we want strategies
which can trade in multiple timeframes and also we want to understand which depth coverage of data works best for each
strategy. for example: for a weekly mean reversion strategy, the performance deterioriates if we provide tick level data
to it but it works better if we use daily candles". He then said "yes" to opening this note.

Governing record, read first:
- **Addendum 665 (2026-10-09), the KEY of a data requirement, RULED:** "data requirements shouldn't be set by shape;
  they should be set per strategy from how noisy the instrument is, how fast its edge acts and whether we can trade
  that fast". Built since, at promotion only: a measured spread (T2 (h)), the first-tradable re-check (T2 (i)), and the
  declared-horizon rule (T2 (g), `adaptive_apex/research/fill_convention.py:1069`), whose horizon is provisionally the
  cell's BAR (R-CL815-1). Vault L53 CR-DATA-GATE carries these as BUILT. Nothing in this note reopens 665.
- **Operator directive 2026-09-01, "hunt ALL timeframes"** (`config/hunt_config.yaml`, intraday for every class since
  2026-09-19): five intervals, 1d, 8h, 4h, 1h and 15m, per class.
- **Addendum 621:** the creation score gates nothing. **Addendum 665's CL-41 (ii):** the MinBTL variant cap, "counted
  nominally per instrument across every family, bar size and re-ask".

Every figure below was measured on 2026-12-11 on the stores named beside it (grade D, our own data), read-only, by
scratch scripts kept in the session scratchpad.

## 1. Step 1 — each option broken alone, on our stores

### 1.1 What the loop does today (the baseline every option is broken against)

- Each (instrument, interval) pair is its own cell, and each idea runs per cell (`scripts/loop_background.py:3724-3731`).
- **Parameters are counted in BARS, not in time.** The grids (`scripts/run_specifications.py:1685`) carry daily-calendar
  numbers (252 a year, 63 a quarter, 21 a month), and `family_scope.cell_params` rescales none of them per interval.
  So the same candidate is a different-horizon strategy on each interval:

| Candidate | crypto 1d | 8h | 4h | 1h | 15m | US equity 1h | 15m |
|---|---|---|---|---|---|---|---|
| ts_momentum N = 252 bars | 252.0d | 84.0d | 42.0d | 10.5d | 2.6d | 36.0d | 9.7d |
| ma_cross N = 200 bars | 200.0d | 66.7d | 33.3d | 8.3d | 2.1d | 28.6d | 7.7d |
| breakout N = 20 bars | 20.0d | 6.7d | 3.3d | 20.0h | 5.0h | 2.9d | 0.8d |
| stretch_reversion N = 20 bars | 20.0d | 6.7d | 3.3d | 20.0h | 5.0h | 2.9d | 0.8d |
| rsi_reversion n = 14 bars | 14.0d | 4.7d | 2.3d | 14.0h | 3.5h | 2.0d | 0.5d |
| log_corridor N = 504 bars | 504.0d | 168.0d | 84.0d | 21.0d | 5.2d | 72.0d | 19.4d |

  (Bars per day: crypto continuous, `HUNT_BARS_PER_DAY`; US equity a 6.5-hour session, 7 hourly and 26 quarter-hour bars.)
- **The cost gate removes most intraday cells before any trial** (`data/loop_state/bg_progress.jsonl`, 538,913 rows):
  toll gate 36% of 1d idea cells, 64% at 8h, 74% at 4h, 88% at 1h, 93% at 15m; pilot or judge reached by 25%, 12%, 9%,
  3% and 1%.
- **Judged on one interval only:** of 3,986 (instrument, effect) pairs judged, 3,609 (91%). All 57 final passes in
  `bg_passes.jsonl` are daily (51 `1d`, 6 with no interval).
  *Correction to what live-review told Hussain on 2026-12-11 ("no idea has ever been judged on all five"):* that was
  read from the progress store, which keys a cell by EFFECT. The pool (`data/trials/kc4_pool.jsonl`, keyed by family)
  shows 4 (instrument, family) pairs judged on all five: USDJPY ma_cross, SPUS ma_cross, DOGE-USD ma_cross, BTT-USD
  ma_cross. The two stores' keys differ; the pool is the judged record.
- **Cross-interval consistency of one idea, as parametrised today** (pool, 3,161 judged pairs with an SPA p; 375 judged
  on two or more bars; 637 bar-pairs): significant at 0.05 on both bars 27, on one only 121, on neither 489; Spearman
  rho of the two SPA p-values 0.237. The bar with the lowest p per pair: 1d 147, 4h 100, 8h 76, 1h 40, 15m 12. One
  idea holds on every bar: DOGE-USD ma_cross (p 0.055, 0.007, 0.002, 0.003, 0.026 at 15m, 1d, 1h, 4h, 8h).
- **The variant cap binds already:** 246,611 of 423,164 rows in `data/loop_state/bg_parked.jsonl` cite the variant cap
  or MinBTL.
- **History span in the cache, median years (count of files)** (`data/cache/*_{15m,1h,daily}.csv`, first and last row):
  equity 15m 6.2 (524), 1h 6.2 (527), daily 28.2 (837); forex 15m 6.2 (153), 1h 6.2 (152), daily 36.9 (157); crypto
  15m 4.4 (270), 1h 4.5 (269), daily 5.5 (355).
- **Noise share by interval** (`artifacts/data_requirement_key_2026-10-09/r1_noise_share.json`, rho = -2cov/var on
  consecutive returns, an UPPER bound that includes true reversal; median, share above the 10% line): FX 15m 0.126
  (62%), 1h 0.063 (26%), 4h 0.074 (33%), 8h 0.053 (19%), 1d 0.113 (56%); US equity 15m 0.018 (7%), 1h 0.023 (14%),
  4h 0.043 (33%), 8h 0.122 (55%), 1d 0.067 (30%); crypto alts 15m 0.073 (36%), 1h 0.040 (17%), 1d 0.071 (44%).
- **Several resolutions in one strategy:** `series/series_set.py` (R-TB-2) is consumed by `features/engine.py` and the
  replay adapters, the live path; the creation loop reads one series per cell through `get_bars`.
- **Trading frequency as a dial:** `max_trips_per_year: null` in `config/hunt_config.yaml`; frequency is an output of
  the grid and the bar, priced by the toll gate.
- **What the significance gate compares:** the SPA pool is the cell's own parameter variants
  (`scripts/loop_background.py:3132-3139`), same instrument, interval and family. The programme-wide trial count that
  counts every bar size sits in the creation score (`research/pool_deflation.py`), which gates nothing.

### 1.2 The options, each broken alone

| Option | What it is | Breaks, measured on our stores |
|---|---|---|
| **O1** keep today's sweep | five intervals, grids in bars | (a) it varies horizon and resolution together (table 1.1), so it cannot answer "same strategy, daily vs finer data", which is Hussain's weekly mean-reversion question; (b) the intraday cells die at the toll gate mostly because their HORIZON shrank to hours, a cost verdict on a different strategy, not a verdict on the resolution; (c) the choice among intervals is not counted at the SPA gate; (d) as parametrised, one idea's significance barely carries across intervals (rho 0.237; 27 of 637 bar-pairs both significant) |
| **O2** horizons in time, resolution swept at a fixed horizon | each family's lookback and hold stated in days or hours and converted to bars per interval; one strategy judged at 1d, 4h and 1h input | (a) **history depth confound:** intraday files hold about 6 years against daily's 28-37 (equity, FX); a fair comparison is confined to the overlap and discards most daily history, or compares two windows and changes two things at once; (b) long horizons on fine bars need many bars: a 252-day lookback is 6,552 equity 15m bars or 24,192 crypto 15m bars before the first decision, inside 4.4-6.2 years of history; (c) the variant cap already parks 246,611 rows, and every added resolution is a variant on the same instrument; (d) same horizon on finer bars can add signal flips, so turnover and cost may rise (unmeasured here); (e) the daily-only calendar family (`family_scope.DAILY_ONLY_FAMILIES`, seasonality) and the intraday family (`INTRADAY_FAMILIES`, intraday_momentum) have no fixed-horizon form |
| **O3** resolution chosen ex ante per strategy by addendum 665's key (noise share, edge speed, executability) | no sweep; the rule names the resolution | (a) the measured noise share does not fall with coarser bars: FX reads 0.126 at 15m and 0.113 at 1d, US equity peaks at 8h (0.122); the estimator is an upper bound that counts true reversal as noise, so it cannot separate "noisy data" from "a reverting market"; (b) its 10% line is grade E, and the thresholds note says "No source read gives a noise-share line for trading verdicts" (`artifacts/data_thresholds_2026-10-09/data_thresholds.md:91`); (c) it says when finer data is NEEDED, and nothing in it says when coarser data is BETTER, which is the weekly mean-reversion case |
| **O4** the resolution choice counted as trials at the gate | SPA's pool gains each resolution's variants | (a) the SPA pool is a cell's grid today (1 to 18 variants per family in `GRIDS`, median 4); three resolutions multiply it, and a larger max-of-models lowers the power to pass a real edge (size unmeasured); (b) alone it does not fix O1's horizon drift: it would correct for choosing among five different strategies, not among five data resolutions |
| **O5** cross-resolution robustness as evidence | an idea earns credit, or must hold, at two or more resolutions | (a) under today's grids only 27 of 637 bar-pairs are both significant, so a hard requirement passes almost nothing; (b) a strategy whose edge lives at one horizon, Hussain's weekly mean reversion, would be penalised for being specific; robustness is only meaningful across RESOLUTIONS at a fixed horizon, which needs O2; (c) DOGE-USD ma_cross shows the property exists on our data (5 of 5 bars at p 0.055 or lower) |
| **O6** several resolutions inside one strategy | slow signal on daily, entry timing on finer bars (`SeriesSet`) | (a) the creation loop has no multi-series cell; `SeriesSet` lives in the live path only; (b) the intraday leg is bounded by the 4.4-6.2 years of intraday history; (c) each pairing is another counted variant, against a cap that already binds |
| **O7** a history-depth axis: which window length suits a strategy | the development window's length varied per strategy | (a) nothing measures window length today; the depth rules are a floor (504 daily bars' span per interval), the MinBTL cap and the 25% holdout (`research/required_depth.py`); (b) every length tried is another selection to count; (c) longer is not obviously better where regimes change, and daily history reaches 28-37 years: unmeasured on our stores |
| **O8** trading frequency as an explicit dial | a target trips-per-year per strategy | (a) frequency is an output of horizon and bar today; a dial on it (`max_trips_per_year`, null) is a filter on outcomes, not a design of the strategy; (b) under O2 the horizon in time largely sets the frequency, so O8 adds little beside O2 |

**What every option meets.** Three constraints recur: the intraday history is about 6 years against decades of daily;
the per-instrument variant cap already binds; and the significance gate counts only a cell's own grid. Any design that
tests a strategy at more than one resolution spends trials against the cap and must be counted at the gate, or its
passes are selected and not corrected.

## 2. Step 2 — research at each break (full text, graded)

Read 2026-12-11 by two research legs. Every source was fetched in that run. PDFs were read through a text extractor
(r.jina.ai), and quotes were pulled from the extracted text; they are verbatim fragments with section or page, NOT yet
checked character by character against the PDFs. The re-fetch check (`tools/refetch_check.py`) owes that before the
ask is presented. Grades: A peer-reviewed primary (journal text, or its working paper where the journal copy was not
read, said in the row); B practitioner or an author with a product, the seller named; E working paper or preprint not
found in a journal. Where a leg's brief and addendum 411 used different letters, the letter here is A/B/E as defined
in this paragraph.

| Grade | Source (version read) | Break it bears on | Verbatim, with location | Scope: what it does not cover |
|---|---|---|---|---|
| A | Aït-Sahalia & Mykland, NBER WP 9611 (2003), published RFS 18 (2005) with Zhang, https://www.nber.org/papers/w9611.pdf | O2 (d), O3 (a) | Introduction: "if noise is present but unaccounted for, then the optimal sampling frequency is finite"; section 4: "Since AVAR_normal(σ̂²) is increasing in ∆, it is optimal to sample as often as possible" | variance estimation only, never a trading signal |
| A | Zhang, Mykland & Aït-Sahalia, "A Tale of Two Time Scales" (2003 draft of JASA 2005), https://www.stat.cmu.edu/tr/tr786/tr786.pdf | O2 (d), O3 (a) | section 8: "the usual realized volatility mainly estimates the magnitude of the noise term rather than anything to do with volatility"; section 1: "The usual mechanism for dealing with the problem is to throw away some data" | integrated volatility only |
| A | Moskowitz, Ooi & Pedersen, "Time Series Momentum", JFE 104 (2012), https://fairmodel.econ.yale.edu/ec439/jpde.pdf | O1 (a), O2 | section 1: "lower frequency data mitigates many of these issues" (a stated design choice); section 2.4: volatility from "exponentially weighted lagged squared daily returns" | signal monthly; no resolution test; no costs |
| E | Baltas & Kosowski, "Momentum Strategies in Futures Markets and Trend-following Funds" (WP, 2012; first 100k of 134k characters read), https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/BK_MOMF_Full.pdf | O1 (a), O8 | section 3: "both J and K are measured in months, weeks or days depending on the rebalancing frequency of interest"; section 4.2: "the effects hold for higher frequencies of rebalancing, without any drop in the mean return or Sharpe ratio levels" (before costs); section 4.3: the daily (1,1) Sharpe falls 2.63 to 0.37 in the second half | horizon and frequency move together, as in our O1 |
| B | Baltas & Kosowski, "Improving Time-Series Momentum Strategies" (WP, 2013, hosted by CME, which sells futures), https://www.cmegroup.com/content/dam/cmegroup/education/files/improving-time-series-momentum-strategies.pdf | O2 (d) | section 5.2: "the choice of trading signal has a huge effect on turnover"; Table V: a 12-month trend t-statistic on DAILY prices, turnover 54.76% against 162.38% for the sign signal, Sharpe 0.99 against 1.04 (Ledoit-Wolf p 53.31%) | gross Sharpe; monthly rebalancing |
| A | Roll, "A Simple Implicit Measure of the Effective Bid-Ask Spread", JF 39 (1984), https://www.bauer.uh.edu/rsusmel/phd/roll1984.pdf | O3 (a) | p.1129: "The covariance is minus the square of one-half the bid-ask spread"; p.1127: assumes "an informationally efficient market"; p.1134: "Further work will have to decide whether market inefficiency or nonstationarity, or both, is the problem" | US equities, daily vs weekly |
| A | Lo & MacKinlay, "When Are Contrarian Profits Due to Stock Market Overreaction?", NBER WP 2977 (1989), published RFS 1990, https://www.nber.org/system/files/working_papers/w2977/w2977.pdf | O3 (a) | section 4: under a bid-ask model "expected profits can be positive only at lag 1"; positive profits at lags 2 and beyond "provide direct evidence against the common component/bid-ask spread model" | weekly cross-sectional contrarian, US equities |
| A | Nagel, "Evaporating Liquidity", NBER WP 17653 (2011), published RFS 2012, https://www.nber.org/papers/w17653.pdf | O3 (a) | section 3: "the mean returns are only about half as big when quote-midpoints are used"; Table 1: 0.30% a day on trade prices, 0.18% on midquotes | daily 1-5 day reversal, US equities 1998-2010 |
| E | Kurth, Eisler, Rej & Bouchaud, arXiv 2607.01550 (2026; authors at CFM, a trend-following manager), https://arxiv.org/html/2607.01550v1 | O1 (b), O8 | section 1: decay is "speed-dependent, with fast signals (horizons of days to weeks) most affected whereas slow ones are approximately intact"; abstract: what separates them is "the volatility-normalised tick size" | daily-settlement signals; no resolution comparison |
| B | NBIM Discussion Note 1-2014, "Momentum in Futures Market" (an asset owner; sells nothing), https://www.nbim.no/globalassets/documents/news/2014/discussionnote_time_series_momentum_latest.pdf | O5 | section 3.4: "diversification benefits from combining traditional monthly strategies with higher frequency weekly strategies" | costs "beyond the scope of this note" |
| B | Chan, blog, 2016-04-07 (sells books, courses and fund management), http://epchan.blogspot.com/2016/04/mean-reversion-momentum-and-volatility.html | Hussain's weekly mean-reversion example | SPY Hurst intraday 0.494 against daily 0.469: "mean reversion strategies on SPY should work better interday than intraday"; his own reply on daily closes: "they always exaggerate mean reversion, due to noise" | no backtest; undercuts itself |
| A | White, "A Reality Check for Data Snooping", Econometrica 68 (2000), https://users.ssc.wisc.edu/~bhansen/718/White2000.pdf | O1 (c), O4 | p.1114: "Conducting inference without properly accounting for the specification search can be extremely misleading" | no sampling-frequency specifications |
| A | Hansen, "A Test for Superior Predictive Ability", JBES 23 (2005), postprint https://cdr.lib.unc.edu/downloads/zp38wf793 | O1 (c), O4 (a) | section 6: "it is necessary to account for the full data exploration before making a legitimate statement about significance"; section 2.4: "the poorly performing alternatives cannot simply be omitted"; section 5: adding the 3,304-model universe moved the SPAc p from 4.8% to 10% | stationarity assumed; one clock for every loss series |
| A | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", J. Computational Finance 20 (2017), revised 2015, https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf | O2 (c), O4, O7 | section 2.2: configurations include "alternative sample lengths on which the moving averages are computed" and "holding periods, sampling frequencies, and so on"; the matrix needs "observations ... synchronous for every row across the N trials" | trials on different bar clocks enter only once aligned |
| A | Bailey, Borwein, López de Prado & Zhu, "Pseudo-Mathematics and Financial Charlatanism" (authors' 2014 version of the Notices AMS paper), https://carmamaths.org/jon/backtest.pdf | O2 (c), O7 | section 2: the researcher evaluates "what are the optimal sample sizes, signal update frequency"; section 3: "if only 5 years of data are available, no more than 45 independent model configurations should be tried"; independence is "a quite conservative estimate" | IID Normal assumed |
| A | Harvey & Liu, "Backtesting", J. Portfolio Management (2015), https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF | O4 (a) | p.16: "Correlation affects multiple testing, in that it effectively reduces the number of independent tests" | does not define whether frequencies count as tests |
| A | Rossi & Inoue, "Out-of-Sample Forecast Tests Robust to the Choice of Window Size", JBES 30 (2012), WP https://econ-papers.upf.edu/papers/1404.pdf | O7 (b) | section 4: searching five windows rejects at "more than 0.13" at a nominal 5%; introduction: "a large window is preferable if the data generating process is stationary", "a shorter window may be more robust to structural breaks" | forecast loss, not trading P&L |
| A | Pesaran & Timmermann, "Selection of Estimation Window in the Presence of Breaks", J. Econometrics 137 (2007), WP https://rady.ucsd.edu/_files/faculty-research/timmermann/estimation-window.pdf | O7 (c) | section 1: "it is often optimal to use pre-break data to estimate forecasting models"; section 5: combination and pooling "work well, particularly when the break is sufficiently small" | MSFE, strict exogeneity |
| A | Clark & McCracken, "Improving Forecast Accuracy by Combining Recursive and Rolling Forecasts", IER 50 (2009), WP https://www.kansascityfed.org/documents/5375/pdf-RWP04-10.pdf | O7 (c) | section 2.3: "in the absence of a break, the recursive scheme is always best" | macro MSE |
| E | Ghysels, Santa-Clara & Valkanov, "Predicting Volatility: Getting the Most out of Return Data Sampled at Different Frequencies", NBER WP 10914 (2004), https://www.nber.org/papers/w10914.pdf | O6 | abstract: "Surprisingly, the direct use of high-frequency (5-minute) data does not improve volatility predictions"; "daily realized power (involving 5-minute absolute returns) is the best predictor" | volatility forecasting only |

NOT USED (abstract, summary or bibliographic record only): Bandi & Russell, RES 75 (2008) (only a 2003 draft read);
Conrad, Gultekin & Kaul, JBES 15 (1997); Kaul & Nimalendran, JFE 28 (1990); Hachemian, Tavernier & Van Royen, SSRN
2349848 (2013), read only through a CXO Advisory summary; Harvey, Liu & Zhu, RFS (2016); Ghysels, Santa-Clara &
Valkanov, "The MIDAS Touch" (2004) beyond its abstract and introduction; Moontower, Alpha Architect and Quantpedia
pieces (snippets).

**What the research adds to step 1's breaks.**
1. *Hussain's weekly mean-reversion example has no peer-reviewed test.* No source read holds a signal's calendar
   horizon fixed and varies only the input resolution. The one direct claim is a practitioner's Hurst reading (B),
   whose author also says daily closes "exaggerate mean reversion". Whether coarser input helps a slow strategy is
   therefore an open, measurable question on our stores, not a known result: that is the case for O2.
2. *Why finer data can hurt, and when it cannot.* Finer sampling biases a naive estimator through microstructure
   noise (Aït-Sahalia & Mykland; Zhang et al.), but once the noise is handled the finest data wins. A
   fixed-window return depends only on its end prices (reasoning, not a source), so finer bars change a signal through end-price noise, through
   how the signal is BUILT (Baltas & Kosowski 2013: daily data in a trend t-statistic cut turnover by about two thirds
   at the same gross Sharpe), and through volatility scaling. O2's break (d), more flips, is where finer data costs;
   it is a turnover question, so a fixed-horizon test must be judged NET of cost.
3. *The noise-share rule cannot pick the resolution (O3).* Roll's covariance assumes an efficient market and says it
   cannot separate inefficiency from nonstationarity; real reversal and bounce are separated in the literature by
   midquotes (Nagel: about half survives) or by lag structure (Lo & MacKinlay: bounce pays at lag 1 only). Our
   `rho` uses neither, which explains why it read non-monotone. O3 needs midquotes or a lag test before it can say
   anything, and we hold no quotes.
4. *The resolution choice must be counted at the gate (O1 (c), O4).* White and Hansen put every searched
   specification in the pool; the overfitting paper names "sampling frequencies" and sample lengths as
   configurations. Correlated variants count for less than independent ones (Harvey & Liu), so a raw multiple
   over-penalises; the overfitting method needs the trials on one synchronous clock, so fixed-horizon variants must be
   compared on a common (daily) return grid. That is also what removes O2's two-window confound (break (a)): judge
   every resolution on the same calendar span and the same daily return grid.
5. *A history-depth axis is a snooped search (O7).* Five windows inflate a 5% test past 13% (Rossi & Inoue); the
   longest window wins without breaks and loses with them (Clark & McCracken; Pesaran & Timmermann). Window length is
   a choice to count or to average over, never to pick freely.
6. *Mixed resolutions inside one strategy (O6).* The only measured gain is aggregating 5-minute data into a daily
   volatility measure, not feeding raw intraday bars into the signal (Ghysels et al.). It supports using finer data
   for the RISK inputs (volatility, sizing) of a slow strategy, not for its signal.

## 3. Step 3 — refine, and the recommendation

The refined designs are COMPOSITIONS of the options step 1 broke; none adds an unbroken component, so each inherits its
parts' breaks. Hussain's two asks are kept as the designs' purpose: (1) the frequency a strategy trades at is a
property of the STRATEGY, varied per rule; (2) the data resolution a strategy reads is chosen per strategy by
evidence, as in his weekly mean-reversion example.

| Design | Parts | What it answers | Inherits |
|---|---|---|---|
| **D1 fixed-horizon resolution probe** | O2 + O4: each family's lookback and hold stated in trading days and converted to bars per input resolution; one strategy judged on 1d, 4h and 1h input; all resolutions judged on the SAME calendar span (the intraday overlap) and on ONE daily return grid, net of registry cost; the resolution choice entered in the SPA pool beside the parameter variants | ask (2) directly: which input resolution suits a strategy at its own horizon; ask (1) through the horizon in time | O2 (a)-(e), O4 (a) |
| **D2 D1 with fine data for risk inputs only** | D1 + O6 in the one form step 2 found measured: the signal on its chosen resolution, the volatility scaling from intraday returns aggregated to a daily measure | whether intraday data helps a slow strategy through sizing rather than signal | D1's, O6 (a)-(c) |
| **D3 D1 with cross-resolution robustness RECORDED** | D1 + O5 as a recorded property, never a gate: the strategy's net Sharpe at each resolution on the record | which strategies "can trade in multiple timeframes" (ask 1), without penalising a horizon-specific edge (O5 (b)) | D1's, O5 (a)-(c) |
| **D4 window length** | O7, constrained by step 2: no free search; the expanding window stays the default (Clark & McCracken: best without a break) and a rolling window is recorded beside it as information, counted if ever used to select | history depth per strategy, without a snooped window search | O7 (a)-(c) |

Not carried: **O3** (the noise-share rule) cannot pick a resolution until bounce is separated from reversal by
midquotes or a lag test (step 2 point 3), and the estate holds no quotes; it is named for later, not built. **O8** (a
frequency dial) is subsumed by D1, where the horizon in time sets the frequency. **O1** stays as the baseline every
design is measured against.

**THE RECOMMENDATION: D1, with D3's record, built first as an OFFLINE PROBE beside the loop, not inside it.** Why,
from steps 1 and 2:
1. *Only D1 can answer the question asked.* Step 1 showed today's sweep varies horizon and resolution together
   (table 1.1), and step 2 found no published test of a fixed horizon at different resolutions: the answer has to be
   measured on our data.
2. *The comparison is fair only on one span and one clock.* Intraday history is about 6 years against decades of
   daily (step 1); the overfitting method needs synchronous trials (Bailey et al. 2017). So every resolution is judged
   on the intraday overlap, on daily returns, net of cost (step 2 point 2: finer data costs through turnover).
3. *The resolution choice is counted.* White and Hansen put every searched specification in the pool; leaving it out
   is the snooping step 1 found in O1 (c). Correlated variants count for less than independent ones (Harvey & Liu),
   which SPA's bootstrap carries without a hand-set haircut.
4. *D3 is recorded, never gated,* because a horizon-specific edge (Hussain's weekly mean reversion) must not be
   penalised for being specific (O5 (b)).
5. *Offline first,* because the variant cap already binds on the live loop (246,611 parked rows) and adding
   resolutions there spends it; a probe on a bounded set measures whether D1 finds anything before it spends live
   trials. D2 and D4 wait on D1's result: D2 changes sizing, which T2 reads, and D4 is a second searched axis that
   should not be opened in the same act.

**What the simulation must show for D1 to stand** (to be pre-registered in step 4): on planted worlds where an edge
lives at a known horizon and the fine data carries bounce noise, D1 (i) picks the planted best resolution materially
more often than chance; (ii) keeps the false-pass rate at or below the nominal level on null worlds WITH the
resolution choice counted, where the uncounted form over-rejects; and (iii) loses no more than a stated share of power
against an oracle told the right resolution. If counting costs more power than it saves in false passes, or the probe
cannot tell resolutions apart on six years, D1 is withdrawn or narrowed, and the run says so.

## 4. Step 4 — pre-registration (committed before the gate script is written or run)

**Question.** Does D1, the fixed-horizon resolution probe, (i) find the input resolution that truly suits a strategy
at its own horizon, (ii) keep the false-pass rate at the nominal level when the resolution choice is counted in the
SPA pool, (iii) need that count (does the loop's uncounted form over-reject), and (iv) keep enough power against an
oracle told the right resolution?

**Gate:** `scripts/mc_horizon_resolution.py`, written after this section lands and committed alone before any scored
run. It writes its record to `artifacts/mc_horizon_resolution/run_<run-on>.json`, with a feasibility block from
`prereg_feasibility.require_inputs` computed before any replicate is scored.

**Model (one world is a parameter set; one replicate is one simulated sample).**
- Days: 1,512 (6 years of 252), the development window the first 75% of them (1,134 days) and the rest unused here.
  Each day has F = 8 sub-bars, the finest input.
- Input resolutions: 1d (1 bar a day), "4h" (2 bars a day) and "1h" (8 bars a day).
- Efficient log price: each sub-bar's return is mu_t / F + (sigma_d / sqrt(F)) * eps, eps standard normal, sigma_d
  = 0.015 a day.
- Planted edge: the daily drift is mu_t = sgn * kappa * x_t, where x_t is the efficient price's deviation from its own
  H-day mean, divided by sigma_d * sqrt(H). sgn is +1 for a momentum world and -1 for a reversion world. kappa =
  SR * sigma_d / (0.8 * sqrt(252)), so an oracle sign rule on the efficient price earns about SR a year before noise
  and cost; the TRUE ranking is measured, never taken from this calibration.
- Observed price: the efficient price plus independent noise of standard deviation s (bps) at every observation;
  each resolution reads the observed price at its bars' last sub-bar.
- The strategy (the family is the hypothesis, its sign known): at each bar close of its resolution,
  z = (observed price - mean of the observed prices over the last H days of its bars) / (sigma_d * sqrt(H)); the
  position is sgn * sign(z) where |z| > k, else flat; it is held to the next bar close and trades at the observed
  price. Grid k in {0, 0.5, 1.0}: three variants per resolution, nine in all. Cost c (bps) per unit of position
  change. Each variant's net returns are summed into one DAILY return series, the common clock.
- Selection, as D1: the candidate is the variant with the highest development Sharpe of the nine.
  - **COUNTED (D1):** SPA on development daily returns, candidate against the other eight.
  - **UNCOUNTED (today's loop):** the same candidate, against the other two variants at its own resolution only.
  - **ORACLE:** the candidate restricted to the true best resolution (below), against its other two variants.
  - A pass is p_consistent <= 0.05.
- SPA: the shipped algorithm (`adaptive_apex/research/hansen_spa.py` `spa_test`) as a numpy copy, with bootstrap
  indices drawn from the same `random.Random` sequence. Block length 5 and alpha 0.05 are KC4's. Resamples are 500,
  not KC4's 10,000 (runtime; the p-value resolution is 0.002). The copy must equal the shipped function on fixed
  probes (plant I below).
- Truth, per world, before any replicate: each resolution's best net Sharpe over k, on one fresh 40-year sample of
  the same world. The world's true best resolution is the top one where it beats the second by at least 0.05 a year;
  otherwise the world has NO CLEAR BEST and is left out of C1, counted and reported.

**Worlds:** H in {5, 21, 63} days; family in {reversion, momentum}; SR in {0, 0.5, 1.0}; s in {5, 25} bps; c in {5,
40} bps. 72 worlds: 24 null (SR 0) and 48 with an edge. 30 replicates per world.

**Deciding inputs:** null_reps, clear_edge_reps

null_reps is the replicates on null worlds (24 x 30 = 720). clear_edge_reps is the replicates on edge worlds with a
clear true best resolution, counted from the truth before scoring. Each must hold at least 100.

Input provenance (R1):
- 1,512 days: derived from data, the median intraday history of 6.2 years for equities and FX (section 1.1),
  rounded down to 6.
- F = 8 sub-bars: chosen a priori, near US equity's 7 hourly bars a session.
- sigma_d = 0.015: chosen a priori, an equity-like 24% a year.
- H in {5, 21, 63}: chosen a priori, a week, a month and a quarter (Hussain's weekly example, and the loop's
  month and quarter grids).
- SR in {0.5, 1.0}: chosen a priori, a modest and a strong edge.
- s in {5, 25} bps: chosen a priori, a liquid and an illiquid bounce.
- c in {5, 40} bps a side: chosen a priori, near the measured IBKR equity interim (5.51) and half the registered
  Kraken taker (80).
- k grid: chosen a priori.
- 75% development: the loop's holdout of 25% by count (`required_depth.HOLDOUT_FRACTION`).
- alpha 0.05 and block length 5: KC4's ruled constants (`hansen_spa.py`).
- 500 resamples: chosen a priori for runtime.
- The 40-year truth sample and its 0.05 clear-best margin: chosen a priori.
- 30 replicates: chosen a priori; a pooled null rate over 720 replicates has a standard error near 0.008 at 0.05.
- The floor of 100: chosen a priori.

**Seeds:** fixed 1211 and 7; fresh, the run day's ordinal (S8).

**Criteria, fixed now (pooled over the worlds named; materiality stated in each).**
- **C1 resolution found:** on clear edge replicates, D1's chosen resolution equals the truth in at least 1/3 + 0.15
  of them. Chance is 1/3; 0.15 is chosen a priori as the smallest gain worth a probe's cost.
- **C2 size kept:** on null replicates, COUNTED's false-pass rate is at most 0.05 + 2 SE, SE = sqrt(0.05 x 0.95 /
  n).
- **C3 count needed:** on null replicates, UNCOUNTED's false-pass rate exceeds COUNTED's by at least 0.02 absolute
  AND 25% relative (chosen a priori).
- **C4 power kept:** on edge replicates, COUNTED's pass rate is at least 0.75 of ORACLE's. A loss up to 25% relative
  is chosen a priori as the price of not knowing the resolution.

**Decision rule.**
- D1 STANDS if C1, C2 and C4 hold on every seed.
- C3 decides the SPA pool change separately. If it holds on every seed, the count is needed. If not, D1 stands
  without changing the gate's pool, and the result says so.
- Reported, not decided: C1 and the pass rates by H, family, s and c. In particular, the share of H = 5 reversion
  worlds whose truth is 1d, Hussain's weekly mean-reversion example on this model. Also the no-clear-best count.
- Every outcome is recorded whichever way it goes. A failed rule withdraws or narrows the recommendation in the
  results and is never re-scored.

**Plants (the gate's own RED and GREEN, through the same SPA copy):**
- **RED P1, uncounted selection:** per null replicate, 30 independent pure-noise daily series (sd sigma_d); the
  candidate is the best of 30 by Sharpe, tested against 2 of the others. Its false-pass rate MUST exceed
  0.05 + 2 SE.
- **GREEN P2, its twin:** the same 30 series and candidate, tested against all 29 others. Its false-pass rate MUST
  NOT exceed 0.05 + 2 SE.
- **IDENTITY I:** the numpy SPA equals the shipped `spa_test` (p_consistent, 200 resamples, the same seed) on five
  fixed probes, within 1e-12.
- **RED I-x:** the same copy with block length 1 MUST differ from the shipped function on at least one probe.
- A plant that misbehaves reads the gate RED, and no criterion is read.

## 5. Step 4 — results against pre-registration 8bccc1f2

**Simulation leg:** scripts/mc_horizon_resolution.py

Scored run 2026-12-11 (`--run-on 2026-12-11`), gate 20c9c2f4 (landed alone after the pre-registration 8bccc1f2), 72
worlds x 30 replicates, seeds 1211, 7 and fresh 739961, 500 resamples. Record:
artifacts/mc_horizon_resolution/run_2026-12-11.json. Verdict line, verbatim: "GREEN: plants behave; D1 DOES NOT STAND
under the pre-registered rule; the resolution count is NOT SHOWN NEEDED (C3)".

**Feasibility, read before scoring:** null_reps 720 on every seed; clear_edge_reps 1,260, 1,230 and 1,290; floor 100;
FEASIBLE.

**Plants (gate validity):** identity I max difference 0.0 against the shipped `spa_test`; I-x (block length 1) differs
on all five probes; P1 (best of 30 noise series, uncounted) passed 0.449, 0.453 and 0.425 against the line 0.066,
RED as required; P2 (its counted twin) 0.060, 0.065 and 0.065, at or under the line. The gate is valid.

**The criteria, scored as written (seeds 1211 / 7 / 739961):**

| Criterion | 1211 | 7 | 739961 | Rule | Held on every seed |
|---|---|---|---|---|---|
| C1 resolution found (hit rate on clear edge replicates) | 0.876 | 0.893 | 0.890 | >= 0.483 | YES |
| C2 counted false-pass rate on null replicates | 0.061 | 0.074 | 0.068 | <= 0.066 | NO |
| C3 uncounted minus counted false-pass | 0.075 - 0.061 | 0.089 - 0.074 | 0.085 - 0.068 | >= 0.02 and 25% | NO |
| C4 counted pass rate over oracle's, edge replicates | 0.146 / 0.161 | 0.138 / 0.160 | 0.133 / 0.156 | >= 0.75 | YES |

- **D1 DOES NOT STAND.** C2 fails on two of three seeds, by 0.002 and 0.008. The recommendation of step 3 is WITHDRAWN
  as stated.
- **The resolution count is NOT SHOWN NEEDED.** The uncounted form over-rejected by only 1.4 to 1.7 points more than
  the counted one, under the 2-point line.
- Even the counted form, and P2's pure-noise twin (0.060 to 0.065), sit above the nominal 0.05. The shipped SPA's
  consistent p reads slightly liberal on these daily series at block length 5 and 500 resamples. This is recorded as
  an observation about the instrument, not a finding about KC4, which runs 10,000 resamples. It is not routed or
  logged here.

**What the run shows that the rule did not decide (exploratory; each needs its own pre-registration before it is
recommended).**
- **C1's baseline was the wrong one.** The pre-registration took chance as 1/3. In this model the true best
  resolution is 1d in 36 of 42, 35 of 41 and 36 of 43 clear edge worlds, so a picker that ALWAYS answers "1d" scores
  0.857, 0.854 and 0.837. D1 beats it by 2 to 5 points only. On this model the probe mostly confirms "daily is best".
- **Why daily wins here is mostly cost.** In 22 to 24 of the 48 edge worlds every resolution loses net of cost over
  40 years (the 40 bps worlds), and the "best" is the least bad, the one that trades least. Pass rates by cost: 5 bps
  0.25 to 0.28 counted; 40 bps 0.013 to 0.014.
- **Hussain's weekly mean reversion (H = 5, reversion):** the truth is 1d in 6 of 8 edge worlds on every seed, as his
  example says. The two exceptions are the 25 bps noise, 5 bps cost worlds, where 1h wins with Sharpe about 1.8 to
  2.0. That is a MODEL ARTEFACT: the strategy trades at the noisy observed price and pays only c, so it harvests the
  planted bounce, which a real order cannot do, because it pays the spread.
- By family, counted pass rates were reversion 0.20 to 0.22 and momentum 0.065 to 0.08. The oracle's were 0.23 to
  0.24 and 0.076 to 0.09.

**Limits of this run.** Every world parameter is a priori (section 4). The bounce is tradable at the mid in this model
(above). The strategy is one z-score rule per family, not the loop's families. 500 resamples, not KC4's 10,000. The
truth is the best over k on one 40-year sample per world.

**Agreement:** the three legs agree that the loop cannot answer Hussain's question today, and disagree on what to
build.
- Our stores (step 1) show the sweep varies horizon and resolution together.
- The literature (step 2) has no published test of a fixed horizon at different resolutions, and it puts finer data's
  cost in turnover and bounce.
- The simulation shows a fixed-horizon probe finds the best resolution, but in a cost-dominated world that is almost
  always daily. A daily-only rule does nearly as well. And counting the resolution at SPA was not shown to matter at
  this scale.

The recommendation is therefore NARROWED:
- No change to the significance gate is recommended.
- D1 as a probe adds little over "trade the strategy's own horizon on daily bars, net of cost" in this model.
- The one result that would change that, a resolution choice where the bounce is NOT tradable, needs the model
  corrected (spread paid on every trade) in a next pre-registration. That pre-registration is not made here.
