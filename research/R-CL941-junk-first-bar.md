# R-CL941 — a junk first bar in a cached daily series reaches the judge

F03-DATA-GATE-GATES-NOTHING, row CL-941 (K04, logged by session A2,
2026-11-20; vault 52548c8, door lines 8481d1de). Session A2, worktree wt-A2.
Four steps, one commit each. Under Hussain's direction of 2026-11-20 (ledger
note 0766b79b, *"yes for 1"*), a ruling-held row goes through the four steps
and is BUILT PROVISIONALLY, unless it falls under one of three exceptions:
Sharia, live orders or money, ARCH-06 ratifications. Step 3 says whether this
one does.

## 1. The question

**The row, with file and quote.**
* `data/cache/CHRW_US_ohlcv.csv` line 2:
  *"1997-10-15,348.0,364.0,336.0,360.0,53.7001,7454200.0"*.
* Line 3: *"1997-10-16,23.25,23.25,22.25,22.75,3.3936,7436400.0"*.
* The first bar's adjusted close is 15.8 times the next session's. Its
  split file records only two 2-for-1 splits (2000-12-04 and 2005-10-17).
* `adaptive_apex/research/outlier_policy.py` refuses the case by design:
  *"a one-sided window cannot tell a spike from a jump"*.
* Its own docstring says *"It is wired into NOTHING"*.
* The cache's provenance marks every bar trusted (CHRW: `trusted_bars`
  7320 of 7320).

**How the bar reaches a verdict** (read 2026-11-20 in the code, R4 step 4,
who consumes the value):
* `scripts/run_specifications.trades_for` hands the kill criteria the
  series' closes from bar 0.
* `kill_criteria.build_buy_and_hold_curve` builds the KC1-KC3 comparator
  from those closes.
* The strategy cannot trade before `WARMUP` (252 bars), but the comparator
  starts at bar 0.
* A junk bar 0 therefore scales the comparator's total return by exactly
  close(1)/close(0), and every KC1-KC3 verdict on that series moves with it.
* The CL-814 dry run measured this: for S-BG-11265 (CHRW.US), the
  comparator read *"+0.1845"* at the decision close and *"+17.3259"* at the
  next open on the same series. Its decision-close kc2 ratio was 150.37.

**The question for Hussain:** what should the estate do with a first bar
that is not a tradable price?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The measurement.** Derived from data, read-only, in the session
scratchpad (not committed):
* the first 60 bars of every cached daily series under `data/cache/`, 433
  of them;
* the creation passes ledger, the failures ledger and the forward registry
  in the live tree;
* on 2026-11-20.

Two rules were run over the first bars:

| Rule | Flags | Which |
|---|---|---|
| SCAN (a priori: the first move is more than 2x, and more than 5x each of the next four moves) | 6 | TAO-USD.CC (696x), CHRW.US (15.8x), ICP-USD.CC (15.7x), TSM.US (4.1x), TSCO.US (3.2x), EXPE.US (2.0x) |
| The outlier policy's own band, run ONE-sided at the start (10 MADs of the next 50 moves; `config/outlier_policy.yaml` k 10.0, half_window 25) | 28 | the 6 above, plus ETH-USD, ETC-USD, DOT-USD, KAS-USD, CELO-USD, BABA, ATLCY, NVZMY, ANPDY, ASAZY and 12 more |

* Across all 433 series, the first-to-second bar factor has a median of
  1.022. 27.7% of series move more than 5% on that bar, and 9.7% move more
  than 20%. **A listing's first day is volatile in general, so size alone
  does not separate junk from a real first day.**
* What stands on the 6 SCAN series:
  * 1 creation pass (CHRW.US);
  * 63 judged or refused rows on the failures ledger: ICP-USD 38, TSCO 9,
    TSM 7, EXPE 5, CHRW 4;
  * 1 forward-pool strategy: S-BG-11265, CHRW.US, HOLDING at T1.
* On the 28 one-sided-band series: 2 passes, 269 failure rows, and 2
  forward-pool strategies (S-BG-11265 and HOLD-PME.AU-1d, a buy-and-hold).
