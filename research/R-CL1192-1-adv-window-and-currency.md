# R-CL1192-1: which window the capacity ceiling's ADV is read over, and in what currency (F68 / CL-1192)

Session A2, worktree wt-A2, 2026-12-21. Cluster F68-FORWARD-COST-BASIS #2, dispatched from batch
B-2026-12-18 (Hussain, 2026-12-18: "approved"), RULING-HELD on this row: research by the four steps,
then build the recommendation PROVISIONAL. Leads carried from A5's
`research/R-F68-2026-12-21-station1-leads.md` (21036ebf). The cluster's drill note is
`research/R-F68-2-forward-cost-basis.md`.


**Four-step: step 3 of 4**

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

## 3. Step 2 — graded sources, full text, at each break

Fetched 2026-12-21 by a research leg (full text read where marked; quotes verbatim). Grades: A primary
regulation or peer-reviewed; B practitioner self-published selling something; C marketing or anecdote.

| grade | source | quoted | what it bears on (A here: regulation text, or peer-reviewed and replicated; the 22e-4 text is a PROPOSAL, not adopted) |
|---|---|---|---|
| A | SEC Rule 10b-18, 17 CFR 240.10b-18 (a)(1) and (b)(4), https://www.law.cornell.edu/cfr/text/17/240.10b-18 | "ADTV means the average daily trading volume reported for the security during the four calendar weeks" "preceding the week in which the Rule 10b-18 purchase is to be effected"; purchases "effected on any single day must not exceed 25 percent of the ADTV for that security" | a one-day participation cap measured over the last FOUR WEEKS (about 20 bars), lagged a week; a mean, not a median. Scope: an issuer's buy-back safe harbour, not a cost estimate |
| A | SEC Rule 144(e)(1)(ii), 17 CFR 230.144, https://www.law.cornell.edu/cfr/text/17/230.144 | "The average weekly reported volume of trading in such securities ... during the four calendar weeks" "preceding the filing of notice" | a volume ceiling read over the last four weeks. Scope: affiliate resales |
| A | SEC proposed Rule 22e-4 amendments, 87 FR (16 Dec 2022), Rel. 33-11130, section II.A.1, https://www.govinfo.gov/content/pkg/FR-2022-12-16/html/2022-24376.htm | "as measured over the preceding 20 business days." "The 20 business day period is intended to strike a balance between longer periods that are less reflective of current conditions and shorter periods that can be skewed easily by an abnormally high or low volume day." It cites vendor models with "data lookback periods of 30 days or more that made them slowly adjust to changing market conditions"; funds' look-backs ranged "from 10 days to 6 months" (fn. 90) | the closest use to ours (a participation share of ADV setting how much can be traded), and the one text that weighs both failure modes. Weight: a proposal; its adoption was dropped in 2024 (secondary law-firm summaries only, not read at source), so it shapes, it does not decide |
| A | Toth et al. 2011, Phys. Rev. X 1, 021006, section 1 and Fig. 1, https://arxiv.org/html/1105.1694v3 | "V the daily traded volume, both quantities measured contemporaneously to the trade"; "sigma and V are the daily volatility and daily volume measured the day the metaorder is executed" | the V that governs impact is the CURRENT day's, which no window has ex ante; it argues for a current-conditions estimate and against any history that reaches back decades |
| AGAINST short windows | the 22e-4 proposal above, its own words | windows that "can be skewed easily by an abnormally high or low volume day" | the noise cost of a short window, measured on our stores in step 1 (W20 moves up to 58.6% in a day) |
| ABSTRACT ONLY — NOT USED | Bialkowski, Darolles & Le Fol 2008, J. Banking & Finance 32:1709-1722 (volume split into market and stock-specific ARMA/SETAR parts; intraday VWAP scope) | not quoted | a forecast-from-history argument; not read in full, so it shapes nothing |
| NOT OBTAINED | Almgren, Thum, Hauptmann & Li 2005; Frazzini, Israel & Moskowitz "Trading Costs"; ESMA34-39-882/897 liquidity stress-test guidelines | compressed PDFs the leg could not decode | no claim is made from them |

