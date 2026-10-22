# F91 / CL-314 — pre-registration addendum 2, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before any of the code
below exists. Its SHA-1 goes into `prereg_addendum2_sha1.txt` beside it.

Hussain ruled CL-314 option (a) (ledger addendum 792), verbatim: "okay fix
accepted. apply and have the engineer break test it once done."

## The design

1. **The event.** `{"event": "ruled", "cluster", "row", "addendum", "on", "by"}`
   on the assignments ledger. Its writer is `assignments.record_ruled`, and the
   command is `tools/assignments.py ruled <cluster> --row <id> --addendum <n>
   --by <who> [--on <date>]`, which is the assistant's act. Every field is
   required. A second `ruled` for the same (row, addendum) is refused. A
   `ruled` row changes no assignment, and it is NOT progress for STALL: the
   act is the assistant's, not the owning session's.
2. **The fold field.** `assignments.fold_ruled(events)` returns row -> its
   NEWEST `ruled` event. `load_ruled(root)` reads it from the ledger.
3. **HELD.** A ruled row is HELD when some assignment COVERS it and was open
   on or after the ruling day. COVERS means one of:
   - the assignment is on the event's cluster;
   - its rows or added rows contain the row.

   Open on or after the ruling day means either:
   - the assignment is OPEN now; or
   - it was CLOSED on or after `on`. That is held and finished; any row left
     open is then ORPHAN's to name, not this condition's.
4. **The condition, RULED_UNHELD.** A ruled row that is not HELD, is still
   unsettled, and was ruled at least `RULED_UNHELD_DAYS = 1` run day before
   the nightly's `run_on`. It is read under `HC.governance.assignments`, with
   the session field `UNASSIGNED`. Unsettled means:
   - a CL id still among the live open rows; or
   - any non-CL id, since no record can settle it.

   It flows through the existing receipt, the P1 alert rule and the digest
   line unchanged.

   R1: the day bound is prod-18's proposal, accepted as stated by Hussain
   (addendum 792). It is keyed to R-F91-1's unit and chosen a priori as the
   smallest unit the nightly resolves. A ruling and a hand-out on the same
   date are silent, and so is a nightly on the ruling day itself.
5. **A defect found while reading, fixed in this diff.**
   `assignments_receipts` rebinds its own parameter: `live = HC.live_open_rows()`.
   An estate copy (`live=False`) with any open row therefore still reopens
   assignments and writes the record. Fix: the open-row set gets its own
   name. It is logged FIXED through the fault door (LEFTOVERS rule 1e).

## Plants (each with a twin), as `assess` and the writer read them

| Plant | Must read | Twin must read |
|---|---|---|
| U1 ruled 2026-11-01, no hand-out, nightly 2026-11-02 | RULED_UNHELD naming the row and addendum | handed the same day 2026-11-01: silent |
| U2 ruled 2026-11-01, nightly 2026-11-01 (0 days) | silent | — (U1 is its twin at 1 day) |
| U3 the ruled CL row no longer open (settled) | silent | — |
| U4 the row held by ANOTHER cluster's OPEN assignment (row_added) | silent | — |
| U5 covering assignment CLOSED before the ruling day, row open | RULED_UNHELD | closed on/after the ruling day: no RULED_UNHELD |
| U6 a `ruled` event on an OPEN stalled cluster | STALL still fires (not progress) | — |
| U7 writer: missing field, or same (row, addendum) twice | refused | first well-formed write: recorded |
| L1 `live=False` with open rows and a CLOSED assignment the verifier fails | no reopen, no record written | `live=True`: reopened, record written |

MUTANT U: the RULED_UNHELD condition removed. U1 or U5 must catch it.

## The live-ledger break-test (read-only)

Run `assess` on the live assignments ledger, with one planted `ruled` event
appended to a COPY of it. The planted row is CL-314 on F91, ruled 2026-10-19:
- at the run day 2026-10-20 it must read silent, because F91 is OPEN to prod-18;
- the same copy with F91's assignment closed before the ruling must read
  RULED_UNHELD.

The live ledger itself is not written.

## Refutation

The design is refuted if any of these happens:
- a plant or twin misreads;
- mutant U is not caught;
- the live break-test reads otherwise than predicted;
- any existing F91 plant or test changes its reading.

The pre-existing real-record predictions of the original pre-registration
(`two_open`, `none_verifies`) were for its first run. They are carried
unchanged, and this leg does not re-register them.
