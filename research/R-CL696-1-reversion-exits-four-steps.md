# R-CL696-1 — whether any exit is added to the mean-reversion rules (four steps)

F175-REVERSION-EXITS, row CL-696. Session A4, worktree wt-A4, 2026-12-21. The self-resolved PROVISIONAL R-CL696-1
(addendum 1217: *"CL-696 closes with nothing built. No exit variant of the reversion families is admitted"*) rests on
`research/R-F175-reversion-exits.md`, which carries no step headings, and F175's close F175-20261126T012129Z-355 came
back NOT_CLOSED on that (check A: *"its note research/R-F175-reversion-exits.md is NOT READY on the ask-readiness
check"*). This note is the four steps, each in its own commit. The 2026-11-13 note is read, not rewritten.

~~Four-step: step 3 of 4~~ (struck 2026-12-21 at step 4: the note now carries all four steps)

**Simulation leg:** scripts/mc_rcl696_1_reversion_exits.py

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

Vault `05-build/open-items.md`, row CL-696: *"The mean-reversion rules exit only on their own signal, with no stop and no
time exit, so their payoff is thin and a single trade can lose a quarter of its stake"*. Code:
`scripts/run_specifications.py` `r_stretch`, `if pos and px >= ma: return 0`; `r_rsi`, `r_stoch_rsi` and `r_divergence`
likewise close only on reversion. Routed in the 2026-11-13 note (its Route section): step 1, our own data, reproduced the
row's figures (PSO.US worst trade -25.4%), and step 2, `r_rsi2_trend`'s docstring, says *"No stop and no time exit, as
published"*. The code does what it says; the row's question is whether an exit improves the out-of-sample record.

### 1.2 Measured (derived from data: the live tree's cache and `data/tester/registry.jsonl`, read 2026-12-21)

`research/cl696/step1_breaks.py` (reusing `scripts/measure_cl696_reversion_exits.py`'s rule replay, variants and
evaluation unchanged), record `research/cl696/step1_breaks_2026-12-21.json`. Universe: every 4th US equity (178),
every FX pair (154) and, new against 2026-11-13, every crypto daily series (221) with at least 1,500 clean bars; each
family at its pre-registered candidate; a cell is read where the base has at least 5 trades in the half. Each entry is
the median Sharpe change, variant minus base, then the share of cells where the variant is better; h0 and h1 are the
first and second halves.

| Class, family | time_N h0 | h1 | time_2N h0 | h1 | stop h0 | h1 | half-life h0 | h1 |
|---|---|---|---|---|---|---|---|---|
| equity, stretch | -0.068/0.25 | -0.063/0.21 | 0.000/0.16 | -0.002/0.19 | -0.057/0.24 | -0.035/0.33 | -0.138/0.27 | -0.115/0.27 |
| equity, rsi | -0.198/0.21 | -0.211/0.20 | -0.113/0.24 | -0.135/0.21 | -0.084/0.22 | -0.094/0.25 | -0.183/0.20 | -0.223/0.17 |
| equity, stoch_rsi | -0.075/0.29 | -0.053/0.31 | -0.009/0.24 | -0.008/0.37 | -0.036/0.30 | **+0.010/0.55** | -0.154/0.26 | -0.079/0.39 |
| equity, divergence | -0.063/0.22 | -0.056/0.29 | 0.000/0.15 | 0.000/0.15 | -0.055/0.24 | -0.037/0.33 | -0.121/0.27 | -0.116/0.31 |
| fx, stretch | -0.017/0.42 | -0.050/0.30 | -0.009/0.36 | -0.007/0.27 | -0.012/0.44 | -0.042/0.29 | -0.020/0.46 | -0.126/0.21 |
| fx, rsi | -0.041/0.38 | -0.116/0.25 | -0.031/0.44 | -0.045/0.42 | -0.027/0.42 | -0.072/0.23 | -0.070/0.40 | -0.162/0.24 |
| fx, stoch_rsi | -0.008/0.46 | -0.063/0.23 | -0.002/0.44 | -0.005/0.36 | -0.022/0.35 | -0.034/0.25 | -0.048/0.39 | -0.125/0.27 |
| fx, divergence | -0.019/0.40 | -0.054/0.27 | -0.011/0.31 | -0.008/0.27 | -0.011/0.46 | -0.048/0.29 | -0.013/0.48 | -0.121/0.20 |
| crypto, stretch | -0.077/0.32 | -0.011/0.43 | 0.000/0.27 | -0.003/0.30 | -0.059/0.24 | -0.064/0.26 | -0.097/0.39 | -0.084/0.38 |
| crypto, rsi | -0.087/0.40 | **+0.011/0.52** | -0.194/0.24 | -0.032/0.45 | -0.121/0.23 | -0.123/0.24 | -0.157/0.40 | **+0.045/0.53** |
| crypto, stoch_rsi | -0.052/0.33 | -0.032/0.34 | -0.001/0.25 | -0.001/0.31 | -0.037/0.28 | -0.039/0.28 | -0.244/0.20 | -0.203/0.25 |
| crypto, divergence | -0.097/0.27 | -0.033/0.38 | 0.000/0.23 | -0.001/0.31 | -0.060/0.24 | -0.063/0.21 | -0.110/0.36 | -0.111/0.34 |

Pooled mean Sharpe, base against each arm (h0 / h1): equity base 0.367 / 0.345, time_N 0.276 / 0.253, time_2N 0.338 /
0.309, stop 0.312 / 0.300, half-life 0.227 / 0.215; fx base -0.039 / 0.067, every arm lower in both halves; crypto base
-0.072 / -0.172, every arm lower in both halves.

Half-life fits (OLS of the rule's own deviation, fitted on the OTHER half): median 7.1 bars (equity), 6.8 (fx), 7.2
(crypto), against lookbacks of 14 and 20; 24 of 4,448 fits did not revert and left the base unchanged.

**Leg O1, the live passes (in-sample; describes, decides nothing).** For each of the six live reversion passes,
R-CL-16's stop-out limit (`testing/stopout_distance.stopout_for_leg`, the ruled calculator) was computed on the first
half of its replayed equity, as the forward judge would on a forward record, and the second half walked:

| Pass | Limit (h0) | h1 worst drawdown | Breach | Worst single trade (2026-11-13 note) |
|---|---|---|---|---|
| S-BG-7669 stretch CHFSGD | 17.8% | 9.5% | none | -5.9% |
| S-BG-7685 stretch CHFZAR | 14.8% | 9.9% | none | -7.1% |
| S-BG-10696 divergence AIQUY | 23.6% | 15.8% | none | -6.7% |
| S-BG-11265 rsi CHRW | 43.2% | 22.3% | none | -18.0% |
| S-BG-14325 stoch_rsi MCK | 73.8% | 39.3% | none | -36.7% |
| S-BG-15164 stretch PSO | 57.2% | 38.8% | none | -25.4% |

### 1.3 The options, each broken alone

| Option | Broken by (measured above) | Standing |
|---|---|---|
| O1 close as studied, nothing built; the tail is carried per strategy | **Broken in part.** The stop-out is the strategy's bound, not the trade's: on MCK and PSO the limit is 57-74%, so a single trade losing a quarter to a third of its stake sits well inside it and is never caught. The claim "the row's tail concern is carried by the existing stop-out" (addendum 1217) is true only for the strategy's drawdown, not for the row's single trade. What still stands: every exit tried costs Sharpe (O2-O5) | stands, with its claim narrowed |
| O2 time exit at N | Lower Sharpe in ~~22~~ 23 of 24 family x class x half cells; the one gain (crypto rsi h1, +0.011, 52% better) is not repeated in h0 (-0.087) | refuted |
| O3 time exit at 2N | Never above zero; rarely binds (0.000 in the stretch and divergence cells) | refuted |
| O4 2-sigma stop | Lower in 23 of 24; the one gain (equity stoch_rsi h1, +0.010, 55%) is not repeated in h0 (-0.036) | refuted |
| O5 Chan's half-life cap, cross-fitted | The worst arm pooled in every class; the fitted half-life (about 7 bars) is shorter than the lookback, so it cuts trades earlier than O2. Its one gain (crypto rsi h1, +0.045, 53%) is not repeated in h0 (-0.157) | refuted |

**What step 1 leaves.** No exit raises the median Sharpe in both halves of any cell, on equities, FX or crypto, so no
exit is admitted (O2-O5). O1 stands, but its tail claim is narrowed: the row's single-trade loss is not bounded by
anything in the estate; the stop-out bounds the strategy, and sizing bounds the stake.

## 2. Step 2 — the sources, fetched and quoted in full text

Fetched 2026-12-21 by a research leg of this session. The 2026-11-13 note read every source at abstract or summary
depth; here each is quoted only from the text actually read, and a source read only at abstract depth is NOT USED.

| Grade | Source | Read | Verbatim | Scope, and what it bears on |
|---|---|---|---|---|
| A | Leung & Li 2015, "Optimal Mean Reversion Trading with Transaction Costs and Stop-Loss Exit", *Int. J. Theoretical & Applied Finance* 18(3); https://arxiv.org/html/1411.5062 | full text (first 100k of ~119k characters) | *"a higher stop-loss level always implies a lower optimal take-profit level."* and *"it is optimal to wait if the current price is too high or too close to the lower stop-loss level."* | An OU process with known parameters and optimal entry and exit; no time exit. Bears on O4: an imposed stop lowers the value of a reversion trade |
| B | Chan, E., "What is your stop loss strategy?" (2007), https://epchan.blogspot.com/2007/01/what-is-your-stop-loss-strategy.html, and "Mean reversion, momentum, and volatility term structure" (2016), https://epchan.blogspot.com/2016/04/mean-reversion-momentum-and-volatility.html. He sells books, courses and fund management | full text (post bodies and his comments) | *"Here I propose a stop loss criterion that looks at another dimension: time."* and *"we will exit a spread once we have held it for 3 times the half-life"* (2007), and *"I do not recommend stop loss for mean reversion strategy in general, unless it is never expected to be triggered."* (2016) | Spreads and pairs, asserted not measured. **The source that argues the other way, on time exits only:** a cap of about three half-lives as a test that the reversion has broken. Against price stops |
| A | Kaminski & Lo 2014, "When do stop-loss rules stop losses?", *J. Financial Markets* 18:234-254 | abstract-only (MIT DSpace 405, SSRN and CORE 403); **NOT USED** | — | — |
| A | Lo & Remorov 2017, *J. Financial Markets* 34:1-15 | read only through a subscription newsletter's summary (CXO Advisory, which sells subscriptions); **NOT USED** | — | — |
| C | Carr & Lopez de Prado 2014, "Determining Optimal Trading Rules without Backtesting", arXiv 1408.1159 | abstract-only; **NOT USED** | — | — |

No peer-reviewed study read in full text finds that a stop or time cap helps a single-instrument reversal rule; the
search found only student theses, not fetched and not graded.

### 2.1 What the sources add to step 1

- **O4 (the stop):** Leung & Li's full text gives the mechanism step 1 measured: a stop costs the take-profit side,
  which is the falling mean trade. It is a model result (OU, known parameters), so it explains the measurement and does
  not replace it.
- **O5 (the half-life cap):** step 1 tested Chan's cap at ONE half-life. His own example is **three** half-lives
  (*"3 times the half-life"*). Step 1's arm was therefore not his rule. With fitted half-lives of about 7 bars, three
  half-lives is about 21 bars, near the 2N arm for rsi and stoch_rsi (28) and the N arm for stretch and divergence
  (20). This is carried to step 3 as O5', broken there on the stores.
- **O1 (close as studied):** the 2026-11-13 note leaned on Kaminski & Lo and Lo & Remorov for *"stops hurt reversion"*.
  Neither was read in full text, so that support is withdrawn here: O1 now rests on our own measurement (step 1, three
  classes, both halves) and on Leung & Li's model.

## 1b. Step 1 (returned to) — O5', Chan's own cap of three half-lives, broken alone on our stores

Step 2 found that Chan's own example is three half-lives, where step 1's O5 read one. O5' is read here on exactly step
1's universe, cells and cross-fit, H = ceil(3 x the half-life fitted on the OTHER half): `research/cl696/step1b_three_halflives.py`
(reusing `research/cl696/step1_breaks.py` unchanged), record `research/cl696/step1b_three_halflives_2026-12-21.json`,
derived from data on the live cache, 2026-12-21. Median change in Sharpe / share of cells better, and the median H in bars:

| Class, family | h0 | h1 | median H |
|---|---|---|---|
| equity, stretch | -0.031/0.25 | -0.030/0.28 | 26 |
| equity, rsi | -0.182/0.16 | -0.156/0.20 | 19 |
| equity, stoch_rsi | -0.035/0.31 | -0.029/0.32 | 19 |
| equity, divergence | -0.031/0.25 | -0.027/0.30 | 26 |
| fx, stretch | -0.023/0.39 | -0.029/0.31 | 25-26 |
| fx, rsi | -0.041/0.41 | -0.083/0.30 | 18-19 |
| fx, stoch_rsi | -0.002/0.48 | -0.034/0.30 | 18-19 |
| fx, divergence | -0.020/0.38 | -0.035/0.31 | 25-26 |
| crypto, stretch | -0.042/0.35 | -0.023/0.33 | 25-29 |
| crypto, rsi | -0.165/0.33 | -0.014/0.47 | 18-20 |
| crypto, stoch_rsi | -0.022/0.39 | -0.009/0.41 | 18-20 |
| crypto, divergence | -0.057/0.29 | -0.028/0.34 | 25-29 |

Pooled mean Sharpe, base against O5' (h0 / h1): equity 0.367 / 0.345 against 0.309 / 0.283; fx -0.039 / 0.067
against -0.063 / 0.024; crypto -0.072 / -0.172 against -0.154 / -0.220.

**O5' is refuted.** It is below zero in all 24 cells, in every class and both halves. It is milder than one half-life
(O5) because its H (18-29 bars) binds less often, but it never crosses zero.

## 3. Step 3 — the options refined from the sources, broken again, and the recommendation

### 3.1 The options broken again with the sources

| Option | Steps 1 and 1b (our stores) | Step 2 (sources read in full) | Standing |
|---|---|---|---|
| O1 close as studied, nothing built | every exit costs Sharpe; the stop-out bounds the strategy (14.8-73.8% on the live passes), never the single trade | Leung & Li: an imposed stop lowers a reversion trade's value | stands, with its tail claim narrowed |
| O2 time exit at N | below zero in ~~22~~ 23 of 24 cells; no gain in both halves | Chan argues for a time cap, asserted, not measured | refuted |
| O3 time exit at 2N | never above zero | as O2 | refuted |
| O4 2-sigma stop | below zero in 23 of 24 cells | Leung & Li and Chan (2016) both against | refuted |
| O5 one half-life | worst arm pooled in every class | not Chan's rule | refuted |
| O5' three half-lives (Chan's own) | below zero in all 24 cells | Chan's example, asserted | refuted |

### 3.2 Break-test (addendum 411's seven), on O1

- **Reused holdout:** step 1 read a fixed slice of equities (every 4th name), every FX pair and every crypto series.
  The 2026-11-13 note read the same equity slice. Step 4 therefore reads equities step 1 never read (the other three
  quarters of the names), so the verdict does not rest on a slice already seen twice.
- **Hindsight labels:** none. Every arm's H and width were fixed before its read; O5' is Chan's published multiple,
  not a tuned one.
- **Small N per cell:** 154-221 instruments per cell, each with at least 5 trades in the half; the verdict rests on
  the direction across 72 cells (24 cells for each of O2, O4 and O5'), not on any single cell.
- **Uncounted trials:** five arms x four families x three classes. Nothing is admitted, so no look reaches the judge.
- **Cost differences:** the class side cost per leg, including crypto's 80 bps; an exit adds turnover only through the
  stand-aside. The losses are forgone rebounds, not cost (equities and FX, at about 6 bps a side, lose too).
- **A settled ruling it re-opens:** none. R-CL577-1 gives variants to engineering, and none is taken.
- **An existing module it duplicates:** none built; `spec_ensemble`'s triple barrier stays the ensemble's.

What breaks O1 is its 2026-11-13 wording, not its choice: *"The row's tail concern is carried by the existing
per-strategy stop-out (R-CL-16) and evidence sizing"*. The stop-out does not carry a single trade's loss, and step 1
shows it never fires on these passes. Fixed by narrowing the claim, not by building: the estate bounds a strategy's
drawdown and its stake, and has no per-trade bound for any family, by design. Adding one would be a new risk
mechanism, which is money and Hussain's (drill step 6), not this row's.

### 3.3 Recommendation

**Confirm O1: CL-696 closes with nothing built; no exit variant of the reversion families is admitted.** Reason, from
steps 1, 1b and 2: every exit tried, including both the practitioner's caps (one and three half-lives), lowers the
Sharpe ratio on equities, FX and crypto in both halves, and the one model read in full (Leung & Li) explains why. The
claim is narrowed: the row's single-trade loss (a quarter of a stake) is bounded by nothing per trade in the estate. The
per-strategy stop-out bounds the strategy's drawdown and evidence sizing bounds the stake, and a per-trade bound
would be a new risk mechanism for Hussain. Step 4 pre-registers the check on equities step 1 never read, with a plant
that shows the check can see an exit that does help.

## 4. Step 4a — pre-registration (committed before the gate script exists)

Committed alone, before any gate code is written or run. The gate will be `scripts/mc_rcl696_1_reversion_exits.py`,
committed alone after this and before its run, writing `artifacts/mc_rcl696_1_reversion_exits/run_2026-12-21.json`. It
reuses `research/cl696/step1_breaks.py` (rule replay, arms, evaluation, half-life fit) unchanged.

**Question.** On equities step 1 never read, does any exit raise the median Sharpe in both halves; and can the check
see an exit that does help?

**Decision world (real, held out).** The US equity daily series at sorted index 1 mod 4 (step 1 read index 0 mod 4),
with at least 1,500 clean bars, from the live cache read-only; each family at its pre-registered candidate; the class
side cost. Arms: O2 time_N, O3 time_2N, O4 stop, O5 one half-life, O5' three half-lives (both cross-fitted on the other
half). A cell is read where the base has at least 5 trades in the half. Read: per family and half, the median Sharpe
change (arm minus base) and the share of cells better. No randomness.

**Plant world (synthetic, where an exit must help).** 200 series of 2,000 daily bars per seed. Log price follows an
Ornstein-Uhlenbeck reversion to a level (daily sd 1.5%, half-life 5 bars); at each bar, with probability 1/300, a
downtrend regime starts and lasts 60 bars, in which the level falls 0.5% a day. In a trend the price stays below its
lagging average, so the base rule holds the trade through the fall, and a time exit at N cuts it: the momentum case in
which the literature says an exit adds value. Read for stretch_reversion only, arm O2, at the equity side cost.
**Green twin:** the same generator with no trend regimes; reported, decides nothing.

**Seeds.** Fixed 696; fresh 6960 (the synthetic worlds only; the real world has no randomness). Declared here, before
the gate exists.

**Decision rule, fixed now.**
- **Plant:** in the plant world, O2's median Sharpe change for stretch_reversion is above zero in BOTH halves at BOTH
  seeds. If not, the plant FAILED and the gate gives no verdict.
- **CONFIRM O1:** the plant holds, and in the decision world no arm (O2, O3, O4, O5, O5') has a median Sharpe change
  above zero in both halves for any family.
- **DO NOT CONFIRM, report:** the plant holds and some arm is above zero in both halves for some family; that arm and
  family go to Hussain with the table.

**Prediction, written now:** the plant holds; CONFIRM O1, with every arm below or at zero in at least one half for
every family.

## 5. Step 4 results against the pre-registration at d19123d4

Gate `scripts/mc_rcl696_1_reversion_exits.py` at 12abd4a6, committed alone after the pre-registration and run once as
committed. Record `artifacts/mc_rcl696_1_reversion_exits/run_2026-12-21.json`; console `research/cl696/gate_run_2026-12-21.txt`.

**Plant (momentum-regime world, stretch_reversion, time exit at N), median Sharpe change / share better:**
seed 696: +0.326 / 0.87 (h0), +0.435 / 0.91 (h1); seed 6960: +0.346 / 0.80 (h0), +0.446 / 0.90 (h1). **The plant
holds**: where a trend carries a held trade down, the check sees the exit help, by a wide margin. Green twin (no
trends): 0.000 at both seeds and halves, 2-6% of cells better: with no trend the rule reverts before the cap binds.

**Decision world (175 held-out US equities, sorted index 1 mod 4), median Sharpe change h0 / h1:**

| Family | time_N | time_2N | stop | one half-life | three half-lives |
|---|---|---|---|---|---|
| stretch | -0.045 / -0.076 | 0.000 / -0.001 | -0.049 / -0.059 | -0.159 / -0.137 | -0.027 / -0.041 |
| rsi | -0.176 / -0.238 | -0.112 / -0.127 | -0.089 / -0.133 | -0.245 / -0.270 | -0.170 / -0.192 |
| stoch_rsi | -0.091 / -0.061 | -0.006 / -0.006 | -0.042 / -0.013 | -0.153 / -0.078 | -0.043 / -0.039 |
| divergence | -0.045 / -0.061 | 0.000 / 0.000 | -0.038 / -0.056 | -0.145 / -0.140 | -0.029 / -0.029 |

**Verdict, by the rule fixed at d19123d4: CONFIRM O1.** No arm is above zero in both halves for any family; 37 of 40
entries are negative and 3 are zero (time_2N, where the cap rarely binds). The prediction held.

**Agreement:**

- **Where the legs agree:** our stores (step 1 on equities, FX and crypto; step 4 on held-out equities), the model read
  in full (Leung & Li: a stop lowers a reversion trade's value) and the code (the rules exit on reversion as designed)
  agree that no exit helps these rules. The plant shows why the result is not blindness: the same check reads +0.3 to
  +0.45 where trends make an exit worth having, so the real series simply do not carry that shape at these rules'
  entries.
- **Where they disagree:** Chan (grade B) caps the hold at about three half-lives. On our stores that cap is below
  zero in all 24 ~~step-1~~ step-1b cells (`research/cl696/step1b_three_halflives_2026-12-21.json`) and in every held-out family. His cap guards a pairs spread against a broken
  relationship, which is a risk preference, and on single instruments here it costs return.
- **Carried, not hidden:** the row's single trade can still lose a quarter to a third of its stake. Nothing in the
  estate bounds a single trade; the stop-out bounds the strategy (it did not fire on any live pass's second half), and
  sizing bounds the stake. A per-trade bound would be a new risk mechanism, money, and Hussain's.

### 5.1 R-CL696-1, as it now stands

**R-CL696-1 (self-resolved, PROVISIONAL, addendum 718): CL-696 closes with nothing built; no exit variant of the
reversion families is admitted.** Recommendation: confirm. Narrowed from addendum 1217: the per-strategy stop-out and
evidence sizing bound the strategy and its stake, not the single trade. **What reopens it:** a pre-registered exit arm
that raises the median Sharpe in both halves on a universe like these, or a forward stop-out on a reversion pass
whose loss came from one held trade.

*Dated note, 2026-12-22 (session A4; Hussain's standing rule, addendum 1833: a source counts only on its FULL text).* The
re-fetch record read both sources SUMMARY-ONLY. Each was re-read IN FULL today (raw into the session scratchpad, never
committed):
- Chan 2007, "What is your stop loss strategy?": 319,534 bytes, sha256 c8cd2ce38cbf, post and all 147 comments (the
  half-life table is an image). Both quotes are on the page, but the second in full reads "If we **arbitrarily** decide
  that we will exit a spread once we have held it for 3 times the half-life ...". The same page also says "3 or 4
  half-life's later", in his comments "some small multiple (<10) of this half life can be used to set the max holding
  period", and "The estimated half-life can be used to determine your maximum holding period". So ~~Chan's own cap of three
  half-lives~~, ~~Chan's published multiple~~ and ~~Step 1's arm was therefore not his rule~~ are wrong: three is his
  ARBITRARY worked example; one half-life (step 1's O5) is also endorsed there. "Against price stops" holds for mean
  reversion only (he is "a big fan of setting stop loss" elsewhere). Grade: B at most; the time cap itself is ASSERTED,
  never tested, so that claim reads C. Courses and fund management are not on this page; the page sells subscriptions and
  his book.
- Leung & Li, arXiv 1411.5062v3 (IJTAF): HTML sha256 be8c3f9a811d and PDF 97372fc36beb, whole paper. Both quotes exact
  (quote 1 is the abstract's sentence, also s.1, s.5.1 and Prop. 5.3). PARTLY: "a stop lowers the value of a reversion
  trade" is implied by the model (V_L is a supremum over the stopped time) but never stated, so it is not a quote; "the
  falling mean trade" is this note's mapping. NOT SUPPORTED: ~~Leung & Li ... against~~ a stop (s.3 O4): the paper takes no
  side, it solves under a stop. Grade A for its model result only (peer-reviewed, theoretical, not replicated, no
  empirical weight), as s.2.1 already says.
- **What moves:** no verdict. CONFIRM O1 stands on the measurement (section 5: no arm above zero in both halves for any
  family), which tested both one and three half-lives and refuted both. **A limit added:** cap multiples between 4 and 10
  half-lives (Chan's "3 or 4" and "<10") were not tested; O5' was milder than O5, so a longer cap converges on no cap. The
  hindsight-labels break (s.3.2) now reads: O5' is Chan's arbitrary worked example, fixed before its read.

*Dated note, 2026-12-22, later (session A4; the V1 re-run at 05a6e0a8):* O2's count is ~~22 of 24~~ **23 of 24** cells below
zero (sections 1.3 and 3.1): `research/cl696/step1_breaks_2026-12-21.json` `table`, time_N, reads 23 cells with a negative
median Sharpe change and one at +0.0109 (crypto rsi_reversion h1), the one gain both rows already name. The miscount was
in O2's favour; correcting it strengthens the refutation. No verdict moves.

*Dated note, 2026-12-22, latest (session A4):* the 23 of 24 is now struck in place in sections 1.3 and 3.1, and the O5'
sentence in section 5 cites its own record (step 1b, all 24 cells below zero, checked today). No verdict moves.
