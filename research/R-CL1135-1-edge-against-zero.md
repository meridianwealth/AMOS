# R-CL1135-1: what the sizing edge and the G6-2 scale test are measured against (F284 / CL-1135)

**Session A7, worktree wt-A7, cluster F284-EDGE-AGAINST-ZERO, dispatched 2026-12-21 from batch B-2026-12-18.**
**A KEPT KIND:** the row's Where cell names `adaptive_apex/testing/evidence_sizing.py`, which is sizing, so
`provisional_build.KEPT_LOCI` keeps it (ledger note 0766b79b, live orders or money). The four steps run here;
**nothing is built until Hussain rules.**

**The row, verbatim (vault `05-build/open-items.md`, CL-1135):** *"The sizing edge and the G6-2 scale gate are
measured against zero: no benchmark, beta or excess term exists in testing, governance or runtime, though S1-1
already builds a baseline (audit V-403, V2)"*. Its ruling cell: *"which benchmark sizing and scale are measured
against is an owner ruling; engineering raises it and does not pick it"*.

**Simulation leg:** scripts/mc_size_by_evidence.py (the sizer's own gate, which the options below would be
scored beside); the gate that scores the options is committed alone after this note's pre-registration.

## Route (R4, the defect claim with its file and quote)

The claim: a strategy that only carries its instrument's market exposure reads as edge to the sizer and to the
scale test. FILE `adaptive_apex/testing/evidence_sizing.py`, QUOTE: `edge_lower_95: float  # mean - z *
sqrt(variance / n_informative)`, and `_rolling_evidence`'s `if m <= 0.0: ... NON_POSITIVE` with `sized =
min(1.0, KELLY_FRACTION * k * full)` otherwise, where `m` is the mean of the strategy's own returns. FILE
`adaptive_apex/testing/scheduler.py`, QUOTE: `if not lo_f > 0.0: return False, (f"G6-2 unmet: lower 95% bound
on net edge over the pre-registered window is {lo_f:+.4f}, not above zero")`.

1. Our own cached data: answered it (step 1 below). The live paper book has 34 HOLD-* legs that are pure
   buy-and-hold (alpha 0, beta 1.00 on their own closes) and 13 of them read **SIZED** today.
2. The docstring: `evidence_sizing` says what it shrinks (estimation error) and is silent on market exposure.
   Silence is not an explanation (R4 (b)).
3. The provenance and its scope: ARCH-06 §43 G6-2, verbatim from vault `01-architecture/S43-governance-gates.md`:
   *"The lower 95% bound on realised NET Sharpe, computed after registry-resolved costs, shall exceed zero over a
   pre-registered window."* The architecture itself says **zero**. So for the scale test, "against zero" is the
   ruled text, and a change is a §51 amendment, not a fix. Sizing has no architectural benchmark text.
4. The consumers: `dynamic_envelope` (allocation), `budget_estimator.estimate_budget` from
   `scripts/t2_live_run.py` `_budget_for` (the GBP budget), `scheduler.pilot_eligibility_from_evidence` and the
   scale test read by `t2_live_gate.next_ramp_step` and `order_notional_gbp`, plus `reporting/trading_headline.py`.
5. The store: `data/tester/t2_status.json` shows `HOLD-AAPL.US-1d` budgeted *"quarter-Kelly x evidence shrink
   0.017 ... -> GBP44 point estimate"*, `viable: True`.
6. The ledger: three settled rulings bear on the comparator, quoted in the Reconciliation below: KC1 amended to
   *"ANY better than buy-and-hold"* (addendum 130), the HOLD route (*"be open to pursuing buying and holding an
   asset as a strategy"*, 2026-08-28, and addendum 533 R4), and S1-1's comparator (ledger notes 334496a8,
   e58697b6).
7. External research: step 2.

**The step that answered:** 3 with 6. The claim SURVIVES for sizing (no owner text says zero is intended there,
and the store shows a pure hold sized). For the scale test the "defect" is the architecture's own wording; that
part is an amendment question and is routed separately (step 3).

## Differential (at least two candidate gaps)

- **G-a, no benchmark anywhere:** sizing and scale have no beta or benchmark term. Evidence for it: the grep in
  the row (0 files), and `evidence_sizing` reads only `returns`.
- **G-b, the benchmark exists but at the wrong stage:** KC1 already compares every timing rule with its own
  instrument's buy-and-hold (`strategy_testing/kill_criteria.py` `kc1_comparison`, return per max drawdown), but
  only at creation, on the development window. Forward evidence never sees it.
- **G-c, the HOLD route is the benchmark, priced as a strategy:** a hold is a ruled strategy whose edge IS its
  premium, so "against zero" is correct for it, and the gap is only in TIMING strategies.

What separates them: the store (step 1). HOLD legs are the 34 pure-beta cases and are a ruled route (G-c holds for
them); the timing legs show beta between 0.05 and 1.00 that nothing forward subtracts (G-b holds for them). G-a is
the row's wording and is too wide: a benchmark does exist (KC1, S1-1) and is used at creation and at the stage
exit.

## Gap (R3)

**Missing:** a forward measure of whether a TIMING strategy's edge is more than the exposure it carries to the
instrument it trades, read where capital is sized and scaled. **What the system does in its absence:** sizes every
strategy on its mean return against cash, so a timing rule that is long its instrument part of the time is
credited with that instrument's drift as if it were skill (live: `S-BG-0238` is SIZED on a mean of +0.0015 a bar
with alpha -0.00006 and beta 0.24 on AMD.US). A HOLD leg is the honest case of the same arithmetic and is ruled
legitimate.

## Classification

Sizing: **live orders or money** (FIX_DRILL step 6, and `provisional_build` kind two). Park for the sitting after
the four steps. The scale test: a **§51 amendment** of §43 G6-2 if its comparator moves. Never in the same act as a
build (R3).

## Pre-mortem ("assume this fix failed in a month: why?")

1. Beta measured on 35 to 85 bars is noisy, so alpha flips sign by sampling and sizing becomes erratic.
2. The benchmark series is not the series the strategy fills against (seen in step 1 on BTC-USD.CC), so beta is
   biased low and "alpha" is a data mismatch.
3. The HOLD route is starved: every hold has alpha exactly zero, and a rule applied to every route sizes none.
4. Long-only and no shorting under the screen, so the beta cannot be hedged away: Treynor-Black sizing of alpha
   alone is not a position the account can hold.
