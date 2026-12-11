# R-CL1438 — a corrected hand-off record can take back a ruling id, by naming the record it corrects

F272 `FOUR-STEP-ENFORCEMENT-GAP`, row **CL-1438** ([GOVERNANCE], K00:design),
session A1, worktree wt-A1, 2026-12-11. Row logged by A1 (door lines
e61c88ae). Engineering, no ruling (the row's "Needs a ruling" cell: `no`).
Handed by amos-assistant, 2026-12-11, with the proposed remedy *"Check A
should read only the newest hand-off record's PROVISIONALS, as check H does."*
This note records why that remedy was measured and NOT built (section 8).

## 1. Route (R4, the defect claim with its file and quote)

**Claim.** The close's check A cannot be cleared by a corrected hand-off: it
joins the PROVISIONALS of every record. File
`adaptive_apex/governance/handoff_check.py`, `provisional_readiness`, as of
bcfe8c44: *`prov = " ".join(str(s.get("provisionals") or "") for s in secs)`*
over `mine`, every record of the session on or after the hand-out. The store
writer `adaptive_apex/governance/assignments.py` `record_handoff` is
append-only and its row carries no field that says it corrects another.

- Step 1, our own cached data: the live handoffs store holds two F320 records
  from A1 dated 2026-12-11: `"none (the x10 bound is A4's R-CL1183-1,
  provisional)"` and `"none"` (measured, section 8). Replayed through
  `provisional_readiness` at bcfe8c44 it reads *"R-CL1183-1: its note
  research/R-CL1397-t1-scale-break.md is NOT READY"*. The claim stands.
- Step 2, the docstring: `provisional_readiness` says the ids are read from
  *"the hand-off's PROVISIONALS (`self_resolved_ids`)"*; it names no record
  order and no correction. `record_handoff`'s docstring names no correction.
- Step 3, provenance and scope: CL-1043 (addendum 1565) built check A's
  re-read; CL-1051 (addendum 1576) taught it a ratified id. Neither scoped a
  correction. Silence, clause (b): the claim survives.
- Step 4, who consumes: `verify` (check A) at the close and at
  `tools/handoff_check.py`'s pre-check; `close_queue`.
- Step 5, the store: section 8.
- Step 6, the ledger: no ruling on hand-off corrections. The estate's one
  correction precedent is CL-826's `correct_move` (a `row_moved` carrying
  `corrects`), engineering.
- Answered at step 1, confirmed at step 5.

## 2. Differential

Three candidate gaps, and what separates them:

1. **Check A reads the wrong record**: it should read the newest, as check H
   does (`check_handoff` reads `ok[-1]`). Proposed at the hand.
2. **The store cannot express a correction**: records ADD to each other (one
   report per landing), and no record can say it replaces another, so no
   reader can tell a correction from a further report.
3. **`self_resolved_ids` has no ownership test**: any `R-CL` id in the
   PROVISIONALS text is read as self-resolved, even one named as another
   session's (the first F320 record names A4's id inside a parenthesis).

Separating evidence (section 8): within one hand, 27 of 156 multi-record hands
carry an id in an earlier record that a later record does not repeat. Almost
all are ADDITIVE, not corrections: F160 (A5, hand OPEN) reads `R-CL911-1 ...`,
`R-CL897-1 amended to C7, PROVISIONAL ...`, then `none`, `none`, `none`;
F257 (A9) declares R-CL1087-1 then R-CL946-6 in turn; F147 R-CL584-1 then
R-CL614-1. Under (1) those ids vanish from check A while still in force: (1)
fails open on the live store. (3) would also clear F320, but a reading
parser that decides ownership from prose fails open the same way (a session
writing "A4's R-CLn-k" about its own reading), and a builder that names
another's id can say so in a correction. (2) is the gap.

## 3. Gap (R3)

**Missing:** a way for one hand-off record to take back another. **Today, in
its absence:** every record of a hand is read as standing; a session or the
assistant that re-records a section cannot retract what the first record
said, so a close stays refused on an id the build never declared (F320, on
R-CL1183-1), and the only cure is a ledger note or a hand-edit of the store.

**Built:** `record_handoff(..., corrects=DIGEST)` names, by
`handoff_digest` (sha256 of the stored record, 12 hex), an earlier standing
record of the same cluster and session; it is refused when no such record
stands. `uncorrected_handoffs` drops the corrected record from the reading,
and check A reads the union of the records that stand. The corrected record
stays in the store. `newest_handoff` is now the one selector for check H.

