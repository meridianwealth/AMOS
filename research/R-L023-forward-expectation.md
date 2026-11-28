# R-L02-3 — what must a pass clear at creation, and what should T1's forward judge EXPECT?

Session A7, worktree wt-A7, 2026-11-16. Research and a proposal only; nothing is built. Hussain sent R-L02-3 back
(ledger 4635c462): *"reearch on this properly. I would stick to a mean figure based on all backtests but i can be
wrong. do an extensive research and then propose a strategy"*. Method: his four steps. Companion note:
`research/R-L02-replay-walkforward-wiring.md` (R-L02-1 and R-L02-2 ratified, built by A2 under CL-721).

## 1. The figures a pass carries (measured, live stores, read only)

A creation pass carries, or will carry once R-L02-1 is wired:
- **dev**: the development Sharpe of the variant chosen on it. In-sample and selected.
- **holdout**: the judge's one look at the held-out 25%. Out-of-sample, but the pass is SELECTED on it (dev > bar
  and held-out t > 1.65).
- **replay**: the live paper engine over the same held-out bars. Same noise as the holdout, minus what the judge's
  same-bar convention earns that the engine does not.
- **walk-forward folds**: inside dev, with parameters chosen on all of dev, so in-sample.
- **full-history replay**: dev and holdout pooled. In-sample, and it CONTAINS the holdout.

Today's pass rows (`bg_passes.jsonl`) store none of the Sharpe figures for the older passes, only the creation
score and g3; they must be recomputed. The T1 record is THIN:
- 12 creation strategies have a paper Sharpe, over a median of 27 bars, so the standard error of an annual Sharpe
  is about 3.1.
- Against realised T1 Sharpe, the backtest holdout's Spearman is 0.10 (p = 0.75) and the replay's is -0.43
  (p = 0.16). Neither can be read.
- The 34 HOLD rows have 8 to 16 bars.

## 2. Step 1, the candidates break-tested

| Candidate | Where it breaks |
|---|---|
| **Hussain's: the mean of every backtest** | (a) It mixes IN-SAMPLE figures (dev, the folds, full history) with out-of-sample ones. (b) The figures are not independent: dev, folds and full history share the dev noise, and holdout, replay and full history share the held-out noise, so dev is counted about 2.75 times. (c) The full history contains the holdout. (d) EVERY figure carries the selection: the pass was chosen because they were high. (e) Four of the five are in the judge's convention, not the engine's. A plain mean inherits all five. |
| **Mine, R-L02's: the replay alone** | Right convention and out-of-sample, but still SELECTED (the pass needed a high holdout, and the replay shares its noise). It also throws away the development data, so it RANKS passes worse. |
| Holdout alone | Selected and in the wrong convention. |
| Minimum or a lower quantile | A crude haircut whose size depends on how many figures there are and how correlated they are, not on the evidence. |
| Inverse-variance weights (Bates and Granger, variance-only) | The weights assume independent, unbiased forecasts. Here they are correlated and all biased upward by selection, so the weights favour the most in-sample figures. |
| Deflated Sharpe (Bailey and Lopez de Prado) | Corrects dev for the number of trials, but not the holdout selection or the convention. |
| 50% haircut | One fixed number. The literature itself says the right haircut depends on the Sharpe and the number of tests. |
| **Empirical-Bayes shrinkage (credibility)** | Needs a prior fitted on EVERY judged cell, failures included, BEFORE selection. That exists only once the replay shadow is wired (R-L02-1). |

## 3. Step 2, research at the breaks, graded (sources re-read 2026-11-16)

