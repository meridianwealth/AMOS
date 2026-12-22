# R-CL1517: the venue session calendar answers a past year with today's holiday rules

Session A5, worktree wt-A5, 2026-12-22. F14-VENDOR-FETCH-AND-TIME hand #19, dispatched from batch
B-2026-12-22c (Hussain, 2026-12-22: "do"). The cluster's other seven rows are DONE on its fold note
(A10, addendum 1773); CL-1517 is the one open row, logged by A8 under addendum 1855 (vault 6fab7bcc).
Built on b4d35790.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/session_calendar.py`
`us_market_holidays` returns `_observed(_dt.date(year, 6, 19))  # Juneteenth` for every year, and
`uk_market_holidays` returns `_nth_weekday(year, 5, 0, 1)  # Early May bank holiday` and
`_observed(_dt.date(year, 12, 25))  # Christmas Day` for every year. Its docstring: *"The holiday RULES
(fixed dates, nth-weekday) are the published US market holidays"*, with no year scope.

1. Our own data. **This is the step that answers.** `research/measure_cl1517_drops_by_date.py` on the
   live daily caches (read-only, shared-read door), output
   `research/data/R-CL1517/drops_by_date_before.json`: `off_session` drops 17,806 US bars on 41 dates,
   every one a pre-2022 Juneteenth or a 1990-1997 MLK Day (plus one Labor Day 2003 bar); 208 TSX bars, 142
   of them pre-2008 Family Days; 293 LSE bars, among them the displaced Mondays of 1995, 2002, 2012, 2020
   and 2022 and the Fridays before a Saturday Christmas (1993, 1999, 2004, 2010, 2021).
2. The docstring states no year scope, and `KNOWN_GAPS` names Good Friday and ad-hoc closures only. Silence
   on dating is not an explanation (clause b).
3. Provenance. The rules are cited as published, which they are for 2026; the provenance has no scope
   before that.
4. Consumers. `forward_series.off_session` (forward path; creation since 58db875e with `holidays=False`),
   `research/intraday_session.py`, `execution/order_session.py` (today only), and
   `research/rule_library.expiry_of`, whose docstring says *"Juneteenth since 2022"*. That is a
   contradiction between two owners (clause a): the expiry rule assumes a dated calendar and reads an undated
   one, so HEAD moves ten pre-2022 June expiries a day early (1992, 1993, 1998, 1999, 2004, 2009, 2010,
   2015, 2020, 2021). `opex_week` is a live creation shape (`scripts/loop_background.py:844`).
5. The store: step 1.
6. The ledger: addendum 1855 logged the row and left `LIMIT CL-1517`: *"the holiday leg is not applied at
   creation until the calendar is dated."*

## Check what exists (S3)

- `tools/capability_inventory.py --check holiday`: 17 modules; the calendar is
  `runtime/session_calendar.py`. No dated table exists anywhere. `rule_library.good_friday` exists (an
  Easter computus); Good Friday stays a declared gap here, not part of this row.
- `_sub_monday`, `_xmas_substitute`, `_boxing_substitute` already exist in the module (TSX/ASX); the UK
  rules now reuse them instead of `_observed` plus a private `_boxing`.

## Differential

- **G1, a few wrong dates.** Patch Juneteenth's first year. Evidence against G1 alone: the census shows
  four independent families of wrong dates (US first years, a UK substitute direction, UK proclamations, TSX
  first year). A one-line patch leaves three.
- **G2, the calendar has no notion of a rule's period.** Every rule is undated, and the UK's proclaimed
  departures have nowhere to live. Evidence for G2: every wrong date in the census is a rule applied outside
  its period, or a proclaimed day with no table; none is a wrong 2026 date (twins below).
- **G3, the vendor's history is wrong, not the calendar.** Evidence against: the dropped dates are the
  exact days the sources say the venue TRADED (FINRA 96-90: open 20 January 1997).

## Gap (R3)

**What is missing:** a holiday rule's period of force, and the UK's proclaimed moves and one-off days.

**What the system does today in its absence:** it reads every pre-2022 Juneteenth, every pre-1998 MLK Day,
every pre-2008 Family Day, five displaced UK bank holidays and five Fridays before a Saturday Christmas as
closed; it misses six proclaimed UK closures; it shifts ten June option expiries; and the creation loop
cannot apply the holiday leg at all (1855 LIMIT).

