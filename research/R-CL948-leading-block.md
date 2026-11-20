# R-CL948 — a block of leading bars on a wrong split basis reaches the judge

F03-DATA-GATE-GATES-NOTHING, row CL-948 (K04, logged by session A2,
2026-11-20; vault fd53258, door lines 6993cee9). Session A2, worktree wt-A2.
Four steps, one commit each, under Hussain's direction of 2026-11-20 (ledger
note 0766b79b): ruling-held rows are built provisionally after their four
steps, except Sharia, live orders or money, and ARCH-06 ratifications. It
follows `research/R-CL941-junk-first-bar.md`, whose gate found it, and is
written so that one rule can repair both rows.

## 1. The question

**The row, with file and quote.** `data/cache/MRVL_US_ohlcv.csv` holds:

| Date | Raw close | Adjusted close |
|---|---|---|
| 2000-06-27 | 226.5 | 48.1875 |
| 2000-06-28 | 217.4376 | 46.2595 |
| 2000-06-29 | 221.0 | 47.0174 |
| 2000-06-30 | 57.0 | 12.1267 |
| 2000-07-03 | 55.0 | 11.7012 |

* `data/cache/splits/MRVL_US_splits.csv` records only 2004-06-29 and
  2006-07-25, each 2-for-1, a product of 4.
* Divided by 4, the first three raw closes are 56.62, 54.36 and 55.25, and
  then 57.0 and 55.0 follow: a smooth path.
* The first three bars are a block on a 4x basis, followed by a 3.88-fold
  "fall" that the record does not explain.

**Why CL-941's fix does not reach it:**
* O2R neutralises bar 0 only.
* SCAN's second clause (more than 5x each of the next four moves) is
  blinded by the block's own exit move.
* CL-941's gate found it: its GREEN plant failed on series like this one.

**The question for Hussain:** should the repair of a junk listing print
reach a BLOCK of leading bars, and how?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The measurement.** Derived from data, read-only, in the session
scratchpad (not committed): the first 80 bars of every cached daily series
under the live `data/cache/`, 433 of them, on 2026-11-20.

* **BLOCK, a candidate rule:** bars 0 to i-1 (a block of 1 to 20 bars) are
  flagged when all three hold:
  * the move from bar i-1 to bar i is more than 2x;
  * it is more than 5x every move inside the block;
  * it is more than 5x each of the next four moves.
* With a block of one bar, BLOCK IS SCAN.
* It flags **8** series:

| Series | Block | Jump at | Factor |
|---|---|---|---|
| TAO-USD.CC | 1 bar | 2023-03-06 | 696x up |
| CHRW.US | 1 | 1997-10-16 | 15.8x down |
| ICP-USD.CC | 1 | 2021-05-10 | 15.7x up |
| TSM.US | 1 | 1997-10-09 | 4.1x down |
| **MRVL.US** | **3** | 2000-06-30 | **3.88x down** |
| TSCO.US | 1 | 1994-02-18 | 3.2x up |
| **SU.PA** | **4** | 1991-12-02 | **2.28x down** |
| EXPE.US | 1 | 2005-07-21 | 2.0x up |

* So BLOCK adds MRVL and SU.PA to CL-941's six.
* ARB-USD, DASH-USD and DOGE-USD, whose early volatility blinded SCAN in
  CL-941's gate, are NOT flagged: their early bars move wildly, but not as a
  calm block that ends in one jump.
* A separate scan for an early jump within 3% of a split factor, on a date
  with no recorded split, lists ADDYY.US (2005-03-24, 2.015x, at bar 8),
  VET-USD.CC (bar 13) and WPM.TO (bar 13). BLOCK flags none of them: each
  jump is not 5x the moves before it.
* What stands on MRVL and SU.PA: 6 judged or refused MRVL rows on the
  failures ledger, no pass, and no forward-pool strategy. SU.PA was not
  counted.

**Options, each broken alone:**

* **B0, O2R alone (CL-941 as recommended):** bar 0 only.
  * **Breaks on:** MRVL's three bars and SU.PA's four stay in the judge. A
    comparator that starts at bar 0 still reads MRVL's 3.88-fold fall.
