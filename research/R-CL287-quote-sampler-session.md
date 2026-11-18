# R-CL287: the quote sampler counted by grade when the defect is the session

Session A7, worktree wt-A7, F84-QUOTE-SAMPLER-SESSION, row CL-287 (handed 2026-11-12 by amos-assistant from batch
B-1). Research measured 2026-11-12 at repo dc492b64; built 2026-11-13 at 40a568f0 (claim re-verify: all three
surface files unchanged since research).

## Route (R4)

**The claim, with its file and quote.** `scripts/ibkr_quote_spread.py` `sample_once`: *"**COUNTED only when the
venue says the quote is live.** A delayed or frozen spread is recorded in full and kept out of the statistics."*,
and the field `"counted": bool(two_sided and realtime)`. The module's docstring: *"the script does not know market
hours; the operator runs it during the session"*. The register row CL-287 (vault 05-build/open-items.md): *"The quote
sampler's counting rule keys on the venue's GRADE (realtime only) when the defect it guards against is the SESSION"*.

Steps, in order: (1) our cached data: `data/health/ibkr_quote_spreads.jsonl` (21 rows) and its committed copy
`tests/fixtures/ibkr_quote_spreads_us_2026-09-30.jsonl`, measured in section 4; (2) the failing thing's own
docstring: the REALTIME_GRADE comment names its cause, *"a Sunday snapshot of CHF/ZAR ... a closed-market
indicative width of 274.4 bps"*. That is a SESSION fault; the rule chosen against it was a GRADE rule; (3) the
provenance and its scope: "only R counts" was an engineering choice in the 6509 addendum, not a ruling of
Hussain's, and its scope was one closed-market quote on a 24/5 venue; (4) who consumes it: `quote_windows.window_of`
(the G17 realtime band, per-sample `counted`), `venue_fee_measure` (the summary `median_spread_bps`, as drift
evidence); F81 read the US quotes around the sampler, with `spread_estimate.quote_rth_summary`. **Step 4
answered:** two owners describe one run differently: the sampler says US median None, and the reader says AMD p90
9.14 on n = 17. By clause (a), that contradiction is the finding.

## Differential

1. **The rule keys on the wrong property** (grade, not session). Separating evidence: the sampler's own record. A
   realtime quote before the open has nothing that stops it being counted (the code reads only `realtime`), and 22
   regular-hours delayed quotes were dropped. The 274 bps fault came from a closed market; a realtime grade on a
   closed market is the venue's indicative, and only the calendar knows the market was closed.
2. **The reader is the gap, not the sampler** (make every consumer use `quote_rth_summary`). Rejected: the reader
   uses fixed 09:30-16:00 hours with no holidays, keys on one grade per call and covers US only. The sampler's
   per-sample `counted` is what `window_of` and the drift reader consume, so the defect has to be fixed where the
   flag is written.
3. **The fault is the account's entitlement (F85)**. Rejected as the gap here: with a US realtime entitlement the
   pre-open realtime hole would be live, not closed. F85 decides whether US quotes can be realtime; this row decides
   which quotes count.

Gap 1 is the gap.

## Gap (R3)

**Missing:** a session rule at the point where `counted` is written: a sample counts when it is two-sided, graded
realtime or delayed, and its venue's calendar is tradeable at the stamp minus the grade's delay. The reason it was
not counted is recorded beside it.
**Today in its absence:** `counted = two_sided and realtime`. A realtime pre-open quote is counted, a regular-hours
delayed quote is dropped, and the sampler's statistic and F81's reader disagree on the same run.

