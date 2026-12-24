# R-CL1669: the F22 gate's FX arm read an ABSENT store as the CL-156 regression, and so could catch neither in a tree without it

Session A5, worktree wt-A5, 2026-12-24. Cluster F22-HARNESS-HYGIENE, row CL-1669 (door record by
session A11, ledger addendum 2009; vault row d22717ee). Base 09615b451.

## Route (R4)

**The claim:** `scripts/mc_f22_harness_hygiene.py` `arm_fx` reads RED in any tree without
`data/prospecting/targeting_table.json`. FILE `scripts/mc_f22_harness_hygiene.py` (09615b451),
QUOTE: `rel = (bool(non_fx(healthy)) and non_fx(b) == non_fx(healthy))` with `healthy =
copy.deepcopy(lb.cost_blocks_for(on))` and no check of what `healthy` is before judging.

1. Our own cached data: wt-A5 has no `data/prospecting/targeting_table.json` (ls, 2026-12-24); the
   live tree has it (177,203 bytes, 2026-12-24 00:36). `py -3.14 scripts/mc_f22_harness_hygiene.py
   --arms FX` in wt-A5 on 09615b451: `FX RED plants 3/3 RED`. Reproduced.
2. The failing thing's own docstring: the module docstring says the FX arm judges "four worlds ...
   by the differential relation (must be right on all four)". It says nothing about an absent input.
   `cost_blocks_for`'s docstring says it "Returns an EMPTY dict where the stores are missing"; its
   code returns `{"__error__": {"reason": ...}}` (the comment under its `except`: "THE FAILURE IS
   RECORDED, because hiding it cost this feature a whole build"). **A contradiction between two
   owners (clause (a))**: the docstring is stale against the code, and the code is the deliberate
   one. It is not this row's defect (the arm would read RED on an empty dict too); named under
   Limits for its own row.
3. Provenance and its scope: CL-156's arm was built on the live tree, where the store exists; live
   stores left git on 2026-10-12 (CL-167), so the arm's input scope narrowed afterwards and nothing
   noticed.
4. Who consumes the verdict: `adaptive_apex/governance/release_gates.py` `read_run` reads exit 0
   GREEN, `HARNESS_ERROR_RC` (70) ERROR, every other non-zero RED; release triage and worktree gate
   re-runs read the printed lines. A RED here sends triage after a code regression.
5. The store of what happened: A5's release triage at fcff959c reported this FX RED (relayed by
   amos-assistant, per the row); A11 measured it at fc596b842.
6. The ledger: addendum 2009 records the door; no disposition beyond OPEN. No ruling outstanding.

The steps answer: the defect claim SURVIVES (step 1 reproduces it, steps 2 to 6 explain nothing
away).

## Check what exists (S3)

`tools/capability_inventory.py --check "cannot evaluate"`: no module. Glob/grep across
`adaptive_apex/`, `scripts/`, `tools/`: `release_gates.HARNESS_ERROR_RC` (CL-449) is the estate's one
exit for "the gate's own harness failed before any check ran", read ERROR (failing, never a pass,
never RED); used by `mc_f100_vault_readers.py`, `mc_cl368_nightly_backup.py`,
`mc_cl577_rule_programme.py`, `mc_cl244_release_model.py`. `CANNOT_EVALUATE` exists as a door state
in `mc_f02_gates.py` / `adaptive_apex/health/*`, not as a gate exit. This build reuses
`HARNESS_ERROR_RC` and adds no exit code.

## Differential

- **G1, an evaluability gap:** the arm judges a relation without checking its input exists, so
  "absent" and "broken" print the same RED. Evidence for: healthy world = `{'__error__':
  FileNotFoundError}` in wt-A5, 0 non-fx in every world.
- **G2, a coverage gap:** the arm can judge CL-156 only where a live store exists, so in a worktree
  or estate copy without one it has nothing to judge at all, whatever it prints. Evidence for: the
  arm's only input is the estate's store; no world is built by the arm itself.
- **G3 (rejected), a loader regression:** `cost_blocks_for` broken in code. Separated by the live
  tree: the same call there returns 150 blocks, 122 non-fx, no error (A11's measurement, re-measured
  here: 122).

G1 and G2 both hold; G1 alone (print CANNOT-EVALUATE) would end the false alarm and still leave the
arm blind where the store is absent. The build closes both.

## Gap (R3)

**Missing:** a way for the FX arm to tell an absent input from a failed relation, and a world the
arm can judge CL-156 on in a tree without the live store. **Today, in its absence:** every worktree
and store-less estate copy reads FX RED for a store that is absent, and a genuine CL-156 regression
there reads the identical RED, so the verdict carries no information either way.