* **B1, BLOCK, neutralised in place:** every bar of a flagged leading block
  takes the value of the first bar after it (no return across the block).
  Dates are kept, so the holdout boundary does not move (CL-941 step 3).
  * **Breaks on:**
    * (i) It needs one more a-priori number, the block's maximum length (20
      bars), beyond SCAN's two.
    * (ii) A real early collapse after a calm block of up to 20 days would
      be neutralised. SU.PA's 1991 fall is the case whose truth is not
      known.
    * (iii) It shares SCAN's blindness to junk inside a wild early stretch.
* **B2, re-base the block by the recorded split product:** multiply the
  block by 1/4 where the jump matches the product within some tolerance.
  * **Breaks on:**
    * (i) MRVL's jump is 3.88, 3.1% off 4. A tolerance tight enough not to
      re-base real moves misses it, and one loose enough admits real moves.
      That is a new number with no basis.
    * (ii) It repairs MRVL only; CHRW's 15.8 is no split product.
    * (iii) It invents prices on a guessed basis.
* **B3, hold the cell (the data gate refuses, WAITING, with the reason):**
  * **Breaks on:** there is no second source to lift the hold (CL-941 step
    1, O5), so a hold that cannot lift is a refusal.

*Dated addition, 2026-11-20, same day, after reading the store (A2):*
**SU.PA's "block" is not a split-basis block.** `data/cache/SU_PA_ohlcv.csv`:
* four bars, 1990-04-23 to 1990-04-26, each with open, high, low and close
  identical (*"1990-04-23,126.5338,126.5338,126.5338,126.5338,28.0929"*);
* then nothing until *"1991-12-02,52.8731,52.8731,52.8731,52.8731,11.987"*;
* so the 2.28x "jump" spans **19 months**, not one session.

That is a leading block separated by a DATA GAP: thin, flat prints and then
a real 19-month price change. BLOCK as written reads it as a one-bar jump.
MRVL's jump, by contrast, is between consecutive sessions (2000-06-29 to
2000-06-30). **This adds a break to B1:** (iv) it cannot tell a basis error
from a gap. A gap belongs to the calendar, not to this rule.

**What step 1 settles:**
* On today's stores, B1 changes 2 series beyond CL-941's 6: MRVL, which
  carries 6 failure rows, and SU.PA. SU.PA's case is a gap (see the dated
  addition above).
* The choice is between one generalised rule (B1), a split-specific repair
  (B2), and leaving the block (B0).
* Step 2 reads the sources at these breaks.

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

**How the sources were read.**
* These are the sources fetched for CL-941 (research leg, 2026-11-20).
  Every quote was checked by session A2 against the saved PDF's own text
  (pypdf, letters and digits compared); the page is the PDF's page.
* No new source was fetched for this row.
* The leg's searches for a source on blocks of mis-based early prints, or
  on crypto listings, found none. The NOT USED list below carries what it
  could not read.

| Grade | Source | Finding, verbatim, and where | Scope: what it does NOT cover |
|---|---|---|---|
| A | Ritter & Welch, "A Review of IPO Activity, Pricing, and Allocations", NBER WP 8805 (2002; J. Finance 57(4)). nber.org/papers/w8805.pdf | **Argues the other way, on wild early prices:** *"In the internet bubble years of 1999-2000, 182 out of 803 offerings doubled in price on the first day"* (p.11). MRVL listed in June 2000, inside those years. The standard convention: buy-and-hold returns *"are calculated from the first closing market price to the earlier of the 3-year anniversary price"* (Table 1 note, p.5). | Offer price to first close. It says nothing about a block of three closes followed by a 74% fall that a divide-by-4 makes smooth. |
| B | Arnott, Harvey & Markowitz, "A Backtesting Protocol in the Era of Machine Learning" (SSRN 3275654, 2018; JFDS 2019); a third-party mirror of the SSRN preprint; Research Affiliates sells index licensing | *"Ideally, a solid economic case should be made for exclusion"*, *"before the model is estimated. In general, no influential observations should be deleted"*; and *"Assuming the observation is based on valid data, the model should explain all data, not just a select number of observations"* (item 3(d), p.11). | No thresholds. Not about blocks or split bases. |
| C | Rossi, "U.K. cross-sectional equity data: do not trust the dataset!", MPRA 38303 (2011, unrefereed; sells nothing) | Its own finding: *"incorrect start and end dates"* (p.11). Second-hand, of others' screens: *"implementing a filter for return reversals that could be caused by incorrect stock prices, combining a 300% limit with a reversal alert"* (p.10). | Datastream UK, monthly. A pointer only, leaned on for nothing. |

