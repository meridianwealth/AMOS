# R-F357: S1's book input records (CL-1502 dated equity, CL-1503 the comparator close's age)

Session A15, worktree wt-A15, F357-S1-BOOK-INPUT-RECORDS, 2026-12-24. Dispatched from batch B-2026-12-22c
(Hussain, 2026-12-22: "do"). Both rows are residuals of F53 hand #7 part 2 (ledger addendum 1838, session A1).

**The two rows.**
- CL-1502 (eng, no ruling): `scripts/t2_live_run.py` overwrites `data/tester/t2_status.json` each run, so no
  dated record of the venue books' GBP equity exists. S1-6 (`milestone_score.read_continuation`) can only price
  S1-1's window at the capital of the snapshot's day, and since addendum 1838 it says so. This is a build.
- CL-1503 (ruling cell **YES**): `s42_instruments._close_on_or_before` carries a comparator's last close forward
  with no age limit, so a comparator that stops updating reads 0 a period while the leg keeps marking, and the
  leg's own drift reads as excess over buy-and-hold. The row says an age limit is a new number in a decision
  path, so the bound is Hussain's. **This note is the four steps for R-CL1503-1.**

**The question put to the sitting (R-CL1503-1).** When is a comparator close too old to stand for the leg's
own bar date, and what does S1-1 do with a leg-date whose comparator close is too old?

**Four-step: complete** (results in section 5)

## 1. Step 1: each option broken alone on our stores

