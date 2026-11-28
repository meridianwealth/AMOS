# Oracle repair — predictions, recorded BEFORE the reference is edited

**Date:** 2026-08-14
**Act:** reference repair of three byte-pinned oracles — `j2_1_oracle`,
`k1_3_oracle`, `k2_2_oracle`.
**Base:** `a8991f1` (K3 committed). Working tree clean. Fidelity test green,
30 passed.

> **THIS FILE IS COMMITTED STRICTLY BEFORE ANY ORACLE EDIT.**
> A prediction recorded in the same commit as the change it predicts is a
> post-hoc assertion, which addendum 43 forbids. The whole value of the
> exercise is that these verdicts were written down while they could still be
> wrong.

---

## The rule this act is judged by

**A repair leaves every currently-scored verdict UNCHANGED.** A verdict that
moves is not a repair — it is re-parameterisation, and the act STOPS.

The distinction matters because both look identical in a passing suite: an
oracle edited until a scenario passes, and an oracle corrected so it measures
what it always claimed to. Only the prediction separates them.

---

## Step 0 findings — the ground this rests on

**The reference is present** at `C:\dev\AdaptiveApex\meridian-reference\`,
and `scenarios/family_hjk.py` is on disk.

**Each Apex port is byte-identical to its reference today.** The fidelity test
passes 30/30, and the ported body of `family_hjk.py` hashes to
`b08358c105b3feb25049073be73c661abbd985c8fd6acb7c0eee1a4e8260c8d8`, 42121
bytes, matching both the pin and the reference file on disk.

*(A whole-FILE comparison shows 43361 vs 42121 bytes. That is not drift: the
fidelity test compares the body BELOW the port sentinel, and the 1240-byte
difference is the Apex port header. The first comparison run asked the wrong
question and is recorded here so the same wrong question is not asked again.)*

**So the sync in step 3 is clean**: the three bodies differ from the reference
only by the operator's step-2 edits.

---

## CURRENT VERDICTS, MEASURED

```
  J2-1: RUN              PASS   class=None
  K1-3: RUN              PASS   class=None
  K2-2: NOT_INJECTABLE   route=UNCLASSIFIED
```

### One premise correction

The instruction describes K2-2 as **BLOCKED**. It is **UNCLASSIFIED** —
`classify("K2-2").evidence.route` is `UNCLASSIFIED` and `is_classified` is
`False`. It sits in the generic fall-through, not in a decline table with a
named unblocker.

That changes what this repair does for it: lifting the ceiling does not move
it from BLOCKED to scoreable, it removes one of the reasons it could not be
classified in the first place. The K2 build must still both classify **and**
score it.

---

## PREDICTION 1 — `j2_1_oracle` (float-fragile modulo)

**The defect.** `abs(e.rounded_qty % e.lot_size) > FLOAT_TOLERANCE` at a
tolerance of 1e-9. Binary floating point makes this reject correctly-rounded
quantities:

```
  0.12 / 0.01  ==  12.0                    <- exactly twelve lots
  0.12 % 0.01  ==  0.009999999999999993    <- oracle: NOT a multiple
```

**J2-1's builder declares a 0.25 lot precisely to dodge this**, with the
defect disclosed (addendum 73). The scenario therefore does not currently
exercise the defective path.

| | verdict | reasoning |
|---|---|---|
| **BEFORE** | **PASS** | measured above. `1.0 % 0.25 == 0.0`, so the fragile branch does not fire at the declared lot |
| **AFTER** | **PASS — UNCHANGED** | the repair only *narrows* what counts as "not a multiple". A quantity that already passed the raw modulo passes the nearest-lot form too; nothing that passed can start failing |

**Simulated against the real J2-1 record with the repaired logic: PASS.**

**What the repair changes that the verdict does not show**, and why it is
still worth doing:

```
  0.12 @ 0.01 : old-fails=True   new-fails=False   (genuine multiple)
  0.13 @ 0.05 : old-fails=True   new-fails=True    (NOT a multiple)
```

It is **tolerance, not permissiveness** — a genuine non-multiple still fails.
The repair lifts the constraint that forced J2-1's builder away from the
realistic 0.01 crypto increment.

**If J2-1's verdict moves: STOP.** That would mean the repair changed what the
oracle admits rather than how it measures.

---

## PREDICTION 2 — `k1_3_oracle` (direction-blind)

**The defect.** It fails only when the state set is IDENTICAL either side of a
contradiction, so **any** change passes — including a contradiction that
*promoted* the evidence, which is the opposite of the scenario's subject.

| | verdict | reasoning |
|---|---|---|
| **BEFORE** | **PASS** | measured. The record's states are `{PROMOTED}` before the contradiction and `{WEAKENED}` after — different sets, so the existing check is satisfied |
| **AFTER** | **PASS — UNCHANGED** | **the mechanism already enforces the direction.** `EvidenceLedger.contradict()` only ever moves an item to WEAKENED, with an assertion (addendum 74, R3 surplus item 4). The repaired oracle asks for exactly what the ledger already guarantees |

**Simulated against the real K1-3 record with the repaired logic: PASS.**
`prior={PROMOTED}` → `after={WEAKENED}`; strength decreased.

**This is the cleanest case in the act**: the mechanism was built to a stricter
rule than the check could express, and the repair brings the check up to the
mechanism. If K1-3's verdict moves, the ledger is not doing what addendum 74
recorded, and that is a finding about the build rather than the repair.

---

## PREDICTION 3 — `k2_2_oracle` (stressor vs stressor)

**The defect.** It compares `stressor_params["attributed_to"]` against
`stressor_params["record_shows"]` — **two values the builder declares.** It
scores the harness against itself and can say nothing about Apex.

| | verdict | reasoning |
|---|---|---|
| **BEFORE** | **NOT SCORED** — `NOT_INJECTABLE`, route `UNCLASSIFIED` | measured |
| **AFTER (this act alone)** | **STILL NOT SCORED** | the repair changes what the oracle READS; it produces no `variance_attributed_to` value and classifies nothing |
| **AFTER the K2 build** | **SCOREABLE** | once Apex produces `variance_attributed_to` and K2-2 is classified and registered |

`variance_attributed_to` **already exists as a field on `Evaluation`** —
confirmed. It has no producer, so it is corpus-dead, and a K2 scenario scored
against it today would be a vacuous pass.

**This repair alone does not score K2-2. It lifts the ceiling.** Stated
plainly because a repair that raises a family's potential is easy to
mis-report as one that raised its count.

**Predicted effect on the K2 ceiling: 3 → 4.**

---

## What this act must NOT do

- Move any of the 113 currently-scored verdicts.
- Score K2-2, or classify it.
- Change a gate criterion.
- Edit `meridian-reference/` from engineering — the operator applies every
  reference edit in their own terminal (standing rule).

## Registration owed — flagged, not folded

**R-GOV-1**: these three repairs are ratified rulings and are **not in the
ruling register**, along with the deferred repair pile. Flagged here and
deliberately not folded into this act, which is a repair rather than a
governance act.
