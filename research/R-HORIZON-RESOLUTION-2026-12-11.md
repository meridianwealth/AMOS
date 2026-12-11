# R-HORIZON-RESOLUTION-2026-12-11 — trading horizon and data resolution per strategy in the creation loop

**Four-step: step 1 of 4** (steps 2-4 follow, each in its own commit)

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
