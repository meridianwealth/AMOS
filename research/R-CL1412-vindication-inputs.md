# R-CL1412 — the two vindication loops get their inputs (F331 / CL-1412, session A13)

Four steps, PROVISIONAL R-CL1412-1. Handed by amos-assistant 2026-12-11 ("New hand: F331-VINDICATION-INPUTS-UNWRITTEN,
row CL-1412 ... /build-method, claim, build, focused WITH --scanners, W6, close"). Evidence: A6's fabric contract step 3,
`research/R-FABRIC-CONTRACT-2026-12-10.md` section 5 and `research/data/R-FABRIC-CONTRACT-2026-12-10/step3/LEARNING.md`
(C-L11, C-L12, defects 2 and 3).

## 1. Step 1 — route, what exists, the gap, measured on our stores (session A13, 2026-12-11)

**Four-step: step 1 of 4**

**The claim** (CL-1412): P-R40's passing vindication reads an `arms` key that nothing writes, and P-R39's bucket
vindication reads verdicts whose only writer marks every one as from an open batch. Both loops can never compute.

**Route (R4).**
- **Step 2, the failing thing's own docstring.** `adaptive_apex/prospecting/boundary_learning.py` (P3): "one step per
  phase on the stamp-class weights ... against the exploration slice's shadow arm; below N_FLOOR the ruled comparison
  DEFERS and the weights hold, recorded". It names the shadow arm as the input and says nothing about who writes it.
  `adaptive_apex/prospecting/exploration_slice.py`: the slice is "the ratified formula that lets the daemon sample the
  table's picks so the cutover comparison stays measurable" (2026-09-04). It defines `N_FLOOR = 384` and a "table arm".
  `build_slice` writes `as_of`, `slice_fraction`, `n_floor`, `phase_days`, `measured`, `instruments`, `attribution`,
  `refusal` and `basis`. It writes no `arms` key.
- **Step 3, the provenance and its scope.** The design (`amos_edge_prospecting_v5_overlay.yaml`, `passing_learning_loop`):
  "targeting-table vindication = passes + matured shortfall-adjusted live contribution per row handed down, vs the shadow
  slice counterfactual, per stamp class and per level". P-R40's basis: "shadow slice as counterfactual (P-R5); M-R3".
  So the counterfactual is P-R5's shadow slice (`shadow_preregistration.md`, C-D7 as ruled under Q7). The cutover slice
  supplies only the precision floor.
- **Step 4, who consumes.** `step_weights` is the only reader of `arms` (`boundary_learning.py:208`
  `arm = (slice_report or {}).get("arms") or {}`). `stamp_weights.json` is read by no code outside the boundary act
  (grep `stamp_weights`: `boundary_learning.py`, plus the store lists in `governance/live_stores.py`). The weights are
  a record the allocator does not yet read. Moving them changes no table today.
- **Step 5, the store.** In the live tree:
  - `data/prospecting/exploration_slice.json` has `as_of 2026-09-04` and no `arms` key.
  - `stamp_weights.json` has `"stepped_on": "2026-10-01"`, `"stepped": 0` and `"deferred": "exploration slice: table arm 0
    attempts < N_FLOOR 384 or yields unmeasured"`. All four classes are at 1.0.
  - `data/loop_state/simplicity_verdicts.jsonl` does not exist.
  - The only writer of that file is `creation_feedback.simplicity_for_row`, called once (`scripts/loop_background.py:3314`).
    It writes `"batch_closed": False` on every row. `return_router.bucket_vindication` raises on the first such row
    ("simplicity-gate outcome from an OPEN batch"), so one open row refuses the whole vindication.
  - The boundary's P2 result is printed, not persisted.
- **Clause (c).** The deferral text reads as a throughput stall ("0 attempts < N_FLOOR"). It is not one. The inputs do not
  exist, and the text says nothing about how many attempts there really were.

**What exists (S3).**
- `tools/capability_inventory.py --check vindication` and `--check "shadow arm"` find no arms writer (only this row's
  own gate script). A grep for `table_yield|shadow_yield|build_slice` over `adaptive_apex/` and `scripts/` finds the
  reader and the uncalled def.
- The pieces the arms need all exist:
  - `research/judgement_record.reconcile` is the ONE judged-count reader: per held-out batch `BG-<sid>`, a status and
    `final_pass`.
  - `prospecting/handoff.spawned_strategies` gives each strategy's spawn instrument and date from the KC4 pool.
  - The fabric ledger's `hand_off` LOOKs record which strategies came from table rows.
  - Its `SHADOW_CHALLENGE` rows record which patch was in the shadow slice on each day.
  - The daily `universe_u-*.json` snapshots map instrument to patch.
  - `focus_allocator.d_probability` is comparator d, ruled under 13089836.

**Measured on this tree's live stores** (`research/data/R-CL1412/measure_arms_jr.py`, read-only; derived from data):

| phase (spawn dates) | table arm (handed down) | shadow arm (same-day slice patch) | neither | no patch | open batches |
|---|---|---|---|---|---|
| 2026-09-01..09-30 | 4 / 1,130 = 0.0035 | 0 / 16 | 10 / 3,075 | 0 / 581 | 21 |
| 2026-10-01..12-31 | 2 / 421 = 0.0048 | 3 / 151 = 0.0199 | 2 / 1,231 | 0 / 216 | 14 |

The progress-log reading (`measure_arms.py`) sees only 1,481 judged rows with a strategy id: 5,895 legacy rows carry
none. That is why the count comes from `judgement_record`, not from the log. Table-arm stamp classes, measured on the
log's 267 Q4 table rows against TODAY's table, are: off today's table 115, tier1 60 (2 passes), unvetted 51, tier2 37,
tier3 4.

**Differential.**
- (A) The arms were meant to be written by `exploration_slice.build_slice` and only its caller is missing. Wiring the
  caller closes the gap.
- (B) No code was ever designed to MEASURE the arms. `build_slice` writes the cutover slice's instrument list and
  formula, never a yield.

What separates them: `build_slice`'s body has no yield, pass or outcome term, and its docstring says "Yield NEVER
enters". Under (A), wiring it would still leave no `table_yield`. **(B) is the reading.** A measuring mechanism is
missing. For P-R39 the separating evidence is the writer's own `batch_note`: "this loop has no batch close". The
closure fact was never available at write time, so it has to be read where the verdict is consumed.

**The gap (R3).**
- P-R40: nothing measures, at a phase boundary, the handed-down rows' judged passes per stamp class against the shadow
  slice's. Today the step defers for ever, and its text reads as a throughput deferral.
- P-R39: a verdict cannot name its batch, and closure cannot be read anywhere. Today every verdict would be refused, and
  one open row would refuse the whole vindication. The result is not persisted.

**Classification.** Engineering, inside the delegation interval:
- No money, venue order, universe or compliance act.
- The weights are a record no allocator reads yet.
- The step size (`_WEIGHT_STEP`) is OPEN on CL-1392 and is NOT touched.
- One reading is self-resolved and therefore PROVISIONAL: how a class's direction is decided (R-CL1412-1, step 3). It
  reuses ruled constants and adds no new number.

**Pre-mortem — assume this failed in a month: why?**
- The shadow arm reads near-empty because the slice rotates over patches creation rarely spawns on: Q3 has 16
  attempts. Mitigation: the step needs at least one shadow attempt, and the record names the count.
- A class steps on noise. Mitigation: R-CL1412-1, simulated in step 3.
- The stamp class drifts between hand-down and boundary. Mitigation: `handoff.sync` now writes the class at hand-down;
  older rows fall back to the boundary table, and the provenance is counted.
- P-R39 stays empty because no multi lane exists (R-CL-27). That is a declared state, not this row's to build. The
  record now says so instead of "no gate outcomes".

## 2. Step 2 — graded sources on deciding a direction from two small binomial samples (session A13, 2026-12-11)

**Four-step: step 2 of 4**

| # | Source | Finding | Scope | Grade |
|---|---|---|---|---|
| 1 | Agresti & Caffo, "Simple and effective confidence intervals for proportions and differences of proportions result from adding two successes and two failures", The American Statistician 54(4), 2000 (https://doi.org/10.1080/00031305.2000.10474560) | the naive comparison of two proportions behaves badly at small counts. A shrunk (pseudo-count) comparison has close to nominal coverage | two-sample binomial, small n | A |
| 2 | Kruschke, "Bayesian estimation supersedes the t test", Journal of Experimental Psychology: General 142(2), 2013 (https://doi.org/10.1037/a0029146) | decide a difference from the posterior of the difference, with a stated region of practical equivalence. "Undecided" is a legitimate outcome, not a forced sign | two-group comparison | A |
| 3 | Efron & Morris, "Stein's paradox in statistics", Scientific American 236(5), 1977 (https://doi.org/10.1038/scientificamerican0577-119; popular account of their JASA papers) | shrinking many small-sample rates toward a pooled rate dominates treating each alone | many parallel rates | A (summary of refereed work) |
| 4 | Russo, Van Roy, Kazerouni, Osband & Wen, "A Tutorial on Thompson Sampling", Foundations and Trends in ML 11(1), 2018 (arXiv:1707.02038) | **arguing the other way:** acting on posterior draws under uncertainty is what makes a bandit learn. A rule that holds until it is sure under-explores and learns slowly | sequential allocation with regret | A |

**What it settles.**
- Decide on A: rows 1 to 3 agree that a raw-sign comparison of two small binomial samples is the wrong rule. The
  comparison should be shrunk toward the pooled rate, and "undecided" must be an outcome.
- Row 4 argues the other way. A hold slows learning, and that cost is real. But P-R40's step is not the bandit's
  exploration. The shadow slice (P-R5) is the exploration, and it runs every tick whatever the weights do. P-R40 moves a
  prior weight once a phase. Row 4's cost therefore falls on how fast a weight moves, not on whether anything is
  explored, and the simulation measures that cost (power at the measured N).

## 3. Step 3 — the options broken, and the recommendation (session A13, 2026-12-11)

**Four-step: step 3 of 4**

**What is built either way, the same in every option (engineering, not the ruling):**
- `adaptive_apex/prospecting/vindication_arms.py`, `measure` and `write_arms`. The arms are measured at a boundary for
  the phase that just ended and written into `exploration_slice.json` (a store in the C-G15 named write set that had no
  writer). The ratified slice fields are kept.
- An attempt is an answered timing-judge batch of a strategy spawned in the phase. A pass is its `final_pass` (Rule B,
  Q4). Open batches are counted beside the arms, never as fails.
- The table arm is the handed-down strategies.
- The shadow arm is the strategies not handed down whose patch was in the slice on the spawn date.
- The live-contribution half is written as ABSENT (X1), never 0. Per level is stated degenerate: the table carries no
  level, and the ladder is unwired.
- `handoff.sync` writes `stamp class <c> at hand-down` onto each new hand_off finding.
- P-R39: `simplicity_for_row` writes `batch_id` (`BG-<sid>`) and no closure. `boundary_learning._closed_verdicts` reads
  closure from the KC4 pool, refuses an open or unplaceable row by name, and passes only closed rows to the unchanged
  `bucket_vindication`. The result goes onto the boundary's `router_credits.jsonl` row.

**The ruling — how a class's direction is decided** (simulated, `scripts/mc_cl1412_vindication_step.py`):

| Option | What it is | Breaks on | Carried |
|---|---|---|---|
| (a) raw-yield sign | the pre-build step: every class steps by sign(class yield - shadow yield), ties step down | **small N per cell**: on the measured Q4 arms (5 passes in all) it steps 100% of class-phases in a world where the class and the slice are the SAME, and drops 27-30% of classes one attention level within two phases (smoke, 60 worlds × 3 seeds) | **REJECTED** |
| (b) comparator d with a hold | P(shadow > class) and P(class > shadow) under comparator d's Beta posteriors. Both priors are centred on the two arms' pooled rate, with d's ruled N0 = 500, bar 0.80 and floor 1e-4 (13089836). Step down at P(shadow > class) ≥ 0.80, up at P(class > shadow) ≥ 0.80, otherwise HOLD; the phase counter moves only on a decided call. The pooled table arm must still reach N_FLOOR 384 (the slice's ratified refusal, unchanged) | power: at the measured N a class 5× worse than the slice is decided in only ~~~12%~~ *(struck 2026-12-11, section 5: a 60-world smoke figure; the gate of record reads 9.5-10.3%)* of class-phases. At 20× the N it drops within two phases in ~97% of class-worlds. In a null world at 20× the N it still makes a wrong step in ~30% of class-phases (bar 0.80 on each side) but drops ~~≤ 2.4%~~ *(struck 2026-12-11, section 5: smoke figure; the gate of record reads 2.2-3.6%)* | **RECOMMENDED** |
| (c) a fresh frequentist test (e.g. two-proportion z at 5%) | a new decision rule | a NEW NUMBER in a decision path (α) with no ruling; it duplicates a comparator the estate already ruled for the same two populations (the shadow challenge compares shadow patches against focused ones) | **REJECTED** |

**RECOMMENDATION: (b), PROVISIONAL R-CL1412-1.** It adds no number. Every constant is comparator d's, ruled under
13089836 for the shadow challenge, which is the same counterfactual P-R40 names.

**What it does that the check does not require (R3):**
- every boundary record now shows the real attempt and pass counts on both arms, the class provenance, the open
  batches and the absent live half, so a deferral can be told apart from a missing input;
- the hand-off carries its class for every future boundary;
- P-R39 names its batch and its refusals instead of being refused wholesale.

**Break-test (the seven items).**
- **Reused holdout:** P-R39 reads only resolved batches. P-R40 reads final verdicts that the judge has already ruled
  (Rule B).
- **Hindsight labels:** the stamp class falls back to the boundary's table for hand-offs written before this build.
  Stamps are liquidity and spread tiers computed from prices, not from outcomes. The fallback is counted on the record,
  and new hand-offs carry their own class.
- **Small N per cell:** this is exactly what (b) answers; (a) fails it.
- **Uncounted trials:** no strategy is judged here. The step re-weights a prior.
- **Cost differences:** none. No cost path is read or moved.
- **A settled ruling it re-opens:**
  - P-R40's step size stays CL-1392's. N_FLOOR stays the slice's. Comparator d is reused as ruled, not changed.
  - The pin `tests/test_learning_wires_fabric.py::test_pr40_step_defers_below_floor_and_holds_weights` keeps the
    pooled-yield shape working. That path still exists for that shape, and no writer produces it.
- **An existing module it duplicates:** none. The counts come from `judgement_record` (the one judged-count reader),
  the direction from `focus_allocator.d_probability`, and the spawn join from `handoff.spawned_strategies`.

## 4. Step 4 — pre-registration, committed alone before the code lands (session A13, 2026-12-11)

**Four-step: step 4 of 4, the pre-registration.**

**What is built, and no more:**
- `vindication_arms.py`;
- the boundary's P2/P3 wiring and `_step_by_class` / `_closed_verdicts`;
- `simplicity_for_row`'s `batch_id`;
- `handoff.sync`'s class marker.

No step size, floor, bar or prior is changed.

**Simulation leg** (`scripts/mc_cl1412_vindication_step.py`, R24 literal in the script; seeds 1412 and 7 plus the run
day; same path: `boundary_learning._step_by_class` and `step_weights`). The criteria are fixed in the script's docstring:
- (a) null world at the measured N: (b) steps ≤ 20% of class-phases;
- (b) null world: drops ≤ 5% of class-worlds;
- (c) every scenario: (b)'s wrong-direction steps are at most (a)'s;
- (d) at 20× the N, a 5×-worse class drops within two phases in ≥ 50% of class-worlds.

RED (`--plant-sign`, (a) as the shipped rule) must fail (a).

**Planted run** (`tests/test_cl1412_vindication_inputs.py`, 8 tests). Four plants:
- arms written and read;
- verdict names its batch;
- closure read from the pool and persisted;
- hand-off carries its class.

Four twins:
- nothing judged defers WITH the measured counts;
- an undecided class holds;
- a class off the table is unrecorded and steps nothing;
- off a boundary nothing is measured.

Expected RED on HEAD's modules, GREEN after.

**Unmoved:** `tests/test_learning_wires_fabric.py` and `tests/test_overlay_adoption_2026_09_03.py` pass unchanged.

**Agreement:**
- The code leg, the store leg and the research leg agree:
  - the code: a reader with no writer, and a writer that cannot know closure;
  - the stores: no arms key, no verdict store, weights frozen at 1.0 since 2026-10-01, and Q4's 421 against 151
    attempts with 5 passes in all;
  - the research: shrink toward the pooled rate, allow "undecided".
- They agree that the arms must be measured from the judgement record and that the direction cannot be a raw sign.
- They DISAGREE on speed. Russo et al. weigh the cost of holding, and the simulation shows (b) seldom decides at
  today's N. That cost is accepted and stated: at today's pass rates the weights will mostly hold until more passes
  accrue, and the record will show why.

RULINGS: R-CL1412-1 PROVISIONAL (step 3, option b), self-resolved, routed to amos-assistant.

## 5. Step 4 results — the gate of record and the planted run (session A13, 2026-12-11)

**Read against the pre-registration 3da54de3 (section 4).** The build is as section 4 says, and nothing more. It is in
this tree's working copy and lands once the claim on `boundary_learning.py` clears. The claim waits on A9's F17, whose
hunks are P5 only.

**Gate of record** (`scripts/mc_cl1412_vindication_step.py`, committed alone at 04637e1c; 400 worlds per seed; seeds
1412, 7 and 20261211):
- `artifacts/mc_cl1412_vindication_step/run_20261211.json`: **PASS**. Criteria (a), (b), (c) and (d) hold for every
  seed.
  - Null world at the measured N: (b) steps 3.0-3.9% of class-phases and drops 0-0.1% of class-worlds.
  - 5×-worse class at the measured N: decided in 9.5-10.3% of class-phases. This is the low power section 3 states.
  - At 20× the N, the worse class drops within two phases in 97.8-98.4% of class-worlds.
  - Null world at 20× the N: 28.9-31.3% wrong steps, drops 2.2-3.6%.
- `artifacts/mc_cl1412_vindication_step/plant_sign_20261211.json`: **RED-AS-EXPECTED**. The raw sign as the shipped rule
  fails (a) and (b) on every seed: it steps 100% of class-phases in the null world and drops 26.5-31.2% of classes.

**Planted run** (`tests/test_cl1412_vindication_inputs.py`, 8 tests):
- On HEAD's three modules, with only the new `vindication_arms.py` beside them: **7 failed, 1 passed**.
  - The four plants failed for the reasons named: no slice report written; `KeyError: 'batch_id'`; the whole
    vindication refused, `KeyError: 'b1'`; no class on the hand-off.
  - Three twins also failed on HEAD. Their assertions read the new record: `MEASURED` in the deferral, `held`, and the
    slice report. The off-boundary twin passed on both, as it should.
- On the build: **8 passed**.

**Unmoved:** `tests/test_learning_wires_fabric.py` (its P-R40 pin `test_pr40_step_defers_below_floor_and_holds_weights`
uses the pooled-yield shape, kept) and `tests/test_overlay_adoption_2026_09_03.py` are in the focused set. Its counts
are recorded in the build's addendum.

**Agreement:**
- The gate confirms the break-test: (a) is noise at today's N, and (b) holds without losing the demotion once the
  evidence exists.
- It also confirms the stated cost: at today's pass rates (b) seldom moves a weight.

## 6. Break test (step 14), registered (session A13, 2026-12-11)

### Break test F331-VINDICATION-INPUTS-UNWRITTEN#1
- attack the check's own claim :: `artifacts/mc_cl1412_vindication_step/plant_sign_20261211.json` (the raw sign run as the shipped rule fails criteria (a) and (b) on every seed)
- include files I did not write :: `research/data/R-CL1412/measure_arms_jr.py` run over the live `data/prospecting/fabric_ledger.jsonl` and `data/trials/kc4_pool.jsonl`, both written by the loops, not by this build
- vary the world size :: `artifacts/mc_cl1412_vindication_step/run_20261211.json` (its `scaled_20x` leg: the worse class drops in 97.8-98.4% at 20x the measured N)
- try the obvious fix and show it is wrong :: `adaptive_apex/prospecting/exploration_slice.py:85` (wiring `build_slice`'s caller writes no yield: its body has no outcome term); option (a), the raw sign, fails at `artifacts/mc_cl1412_vindication_step/plant_sign_20261211.json`
- run it where I did not write the tests :: `tests/test_learning_wires_fabric.py` and `tests/test_overlay_adoption_2026_09_03.py` pass on the build inside the focused run (addendum 1716)
- reproduce on the unchanged code first :: commit 6a56bdd0 (section 5: the plants run on HEAD's three modules, 6 of the 7 tests in that file RED)
- walk it on the AST, not on a string :: NOT PERFORMED (no check here is a code-walk; the hand-down class is parsed from the finding text by `class_at_handdown`, a stated string marker written by one writer, `handoff.sync`)
