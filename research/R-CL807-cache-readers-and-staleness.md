# R-CL807 — readers outside the cache door, the dormant canonical store, and the staleness bound per interval

*Session A8, worktree wt-A8, 2026-11-29. Cluster F103-CACHE-PAIR-JOINT-READ, row CL-807, dispatched 2026-11-20
from batch B-9 (Hussain, 2026-11-20: "2. update it because we've got 25 clusters opened up now"), RESEARCH ONLY
to station 3 (ruling-blocked). The row carries register row L06 `CR-CACHE-PAIR-WRITE` (Status OPEN). Part (c)
is the ruling: L06.c, raised in ledger addendum 672 (line ~81421) and never answered since (grep of the
ledger for "L06 (c)", "L06.c" and "per-interval staleness", 2026-11-29: lines 81421, 81433, 81587 and
105001 raise or list it; none rules it). Parts (a) and (b) are engineering. The live tree read is
`Adaptive_Apex_OneClick_Prod` at 9270eb7c. This worktree was read at 2da51155 and synced to 8de791c0
before landing. `git log 2da51155..8de791c0` touches none of `config/data_gate_checks.yaml`,
`research/data_defects.py`, `data_vendors/freshness.py` or `prospecting/sentinel.py`. Each script under
`research/data/R-CL807/` is read-only and writes only its printed output beside itself.*

**Four-step: step 1 of 4**

The simulation leg is declared in Step 4's pre-registration once Steps 1 to 3 have landed. Nothing is
simulated before it.

## 1. Route (R4), in order

**The claim, with its file and quote** (`05-build/open-items.md` row CL-807): *"Readers outside the cache door
still read a CSV and its sidecar with no pair lock and no digest check, the canonical store's tmp-and-replace
is neither declared safe nor fixed, and the per-interval staleness bound is unruled."*

1. **Our own cached data.** Measured below (section 3): the live data gate record and the progress store.
2. **The failing thing's own docstring.** `adaptive_apex/data_vendors/freshness.py` argues against the day-count
   bound in its own words: *"three days is a long gap for 15-minute crypto and no gap at all for a daily equity
   series over a bank-holiday weekend"*, and *"So staleness is measured in MISSING BARS against the venue's own
   calendar."* `adaptive_apex/prospecting/sentinel.py:102-111` gives the 30's basis: *"the last-bar age
   distribution is bimodal — 260 series <=10d, 83 >365d, TEN in the whole 11-365d band — so any value in the gap
   is robust"*, measured on DAILY series on 2026-09-09.
3. **The provenance and its scope.** The 30 is grade D on daily series only. Clause (c): its "robust" holds
   for the population it was measured on and says nothing about intraday. Since 2026-10-12 the loop judges
   15m, 1h, 4h and 8h cells through the same line (`config/data_gate_checks.yaml` `stale_age_days`,
   `intervals: [all]`, `state: GATING`).
4. **Who consumes the value.** `scripts/loop_background.py:5199-5229` passes the age to
   `creation_gate.gate_instrument` and, on a gate error, refuses inline at the same 30.
   `adaptive_apex/research/data_gate.py:517-529` records two findings: `stale_age_days` (GATING) and
   `stale_missing_bars` (SHADOW). `tools/data_acts.py:145-167` reads the 30 as a cure line.
5. **The store that records what happened.** `data/loop_state/bg_data_gate.json` (4,535 records, run_on 2026-11-29)
   and `data/loop_state/bg_progress.jsonl`.
6. **The ledger.** Addendum 226 set the 30; addendum 591 (L06) found that it bounds the torn-read window by
   accident; addendum 672 raised L06.c; F03's sub-ruling 1 (addendum 665) governs how a SHADOW check may gate.
7. **External research.** Step 2.

The routing answers at step 3 for part (c) (a scope defect, not a broken value) and at step 5 for parts (a)
and (b) (measured below). The defect claim SURVIVES on all three parts.

## 2. Check what exists (S3, S4)

