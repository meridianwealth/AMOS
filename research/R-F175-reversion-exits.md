# R-F175: exit variants for the mean-reversion rules (CL-696)

F175-REVERSION-EXITS, row CL-696. Session A4, worktree wt-A4, 2026-11-13. Dispatched from batch B-2 (Hussain,
2026-11-13: "yes"). Measurement: `scripts/measure_cl696_reversion_exits.py`. Records: `artifacts/cl696_reversion_exits/`.

**The result in plain terms.** The four reversion rules do pay a lot of small winners for a few large losers. That is the
shape of a reversion bet, and the row measured it correctly. **But no exit tried here improves the rules.** On 330
instruments not chosen by any pass, the time exit at the rule's own lookback, the time exit at twice the lookback and a
two-sigma stop each LOWER the Sharpe ratio. That holds in every family, on equities and FX, and in both halves of the
history. A variant beats the rule as it runs in only 9% to 46% of cells. On the live passes the reason is visible: a
trade still open at the rule's lookback is already at its final loss, so an exit there crystallises the loss rather than
avoiding it. Where it is not yet a loss, the exit cuts a recovery. **Nothing is built. No exit variant is admitted, and
the finding is recorded so that it is not tried again on the same reading.** That disposition is self-resolved and
PROVISIONAL (R-CL696-1, below).

## Route (R4)

**The claim, file and quote.** Vault `05-build/open-items.md`, row CL-696: *"The mean-reversion rules exit only on their
own signal, with no stop and no time exit, so their payoff is thin and a single trade can lose a quarter of its stake"*.
Code: `scripts/run_specifications.py` `r_stretch`, `if pos and px >= ma: return 0`. The position closes only on
reversion, and the same holds for `r_rsi`, `r_stoch_rsi` and `r_divergence`.

- **Step 1, our own data, answered:** the per-trade replay below reproduces the row's figures (PSO 1 : 0.73 against the
  row's 0.75; worst trade -25.4%). The fact stands.
- **Step 2, the docstrings:** `r_rsi2_trend` says "No stop and no time exit, as published". The other four say nothing
  of exits.
- **Clause (b):** the steps return no defect in the code. The rules do what they say. The open question is the row's
  own: whether an exit variant improves the out-of-sample record. That is research, not a defect.

## Check what exists

- `tools/capability_inventory.py --check` was run on "time exit", "stop loss", "max_hold", "holding period" and "exit
  variant".
- `research/spec_ensemble.py` already has a triple barrier (`max_hold`, k-sigma). It belongs to the ensemble station,
  not to a single rule, and it was not duplicated.
- `testing/stopout_distance.py` already bounds a strategy's loss at the PORTFOLIO level, with R-CL-16's per-strategy
  stop-out against the leg's own drawdown. So "a single trade can lose a quarter of its stake" is bounded where the
  estate bounds risk: per strategy, on the forward record, not per trade inside a rule.
- `research/rule_library.py` with `rule_bench.py` (CL-577) is the route a new rule would take, and
  `config/theme_variants.yaml` is the cap. Short-term reversal runs 6 first-pass variants under the cap of 8.

## Differential

| Candidate gap | Evidence that separates | Verdict |
|---|---|---|
| A. A missing exit mechanism: the rules hold trades that will never revert, and an exit would cut the tail | If true, cutting at a horizon should raise the Sharpe ratio out of sample, and long holds should keep losing after the horizon | **Refuted.** Every variant lowers Sharpe; on the stretch passes the loss is already complete at the horizon (PSO: -7.43% at H, -7.39% at the exit) |
| B. The asymmetry is the payoff shape of a reversion bet, and an exit forfeits rebounds (Kaminski & Lo 2014) | If true, exits lower mean trade and Sharpe, and help only the worst trade | **Supported.** The median mean trade falls (time_N -0.10 to -0.16 pp), the worst trade improves slightly (+0.7 to +2.5 pp), and Sharpe falls |
| C. The tail risk is real but belongs to sizing and the stop-out, not the rule | `stopout_distance` and `evidence_sizing` exist and read the forward record | Holds. Nothing is owed here |

