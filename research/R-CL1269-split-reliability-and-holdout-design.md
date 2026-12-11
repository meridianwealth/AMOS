# R-CL1269 — is the current holdout split reliable, and is ARCH-06 §46.9's most-recent 25% the best design? (four steps)

F62-BOUNDARY-OWNER-CALLERS / CL-1269, session A3, worktree wt-A3, 2026-12-11. Owed by ledger addendum 1717
(R-CL96-1 RULED in part by Hussain: *"fixed cut off works but before we implement that we need to first
research and find out whether the current split is reliable"*; and *"for the held back 25% let's aso check
if whether or not 25% of most recent is better or are the better alternatives, like same period last year
but 3-4 weeks ahead? this is just an example you come back to me with a well thoughtout andresearched
answer"*). Handed by amos-assistant, 2026-12-11: research only, no change to the loops, one recommendation
per question. A3's R-CL1065-d (keep §46.9's cut, `research/R-CL1065-holdout-wear-four-steps.md` §7.1) folds
into question 2. Builds on A7's `research/R-CL96-1-revisit-boundary-four-steps.md` (O3', its gate and its
nine seeds), which is cited here and not re-run.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4**

## Route (R4, the claim with its FILE and QUOTE)

The claim under test is the record's own: `adaptive_apex/research/holdout_reservation.py` docstring,
*"Order and boundary: a later reader can check that the slice it was handed ends where the reservation says
and that the reservation predates the first trial on that instrument."* The reservation stores the boundary
as `boundary_index` AND `boundary_date` (date only) with `total_bars` and `series_end`. Question 1 asks
whether that index still names the same bar of today's series.

1. Our own cached data: answered here (section 1.1, a replay of all 1,294 reservations against today's
   cache and its vintage ledgers).
2. The failing thing's own docstring: `holdout.py` `boundary_for_dated`, *"The arithmetic is the loops' own,
   `int(total * (1 - fraction))`"*: an INDEX rule over a sequence whose length the vendor can change.
3. Provenance and scope: R-L02-1 (ledger 1f14895b) rules the reservation *"written once, never
   re-written"*, recording only. Its scope is order, not bar identity: nothing on record rules what a
   reservation means once the vendor inserts or removes bars before its boundary.
5. The store of what happened: `data/cache/vintages/*.jsonl` (F29) records every publish since
   2026-10-16/17 with the years each restating publish changed.

## Differential (drill step 4)

- **G-a, the index drifts:** a vendor publish that adds or removes bars BEFORE the boundary moves the bar
  the index names. Separated by: today's `dated[boundary_index]` date against `boundary_date` (BAR), and the
  vintage ledger's bar count across the reservation.
- **G-b, the values drift:** the bars are where they were, but their values were restated after the
  reservation (CL-1200's settle lag at the tail; CL-1266's back-adjustments). Separated by: BAR and END hold,
  and the ledger shows a CORRECTED / BACK_ADJUSTED publish after `reserved_on`.
- **G-c, the record is ambiguous:** `boundary_date` is date-only, so on a 15m to 8h series a date check
  cannot tell the bars of one day apart. Separated by: SPAN (bars sharing the boundary date today).
- **G-d, the design is wrong, not the record:** the single most-recent 25% block is a poor holdout for
  these series (power, regime coverage, staleness). Separated by: question 2's measurements, never by the
  replay.

## Gap (R3)

What is missing: a way for a revisit to KNOW its reserved boundary is still the bar it was, and evidence on
whether the reserved design is the right one. What the system does today in its absence: every visit cuts
at 75% of today's series (O1, the PROVISIONAL in force), so neither question is ever asked by the code.

## Classification (drill step 6)

Research only. Question 1's recommendation refines the O3' build that addendum 1717 already chose. Question
2 touches §46.9: any change is a §51 amendment, his to ratify, never taken in this act (R3). No code in a
decision path changes here.

## Pre-mortem — "this answer was taken and failed within a month: why?"

- The replay checked dates and lengths but not the bytes, and a restatement inside the holdout moved its
  values (G-b) unseen. Guard: the vintage-ledger leg.
- The simulation's null was not null on our series (drift, or a common factor between donor and target),
  so every design's false-pass rate read high or low together. Guard: donor offset, demeaning, and plants
  that must read RED.
- An alternative design looked better only on the one scenario that favoured it (an edge that dies favours a
  recent block; a new edge favours walk-forward). Guard: four scenarios, all reported, criteria on each.

## 1. Step 1 — each option broken alone, on our stores

### 1.1 Question 1, measured: does each reservation still name the bar it reserved? (derived from data)

`py -3.14 research/R-CL1269-gate/measure_split_reliability.py <live root> <out>`, run 2026-12-11 on the
live tree, read-only. Output `research/R-CL1269-gate/split_reliability.out.jsonl`, one row per reservation.
It rebuilds TODAY's `dated` exactly as `prepare_instrument` and `run_cell_pipeline` do: the cache CSV, the
clock cut to 4h/8h, `trusted_reading`, TRUNCATE, WARMUP 252, and `d in filtered_labels(...)`. Before the
run, the labeller's coverage was checked to be one contiguous tail (BTC-USD daily and CADEUR 1h, first
labelled bar 272). Reservations were written 2026-10-08 to 2026-12-11 07:30.

