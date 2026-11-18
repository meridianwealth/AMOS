# R-F89 — the turn-of-month rule: its window, its unit, and where it is hunted (CL-299, CL-569)

*Session prod-55, 2026-11-06. Cluster F89-SEASONALITY-WINDOW, handed by amos-assistant on Hussain's word ("give it to
prod 55"). Rule `scripts/run_specifications.py` `r_seasonality`; scope `adaptive_apex/research/family_scope.py`; gate
`scripts/mc_f89_seasonality_window.py`; tests `tests/test_f89_seasonality_window.py`.*

**Order of work, stated plainly.** The HEAD replay came first, as the hand asked. The gate and its plants were written
and read RED at HEAD before the rule changed. This note was written after them, so it is a record and not a
pre-registration. The window was never a choice to tune: it is E15a's.

## Route (R4)

**Claim, file and quote.** `scripts/run_specifications.py` at base 7fb876c0, `r_seasonality`:
`day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == month)` then `return 1 if day <= d else 0`.
`single_returns`: `held = positions[t].get(i - 1, 0)`. `Strategy-Intake-Feasibility-Checklist.md` family 8: *"entry | the
last trading day of a month"*, *"exit | after **d** trading days of the new month"*, *"The last-day-plus-first-three
window is the form these report"*.

Step 1 (our own data) answered. The replay on planted worlds at HEAD, d=3:

| Edge planted on | Share of it the rule earned |
|---|---|
| days -1, 1, 2, 3 (E15a) | 0.50 |
| days 2, 3, 4 | 1.00 |
| day 1 only | 0.00 |
| day -1 only | 0.00 |

The days it earned were exactly {2, 3, 4}: 168 of each. CL-299's claim holds. For CL-569, the row's own measurement stands
(SPY: 3 bars a month, of about 553 at 15m and 168 at 1h), and the gate's C5 reproduces it on planted sub-day series.

## Check what exists

`tools/capability_inventory.py --check seasonality` and `--check "trading day"`. Used: `family_scope` (the scope owner,
whose `decide` already reaches non-F04 families, since `_f04_gate` and `cross_rule_pool` read `scope.applies` for every
family). Read and declined: `runtime/session_calendar.py` and `research/intraday_session.SessionClock`, see R-F89-1.

## Differential

