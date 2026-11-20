# R-CL858-1 — how the S&P 500 roster behind the point-in-time breadth cache is kept current

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME. R-CL858-1 was
self-resolved and built at a20cfd60 (ledger addendum 1378): the producer's sweep-start pass
re-reads two Wikipedia pages a week. Hussain sent every provisional that had not run the four
steps back for them (ledger 6d451fde); this one *"stays in force as built and owes the four steps
before it is presented again"* (amos-assistant, 2026-11-20). This note runs them. Nothing here
changes code until he rules.

**Four-step: step 1 of 4**

**The gap (R3).** The roster and its change log were read once, by hand, on 2026-08-24. A
roster held for ever misses every index change after its read day; the cross-asset panel's
breadth and the companion's point-in-time rosters both read it.

## Step 1 — every option broken alone on our stores

Measured 2026-11-20, read only, by `research/measure_cl858_1_roster_options.py` (record: the
CL-858-1 roster options run file under the artifacts folder) and
`research/measure_cl858_1_vendor_components.py` (the vendor's record, fetched once into a frozen
input there, and its comparison run file). The pages compared are the frozen pair read
2026-08-24 and the pair a scratch pass of the producer read 2026-11-20.

**What the roster does, measured.** 328 index changes from 2011 to 2025 on 247 change days,
16 to 30 a year; the median gap between change days is 15 days, the longest 91. The
missed-changes figure below is: at a uniformly random day of 2016 to 2025, how many changes are
in force that a reader re-reading every k days has not yet read.

| Cadence | Mean missed | 95th percentile | Most | Days with any missed |
|---|---|---|---|---|
| daily | 0 | 0 | 0 | 0% |
| weekly | 0.11 | 1 | 3 | 10% |
| 30 days | 0.69 | 3 | 6 | 46% |
| 91 days | 1.93 | 5 | 11 | 79% |
| held since 2026-08-24, read 2026-11-20 | 7 | | | |

**The page restates its own past.** 13 rows of the fresh change log are not in the frozen one
and 6 frozen rows are gone. 6 of the 13 new rows are dated ON OR BEFORE the frozen page's own
read day: UA renamed UA.C on 2016-04-08, the Fox rows recoded (2019-03-19 and 20), the IR for
XEC swap moved from 2020-03-02 to 2020-03-03, and the DAY for CDAY and CPAY for FLT rename rows
removed. Membership counts and the horizon (2011-01-01) did not change. So a re-read can move a
PAST roster, not only add new days.

### Step 1, option (a) alone: as built, a weekly re-read at the creation loop's sweep start

- **What it buys:** a mean of 0.11 changes missed, 1 at the 95th percentile (the weekly row).
- **Break a-1, it restates the past.** Six rows dated before the read changed in three months.
  The producer keeps every accepted page under its day, but every reader reads the newest. A
  companion figure computed last week stands on last week's roster, under its one-look key.
- **Break a-2, it reads a ruling's sentence narrowly.** The companion's docstring says *"A
  standing loop must not page a publisher."* (a) reads that as about the reader, per judged
  cell. The sentence does not say so.
- **Break a-3, the acceptance check cannot see a restated past row.** It refuses a page that
  reaches less far back or ends earlier. Every one of the six restated rows passed it.
- **Cost:** two requests a week, about 230 KB.

### Step 1, option (b) alone: the same read, as its own scheduled job

- Same cadence, so the same staleness and the same restatement (a-1, a-3).
- **Break b-1, it needs a new scheduler entry,** and every scheduler cutover in this estate is
  Hussain's act. **Break b-2,** it is a second place a feed can stop silently: the aux feeds'
  attempts are recorded per sweep and retried after six hours, and a separate job has neither
  until something is built for it.

### Step 1, option (c) alone: never re-read; the roster stays as read on 2026-08-24

- **Break c-1, staleness grows without bound:** 7 changes in force unread on 2026-11-20, about
  20 to 30 more a year (M1). Breadth after August is computed over a roster that is wrong by
  those names, which is CL-811 as it was.
- **What it keeps:** no restatement, no fetch, no publisher at all.

### Step 1, option (d) alone: re-read by hand, on a ruling, about quarterly

- **Break d-1:** at 91 days, a mean of 1.93 changes missed, 5 at the 95th percentile, 11 at the
  worst; on 79% of days at least one.
- **Break d-2:** Hussain's time, four times a year, for a mechanical act.
- It keeps every re-read deliberate, and restatement visible at the moment of the read.

### Step 1, option (e) alone: the price vendor's own index-components record instead of Wikipedia

The vendor's index record for the S&P 500 carries `HistoricalTickerComponents`: 911 rows with
Code, Name, StartDate, EndDate, IsActiveNow and IsDelisted, starting 1957. One request to a
vendor we already pay, and no publisher.

- **Break e-1, its history is survivorship-biased, which is the defect this cache exists to
  remove.** Members on 30 June each year, against the Wikipedia reconstruction:

| Day | Vendor | Wikipedia | In both | Only the vendor | Only Wikipedia |
|---|---|---|---|---|---|
| 2011-06-30 | 319 | 508 | 291 | 28 | 217 |
| 2015-06-30 | 392 | 508 | 362 | 30 | 146 |
| 2019-06-30 | 467 | 506 | 441 | 26 | 65 |
| 2023-06-30 | 498 | 503 | 486 | 12 | 17 |
| 2026-11-19 | 501 | 502 | 500 | 1 | 2 |

  The names only Wikipedia has in 2011 (AA, AET, AGN, AIV, AKS, ALTR, ...) are departed members.
  The vendor's record drops them.
- **Break e-2, it codes a renamed member under its NEW ticker** (only the vendor: ABC, BK, FI;
  only Wikipedia: COR, BNY, FISV), so it would also need a rename map.
- **What it is good for:** from about 2022 the two agree to within a handful of names, and a
  current change shows in both. It could CHECK a re-read, not replace it.

### Step 1, what it leaves standing

No option is free. (c) and (d) trade staleness for stability; (a) and (b) trade restatement for
freshness; (e) is wrong as history. Step 2 asks the sources what the publisher allows, how the
index announces changes, and how fast the page is corrected.