- `tools/capability_inventory.py --check staleness` lists 32 modules and `--check freshness` 16. **Two
  staleness checks already exist and measure different things:**
  - `stale_age_days`: last bar to the judging day, in calendar days, blind to interval. It is GATING.
  - `stale_missing_bars` (`research/data_defects.py:194-211` over `freshness.assess`): missing newest bars
    against the venue calendar, with one session's tolerance. It is SHADOW, and **it is measured AT FETCH**:
    `freshness.assess(dict(sidecar))` takes no `as_of`, and its own text reads *"newest bar(s) missing at fetch"*.
    A cache that is not refetched keeps reading 0.
- `--check "cache reader"`: there is no census of cache readers outside the door. `landed_imports.census`
  (CL-936) is the pattern for a standing census.
- `adaptive_apex/data_vendors/storage.py` `store_bars` and `store_actions`: their only importer is
  `tests/test_data_vendor_storage.py`. A grep of `adaptive_apex/`, `scripts/` and `tools/` on 2026-11-29 found
  no other caller of `store_bars(`, `_atomic_write_rows(` or `store_actions(`, nor any importer of the module.

## 3. Measured on our stores (live tree 9270eb7c, 2026-11-29)

**M1** (`research/data/R-CL807/m1_gate_ages.py`, output `m1_out.txt`). The two staleness readings on every gate
record, per interval:

| interval | n | age p50 / p90 (days) | aged >7d | aged >30d | age breaches (GATING) | missing-bars breaches (SHADOW) |
|---|---|---|---|---|---|---|
| 15m | 883 | 2 / 2 | 50 | 48 | 48 | 54 |
| 1h | 883 | 2 / 2 | 49 | 48 | 48 | 50 |
| 4h | 883 | 2 / 4 | 49 | 48 | 48 | 50 |
| 8h | 884 | 2 / 4 | 51 | 48 | 48 | 50 |
| 1d | 1,002 | 2 / 3 | 91 | 88 | 88 | 92 |

The bimodality the sentinel's basis relied on still holds at every interval. Only 10 series-intervals sit
between 8 and 30 days (`m2_out.txt`).

**M2** (`m2_band_and_disagree.py`). The two checks disagree on **16 series-intervals, all in one
direction**: the missing-bars check flags them and the 30-day check passes them. No record is flagged by age
and passed by missing bars, on this snapshot. The 16:

- **KVUE.US on all five intervals**: last bar 2026-10-30, judged 11 to 20 days later with 14 to 672 bars missing.
  It is a dead series judged as live.
- **VELODROME-USD.CC (binance) on four intervals**: 7 to 8 days old with 168 to 672 bars missing. The vendor
  answered 404 on 2026-11-26.
- **SHZHY.US 15m** (17 days, 960 bars missing), **MULTI-USD.CC 1d** (16 days), **LAYER-USD.CC 1d** (11 days),
  **JUNO-USD.CC 1d** (5 days, 5 bars missing).
- **AHCHY.US, ANPDY.US and NCLTY.US 15m**: 5 days, 192 bars missing, while the same symbols' 1h files read
  at tolerance. These are thin OTC ADRs over the US Thanksgiving week. They are possibly
  **false alarms** (thin trading, not a dead feed), adjudicated in Step 1 and not assumed either way.

**M4** (`m4_flagged_outcomes.py`, output `m4_out.txt`). What the loop did with each flagged symbol. **No pass
stands on any of them.** Every judged row on them reads `judged: FAILED`, 17 in all. The rest die at the
bar floor, the toll gate, "no data", or "infeasible window ex ante". **None of the 17 was judged on data after
its series' last bar.** Each judged row's `data_as_of` (where it carries one) or cell date precedes that
series' stall. The newest are SHZHY.US 4h (`data_as_of` 2026-11-10, against a 15m stall on 2026-11-12),
ANPDY.US (2026-11-16, stall 2026-11-24) and NCLTY.US 8h (2026-11-20, stall 2026-11-24). **On this record, the
harm is budget spent at the gate and the toll gate on dead series. No trial was judged on a stale window and
no false pass exists.**

