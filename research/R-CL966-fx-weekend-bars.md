# R-CL966 — weekend-stamped bars in the vendor's FX daily files, and which readers take them as trading days

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-966 (K04,
logged by A2 from CL-962's step 1). No ruling is needed (the row says so). This note is written
as the work goes, so it is on the record before any build.

## 1. Route (R4), so far

**The claim** (CL-966): *"The vendor's FX daily files began carrying WEEKEND-stamped bars in
2025, a change nothing guards ... every reader that joins FX series by date takes them as
trading days."*

1. **Our own data** (measured 2026-11-20, live cache, read only): 156 of the 157 FX daily files
   hold weekend-stamped bars. Counted by stamp year across all of them: 374 (2019), 675, 642,
   700, 726, 934 (2024), then **6,338 (2025) and 8,703 (2026)**. So weekend bars are not new in
   2025; their number rose about tenfold. A Saturday bar of EURUSD carries a value at or within a
   few pips of the Friday bar before it (2025-07-05 1.17702 against Friday 1.17667; 2025-08-23
   1.17152 against 1.17152).
2. **The docstring** of `adaptive_apex/series/series_clock.py` (CL-410) answers what such a bar
   IS: *"the vendor's close is the 00:00 UTC price labelled with the date that midnight
   begins"*, and *"a lag is in CALENDAR days, so an offset bar stamped Saturday is read against
   Friday's UTC day."* So a Saturday-stamped bar is, on the vendor's own clock, the close of
   the week's last trading day, and the clock is a lag, not noise. The same module's checked
   join already handles it: *"A bar moved onto a Saturday or Sunday of a weekday calendar is"*
   dropped for kind 'close' and *"COMPOUNDED into the next kept weekday for kind 'return'"*
   (`align`, `weekdays_only`).
4. **Who consumes.** Readers that join FX daily series through the clock: `capital_framework`'s
   ERC correlations and `seam_repair` (CL-416), `g4_clock`, `t2_live_run`. Readers that join by
   RAW date, with nothing about the weekday: `stats/alignment.aligned_observations` and its
   callers (`research/tail_correlation`, hence `research/held_book` and the judge's pair
   correlations, and `compliance/shortlist`), and `research/basket_lane.align` (measured by
   CL-962: 64 weekend dates in the FX basket's common calendar, all after 2025-08-01).

**Clause (a):** the series clock and the raw-date readers disagree on what a weekend bar is.
The clock calls it Friday's close on a one-day lag; a raw-date reader calls it an extra trading
day. That disagreement is the finding.

## 2. What is not yet measured (the row's OPEN PART), and the next step

For each raw-date reader: how many of the pairs or dates it reads are weekend-stamped FX bars
today, and how far its output moves when they are read through the clock's own rule. Not yet
measured; no build is chosen until it is. Candidates being weighed:

- route each raw-date reader of a weekday instrument through `series_clock.align`;
- one guard in `stats/alignment.aligned_observations` for weekday instruments;
- a declared weekday mix in the daily file's sidecar, so a reader can refuse a file whose
  convention changed.

Each will be broken alone on the stores before one is recommended.

## 3. Measured: what a raw-date join does with the weekend bars, against the clock's join

Measured 2026-11-20, read only, by `research/measure_cl966_weekend_joins.py` (record: the CL-966
joins run file under the artifacts folder). Daily returns from 2025-01-01, each file's own rows,
joined by stamp date (RAW, as `stats/alignment.aligned_observations` joins) and after
`series_clock.align(..., kind="return")` on each side (CLOCK, the join CL-416 put under the
capital framework).

| Pair | RAW shared dates | of which weekend | RAW correlation | CLOCK shared | CLOCK correlation |
|---|---|---|---|---|---|
| EURUSD / GBPUSD | 494 | 2 | 0.789 | 456 | 0.786 |
| EURUSD / USDJPY | 498 | 6 | -0.612 | 456 | -0.620 |
| CHFZAR / EURUSD | 556 | 64 | 0.029 | 305 | 0.108 |
| AUDUSD / NZDUSD | 663 | 170 | 0.856 | 493 | 0.872 |
| EURUSD / SPY | 473 | 0 | 0.004 | 437 | -0.005 |
| XAUUSD / EURUSD | 604 | 112 | 0.379 | the clock read failed for gold: not measured | |

**Reading.** The raw join takes weekend dates as shared trading days wherever both files carry
them, up to 26% of the shared dates (AUDUSD and NZDUSD). On the majors the correlation moves by
0.003 to 0.016; on the cross it moves from 0.03 to 0.11, with the clock holding 163 of CHFZAR's
dates (its quarters read MIXED or UNMEASURED) rather than guessing them. The clock's join is
the estate's existing answer and is already proven (CL-416's gate); the raw-date readers are the
gap. XAUUSD's clock reading failed in this script and is not read as anything; it is the next
measurement before any option is chosen.

## Step 1 — each option broken alone on our stores

Measured 2026-11-20, read only, on the same pairs and returns as section 3 (the fold below was
computed by the same script's `returns`, inline; its figures are in this table and are the only
record of it).

**Why gold read nothing through the clock.** Not a failure: XAUUSD has no 1h file and no USD
legs, so `series_clock.reading_for` has no anchor and reads all 148 of its quarters UNMEASURED,
and `align` holds all 667 of its returns rather than guess. (It reads the OHLCV file, not the
daily one.)

| Option | EURUSD/GBPUSD | EURUSD/USDJPY | CHFZAR/EURUSD | AUDUSD/NZDUSD | XAUUSD/EURUSD |
|---|---|---|---|---|---|
| RAW, as today | 0.789 | -0.612 | 0.029 | 0.856 | 0.379 |
| (a) route every raw-date reader through `series_clock.align` | 0.786 | -0.620 | 0.108 | 0.872 | nothing: all 667 held |
| (b) fold a weekend-stamped return into the next weekday, no lag reading | 0.788 | -0.616 | 0.040 | 0.872 | 0.383 |

- **(a) alone.** It fixes both the weekend bars and the cross's one-day lag, where an anchor
  exists. **Break a-1:** an instrument with no anchor (gold today) drops out of EVERY join, and
  CHFZAR loses 163 of its dates to MIXED or UNMEASURED quarters. A reader whose question needs
  gold would read nothing.
- **(b) alone.** It removes the weekend bars everywhere and keeps every instrument: on
  AUDUSD/NZDUSD it reads the clock's own figure to the fourth decimal. **Break b-1:** it does
  not fix the cross's one-day lag (CHFZAR/EURUSD 0.04 against the clock's 0.108), which is
  CL-410's fault, not this row's. **Break b-2:** `aligned_observations` takes VALUES, not
  returns; a caller that passes closes needs the clock's other rule (drop the weekend close), so
  the guard must be told which kind it joins.
