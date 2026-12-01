# R-CL1016 — a measurement that names a root reads that root's aux (F230 / CL-1016)

Session A9, worktree wt-A9, 2026-12-01. Row CL-1016 (vault `05-build/open-items.md`, committed a9c645f5; door
lines 83265cea), logged by A9 while fixing an S1 red the assistant sent:
`tests/test_cl699_hermetic_aux.py::test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only`,
RED at HEAD on `scripts/mc_rcl880_1_reading_and_walk.py`, which failed F141's close. Order set by amos-assistant:
CL-1016 before CL-1003, R-CL880-1 held out of Hussain's sitting until it was re-measured.

## Route (R4)

**The claim, with its file and quote.** The R-CL880-1 gate's live leg reads rows and series from `--live`,
but the rules' aux from the tree it runs in. `scripts/run_specifications.py` `_aux_paths()`: *"The aux files
to read: each feed's LIVE copy under data/aux where the producer (`data_vendors/aux_feeds.py`) has written
one, else the frozen artifacts original listed in `AUX_FILES`"*, resolved as `_AF.resolve(str(REPO), n)`.
REPO is the hosting tree.

1. **Our own cached data** answered. Run in wt-A9, `rs._aux_paths()` returned
   `wt-A9/artifacts/{onchain_series_raw,breadth_series_raw,etf_volume_raw,leader_prices_raw}.csv`, last rows
   2026-08-25, 08-24, 08-24 and 08-25. `aux_feeds.resolve(<live root>, n)` returned the live `data/aux` copies,
   last rows 2026-12-01, 11-27, 11-30 and 11-30. Measured 2026-12-01 at 2b448ebc.
2. **The failing thing's own docstring** agrees. `t0_parity.AUX_ROOT`: *"None = the tree the rules module
   lives in (`run_specifications.REPO`, whose `data/` a release junctions onto the live tree)"*. A release
   reads the live aux; a worktree does not (CLAUDE.md S16-S17: a worktree carries no link onto the live
   stores).
4. **Who consumes the value:** the K3 per-family verdicts in the R-CL880-1 note, sections 7 and 9. They feed
   B7's "20 of 22 families adopt the 500-bar window", which was in the ask then in Hussain's sitting
   (addendum 1464).

Step 1 answered the claim. It is a defect, not a declared gap. Clause (c) applies: the census test's
PRICE_ONLY list could not be used, because the gate walks aux-fed families.

## Check what exists (S3, S4)

- `tools/capability_inventory.py --check "aux root"`: no module.
- `t0_parity.hermetic_aux` (F22 / CL-699) is the other half: it reads NO aux, for a gate whose judged leg
  registers none.
- `scripts/mc_cl486_forward_aux_replay.py` `installed()` swaps `rs._AUX`, `rs._AUX_STAMP` and `t0.AUX_ROOT`
  for a synthetic world, gate-local.
- No seam binds a REAL root's aux files. The new seam goes beside `hermetic_aux`, in the module that owns
  `AUX_ROOT`.

## Differential

- **(a) The tree-local aux read** (chosen). It explains the frozen-dated paths, and why both legs agreed
  internally. Separated by measurement: the same call against the live root returns other files and later
  dates.
- **(b) The forward itself reads stale aux in production.** Ruled out. The nightly runs from the release,
  whose `data/` is the live tree's (AUX_ROOT docstring; CL-244 release model). The defect is in measurements
  run from a worktree.
- **(c) The census test is wrong and the gate is price-only.** Ruled out. The record carries 126 aux-fed
  cells (aux_extreme 52, lead_lag 13, volume_spike 61).

## Gap (R3)

**Missing:** a way for a read-only measurement, run from one tree, to bind every aux read to the root it
names.

**What the system does today without it:** the rules silently read the hosting tree's frozen originals, with
no error and no stated gap. Any gate or measurement run in a worktree against `--live` measures aux-fed cells
on inputs that stop at 2026-08-25.

**What the mechanism does that the check does not require:** the census test only needs the text `AUX_ROOT`
or `hermetic_aux` in the gate. The seam rebinds the actual file resolution (`rs._aux_paths`) and empties the
aux caches on the way in and out. That moves the measurement onto live inputs (35 volume_spike cells
changed), and the step-1 measurement script uses it too.

## Classification (step 6)

None of money, a venue order, the universe, compliance, an amendment, an append-only rewrite, an external
send, or a new number in a decision path. A read-only measurement seam and a gate. No ruling is needed. The
re-measured evidence goes back into an ask that waits on a ruling (R-CL880-1); the assistant held that ask,
and it now reads READY.

## Pre-mortem

**Assume this failed in a month. Why?**
- (i) A new aux feed is added to `aux_feeds.FILES` and not to the seam's four names. The seam reads its names
  from the same four `_aux_paths` uses; a fifth feed in one and not the other would diverge. This is stated as
  a limit.
- (ii) An aux-fed family reading `family_scope.live_vix` or `forward_peers` (vrp_timing, low_vol_rank) is
  measured from a worktree. Those take their root from their callers and are not rebound. This is stated in
  the seam's docstring. No such cell is in the record.
- (iii) A caller nests `bound_aux` inside `hermetic_aux`. Restore order is LIFO and each saves its own state.

## Research (graded)

