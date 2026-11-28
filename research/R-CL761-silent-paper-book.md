# R-CL761 — the silent paper book (F195 / CL-761): research and a parked design

Session A12, worktree wt-A12, 2026-11-19. **Status: RESEARCH ONLY, BUILD NOT LANDED.** Hussain
re-handed A12 to F232 / CL-874 mid-build ("you hand 874 to a session to fix", relayed by
amos-assistant at 14:2xZ), so F195 returns to the pool. Nothing in `adaptive_apex/` or
`scripts/` changed. The design and its first code are parked as plain text under
`research/wip/` (`CL761-paper_book.py.txt`, `CL761-mc_cl761_paper_book.py.txt`). They are not
importable and not wired. The next holder reads this note first.

## Route (R4)

The claim (vault `05-build/open-items.md`, row CL-761): *"A day with zero paper fills across the
whole book, or zero signals, raises no health reading and no alert."*
- Step 1, our own data. The paper book is `data/tester/t1_state.jsonl`, and its per-period
  words are in `data/tester/telemetry.jsonl` (`shape: period`, `exposure`).
- Step 2, the docstrings. `alerts/activity.py` says it *"decides nothing; no decision path
  reads it"*. `health/store_liveness.py` judges a store *"only once it has been seen rewritten
  six times"*. `testing/forward_exposure.py` writes the closed vocabulary ACTIVE, QUIET,
  WAITING, STALE, BLOCKED and STUCK, and nothing that raises reads it (only `activity.py`
  reads `exposure_of`).
- Step 5, the store of what happened. This step answered the claim; the measurements are in
  the next section.

## Measured on this tree

These were measured read-only on the live stores on 2026-11-19, and each figure is derived
from data.
- **A zero-fill day is the book's normal day.** The timing book traded on 17 of 40 period days
  since 2026-10-06: 18 ACTIVE leg-days out of 370 exposed leg-days, a share of 0.049. It runs
  about 12 timing legs on a weekday and 2 at the weekend. A per-day "zero fills" alarm would
  fire on most nights, so the row's literal reading is refuted.
- **Engine-fault words are recorded and read by nothing.**
  - 34 legs read STALE on 2026-10-29 and 16 on 2026-10-31.
  - On those nights `H32.tester.stage3_filling` read "quiet within chance".
  - `tester.loop.A1` read "within measured deadline 1.3" (`data/health/harness_ledger.jsonl`).
  - Every one of those STALE words was the engine's *"no bar has ever reached the engine since
    admission"*, on the HOLD legs admitted on 10-29, whose first bar arrived on 11-02. That is
    an admission transient, not a fault. A fault reading needs an admission grace.
- **Live reading of the parked design on 2026-11-19:**
  - faults: GREEN, QUIET 3.
  - drought: GREEN. The book has gone 35 quiet leg-days and the chance of that is 0.160.
  - Reading the 31,244 period rows took 0.5 s.
- **Replay over all 44 nights:**
  - The drought rule would have filed once, on 2026-10-27, after 64 quiet leg-days (chance
    0.035). The cause of that drought is NOT established.
  - The fault rule would have filed zero times; the admission grace absorbed 10-29 and 10-31.

## Differential

1. **The literal reading: "zero fills today".** Rejected by the measurement above.
2. **Engine faults across the book go unread.** Confirmed: STALE, BLOCKED and STUCK are
   written per leg and raise nothing.
3. **A rule-level drought.** Every leg is QUIET, meaning bars were seen and no trade was given,
   for longer than the book's own rate allows. A broken signal path reads QUIET, so this is the
   only reading that would see one. Confirmed: no reading compares trading against its own
   history.
4. **The loop stops altogether.** Already covered by `tester.loop.A1` and stage 3. Not the gap.

## Gap (R3)

Nothing that raises reads the engine's own period words. Nothing judges the book's trading
against its own measured rate. A book whose legs are faulted, or whose rules have stopped
trading, reads healthy for as long as the loop keeps writing rows.

## Classification

This is a health reading. It detects and decides no trade, and needs no ruling: health-checker
upgrades need none (2026-10-05). It should be AMBER only, as R-12's rule requires for a new
reading, and born in shadow. Whether it PAGES Hussain stays his under the alert rules. No new
number is introduced: the design reuses `forward_exposure.STALE_AFTER_DAYS["default"]` (5),
`loop_stages.QUIET_BOUND` (5%) and `loop_stages.quiet_run_files`.

## Pre-mortem

Assume this fix had failed a month later. The likely reasons:
- (a) Trades cluster by regime, so a healthy cold spell files, and the alarm is learned to be
  ignored.
- (b) At the lowest trade share, a real stop is seen too late to matter. The MC below already
  shows this.
- (c) Admissions read as faults. The grace handles this.
- (d) One leg breaks while its siblings trade. That is book-level blind, a limit stated in the
  design.

## Graded sources (the research leg, 2026-11-19; "other way" rows marked)

| Grade | Claim | Source | Scope |
|---|---|---|---|
| A | The Poisson CUSUM is the standard tool for a shift in a count rate, and lower-sided ARL tables exist | Lucas 1985, Technometrics 27(2):129-144 | Assumes a known rate and independent counts |
| A | For 0/1 days, the Bernoulli CUSUM is equivalent to a geometric run-length CUSUM | Reynolds & Stoumbos 1999, JQT 31(1); Szarka & Woodall 2012 | Known p0, with a head start |
| A | Estimating parameters degrades in-control performance, so a larger Phase I is needed | Jensen, Jones-Farmer, Champ & Woodall 2006, JQT 38(4) | Review; the attribute-chart case is under-studied |
| A | Use a Bayes estimate of p0 when Phase I has zeros | Lee, Wang, Xu, Schuh & Woodall 2013, QREI | Upper-sided chart only. The Laplace share used here is its analogue |
| A | Estimation errors badly affect a CUSUM on autocorrelated counts | Weiß & Testik 2011, IIE Trans 43(11) | INAR(1) counts |
| A/B | OTHER WAY: on zero-heavy counts, a Poisson model sets limits too tight and false alarms rise | BMC Med Inform Decis Mak 2021 (ZIP CUSUM) | Influenza data, unreplicated |
| B | OTHER WAY: pages that come too often are skimmed or ignored | Beyer et al., Google SRE book ch. 6 (Google sells cloud and SRE services) | Web services |
| C | Fault signals that were not designed as alerts went unread (97 emails) | SEC 2013-222, Knight Capital | A single incident |

