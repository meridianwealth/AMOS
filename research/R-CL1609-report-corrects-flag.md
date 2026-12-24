# R-CL1609 — the report verb takes back a hand-off record by name

Session A13, 2026-12-24, F345 / CL-1609 (eng). Carrier of CL-1438's leftover.

## 1. Route (R4)

**The claim, with its file and quote.** Addendum 1748 LEFTOVERS (F272 / CL-1438): "LIMIT — the report --corrects
flag in tools/assignments.py is not built; it waits on A5's F160 claim on that file", and the same addendum: "The
CLI flag `tools/assignments.py report --corrects DIGEST` waits on A5's claim on that file (F160). Until it lands, a
correction is the library call." Answered at step 6 (the ledger), confirmed at step 2: the library's own docstring
(`adaptive_apex/governance/assignments.py`, `record_handoff`) reads "`corrects` names, by `handoff_digest`, an
earlier record of the same cluster and session that this one REPLACES", and `tools/assignments.py` at d7a85e57 has
no `corrects` anywhere (`grep -n corrects tools/assignments.py`: no line). The defect claim survives.

## 2. Check what exists

`tools/capability_inventory.py --check corrects`: the library mechanism (`record_handoff(corrects=)`,
`uncorrected_handoffs`, `handoff_digest`, CL-1438) exists; no CLI reaches it and no verb lists records by name.
`correct-move` (CL-826) is the sibling for row moves and is not a hand-off correction. No duplicate module.

## 3. Measure on our stores

Measured on the live store 2026-12-24 (`data/governance/assignments/handoffs.jsonl`, read through
`AS.handoffs()`): 881 records, 2 carry `corrects`, both F320-T1-EQUITY-UNMARKED-STEP on 2026-12-11 by
amos-assistant (71f1ecd27a50 taken back by 67eec8321a5e; a61797ad9480 by 29f4af4b0caa). Both were written by a
library call, the only route that existed. The built `handoffs` verb lists exactly those two as CORRECTED.

## 4. Differential

- **G1 (taken): the verb whose act a correction is cannot make it.** The assistant records reports through
  `tools/assignments.py report`; the correction exists only as a keyword of the library. Separated from G2 by the
  store: corrections WERE needed and made (2 of them), by hand.
- **G2: the correction is not needed at the CLI.** Rejected by the same measurement and by CL-1438's own leftover.
- **G3: the digest a correction names cannot be found.** Also true and part of the gap: `report` never printed a
  record's name, so it was learnt only from `record_handoff`'s refusal text. Built alongside G1.

## 5. Gap (R3)

**Missing:** a `report --corrects DIGEST` that records the correction, and a way to read a record's name before
naming it. **Today:** a corrected hand-off is a hand-written Python call against the live store; a mistyped digest
is caught only by the library, and the name is never printed when a record is written.

**What the mechanism does that the check does not require:** `report` prints every recorded record's own name (so
the next correction can name it without a refusal round), says which record a correction took back, and the new
`handoffs CLUSTER [--session S]` verb lists each record STANDING or CORRECTED with the record that took it back:
the same reading the close's check A takes (`uncorrected_handoffs`), shown before the act.

## 6. Classification

Engineering. No money, venue order, universe, compliance, amendment, append-only rewrite (the store stays
append-only: a correction is a new row), external send, or new number in a decision path.

## 7. Pre-mortem

Assume it failed in a month: (a) the assistant corrects the wrong record: the refusal and the listing both name
cluster, session and date, and a wrong correction is itself correctable by a later record naming it. (b) Two
corrections name one record: both stand, `uncorrected_handoffs` drops the named one once; the listing shows both
correctors. (c) A peer's record is named: refused, the library matches cluster AND session.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| D | S1 | `handoffs.jsonl` on the live tree, 2026-12-24 | 2 corrections in 881 records, both by library call. |
| D | S2 (argues the other way) | CL-1438's own choice (research/R-CL1438-check-a-newest-handoff.md): a later "none" does NOT retract | a flag that made every later report a correction would drop readings in force; the flag is opt-in and names one record, as the library already requires. |
| A | S3 | Gray, J. & Reuter, A. (1993), *Transaction Processing: Concepts and Techniques*, Morgan Kaufmann: compensating entries in append-only logs | NOT USED: not read in full here; nothing rests on it |

**Graded leg: none read in full**

This exposes an existing library correction through its own CLI; no external source bears on it.

## 9. Reconciliation

Code: the library has the correction, the CLI does not. Ledger: addendum 1748 names the CLI flag as owed (an
unbuilt intent, blocked then by a peer's claim on the file). Research: none. They agree once the intent is built.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1609_report_corrects_flag.py

No figure, threshold or policy moves; the leg is the plants.

## 11. Break-test before adopting

Reused holdout / hindsight labels: none fitted. Small N: 2 live corrections, both read correctly by the listing.
Uncounted trials: one design. Cost: one read of the hand-offs store per `handoffs` call. A settled ruling
re-opened: none (CL-1438's opt-in, by-name correction stands unchanged). A duplicate module: none, the library's
`record_handoff`, `uncorrected_handoffs` and `handoff_digest` are reused.

## 12. Plants

On HEAD d7a85e57 (`research/cl1609/plants_on_head_d7a85e57.txt`): 5 collected, 3 failed (the correction recorded,
the digest printed, the listing), 2 passed (the twins: a report without `--corrects` adds and corrects nothing; a
`--corrects` naming no standing record is refused and writes nothing). Built: 5 passed.

## 13. Agreement

**Agreement:** the ledger's leftover, the library's docstring and the live store agree on one missing route, and
the build adds only that route and the listing it needs. Disagreement, stated: none found; the remaining limit is
that a correction is still the assistant's act, recorded by hand, and nothing prompts it when a report is wrong.
