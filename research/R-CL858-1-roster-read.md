# R-CL858-1 — how the S&P 500 roster behind the point-in-time breadth cache is kept current

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME. R-CL858-1 was
self-resolved and built at a20cfd60 (ledger addendum 1378): the producer's sweep-start pass
re-reads two Wikipedia pages a week. Hussain sent every provisional that had not run the four
steps back for them (ledger 6d451fde); this one *"stays in force as built and owes the four steps
before it is presented again"* (amos-assistant, 2026-11-20). This note runs them. Nothing here
changes code until he rules.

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

## Step 2 — the sources, read at each break

Read 2026-11-20 by a research leg. FULL TEXT means the page body was fetched in that run, in
sentence-level extracts. Not opened, so NOT USED: S&P Dow Jones Indices' U.S. Indices
Methodology and its Equity Policies and Practices (HTTP 403, no archived copy reachable), and the
peer-reviewed papers on Wikipedia repair times (Viegas, Wattenberg and Dave, CHI 2004 and HICSS
2007; Priedhorsky et al., GROUP 2007; Geiger and Halfaker, WikiSym 2013), which arrived as 404,
403 or an unreadable PDF. Nothing here is graded A.

**Primary policy statements of the service read** (Wikimedia's own rules for its own API; they
measure nothing and sell nothing, so they are not graded on the scale):

- MediaWiki API etiquette, mediawiki.org/wiki/API:Etiquette, FULL TEXT: *"There is no hard speed
  limit on read requests, but be considerate and try not to take a site down."* and *"API
  requests to Wikimedia wikis must include a meaningful User-Agent header."*
- Wikimedia APIs, rate limits, mediawiki.org/wiki/Wikimedia_APIs/Rate_limits, FULL TEXT: 200
  requests a minute for *"Unauthenticated bot requests with a compliant User-Agent"*; 10 a minute
  for requests with *"no identifying characteristics other than IP address"*.
- User-Agent policy, foundation.wikimedia.org/wiki/Policy:User-Agent_policy, FULL TEXT:
  *"Scripts should use an informative User-Agent string with contact information, or they may be
  blocked without notice."*
- Wikipedia's general disclaimer, en.wikipedia.org/wiki/Wikipedia:General_disclaimer, FULL TEXT:
  *"Wikipedia cannot guarantee the validity of the information found here."* and *"The content of
  any given article may recently have been changed, vandalized, or altered."*

| Grade | # | Source (and what its publisher sells) | Depth | What it says | Bears on |
|---|---|---|---|---|---|
| B | 1 | S&P DJI press release, quarterly rebalance, 2026-09-04, press.spglobal.com. S&P DJI sells index licences and data | FULL TEXT | *"effective prior to the open of trading on Monday, September 21, 2026, to coincide with the quarterly rebalance."* | lead time of a scheduled change: 17 days |
| B | 2 | S&P DJI press release, an ad hoc change on a merger, 2026-10-30. Same seller | FULL TEXT | Okta replaces Kenvue *"prior to the opening of trading on Wednesday, November 4."* | lead time of an ad hoc change: 5 days |
| B | 3 | S&P DJI press release, an ad hoc change, 2026-02-04. Same seller | FULL TEXT | *"effective prior to the opening of trading on Monday, February 9."* and *"Thoma Bravo L.P. acquired Dayforce in a deal that closed today."* | lead time 5 days; the departure follows a deal's close |
| C | 4 | Signpost report on Priedhorsky et al. 2007 (secondary; the paper was not read) | FULL TEXT of the report | *"a probability of less than one-half percent (0.0037)"* that a view is damaged; *"for 11% of incidents, the damage persisted beyond an estimated 100 page views"* | a read can catch a damaged page; NOT the misdating we measured |
| C | 5 | Student summary of Viegas et al., HICSS 2007 (secondary) | FULL TEXT of the summary | *"The median time to revert a "mass deletion" of a page was 2.9 minutes"* | repair is fast for mass deletion; says nothing of a quiet row edit |
| C | 6 | **Contrary.** Signpost, 2009, one editor's study of 100 random articles; sells nothing | FULL TEXT | *"The median time to correction was four minutes."* and *"an estimated 10% of all vandalism endures for months and even years"* | a long tail of damage that a re-read would pick up and carry |
| C | 7 | **Contrary.** A practitioner's blog on building S&P 500 history from Wikipedia; sells nothing | FULL TEXT | *"These tables are pretty messy though"* | the page is not built for point-in-time research |

**Not found.** No source saying a licensed point-in-time constituent dataset is required, and no
source on re-reading a revisable page making results irreproducible. The one vendor of such a
dataset that was read says nothing against Wikipedia and is not used.

### Step 2, what the sources do to step 1's breaks