| Reading | Count |
|---|---|
| reservations | 1,294 |
| no cache file under the key's spelling | 12, five legacy bare keys (AMD, BTC, EURUSD, SPY, XAUUSD at 1d), written before the suffixed spelling; EURUSD and SPY carry 4 rows each and XAUUSD 2, keyed by `series_end` |
| readable | 1,282 (548 daily, 734 intraday); every one `trusted_state` OK |
| **daily, bar-exact** (`dated[boundary_index]` is `boundary_date` AND the bars dated up to `series_end` number `total_bars`) | **541 of 548** |
| **daily, moved** | **7 of 548**, listed below |
| intraday, confirmed by date (BAR and END) | 734 of 734 |
| intraday, bars sharing the boundary date (the date check's blind span) | median 3 (8h) up to 96 (15m) |
| intraday, today's bars up to `series_end` minus `total_bars` | 0 to below one day's bars on every row (the reserving run's last day was partial) |
| repeated stamps (CL-1393) in development / holdout | 23 / 1 reservation, all FX intraday, 2 to 16 rows each |
| provisional tail (holdout bars dated within 2 days of `series_end`) | median 0.28%, max 1.3% of the holdout |

**The seven daily reservations whose index no longer names its bar**, each traced to a publish in its
vintage ledger after `reserved_on`:

| Key | Today vs the record | Cause in the ledger |
|---|---|---|
| AUDNZD, NOKSEK, EURNOK .FOREX 1d | 429 / 429 / 554 MORE bars before the boundary date | a BACK_ADJUSTED publish on 2026-12-08 added 621 bars to AUDNZD (9,709 to 10,330), 429 of them Sunday bars before 2018 |
| XAUUSD.FOREX 1d | 51 FEWER before, 434 fewer to `series_end` | the same 2026-12-08 restatement, in the other direction |
| USDEUR.FOREX 1d | boundary bar unmoved, 77 fewer bars inside the holdout | CORRECTED publishes |
| TSCO.US 1d | 1 fewer | RESPANNED (the first bar moved) |
| BHP.AU 1d | 856 fewer | RESPANNED, the head trimmed |

In all seven the boundary DATE is still a bar of today's series.

**Restated after the reservation (the vintage ledgers, F29; every one of the 1,282 has a ledger from
2026-10-16/17).** A ledger names the YEARS a publish changed, not the bars, so these are year-level:
- a development year restated: 52 reservations, 45 of them still bar-exact. These are mostly US daily
  back-adjustments, which rescale history for a dividend or split;
- a holdout year BEFORE the final year restated: 48 (BACK_ADJUSTED 47, CORRECTED 3, RESPANNED 2). US daily
  is 24 of them;
- the final year restated: nearly every daily key, on most days. This is CL-1200's settle lag on the newest
  bars, measured there at crypto median 141 bp on 126 of 270 bars seen twice; fx 19.8 bp; US 14.4 bp.

**What the settle lag can do to a holdout verdict (derived, not simulated).** One revised bar of size δ
moves a holdout t-statistic by about δ / (σ·√H). For daily crypto (σ about 350 bp, H about 1,000 bars,
δ = 141 bp) that is 0.013 a bar. The provisional tail is at most 1.3% of a holdout, so the effect is
hundredths of a t-unit: real, but small beside the 1.645 bar. By R4 (c), the median is not a bound: the
crypto maximum is 2,682 bp, which on one bar is 0.24 of a t-unit.

### 1.2 Question 1, the options for USING a reservation on a revisit, each broken alone

- **Q1-a, index only** (A7's plant P2). **Breaks** on 7 of 548 daily keys: development would run 429 to
  554 bars INTO the reserved holdout (the three FX), or stop up to 856 bars short of it (BHP). It cannot
  see a CL-1393 de-duplication, which would move 23 intraday reservations by 2 to 16 bars.
- **Q1-b, index confirmed by date and end (O3' as A7 refined it).** **Holds** on 1,275 of 1,282: no wrong
  bar is ever used. **Breaks** on the 7: the confirmation fails, the visit falls back to the ROLLING cut
  (UNLOCATED), and that cut trains on reserved bars, the hazard O3' exists to remove. Intraday it confirms
  only to the day: the record is date-only, so a shift of fewer bars than one day's count would pass
  unseen.
- **Q1-c, locate the boundary by its DATE**, conservatively at the FIRST bar of `boundary_date` in today's
  series. **Holds** on all 1,282, the 7 included: development is every bar dated before the reserved date,
  whatever the vendor inserted or removed. Intraday it moves the boundary EARLIER by less than one day's
  bars, so the holdout can only grow. **Breaks** on nothing the replay saw. It does not see restated
  VALUES (48 holdout and 52 development reservations, year-level), and neither does any index rule.
- **Q1-d, pin the bytes** (judge the reserved vintage). **Breaks:** kept year blocks exist only from
  2026-12-03T22:16Z, so a reservation from October or November cannot be restored. A pinned vintage would
  also freeze a provisional tail that the vendor later corrected (CL-1200).

### 1.3 Question 2, measured: each candidate design laid over our series (derived from data)

`py -3.14 research/R-CL1269-gate/measure_design_structure.py <live root> <out>`, run 2026-12-11, read-only.
Output `research/R-CL1269-gate/design_structure.out.jsonl`: 1,282 (instrument, bar size) series, today's
`dated` as in 1.1. MinTRL is Bailey & López de Prado eq. 13 at an annual Sharpe of 1.0, the estate's own
target (`holdout_discipline.mintrl_at_target`, R-CL774-1 (d)), on each series' own skew and raw kurtosis.

The designs:
- **D1:** last 25% (§46.9).
- **D2:** a 25% block ending one year before the series end plus four weeks (Hussain's example, at
  §46.9's size).
- **D2s:** the literal seasonal window, 13 weeks from series end − 365 d + 21 d.
- **D3:** five disjoint 5% blocks.
- **D4:** purged 5-fold CV.
- **D5:** walk-forward over D1's bars in five steps.

Each cell below is the median (p10 to p90):

| | daily (548; median 23.5 y) | 8h (277; 5.8 y) | 4h (233; 5.6 y) | 1h (110; 6.0 y) | 15m (114; 6.2 y) |
|---|---|---|---|---|---|
| MinTRL, bars | 726 | 2,122 | 4,521 | 16,463 | 93,624 |
| **D1 holdout / MinTRL** | 2.1 (0.50 to 3.29); 66% ≥ 1 | 0.52 (0.43 to 0.64); **0% ≥ 1** | 0.53; **0%** | 0.56; **0%** | 0.57; **0%** |
| D2 holdout / MinTRL | as D1 | as D1 | as D1 | as D1 | as D1 |
| **D2s holdout / MinTRL** | **0.09**; 0% | 0.09; 0% | 0.09; 0% | 0.09; 0% | 0.09; 0% |
| D3 holdout / MinTRL | as D1 | as D1 | as D1 | as D1 | as D1 |
| D4 out-of-fold / MinTRL | 8.4; 99.5% | 2.1; 96% | 2.1; 93% | 2.2; 94% | 2.3; 97% |
| development AFTER the holdout starts: D1, D5 / D2 / D2s / D3 / D4 | 0 / 6% / 3.5% / 90% / 50% | 0 / 21% / 13% / 90% / 50% | 0 / 22% / 13% / 90% / 50% | 0 / 21% / 12% / 90% / 50% | 0 / 20% / 12% / 90% / 50% |
| regime mix, TV distance to the whole series: D1 / D2 / D2s / D3 | .063 / .060 / **.199** / .058 | .075 / .055 / .155 / .062 | .057 / .039 / .189 / .051 | .021 / .019 / .124 / .024 | .008 / .008 / .022 / .007 |
| a regime label absent from the holdout: D1 / D2s | 1.3% / **41%** | 1.4% / 17% | 0.4% / 11% | 0% / 1% | 0% / 0% |
| median holdout age at the series end, days: D1 / D2 / D3 | 1,030 / 1,386 / 4,247 | 264 / 601 / 1,059 | 255 / 602 / 1,030 | 268 / 614 / 1,116 | 275 / 617 / 1,120 |

### 1.4 Question 2, each design broken alone

- **D1, most-recent 25% (as built).** **Holds:** no development bar lies after the holdout, and it holds the
  newest bars. Its regime mix sits as close to the whole series as any other 25% block (TV 0.06 daily).
  **Breaks on power, not on placement:** on EVERY intraday series the block is 0.41 to 0.69 of MinTRL, so an
  annual-Sharpe-1.0 edge cannot be confirmed at 95% on it. On daily, a third of series (the short ones)
  fall under MinTRL too.
- **D2, the 25% block a year back, shifted four weeks.** **Breaks:** it has the same length, so it gives no
  power. Six to 22% of development is then dated AFTER the holdout starts, which is look-ahead. Its regime
  mix is no better than D1's (0.06 against 0.063). And the newest 11 months become TRAINING bars, so the
  verdict is on older data (age 1,386 against 1,030 days daily; 601 against 264 on 8h).
- **D2s, the literal seasonal window (13 weeks, a year back, 3 to 4 weeks ahead).** **Breaks** outright: it
  is 0.09 of MinTRL on every bar size, so it can confirm almost nothing. Its regime mix is the furthest from
  the series (TV 0.199 daily, and a regime absent in 41% of daily series). No source measures this design
  (section 2).
- **D3, five disjoint 5% blocks.** **Breaks:** it gives no power over D1 (the same total), puts 90% of
  development after the first block, and needs an embargo at ten block edges. Its regime mix is about D1's.
- **D4, purged and embargoed 5-fold CV.** **Holds on power:** every bar is out-of-fold once, 2 to 8.4 times
  MinTRL, which a single block reaches on no intraday series. **Breaks:**
  - half of each fold's training lies after its test fold, which a purge and embargo bound but do not
    remove;
  - it re-fits five times;
  - every bar becomes a READ holdout bar, so no fresh bar is left for a later look.
  Whether its out-of-fold false-pass rate stays at 5% on our series, and whether that power is real or
  optimistic on non-stationary data, cannot be read off a store. That is step 4's simulation.
- **D5, walk-forward over D1's bars in five steps.** It has D1's structure exactly and refits at each step.
  Whether the refit buys power or only adds trials is also step 4's.

**What step 2 must answer:** whether the literature measures any of these against a single most-recent
block (false-pass rate, power, non-stationarity); whether ANY source measures a seasonal or
same-period-last-year holdout; and what it says about bars a vendor rewrites after they were first read.

## 2. Step 2 — every source, graded, at the breaks of step 1

Two research-leg agents ran on 2026-12-11. Their condensed record, with every URL, depth and search string,
is `research/R-CL1269-gate/sources_legs_2026-12-11.md`. The tool limit is stated once: every journal PDF
came back undecoded or 403, full text was reached only through ar5iv HTML and vendor pages, and quotes are
truncated near 125 characters. Rows marked "read 2026-12-10 by A7" are A7's full-text readings in
`research/R-CL96-1-revisit-boundary-four-steps.md` section 2, cited and not re-fetched.

### Question 2 — holdout design

| Grade | Source | Depth | Verbatim | Scope | Bearing |
|---|---|---|---|---|---|
| A (peer review; replication not established) | Cerqueira, Torgo & Mozetič 2020, *Machine Learning* 109:1997-2028, https://ar5iv.labs.arxiv.org/html/1905.11744 | PRIMARY, partial (about 60k characters, plus the tables) | "when non-stationarities are present, they systematically provide worse estimations than the out-of-sample approaches." / "In particular, out-of-sample applied in multiple testing periods (Rep-Holdout) is recommended." / "By using a single origin, one is prone to particular issues related to that origin." | 62 real series (31 non-stationary), forecast RMSE, no false-pass rate | **For D1 against D4 on non-stationary data:** CV estimates were optimistic and ranked among the worst; the last-block holdout and Rep-Holdout were best. Rep-Holdout (10 random origins) is the nearest measured relative of D3 and D5. On stationary synthetic series CV won. |
| A (read 2026-12-10 by A7, full text) | Hansen & Timmermann 2012, CREATES RP 2012-43, https://repec.econ.au.dk/repec/creates/rp/12/rp12_43.pdf | full | "Spurious rejections are most likely to occur with a short evaluation sample, while conversely the power of forecast evaluation tests is strongest with long out-of-sample periods." / tests "are only valid provided that ρ is predetermined and not selected after observing the data" | linear predictive regressions | **Fix the split ex ante** (D1 and O3' both do). **Power grows with the evaluation length**, which is step 1's MinTRL break. Against D2s's 13 weeks. |
| A (read 2026-12-10 by A7, full text; Research Affiliates sells investment management) | Arnott, Harvey & Markowitz 2019, *J. Financial Data Science* 1(1):64-74, https://people.duke.edu/~charvey/Research/Published_Papers/P138_A_backtesting_protocol.pdf | full | "The training sample needs to be justified in advance. The sample should never change after the research begins." | prescriptions | **For a fixed boundary** (Q1) and against any design that re-draws its split. |
| A (read 2026-12-10 by A7, the authors' Feb 2015 full text) | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", *J. Computational Finance* 20(4), https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf | full | "If the OOS is taken from the end of a time series, we are losing the most recent observations, which often are the most representative going forward." / "The hold-out method does not take into account the number of trials attempted before selecting a particular strategy configuration" | selection over N configurations; CSCV | **Argues the other way, against D1:** an end block spends the most representative bars on judging. Its remedy, CSCV, scores the selection PROCESS. It supports D4's family, not D2 or D3. |
| A (read 2026-12-10 by A7, partial) | Dwork et al. 2015, arXiv 1506.02629, https://arxiv.org/abs/1506.02629 | partial (100k of 159k characters) | "Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself." | i.i.d., fixed holdout | D4 makes every bar a read holdout bar. Reuse is harmless only while nothing chosen depends on earlier answers. |
| C (preprint) | Cerqueira, Torgo & Soares, arXiv 2104.00584, https://ar5iv.labs.arxiv.org/html/2104.00584 | PRIMARY, about full | "the accuracy of the estimators for selecting the best solution is low" / "breaking the temporal order of observations during model selection is, in general, not problematic" | choosing 1 forecaster of 50 on 3,111 daily series | **Argues the other way, against D1:** for SELECTION, a single holdout lost 0.58% against 0.28% for blocked CV. That is selection loss, not false-pass rate. |
| C (one test window) | Gort et al., arXiv 2209.05559, https://ar5iv.labs.arxiv.org/html/2209.05559 | full | "the least overfitting agent PPO (with combinatorial CV method) outperforms the conventional agents" | 10 crypto assets, 5m bars, one window in which every agent lost money | CPCV against walk-forward, with no power to generalise; never leaned on. |
| ~~E~~ NOT USED as a source (our own experiment, no external locator; it is step 4) | our own: false-pass rate, power, staleness and regime coverage of D1 to D5 on OUR series | — | — | — | No source measures a trading-strategy holdout's false-pass rate by design on non-stationary price series. **Step 4's simulation.** |

**The seasonal holdout (D2 and D2s): no source.** Three searches (in the sources file) found only a grade-C
tutorial that uses "same season last year" as a forecasting BASELINE, not as a holdout. No source measures
a holdout fraction or a shift length either. R4 (b): silence is not an explanation, so D2 stands or falls
on step 1 and step 4 alone.

### Question 1 — bars rewritten after they were reserved or read

| Grade | Source | Depth | Verbatim | Bearing |
|---|---|---|---|---|
| B (Kraken sells trading) | Kraken REST "Get OHLC Data", https://docs.kraken.com/api/docs/rest-api/get-ohlc-data/ | PRIMARY, the section | "The last entry in the OHLC array is for the current, not-yet-committed timeframe" / `last`: "Start time of the last committed entry (the entry before the current one)." | The vendor's own commit marker is a TIMESTAMP, not a count: a boundary is named by its time. |
| B (Yahoo sells data and advertising) | Yahoo Help SLN28256, https://help.yahoo.com/kb/SLN28256.html | full | "Adjusted close prices are calculated for dates prior to the split and prior to the dividend ex-date." | Every corporate action rewrites all earlier history, so step 1's 47 holdout-year BACK_ADJUSTED restatements are the vendor's method, not an error. |
| B (Databento sells data) | Databento dataset docs, https://databento.com/docs/datasets.md | partial (100k of about 214k characters) | "The final message is always the most accurate and the one you should use, when available." | Judge on final values: the case against Q1-d's pinned vintage. |
| C (n = 1) | Alpaca forum, https://forum.alpaca.markets/t/edsa-daily-low-value-changed-after-the-day-ended/16170 | full thread | "The reason for this was one trade that was canceled." | Mechanism only. |

**NOT USED, abstract only (nothing above rests on them):**
- Bailey et al. 2017 (the journal abstract; A7's full-text reading is used above): "such as hold-out, tend
  to be unreliable and inaccurate in the context of investment backtests."
- Inoue & Kilian 2005, *Econometric Reviews* 23(4).
- Gençay 2026, arXiv 2608.27734: PBO and DSR do not see look-ahead.
- Stark & Croushore 2002, *J. Macroeconomics* 24(4): "can be deceptively lower when using latest-available
  data rather than real-time data".
- Ljungqvist, Malloy & Marston 2009, *J. Finance* 64(4): "we find that between 6,580 (1.6%) and 97,582
  (21.7%) of matched observations are different from one download to the next."
- Alexander & Dakos 2020, *Quantitative Finance* 20(2).

**NOT USED, not read:** Bergmeir, Hyndman & Koo 2018; Arian et al. 2024 (snippets only); Bailey & López de
Prado 2012 (the MinTRL formula is used through the estate's own `mintrl_at_target`, which cites its eq. 13);
Tashman 2000; Racine 2000; Bergmeir & Benítez 2012; AFML 2018; Croushore & Stark 2001 and 2003; Croushore
2008 and 2011; Sullivan, Timmermann & White 1999; Schwenkler et al.; Bitwise 2019 (secondary, C).

**Arguing the other way, found:**
- On question 2: Bailey et al. (A, against the end block) and Cerqueira, Torgo & Soares (C, against a
  single holdout for selection).
- On question 1: no primary source argues that revisions do not matter.

### 2.1 What the sources change against step 1

- **Q1: name the boundary by its TIME.** The vendors' own markers are timestamps (Kraken's `last`). The
  replay shows an index drifting under restatement while the date holds on all 1,282 reservations. That
  supports Q1-c (locate by date) over Q1-b's index-with-fallback.
- **Q1: values restate, and the final value is the one to judge on** (Databento, B). Q1-d's pinned vintage
  is the wrong fix. Restated values are a separate matter (CL-1266), which no boundary rule touches.
- **Q2: the literature divides on design but not on length.**
  - Cerqueira 2020 (A) favours an out-of-sample end block over CV on non-stationary series, and finds CV
    optimistic.
  - Bailey et al. (A) and Cerqueira, Torgo & Soares (C) favour combinatorial or blocked CV for selection.
  - Hansen & Timmermann (A) tie power to evaluation length. That is step 1's binding break: on intraday
    series a 25% block cannot reach MinTRL, wherever it sits.
- **Q2: the seasonal holdout has no measured support**, and step 1 breaks its literal form on power (0.09
  of MinTRL) and on regime coverage. D2 at §46.9's size gains nothing measurable over D1 and adds
  look-ahead.

## 3. Step 3 — the options refined, and one recommendation per question

### Question 1 — is the current split reliable?

**The answer, from step 1:**
- **By bar,** the reserved boundary still names its bar on 1,275 of 1,282 readable reservations (541 of 548
  daily exactly; 734 intraday to the day).
- **The 7 that moved** were moved by the vendor (FX Sunday bars inserted or removed on 2026-12-08, and two
  RESPANNED heads), never by our code.
- **By date,** it holds on all 1,282.
- **What does NOT hold is the bytes.**
  - 48 reservations had a holdout year restated after reservation, 47 of them back-adjustments, which is
    the vendor's method (Yahoo, B).
  - 52 had a development year restated.
  - Nearly every daily holdout has its newest bars settled after first use, a t-effect of hundredths
    (section 1.1).
- **12 rows are legacy bare keys** with no cache file under their spelling, and they name no live series.

**Refined:**
- **Q1-a (index only)**: dropped (step 1: 7 wrong bars, blind to a de-dup).
- **Q1-d (pinned bytes)**: dropped (step 1: unrestorable before 2026-12-03; Databento, B: judge final
  values).
- **Q1-b (O3', index confirmed)**: kept as the comparator. It is safe where it confirms, and on a vendor
  restatement it falls back to the rolling cut.
- **Q1-c' (locate by DATE, the refinement)**:
  - The revisit's development is every bar dated before the reserved `boundary_date`. The holdout is every
    bar from the first bar of that date.
  - The located index and its difference from `boundary_index` are written on the verdict, so a
    restatement is visible and never silent.
  - Where the date is absent from today's series (no case on the store today), the visit records
    UNLOCATED and keeps O1's record-only rule (R-L02-1).
  - Intraday, it can only move the boundary EARLIER, by under one day's bars.
  - It needs no new number. It reads `boundary_date`, which every reservation already carries, and it
    re-writes no reservation, so R-L02-1's "never re-written" holds.

**Recommendation Q1: the split is reliable as a DATE and not as an index. Build O3' (ruled in addendum 1717)
with Q1-c', the date locator, in place of the index confirmation.** It cures the 7 restated series that
O3' would otherwise send back to the rolling cut. It loses nothing O3' keeps, because A7's head-trim plant
P2 is also a date shift. Restated VALUES are CL-1266's (F43) and are not changed by any boundary rule. The
12 legacy keys are reported, not acted on.

### Question 2 — is §46.9's single most-recent 25% the best design?

**Refined from steps 1 and 2:**
- **D2s (the literal seasonal window)**: dropped. It is 0.09 of MinTRL on every bar size, its regime mix is
  the furthest from the series, and no source supports it.
- **D2 (the shifted 25% block)**: kept in step 4 only because Hussain asked for it by name. Step 1 found no
  structural gain, 6 to 22% look-ahead, and older evidence.
- **D3 (five 5% blocks)**: kept in step 4 as the multiple-block representative (Cerqueira 2020's
  Rep-Holdout is its nearest measured relative).
- **D4 (purged and embargoed 5-fold CV, 1% embargo)**: kept. It is the only design with power past MinTRL
  on intraday series, and Bailey et al. (A) argue for its family. Cerqueira 2020 (A) measured CV as
  optimistic on non-stationary data, which is exactly what step 4 must test.
- **D5 (walk-forward on D1's bars)**: kept as the refit comparator.
- **D1m (the refinement step 1 points to)**:
  - The most-recent CONTIGUOUS block, sized to max(25%, MinTRL at annual Sharpe 1.0), capped at 50% of the
    span. The cap is chosen a priori, so development is never less than half.
  - It keeps D1's recency and zero look-ahead, and attacks the binding break, which is length and not
    placement.
  - §46.9 reads *"contiguous most-recent holdout of at least 25% of span"* (the reservation's own `basis`),
    so a longer most-recent block is inside §46.9's letter. It is still a change to what the loop does,
    and therefore his.

**Recommendation Q2, stated before any gate: keep §46.9's design, a single contiguous MOST-RECENT block;
reject the seasonal and shifted holdouts (D2s, D2) and the multiple blocks (D3).** The open question is
SIZE, not placement. Step 4 decides between:
- D1 as built (25%);
- D1m (most-recent, sized to MinTRL up to 50%);
- D4 (purged CV).

The rule is fixed in section 4. If neither D1m nor D4 beats D1 on every seed, §46.9 stands unchanged.
This also answers A3's R-CL1065-d (*"keep §46.9's cut unchanged?"*), folded in here by addendum 1717.

**Break-test before adopting (addendum 411's seven items), on the recommendation:**
- **Reused holdout:** D4 reads every bar. Step 4 counts its five fits as five trials, and section 4
  reports it.
- **Hindsight labels:** none. The regime labels are `filtered_labels` (causal).
- **Small N per cell:** step 4 pools hundreds of series per bar size. The criteria are on pooled rates
  with stated standard errors.
- **Uncounted trials:** the grid is fixed at 8 for every design. D4's and D5's refits are reported.
- **Cost differences:** every design trades the same positions at the same cost, so cost cannot separate
  them. Compute (fits per cell) and evidence spent (bars read) are reported.
- **A settled ruling it re-opens:** O3' is ruled (1717) and Q1-c' only changes its locator. R-L02-1's
  "never re-written" holds. §46.9's design is untouched unless step 4 says otherwise, and then it goes to
  Hussain as §51 (D4) or as a reading of "at least 25%" (D1m).
- **An existing module it duplicates:** `holdout.py` `boundary_for_dated` and `holdout_reservation.lookup`
  are the owners. Q1-c' is a locator beside `check`, not a second boundary owner (CL-95's "one owner").
  `holdout_discipline.mintrl_at_target` is reused, not copied.

## 4. Pre-registration (fixed before the gate is written; the gate is `scripts/mc_cl1269_holdout_design.py`)

The gate is committed alone after this section and is not edited before the results.

**World: our own series.**
- Every reservation key at 1d or 4h with a cache file, read read-only from the live cache. 4h is cut from
  1h by `clock_bars.cut_for`.
- The first 272 bars are dropped (the labeller's start, measured in 1.1).
- A series enters if at least 2,000 bars remain. That floor is chosen a priori: room for D1m's 50% and for
  a MinTRL-sized block.
- Returns are close-to-close log returns, DEMEANED per series, so no drift can pass for edge.

**Positions (non-adaptive, a priori):**
- A grid of M = 8 momentum rules, lookbacks 5, 10, 20, 40, 60, 120, 180 and 250 bars. Rule L's position at
  t is the sign of the sum of the DONOR series' previous L returns (a zero sum reads +1).
- The donor is another series of the same bar size, drawn by the seed, aligned with a circular offset drawn
  uniform in 25% to 75% of its length. This gives real persistence and turnover, and no causal link to the
  target.
- Strategy return: position × target return.
- No trading cost. Every design trades the same positions, so a cost cannot separate them (item 5 of the
  break-test).

**Scenarios, per cell:**
- **NULL:** the demeaned real returns.
- **E1 (persistent edge):** add a·σ·pos_k(t) at every bar.
- **E2 (dead edge):** the same, only on bars before 60% of the span.
- **E3 (new edge):** the same, only from 60% on.

Here k is a grid member drawn by the seed and σ is the series' own standard deviation. a = 1/√(bars per
year) is the per-bar Sharpe of an annual 1.0, the estate's own target (R-CL774-1 (d)). Bars per year are
365 for .CC daily, 252 for other daily, and the series' own count over its span for 4h.

**One judgement:**
- The candidate is the grid member with the highest mean strategy return on the design's development bars.
- It PASSES if its holdout returns' one-sided t-statistic is at least 1.645, a stand-in for the judge, as in
  A7's gate.

**Designs (N = the series' bars; embargo E = ⌈0.01·N⌉ bars each side of every held-out block):**
- **D1:** holdout [⌊0.75N⌋, N).
- **D1m:** a most-recent holdout of h = min(max(⌈0.25N⌉, ⌈MinTRL⌉), ⌊0.5N⌋) bars. MinTRL is
  `holdout_discipline.mintrl_at_target(bars per year, skew, raw kurtosis)` on the series' own returns.
- **D2:** a ⌊0.25N⌋ block ending at the first bar dated after (last date − 365 days + 28 days).
  Development is every other bar except the embargo. The cell is skipped and counted where the block would
  start before bar 0.
- **D3:** five blocks of ⌊0.05N⌋ centred at 10, 30, 50, 70 and 90%. Development is the rest minus the
  embargoes. The test is on the pooled blocks.
- **D4:** five contiguous folds. Each fold's candidate is selected on the other folds minus the embargoes.
  The out-of-fold candidate returns are pooled and tested once.
- **D5:** the last 25% in five equal steps. Each step's candidate is selected on every bar before the step.
  The steps are pooled and tested once.

**Measured per bar size and design:** FP = NULL pass rate; POW = E1; STALE = E2 (a pass on a strategy whose
edge died); NEW = E3; fits per cell (compute) and bars read as holdout (evidence spent). Regime coverage and
look-ahead were measured in 1.3 and are not re-measured here.

**Criteria (every deciding one on every seed):**
- **C0 (deciding, the gate's own validity):** D1 FP ≤ 0.075 at each bar size. The nominal is 0.05; 0.075 is
  a priori, about 3.5 standard errors at the cell counts below.
- **CQ1 (deciding, question 1):** a deterministic replay. On every daily series in the world, 400 bars are
  inserted at 50% of its span, each dated with a copy of the bar before (the Sunday-insertion shape of
  1.1). A reservation is taken before the insertion. The INDEX locator must then put bars dated on or
  after the reserved date into development on every series (the hazard reproduced). The DATE locator
  (Q1-c') must put none there, on every series.
- **The decision rule (fixed now; it decides the recommendation, not the exit code):** at a bar size, X in
  {D1m, D4} BEATS D1 iff, on every seed:
  - FP_X ≤ FP_D1 + 0.02;
  - POW_X ≥ POW_D1 + 0.05;
  - STALE_X ≤ STALE_D1 + 0.05.

  The tolerances are a priori:
  - 0.02 is about 3 standard errors on a false-pass rate;
  - 0.05 is a power gain worth a §46.9 question;
  - 0.05 bounds a dead-edge pass.

  Where neither beats D1, §46.9's 25% stands at that bar size. Where one does, it is recommended. Where
  both do, the one with the higher mean POW across seeds is recommended. D2, D3 and D5 are scored by the
  same rule and reported, not deciding (step 3 dropped them or kept them as comparators).
- GREEN (exit 0) = C0 and CQ1 on every seed. Any deciding criterion failing is RED (exit 1).

**Plants (each must turn the gate RED):**
- **P1 (look-ahead):** rule L's position uses the TARGET's own returns at t-L+1..t, including bar t. It
  must break C0.
- **P2 (split mining):** D1's boundary is chosen after the fact, among fractions 0.55 to 0.95 in steps of
  0.05, as the one with the highest holdout t (Hansen & Timmermann's mechanism). It must break C0.
- **P3:** the date locator replaced by the index locator in CQ1's check. It must break CQ1.

**Deciding inputs:** null_cells_1d, null_cells_4h, edge_cells_1d, edge_cells_4h

Each is counted from the world (eligible series × 2 donor repetitions) before any cell is scored, and is
handed to `prereg_feasibility.require_inputs` with its floor.

**Seeds:** fixed 1269 and 20261211, and fresh the ordinal of `--run-on`, refused if it equals a fixed seed.
The plants run on 1269. The records go to `artifacts/mc_cl1269_holdout_design_2026-12-11/`.

## 5. Pre-registration 2 — CQ1 corrected before any gate exists (everything else in section 4 kept)

**Why.** Section 4's CQ1 inserts 400 bars before the boundary, then requires the INDEX locator to put
reserved-dated bars into development. Under an insertion it cannot: the index then points 400 bars EARLIER,
so the index locator's HOLDOUT takes in development bars and its development stops short. That half of CQ1
could never be met. It was found by reasoning while the gate was being designed, before any gate code ran
or was committed, and before any result was seen. Step 1 measured both directions (AUDNZD, NOKSEK and
EURNOK gained bars; XAUUSD, TSCO and BHP lost them), so both are planted.

**CQ1, replacing section 4's (deciding).** On every daily series in the world, a reservation is taken at
`boundary_for_dated`'s index b and its date, then two perturbations are made before the boundary:
- **INSERT:** 400 bars inserted at 50% of the span, each dated with a copy of the bar before it;
- **REMOVE:** the 400 bars before 50% of the span deleted.

On every series, under each perturbation:
- the DATE locator (Q1-c') must put no bar dated on or after the reserved date into development, and no
  bar dated before it into the holdout;
- the INDEX locator must misplace bars on every series: under REMOVE, development holds bars dated on or
  after the reserved date (the leak); under INSERT, the holdout holds bars dated before it. This is the
  hazard reproduced.

**P3, replacing section 4's:** the date locator replaced by the index locator. It must break CQ1.

Worlds, designs, C0, the decision rule, P1, P2 and the seeds are section 4's, unchanged.

**Deciding inputs:** null_cells_1d, null_cells_4h, edge_cells_1d, edge_cells_4h

As section 4: each is counted from the world before any cell is scored.

The gate is `scripts/mc_cl1269_holdout_design.py`, committed alone after this section. The records go to
`artifacts/mc_cl1269_holdout_design_2026-12-11/`.

## 6. Step 4 — results against the pre-registrations (948febe3, and df747bb4 for CQ1 and P3; gate 567fcd52)

Run 2026-12-11 on the live cache, read-only. World: 469 daily and 230 4h series, 938 and 460 cells per
scenario a seed. Feasibility (o4e) read FEASIBLE before any cell was scored, on every seed. Records:
`artifacts/mc_cl1269_holdout_design_2026-12-11/gate_seeds.json`,
`artifacts/mc_cl1269_holdout_design_2026-12-11/plant_P1.json`,
`artifacts/mc_cl1269_holdout_design_2026-12-11/plant_P2.json` and
`artifacts/mc_cl1269_holdout_design_2026-12-11/plant_P3.json`. Disclosed in 567fcd52's message: the gate's
functions were smoke-run on a synthetic 3-series world and the live world was loaded without scoring. No
result on our series was seen before the gate was committed.

**Verdict: GREEN on seeds 1269, 20261211 and fresh 739961.** C0 held at both bar sizes on every seed (D1
FP 0.024 to 0.041). CQ1 held: the date locator misplaced nothing on 469 of 469 daily series under INSERT
and REMOVE, and the index locator misplaced on 469 of 469.

**Plants, seed 1269 (each must turn the gate RED):**
- **P1** (look-ahead positions): RED, D1 FP 1.00 at both bar sizes.
- **P2** (split mining): RED, D1 FP 0.145 daily and 0.148 4h. That is Hansen & Timmermann's mechanism
  reproduced; they report 15% at a nominal 5%.
- **P3** (index locator): RED, CQ1 fails.

**Rates, FP / POW / STALE / NEW, per seed (1269 ; 20261211 ; 739961):**

| Daily | FP | POW | STALE (dead edge passed) | NEW (new edge found) |
|---|---|---|---|---|
| D1 (§46.9) | .037 ; .041 ; .038 | .763 ; .781 ; .756 | .036 ; .045 ; .038 | .430 ; .441 ; .428 |
| D1m | .043 ; .037 ; .042 | .773 ; .787 ; .763 | .046 ; .045 ; .039 | .434 ; .442 ; .432 |
| D2 (shifted year) | .042 ; .030 ; .044 | .762 ; .754 ; .748 | .035 ; .033 ; .037 | .408 ; .404 ; .419 |
| D3 (5 blocks) | .036 ; .043 ; .043 | .675 ; .686 ; .686 | **.353 ; .338 ; .329** | .168 ; .158 ; .166 |
| D4 (purged CV) | **.078 ; .077 ; .096** | .908 ; .920 ; .910 | **.655 ; .637 ; .649** | .340 ; .337 ; .353 |
| D5 (walk-forward) | .034 ; .044 ; .039 | .778 ; .780 ; .763 | .037 ; .039 ; .038 | .515 ; .525 ; .499 |

| 4h | FP | POW | STALE | NEW |
|---|---|---|---|---|
| D1 (§46.9) | .024 ; .030 ; .033 | .278 ; .270 ; .311 | .026 ; .030 ; .026 | .172 ; .161 ; .154 |
| D1m | .035 ; .030 ; .048 | .326 ; .378 ; .367 | .041 ; .046 ; .059 | .150 ; .148 ; .135 |
| D2 (shifted year) | .046 ; .052 ; .039 | .235 ; .250 ; .257 | .039 ; .035 ; .037 | .144 ; .157 ; .146 |
| D3 (5 blocks) | .035 ; .035 ; .046 | .235 ; .246 ; .263 | **.111 ; .113 ; .117** | .072 ; .074 ; .076 |
| D4 (purged CV) | **.094 ; .070 ; .096** | .517 ; .587 ; .596 | **.278 ; .270 ; .287** | .189 ; .178 ; .161 |
| D5 (walk-forward) | .026 ; .037 ; .035 | .285 ; .287 ; .320 | .024 ; .033 ; .035 | .167 ; .176 ; .163 |

**The pre-registered decision: no design beats D1 at either bar size, so §46.9's most-recent 25% stands.**
- **D4 (purged CV)** fails FP (0.070 to 0.096, against D1 + 0.02) and STALE on every seed. It nearly
  doubles power, but it passes a strategy whose edge DIED 40% of the span ago in 64% of daily cells and
  28% of 4h cells, against D1's 4%. That is Cerqueira 2020's optimism under non-stationarity (A),
  measured on our series. Every bar it reads is a read holdout bar. Fits are 5 per cell against D1's 1.
- **D1m** fails POW on one seed: 4h power +4.8, +10.9 and +5.6 points; seed 1269's +4.8 is under the
  +5.0 bar. Daily it gains under 1 point. FP and STALE stay inside their bounds. **Under the
  pre-registered rule it is not adopted**, and no criterion is changed after seeing it (R3).
- **D2 (the shifted-year holdout, Hussain's example)** never beats D1:
  - power equal or lower (daily −0.1 to −2.8 points; 4h −2.0 to −5.4);
  - new edges found less often;
  - 6 to 22% look-ahead (1.3).
- **D3 (multiple blocks)** loses power and passes dead edges 9 to 10 times as often as D1 (daily STALE
  0.33 to 0.35).
- **D5 (walk-forward over D1's bars)** matches D1 on FP, POW and STALE, and finds NEW edges more often
  (daily 0.50 to 0.53 against 0.43 to 0.44). It is reported, not deciding, and it re-fits five times.

**What it shows.**
- On our series a single most-recent block is the design that does NOT pass dead edges. Every design that
  trains on bars after its holdout (D3, D4), or holds out older bars, pays in STALE.
- The binding weakness is POWER on sub-daily series (4h: 27 to 31%), as step 1's MinTRL reading
  predicted. No placement fixes it.
- Lengthening the most-recent block (D1m) buys 5 to 11 points on 4h at no measurable cost, but not
  reliably past the pre-registered 5 on every seed. That trade is Hussain's to weigh; it is not adopted
  here.
- Q1: a DATE locator holds a reserved boundary under insertion and removal on every series, where an
  index locator misplaces on every one (CQ1, and P3).

**Agreement:**
- **The three legs agree on Q1.** The code (R-L02-1's reservation carries `boundary_date`), the vendors (a
  commit is a timestamp; Kraken, B) and the measurement (1.1 on 1,282 reservations; CQ1 on 469 series)
  all say a boundary is named by its date. The index drifted on 7 daily series under vendor restatements.
- **The three legs agree on placement in Q2.** §46.9 as built, Cerqueira 2020 (A: the end block is best
  under non-stationarity, CV optimistic) and the simulation (D4 and D3 pass dead edges; D2 gains nothing)
  favour a single contiguous most-recent block.
- **They DISAGREE on size.**
  - Hansen & Timmermann (A) and step 1's MinTRL reading say a longer evaluation buys power, and 4h holdouts
    are about half of MinTRL.
  - Bailey et al. (A) say the end block spends the most representative bars.
  - The simulation finds D1m's 4h gain real on two seeds and short of the pre-registered bar on the third.
  - **That disagreement is the open question for Hussain, not this note's to settle.**

**Simulation leg:** scripts/mc_cl1269_holdout_design.py (gate 567fcd52, pre-registrations 948febe3 and df747bb4)

### 6.1 The two answers

- **Q1 — is the current split reliable?** Yes, as a DATE.
  - It is reliable on 1,275 of 1,282 reservations by index, and on all 1,282 by date. The 7 index
    failures are vendor restatements (FX Sunday bars on 2026-12-08; two respanned heads).
  - The values are NOT frozen: 48 holdouts had a past year restated after reservation, almost all
    back-adjustments, and the newest bars settle for up to about a day (CL-1200; a t-effect of
    hundredths).
  - **Recommendation: build the ruled O3' with a DATE locator (Q1-c'): development is every bar dated
    before the reserved `boundary_date`. Write the located index and its distance from the record on the
    verdict. Leave restated values to CL-1266.** It needs no new number, and no reservation is re-written.
- **Q2 — is §46.9's single most-recent 25% the best design?** On our series, yes, for its placement.
  - The same-period-last-year holdout (D2, and its literal 13-week window D2s) has no source and no
    measured gain. It adds 6 to 22% look-ahead, and the 13-week window is 0.09 of MinTRL.
  - Multiple blocks and purged CV pass dead edges 9 to 18 times as often.
  - **Recommendation: keep §46.9 unchanged, a single contiguous most-recent block of at least 25%
    (R-CL1065-d folds in: keep the cut).**
  - Stated for him, not adopted: on 4h and finer series the 25% block is about half of MinTRL. A
    most-recent block sized to MinTRL, capped at 50%, gained 5 to 11 power points on 4h on two of three
    seeds, and fell 0.2 points short of the pre-registered bar on the third. Lengthening within §46.9's
    "at least 25%" is the open lever. It would take its own pre-registration with more seeds before any
    build.

## 7. Pre-registration 3 — section 6 reproduced through a wrapper, one record per seed with its feasibility block at top level (fixed before the wrapper is written)

**Why.** The readiness reader's F2 (R-CL951-1 o4e, addendum 1542) reads a record's TOP-LEVEL `feasibility`
block. Gate 567fcd52 nested it under each seed (`records[i].gate.feasibility`), so section 6's records do
not carry it where it is read. The gate cannot be edited after its results. The cure on record is A7's
(R-CL96-1 section 10): a wrapper runs the gate under test on EXACTLY section 6's seeds and plants, so
nothing is re-mined, and writes one record per seed with the block at top level. Section 6's step-2 table
row E was also marked NOT USED as a source (it is this note's own experiment and has no external locator).
No figure, criterion or verdict changes.

The gate under test: `scripts/mc_cl1269_holdout_design.py` at blob `1446099541bce5f4b83f3d0e14a25d9e4cd43a8f`

The wrapper is `scripts/mc_cl1269_rep_wrapper.py`, committed alone after this section. It calls the gate
under test's own `load_world`, `run_seed`, `cq1` and `decide`, and adds nothing to the scoring.

Sections 4 and 5's worlds, designs, criteria, plants and decision rule are kept unchanged.

**Deciding inputs:** null_cells_1d, null_cells_4h, edge_cells_1d, edge_cells_4h

Each is counted from the world before any cell is scored, by the gate under test's
`prereg_feasibility.require_inputs` call. The wrapper lifts that block to the record's top level.

**Seeds:** 1269, 20261211 and 739961 (section 6's, the last being the ordinal of 2026-12-11), and the plants
on 1269. Expected: figures identical to section 6's and the verdict GREEN, with P1, P2 and P3 RED. A
different figure is itself a finding (non-determinism). The records go to
`artifacts/mc_cl1269_holdout_design_rep_2026-12-11/`.

## 8. Step 4 — results against pre-registration 3 (769dc5dc; wrapper d7361537, gate under test at blob 14460995)

Run 2026-12-11. The wrapper exited 0: seeds 1269, 20261211 and 739961 GREEN; plants P1, P2 and P3 RED.
Every seed's and plant's figures are identical to section 6's, checked field by field against
`artifacts/mc_cl1269_holdout_design_2026-12-11/gate_seeds.json`. The gate is deterministic. Each record
carries the o4e block at top level, read before scoring:
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/gate_seed1269.json`
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/gate_seed20261211.json`
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/gate_seed739961.json`
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/plant_P1.json`
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/plant_P2.json`
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/plant_P3.json`
- `artifacts/mc_cl1269_holdout_design_rep_2026-12-11/decision.json`

**Pre-registration 3 reads GREEN, as expected.** The decision is unchanged: no design beats D1 at 1d or 4h.
Section 6's tables, its Agreement line and section 6.1's two answers stand as written:
- **Q1:** build the ruled O3' with a DATE locator.
- **Q2:** keep §46.9 unchanged. The MinTRL-sized most-recent block on sub-daily series is stated for
  Hussain, not adopted.

**Agreement:** as section 6. The legs agree on Q1 (date, not index) and on Q2's placement (one contiguous
most-recent block), and DISAGREE on size: the literature and MinTRL say longer for sub-daily, and the
simulation finds that gain short of the pre-registered bar on one seed of three.

**Simulation leg:** scripts/mc_cl1269_rep_wrapper.py (the wrapper of section 7; the simulation it runs is
the gate under test pinned at blob 1446099541bce5f4b83f3d0e14a25d9e4cd43a8f, first run in section 6)

## 9. The build — O3' with the DATE locator, RULED (addendum 1743; recorded under 1744)

Hussain, 2026-12-11, *"yes"* to Q1 (build O3' with a DATE locator in place of the index confirmation)
and *"yes. thats okay"* to Q2 (keep §46.9). Session A3, worktree wt-A3, built on 5a85ceb1.

**The gap (R3), restated for the build.** Every stage of a creation visit cut its own sequence at 75% of
TODAY's bars (`holdout.boundary_for_dated`), so a revisit of a grown series developed (screened,
piloted, swept, merged) on bars its first visit had reserved as holdout. The reservation recorded the
boundary (R-L02-1) and no stage read it.

**The mechanism.**
- `adaptive_apex/research/holdout.py` `visit_boundary(rows, reservation)` returns a `VisitBoundary`:
  LOCATED at the first row dated `boundary_date` (development is every row dated before it); UNLOCATED
  (the rolling cut, with the reason) when the date is not a row of the series or is its first row;
  UNRESERVED (the rolling cut) with no reservation. It carries `record_index`, `offset`,
  `rolling_index` and `holdout_share`. It reads the reservation and never writes it.
- `scripts/loop_background.py` `run_cell_pipeline`: the reservation is looked up (and written at a first
  visit) BEFORE `dev_n`; `dev_n = visit_boundary(dated, reservation).index`, so the screen's
  `development_bars`, the regime join, the trade unit and the pilot read the one boundary. The pilot is
  handed `located=`; the judge is handed `reservation=`.
- `judge_survivor(reservation=)`: the regime-label windows, the §18 registration row
  (`_registration_record(reservation=)`), every sweep variant and the station
  (`station_doors.build(reservation=)`) cut at the same located boundary. The row gains
  `holdout_boundary` (state, index, record index, offset, rolling index, share, reason).
- `holdout_reservation.check(located=)` and `run_pilot(located=)`: a slice ending at a date-located
  boundary reads LOCATED with its offset (VERIFIED where the offset is 0), never MISMATCH.
- `judged_replay.MANIFEST` gains `reservation` with `reservation_identity`, and
  `scripts/replay_judged_row.py` rebuilds the recorded reservation for a re-judge, handing it only to
  code whose judge takes one.

**What the mechanism does that the checks do not require.** One boundary for every stage of the visit
(not only the pilot the plants name), including the registration row's planned holdout and the station's
merge span; the replay of a judged row reproduces the boundary it was judged at; the offset makes every
vendor restatement before a boundary visible on the row.

**Not changed, by the ruling.** §46.9's 25%; no cap on the holdout share (a new number); no reservation
rewritten; restated values (CL-1266). The other callers of `boundary_for_dated` (one-shot loops,
`premium_stage`, re-judge scripts) hold no reservation and keep the rolling cut. CL-1447 (the screen
calibration's always-False thin flag, found while building) is logged, not fixed here.

**Plants.** `tests/test_cl1269_date_located_boundary.py`: 15 tests run on HEAD 809f862a (a `git archive`
scratch tree), 15 failed (`research/data/R-CL1269/head_run.txt`); the two replay tests were added
after. All 17 pass after the build. The station twin shows the defect on the shipped path: with no
reservation the rolling cut ends later than the reserved date.

**Simulation leg:** scripts/mc_cl1269_rep_wrapper.py (sections 7 and 8), and A7's
scripts/mc_r_cl96_1_rep_wrapper.py for O3' against O1 (R-CL96-1 note, sections 5 to 11). No figure,
threshold or policy beyond the ruled one moves in this build.

**Agreement:** the code (no stage read the reservation), the vault ruling (addendum 1743) and the research
(date holds on 1,282 of 1,282 reservations, the index on 1,275) agree that a revisit must cut at the
reserved DATE. They disagree only where the research said they would: on an intraday series the date
moves the boundary earlier by under a day's bars, which the plant measures and the ruling accepted.

### Break test F62-BOUNDARY-OWNER-CALLERS#1
- attack the check's own claim :: an AST scan of `scripts/loop_background.py` finds no `boundary_for_dated` call left in `run_cell_pipeline`, `judge_survivor` or `_registration_record` (each stage reads the one `visit_boundary`); the plants pin it at `tests/test_cl1269_date_located_boundary.py:245` and `tests/test_cl1269_date_located_boundary.py:256`
- include files I did not write :: `adaptive_apex/research/premium_stage.py:3` (its `_split` and bucket screen cut at today's 75%, and the stage reads each instrument ONCE, EVER, and each bucket once per cut, so it has no revisit to fix); `adaptive_apex/research/pilot_test.py:306` (`dev_trips_per_bar`, the re-judge scripts' figure, outside the visit); `adaptive_apex/research/screen_core.py:921` (the same thin `getattr` as CL-1447, now answered by `DatedBoundary.thin`)
- vary the world size :: `py -3.14 research/data/R-CL1269/vary_world_size.py` checks 90 worlds (40 to 40,000 rows, daily and 4h, grown 0 to 300%, 0 to 900 bars inserted before the boundary), and the invariant breaks in 0 (`research/data/R-CL1269/vary_world_size.out.txt`)
- try the obvious fix and show it is wrong :: the index-only rule (`dated[:boundary_index]`, A7's plant P2) names another day once bars are inserted before the boundary: `tests/test_cl1269_date_located_boundary.py:82` asserts `restated[res.boundary_index][0] != res.boundary_date` and that the date locator lands on it
- run it where I did not write the tests :: the existing suites the change crossed run green on the build: `tests/test_cl96_boundary_owner_callers.py`, `tests/test_cl827_judged_replay.py`, `tests/test_cl99_registration_record.py`, `tests/test_fill_convention.py`, `tests/test_boundary_owner.py`, `tests/test_holdout_partition.py`; focused 3,345 and 3,213 collected (addendum 1753)
- reproduce on the unchanged code first :: `research/data/R-CL1269/head_run.txt` (15 of 15 fail on 809f862a) and `research/data/R-CL1269/head_run_cl1447.txt` (the 4 thin plants fail on cb440dce)
- walk it on the AST, not on a string :: the wiring plants read `ast.parse` of the loop and inspect call keywords (`_calls`, `_kw`) at `tests/test_cl1269_date_located_boundary.py:256`, not a source substring; the one string check (`'holdout_boundary': _holdout_boundary`) is on `ast.unparse` output
