# F86 / CL-291, CL-293 — pre-registration (§0), written before any run

Recorded 2026-10-16 by session prod-54cf. The SHA-1 of this file is written to
`prereg_sha1.txt` beside it before `scripts/mc_f86_order_retirement.py` is
first run. Any change after that is an addendum file with its own hash, never
an edit.

## The gap (R3), named before the design

1. **CL-291.** A health work order carries no key to the fault (CL id) or
   register row that fixes it. So a row's DONE cannot retire the order, and a
   DONE whose condition still fires is never named as a false done.
2. **CL-293.** The fault-to-fix loop closes ROWS, and opens a row only on a
   FIRING night. An OPEN order whose condition went quiet before the loop
   began (2026-10-06) is therefore never offered to the close rule. 17 are in
   this state on 2026-10-16.

## The design under test (a reference implementation lives inside the gate script; nothing in `adaptive_apex/` changes)

**The key.** A declared map `CONDITION_FAULTS: {condition_key: (CL id, ...)}`,
proposed for `adaptive_apex/governance/id_registry.py` beside
`CL_DISPOSITION`. It is written by the session that logs or folds the fault,
because that session is the one that knows which condition the fault
describes. Its join is EXACT equality on `fix_loop.condition_key`. It is never
inferred from text. A name match is printed as a candidate for a person to
declare, and is never joined.

**The chain.** order → `condition_key` → CL ids (declared) → row
(`CL_DISPOSITION`) → `done_index` verdict. A CL reads DONE only when BOTH of
these hold:
- its row is BUILT-AND-VERIFIED;
- the CL's own fault-log Status is not OPEN.

Both are required because one row can fold several CLs while leaving one of
them open (CL-29 under CR-SELECTION-SHADOW, per `CL_DISPOSITION`'s own
comment). `done_on` is the verdict's `claimed_on`.

**The order's own detector decides.** Readings come from
`fix_loop.detector_days` and `fix_loop.is_quiet`, both unchanged. A run day
counts as AFTER the fix only when it is strictly later than `done_on`. A day
equal to `done_on` counts as before the fix, because the nightly runs at 02:35
and commits land later the same day.

**Classes, in precedence order:**

| Class | When | Action |
|---|---|---|
| UNKEYED | no declared CL | I54 unchanged; named, with name-match candidates |
| FALSE_DONE | every keyed CL is DONE, and the detector FIRES on any run day after the latest `done_on` | AMBER receipt; order stays OPEN |
| RETIRE_WITH_PROOF | every keyed CL is DONE, and the last QUIET_DAYS run days are GREEN and all after `done_on` | order CLOSED, `closed_by` names the CL, row and commit |
| DONE_UNCONFIRMED | every keyed CL is DONE, with neither of the two cases above | stays OPEN, named (R4 clause c) |
| QUIET_UNMARKED | some keyed CL is not DONE, and the detector is quiet | named. The order's close follows I54 unchanged (closed without proof). Whether it should instead stay open is a RULING (see below) |
| OPEN_WORK | some keyed CL is not DONE, and the detector is not quiet | as today |

**CL-293's change.** The close pass is also offered OPEN orders that have no
row, under I54's own rule and nothing else.

## Plants (each must read as stated, or the design is refuted)

- **P1, false done.** Keyed CL DONE, condition fires after `done_on` → FALSE_DONE. The order is not retired.
- **P1b, fire before the fix only.** Same, but every FIRING day is on or before `done_on`, followed by 3 GREEN → RETIRE_WITH_PROOF (the twin of P1).
- **P2, no re-file on an unchanged condition.** A retired order with the condition still GREEN over 5 more nights → 0 new orders, 0 reopens, 0 new events on re-runs (idempotent).
- **P2b, a real return.** Same, then one FIRING night → exactly 1 reopen (the twin of P2).
- **P3, fixed but unmarked.** Keyed CL OPEN, condition quiet → QUIET_UNMARKED, named, and the register/fault row is NOT written (HC-39d).
- **P4, split fold.** Row BUILT-AND-VERIFIED, but the keyed CL's Status is OPEN → never RETIRE_WITH_PROOF.
- **P5, name match.** A fault row whose text contains the order's question id, with nothing declared → UNKEYED (a candidate, never joined).
- **P6, the CL-293 orphan.** OPEN order, no row, 3 GREEN → closes under I54 (without proof). Its twin, an orphan with UNMEASURED last days, stays OPEN.
- **P7, unmeasured done.** Keyed CL DONE, last days UNMEASURED → DONE_UNCONFIRMED, never retired.

## Real-record reading (read-only, on the live stores at the time of the run)

The class tally over the live orders, with `CONDITION_FAULTS` as it stands
(empty: so every order is expected UNKEYED), and the count CL-293's change
would close. The prediction, written now: UNKEYED = all live orders. The
CL-293 close is between 15 and 19 (17 measured today, allowing for one
nightly's movement).

## What refutes the design

Any plant reading other than stated. A plant and its twin reading the same.
The real CL-293 close falling outside 15 to 19 without a named cause.

## Rulings expected (raised, not self-resolved)

- **R-F86-A.** The assignment's third plant says a fixed-but-unmarked row must
  STAY OPEN. I54 (DONE, ruled 2026-10-05) closes a quiet row WITHOUT proof
  ("the world can change on its own"). These are two owners, and they
  contradict each other (R4 clause a). The design keeps I54 and names the
  case. Which governs is Hussain's to rule.

## Provisionals (self-resolved, break-tested here)

- **R-F86-1.** The key is DECLARED, on the fault side, by exact
  condition_key; never inferred.
- **R-F86-2.** CL-293: the close rule is offered to rowless OPEN orders.
- **R-F86-3.** A CL is DONE only on row BUILT-AND-VERIFIED AND its own Status
  not OPEN.
- **R-F86-4.** A run day equal to `done_on` counts as before the fix.