The sources are graded as the research leg found them, mostly from abstracts and secondary
summaries; none was read in full. Derived, not sourced: for a stop to exactly zero, the lower
Bernoulli CUSUM reduces to the run-length rule `(1-p)^k < bound`. That is
`quiet_run_files`, already in `health/loop_stages.py`.

## Reconciliation

- The code shows the vocabulary exists and has no raising reader.
- The vault (the row) asked for a zero-fill-day reading. The measurement shows the row
  mis-states the failure. This is a stale reading of the intent, not of the code: the row was
  written from the docstrings without the trade rate.
- The research agrees with reusing the run-length rule with a smoothed share. It warns about
  a short history and about clustering, and both are tested below.

## Simulation (the parked gate, one run, seed 20261119, 60 worlds per invariant)

The thresholds were set a priori, before the first run:
- I1, independent healthy books: 1.21 drought onsets per 100 nights against a bound of 3.
  **OK.**
- I2, regime-clustered healthy books: 3.69 against a bound of 6. **OK.**
- I3, books whose rules stop: 80.0% filed within 21 days, against a required 95%.
  **FAIL.** The worlds at a trade share of 0.02 need about 150 quiet leg-days, which is
  about three weeks.
- I4, faults: named 100%, admissions raised 0%, raised at 5 days behind 0%, at 6 days behind
  100%. **OK.**

**The gate's two plants are defective, and neither turns its own invariant red:**
- `--plant-no-grace` swaps `ADMISSION_REASON`, which the gate's own planted world reads too,
  so the admission still matches.
- `--plant-day-share` did not raise I1.

Both must be rebuilt before the gate counts as R-24 evidence.

**Agreement:** the measurement and the research agree that the row's literal per-day reading
is wrong and that the run-length rule with a smoothed share is the right family. The
simulation agrees on false alarms (I1, I2) and on faults (I4). It DISAGREES on detection
power at the lowest trade share (I3, 80%). That is open: either the 21-day expectation is too
strict for a book trading once every few days, or a lower-share book needs a different unit.
The next holder decides that with evidence, not by moving the threshold (R3).

## What the next holder starts from

1. Read `research/wip/CL761-paper_book.py.txt`. It contains the two questions,
   `HC.paper_book.faults` and `HC.paper_book.drought`, the admission grace, and the
   holds-excluded drought over `loop_stages.quiet_run_files`. Restore it to
   `adaptive_apex/health/paper_book.py`.
2. Fix both plants in `research/wip/CL761-mc_cl761_paper_book.py.txt`, then answer I3.
3. Wire the questions in `scripts/run_health_checker.py` beside 6e (`store_liveness`).
4. Add a `Registered` entry in `health/detector_changes.py` with `can_shadow=True`, and name
   the questions in `amos_health_checker_v10.yaml`.
5. Write tests: plant and twin per invariant. Then work through the new-HC-question checklist.

---

# The four steps, redone in order (session A5, worktree wt-A5, from 2026-11-19)

F195 was handed to A5 on 2026-11-19. Everything above this line is A12's parked research and
stays as written. The parked design was built before its options were broken one by one, so
the four steps are run here in order, each in its own commit: (1) every option broken alone
on our stores, (2) sources read in full text and quoted, (3) the refined set with the
recommendation, (4) a pre-registered simulation. Where a section below contradicts the parked
text, the section below is the later reading and says what it measured.

## Step 1 — every option, alone, on the live stores (2026-11-19)

All figures are derived from data: `data/tester/telemetry.jsonl` (31,244 period rows),
`data/tester/registry.jsonl`, `data/tester/strategy_metrics.json`,
`data/tester/loop_progress.jsonl` and `data/health/harness_ledger.jsonl` of the live tree,
read-only, on 2026-11-19 at about 15:30Z. Three scratch scripts made them (`break1.py`,
`break2.py`, `break3.py`, kept as `research/wip/CL761-step1-break*.py.txt`). Each option was
replayed night by night over the 44 to 45 nights since the first exposure word (2026-10-06).

### 1.0 Two facts about the store that every option stands on

**(a) A period row is filed under the leg's LAST BAR date, not the cycle's date.**
`scripts/t1_paper_run.py`: `period_end = r["last_date"] or args.fetched_on`. The cycle's date
is the row's `exposure.as_of`. So "what did the engine say on night N" must be read by
`as_of`, and a replay keyed on `period_end` sees rows that were written later (hindsight).
A12's replay was keyed on `period_end`. The replays below are keyed on `as_of` wherever the
option reads faults or coverage.

**(b) The partial days are a recorded incident, and a reading already covers it.** Keyed by
cycle date, the tester stepped 1 of 13 live strategies on each of 2026-10-15, 10-16, 10-17
and 10-18 (12 strategies last stepped on 10-14). `tester.loop.A1` read GREEN "age 0.0" on all
four nights. `data/tester/loop_progress.jsonl` records `t1_rc: 1` on those cycles. This is
F97 / CL-334 (commit 83185644: the T1 station died every cycle on the torn workbook). F97
built `adaptive_apex/health/forward_lane.py`, question `Q32.A1`, which compares each admitted
strategy's last paper bar with its own series, and a P1 page for a failing tester station.
`Q32.A1` has read GREEN "all 47 measured lanes within one bar" since. So **a strategy that
stops being stepped is not the open gap**: it was, until 2026-10-19.

### 1.1 Readings for "the rules have stopped trading" (the drought)

