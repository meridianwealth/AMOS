# R-CL1192-1: which window the capacity ceiling's ADV is read over, and in what currency (F68 / CL-1192)

Session A2, worktree wt-A2, 2026-12-21. Cluster F68-FORWARD-COST-BASIS #2, dispatched from batch
B-2026-12-18 (Hussain, 2026-12-18: "approved"), RULING-HELD on this row: research by the four steps,
then build the recommendation PROVISIONAL. Leads carried from A5's
`research/R-F68-2026-12-21-station1-leads.md` (21036ebf). The cluster's drill note is
`research/R-F68-2-forward-cost-basis.md`.

**Four-step: step 1 of 4**

## 1. The question

The register row (vault `05-build/open-items.md`, CL-1192) asks two things, neither ruled anywhere found:

- **(W) the ADV window.** `scripts/t2_live_run.py` `_median_dollar_volume` (lines 1139-1157 at cb33ce0a)
  takes the median of close x volume over the WHOLE cached daily history: *`dvs = sorted(float(r["close"]) *
  float(r["volume"]) * to_account for r in ...)`* then *`return dvs[len(dvs) // 2]`*.
- **(C) the currency basis.** `adaptive_apex/testing/budget_estimator.py` line 258:
  *`caps.append(CAPACITY_PARTICIPATION * median_dollar_volume)`* beside `capital_gbp`, with no conversion.
  `held_series` converts pence to pounds only (`_TO_ACCOUNT_UNIT`); USD, AUD, CAD and EUR are read as GBP.

A third defect in the row is NOT a question and is not asked: crypto rows carry quote-currency turnover in
the volume column, and `_median_dollar_volume` multiplies it by price a second time. The estate's own
owner says so: `adaptive_apex/execution/impact_estimate.py` `daily_notional`, *"Crypto rows carry
quote-currency volume already; equity rows carry a share count"*. That is a units error with one right
answer, built under the drill, not ruled. `CAPACITY_PARTICIPATION` 0.01 is not questioned (the row says so).

## 2. Step 1 — each option broken alone on the stores

Measured 2026-12-21 on the live tree's stores (`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`,
`data/tester/t2_status.json` as_of 2026-12-21, written 17:32:55Z; `data/tester/registry.jsonl`;
`data/cache/*_ohlcv.csv`), read-only, by two scripts committed with this step:
`research/cl1192/measure_cl1192_adv.py` (records `research/cl1192/adv_2026-12-21.json`) and
`research/cl1192/break_cl1192_windows.py` (records `research/cl1192/windows_2026-12-21.json`). Both take the
as-of date as an argument. Census, not a sample: 49 T2 rows; 37 distinct held series with an OHLCV cache of
300 bars or more; 9 rows have no OHLCV cache (005930.KO, 1308.HK, AI.PA, BHP.AU, DOL.TO, DPLM.LSE, IMO.TO,
009150.KO, ABBN.SW) and their ceiling already reads "capacity unmeasured", unchanged by any option here.

The options:

| id | window | | id | currency |
|---|---|---|---|---|
| W-all | the whole cached history (today) | | C0 | the series' own quote currency, read as GBP (today) |
| W20 | the last 20 bars (four weeks) | | C1 | converted to GBP at the cached cross on or before the as-of day; no cross cached = the ceiling is UNMEASURED, as for a missing volume today |
| W63 | the last 63 bars (a quarter) | | | |
| W250 | the last 250 bars (a year) | | | |

### 2.1 W-all, broken alone

- **It reads the past, not the market.** Whole-history median against the last-20-bar median
  (`windows_2026-12-21.json`, `Wall.last_over_W20_last`): median 0.200, minimum **0.0012** (PME.AU: 1/833),
  AMD.US 0.0117, ATEYY.US 0.0207, TIH.TO 0.0398, ISUS.LSE 0.0403. Across the 37 series it understates current
  liquidity by a median factor of five.
- **Zero-volume bars sit inside it.** ISUS.LSE carries 690 zero-volume bars and PME.AU 811 in their whole
  histories (vendor rows before trading data existed); the median counts them. Inside W20, W63 and W250 every
  equity series carries 0.