1. **The window is misplaced by one bar, and the count is in the wrong unit** (the rows' reading). Separated by the
   replay: the rule earns {2,3,4} exactly, and a date-keyed version earns E15a's window exactly.
2. **The convention means "enter at the last day's close", so days 1..d and the rule is only one bar off.** Refuted by
   E15a's own R1 line, which names the last-day-plus-first-three window, and by the sources below: the -1 day is inside
   the window they measure. Kept as plant V4.
3. **The trouble is the fill, not the rule.** Refuted: the replay's held days are from the position path alone. Under the
   judge's next-open plan the corrected decision at the close of day -2 fills at day -1's open, which is E15a's "entry:
   the last trading day" (test `test_the_judge_at_the_next_open_earns_the_last_day_after_its_open`).

## Gap (R3)

**Missing:** a rule that earns the convention's window in the convention's unit, and any statement of which bar sizes a
calendar window belongs on. **Today in its absence:** every seasonality verdict of record tests days 2..d+1, and 107 sub-day
rows test d bars a month, both under a form citing E15a. **What the mechanism does that the check does not require:** the
rule keeps the right unit for callers the bound never sees, works at the live edge with no future bar, reads a seven-day
venue from its own stamps, and the form each new birth carries names the window, so old and new rows stay distinguishable
without touching an old row.

## Classification

Not a HALT class. No money path, venue order, universe or compliance change, amendment or append-only rewrite. The rule's
window implements a ratified convention. Two numbers are new in a creation rule and are stated with their basis: two
Saturdays in 16 dates (chosen a priori) and the 24th (arithmetic: any later date is where fewer than two days can remain).
R-F89-1 and R-F89-2 are self-resolved, researched and break-tested, so under addendum 718 they stand IN FORCE, AWAITING
PRESENTATION.

## Pre-mortem

Assume it failed in a month. (a) A venue's stamps are not the trading day it thinks: the FX crosses' vendor daily is a day
late over long periods (CL-410), so the window sits a day off there. Stated below. (b) A holiday month: priced. (c) A
persisted store of family returns went stale: checked, the loop recomputes from the rule. (d) A paper holder's path moved:
there are none, 0 seasonality passes in the record and none in `data/tester/t2_status.json`. (e) A gate that planted its
world against the old rule moves: read through the closure set and the close's gate rerun.

## Research

| Source | Grade | What it says | Read how |
|---|---|---|---|
| Lakonishok & Smidt (1988), *Are Seasonal Anomalies Real?*, RFS | A | DJIA 1897 to 1986; the window is the last trading day and the first three; those days carried the index's gains | secondary summaries; original not read |
| McConnell & Xu (2008), *Equity Returns at the Turn of the Month*, FAJ 64(2) | A | CRSP 1926 to 2005; the four-day turn; not confined to small or low-priced stocks or to quarter ends; 31 of 35 countries | abstract and summaries |
| Etula, Rinne, Suominen & Vaittinen (2020), *Dash for Cash*, RFS 33(1) | A | the mechanism: month-end institutional cash needs and the payment cycle, on dates and not on bars | abstract only; magnitudes not read |
| **Against:** Sullivan, Timmermann & White (2001), *Dangers of Data Mining*, J. Econometrics 105 | A | judged against the universe of calendar rules they came from, the calendar effects' nominal significance does not survive | abstract and working paper summary |
| **Against:** Maberly & Waggoner (2000), Atlanta Fed WP 2000-11 | B | the same four-day window; the effect in S&P 500 futures and spot disappears after 1990 | abstract |
| Vasileiou (2017/18) | B | the result depends on the window and period chosen, which is why the window must be the published one and not a fitted one | a summary |
| Ariel (1987), JFE | E | cited by E15a beside Lakonishok & Smidt. The search did not confirm its window; do not rely on it for the four days | not reached |
| Han, Han & Tian (2025), Finance Research Letters | E | title only, "the disappearing turn-of-month effect"; findings not read | not reached |

No source reports a turn-of-month window defined on sub-day bars. That is an absence in what was searched, not a proof of
none. The window's unit in every source above is the trading day.

Links: [McConnell & Xu](https://ideas.repec.org/a/taf/ufajxx/v64y2008i2p49-64.html),
[Etula et al.](https://econpapers.repec.org/RePEc:oup:rfinst:v:33:y:2020:i:1:p:75-111.),
[Sullivan et al.](https://researchonline.lse.ac.uk/id/eprint/119142),
[Maberly & Waggoner](https://www.atlantafed.org/research/publications/wp/2000/11.aspx).

**What this research does and does not support.** It supports the WINDOW the rule should test. The "against" sources say
the effect may be snooped or gone, and that is exactly what the judge is for: this fold makes the test the right test and
claims nothing about whether it will pass.

## Reconciliation

Code: earned days 2..d+1, in bars. Vault and checklist: last day plus first d, in trading days, and the row needs no
ruling. Research: agrees with the checklist. The code changes (ARCH-06 governs; the checklist is the ruled form). One
loose end in the ruled text, not changed here: E15a's *"entry | the last trading day"* read alone could mean its close.
Its R1 line settles it and this note reads it that way (R-F89-1).

## Own measurement (measured on this tree, 2026-11-06, read-only)

**Judged record** (`data/loop_state/bg_failures.jsonl`, family seasonality, 383 rows): 1d 214 (equity 183, fx 17, crypto
14); sub-day 107 (15m 37, 1h 4, 4h 26, 8h 40); 62 rows with no interval field. The 214 and 107 reproduce CL-569.

**Is a true calendar window on sub-day bars a distinct bet?** Monthly window returns, candidate rule, d=3, sub-day against
daily on the same months; turns are 2.00 a month at every size:

| Series | Interval | Months | Correlation with daily |
|---|---|---|---|
| SPY | 15m / 1h | 72 / 72 | 0.935 / 0.884 |
| QQQ | 15m / 1h | 72 / 72 | 0.927 / 0.881 |
| AAPL | 15m / 1h | 72 / 72 | 0.874 / 0.836 |
| BTC-USD | 15m / 1h | 110 / 110 | 0.989 / 0.980 |
| EURUSD | 15m / 1h | 72 / 72 | 0.780 / 0.769 |

SPY's daily file reaches back to 1993, about 400 months against 72. EURUSD's lower figure is what CL-410's day-late stamps
would produce, and it was not separately tested. These read returns over the whole span; no parameter was chosen from
them. They answered one question: bound or not.

**The weekday walk against the real month-ends** (dates only, every cached daily file of 300 bars or more): the last or
second-last bar differs from a plain walk in 7.4% of .US months, 10.1% LSE, 12.3% KO, 8.2% SW, 4.5% TO, 1.4% AU, 1.1% CC,
2.7% FOREX. This counts vendor gaps as well as holidays, so it is an upper bound on the holiday share.

**The weekend reading** (dates only): share of bars read as seven-day. Every equity suffix 0.0000; CC 0.9930; FOREX 0.0278,
of which the largest are a constant identity file (EUREUR) and stretches where the file carries Saturday stamps (AUDUSD,
ZARMXN), so the reading follows the file.

## Simulation

`scripts/mc_f89_seasonality_window.py`, `R24` literal. The oracle is written from E15a's words over calendars the gate
builds. Plants V1 to V6 all fire. V1 is the required window holding days 2 to 4. At HEAD the gate reads RED. With the rule
and bound, GREEN, on fixed and fresh seeds. Against the status quo on 200 noisy planted worlds per seed set, the paired z is 20.13 (fixed) and 19.04 (fresh), with
no bias on a world without an edge (null z 0.0 and -0.49). Record: `artifacts/mc_f89_seasonality_window_2026-11-06.json`.

C3, on the published US holiday rules: of 478 window days, 5 are missed (1.05%), each a day -1 entered late. None is held
outside the window. The argument is structural: walking weekdays can only overcount the days left, so the rule can enter
late and never early.

**Found by running it.** The gate's power clause divided by zero when the status-quo plant compared a rule with itself;
it now reads no gain.

## Break test

| Attack | Result |
|---|---|
| Reused holdout | The window comes from the convention, not from data, and no parameter was fit. New trials are judged on a holdout earlier looks also touched, as every family's are; each is a counted trial |
| Hindsight labels | The labels are the calendar's. C4 cuts every later bar and the decision does not move. V3, which reads later bars, goes RED |
| Small N per cell | 12 turns a year; daily history runs decades. A sub-day cell has about 72 months, which is part of the case for the bound |
| Uncounted trials | Each respawn counts (R-CL-22). The 107 sub-day rows stay in the pool. The bound removes further sub-day looks; the record of past looks is untouched |
| Cost differences | Two turns a month before and after (C7), so the family's turnover figure is not moved. The hold is one day longer per window; no cost is per-day |
| A settled ruling reopened | None. The grid stays d in (1, 3, 5). No scenario or criterion changed. Other rules' sub-day cross-rule pools lose one member, because that configuration is no longer evaluated by the act, which is R-KILL-4's own wording |
| An existing module duplicated | `session_calendar` holds the holidays and was not used inside the rule: see R-F89-1 |
| "Build the true calendar window on sub-day and hunt it" | Broken by the correlation table: another look at one bet on a fifth of the history |
| "Raise on a sub-day series instead of holding by date" | Declined: gates and the F04-error path call every family on any series, and the unit is right there |

## Provisionals

**R-F89-1. The rule knows weekdays and the venue's own weekend stamps, not holidays.** *Options:* (a) as built; (b) inject the
symbol and read `session_calendar`. *Why (a):* the rule's signature carries no symbol, more than thirty callers reach it
through `SINGLE`, and only F04 families receive scoped parameters, so (b) would change the parameter set the grid and the
trial records are keyed on, for 1.05% of window days. *Direction of the error:* late, never early. *What re-opens it:* a
verdict that turns on day -1 on a holiday-heavy venue. Also under it: E15a's entry reads as held through the last trading
day, not bought at its close.

**R-F89-2. Seasonality is hunted on daily bars only.** *Options:* (a) bound; (b) true calendar window on sub-day bars. *Why
(a):* the table above. *What re-opens it:* a published sub-day turn-of-month window with a distinct mechanism.

**Agreement:** the three legs agree on the window: the ruled text, the sources and the planted replay all say the last day
plus the first d. They agree on the bound, with one weaker leg: the sources are silent on sub-day rather than against it, so
the bound rests on our measurement. They disagree on whether the effect is real, and the fold takes no side on that.

## What this does to the record

No judged row, trial, ledger row or pool entry is rewritten. Rows born before the corrected rule reached the loops tested
days 2..d+1, or d bars on a sub-day cell. A row's birth form says which: `E9_entry` reads "first 3 trading days of month" on
the old rule and "the last trading day of the month" on the new. The loops run a release, so the new rule reaches them only
once a release carrying it is adopted. Daily cells meet the corrected rule at their next re-ask, under the existing floor,
each as a new counted trial.

*Dated correction, 2026-11-06, same session (addendum 1090's note):* C3's calendar lacks Good Friday, which `us_market_holidays` omits by its own declared gap, so the 1.05% this build published understated the price. Measured with Good Friday added by an Easter computation, d=3: 7 of 477 window days missed, 1.47%, on the gate's span 2010-2020, and 28 of 1,533, 1.83%, over 1993-2025. Every miss is still a day -1 entered late, none is early, and the other-error count is 0. R-F89-1's direction and recommendation stand. Gate C3 still reads the calendar as it is, so its record keeps 1.05% and is not rewritten.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Lakonishok & Smidt (1988), *Are Seasonal Anomalies Real?*, RFS (line 77) |
| A | McConnell & Xu (2008), *Equity Returns at the Turn of the Month*, FAJ 64(2) (line 78) |
| A | Etula, Rinne, Suominen & Vaittinen (2020), *Dash for Cash*, RFS 33(1) (line 79) |
| A | **Against:** Sullivan, Timmermann & White (2001), *Dangers of Data Mining*, J. Econometrics 105 (line 80) |
| B | **Against:** Maberly & Waggoner (2000), Atlanta Fed WP 2000-11 (line 81) |
| B | Vasileiou (2017/18) (line 82) |