- **New break a-4 and b-3, found by reading the policy against our code:** the fetch sends the
  User-Agent `AdaptiveApex-research/1.0` (`adaptive_apex/data_vendors/index_membership.py`,
  `_wikitext`), which carries no contact information. The policy says such a script *"may be
  blocked without notice"*, and the rate table puts it in the 10-a-minute tier. A weekly read of
  two pages is far inside either tier, so the rate is not the problem; being blocked is, and a
  block reads to the producer as a failed roster read, which it now survives (the held roster
  stands). Adding a contact means sending an address or a URL of Hussain's to Wikimedia: that is
  his to give, never a session's.
- **The lead times say weekly can miss a change before it takes effect, not after.** Two ad hoc
  changes were announced 5 days ahead. A weekly read misses an ad hoc change for up to two days
  after it takes effect, which is step 1's mean of 0.11 changes. The lag between S&P's release
  and the page's edit is NOT measured by anything read: worth pre-registering (E).
- **Restatement (a-1, a-3) has no source either way.** The repair-time studies measure deliberate
  damage, mostly mass deletion; the six rows we measured are corrections, not damage, and no
  source measures how often a changes table's past is edited. Our own count stands alone.
- **Option (e)'s break stands:** nothing read offers a free point-in-time source with departed
  members.

## Step 1, continued — the two options step 2 suggested, broken alone on our stores

Measured 2026-11-20, read only, by `research/measure_cl858_1_refined.py` (its main and its
`coverage`), against the same two page pairs, the frozen vendor record and the scratch pass's
price cache. Records: the CL-858-1 refined and coverage run files under the artifacts folder.

- **(f) APPEND-ONLY ROSTER: re-read weekly, but accept only rows dated after the held page's
  read day; a differing past row is recorded, not applied.**
