# Joint signal replay: gain against loss, by L, on £10,000 at IBKR (2026-10-09)

Script: `scripts/mc_joint_signal_replay.py`. Output: `artifacts/joint_replay_2026-10-09/joint_replay.json` and `run.log`. Seed 20261009. Output sha1 `93418cad…`. Two 300-path runs gave byte-identical output (sha1 `90b04ecb…`). The input sha1s are in the JSON.

This is research. It decides nothing. L = 30% is ruled (addendum 665). Whether to change L is Hussain's decision.

## What was run (R1 provenance inline)

- **Signals.** The real rule is `run_specifications.SINGLE[family]` at the loop's pre-registered candidate `GRIDS[family][1]`, the one `judge_survivor` scores. It runs on cached daily closes with refresh=False, so there was no fetch. The `_ema` cache is cleared before and after every cell. Candidates:
  - AMD breakout N20/M10
  - AMD ma_cross N200 (price above SMA200; the pass row says `ma_cross`, not `ma_crossover`)
  - CHRW rsi_reversion 14/30/70
  - AIQUY divergence N20/vol21
  - CHFZAR and CHFSGD stretch N20/k2
  - ATEYY macd 12/26/9
- **Fills.** The decision is taken at bar i's close and filled at bar i+1's open. The open is adjusted on the OHLCV cache's own basis. Between 2026-09 and 2026-10-08 the OHLCV cache ends, so the few legs there fill at the close (counted in the JSON).
- **Holdout = the first-read split.** This is `holdout.boundary_for_dated` on each series as it stood on the earliest pass row's run_on (addendum 642). The split is **reproduced exactly (7/7) against the recorded `dev_n`** in `rejudge.json`.
  - Holdout starts: AMD 2017-09-29, CHRW 2019-10-01, CHFSGD 2020-04-03, AIQUY 2020-09-03, ATEYY 2020-09-21, CHFZAR 2021-03-26.
  - **Common joint holdout: 2021-03-26 to 2026-10-08.** That is 1,536 union-calendar days, about 5.5 years.
- **Sizing.** The ratified throttles are imported, not copied, from `scripts/mc_portfolio_risk_thresholds.py`:
  - `proposed_weights`: ERC on max(all-days, stress) correlation floored at 0, volatility budget L/2.165, gap budget, gross ≤ 1, and the economic floor with re-split.
  - Kelly: min(0.25, c(L)) × f\*. f\* comes from the development window with the mean divided by 1.45. **Kelly never binds** at any L.
  - The weights reproduce the ratified L=30 table to the pound: AIQUY £2,148, AMD £674 + £674, CHRW £1,695, CHFZAR £4,280, CHFSGD £0, ATEYY £0.
- **Costs.** `build_default_registry().resolve` leg by leg, at the committed notional, with the trade day's GBP/USD (dated) and the trade day's unadjusted share price.
  - Every schedule starts on or after 2026-09-11, so history is priced on each instrument's **earliest** schedule. This is declared.
  - The (size, price) interpolation grid is within 0.23 bps of the direct resolve.
- **Throttles in the engine:**
  - Hard stop at L from the high-water mark.
  - Tier-2 step cuts at ½L and ¾L, applied to open sleeves, with costs paid.
  - Breaker at 5σ_b/√252 × £10k. **Its action is my reading (E):** flatten at the close and no entries the next day.
- **Bootstrap.** Stationary (Politis-Romano) on the **joint** daily vector, so cross-strategy timing is kept. 5,000 paths of 3 and 5 years.
  - **The Politis-White block length is 2.77 days**, measured on the L=30 replay's book P&L (m̂=1, M=2). Per-strategy values are 1.0 to 2.5.
  - Daily P&L autocorrelation is negligible, so the rule picks short blocks. The block sensitivity below tests that directly.

## Per strategy, on its own holdout

Costs are at the L=30 size. Net Sharpe is annualised. Haircut means the gross mean is divided by 1.45.

