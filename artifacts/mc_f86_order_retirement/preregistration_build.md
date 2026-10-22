# F86 — the BUILD's pre-registration (an addendum to §0, never an edit of it)

Recorded 2026-10-19 by session adaptive-apex-oneclick-prod-8a, before
`scripts/mc_f86_build_retirement.py` first ran. SHA-1 in
`prereg_build_sha1.txt` beside it. `preregistration.md` (prod-18, SHA-1
9b33a7f9...) stands untouched; this file states what the BUILD changes from
that design and why, with a plant per change, written before the first run.

## What the build keeps from §0, verbatim

The declared key (`CONDITION_FAULTS`, exact `condition_key`, never inferred);
the chain order → condition → CL → row → `done_index`; R-F86-3 (DONE = row
BUILT-AND-VERIFIED and the CL's own Status not OPEN); R-F86-4 (a run day equal
to `done_on` is before the fix); the class precedence UNKEYED / FALSE_DONE /
RETIRE_WITH_PROOF / DONE_UNCONFIRMED / QUIET_UNMARKED / OPEN_WORK; the
detector read through the real `fix_loop.detector_days` / `is_quiet`.

## Amendments, each measured on the live stores of 2026-10-19 before writing

**A1 (CL-294) — the id's date is the FILING night, not the finding's first-seen date.**
§0's candidate was `WO-{first_seen}-{sha1(condition)[:8]}`. Measured: a
condition that returns after a close (CL-296's fix) is cut from its OLD
finding row, whose `run_on` is its first-seen date, so the first-seen form
re-mints the CLOSED order's own id for the new instance — a collision across
instances of one condition. The filing night with the condition hash is
unique per (night, condition); two runs on one night for one condition mint
one id, which is the idempotence the inlet already has.
- P8b: a condition closed and re-raised later → the first-seen form collides, the filing-night form does not.
- P8c: two runs on one night, same condition → one id (idempotent).
- P8d: 10,000 random distinct conditions on one night → 10,000 distinct ids (fixed seeds 7, 11 and a fresh seed).

**A2 (CL-294, live effect) — the fix-loop row closes the live order(s) of its CONDITION, never `meta.order_id`.**
Measured 2026-10-19: 10 live rows carry a `meta.order_id` that now names a
DIFFERENT condition (the id was re-minted), and on 2026-10-18 the row
`FX-F-MECH-GROUNDED-HC.row.future` closed `WO-2026-10-10-0003`, which is
`H32.fabric.stage3_filling`'s order — FIRING tonight with no live order. The
row's identity is the condition (`row_id`); the close resolves the order by
that identity.
- P9: a row whose meta.order_id was re-minted onto another condition → the close touches only the row's own condition's live order; the other condition's order is untouched.
- P9 twin: the ordinary case (one order, one row) closes exactly as before.

**A3 (CL-293) — the orphan close is offered to an OPEN order with no LIVE row** (absent, CLOSED, CLOSED_WITHOUT_PROOF or UNKNOWN), under I54's rule unchanged.
§0 said "no row". A row CLOSED for an earlier instance leaves the order in
the same state as no row at all. Prediction on the live stores (2026-10-19):
17 orders close (measured 17 today; 15 to 19 allowed for one nightly's movement).
- P6 / P6b / P6c as in §0; P6d: an OPEN order whose only row is CLOSED and whose detector is quiet → closes.

**A4 (CL-291) — FALSE_DONE suppresses the quiet close and raises `HC.fixloop.retirement` AMBER; RETIRE_WITH_PROOF closes with the proof on the row.**
The `closed` checker event carries `proof` (CL ids, row, commit); the fold
reads a closed instance with a proof as CLOSED, not CLOSED_WITHOUT_PROOF, and
the CLOSED order's `closed_by` names the CL, row and commit. A FALSE_DONE
order is NOT closed by I54's quiet rule while the contradiction stands: the
register's date says fixed, the detector fired after it; the queue carries
the contradiction until the register is repaired (re-dated → RETIRE; CL
reopened → I54 applies).
- P1 / P1b / P3 / P4 / P5 / P7 as in §0, through the REAL `checker_step` in a planted estate.
- P1c: FALSE_DONE then 3 GREEN → the order stays OPEN, the row stays live, the receipt AMBER names the CL and the days.
- P1d: RETIRE_WITH_PROOF → the order's closed_by names CL, row and commit; the row reads CLOSED (with proof).

**A5 (CL-296) — a CLOSED condition is re-raised by `receipt_findings.mechanical_findings` itself over post-close history**, never by a second statistic: RED/ERROR at once, AMBER on AMBER_PERSISTENCE_DAYS distinct run days after `closed_on`, with the authority gate's effective word where the nightly has one; a CAPABILITY finding (its own at-once inlet) re-raises when it is found again after the close. The re-raised order carries `reraised_from` (the closed order's id). `closed_on` is a new field on the CLOSED row; for rows written before it, the date is read from `closed_by` ("fix loop YYYY-MM-DD") or the closure chain's close, else the condition cannot be re-raised on AMBER and is named.
- P2 / P2b / P2c as in §0, through the REAL inlet (`full_assurance._work_order_machine`) in a planted estate.
- P2d: a CAPABILITY finding found again after its order's close → one new order, `reraised_from` set.
- Prediction on the live stores (2026-10-19): of 19 CLOSED orders, the conditions that fired after their close are `station.real_lessons`, `station.real_lessons_per_day` (one AMBER day each, then GREEN: withheld), `HC.false_alarms` (tonight, one day) and `H32.fabric.stage3_filling` (tonight, one day). With the rule applied to tonight's ledger, 0 to 2 re-raise (RED/ERROR at once would; one AMBER day would not).

**A6 — what is NOT changed.** `QUIET_DAYS`, `is_quiet`, `detector_days`, the
open pass, `admit_one_per_condition`, the closure chain, the register (no
tool writes it), I54's close for unkeyed and QUIET_UNMARKED orders.

## What refutes the build

Any plant reading other than stated; a plant and its twin reading the same;
the live CL-293 count outside 15–19 without a named cause; the live re-raise
count outside 0–2 without a named cause; two runs of the gate differing in
any figure.

## Rulings

- R-F86-A stays RAISED (prod-18's); this build keeps I54 for QUIET_UNMARKED
  and names the case, and presents the research on auto-close to Hussain
  through amos-assistant. Self-resolved PROVISIONAL under addendum 718 once
  break-tested here: (a) I54's close is on three MEASURED GREEN readings,
  never on silence — the literature's objection to auto-close (inactivity
  is not resolution) does not reach it; (b) the register-side staleness is
  the finding and is named every night.
- R-F86-5 (A1): the order id is the filing night plus the condition hash.
- R-F86-6 (A2): a row's close resolves the order by condition.
- R-F86-7 (A4): FALSE_DONE suppresses the quiet close until the register is repaired.
- R-F86-8 (A5): a re-raise uses the mechanical inlet's own persistence over post-close history; a CAPABILITY finding re-raises on reappearance.
