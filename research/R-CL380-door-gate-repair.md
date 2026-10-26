# R-CL380 — F27's fault-door gate could never read GREEN on a healthy door

Session adaptive-apex-oneclick-prod-49, 2026-10-26. Ruled by Hussain, option
(a+), ledger addendum 868 (*"f27 a+ yes"*). A check repair: it was ruled as its
own act, before this build, on the CL-341 / CL-364 precedent.

## 1. The gap (R3, named before the build)

`scripts/mc_fault_intake.py`, default mode, is F27's door gate. It grades each
healthy twin `{"green": rc == 0 and changed}` on its own `HEALTHY` draft, and
that draft carried no `owner_module`. The door has refused a draft with no
owner module since 6cfdbd56 (2026-10-08) with `REFUSE OWNER_MODULE`. So no
twin could pass, and the gate could not read GREEN on a healthy door. The
gate's only record, `artifacts/mc_fault_intake.json`, is dated 2026-10-07.

**What the system did in the gap's absence:** for 18 days the door gained
seven rules that no gate exercised. Anyone re-running the gate got RED and
could not tell a broken door from a stale draft.

**What the build does that the check does not require:** I1 to I4 only
require plants RED and twins GREEN. The build also:

- makes the gate HERMETIC. Its own assignments ledger is used, so no run reads
  the live one.
- gives the gate and the test suite ONE healthy draft, so the two cannot drift
  again.
- plants the six newer rules.
- makes the replay leg measure something. Before the fix it read *"278 of 278
  would be refused"*, all `OWNER_MODULE`.

**The check is unchanged:** I1 to I4, the race size and the seeds are read
exactly as before.

## 2. Station 1 — the row's claim, re-measured

The break test ran four variants of the real gate on scratch copies
(seed 20261007; the adopted variant on seed 7 as well):

| Variant | Verdict |
|---|---|
| V0, as committed | RED: 15 of 16 plants RED, **0 of 16 twins GREEN**, door race NOT clean; replay 278 of 278 refused |
| Va, option (a) alone: the shared draft and hermetic estates | GREEN: 16 of 16, 16 of 16; replay still 278 of 278 refused (vacuous) |
| Va+, (a) plus seven new plants | RED: 2 of the 7 new plants were wrong, and the door was right on both (§9) |
| **Va+2, the ruled (a+)** | **GREEN on both seeds: 22 of 22 plants RED, 22 of 22 twins GREEN, race clean; replay 6 of 278 refused** |

The row's claim held: the committed gate is RED, and it is RED because of the
draft.

## 3. Sources, graded

| Grade | Source | What it says | What it decides here |
|---|---|---|---|
| A | Y. Jia and M. Harman, "An Analysis and Survey of the Development of Mutation Testing", IEEE TSE 37(5), 2011, pp. 649-678 (read from the PDF) | *"The mutation score (MS) is the ratio of the number of killed mutants over the total number of non-equivalent mutants."* Also: *"program equivalence is undecidable. The equivalent mutant problem has been a barrier"* | The gate's plants are mutants of a healthy draft. A score is meaningful only when the unmutated program passes. With 0 of 16 twins GREEN, every "killed" plant also killed the healthy draft, so V0's 15 RED plants measured nothing. The denominator is the NON-EQUIVALENT mutants: `WHERE_PATH_ABSENT` (`fatal=False`, *"fine if its absence IS the fault"*) is an equivalent mutant of a healthy draft. It is excluded rather than planted, which is what the break test found. Counted from the code on 2026-10-26: the door's `fault_intake`, `assignments` and `log_fault` emit 23 codes, of which 22 refuse. Under (a) alone, 14 of the 22 were planted; under (a+) 20 of 22, with `ROUND_TRIP` and `SHAPE` unplanted (§10). The gate's 22 plants are those 20 plus its two write-level plants. *(The proposal said "7 of the door's 20 refusal codes"; that count was wrong, and this one replaces it.)* |
| B | G. Meszaros (ClearStream Consulting; sells consulting and the book *xUnit Test Patterns*), PLoP 2004 paper on test-fixture patterns (hillside.net, gmeszaros0; read from the PDF) | *"To avoid a 'Test Run War', each test runner must have its own copy of the test fixture."* | Part (2): each planted estate carries its own assignments ledger, and no run reads the live ledger that peer sessions write. |
| B | the same paper, ARGUING THE OTHER WAY | *"Another problem associated with Prebuilt Fixture is 'Fragile Fixture'. This occurs when tests fail merely because we've added additional objects/rows to an existing test fixture."* | Against part (1): sharing one healthy draft between the gate and the test suite means an edit to the test's draft changes the gate. Reconciled in §4. It shaped the choice; it did not reverse it. |