The timing book since 2026-10-06: 18 ACTIVE periods in 370 exposed leg-days over 40 period
days, 14 strategies (2 voided on 2026-10-12, 12 now). Weekdays: 32 days, 13 with a trade,
11.1 legs a day. Weekends: 8 days, 2 with a trade, 2.0 legs a day. The dispersion of trades
per day against a binomial with the pooled share is 0.97, so this record shows no clustering.

| Option | Nights AMBER (of 44-45) | Where it breaks, measured |
|---|---|---|
| D0 literal: no trade today | 30 (12 onsets) | Fires two nights in three. The row's literal ask. Refuted, as A12 found. |
| D1 run length in leg-days against the book's OWN pooled share, Laplace-smoothed (the parked design) | 1 (2026-10-27, run 64, chance 0.035) | (i) UNMEASURED until the first trade, so a book that never trades is never judged. (ii) The run lowers the share it is judged against: 0.080 on 10-20, 0.051 on 10-27. (iii) Its in-control share rests on 18 events. Needs 58 quiet leg-days today, about 6.3 period days. |
| D2 run length in DAYS (did the book trade today) | 2 (10-26, 10-27) | A weekend day of 2 legs weighs as much as a weekday of 12. A day on which one leg was stepped (10-15) counts as a whole quiet day, so a partial book reads as a drought. Needs 7 exposed days. |
| D3 lower-sided Bernoulli CUSUM toward p1 = p0/R, h = ln(1/0.05) | 0 | R = 2 needs 113 net quiet leg-days and R = 4 needs 76, against D1's 58, and one trade sets it back 26 to 35 leg-days. R is a new number. For a stop to zero it is slower than D1 on this record. |
| D4 run length per strategy | 0 | Each strategy needs 11 to 92 quiet days of its own before it could file, and 9 of the 12 live ones need 30 or more. Three have never traded forward and can never file. |
| D5 current gap longer than the longest gap on record | 4 (10-24 to 10-27) | No error bound. With 14 gaps on record, a new longest gap has a chance of about 1 in 15 by exchangeability alone, and after one long gap (8 days now) the rule goes deaf. |
| D6 run length in leg-days against each strategy's rate in the LONG REPLAY (`strategy_metrics.json`: 19 to 345 closed round trips over 6,289 to 9,594 daily bars per strategy, measured 2026-10-17) | 0 (closest 0.055 on 2026-10-28, run 73) | The replay counts closed round trips, the forward word counts bars with a trade. At one trade-bar per round trip the replay expects 7.1 ACTIVE periods against 18 seen (chance of 18 or more: 0.000), so that unit is wrong. At two (an entry bar and an exit bar) it expects 14.2 against 18 (chance 0.19), which the record does not reject. Needs 80 quiet leg-days. The store is a one-off measurement: a strategy admitted after 2026-10-17 has no rate unless the store is refreshed (all 14 have one today). Strengths: judged from the first night, no self-dilution, sees a book that never trades. |

What the store cannot say: whether the 2026-10-21 to 10-27 quiet stretch (the only night D1
files) had a cause. F102 (commit 32aa74d4, 2026-10-22) changed what the forward stage trades
in the middle of it. Not established either way.

### 1.2 Readings for "a leg is in an engine fault"

| Option | Nights AMBER | Where it breaks, measured |
|---|---|---|
| F0 any fault word on the newest PERIOD day | 2 (10-29, 10-31) | Both were the admission of 34 hold legs with no first bar yet. False alarms. |
| F1 the same with an admission grace (the parked design) | 0 | **It cannot see an ordinary STALE leg.** Planted through the engine's own `classify_leg_step`: a leg whose last bar is 2026-11-02 reads WAITING for five cycles and STALE from 11-08, and every one of those rows is filed under period 11-02, where `period_word` ranks the QUIET of the bar above the STALE. The parked `judge_faults` reads GREEN on 11-10 while `latest_exposure` reads STALE. So the period-keyed reader sees only legs that never had a bar, and those are the ones it graces. The live store holds no ordinary STALE yet (all 51 fault leg-nights were admissions), so the store cannot show this and the plant does. The grace also keys on the reason's text. |
| F2 fault word on two consecutive periods | 0 | Same keying break as F1, and it delays a real fault by a period. |
| F3 each strategy's LATEST word by cycle date (`exposure.as_of`), no grace | 2 (10-29: 34 legs, 10-30: 17 legs) | Sees the ordinary STALE of the plant. Fires on the admission, two nights running, so a two-night persistence rule would also have fired. All 51 fault leg-nights were within 5 days of the strategy's first row and on strategies with no exposed period on record yet. |

### 1.3 Readings for "the book is not being stepped" (coverage)

| Option | Nights AMBER | Where it breaks, measured |
|---|---|---|
| C0 the book's newest period is more than 5 days old (the parked design) | 0 | Blind to 10-15 to 10-18: one strategy kept stepping, so the newest period stayed fresh. |
| C1 any strategy last stepped before the book's newest cycle | 38 | The two voided MXNZAR legs read as unstepped for ever. |
| C2 the same, voided strategies left out | 4 (10-15 to 10-18, 12 of 13 named) | Right on the store, and it DUPLICATES `Q32.A1` (1.0 b), which is stricter: it compares each lane with its own series. Dropped under the pre-adoption checklist (an existing module it duplicates). |

### 1.4 What step 1 changes in the parked reading of the gap

- The gap is two things, not three. **(G1)** The engine's fault words are read by nothing that
  raises: `Q32.C1` checks only that the newest row CARRIES an exposure field, and read GREEN
  on 2026-10-29 with 34 legs STALE. **(G2)** Nothing judges the book's trading against a rate.
  Coverage is `Q32.A1`'s since 2026-10-19 and is not rebuilt.
- The parked fault reader is keyed wrongly (F1) and must be rebuilt on the latest word by
  cycle date (F3) with a grace that does not read text.
- The parked drought reader (D1) has three measured weaknesses, and D6 answers each of them
  with a weakness of its own (the unit, and the one-off store). Neither is chosen here: that
  is step 3's, after the sources.