| Strategy | Trades | Win | Avg win | Avg loss | Net SR | Net SR, haircut | In market | Instrument B&H/yr | Drift share of gross | Full-history net SR |
|---|---|---|---|---|---|---|---|---|---|---|
| AMD breakout | 45 | 58% | +20.2% | −8.0% | 1.03 | 0.71 | 44% | +53.8% | 66% | 0.70 |
| AMD ma_cross | 31 | 29% | +41.9% | −4.2% | 0.93 | 0.64 | 72% | +53.8% | **94%** | 0.60 |
| CHRW rsi_reversion | 22 | 86% | +7.6% | −6.8% | 0.92 | 0.63 | 44% | +10.0% | 34% | 0.86 |
| AIQUY divergence | 25 | 72% | +3.1% | −1.7% | 0.83 | 0.55 | 16% | +7.0% | 18% | 0.52 |
| CHFZAR stretch | 37 | 68% | +1.6% | −1.2% | 0.68 | 0.37 | 29% | +4.1% | 23% | 0.62 |
| CHFSGD stretch (dropped) | 42 | 38% | +0.8% | −0.8% | **−0.44** | −0.56 | 30% | +0.5% | — | 0.02 |
| ATEYY macd (dropped) | 60 | 57% | +12.8% | −6.9% | 1.20 | 0.77 | 52% | +66.4% | 66% | 0.54 |

- **The economic floor drops CHFSGD and ATEYY at every L.** ATEYY costs about 62 bps per round trip at size because of its spread. CHFSGD's holdout is net-negative anyway.
- **Most of AMD's gain is AMD going up.** "Drift share" is the instrument's own mean daily return times the days held, divided by the strategy's gross. AMD ma_cross is in the market 72% of the time and 94% of its gross is AMD's drift.

## The gain-against-loss table: £10,000, base case

Median £/yr is (ending − 10k)/years, median across paths. DD is drawdown from the peak. UW is time under water. Calmar is median CAGR over median maxDD. Marginal is the extra median £/yr per extra £ of p95 drawdown going to the next L.

### 3 years, 5,000 paths

| L | Median £/yr | Mean £/yr | p5 end | p25 | p50 | p75 | p95 | P(end<10k) | P(DD>10%) | P(DD>20%) | P(DD>30%) | P(DD>L) | Median maxDD £ | p95 maxDD £ | UW | Longest UW, days (med/p95) | P(stop) | Avg deployed | Funded | Calmar | Marginal £/£ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10% | 370 | 375 | 10,464 | 10,827 | 11,110 | 11,406 | 11,844 | 0.1% | 0.0% | 0 | 0 | 0 | 202 | 349 | 85% | 153/360 | 0 | £984 (9%) | 5 | 1.88 | 1.19 |
| 15% | 583 | 591 | 10,745 | 11,305 | 11,747 | 12,216 | 12,919 | 0.1% | 0.0% | 0 | 0 | 0 | 306 | 527 | 85% | 150/352 | 0 | £1,514 (14%) | 5 | 1.98 | 1.16 |
| 20% | 804 | 819 | 11,024 | 11,795 | 12,410 | 13,070 | 14,067 | 0.1% | 0.1% | 0 | 0 | 0 | 417 | 718 | 85% | 147/349 | 0 | £2,071 (19%) | 5 | 2.03 | 1.16 |
| 25% | 1,035 | 1,058 | 11,318 | 12,302 | 13,103 | 13,969 | 15,312 | 0.0% | 0.8% | 0 | 0 | 0 | 533 | 918 | 85% | 146/347 | 0 | £2,655 (23%) | 5 | 2.07 | 1.13 |
| **30%** | **1,276** | 1,308 | **11,609** | 12,825 | 13,825 | 14,918 | 16,638 | **0.0%** | 3.0% | 0 | 0 | 0 | 656 | **1,130** | 85% | 146/345 | 0 | £3,269 (28%) | 5 | 2.10 | 1.07 |
| 40% † | 1,359 | 1,395 | 11,707 | 13,004 | 14,074 | 15,249 | 17,107 | 0.0% | 4.2% | 0 | 0 | 0 | 701 | 1,207 | 85% | 146/345 | 0 | £3,481 (29%) | 5 | 2.11 | — |
| 50% † | 1,359 | 1,395 | 11,707 | 13,004 | 14,074 | 15,249 | 17,107 | 0.0% | 4.2% | 0 | 0 | 0 | 701 | 1,207 | 85% | 146/345 | 0 | £3,481 (29%) | 5 | 2.11 | — |

