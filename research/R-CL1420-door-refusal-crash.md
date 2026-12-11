# CL-1420: the fault door's SHARED_LOCUS_UNREASONED refusal crashes before its REFUSED line

Cluster F27-FAULT-INTAKE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-11.

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1420: *"the dry run composes the preview row with the
shared-locus relations before returning on the refusal, and the relation text indexes the draft's `related`
by every shared row, so a draft without `related` raises KeyError"*.

Step 2, the failing thing's own docstring. `row_relations.relation_text`: *"The sentence the door appends to
the Today cell, so the cross-reference lands in the row."* It is written for a LANDING row, and indexes
`related[cl]` for every shared row. `tools/log_fault.py` `run` calls it, through `fault_intake.compose_row`,
for the PREVIEW row before `if fatal: ... return 1`. The validator in the same door, `fault_intake.validate`,
refuses exactly the drafts the preview then crashes on: *"OPEN row(s) already cite a site this draft cites
... give `related` a relation"*. Two owners in one door disagree on whether a missing relation is a state
the composer must handle (clause (a)): that is the finding. Answered at step 2.

## Differential

- **D1, the preview composes a landing row from a refused draft** (the composer has no preview mode): predicts
  the crash on every shared-locus draft without `related`, dry run only, nothing written. **D2, the screen and
  the composer read different hit sets** (validate re-reads rows; the preview re-runs `shared`): predicts a
  crash also for drafts that DO give `related`. Separated by the twin: the same draft with `related` conforms
  on HEAD (tests/test_cl1420_door_refusal_prints.py twin, green on HEAD), so D1. A12's reproduction agrees
  (with `related` given, both dry runs conformed).
- **D3, the landing path crashes too**: ruled out by reading the write path: inside the lock `run` calls
  `relation_problems` and raises `IntakeRefused` before `compose_row`. But `compose_row` itself has no guard,
  so any other caller would crash the same way: the third plant pins a named refusal there.

## Gap

What is missing: a preview mode for the relation text, and a named refusal where a landing row would be
composed without a relation the screen requires. What the system does today: the door prints the
SHARED_LOCUS_UNREASONED problem, then a `KeyError` traceback; the row preview and the `REFUSED:` summary never
print. Nothing is written (the write path is after).

## Classification

Fault-door tooling. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only rewrite
or external send. No new number: `MIN_RELATION` is reused as it stands (`relation_problems`).

## Pre-mortem

Assume this failed in a month. (1) The preview's owed marker leaks into a LANDED row: not possible, since the
marker is written only with `preview=True`, which only the dry-run preview passes; the landing path still
refuses before composing, and `compose_row` raises `IntakeRefused` if reached. (2) A relation shorter than
`MIN_RELATION` that landed before now refuses at `compose_row`: the screen already refused it fatally, and the
in-lock check already refused it, so no row could land that way before either. (3) Another caller of
`compose_row` relied on the KeyError: searched (Grep `compose_row\(|relation_text\(`, this tree):
`compose_row` with `hits` is called only from `tools/log_fault.py` (preview and write) and the tests; the
other callers (`fault_intake.py` line 333, `scripts/mc_fault_intake.py`) pass no hits. `relation_text`'s one
other caller, `scripts/mc_cl1262_intake.py` line 104, gives a 51-character relation for every hit, so its
output is unchanged.

## Own measurement (measured on this tree, cb06e7ed, 2026-12-11)

The plant on HEAD: 3 of 4 tests red with `KeyError: 'CL-1180'` (the two plants and the preview twin, which
calls the new keyword), the door twin green. On the build: 4/4 green. A12's reproduction on 96c8d4ec (vault
row CL-1420): two drafts, one citing `scripts/run_health_watcher.py:44` (shared with CL-1378), one citing
`scripts/run_backup_nightly.cmd`, each crashed the same way.

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Nielsen, J. (1994), "10 Usability Heuristics for User Interface Design", Nielsen Norman Group (sells usability consulting and training) | (paraphrase, not a quote) heuristic 9: error messages say precisely what the problem is and suggest a solution | the door's REFUSED text is its guidance; a traceback hides it |
| A | Shore, J. (2004), "Fail Fast", IEEE Software 21(5) (argues the other way) | (paraphrase, not a quote) let an error surface immediately and visibly rather than continue in a bad state | the crash is loud and wrote nothing, so a "fail fast" reading would keep it; the build keeps failing fast where it matters (a landing row without a relation raises, named) and only stops a refused preview from crashing past its own refusal |

Both are paraphrased from memory, not fetched in this run, and are marked so; neither decides the build, which
rests on the door's own refusal (Route) and the plants.

## Simulation

None owed: no figure, threshold or policy moves.

**Simulation leg (planted run):** tests/test_cl1420_door_refusal_prints.py

## Break-test (drill step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no figure). A
settled ruling it re-opens: none (CL-1228's relation rule is kept, enforced in one more place). An existing
module it duplicates: none; `relation_problems` is reused rather than a second owed-test.

## What the mechanism does that the check does not require (R3)

The plants require only that the dry run prints REFUSED. The build also makes `compose_row` refuse BY NAME for
any landing caller (a guard the write path had only by its call order), and marks in the preview which shared
rows still owe a relation, so the invoker sees the row as it would land and what to add.

## Reconciliation

Code: the validator refuses a missing relation; the composer assumes it cannot happen. Vault: CL-1228's ruled
behaviour, a refusal naming the shared rows. Research: an error report states the problem and its remedy. All
three agree on the refusal; the composer was behind the door's own screen.

**Agreement:** code (the screen), vault (CL-1228, CL-1420) and research agree the refusal is the last word;
Shore's fail-fast argues for keeping the crash, answered by failing fast, by name, on the landing path only.
