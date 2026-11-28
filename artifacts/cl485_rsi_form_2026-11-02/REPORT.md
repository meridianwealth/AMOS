# CL-485: which RSI is better, Wilder's or Cutler's? (research only, session prod-c5, 2026-11-02)

## Answer in plain terms
For `rsi_reversion`, the family CL-485 is about, **neither form is better.** On 212 instruments the two forms earn the same risk-adjusted return within noise. What they really differ in is speed. With the same 30/70-style lines, Wilder's smoother RSI reaches the lines far less often: it trades 2 to 7 times less and holds 2 to 6 times longer.
- For our grid, Cutler's form is the more useful version. More of its cells trade often enough to be judged, and the family's judged record, including its one paper strategy, was built on it.
- So keep Cutler's form and correct the docstring. That is option (b). I do **not** recommend admitting a Wilder variant of `rsi_reversion`, because the data give it no edge to justify a slot in the theme.
- For `rsi2_trend`, the new family, Wilder's form (already shipped) is the better choice net of cost. The reason is that it trades less, not that it times better: before costs the two are equal.

## 1. Literature (graded; full quotes in `cl485_literature.md` beside this folder)
- **Wilder's form is the documented standard.**
  - StockCharts gives the seed and the smoothing, and says a formula "will need at least 250 data points to replicate our RSI numbers" [B]. That is the known start-point sensitivity.
  - Connors Research (Connors, Alvarez & Radtke 2012, *An Introduction to ConnorsRSI*) states that its RSI parts "utilize the Relative Strength Index (RSI) calculations developed by Welles Wilder", including the "replace 13 with N-1" smoothing [A]. The 2008 book was not readable here. That its RSI(2) is Wilder's is reported consistently, but only at grade C.
- **Cutler's form exists to remove that start-point dependence.** Its source is Wikipedia citing Aspen Graphics, and Cutler's own publication was not found [C]. TC2000's plain "RSI" is the simple-average form and its "Wilder's RSI" is the smoothed one [B]: vendors disagree on which form the word "RSI" means.
- **No published head-to-head comparison of the two forms' trading quality exists that we could find** [stated absence; the search is on record].
  - The one peer-reviewed profitability study whose formula we could read, Chong, Ng & Liew (2014, MPRA 54149), used **Cutler's** simple-sum form and found RSI(14) 30/70 profitable on the Dow after costs [A].
  - Wong, Manzur & Chew (2003) do not state their form [A, abstract only].
- **Against.** McLean & Pontiff (2016, JF) find a 58% decay after publication [A, applied here by inference]. Price Action Lab (2018) found RSI rules negative on GLD after 2014 [C]. One forum post claims the two forms "matched in nearly all cases" [C], which our data refute at every n.

## 2. Our data (pre-registered; `preregistration.md`, sha1 0564653c…, hashed before any return was computed)
**Set-up.**
- Every instrument with a daily `rsi_reversion` judged row: 212 in all, 158 of them equities for `rsi2_trend`.
- All 9 + 4 grid configurations, run through the shipped `single_returns`.
- **Development window only.** Each series is cut at the loops' own 25% boundary before any rule sees it, so no holdout bar is ever loaded.
- Costs are chosen a priori and charged equally in both arms: 20 bps round trip for equities, 5 for fx, 50 for crypto.
- The Wilder arm matches the shipped `_wilder_rsi` exactly at n = 7, 14 and 21 on every instrument.
- **Decision rule:** a form is better only if the family-level Sharpe difference has a 95% block-bootstrap interval (21-day blocks, 2,000 resamples) excluding 0 on both seeds, |D| ≥ 0.10, and 2/3 of the configurations agree.

| Family | Net SR Wilder / Cutler | D (net) | 95% interval, seed 20261102 / 41 | D (gross) | Verdict |
|---|---|---|---|---|---|
| rsi_reversion (1,908 cells) | 0.49 / 0.43 | +0.06 | [−0.09, +0.18] / [−0.10, +0.18] | +0.04 | **NEITHER DOMINATES** |
| rsi2_trend (632 cells) | 0.92 / 0.68 | +0.24 | [+0.08, +0.41] / [+0.08, +0.42] | −0.03 | **WILDER BETTER, net only** |

### rsi_reversion per configuration (net D ± se; trades over the dev window, mean per cell)