5. A market index benchmark: the book is cross-asset (US, KO, HK, TO, AU, PA, AS, LSE, SW equities, FX crosses,
   BTC), and no one index is the alternative to any of them.

## 1. Step 1: every option broken alone on our stores

**Store and script.** `research/cl1135/measure_live.py` reads the live main tree read-only:
`data/tester/t1_state.jsonl` windowed at each strategy's newest restart (`window_restart.windowed`, as the sizer
reads it), `bar_path` per strategy, `registry.jsonl` for legs, `consumed_bars.jsonl` for the closes the engine
consumed (each date's newest consumption). Output `research/cl1135/measure_live.out.json`, measured 2026-12-21 on
HEAD 456eb247. 46 of 49 strategies measured: `BH-ISUS-001` and the two MXNZAR legs have no consumed 1d closes.
**Derived from data.** The paths are the T1 bar paths, not `paper_rate.restated_bar_path`'s restated ones:
restatement moves cost by basis points a step and cannot move beta, the quantity in question.

**Two artefacts, measured and set aside.**
- Each HOLD path's first pair is its ENTRY bar (filled at a price other than the prior close): `HOLD-STN.TO-1d`
  2026-10-30 to 11-02 reads -0.0006 against a close move of +0.0581. With that pair dropped, the 34 HOLD legs read
  **median alpha 0.000000, median |alpha| 0.000005, median beta 1.000**.
- `HOLD-BTC-USD.CC-1d` reads beta 0.24 even with the entry dropped. 31 of its 50 pairs differ from the consumed
  closes by more than 0.5% (for example 2026-12-04 to 12-05, -0.0286 against -0.1544), so the consumed BTC closes
  are not the series HOLD-BTC fills against. **A LEAD, not a defect claim:** routed to `testing/proxy_fidelity.py`
  (the owner of "which series is a strategy replayed on"), not logged until routed. It matters here as pre-mortem
  2: a benchmark must be read from the series the strategy itself is priced on.

**The options.**
- **E0, against zero (today).** Mean of the strategy's returns, informative steps.
- **E1, excess over its own instrument held.** Mean of r - b over every bar, b the instrument's close return.
- **E2, Jensen's alpha against its own instrument held.** Intercept of r = a + beta b over every bar.
- **E3, by route.** The HOLD route against zero (its ruled comparator is cash); every other route on E2.
- **E4, a market index** (one broad benchmark for the book).
- **E5, excess over a risk-free rate.**

**What each reads on the live book (12 timing legs, 34 HOLD legs).**

| | E0 zero | E1 r - b | E2 alpha | E3 by route |
|---|---|---|---|---|
| HOLD legs with a positive edge | 13 (13 SIZED) | about 0 (r = b, entry aside) | about 0 (alpha 0, beta 1.00) | 13, as E0 |
| Timing legs with a positive edge | 5 (3 SIZED) | 5 | 5 | 5 |
| Timing legs whose sign changes from E0 | - | 6 of 12 | 2 of 12 | 2 of 12 |

(E2's two: `S-BG-0238` from +0.00150 to -0.00006, and `S-BG-12567`, in the market on every bar, from -0.00017 to
+0.0000016, which is rounding on a beta of 1.00. E1's six include `S-BG-10385`, -0.00182 to +0.00332, a leg out
of a falling instrument for most bars: E1 credits a timer for the drop it sat out.)

Timing legs, per leg (mean a bar; exposure is the share of bars with a non-zero return):

| leg | E0 status | E0 mean | E1 mean | alpha | beta | exposure |
|---|---|---|---|---|---|---|
| S-BG-0238 AMD breakout | SIZED | +0.00150 | -0.00238 | -0.00006 | 0.24 | 0.44 |
| S-BG-14325 MCK stoch_rsi | SIZED | +0.00466 | -0.00033 | +0.00068 | 0.70 | 0.66 |
| S-BG-11265 CHRW rsi_rev | SIZED | +0.00012 | +0.00051 | +0.00027 | 0.47 | 0.51 |
| S-BG-12567 DPLM ma_cross | NON_POSITIVE | -0.00017 | 0.00000 | 0.00000 | 1.00 | 1.00 |
| S-BG-7685 CHFZAR stretch | BELOW FLOOR | +0.00530 | +0.00015 | +0.00046 | 0.24 | 0.11 |
| S-BG-15164 PSO stretch | BELOW FLOOR | +0.00135 | -0.00049 | +0.00023 | 0.09 | 0.22 |

(the other six read non-positive under all three, full table in the output file). No leg's lower 95% bound is
above zero under any option: at 35 to 85 bars nothing is yet significant, so today the question is about SIZE
(the shrink sizes a positive point mean), not yet about the G6-2 look (the 1,260-bar window, `G62_WINDOW_BARS`).

**What breaks, each option alone.**
- **E0 breaks on the store.** It sized 13 pure holds and `S-BG-0238`, whose +0.0015 a bar is its 0.24 beta on a
  rising AMD with alpha -0.00006. `S-BG-12567` is a "timing" rule that was in the market on every bar (beta 1.00,
  alpha 0.00000): in a rising month E0 would size it as a timing edge it does not have.
- **E1 breaks on two things.** (i) It zeroes every HOLD leg (r = b), which re-opens the HOLD route ruling (2026-08-28
  and addendum 533 R4): a hold's edge IS its premium. (ii) It charges a partly-invested timer the premium it was
  not exposed to: `S-BG-14325` reads -0.00033 under E1 though its alpha is +0.00068 at beta 0.70. KC1 itself
  compares RISK-ADJUSTED (return per max drawdown), not raw excess, so E1 is not even KC1's comparator.
- **E2 breaks on the HOLD route** exactly as E1 (i): alpha is 0 by construction for a hold. On timing legs it does
  what the row asks (S-BG-0238 to non-positive, S-BG-14325 kept), subject to pre-mortem 1 (beta on 60 to 85 bars)
  which the store cannot score: that is the simulation's job.
- **E3** keeps the HOLD route on its ruled comparator and applies E2 to the timing legs. On the store it changes one
  live SIZED leg (S-BG-0238 to non-positive). It does not break on the store; it is exposed to pre-mortems 1, 2 and
  4, which step 3 and the simulation must answer.
- **E4 breaks on the book's shape.** The 46 legs span nine equity venues, FX crosses and BTC; S1-1's ruled
  comparator is per leg (s42_instruments P3, *"the comparator is built PER LEG (each leg's own instruments,
  held)"*), not an index; and a single index is the alternative to none of the FX or crypto legs.
- **E5 equals E0 on this account.** Cash in the screened account earns nothing and an interest rate is riba, so a
  risk-free hurdle is either zero (E0) or a riba benchmark the screen does not admit (S13: read the ledger before
  asserting anything about Sharia status; step 2 brings the source).

**The scale test (G6-2) is broken by none of this today:** no leg is near its 1,260-bar window, and the §43 text
says zero. Whether G6-2 should read alpha for timing routes is a §51 question, carried to step 3 as a separate ask.

**Four-step: step 1 of 4**

## 2. Step 2: sources, fetched and quoted

Fetched 2026-12-21 by a research leg (the `research-leg` agent), read here. "Verbatim" = read from the fetched
full text (Jensen is an OCR of the JSTOR scan); "fragment" = the fetch returned short quotes only;
**abstract-only sources are marked NOT USED** and decide nothing below.

| # | Source | Read | Grade | Quote | What it bears on |
|---|---|---|---|---|---|
| 1 | Thorp, E.O. (2006), "The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market", Handbook of Asset and Liability Management vol. 1, ch. 9, §7.1 pp. 406-409, §8.4 p. 418. https://www.Gwern.net/doc/statistics/decision/2006-thorp.pdf | full text | A (the formula is the standard one, matching MacLean-Thorp-Ziemba) | "where r is the rate of return on the remaining capital, invested in, e.g., Treasury bills." Eq. (7.3): "f* = (m − r)/s²". "f* = 1 when m = r + s² in which case the Kelly investor will select the market portfolio without borrowing or lending." Example 7.1: "For this example let r = 0. Then … f* = m/s²" | Kelly's comparator is what the UNBET capital earns. Holding the market is itself a Kelly bet |
| 2 | MacLean, Thorp & Ziemba (2010), "Good and bad properties of the Kelly criterion", appendix pp. 8-9, p. 4. https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf | full text | A | "X = (EM − r0)/σ²M which is the optimal Kelly bet"; "We call betting less than Kelly 'fractional Kelly,' which is simply a blend of Kelly and cash."; "Given the extreme sensitivity of E log calculations to errors in mean estimates, these estimates must be accurate and to be on the safe side, the size of the wagers should be reduced." | The bet's alternative is cash; estimation error shrinks the bet (the shrink `evidence_sizing` already applies) |
| 3 | Jensen, M.C. (1968), "The Performance of Mutual Funds in the Period 1945-1964", Journal of Finance 23(2), 389-416, pp. 393-400. https://www.bu.edu/econ/files/2011/01/Jensen.pdf | full text (OCR) | A | "if the portfolio manager has an ability to forecast security prices, the intercept, αj, in eq. (8) will be positive."; "a naive random selection buy and hold policy can be expected to yield a zero intercept."; "the sampling distribution of the estimate, α̂j, is a student t distribution with nj−2 degrees of freedom."; "any attempt to compare the average returns on these funds to the returns on a market index without explicit adjustment for differential riskiness would be biased against the funds." | Skill is the intercept; a hold's is zero; alpha has a t-test; raw excess (E1) is biased against a low-beta strategy |
| 4 | Sharpe, W.F. (1994), "The Sharpe Ratio", Journal of Portfolio Management (author's copy). https://web.stanford.edu/~wfsharpe/art/sr/sr.htm | full text, quoted in fragments | A | "Originally, the benchmark for the Sharpe Ratio was taken to be a riskless security."; "The t-statistic will equal the Sharpe Ratio times the square root of T (the number of returns used for the calculation)." | G6-2's "Sharpe" is a differential return against a benchmark the user chooses; its t is the same statistic the sizer's t² uses |
| 5 | Kothari, S.P. & Warner, J.B. (1998 draft), "Evaluating Mutual Fund Performance", abstract and pp. 1-13. https://www.mit.edu/~kothari/attach/kwmfjanuary98.pdf | full text (draft) | A for the method | "Our main result, however, is that the performance measures are badly misspecified. Regardless of the performance measure, there are indications of abnormal fund performance, including market-timing ability, when none exists."; "simulated mutual-fund portfolios of randomly selected stocks exhibit an average abnormal performance (Jensen alpha) of over 3% per year"; "we find that the estimated intercepts can be systematically nonzero, and are highly sensitive to index choice." | **ARGUES THE OTHER WAY**: a wrong benchmark manufactures alpha. Scope: US equities 1964-1991, monthly, a broad index as benchmark; against the equal-weighted index the alpha was -1 bp, not significant (p. 13) |
| 6 | Treynor & Black (1973), Journal of Business 46, 66-86, via Wikipedia | secondary only | C as read | (second-hand) "the weight of each stock is proportional to the alpha value divided by the variance of the residual risk" | Sizing an active bet on alpha over residual variance; its weights can be SHORT, which the screened account cannot hold. NOT USED to decide |
| 7 | Grinold & Kahn, information ratio, via a CFA Institute reading | secondary only | C | "The Sharpe ratio measures reward per unit of risk in absolute returns, whereas the information ratio measures reward per unit of risk in benchmark relative returns." | Names the distinction; its benchmark is a client's mandated index, which this book has none of. NOT USED to decide |
| 8 | Browne (1999), Finance and Stochastics 3; Browne (2000), Management Science 46(9) | abstract-only | A (journals) | "maximizes the probability that the return of the investor's portfolio beats the return of the benchmark" | abstract-only, NOT USED |
| 9 | Roll (1978), Journal of Finance 33(4); Roll (1979), JFE 7(4) | abstract-only | A | "the ambiguity introduced by being obliged to choose a market index" | abstract-only, NOT USED (its argument reaches this note through source 5) |
| 10 | Hakim, Hamid & Mydin Meera (2016), J. King Abdulaziz Univ.: Islamic Economics 29(1), 21-39 | abstract-only | A (single study) | "risk-free asset and market portfolio with non-ḥalāl constituents are irrelevant" | abstract-only, NOT USED |
| 11 | Usmani, reprinted on Maybank Islamic's fatwa page | secondary | C (a bank's page; Maybank sells Islamic banking products) | "It is, however, advisable at all times to avoid using interest even as a benchmark" | Murabaha pricing, not a performance hurdle. NOT USED to decide; E5 is set aside on the account's own arithmetic (cash earns nothing), not on this |

**What the sources say, reconciled with the two other legs.**

- **The SIZE of a bet is Kelly's question, and Kelly's comparator is what the unbet capital earns** (sources 1, 2,
  grade A). In this account the unbet capital is cash at zero, so E0's comparator is the right one FOR THE
  FRACTION, and E5 adds nothing. This is the strongest point for the status quo, and it is why E1 and E2 are wrong
  as a replacement for the sizer's arithmetic: they would size a long-only bet on a hedged quantity the account
  cannot hold (source 6's weights may be short).
- **Holding the instrument is itself a legitimate Kelly bet** (source 1: "the Kelly investor will select the market
  portfolio"). That is the HOLD route, already ruled (addendum 533 R4). So sizing a hold on its mean against cash is
  NOT the defect.
- **What a timing rule is FOR is the intercept** (source 3, grade A: forecasting ability shows as a positive alpha;
  buy-and-hold as zero). A timing rule whose edge is only its beta is a more expensive, part-time hold, and the
  estate already says so at creation: KC1, *"ANY better than buy-and-hold"* (addendum 130). So the defect is that
  this question is never asked of FORWARD evidence before capital is sized on a timer.
- **Raw excess (E1) is the wrong form** (source 3: comparing without adjusting for differential riskiness is biased
  against the lower-beta strategy). Step 1 measured the same thing on the store: E1 turned `S-BG-14325`, alpha
  +0.00068 at beta 0.70, negative.
- **The benchmark must be the strategy's own instrument, never an index** (source 5, the other way: a wrong index
  manufactures alpha, and the effect vanished against the matched equal-weight index). The own instrument is the
  narrowest benchmark there is and the one KC1 and S1-1 already rule. It is exposed to step 1's lead (the series
  must be the one the strategy is priced on).
- **Not answered by any source fetched, owed to the simulation:** (i) how noisy alpha is at 30 to 85 informative
  bars, where Jensen's own t-test (n − 2 degrees of freedom) has little power; (ii) source 3's own caution that a
  manager who SHIFTS beta (a timer moving in and out) biases a constant-beta alpha. A timer's beta is its exposure,
  which changes bar to bar, so a real timing skill may read as less alpha than it is. Both are pre-registered
  questions (grade E).

**Four-step: step 2 of 4**

## 3. Step 3: the options refined, and the recommendation

**What steps 1 and 2 leave standing.** E1, E4 and E5 are dropped (step 1 broke them; step 2 confirmed E1 is biased
against low-beta strategies and an index manufactures alpha). E2 applied to every route breaks the HOLD route
ruling. Two things stand together: the sizer's FRACTION is right against cash (Kelly's comparator is what the
unbet capital earns: sources 1 and 2), and a TIMING rule's claim on capital is its intercept over its own
instrument held (source 3; KC1 already asks this at creation). So the refinement keeps the arithmetic and adds the
question KC1 asks, forward, for timing routes only.

