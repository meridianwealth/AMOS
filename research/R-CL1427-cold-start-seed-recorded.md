# R-CL1427: the cold-start seed is applied on every allocating tick and recorded nowhere (F338 / CL-1427)

Session A2, worktree wt-A2, 2026-12-18. Dispatched from batch B-2026-12-18 (Hussain, 2026-12-18: "approved").
Claim F338-COLD-START-SEED-UNRECORDED taken at 06048f78; tree synced to 57b25495 before building (no surface file
moved in between). Found by A11 in the LEFTOVERS of research/R-CL1404-cold-start-class-key.md and by A6 in
research/R-FABRIC-CONTRACT-2026-12-10.md section 5.2 (e). Not ruling-held: the build records a figure already ruled
(P-R28) and moves no number in a decision path.

## Route (R4)

**The claim, file and quote.** `scripts/run_prospecting.py:435` (at 57b25495): *`from
adaptive_apex.prospecting.cold_start import seeded`* then *`evidence = seeded([`*: the merged evidence goes to
`allocate_attention`, whose rows are `adaptive_apex/prospecting/focus_allocator.py:409-413` *`event=FabricEvent.INDEX_VALUE,
... ev_basis=iv.basis`*; `iv.basis` (`attention_index.py:244-251`) names shrinkage, extractability, crowding,
depletion and exploration, and each `factor_basis` entry, but nothing about the seed. `cold_start.py:151`
*`def seed_note() -> str: """One line for ledger bases: what seeded, from where (R1)."""`* has no caller.

- **Step 1, our own cached data.** The live `data/prospecting/fabric_ledger.jsonl` (113,868,371 bytes, read
  2026-12-18): 4,989 INDEX_VALUE rows over 106 index days (2026-09-02 to 2026-12-18); **0** of them carry `seed`,
  `P-R28` or `cold` in `ev_basis`. Classes `crypto` and `equity` first indexed 2026-09-02; `commodity` and `forex`
  first indexed **2026-09-09**: two asset classes entered the index (the event on which contract Q18 re-arms C-D13)
  and no row says whether either was seeded (forex was not, until CL-1404 on 2026-12-11).
- **Step 2, the owner's docstring.** `seed_note`'s own docstring says it is the line *"for ledger bases"*; the
  `seed_coverage` docstring says *"a new asset class entering is the event on which C-D13 re-arms"*. Both owners
  intend a record; neither has a caller.
- **Step 3, the provenance and its scope.** C-D13 (contract section 4, line 125): evidence column *"first-phase rows
  of `fabric_ledger.jsonl`"*; Q18 ruled *"C-D13 stays, as one-time ... re-armed when the fabric starts from scratch
  or a whole new asset class or venue enters"*. The evidence the ruling names does not exist in the store.
- **Answered at step 3.** The defect survives: the ruled evidence column has nothing in it to grade.

## Differential

1. **The seed's record was intended and never wired** (locus `scripts/run_prospecting.py`, the `seeded([...])` call;
   `cold_start.seed_note` and `seed_coverage` with no caller). Evidence for: both functions exist with docstrings
   naming the ledger and C-D13; 0 of 4,989 index rows carry them.
2. **The seed is recorded elsewhere, in another store** (the presence store's documented tier, `class:*` rows from
   `presence_seeding.documented_from_inventory`). Evidence against: those rows record which effects are documented
   per class, not what pseudo-evidence a tick merged into which patch; the only reader
   (`bucket_admission.profiles_from_records`) skips them, and they carry no tick. Not C-D13's named column.
3. **The record is impossible without a new ledger event kind, so this is a governance question.** Evidence
   against: `FabricEvent`'s docstring says *"An eighth kind is a governance act"*, but no new kind is needed: the
   index basis already carries per-factor clauses (`PatchEvidence.factor_basis`, CL-1433), written into every
   INDEX_VALUE and FOCUS_DECISION row.

Separating evidence: (2) predicts per-tick seed rows somewhere; a search of `data/prospecting/` finds none. (3) is
answered by the existing factor_basis channel. (1) stands.