## Gap (R3)

**What the row names as missing:** an exit other than the rule's own signal. **What the system does today:** it holds
until reversion. Each strategy's forward loss is bounded by R-CL-16's stop-out, and its size by the evidence.
**Finding:** on this evidence the named gap is not a gap. The build that would close it does not move the verdict in the
direction the row hoped, and R3 says that *"where a build does not move the verdict, that is the finding"*. Nothing is
built on this reading.

## Classification

No money, order, universe or compliance path. No gate, threshold or bar is changed. A variant would be engineering's
(R-CL577-1, addendum 1091), and none is admitted. Closing with nothing built is put as a self-resolved PROVISIONAL
(R-CL696-1, addendum 718), as addendum 1185 did for CL-666. Not parked.

## Pre-mortem

Assume this disposition is wrong a month from now. Why?

- (i) **The exit chosen a priori was the wrong one.** A different horizon (the half-life of an Ornstein-Uhlenbeck fit, as
  Chan suggests) might help. The 2N arm moved toward zero but never above it. Fitting H to each series' half-life is
  a tuned parameter, and it would be one more counted look per cell.
- (ii) **The win rate slips forward**, which is the row's real worry, and a rule with no exit loses more per bad trade
  than one with an exit. Measured: the exits lower the mean trade in BOTH halves, including the one with the lower
  Sharpe. The forward stop-out is what catches a slipping strategy.
- (iii) **Equities and FX only.** No crypto cell was read: the reversion families run on crypto too, at an 80 bps side
  cost. There, a stop's extra turnover costs more still, so the direction is unlikely to flip.

## Research, graded

| Grade | Source | What it says | What it did here |
|---|---|---|---|
| A | Kaminski & Lo 2014, *J. Financial Markets* 18:234-254 (abstract and MIT DSpace copy; full text not read) | Under a random walk, stops lower expected return with no benefit. They add value only with momentum or regime persistence | Predicts B. The measurement agrees |
| A | Lo & Remorov 2017, *J. Financial Markets* 34:1-15 (abstract and summaries) | Stops beat buy-and-hold only at high serial correlation. Tight stops lose to costs, and downside is reduced "but not substantially" | The stop arm: worst trade slightly better, Sharpe worse |
| A- | Leung & Li 2015, optimal mean-reversion trading with a stop-loss exit (arXiv 1411.5062; abstract) | In an Ornstein-Uhlenbeck model a stop pulls the optimal take-profit lower | Says an imposed stop costs the take-profit side, consistent with the falling mean trade |
| B | Chan, blog 2007 and 2016 (he sells books and courses) | No stops on reversion. The half-life may cap the hold | **Argues the other way on time exits.** Tested as time_N and time_2N |
| B | StrategyQuant reversal write-up (sells backtesting software) | Reversal losers held about 5 days against winners' 2; a 10-bar cap with no stop | The same shape as our passes. It has no arm without the cap, so it says nothing of benefit |
| **against** | Chan's half-life cap (above) | A time cap is the practitioner's standard | Tested and refuted on our universe at H = lookback and 2 x lookback |

## Reconciliation

- **Code:** the rules exit on signal only, as the row says.
- **Vault:** the row asks whether a variant helps out of sample, and its own fix column says *"research"*.
- **Research:** A-grade theory says stops hurt reversion. B-grade practice says to cap the hold.
- **Where they disagree, and why:** the practitioners cap holds to free capital and to bound a stuck trade. That trades
  expected return for a shorter tail, which is a risk preference, not an edge. Our estate already bounds the tail per
  strategy (R-CL-16 stop-out) and sizes on evidence, so the cap would pay the return cost twice for one risk.

## Own measurement (derived from data: the live tree's cache and `data/tester/registry.jsonl`, 2026-11-13)