**What the mechanism does that the check does not require.** The row asks that past-year sessions stop
reading closed. The build gives every dated rule a first year AND its primary source in a table a test
reads (`HOLIDAY_RULE_YEARS`, `UK_PROCLAIMED`, `UK_DISPLACED`), adds the proclaimed closures the census did
not ask for (1999-12-31, 2011-04-29, 2022-09-19, 2023-05-08 and the jubilee days), corrects NYSE's
Saturday New Year (Rule 7.2's accounting-period exception), states each venue's undated remainder in its
`KNOWN_GAPS`, and applies the holiday leg at creation, which closes 1855's LIMIT.

## Classification

Engineering ("no" in Needs-a-ruling). Not money, a venue order, the universe or compliance. No NEW number:
every date is a published fact with its source in the code. The creation holiday leg carries CL-1113's
ruled rule (drop a close dated on a closed day; the return across the gap carries the move), as 1855 did
for the weekday leg. Not an append-only rewrite.

## Pre-mortem

Assume this failed in a month. Why?

- **A future proclamation is missed** (a new one-off bank holiday). The table is dated and sourced; a
  missing future day reads OPEN, which deletes nothing (no bar is dated on it). Stated in `KNOWN_GAPS_UK`.
- **A dated rule is applied to a year before the estate's history wrongly.** Before a rule's first year
  the rule is simply absent: the calendar reads OPEN, the conservative side for every cutting reader.
- **The creation holiday leg deletes a real session.** Measured: after the build the remaining non-FX drops
  are 406 bars, 351 of them a close equal to the bar before (vendor fill on a closed day,
  `research/data/R-CL1517/flat_drops_after.json`); the other 55 are priced bars dated on days the sources say
  the venue was closed (AZN.LSE and DPLM.LSE 1990s bank holidays, five TSX bars on 28 December 1993, the Boxing
  Day substitute). None is dated on a day any source lists as traded.
- **The live path changes.** 2026 and 2027 calendars are unchanged (twins pin the full 2026 US and UK sets).

## Research (graded)

Research leg run 2026-12-22 (research-leg agent, pages read in full). A/B/C per addendum 411.

| Grade | Fact | Source (what it sells) | Reading |
|---|---|---|---|
| A | NYSE closed MLK Day from 1998, open 1997 | FINRA Notice 97-93 (https://www.finra.org/rules-guidance/notices/97-93), 96-90 (https://www.finra.org/rules-guidance/notices/96-90); SEC release 97-45 | "will be closed on Monday, January 19, 1998"; "On January 20, 1997 ... will be open for trading" |
| A | Juneteenth added to NYSE Rule 7.2 | SR-NYSE-2021-54, Federal Register 2021-10-05 (https://www.govinfo.gov/content/pkg/FR-2021-10-05/html/2021-21742.htm) | operative on filing 2021-09-30; first closure 20 June 2022 follows from the rule (Sunday the 19th) |
| A | Saturday holiday: no Friday closure at a yearly accounting period end | same filing, footnote 6; NYSE hours page (https://www.nyse.com/markets/hours-calendars) | "an exception ... such as the ending of a monthly or yearly accounting period"; "Because the holiday falls on Saturday, January 1, 2028, no New Year's Day holiday is observed" |
| A | Early May bank holiday from 1978 | Hansard 28 July 1977 (https://api.parliament.uk/historic-hansard/written-answers/1977/jul/28/may-day) | "Monday 1st May in 1978" |
| A | 1995 move to 8 May | Hansard 12 July 1994 | "for 1995 only ... to the second Monday, 8 May" |
| A | 2020 move to 8 May | gov.uk news (https://www.gov.uk/government/news/2020-may-bank-holiday-will-be-moved-to-mark-75th-anniversary-of-ve-day) | "from Monday 4 May to Friday 8 May" |
| A | 2002, 2012 Spring moves and jubilee days | London Gazette proclamations L-56043-1001, L-59806-1377705 | "Tuesday, the fourth day of June in the year 2002"; "Monday the fourth ... and Tuesday the fifth day of June in the year 2012" |
| A | 2022 Spring move, Platinum Jubilee, 19 Sept 2022, 8 May 2023 | gov.uk bank-holidays.json (https://www.gov.uk/bank-holidays.json) | dated entries 2022-06-02, 2022-06-03, 2022-09-19, 2023-05-08 |
| A | 31 Dec 1999, 29 Apr 2011 | Hansard 3 June 1998; Gazette L-59637-1268656 | one-off bank holidays |
| A | UK substitute is the following weekday | gov.uk bank holidays; Banking and Financial Dealings Act 1971 Sch. 1 (https://www.legislation.gov.uk/ukpga/1971/80/schedule/1) | "normally the following Monday"; feed: 2021-12-27, 2021-12-28 |
| A content, secondary copy | TSX closed Family Day from 2008 | TSX Group release 30 Oct 2007 (reprint, mondovisione.com) | "will be closed for Family Day on Monday February 18, 2008" |
| B | **The other way / cross-check:** `exchange_calendars` (github.com/gerrymanoim/exchange_calendars, us_holidays.py, xlon, xtse, xasx) | open-source library, sells nothing | agrees on every date above; differs only by adding pre-1971 US forms, which this build declares as a gap rather than models |

No source argues for an undated calendar; the one independent encoding (B) dates every rule the same way.
Decided on A; the B source shaped the Saturday New Year reading. Not used: LSE trading on 24 December 2010
and 2021 has no primary source read (the LSE page covers 2026-29); it rests on the general Christmas Eve
half-day rule (B) and on the gov.uk feed placing 2021's substitutes on 27 and 28 December (A).

## Reconciliation

The code (undated rules) disagreed with the research (every rule has a first year) and with the vault row
(CL-1517). Why: an **unbuilt intent**. The calendar was written for live sessions (J1, today's date), where
undated rules are right; its readers later extended to history (off_session, expiry_of) without the
calendar gaining a period. `rule_library.expiry_of` already assumed the dated reading ("since 2022"), the
stale document being its own docstring's premise.

## Own measurement (measured on this tree, 2026-12-22)

Derived from data, the live daily caches read-only through the shared-read door, a census of every non-FX
daily cache: before `research/data/R-CL1517/drops_by_date_before.json`, after
`research/data/R-CL1517/drops_by_date_after.json`, fill classification
`research/data/R-CL1517/flat_drops_after.json` (`research/measure_cl1517_flat_drops.py`).

| Venue | drops before | after | after, repeated close |
|---|---|---|---|
| US | 17,806 | 1 | 1 |
| TSX | 208 | 66 | 61 |
| LSE | 293 | 277 | 227 |
| ASX | 62 | 62 | 62 |

LSE gains 33 drops, all on proclaimed or substitute days (1993-12-27, 1994-01-03, 1995-05-08, 1999-12-27,
1999-12-31, 2000-01-03, 2002-06-03, 2002-06-04, 2004-12-27, 2005-01-03, 2011-04-29), and loses 49 on traded
days. ASX's 2015-12-28 (5 bars, all repeated closes) is the Boxing Day substitute (C source and the B
library agree); unchanged.

## Simulation

**Simulation leg (planted run):** tests/test_cl1517_dated_holidays.py

No threshold or policy moves; the dates are published facts. The simulation leg is the plant file
`tests/test_cl1517_dated_holidays.py`: 10 plants RED on b4d35790, 6 twins GREEN
(`research/data/R-CL1517/plants_on_b4d35790.txt`), and the census above, which covers every scenario the
research named (each dated rule, each proclamation, the substitute direction).

## Break-test before adopting

- **Reused holdout:** creation series for US, LSE and TSX names lose a few closed-day bars; count-based
  holdout boundaries can move for cells whose history holds them. A re-judged cell is a new trial on a new
  series fingerprint (`series/fingerprint.py`), recorded, never silently reused, as under 1855.
- **Hindsight labels:** none; each rule's first year is from the source of its time.
- **Small N:** a census.
- **Uncounted trials:** none.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It completes CL-1483's wiring under CL-1113's ruled rule.
- **An existing module it duplicates:** none; reuses the module's own substitute helpers.

## Triangulation

**Agreement:** the code reading (no rule carries a period), the store census (every wrong drop is a rule
outside its period or a missing proclamation) and the research (A sources date every rule; the B library
dates them identically) agree. They disagree on nothing measured; the one residue is the 55 priced bars on
closed days, a vendor dating question for old LSE/TSX history, not a calendar one.

## Limits

- Pre-1971 US forms, pre-1974 UK New Year, 1977/1981 UK proclamations and past ad-hoc US closures are not
  modelled (declared in `KNOWN_GAPS`, `KNOWN_GAPS_UK`); none falls in a cache's history except ad-hoc
  closures, on which no bar is dated.
- TSX and ASX rules other than Family Day are undated (declared).
- Good Friday stays a declared gap.