**What the mechanism does that the check does not require:** the row asks for CANNOT-EVALUATE where
the store is absent. The build additionally (i) judges CL-156 on a fixture estate the arm writes
itself, in every tree, so the regression is CAUGHT where the store is absent rather than merely not
misreported; and (ii) keys "absent" on the input FILE checked before the call, never on an
`__error__` in the output, so a loader that breaks on a file it HAS (the `ROOT` NameError's shape)
stays RED.

## Classification

Gate code only (`scripts/mc_f22_harness_hygiene.py`). No money, venue order, universe, compliance,
§51/§46.3 amendment, append-only rewrite or external send. No NEW NUMBER in a decision path: the
relation, the four worlds and the struck count (recorded only) are unchanged; the fixture's three
rows are test inputs, chosen a priori (below), and decide nothing live. Engineering's (`eng`, row
cell "no" ruling). Not parked.

## Pre-mortem

Assume this fix failed in a month. Why?

1. The fixture leg passes while the real path regresses on something only real data has (a
   collision in `_key_and_reconcile`, 120 rows). Mitigation: the live leg still runs wherever the
   store exists, which includes a release (it runs gates in its junctioned `data/`,
   `release_gates.py` docstring); the fixture only adds coverage.
2. A worktree reads GREEN and a reader takes it as the live leg judged. Mitigation: the arm's
   `note` and a printed line name the live leg NOT EVALUATED with the absent path.
3. `config/instrument_universe.yaml` moves or goes. The fixture copy then fails: `HarnessError`,
   exit 70, ERROR with the cause, never GREEN (plant 4).
4. A future edit makes "absent" key on `__error__` again. Plant 3 (store present, loader error)
   fails if so.

## Research (graded)

Read 2026-12-24 through the web-fetch agent (full page read). A/B/C per addendum 411.

