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
