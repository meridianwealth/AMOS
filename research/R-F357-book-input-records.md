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

**Four-step: step 1 of 4**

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