| Grade | Fact | Source (what it sells) | Reading |
|---|---|---|---|
| A | A stream that ran short of its plan is a failure | TAP version 14 specification, "Plan" (https://testanything.org/tap-version-14-specification.html), a community standard, sells nothing | "A Harness _must_ treat a TAP stream lacking a plan as a failed test." |
| A | A missing dependency is its own reported outcome, with the reason shown | same, "Bail out!" | "As an emergency measure a test script can decide that further tests are useless (e.g. missing dependencies) and testing should stop immediately." / "Any message after these words _must_ be presented by the Harness as the reason why testing must be stopped." |
| A | **The other way:** a not-run check is NOT a failure | same, "SKIP tests" | "These tests indicate that a test was not run, or if it was, that its success or failure is being temporarily ignored." / "Harnesses _must not_ treat failing `SKIP` test points as a test failure." |

Graded A as a published standard read in full, not as peer-reviewed. NOT USED: the JUnit 5 user
guide's Assumptions section (both URLs 404 on 2026-12-24); Barr et al. 2015, "The Oracle Problem in
Software Testing" (no full text read here).

Decided on A: an absent dependency is a distinct outcome whose reason must be shown (Bail out), and
a short run is not a pass (Plan). The other-way source shapes the limit: a SKIP is not a failure,
which is exactly how an unjudged leg could read as a pass, so the unjudged leg is NAMED on every
run and the arm's GREEN rests on a leg that was judged (the fixture), never on the skipped one.

## Reconciliation

The code (what runs) judges one world from the live store and cannot tell absent from broken. The
vault (what was ruled): CL-156 asked that an fx failure cost no crypto block, judged by the
relation; CL-449 ruled that a harness failure exits 70 and reads ERROR; CL-167 moved live stores
out of git. The research: an absent dependency is reported as such, with its reason. **Why they
disagree: an assumption overturned inside the estate** (CL-156's arm assumed the live store is
always present, true when built, false since 2026-10-12). Reconciled: judge on a world the arm
builds itself (always present), keep the live world where it exists, name the absent one, and send
a harness failure down CL-449's exit.

## Own measurement (measured on this tree, 2026-12-24)

Derived from data, read-only:

- wt-A5 (no store), the fixed arm: `FX GREEN plants 3/3 RED`, `live leg NOT EVALUATED (input
  absent: ...\wt-A5\data\prospecting\targeting_table.json); fixture leg judged`.
- The fixed arm with `loop_background.REPO` pointed at the live tree
  (`research/cl1669/measure_live_2026-12-24.json`): GREEN, 6 of 6 plants RED; live leg healthy world
  122 non-fx blocks (A11's figure), fixture leg 4.
- Fixture rows: 3 rows (one crypto, two equity) give 4 non-fx blocks with the traded majors
  `cost_blocks_for` adds (measured on 09615b45 in the scratchpad, before the build). Chosen a
  priori: the smallest set carrying both asset classes the live table carries; the relation needs
  at least one non-fx block and the drop/alter plants one each.

## Simulation

No figure, threshold or policy in a decision path moves, so no new `mc_` gate is owed; the gate
itself is the simulation, run whole (below) and planted (the test file).

**Simulation leg (planted run):** `tests/test_cl1669_fx_arm_absent_store.py`, six nodes, all six
FAILED on HEAD 09615b451 (`research/cl1669/plants_on_head.txt`). Honestly split: nodes 1
(`test_absent_store_healthy_code_is_not_red`: reads RED) and 6
(`test_fixture_unbuildable_exits_harness_error`: exits 1, not 70) fail on BEHAVIOUR; nodes 2 to 5
fail on the result's SHAPE (`KeyError: 'legs'`), because HEAD has no legs. On HEAD with the store
present the old arm already reads GREEN (twin 1) and RED under the planted CL-156 regression (twin
2); plant 2 (absent store plus the regression) reads RED on HEAD only because everything reads RED
there. After the fix: 6 of 6 passed. Scenario coverage: the research names three outcomes (ran,
skipped, bailed out on a missing dependency); the plants cover ran-GREEN, ran-RED, live leg skipped
with the fixture judged, and harness bail-out (exit 70).

## Break-test before adopting

- Reused holdout: none; no fitted figure.
- Hindsight labels: none; the planted worlds are built by the same code path as before.
- Small N per cell: the fixture has 4 non-fx blocks. The relation is exact equality, so N is the
  plant's size, not a sample; the live leg keeps the 122-block world wherever the store exists.
- Uncounted trials: none; the plant count printed is the sum over judged legs only (3 in a
  store-less tree, 6 with the store), never counting the skipped leg.
- Cost differences: none; no cost figure is read as a figure.
- A settled ruling it re-opens: CL-156's relation and four worlds unchanged; CL-449's exit reused
  as ruled; CL-204's scratch-report rule unchanged.
- An existing module it duplicates: none; it reuses `HARNESS_ERROR_RC` rather than adding a
  CANNOT-EVALUATE exit.

Nothing broke.

## Triangulation

**Agreement:** the code reading (no input check before the relation), the store (wt-A5 has no
targeting table; the live tree's yields 122 non-fx blocks) and the research (an absent dependency
is its own outcome, reported with its reason) agree that absent is not broken. They DISAGREE on one
point: TAP lets a skipped test count as no failure, which would let the arm read GREEN on nothing
judged. The build takes the stricter side: GREEN needs the fixture leg judged, and a fixture that
cannot be built exits 70.

## Limits

- `cost_blocks_for`'s docstring ("Returns an EMPTY dict where the stores are missing") is stale
  against its own code (it returns `__error__`). Not edited here: the function is not in this
  claim, and it is a documentation fault. Carried as a LEFTOVER for the door.
- In a store-less tree the live leg is not judged; the gate's GREEN there rests on the fixture leg
  alone, and says so on its printed line.

### Break test F22-HARNESS-HYGIENE#2

- attack the check's own claim :: `tests/test_cl1669_fx_arm_absent_store.py` test_absent_store_cl156_regression_still_red (absent store plus the planted CL-156 regression must still read RED)
- include files I did not write :: `scripts/loop_background.py` cost_blocks_for run unmodified on both legs; `tests/test_cl464_fence_roots.py`, `tests/test_gate_report.py` in the closure set
- vary the world size :: `research/cl1669/measure_live_2026-12-24.json` (live leg 122 non-fx blocks, fixture leg 4)
- try the obvious fix and show it is wrong :: `tests/test_cl1669_fx_arm_absent_store.py` test_present_store_broken_loader_is_red_not_absent (keying absent on __error__ would read a broken loader as absent)
- run it where I did not write the tests :: `research/cl1669/gate_full_wt.out` (the whole gate's other four arms, GREEN 13/13)
- reproduce on the unchanged code first :: `research/cl1669/plants_on_head.txt` (6 failed on 09615b451)
- walk it on the AST, not on a string :: NOT PERFORMED (the claim is behavioural, not a source scan)

### Break test F22-HARNESS-HYGIENE#1
*(#1 is a duplicate prescription: `prescribe` was run twice by A5 at 2026-12-24 ~05:55Z for the same claim. Its artefacts are #2's.)*
- attack the check's own claim :: `tests/test_cl1669_fx_arm_absent_store.py` test_absent_store_cl156_regression_still_red (absent store plus the planted CL-156 regression must still read RED)
- include files I did not write :: `scripts/loop_background.py` cost_blocks_for run unmodified on both legs; `tests/test_cl464_fence_roots.py`, `tests/test_gate_report.py` in the closure set
- vary the world size :: `research/cl1669/measure_live_2026-12-24.json` (live leg 122 non-fx blocks, fixture leg 4)
- try the obvious fix and show it is wrong :: `tests/test_cl1669_fx_arm_absent_store.py` test_present_store_broken_loader_is_red_not_absent (keying absent on __error__ would read a broken loader as absent)
- run it where I did not write the tests :: `research/cl1669/gate_full_wt.out` (the whole gate's other four arms, GREEN 13/13)
- reproduce on the unchanged code first :: `research/cl1669/plants_on_head.txt` (6 failed on 09615b451)
- walk it on the AST, not on a string :: NOT PERFORMED (the claim is behavioural, not a source scan)
