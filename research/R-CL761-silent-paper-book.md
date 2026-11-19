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
