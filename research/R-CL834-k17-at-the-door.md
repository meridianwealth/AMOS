# R-CL834 — the fault door admits K17 for rows the protocol reference does not name

Session A9, worktree wt-A9, F27-FAULT-INTAKE, row CL-834 (logged 2026-11-17). Base measured: repo 07956b4a.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/fault_intake.py` `validate`, the class check at
base: *"`{k!r} is not in benchmark.CLASSES ... nor K00:<reason>`"* — it refuses an unknown class and a K00 without
a reason, and nothing else. `tests/test_protocol_lens.py`
`test_k17_is_a_class_twinned_and_the_nine_reference_rows_moved_to_it`: *"a row moved to K17 is one the reference's
own mapping names"* — `assert set(moved) <= claimed`.

Steps, in order: (1) cached data — git history of `benchmark.py` (below); (2) the failing thing's own docstring —
`validate`: *"Every reason the row would land unreadable by one of its consumers"*; the K17 pin is such a consumer
and the docstring's own scope covers it; (3) provenance and its scope — K17 was added 2026-10-04 (4a5ac91c) for the
external protocol reference's rows, scoped to `config/protocol_reference.yaml`'s `faults:` mapping by the pin;
(4) who consumes the class — the pin, `benchmark.py`'s planters, the lens; (5) the store — 14 K17 additions in
history, 9 later reclassed by hand; (6) the ledger — no ruling widens K17. **Step 2 answered**, clause (a): the
door's own docstring promises every consumer's reading, and the pin is a consumer it does not read.

## Differential

1. **The door's class check does not read the K17 mapping** (chosen). Evidence: every one of the 9 reclassed rows
   passed the door and was caught by the pin afterwards.
2. **The pin is too strict and should accept any K17.** Rejected: K17 means "an item of the external reference",
   and its planters and lens read that mapping; a K17 on another row is a misclassification, which the 9 reclasses
   (each to K00:design or K09) confirm. Changing the check to accommodate the build is barred by R3 anyway.
3. **Drafters should be told.** Already tried in effect (A1 reclassed two drafts by hand, aa9e1f0f); five more
   landed the same week. A rule a human must remember is the defect the door exists to remove.

`fix_loop.py diagnose` is not run: CL-834 is not in the checker's queue.

## Gap (R3)

**Missing:** the door refuses K17 unless the reference's mapping names the row, at validate on the preview id and
inside the door's lock on the issued id.
**Today in its absence:** a K17 on any row lands in FAULT_CLASS and reds the pin for every session until a
reclass commit (CL-749, CL-825, CL-826 in one week; the F96 close blamed the same red on b5ca0201).

**What the mechanism does that the check does not require:** it reads the same mapping the pin reads (one source),
so a row the reference is extended to name can be classed K17 in that commit; it checks the ISSUED id inside the
lock, so a preview that moves cannot slip through; it says the way out (K00:design, or extend the mapping); an
unreadable reference refuses K17 (fail-safe) rather than admitting it; and the audit of existing rows reads each
row by its own id, so the 11 rows K17 holds now stay clean.

## Classification

Not parked. No money, order, universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no external
send; no new number in a decision path. The register's needs-ruling cell reads `no`.

## Pre-mortem

Assume it failed in a month. Why?
- **A new reference item names a row being logged now.** The id is unknown until the lock; the drafter classes it
  K00 and moves it to K17 in the commit that extends the mapping. Stated in the refusal's words.
- **The reference file moves or is renamed.** K17 is then refused everywhere (fail-safe), and the pin reds on its
  own read; the twin `test_cl834_twin_the_pinned_k17_rows_are_exactly_rows_the_door_admits` reds too.
- **A writer that skips the door adds K17.** Out of scope; the door's own mtime guard names such a writer.

## Research, graded

| Grade | Source | What it says | Bearing |
|---|---|---|---|
| A | Saltzer & Schroeder 1975, Proc. IEEE 63(9) | fail-safe defaults; economy of mechanism | refuse K17 unless named; one mapping read by door and pin |
| A | Shingo 1986, *Zero Quality Control: Source Inspection and the Poka-yoke System* (Productivity Press) | catch the error at the source, before it becomes a defect downstream | the check moves from the pin (downstream) to the door (source) |
| A | Graber, Franklin & Gordon 2005, Arch Intern Med 165 | premature closure | the differential |
| A | Mitchell, Russo & Pennington 1989 | prospective hindsight | the pre-mortem |
| D | **Argues the other way:** the door's own CL-363 lesson (`propose_clusters`, "a NARROWING, never the choice") | a door that decides for the drafter can be wrong where the drafter knows better | honoured: the door does not choose a class; it refuses only the one class whose membership is a fixed mapping, and names the alternatives |

Decided on A: source inspection with a fail-safe default.

## Reconciliation

- **Code:** the door accepts K17 for any row; the pin refuses it after the fact.
- **Vault/record:** K17 is the external reference's class; nine rows reclassed by hand.
- **Research:** catch the error at its source.
- **Why they disagree:** an unbuilt intent — K17's membership rule was written into the pin and never into the
  door, which predates K17.

## Measurement on our stores

Measured on this tree 2026-11-20 (repo 07956b4a), git history of `adaptive_apex/health/benchmark.py`: 14 lines
ever added `"CL-n": "K17"`. The reference names 5 of them (CL-44, 58, 89, 97, 191); the other 9 (CL-305, 615,
616, 620, 621, 717, 749, 825, 826) were all reclassed later and none is K17 now. The reference names 14 rows; FAULT_CLASS holds 11 as K17,
every one named. The audit of existing rows (`audit_existing`) gains 0 CLASS_K17_UNREFERENCED.

## Simulation

**Simulation leg:** scripts/mc_cl834_k17_door.py

A replay of history to 07956b4a, pre-registered here before its first run (R24 literal in the script):
- **N1** the 9 unnamed additions refused, 9 of 9
- **N2** the 5 named additions admitted, 5 of 5
- **N3** every current K17 row admitted
- Plants: `--plant none` (the door before) must break N1; `--plant all` must break N2 and N3.

RESULT (run 2026-11-20, records `artifacts/mc_cl834_k17_door/mc_cl834_2026-11-20*.json`): **GREEN** — N1 9 of 9
unnamed additions refused, N2 5 of 5 named admitted, N3 all 11 current K17 rows admitted, nothing else refused.
`--plant none` **RED** (N1: none refused). `--plant all` **RED** (N2 and N3).

A finding made while building, recorded: the gate first imported `fault_intake`, and the focused set's
`tests/test_fault_intake.py::test_nothing_unattended_can_call_the_door` (HC-39d: no script but the door's own
gate imports the door) went red. The membership reader moved to `adaptive_apex/governance/protocol_class.py`,
which the door re-exports and the gate reads; the run above was repeated after the move with the same verdicts.

## Break-test before adopting (the seven)

- **Reused holdout:** the 9 reclassed rows are the defect's own evidence; N2/N3 are the twins.
- **Hindsight labels:** "reclassed later" is a recorded act, not a judgement; the label is the mapping.
- **Small N per cell:** 14 additions; stated.
- **Uncounted trials:** one design.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none; the K17 pin's rule is enforced earlier, not changed.
- **An existing module it duplicates:** none; the mapping is read from the one file the pin reads.

**Agreement:** the three legs agree: source inspection (Shingo), the store (nine hand reclasses, each caught
downstream by the pin) and the replay (9 of 9 refused, 5 of 5 kept) say the check belongs at the door. They
DISAGREE on one point the replay cannot settle: it reads today's reference, and CL-191 joined the reference the
day it was classed, so on that day a door check would have needed the mapping extended in the same commit - which
is exactly the route the refusal names.
