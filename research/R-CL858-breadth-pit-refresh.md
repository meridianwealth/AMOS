# R-CL858 — a producer for the point-in-time breadth cache (F14, CL-858 and CL-811)

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME. Two rows, one
mechanism: nothing has written the cache since `scripts/rebuild_breadth_pit.py --fetch` was run by
hand on 2026-08-24. CL-858 is its price half, CL-811 its roster half. My own earlier note
(`research/R-F14-lookahead-latency.md`, lines 525 and 786) kept both apart from the four asks
R-F14L-1 to R-F14L-4, and nothing here depends on them. One provisional is raised, R-CL858-1
(section 6).

## 1. Route (R4)

**CL-858.** FILE `adaptive_apex/research/pit_companion.py`, `compute`, QUOTE: `if last is None or
last < window_end: return dict(base, state=DEFERRED, ...)`. Its docstring: *"This module never
fetches. A standing loop must not page a publisher."* Steps 1 to 3 agree and say why it defers.
Step 4, who consumes: `judge_survivor`'s replay block carries the companion beside the
survivorship label, as F199 / CL-58 option (b) ruled. Step 5, the store: the cache's newest bar is
2026-08-21 (section 5). Step 6, the ledger: addendum 1325 built the companion and its row says the
companion *"defers until CL-858"*. The claim survives: the ruled comparison exists and has never
produced a figure on a live row.

**CL-811.** FILE `adaptive_apex/runtime/cross_asset_panel.py`, `refresh`, QUOTE: `wiki = REPO /
"artifacts" / "breadth_pit_cache" / "_wikitext"`. The row says membership after 2026-08-24 *"falls
back to today's roster"*. **Step 2 corrects the row's wording and keeps its claim:**
`SP500Membership.members_on` walks the cached change log back from the cached roster, so a day
after the newest cached change returns the roster AS IT STOOD ON 2026-08-24, not today's. The
defect is the same in kind (a frozen roster) and larger in the direction that matters: every
index change since is missing, in both directions.

## 2. Differential

- **(G1) No producer.** Nothing runs the fetch. Both rows' reading.
- **(G2) The reader should fetch.** Ruled out by the record: option (b)'s design is that the
  companion never fetches.
- **(G3) A scheduler entry for the existing script is enough.** Separated by reading the script
  and by section 5: `fetch_all` treats a cached file that starts early enough as complete
  (`min(have) <= PRICE_START + 25 days`) and never extends it; its window end is a constant
  (`END = dt.date(2026, 8, 21)`); it writes under the artifacts folder, which is append-only; and
  its membership opener returns the cached page if one exists. Scheduling it would change nothing.
- **(G4) Append new bars to each name.** Separated by section 5: the closes are ADJUSTED, and 456
  of 641 names had their whole history rescaled inside three months. An append would join two
  bases.

G1 is the gap; G3 and G4 are the two cheap builds that would have turned a check green and left
it open, or made it wrong.

## 3. Gap

**Missing:** a producer that (a) re-reads the roster and its change log, (b) extends every
member's adjusted closes without mixing adjustment bases, (c) tells a reader how far a COMPLETE
pass reached, and (d) never rewrites the frozen original.

**Today, in its absence:** every companion on a live window reads DEFERRED; cross-asset breadth
after 2026-08-24 is computed over a roster missing seven index changes (section 5).

**What the mechanism does that the rows' checks do not require:** the restatement test and the
kept replaced file; the completed-pass marker; not asking dead names; asking never-served names
only with a new roster; the roster acceptance check and the dated page copies; never a forming
bar; a share class asked under the vendor's spelling.

## 4. Research, graded

Read for this estate's earlier notes and cited from them, not re-read today: rows 1 to 4 are in
`research/R-F14-lookahead-latency.md` section 2 (full texts obtained there), rows 5 to 7 in
`research/R-F199-pit-replay-proofs.md` Part 3.