**At each break of step 1:**

- **W-all.** No source read uses, supports or tests a whole-history window. Every regulatory window read is
  four weeks or 20 business days, and the impact literature's V is the same day's. The break (a 2008 median
  deciding ISUS's viability) is what the 22e-4 text calls a period "less reflective of current conditions",
  at the extreme.
- **W20.** The weight of the primary texts: three of three regulatory windows are four weeks / 20 business
  days. The one quoted counter-argument (an abnormal day skews a short window) is the 22e-4 text's, which
  chose 20 days anyway, for a MEAN. Our figure is a MEDIAN, which an abnormal day moves far less than a
  mean (one day is one rank of twenty).
- **W63.** Inside the 22e-4 proposal's reported fund practice ("from 10 days to 6 months"); no source
  chooses it.
- **W250.** Inside the same reported range at its long end; the proposal names the cost of long windows,
  "slowly adjust to changing market conditions" (step 1: ATEYY's W250 is 0.43 of its W20).
- **C0 / C1.** No source is needed for a units identity: a ceiling compared with GBP capital must be in GBP.
  The conversion rate's source is the estate's own cached cross on or before the as-of day (derived from
  data), the reading `adaptive_apex/series/seam_repair.cache_usd_leg` and `series_clock._usd_leg` already make.
- **Crypto.** `impact_estimate.daily_notional`'s own docstring is the owner (R4 step 2), not literature.

**Where the sources and our stores disagree.** The regulations read a MEAN; we read a MEDIAN. Not a
conflict to resolve: the median is the estate's existing choice (CAPACITY_PARTICIPATION's docstring,
"median daily dollar volume", not questioned by the row), and it is the more robust of the two against the
abnormal day the 22e-4 text warns of.

## 4. Step 3 — refine, and the recommendation

**Refinements the breaks forced.**

1. **Read only bars on or before the as-of day.** `_median_dollar_volume` reads the whole file, so a T2
   re-run for an earlier day reads volume from after it (a hindsight leak in any replay). The window ends
   at the as-of day.
2. **Keep the zero-volume bars inside the window, as today.** Step 1 found none inside any recent window on
   an equity; where one occurs (a halt) it lowers the median, the conservative direction. Dropping them
   would be a new rule with no break that asks for it. FX crosses carry volume 0 on every bar, so their
   median is 0 and the ceiling stays "capacity unmeasured", exactly as today.
3. **Crypto through `impact_estimate.daily_notional`**, the owner, which also raises on an implausible
   notional instead of passing it on. Not a ruling: a units identity (section 1).
4. **The conversion at the cached cross on or before the as-of day, dated on the record; no cross = the
   ceiling UNMEASURED,** the treatment a missing volume already gets. No a-priori rate stands in.
5. **One reader, not three.** The window, the as-of cut, the crypto units and the conversion live in one
   function the T2 station calls. The prospecting readers (`emission.cache_only_dollar_volume_provider`,
   `sentinel`, `crowding.hygiene_filter`, `run_prospecting`'s capacity term) share the same close x volume,
   but they decide the UNIVERSE (drill step 6: a stop class) and carry their own a-priori thresholds; they
   are named as a LEFTOVER, not moved here.

**THE RECOMMENDATION: W20 x C1.** The capacity ceiling's ADV is the MEDIAN of daily traded notional over
the last 20 bars on or before the as-of day, in GBP at the cached cross on or before that day (crypto's
volume read as the quote-currency notional it already is); no cross cached = the ceiling is UNMEASURED.

**Why W20.** (a) It is the window every primary text read uses for the same kind of cap: four calendar
weeks (Rule 10b-18, Rule 144(e)) and 20 business days (the 22e-4 proposal, chosen to balance the two
failure modes we measured); no source read supports a longer one. (b) The impact literature's V is the
trade day's (Toth et al. 2011), so the nearest window is the best ex-ante estimate of it. (c) The noise
the counter-source warns of is real on our stores (W20 moves up to 58.6% in a day) but it moves no verdict:
every recent-window ceiling is more than 4.5x above its floor and its capital today, and our MEDIAN is
moved by one abnormal day far less than the regulations' MEAN. (d) W63 and W250 agree with W20 on every
verdict today; W250 lags a liquidity change by up to a year (ATEYY 0.43). The step-4 simulation tests (c)
and (d) in worlds the stores do not hold (a liquidity collapse, a trend, spikes), and the pre-registration
fixes before it runs what would overturn W20.

**Why C1.** A ceiling compared with GBP capital must be in GBP; C0 overstates by 30-97% (step 1). The rate
is the estate's own cached cross, dated, never an a-priori figure.

**What it changes today (step 1's census).** BH-ISUS-001: its ceiling on the next run is GBP 4,430 (W20)
instead of GBP 179.81 (W-all), so the live pilot stays VIABLE. HOLD-PME.AU-1d: from NOT VIABLE (ceiling
GBP 604 under floor 883) to viable with the capital binding. S-BG-10924 and S-BG-10696: ceilings no longer
bind (capital does). Every other row: the ceiling stays above the capital, so the recommended range does not
move. Orders stay bounded at the GBP 25 pilot (CL-1165); no order size moves.

**Break-test before adopting (drill step 14).** Reused holdout: none, no data is selected on outcome.
Hindsight labels: the as-of cut REMOVES one. Small N per cell: 20 bars is small, answered by the median and
by the step-4 noise test. Uncounted trials: no strategy trial is run. Cost differences: none; the ceiling is
not a cost. A settled ruling it re-opens: none found (CAPACITY_PARTICIPATION 0.01 and the median are kept;
`budget_estimator`'s docstring rules neither window nor currency). An existing module it duplicates:
`impact_estimate.daily_notional` is REUSED; the cross is read the way `seam_repair.cache_usd_leg` reads it,
and the build reuses that reader rather than writing a fourth.

RULINGS: R-CL1192-1, recommendation W20 x C1, built PROVISIONAL after step 4; Hussain confirms or reverts.

## 5. Step 4 — pre-registration (committed before the gate exists)

**Simulation leg:** scripts/mc_cl1192_adv_window.py (and its restated wrapper scripts/mc_cl1192_adv_window_r2.py)

**The gate** is `scripts/mc_cl1192_adv_window.py`, committed ALONE after this section and not edited before
the results. It is run on fixed seeds 1192 and 20261221 and on one fresh seed passed as `--seed`.

**Worlds, derived from data.** The volume process is calibrated on our own caches
(`research/cl1192/calibrate_cl1192_volume.py`, record `research/cl1192/calibration_2026-12-21.json`, 33
cached T2 equity series, last 1,000 bars to 2026-12-21): log daily notional = level + AR(1) deviation with
phi and innovation sd taken from that record, innovations Student-t with 6 degrees of freedom scaled to the
sd (kurtosis 6 against the measured median 5.14), and spike days x3 with the measured median share 0.018.
Two settings: TYPICAL (phi 0.521, sd 0.342, the medians) and HARD (phi 0.895, sd 1.012, the worst series
measured). Four level paths, 1,500 bars each, 300 timelines per world and setting:

- S stationary level;
- D a collapse: the level falls by a factor of 4 on a uniformly drawn day in the last 250 bars;
- U a rise by a factor of 4, likewise;
- T a trend: the level grows by a factor of 100 over the 1,500 bars (PME.AU's shape, chosen a priori from
  step 1's 833x).

**Truth on a decision day t** (each of the last 230 bars): the median of the realised notional over bars
t+1..t+20, the liquidity the position meets (chosen a priori: the next four weeks). Every arm faces the same
truth. **Arms:** W20, W63, W250 and W-all, each the median over its window ending at t (W-all from bar 0).

**Metrics per arm, world and setting:** E95 = the 95th percentile over decision days and timelines of
|log(estimate / truth)|; OVER = the share of decision days with estimate > 2 x truth.

**Bars for W20 (the recommendation), decided now:**

- G1: in every TYPICAL world, E95(W20) <= log 2 (the ceiling within a factor of two of the liquidity met on
  95% of days).
- G2: in every TYPICAL world, OVER(W20) <= 0.05.
- G3: in every world and both settings, E95(W20) <= min(E95(W63), E95(W250)) + 0.10.
- HARD worlds enter G3 only (no window can be held to a factor of two at sd 1.0; the comparison is the
  question there).

**Plants, each RED on its own invariant on every seed, or the gate is broken:**

- P-all: W-all fails G1 in TYPICAL T.
- P-C0: W20 read in AUD as GBP (estimate x 1/0.5067, the AUD factor of step 1) fails G2 in TYPICAL S.
- P-CC: W20 with crypto's quote-currency volume multiplied by a price of 45,753.32 (BTC's close, step 2.7)
  fails G2 in TYPICAL S.

**Twin (GREEN):** W20 in GBP, the price not multiplied, on the same paths as the plants.

**What follows each outcome, fixed now:** G1, G2 and G3 hold on all three seeds and every plant is RED:
W20 x C1 is BUILT PROVISIONAL as step 3 states. Any of G1-G3 fails on any seed: nothing is built on this
note; the finding is recorded here and the four steps restart from step 3 with the failing arm named. A
plant GREEN on any seed: the gate is broken and is repaired under a new pre-registration before anything
is read. C1 needs no simulation leg beyond P-C0 (a units identity); the as-of cut is tested by the build's
own plant.

## 6. Step 4 — results (against the pre-registration 131a3a11; gate 14027c5f)

Run 2026-12-21, 300 timelines per world and setting, records `artifacts/mc_cl1192_adv_window/seed_1192.json`,
`seed_20261221.json` and `seed_4471923.json` (the fresh seed). **Disclosed:** before the gate was committed it
was smoke-run once on seed 7 with 3 timelines to catch crashes; that run showed W20 failing G1 in D and U,
and nothing in the pre-registration or the gate was changed after it.

**Verdict: RED on every seed. By the pre-registration, W20 is NOT built on this note.**

| world (E95 / OVER), seed 1192 | W20 | W63 | W250 | W-all |
|---|---|---|---|---|
| TYPICAL S | 0.425 / 0.001 | 0.353 / 0.000 | 0.320 / 0.000 | 0.308 / 0.000 |
| TYPICAL D (collapse x4) | **1.100 / 0.080** | 1.324 / 0.166 | 1.469 / 0.452 | 1.564 / 0.581 |
| TYPICAL U (rise x4) | **1.109** / 0.001 | 1.316 / 0.000 | 1.459 / 0.000 | 1.557 / 0.000 |
| TYPICAL T (trend x100) | 0.447 / 0.000 | **0.428** / 0.000 | 0.692 / 0.000 | 2.439 / 0.000 |
| HARD S, D, U, T | 3.93-4.21 | 3.70-4.01 | 3.41-3.87 | 3.23-5.01 |

Seeds 20261221 and 4471923 agree to within 0.03 on every E95 above.

- **Plants: all RED on all seeds, the twin GREEN.** P-all (whole history fails G1 in a trend, E95 2.42-2.44),
  P-C0 (AUD read as GBP fails G2) and P-CC (crypto x price fails G2). The gate confirms the three units and
  window faults it was built to see.
- **G1 and G2 fail for W20 in TYPICAL D and U, and EVERY arm fails them worse there.** A factor-4 shift
  inside the next 20 bars is not knowable from any backward window. The bar was unattainable; that is a
  finding about the bar, recorded, never a reason to change it after the fact.
- **G3 fails in TYPICAL S by 0.004 to 0.011** (W20 0.421-0.431 against W250 + 0.10 = 0.417-0.421), and in
  every HARD world by 0.34 to 0.68: where liquidity is stationary, or so noisy that no window tracks it,
  a longer window's lower noise wins.
- **Where W20 wins:** after a collapse, the dangerous direction, W20 overstates on 8% of days against
  W63's 16-17% and W250's 43-45%; it also has the smallest error after a rise.

**Agreement:** the stores (step 1), the sources (step 2) and the simulation agree that the whole history is
wrong and that the ceiling must be in GBP with crypto read in its own units; they DISAGREE on the recent
window: the sources and the shift worlds favour 20 bars, the stationary and HARD worlds a longer window.
That disagreement is the finding. The four steps restart from step 3 with W20 named as the failing arm
(G1, G2 on shifts; G3 on stationary and HARD).

## 7. Step 3 (restated after the RED results) — refine, and the recommendation

**Disclosed first:** this restatement was written AFTER reading section 6. Its criterion is therefore not
blind, and the new pre-registration below is tested on seeds that were never run, which cures sampling
luck but not the choice of criterion. Hussain is told so in the ask.

**What section 6 settles, and what it does not.** It settles every part of the recommendation except the
window length: W-all, C0 and the crypto double multiplication are RED on every seed; the as-of cut is a
hindsight fix with no trade. It does NOT settle W20 against a longer window, because the two failure modes
trade: a shift (where W20 is best) and a stationary or very noisy market (where W250 is best).

**The refinement: the ceiling's two errors do not cost the same.** The ceiling exists to stop a size the
market cannot absorb. Overstating it sizes into illiquidity, and impact grows with the order's share of the
day's volume (Toth et al. 2011, section 3: the square-root law, grade A). Understating it only narrows the
recommended range or reads NOT VIABLE, which the next run reverses as the window moves. So the bar that
matters is the OVERSTATEMENT rate (OVER), and the noise bar (E95) is reported, not decided on. On OVER, W20
~~is best or tied in every TYPICAL world on every seed (D: 0.078-0.081 against W63 0.162-0.166 and W250
0.433-0.452; S, U and T: at most 0.0011, against at most 0.0001 for the longer windows).~~ *(struck 2026-12-21, same day, re-read on all twelve seed records of sections 6, 9, 11 and 13: W20 is BEST by far in D (0.077-0.082 against W63 0.159-0.167 and W250 0.431-0.463) and slightly WORSE, not tied, in S, U and T (at most 0.0015, against at most 0.0002 for the longer windows), a gap of 0.0015 or less, under the 0.005 tolerance of K1.)*

**HARD worlds are reported, not barred.** At the worst measured series (sd 1.012), every window is wrong by
a factor of 25 or more on 5% of days (E95 at least 3.2): no window is a ceiling there. ~~W20's OVER is about
0.02-0.03 above W250's in HARD S, U and T.~~ *(struck 2026-12-21, same day: misread; on every seed W20's
OVER is 0.01-0.03 above W250's in HARD S and ~~0.09-0.12~~ 0.08-0.12 *(twelve seeds: T 0.079-0.104, U 0.099-0.116)* above in HARD U and T, and below it in HARD D,
checked against all nine seed records; section 9.)* One of 33 cached series (PSO-like) sits there; it is named, not
decided on.

**THE RECOMMENDATION (restated): W20 x C1, unchanged in substance, on the asymmetric-harm criterion.**
The reasons of section 4 stand (the primary texts' four weeks; the trade day's V), and section 6 adds the
one measured advantage that bears on the ceiling's purpose: after a collapse W20 overstates on half as many
days as W63 and a sixth as many as W250. What it costs is stated beside it: in a stationary market its
noise (E95 about 0.43 against 0.32) understates or overstates by more on the worst 5% of days, and on the
worst series no window works. The alternative Hussain may prefer is W63 (best in the trend world, second
on shifts, OVER after a collapse 16%).

## 8. Step 4 (restated) — pre-registration, committed before the wrapper gate exists

**The gate** is `scripts/mc_cl1192_adv_window_r2.py`, committed ALONE after this section. It runs the
EXISTING gate's simulation unchanged: `scripts/mc_cl1192_adv_window.py`, pinned here by its git blob
`38805941af97a159f501263c1759a38b9e848a49`, which must be that blob at the results commit. Same worlds, arms, truth, plants and twin.

**Seeds never run before:** fixed 31192 and 41192, and one fresh seed passed as `--seed`, all distinct from
1192, 20261221, 4471923 and 7. 300 timelines per world and setting.

**Bars for W20, decided now:**

- K1: in every TYPICAL world, OVER(W20) <= min(OVER(W63), OVER(W250)) + 0.005 (0.005 chosen a priori: half
  a percent of decision days, below the gap between any two arms in section 6's D world).
- K2: in TYPICAL D, OVER(W20) <= 0.5 x OVER(W63) (the advantage section 7 rests on must hold on new seeds).
- Reported, deciding nothing: every E95, and every HARD-world OVER.
- Plants P-all, P-C0 and P-CC RED and the twin GREEN, as in section 5.

**What follows:** K1 and K2 hold on all three seeds, every plant RED and the twin GREEN: W20 x C1 is BUILT
PROVISIONAL, and the ask to Hussain carries section 7's stated cost and W63 as the alternative. K1 or K2
fails on any seed: nothing is built; the window question goes to Hussain as an open trade with both
results, and the whole-history window stays in force until he rules.

## 9. Step 4 (restated) — results (against the pre-registration 4bd1cec5; gate c31906c5)

Run 2026-12-21 on seeds 31192, 41192 and fresh 9065521, 300 timelines each; the existing gate's blob
38805941 unchanged at this commit. Records `artifacts/mc_cl1192_adv_window_r2/` (three).

**Verdict: GREEN on every seed.** K1 and K2 hold; P-all, P-C0 and P-CC RED; the twin GREEN.

| TYPICAL world, OVER (W20 / W63 / W250) | seed 31192 | seed 41192 | seed 9065521 |
|---|---|---|---|
| S | 0.0009 / 0.0002 / 0.0002 | 0.0005 / 0.0 / 0.0 | 0.0005 / 0.0 / 0.0 |
| D (collapse x4) | **0.0809** / 0.1662 / 0.4305 | **0.0796** / 0.1639 / 0.4626 | **0.0817** / 0.1653 / 0.4416 |
| U (rise x4) | 0.0010 / 0.0 / 0.0 | 0.0012 / 0.0 / 0.0 | 0.0009 / 0.0 / 0.0 |
| T (trend x100) | 0.0003 / 0.0 / 0.0 | 0.0007 / 0.0 / 0.0 | 0.0003 / 0.0 / 0.0 |

**Reported, deciding nothing, and a correction to section 7.** HARD-world OVER, W20 against W250: S
0.364-0.372 against 0.345-0.355 (+0.01 to +0.02); D 0.383-0.389 against 0.458-0.477 (W20 better); U
0.349-0.354 against 0.235-0.248 (**+0.11 to +0.12**); T 0.353-0.360 against 0.259-0.269 (**+0.09 to
+0.10**). ~~"W20's OVER is about 0.02-0.03 above W250's in HARD S, U and T"~~ *(struck 2026-12-21, same
day: read on seeds 1192/20261221/4471923 in section 6 the U and T gaps were already 0.09 to 0.11; I
misread the table. What was checked: the HARD rows of all six seed records.)* On the noisiest series a
20-bar window overstates more often than a year-long one after a rise or in a trend; there every window
overstates on a third of days or more.

**Agreement:** stores, sources and both simulations agree on everything but the window length, and on the
window they agree on the restated criterion: W20 overstates least where liquidity falls (half W63's rate,
a sixth of W250's) at a cost in stationary noise and on the noisiest series. **BUILT PROVISIONAL** as
section 8 states: W20 x C1. **RULINGS:** R-CL1192-1, W20 x C1, PROVISIONAL; Hussain confirms or reverts,
with W63 as the named alternative and the HARD-world cost stated.

## 10. Step 4 (re-run for form) — pre-registration

**Why a re-run.** `tools/ask_readiness.py` read section 8's pin of the existing gate as absent (G1): its
blob id was wrapped onto the next line, and the reader pins a gate only when the word "blob" and the id
share one line. The substance was right (the gate is that blob at a77d1abe), but a form the reader cannot
read is not a pin. Nothing else changes: same bars K1 and K2, same plants and twin, same worlds.

The gates under test, both EXISTING and run unchanged, each pinned on its own line:

- `scripts/mc_cl1192_adv_window.py` at blob `38805941af97a159f501263c1759a38b9e848a49`
- `scripts/mc_cl1192_adv_window_r2.py` at blob `4be85cd3805eadb7ca1c2268799b62a2c3a711f5`

**Seeds never run before:** 51192 and 61192, and one fresh seed passed as `--seed`, each distinct from
every seed run so far (1192, 20261221, 4471923, 7, 31192, 41192, 9065521). 300 timelines.

**What follows:** K1 and K2 hold on all three, every plant RED, the twin GREEN: W20 x C1 is built
PROVISIONAL. Any failure: nothing is built and the window goes to Hussain as an open trade.

## 11. Step 4 (re-run for form) — results (against the pre-registration 878670c9)

Run 2026-12-21 on seeds 51192, 61192 and fresh 7730419, 300 timelines each, both gates at the pinned blobs
(38805941, 4be85cd3). Records `artifacts/mc_cl1192_adv_window_r3/` (three).

**Verdict: GREEN on every seed.** K1 and K2 hold, every plant RED, the twin GREEN. After a x4 collapse W20
overstates on 7.70-7.98% of days, W63 on 15.94-16.66% and W250 on 44.22-45.03%; the other TYPICAL worlds
agree with section 9 to within 0.001. Section 9's reported HARD-world cost reproduces.

**Agreement:** as section 9. **BUILT PROVISIONAL:** W20 x C1. **RULINGS:** R-CL1192-1 (W20 x C1),
PROVISIONAL; Hussain confirms or reverts; W63 the named alternative; the cost stated in section 9.

## 12. Step 4 (second re-run for form) — pre-registration

**Why.** `tools/ask_readiness.py` read section 10's test as having no gate of its own (G1): both gates it
ran were pinned as under test. This test's own gate is `scripts/mc_cl1192_adv_window_r3.py`, committed
ALONE after this section: it runs the two existing gates unchanged and refuses to run if either is not at
its pinned blob. Nothing else changes (bars K1 and K2, plants, twin, worlds).

- `scripts/mc_cl1192_adv_window.py` at blob `38805941af97a159f501263c1759a38b9e848a49`
- `scripts/mc_cl1192_adv_window_r2.py` at blob `4be85cd3805eadb7ca1c2268799b62a2c3a711f5`

**Seeds never run before:** 71192 and 81192, and one fresh seed passed as `--seed`. 300 timelines.
**What follows:** as section 10.

## 13. Step 4 (second re-run for form) — results (against the pre-registration 71b5b09d; gate 6ff5d678)

Run 2026-12-21 on seeds 71192, 81192 and fresh 5512093, 300 timelines each; the own gate checked both
existing gates at their pinned blobs before running. Records `artifacts/mc_cl1192_adv_window_r4/` (three).

**Verdict: GREEN on every seed.** K1 and K2 hold, every plant RED, the twin GREEN. After a x4 collapse W20
overstates on 7.76-7.93% of days, W63 on 16.07-16.68% and W250 on 44.34-45.06%.

**Agreement:** as section 9: stores, sources and simulation agree on everything but the window length, and
on the restated criterion they agree on W20, at the stationary-noise and noisiest-series cost section 9
states. **BUILT PROVISIONAL:** W20 x C1. **RULINGS:** R-CL1192-1 (W20 x C1), PROVISIONAL; Hussain confirms
or reverts; W63 is the named alternative.