| Source | Grade | Finding, as read | Bears on |
|---|---|---|---|
| McLean & Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?", *J. Finance* 71(1); abstract read from the paper | A | *"Portfolio returns are 26% lower out-of-sample and 58% lower post-publication. The out-of-sample decline is an upper bound estimate of data mining effects."* And: *"Post-publication declines are greater for predictors with higher in-sample returns."* | Forward performance is LOWER than the backtest, and lower in proportion to how high the backtest was. That is shrinkage toward a prior, not a fixed cut |
| Smith & Wallis (2009), "A Simple Explanation of the Forecast Combination Puzzle", *Oxford Bull. Econ. Stat.* 71(3) | A | Simple averages beat fitted weights because estimating the weights adds error | **For Hussain's mean:** averaging is right, and fitted weights are not. But it assumes UNBIASED forecasts. Ours are all biased by selection, and averaging biased forecasts keeps the bias |
| Claeskens, Magnus, Vasnev & Wang (2016), *Int. J. Forecasting* (as cited by the review above) | A | Estimated weights make the combination biased and noisier | Same |
| Bates & Granger (1969); Timmermann (2006), "Forecast Combinations", *Handbook of Economic Forecasting* | A | Optimal weights use the error covariance. Sources differ on whether Bates and Granger's practical weights ignore it | The correlation break (b) |
| Efron (2011), "Tweedie's formula and selection bias", *JASA* 106 | A | The posterior mean, with the prior fitted on all cases before selection, corrects selection bias automatically | Why the shrinkage must use the prior fitted on every judged cell |
| van Zwet & Gelman (2022), *American Statistician* 76(1); van Zwet, Schwab & Senn (2021, Cochrane data) | A | Trials that just reach significance overstate the effect about 1.7 times, and shrinkage with an SE-scaled prior fitted to the field gives better error and coverage | The clinical trial-to-practice analogue of creation-to-T1 |
| Buhlmann credibility (Buhlmann & Gisler 2005; Tse, *Nonlife Actuarial Models*) | A (textbook) | Credibility weight Z = between-variance / (between-variance + within-variance/n), the minimum-MSE linear predictor | The same estimator in insurance terms: Z grows with the evidence |
| Harvey & Liu (2015), "Backtesting", *J. Portfolio Management* | A | The haircut is not a flat 50%. It is large below a Sharpe of 0.4 and at most 25% above 1.0, from a multiple-testing adjustment | Against the flat haircut |
| Bailey & Lopez de Prado (2014), "The Deflated Sharpe Ratio" | A | The benchmark is the expected maximum over N trials | The DEFLATED candidate |
| Suhonen, Lennkh & Perez (2017), *J. Portfolio Management* | B (bank practitioners; the banks sell these products) | Median Sharpe 1.20 backtest against 0.31 live across 215 products, about a 73% haircut; 18 of 215 matched their backtest | The size of the gap in practice |
| Wiecki, Campbell, Lent & Stauth (2016), "All that glitters is not gold" | B (Quantopian sold its platform) | In-sample Sharpe explained about 1 to 2% of out-of-sample (R² 0.01 to 0.02, as summarised) | Why no candidate RANKS well, and why T1's record cannot separate them yet |

**The source that argues the other way, taken seriously:** Smith and Wallis's equal-weight result is the strongest
case for Hussain's mean, and it is right about weights. The breaks above are about BIAS (selection, convention),
which a combination cannot average away.

## 4. Step 3, refined

Two refinements came out of the breaks, and the second came out of run 1:
- **EB_REPLAY**: the replay shrunk to its posterior mean under a prior fitted on every judged cell.
- **EB_HC, Hussain's mean refined**: every test is first converted to the live engine's convention by the gap the
  replay MEASURES on the same bars (holdout minus replay, per pass). The five are then averaged and the average is
  shrunk the same way. This keeps his all-tests average and removes its two faults (selection, convention).

## 5. Step 4, the pre-registered simulation

`scripts/mc_rl023_forward_expectation.py` (R24 literal in the script, 20,000 cells a world). The criterion was
written in the script before each run.
- **Worlds:** MAIN; SPARSE (fewer real edges); NOBOUNCE (no convention gap); DECAY (the real edge halves going
  forward).
- **Judge:** dev > 1.0 and held-out t > 1.65.
- **Target:** each pass's TRUE forward engine Sharpe.

**Run 1** (seeds 7, 11, 739936; `artifacts/mc_rl023_forward_expectation/mc_rl023_2026-11-16.json`).
- MAIN RMSE on seed 7: EB_REPLAY 0.456, EB_H 0.509, DEFLATED 0.630, HAIRCUT50 0.716, MIN 0.980, IVW 1.219,
  **H_MEAN 1.315**, REPLAY 1.532, OOS_MEAN 1.642, HOLDOUT 1.762.
- **Winner EB_REPLAY on every seed. H_MEAN ranks 7th of 10 on every seed: LOSE**, by the pre-registered rule.
- H_MEAN's bias on passes is +1.25 Sharpe. Shrunk, as EB_H, it is second, and FIRST in NOBOUNCE (0.42 against
  0.53).
- In ranking passes, H_MEAN beats the replay (Spearman 0.45 against 0.28): the dev data carries information.

**Run 2, the refinement, a counted second trial on fresh seeds** (101, 103, 739937;
`artifacts/mc_rl023_forward_expectation/mc_rl023_refined_2026-11-16.json`). The criterion: EB_HC wins iff its MAIN
RMSE is no worse than EB_REPLAY's AND its Spearman is at least H_MEAN's less 0.02, on every seed.
- **EB_HC WINS on all three seeds.**
- MAIN RMSE: EB_HC 0.423 / 0.423 / 0.432, against EB_REPLAY 0.464 / 0.441 / 0.480 and H_MEAN 1.32 to 1.34.
- Spearman: EB_HC 0.45 / 0.47 / 0.45, against H_MEAN 0.42 / 0.42 / 0.44.
- **Its weak world is DECAY:** EB_REPLAY's level is closer (about 0.25 against 0.35 to 0.37). No figure can see a
  decay that has not happened yet.