### 5 years, 5,000 paths

| L | Median £/yr | p5 end | p25 | p50 | p75 | p95 | P(end<10k) | P(DD>10%) | P(DD>20%) | p95 maxDD £ | Calmar | Marginal £/£ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10% | 401 | 11,059 | 11,605 | 12,006 | 12,420 | 13,037 | 0 | 0 | 0 | 409 | 1.69 | 1.08 |
| 15% | 645 | 11,700 | 12,569 | 13,222 | 13,905 | 14,942 | 0 | 0 | 0 | 634 | 1.77 | 1.03 |
| 20% | 909 | 12,368 | 13,601 | 14,543 | 15,543 | 17,091 | 0 | 0.5% | 0 | 890 | 1.83 | 0.99 |
| 25% | 1,195 | 13,069 | 14,707 | 15,974 | 17,351 | 19,503 | 0 | 2.2% | 0 | 1,178 | 1.86 | 0.97 |
| **30%** | **1,507** | **13,795** | 15,872 | 17,531 | 19,317 | 22,142 | 0 | 6.7% | 0 | **1,498** | 1.90 | 0.87 |
| 40% † | 1,616 | 14,047 | 16,284 | 18,080 | 20,026 | 23,199 | 0 | 8.4% | 0.1% | 1,625 | 1.91 | — |
| 50% † | 1,616 | 14,047 | 16,284 | 18,080 | 20,026 | 23,200 | 0 | 8.4% | 0.1% | 1,625 | 1.91 | — |

**† The no-leverage cap binds.**
- Gross with every position open reaches 100% at L ≈ 31.7%.
- At 40% and 50% the weights are identical: about £712 each on the two AMD cells, £1,790 CHRW, £2,268 AIQUY, £4,519 CHFZAR.
- Going from 30% to 40% buys about +£83 a year. Going from 40% to 50% buys exactly nothing. The only thing that differs is the breaker's size.
- In the 5-year runs, the hard stop and P(DD > L) are 0.000 at every L, and so is P(DD > 30%).

### Straight historical replay, joint book, common holdout 2021-03-26 to 2026-10-08

| L | End £ | Max DD | Avg deployed |
|---|---|---|---|
| 10% | 12,399 | 2.9% | £1,075 |
| 20% | 15,516 | 5.6% | £2,382 |
| 30% | **19,295** | **8.2% (£932)** | £3,966 |
| 40–50% | 20,001 | 8.6% | £4,262 |

At L=30 the replay ends on £19,295 (+£9,295) and never trips the stop or the half-L step.
- **By year:** 2021 +1,318; **2022 −325**; 2023 +1,842; 2024 +553; 2025 +2,842; 2026 to date +3,066.
- **By strategy:** CHRW £2,806; AMD breakout £2,039; AMD ma_cross £2,035; CHFZAR £1,230; AIQUY £1,186.

The full-history replay (2004–2026) is labelled IN-SAMPLE, because the development windows were used to select these cells. It runs £10k to £55.6k at L=30 with a max DD of 9.4%. Its losing years are 2008 (−£196), 2014 (−£1) and 2022 (−£1,592).

## Pessimistic arm: gross mean ÷ 1.45 (the reused-holdout haircut)

| L | 3y median £/yr | 3y p5 end | 3y P(end<10k) | 3y p95 maxDD £ | 5y median £/yr | 5y p5 end | 5y P(end<10k) | 5y p95 maxDD £ | Calmar (3y) |
|---|---|---|---|---|---|---|---|---|---|
| 10% | 233 | 10,067 | 3.3% | 447 | 250 | 10,347 | 1.4% | 528 | 0.96 |
| 15% | 368 | 10,149 | 3.0% | 663 | 401 | 10,604 | 1.1% | 800 | 1.03 |
| 20% | 506 | 10,227 | 2.7% | 891 | 560 | 10,851 | 1.0% | 1,098 | 1.06 |
| 25% | 647 | 10,296 | 2.5% | 1,127 | 726 | 11,104 | 0.8% | 1,402 | 1.09 |
| **30%** | **791** | **10,366** | **2.4%** | **1,366** | **901** | 11,352 | 0.8% | **1,752** | 1.10 |
| 40/50% † | 841 | 10,395 | 2.2% | 1,449 | 961 | 11,483 | 0.6% | 1,880 | 1.11 |