## Gap

Missing: a record, in the rows the allocator writes, of what the cold-start seed added to each patch and of which
classes received none and why. Today, in its absence, every INDEX_VALUE and FOCUS_DECISION row carries looks,
finds and spend with up to 10 pseudo-looks and 5.5 pseudo-finds merged in and no mark of it; a reader cannot
recover the measured figures, cannot grade C-D13 at the first phase, and cannot see a class entering unseeded
(forex, 2026-09-09 to 2026-12-11, silent for three months).

## Classification

Inside the delegation interval. No money, venue order, universe or compliance change. No amendment. No append-only
rewrite: rows are only appended, with a longer basis text. **No new number in a decision path:** the seed figures
(`SEED_FINDS_PER_EFFECT` 1.0, `SEED_LOOKS` 10.0, `GRADE_B_WEIGHT` 0.5, P-R28, a priori grade E) are unchanged, and
the evidence handed to the allocator is numerically identical (only `factor_basis`, a text field no index term
reads, grows by one entry). No index value, focus or promotion moves.

## Pre-mortem

Assume this failed in a month: (i) a later edit merges with plain `seeded` again: pinned by
`test_plant_the_tick_records_the_seed_through_the_declaring_merge` (the AST of `run_prospecting.py`). (ii) the
index-term transform (`pass_yield.apply`, fh300, the default) replaces `finds` after the seed, so a reader
subtracting the declared `+N finds` from an fh300 row would get a wrong measured figure: the clause says the
additions were made *"before any index-term transform"*, and the fh300 path keeps its own fit basis; looks and
spend are untouched by `apply`, so they stay exactly recoverable. (iii) the ledger grows: about 350 to 440 bytes per
row (measured below) on roughly 47 index rows and 8 focus rows a tick, about 22 KB a day against a 114 MB store.
(iv) the seed should apply only at the first phase (C-D13 says "seed the first phase"): the module applies it every
tick by design (*"the seed's influence decays exactly as real evidence accumulates"*); that is a separate question
and is not changed here (LEFTOVERS).

## Research

| Grade | Source | What it says | Bears on this build |
|---|---|---|---|
| A | Simmons, Nelson, Simonsohn, "False-Positive Psychology", Psychological Science 22(11), 2011 | Undisclosed analytic choices inflate apparent evidence; every choice that shaped a result must be reported with it. | A pseudo-prior merged into evidence is such a choice; it is reported in the row it shaped. |
| A | Gelman et al., *Bayesian Data Analysis*, 3rd ed., 2013, ch. 2 (informative priors as pseudo-observations) | A conjugate prior is equivalent to pseudo-counts; posterior summaries should state the prior so data and prior can be separated. | The clause gives the exact pseudo-counts, so the data part is recoverable by subtraction. |
| B | Kleppmann, *Designing Data-Intensive Applications*, O'Reilly 2017, ch. 11 (event logs record inputs, derived state is recomputable); the author sells the book and training | Record the inputs a derived value was computed from, not only the derived value. | Shapes: record the additions next to the merged figure. |
| C | Common logging advice that verbose rows cost storage and should be summarised once per run (vendor blog posts on log volume) | **Argues the other way:** one summary row per tick, not a clause per patch. | Rejected: no event kind exists for a tick summary (adding one is a governance act), and a per-tick row cannot tell a reader which figures in a given INDEX_VALUE row were seeded. The per-tick summary is printed to the tick's output instead (`seed_coverage`). |

**Decided on** our own measurement (D, below) and the ruled C-D13 evidence column; A sources fix that a prior must be
stated with what it shaped; B shapes the per-row form; C is answered.

**Simulation leg (planted run):** tests/test_cl1427_cold_start_seed_recorded.py

## Reconciliation