**Leg 1, the live passes (IN-SAMPLE and SELECTED; it describes the shape and decides nothing).**

| Pass | Trades | Win | Risk to reward | Median hold, win / loss | Worst | Held past H | Of those, ended positive | Mean at H / at exit |
|---|---|---|---|---|---|---|---|---|
| S-BG-15164 stretch PSO.US | 151 | 0.77 | 1 : 0.73 | 8 / 23 | -25.4% | 21 | 0 | -7.43% / -7.39% |
| S-BG-7669 stretch CHFSGD | 145 | 0.68 | 1 : 0.88 | 9 / 22 | -5.9% | 26 | 0 | -1.84% / -1.97% |
| S-BG-7685 stretch CHFZAR | 135 | 0.76 | 1 : 1.10 | 7 / 21 | -7.1% | 18 | 1 | -3.12% / -2.56% |
| S-BG-14325 stoch_rsi MCK.US | 346 | 0.65 | 1 : 0.96 | 12 / 16 | -36.7% | 119 | 39 | -3.88% / -2.83% |
| S-BG-11265 rsi CHRW.US | 86 | 0.84 | 1 : 1.21 | 22 / 66 | -18.0% | 68 | 54 | +0.49% / +4.76% |
| S-BG-10696 divergence AIQUY.US | 109 | 0.83 | 1 : 1.21 | 5 / 20 | -6.7% | 8 | 0 | -6.62% / -4.52% |

H is the rule's lookback. Losers are held two to three times as long as winners, which is what made a time exit the
natural candidate. But past H a stretch trade is already at its final loss, and an rsi or stoch trade still recovers.
An exit at H therefore saves nothing on the first kind and cuts the second.

**Leg 2, the population (the decision leg; pre-registered).** 330 instruments (173 US equities, every 4th by name, and
157 FX pairs, each at least 1,500 adjusted daily bars), each family at its PRE-REGISTERED candidate. Cells with at least
5 trades in both halves: 173 equity and 154 FX per family. Each figure is the median Sharpe change, variant minus base,
over cells, with the share of cells where the variant is better after the slash; h0 and h1 are the first and second
halves.

| Family, class | time_N h0 | time_N h1 | time_2N h0 | time_2N h1 | stop h0 | stop h1 |
|---|---|---|---|---|---|---|
| stretch, equity | -0.056 / 0.27 | -0.082 / 0.18 | +0.000 / 0.21 | -0.003 / 0.11 | -0.056 / 0.26 | -0.043 / 0.35 |
| stretch, fx | -0.017 / 0.41 | -0.050 / 0.31 | -0.010 / 0.36 | -0.007 / 0.27 | -0.014 / 0.44 | -0.036 / 0.30 |
| rsi, equity | -0.175 / 0.25 | -0.236 / 0.10 | -0.094 / 0.25 | -0.123 / 0.24 | -0.089 / 0.27 | -0.104 / 0.25 |
| rsi, fx | -0.043 / 0.39 | -0.125 / 0.27 | -0.033 / 0.43 | -0.039 / 0.43 | -0.031 / 0.42 | -0.069 / 0.25 |
| stoch_rsi, equity | -0.070 / 0.27 | -0.079 / 0.21 | -0.008 / 0.26 | -0.008 / 0.38 | -0.030 / 0.34 | -0.019 / 0.40 |
| stoch_rsi, fx | -0.006 / 0.46 | -0.064 / 0.24 | -0.001 / 0.44 | -0.005 / 0.36 | -0.020 / 0.35 | -0.033 / 0.25 |
| divergence, equity | -0.052 / 0.28 | -0.069 / 0.22 | +0.000 / 0.21 | +0.000 / 0.09 | -0.045 / 0.26 | -0.044 / 0.29 |
| divergence, fx | -0.020 / 0.40 | -0.052 / 0.28 | -0.012 / 0.31 | -0.008 / 0.27 | -0.011 / 0.46 | -0.049 / 0.29 |

