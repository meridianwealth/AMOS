# R-CL487: which bar a daily OHLC row describes

*2026-11-03, session adaptive-apex-oneclick-prod-e0, cluster F14-VENDOR-FETCH-AND-TIME (fault CL-487, logged by
prod-f7 under the leftovers rule while building CL-476). The ledger addendum is the record; this note is the
reasoning. Pre-registration and its four amendments: `artifacts/mc_cl487_bar_clock/preregistration.md`.*

## 1. The fault, re-verified (station 1, R4 step 1: our own cached data first)

| Claim in the row | Measured 2026-11-03 | Verdict |
|---|---|---|
| the crosses' OPEN is on another clock from their CLOSE from 2011 | per year, on CHFZAR and CHFSGD, the open leg (section 3) reads rms(log O/C_own) 0.03-0.24 of the daily move and rms(log O/C_prev) about 1.0 from 2011; before 2011 the reverse (0.30-0.42 and about 1.0) | HOLDS |
| (which column is off) | against each cross's own 1h file (2021 on), the OPEN, HIGH and LOW of row D describe UTC day D (high and low match day D at 3-10 bps, the neighbouring days at 13-80); the CLOSE is the price at about 00:00 UTC of D, the close of D-1 | **SHARPENED: the CLOSE is the column a day off; the open, high and low agree with each other** |
| no reader of an ohlcv file checks it | `series/series_clock.py` reads the close only; `fill_convention.open_clock` refuses a misaligned year for a FILL and says nothing about the bar; the AR and EDGE CSV readers pair all four columns of a row | HOLDS |
| any range or gap statistic reads a day-shifted column | on 2025+ rows, raw against rebuilt bars: CHFZAR AR 78.96 against 33.19 bps, EDGE 62.22 against 14.47; CHFSGD AR 41.50 against 20.23, EDGE 33.31 against 7.99 | HOLDS, measured |
| (the boundary) | the clock moves in 2010Q4 on both crosses, the quarter CL-410 found for the close by a different statistic | HOLDS |