- The parked I3 failure (80% of stops filed within 21 days) is reread in step 3. At a share
  of 0.02 no run-length rule at a 5% bound can file before ln(0.05)/ln(0.98) = 148 quiet
  leg-days, which is about 16 calendar days at this book's size before any estimation error.

## Step 2 — the sources, read in full text and quoted (2026-11-19)

Two research legs fetched these on 2026-11-19. A row is here only if its text was read; the
depth column says how. The eight rows of A12's table above were, by that note's own words,
"mostly from abstracts and secondary summaries; none was read in full". They are **NOT USED**
from here on, except where a row below re-reads the same source. Three of them could not be
reached in full text today either (Lucas 1985, Reynolds & Stoumbos 1999, Lee et al. 2013,
Jensen et al. 2006, Weiss & Testik 2011, the 2021 zero-inflated CUSUM paper): NOT USED.
Two corrections to A12's table, found by the leg: the Szarka & Woodall review is QREI 27(6),
2011, not 2012, and the "Bayes estimate when Phase I has zeros" advice is Zhang et al. 2013
as reported by Kim & Lee 2015, not Lee et al. 2013.

### 2.1 Detecting that a rare 0/1 rate has dropped or stopped

| Grade | Claim | Source, and where it was read | Scope | Quote (verbatim) | Depth |
|---|---|---|---|---|---|
| A | For a DECREASE, a rule that updates on every trial beats one that waits for the next event | Szarka 2011, *Surveillance of Negative Binomial and Bernoulli Processes*, PhD, Virginia Tech, ch. 4 (the author's text of Szarka & Woodall 2011, QREI 27(6):735-752) and ch. 5. vtechworks.lib.vt.edu | Known p0, independent trials, step shift. No run-length table for a decrease | §4.10: "For detecting decreases in the proportion, however, the Bernoulli CUSUM is preferable to a geometric CUSUM chart. The geometric CUSUM can only signal after a nonconforming item is observed unless curtailed sampling is used". §5.4: "a signal can be raised after a sufficiently long sequence of conforming items is found." | full text |
| A | "No event in k trials" is an established one-sided signal for a decrease, with the limit ln(alpha)/ln(1 - p0) | Same, §4.4.1, §4.4.2 | Known p0, independence | Eq. 4.3: "UCL = ln(α/2)/ln(1 − p0)". "large values of Y indicate a smaller value of p." "The problems with non–maximal and biased ARL results for the two–sided CCC chart are not present for the one–sided case" | full text |
| A | OTHER WAY: run rules are judged harder to design and less efficient than a CUSUM | Same, §4.10 | A reviewers' judgement over many papers, mostly for increases. Not measured for a stop to zero | "Generally, however, the runs rules approaches are harder to design and less efficient than CUSUM methods." | full text |
| A | OTHER WAY: with p0 estimated from few events, the chart's true false-alarm rate varies widely from one baseline to the next, and the spread is set by the NUMBER OF EVENTS | Jones & Steiner 2012, Int. J. Quality in Health Care 24(2):176-181. uwaterloo.ca author copy | Upper-sided binary CUSUM. Rates 3.5% to 12.2% (ours is inside). Baselines of 50 to 250 events (ours is 18) | "If we assume that Phase I data include 50 adverse events, a specified ARL0 of 1000 and a typical risk-adjustment model then the true ARL0 could be as low as 564 or as high as 1420". "as the number of events doubles, the variance of the true ARL0 halves." "it is the uncertainty in the overall adverse event rate that is the main component of estimation error." | full text |
| A | A longer baseline helps only if what is added is in control | Same, discussion | Advice, not a measurement | "care is needed to ensure that model parameters are updated using only in-control observations" | full text |
| A | OTHER WAY: a geometric chart with plug-in limits has more false alarms than nominal on average, and its realised rate depends on how many events the baseline happened to hold | Kim & Lee 2015, Communications for Statistical Applications and Methods 22(5):519-530. koreascience.kr | Two-sided geometric chart, p0 of 0.0001 to 0.005 (far rarer than ours) | "we can see that the AARL0 for given values of m is always smaller than the desired value." "The parameter estimation can be still unstable (especially when both the sample size and the in-control fraction nonconforming are very small) despite the adjustment." | full text |
| A | OTHER WAY: at very low rates neither counts nor gaps carry enough to set up a chart, and a gap chart is slowest for an improvement | Steiner & MacKay 2004, in *Frontiers in Statistical Quality Control 7*. uwaterloo.ca author copy | Parts-per-million processes, about a thousand times rarer than ours | "Looking for increases in quality is even worse because the average time between defectives increases." "with PPM processes there is not enough information in the occasional defective item either to set up a control chart or to use it effectively." | full text |
| A | OTHER WAY: a longer baseline is not always better; where the rate moves with season it lowered detection and bunched the false alarms | Szarka 2011, ch. 2-3 | Daily counts of 40 to 50, upper-sided, moving baselines of 7 to 28 days | "the use of longer baselines often gave worse outbreak detection performance." "The false alarm rate can be as large as 25 percent for both adaptive threshold approaches." | full text |
| A | OTHER WAY: serial dependence in the 0/1 stream shortens the in-control run of a Bernoulli CUSUM | Szarka 2011 §4.6.3, reporting Mousavi & Reynolds 2009 | SECOND-HAND: the primary paper was not read. Upper-sided | "the standard Bernoulli CUSUM methods become unreliable, even for smaller values of ρ" | second-hand, inside a full-text read |

Not used as findings, because only an extraction model's fragments were seen and not the
text: Gandy & Kvaløy (arXiv 1111.4180) on bootstrap-adjusted limits, and Johari, Pekelis &
Walsh (arXiv 1512.04922) on repeated looks.

**What no source gives (grade E, ours to measure).** No source read gives run lengths for a
LOWER-sided rule at a share near 0.05 with the share estimated from about 18 events. No
source at all addresses taking the in-control rate from a DIFFERENT record (a long replay)
and applying it to a live stream. Both go to the simulation.

**Derived, not sourced.** For a stop to exactly zero, the run rule `(1 - p)^k < bound` is the
one-sided limit of Eq. 4.3 with alpha equal to the bound. At a 5% bound it gives about one
chance signal per 20 gaps between trades. On this book (a trade about every 20 leg-days, 9.2
leg-days a period day) that is on the order of one chance AMBER every 40 to 45 days. The live
replay showed one in 45 nights. So the bound, not only the estimate, sets how often a healthy
book reads AMBER.

### 2.2 Reading a component's own fault states, the grace, and the cost of noise

| Grade | Claim | Source, and where it was read | Scope | Quote (verbatim) | Depth |
|---|---|---|---|---|---|
| A | A system's own fault messages existed before the loss, were not built as alerts, and were not read. The regulator says wiring them into monitoring could have prevented it | SEC, Release No. 34-70694, File No. 3-15570, *In the Matter of Knight Capital Americas LLC*, 16 Oct 2013, paragraphs 19 and 41. Read from the PDF saved by the fetch, text extracted locally | One broker-dealer, one incident, live orders | ¶19: "Knight did not design these types of messages to be system alerts, and Knight personnel generally did not review them when they were received." ¶41: "Having a procedure that integrated the BNET Reject messages into Knight's monitoring of its systems likewise could have prevented the events of August 1." | full text (paragraphs 19, 25, 41 to 44) |
| A | Rule text: real-time monitoring of algorithmic trading must raise alerts, and surveillance must be reviewed for false positives and false negatives | Commission Delegated Regulation (EU) 2017/589 (RTS 6), Art. 16(5) and 13(6). legislation.gov.uk copy | Live order flow of investment firms. Says nothing of absence, grace or persistence | "The systems for real-time monitoring shall have real-time alerts to assist staff in identifying unanticipated trading activities undertaken by means of an algorithm." "ability to minimise the generation of false positive and false negative surveillance alerts." | full text of the two articles |
| A | Measured: most alarms in an intensive care unit were false | Drew et al. 2014, PLoS ONE 9(10):e110274 | 77 beds, 461 patients, 31 days. A different field. It measures volume and accuracy, not missed responses | "88.8% of the 12,671 annotated arrhythmia alarms were false positives." | full text |
| B | An absence check cannot infer the expected set. Each expected item must be named, and an aggregate goes silent when its input stops | Brazil, "Absent Alerting for Jobs", Robust Perception blog (the firm sells Prometheus consulting) | Prometheus jobs. Pattern, no data | "Prometheus can't know which sets of labels are meant to exist, so you'd need one such alert for each of your jobs." "when there's no input, aggregators produce no output" | full text |
| B | A start-up grace is a first-class mechanism, and it ends on an OBSERVED first success, bounded by a limit | Kubernetes documentation, "Liveness, Readiness, and Startup Probes" (open-source project, nothing sold) | Container start-up | "Kubernetes does not execute liveness or readiness probes until the startup probe succeeds, allowing the application time to finish its initialization." | first 100k characters |
| B | A grace by the clock exists too, as a product default | Datadog documentation, "Configure Monitors" (Datadog sells monitoring software) | Metric monitors by group. The 60 seconds is a product default, not a measured optimum | "The delay is applied to every new group (which has not been seen in the last 24 hours) and defaults to `60` seconds." | full text |
| B | OTHER WAY: a persistence requirement can hide a fault that comes and goes | Beyer et al. (eds), *The Site Reliability Workbook*, ch. 5 (Google sells cloud services) | Error-rate objectives on continuous traffic. Worked arithmetic, not field data | "An SLI that fluctuates between missing SLO and passing SLO may never alert." "we do not recommend using durations as part of your SLO-based alerting criteria." | full text |
| B | OTHER WAY: pages that come too often are skimmed or ignored | Beyer et al. (eds), *Site Reliability Engineering*, ch. 6 (Google) | Human paging. No measured rate | "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts". "Every page should be actionable." | full text |
| B | OTHER WAY: per-item alerts are too noisy where the items are interchangeable | Same book, ch. 10 | Many identical replicas. It says nothing of items that are each distinct | "being alerted for single-machine failures is unacceptable because such data is too noisy to be actionable" | full text |
| C | OTHER WAY: alert on what the user sees, not on internal causes | Ewaschuk, "My Philosophy on Alerting" (a practitioner essay, nothing sold, no measurement) | Request-serving systems with a user-visible symptom | "Include cause-based information in symptom-based pages or on dashboards, but avoid alerting directly on causes." | full text |

**Where the sources disagree, and what that means here.**
- Causes or symptoms. The essay and the SRE book say page on symptoms. The SEC order records
  a case where the internal message was the earliest signal and nobody had made it a reading.
  A paper book has no user who sees a symptom: its only symptom is a missing trade, weeks
  later. So the fault word is the earliest signal, and the reading is a nightly AMBER receipt,
  not a page.
- Persistence. The workbook argues it hides intermittent faults. Step 1 found a two-night
  persistence rule would also have fired on the admission (two nights running). So
  persistence neither removes the false alarm nor keeps the true one. It is dropped.
- The grace. Two forms exist: ended by an observed first success with a bound (Kubernetes),
  or by the clock alone (Datadog). No source measures how often either hides a real fault.
  That is ours to plant.
- Per item or aggregate. The case against per-item readings assumes interchangeable replicas.
  Paper strategies are each distinct, so a faulted leg is named, one line in one receipt.
- The baseline. Jones & Steiner say the number of baseline EVENTS governs the error, which
  argues for the long replay (about 1,900 round trips) over the forward record (18 events).
  Szarka's seasonal result and Jones & Steiner's in-control caveat argue against trusting a
  long record blindly. No source tests a rate moved from one record to another.

## Step 3a — the options that refining added, each broken alone on the stores (2026-11-19)

Refining from the breaks of step 1 and the sources of step 2 added four options. Before any
of them is recommended, each was replayed alone on the same live stores, read-only, keyed by
cycle date (`research/wip/CL761-step3a-break4.py.txt` and `-break5.py.txt`). All figures are
derived from data.

| Option | What it is | Nights AMBER (of 44) | Where it breaks, measured |
|---|---|---|---|
| F4 | Each strategy's latest word by cycle date. A STALE strategy that has never had an exposed period, within the stale limit (5 days) of its first row, is ADMITTING and not raised. BLOCKED and STUCK are never graced. No persistence. The grace reads no text | 0. It graced 51 leg-nights (34 on 10-29, 17 on 10-30) | Planted through `classify_leg_step`: a leg admitted and never priced is graced for 6 nights and RAISED from the 7th; a leg priced once whose bars stop is RAISED on the first STALE night; a BLOCKED leg is raised on its first night. Limit: the grace hides a leg that is admitted broken for its first 6 nights. A leg not stepped at all keeps its old word, and that is `Q32.A1`'s to raise, not this reading's |
| D8 | D6 with a fallback: run length in leg-days against each strategy's replay rate (two trade-bars per closed round trip), and the book's own pooled Laplace share for a strategy with no replay rate. Judged from the first night | 0 (closest 0.055 on 10-28). With the store's rates used only from the night the store existed: 0. With NO replay rates, every leg on the fallback: 2 (10-27, 10-28) | With every trade removed from the record (a book that never trades) it files 12 days after the first word and stays AMBER 32 nights: it sees the dead book that D1 cannot. Today's 12 legs cross the bound after 6.3 weekdays of silence. If only the six slowest legs were exposed it would take 19.7 days. The unit (two bars per round trip) and the move from replay to forward are assumptions no source tests |
| D9 | D8 with every replay rate scaled down by the forward book's own calibration, c = min(1, (trades + 1) / (expected + 1)), so a book that trades less than its replay is judged against a lower rate | 0 | **Cannot see a dead book.** With every trade removed its smallest chance over 44 nights is 0.392: the longer the silence, the lower the rate it is judged against, and the chance tends to 1/e. The same self-dilution as D1, made fatal. Dropped |
| D10 | D8 plus a second leg: the chance of seeing this few trades in the WHOLE forward record under the replay rates (a Poisson lower tail on the cumulative count), which is the leg that would see a book trading at a fraction of its replay rate | Second leg alone: 0 (smallest 0.563; tonight 18 trades against 14.2 expected, chance 0.870) | On the dead book it files the same night as D8 (2026-10-19). It is looked at every night at a fixed 5%, and step 2 names repeated looks as a source of false alarms. The store has no healthy stretch long enough to measure that. It goes to the simulation |

## Step 3 — the refined set, and the recommendation before any simulation (2026-11-19)

### 3.1 What is no longer on the table, and why

- D0, D2, D5: refuted on the stores (step 1.1).
- D3: slower than a run rule for a stop to zero on this record, and its R is a new number.
  Step 2's best argument for a CUSUM is that it updates every trial, and a run rule in
  leg-days does that too.
- D4: three of twelve strategies can never file and nine need 30 quiet days or more.
- D9: cannot see a dead book (step 3a).
- F0, F1, F2: the period-keyed reader hides an ordinary STALE (step 1.2), and persistence
  neither removes the admission alarm nor keeps an intermittent fault (steps 1.2, 2.2).
- C0, C1, C2: coverage is `Q32.A1`'s (step 1.0 b).

### 3.2 The recommendation, stated now

**Faults: F4.** One question, `HC.paper_book.faults`. It reads each strategy's latest word by
cycle date and names every strategy in STALE, BLOCKED or STUCK with the engine's reason. The
grace ends on the first observed bar and is bounded by the vocabulary's own stale limit.
Reasons, from steps 1 and 2: the fault word is the earliest signal a paper book has and
nothing reads it (the Knight order's paragraph 41 is the same failure); the latest word by
cycle date is the only keying that sees an ordinary STALE; a grace that ends on an observed
first success is the documented form and needs no text match; persistence is dropped.
No new number: the limit is `forward_exposure.STALE_AFTER_DAYS["default"]`, reused.

**Drought: D8, with D10's second leg decided by the simulation.** One question,
`HC.paper_book.drought`. Reasons: step 2's one measured source on a short baseline says the
number of baseline EVENTS governs the error, and the replay holds about 1,900 round trips
against the forward record's 18; D8 has no self-dilution; it is judged from the first night;
it is the only surviving option that sees a book that never trades; on the stores it filed on
no healthy night where D1 filed on one. What it costs: it stands on the replay rate moving to
the forward book, and on two trade-bars per round trip. The forward record does not reject
either (14.2 expected, 18 seen), and no source tests either, so the simulation must.

D1 stays in the simulation as the comparator, because it is the parked design and the only
option that needs no second store.

**The parked I3, reread.** "95% of stops filed within 21 days" was set before the floor was
worked out. A rule with a 5% bound cannot file on a stop before ln(0.05)/ln(1 - p) quiet
leg-days whatever its design: 29 at a share of 0.10, 58 at 0.05, 148 at 0.02. At this book's
size the last is about 16 calendar days before any estimation error. So the criterion is
restated against the floor in the pre-registration, and the 21-day figure is still reported
for every share so the restatement can be checked against it. This is said here, before the
pre-registration, so that it cannot follow a result.

### 3.3 What the simulation has to decide (the pre-registration fixes the numbers)

1. D8 against D1 on healthy books whose replay rate DOES transfer: false onsets per 100
   nights, independent and clustered.
2. D8 where the replay rate does NOT transfer (the forward book trades at half, at three
   quarters, at one and a half times its replay rate). This is the attack on D8's own
   assumption, and D8 is expected to file too often at one half. What matters is whether the
   receipt then says so, and whether D10's second leg turns repeated drought onsets into one
   standing finding.
3. D10's second leg on healthy books: does a nightly look at a 5% cumulative tail stay
   inside the alarm budget. If it does not, it is not built as a raising leg.
4. A full stop, a book that never trades from admission, a book ten days old, a strategy
   with no replay rate, and half the strategies stopping (reported, not gated: no option here
   claims to see it quickly).
5. F4: every fault word named, the admission never raised inside the grace, a leg admitted
   broken raised when the grace ends, an ordinary STALE raised on its first night, through
   the engine's own classifier and the real row shape.

What would overturn the recommendation: D8 loses to D1 on false onsets where the rate
transfers, or misses stops D1 files, by the margins the pre-registration states. Then D1 is
built with its three weaknesses written into the receipt, and that is said.

**Agreement:** the three legs agree that the row's literal per-day reading is wrong, that the
fault words must be read by cycle date, and that a run length in leg-days is the right unit.
They DISAGREE on the baseline: the measurement prefers the replay rate (no false night, sees
the dead book), the sources prefer more baseline events but warn about a long record whose
rate has moved, and no source covers a rate carried between records. The simulation leg is
`scripts/mc_cl761_paper_book.py`, pre-registered in the next commit and scored after it.

## Step 4a — PRE-REGISTRATION of the simulation (committed before any code it scores exists)

Written 2026-11-19 by A5. At this commit there is no `adaptive_apex/health/paper_book.py`
and no `scripts/mc_cl761_paper_book.py` in the tree; the parked texts under `research/wip/`
are not importable and are not what will be scored. The order from here is fixed: this
commit; then the judges alone; then the gate script alone, its blob named; then the scored
runs; then the results in their own commit, citing this commit's hash. Nothing below may be
changed after the first scored run. A criterion that turns out badly chosen is reported as
such and decided by the rules of 4a.5, not edited.

### 4a.1 The arms

- **D1**: run length in leg-days against the book's own pooled Laplace share (the parked rule).
- **D8**: run length in leg-days against each leg's replay rate, own share as the fallback.
- **D10**: D8, plus AMBER when the chance of this few trades in the whole record under the
  replay rates (Poisson lower tail on the cumulative count) is under the bound.
- **F4**: the fault reader of step 3.2.

All use the estate's existing 5% bound (`loop_stages.QUIET_BOUND`).

### 4a.2 The book the worlds are built from (derived from data, stores named)

Twelve timing legs, each with the replay rate of a live leg, two trade-bars per closed round
trip, from `data/tester/strategy_metrics.json` (measured 2026-10-17) as read on 2026-11-19:
0.0041, 0.0237, 0.0238, 0.0241, 0.0345, 0.0396, 0.0400, 0.0406, 0.0406, 0.0428, 0.0747,
0.0752. All twelve are exposed on a weekday. Two (0.0396 and 0.0428, the fx legs) are exposed
at a weekend, as on the live book (step 1.1: 11.1 legs a weekday, 2.0 a weekend day). Each
exposed leg-day trades independently with its TRUE rate, which is its replay rate times the
world's factor k. A world is 120 nights (chosen a priori: about three times the live record,
long enough for chance alarms to appear). Every arm is judged on every night from the first,
seeing only that night's past.

### 4a.3 The worlds

| World | What is true in it |
|---|---|
| W1 | Healthy. k = 1. Independent |
| W2 | Healthy. k = 1 on average, clustered: a two-state Markov factor, 2.5 and 0.2 scaled to mean 1, switching with chance 0.1 a night (the parked gate's shape) |
| W3a, W3b, W3c | Healthy, but the replay rate does not transfer: k = 0.5, 0.75, 1.5 |
| W4 | k = 1, then every leg's rate goes to zero from night 40 |
| W4-low | As W4 with every replay rate AND true rate halved (a pooled share near 0.02) |
| W5 | The book never trades, from its first night |
| W7 | As W1 and as W4, with four of the twelve legs carrying no replay rate (the fallback) |
| W8 | k = 1, then six of the twelve legs stop at night 40. Reported only |
| WF | Fault books: 47 strategies with words drawn through `forward_exposure.classify_leg_step` and written in the real period-row shape, with (i) a healthy book, (ii) one strategy put into each of STALE, BLOCKED and STUCK after it had bars, (iii) a batch admitted with no first bar, read on each of its first six nights, (iv) one of that batch still without a bar on its seventh night |

### 4a.4 The measures and the criteria (every threshold chosen a priori, basis stated)

An ONSET is an AMBER night that follows a night that was not AMBER.

- **C1** W1: onsets per 100 nights at most **3**. Basis: the parked gate's a priori bound,
  kept unchanged (under one a month for one reading, inside H31's budget of three a week for
  the estate). Step 2's derivation expects about 2.3 from a 5% run rule on this book.
- **C2** W2: at most **6**. Basis: the parked gate's a priori bound, twice C1.
- **C3** W3c (k = 1.5): at most **3**. W3a and W3b are REPORTED, with no bound on D8,
  because step 3.3 already expects D8 to file too often when the forward book trades at half
  its replay rate.
- **C4** W4: at least **95%** of worlds filed within **21** days of the stop. W4-low: at
  least 95% filed within the floor plus 3 nights, where the floor is the first night on which
  the product of (1 - true rate) over the leg-days since the stop is under 5%. The 21-day
  share is reported for W4-low too. Basis: 21 days and 95% are the parked gate's; the floor
  restatement is step 3.2's, made before this.
- **C5** W5: at least 95% of worlds filed within 21 days of the first night.
- **C6** W7: C1's bound on the healthy half; the stop half is reported.
- **CF** WF: (i) raised in 0% of worlds; (ii) the strategy named in 100%, on the first night
  its word is a fault; (iii) raised in 0% of worlds on every one of the six nights;
  (iv) raised in 100%.

Each arm is scored on 400 worlds per world type, on the two fixed seeds **20261119** and
**20261120**, and a criterion holds only if it holds on both. A fresh seed (`--seed`) is run
once and reported; it decides nothing.

### 4a.5 The decision rules, fixed now

1. **D8 is built as the drought reading** if D8 meets C1, C2, C3, C4, C5 and C6 on both seeds.
2. If D8 fails any of them and D1 meets C1, C2 and C4 (D1 cannot meet C5 by construction, and
   that is reported), **D1 is built** with its three weaknesses written into the receipt.
3. If neither qualifies, the drought question is built to MEASURE only (it reports the chance
   and never reads AMBER), and that is the finding.
4. **D10's cumulative leg raises** only if D10 meets C1 and C2 on both seeds AND has fewer
   onsets per 100 nights than D8 in W3a on both seeds. Otherwise the cumulative figure is a
   line in the receipt's detail and raises nothing.
5. **F4 is built** if CF holds on both seeds. If any part fails, the failing part is reported
   and the fault question is not wired until it is understood.
6. A recommendation that would have to change after these runs is changed by these rules
   only, and the note says which rule fired.

### 4a.6 The plants the gate owes (R-24, two-way)

Each plant swaps one thing in the production judges and must turn the named criterion RED on
the same worlds and seed where the twin (no flag) is GREEN:
- `--plant-period-keyed`: faults read from the period word. CF (ii) goes RED.
- `--plant-no-grace`: the admission grace switched off. CF (iii) goes RED.
- `--plant-day-unit`: the drought run counted in days, each day charged as one leg-day.
  C4 or C5 goes RED.
- `--plant-double-rate`: every replay rate doubled. C1 goes RED.

A plant that does not turn its criterion RED is a defect of the gate and is fixed before the
scored run, and the note says so. The scored figures are the twin's.

## Step 4c — the scored runs, and which rules fired (2026-11-19)

Pre-registration: commit a033a8e7 (step 4a). Judges: commit 09ecc3a5, blob
`404391e166454be3227b4534e2eecac97f59f130`. Gate: commit 059b7a5d, blob
`88461103d014ff5e1e9df364e981a5591b0ee88b`. Both were committed before the first fixed-seed
run, and neither was changed after it. Before scoring, as 4a.6 requires, the four plants
were run on a throwaway seed (7, 60 worlds): each turned its named criterion RED and the
twin read GREEN. The record of the scored run is `artifacts/mc_cl761_paper_book.json`.
400 worlds per world type; an onset is an AMBER night after a night that was not.

| Measure | Bound | D1 (20261119 / 20261120) | D8 | D10 |
|---|---|---|---|---|
| W1 healthy, onsets per 100 nights | at most 3 (C1) | 0.89 / 0.95 | 1.30 / 1.35 | 1.49 / 1.50 |
| W2 clustered | at most 6 (C2) | 2.02 / 2.12 | 2.73 / 2.63 | 2.67 / 2.63 |
| W3a forward at half the replay rate | reported | 0.52 / 0.48 | 3.52 / 3.49 | 2.25 / 2.30 |
| W3b at three quarters | reported | 0.73 / 0.78 | 2.28 / 2.37 | 2.90 / 2.79 |
| W3c at one and a half | at most 3 (C3) | 1.23 / 1.15 | 0.35 / 0.39 | 0.35 / 0.40 |
| W4 stop, filed within 21 days | at least 95% (C4) | 99.2 / 99.8 | 100 / 100 | 100 / 100 |
| W4-low stop, filed within the floor (17 nights) plus 3 | at least 95% (C4) | 60.5 / 65.0 | 100 / 100 | 100 / 100 |
| W4-low, filed within 21 days | reported | 60.5 / 65.0 | 100 / 100 | 100 / 100 |
| W5 never trades, filed within 21 days | at least 95% (C5) | 0 / 0 | 100 / 100 | 100 / 100 |
| W7 four legs with no rate, healthy onsets | at most 3 (C6) | 0.96 / 0.89 | 1.33 / 1.33 | 1.55 / 1.55 |
| W7 the same, stop filed within 21 days | reported | 99.2 / 98.2 | 100 / 100 | 100 / 100 |
| W8 six of twelve legs stop, filed within 21 / 42 days | reported | 46 and 67 / 50 and 69 | 65 and 91 / 68 and 89 | 67 and 92 / 69 and 90 |

F4 on both seeds: a healthy book raised in 0% of worlds; a fault named on its first fault
night in 100% and never before it; an admission raised on none of its first six nights; a
leg still without a bar on its seventh night raised in 100%. CF holds.

The fresh seed (90411, decides nothing) read the same: D8 1.29 / 2.65 / 0.32 on C1, C2, C3,
100% on every stop world, CF whole.

**The rules that fired (4a.5).**
- Rule 1: D8 meets C1 to C6 on both seeds. **D8 is built.** D1 fails C4 on the low-rate book
  (60 to 65% against 95%) and C5 by construction.
- Rule 4: D10 meets C1 and C2 on both seeds and has fewer onsets than D8 where the forward
  book trades at half its replay rate (2.25 and 2.30 against 3.52 and 3.49). **The cumulative
  leg raises.**
- Rule 5: CF holds. **F4 is built.**
- The recommendation of step 3.2 stands. No rule changed it.

**What the runs say that the criteria do not.**
- D8 files about 1.3 times a 100 healthy nights, about one chance AMBER every eleven weeks.
  D1 files less often (0.9), and pays for it: it misses a third of the stops on a low-rate
  book and every dead book.
- Where the replay rate does not transfer, D8 files more often, as step 3.3 expected: 3.5 a
  100 nights at one half, above the healthy bound. The cumulative leg cuts that to 2.3. At
  three quarters the cumulative leg costs a little (2.9 against 2.3): there it adds onsets
  of its own. Both figures stay inside C2's bound and neither was gated.
- D8's 100% on W4 and W5 is partly by construction: when the rate transfers the judge is
  using the true rates. The information is in W3, W7 and W4-low.
- Half the book stopping (W8) is filed within three weeks in about two worlds in three and
  within six weeks in nine in ten. That is the stated limit of a book-level reading.
- The simulation covers every scenario the sources raised except one: Szarka's seasonal
  result (a rate that drifts slowly). The clustered world switches every ten nights and does
  not stand in for a slow drift. A slow drift is what the cumulative leg and a refreshed
  replay store are for, and it is a stated limit, not a tested one.