- **(c) a weekday mix declared in each daily file's sidecar, read by the readers.** **Break
  c-1:** 156 of 157 FX daily files carry weekend bars, so a reader that refuses a mixed file
  refuses almost all FX; and a declaration alone joins nothing differently.

Option (b) is the one that closes THIS row's defect for every reader without dropping an
instrument; (a) remains the right join where an anchor exists and is already used there. Step
2 asks the sources; nothing is built yet.

## Step 2 — the sources, read at each break

Read 2026-11-20 by a research leg; FULL TEXT means the page body was fetched in that run. NOT
USED, not opened past the abstract or not opened at all: every CME page (timed out), Lo and
MacKinlay 1990 (abstract only), Andersen et al., Scholes and Williams 1977. Nothing is graded A.

| Grade | # | Source (and what its publisher sells) | What it says | Bears on |
|---|---|---|---|---|
| B | 1 | Cboe FX, trading hours, cboe.com/about/hours/fx. Cboe sells FX spot trading | *"Sunday 5:00 p.m. ET"* to *"Friday 5:00 p.m. ET"* | spot FX does not trade on a Saturday UTC day after Friday's New York close: a Saturday bar is not a session |
| B | 2 | EODHD, end-of-day API, eodhd.com/financial-apis/api-for-historical-data-and-volumes. EODHD sells the data | *"Crypto and forex pairs trade around the clock, so their last bar is the current UTC day"*; and *"Forex are not provided by exchanges but rather by market makers, and so prices may not be accurate"* | the vendor's FX day is a UTC calendar day, so a quote taken after Friday's close lands on Saturday's UTC day |
| B | 3 | EODHD, the same vendor's own FAQ, eodhd.com/financial-academy/financial-faq/forex-exchange-working-hours | *"Forex operates 24 hours a day, five days a week."* | contradicts its own machine-readable listing of FOREX as *"Mon-Sun 00:00-23:59 UTC"* (eodhd.com/llms-full.txt): clause (a), two owners at one vendor disagree, and the weekend rows are the listing's |
| C | 4 | **Contrary.** IG, weekend trading, ig.com/en/weekend-trading. IG sells weekend CFDs | *"Weekend prices for indices, forex and gold are quoted separately to their weekday counterparts."* | weekend EUR/USD quotes exist, but as a separate retail CFD market, not interbank spot |
| C | 5 | **Contrary.** Chang, Pienaar and Gebbie, arXiv 2005.10568v4, an unrefereed preprint | *"Asynchrony is a statistical cause contributing to a decay in correlations as the sampling interval decreases."* | joining two series sampled at different instants lowers their measured correlation: an argument for the clock's lag reading (option a) where it can be read, and a known cost the fold (b) leaves on a cross |

