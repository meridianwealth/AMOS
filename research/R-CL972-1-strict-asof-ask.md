# R-CL972-1 — what the ruled "strict as-of leg" of the PIT replay is to build, now that our stores cannot hold first prints for history

Session A1, worktree wt-A1, cluster F199-PIT-REPLAY-PROOFS, row CL-972 (K05/evidence). Started
2026-11-29. The route, the first measurement and the finding are in
`research/R-F199-pit-replay-proofs.md` Part 7 (commit 17c86e30); this note carries the four steps.

**The ruling the ask is about.** Ledger note 905f4bc5, decision 3, taken as recommended (*"yes for
items 12"*): *"A strict as-of leg for the PIT replay. Recommend yes, record-only. The replay is live
(67 rows) but reads today's series, so the verdict-change share cannot be measured. (S1-2)"*. The
question it serves, LF01.10 (`governance/question_register/families/LF01.json`): *"rerun with
strictly as-of data (delisted names included, prices as first published, corporate actions applied
only from their effective date). How much of the result survives?"*

**The dependency to break every option against (amos-assistant, 2026-11-29).** R-CL984-1, A11's
ask now with Hussain (`research/R-CL984-daily-field-alternation.md` sections 12-14), recommends
(c1): `adjusted_close` for every non-US equity, everywhere. Its alternatives are (c2), raw
`close` everywhere, and (c3), (c1) plus one reader.

## 1. Step 1 — each option broken ALONE on our stores (2026-11-29, session A1)

### The measurement every option is broken against (corrected)

`research/measure_cl972_first_print_coverage.py`, run 2, records
`artifacts/cl972_first_print_coverage/run2_lag{3,7,14}.json`, over all 201 rows of the live
`data/trials/pit_replays.jsonl`, each window bar classed against its cache file's vintage ledger.

**Run 1 (17c86e30) was wrong and is corrected here.** Its two "complete" rows were VIPS.US
windows starting in 2023. Run 1 called a bar FIRST_PRINT when it reached the ledger after the
ledger's first row, so a file backfilled later had its old bars read as first prints, although
we first saw them years after they were published. Run 2 counts a bar as a candidate first print
only if the ledger FIRST saw it within L calendar days of its own date. L is chosen a priori: 7
days (a weekend, a market holiday and two to six fetches a day, with margin), with 3 and 14 run
as sensitivity. Any other bar is PRE_LEDGER (in the ledger's first row) or SEEN_LATE.

| Class (share of 578,516 window bars) | L = 3 | L = 7 | L = 14 |
|---|---|---|---|
| PRE_LEDGER: first print never recorded | 90.6% | 90.2% | 89.0% |
| SEEN_LATE: first seen more than L days after its date | 3.2% | 2.8% | 2.5% |
| RESTATED_LOST: seen in time, year restated since, nothing kept | 3.5% | 4.0% | 4.9% |
| FIRST_PRINT: seen in time, never restated | 2.7% | 3.0% | 3.6% |
| **Rows whose whole window is as-of** | **0 of 201** | **0 of 201** | **0 of 201** |

What restated the lost bars, at L = 7: CORRECTED 16,226 (70%), BACK_ADJUSTED 7,008 (30%),
RESPANNED 47. The year is the ledger's grain, so a restated year may hold bars that did not move:
these figures err toward lost, never toward first print. Not one replay row can be replayed
strictly as-of on what the estate holds.

### (a) Build the leg as ruled, record-only: per-row coverage, and an as-of replay and verdict only where coverage is complete

**Broken.** Today it yields 0 verdicts in 201 (table). Going forward, `series/kept_blocks.py`
(R-F14L-1, 3096c90a, PROVISIONAL) keeps each replaced year once the release carries it, which
turns RESTATED_LOST into RESTATED_KEPT. But it cannot create first prints for bars published before
it ran. A judged window is the last quarter of a multi-year span (`holdout_reservation`, §46.9
25%; the measured windows start 2017-2025), so a window becomes wholly first-print only once every
one of its bars arrived after adoption. **The earliest is about the window's own length after
adoption: years for a daily window, weeks for a short intraday one.** Intraday is also excluded
from keeping (`KEEP_SUFFIXES` is daily and OHLCV only; 72% of the measured bars are intraday), so
an intraday bar later CORRECTED stays lost even after adoption. **What (a) still delivers:**
per-row coverage on every replay, which is itself the measurement LF01.10's stop rule asks for
(*"every source feeding an admitted strategy has an as-of verdict"*), and never a restated value
passed off as a first print.
**Against R-CL984-1:** under (c1) or (c2) alike, (a) reads whatever field the file holds, so its
coverage does not move. A field flip (CL-984's own finding) is a whole-file RESPANNED or
BACK_ADJUSTED vintage, which (a) counts as restated, correctly.

### (b) (a) plus a raw-close and corporate-action path, so a dividend's back-adjustment stops counting as lost

**Broken on two counts.** First, the ceiling: back-adjustment is 30% of the lost bars (7,008 of
23,281 at L = 7, about 1.2% of all window bars), and CORRECTED (70%) is a vendor changing a
value, which a raw field suffers as well. Even complete success moves FIRST_PRINT from 3.0% to
about 4.2%, and still 0 rows. Second, it needs a store the estate does not have: raw close
captured at first publication, plus a corporate-action ledger with effective dates. The daily
files hold one field (the sidecar's `field`, `adjusted_close` for AAPL_US_daily). The nearest
module is `adaptive_apex/runtime/corporate_actions.py` (found by `tools/capability_inventory.py
--check "corporate action"`, this session). It ATTRIBUTES a move to an action registered from
reference data (`build_default_registry`), and by its own docstring it *"does **not adjust the
price series**"*. It is a seam for (b), but it is not an effective-dated action ledger over the
replayed universe. How many of the 201 replays' instruments it carries is owed in step 3.
**Against R-CL984-1:** (b) pulls against (c1). Under (c1) the raw field would have to be fetched
and kept as a SECOND series beside the adjusted one. Under (c2) the raw field is already what
non-US files hold, so (b) needs only the action ledger for those, but US files stay adjusted. If
(b) were chosen, the two asks would need ruling together.

### (c) A vendor point-in-time (as-first-published) dataset for history

**Broken on our stores.** Nothing here can hold or check one. No module reads a vendor vintage,
and the one vendor in use (EODHD, `vendor` on every ledger row read) serves a current series. Its
cost is a spend and is **UNKNOWN** here: a figure needs a primary source and is owed in step 2,
or the option goes to Hussain without a price. Scope: the measured windows cover 201 replays
over US and non-US equities, FX and crypto, daily and intraday, so a point-in-time set covering
only US daily equities would cover a fraction of them (that fraction is owed in step 3).
**Against R-CL984-1:** independent of the field ruling. A point-in-time set carries its own field.

### (d) Record coverage only, and retire the verdict-change share as unmeasurable for history

**Broken against LF01.10.** The question stays open with no route to an answer, and S1-2's
evidence trail (*"S1-2's evidence trail needs a replay on the bars the judge actually saw"*, the
CL-972 row's own words) keeps its gap. It is also (a) without the as-of replay, so (a) dominates
it, unless the as-of replay costs something (a second engine run per judged cell). That cost is
owed in step 3 from the CL-721 replay's own timing.
**Against R-CL984-1:** independent.

### What step 1 found that no option fixes

The obstacle the ruling named ("reads today's series") is not the one that binds: the replay
already reads exactly the judged bars, inside the judge's act. **Ninety percent of the history
any window covers was never recorded as first published, and no build on our stores can recover
it.** Any option except (c) answers LF01.10 only for bars published after the build lands.

## 2. Step 2 — the sources, graded, read at each of step 1's breaks (2026-11-29, session A1)

Fetched 2026-11-29 by a research-leg agent. The two sources that decide options (b) and (c),
EODHD's methodology page and Norgate's price page, were fetched AGAIN by a second agent and
every quote below from them matches that second read word for word. S1 and S2 were read from
the PDF text. S6 was reachable only as an abstract and is NOT USED.

| # | Source | Read | Grade | Finding, quoted | Scope, and where it stops short of our case |
|---|---|---|---|---|---|
| S1 | Croushore & Stark, "A Funny Thing Happened on the Way to the Data Bank", Philadelphia Fed *Business Review*, Sep/Oct 2000, https://www.philadelphiafed.org/-/media/FRBP/Assets/Economy/Articles/business-review/2000/september-october/brso00dc.pdf | full text (PDF) | B-level as a source here: the authors' own non-refereed summary of their refereed real-time data set (*J. Econometrics* 2001, not fetched) | *"the results of empirical research in macroeconomics sometimes change significantly when revised data are used."* and, the other way, *"we concluded that most empirical work in macroeconomics holds up fairly well when the vintage of the data is changed, but some empirical methods ... are more sensitive to vintage than others."* | Estimated macro aggregates, not traded prices. It establishes that vintage can matter and that how much depends on the method. It does not say how much for a trading rule. |
| S2 | Schwarz, Walter & Weiss, "Rewriting CRSP's History", *JFQA*, 2026-02-24, https://jfqa.org/wp-content/uploads/2026/02/26501_Rewriting_CRSP_History.pdf | full text (PDF) | A-minus: peer-reviewed, one study, not replicated | **Against the ask's premise:** *"Reassuringly, average premia and their significance remain largely unaffected, suggesting CRSP changes mainly introduce unsystematic variation without altering key asset pricing conclusions."* Its own limit: *"we cannot rule out that specific asset pricing applications with specific methodological choices might yield significantly different conclusions about the cyclicality of premia."* Measured: 9.62% of monthly US stock returns rewritten by more than 1 bp, 97.7% of it from dividend reinvestment timing | Monthly cross-sectional sorts averaged over 1968-2023, and one vendor's methodology change, not value corrections. Our rules are single-instrument timing rules judged on short holdouts, where unsystematic variation does not average out. It does not reach crypto, FX or intraday. |
| S3 | EODHD, "Data Methodology", https://eodhd.com/help/methodology | full page, read twice | B: EODHD sells end-of-day, intraday and fundamentals data, and is our vendor | Under "Is the data versioned? ...": *"No. We provide only the current version of the data."* and *"A correction overwrites the existing record, and change timestamps are not stored."* Under "Can historical data be corrected later?": *"Yes. Previously published bars, splits and dividends can be corrected, and there is no fixed correction window."* and *"adjusted_close is recalculated across the whole history every time a new split or dividend is added"*. On the remedy: *"Because raw OHLC is not rewritten for corporate actions, you can also rebuild an as-of adjusted series yourself"* and *"To reproduce what was available on a given date, keep dated snapshots of your downloads and compare them."* | The vendor's own statement of its process; no measurement. It is decisive on availability, and it says the same as step 1's measurement. |
| S4 | Norgate Data, US stock market packages, https://norgatedata.com/stockmarketpackages.php | full page, read twice | B: Norgate sells end-of-day equity data subscriptions | *"12 months = USD 630"* (Platinum, *"Historical data back to 1990."*, *"Also includes access to delisted securities and historical index constituents."*); *"12 months = USD 787.50"* (Diamond, back to 1950). The phrases "as first published", "point-in-time" and "unrevised" do not appear on the page. | Buys survivorship-free US end-of-day history (CL-58's question), NOT first-release prices. US equities only, daily only. |
| S5 | Portfolio Optimizer, "Adjusted Prices Without Look-Ahead Bias", https://portfoliooptimizer.io/blog/adjusted-prices-without-look-ahead-bias/ | full page, through the fetch tool's summariser (one read) | B: sells a portfolio API including forward-adjusted prices, the remedy it argues for | *"the backward-adjusted price on any given past date depends on all future events."* SPY's 2021-12-31 adjusted close read 473.50 on 2022-05-04 and 471.47 on 2022-06-18 | One ETF and the price series only, no rule result. Also cited by A11 in R-CL984-1 step 2. |
| S6 | Ince & Porter 2006, *J. Financial Research* | ABSTRACT ONLY, NOT USED | — | — | — |

**Searched and not found:** a vendor that sells as-first-published daily price vintages, with a
published price. Norgate (S4) is the nearest published price, and it buys something else.
Sharadar's only figure came from a third-party listing and is not used. No public WRDS/CRSP price
page was read. **So (c) has no cost figure with a primary source: no vendor page read offers the
product.**

### Each step-1 break, read against the sources

- **(a)** S3 is the vendor confirming step 1: there are no vintages to fetch, and the remedy it
  names (*"keep dated snapshots of your downloads"*) is exactly what the vintage ledger plus
  `kept_blocks` does. (a) is the vendor's own recommended route, and it covers history only from
  when the snapshots began.
- **(b)** S3 supports the mechanism for the back-adjustment share: *"rebuild an as-of adjusted
  series yourself"* from raw OHLC and dated splits and dividends. The same page bounds it:
  corrections overwrite *"and change timestamps are not stored"*, so the 70% of losses that are
  corrections stay lost. S5 and S2 agree that back-adjustment changes the past series. S2 says
  the effect on long-run averages is small, and step 1 says it is 30% of 4% of the bars.
- **(c)** No source offers it. S4's USD 630 a year is the price of survivorship-free US history,
  not of first prints. Stated plainly: (c) has no product to buy among the vendors read.
- **(d)** S2 is the strongest source for (d): if restatements mostly add unsystematic variation,
  the verdict-change share may be small, but its own limit and our setting (single-rule timing,
  short holdouts) leave that unmeasured. S1: the effect depends on the method, so it is ours to
  measure, not to assume.
- **E (worth pre-registering):** on the few windows where it can be done, replay on today's
  adjusted series and on a series rebuilt from raw OHLC and dividends dated before each bar.
  That measures the back-adjustment share's effect on a verdict, the one part of the question our
  stores and S3's remedy can reach.

## 3. Step 3 — refine, then RECOMMEND, before any pre-registration (2026-11-29, session A1)

### What step 1 owed, measured now (this tree, the run-2 L = 7 record)

- **Corporate-action coverage:** `adaptive_apex/runtime/corporate_actions.py`
  `build_default_registry` returns an EMPTY registry, by its own docstring (*"EMPTY, and
  deliberately so"*). It carries 0 of the 134 replayed instruments, so (b)'s action ledger would
  have to be built from nothing.
- **Where the window bars are:** intraday 77.4% (US 23.3, FX 23.0, crypto 17.4, non-US 13.7);
  daily 22.6% (US 12.0, FX 4.6, crypto 3.5, non-US 2.5). Back-adjustment for dividends, the only
  part (b) reaches, applies to equity daily files: 14.5% of window bars. A US-only daily product
  such as S4 would reach 12.0%.
- **The as-of replay's cost under (a):** today it runs on 0 rows (no window is complete), so its
  engine cost is nil. The per-replay coverage reading is one read of the file's vintage ledger,
  which the judge's own process already serves (`market_data.read_vintages`), plus a year-set
  test per bar. As coverage grows, each complete window costs one more `replay_window` run on the
  rebuilt series. That run's time is owed in the build's own measurement (pre-registered in step 4).

### Refinement

- **(a′) = (a), with its limit stated in the record.** Each replay block carries a `first_print`
  section: the bar counts per class (FIRST_PRINT, RESTATED_KEPT, RESTATED_LOST, SEEN_LATE,
  PRE_LEDGER), the lag L used (7 days, chosen a priori, recorded with the figure), and the
  `kept_blocks` state of the release. Where every window bar is FIRST_PRINT or RESTATED_KEPT, the
  series is rebuilt (today's body with the kept years put back, `kept_blocks`' own stated
  identity) and replayed, and the as-of figures are recorded beside today's, with `decides: False`
  as on the rest of the block. Where coverage is incomplete, it records UNKNOWN with the counts and
  never a figure. Record-only, exactly the ruling's words. No new number reaches a decision path:
  L shapes a record field only.
- **(b) is narrowed to E.** Its ceiling is about 1.2% of window bars and still 0 rows, and it
  needs a raw field plus an action ledger the estate does not have (registry empty). Kept as the
  pre-registerable experiment step 2 named, not as a build.
- **(c) is dropped as an option for now:** no vendor read sells as-first-published prices
  (step 2). S4's USD 630 a year is survivorship-free US history (CL-58's question), and it is not
  offered as an answer to this one.
- **(d) is dominated by (a′):** (a′) records the same coverage and adds verdicts as they become
  measurable, at nil cost today.

### RECOMMENDATION: (a′), record-only

**Build (a′), record-only, and state with the build that the verdict-change share LF01.10 asks
for is unmeasurable for history on any store the estate holds or could buy among the vendors
read: about 90% of window bars predate any record of their first print, and the vendor keeps no
vintages (S3).** The reason: it is the ruling's own build, honest about what it can see (S1, S2:
whether vintage matters depends on the method, so it is ours to measure, never assumed small), and
it is the vendor's own recommended route (S3, *"keep dated snapshots"*). Coverage grows from the
moment `kept_blocks` reaches the running release.

**What Hussain would be confirming:** (i) the ruled leg is built as (a′), with UNKNOWN wherever the
first print is gone; (ii) the expectation in decision 3, that the share becomes measurable, is
corrected to "measurable only for bars published after `kept_blocks` runs, and only for daily and
OHLCV files". Intraday is excluded from keeping (`KEEP_SUFFIXES`; R-F14L-1's own step 3 costed
it at about 20 MB a day) and is 77% of the bars; whether to extend keeping to intraday is
R-F14L-1's question, not this one.

**Dependencies, stated.** (a′) leans on `series/kept_blocks.py`, which is R-F14L-1, PROVISIONAL
under ledger 0766b79b and awaiting Hussain's review. If R-F14L-1 is reversed, (a′) still records
coverage, but RESTATED never becomes KEPT, and a complete window needs a whole window of bars that
were never restated.

**Under each outcome of R-CL984-1** (A11; recommends (c1)):
- **(c1) adjusted_close for every non-US equity, everywhere:** (a′) holds unchanged. It reads
  whatever field the file holds, and a back-adjustment is a restatement `kept_blocks` keeps.
- **(c2) raw close everywhere:** (a′) holds unchanged. Non-US daily files stop back-adjusting
  (fewer restatements, slightly higher coverage on 2.5% of bars). (b) would become cheaper for
  non-US, but its ceiling does not change.
- **(c3) (c1) plus one reader:** as (c1).
**The two asks need not be ruled together:** the recommendation is the same under every outcome
of R-CL984-1. They would need joint ruling only if (b) were built, and it is not recommended.

**Step 4 will pre-register** a gate (`scripts/mc_cl972_first_print_leg.py`) with planted vintage
ledgers: a backfilled file (old bars seen late: must read SEEN_LATE, never FIRST_PRINT, the run-1
defect), a corrected year with nothing kept (RESTATED_LOST, no figure), a corrected year with
kept blocks (rebuilt series equal to the replaced body, byte for byte), a never-restated window
(FIRST_PRINT, as-of figures equal to today's), and a field flip (whole-file restatement). Each
plant has a healthy twin, on a fixed seed and a fresh one.

## 4. Pre-registration of the step-4 gate (committed BEFORE `scripts/mc_cl972_first_print_leg.py` exists; 2026-11-29, session A1)

**What it tests.** Whether (a′)'s two mechanisms, the bar classification and the rebuild of a
kept vintage, do what step 3 claims, on planted vintage histories run through the estate's own
`series.fingerprint` and `series.kept_blocks` (the code a build would stand on). The classifier
and rebuild under test are written INSIDE the gate as the reference the build must reproduce.
No live store is read or written.

**Worlds.** Each world is a synthetic daily CSV of 3 years of business days with seeded closes,
and a vintage ledger built by publishing successive texts through `fingerprint.fingerprint_text`,
`fingerprint.locate_text` and `kept_blocks.keep` into a temporary folder, exactly as
`market_data._record_vintage` composes them. 20 worlds per seed; seeds **9721** (fixed) and
**20261129** (fresh, first use here). L = 7 days.

**Plants (each must read RED: its stated wrong reading is caught) and twins (must read GREEN):**
- **P1 backfill.** The file is first published with only its last 60 bars, then EXTENDED
  backwards to the full span 30+ days later. Required: every backfilled bar is SEEN_LATE, 0 of
  them FIRST_PRINT. *Twin T1:* the full span published from the first row, then appended daily:
  the appended bars are FIRST_PRINT.
- **P2 correction, nothing kept.** One year's closes change in a later publish, with keeping off
  (no replaced text handed over). Required: that year's bars are RESTATED_LOST and the window's
  as-of figure is UNKNOWN (no number). *Twin T2:* the same publish with no value changed: SAME,
  bars stay FIRST_PRINT.
- **P3 correction, kept.** As P2, with keeping on. Required: the rebuilt body (today's body
  with the kept years put back) equals the replaced body byte for byte (digest equal) in 20 of
  20 worlds, and the bars read RESTATED_KEPT. *Twin T3:* the rebuild of a never-restated file
  equals today's body.
- **P4 never restated.** Appended daily only. Required: every in-lag bar FIRST_PRINT, the
  window complete, and the as-of replay figure equal to today's (identical series).
- **P5 field flip.** The whole file republished with every close scaled (as an adjusted/raw
  flip, CL-984). Required: every bar restated (KEPT with keeping on, LOST off), none FIRST_PRINT.

**Pass bar (materiality):** each plant RED and each twin GREEN in **20 of 20 worlds on both
seeds**. One miss in one world is a RED gate, because each clause is a claim made of every
window, and a single wrong FIRST_PRINT is the run-1 defect that step 1 found. **Recorded:**
`artifacts/mc_cl972_first_print_leg/seed9721.json` and `seed20261129.json`, through
`gate_report.write_record`, with the gate's blob hash.

**Simulation leg:** scripts/mc_cl972_first_print_leg_r2.py (re-issued; ~~scripts/mc_cl972_first_print_leg.py~~, see the amendment below)

**The graded sources this gate stands on (from step 2, grade first):**

| Grade | Source | Bears on |
|---|---|---|
| A | Schwarz, Walter & Weiss, "Rewriting CRSP's History", JFQA 2026 (peer-reviewed, one study, not replicated, so A at its weakest) | whether restatements move results: the averages mostly not, the cyclical results possibly |
| B | EODHD, "Data Methodology" (sells the data; our vendor) | no vintages are kept and corrections overwrite, so (a′)'s snapshots are the only route |

**Agreement:** (interim, restated with the results) the code (no as-of read; `kept_blocks` keeps
replaced years from adoption), the vault (decision 3 expects the share to become measurable), and
the research (the vendor keeps no vintages; whether vintage matters depends on the method)
DISAGREE on one point: the vault's expectation. Code and research agree that history before the
snapshots cannot be recovered. The gate tests only the mechanism's honesty, not that expectation.

**What would change the recommendation:** P1 or P5 reading any FIRST_PRINT means the
classification cannot be built honestly as designed, and (a′) goes back to step 1. P3 failing
means `kept_blocks` cannot rebuild a vintage, and (a′) reduces to (d) until R-F14L-1 is repaired.

### Pre-registration amended (2026-11-29, session A1), before the r2 gate exists

The gate committed at ad3448dd carried its R24 declaration as a string, and the commit route
refuses a step-4 note whose gate lacks the R24 dict literal `tools/r24_conformance.py` reads. A
gate may not be edited after its runs (G1), so the gate is re-issued as
**`scripts/mc_cl972_first_print_leg_r2.py`**. It is the same code with the R24 literal in the
declared form, and nothing else changes. Its records are `artifacts/mc_cl972_first_print_leg_r2/seed9721.json`
and `seed20261129.json`. Everything else in this section stands as committed at 38bd5f90: the
plants, twins, worlds, seeds, L and the pass bar. **Stated:** ad3448dd was run once on both seeds
before this amendment and read GREEN 20 of 20 on every clause. Those runs are disclosed here and
are not the scored runs. Its records (`artifacts/mc_cl972_first_print_leg/`) are left uncommitted.

**Simulation leg:** scripts/mc_cl972_first_print_leg_r2.py

## 5. Step 4 results against the pre-registration at 38bd5f90, as amended at acf15c67 (2026-11-29, session A1)

The gate `scripts/mc_cl972_first_print_leg_r2.py` was committed alone at eec8d357, after the
amended pre-registration acf15c67 and before any scored run. Its blob
`c3c2990a296cf7770ce80e9dbb698c0d69b451af` was the same before and after both runs. Records:
`artifacts/mc_cl972_first_print_leg_r2/seed9721.json` and `seed20261129.json`. The superseded gate
ad3448dd read the same 20 of 20 on every clause in its disclosed, unscored runs.

**GREEN on both seeds: every clause held in 20 of 20 worlds.**

| Clause | seed 9721 | seed 20261129 |
|---|---|---|
| P1 backfilled bars: all SEEN_LATE, none FIRST_PRINT (the run-1 defect caught) | 20/20 | 20/20 |
| P2 correction, nothing kept: RESTATED_LOST, as-of figure UNKNOWN (no number) | 20/20 | 20/20 |
| P3 correction, kept: RESTATED_KEPT, rebuilt body byte-exact to the replaced one | 20/20 | 20/20 |
| P4 never restated: as-of figure equal to today's | 20/20 | 20/20 |
| P5 field flip: every bar restated (KEPT on, LOST off), none FIRST_PRINT | 20/20 | 20/20 |
| T1 full span then daily: window all FIRST_PRINT | 20/20 | 20/20 |
| T2 identical republish: stays FIRST_PRINT | 20/20 | 20/20 |
| T3 rebuild of an unrestated file equals what was published | 20/20 | 20/20 |

**Stated against the pre-registration.**
- The "as-of figure" is the window's summed log return on the rebuilt body, a stand-in for the
  replayed paper figure. The pre-registration did not name the engine. It tests that the rebuilt
  series is the one replayed. The paper engine's own run on it is the build's to prove.
- The rebuild needed a rule `kept_blocks` does not state: walking back, each later row's span is
  truncated to its own `old_first`..`old_last` before its kept years are put back. Without it, a
  restating publish that also EXTENDED the file (P3 adds a bar) would carry the new bar into the
  old vintage. The build carries this rule, and P3 pins it.
- Not run: the run-1 classifier against P1. That it reads backfilled bars as first prints is
  established on the live stores (section 1, the VIPS.US rows), not by this gate.

**Agreement:** the code (the estate's own `fingerprint` and `kept_blocks`, driven as
`_record_vintage` drives them) and this gate agree that (a′) can be built honestly. It never
reads a restated, backfilled or flipped bar as a first print, and it rebuilds a kept vintage
exactly. The research (S3: the vendor keeps no vintages; S1, S2: whether vintage matters depends
on the method) agrees that dated snapshots are the only route. **They disagree with the vault on
one point:** decision 3 expected the share to become measurable, and on our stores it becomes
measurable only for daily and OHLCV bars published after `kept_blocks` reaches the running
release. That correction is what this ask carries.

**The recommendation is unchanged: (a′), record-only**, with decision 3's expectation corrected as
step 3 states, under every outcome of R-CL984-1.