**E3 refined, in two forms of the intercept.**
- **E3-OLS:** Jensen's alpha, OLS of r on b over every bar. Exposed to source 3's own caution: a timer's beta is its
  exposure, which it SHIFTS, so a skilled timer's regression beta is inflated by the up-bars it chose, and its
  alpha understated.
- **E3-X (exposure-matched hold):** alpha_x = mean(r) - x̄ · mean(b), where x̄ is the share of bars the strategy held
  a position (its informative steps over all steps, the counts `evidence_sizing` already records). The benchmark is
  "hold the same instrument at the strategy's average exposure", which a pure beta carrier matches in expectation
  (alpha_x = 0) and a skilled timer beats by exactly its timing. No regression, so no estimated beta to be biased
  by the shift. On the store it reads as E2 does on the legs that matter (`S-BG-0238` non-positive: 0.0015 −
  0.44 × mean(b); computed by the gate, not asserted here).

**Where it applies (both forms):** the sizing record of every strategy whose route is not the HOLD route (the
registry's `family` is not `buy_and_hold`). A timing strategy whose intercept is not positive is sized ZERO, with
a new status beside NON_POSITIVE (say `NO_TIMING_EDGE`), its basis carrying the mean, the intercept, x̄ and the
benchmark's mean. A positive intercept leaves today's record UNCHANGED, field for field: the fraction is still
quarter-Kelly x shrink x full Kelly on the total return against cash.

**Refinements considered and dropped.**
- Shrinking on the intercept's t² instead of the mean's: it would change the shrink R-CL466-1 ruled as built
  (addendum 1008), a settled ruling re-opened. Dropped.
- Sizing the alpha alone (Treynor-Black): the weights hedge beta short, which the screened, long-only account
  cannot hold. Dropped.
- An intercept bound (lower 95% > 0) as the condition: it would make the sizer stricter than §43 for timers only,
  and at 30 to 85 bars nothing passes any bound (step 1). The POINT intercept mirrors how the sizer already treats
  the mean (`m <= 0` is NON_POSITIVE; the shrink sizes the uncertainty). Dropped for sizing; see the scale test.

**What the mechanism does that the check does not require (R3):** it states, on every timing record, how much of
the measured mean is the instrument's own drift at the strategy's exposure, so a reader sees WHY a timer is or is
not sized, and the HOLD route is named as the door the premium enters through, rather than a timer collecting it
part-time at a timer's costs.

**The scale test (G6-2) is a separate ask, R-CL1135-2, by the §51 route, never in this build's act.** §43 says
the bound on net Sharpe "shall exceed zero". With the sizing change, a timer with a non-positive intercept is
sized zero and never reaches the scale test, so the remaining case is a timer with a small positive intercept and a
large beta whose G6-2 bound clears on its beta. Engineering raises whether §43 G6-2 should, for a timing route,
read its bound on the exposure-matched excess (r - x̄·b). It is not recommended here and not built.

**The ruling this asks for, R-CL1135-1, is a POLICY, stated so it can be refused:** that the instrument's premium
enters the book only through the HOLD route, judged by its own doors, and a timing rule is sized only on evidence
that it beats holding its own instrument at its own exposure. A beta carrier DOES grow capital against cash (source
1), so refusing it capital is a choice of door, not a statistical correction.

**Recommendation.** Adopt **E3-X** for sizing: timing routes sized zero when the exposure-matched intercept is not
positive, HOLD route unchanged, the fraction otherwise unchanged; **E3-OLS** in its place only if the pre-registered
gate finds E3-X loses skilled timers that E3-OLS keeps. The gate is scored on planted worlds (no store holds enough
bars: step 1). Nothing is built before Hussain rules (a kept kind).

**Four-step: step 3 of 4**

## 4. Step 4a: pre-registration 1 (fixed before the gate is committed or runs on its seeds)

**Gate:** scripts/mc_cl1135_edge_benchmark.py (committed alone after this section)
**Code it scores through, unchanged:** `adaptive_apex/testing/evidence_sizing.py` at blob 728db7eaac224dc97d19b504573851384d05f398
**Seeds:** 20270301 and 20270302, one run each, records artifacts/mc_cl1135/run1.json and run2.json.
**Seeds already seen (design only, never scored):** 1, 2.

**What the gate does.** Planted single-instrument worlds, daily bars, b_t ~ Normal(MU, 0.02); a timer holds
x_t in {0, 1} on a two-state chain with exposure Q and switch probability 0.1 a bar; skill S is planted foresight of
the bar's sign (S = 0.04), its true exposure-matched intercept computed from the draws and reported; r_t = x_t ·
b_t; no costs (they are equal across the options, so they decide nothing between them). Worlds: W-ZERO (MU 0,
no skill), W-BETA (MU 0.0008, no skill: the planted defect), W-SKILL (MU 0 and 0.0008, S 0.04), W-NEG (MU 0.0008,
S reversed; reported only), W-HOLD (MU 0.0008, always in, the HOLD route). Q in {0.3, 0.6}; N in {250, 1260}
(1260 = `G62_WINDOW_BARS`); 400 worlds a cell. Every option sizes through the production `evidence_sizing`:
E0 is its fraction as returned; E3X zeroes a timing fraction when alpha_x = mean(r) − x̄·mean(b) ≤ 0, x̄ =
n_informative / n; E3OLS the same on the OLS intercept. All constants chosen a priori: SIGMA 0.02 a typical
single-stock daily volatility; MU 0.0008 about 20% a year, a strong drift where the defect bites; S 0.04 a skill
whose intercept is of the order of the drift's credit; switch 0.1 a bar, positions persisting about ten bars.

**Two criteria were re-formed on the design seeds, before this pre-registration, and the reason is stated:** C1
first compared E3X in W-BETA with E3X in W-ZERO; E3X also requires today's mean > 0, which cuts its share in
W-ZERO and leaves a structural gap of 0.05 to 0.10 with no credit given, so the comparator is now a timer with
NOTHING under TODAY's rule. C2 first asked an absolute 0.80; today's rule itself reaches 0.79 in one skill cell,
so the floor is now relative to E0.

**Deciding inputs:** C1, P1, C2, C3, F

**Criteria (each must hold on both seeds):**
- **C1** drift buys no more than nothing: at each Q and N, share sized by E3X in W-BETA − share sized by E0 in
  W-ZERO ≤ 0.08 (chosen a priori: about two standard errors of a difference of two shares near 0.5 over 400 worlds
  each, sqrt(2 · 0.25 / 400) = 0.035).
- **P1** the plant is seen: E0 in W-BETA − E0 in W-ZERO ≥ 0.08 at N = 1260, each Q (the same measure as C1 must
  see today's defect, or C1 proves nothing).
- **C2** skill is kept: at N = 1260, each Q and MU, E3X's share sized in W-SKILL ≥ 0.90 × E0's share there
  (chosen a priori: lose at most one in ten of the skilled timers today's rule sizes).
- **C3** HOLD identity: in every W-HOLD world, E3X's fraction equals E0's exactly.
- **F** feasibility: every deciding cell held decisions (E0 sized at least one world in it).

**Arm rule.** E3OLS replaces E3X only if E3OLS passes C1 and its W-SKILL share at N = 1260 exceeds E3X's by more
than 0.05 in some cell.

**Outcome rule.** GREEN on both seeds: E3X (or E3OLS by the arm rule) is recommended as in step 3. RED on C2 ONLY:
the recommendation stands, and the measured loss of skilled timers is put to Hussain as the price of the policy,
with the cells named. Not a silent adoption. RED on C1, P1, C3 or F: E3X is NOT recommended. The note returns to
step 3, and the failing cell is the finding.

**Reported, deciding nothing:** every cell's shares and mean sized fractions for E0, E3X and E3OLS; W-NEG; N =
250's C2 cells; the true mean intercept per cell.

**Prediction:** C1, P1, C3 and F pass on both seeds. C2 is TIGHT in the drifting q = 0.6 cell (design seeds: 0.8675
against 0.866, and 0.8675 against 0.866 again on seed 2's 0.9625), so a C2 RED in that cell alone is a real
possibility, which the outcome rule above carries to Hussain. The arm rule does not fire.

**Four-step: step 4 of 4, pre-registration 1**

## 5. Step 4b: results against pre-registration 1 at a104a080

**Gate** scripts/mc_cl1135_edge_benchmark.py committed alone at 74bb01ae, after the pre-registration and before
these results, not edited since. Records artifacts/mc_cl1135/run1.json (seed 20270301) and run2.json (seed
20270302). Feasibility read before scoring: F PASS on both seeds (every deciding cell held 190 to 390 E0 decisions).

| criterion | seed 20270301 | seed 20270302 |
|---|---|---|
| C1 drift buys no more SHARE than nothing (≤ 0.08) | PASS, -0.0925 to -0.01 | PASS, -0.09 to -0.025 |
| P1 plant seen (≥ 0.08) | PASS, 0.2575 and 0.33 | PASS, 0.265 and 0.37 |
| C2 skill kept (≥ 0.90 × E0) | **FAIL in one cell:** MU 0.0008, Q 0.6: 0.8575 against 0.873 (0.90 × 0.970); the other three cells pass | PASS, the tight cell 0.895 against 0.875 |
| C3 HOLD identity | PASS, 0 breaks | PASS, 0 breaks |
| Arm rule | does not fire | does not fire |

**Verdict under the outcome rule: RED ON C2 ONLY**, in the cell the prediction named (drift with Q 0.6). By the
pre-registered rule the recommendation stands, and the loss is a price for Hussain: in a drifting instrument E3X
sizes 86 to 90% of the skilled timers E0 sizes (W-SKILL, MU 0.0008, Q 0.6).

**Reported, deciding nothing, and it is the finding of this step.** Mean SIZED FRACTION (a fraction of equity, the
money) at N = 1260:

| cell | E0 share / fraction | E3X share / fraction |
|---|---|---|
| W-ZERO Q 0.3 (seed 1 / seed 2) | 0.545 / 0.124, 0.482 / 0.127 | 0.453 / 0.115, 0.403 / 0.124 |
| W-BETA Q 0.3 | 0.802 / 0.321, 0.748 / 0.273 | 0.535 / 0.279, 0.450 / 0.233 |
| W-ZERO Q 0.6 | 0.530 / 0.099, 0.530 / 0.099 | 0.370 / 0.084, 0.372 / 0.084 |
| W-BETA Q 0.6 | 0.860 / 0.336, 0.900 / 0.370 | 0.497 / 0.259, 0.505 / 0.259 |
| W-NEG Q 0.6 | 0.682 / 0.186, 0.665 / 0.175 | 0.147 / 0.070, 0.135 / 0.062 |

E3X brings a drift-only timer's SHARE sized down to a coin's (C1), but not its CAPITAL: a W-BETA timer still gets a
mean 0.23 to 0.28 of equity under E3X against 0.08 to 0.13 for a timer with nothing. That is 13 to 30% of the drift
credit removed, not all of it. Whenever the noisy intercept comes out positive, the fraction is the full
drift-inflated Kelly fraction `m / variance`. C1 measured the share and was satisfied by a mechanism that leaves
most of the money where it was. **Under R3, a build that does not move the verdict is itself the finding, and
E3X as specified is not recommended on this evidence.** The note returns to step 3 (section 6). Nothing changes
the criteria of pre-registration 1, and its verdict stands as recorded.

**Agreement:** the store (step 1: drift sized as edge, 13 holds and S-BG-0238), the sources (step 2: a timer's
claim is its intercept, Jensen) and the simulation (P1: E0 credits drift by 0.26 to 0.37 in share and about 0.2 of
equity in fraction) agree that the defect is real. They DISAGREE on E3X. The share-level gate passes it, and the
money-level reading shows it removes little of the credit. The disagreement is the finding taken to step 3.

## 6. Step 3 again: the option refined after pre-registration 1, and the recommendation restated

**Why a return.** Section 5's finding: E3X decides WHETHER a timer is sized on its intercept, but sizes it on its
full mean, so a drift-only timer that passes the coin-like intercept test still gets the drift-inflated fraction
(0.23 to 0.28 of equity against 0.08 to 0.13 for nothing). The money follows the numerator, so the numerator is
what must change.

**E3X-K, refined.** For a timing route only, the Kelly NUMERATOR is the exposure-matched intercept per informative
step, alpha_x / x̄ = (the timer's mean return on the bars it held) − (its instrument's mean return over every bar
of the window). Everything else is today's: the variance, the ruled shrink t²/(1 + t²) on the mean's t² (R-CL466-1
unchanged), the quarter fraction, the cap, the 30-observation floor. Then:

    fraction = min( E0 fraction ,  0.25 · shrink · min(alpha_x / x̄ / variance, FULL_KELLY_CAP) )   (0 if alpha_x ≤ 0)

**The min with E0 is new in this step and is the sources' own bound.** Kelly's comparator is what the unbet capital
earns (sources 1 and 2: cash here), so m / variance is the growth-optimal ceiling for this account. A timer that
sat out a falling instrument has an intercept ABOVE its mean (live: `S-BG-11265`, numerator 0.00012 under E0 and
0.00057 under the intercept), and sizing on the intercept would bet past the cash Kelly. The benchmark may only take
credit away.

**On the store (the six live timing legs SIZED or positive, numerators per informative step):** `S-BG-0238` 0.00150 →
−0.00154 (sized zero: AMD's own window mean is 0.00305); `S-BG-14325` 0.00466 → 0.00127 (kept, about a quarter of
today's fraction); `S-BG-11265` 0.00012 → capped at today's (the min). HOLD legs unchanged.

**On the seen design seeds 1 and 2 (N = 1260, mean fraction; reported here as design, not scored):** a drift-only
timer falls from 0.30-0.33 (E0) to 0.075 (Q 0.6) and 0.14-0.15 (Q 0.3), against a timer with nothing at 0.10-0.13.
**The price:** a skilled timer with no drift keeps 0.94 of its E0 capital at Q 0.3 but only 0.72 to 0.73 at Q 0.6,
because the window's benchmark mean is itself a noisy estimate subtracted from the signal (at N = 1260, its standard
error 0.02 / sqrt(1260) = 0.00056 is the size of the planted intercept per held bar).

**Considered and not tested (named for the ruling, not recommended):** estimating the instrument's drift from its
longer cached history before the window, which would cut that noise. It changes what "beats holding" means (the
expected premium, not the window's realised one), so it is a separate design, not a tuning of this one.

**Recommendation, restated.** Adopt **E3X-K** for sizing: a timing route's Kelly numerator is its exposure-matched
intercept, never more than today's fraction, sized zero when the intercept is not positive; the HOLD route and every
ruled piece of the sizer unchanged. The price to put to Hussain: about a quarter of a skilled high-exposure timer's
capital, measured on the gate. R-CL1135-2 (G6-2 by §51) stands as raised in section 3, not recommended.

**Four-step: step 3 of 4 (restated after pre-registration 1)**

## 7. Step 4c: pre-registration 2 (fixed before gate 2 is committed or runs on its seeds)

**Gate:** scripts/mc_cl1135_edge_benchmark_2.py (committed alone after this section)
**It loads the worlds of** `scripts/mc_cl1135_edge_benchmark.py` at blob 74f055f1811fd704105814ad322797054074b1ad
(unchanged since pre-registration 1, its `draw` and constants reused, the blob checked at run time)
**Code it scores through, unchanged:** `adaptive_apex/testing/evidence_sizing.py` at blob 728db7eaac224dc97d19b504573851384d05f398
**Seeds:** 20270303 and 20270304, one run each, records artifacts/mc_cl1135/run3.json and run4.json.
**Seeds already seen (design only, never scored):** 1, 2. Seeds 20270301 and 20270302 were scored under
pre-registration 1 and are not reused.

**What the gate does.** The worlds of pre-registration 1 at N = 1260 (Q 0.3 and 0.6; W-ZERO, W-BETA, W-SKILL at
MU 0 and 0.0008, W-NEG, W-HOLD; 400 worlds a cell), scored on MEAN SIZED FRACTION (the money) as well as share.
E0 is the production fraction; E3XK is section 6's formula, computed from the production record's own fields
(`n`, `n_informative`, `variance`, `shrink`, `sized_fraction`, `status`) and the instrument's returns.

**How the money criteria were set.** C4, P2 and C5's thresholds were set AFTER the design seeds 1 and 2 were
read (section 6 reports them). They test whether the design reading REPRODUCES on fresh seeds. They do not show
that the price is acceptable: that is Hussain's ruling, and the outcome rule carries it to him.

**Deciding inputs:** C1, C4, P2, C5, C3, C6, F

**Criteria (each must hold on both seeds, at N = 1260, each Q):**
- **C1** share (as pre-registration 1): share sized by E3XK in W-BETA − share sized by E0 in W-ZERO ≤ 0.08.
- **C4** drift buys little money: mean fraction by E3XK in W-BETA ≤ 1.5 × mean fraction by E0 in W-ZERO (design:
  0.77 to 1.27).
- **P2** the plant is seen by C4's measure: mean fraction by E0 in W-BETA ≥ 2.0 × E0 in W-ZERO (design: 2.5 to 3.3).
- **C5** skill money is kept, at MU 0: mean fraction by E3XK in W-SKILL ≥ 0.65 × E0's there (design: 0.72 to 0.94).
- **C3** HOLD identity: every W-HOLD world, E3XK's fraction equals E0's exactly.
- **C6** never above today: in every world of every cell, E3XK's fraction ≤ E0's.
- **F** feasibility: every deciding cell held decisions (E0 sized at least one world).

**Reported, deciding nothing:** the share criterion C2 of pre-registration 1 (E3XK's sign rule is E3X's, so its
shares sized are identical by construction, and section 5 already scored them on fresh seeds); W-SKILL at MU 0.0008
by money (its E0 includes the drift credit, so it is no comparator for skill); W-NEG; every cell's shares and
fractions.

**Outcome rule.** GREEN on both seeds: E3X-K is recommended as in section 6, with C5's measured skill-money ratio
stated as the price. RED on C5 only: the recommendation stands, and the larger measured price goes to Hussain with
the cells named. RED on C1, C4, P2, C3, C6 or F: E3X-K is NOT recommended, and the note returns to step 3.

**Prediction:** all pass on both seeds. C5 is the closest at Q 0.6 (design 0.72 to 0.73 against 0.65).

**Four-step: step 4 of 4, pre-registration 2**

## 8. Step 4d: results against pre-registration 2 at a65d43fa

**Gate 2** scripts/mc_cl1135_edge_benchmark_2.py committed alone at 07df03e4, after pre-registration 2 and
before these results, not edited since; it loaded gate 1 at its pinned blob 74f055f1 on both runs. Records
artifacts/mc_cl1135/run3.json (seed 20270303) and run4.json (seed 20270304). Feasibility read before scoring: F
PASS on both (181 to 352 E0 decisions in every deciding cell).

| criterion | seed 20270303 | seed 20270304 |
|---|---|---|
| C1 share (≤ 0.08) | PASS, 0.015 and 0.04 | PASS, -0.0275 and 0.0225 |
| C4 drift money (≤ 1.5 × nothing) | PASS, 1.37 (Q 0.3) and 0.81 (Q 0.6) | PASS, 0.97 and 1.06 |
| P2 plant seen (E0 ≥ 2 × nothing) | PASS, 2.84 and 3.34 | PASS, 2.24 and 4.45 |
| C5 skill money at MU 0 (≥ 0.65 of E0) | **FAIL at Q 0.6: 0.633**; Q 0.3 0.888 | PASS, 0.910 and 0.671 |
| C3 HOLD identity | PASS, 0 breaks | PASS, 0 breaks |
| C6 never above today | PASS, 0 worlds | PASS, 0 worlds |

**Verdict under the outcome rule: RED ON C5 ONLY**, in the cell the prediction named as closest (Q 0.6). By the
pre-registered rule the recommendation stands, and the measured price goes to Hussain with the cells named.

**What E3X-K does to the money, mean sized fraction of equity (E0 → E3X-K), seeds 20270303 / 20270304:**

| world | Q 0.3 | Q 0.6 |
|---|---|---|
| W-ZERO (nothing) | 0.101 → 0.069, 0.135 → 0.092 | 0.104 → 0.042, 0.076 → 0.031 |
| W-BETA (drift only: the defect) | **0.287 → 0.139, 0.303 → 0.130** | **0.348 → 0.084, 0.339 → 0.081** |
| W-SKILL, MU 0 (skill, no drift) | 0.367 → 0.326, 0.403 → 0.367 | 0.227 → 0.143, 0.261 → 0.175 |
| W-SKILL, MU 0.0008 (skill + drift) | 0.640 → 0.497, 0.654 → 0.493 | 0.585 → 0.290, 0.597 → 0.294 |
| W-NEG (anti-skill + drift) | 0.075 → 0.007, 0.092 → 0.018 | 0.165 → 0.013, 0.149 → 0.013 |
| W-HOLD (the HOLD route) | 0.359 → 0.359, 0.386 → 0.386 | |

**The price, stated for the ruling.** The drift credit goes: a drift-only timer drops from 2.2 to 4.5 times the
capital of a timer with nothing to 0.8 to 1.4 times it. The anti-skilled timer that drift was carrying is cut to
almost nothing (0.15 to 0.01). In return, a SKILLED timer keeps 0.89 to 0.91 of its capital at 30% exposure, but
only **0.63 to 0.67 at 60% exposure**, because the window's benchmark mean is a noisy estimate subtracted from the
signal. A skilled timer in a drifting instrument also loses the drift part of its size (0.59 to 0.29 at Q 0.6): that
loss is the policy itself (the premium's capital belongs to the HOLD route), not noise.

**Agreement:** the store (step 1: 13 pure holds and S-BG-0238 sized on drift), the sources (step 2: the sizing
comparator is cash for the FRACTION, skill is the intercept, the benchmark is the own instrument) and the
simulation (P2: E0 gives drift 2.2 to 4.5 times the capital of nothing; C4: E3X-K brings it to 0.8 to 1.4) agree on
the defect and that E3X-K removes it. They DISAGREE on its cost. The sources are silent on a window benchmark's own
noise, and the simulation prices it at a third of a high-exposure skilled timer's capital. That price is the
decision put to Hussain, together with the policy (section 3: the premium enters through the HOLD route).

**Recommendation, final:** adopt **E3X-K** for sizing (section 6), at the price above. HOLD route unchanged. Nothing
is built before the ruling (a kept kind). R-CL1135-2 (whether §43 G6-2 reads the exposure-matched excess for timing
routes, by §51) is raised, not recommended.

**Four-step: READY**

## 9. Step 4e: pre-registration 3 (fixed before gate 3 is committed or runs on its seeds)

**Why a third.** `tools/ask_readiness.py` read the note NOT READY on F2: pre-registration 2 declares deciding inputs
and its records carry no `feasibility` block read before scoring (`prereg_feasibility.require_inputs`, R-CL951-1
o4e, addendum 1542). Gate 2 cannot be edited after its results, so a wrapper runs it unchanged and declares the
block first. Nothing else moves.

**Gate:** scripts/mc_cl1135_edge_benchmark_3.py (the wrapper, committed alone after this section)
**Gate under test:** `scripts/mc_cl1135_edge_benchmark_2.py` at blob a481bf4b67c796fb5e46d9cefcc297327c849f36
**It loads, through gate 2:** `scripts/mc_cl1135_edge_benchmark.py` at blob 74f055f1811fd704105814ad322797054074b1ad
**Code it scores through, unchanged:** `adaptive_apex/testing/evidence_sizing.py` at blob 728db7eaac224dc97d19b504573851384d05f398
**Seeds:** 20270305 and 20270306, one run each, records artifacts/mc_cl1135/run5.json and run6.json.
**Seeds already seen or scored, not reused:** 1, 2 (design), 20270301 to 20270304 (scored).

**The feasibility block, declared before scoring.** Each planted world is one sizer decision, so each input's count
is fixed by the design before any draw: C1, C4 and P2 read W-ZERO and W-BETA at two Q (4 cells × 400 = 1,600
decisions); C5 reads W-SKILL at MU 0 at two Q (800); C3 reads W-HOLD (400); C6 reads every cell (11 × 400 =
4,400); F reads the six deciding cells (2,400). The floor is the module's FLOOR, one decision.

**Deciding inputs:** C1, C4, P2, C5, C3, C6, F

**Criteria, outcome rule, reported items and prediction: as pre-registration 2 (a65d43fa), unchanged,** at N =
1260, each Q, on both seeds: C1 share ≤ 0.08; C4 E3X-K's fraction in W-BETA ≤ 1.5 × E0's in W-ZERO; P2 E0 in W-BETA
≥ 2.0 × E0 in W-ZERO; C5 E3X-K's fraction in W-SKILL at MU 0 ≥ 0.65 × E0's; C3 HOLD identity exact; C6 never above
E0; F every deciding cell held decisions. GREEN: E3X-K recommended with C5's ratio as the price. RED on C5 only: the
recommendation stands, with the larger price named. RED on any other: not recommended, back to step 3. The wrapper
adds only the block and the blob check. Prediction: as before, with C5 at Q 0.6 the closest (pre-registration 2's
seeds read 0.633 and 0.671), so a C5-only red is likely on one seed.

**Four-step: step 4 of 4, pre-registration 3**

## 10. Step 4f: results against pre-registration 3 at 1a66fac2

**Gate 3** scripts/mc_cl1135_edge_benchmark_3.py (the wrapper) committed alone at f62f150d, after pre-registration
3 and before these results, not edited since; gate 2 loaded at its pinned blob a481bf4b on both runs. Records
artifacts/mc_cl1135/run5.json (seed 20270305) and run6.json (seed 20270306), each carrying the `feasibility` block
declared before scoring: C1 1,600, C4 1,600, P2 1,600, C5 800, C3 400, C6 4,400, F 2,400 decisions, none below the
floor.

| criterion | seed 20270305 | seed 20270306 |
|---|---|---|
| C1 share (≤ 0.08) | PASS, -0.0475 and -0.0225 | PASS, -0.015 and -0.0775 |
| C4 drift money (≤ 1.5 × nothing) | PASS, 0.98 (Q 0.3) and 0.82 (Q 0.6) | PASS, 0.97 and 0.69 |
| P2 plant seen (E0 ≥ 2 × nothing) | PASS, 2.17 and 3.76 | PASS, 2.24 and 3.36 |
| C5 skill money at MU 0 (≥ 0.65 of E0) | PASS, 0.887 and 0.656 | **FAIL at Q 0.6: 0.634**; Q 0.3 0.880 |
| C3 HOLD identity | PASS | PASS |
| C6 never above today | PASS, 0 worlds | PASS, 0 worlds |
| F feasibility | PASS | PASS |

**Verdict under the outcome rule: RED ON C5 ONLY**, in the predicted cell. The recommendation stands and the price
goes to Hussain. Over the four fresh seeds of pre-registrations 2 and 3, a skilled timer at 60% exposure keeps
**0.633, 0.671, 0.656 and 0.634** of its capital (at 30% exposure 0.888, 0.910, 0.887, 0.880). A drift-only timer
gets 0.69 to 1.37 times the capital of a timer with nothing, against 2.17 to 4.45 times under today's rule.

**Agreement:** unchanged from section 8, now on four fresh seeds. The store, the sources and the simulation agree
on the defect and that E3X-K removes it. They disagree only on the cost, which the sources do not price and the
simulation does: about a third of a high-exposure skilled timer's capital, about a tenth at low exposure.

**Recommendation, final:** adopt **E3X-K** (section 6), at that price; the HOLD route unchanged; nothing built before
the ruling (a kept kind). R-CL1135-2 (G6-2 by §51) raised, not recommended.

**Four-step: READY**

*Dated note, 2026-12-22 (session A7; standing rule of addendum 1833, full text only): the checker's re-fetch read
sources 1, 2, 3 and 5 as UNFETCHABLE and source 4 as summary-only. All five are open access, so each was fetched
RAW from the URL in step 2 (curl, then pypdf or an HTML strip) and read in full. Not committed (copyrighted); cited
by URL and the sha256 prefix of the bytes fetched: Thorp 2006, 44 pages, 73c6e1db75263c67; MacLean, Thorp & Ziemba
2010, 11 pages, 19fdf106faf5074e; Jensen 1968, 29 pages, 8bfa169244fff2af (a text layer, read without OCR);
Kothari & Warner 1998, 49 pages, 3e51fc24ef8a9098; Sharpe 1994, HTML, 51c9cc84bfc04b6e. **All sixteen quotes of step 2
are verbatim in the full texts.** Kothari & Warner's equal-weighted-index scope is confirmed too: *"the average
Jensen alpha and the Fama-French three-factor model alpha are one basis point or less in absolute magnitude and
statistically indistinguishable from zero."* Nothing moves: the recommendation (E3X-K) and its price stand. Sources
6 to 11 stay as graded (secondary or abstract-only, NOT USED to decide).*