| Grade | # | Source (and, for a B, what its publisher sells) | What it says | Bears on | Does the build cover it |
|---|---|---|---|---|---|
| A | 1 | Croushore & Stark, "A Real-Time Data Set for Macroeconomists", Philadelphia Fed WP 99-4 (1999) | a revised series must be kept by vintage, or a result cannot be reproduced from what was known then | whether a restated history may simply replace the held one | partly: every replaced file is kept and each restatement is a dated row; the reader still reads the newest basis only (section 8) |
| A | 2 | Ljungqvist, Malloy & Marston, "Rewriting History", J. Finance 64(4), 2009 | a vendor's historical record changes silently between downloads | the roster page and the price history are both rewritable | yes: every accepted page is kept under its own day; a restated price file is kept |
| A | 3 | Shumway 1997, J. Finance 52(1) | *"omitted delisting returns that average about -30 percent"* | why the departed names must stay in the universe | yes: the universe is today's roster plus every departure since 2011, as the frozen build's |
| A | 4 | Brown, Goetzmann, Ibbotson & Ross 1992, RFS 5(4) | a sample *"truncated by survivorship"* gives *"the appearance of predictability"* | what a frozen roster does to breadth | yes for the roster's changes; the proxy caveat stands |
| B | 5 | Kulkarni & Michels, "Temporal features in SQL:2011", SIGMOD Record 41(3), 2012 (IBM, which sells DB2) | system-versioned tables: a row is closed, never overwritten | the kept replaced file | yes, by file |
| A | 6 | **Contrary.** Carhart, Carpenter, Lynch & Musto 2002, RFS 15(5) | *"the annual bias increases from 0.07% for 1-year samples to 1% for samples longer than 15 years"* | argues the survivorship correction is SMALL on short samples | not a reason to leave the cache stale: it sizes the effect, and the ruling asked for the figure |
| A | 7 | **Contrary.** Croushore, "Frontiers of Real-Time Data Analysis", Philadelphia Fed WP 08-4 (2008), a survey | for some uses the latest vintage is the better series, not the first | argues for reading the newest basis | agrees with what the reader does; it is why the replaced files are kept and not read |

**Decided on:** rows 1 and 2 (A) decide that nothing a fetch replaces is discarded. No source
measures daily adjusted equity closes restated by dividends on a constituent cache; section 5 does.

## 5. Measured on our stores

Measured on this tree and against the live tree's frozen cache, 2026-11-20.

**The frozen cache** (read only): 63 MB; 802 names with prices, 3 empty, 1 recorded error (BF_B);
631 names end in 2026-08 and 171 ended earlier; newest bar 2026-08-21. Its roster: 502 members,
407 changes, horizon 2011-01-01, newest change 2026-08-18.

**One real pass of the shipped producer** (`research/measure_cl858_breadth_pit_pass.py`, over a
COPY of the frozen cache in a scratch root, the real vendor and the real publisher, `now`
2026-11-20T12:00Z):

| What | Count |
|---|---|
| Roster | read and accepted: 502 members, **414 changes (7 since the frozen page)** |
| Names in the universe | 811 (806 before) |
| Asked | 641, in 1,097 vendor requests, 0 failures |
| Extended on an unchanged basis | 172 |
| **Restated, whole history fetched again** | **456** |
| New | 10 (5 new members, the BF_B error, and names never served before) |
| Already current | 3 |
| Not asked, stopped reporting | 170 |
| The pass reached | 2026-11-19 |
| Replaced files kept | 41 MB |