This is an internal seam over our own store layout; no external literature bears on it.

| Grade | Source | What it says, quoted from full text | Used |
|---|---|---|---|
| A | Python 3 documentation, `contextlib.contextmanager` (the language's own normative reference; sells nothing) | *"If an unhandled exception occurs in the block, it is reraised inside the generator at the point where the yield occurred. Thus, you can use a try...except...finally statement to trap the error (if any), or ensure that some cleanup takes place."* | the seam's restore on raise (`try ... finally`), pinned by `test_cl1016_bound_aux_restores_everything_when_the_body_raises` |
| D | `research/R-F22-cl698-cl700.md` A2/A3 (our own measurement) | a gate beside a live panel reads a different series on each leg | the census list and the hermetic half |
| D | `scripts/mc_cl486_forward_aux_replay.py` `installed()` (our own code) | swaps `rs._AUX`, `rs._AUX_STAMP`, `t0.AUX_ROOT` and clears `rs._VRP_CACHE` | the cache-reset set a swap must carry |

Graded A as the language's normative reference for its own behaviour, not as research.

**The other way:** `hermetic_aux`'s docstring argues for reading NO input, so a gate reads the same beside any
tree. That holds for synthetic plants, and the plants now use it. For a census of the live record it would
have stepped every aux-fed cell on nothing, which is the defect in another form.

## Reconciliation

- **Code:** a worktree resolves aux to the frozen originals.
- **Vault/ruling:** CL-486 says the forward reads what the judge registered, on the live root, and that
  stands.
- **The gate:** it assumed `--live` meant everything was read from the live root.

The disagreement is an unbuilt intent: `--live` named the root for rows and series only.

## Own measurement (step 10)

Derived from data, on the live tree read-only, as of 2026-11-29, stores named in the R-CL880-1 note:
- Round 4 (3d0db7eb) and round 5 (b4cf0b48, gate committed alone), records
  `artifacts/mc_rcl880_1/live_round{4,5}_2026-11-29.json`.
- 124 aux-fed cells re-walked on live aux; all three families adopt (0 WINDOW_DIFFERS).
- 35 volume_spike cells' forward returns changed; lead_lag 0 and aux_extreme 0.
- The 3,267 price cells are byte-identical.
- Step 1's options re-read on four seeds: no state change.
- Round 5 reproduced round 4 byte for byte (record sha256 aecfed63...).

## Contract (step 11)

- **Goes quiet:** `tests/test_cl699_hermetic_aux.py::test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only`,
  RED at 83265cea, green at 3d0db7eb.
- **Must not move:** the 19 price families' K3 readings; every other gate in the census; `hermetic_aux`'s own
  tests.
- **By:** the next nightly promotion after this lands.

## Plant and twin (step 12)

`tests/test_cl1016_bound_aux.py`, 6 nodes. Five plants were RED with the pre-fix code (HEAD 83265cea's three
files restored on disk and run):
- `test_cl1016_plant_bound_aux_reads_the_named_roots_aux`
- `test_cl1016_bound_aux_restores_everything_when_the_body_raises`
- `test_cl1016_plant_the_gates_live_leg_walks_on_the_live_roots_aux`
- `test_cl1016_plant_round4_rewalks_aux_cells_on_live_aux_and_counts_the_move`
- `test_cl1016_plant_the_step1_measure_builds_its_record_on_the_live_roots_aux`

The census test was red with them. The twin `test_cl1016_twin_without_the_seam_the_hosting_tree_is_read` was
green on both. After the fix: 14 of 14 with the census.

## Simulation (step 13)

**Simulation leg (planted run):** tests/test_cl1016_bound_aux.py

No figure, threshold or policy moves, so no Monte Carlo is owed. The re-measurement in rounds 4 and 5 is the
evidence, and both are pre-registered in the R-CL880-1 note (sections 10 and 12).

## Break-test before adopting (step 14)

- **Reused holdout:** none. This is a measurement of the same record, not a fit.
- **Hindsight labels:** none.
- **Small N per cell:** lead_lag has 12 cells walked, stated.
- **Uncounted trials:** rounds 4 and 5 are both recorded, and round 4 is kept as read.
- **Cost differences:** none. Cells carry their own row cost, and the CL-1003 exclusion is unchanged and
  separate.
- **A settled ruling re-opened:** none. CL-486 stands.
- **An existing module duplicated:** `hermetic_aux` is the complement, not a duplicate. `installed()` is a
  synthetic-world swap, gate-local.

## Triangulation (step 15)

**Agreement:** the code (worktree resolution to frozen files), the measurement (dates and paths; 35 cells
moved) and the census test agree that the gate measured the tree it sat in. They disagree only on size:
prediction (a) expected movement in all three families, and two showed none. That is recorded as a miss in
the R-CL880-1 note, section 11.

## The build (step 17)

- `adaptive_apex/testing/t0_parity.py` `bound_aux(root)`.
- `scripts/mc_rcl880_1_reading_and_walk.py`: the live leg under `bound_aux`, plants under `hermetic_aux`, and
  rounds 4 and 5 (`live_aux`).
- `research/measure_rcl880_1_options.py`: the build under `bound_aux`, plus `--tag`.

**Limit:** `live_vix` and `forward_peers` are not rebound (pre-mortem ii).
