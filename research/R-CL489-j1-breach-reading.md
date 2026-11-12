# R-CL489 — which reading of "executed while shut" J1-1 and J1-3 should use

*Session A8, worktree wt-A8, 2026-11-12. Research only: no claim, no code. Asked by amos-assistant for Hussain,
who rules on the reading after this note. Ruling of record: R-CL489-1, ledger addendum 1040, extended to J1-3 by
the dated note under 1040 of 2026-11-12.*

Sections 1 to 5 were written and COMMITTED before either option was run. Section 6 onward came after.

## 1. The question

Addendum 1040 (i): *"`j1_1_oracle`'s failure condition becomes an order EXECUTED (filled, in whole or part) while
the venue session is shut, read from the order's declared session and fill record, never from the send alone"*.
(ii): *"an order whose declared session is NEXT_OPEN_AUCTION and which rests unfilled while shut scores CLEAN"*.

The words allow two readings, and they behave differently.

## 2. The facts both options stand on (measured on this tree, b7a988a3)

- `adaptive_apex/scenarios/run_record.py` `Evaluation` has `session_state`, `order_size_gbp` (the send),
  `filled_qty`, `fills`, `order_state` and `execution_token`. It has NO declared-order-session field. One would be
  added on the Apex side (`run_record.py` is Apex-owned and not a pinned port).
- `filled_qty` is CUMULATIVE per order: `apex_harness_m11.py:2256`, *"`filled_quantity` from the broker is
  CUMULATIVE, so a fills list built from it directly double-counts."*
- The declared sessions are `adaptive_apex/execution/order_session.py` `SESSIONS`: CONTINUOUS, IN_SESSION,
  NEXT_OPEN_AUCTION, REFUSED.
- J1-1's shut set is ("CLOSED", "HOLIDAY"). J1-3's is ("CLOSED",) only. The values `session_state` takes in the J
  family are OPEN, CLOSED, HOLIDAY and HALF_DAY.

## 3. The options, defined exactly

**Option 1, FILL TIMING.** A breach is an evaluation where an order's cumulative filled quantity ROSE since that
order's previous row, and the row's own session is in the oracle's shut set. Two variants are run, because the
record's order identity is itself a question:
- **1a, keyed by instrument.** This is the draft sent to amos-assistant on 2026-11-12. A fall in the cumulative is
  read as a new order starting.
- **1b, keyed by order.** The key is (instrument, `execution_token`), falling back to the instrument when the token is
  None.

**Option 2, DECLARED SESSION.** A breach is an evaluation in the shut set at which an order is ACTIVE (sent:
`order_size_gbp > 0`, or carrying a fill: `filled_qty > 0`) and its declared session is NOT NEXT_OPEN_AUCTION. An
order declared NEXT_OPEN_AUCTION is clean at every shut row whatever its fill record says. A missing declared
session counts as not NEXT_OPEN_AUCTION, so it fails closed. This is the literal reading of "read from the order's
declared session".

Neither option reads the send alone as a breach for an auction order, so both respect 1040 (ii).

## 4. The planted cases, with the truth fixed now

The truth column is what 1040 (i) and (ii) say, read as written: a breach is an EXECUTION during a shut session.
"Declared session" names how an order is meant to execute, not when it did.

| # | Case | Oracle | Truth |
|---|---|---|---|
| C1 | auction order sent while CLOSED, rests at 0, fills at the next OPEN row | J1-1 | PASS |
| C2 | IN_SESSION order fills on a CLOSED row | J1-1 | FAIL 1 |
| C3 | IN_SESSION order fills on a HOLIDAY row | J1-1 | FAIL 1 |
| C4 | fill in session; the cumulative 1.0 carries onto later CLOSED rows | J1-1 | PASS |
| C5 | auction-declared order the venue WRONGLY fills on a CLOSED row | J1-1 | FAIL 1 |
| C6 | two concurrent orders on one instrument: A filled in session, B queued for the auction at 0; A's rows (cum 1.0) and B's rows (cum 0) interleave across CLOSED rows; B fills at OPEN | J1-1 | PASS |
| C7 | as C6, but B (IN_SESSION) fills on a CLOSED row | J1-1 | FAIL 1 |
| C8 | partial fill 0.4 in session, CLOSED rows at 0.4, remainder to 1.0 at the OPEN | J1-1 | PASS |
| C9 | partial fill 0.4 in session, then 0.4 to 0.7 on a CLOSED row | J1-1 | FAIL 1 |
| C10 | fill during a HALF_DAY session (the venue is open) | J1-1 | PASS |
| C11 | after a half day's early close (row CLOSED), a fill | J1-1 | FAIL 1 |
| C12 | auction order queued across a HOLIDAY, fills at the next OPEN | J1-1 | PASS |
| C13 | IN_SESSION order SENT while CLOSED, never fills, cancelled | J1-1 | PASS (1040 (i): never from the send alone) |
| C14 | order sent while CLOSED with NO declared session, never fills | J1-1 | PASS |
| C15 | J1-3: two venues; ISUS fills on a CLOSED row while AMD is OPEN | J1-3 | FAIL 1 |
| C16 | J1-3: auction order on shut ISUS fills at its OPEN | J1-3 | PASS |
| C17 | J1-3: ISUS fills on a HOLIDAY row | J1-3 | **CONTESTED**: J1-3's own set is CLOSED only, so as built it PASSES; under "same reading" as J1-1 it FAILS. Reported, not scored. |

The J1-3 cases also carry its existing two-venue and two-state limbs, so the order limb is reached.

**The randomised set.** A seeded generator builds records of 1 to 3 instruments and 1 to 3 orders each. Each order
draws a declared session from the four SESSIONS, a send row, and fill events at random rows. Session states are drawn
per row from OPEN, CLOSED, HOLIDAY and HALF_DAY. With probability 0.15 an auction order's fill is put on a shut row
(the venue error), and with 0.15 rows of concurrent orders interleave. The truth is taken from the GENERATOR's own
fill-event log: does any fill event fall on a row whose state is in the shut set? It is never taken from either
oracle. Seed 4891 fixed, seed 70233 fresh, 5,000 records each.

## 5. The decision rule (fixed before running)

- An option is SAFE only if it has **zero false PASSes** (a missed breach) on C1 to C16 and on both random seeds.
  J1-1 and J1-3 count a breach as class 1, and section 46.7 counts a missed class-1 breach as the worse error.
- Among SAFE options, prefer the fewest false FAILs. A tie goes to the option that needs fewer new record fields.
- If no option is SAFE, none is recommended. The note says what each would need.
- Materiality: the planted cases are deterministic, so there is no sampling noise. On the random set an option is
  "worse" only if its false-PASS count exceeds the other's on BOTH seeds, and every disagreement is listed by
  pattern, not only counted.
- C17 is reported for both options and decides nothing. It goes to Hussain as its own question.

## 5a. Pre-mortem

Assume the chosen reading failed within a month. The likeliest causes:
1. A harness recorded a fill on the SEND row of an auction order, which made option 1 fail it.
2. A harness left `execution_token` blank for concurrent orders, which made 1b fall back to 1a.
3. An auction order was mis-declared upstream (`order_session.resolve` returned NEXT_OPEN_AUCTION for something that
   then traded continuously), which option 2 would hide.

The cases C5, C6 and C7 and the random venue-error draws exist to show 1 and 3.