Pooled over the 1,320 cells, the mean Sharpe of the base is 0.172 / 0.228 (h0 / h1). time_N reads 0.117 / 0.137, time_2N
0.152 / 0.201 and the stop 0.141 / 0.176. Median change in the worst trade: time_N +2.51 / +0.68 pp, stop +1.96 / +1.02
pp, time_2N 0. Median change in the mean trade: time_N -0.101 / -0.158 pp, stop -0.067 / -0.087 pp.

**Registration.** The arms were fixed in a scratch script's docstring, sha256 `639a6978f278...86b4`, before its run read
any variant. That script is kept verbatim as `artifacts/cl696_reversion_exits/preregistration_scratch_run_2026-11-13.py`.
The committed `scripts/measure_cl696_reversion_exits.py` restates the same arms after the read, so it is NOT the
registration, and its records carry their own docstring hash only as the identity of the code that wrote them.

## Simulation

No figure, threshold or policy moves, so no `mc_` gate is owed (drill step 13). The population run is the out-of-sample
test the row asks for. It is a test on real series rather than a simulation, which for this question is the stronger
form.

## Break test (step 14)

- **Reused holdout:** the passes are not the test. The population leg reads instruments chosen by a name rule, at the
  candidate params, not at any pass's params. Some of the 330 also carry passes, and they are a small share.
- **Hindsight labels:** none. H and the stop width were fixed a priori and registered before the read.
- **Small N per cell:** each cell needs at least 5 trades per half, and the per-cell Sharpe is noisy. The verdict rests
  on the direction being the same in 48 of 48 family x class x half x arm medians: 45 are negative and 3 are zero
  (time_2N, where the cap rarely binds).
- **Uncounted trials:** three arms x four families. Nothing is admitted, so no look reaches the judge's pool. Had an arm
  won, its pick from three would have been a counted selection.
- **Cost differences:** the class side cost charged at paper. An exit adds turnover only through the stand-aside, which
  never re-enters before the base goes flat, so the cost added is small. The losses come from forgone rebounds, not cost.
- **A settled ruling it re-opens:** none. R-CL577-1 gives variants to engineering, and none is taken.
- **An existing module it duplicates:** none built. `spec_ensemble`'s barrier stays the ensemble's.

## Self-resolved, PROVISIONAL (addendum 718: in force, awaiting presentation)

- **R-CL696-1:** CL-696 closes with nothing built. No exit variant of the reversion families is admitted. The row's tail
  concern is carried by the existing per-strategy stop-out (R-CL-16) and evidence sizing, not by a per-trade exit.
  **Against:** a fitted half-life cap was not tried, because it is a tuned parameter. Crypto was not read. The forward win
  rate of the five live passes is not specifically watched: a slipping win rate shows only as falling edge and a deeper
  drawdown. **What reopens it:** a pre-registered exit arm that raises the median Sharpe in both halves on a universe
  like this one, or a forward stop-out on a reversion pass whose loss came from one held trade.

## Limits

- The pass leg is in-sample and selected. It shows the shape only.
- The population Sharpe ratios are gross of the judge's other doors, and they are not the judge's statistic.
- Crypto daily and every sub-day cell are unread.
- Only one horizon per arm (L, 2L) and one stop width (2 sigma) were read. The finding is that these do not help, not
  that no exit could.

**Agreement:**

- **Where the legs agree:** the A-grade theory (Kaminski & Lo; Lo & Remorov) and the population measurement agree that
  exits imposed on a reversion bet lower its return and only slightly shorten its tail. The code is consistent with
  both: it exits on reversion as designed.
- **Where they disagree:** the practitioners (Chan, StrategyQuant; grade B) cap the hold, and the row's shape (losers held
  two to three times longer) looks like their case for a cap. Measured, the cap fails here because a stretch trade's loss
  is complete by the horizon and an RSI-family trade still recovers after it. A cap is a risk preference, and this
  estate prices that risk per strategy, not per trade.