**The restatements are real, not float noise.** Five names read by hand: AAPL's 2010-01-04 close
is 6.401 in the frozen file and 6.3961 as served today, and all 4,184 of its held closes differ;
the same for A, AAP and ADT (ratios of 0.1 to 0.8 percent, a quarter's dividends back-adjusted).
An append would have left every one of those 456 names on two bases.

**A second pass, one day on** (same scratch root, `now` 2026-11-21T12:00Z): 632 names asked in
632 vendor requests, **0 restated, 0 extended, 632 already current**, 0 failures, 178 not asked,
the roster held (read a day earlier), reach unchanged at 2026-11-19 (the vendor had not yet
published the 2026-11-20 bar when it ran). So a re-served close equals the held one to the last
digit when nothing was restated: the equality test does not fire on noise. The measurement
script's `restated_names` lists the vintage record cumulatively, so its second run repeats the
first run's names; the count above is the pass's own.

**One defect of the frozen cache, found by this reading and not fixed here.** `APC` (Anadarko,
which left the index in 2019) holds 132 bars that START 2026-02-12: the ticker was reused and
the vendor served the new listing under the departed member's name. The producer extends it as
it finds it. The companion counts such a name as too short for any window before 2026, so no
figure moves today; section 8 and the addendum carry it.

## 6. Classification

Not money, not a venue order, not compliance, not an amendment, not an external send. Not the
universe in the register's sense: the S&P 500 roster here is a breadth input and the companion's
stated proxy, and no instrument enters or leaves the tradable universe by it. No new number enters
a DECISION path: the companion is record-only (CL-721 "a"), and the cross-asset panel's own
definition and tolerances are untouched (its seam check still has to pass before a refresh is
accepted). The frozen original under the artifacts folder is not written.

**One call is not mine alone, so it is built at its default and marked PROVISIONAL (S10):**

- **R-CL858-1.** The producer is an aux feed, so it runs at the creation loop's sweep start, and
  once a week it asks Wikipedia for two pages. The companion's docstring says *"A standing loop
  must not page a publisher."* I read that as a rule about the READER (per judged cell, where a
  fetch would make two runs disagree), and the aux producers are the estate's ruled place for a
  loop-edge fetch (`aux_feeds`, F14 / CL-10 and CL-214; the 2026-10-19 pointer in `POINTERS.md`: *"run at the
  creation loop's sweep start"*). Default built: weekly, two pages, the publisher's own API, an identifying User-Agent.
  Break test in section 9. If Hussain rules otherwise, `ROSTER_MAX_AGE_DAYS` and the `wikitext`
  argument are the only things to move: the price pass does not depend on the roster read.

## 7. Pre-mortem

Assume this failed in a month. Why?

1. *A split was appended across.* The overlap test refuses to append unless every re-read close
   equals the held one; with nothing to compare it fetches the whole history.
2. *A killed pass left half the names a day ahead and the companion read the window as covered.*
   The reader's reach is the marker row, written last.
3. *Wikipedia served a vandalised or truncated page and the roster shrank.* A page that does not
   parse, reaches less far back, or ends earlier is refused and the held one stands. NOT defended:
   a plausible page with one wrong ticker. The dated copies make it findable afterwards.
4. *The publisher was down and the prices stopped.* A roster failure is a recorded row and the
   price pass runs on the held roster.
5. *The vendor quota went on dead names.* A name whose newest bar is more than 30 days behind is
   not asked; a never-served name is asked only when the roster was re-read.
6. *The disk filled with replaced files.* Measured: 41 MB for a quarter's restatements. See
   section 8.
7. *The frozen original was overwritten.* A test hashes the frozen tree before and after.
8. *A long-running loop kept reading the day it started on.* The loop's provider is rebuilt when
   the marker grows.

## 8. Stated limits

- **The reader reads the newest basis only.** A companion row computed last week stands on last
  week's basis and is never recomputed (one look per key); a row computed today stands on
  today's. The replaced files and the vintage rows make any past basis recoverable; nothing reads
  them yet. Whether a replay must read as-of is R-F14L-1's ground and is not decided here.
- **The replaced files are never pruned.** About 41 MB a quarter at the measured rate, against
  1.8 TB free on the measured disk.
- **A reused ticker** (APC, section 5) is extended as found.
- **The 3 names the vendor serves nothing for** stay empty and are named by the companion as
  vendor gaps, as before.
- **The roster is a proxy** (the companion's own `PROXY`): the S&P 500 from Wikipedia stands in
  for the certified index.

## 9. Reconciliation, simulation and break test

**Code** (what ran): a one-off script with a constant end date. **Vault** (what was ruled): the
companion never fetches (CL-58 option (b)); the artifacts folder is append-only; aux producers
write under the aux data folder and freeze the originals (the 2026-10-19 pointer). **Research**:
keep what a fetch replaces. They agree once the producer is its own module and an aux feed. The
one disagreement is CL-811's wording, an imprecise document (section 1).

**Simulation.** No figure, threshold or policy of a decision path moves, so no Monte Carlo is
owed. The plants and twins are deterministic worlds on the shipped producer
(`tests/test_cl858_breadth_pit_feed.py`, 13 tests), and the shipped producer was then run against
the real vendor and publisher (section 5), which found one thing the worlds had not: the seed
marker was a `.json` file and the shipped reader read it as a price file. Fixed before this note.

**Break test before adopting.**

- Reused holdout, hindsight labels, small N, uncounted trials, cost differences: nothing is
  fitted, selected or priced.
- **A settled ruling it re-opens:** none. Option (b) is kept (the reader still never fetches).
  R-CL858-1 is the one reading of a ruling, raised.
- **An existing module it duplicates:** `tools/capability_inventory.py --check` on `breadth_pit`
  and `aux_feeds` returns the script, the companion and `aux_feeds`. `aux_feeds.produce_breadth`
  is the TRIN feed (constituent VOLUME, appended): a different series. This build registers with
  `aux_feeds` and re-implements none of it.
- **R-CL858-1 broken on the record:** the alternative, a separate scheduled job, was weighed. It
  would be a new scheduler entry (Hussain's, like every task cutover), a second place a feed can
  silently stop, and no liveness: the aux feeds' attempts are already recorded per sweep and
  retried after six hours. Against the default: a sweep's start now waits on one more producer
  (measured: 1,097 vendor requests on a quarter's catch-up; about 640 on an ordinary day).

**Agreement:** code, vault and research agree that the cache needs a producer, that the frozen
original must not be rewritten, and that a restated history is kept, not overwritten. They
DISAGREE in one place: CL-811's row says the roster after August is today's, and the code shows
it is August's; the build follows the code.

## 10. Dated addition, 2026-11-20, after the build: CL-917's first act, measured

The reused ticker of section 5 was logged through the door as CL-917 (vault cf6447ed). Its first
act is the count this note left unmeasured. Measured on the live tree's frozen cache, read only,
by `research/measure_cl917_reused_tickers.py`. Of the tickers the cached change log removes on or
after 2011-01-01 and that are not members again (318):

| Class | Count | Reading |
|---|---|---|
| The cached series BEGINS after the ticker's last removal | **36** | another listing under a reused symbol: not the departed company's prices |
| The series runs on more than 30 days after removal | 163 | the same company still trading outside the index, or a reused symbol; the cache alone cannot tell them apart |
| The series ends by the removal (within 30 days) | 103 | consistent with a delisting or acquisition |
| No prices | 2 | a vendor gap the companion already names |
| Member again later | 14 | left out of the count |

The 36, each with its last removal day and the first cached bar: ADT 2016-05-03 / 2018-01-19;
ALTR 2015-12-29 / 2017-11-01; APC 2019-08-09 / 2026-02-12; BEAM 2014-05-01 / 2020-02-06; BTU
2014-09-20 / 2017-04-03; CA 2018-11-06 / 2023-12-14; CAM 2016-04-04 / 2025-10-06; DNB 2017-04-05
/ 2020-07-01; DO 2016-09-30 / 2022-03-30; DTV 2015-07-29 / 2016-10-11; DV 2012-10-01 /
2021-04-21; EMC 2016-09-08 / 2023-05-15; FRX 2014-07-01 / 2021-01-15; INFO 2022-03-02 /
2024-10-10; LIFE 2014-01-24 / 2026-01-29; LLL 2019-07-01 / 2021-10-13; MI 2011-07-05 /
2015-11-25; MMI 2012-05-21 / 2013-10-31; MNK 2017-07-26 / 2022-10-27; MON 2018-06-07 /
2021-03-16; NE 2015-07-20 / 2021-06-09; NSM 2011-09-23 / 2012-03-08; PCL 2016-02-22 /
2025-08-01; PCS 2013-04-30 / 2025-08-01; PGN 2012-07-02 / 2014-07-21; PLL 2015-08-28 /
2017-11-07; POM 2016-03-30 / 2025-10-08; S 2013-07-08 / 2021-06-30; SAI 2013-09-20 /
2021-06-28; SE 2017-02-28 / 2017-10-20; SHLD 2012-09-05 / 2023-09-13; SLE 2012-06-29 /
2019-02-26; SPLS 2017-09-18 / 2026-01-16; STI 2019-12-09 / 2022-05-02; TE 2016-07-01 /
2020-01-10; WFR 2011-12-16 / 2014-07-15.

**What this corrects in section 5 and section 8.** Both said no figure moves today. That was
argued from APC alone, whose reused series is too short to enter any window. It does not hold
for the 36: a companion window that starts while such a ticker was a member and ends after its
reused series has enough bars averages the other listing's returns under the departed member's
name, and takes the delisting haircut on the other listing's last bar. ADT is the plain case:
a member until 2016-05-03, cached from 2018-01-19 with 2,159 bars. And for all 36 the departed
company's OWN bars are missing, which is a vendor gap that reads as served. Not measured here:
how far this moves the NOW minus point-in-time figures F199 measured at bc727ede (+0.13 to +0.15
Sharpe on the four trend families); that is CL-917's second act and it bears on a ruled
measurement, so it goes to amos-assistant with this count. The step skipped when I wrote "no
figure moves" was R4 clause (c): one measured name explained one name, not the class.

## 11. Dated addition, 2026-11-20: CL-917's second act, measured. The ruled figures do not move

Asked by amos-assistant: how far do the reused series move F199's figures at bc727ede? Measured,
read only, by `research/measure_cl917_effect_on_f199.py`, which runs F199's OWN measurement
(`research/measure_f199_cl58_survivorship.py`: its loader, `measure`, `analyse`, seed 20261118,
5,000 draws) twice over the live tree's frozen cache. Record: the CL-917 run file under the
artifacts folder (`cl917_reused_tickers`, run1).

- **AS_MEASURED reproduces F199's record exactly** (every family's NOW minus PIT equal to
  `artifacts/f199_cl58_survivorship/run1.json` within 1e-12).
- **28 of the 36 reused series are long enough to be loaded** (F199's loader needs more than the
  warm-up). They enter a point-in-time roster in 7 name-windows only: 4 at 2014-01-02 (2 of them
  counted ALIVE), 2 at 2016-01-04 (both ALIVE), 1 at 2018-01-02, none at 2020-01-02. Roster sizes
  with them out: 472, 484, 496, 502 (476, 486, 497, 502 as measured).
- **With the reused series taken out, at the decision delta of -0.30:**

| Family | NOW minus PIT, as measured | reused out | move | ALIVE minus PIT, as measured | reused out | move | H1 |
|---|---|---|---|---|---|---|---|
| stretch_reversion | +0.0607 | +0.0583 | -0.0024 | +0.0149 | +0.0152 | +0.0003 | NOT MATERIAL, unchanged |
| breakout | +0.1275 | +0.1261 | -0.0013 | +0.0413 | +0.0406 | -0.0008 | NOT MATERIAL, unchanged |
| ma_cross | +0.1439 | +0.1444 | +0.0004 | +0.0520 | +0.0528 | +0.0008 | NOT MATERIAL, unchanged |
| rsi_reversion | +0.0775 | +0.0749 | -0.0027 | +0.0225 | +0.0222 | -0.0003 | NOT MATERIAL, unchanged |
| ma_crossover | +0.1390 | +0.1388 | -0.0002 | +0.0530 | +0.0517 | -0.0013 | NOT MATERIAL, unchanged |
| ts_momentum | +0.1499 | +0.1476 | -0.0023 | +0.0519 | +0.0507 | -0.0012 | NOT MATERIAL, unchanged |

**Reading.** The largest move is 0.0027 Sharpe against a pre-registered bar of 0.10, and no H1
reading changes. The +0.13 to +0.15 on the four trend families stands as F199 measured it. So
section 10's "may be moved by it" is now answered for the ruled measurement: it is not, at the
third decimal.

**What this does NOT show, stated so it cannot read as an all-clear.** Taking the wrong series
out is not putting the right ones in. For all 36 tickers the departed company's own bars are
still absent, so those members are missing from every point-in-time average (4 of 476 at
2014-01-02, falling to none by 2020). Departed names are the ones a survivorship correction
exists for; whether their true returns would move the figure cannot be measured from this
cache, because the vendor does not serve them under these symbols. And the companion on a LIVE
window (CL-858's producer) reads rosters from later dates than F199's four, where a reused series
has more bars: not measured here. Both are CL-917's remaining scope, and the fix shape is an ask
through amos-assistant, not a build taken here.