### Step 2, what the sources do to step 1's breaks

- **They support (b) on what a weekend bar IS.** The spot market is shut from Friday 17:00 New
  York to Sunday 17:00 New York (row 1), and the vendor labels FX by UTC calendar day (row 2), so
  a Saturday-stamped value is a post-close quote on the vendor's day, not a trading session.
  Folding its return into the next weekday keeps the price move and removes the phantom day.
- **They name the vendor's own contradiction**, which is why nothing guarded the change: one
  page says five days, another says seven (rows 2 and 3).
- **Break b-1 stands and is named by row 5:** a cross's one-day lag is non-synchronous sampling,
  which only the clock's lag reading (a) corrects. That is CL-410's fault and stays with it.
- **No source measures the cost of folding a weekend FX bar.** That is step 4's question.

## Step 3 — the options refined, and the recommendation

**What each raw-date reader joins** (read in the code): `research/tail_correlation` joins
RETURNS (*"`series` maps symbol -> {date: return}"*), and through it `research/held_book` and
the judge's pair correlations; `compliance/shortlist` joins returns for its pairwise
correlations and clusters; `research/basket_lane.align` joins PRICES onto a common calendar,
which is CL-962's own row (A2) and is left to it.

| Option | Stands? | Why |
|---|---|---|
| (a) every raw-date reader through `series_clock.align` | no, as the general fix | drops any instrument with no anchor from every join (gold: all 667 returns held) |
| (b) fold a weekend-stamped return into the next weekday, for weekday instruments, in the joins that read RETURNS | yes | removes the phantom day everywhere, keeps every instrument, matches the clock on the majors |
| (c) a weekday mix in the sidecar, refused by readers | no | refuses 156 of 157 FX files and joins nothing differently |

**Recommendation (engineering, no ruling needed by the row): build (b).** In
`adaptive_apex/stats/alignment.py`, one function folds a series of dated RETURNS onto weekdays
(a weekend-stamped return compounded into the next weekday's), applied to every symbol that is
not a crypto symbol (`.CC`), the same weekday rule `series_clock` uses (`weekdays =
not symbol.endswith(".CC")`) and the same fold its `align` applies for kind 'return'. The two
return joins, `tail_correlation` and `shortlist`, call it before `aligned_observations`.
`aligned_observations` itself is unchanged, because it joins any VALUES and a close must be
dropped rather than folded.

**The reason, from steps 1 and 2.** Spot FX is shut from Friday 17:00 to Sunday 17:00 New York
and the vendor labels FX by UTC day, so a weekend-stamped bar is a post-close quote, not a
session (step 2); folding keeps its price move and removes the phantom day. It reads the clock's
own figure on AUDUSD/NZDUSD and keeps gold (step 1).

**What it does not do, stated.** It does not correct a cross's one-day lag (CL-410's fault; the
clock does that where an anchor exists). It does not touch the basket's price calendar
(CL-962).