- **(e') THE VENDOR'S CURRENT COMPONENTS AS A WEEKLY CHECK of the re-read roster.**

### Step 1, option (f) alone

- **What restatement does to the past, measured:** the frozen and the fresh rosters disagree on
  187 of the 188 month-ends up to the frozen read day, by at most 9 names. After the read day,
  (f) agrees with the fresh roster on every month-end, and the frozen roster disagrees on 3.
- **Break f-1, it keeps the WORSE past.** On every month-end 2011 to 2026-11, roster members
  with no price series in the cache: 89 member-months for the frozen roster and for (f), 60 for
  the fresh one. The whole difference is one name: the frozen page codes Dayforce under its old
  ticker CDAY, which the cache does not hold; the fresh page codes it DAY, which it does. The
  restatement was a correction, and (f) refuses it.

### Step 1, option (e') alone

- **Break e'-1, it flags everything.** On all 68 change days since 2022 the vendor's record and
  the Wikipedia roster disagree, by a median of 16 names. On the latest days it is the same five
  every time: CBOE and PSKY only in the vendor's record; IR, SKYD and WAB only in Wikipedia's.
  That is ticker coding, not membership. A check that fires on every read is not a check.
- It would need a rename map before it could say anything, which is option (e)'s break e-2
  again.

Both are broken. (f) is refused by its own measurement, and (e') reads coding noise as alarms.

## Step 3 — the options refined, and the recommendation

### Step 3, what steps 1 and 2 leave of each option

| Option | Stands? | Why |
|---|---|---|
| (a) weekly, at the sweep start, as built | yes, refined | mean 0.11 changes missed; its restatement (a-1) turned out to be CORRECTIONS that help (f-1); a-4, the missing contact, is fixable and is Hussain's to give |
| (b) the same as its own scheduled job | no | the same reading as (a) plus a scheduler entry and no recorded attempts (b-1, b-2): nothing gained |
| (c) never re-read | no | 7 changes unread after 88 days and growing by about 20 to 30 a year (c-1) |
| (d) by hand, quarterly | no | 1.93 missed on average, 11 at worst, and Hussain's time four times a year (d-1, d-2) |
| (e) the vendor's components as the roster | no | its history drops the departed members (e-1) |
| (f) append-only roster | no | keeps a roster the cache can serve worse (f-1) |
| (e') the vendor's components as a check | no | fires on every change day on ticker coding (e'-1) |

### Step 3, the refinement of (a)

Two additions, both from the breaks, neither a new decision input:

1. **Say what a re-read moved.** When an accepted page changes the roster of any day before the
   held page's read day, the producer writes one row to its vintage record naming the days and
   the names moved (measured: 187 month-ends, at most 9 names, on the one re-read we have). The
   reader still reads the newest roster, which step 1 measured to be the better one; the row is
   so that a figure computed on the older roster can be found and recomputed. It fixes break
   a-1's silence, not its direction. a-3 (the acceptance check cannot see a restated past row)
   becomes a recorded fact rather than an unseen one.
2. **Send what the publisher's policy asks.** The fetch's User-Agent names the client and
   carries a contact, and the request sends `maxlag`, as Wikimedia's own pages ask of a
   non-interactive client. The CONTACT itself is an address or a URL of Hussain's, sent to
   Wikimedia with every read: a session may not choose it or send it. Until he gives one, the
   read goes on as it does today, and the risk is stated: *"may be blocked without notice"*;
   a block reads as a failed roster read, which the producer already survives with the held
   roster.

### Step 3, the recommendation

**R-CL858-1, recommended: keep (a), the weekly re-read at the creation loop's sweep start, with
the two additions above.** And one question that only Hussain can answer: **which contact (an
email address or a URL) may the fetch send to Wikimedia in its User-Agent?** Until he answers,
no contact is sent.

**The reason, from steps 1 and 2.** Weekly misses a mean of 0.11 index changes, against 1.93 for
quarterly and an unbounded number for never. Its one real cost, restating the past, measured as
correcting it (the re-read roster leaves 60 member-months without a price series where the held
one leaves 89). Every alternative that avoids the publisher either drops departed members
(the vendor's record) or goes stale. The cadence is inside Wikimedia's stated policy by orders of
magnitude (two requests a week against a 10-a-minute floor); the contact is what the policy asks
and what we do not send.

**What step 4 must test, and what would overturn this.** The refinement's first addition is a
record and the second is a header, so neither moves a figure; the CADENCE is the policy under
test. Step 4 pre-registers planted worlds of an index's change log with announcement, edit lag,
corrections and damage, and compares weekly against the other cadences on member-days wrong.
Weekly is overturned if a planted world in which the page carries damage for longer than a week
(step 2, row 6: *"an estimated 10% of all vandalism endures for months and even years"*) makes
weekly WORSE than quarterly on member-days wrong, at rates our measurements support.

## Step 4a — pre-registration (committed before the gate script exists)

Committed alone, before `scripts/mc_cl858_1_roster_cadence.py` is written. The gate is then
committed alone, run, and the results cite this commit. What is tested is the CADENCE of the
re-read; the two refinements of step 3 move no figure.

### Step 4a, the planted worlds (truth is known)

A world is an index of 500 members over 3,650 days. Each day is a change day with probability
247 / 5,478 (measured in step 1: 247 change days over 2011 to 2025). A change day carries 1, 2
or 3 changes with probabilities 0.72, 0.23 and 0.05 (chosen a priori to match the measured
1.33 changes a change day, 328 over 247). A change removes a random member and adds a new name.
**Truth** is the roster in force each day.

**The page** shows a change from its effective day plus an edit lag drawn uniformly from 0 to 3
days (chosen a priori; step 2 found no measurement of the lag, graded E). The page can be
damaged in two ways:

- **mass deletion:** a read lands on a blanked or truncated table with probability 0.0037 a read
  (step 2, row 4, Priedhorsky et al. via a secondary report, graded C), repaired before the next
  read;
- **quiet row damage:** in the BASE world none. In the STRESS world, once a year on average an
  episode starts on a random day, swaps one member of the page's roster for a wrong name, and
  lasts a number of days drawn uniformly from 90 to 365 (step 2, row 6: *"an estimated 10% of
  all vandalism endures for months and even years"*, graded C, so the stress world takes the
  long tail as given). Every read inside the episode sees it.

**The acceptance check** is the producer's: a read is refused, and the held roster stands, if
the page reaches less far back or ends earlier than the held one. In the worlds: a read landing
on a mass deletion is refused; quiet row damage passes it.

### Step 4a, the arms

A reader starts holding the true roster at day 0 and re-reads on its cadence. Arms: DAILY,
WEEKLY (the recommendation), MONTHLY (30 days), QUARTERLY (91 days), each with the acceptance
check; NEVER (holds day 0's roster); and WEEKLY_NOCHECK, the plant: the same weekly read with
no acceptance check.

**Error** of an arm in a world: member-days wrong, the sum over days of the number of names in
which the arm's roster and the true roster differ.

### Step 4a, the criteria, fixed now

| # | Criterion | If it fails |
|---|---|---|
| W1 | in the BASE world, WEEKLY's mean error is no greater than QUARTERLY's and MONTHLY's, every seed | weekly is overturned for the longer cadence that beats it |
| W2 | in the STRESS world, WEEKLY's mean error is no greater than QUARTERLY's, every seed | the recommendation is OVERTURNED: long-lived damage makes reading less often better (step 3's stated overturn) |
| W3 | WEEKLY's mean error is no greater than NEVER's, in both worlds, every seed | re-reading is worse than holding |
| P, the plant | in the BASE world, WEEKLY_NOCHECK's mean error is GREATER than WEEKLY's, every seed | the gate cannot see the damage it plants: the gate is unsound and W1 to W3 are not read |

No tolerance; each criterion is an ordering. Reported, not criteria: DAILY's error, and each
arm's error in the stress world.

### Step 4a, size and seeds

300 worlds per world kind per seed. Fixed seeds 8581 and 85812; one fresh seed, 202611208, run
once after the fixed seeds. None has been drawn.

Outside the worlds, stated: past-row corrections (step 1 measured that they help a re-reader,
so leaving them out can only flatter the cadences that read less); a page edit that lands
before the effective day; damage that the acceptance check could see but our model of it does
not.

## Step 4b — results of the pre-registration (5c30ca57): the plant fires, and W1 to W3 hold in every seed

Gate `scripts/mc_cl858_1_roster_cadence.py`, committed alone at df44285b (blob 1ec07d07), after
the pre-registration at 5c30ca57 and before any run; the blob was the same when it ran. Records
under the artifacts folder: `mc_cl858_1_roster_cadence_fixed` and `_fresh`. 300 worlds a kind a
seed. Nothing was changed between the pre-registration and the run.

Mean member-days wrong over a ten-year world (a member-day is one name wrong for one day):

| Seed | World | DAILY | WEEKLY | MONTHLY | QUARTERLY | NEVER | WEEKLY_NOCHECK (plant) |
|---|---|---|---|---|---|---|---|
| 8581 | base | 652 | **1,967** | 7,008 | 20,370 | 793,220 | 8,549 |
| 8581 | stress | 5,073 | **6,388** | 11,422 | 24,672 | 794,800 | 12,997 |
| 85812 | base | 661 | **1,990** | 7,072 | 20,575 | 802,629 | 8,437 |
| 85812 | stress | 5,243 | **6,556** | 11,574 | 24,970 | 796,378 | 13,258 |
| 202611208, fresh | base | 657 | **1,979** | 7,063 | 20,529 | 799,531 | 8,018 |
| 202611208, fresh | stress | 4,989 | **6,312** | 11,389 | 24,898 | 799,553 | 13,381 |

- **P, the plant, FIRES in every seed:** a weekly read without the acceptance check is about four
  times worse than with it (8,018 to 8,549 against 1,967 to 1,990), because a read that lands on
  a blanked table leaves a blank roster. So the gate sees the damage it plants, and the criteria
  are read.
- **W1 holds:** in the base world weekly is about 3.5 times better than monthly and 10 times
  better than quarterly.
- **W2 holds, and it answers step 3's stated overturn:** with a year-long quiet damage episode
  once a year, every cadence carries the damage for about as long, because it sits on the page
  itself; reading less often does not avoid it, it only adds staleness. Weekly stays about four
  times better than quarterly.
- **W3 holds** by three orders of magnitude.
- Reported, not a criterion: DAILY is about three times better than weekly in the base world
  (652 against 1,980). A member-day here is one name of 500 for one day; weekly's 1,980 over ten
  years is about 0.5 names wrong on an average day, and daily's 650 about 0.2.

### Step 4b, what is established and what is not

Established, on planted worlds at our measured change rate: the weekly re-read with the
acceptance check beats every cadence that reads less often, in both worlds, and the acceptance
check is what keeps a damaged read from costing four times as much. Against reading daily it
costs about 0.3 names on an average day, for seven times fewer requests.

Not established: the edit lag (0 to 3 days, a priori) and both damage rates rest on a secondary
report and one editor's study (graded C); past-row corrections were left out (step 1 measured
they favour a re-reader). And nothing here is evidence on the one question Hussain alone can
answer: the contact the fetch should send.

### Step 4b, the ask

**R-CL858-1, recommended:** keep the weekly re-read at the creation loop's sweep start, as built
at a20cfd60, and add the two refinements of step 3. One is a vintage row naming the past days and
names a re-read moved. The other is a User-Agent that names the client and carries a contact,
plus `maxlag`, as Wikimedia's policy asks. **And the question for Hussain:** which contact, an
email address or a URL of his, may the fetch send to Wikimedia? Until he answers, none is sent,
and the stated risk is that the read may be blocked without notice, which the producer survives
on the held roster.

**Agreement:** the code (the producer re-reads weekly and survives a failed read), the vault
(CL-58 option (b): the companion itself never fetches) and the research (Wikimedia's policy
allows the cadence by orders of magnitude and asks for a contact) agree that a weekly read from
the loop's edge is sound, and our measurement and the planted worlds agree that weekly beats
every slower cadence. They DISAGREE in two places. The companion's docstring reads as forbidding
any loop fetch of a publisher, where the ruling it carries is about the reader. And the policy
asks for contact information that our code does not send, which only Hussain can supply.