**How far T1 can check this:** in simulation, the realised Spearman of the best candidate against 250 forward bars
is at most 0.15, and against 50 bars at most 0.10. With 12 strategies at a median of 27 bars, our T1 record cannot
tell these candidates apart and will not for over a year. The choice rests on the simulation and the A-grade
literature, and that is said here so nobody reads T1 as having confirmed it.

## 6. The proposal: ONE strategy

**T1's forward judge EXPECTS each pass's EB_HC:** the mean of ALL its backtests (Hussain's idea, kept), each first
converted to the live engine's convention by the replay's measured gap, then shrunk toward the estate's prior by
credibility weight Z.
- **The prior:** fitted on EVERY judged cell, passes and failures, from the replay shadow R-L02-1 is building.
- **Z:** recomputed as cells accrue, Buhlmann's minimum-MSE weight.

**At creation, nothing new is gated now.** A pass still clears what it clears today. Its EB_HC is RECORDED on the
judged row, and a gate "EB_HC above a material bar" is a later ruling, earned in shadow. The simulation's
admit-if-positive gate removed nothing (every candidate's precision was 0.95 and its recall 1.0 at a threshold of
0): a gate at zero is idle, and a non-zero bar is a NEW NUMBER in a decision path, so it is Hussain's.

**His hypothesis, named:**
- As literally stated (a plain mean), it LOSES: 7th of 10 on every seed, with a +1.25 bias.
- Its core, averaging every test, is RIGHT and SURVIVES into the winner. Unshrunk, it is too optimistic; in the
  backtest convention, it pays the reversion families for a bounce the account cannot trade.

**What it would say of today's six reversion passes:** it cannot be computed yet, because the prior needs the
replay shadow on every judged cell. The direction is measured: PSO's and CHFSGD's gaps (0.26 and 0.33 Sharpe) come
off every figure before averaging.

## 7. The seven-item break-test

- **Reused holdout:** the estimator uses the holdout and its replay once, in the judge's act (R-L02-1). Nothing
  re-reads.
- **Hindsight labels:** truth in the simulation is the generator's. On real data, no label is used.
- **Small N per cell:** 12 T1 strategies at about 27 bars. Stated, and not leaned on.
- **Uncounted trials:** two runs, both counted. Run 2 was pre-registered after run 1, on fresh seeds.
- **Cost differences:** the convention gap IS the fill-cost difference, and it is measured per pass.
- **A settled ruling it re-opens:** none. Addendum 620 (folds not a door) stands, and the folds only feed an
  expectation. R-L02-1 and R-L02-2 stand.
- **An existing module it duplicates:** `evidence_sizing` sizes on FORWARD observations. This sets the
  expectation a forward record is compared against, so it complements rather than duplicates. Checked with
  `tools/capability_inventory.py` before any build.

## 8. Limits stated

- The simulation's worlds are stylised: Gaussian Sharpe estimates, one bounce shape, K = 10 variants.
- The prior is fitted by moments on a normal approximation of a spike-and-slab truth. It still won, but a
  mixture prior is the obvious next refinement if the shadow data are bimodal.
- DECAY is the worst world for EB_HC.
- None of this is checkable on T1 within a year.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | McLean & Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?", *J. Finance* 71(1); abstract read from the paper (line 44) |
| A | Smith & Wallis (2009), "A Simple Explanation of the Forecast Combination Puzzle", *Oxford Bull. Econ. Stat.* 71(3) (line 45) |
| A | Claeskens, Magnus, Vasnev & Wang (2016), *Int. J. Forecasting* (as cited by the review above) (line 46) |
| A | Bates & Granger (1969); Timmermann (2006), "Forecast Combinations", *Handbook of Economic Forecasting* (line 47) |
| A | Efron (2011), "Tweedie's formula and selection bias", *JASA* 106 (line 48) |
| A | van Zwet & Gelman (2022), *American Statistician* 76(1); van Zwet, Schwab & Senn (2021, Cochrane data) (line 49) |
| A | Buhlmann credibility (Buhlmann & Gisler 2005; Tse, *Nonlife Actuarial Models*) (line 50) |
| A | Harvey & Liu (2015), "Backtesting", *J. Portfolio Management* (line 51) |
| A | Bailey & Lopez de Prado (2014), "The Deflated Sharpe Ratio" (line 52) |
| B | Suhonen, Lennkh & Perez (2017), *J. Portfolio Management* (line 53) |
| B | Wiecki, Campbell, Lent & Stauth (2016), "All that glitters is not gold" (line 54) |