**Who consumes the columns (R4 step 4).** No decision path reads a cross's open, high or low today: the creation
judge's fill plan reads opens only for SESSION venues (`scripts/loop_background.py` `_session_plan`), and FX is
continuous. The AR and EDGE CSV readers have no caller anywhere in the tree. The harm is to every FUTURE reader and to
the research scripts that read the columns by hand (`scripts/mc_bar_latency_edge.py`'s next-open figures on the
crosses, prod-7a's CL-479 harness if extended). So the gap is a missing reader, and the build is that reader.

**Two facts found on the way, both measured.**
* XAUUSD.FOREX, from the same vendor, is COHERENT in every year. Moving its close the crosses' way makes its AR 182
  bps instead of 43. No rule keyed on a symbol or a suffix can be right; the clock belongs to a PERIOD of a FILE.
* A Monday row's close is the price at 00:00 UTC Monday, about two hours into Sunday trading, not Friday's last price
  (median distance 1.6 bps against 6.4 on CHFSGD, 12.3 against 19.8 on CHFZAR). So the Friday bar's close is in a
  Saturday row, which mostly does not exist, and taking the next FILE row would hand a Friday bar a close that carries
  the weekend.

## 2. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Abdi & Ranaldo, *A Simple Estimation of Bid-Ask Spreads from Daily Close, High, and Low Prices*, RFS 30(12), 2017, pp. 4437-4480, section 2 (read from the author's repository copy) | the proxy is unbiased because *"the mid-range of day t occurs before the closing time and the mid-range of the next day occurs after it"* | **DECIDES** that a row whose close precedes its own range breaks the estimator: on the crosses the close is the START of the row's day |
| A | Ardia, Guidotti & Kroencke, EDGE, JFE 161, 2024, 103916; the authors' `bidask` package, `python/bidask/edge.py` (read 2026-11-03) | every period forms `r4 = c1 - m1` and `r5 = o - c1`: the previous bar's close against that bar's own mid-range, and against this bar's open | **DECIDES** that EDGE assumes one bar per row, and that a pair must never cross a missing bar (hence `edge_spread_bps_runs`) |
| A | Steiger (1980), as already shipped in `series_clock.steiger_z` | a test for two correlations sharing a variable | **REUSED**, never re-implemented: the range leg's separation |
| B | EODHD's own documentation, as graded in `research/R-CL410-series-clock.md` section 2 | no documented FX cut time | shapes the conclusion that the clock must be MEASURED per period |
| C | forum posts on the FX daily candle (BabyPips, Tickstory, MQL4; read 2026-11-03) | brokers close the FX day at 17:00 New York, at UTC midnight or at New York midnight, depending on the server | **THE SOURCE THAT ARGUES THE OTHER WAY**: that "the" daily candle has one convention. Never leaned on; it argues for measuring, not for assuming one clock |

## 3. Reconciled, and what was built

**The code** read the close's clock (CL-410) and refused a misaligned open for a fill (CL-476). **The vault** row
named the open as the odd column. **The data** say the close is the odd one and that the open, high and low agree
with each other. **The research** says both range estimators need all four prices of a row to be one bar. They
reconcile on this: the missing mechanism is a reader that says, per period, which bar a row describes, and that serves
the bars it can rebuild.

* `adaptive_apex/series/bar_clock.py` (`bar-clock-1`). Per calendar quarter:
  * a RANGE leg on any venue: Steiger between corr(range, |own return|) and corr(range, |next return|);
  * an OPEN leg on continuous venues, over rows that follow no closure;
  * MIXED when the months disagree, when the legs disagree, or when a continuous venue's legs both say nothing;
  * a session venue defaults to COHERENT (the venue defines its bar).

  `coherent_bars` rebuilds a CLOSE_LATE row with the close of the next calendar day's row and HOLDS everything it
  cannot place, with the reason. A row with one price (high equal to low) is not a bar.
* `adaptive_apex/execution/spread_estimate.py`. `ar_spread_from_ohlcv_csv` and `edge_spread_from_ohlcv_csv` estimate
  on coherent bars by default. No pair crosses a hold (`ar_spread_bps_runs`, `edge_spread_bps_runs`; one run is exactly
  the old function). The result names the reading. `bars="raw"` reproduces the reading before this fold for a past
  figure. Their cache reads now go through the shared reader (CL-351).

**What the mechanism does that the check does not require (R3).**
* (a) It reads every period of every file, all 149 ohlcv files, rather than the three crosses the row names.
* (b) It gives a reader the bars it CAN use instead of only refusing.
* (c) It names the venue class and the deciding leg on every period.
* (d) It is keyed on the file's content, so a refetch that restates history (F29) is a new reading.

**What was deliberately NOT changed.**
* `fill_convention.open_clock`: it answers its own question, and no decision path reads it.
* `series_clock`.
* The fill plan.
* Corwin-Schultz, which reads only the high and low, and those share their row's day.
* Every CS call site.

## 4. The measurement (station 6)

The live census over all 149 ohlcv files, reader as shipped:

| Venue class | COHERENT | CLOSE_LATE | MIXED | UNMEASURED |
|---|---|---|---|---|
| Session | 10,676 | 0 | 0 | 365 |
| Continuous | 1,734 | 128 | 29 | 254 |

Every CLOSE_LATE quarter is on CHFSGD or CHFZAR (from 2010Q4: 63 and 64), except one: MXNZAR 2025Q2, the quarter
CL-308's 1000x unit step lands in, which is named and not pinned. The rebuilt bars' close lies outside the row's range
on 19-23% of bars, by a median of 7.1 bps (CHFSGD) and 14.6 bps (CHFZAR), against median ranges of 53 and 111 bps. Each
row's own close is always inside its range (0 of 4,262 and 0 of 4,245). So the vendor's range window starts at the
row's own close instant and ends before the next one: a rebuilt close is the next window's first print. This is
recorded, never patched (`close_outside_range` in the summary).

## 5. The simulation

`scripts/mc_cl487_bar_clock.py`:
* **L1.** Five planted worlds on one seeded 5-minute path with clustered volatility and a weekend gap: coherent, late,
  a switch inside a quarter, a session venue, and a thin session venue.
* **L2.** The live cache, pinned to 2026-11-03.
* **Six plants:**
  * the range test removed;
  * a file-row shift;
  * MIXED returned instead of held;
  * one lag per symbol;
  * raw estimators;
  * single-price rows read.

The verdict and the counts are in the addendum. The record is
`artifacts/mc_cl487_bar_clock/mc_cl487_bar_clock.json`, and two runs were byte-identical.

## 6. Before adopting it

* **Uncounted trials, all recorded in the pre-registration's four amendments.**
  * The planted world was too coarse twice: hourly prints with a spread a third of daily sigma, then volatility
    persistence far above real. The second was re-derived from the real files by a rule fixed before the search, on
    seeds disjoint from the gate's.
  * One of the gate's own clauses was a false invariant: `open_clock` MISALIGNED does not mean a late close.
  * The (iii) reference compared different bars.
  * The reader was redesigned once (the open leg skips rows that follow a closure) and confirmed on FRESH seeds 13 and
    17. It was corrected once more after the live census found single-price rows read as a late close (LTC-USD 2011-2013,
    MXNZAR's quantised years).
  * One pre-registered plant (the open leg on a session venue) was withdrawn as unfireable on any honest world.
* **The failure mode, measured.** Before the redesign, the reader HELD up to three quarters of a coherent world and
  moved no close wrongly in any world. It holds, never errs.
* **Hindsight labels.** L2's truth is the 1h files and CL-410's independent reading of the close, both from before
  this reader. The 2010Q4 boundary was found by both.
* **Small N.** One quarter (about 60 rows) per decision. The Steiger floor and the month rule are the estate's,
  measured for size in CL-410's gate.
* **Cost differences.** No registry figure moves: the fx crosses' registered spreads are quote-measured (v2/v3), and
  the AR and EDGE CSV readers have no caller.
* **A settled ruling re-opened.** None. Which FX series a loop reads stays addendum 818's.
* **A module duplicated.** `fill_convention.open_clock` reads the same open statistic for a different question. Its
  constant and venue classifier are read from it, never copied. The two agree in the one direction that holds, and the
  gate pins it.

## 7. What is left open

* The newest quarter of every file is UNMEASURED until it holds N_MIN rows with a range, and its rows are held. This
  is the same rule as CL-410's.
* A rebuilt bar is the vendor's UTC day, not the 17:00 New York FX day. Which series a loop reads is Hussain's open
  ruling (addendum 818).
* The research scripts that read the columns by hand (`scripts/mc_bar_latency_edge.py`) are not rewired. Their figures
  on the crosses stand as recorded, and this note says what they read.

**Agreement:** the three legs agree. The measurement shows the close is a day off the rest of its row on both
crosses from 2010Q4, and nowhere else but one quantised quarter. The simulation shows the reader reads each planted
clock, holds a clock that changes, never moves a close wrongly, and that every one of six removals is seen. The
literature says both range estimators need one bar per row, and pairs that never cross a gap. They disagree on one
point, recorded rather than resolved: the vault row named the OPEN as the odd column, and the data name the CLOSE.