**What the mechanism does that the check does not require:** it is a general
correction act for every reader of the hand-off store, not a carve-out for
check A; it is refused unless the record it names exists and stands (a typo or
another session's digest cannot retract anything); it keeps the original
visible; and it leaves the cumulative reading of uncorrected reports exactly as
it was, so no id in force on any hand today drops out.

## 4. Classification

Engineering. No money, venue order, universe or compliance; no section-51 or
46.3 amendment; no append-only rewrite (the store gains a field, no row is
changed); no external send; no new number in a decision path (the digest
width, 12 hex, is chosen a priori to match the estate's short-sha habit; a
collision needs two records of one cluster and session, a few dozen at most).

## 5. Pre-mortem

Assume it failed in a month. Why?
- Nobody files corrections: the CLI flag (`tools/assignments.py report
  --corrects`) is not built yet (A5 holds the file, F160), so the assistant
  needs the library call. Owed, stated in the hand-off.
- A correction is filed against the wrong record: refused unless the digest
  names a standing record of the same cluster and session; listing them is in
  the refusal text.
- A later "none" was meant as a retraction and is still read cumulatively:
  that is the safe direction (fails closed), and the cure is a correction.
- A corrected record's notes are still read: harmless; notes are re-read READY
  at HEAD and admit nothing the standing records do not declare.

## 6. Research, graded

Read by a research leg, 2026-12-11. Every quote came through a fetch tool's
extraction, and the three PDFs went through a text converter: primary
sources, but read only in the sections quoted.

### 6a. Graded source table

| Grade | Source | Finding (verbatim) | Scope / depth |
|---|---|---|---|
| B | W3C PROV-DM (2013; a standards body, sells nothing), https://www.w3.org/TR/prov-dm/ | §5.2.2: *"A revision is a derivation for which the resulting entity is a revised version of some original."* §5.1.8: *"The entity is no longer available for use (or further invalidation) after invalidation."* | a data model; a revision is a NAMED link to the earlier entity, both kept; invalidation is an explicit act. Partial read |
| B | MHRA, "GXP Data Integrity Guidance and Definitions" Rev 1 (2018; a regulator, sells nothing) | §6.13: *"without obscuring or overwriting the original record"*; *"show all changes to, or deletion of data while retaining previous and original data"*. §6.15: corrections *"provide visibility of the original record"* *"and traceability of the correction"* | GxP records and audit trails; does not address cumulative reports |
| B | FDA, "Data Integrity and Compliance With Drug CGMP: Q&A" (2018; a regulator, sells nothing) | Q1.c: an audit trail *"allows for reconstruction of the course of events relating to the creation, modification, or deletion of an electronic record."* Q12: data *"cannot be modified without a record of the modification."* | CGMP records; asks that the change be recorded, not that it name its target |
| B | Fowler, "Retroactive Event" (2005; ThoughtWorks Chief Scientist, sells consulting and books) | *"For incorrect events we reverse the original event and mark it as rejected."* *"They stay in the event log to maintain history, but are otherwise ignored."* | pattern notes, no measurement; the correction targets ONE named event and the original stays |
| A | Shapiro, Preguiça, Baquero, Zawirski, "Conflict-free Replicated Data Types" (SSS 2011) | §6: *"last-writer-wins (LWW) rule ... LWW ensures a total order of operations, at the cost of losing concurrent updates."* | **argues the other way** (newest wins); scoped to one replicated value; the authors name the loss |
| B | same authors, INRIA RR-7506 (2011; academics, not peer-reviewed) | §3: *"the later one overwrites the earlier one."* §6.2: *"some updates are inherently lost."* | a single register holding one whole value, not entries that add |

### 6b. What the sources settle, and what they leave

- Settled: in an audited record and in provenance models, the original stays
  visible and a correction is traceable; Fowler and PROV put the correction on
  a NAMED target. That is the form built.
- Settled: the support for newest-wins (A, Shapiro et al.) is scoped to a
  register whose every write replaces the whole value, and its own authors
  name the cost, lost updates; the hand's reports ADD, so it does not carry
  over. That is the measured failure of section 8 (lost readings on F160).
- Left open: no source tests either rule on cumulative reports, a partial
  withdrawal, or parallel writers; the regulators require traceability, not a
  link. A correction here replaces a WHOLE record (a partial withdrawal is a
  whole record restating what stands); grade E if it ever needs measuring.

## 7. Reconciliation

- **Code** (what runs): check A joins every record; check H reads the newest;
  the store has no correction field; `correct_move` (CL-826) is the estate's
  one named-correction act.
- **Vault** (what was ruled): the hand-off form is five sections, "none" when
  empty (FIX_DRILL.md 2026-10-15); S6's rule for the append-only record is
  *"Correct in place, never rewrite wholesale: strike the wrong text ...
  append a dated note"*, i.e. the original stays and the correction is
  explicit.
- **Research** (section 6c).
- **Where they disagree, and why:** the proposed remedy (newest wins) agrees
  with check H's code, but check H asks "was a report received", for which the
  newest is right, while check A asks "what does the build declare", which is
  cumulative across a hand's reports. The cause is an assumption carried from
  one check to another, not a stale document. The vault's S6 sides with the
  explicit correction.

## 8. Own measurement (measured on this tree, 2026-12-11)

Store: the live handoffs store (`AS.handoffs(None)`), 629 records, 384
(cluster, session) pairs, 790 hands; ledger at HEAD bcfe8c44 for ruled ids.
Scripts in the scratchpad (`m1438.py`, `m1438b.py`), read-only.

- Within the records since each hand's own hand-out: 156 hands have more than
  one record; **27 hands carry an id in an earlier record that the newest
  record does not repeat.** Two of them are F320 (the correction case); the
  rest are additive reports (F160, F257, F147, F149, F150, F182, F32, F199,
  F230, F62, F246, F321 and others), of which F160 (A5) and F147, F321 are
  OPEN hands, where newest-wins would drop R-CL897-1, R-CL911-1/2, R-CL584-1/2
  and R-CL1402-1 from check A (R-CL1402-1 and R-CL96-1 are also declared by
  their addenda; the others are declared by the hand-off alone).
- Replay of F320 through `provisional_readiness`: refused on R-CL1183-1 at
  bcfe8c44 and after the build (no correction is on record yet); cleared in
  the planted world once a record names the first record in `corrects`.

## 9. Simulation

**Simulation leg (planted run):** tests/test_cl1438_check_a_newest_handoff.py

No figure, threshold or policy in a decision path moves, so no MC is owed
(drill step 13); the whole-store census of section 8 stands in its place.
Scenario coverage: the correction cures the F320 shape
(`test_plant_a_record_that_names_the_record_it_corrects_takes_back_its_id`);
the F160 shape keeps its id (`test_twin_an_uncorrected_later_none_retracts_nothing`);
a correction that adds an id is read (`test_twin_a_correction_that_adds_an_id_is_read`);
one record reads as before (`test_twin_one_record_alone_reads_as_before`);
the door refuses an unknown, foreign or already-corrected digest and keeps the
original (`test_the_door_refuses_a_correction_naming_no_standing_record`);
check H's selector (`test_check_h_reads_the_newest_complete_record`).
On an export of HEAD bcfe8c44: 4 RED (the plant, the adding correction, the
door, the selector), 2 green (both twins that need no new API). After: 6/6,
and the CL-1043 and CL-1051 suites 21/21.

## 10. Break-test, the seven items

- Reused holdout: none; no look is taken.
- Hindsight labels: none; a correction is filed by a named act at a date.
- Small N per cell: the census is the whole store (790 hands).
- Uncounted trials: none.
- Cost differences: none.
- A settled ruling it re-opens: none. CL-1043's rule (a declared
  self-resolved reading needs a READY note at the close) and CL-1051's (a
  ratified id owes none) stand unchanged; their suites pass. The proposed
  newest-wins remedy was the assistant's routing proposal, not a ruling.
- An existing module it duplicates: none. `correct_move` corrects a board
  move, not a report; its shape (`corrects`) is reused.

**Agreement:** the three legs agree that the original record stays and that a
correction is a new, explicit record (vault S6, the code's CL-826 precedent,
and the record-keeping sources). Where they DISAGREE: the hand's proposal and
check H's code say the newest record wins; the store measurement shows that
for check A's question the reports are cumulative and newest-wins drops
readings still in force on OPEN hands, so it was not built.

## 11. Stated limits, carried

- The CLI flag is owed: `tools/assignments.py report --corrects DIGEST` waits on
  A5's claim on that file (F160). Until then the correction is the library
  call `AS.record_handoff(..., corrects=AS.handoff_digest(row))`.
- F320's close clears only once a correction record names A1's first F320
  record (digest in the hand-off); none is filed by this build.
- Ownership of an id (gap 3) is not judged; a session names another's id in
  its record at its own risk and corrects it by name.