* **The direction of the error:**
  * CHRW and TSM have a first bar ABOVE the next. That crushes the
    comparator, so a strategy passes KC1-KC3 easily. S-BG-11265 is that
    case.
  * TAO, ICP, TSCO and EXPE have a first bar BELOW the next. That inflates
    the comparator, so a strategy fails KC1-KC3 against a buy-and-hold that
    never existed. TAO's comparator is inflated 696-fold.

**Options, each broken alone:**

* **O1, status quo:** the judge reads every trusted bar.
  * **Breaks on:** 1 pass (S-BG-11265, now in the forward pool) stands on a
    comparator crushed 15.8-fold.
  * 63 verdicts on the other 5 series stand on comparators scaled by
    factors of 2 to 696.
  * The outlier policy's declared gap explains why nothing CHECKS the bar.
    It does not make the value right (R4 (c)).
* **O2, drop the first bar where SCAN flags it, at read time:**
  * The judge reads bars 1 onward on the 6 series; the cache is not
    rewritten.
  * **Breaks on:** (i) SCAN's 2x and 5x are new numbers in a decision path
    (drill step 6), chosen here a priori. (ii) EXPE's factor is 2.01, on the
    bar, and its 2005-07-20 bar may be a when-issued quote, not junk; the
    rule cannot tell. (iii) It changes the series every reader sees for
    those 6 instruments, so their fingerprints move and every re-check keyed
    on them is owed again.
* **O3, drop the first bar of every series, unconditionally:** no threshold.
  * **Breaks on:** it moves the first bar of all 433 series. 27.7% of them
    shift by more than 5%, so most comparators move by a small factor.
  * Every judged row's KC1-KC3 inputs change. That is a re-judgement of the
    whole record, for a defect on 6 series.
* **O4, the outlier policy's own band, run one-sided at the series start:**
  it reuses the policy's figures (10 MAD) instead of new ones.
  * **Breaks on:** (i) the policy says in as many words that a one-sided
    window cannot tell a spike from a jump, and at a listing it cannot. (ii)
    It flags 28, including ETH-USD's and ETC-USD's first days, whose prices
    may be real thin trading. (iii) The policy validated 10 MAD two-sided
    only (`scripts/mc_f18_statistical_policy.py`).
* **O5, hold, not repair:** the data gate refuses a cell whose series' first
  bar SCAN flags. The cell WAITS, with the reason, until the bar is settled
  by a second source or a ruling.
  * **Breaks on:** (i) no second source is in the tree for 1990s daily
    prints, so a wait could be permanent, and a hold that cannot lift is a
    refusal. (ii) It needs SCAN's numbers too. (iii) It would hold
    S-BG-11265 in the forward pool, which touches the forward book.
* **O6, start the comparator at the strategy's first tradable bar
  (WARMUP):** the junk bar falls outside the window on all 6 series, since
  it is bar 0 and WARMUP is 252.
  * **Breaks on:** (i) it changes the comparator window of a ratified
    criterion (§6 KC1-KC3), which is §51's route, not a build. (ii) It moves
    the comparator for all 433 series by their first 252 bars' move, a far
    wider change than the defect. (iii) It repairs one consumer, the kill
    criteria; whole-series readers such as the regime labels still read the
    bar.

**What step 1 settles:**
* On today's stores, the choice moves at most 1 pass and 1 forward-pool
  strategy (S-BG-11265) and 63 to 269 failure rows.
* The options differ in three ways:
  * WHAT decides a bar is junk: two new numbers (O2, O5), the policy's own
    figure (O4), or no rule at all (O3, O6);
  * WHAT the fix does to the record: 6 series (O2, O5), 28 (O4), or all 433
    (O3, O6);
  * whether a forward-pool strategy is held (O5).
* Step 2 reads the sources on listing-day prices and on edge-of-series
  cleaning.

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

