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
