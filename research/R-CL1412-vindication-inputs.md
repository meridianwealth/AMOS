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
| 1 | Agresti & Caffo, "Simple and effective confidence intervals for proportions and differences of proportions result from adding two successes and two failures", The American Statistician 54(4), 2000 | the naive comparison of two proportions behaves badly at small counts. A shrunk (pseudo-count) comparison has close to nominal coverage | two-sample binomial, small n | A |
| 2 | Kruschke, "Bayesian estimation supersedes the t test", Journal of Experimental Psychology: General 142(2), 2013 | decide a difference from the posterior of the difference, with a stated region of practical equivalence. "Undecided" is a legitimate outcome, not a forced sign | two-group comparison | A |
| 3 | Efron & Morris, "Stein's paradox in statistics", Scientific American 236(5), 1977 (popular account of their JASA papers) | shrinking many small-sample rates toward a pooled rate dominates treating each alone | many parallel rates | A (summary of refereed work) |
| 4 | Russo, Van Roy, Kazerouni, Osband & Wen, "A Tutorial on Thompson Sampling", Foundations and Trends in ML 11(1), 2018 | **arguing the other way:** acting on posterior draws under uncertainty is what makes a bandit learn. A rule that holds until it is sure under-explores and learns slowly | sequential allocation with regret | A |

**What it settles.**
- Decide on A: rows 1 to 3 agree that a raw-sign comparison of two small binomial samples is the wrong rule. The
  comparison should be shrunk toward the pooled rate, and "undecided" must be an outcome.
- Row 4 argues the other way. A hold slows learning, and that cost is real. But P-R40's step is not the bandit's
  exploration. The shadow slice (P-R5) is the exploration, and it runs every tick whatever the weights do. P-R40 moves a
  prior weight once a phase. Row 4's cost therefore falls on how fast a weight moves, not on whether anything is
  explored, and the simulation measures that cost (power at the measured N).