**What step 4 must test.** Planted worlds of two correlated weekday return series where a
vendor adds weekend-stamped post-close quotes at a measured rate; the fold must recover the
true correlation better than the raw join, and must change nothing where there are no weekend
bars.

## Step 4a — pre-registration (committed before the gate script exists)

Committed alone, before `scripts/mc_cl966_weekend_fold.py` is written.

**A world.** Two weekday instruments over 500 weeks. Each weekday's true return pair is drawn
bivariate normal with daily volatility 0.006 each (a priori: the order of a major FX pair's
daily move) and correlation rho drawn uniformly from 0.2 to 0.9 per world. The TRUE series is
the weekday closes. **Truth** is the Pearson correlation of the two true weekday return series.

**The vendor's file** of each instrument is the true weekday closes plus, each week, a
Saturday-stamped bar with probability 0.9 and a Sunday-stamped bar with probability 0.9 (a
priori, matching EURUSD's measured two weekend bars in most weeks of 2026), each valued at
Friday's close times (1 + e), e normal with standard deviation 0.0003 (a priori: the measured
Saturday values sit at Friday's or within a few pips). The two instruments draw their weekend
bars independently.

**Arms**, each a Pearson correlation of returns computed on each FILE's own rows and joined by
date:

- RAW: as `aligned_observations` joins today;
- FOLD (the recommendation): each weekend-stamped return compounded into the next weekday's
  before the join;
- DROP (the plant): each weekend-stamped return discarded before the join, so the price move
  from Friday to the weekend quote is lost.

Error is |arm minus truth|. 400 worlds a seed.

**Criteria, fixed now.**

| # | Criterion | If it fails |
|---|---|---|
| F1 | FOLD's mean error is no greater than RAW's, every seed | the recommendation is OVERTURNED |
| F2 | with no weekend bars in either file, FOLD equals RAW exactly in every world | the fold changes data it has no reason to touch: unsound |
| P, the plant | DROP's mean error is GREATER than FOLD's, every seed | the gate cannot see a lost price move: unsound, and F1 is not read |

No tolerance. Seeds 9661 and 96612, and one fresh seed 202611209, run once after them.

Outside the worlds, stated: a cross's one-day lag (CL-410's fault); a weekend quote that moves
far from Friday's close.

## Step 4b — results of the pre-registration (40ac4ddf): the plant fires, F1 and F2 hold in every seed

Gate `scripts/mc_cl966_weekend_fold.py`, committed alone at deefdad2 (blob 3b2e9ad6), after the
pre-registration at 40ac4ddf and before any run; the blob was the same when it ran. Records
under the artifacts folder: `mc_cl966_weekend_fold_fixed` and `_fresh`. 400 worlds a seed.

| Seed | RAW mean error | FOLD mean error | DROP (plant) mean error | F1 | F2 | P |
|---|---|---|---|---|---|---|
| 9661 | 0.00100 | 0.00016 | 0.00053 | holds | holds | fires |
| 96612 | 0.00100 | 0.00018 | 0.00052 | holds | holds | fires |
| 202611209, fresh | 0.00099 | 0.00016 | 0.00051 | holds | holds | fires |

The plant fires: discarding a weekend return loses its price move and reads about three times
worse than folding, so the gate sees what it plants and F1 is read. Folding cuts the raw join's
error about sixfold, and with no weekend bars it equals the raw join exactly in every world.
The errors are small in these worlds (a weekend quote within a few pips of Friday's), as on the
real majors (step 1: 0.003 to 0.016); they are not small where both files carry many weekend
bars and the quote moves, which the worlds do not plant (stated in step 4a).

**The recommendation stands and is built next:** the fold, in `stats/alignment.py`, called by
the two return joins.

**Simulation leg:** scripts/mc_cl966_weekend_fold.py

**Agreement:** the code (the series clock already folds a weekend return for kind 'return'),
the sources (spot FX is shut over the weekend and the vendor labels by UTC day) and the planted
worlds agree that a weekend-stamped FX return belongs to the next weekday. They DISAGREE on the
cross: only the clock's lag reading corrects CHFZAR's one-day offset, which the fold leaves to
CL-410.