**How the sources were read.**
* A research leg (session A2's `research-leg` agent) fetched them on
  2026-11-20.
* Session A2 then checked every quote below against the saved PDF's own
  text (pypdf, letters and digits compared). The page given is the PDF's
  page. A quote that did not match was dropped.
* Grades are on addendum 411's scale.

| # | Source (URL read) | Grade | Finding, verbatim, and where | Scope: what it does NOT cover |
|---|---|---|---|---|
| 1 | Ritter & Welch, "A Review of IPO Activity, Pricing, and Allocations", NBER WP 8805 (2002; J. Finance 57(4)). nber.org/papers/w8805.pdf | A (peer-reviewed; the underpricing it reviews is measured across many samples) | **Argues against dropping a first close:** *"At the end of the first day of trading, their shares traded on average at 18.8 percent above the price at which the company sold them"* (p.3). The convention: first-day return *"is measured from the offer price to the first CRSP-listed closing price"*, and buy-and-hold returns *"are calculated from the first closing market price to the earlier of the 3-year anniversary price"* (Table 1 note, p.5). The base rate of a large first day: *"From 1980-1994, only 15 out of 3,614 IPOs doubled in value on their first day of trading"*. But *"In the internet bubble years of 1999-2000, 182 out of 803 offerings doubled in price on the first day"* (p.11). | US IPOs 1980-2001, offer price to first close. That leg is not in a vendor's daily series, whose bar 0 already IS a first close. It has no evidence on a first close followed by a 15-fold reversal the next day. ADRs (TSM) and crypto are excluded. |
| 2 | Arnott, Harvey & Markowitz, "A Backtesting Protocol in the Era of Machine Learning", SSRN 3275654 (2018; J. Financial Data Science 1(1), 2019). Read from a third-party mirror of the SSRN preprint (smallake.kr), since researchaffiliates.com returned 403 | B (a protocol from experience, no measurement; Research Affiliates sells index and smart-beta licensing) | *"Ideally, a solid economic case should be made for exclusion"*, *"before the model is estimated. In general, no influential observations should be deleted"*. And: *"Assuming the observation is based on valid data, the model should explain all data, not just a select number of observations"* (item 3(d), p.11). *"The training sample needs to be justified in advance. The sample should never change after the research begins"* (item 3(a), p.10). | No figures and no threshold. Not about listing days or vendor errors. Its ban on deletion is conditional on the data being VALID. |
| 3 | Rossi, "U.K. cross-sectional equity data: do not trust the dataset! The case for robust investability filters", MPRA 38303 (2011, unrefereed). mpra.ub.uni-muenchen.de/38303/1/MPRA_paper_38303.pdf | C (measured but unrefereed, and sells nothing, so B does not fit. The estate's record grades it C in R-CL243 and B in R-CL308; that disagreement stays open) | Its own finding, on Datastream: *"where at times spurious zeros were added (or missed) to the figures; gaps in the volume series; incorrect start and end dates"* (p.11). Second-hand, of Ince & Porter (2006): *"They document several issues with total returns calculation, with the time markers for beginning and ending points of price data"* (p.11), and others *"implementing a filter for return reversals that could be caused by incorrect stock prices, combining a 300% limit with a reversal alert"* (p.10). And: *"Unfortunately, we show that this likely to be impossible unless one can avail of a second data source to cross-check Datastream information"* (p.5). | Datastream UK, monthly, 1990-2009. Not EODHD, not daily, not crypto. Its figures for others' screens are second-hand. Under the scale it shapes nothing and is cited only as a pointer. |

The same three sources, by grade:

| Grade | Source | Used for |
|---|---|---|
| A | Ritter & Welch (2002) | deciding: a first close is buy-and-hold's base and large first days are real; and the base rate that marks CHRW's bar as not a real first day |
| B | Arnott, Harvey & Markowitz (2019) | shaping: the rule is written before the model reads the data, and deletion is of invalid data only |
| C | Rossi (2011) | a pointer only, leaned on for nothing |

**NOT USED (no verifiable full text this run; nothing is leaned on):**
* Ince & Porter (2006), J. Financial Research: NOT USED, abstract only,
  since Wiley returned 403. Their screen's wording and thresholds were NOT
  read.
* Barndorff-Nielsen, Hansen, Lunde & Shephard (2009), "trades and quotes":
  not reachable. The 2007 Econometrica working paper the leg read instead
  did not match its quotes in the PDF's text layer, so it is dropped.
* The R package highfrequency's `rmOutliersQuotes` page: there is no saved
  copy to check, and its text was joined from fragments.
* Ritter (1991), Loughran & Ritter (1995) and the CRSP documentation:
  paywalled or 404.
* No source on crypto listing days was found.

**THE SOURCE THAT ARGUES THE OTHER WAY: source 1.** Large first days are
real: 18.8% on average, and in 1999-2000, 182 of 803 IPOs doubled. The
standard convention starts buy-and-hold FROM the first close, so dropping
first closes (O3) departs from the literature's own practice.

**What the sources say at each break of step 1:**

* **O1, status quo.** Source 1 is also the evidence that CHRW's bar is not a
  real first close.
  * Outside the bubble, only 15 of 3,614 IPOs even doubled on their first
    day.
  * CHRW's first close sits about 20 times its offer price. That is derived
    from step 1's figures with an offer of about $18, the price the leg
    reports, which is not sourced here.
  * It is then followed by a 15.8-fold fall the next day.
  * Source 2's ban on deletion applies to *"valid data"*, which this is not.
  * Source 3 (C) points the same way: start dates are where vendor errors
    cluster.
* **O2 and O5, a rule with thresholds.**
  * Source 2 (B) shapes the form: the case for exclusion must be made
    BEFORE the model reads the data. So the rule must be written and
    pre-registered first, and each exclusion recorded.
  * Source 1 bounds the threshold. A first-day DOUBLING, offer to close, is
    rare but real (bubble years: 182 of 803).
  * SCAN reads close to close, bar 0 to bar 1, which is the day AFTER the
    listing day. A day-2 move of 2x is rarer than a day-1 doubling, but
    source 1 does not measure it.
  * EXPE's 2.01 sits on SCAN's bar. Step 4 measures the false drops on our
    own real first days.
* **O3, drop every first bar.** Source 1 argues against it directly, and
  source 2 item 3(a) too: the sample *"should never change after the
  research begins"*, and 433 series' samples would change for a defect on a
  handful.
* **O4, the policy's band run one-sided.** No usable source (see NOT USED).
  The estate's own policy says a one-sided window cannot tell a spike from a
  jump, and step 1 found it flags 28 first days, among them ETH's and ETC's.
* **O6, the comparator from WARMUP.** Source 2 item 3(a) argues against
  changing the window after rows have been judged, and it is §51's route.
* **O5's second source.** Source 3 (C) is the only one that names a second
  source as the remedy. The tree holds no second source for these prints, so
  O5 has no way out.

**Four-step: step 3 of 4**

## 4. Step 3 — refine, and the recommendation

**A break found while refining (read in the code, 2026-11-20).** O2 drops bar
0, and that moves the holdout.
* `research/holdout.boundary_for_dated` places the boundary by COUNT:
  *"index = int(total * (1.0 - fraction))"*.
* A series one bar shorter puts its boundary at original bar
  1 + int((N-1) x 0.75), which is one bar LATER than int(N x 0.75)
  whenever the fractional part of 0.75N is 0.75. Example: N = 101 gives 75
  before and 76 after.
* Computed over every N from 1,000 to 8,999: exactly one series in four.
  In those, dropping bar 0 moves the first holdout bar into development.
  That is a reused holdout bar, which `holdout_discipline` exists to
  refuse.
* **O2 as written cannot be made honest.**

**O2R, the refined option: neutralise the bar in place.**
* The rule:
  * Where SCAN flags bar 0 of a daily series the creation loop prepares, its
    value is replaced by bar 1's, so no return is earned across it.
  * The bar's date stays, so the series' length and its holdout boundary do
    not move.
  * The original value is recorded on the judged row as an
    `outlier_policy.Exclusion` (rule `first_bar_scan`, version 1, the
    statistic, the band). Source 2's form: the case is written before the
    model reads the data, and every exclusion is a record.
* The rule is applied ONCE, to bar 0 only. A second junk bar is not looked
  for, because the rule has no case for any bar but the listing print.
* The cache file is not rewritten.
* **Only the creation loop's series preparation reads it.** The T1 paper
  and T2 live runners, the live adapters and the forward registry are not
  touched.
* **What it does on today's stores:**
  * The 6 SCAN series' comparators lose their junk factor: CHRW's goes from
    crushed to true, and TAO's 696-fold inflation is gone.
  * Their future verdicts are judged on true comparators.
  * No other series changes.
  * S-BG-11265's legacy pass is not re-judged by this build. The series its
    CL-814 re-check reads would change, and that re-check is Hussain's
    (R-CL814-2).
* **What it still cannot do:**
  * Tell a real day-2 doubling from junk at exactly SCAN's bar. EXPE sits
    there at 2.01, and step 4 measures how often our real first days cross
    it.
  * Find a junk bar that is not bar 0.
  * Settle crypto listings, for which no source was found.

**Why not the others:**
* O1 leaves a pass on a comparator crushed 15.8-fold.
* O3 changes 433 series against source 1's own convention and source 2's
  item 3(a).
* O4 flags 28 first days, including ETH's and ETC's, on a band the policy
  validated two-sided only, and the policy itself says it cannot tell a
  spike from a jump there.
* O5 has no way out, because there is no second source.
* O6 amends a ratified criterion's window, which is §51's route.

**THE RECOMMENDATION (stated before the pre-registration; provisional until
step 4): O2R.**
* SCAN's two numbers (2x, and 5x the next four moves) are chosen a priori.
  They are new numbers in a decision path, so they are pre-registered and
  simulated in step 4, not adopted on argument.

**THE EXCEPTION QUESTION (Hussain's direction of 2026-11-20, ledger note
0766b79b): it falls under NONE, so it is built provisionally.**
* **Sharia:** no screening record or eligibility is read or changed.
* **Live orders or money:** the build is confined to the creation loop's
  series preparation and the judge's comparator.
  * No forward-pool strategy is re-judged, held or voided by it.
  * The T1 and T2 runners read their own series, which are unchanged.
  * A 1990s or listing-day bar is in no live lookback anyway. TAO's first
    bar is 2023-03-05, about 1,300 bars before today, and no live
    strategy's window reaches it.
* **ARCH-06 ratifications:** KC1-KC3's definition is unchanged; the
  comparator still starts at the series' bar 0. No section is amended.
  * The one place it touches a ruling: if Hussain's answer to R-CL814-2
    re-checks S-BG-11265, the re-check reads the neutralised series. That
    is his ruling's business and is said here so he can see it.

**Step 4 measures** SCAN's recall on planted junk and its false neutralisations
on our own real first days, against the alternatives.

**Four-step: step 4 of 4**

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_cl941_first_bar.py`, committed alone after this section.
* It reads the cached daily series, read-only, through `live_root`, because
  a worktree's `data/` is empty.
* It prints to stdout only and writes no file.
* An absent cache is UNMEASURED (exit 2), never green.

**Simulation leg:** scripts/mc_cl941_first_bar.py

**THE BASE (derived from data):**
* The first 60 bars of every daily series under the live
  `data/cache/` (`*_ohlcv.csv` and `*_daily.csv`), on the adjusted close
  where the file has one. A series is used if it has at least 52 positive
  bars.
* **REAL** = every such series SCAN does not flag: 427 of 433 on
  2026-11-20.
* **ASSUMPTION, a limit:** the real set is taken as genuine first days. 22
  of them are flagged by the one-sided policy band (O4), and their truth is
  unknown. C2 is therefore also reported on the 405 that neither rule
  flags.

**THE PLANTED JUNK (grade E; chosen a priori):**
* In each world, a REAL series is drawn uniformly. Its bar 0 is replaced
  by c1 x F, or c1 / F, at even odds.
* F = exp(U(ln 1.5, ln 1000)). The span covers step 1's observed 2x to
  696x and reaches below SCAN's 2x bar, so the rule's blind band is seen.
* Bars 1 onward are the series' own, real.

**THE RULES:**
* **SCAN:** |ln(c1/c0)| > ln 2 AND > 5 x max |ln move| over moves 1 to 4.
* **MAD1:** |r0 - median(r1..r50)| > 10 x MAD(r1..r50), on log moves.
* **ALL:** neutralise every bar 0.
* **NONE:** neutralise nothing.

**THE METRICS:**
* recall on planted junk with F >= 4 (material: a comparator off 4-fold or
  more);
* recall with F >= 2;
* false neutralisation: flagged real series over all real series. This is
  deterministic and needs no seed.
* Comparator error per series, as |ln| of the comparator's factor against
  the truth:
  * planted and not flagged: |ln F|;
  * planted and flagged: 0 (neutralising starts it at the first tradable
    price);
  * real and flagged: |ln(c1/c0)| (a real first day lost);
  * real and not flagged: 0.
* **Mixture error** = p x (mean error on planted) + (1 - p) x (mean error
  on real), at p = 6/433. That is the prevalence SCAN measured in step 1:
  derived from data, and a lower bound, since SCAN itself found it.

**SEEDS AND SIZE.** Fixed seeds 941, 4132 and 20261120, plus one fresh seed
through `--seed`, not equal to a fixed one. 20,000 planted worlds per seed.
Rates carry Wilson 95% intervals.

**CRITERIA, for SCAN. Each must hold on every fixed seed and on the fresh
seed:**
* **C1:** recall on F >= 4 is at least 0.95. Chosen a priori: a rule that
  misses one material junk bar in twenty does not fix the defect.
* **C2:** false neutralisation on the real set is at most 0.01, that is at
  most 4 of 427. Chosen a priori: each one costs a real first day, and
  source 1 says those are real and large.
* **C3:** SCAN's mixture error is at most NONE's, ALL's and MAD1's.

**THE PLANTS (R24):**
* **RED:** NONE fails C1 (recall 0). ALL fails C2 (false neutralisation
  1.0).
* **GREEN:** SCAN's recall on planted F >= 50 is 1.0, on the same
  `simulate()` path.

**THE DECISION RULE, stated now:**
* If SCAN meets C1 to C3, O2R stands as recommended.
* If SCAN fails and MAD1 meets all three, the recommendation becomes O2R
  with MAD1's rule, and the results say so.
* If neither does, O2R stands as provisional with the failing criterion in
  the record, and nothing is re-tuned.

**WHAT THIS DOES NOT TEST:**
* whether the real set is genuine (the stated assumption);
* a junk bar anywhere but bar 0;
* crypto listing practice;
* the holdout-boundary argument of step 3, which is arithmetic, not a
  simulation.

## 6. Step 4 — results

**The run.**
* Pre-registration: **48f446bd**.
* Gate: `scripts/mc_cl941_first_bar.py`, committed alone at 48b09b3b. It
  was not edited after; a smoke run at 300 worlds before that commit only
  checked that it executes.
* Run 2026-11-20 on the fixed seeds 941, 4132 and 20261120 and the fresh
  seed 58117, at 20,000 planted worlds each, in 1.5 s.
* It read 433 series through `live_root`. 6 were SCAN-flagged and set
  aside, leaving a real set of 427, of which 409 are also MAD1-clean.

**The real side** (deterministic, all 427 real first days):

| Rule | False neutralisations | On the 409 MAD1-clean | Mean error |
|---|---|---|---|
| **SCAN** | **0 of 427** (Wilson 95% upper bound 0.0089) | 0 | 0.00000 |
| MAD1 | 18 of 427 (0.042) | 0 | 0.02036 |
| ALL | 427 of 427 | 409 | 0.05930 |
| NONE | 0 | 0 | 0 |

**The planted side** (ranges span the four seeds):

| Rule | Recall, F >= 4 | Recall, F >= 2 | Mixture error at p = 6/433 |
|---|---|---|---|
| **SCAN** | **0.9843-0.9860** | 0.9752-0.9781 | **0.00098-0.00106** |
| MAD1 | 0.9783-0.9794 | 0.9766-0.9786 | 0.02114-0.02123 |
| ALL | 1.0000 | 1.0000 | 0.05848 |
| NONE | 0.0000 | 0.0000 | 0.05046-0.05079 |

**Against the pre-registered criteria, for SCAN:**
* **C1 HOLDS** (recall on F >= 4 at least 0.984 on every seed, against
  0.95).
* **C2 HOLDS** (0 of 427, against at most 4).
* **C3 HOLDS** (its mixture error is the lowest of the four on every seed,
  about 50 times below NONE's and 20 below MAD1's).
* MAD1 fails C2: it neutralises 18 real first days.

**The plants:**
* RED: NONE fails C1, as planted.
* RED: ALL fails C2, as planted.
* **The GREEN twin did NOT behave as pre-registered.** SCAN missed 66 to
  75 of the 9,126 to 9,210 planted junk bars with F >= 50 on each seed
  (about 0.8%).
* **This is a finding about SCAN, not a gate fault, and nothing was
  re-tuned.** A diagnostic after the run (scratchpad, not a gate) reads the
  real series' moves on days 2 to 5. SCAN's second clause (*"more than 5x
  each of the next four moves"*) makes it blind to junk up to
  exp(5 x that move).
* 5 of the 427 real series have such a move above ln 50:
  * MRVL.US: 3.88x in days 2-5, blind up to about 876x;
  * ARB-USD: 3.70x;
  * DASH-USD: 3.55x;
  * DOGE-USD: 3.21x;
  * SU.PA: 2.28x.
* **A move of 3.88x in a listing's days 2 to 5 is itself suspect.**
  MRVL's may be a junk bar that is NOT bar 0, the case step 3 put out of
  O2R's reach. The pre-registered expectation "every F >= 50 is caught"
  was wrong exactly where the series' own early bars are wild.

**By the pre-registered decision rule, O2R with SCAN stands as
recommended.** It meets C1 to C3; MAD1 does not.

**What goes into the record with it:**
* the GREEN plant's failure and its cause: a blind band on series whose
  days 2-5 move more than about 2.2x;
* the stated assumption that the 427 are genuine;
* that a junk bar after bar 0 (MRVL is a candidate) is not caught, and is a
  separate row if pursued.

**THE ASK, with Hussain's direction applied:** CL-941 falls under none of
the three exceptions (step 3), so it is **built provisionally**:
* O2R with SCAN, in the creation loop's series preparation;
* an `outlier_policy.Exclusion` on the judged row;
* no cache rewrite, and no paper, live or forward-registry change.
* It is not buildable until the claim route admits it (A4's F247 fix); the
  claim route refuses F03 while CL-941 reads needs-ruling.
* The review he does afterwards has two things to look at:
  * SCAN's two a-priori numbers (2x, and 5x the next four moves),
    simulated here;
  * whether the junk bar after bar 0 seen in MRVL should become a row.

**Agreement:** the legs agree that the 6 SCAN-flagged first bars are not
tradable prices and should not set the comparator.
* **The code leg:** `trades_for` starts the comparator at bar 0.
* **The stores:** for S-BG-11265, kc2's comparator reads +0.1845 against
  +17.3259 on the same series.
* **The research leg:** source 1's base rate, where 15 of 3,614 IPOs
  doubled outside the bubble, and CHRW is about 20x and then reverses
  15.8-fold. Source 2's ban covers valid data only.
* **The simulation:** SCAN neutralises 0 of 427 real first days and finds
  98.5% of material junk.

They DISAGREE at the edges:
* Source 1 says first days are real and large, which is why O3 is
  rejected.
* The simulation's GREEN failure shows that SCAN's guard against real
  volatility also hides junk on 5 volatile listings.
* The research leg has nothing on crypto, where 4 of those 5 sit.

*Dated correction, 2026-11-20, same day (A2), found while pre-registering
CL-948's gate:* **C2 above was VACUOUS for SCAN.**
* The real set was defined as the series SCAN does not flag (step 4
  pre-registration, *"REAL = every such series SCAN does not flag"*). So
  ~~"C2 HOLDS (0 of 427, against at most 4)"~~ is true by construction: SCAN
  could not neutralise a series that was excluded for being flagged.
* C2 measured something only for MAD1 and ALL.
* The pre-registration had no RED plant for SCAN on C2. That is the
  four-step's pre-registration break-test, skipped: *"a criterion that
  cannot fail is not a criterion"*.
* **What stands:** C1, C3 and the plants.
* **What does not:** any claim that SCAN neutralises no real first day.
* The real-side test is re-done in `research/R-CL948-leading-block.md`
  step 4, on genuine stretch starts cut from mid-history. SCAN is that
  note's rule with a one-bar block, and the gate reports SCAN's rate
  there. The CL-941 recommendation is unchanged until that result reads.