| Config | D net ± se | Cells passing, W / C | Trades, W / C | Bars disagreeing |
|---|---|---|---|---|
| 7, 20/80 | −0.01 ± 0.12 | 20 / 57 | 26 / 106 | 36% |
| 7, 30/70 | +0.15 ± 0.09 | 52 / 57 | 75 / 174 | 27% |
| 7, 35/65 | +0.11 ± 0.08 | 60 / 64 | 111 / 215 | 22% |
| 14, 20/80 | +0.02 ± 0.14 | 0 / 7 | 3 / 23 | 40% |
| 14, 30/70 (the live pass's) | −0.11 ± 0.11 | 0 / 49 | 19 / 62 | 32% |
| 14, 35/65 | +0.03 ± 0.10 | 40 / 52 | 36 / 88 | 27% |
| 21, 20/80 | −0.14 ± 0.14 | 0 / 0 | 1 / 7 | 36% |
| 21, 30/70 | +0.20 ± 0.10 | 0 / 15 | 7 / 28 | 34% |
| 21, 35/65 | −0.04 ± 0.10 | 0 / 46 | 16 / 48 | 30% |

- **The pass proxy reads Cutler 347 and Wilder 172**, where a pass is t ≥ 1.96 and ≥ 30 trades. The gap is the 30-trade floor: Wilder's cells mostly cannot reach it at these lines. That is a statement about trade frequency, not quality.
- **The live pass's cell** (CHRW.US, 14/30/70, dev window):

  | Form | Trades | t |
  |---|---|---|
  | Cutler | 64 | 3.44 |
  | Wilder | 19 | 2.22 |

  Positions differ on 35% of bars.

### rsi2_trend per configuration

| Config | D net | 95% interval | Trades, W / C |
|---|---|---|---|
| 200 / 10 | +0.31 | [+0.15, +0.50] | 149 / 397 |
| 200 / 5 | +0.39 | [+0.19, +0.61] | 78 / 382 |
| off / 10 | +0.09 | [−0.06, +0.24] | 255 / 599 |
| off / 5 | +0.16 | [−0.03, +0.37] | 148 / 578 |

Holds are 3 to 4 days in both forms. Cutler's RSI(2) sees exactly two changes, so it falls under 10 far more often.

## 3. Cost of each option
**(a) Switch `r_rsi` to Wilder's form in place.**
- **It re-labels the record.**
  - 456 judged failure rows (all intervals) and 1 pass.
  - 9,968 KC4 trial registrations: 4,112 sweep variants, 2,980 episodes and 2,876 pilot adjustments, all judged on Cutler's form under the name `rsi_reversion`.
- **It silently changes a paper strategy.**
  - The tester replays the family through `rs.SINGLE["rsi_reversion"]` (`adaptive_apex/testing/t0_parity.py` `_rule_signals`).
  - S-BG-11265 (CHRW.US, holding at T1, 1 fill) would start trading Wilder's indicator: about 70% fewer trades, positions different on 35% of bars, and a lower development t.
  - That would be a strategy no gate ever judged.
- **CL-140 then blocks the re-judgement.** The cell key is (instrument, family, interval).
  - Ruling 643 (1) forbids re-judging the passed CHRW cell on held-out data.
  - Under 642 / 643 (2), a re-read of a failed cell cannot grant a pass until its window rolls forward a MinTRL block.
  - So the switched family could not be honestly judged on any existing cell for a long time.
- **Net:** the costliest option, and the data give no gain for it.

**(b) Keep Cutler's form and correct the docstring.** The family stays what it was judged as. Wilder's form could enter only as a new variant by dated admission, one more against the theme's closed set (cap 8, CL-254). On the evidence above, I recommend not spending that slot.

## 4. Recommendation, break test, honest limit
**Recommendation.**
1. (b): `r_rsi` is Cutler's RSI. Its docstring is corrected by strike to say so and to cite Cutler's data-length independence as the reason.
2. No Wilder variant of `rsi_reversion` is admitted.
3. `rsi2_trend` keeps Wilder's form, as published and as measured.

**Break test.**
- **Cost assumption.** Gross, `rsi_reversion`'s D is +0.04 with an interval spanning 0, so the "neither" reading does not depend on costs.
- **Correlated instruments.** The bootstrap resamples whole dates across all instruments, so cross-correlation is in the interval.
- **Multiplicity.** The decision is one family-level test; the configurations are reported, not selected.
- **Selection.** Both arms use the identical instrument set.
- **What would flip it:** a configuration-level win that held up. The best, 21/30/70 at +0.20 (se 0.10), is 1 of 9, with Wilder trading 7 times in about 20 years, so it fails the 2/3 rule and the 30-trade floor.
- **The rsi2_trend "Wilder better" verdict is turnover.** Gross is equal, so it survives only where costs are real. That is the live case, but the size of the advantage moves with the cost charged.

**Honest limits.**
- The pass proxy is not the judge's eight doors, the SPA door or the holdout.
- One fixed cost per asset class, not the registry's per-instrument charge.
- The 25% cut is the loops' arithmetic, not each cell's own reservation.
- The development data overlap the windows the family was originally judged on, so this is a comparison, not an estimate of edge.

**Side finding, reported, not fixed.** The shipped `_wilder_rsi` seeds 50·n bars back. On AUDZAR.FOREX and CADZAR.FOREX, a 144-day run of unchanged closes (2006) is longer than RSI(2)'s 100-bar seed, so the shipped value differs from full-history Wilder by up to 42 RSI points on 69 bars. This is Wilder's start-point dependence, live.
- It touches no current cell: `rsi2_trend` is equity-only, and no equity in the set showed it.
- It would matter only if the scope widened or an equity carried a long stale run. The data gate's staleness checks are the guard. It is the assistant's call whether it is a fault row.