**M3** (`m3_reader_census.py`, output `m3_out.txt`). A static substring census. 107 files under `adaptive_apex/`,
`scripts/` and `tools/` name a cache directory; 66 read files without calling a door entry. **It over-reads:**
several name other caches (the Kraken reference, the catalogues). **It under-reads:** `prospecting/emission.py`
builds its path from an argument and is missed. The row's two named sites are read by hand:
`prospecting/emission.py:207-208` (`cache_only_series_provider`) and `:355-356` read ONE file, the CSV, through
`read_shared_text`. Neither reads the sidecar, so neither can read-skew a pair. Their remaining exposure is
CL-351 §8's: a reader outside the door reads the old pair while a publish is deferred. That is one vintage
behind, never torn.

## 4. Differential (at least two candidate gaps, and what separates them)

**Part (c):**
- **G-c1, a scope defect.** The 30 calendar days is a daily-series line applied to every interval. M2
  separates this from G-c2: on today's record, every series-interval the day line misses is caught by a
  calendar-aware bar count.
- **G-c2, a measurement-time defect.** The interval-aware check exists but reads the series AT FETCH, so it
  cannot see a cache that is never refetched. The day line is the only check that sees cache age at judgement.
  M1 cannot separate G-c2 from a non-issue today: every fetch on record is recent. The structural reading
  (`data_defects.py:203`, no `as_of`) shows G-c2 is real by construction.
- **G-c3, misread harm.** The bound might matter only for the torn-read window (addendum 591). F52's rename and
  CL-351's whole files have since removed that window (ledger line ~88146), so that reading of the harm is
  STALE. The live harm is M4's: gate work on dead series, with no stale trial and no false pass on this record.

**Part (a):**
- **G-a1:** pair readers outside the door read skewed pairs.
- **G-a2:** single-file readers outside the door read one vintage behind.
- The hand reading of the two named sites rules out G-a1 there. Whether another pair reader exists outside
  the door is OPEN, because M3 cannot decide it statically. Part (a)'s build owes a call-site census in code,
  not a substring scan.

**Part (b):**
- **G-b1:** `storage.py`'s `os.replace` fails under concurrent readers (R-CL61 §4 measured 1,302 of 1,315 on
  this machine).
- **G-b2:** the module is dormant, so nothing is exposed today.
- The importer census (section 2) separates them: G-b2 holds. The gap is that its dormancy is undeclared and
  unguarded, so a first caller would inherit a writer measured to fail here.

## 5. Gap (R3)

- **(c) What is missing:** a staleness reading that is BOTH interval-aware and taken at the JUDGING day. **What
  the system does in its absence:** it judges a series by a 30-calendar-day line measured on daily series, and
  an interval-aware count sits in shadow reading the fetch day. KVUE.US passed the staleness line on five
  intervals 11 to 20 days after its last bar. The bar floor refused it next, so it was never judged (M4).
- **(a) What is missing:** a census in code that names every reader of a cache pair outside the door and
  refuses a new one. Without it, the row's "ten scripts" cannot be checked, and M3 shows a substring scan both
  over- and under-reads.
- **(b) What is missing:** a declaration that `storage.py` is dormant, and a guard that fails when it gains a
  caller. Without them, a first caller inherits `tmp + os.replace`, which R-CL61 §4 measured failing here
  under readers.

## 6. Classification (the delegation interval)

- **(c) STOP, park for the sitting:** it is a NEW NUMBER (or a new rule) in a decision path, the creation
  gate's refusal. It is also a promotion of a SHADOW check to GATING, which sub-ruling 1 governs with its
  three pieces of evidence. This is the ruling. It goes to Hussain only after the four steps below.
- **(a) and (b): inside the interval.** They add a census and a guard, and move no figure, verdict, order,
  universe entry or append-only record. They are buildable without a ruling once the hand is released for
  build.

## 7. Pre-mortem (assume the fix failed in a month: why?)

- The interval-aware check refused a healthy thin series every holiday week. AHCHY, ANPDY and NCLTY are the
  live candidates. The answer is Step 1's adjudication, and sub-ruling 1's zero-clean-false-alarm condition is
  the bar.
- The check was moved to the judging day and then read a weekend as missing bars. The venue calendar handles
  weekends, but a half-day (2026-11-27) or an exchange outage could read as missing sessions.