**NOT USED:**
* Ince & Porter (2006): NOT USED, abstract only (Wiley 403). Its reversal
  screen is known here only second-hand, through Rossi.
* No source was found on split-basis errors in a vendor's early history, or
  on crypto listings.

**THE SOURCE THAT ARGUES THE OTHER WAY: source 1.** MRVL listed in the
bubble year in which 182 of 803 IPOs doubled on their first day. Wild early
prices in 2000 were often REAL. Any rule must therefore rest on more than
the size of the move.

**What the sources say at each break of step 1:**

* **B0, O2R alone.** Source 3 (C) says start dates are where vendor errors
  sit, and it is a pointer only. The decisive evidence is our own store:
  * the split record's product is 4;
  * the block's ratio is 3.88;
  * divided by 4, the block runs smoothly into the next session.
  Source 2's ban covers *"valid data"*, which a block on the wrong basis is
  not.
* **B1, BLOCK.**
  * Source 2 (B) shapes the form again: the rule is written before the
    model reads the data, and each exclusion is recorded.
  * Source 1 (A) argues for care: in 2000 a real early doubling was common.
  * The block's signature is not size alone. A calm block ENDS in one jump
    that the next four moves do not repeat. That is the reversal pattern
    the screen relayed by source 3 keys on (*"a filter for return
    reversals"*), at the start of a series.
  * Break (iv), the gap: no source covers it. SU.PA's 19 months are a
    calendar fact, readable from the dates themselves.
* **B2, re-basing by the split product.** No source supports re-basing
  prices on a guessed factor. Source 2's *"should explain all data"* argues
  against inventing prices. Neutralising, which earns no return across the
  block, invents none.
* **B3, hold.** As CL-941 step 2: no second source exists in the tree, so a
  hold cannot lift.

**Four-step: step 3 of 4**

## 4. Step 3 — refine, and the recommendation

**Refining B1's break (iv), the gap.** BLOCK is restricted to a jump between
CONSECUTIVE SESSIONS: the jump's two bars may be no more than 7 calendar
days apart. Measured on the 8 flagged series (derived from data, the cache's
own dates):

| Series | Jump between | Calendar gap |
|---|---|---|
| CHRW, EXPE, MRVL, TAO, TSCO, TSM | adjacent sessions | 1 day each |
| ICP-USD | 2021-05-06 to 2021-05-10 | 4 days |
| SU.PA | 1990-04-26 to 1991-12-02 | **585 days** |

**B1C, the refined option:** BLOCK on consecutive sessions, neutralised in
place.
* Bars 0 to i-1, a block of 1 to 20 bars, are flagged when all four hold:
  * the move from bar i-1 to bar i is more than 2x;
  * it is more than 5x every move inside the block;
  * it is more than 5x each of the next four moves;
  * bars i-1 and i are at most 7 calendar days apart.
* Each flagged bar takes the value of bar i, so no return is earned across
  the block. Dates are kept, so the holdout boundary does not move (CL-941
  step 3).
* One `outlier_policy.Exclusion` is recorded per neutralised bar, under rule
  `first_block`, version 1.
* It applies to daily series in the creation loop's preparation only. It is
  applied ONCE, so a second block is not looked for.
* On today's stores it flags 7 series: CL-941's six and MRVL.
* **With a block of one bar it IS CL-941's SCAN**, and all six of CL-941's
  flags have a 1- to 4-day gap. So one rule repairs both rows, and the
  CL-941 build implements B1C.
* SU.PA is excluded, rightly: its 2.28x is a 19-month price change after
  four flat prints, not a basis error.

**The three numbers, each chosen a priori and pre-registered in step 4:**
* 2x and 5x are CL-941's, simulated there.
* 20 bars, the longest block: a listing month. MRVL's block is 3 bars.
* 7 calendar days: a week covers weekends and exchange holidays. ICP's
  listing gap was 4 days.

**What B1C still cannot do:**
* separate a real early collapse after a calm block of up to 20 days from a
  basis error (source 1's bubble year);
* find a junk stretch inside a wild early series (ARB, DASH and DOGE);
* see a jump that is not 5x the moves before it (ADDYY, VET and WPM.TO, the
  split-factor candidates);
* settle SU.PA's 1990 flat prints. A gap at a series' start is a calendar
  question, left for Hussain's review and not a row here.

**Why not the others:**
* B0 leaves MRVL's 3.88-fold fall in every comparator.
* B2 invents prices on a guessed factor and fits MRVL only.
* B3 cannot lift.

**THE RECOMMENDATION (stated before the pre-registration; provisional until
step 4): B1C, built as ONE rule with CL-941's O2R.**

**THE EXCEPTION QUESTION (ledger note 0766b79b): it falls under NONE, so it
is built provisionally,** for the same reasons as CL-941 step 3.
* No Sharia record is read.
* No live order or money path is touched: the creation loop's preparation
  only. No pass, and no forward-pool strategy, stands on MRVL. A 2000 bar is
  in no live lookback.
* No ratified criterion is changed.

**Four-step: step 4 of 4**

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_cl948_leading_block.py`, committed alone after this section.
* It reads the live cache read-only through `live_root`; an absent cache is
  UNMEASURED (exit 2).
* It prints to stdout only and writes no file.
* It also answers CL-941's vacuous C2 (that note's dated correction), since
  SCAN is B1C with a one-bar block.

**Simulation leg:** scripts/mc_cl948_leading_block.py

**THE BASE (derived from data):** every daily series under the live
`data/cache/` that the CL-941 loader admits, with all its bars, closes and
dates.

**THE REAL SIDE, the one CL-941 lacked: GENUINE STARTS.**
* From each series, a window starts at bars 250, 500, 750 and so on, as long
  as 80 bars remain after the start and every price in the window is
  positive.
* Each window is a series whose first bars are real mid-history prices,
  known to be genuine as far as the cache is (an assumption, stated).
* A rule's FALSE NEUTRALISATION is the share of genuine starts it flags.
* **LIMIT:** a mid-history start is calmer than a real listing month, so
  this measures the rule's false-flag rate on ordinary bars, not on real
  listings. CL-941's assumption is replaced by a different, stated one.

**THE PLANTED SIDE (grade E; chosen a priori):**
* In each world a genuine start is drawn uniformly, with a block length
  L ~ U{1..20} and F = exp(U(ln 1.5, ln 1000)), up or down at even odds.
* The window's first L bars are multiplied by F (or 1/F): a block on a
  wrong basis that keeps its own small moves, as MRVL's does.
* Bars L onward are real.

**THE RULES:**
* **B1C** (step 3): a block of 1 to 20 bars; a jump > 2x, > 5x every move
  inside the block, and > 5x each of the next four moves; at most 7
  calendar days across the jump.
* **SCAN:** B1C with L = 1 only (CL-941's rule).
* **NONE:** neutralise nothing.
* **ALL20 (a plant):** neutralise the first 20 bars of every series.

**THE METRICS:**
* recall on planted F >= 4, overall and for L = 1 and for L >= 2;
* false neutralisation on genuine starts, deterministic, no seed;
* comparator error per series, as |ln| of the comparator factor:
  * planted and caught: 0;
  * planted and missed: |ln F|;
  * genuine and flagged: the |ln| of the move the neutralisation erases;
* **mixture error** at p = 7/433, the prevalence B1C measured in step 3.

**SEEDS AND SIZE.** Fixed seeds 948, 5127 and 20261120, plus one fresh seed
through `--seed`, not equal to a fixed one. 20,000 planted worlds per seed.
Wilson 95% intervals.

**CRITERIA, for B1C. Each must hold on every fixed seed and the fresh seed:**
* **C1:** recall on F >= 4 is at least 0.95, over all block lengths.
* **C2:** false neutralisation on genuine starts is at most 0.01.
* **C3:** B1C's mixture error is at most SCAN's and NONE's.
* **For CL-941 (reported, not a B1C criterion):** SCAN's false
  neutralisation on the same genuine starts, against CL-941's own 0.01 bar.

**THE PLANTS (R24):**
* **RED, C1 can fail:** NONE fails C1, and SCAN fails C1 overall, since a
  block longer than one bar is outside it.
* **RED, C2 can fail:** ALL20 fails C2 (1.0).
* **GREEN twin:** on planted L = 1 worlds, B1C's flag equals SCAN's flag in
  every world whose first two dates are at most 7 days apart. Same
  `simulate()` path.

**THE DECISION RULE, stated now:**
* If B1C meets C1 to C3, it is built for both rows.
* If B1C fails C2 and SCAN meets CL-941's bar, only SCAN is built (CL-941),
  and CL-948 stays open with its result.
* If both fail C2, neither is built until Hussain's review, and the result
  goes to him.
* Nothing is re-tuned in any case.

## 6. Step 4 — results

**The run.**
* Pre-registration: **9b5b236a**.
* Gate: `scripts/mc_cl948_leading_block.py`, committed alone at 84367b15.
  It was not edited after; a smoke run at 200 worlds before that commit
  only checked that it executes.
* Run 2026-11-20 on the fixed seeds 948, 5127 and 20261120 and the fresh
  seed 71603, at 20,000 planted worlds each.
* It read 436 series through `live_root` (the cache has grown by 3 since
  step 1) and cut 11,037 genuine starts.

**The real side, genuine starts** (deterministic):

| Rule | False neutralisation | Mean erased |ln| |
|---|---|---|
| **B1C** | **1 of 11,037** (0.0001; Wilson upper bound 0.0005) | 0.00014 |
| SCAN | 0 of 11,037 (upper bound 0.0003) | 0 |
| NONE | 0 | 0 |
| ALL20 (plant) | 11,037 of 11,037 | 0.07733 |

* The one B1C flag is ARB-USD.CC at bar 2,250: a 15-bar block in October
  2021 at about $0.001, jumping 3.6x on 2021-10-13.
* The cache's ARB-USD history starts on 2015-05-21 at $0.0067. The
  Arbitrum token that trades as ARB today launched in 2023, so this stretch
  may be a different asset under the same ticker.
* **That is an identity question, not established here.** It goes to
  Hussain's review as an item. If the stretch is another asset, this flag
  is not a false one.

**The planted side** (ranges over the four seeds):

| Rule | Recall F >= 4, all blocks | L = 1 | L >= 2 | Mixture error |
|---|---|---|---|---|
| **B1C** | **0.9988-0.9995** | 0.9976-1.0000 | 0.9987-0.9996 | **0.00055-0.00060** |
| SCAN | 0.0484-0.0506 | 0.9976-1.0000 | 0.0000 | 0.05619-0.05652 |
| NONE | 0.0000 | 0.0000 | 0.0000 | 0.05905-0.05944 |
| ALL20 | 0.0488-0.0514 | 0.0000 | 0.0514-0.0540 | 0.13205-0.13257 |

**Against the criteria, for B1C:**
* **C1 HOLDS** (recall at least 0.9988).
* **C2 HOLDS** (1 of 11,037, against 0.01).
* **C3 HOLDS** (the lowest mixture error: about 100 times below SCAN's and
  NONE's).

**For CL-941:** SCAN neutralises **0 of 11,037** genuine starts, which
MEETS CL-941's own 0.01 bar. That note's vacuous C2 now has a real
measurement, on genuine starts and not on its own complement.

**The plants: all behave.**
* RED: NONE fails C1.
* RED: SCAN fails C1 overall (0.048), as a one-bar rule must on blocks.
* RED: ALL20 fails C2 (1.0).
* GREEN: B1C's flag equals SCAN's on every planted L = 1 world whose first
  gap is at most 7 days: 985, 963, 979 and 1,023 of the same.

**By the pre-registered decision rule, B1C is built for both rows.**

**THE LIMIT, carried into the record:** genuine starts are mid-history, so
they are calmer than a real listing month.
* The 0.0001 false rate holds for ordinary bars.
* On a listing's own first weeks, CL-941's gate showed that early
  volatility blinds SCAN (and so B1C) to some junk. That is the miss side,
  not the false side.
* How often B1C would neutralise a REAL wild listing month is measured on
  no real listing. The only real listings it touches today are the 7 it
  flags, and step 3 argued each one.

**Agreement:** the legs agree that MRVL's three leading bars and CL-941's six
first bars are not tradable prices, and that one rule can repair both rows.
* **The code leg:** the comparator starts at bar 0, and holdout boundaries
  are by count, hence neutralise and do not drop.
* **The stores:** MRVL's split product of 4 and its smooth divide-by-4
  path. SU.PA's 585-day gap is excluded by the calendar condition.
* **The research leg:** source 2's exclusion form and *"valid data"*
  condition. Source 3 is a pointer to start dates as an error site.
* **The simulation:** recall 0.999, and 1 false flag in 11,037 genuine
  starts, itself a possible identity defect.

They DISAGREE at one point: source 1 says wild prices in 2000 were often
real, and the simulation cannot test real listing months, only mid-history.
The build records every neutralised bar with its original value, so a
wrong call can be read back.