- **It already decides a verdict wrongly, and is about to decide another.** HOLD-PME.AU-1d: ceiling GBP 604
  (0.01 x 60,450 AUD read as GBP) under floor GBP 883, so NOT VIABLE; under any recent window the ceiling is
  over GBP 190,000. **New today:** `data/cache/ISUS_LSE_ohlcv.csv` was written 17:58:12Z, after the T2 run at
  17:32:55Z, so BH-ISUS-001's ceiling read "capacity unmeasured" this morning. On the next run W-all puts it
  at **GBP 179.81** (0.01 x the median of all 3,772 rows, the 690 zero-volume rows included, pence to pounds,
  recomputed exactly as `_median_dollar_volume` does), under its floor of GBP 487: the live pilot strategy
  turns NOT VIABLE on a median reaching back to 2008. (PME.AU recomputed the same way: GBP 604.50; ATEYY
  7,111.33; AIQUY 9,259.07, matching the status file's 604, 7,110 and 9,260.) Under W20, W63 and W250 it is GBP 4,430, 5,610 and 3,490.
- **What it gets right:** it is the most stable figure (rolling p90/p10 median 1.03, largest one-day move
  1.6%) and it never jumps.

### 2.2 W20, broken alone

- **Noise.** Over the last 250 days the rolling W20 figure has p90/p10 dispersion median 1.64, worst 4.53,
  and moves up to **58.6% in one day** (median of the per-series maxima 19.1%).
- **Does the noise flip a verdict today?** No. Under W20 x C1 the smallest ceiling with a cache is
  S-BG-10696 (AIQUY.US) GBP 53,500, against a capital of GBP 10,000 and a largest floor (among cached rows) of
  GBP 883. A 4.5x swing does not reach any floor. The noise would matter only for a name whose 1%-of-ADV sat
  within a factor of 4.5 of its floor; none does.
- **Small N.** 20 observations; a median of 20 has a wide sampling band on a heavy-tailed volume series.

### 2.3 W63, broken alone

- Dispersion median 1.43, worst 2.69; largest one-day move 24.3%. Against W20 on the last day: 0.78 to 1.34.
- Same verdicts as W20 on every row.

### 2.4 W250, broken alone

- **Lag.** Dispersion median 1.29, largest one-day move 4.9%, but it trails a change in liquidity by up to a
  year: ATEYY.US's W250 figure is **0.43** of its W20 (liquidity has more than doubled); PME.AU 0.90.
- Same verdicts as W20 and W63 on every row today. W250 is `impact_estimate.amihud_illiquidity`'s own
  default window (`window: int = 250`), the one place the estate already reads a volume over a window.

### 2.5 C0, broken alone

- Per-unit factors to GBP at the as-of day (`adv_2026-12-21.json`): USD 0.7702 (GBPUSD 1.2983 dated
  2026-12-08), EUR 0.8226 (EURUSD dated 2026-12-20), AUD 0.5067 (AUDUSD dated 2026-12-07), CAD 0.5404
  (CADUSD dated 2026-12-08). C0 overstates a USD name's ceiling by 30%, an AUD name's by 97%, a CAD name's by
  85%. It flips no verdict today, because no recent-window ceiling is within a factor of two of a floor or
  the capital; it is a dimensional error, not a calibration.

### 2.6 C1, broken alone

- **Staleness.** The crosses on the as-of day are 1 to 14 days old (AUDUSD 2026-12-07 on 2026-12-21). A
  two-week-old cross is off by a few percent; the ceiling is a 1%-participation a-priori figure, so the
  error is below the figure's own resolution. The date read is recorded, never hidden.
- **Missing cross.** Every currency with an OHLCV cache has a cross cached today (USD needs none). A
  missing one turns the ceiling UNMEASURED, the treatment a missing volume already gets
  (`budget_estimator.py` line 260, *"capacity unmeasured (no dollar volume) — ceiling falls back to capital
  alone"*), so C1 adds no new rule for absence.
- **C1 with W-all makes PME.AU worse,** not better: GBP 604 becomes about GBP 306 (x 0.5067). The currency
  fix alone deepens the window fault. The two questions are not independent in effect, only in kind.

### 2.7 The crypto double multiplication (not an option; recorded for the build)

BTC-USD.CC 2026-12-21: close 45,753.32, volume 17,068,073,984 (USD turnover; as BTC it would exceed the
supply). Today's code reads close x volume = 7.8e14, above `IMPLAUSIBLE_DAILY_NOTIONAL` 1e13; the ceiling is
then the capital (GBP 10,000), so no verdict moves today. Read through `daily_notional` the W20 figure is
USD 2.14e8 a day x 0.7702.

### 2.8 What step 1 settles

1. **W-all is broken on its own terms**: it decides one verdict wrongly today (PME.AU) and will decide the
   live pilot's wrongly on the next run (ISUS). Any recent window cures both.
2. **The three recent windows agree on every row's verdict today**: none binds a ceiling below the capital
   or a floor. The choice among them moves no decision now; it moves how fast the ceiling follows a change
   and how much it shakes.
3. **C0 is a units error** that flips nothing today and overstates by 30-97%.

RULINGS: none yet.
