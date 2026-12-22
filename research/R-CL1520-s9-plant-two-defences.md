# R-CL1520 — the F70 gate's S9 plant cannot red once `LOCATED_STEP` is on

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-22. Found while landing the ruled switch (R-CL1114-1 and
S4-B', ledger addendum 1845, "YES FOR 8"). This note is step 1 of four for R-CL1520-1, a §46.3 re-plant.
It changes no check. The switch is parked unlanded at `research/data/R-CL1520/switch_unlanded.patch`
(it applies on 2ab99502).*

## Route (R4)

Claim: with the switch on, `tests/test_cl243_split_window.py`
`test_the_other_side_and_witness_parts_are_green_and_their_plants_red` fails, because
`scripts/mc_f70_data_acts.py --seed 20261013 --plant trust_witness` reads
*"VERDICT GREEN (11 of 11 invariants; seed 20261013; plant trust_witness"*. The plant is
`sa.witness_unrescaled = lambda witness, effective_date, e: False` (`_apply_plant`), described in R24 as
*"a witness the vendor has not rescaled reads a raw split ALREADY_ADJUSTED (S9)"*.

Step 2 (the failing thing's own docstring) answers: `research/R-CL1114-1-located-witness.md`, the young
hold, item 3: *"where the primary witness cannot read yet (`_primary_waits`) and the step does not read
RAW, the record is HELD (PENDING)"*, consulted on a young-seam read (`_young_seam`). That is the same
read CL-261's `witness_unrescaled` guards. Two defences now cover one fault, so a plant that removes one
is an equivalent mutant for S9. Not a code defect: the invariant holds. A gate-power defect: the gate
keeps no planted proof that S9 can see what it exists to catch (R24's RED requirement).

## Measured on the gate's own worlds (2ab99502 plus the switch; `part_s9`, young discernible raw rows)

| Plant | Step | Seed 20261013 | Seed 71 | S9 |
|---|---|---|---|---|
| none | off | 224 PENDING by witness_unrescaled | not run | True |
| none | on | 224 PENDING by witness_unrescaled, 7 by witness_step | not run | True |
| trust_witness | off | 224 ALREADY_ADJUSTED by witness_seam | not run | False |
| trust_witness | on | 231 PENDING by witness_step | not run | **True** |
| young hold dropped (`_young_seam` False) | on | 231 held | 231 held | True |
| both removed | on | 224 read ALREADY_ADJUSTED, 224 raw jumps served | 231 and 231 | False |

The gate with the switch on, no plant: VERDICT GREEN 11/11 on seeds 20261013, 71 and fresh 739972
(the run day's ordinal); `guess_small` RED on S4 at 739972. Records:
`artifacts/f70_located_step_2026-12-22/`.

## Step 1: every option broken alone

- **O1 — `trust_witness` removes both defences** (`witness_unrescaled` False AND the step's young hold
  off). Reds S9 on both seeds measured. Break: it is a two-fault plant; it shows S9 sees the failure
  when no defence stands, not that each defence is needed. Each defence's own unit plants
  (`tests/test_cl243_split_window.py` for CL-261, `tests/test_cl1114_located_step.py` and
  `tests/test_cl1437_young_seam.py` for the step) already show that.
- **O2 — the plant turns the step off** as well. Reds S9 (the HEAD row). Break: it plants a
  configuration the live code no longer runs.
- **O3 — keep `trust_witness`, report its GREEN as measured redundancy, add a single-defence plant.**
  Break: no single plant reds (measured: the young-hold plant alone is GREEN), so S9 has no RED plant
  and R24's requirement fails.
- **O4 — split S9 by which defence held.** Break: it would RED a correct series held by the other
  defence; it judges mechanism, not outcome.

Leaning, not a recommendation until steps 2 to 4: O1. Owed: step 2 (mutation-testing sources on
equivalent mutants and redundant defences, full text only, addendum 1833), step 3, step 4
(pre-registration and the run).

**Four-step: step 1 of 4**