## 4. Reconciliation — code, vault, research

- **Code.** `tests/test_fault_intake.py` `healthy()` carried `owner_module`
  from the day the rule landed. The gate's copy did not. Two copies of one
  fact drifted, which is the CL-380 mechanism exactly.
- **Vault.** The CL-380 row says the same, and the ruling names the five parts.
- **Research.** The A source says a plant set is only evidence while the twin
  passes. The B source warns that a shared fixture couples its users. That
  coupling is the intended property here. If someone edits the test's draft
  so that the door refuses it, the gate goes RED in the same act: the failure
  is the signal, not fragility. The alternative the proposal named was a
  drift-guard test asserting the two copies are equal. It is as honest but
  keeps two copies and adds a check, so the single copy was taken.

## 5. Designs considered

- **(a+), ruled and built.** Five parts:
  1. `shared_healthy()` reads `tests/test_fault_intake.py` `healthy()`. The
     `--cl363` legs read it too (`CL363_HEALTHY`), so the file has no copy
     left.
  2. Every estate carries its own assignments ledger with F27 handed in it.
     Every door call, including the race subprocesses, passes `assign_root`
     and the fixed `PLANT_DAY`.
  3. Six plants, each with its twin: `OWNER_MODULE`, `OWNER_MODULE_NOT_FIRST`,
     `NEW_CLUSTER_TIER`, `NOT_JOINED_UNREASONED`, `OWNER_CONFLICT` and
     `OWNER_FIELDS`.
  4. The replay drafts `owner_module` from the Where cell's first path.
  5. `drop_classes_ahead` (one helper, shared with `--cl363`) removes
     `FAULT_CLASS` entries for ids the estate's log copy has not issued.
- **(a) alone, rejected by measurement.** It is GREEN but plants none of the
  newer rules, and its replay is vacuous.
- **Leave it, rejected.** The gate cannot read GREEN at all.

## 6. Pre-registration (E)

Fixed by the ruling before this build: I1 to I4 unchanged. GREEN requires
every plant RED by its own code, every twin GREEN, a clean door race on both
fixed seeds and a visible old-route collision. Nothing was tuned after a run.

## 7. The measurement

`scripts/mc_fault_intake.py` was run on 2026-10-26 on this build, against the
live vault (288 rows since CL-100):

- **Verdict:** GREEN, 22 of 22 plants RED, 22 of 22 twins GREEN.
- **Door race:** clean on both seeds (8 processes, 8 rows, 0 duplicates).
- **Old route:** 5 and 7 duplicate ids.
- **Replay:** 6 of 288 refused, each for a real reason: CL-100
  `EVIDENCE_UNDATED`; CL-128, CL-251, CL-252, CL-267 and CL-268
  `RULING_CELL`.
- **Record:** kept under the gate's own folder in `artifacts/` (see the
  addendum).

## 8. The break-test checklist

- **Reused holdout:** none. The plants are constructed, not selected.
- **Hindsight labels:** none. Each plant's code is the door's own refusal
  code.
- **Small N:** each rule is planted alone, and N=1 per cell is the design. A
  plant either kills or it does not.
- **Uncounted trials:** four variants, all counted in §2.
- **Cost:** about 34 s a run.
- **A settled ruling re-opened:** none. HC-39d is kept, because the legs stay
  in this file.
- **A module duplicated:** none. The build removes a duplicate.

## 9. Defects found by running it (the break test)

1. `WHERE_PATH_ABSENT` is `fatal=False` by design, so planting it was wrong.
   It is an equivalent mutant (§3).
2. `OWNER_FIELDS` can only fire on an UNOWNED cluster, because of the order
   in `assignments.owner_check`. It is planted on a new cluster.

## 10. Limits

- `ROUND_TRIP` and `SHAPE` stay unplanted. Neither can be reached alone
  through a draft, and a plant that needs a broken renderer is no longer a
  draft mutant.
- The gate imports a test module, so a script now depends on `tests/`. A
  release exports both, so the dependency holds in every place the gate runs.
- `PLANT_DAY` is fixed (2026-10-23). A door rule keyed to the calendar would
  need its own plant.

**Agreement:** the three legs agree. The A source says a plant set is
evidence only while the healthy twin passes. The break test measured that the
committed gate violated this (0 of 16 twins), and that (a) alone left 7 rules
unkilled. The real gate run on this build reads GREEN with 20 of the door's 22
refusal codes killed, and a replay that refuses for real
reasons. The B source's warning against a shared fixture is the one
disagreement. It is resolved in §4: here the coupling is the property the fix
wants.