- Haircut replay at L=30: £15,517, max DD 9.8%. 2022 is −£621 and 2024 is +£46.
- Marginal £ gained per extra £ of p95 drawdown is about 0.6 up to 30%, and nothing past the cap.

## Break tests (L = 30%, 3 years, 5,000 paths, unless stated)

Each entry gives median £/yr, then p5 end, then p95 maxDD. Base: £1,276 · £11,609 · £1,130.

1. **The holdout was reused, which is the main limit.** These seven cells were selected because their holdout passed. The pessimistic arm above is the answer to that. It is a haircut, not a fresh test: there is no unread data. The only never-read data is about 1 to 6 weeks after each first read.
2. **Block length: not sensitive.**
   - 1 day: 1,249 · 11,429 · 1,246
   - 5 days: 1,289 · 11,549 · 1,134
   - 20 days: 1,317 · 11,507 · 1,245
   - 60 days: 1,318 · 11,536 · 1,256
   - 120 days: 1,317 · 11,726 · 1,235
3. **Leave one out, with weights re-solved.**
   - The best contributor is CHRW (£2,806 in the replay). Dropping it gives 1,038 · 11,005 · 1,210 (−19%), and the replay ends on £17,322.
   - Dropping AMD breakout gives 1,182. Dropping AMD ma_cross gives 1,213. Dropping CHFZAR gives 1,205.
   - Dropping AIQUY gives 1,314, slightly higher, because its budget goes to the others.
   - No single strategy carries the result.
4. **CHFZAR date shift.**
   - Direct check: CHFZAR's daily close matches the previous date's last 15m close on 907 of 1,612 days, against 220 on the same date. CHFSGD is 1,511 against 436. This confirms the one-bar-late dating.
   - With CHFZAR re-dated one bar earlier: L=30 gives 1,267 · 11,601 · 1,087 (base 1,276), and the replay ends on £19,292 (base £19,295). L=10 and L=50 move by about 1%. **Immaterial.**