**What the mechanism does that the check does not require:** it uses the registered venue calendar (holidays, early
closes, the FX roll, LSE), not one US window; every uncounted sample carries a reason a reader can act on (no venue
calendar, no delay on record, the state at the quote's own time); the summary names its count rule, so rows from
the two rules are never mixed silently; and the delayed statistic is computed by the reader's own fold, so the
sampler and `quote_rth_summary` cannot disagree on the same samples.

## Classification

Not parked. No money, venue order, universe, compliance or append-only rewrite. No NEW NUMBER in a decision path:
the one delay is `IBKR_US_DELAY_MINUTES` (15), registered by F81 with its basis; the calendar is the registered one.
No registered figure moves: stored rows keep the `counted` flag they were written with, and no reader re-derives
it. The realtime statistic (`median_spread_bps`) stays realtime-only.

## Pre-mortem

Assume this fix failed within a month. Why?
- **The delay is wrong** (IBKR's knowledge base says 10-20 min). Measured in section 4: the counts on the record
  are identical at 10, 15 and 20. Exposure is limited to samples within 5 minutes of an open or close.
- **A delayed figure is read as realtime.** Guarded: `median/p90/min_spread_bps` stay realtime-only, the delayed
  figures sit under `delayed_*`, and `window_of` reads `counted AND realtime` (test
  `test_window_of_keeps_its_realtime_only_contract`).
- **An operator samples a bare symbol and gets nothing.** Bare `CHFZAR` (2026-10-01, 12 realtime samples, the
  basis of the registered CHF/ZAR figure) would now be uncounted. The reason says to use the suffixed symbol; the
  stored row and its registered figure are unchanged.
- **The calendar is wrong for a venue.** It is the one calendar the runtime trades on, with KNOWN_GAPS declared; a
  calendar fault is that module's fault, and this rule inherits any fix to it.

## Research, graded

| Source | Grade | Finding | Use |
|---|---|---|---|
| Barclay & Hendershott (2003), "Price Discovery and Trading After Hours", *Review of Financial Studies* 16(4) | A | Outside regular hours, spreads are much wider and quotes less informative; few trades happen there | Decides it: a pre-open quote is not a regular-session spread, whatever its grade |
| Jahan-Parvar & Zikes (2023), *RFS* (FEDS 2019-051), as cited in register row CL-281 | A | Regular-session effective spreads for large US names are a few bps | Shapes it: the regular-session population is the one the registry prices |
| IBKR API docs: field 6509 (R/D/Z/P/p grades) and "US Stock: 15 minutes" delayed data | B: IBKR sells market-data subscriptions, so it has a reason to describe delayed data as lagged and the paid feed as the remedy | The grade says how late a quote is, not whether its market was open | Shapes it: grade gives the delay, the calendar gives the session |
| IBKR knowledge base, "delayed data is 10-20 minutes" | B: same seller | **Argues against:** the delay is not exact | Measured, not leaned on: section 4 shows no count moves across 10, 15 or 20 min on the record |
| The 2026-09-27 CHF/ZAR Sunday read (274.4 bps vs Roll-15m 3.58) | D, our own measurement | A closed-market indicative quote | The fault the old rule was for; still caught (frozen grade, and the FX calendar is shut on a Sunday) |

Decided on A; B shaped which delay applies to which grade; no C was relied on.

## Reconciliation

- **Code (what runs):** the sampler counts by grade; F81's reader counts by session with fixed hours; the runtime's
  calendar knows holidays.
- **Vault (what was ruled/intended):** the register row, and F84's cluster note: *"the fix makes the sampler's own
  counted statistic use the same session rule and record the grade beside it, never merging delayed into the
  realtime median"*.
- **Research:** the session is the property that separates a real spread from an indicative one.

They disagree for one reason: **an unbuilt intent.** F81 built the session rule into a separate reader and left the
sampler as it was, so the rule existed but not where `counted` is written. One inconsistency remains and is named
below: the reader still uses fixed hours, where the sampler now uses the calendar. They agree on every day on
record because none is a holiday.

## Measurement on our stores

Measured on this tree 2026-11-13 (repo 40a568f0) on the live `data/health/ibkr_quote_spreads.jsonl` (21 rows),
re-counting every stored sample under the new rule (the stored rows are not rewritten):
- **US delayed, in session:** AMD 17 (runs 14:40, 14:41, 15:21 and 15:29 UTC: 5 + 4 + 3 + 5) and CHRW 5. This
  matches F81's reader exactly. The 13:31 UTC run (09:16 ET shifted) and the 2026-10-20 10:34 UTC run (06:19 ET)
  count 0. On the committed fixture the delayed statistic equals `quote_rth_summary`'s: AMD p90 9.14, CHRW p90 16.11
  (test `test_the_sampler_and_the_session_reader_agree_on_the_recorded_day`).
- **Realtime FX:** every `.FOREX` realtime sample stays counted (60, 59, 3, 33 and EURUSD's 29), so the G17 band's
  population does not move.
- **Correction to the research of 2026-11-12:** it read "a session rule removes 0 counted samples". Bare `CHFZAR`
  (2026-10-01, 12 realtime samples) resolves to no venue and would not be counted under the new rule. The stored
  row keeps its flag and the registered CHF/ZAR figure is unchanged; only a future bare-symbol run is affected. In
  total, 196 samples were counted under the old rule and 206 would be under the new one (+22 delayed US, -12 bare
  CHFZAR).
- **Delay sensitivity:** AMD 17 and CHRW 5 at 10, 15 and 20 minutes alike.
- `.LSE` and `.HK` delayed samples (2026-10-20) have no delay on record and stay uncounted, with that reason.

## Simulation

`scripts/mc_cl287_quote_session_count.py --run-on 2026-11-13` (R24 literal in the script, n = 4000, seeds 7, 11,
739933). Both legs go through the shipped `sample_once` on a stub gateway. L1 is generated: nine symbols, eight
grades, minutes from 2026-09-01 to 2027-01-10, half the draws within 40 minutes of a session edge, scored against
a venue truth written by hand from the published rules. L2 is the real committed record of 2026-09-30 against its
hand-read meaning. **GREEN**, 0 wrong of 4000 on every seed, L2 clean. All five plants are RED on every seed: the
old grade-only rule, no delay shift, the US delay at every venue, no venue read as US, and fixed hours. The record
is `artifacts/mc_cl287_quote_session_count/mc_cl287_2026-11-13.json`. Scenario coverage: the research's case (a
closed-market quote at any grade) is in L1 (FX weekends, US and LSE holidays and early closes), and the 2026-09-27
quote is in L2.

## Break-test before adopting (the seven)

- **Reused holdout:** none; no figure is fitted.
- **Hindsight labels:** the L2 meaning was read from the stamps and the venue hours, not from the rule's output.
- **Small N per cell:** L1 has about 440 draws per symbol per seed; the real record is small (22 US delayed
  samples), which is why L1 exists.
- **Uncounted trials:** one gate design, run at n = 1000 then 4000; both GREEN, and the n = 4000 run is the record.
- **Cost differences:** none charged; the rule decides which samples a statistic reads.
- **A settled ruling it re-opens:** none. "Only R counts" was engineering's (the 6509 addendum), and F81's
  registered points are untouched.
- **An existing module it duplicates:** it reuses `bar_completeness.venue_for`, `session_calendar` and F81's
  `IBKR_US_DELAY_MINUTES` and `_nearest_rank`; the predicate is in the module that owns the delay.

**Agreement:** code, vault and research agree that the session separates a counted spread from an indicative one,
and that a delayed regular-hours quote is a real (late) quote. They **disagree** on hours: F81's reader uses fixed
09:30-16:00 while the sampler now uses the calendar. That gap is left as a named leftover, because changing the
reader changes how registered points are derived, and that is a cost act of its own.

## Leftovers named

- `spread_estimate.quote_rth_summary` uses fixed 09:30-16:00 ET with no holidays or early closes. On a US holiday
  it would count quotes the sampler does not. No day on record differs.
- The drift reader (`venue_fee_measure`) compares the sampler's realtime MEDIAN to a registered US point that is a
  p90. It is inert today (no US realtime sample exists) and becomes live with F85's entitlement.
- The sampler's realtime `p90_spread_bps` uses the index int(0.9(n-1)), while `quote_rth_summary`'s docstring says
  its nearest-rank p90 is *"the same convention as the sampler's own `p90`"*. They differ (n = 17: 15th vs 16th
  value). The delayed statistic uses the reader's convention; the realtime one is unchanged. Two owners
  contradict, which is a finding (R4 (a)).
- Ledger addendum 760 cites "CL-335" for this defect; CL-335 is a governance ratchet fault, so the id is miscited.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Barclay & Hendershott (2003), "Price Discovery and Trading After Hours", *Review of Financial Studies* 16(4) (line 81) |
| A | Jahan-Parvar & Zikes (2023), *RFS* (FEDS 2019-051), as cited in register row CL-281 (line 82) |
