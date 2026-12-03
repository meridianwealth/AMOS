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

**Simulation leg:** scripts/mc_cl807_staleness_sessions.py (pre-registered at cb700c59, committed alone at ff0b42ea); second run scripts/mc_cl807_staleness_sessions_v2.py (87314e39, 23ae1a74); third run scripts/mc_cl807_staleness_sessions_v3.py (a561ec08, 6539a1c9), GREEN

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

## 9. Step 2 — graded sources, quoted from the full text

Fetched 2026-11-29 by a research-leg agent under this session's brief. Its limits are stated first, because
they bound how much this step can carry:
- No scholarly PDF could be read in full. The fetcher returned compressed streams, poppler is not installed,
  and the ACM Digital Library returned 403.
- So Ballou, Wang, Pazer & Tayi 1998 and Pipino, Lee & Wang 2002 are NOT cited. Their formula reached us only
  through a search summary.
- Every abstract-only source below is marked NOT USED.

Grades are on addendum 411's scale. A preprint fits no grade on it, so each one is named as a preprint, its
interest stated, and given **E** (worth pre-registering) rather than A.

| Grade | Interest | Source | Quote (verbatim, full text unless marked) | Bears on | Scope limit |
|---|---|---|---|---|---|
| A | (normative standard, read through OnixS's rendering; OnixS sells FIX engines) | FIX Protocol 4.4, Heartbeat <0> | *"When either end of a FIX connection has not sent any data for HeartBtInt <108> seconds, it will transmit a Heartbeat <0>"* | The standard proves liveness with a SEPARATE probe, never by inferring it from absent data. A quiet market and a dead link are told apart by a signal, not a count | Live sessions only. A cached REST file has no heartbeat |
| B | (Massive, formerly Polygon.io, documenting its own product; sells market data) | Massive Knowledge Base, "How does Massive create aggregate bars?" | *"Condition 2 adds to volume and touches no price, so a minute holding only average-price trades produces no bar at all."* | At a real vendor, a minute without an eligible trade yields NO bar. So a missing bar can be no trading, not a fault, and a raw count cannot tell them apart | Massive's own rules. Whether EODHD (our vendor) builds intraday bars this way is unchecked |
| B | (same vendor) | Bell, "Understanding Aggregate Bar Delays", Massive blog, 2020-06-29 | *"FINRA, for example, has up to 15 minutes to report a trade that happened on any of the dark pools."* | Late reporting is minutes, revised by end of day. A gap of several SESSIONS is outside any reporting lag, so it is either no trades or a dead or lagging feed | 2020; FINRA and dark pools; OTC Link ADR timing unconfirmed |
| A | (an exchange documenting its own calendar) | NYSE, "Holidays and Trading Hours" | *"Each market will close early at 1:00 p.m. (1:15 p.m. for eligible options) on Friday, November 27, 2026"* | An expected-bar count for that week must model a closed Thursday and an early close. That changes the 15m expectation more than the 1h. **This is a calendar input the count depends on, and the step-1 window is exactly this week** | NYSE only. The OTC Markets calendar for the three ADRs was not fetched |
| E | (arXiv preprint, not peer-reviewed, sells nothing) | Kong, Wu & Ye, "Staleness Factors and Volatility Estimation at High Frequencies", arXiv:2410.07607v2 (2025) | *"Our empirical analysis reveals that staleness factor series exhibit clear time variation and non-stationary patterns."* | Zero-return staleness in thin names comes from low volume and varies over time. A few quiet sessions in a thin name are expected, not a defect, and any tolerance would differ by instrument | Zero returns, not missing bars or outages; liquid panels; no OTC ADRs |
| B | (Google sells cloud and SRE services; O'Reilly) — **ARGUES THE OTHER WAY** | Google, *The Site Reliability Workbook*, "Data Processing Pipelines" | *"For example, the Shave the Yak mobile game could choose to target an SLO requiring 99% of all user actions that impact the user score to be reflected in the scoreboard within 30 minutes."* | A leading practitioner text states freshness purely as AGE IN TIME against one bound, with no calendar and no expected count. **This supports O1's form** | Continuous-inflow pipelines. Silent on sources that are legitimately quiet (holidays, thin names), which is exactly where O1 and O3 disagree |
| E | (arXiv preprint; the authors present their own metric library) — **ARGUES THE OTHER WAY** | Becker, Oppelt et al., "Metric Hub", arXiv:2601.22702 (2026) | *"Currency by Heinrich (value range: [0,1]) appears relatively low with 0.36; note the dependence on parameter choice"* | Relative timeliness metrics move with their chosen parameters. A per-interval tolerance is the same class of choice | Medical-AI datasets; one figure under its own parameters |
| A | abstract-only, **NOT USED** | Lesmond, Ogden & Trzcinka 1999, RFS 12(5) | abstract-only: *"The feature of the data that allows for the estimation of transaction costs is the incidence of zero returns."* | — | Not read in full |
| A | abstract-only, **NOT USED** | Heinrich, Kaiser & Klier 2007, ICSOFT | abstract-only: *"the authors discuss existing approaches for measuring data quality and illustrate their weaknesses."* | — | Not read in full; which weaknesses is unknown |

**What step 2 changes against step 1.**
1. **The contrary sources are real, and they are scoped.** The SRE Workbook's time-age freshness supports
   O1's FORM, but its scope excludes legitimately quiet sources. The disagreement O1 loses on in step 1 (a
   dead KVUE passing) is not a quiet source, so the Workbook does not rescue O1 there. What it does support
   is KEEPING a time-age line as a backstop for the never-refetched cache, which is O5's second check.
2. **The vendor source sharpens O3's weak point into a mechanism.** A minute with no eligible trade yields no
   bar (Massive). So the thin-OTC readings may be no trades, and a calendar-aware count alone cannot tell
   that from a dead feed. Telling them apart needs a second signal (FIX's principle), and the cache already
   holds one: the same symbol's coarser file. AHCHY's 1h read at tolerance while its 15m read 192 missing,
   and a dead feed would starve both. Step 3 refines on this.
3. **The calendar is an input, and the step-1 week is its hardest case.** The Thursday closure and the 13:00
   early close (NYSE) both fall in the window. Whether `runtime/session_calendar.py` models them, and what
   hours it gives OTC names, decides whether 192 bars is genuinely missing. The pre-registration must test
   it, not assume it.
4. **No source compares the two designs directly.** That was searched for and not found. The decision rests
   on our own measurement (step 1) and step 4's run, with the sources shaping and none deciding.

## 10. Step 3 — the options refined, and the recommendation

**A reading of the code that reframes the question (read 2026-11-29, `data_vendors/freshness.py:184-186` and
`research/data_defects.py:206-208`).**
- The "missing bars" count is `open_days * (86400 // seconds)`, and its tolerance is
  `max(1, 86400 // seconds)`. Both scale with the interval by the same factor, so the check's verdict is
  **"more than one venue-open day missing"**, identical at 15m, 1h, 4h, 8h and 1d. The bars are a unit, not a
  per-interval line.
- So L06.c, *"should the sentinel's staleness bound be per interval?"*, has a sharper answer than yes or no:
  **no per-interval NUMBER is needed.** The line belongs in venue SESSIONS, which are the same for every
  interval. The interval-blindness the question objects to is in the unit (calendar days, which count
  closed days), not in the lack of a per-interval figure.
- `runtime/session_calendar.py` models Thanksgiving (`us_market_holidays`, nth-weekday rule) and the 13:00
  early close (`ibkr`: *"early closes at 13:00"*). Step 2's calendar input is therefore present for US names
  on the `ibkr` calendar. OTC hours are not modelled separately: the three ADRs default to `ibkr`.

**The thin-OTC readings, re-read with the vendor source (no new data; step 1's `m2_out.txt`).** AHCHY.US's 15m
file ends 2026-11-24 and its 1h file ends 2026-11-25. Massive's rule says a minute with no trade yields no
bar, so an hour that carries a bar contains at least one traded minute. A 15m file missing Wednesday, while
the 1h file has it, is therefore the 15m feed LAGGING the 1h feed, not the instrument not trading. On that
reading the three are true positives of the DEFECT_REFETCH class (a refetch cures them), not false alarms.
That is a reading, not a measurement: step 4 pre-registers the adjudication rule and applies it.

**The options refined.**
- **O1 (30 calendar days, every interval):** stays broken. The contrary source (SRE Workbook) supports a
  time-age line but scopes itself to continuous sources. It cannot answer the dead KVUE passing for 20 days.
- **O2 (a day line per interval):** stays broken, and the reframing explains why. A per-interval day number
  is the wrong unit at every interval, not the wrong number at some.
- **O3 (sessions missing, at the judging day):** refined to read `freshness.assess(sidecar, as_of=run_on)`.
  That is a one-argument change to an existing reader (`data_defects.staleness`), not a new mechanism. Its
  open risk moves from the thin OTC names (re-read above) to the FETCH-TO-JUDGE gap: a cache fetched days
  before the run reads stale at the judging day even when nothing is wrong with the vendor. Whether the
  loop ever judges a cache older than one session is the measurement step 4 owes.
- **O4 (promote the at-fetch check, retire the day line):** stays broken on the never-refetched cache.
- **O5 (O3 gating, the 30-day line kept as the dead-ticker backstop):** refined. The backstop is now
  justified by the contrary source's scope, not only by step 1, because a time-age line is the right tool
  exactly where no calendar applies.

**RECOMMENDATION: O5.**
- `stale_missing_bars` is read at the JUDGING day: `as_of = run_on`, threaded in, never the wall clock (S8).
- Its line stays at the existing rule: more than one venue session missing, the same at every interval. **No
  new number is introduced:** the tolerance is R-TB-4's in-progress posture, already in force.
- It is promoted from SHADOW to GATING only through sub-ruling 1's route: plants, zero clean false alarms
  under a pre-registered adjudication rule, and every pass it would refuse adjudicated.
- `stale_age_days` at 30 is KEPT unchanged as the interval-blind backstop.

**Reason.** O5 is the only option not broken in step 1, and it introduces no figure. Its one condition (zero
clean false alarms) is decidable on our stores. Its residual risk (the fetch-to-judge gap) is measurable
before adoption.

**What would overturn it (stated before step 4).**
- If the loop judges caches older than one session in material numbers, O3's at-judging-day reading refuses
  healthy series, and O5 needs a refetch-before-judge route instead. That would be a different mechanism and
  a different ask.
- If any of the 16 or any planted twin reads as a CLEAN false alarm under the pre-registered rule, the
  promotion fails sub-ruling 1, and the recommendation falls back to keeping the check in SHADOW at the
  judging day.

**Materiality, stated with the recommendation.** On today's record no pass and no stale-window trial stands on
any series O5 would newly refuse (M4). The gain is refusing dead series earlier (KVUE at 1 session rather
than 30 days) and the creation budget that saves. It is not a correction of any verdict.

## 11. Step 4 — the pre-registration (committed alone, before any code)

**Hypothesis.** O5 (step 3) refuses every dead or lagging series that O1 passes, refuses no healthy series,
and its judging-day reading creates no refusals out of the fetch-to-judge gap alone. Each of these is
measured on our stores at one judging day.

**Gate:** `scripts/mc_cl807_staleness_sessions.py`, committed ALONE after this section and before any scored
run. It is read-only over the live tree's `data/cache/*.provenance.json` (through `read_shared_text`),
`data/loop_state/bg_data_gate.json` and `data/loop_state/bg_progress.jsonl`. It writes one record through
`gate_report.write_record` under `artifacts/mc_cl807_staleness_sessions/`.

**The arms, all on the SHIPPED readers.**
- **O1:** `stale_age_days`, 30 calendar days from the sidecar's `last` to the judging day.
- **O4:** `data_defects.staleness(sidecar)` as shipped, at fetch.
- **O5:** O1 OR (`freshness.assess(sidecar, as_of=J)` excess over its own tolerance > 0), where J is the
  judging day.
No arm introduces a figure. The 30 and the one-session tolerance are the existing ones.

**Population.** Every price-series sidecar (`freshness.not_a_series` is None) of every series-interval with a
record in `bg_data_gate.json`, matched by symbol and declared interval. J = that file's top-level `run_on`.
The 4h and 8h records read the sidecar the loop reads for them: the one whose declared `interval` the cache
holds. A record with no matching sidecar is counted and reported, never judged.

**Invariants (each PASS or FAIL; all must pass for GREEN):**
- **I1 coverage:** every series-interval O1 refuses, O5 refuses (the backstop holds by construction; tested,
  not assumed). Every one of step 1's 16 (`m2_out.txt`) that is still in the record is refused by O5.
- **I2 no clean false alarm.** For every series-interval O5 refuses and O1 passes, the adjudication rule
  below must return DEFECT or UNDETERMINED. CLEAN-FALSE-ALARM must be 0.
- **I3 the fetch-to-judge gap is immaterial.** Count the series-intervals O5 refuses at J whose at-fetch
  reading is within tolerance AND whose `last` is the newest open session at or before `fetched_on`. Those
  are refused only because the cache aged. **Bar, chosen a priori:** at most 1% of the population. Basis: a
  refusal routes to DEFECT_REFETCH, whose cure is one fetch, so a small rate costs a refetch, not a verdict.
  1% is the line above which a refetch-before-judge route would be the better mechanism (the step-3
  overturn). Over 1%, I3 FAILS and the recommendation is overturned, not adjusted.
- **I4 no pass refused.** No series-interval O5 newly refuses carries a `judged: PASSED` or `FINAL PASS`
  outcome in `bg_progress.jsonl` on its symbol. Each hit is listed, and any hit FAILS I4.

**The adjudication rule (I2), fixed here.** For a series S that O5 refuses and O1 passes:
1. **DEFECT (feed lag):** another cached file of the SAME symbol, from any endpoint, has a bar strictly later
   than S's `last`. The instrument traded after S's feed stopped.
2. **DEFECT (vendor dead):** `bg_progress.jsonl` records a `no data:` outcome naming a 404 or NotFound for the
   symbol.
3. **CLEAN-FALSE-ALARM (thin):** neither of the above holds, and S's own history makes the gap unsurprising.
   Over the 60 venue-open days before S's `last`, let p be the fraction with no bar in S's CSV. The run of k
   missing open days at J is unsurprising when p^k >= 0.05. The 0.05 is chosen a priori: the conventional
   level at which an observed run is not evidence against "no trading".
4. **UNDETERMINED:** neither DEFECT test fires and p^k < 0.05. That is a stall the history says is unusual,
   with no proof of lag or death. It is counted and listed, never folded into either side, under the
   standing hold-only rule for indistinguishable states.

**Plants (RED) and twins (GREEN), on the same readers.** The planted sidecars are copies of real ones, drawn
by seed from the population, with only `last` and `fetched_on` changed. They are held in memory, and nothing
under the live tree is written.
- **P1 `--plant-never-refetched`:** `fetched_on` = J - 40 days and `last` = that same day. O4 must read it
  fresh (the defect O4 has) and O5 must refuse it.
  - *RED condition:* I5 ("a never-refetched cache is refused by the evaluated arm") is evaluated on O4 and
    must read FAIL.
  - *Twin:* the same file with `fetched_on` = J and `last` = J - 1 day. Every arm quiet.
- **P2 `--plant-day-line`:** the evaluated arm swapped for O2, with an intraday line of 3 calendar days, on
  the healthy population at J (2026-11-29, the Thanksgiving week). The false-alarm count on healthy files
  must be above zero (RED).
  - *Twin:* the same healthy files under O5, which must read 0 refusals. Healthy = at-fetch tolerance met
    AND `last` within one venue-open day of J.
- **P3 `--plant-dead-tail`:** a copy per drawn file with `last` = J - 20 days and `fetched_on` = J. I6 ("a
  dead tail is refused") evaluated on O1 must FAIL, and O5 must refuse every copy.
  - *Twin:* `last` = J - 1 day, refused by no arm.

**Seeds.** Fixed 20261129 and 7. Fresh: the run day passed as `--seed`. The seed only draws the 50 planted
files per plant. The census is deterministic.

**What counts as a fail.**
- Any of I1-I4 FAIL on the clean run: O5 is NOT recommended, and the note says which invariant broke.
- A plant reading GREEN, or a twin reading RED: the gate is VOID. It is repaired under a NEW
  pre-registration, never by editing this one.
- Fewer than 4,000 series-intervals judged: VOID (the record is 4,535 today).

**Scenario coverage (owed by the method).** The research covered:
- the holiday-week calendar (P2, at the real J);
- a dead feed (P3, plus the KVUE and VELODROME records);
- a lagging feed (adjudication rule 1, plus AHCHY, ANPDY and NCLTY);
- thin trading (rule 3);
- the never-refetched cache (P1).
Not covered: venue outages (no source and no record), and venues `session_calendar` does not register. A
sidecar naming an unregistered venue is counted and reported by the gate, and `freshness.assess`'s own
fallback is left as it is.

## 12. Results of the pre-registration (cb700c59), gate ff0b42ea

Run 2026-11-29 on the live tree (9270eb7c's stores, read at the run), seeds 20261129 and 7. The record is
`artifacts/mc_cl807_staleness_sessions/run_2026-11-29_seeds_20261129_7.json`. **VERDICT RED**, by the
pre-registered rule: I3 and I4 FAIL. The gate is not VOID: 4,534 judged (floor 4,000), every plant RED and
every twin GREEN on both seeds.

| | result |
|---|---|
| population | 4,534 judged, 1 record with no sidecar, 156 on a venue `session_calendar` does not register (binance, counted, not judged apart) |
| refusals | O1 280, O4 296, O5 848; O5 newly refuses 568 that O1 passes |
| **I1 coverage** | **PASS**: no O1 refusal missed by O5; all 16 of step 1's series-intervals refused |
| **I2 clean false alarms** | **PASS**: 0. Of the 568: DEFECT_LAG 474, DEFECT_DEAD 25, UNDETERMINED 69. The thin-OTC three (AHCHY, ANPDY, NCLTY 15m) read DEFECT_LAG, as step 3's reading said |
| **I3 fetch-to-judge gap** | **FAIL**: 552 gap-only, rate 12.2% against the 1% bar |
| **I4 no pass refused** | **FAIL**: one symbol, JUP-USD.CC, on four intervals |
| P1 never-refetched | O4 reads every copy fresh (RED as planted); O5 refuses all 50 |
| P2 day line | O2 raises 67 false alarms on 3,686 healthy files at J (RED as planted); O5 raises 0 |
| P3 dead tail | O1 passes every 20-day-dead copy (RED as planted); O5 refuses all 50 |
| twins | 0 refusals by any arm, both seeds |

**What the FAILs are, read after the verdict and not used to change it.**
- **I3 measured carried records, not judgments.** All 552 gap-only refusals are records with
  `"carried": true`: 3,998 of the file's 4,535 records are carried forward from earlier runs, each judged on
  its own day. The pre-registration set J to the file's top-level `run_on` for every record. So I3 counted
  caches that were not re-judged at J and had not been refetched since, which is the condition a carried
  record already implies. **Among the 537 records judged at J, the gap-only count is 0.** That is a
  defect in the pre-registration's population, stated here and not repaired in place.
- **I4 keyed on the symbol, not the series-interval.** The one hit is `JUP-USD.CC|value|2026-09-01`,
  `judged: PASSED`, a DAILY cell. JUP's daily file is fresh (EODHD, last 2026-11-28, fetched 2026-11-29).
  O5 newly refuses only JUP's binance 15m and 1h files, last 2026-11-11, and the 4h and 8h cells built from
  the 1h file. The pass does not stand on any series O5 refuses. Step 3's plan read *"whose data date is on
  or after the series' last"*, and section 11 dropped that clause. The rule as registered fires, so I4
  FAILS as registered.
- **An observation, not routed here:** JUP's binance 15m sidecar reads `last` 2026-11-11 07:15 with
  `fetched_on` 2026-11-10, a last bar a day after its own fetch day. Clock or labelling, unread; it is named
  so the next reader routes it (R4) rather than inheriting it.

**What the result says about O5, as registered: NOT recommended.** By section 11's own rule ("Over 1%, I3
FAILS and the recommendation is overturned, not adjusted"), O5 at the file's run day is overturned. **What
the result does not show:** that O5 refuses healthy series at a real judging day. Both FAILs come from how
the population and the pass key were written, and neither invariant was evaluated on what it was meant to
measure.

**What follows, by the method, before any ask.**
- A SECOND pre-registration, committed alone, with a NEW gate (this one stays as committed):
  - J is each record's own judging day;
  - I3 is evaluated on the records judged at the file's run day (the 537), with carried records reported
    separately;
  - I4 is keyed by series-interval, with the data-date clause.
- Its other invariants, plants and bars stay as here: no line moves after a result.
- If it is GREEN, the ask goes to Hussain with both runs. If it is RED, the recommendation falls to step
  3's fallback (the check kept in SHADOW at the judging day).

**Agreement:** the three legs agree that a day count is the wrong unit: the code reads the bound in
sessions, P2 shows a 3-day intraday line raising 67 false alarms over the holiday week, and the NYSE calendar
puts a closure and an early close inside that same week. They agree that a dead or lagging feed passes the
30-day line: KVUE on five intervals and VELODROME on four, with P3 passing every dead copy. They DISAGREE on
whether a judging-day reading is safe to gate on. The contrary source (SRE Workbook) and the measured
fetch-to-judge gap both warn that a cache's age is not its vendor's staleness. This run could not settle it,
because its population was the file's carried records and not the day's judgments. That disagreement is
what the second pre-registration exists to decide.

## 13. Step 4 — the second pre-registration (committed alone, before its gate)

**Why there is a second.** Section 12's RED came from two defects in section 11's own text, not from a
measured O5 failure:
- I3's population was the file's carried records, judged at the file's run day rather than their own;
- I4 keyed passes by symbol, dropping step 3's data-date clause.
This pre-registration corrects exactly those two, and nothing else. Every other arm, invariant, bar, rule,
plant, seed and fail condition is section 11's, unchanged, by reference. Section 11 and its gate stay as
committed.

**Gate:** a NEW script, `scripts/mc_cl807_staleness_sessions_v2.py`, committed ALONE after this section and
before any scored run. Its record goes under `artifacts/mc_cl807_staleness_sessions_v2/`.

**Correction 1: the judging day is each record's own.** For each record, J_r is read from its own
`stale_age_days` finding, `"last bar <D> is <N>d old"`: J_r = date(D) + N days. That is the day the loop
judged it, in its own words. A record without that finding is counted and not judged. Every arm, the
adjudication rule and the plants read J_r for their record.

**Correction 2: I3 on the day's judgments.** I3's rate is evaluated on the records with `"carried"` false,
the ones judged at the file's `run_on`, with the same definition and the same 1% bar. The carried records'
gap-only count is REPORTED beside it and does not enter I3.

**Correction 3: I4 keyed by series-interval, with the data-date clause.** A hit is a `judged: PASSED` or
`FINAL PASS` row whose cell is the same symbol AND the same interval. A cell without an `@<interval>` part is
a daily cell. Its data date (`data_as_of` where the row carries it, else the cell's date part) must fall on
or after the refused series' `last`. A pass judged on data from before the series stopped is not standing on
the stale part.

**Unchanged and restated, so the reader need not cross-refer for the bars:**
- I1 coverage;
- I2 zero CLEAN-FALSE-ALARM under section 11's four-way rule (p^k >= 0.05 over 60 venue-open days);
- I3 at most 1%;
- I4 zero hits;
- plants P1, P2 and P3 with their twins, on 50 files drawn per seed;
- seeds 20261129 and 7;
- VOID under 4,000 judged, or if a plant reads GREEN or a twin RED.

**Pre-stated readings of the outcome.**
- **GREEN:** O5 goes to Hussain as the recommendation, both runs cited, the first's RED included.
- **RED on I3:** the overturn of section 11 stands, and the ask becomes refetch-before-judge, a different
  mechanism.
- **RED on I2 or I4:** the fallback, the check kept in SHADOW at the judging day.
- **VOID:** repaired under a third pre-registration, never in place.

## 14. Results of the second pre-registration (87314e39), gate 23ae1a74

Run 2026-11-29, seeds 20261129 and 7. The record is
`artifacts/mc_cl807_staleness_sessions_v2/run_2026-11-29_seeds_20261129_7.json`. **VERDICT RED** by the
registered rule: **I1 FAILS**, and I2, I3 and I4 PASS. The run is not VOID: 4,534 judged, every plant RED and
every twin GREEN on both seeds (P2: O2 raises 67 false alarms on 4,238 healthy files, O5 none).

| | result |
|---|---|
| population | 4,534 judged at each record's own day J_r (0 without one); 565 judged at the run day |
| refusals | O1 280, O4 296, O5 294; O5 newly refuses 14 that O1 passes |
| **I1** | **FAIL**: no O1 refusal missed, but 2 of step 1's 16 not refused: KVUE.US@1d and KVUE.US@1h |
| **I2** | **PASS**: 0 clean false alarms; of the 14, DEFECT_LAG 5, DEFECT_DEAD 4, UNDETERMINED 5 |
| **I3** | **PASS**: 0 gap-only among the 565 judged at the run day (0 among the carried, reported) |
| **I4** | **PASS**: no same-interval pass on or after a refused series' last bar |

**Why I1 failed, read after the verdict.**
- KVUE.US's daily record was judged at J_r = 2026-11-19 (*"last bar 2026-10-30 is 20d old"*). Its sidecar
  on disk today reads `fetched_on` 2026-11-27, a refetch made after that judgment.
- `freshness.assess(as_of=J_r)` therefore returns UNMEASURABLE (*"query day ... precedes fetched_on"*),
  which O5 reads as no refusal.
- The 1h record is the same: J_r 2026-11-17, sidecar fetched 2026-11-19.
- So the gate paired a past judgment with a later file. At judgment, the loop reads the sidecar as it stood
  on that day, whose `fetched_on` cannot follow the day it is read.
- **That is a defect in the gate's population, not in O5's mechanism.** It is also a finding about any
  retrospective census over this store: the gate record keeps the measured TEXT, not the sidecar that was
  read, so a past judgment cannot be re-scored on today's cache without that condition.

**Trials counted (the method's "uncounted trials").** This is the second registered run on L06.c, and
both are RED. Each RED came from the population, never from a line, and no bar has moved. A third run is
pre-registered below, with this count carried in it, so that a GREEN cannot be read as the first try.

## 15. Step 4 — the third pre-registration (committed alone, before its gate)

**The third registered run on this question. The first two (sections 12 and 14) are RED and stay in the
record.** One correction, and nothing else.

**Correction 4: score a record only on the file it could have read.** A record enters the census only when
its matched sidecar's `fetched_on` is ON OR BEFORE its own judging day J_r. Then the file on disk is one
the loop could have read at J_r. A record whose sidecar was refetched after J_r is COUNTED (with the
step-1 keys among them named) and not judged. I1's step-1 condition applies to those of the 16 that enter
the census. The ones excluded are listed, never counted as caught or missed.

Everything else is section 13's (87314e39), and through it section 11's (cb700c59), unchanged: arms, J_r,
I1-I4 and their bars, the adjudication rule, plants and twins (drawn from the scored population), seeds,
and the VOID conditions. The floor of 4,000 judged is kept. If correction 4 leaves fewer than 4,000, the run
is VOID, and that is the result.

**Gate:** a NEW script, `scripts/mc_cl807_staleness_sessions_v3.py`, committed ALONE after this section and
before any scored run. Its record goes under `artifacts/mc_cl807_staleness_sessions_v3/`.

**Pre-stated readings:** section 13's. In addition, **if this run is RED or VOID for a population reason
again, no fourth run follows.** The ask goes to Hussain with all three runs and the step-3 fallback (SHADOW
at the judging day) as the recommendation, because a question that three registered runs cannot settle on
our stores is not settled by a fourth.

## 16. Results of the third pre-registration (a561ec08), gate 6539a1c9

Run 2026-11-29, seeds 20261129 and 7. The record is
`artifacts/mc_cl807_staleness_sessions_v3/run_2026-11-29_seeds_20261129_7.json`. **VERDICT GREEN**: I1, I2, I3
and I4 all PASS, every plant RED and every twin GREEN on both seeds, 4,195 judged (floor 4,000).

| | result |
|---|---|
| population | 4,195 judged at their own J_r; 339 excluded as refetched after J_r (among them KVUE.US@1d and @1h, step 1's two from section 14); 639 judged at the run day; 156 on an unregistered venue, counted |
| refusals | O1 246, O4 260, **O5 260**; O5 newly refuses **14** that O1 passes |
| **I1** | **PASS**: no O1 refusal missed; all 14 of step 1's series-intervals in the census refused |
| **I2** | **PASS**: 0 clean false alarms; of the 14 new: DEFECT_LAG 5 (the thin-OTC three, SHZHY 15m, KVUE 15m), DEFECT_DEAD 4 (VELODROME, four intervals), UNDETERMINED 5 (JUNO, LAYER and MULTI daily, KVUE 4h and 8h, each p = 0 with k = 5 to 16) |
| **I3** | **PASS**: 0 gap-only of 639 judged at the run day; 0 among the carried |
| **I4** | **PASS**: no same-interval pass on or after a refused series' last bar |
| P1 | O4 reads all 50 never-refetched copies fresh; O5 refuses all 50 |
| P2 | a 3-day intraday line raises 67 false alarms on 3,935 healthy files; O5 raises 0 |
| P3 | O1 passes all 50 20-day-dead copies; O5 refuses all 50 |

**Limits, stated with the result.**
- **Trials:** this is the third registered run. Runs 1 and 2 are RED, each from the population and never from
  a line, and no bar moved across the three. A reader weighing this GREEN weighs it as the third try.
- **Seeds:** section 11's fresh seed is the run day, 20261129, which is also the first fixed seed. On this run
  day they coincide, so no separate fresh draw was made. The seed only draws plant files, and the census is
  deterministic.
- **The census is one day's record.** 339 records could not be scored on the file they read. Venue outages
  and venues `session_calendar` does not register are not covered (section 11).
- **Materiality is low:** 14 more series-intervals refused of 4,195, every one DEFECT or UNDETERMINED, and no
  pass or verdict affected. The gain is dead and lagging series refused within a session rather than 30
  days, and the creation budget that saves.

**What the three runs settle.** The disagreement section 12's Agreement line left open (is a judging-day
reading safe to gate on?) is answered on the honest population: 0 refusals from the fetch-to-judge gap at
the run day and 0 clean false alarms. The recommendation, O5, stands as step 3 stated it.

**Agreement:** the three legs now agree on all three points:
- **The unit.** Sessions, not days: the code's own count, P2's 67 holiday-week false alarms, and the NYSE
  calendar.
- **The coverage.** A dead or lagging feed passes the 30-day line and is refused within a session by O5:
  KVUE, VELODROME, SHZHY, the thin-OTC three, and P3.
- **The safety of a judging-day reading.** Run 3's I3 and I2. The contrary source (time-age freshness) is
  kept where it holds, as the 30-day backstop for a cache no calendar reading can see (P1).
They disagreed twice on the way. Each time, the disagreement was in our own gate's population (carried
records, then refetched files), and each is recorded in sections 12 and 14 rather than repaired in place.

## 17. The build (F103, session A9, 2026-12-03), PROVISIONAL on R-CL807-1 (O5)

*Dispatched from batch B-2026-12-03 (Hussain, 2026-12-03: "approving the batch"); built provisionally on this
note (ask_readiness READY at 4e5b0291) under ledger 0766b79b. Claim: A9 / F103-CACHE-PAIR-JOINT-READ,
`data_gate.py` at function level (`decide`) so A12's F258 runs beside it.*

**(c) What was built.**
- `research/data_defects.staleness(sidecar, as_of=None)`: the missing-bars count is taken at the day the caller
  passes. Absent, at the fetch day, as before. A day before the fetch reads UNMEASURABLE, never fresh.
- `research/data_gate.decide(..., as_of=None)` threads it; `research/creation_gate._gate_instrument` passes
  `as_of=run_on` (S8: the loop's own run day, never the wall clock).
- `config/data_gate_checks.yaml` `stale_missing_bars`: **state stays SHADOW**. A dated comment carries run 3's
  evidence for the promotion. The flip to GATING is one word, by its own dated edit, on Hussain's ruling.
- **What is live on landing:** the SHADOW reading changes from the fetch day to the judging day, so
  `would_refuse` on the gate record now shows what O5 would refuse. That is step 3's fallback in every
  outcome (section 10), so landing it pre-empts no ruling. Nothing is refused that was not refused before.

**(a) What was built.**
- `governance/cache_reader_census` gains the PAIR axis (`pair_sites`; `census()` returns `pair_sites`,
  `pair_findings` and `pair_stale`). Every function in a standing loop's reach that reads a cache sidecar
  outside the door is named, JOINT when it takes `served_sidecar`, `read_pair` or `pair_lock`. Any other must be
  declared in `DECLARED_PAIR_READERS` with a reason read in its code, or it is a finding.
- Measured on this tree (`scratchpad m_pair2.py`, 2026-12-03): 11 sidecar readers outside the door. One was
  JOINT (`trusted_series._the_record`). Eight are declared, each read by hand. **One was fixed:
  `creation_gate._sidecar`**, the record the staleness check reads. It now takes the record served WITH the
  judged series (`market_data.served_sidecar`, CL-359), asking both path spellings because the door keys by its
  absolute path and the gate's root is often `.`. Not served in this process, it reads under `pair_lock`.
- **A census under-read found and closed.** `series/adjusted_source._read_sidecar` opened a sidecar with a
  plain `open`. CL-351's census missed it, because a path from `resolve_sidecar` names no cache token. The
  plain-read rule now also counts a sidecar target, and the site reads through `read_shared_text`.

**(b) What was built.** `data_vendors/storage.py` is declared DORMANT in its docstring, with R-CL61 section 4's
measurement as the reason its writer is not declared safe. `cache_reader_census.dormant_importers` names any
importer under `adaptive_apex/`, `scripts/` or `tools/`. Relative imports are resolved, and tests and the
archive are outside those roots. Today it finds none.

**What the mechanism does that the check does not require (R3).**
- (c) The reading is threaded through the real gate path, not only the reader. Its record states the day it
  was read, so a reader of `would_refuse` can see the basis.
- (a) The census refuses the NEXT unpaired sidecar reader, not only today's, and its plain-read rule caught a
  CL-351 site no one named.
- (b) The guard fails on the first importer, not on a reading of the writer.

**Plants and twins** (`tests/test_cl807_cache_pair_and_staleness.py`, 16 nodes). Run by hand on a `git archive`
of HEAD 51457564's `adaptive_apex`, `config`, `scripts` and `tools`: **15 failed and 1 passed**. The one that
passed is the twin `test_a_series_not_served_here_reads_the_pair_on_disk`, green before and after, as a twin
must be. On the build, 16 passed. `fix_loop.py prove` refused with *"CL-807 is not a live row in the queue
(state absent); only the checker opens rows"*, the same limit as CL-882 and CL-1003.

**Contract, scored by hand** (`fix_loop.py contract` refuses for the same reason).
- *Goes quiet:* none at once. The promotion is held.
- *Changes:* `stale_missing_bars` `would_refuse` entries on the next gate record name the judging day.
- *Must not move:* `refused_by` on any record, the creation verdicts, and `stale_age_days` (GATING, 30).
- *By:* the first nightly from a release carrying this commit.

**Break-test of the build itself (the seven items).**
- *Reused holdout, hindsight labels, small N, cost differences:* not applicable; nothing is fitted or priced.
- *Uncounted trials:* the three registered runs are carried in sections 12, 14 and 16.
- *A settled ruling it re-opens:* none. F03 sub-ruling 1 is the promotion route, and it is followed: the
  promotion is held.
- *An existing module it duplicates:* none. It extends CL-351's census and CL-359's joint read rather than
  building beside them.

**Simulation leg:** the gate of section 16 (`scripts/mc_cl807_staleness_sessions_v3.py`, GREEN). No figure moved
in the build, so no new simulation is owed.

**Agreement:** the build adds no leg. Code, record and research agree as in section 16. The code now reads the
judging day the research recommended, behind the record's SHADOW state the ruling governs.

### Break test F103-CACHE-PAIR-JOINT-READ#1
- attack the check's own claim :: `tests/test_cl807_cache_pair_and_staleness.py::test_the_pair_axis_on_plants_and_twins` (a sidecar read beside a CSV with no joint route, its joint twins and a no-sidecar twin); the attack found the census's own under-read, the plain open in `adaptive_apex/series/adjusted_source.py` `_read_sidecar`, closed in 3ba8a402
- include files I did not write :: the pair axis ran over every standing loop's reach, 11 sidecar readers of which 10 are other sessions' code, each read by hand into `adaptive_apex/governance/cache_reader_census.py` `DECLARED_PAIR_READERS` (3ba8a402)
- vary the world size :: `scripts/mc_cl807_staleness_sessions_v3.py` (6539a1c9): the census over 4,195 records, and P1-P3 on 50 drawn files per seed at seeds 20261129 and 7
- try the obvious fix and show it is wrong :: O4, promoting the at-fetch check unchanged, is broken by plant P1 (every never-refetched copy read fresh): `artifacts/mc_cl807_staleness_sessions_v3/run_2026-11-29_seeds_20261129_7.json`, section 16
- run it where I did not write the tests :: `tests/test_cl544_nul_tail_readers.py::test_no_standing_loop_reads_a_row_store_unguarded`, another session's census, caught a per-item `json.loads` in the first `_sidecar`; fixed before 3ba8a402
- reproduce on the unchanged code first :: a `git archive` of 51457564: `tests/test_cl807_cache_pair_and_staleness.py` 15 failed, 1 passed (the twin), section 17
- walk it on the AST, not on a string :: `adaptive_apex/governance/cache_reader_census.py` `pair_sites` walks `ast.Call` nodes per function; `tests/test_cl807_cache_pair_and_staleness.py::test_the_creation_gate_threads_its_run_day_into_the_gate` reads the `decide` call's keywords on the AST

## 18. RULED (dated 2026-12-03, session A9)

R-CL807-1 is RULED by Hussain, *"yes"*: O5 (ledger addendum 1590, a7890c50). `stale_missing_bars` is GATING at 36de8e2d,
with its four evidence keys carrying section 16's run, and `stale_age_days` (30) stays GATING as the backstop. Section 17's
"PROMOTION IS HELD" is superseded, and no other line of this note changes. Both 3ba8a402 and 36de8e2d reach the standing loop only at
the next adopt (`releases/current` is 9af1181e). They reach it together, because the flip descends from the build.