- The 30-day line was retired, and a cache that is never refetched (`cache_only_series_provider`) went
  unchecked, because the missing-bars check still read the fetch day.
- The part (a) census, built as a substring scan, read 66 sites and was ignored, the alarm-fatigue failure
  `freshness.py`'s own docstring prices.

## 8. Step 1 — each option for part (c), broken ALONE on our stores

Every break below uses M1, M2 and M4 on the live record of 2026-11-29. Each option is judged on what it would
REFUSE and what it would PASS, set against the 16 series-intervals the checks disagree on (M2) and the healthy
book.

**O1. Keep 30 calendar days for every interval (the status quo).**
- *Breaks:* it passes all 16 of M2's series-intervals, among them a dead KVUE.US on five intervals (up to 672
  15m bars missing) and VELODROME after the vendor's 404.
- *What it costs:* no false pass and no trial judged on a stale window (M4). The cost is gate and toll-gate
  work on dead series each run. **The materiality is low today**, and stated as such.
- *What it does well:* it is the only reading of cache age at the judging day, so it alone covers a
  never-refetched cache (G-c2).
- **Broken on coverage, not on any false pass.**

**O2. A calendar-day line per interval (e.g. 30 days for 1d, fewer for intraday).**
- *Breaks:* on today's record, 592 healthy series-intervals read 4 days old and 43 read 3 days. That is the US
  Thanksgiving Thursday plus a weekend, with every one of them at 0 missing bars against the venue calendar.
  Any intraday line under 5 days refuses the whole US intraday book on a holiday week. Any line at 5 days or
  more passes KVUE's 11-day 15m reading.
- *Root cause:* a day count cannot tell a closed venue from a dead feed. That is the defect `freshness.py`'s
  docstring names.
- **Broken on the calendar: it refuses the healthy book or passes the dead series, depending on the line.**

**O3. A bar-count line per interval, at the judging day, against the venue calendar (`freshness.assess` with
`as_of` = run_on and one session of tolerance).**
- *Break attempted:* on this record every fetch is within days of run_on, so it reads as the at-fetch check
  does. It flags the same 16 and refuses no pass (M4).
- *Breaks on adjudication:* AHCHY, ANPDY and NCLTY 15m read 192 missing while their 1h files read at
  tolerance. If those are thin trading and not a dead feed, O3 has 3 clean false alarms out of 883 at 15m, and
  sub-ruling 1 forbids gating with any.
- *Open:* a weekend at the judging day is handled by the calendar, but the half-day of 2026-11-27 and venue
  outages are untested.
- **Not broken on coverage. Breakable on false alarms at 15m for thin OTC names, which needs Step 1's
  adjudication carried into Step 4.**

**O4. Promote the existing `stale_missing_bars` (at FETCH) to GATING, unchanged, and retire the day line.**
- *Breaks:* G-c2 by construction. It reads the fetch day, so a cache that is not refetched reads 0 forever.
  Retiring the day line removes the only judging-day reading. On today's record no series shows this (M2's
  disagreements run one way only), but `cache_only_series_provider` never refetches by design.
- *Also:* the same three possible false alarms as O3.
- **Broken on a never-refetched cache.**

**O5. Two checks: O3's bar count at the judging day, GATING per interval, with the 30-day line KEPT as the
interval-blind dead-ticker backstop.**
- *Break attempted:* the backstop refuses nothing O3 does not, on today's record (every age breach is also a
  missing-bars breach, M2). It costs no healthy series and covers the cache O3 might mis-read if its fetch-day
  provenance were wrong.
- *Breaks:* inherits O3's false-alarm question at 15m, and adds a second line to keep.
- **Survives Step 1, conditional on the false-alarm adjudication.**

**What Step 1 leaves.**
- O1 is broken on coverage, O2 on the calendar and O4 on the never-refetched cache.
- O3 and O5 survive only if the thin-OTC readings at 15m are a dead or lagging vendor rather than no trades.
- That is a measurable question for the pre-registration. It is not to be argued here: the vendor's 15m bar
  for a minute with no trades is either absent or carried forward, and the cached 15m files say which.
- No recommendation is made in this step.