5. **Cost at 2× registry.** The same 5 cells are funded at every L. L=30 gives 1,145 · 11,268 · 1,175 (−10%), and the replay ends on £18,291. At L=10 it gives 352 (−5%).
6. **Edge haircut: the pessimistic arm above.** Stacked with 2× cost: L=30 gives 671 · **£10,031** · 1,448, with **P(end<10k) 4.6%**. At L=10 it gives 228 and 5.1%.
7. **Single trade.** Removing each strategy's best holdout trade, one at a time, costs at most 9% (AMD breakout's 2026-04-08 to 06-11 trade: 1,164). **No single-trade dependence.**
8. **Single year.** Removing the best year (2026) from the pool gives 1,051 · 11,119 · 1,117 (−18%). The replay without 2026 ends on £16,229. 2022, the bad year, stays in.
9. **Market drift removed** (each instrument's mean daily return subtracted on held days, so only timing earns): **this is the largest effect.**
   - L=30: 610 · **£9,887** · 1,500, with **P(end<10k) 6.4%**. The replay ends on £14,238 with max DD 10.1%.
   - L=10: 178 and 8.2%.
   - **About half the base-case gain is these instruments rising (AMD above all) while the long-only rules held them.** That is real money if the market keeps rising. It is not the strategies' edge.
10. **Full-history pool** (2004+, includes 2008 and 2020, partly in-sample): L=30 gives 1,034 · 10,794 · 1,421, with P(end<10k) 1.2%.
11. **Other variants.**
    - T-R6 ramp (25% → 50% → 100%): L=30 gives 968 · 11,152 · 1,007.
    - Grossman-Zhou melt on entries: 1,210.
    - GBP-translated US-equity returns (unhedged): 1,264.
    - No Kelly cap: identical, because it never binds.
12. **Hard stop and P(DD > L) are 0.000 in every arm at every L.** The worst p95 drawdown in any arm is £1,880, about 19% of the bankroll, in the 5-year haircut at 40/50%. How often the ½L step (15% at L=30) is crossed was not tabulated. P(DD>20%) is at most 0.5% in any arm.

## What the evidence says about L (graded)

- **More than 30%: buys almost nothing (D, measured).** The binding constraint at L=30 is not the loss limit. It is the no-leverage cap, which binds at about 31.7%. Above it the weights cannot grow. 40% adds about £80–110 a year (3y and 5y). 50% adds exactly nothing more. Raising L would change only where the stop and step-cuts sit, and the book never comes near them.
- **Less than 30%: costs gain about in proportion, and saves drawdown about in proportion (D).** Gain per £ of worst-case drawdown is flat across 10–30%:
  - Calmar is 1.9 to 2.1 in the base case and 1.0 to 1.1 haircut.
  - The marginal is about 1.1 £/£ base and 0.6 haircut.
  - There is no "sweet spot" below 30% where risk falls faster than return.
- **At 30%, the realised risk is far below the stated tolerance.**
  - Median max drawdown is about £650–900. p95 is about £1,100–1,750 across the base and haircut arms (3y/5y).
  - The hard stop at £3,000 is never hit.
  - Average capital deployed is about £3,300, because the strategies are in the market only part of the time.
  - Stating 30% does not mean expecting to lose 30%. It sets the sizing scale, and the cap ends it at about 32%.
- **Grade of the gains themselves: weak.**
  - Every gain figure rests on one reused holdout (5.5 years, joint).
  - About half of it is market drift on long-only equity rules.
  - In the most pessimistic stack (haircut + 2× cost, or drift removed), the median at L=30 is about £610–670 a year, and **about 1 path in 16 to 22 ends below £10,000 after 3 years**.
  - Even then the p95 drawdown is about £1,450–1,500, still half of the £3,000 stop.
- **Reading: the evidence favours keeping 30%.** It neither supports nor needs more: more buys nothing without leverage, and leverage is ruled out. Going lower only scales gains and losses down together. If the gain figures are the worry, the lever is evidence (the forward record), not L. Whether to change L remains Hussain's decision.

## Limits (all stated, none closed here)

1. **Reused holdout** (above). The haircut is a prior (1.45, D from an earlier break-test), not a fresh measurement.
2. **Drift.** Long-only rules on AMD (+54%/yr over the holdout) carry AMD's bull run. The drift-removed arm is the edge-only view.
3. **Sizing uses 2016–2026 volatility, correlation and gaps**, which overlap the holdout. This is the deploy-today choice; parameters known only at the holdout start would differ.
4. **Costs.** Every historical trade is priced on schedules that started in 2026-09 (registry interim/UNMEASURED). The CHFZAR registry has v1 then v2 (from 09-29); history uses v1. FX P&L is converted at par to GBP (second-order term ignored). US-equity FX translation was tested and is immaterial. Margin interest on a USD debit is not modelled.
5. **Fills.** Next-open fills use adjusted daily opens. There is no intraday slippage beyond the registry spread. The legs after the OHLCV cache's end (2026-09 to 10) fill at the close.
6. **Engine choices (E).**
   - The breaker's action: flatten and skip the next day.
   - Cuts happen at the close.
   - Sleeves are sized at each real entry and kept through flat spells, so a bootstrap block that starts mid-trade is traded at the sleeve size. Costs fall on real legs only, and the replay is unaffected.
   - The R-CL-16 per-strategy stop-out is not modelled. The T-R6 ramp is a break-test only.
7. **Bootstrap.** It resamples a 5.5-year window that contains one bad year (2022) and no 2008 or 2020-style crash. The full-history pool is the partial check. The bootstrap cannot produce a day worse than the worst in its pool, and the ratified break-test's forced 2× worst-day shock is not repeated here.
8. **Live inputs.** The cache is live, and the input sha1s are recorded at the end of the run. MXNZAR is excluded (VOID, addendum 665). CHFSGD and ATEYY are dropped by the floor at every L.
