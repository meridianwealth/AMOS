# R-F4 — the allocator's learner ("allocator slot-score weights"), measured from the scheduler's own records

*2026-09-20, sixth session. Addendum 21 row F4, the first of the five spec
learners with no analyzer (allocator first because its scheduler exists).
Research → break-test → MC → build.*

## 1. What exists (measured, not recalled)

**What the learner is.** `testing/scheduler.py` (T-R16, P5 fix 1, ratified
2026-08-30): the slot score E × W × D ÷ F *"adds no estimator, only a
product"* — there is no weights vector to learn. What the allocator learns
BY are the research-lane FILE VERSIONS the module *"reads and records, never
as arguments a run can vary"*: the envelope (`config/slot_envelope.yaml`,
T-R18 — *"Version history is git; changing this file is a RESEARCH-LANE act
(batch/phase boundaries only)"*) and the thresholds version each batch
records. Every allocation run writes a full candidate table to the tester's
telemetry as a `shape: batch` row with `batch_id ALLOC-<day>-<trigger>`,
`envelope_version` and `thresholds_version` (`telemetry_store.write_batch`).

**The records today.** Envelope versions in git: **2** (2026-08-30
envelope-v0-zero; 2026-09-01 envelope-v1-micro-dynamic, ledger addendum
160). Allocation batches in `data/tester/telemetry.jsonl`: **0** of 5,822
rows (`candidate_table` appears nowhere; every row is `shape: period`). The
paper book (`t2_status.json`): REFUSED 7 · HOLDING_AT_T1 5, max matured
n = 1 against the tester's own floor of 20 — nothing has met the T2 gate,
so no evidence is pending that the weights could move on.

**How the estate grades a learner.** `learning_health.learner_receipts`:
five questions plus H58's *revocable*, one receipt each, `SKIPPED` for
unmeasured — never GREEN; the tester's analyzer is the shape (disciplined
measurable now, the rest NAMED-unmeasured until verdicts mature). Receipts
are folded per `H32.<group>` by `reporting/learner_projection.GROUPS`; a
learner named by no group is listed under `unmeasured_learners` on the
page — "allocator slot-score weights" was one of the five (C3).

## 2. The gap, named

No analyzer read the allocator's records, so its card could not exist and
the page said *no analyzer measures this learner*. In its absence: an
envelope version landed between two allocation batches off any boundary
(the P5 fix-1 violation) would be invisible; an envelope frozen for two
phases while a promoted strategy waited would be invisible; and the honest
state today — nothing to learn from yet, and why — was not on record.

## 3. Alternatives weighed

1. **Grade not_frozen GREEN because the envelope "moves when evidence
   crosses" and no evidence has crossed.** A tick no evidence earned — the
   B-053 class in mirror image. **Rejected**: SKIPPED, naming the states and
   the matured floor; the MC plant is exactly this alternative.
2. **Read the envelope's version ids from the file's own header** instead
   of git. Undated, so discipline against batch dates is unmeasurable.
   **Rejected** — git history (T-R18's own record); unreadable → SKIPPED.
3. **Count the thresholds version as a second learned file.** No batch has
   recorded one; `thresholds-v0` is a default argument. Recorded, not
   counted until a batch carries it.
4. **Treat any version between two batches as chasing.** A version on a
   phase start or on a batch day is the boundary itself. Excluded by the
   rule, pinned.

## 4. Proposal (built)

**OneClick `adaptive_apex/health/allocator_learning.py`** (its own module;
`learning_health` untouched): `envelope_versions` (git log days),
`allocation_batches` (ALLOC batch rows), `off_boundary_updates`,
`evidence_pending` (the paper book's states and n against the tester's
floor), `analyze_allocator_learning(run_on, root)` → six receipts on
component 43 (Deployment scheduler), `H32.allocator.<q>`: disciplined
(GREEN with the counts / RED with the off-boundary days / SKIPPED when the
history is unreadable), not_frozen (SKIPPED naming what it waits on unless
evidence is pending; then AMBER at two unchanged phases), improving /
not_overfitting / forgets_correctly SKIPPED and named until the first
batch, revocable GREEN from the git history. `learner_projection.GROUPS`
gains `("allocator", "the allocator's learner", "PR", (LEARNER,))`; the
weekly heavy run and the manual runner call the fourth analyzer. Pins +7;
MC gate `scripts/mc_allocator_learning.py` (300 GREEN; `--plant-vacuous-
green` RED in 74 of 300).

**Charter:** no page change — the card renders from `L.learnerCards` as
C3 built it; the unmeasured list loses one name. Live proof: the manual
measurement files six receipts marked manual and the next emit carries a
fourth card (`live_proof_c3.js`'s route).

## 5. What the mechanism does that no check requires (R3)

The day the first allocation batch lands, the allocator's card reads its
first measured discipline against real batch dates; the day a strategy
meets the T2 gate, an envelope that then sits unchanged for two phases
reads AMBER on the crew page; until then the card says, in the record's own
numbers, why nothing can be graded yet — which is the honest state of a
scheduler that has never been asked to allocate.

## 6. Recorded, not built

- The thresholds version as a second learned file (no batch records one
  yet).
- `improving` needs a no-learning counterfactual allocation series beside
  the live batches — the scheduler's `counterfactual_allocation` sentence
  is prose today; a structured counterfactual table is the backend
  track's.
- The four remaining uncovered learners (edge map regime weights, family
  conventions, owner calibration, goal contract versions) — one per
  session, per addendum 21.
