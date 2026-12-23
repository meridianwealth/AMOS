# R-CL1556 — the R-CL1484-1 gate reads the named root's aux, and its plants read none (F230 / CL-1556)

Session A11, worktree wt-A11, 2026-12-22. Row CL-1556 (vault `05-build/open-items.md`, logged by A11 through
the door this day, K05, cluster F230-REJECTED-CELL-OUTCOMES, eng, ruling "no"). Found while re-verifying F230's
rows at HEAD da79972b for the cluster's close (hand #5): the census test CL-1016 made green was RED again.

## Route (R4)

**The claim, with its file and quote.** `tests/test_cl699_hermetic_aux.py`
`test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only` fails at da79972b:
*"Left contains one more item: 'mc_cl1484_withholding_basis'"*. `scripts/mc_cl1484_withholding_basis.py`
`store()` reads `s["family"]` from `data/tester/registry.jsonl` and calls `measure_leg` -> `_signals` ->
`t0_parity._rule_signals` with no `hermetic_aux`, no `AUX_ROOT` and no `bound_aux` in the file.

1. **Our own cached data:** the gate's one scored record, `artifacts/mc_cl1484_withholding_basis/results_2026-12-22.json`,
   holds 29 legs: buy_and_hold 22, and one each of breakout, ma_cross, divergence, macd, rsi_reversion,
   stoch_rsi and stretch_reversion. None is in `family_scope.AUX_FED_FAMILIES`.
2. **The failing thing's own docstring:** the census's comment says *"A gate that starts drawing from the full
   grid must leave this list and pin the root."* The gate does not draw from a grid. It draws from the live
   registry, and that is not price-only by construction.
3. **Provenance and its scope:** the gate is A2's, F68 / CL-1484, committed alone at a8f0222c after its
   pre-registration aa45eeb9. Its declared deviation concerns the gross series and says nothing about aux.
4. **Who consumes it:** R-CL1484-1's M1 and M2 (materiality of the T1-net against creation-gross gap), and the
   census, which every close that selects `tests/test_cl699_hermetic_aux.py` runs.
5. **The store:** the live registry, measured below. Today it has no aux-fed leg.
6. **The ledger:** CL-1016 (addendum 1486) built `t0_parity.bound_aux` for exactly this mechanism in this cluster.

**The step that answered: 2 with 5.** The defect claim survives. The gate is unpinned and not price-only. The
scored figure is unaffected today, because step 5 finds no aux-fed leg. That is a statement about the store,
not about the gate (clause (c)).

## Check what exists (S3, S4)

`tools/capability_inventory.py --check bound_aux` and `--check hermetic_aux` both return
`adaptive_apex/testing/t0_parity.py`. Both seams exist. `scripts/mc_rcl880_1_reading_and_walk.py` already uses
both in the shape needed here: the live leg under `bound_aux(root)` and the plants under `hermetic_aux`.
Nothing new is built in a library module.

## Differential

- **(a) The gate is price-only in fact, and only the census declaration is missing.** Against this: the
  families come from the registry, which can hold any family the creation loop admits. A declaration would be
  true of today's store only, and the census forbids that (a declared gate *"can only ever draw PRICE
  families"*).
- **(b) The store leg reads aux from the hosting tree, which is CL-1016's mechanism.** For this: the call chain
  reaches `_rule_signals`, which for an aux-fed family reads `rs.load_aux()`, and that resolves against the
  tree the module lives in.
- **(c) The census is wrong to flag a gate whose scored run drew no aux.** Against this: the census reads the
  code, not one run, and that is its purpose.

The evidence that separates them is the source of the families: the live registry, not a tuple in the gate.
The answer is (b).

## Gap (R3)

**What is missing:** the R-CL1484-1 gate's store leg has no binding of aux reads to the `--live` root it
names, and its plants have no hermetic seam.

**What the system does today in its absence:** an aux-fed US leg would be signalled on the hosting tree's aux.
In a worktree that is the frozen `artifacts/*_raw.csv` originals (last rows 2026-08-24/25, measured under
CL-1016). The census is RED at HEAD.

## Classification (step 6)

The fix is engineering only: a measurement script and its test. No money, venue order, universe, compliance,
§51 or §46.3 amendment, append-only rewrite, external send, or new number in a decision path is involved. The
gate's pre-registered criteria (M1 > 1%, M2 >= 1) are not touched. Not parked.

## Pre-mortem

Assume the fix failed within a month. Two ways it could:

- **(i)** An aux-fed leg used `vrp_timing` or `low_vol_rank`, which take their root from `family_scope.live_vix`
  and `forward_peers`. `bound_aux` does not rebind those. This is the LIMIT stated in `bound_aux`'s own
  docstring. Today no US leg is in either family. The limit is carried, not closed.
- **(ii)** A re-run changed the scored result, and A2's record no longer reproduced. It cannot change today:
  the registry has no aux-fed leg, and the binding touches only aux reads. The twin pins that a price leg
  measures as before.

## Research (graded)

No external literature bears on an internal seam over our own store layout. The sources are those in
`research/R-CL1016-bound-aux.md`:

| Grade | Source | What it says | Used |
|---|---|---|---|
| A | Python 3 documentation, `contextlib.contextmanager` (normative; sells nothing), quoted in full in R-CL1016 | cleanup in `finally` runs whether or not the block raises | `bound_aux` and `hermetic_aux` restore on exit; the twin pins the restore |
| D | `research/R-CL1016-bound-aux.md` (our own measurement) | a worktree resolves aux to the frozen originals | the mechanism |
| D | `research/R-F22-cl698-cl700.md` A2/A3 | a gate beside a live panel reads a different series on each leg | the census |

**The other way:** declare the gate price-only, and keep A2's pre-registered file byte-identical. This was
rejected, because the declaration would be false of the code (Differential (a)). The added lines change no
criterion, no plant and no leg arithmetic.

## Reconciliation

- **Code:** the gate reads registry families and binds nothing.
- **Vault:** CL-1016 is FIXED, so a measurement that names a root reads that root's aux.
- **Research:** a measurement must read the store it names.

The disagreement is an unbuilt intent. The rule was built as a seam (CL-1016), and a gate written after it did
not use the seam. The census caught it, as it was built to.

## Own measurement (step 10)

Measured on this tree, read-only on the live stores, 2026-12-22. Derived from data:

- `data/tester/registry.jsonl` (live root) holds 49 rows, 29 of them US.
- The US families are buy_and_hold 22 and one each of breakout, ma_cross, divergence, macd, rsi_reversion,
  stoch_rsi and stretch_reversion.
- Aux-fed: 0 of 29 US rows and 0 of 49 rows overall.
- The scored record agrees: 29 legs, none aux-fed.

So the pin moves no figure today. It decides what a future run reads.

## Contract (step 11)

- **Goes quiet:** `tests/test_cl699_hermetic_aux.py::test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only`.
  It is RED at da79972b and green after this build.
- **Must not move:** the gate's verdict on the live store (NOT MATERIAL or as A2 recorded, since no aux-fed
  leg exists); every other census entry; `tests/test_cl1016_bound_aux.py`.
- **By:** the next nightly promotion after this lands.

## Plant and twin (step 12)

`tests/test_cl1556_cl1484_gate_aux_pin.py` has 3 nodes, and each test builds a throwaway live root. The tests
were run on HEAD's gate (da79972b's bytes restored on disk) and on the fix:

- `test_plant_an_aux_fed_store_leg_reads_the_named_root_aux_not_the_hosting_tree`: RED on HEAD (the leg's aux
  paths resolve under the worktree), green after.
- `test_the_plants_read_no_aux_input_and_still_fire`: RED on HEAD (`AUX_ROOT` is None in the plants), green
  after. The plants still fire: P-FLIP RED, T-NODIV GREEN.
- `test_twin_a_price_leg_measures_as_before_and_the_aux_binding_is_restored`: green on both.

After the fix, the three tests plus `tests/test_cl699_hermetic_aux.py` give 11 collected and 11 passed. On
HEAD they give 4 failed and 7 passed: the census and the two plants fail, and the twin passes.

## Simulation (step 13)

**Simulation leg (planted run):** tests/test_cl1556_cl1484_gate_aux_pin.py

No figure, threshold or policy moves, so no Monte Carlo is owed. The gate's own plants (`planted`, seeds 1 and
2 plus a fresh seed) are unchanged, and they run under the hermetic seam.

## Break-test before adopting (step 14)

- **Reused holdout:** none. Nothing is fitted.
- **Hindsight labels:** none.
- **Small N per cell:** not applicable. There are no aux-fed legs to count.
- **Uncounted trials:** the gate is not re-run by this build. A2's one scored run stands as recorded.
- **Cost differences:** none.
- **A settled ruling re-opened:** none. R-CL1484-1's pre-registration is unchanged in criteria, plants and
  arithmetic. The added binding is a declared addition to the file, not a deviation in measurement, because it
  reads the same bytes on today's store. A2 is told through the W6 report.
- **An existing module duplicated:** none. The build uses `bound_aux` and `hermetic_aux` as they are.

## Triangulation (step 15)

**Agreement:** the code (an unpinned `_rule_signals` on registry families), the census (RED, naming this gate)
and the store (0 aux-fed legs) agree. The gate is structurally exposed, and today's figure is not affected.
They disagree on nothing. The size of the effect is zero today, and that is the store's state, not a bound.

## The build (step 17)

`scripts/mc_cl1484_withholding_basis.py` changes in two places:

- `store(live)` runs the leg loop (now `_store`) under `t0_parity.bound_aux(live)`, and records `aux_root` and
  `aux_paths` on the result.
- `planted(seed)` runs (now `_planted`) under `t0_parity.hermetic_aux()`.

**What the mechanism does that the check does not require:** the record now says which aux files the store leg
read. A future reader of a scored result can see whether an aux-fed leg read the live copies or the frozen
originals, and the census cannot show that.

**LIMIT:** `vrp_timing` and `low_vol_rank` roots are not rebound. This is `bound_aux`'s own limit, and no US
leg is in either family today.