Measured 2026-12-24 by session A15, read-only, on the live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`
(stores at run day 2026-12-24) through the shipped readers (`milestone_score._closes`, `_scored_symbol`,
`forward_exposure.bar_path`, `bar_returns`, `forward_holds.voided`). Scripts and outputs are committed:
`research/data/R-CL1503/measure_stale.py` -> `measure_stale_2026-12-24.json`, and
`research/data/R-CL1503/measure_gaps.py` -> `measure_gaps_2026-12-24.json`.

What the stores hold: 47 non-void legs book a return, every one a single instrument (no basket leg), 2,197 leg
bar intervals in all. Longest gap between consecutive comparator closes inside a leg's own bar span (calendar
days): 1 day on 1 leg, 3 days on 43 legs (a weekend), 4 days on 2 legs (S-BG-0238, S-BG-0239, AMD.US:
Thanksgiving), 5 days on 1 leg (S-BG-10385, 009150.KO: the Chuseok holidays). Longest gap between a leg's own
consecutive bar dates: 9 days on S-BG-0238 and S-BG-0239, 5 on S-BG-10385, 3 on 43 legs, 1 on 1.

**O1. Keep the carry: no age limit (today's code).** Broken by the fault itself. Re-run here through the
shipped `leg_comparator_returns` and `book_series` at HEAD 382329c5 (`research/data/R-CL1503/fixture_frozen.py`,
output `fixture_frozen_HEAD_382329c5.txt`): a hold leg marking +0.4% a day over 11 book dates, its comparator
frozen after 2026-11-19, reads a comparator return of 0.0 on 8 dates and a mean excess of +0.002909 a period,
where a hold must read 0 (it reads +0.000000 with the live comparator). `book_gaps` returns `{}`: the date is
not missing, so CL-1337's refusal does not see it. CL-1337's own depth audit (F3) found the same, +0.007778 on
its own fixture. On today's stores O1 is
harmless only because no feed has stopped (`measure_stale`: 0 of 2,197 intervals carried); that is the absence
of the event, never a bound on its effect (R4 clause (c)).

**O2. A fixed calendar age limit of k days.** A new number in a decision path. Broken on the real calendars:
k = 3 (a weekend) refuses true closes on 3 legs (AMD.US over Thanksgiving, 4 days; 009150.KO over Chuseok,
5 days); k = 5 passes today's stores but is chosen from them, and a longer holiday (a Lunar New Year week on a
KO or CN listing, a venue's multi-day closure) breaks it again. Any k also means different things on a 7-day
crypto calendar and a 5-day equity calendar: a k that suits one is either loose or wrong for the other. And a
k reads the CLOSE's age against the bar date, not against the leg's previous bar, so on S-BG-0238's 9-day bar
interval a close 4 days old passes a k = 5 limit while the comparator return it yields covers a different span
from the leg's. O2 is a number that has to be re-chosen per calendar.

**O3. Freshness by the leg's own interval: a close counts only when it is dated inside the leg's own bar
interval.** For the return dated d whose previous bar is p, the comparator's close(<= d) must be dated after p,
and close(<= p) after the bar before p (the first bar has no earlier bar, so its close is taken as dated). A
close that fails is NOT a zero: the leg-date leaves the comparator. No new number: the bound is the leg's own
calendar, read from its own bar path. Broken against the stores: refuses 0 of 2,197 intervals today
(`measure_stale`), so it moves no reading now. Broken against the calendars: a 9-day bar interval with daily
closes inside it passes (the close nearest d is inside), a holiday with no close and no bar passes (neither side
moved), and a holiday on which the leg's bar path marks a date the venue had no close for is refused, which is
right: the comparator has no price for that date. Where it would fail: if a leg's bar path were ever on a
different calendar from its comparator (a leg marked every calendar day against a 5-day equity series) it would
refuse every weekend. Measured: no such leg exists (0 carried), and a leg is compared only against its own
instruments, so the calendars agree by construction unless a feed stops. The first-bar exemption is a residual:
a comparator stale at the leg's first bar is not seen. It costs one interval per leg.

**O4. What a too-old close does: leave the leg-date out and record it (refusal through CL-1337) versus drop it
silently.** The silent drop is the defect CL-1337 already fixed for a missing close (a losing leg whose
comparator vanished left the book: 1,762 of 2,000 planted windows turned NOT_MET into MET). So a too-old close
must reach `book_gaps` exactly as a missing one does, and the window it touches reads PARTIAL with the leg-date
named. Broken: a vendor whose feed stops on one leg holds every later window UNMEASURED until the feed is
repaired. That is the cost; the reading names the leg-date, so the repair is at the feed (the same mitigation
CL-1337 carries). O4 is not a separate option from O2 or O3; it is how either one acts.

## 2. Step 2: the sources, graded and quoted from full text

Fetched 2026-12-24 by a research leg for session A15. A source is used only where its text was read; each quote
is a fetch-tool excerpt of the page read, not checked against a second copy. Every source on the stale-price
bias was refused by its host (NBER 403, MIT DSpace 429, S&P DJI 403, Nasdaq 403) or arrived as a PDF this
environment cannot read. Each is marked NOT USED, and the full texts are asked of Hussain through amos-assistant
(addendum 1833).

| # | Source | Grade | Read | Used for |
|---|---|---|---|---|
| S1 | 17 CFR 275.204-2(a)(16) and (e)(3)(i), SEC Advisers Act books-and-records rule, Cornell LII copy, https://www.law.cornell.edu/cfr/text/17/275.204-2 | A (primary regulation) | full text of the paragraphs | CL-1502 |
| S2 | CFA Institute, GIPS 2020 Standards for Firms, as reproduced in the GIPS Standards Handbook for Firms, https://www.gipsstandards.org/standards/gips-standards-for-firms/gips-standards-handbook-for-firms/ (CFA Institute owns GIPS and sells its education and the CIPM credential) | A (primary standard) | provisions 1.A.25, 2.A.9, 2.A.10, 2.A.19, 2.A.21, 2.A.23, 2.A.24 in full, with their discussion; Section 3 onward and the glossary not read | CL-1502; CL-1503 (argues the other way) |
| S3 | Getmansky, Lo & Makarov (2004), J. Financial Economics 74, 529-609 (NBER w9571) | A if read | NOT USED: refused (NBER 403, DSpace 429); the ECB copy did not extract | — |
| S4 | Lo & MacKinlay (1990), J. Econometrics 45 (NBER w2960) | A if read | NOT USED this run: refused (403, 429); `research/R-CL410-series-clock.md` quotes it from an earlier run | — |
| S5 | Scholes & Williams (1977), J. Financial Economics | A if read | NOT USED: paywalled, not reached | — |
| S6 | S&P DJI Index Mathematics; MSCI Index Calculation Methodology; FTSE Russell halts and market closures policy; Nasdaq calculation manual (each sells its indices) | B if read | NOT USED: 403 or unreadable PDF, already listed NOT USED in `research/R-CL1484-1-withholding-basis-across-stages.md` | — |

**S1, the record a past figure needs.** (a)(16): "All accounts, books, internal working papers, and any other
records or documents that are necessary to form the basis for or demonstrate the calculation of any performance
or rate of return of any or all managed accounts, portfolios ..."; the safe harbour is "the retention of all
account statements, if they reflect all debits, credits, and other transactions in a client's or investor's
account for the period of the statement, and all worksheets necessary to demonstrate the calculation of the
performance or rate of return". (e)(3)(i): "Books and records required to be made under the provisions of
paragraphs (a)(11) and (a)(16) of this rule shall be maintained" (five years, per the rest of the paragraph).
Scope: it binds an SEC-registered adviser's disseminated performance, not an internal gate, and it never names
capital or a valuation date; that a DATED capital figure is required is our inference from "demonstrate the
calculation". It shapes CL-1502; it does not bind it.

**S2, recalculation and dated values.** 1.A.25: "All data and information necessary to support all items
included in GIPS COMPOSITE REPORTS, GIPS POOLED FUND REPORTS, ... MUST be captured, maintained, and available
within a reasonable time frame, for all periods presented in these reports and advertisements." Its discussion:
"Firms must maintain records to be able to recalculate their performance history", naming "portfolio
statements, including positions and valuations". 2.A.10: "Any accrued income MUST be included in the beginning
and ending PORTFOLIO values when performance is calculated." 2.A.23: valuation "At least monthly.", "As of the
calendar month end or the last business day of the month.", "On the date of all LARGE CASH FLOWS." Scope: GIPS
reports, not an internal exit gate; "Each firm must determine for itself which records must be maintained."
What it settles for CL-1502: a figure priced on a value must be recomputable from a value kept AS OF the
period's own date; an overwritten snapshot is not one.

**S2, the side that argues for the carry (CL-1503).** 2.A.21: "If the FIRM uses the last available historical
price or preliminary, estimated value as FAIR VALUE, the FIRM MUST: Consider it to be the best approximation of
the current FAIR VALUE. Assess the difference between the approximation and final value and the effect on
COMPOSITE or POOLED FUND assets, TOTAL FIRM ASSETS, and performance, and also make any adjustments when the final
value is received." Discussion: "Firms must define the use of the last available historical price ... in their
composite-specific and/or pooled fund-specific fair valuation policies", and "If differences between the
estimated and final values are consistently material, the firm should reassess whether it is proper to continue
to use the estimates of fair value." So a standard that is A on its own ground ACCEPTS a carried price, under
three conditions: it is a written policy, it is the best approximation available, and it is reconciled when the
true value arrives. Scope: a portfolio's own holdings (mostly private-market ones), not a benchmark series; it
sets no numeric age.

**What the sources say about an age limit.** None read states a numeric age for a carried price. The one
standard read ties valuation to the CALENDAR (2.A.23: month end, last business day, the date of a large cash
flow) and leaves the carry to a written policy reconciled against the final value (2.A.21). The literature
that would size the stale-price bias (S3-S5) was not read, so no figure for it is cited here.

**Graded leg:** S1 and S2 read in full for the provisions quoted (A); S3, S4, S5 and S6 NOT USED.

## 3. Step 3: the options refined, and the recommendation

**Reconciled.** The code (what runs) carries any close forward as a measured return; the record (what was ruled)
names the carry a defect in CL-1337's row and CL-1503's, and says a bound is Hussain's; the one standard read
(S2) accepts a carried price only as a WRITTEN policy that is reconciled when the true value arrives, and ties
valuation to the calendar, not to an age in days. They disagree on the code only because the code has no policy
at all: the carry is an artefact of `bisect` returning the newest key, not a choice anyone made.

**Refined.**
- O1 is dropped: it is the fault, reproduced in step 1, and S2 does not cover it (no policy, no reconciliation).
- O2 is dropped: any k is chosen a priori and step 1 broke k = 3 on two real calendars; a k loose enough for a KO
  holiday week lets a crypto comparator go stale for that long on a 7-day calendar.
- **O3' (refined O3).** A comparator close counts for the leg's bar date d only when it is dated after the leg's
  previous bar p: the close(<= d) must lie in (p, d]. A close that does not is a STALE comparator for that
  leg-date. The bound is the leg's own bar calendar, read from its own bar path: this is S2 2.A.23's
  calendar-tied valuation applied to the comparator, and no number is introduced. The leg's first bar has no
  previous bar and is taken as dated (one interval per leg, stated as a limit).
- **O4' (how it acts).** A stale leg-date leaves the comparator exactly as a missing one does, so `book_gaps`
  records it and the window it touches reads PARTIAL with the leg-date named (CL-1337's route, no new refusal
  path). `book_gaps` says WHY per leg-date (no close, or a stale close dated X), so the repair goes to the feed.
- **The reconciliation S2 asks for is automatic.** The comparator is recomputed from the cached series on every
  scoring run, so when a late close lands in the cache the leg-date stops being stale and the window re-reads.
  Nothing is overwritten and no stale reading is kept.

**Recommendation: O3' with O4'.** Reason: it closes the gap the row names (a stale comparator read as a measured
zero) with the leg's own calendar as the bound, so it adds no number to a decision path; on today's stores it
refuses 0 of 2,197 intervals (step 1), so no reading moves now; and when a feed does stop, the window is held
PARTIAL by name instead of reading the leg's drift as excess. What it costs: a stopped feed holds S1-1 (and S1-5,
S1-6, which read the same windows) PARTIAL until the feed is repaired; CL-1337 already accepted that cost for a
missing close. Hussain's call is whether "the leg's own bar interval" is the bound, or whether he wants a number.

**CL-1502 (eng, no ruling, recorded here for one note).** The build is a dated, append-only record of each
venue book's GBP equity, one row per venue per T2 run (`data/tester/venue_equity.jsonl`, written by
`scripts/t2_live_run.py` beside the snapshot), and `read_continuation` reads the newest row dated INSIDE the
window (`w.start <= as_of <= w.end`) for every venue in the book; with none it falls back to the snapshot and
says so, as today. S1 and S2 both say a past figure must be recomputable from a value kept as of its own date.
The alternative, recomputing `venue_book.read_book` at `w.end`, was broken: it needs that day's marks and fx and
reads the repository's live stores, not the scorer's root (CL-1502's own measurement), so it cannot reproduce a
past reading from the scorer's stores.

## 4. Pre-registration of the R-CL1503-1 gate (2026-12-24, A15; before the gate exists)

**Gate:** `scripts/mc_cl1503_comparator_fresh.py`, committed alone after this section, record
`artifacts/mc_cl1503_comparator_fresh.json`. Seeds: fixed 1503 and 20261224, a fresh third passed as `--seed`
and recorded. Per seed: 2,000 healthy worlds and 2,000 planted worlds.

**Worlds.** 10 single-instrument legs, 63 book dates past the window start, each leg on one of two calendars
chosen at random: a 7-day calendar (crypto) or a 5-day calendar (equity) with 0 to 3 closures of 1 to 5 trading
days, on which the venue has neither a close nor a leg bar. A third of the equity legs also skip bars (a leg bar
gap of up to 9 days) while their instrument keeps a daily close, as S-BG-0238 does on our stores. Each leg is a
HOLD: its return over its own bar interval is its instrument's return, so the true excess is exactly 0 on every
leg-date. Prices are a lognormal walk, daily sigma 0.01, drift drawn per leg in [-0.004, +0.004].
PLANTED worlds are healthy worlds in which one leg's comparator series STOPS at a bar drawn uniformly inside the
window while its bar path keeps marking from the true prices.

**Arms**, each a pure function from (bar dates, closes) to the comparator, scored through the SHIPPED
`s42_instruments.book_series` and `book_gaps`: O1 (today's `leg_comparator_returns`); O2 with k = 3 calendar
days; O3' (step 3: close(<= d) must be dated after the leg's previous bar, else the leg-date leaves the
comparator).

**Hypotheses** (each over all seeds; a hypothesis fails on any seed that fails it):
- H1 (red, O1): in planted worlds `book_gaps` is empty in at least 99% of worlds, i.e. the stale comparator is not
  recorded.
- H2 (green, O3'): in planted worlds every leg-date after the stop is in `book_gaps`, in 100% of worlds, and the
  book's mean excess over the dates the book keeps is 0 to 1e-12 (the hold is read as a hold).
- H3 (green, O3'): in healthy worlds `book_gaps` is empty in 100% of worlds (no false refusal on holidays, on
  either calendar, or on leg bar gaps longer than the close gaps).
- H4 (red, O2 k = 3): in healthy worlds `book_gaps` is non-empty in at least 1% of worlds (a fixed k refuses
  true holiday closes).
Thresholds 99%, 100%, 1% and 1e-12 are chosen a priori: 100% where the claim is "every", 99% and 1% as the
floor for "almost always" and "happens at all" over 2,000 worlds; 1e-12 is float tolerance.

**What would count against the recommendation.** H2 or H3 failing on any seed. A pass on H1 and H4 only says the
two dropped options break as step 1 found.

**Scenario coverage, checked after the run:** the research covered a feed that stops (H2), holidays and
calendar mismatch (H3, H4), and a carried price under a reconciled policy (S2 2.A.21): the reconciliation is
not simulated, it is a property of recomputing from the cache, and is pinned by a test of the build.

## 5. Results of the R-CL1503-1 gate (pre-registration c4d9c29f, gate 38234ec7, 2026-12-24)

Run by session A15 on the committed gate, seeds 1503 and 20261224 (fixed) and 31415 (fresh), 2,000 healthy and
2,000 planted worlds each. Record `artifacts/mc_cl1503_comparator_fresh.json`; console
`research/data/R-CL1503/gate_run1.txt`.

| Seed | H1 (O1 unrecorded) | H2 (O3' names all, excess 0) | H3 (O3' healthy refused) | H4 (O2 k=3 healthy refused) |
|---|---|---|---|---|
| 1503 | HOLDS, 2,000 of 2,000 | HOLDS, 2,000 of 2,000, 0.0 | HOLDS, 0 | FAILS, 0 |
| 20261224 | HOLDS, 2,000 of 2,000 | HOLDS, 2,000 of 2,000, 0.0 | HOLDS, 0 | FAILS, 0 |
| 31415 | HOLDS, 2,000 of 2,000 | HOLDS, 2,000 of 2,000, 0.0 | HOLDS, 0 | FAILS, 0 |

O1's largest |mean excess| on a planted hold book: 0.00090, 0.00112, 0.00128 a period (where it must be 0), and
`book_gaps` empty in every planted world. O3' named every stale leg-date in every planted world, read every
hold book at exactly 0, and refused no healthy world on either calendar, over closures of 1 to 5 trading days
or leg bar gaps up to 9 days.

**H4 fails, and that is a finding against step 1, not against the recommendation.** Step 1 broke O2 by the
longest gap BETWEEN comparator closes (4 days for AMD.US, 5 for 009150.KO). That is not what an age limit reads:
it reads the age of close(<= d) at the bar date d, and on a healthy leg the instrument has a close ON each bar
date, so the age is 0 whatever the holiday. So a k = 3 limit refuses no healthy world here (0 of 2,000 on every
seed), and step 1's holiday argument against O2 was wrong. *(Dated correction to section 1's O2 paragraph,
2026-12-24, A15: its "k = 3 refuses true closes on 3 legs" is retracted; the gate's H4 is the evidence. Section 1
is not rewritten.)* What the gate does show against O2 is in the planted worlds: a k-day limit reads the first k
days after a feed stops as measured returns, so only 18, 13 and 12 of 2,000 planted worlds had every stale
leg-date named, and 63, 50 and 52 recorded nothing at all; its largest |mean excess| was 0.00031, 0.00022,
0.00022 a period. O2 is broken by the fault itself, more slowly than O1, and still adds a number.

**Scenario coverage, checked after the run:** a stopped feed (planted), holidays on a 5-day calendar, a 7-day
calendar, and leg bar gaps over daily closes (healthy) were all covered. Not simulated: a leg whose bar path is
on a different calendar from its own instrument (none on our stores, step 1), a basket leg (none on our stores),
and S2's reconciliation, which is a property of recomputing from the cache and is pinned by the build's tests.

**The recommendation stands: O3' with O4'.** No step changed it: O1 and O2 both fail on the planted fault, O3'
passes both arms of its claim, and the step-1 error concerned a reason for dropping O2 that the gate replaced
with a stronger one.

**Agreement:** the code (O1 carries a stale close as a measured zero, reproduced on HEAD), the stores (0 of 2,197
intervals stale today, every leg on its own calendar) and the sources (S2: a carried price only under a written,
reconciled, calendar-tied policy) agree on O3'. They DISAGREE in one place: step 1's reading of the calendars
against O2, which the gate overturned (H4).

**Simulation leg:** scripts/mc_cl1503_comparator_fresh.py

**Graded rows in R-24 form** (the read sources of section 2's table, grade first; the unread ones stay in
section 2):

| Grade | Source | Read |
|---|---|---|
| A | 17 CFR 275.204-2(a)(16), (e)(3)(i), Cornell LII copy | the paragraphs quoted, in full |
| A | GIPS 2020 Standards for Firms 1.A.25, 2.A.10, 2.A.21, 2.A.23, 2.A.24, in the GIPS Handbook for Firms | the provisions quoted and their discussion, in full |

*Dated addition, 2026-12-24 (A15), after the results: the R1 and V1 records.* `tools/refetch_check.py` read S1
and S2 as SUMMARY-ONLY (its reader got tool summaries, not page text). This session's own raw read of S1 finds
all four quoted spans verbatim (`research/data/R-F357/s1_quotes_in_raw.txt`, sha256 recorded there). S2's page
answered a raw fetch with a Cloudflare challenge, so S2's quotes stand on the research leg's fetch-tool excerpts
only; the GIPS 2020 PDF is asked of Hussain through amos-assistant with the stale-price literature. Nothing in
the recommendation rests on S2 alone: O3' stands on step 1's measurement and the gate. Step 3's sentence "step 1
broke k = 3 on two real calendars" is retracted with section 1's O2 paragraph (section 5's dated correction).

## 6. The build (2026-12-24, A15): CL-1503 PROVISIONAL on R-CL1503-1 (O3' with O4'), CL-1502

**Route (R4), each claim with its file and quote.** CL-1503: `adaptive_apex/health/s42_instruments.py`
`_close_on_or_before`: `i = bisect.bisect_right(ks, d)` / `return float(c[ks[i - 1]]) if i else None`, with no
age check; step 1 (the shipped readers on our cached data) answered: reproduced on HEAD (`fixture_frozen`), and
the docstring of `leg_comparator_returns` names only a MISSING close as leaving the date out (step 2). CL-1502:
`scripts/t2_live_run.py` `OUT = REPO / "data" / "tester" / "t2_status.json"`, written by `_write_json(str(OUT),
...)` each run; `data/tester/` on the live tree holds no equity history (step 5, the store, newest-mtime listing
2026-12-24: no venue equity file). Neither claim was explained away: clause (c), the live stores having no stale
comparator today is the absence of the event, not a bound.

**Differential.** CL-1503: (i) the carry is the fault (no freshness rule), versus (ii) the leg's bar calendar
differs from its comparator's, so a "stale" close is only a calendar mismatch. Separated on the stores: 0 of
2,197 intervals carried, every leg on its own instrument's calendar (step 1), so a stale close can only arise
from a stopped feed: (i). CL-1502: (i) no dated store exists, versus (ii) the reader could recompute equity at
the window's end (`venue_book.read_book`). (ii) was broken in step 3: it needs that day's marks and fx and
reads the repository's live stores, not the scorer's root. So (i).

**Gap (R3).** Missing: a freshness rule tying a comparator close to the leg's own bar interval, and a dated
record of the venue books' equity. Today, without them: a stopped comparator feed reads as a measured 0 and the
leg's drift as excess, unrecorded; and S1-6 prices any window at the newest snapshot's capital, unreproducibly.
**What the mechanism does that the check does not require:** the stale leg-dates are NAMED with the close each
carried (`stale_comparator_dates`, in S1-1's left-out list), so the repair goes to the feed; the refusal lifts by
itself when a late close lands in the cache (S2 2.A.21's reconciliation); the equity record keeps every venue's
row, an UNMEASURED one with its reason, never a zero, and a same-day re-run supersedes without deleting.

**Classification.** No venue order, no sizing, no limit, no money moves (CL-1502's word-only keep cleared by
amos-assistant on its reading, cells 23776553f5d6). No §51 or §46.3 amendment, no append-only rewrite, no
external send. CL-1503's bound is Hussain's (its ruling cell YES): built PROVISIONAL on O3', which adds no
number; CL-1502 is eng.

**Pre-mortem: assume it failed in a month.** (1) "S1-1 reads PARTIAL for weeks": a vendor gap on one leg holds
every window touching it. Mitigation: the reading names the leg-date and the carried close; the fix is at the
feed; CL-1337 accepted the same cost. (2) "A leg's bar path moved onto a calendar its instrument does not have"
(a series-key change): every weekend refused. Seen at once in the left-out list; measured 0 today. (3) "The
equity append failed silently": the print names it and the reader falls back to the snapshot and SAYS it is not
the window's own capital, so a missing day is visible in every S1-6 detail. (4) "Re-runs bloat the record": one
row per venue per run, tens of rows a month.

**Measured on this tree.** Plants: `tests/test_f357_book_input_records.py`, 9 RED and 3 twins GREEN on HEAD
36733476 (the new module removed, `research/data/R-F357/plants_on_head_36733476.txt`); 12 of 12 after the build.
Live stores (derived from data, step 1): 0 of 2,197 intervals stale, so no S1 reading moves today.

Focused set (`tools/suite_time.py focused`, the five paths): 1,083 collected, 1,083 passed
(`research/data/R-F357/focused_build2.txt`); live lane 1 collected, 1 passed. The first run
(`focused_build.txt`) found two of this build's own faults, both fixed before landing: the record's reader read
rows with a bare `json.loads` (CL-544's census: now `governance.jsonl_rows.rows`), and the T2 runner wrote the
record at the repository while its tests redirect `OUT` (six runner tests touched a live store: the record now
sits beside `OUT`).

**Contract (written here; `scripts/fix_loop.py` refuses CL rows).** Goes quiet: nothing today (0 stale
intervals; S1-6's "NOT the window's own capital" stays until the record holds a row inside S1-1's window, from
the first T2 run on a release carrying this code). Must not move: every S1 reading on today's stores, the
snapshot's bytes, `book_gaps`' type. By: the first release after this build, read at its first nightly.

**Simulation leg:** scripts/mc_cl1503_comparator_fresh.py (section 5: H1, H2, H3 hold on three seeds; H4 fails
and is recorded against step 1).

**Agreement (step 15):** code, stores and sources agree on O3' and on a dated record read inside the window;
they disagree only where section 5 records (step 1's calendar argument against O2).
