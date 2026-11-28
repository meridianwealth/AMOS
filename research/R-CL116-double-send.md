# R-CL116 — what a DOUBLE_SEND is: a count of accepts, or exposure on top of exposure

*2026-10-07, fault CL-116 (cluster F26-ORDER-RACE-CLASSIFIER), a CHECK
repair taken as its own act after `L12 CR-FORWARD-EXPOSURE` moved the
check's verdict (R3; addendum 613). Sources are quoted from the local PDFs
read in the F16 research (`research/R-F16-forward-exposure.md`).*

## The question

`order_race_harness._classify` read `venue.accepted_count >= 2` as
DOUBLE_SEND. Once F1 was fixed, the bot could leave the waiting state after
an entry the venue cancelled unfilled, and re-enter. That is one position,
never two, and it now read as the gravest live class. Is the count the
harm, or is the harm committed exposure?

## Leg 1 — graded sources

| Grade | Source | Quote (from source) | What it decides here |
|---|---|---|---|
| A | FIX Protocol, Order State Change Matrices (normative standard) | a resent order already received gets *"OrdRejReason = duplicate order"*; for a resend not received before: *"Because order Y has not been received before, confirm back as a new order"* (Appendix D) | A DUPLICATE is the same order received twice. A new order after the first has ENDED is a new order, not a duplicate. |
| A | FIX OrdStatus (normative standard) | *"Canceled — Canceled order with or without executions"* | A cancelled order with no executions commits nothing. One with executions does, and is counted through the venue position. |
| A | FIA (2024), *Best Practices for Automated Trading Risk Controls* (industry best practice) | *"Maximum intraday position limits are generally set by instrument"* (p.6) | The control is set on POSITION, so the harm to classify is exposure beyond one position. |
| A | FIA (2024), the contrary leg | *"Message throttles are controls designed to prevent excessive messaging"* (p.16), and §3.2's repeated-automated-execution disable | Repeated SUBMISSIONS are a real risk class, but a DIFFERENT one: a rate, not a double position. It is covered by the lifecycle's halt after 3 unfilled entries (addendum 613), and kept visible here as `venue_reentries`, not merged into DOUBLE_SEND. |

## Leg 2 — own measurement

Measured at HEAD (`2b56a76`) with only this repair applied, in a scratch
worktree so the F23 session's uncommitted `live_bot.py` fixes could not
enter. Every changed schedule moved OUT of DOUBLE_SEND:
- Exhaustive length-6 (132,860): **79 → CLEAN**. That is the 73 that L12
  moved there, plus 6 that were ALREADY false before L12.
- Sampled 8,000 (seed 20260930): **128 → CLEAN and 16 → DIVERGED**. The 16
  are real divergences (a lost submit that filled) that the false
  DOUBLE_SEND had been MASKING by precedence.
- **0 of the moved schedules hold venue quantity above one order.**

What remains DOUBLE_SEND (74 exhaustive, 100 sampled) has an accept on top
of committed exposure in every case. This is asserted per run.

## Leg 3 — simulation

`scripts/mc_order_races.py` at max-len 6, 8,000 worlds, seed 20260930
(`artifacts/mc_order_races_cl116.json`). Two runs produce byte-identical
artifacts. **All three plants are still seen RED** (forget_ambiguity →
DOUBLE_SEND, count_reconciler → RECONCILER_BLIND, no_lifecycle_gate →
DOUBLE_SEND). The repair removed no power from the check.

## Break test

1. **Can the new definition miss a real double exposure?** Venue quantity
   above one order requires a second accept while a position or an order
   is already committed, which is exactly the new test. It is pinned both
   ways over every ordering to length 5
   (`test_no_double_exposure_is_ever_left_unclassified`).
2. **The lost-submit case:** the venue holds V1 OPEN and the bot believes
   nothing. A second accept lands on a live order, so it is still
   DOUBLE_SEND (the plant).
3. **Cancel-on-our-side while the venue still holds the order** (Kraken has
   no `cancel_order`; `cancel_orders_for_suspended` marks it CANCELLED
   locally). The order is OPEN at the venue, so a re-entry is DOUBLE_SEND.
   The definition reads the VENUE's truth, never the bot's.
4. **The measurement's own trap, caught:** the gate script puts its OWN
   repo on `sys.path`, so the first worktree run imported the main tree,
   the F23 session's uncommitted fixes included (17,849 BLOCKED_FOREVER),
   and its plant runs printed nothing. Re-run with the worktree's copy of
   the script.

**Agreement:** the standard, the industry practice and the measurement
agree. The harm is committed exposure, a second accept on top of a live
order or a held position, and a sequential re-entry after an unfilled
end is a new order. FIA's message-throttle guidance is the one source
pointing the other way: it argues the re-entries matter. That is
reconciled, not dropped. They are a rate risk, already halted by the
lifecycle after 3, and recorded per run as `venue_reentries`.