Code (what runs): the seed is merged, unrecorded; two recording helpers exist with no caller. Vault/ruling (what was
intended): C-D13 graded from first-phase ledger rows; Q18 re-arms on a new class. Research: a prior must be stated
with what it shaped. They disagree because of **an unbuilt intent**: `seed_note` was written for ledger bases on
2026-09-03 and never wired, and `seed_coverage` (CL-1404) left its wiring to `run_prospecting.py`, held by another
session that day. Not a stale document and not an overturned assumption.

## Measurement (measured on this tree)

- Live `fabric_ledger.jsonl` (read-only, 2026-12-18): events LOOK 109,326, INDEX_VALUE 4,989, FOCUS_DECISION 1,016,
  SHADOW_CHALLENGE 128, SHADOW_PROMOTION 31; INDEX_VALUE rows with any seed mark: 0. Index days 106 (2026-09-02 to
  2026-12-18). First index day per class: crypto 2026-09-02, equity 2026-09-02, commodity 2026-09-09, forex
  2026-09-09.
- The new clause on this tree: crypto 352 characters, equity 437, forex 351, an unknown class (`bond`) 169.

## Simulation

None: no figure, threshold or policy moves; the allocator's numeric input is unchanged. The planted run is the
test file named above.

## Plants

`tests/test_cl1427_cold_start_seed_recorded.py`: 6 plants RED on HEAD 57b25495, 2 twins GREEN
(`research/data/R-CL1427/plants_on_head_57b25495.out`). After: 8 of 8 GREEN. The plants: every seeded patch
declares its additions and effects; the measured figures are recoverable by subtracting the declared additions; a
class outside `ASSET_CLASSES` leaves a trace naming the C-D13 / Q18 re-arm and its figures are untouched; a known
class with no mapped effect is declared deliberate, never as a re-arm; the clause reaches every INDEX_VALUE and
FOCUS_DECISION row end to end through `allocate_attention`; the tick merges through `seeded_and_declared`.

**Tests.** New file: 8 collected, 8 passed after (6 failed, 2 passed on HEAD). Focused (`tools/suite_time.py focused --base 57b25495 --paths` on the three changed paths, `-n 8`): 258 collected, 258 passed (research/data/R-CL1427/focused_build.txt). `tests/test_cl1404_cold_start_class_key.py` is in the focused set and passes unchanged.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply (nothing fitted
  or chosen).
- A settled ruling it re-opens: none. P-R28's figures, Q18's one-time ruling and C-D13's 2026-09-01 result (unmet,
  kept) stand; this only makes the re-arm checkable.
- An existing module it duplicates: none. It wires `seed_note` and `seed_coverage`, which existed with no caller,
  through `factor_basis`, which existed for exactly this (per-factor basis clauses into the index basis).
  `seeded` is kept as the pure merge, so `tests/test_cl1404_cold_start_class_key.py`'s twin (an unmapped class's
  evidence is returned unaltered by `seeded`) still holds.

## What the mechanism does that the check does not require (R3)

The check needs C-D13 gradable from first-phase rows. The build also: declares the seed on EVERY allocating tick,
not only the first phase, so every later re-arm (a fresh start, a new class) is gradable too; writes the exact
additions so the measured figures are recoverable from any row; separates a deliberate non-seed from a class the
vocabulary does not know, in the row itself; and prints the per-tick coverage to the tick's output.

**Agreement:** the code (merge with no record, two unwired helpers), the store (0 of 4,989 index rows marked;
commodity and forex entered 2026-09-09 untraced) and the ruling (C-D13's evidence column; Q18's re-arm on a new
class) agree the seed was meant to be recorded in the ledger and is not. They disagree on nothing measured; the
one open question, whether the seed should apply beyond the first phase, is the module's design against C-D13's
wording and is recorded below, not changed.

## LEFTOVERS

- C-D13 says *"seed the first phase"*; `cold_start.seeded` applies the seed on every allocating tick by design
  (its decay argument). Whether a phase-bounded seed is wanted is a reading of P-R28 against C-D13, not decided here.
- Rows written before this build stay unmarked (append-only); a reader of 2026-09-02 to the build day reconstructs
  the seed from `cold_start.py` at that date's commit, as this note does.
