# R-CL1039 — the sizer's deployed flat, replayed into each fill's charge (F101 / CL-1039)

*Session A4, worktree wt-A4, 2026-12-04. Cluster F101-SIZER-OMITS-DEPLOYED-FLAT, dispatched from batch
B-2026-12-04 (Hussain, 2026-12-04: "thats okay create a new batch with those 8"). The row was logged by A3
through the door (vault row 77f55e88, door lines 3556c3f9) from the CL-801 gate's run 2.*

## 1. Route (R4, in order; the step that answered)

**The defect claim, with its file and quote.** `adaptive_apex/testing/evidence_sizing.py`, `net_of_fixed_fees`,
docstring *"`returns` with each step's fixed fee subtracted (F101 / CL-346)"* and the line
`out.append(float(r) - f)`. T2 (`scripts/t2_live_run.py`, `_budget_for`) feeds it the paper path replayed
EXACTLY at the judge day (`paper_rate.restated_bar_path`, CL-801 T′) and then subtracts the deployed flat from
the step each fill is on. The paper path charges a fill MULTIPLICATIVELY (`t1_paper.step_paper`: entry
x 1/(1+c), exit x (1-c)), so the netted series is not the path a fill charged rate + flat would have made.

1. **Our own cached data.** `research/cl801/r2_*` (the CL-801 gate's run 2): additive per-fill netting of a
   RATE difference misses the exact replay by up to 1.80, 2.04 and 1.82 bps a step. The same identity holds
   for a flat. Answers that the shape is wrong; does not answer how large it is for the flat today.
2. **The failing thing's own docstring.** `net_of_fixed_fees` says what it does (subtracts) and is silent on
   exactness. Silence is not an explanation (clause b).
3. **The provenance and its scope.** `research/R-F101-sizer-fixed-fee.md` section 2: *"growth over a given
   trade sequence is gross growth less the fee per fill — exactly per-fill netting"*. The word *exactly* is a
   first-order claim whose scope (a fee small against the bar move) is not stated; its section 4 measured
   flats of 8.4179 and 10.0367 bps. Addendum 837 rules THAT the fee is netted, not the arithmetic.
4. **Who consumes the value.** `_budget_for` -> `budget_estimator.estimate_budget(fixed_fees=...)` ->
   `evidence_sizing(fixed_fees=...)`: the status (SIZED / NON_POSITIVE / ...) and the sized fraction of
   every T2 row with a deployed flat. `health/cost_parity.py` (`HC.cost.fixed_fee_parity`) reads the row's
   `fixed_fee_per_side_bps`, the flat as a number, not the netted path.
5. **The store that records what happened.** `data/tester/t2_status.json` (as_of 2026-12-04): 44 rows carry a
   deployed flat, from 0.0 to 165.05 bps a side, not the 8.4 to 10.0 bps the row quotes. Measured below
   (section 9): up to 4.80 bps a step off. **This step answered: the defect survives, and is larger than the
   row said.**
6. **The ledger.** Addendum 837 (the netting, option a), addendum 1538 (T′ item 4: *"never an additive
   per-fill netting"* for the rate) and the CL-801 build's own words, *"F101's existing flat netting is not
   touched by this build"*.

**Clause (c) applies to the row's own figure.** The row's *"about 0.015 bps at the live flats of 8.4 to 10.0
bps"* was true of the two fx rows R-F101 measured on 2026-10-20. The deployed sizes have since fallen to
USD 80 to 375 on most rows, so the same per-order minimum is 14 to 165 bps a side. The figure explained the
absence of a larger measurement; it placed no bound on today's.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check "fixed fee"`: `testing/framework_deployment.py` (restate), 
`scripts/mc_f101_sizer_fixed_fee.py`, `scripts/mc_cl697_basket_net_cost.py`. Read directly:
- `paper_rate.restate_points` already replays every 0/1 fill exactly, with a factor (1+s)/(1+t) on a buy and
  (1-t)/(1-s) on a sell, from the fill's bar on. It is the mechanism; the flat is one more term of `t`.
- `evidence_sizing.fixed_fee_series` builds the per-step flat; `net_of_fixed_fees` subtracts it.
- `framework_deployment.restate` adds `per_fill_restatement_bps` to each fill's shortfall (T2's cost tests).
- `health/cost_parity.py` compares the flat number three ways.

Nothing replays the flat into the path today. Nothing new is needed beyond one term in the existing replay.

## 3. Differential

| Candidate gap | Predicts | Evidence that separates |
|---|---|---|
| G1 the netting is additive: it drops the cross term g x f on an exit held over a moving bar and f^2 + 2fs on an entry | a gap on the fill steps only, scaling with f x g on exits and f^2 on entries; equal step counts | measured: every live row's gap sits on its fill steps; the entry-only HOLD rows show 0.04 bps at 14.5 bps flats and 3.65 bps at 165 bps, the f^2 + 2fs curve |
| G2 the fee builder and the replay read different fill sets, so a fee lands on a step the replay has no fill on | gaps on non-fill steps, or step counts that differ | measured: 44 of 44 rows have equal step counts (e.g. 24/24, 60/60) and no gap off a fill step |
| G3 multi-leg weighting: a 1/n_legs share of the AGGREGATE return is not a leg's fee once the legs' equities differ | a gap that grows with the legs' divergence, zero on one leg | latent: all 44 live rows are single-leg today; the exact replay is per leg (before `combine_legs`), so it closes G3 by construction |

G1 is the gap; G3 is the same gap's second form and is closed by the same mechanism. G2 is ruled out on the
store.

## 4. Gap (R3)

**What is missing:** the deployed flat is not part of the charge the sizer's path replays. Each fill's
charge is replayed exactly at the registry rate, and then the flat is subtracted additively from one step.
**What the system does today in its absence:** the sizer sizes on returns that differ from the path a fill
charged rate + flat would make, by up to 4.80 bps a step on the live stores (S-BG-0239), and the SIZED row
S-BG-0238's fraction reads 0.002116 where the exact path gives 0.002053 (3.0% high).

**What the mechanism does that the check does not require.** The row asks that the sizer's net returns match
the exact path. The build makes the flat a term of the ONE replay, so: (1) entries are exact too (the f^2
term, 3.65 bps on HOLD-PME.AU, which the row does not name); (2) multi-leg strategies are exact per leg,
before the legs combine (G3), which the 1/n_legs share cannot be; (3) one route charges a fill, where today
two routes charge one fill and could drift independently.

## 5. Classification

Not money or a venue order (the sizer's output is a record; the deployed size is the framework's,
R-F02-6), not the universe or compliance, not a section 51 or 46.3 amendment, not an append-only rewrite,
not an external send. **No new number:** the flat is the one addendum 837 rules netted, read from the same
dial, and the replay is the one addendum 1538 ruled for the rate. The sized fraction moves because its
arithmetic becomes exact, not because a figure or threshold changes. The row's own cells read `eng | no`.
Engineering; built, not parked.

## 6. Pre-mortem

Assume this fix failed in a month. Why?
1. **The flat is charged twice**: in the replay AND by `net_of_fixed_fees`. Guarded by a plant (`double`)
   and by T2 passing the fee series as recorded-only.
2. **The parity checker reads "the sizer nets no fixed fee"** because the netting moved: `cost_parity` reads
   `fixed_fee_per_side_bps`, which T2 keeps writing; a test pins it.
3. **The sizer's record says "no fixed-fee series supplied"** while the path carries the fee: the record
   must say the fee is in the path, with its total and steps.
4. **A peer edits `restate_points`** (A2 holds `paper_rate.py` for F16 / CL-1058): the claim waits for it,
   and the build rebases onto whatever lands.
5. **An UNPRICED or averaged fill**: the path is UNMEASURED already (no number), unchanged by this build.
   The averaged engine's partial-order flat (`partial_flat_excess_bps`) is not in the path, as before: the
   replay refuses averaged rows. A stated limit, not new.
6. **The default flat of 0 changes HEAD's behaviour**: a twin pins the path bit for bit at flat 0.

## 7. Research, graded (searched 2026-12-04)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Morton & Pliska (1995), *Optimal Portfolio Management with Fixed Transaction Costs*, Mathematical Finance 5(4) 337-356; abstract read at RePEc (R-F101 section 3) | a fixed fraction of portfolio value is paid on each trade: wealth is MULTIPLIED by (1 - c) at a trade | decides: the fee is a factor on wealth at the fill, so the exact net path is the replay, not a subtraction |
| A | Novy-Marx & Velikov (2016), *A Taxonomy of Anomalies and Their Trading Costs*, RFS 29(1) 104-147; abstract read at RePEc/NBER w20721. CITED, the formula NOT READ | **the other way:** net spreads are reported as gross less trading costs; the standard reading is gross minus turnover x cost, a first-order netting | shapes the limit: additive netting is the literature's accepted approximation when costs are small against the period's return. It is not small here: 165 bps a side against a 1.5% bar |
| C | Tuck, Barratt & Boyd, *Portfolio Construction Using Stratified Models*, arXiv 2101.04113 (preprint, not peer reviewed; sells nothing) | **the other way:** subtracts shorting and transaction costs from each day's return, then compounds | not leaned on; shows the additive convention is in use |
| C | *Seasonal Trading in Commodity Futures*, arXiv 2609.12227 (preprint, not peer reviewed; sells nothing) | net return = (1 + g)(1 - c)^2 - 1, the one-way cost applied at entry and exit as factors | not leaned on; agrees with the A source |

Decided on A (Morton & Pliska): the fee is a factor at the fill. The other-way A source is an approximation
whose validity is first order in c, which the live flats no longer satisfy. No B source applies.

## 8. Reconciliation

- **The code** (what runs): T2 replays the RATE exactly per fill (`restated_bar_path`) and nets the FLAT
  additively per step (`net_of_fixed_fees`). Two routes for one fill's charge.
- **The vault and ledger** (what was ruled): 837 rules that the flat is netted per fill; 1538 rules the exact
  replay for the rate and calls additive netting off by about 2 bps a step; CL-1039 records the flat as a
  LIMIT of F101's seam.
- **The research** (what is known): wealth is multiplied at a fill (A); subtraction is a first-order
  approximation (A, other way).

**Where they disagree, and why.** The code and 1538 disagree on the flat: an **unbuilt intent**, because the
CL-801 build scoped itself to the rate ("not touched by this build"), so the reasoning that retired additive
netting for the rate was never carried to the flat. The row and the store disagree on the size: a **stale
figure**, the 2026-10-20 flats of two fx rows, superseded as deployed sizes fell.

## 9. Measured on our stores

**Derived from data**, read only: `data/tester/t2_status.json` (as_of 2026-12-04), `data/tester/t1_state.jsonl`
(windowed by `window_restart`), `data/tester/telemetry.jsonl` (on the current series), judge day 2026-12-04.
For each of the 44 rows with a deployed flat: the HEAD sizer series (the restated path, less
`fixed_fee_series`) against the exact replay (the restated path with the flat added to each fill's judge-day
charge). Script: the session scratchpad's `measure1039.py`, its method restated here.

| Row | Flat a side | Fills | Max gap a step | Summed gap | Status (HEAD -> exact) |
|---|---|---|---|---|---|
| S-BG-0239 | 43.45 bps | 7 | 4.80 bps | +6.32 bps | NON_POSITIVE -> NON_POSITIVE |
| S-BG-8878 | 88.69 bps | 2 | 4.44 bps | -5.41 bps | UNSIZED_BELOW_FLOOR (unchanged) |
| HOLD-PME.AU-1d | 165.05 bps | 1 (entry) | 3.65 bps | -3.65 bps | UNSIZED_BELOW_FLOOR (unchanged) |
| S-BG-0238 | 43.45 bps | 4 | 2.98 bps | +3.34 bps | SIZED -> SIZED, fraction 0.002116 -> 0.002053 |
| S-BG-10924 | 34.29 bps | 5 | 2.85 bps | -0.75 bps | UNSIZED_BELOW_FLOOR (unchanged) |
| HOLD-1308.HK-1d | 135.53 bps | 1 (entry) | 2.72 bps | -2.72 bps | UNSIZED_BELOW_FLOOR (unchanged) |
| the other 38 | 0.00 to 93.27 bps | 0 to 5 | 0.00 to 1.14 bps | | unchanged |

No status changes today; one SIZED fraction moves 3.0%. The gap's sign differs by row (entries charge less
exactly than additively; exits held over a rise charge more), so it is not a uniform bias either way.

## 10. Step 4 — pre-registration (2026-12-04, written before any gate or build code)

**Simulation leg:** scripts/mc_cl1039_flat_replay.py

Worlds: 1,000 per seed. Each draws a 160-bar GBM close series (daily sigma 0.015, a priori, CL-801's SIGMA),
a registry rate a side from {5, 12, 30} bps (a priori, spanning the live dials), and a flat a side
log-uniform on [1, 200] bps (derived from data: the live flats are 0 to 165.05 bps). The strategy is the REAL
`t1_paper.step_paper`, family `breakout` N=20 M=10. The STORE is the engine at the rate; the REFERENCE is the
engine at rate + flat (the path a fill charged both would make); the BUILD is `restated_bar_path` over the
store with the flat; HEAD is `restated_bar_path` at the rate less `fixed_fee_series`.

- **I1 exactness:** the build's step returns equal the reference's to 1e-9 in every world with a fill.
- **I2 the fault, reported:** HEAD's maximum step error, and the share of worlds above 0.5 bps a step
  (CL-801's a-priori sizer tolerance).
- **I3 twin:** at flat 0 the build's path equals HEAD's restated path bit for bit.
- **I4 materiality, reported:** worlds whose sizer status differs between HEAD and the build.
- **Plants, each must turn I1 RED on both fixed seeds:** `additive` (the sizer series is HEAD's),
  `buys_only` (the flat on entries only), `double` (the flat in the path AND netted).
- Seeds: fixed 1039 and 20261204; one fresh seed drawn at run time and recorded.
- **Verdict rule:** PASS if I1 and I3 hold on all three seeds and every plant is RED on both fixed seeds;
  otherwise the build is not adopted.

### 10.1 Amendment, after run 1 and before run 2 (2026-12-04)

**Run 1 is VOID.** Both fixed seeds read PASS with `with_fill` 0: no world traded, so I1 to I4 were vacuous.
The cause is my own pre-registration: *"a 160-bar GBM close series"* sits wholly inside the family rules'
warm-up (`scripts/run_specifications.py`, `WARMUP = 252`), so the breakout rule never signals. Run 1's records
are kept in `research/cl1039/r1_*`.

**The amendment, and nothing else:** each world's series is 252 + 160 = 412 bars (the warm-up, derived from the
code, plus the 160 a-priori trading bars as registered). Every invariant, tolerance, plant, seed and the
verdict rule stand as registered. A world with no fill still counts in `worlds` and not in `with_fill`, and
the verdict now also requires `with_fill` above zero on every seed, so a vacuous pass cannot recur.

## 11. Step 4 results (2026-12-04; run 2, as pre-registered in section 10 and amended in 10.1)

**Simulation leg:** scripts/mc_cl1039_flat_replay.py

Records are in `research/cl1039/r2_*`, and the fresh seed is in `r2_fresh_seed.txt` (2381534656). Run 1 is
VOID and kept as `r1_*_VOID.json`. One smoke run of 20 worlds on seed 1039 came after the amendment and before
run 2. It is disclosed here and is not a result.

| Invariant | Seed 1039 | Seed 20261204 | Fresh seed 2381534656 |
|---|---|---|---|
| Worlds with a fill (of 1,000) | 999 | 998 | 999 |
| I1 exactness: build against the engine at rate + flat | **holds**: 0 bad, max 4.4e-16 | **holds**: 0 bad, max 6.7e-16 | **holds**: 0 bad, max 4.4e-16 |
| I2 HEAD's additive netting, max error a step | 7.36 bps | 6.92 bps | 7.10 bps |
| I2 worlds above 0.5 bps a step | 368 | 381 | 383 |
| I3 twin: flat 0 is bit for bit the rate replay | **holds**: 0 bad | **holds**: 0 bad | **holds**: 0 bad |
| I4 worlds whose sizer status moves | 0 | 0 | 1 |

| Plant | Seed 1039 | Seed 20261204 |
|---|---|---|
| additive (HEAD's route) | RED, I1 bad in 999 | RED, I1 bad in 998 |
| buys_only | RED, 996 | RED, 997 |
| double (the flat replayed and netted again) | RED, 999 | RED, 998 |

**The verdict, by the pre-registered rule as amended: PASS.** I1 and I3 hold on all three seeds, every world
set traded, and every plant is RED on both fixed seeds.

## 12. Break-test before adopting (drill step 14)

- **Reused holdout:** none. No held-out data is read, and the worlds are drawn.
- **Hindsight labels:** none. Each fill's charge is the judge-day reading T2 already uses (CL-801 item 3). The
  flat comes from the same dial T2 restates from.
- **Small N per cell:** 1,000 worlds a seed, and 998 to 999 of them trade. The live measurement covers 44 of
  44 rows with a flat.
- **Uncounted trials:** one gate. Run 1 is VOID and disclosed, the smoke run is disclosed, and the plants are
  counted apart.
- **Cost differences:** this is the subject. The flat is the 837-ruled figure, unchanged. Impact is still not
  netted (R-F101 section 5's stated limit, unchanged).
- **A settled ruling it re-opens:** none. 837 rules that the flat is netted per fill, and this build changes
  how, not whether. 1538 already retired additive netting for the rate.
- **An existing module it duplicates:** none. It adds one term to `paper_rate.restate_points`, the existing
  replay. `net_of_fixed_fees` stays, now documented as first order only.

**Scenarios the research covered that the build might miss:**
- The averaged engine's partial-order flat: the replay refuses averaged rows (UNMEASURED), as before.
- An UNPRICED fill: UNMEASURED, as before.
- A multi-leg strategy: the build is exact per leg (the two-leg test). The gate's worlds are single-leg, and
  so are all 44 live rows.

## 13. Triangulation

**Agreement:** the three legs agree:
- **Research:** a fill's fee multiplies wealth at the fill (Morton & Pliska).
- **Ledger:** 1538 ruled the exact replay for the rate. 837 rules the flat netted on the same fill.
- **Measurement:** the replay matches the real engine at rate + flat to 7e-16 in every trading world. The
  additive route misses it by up to 7.36 bps a step in simulation and 4.80 bps on the live stores.

They disagree with the additive convention of the other-way sources. That convention is a first-order
approximation, and at today's 14 to 165 bps flats the measurement refutes it. The row's own 0.015 bps figure
is stale (section 1, clause c).

### Break test F101-SIZER-OMITS-DEPLOYED-FLAT#1
- attack the check's own claim :: the gate's plants `double` and `buys_only` attack I1 from inside, each RED in 996 to 999 worlds, `research/cl1039/r2_plant_double_1039.json`
- include files I did not write :: `tests/test_cl801_paper_rate.py` (A13) and `tests/test_cl1058_leg_key_owner.py` (A2) pass on the build, inside `research/cl1039/focused_after_fix.txt`
- vary the world size :: 44 real T2 rows (`research/cl1039/measure_live_2026-12-04.py`) and 1,000 drawn worlds a seed over flats of 1 to 200 bps (`research/cl1039/r2_seed2381534656.json`)
- try the obvious fix and show it is wrong :: netting each step multiplicatively, (1+r)(1-f)-1, still misses the engine by 2.39 bps a step against 2.57 for HEAD and 0.0000 for the replay, `research/cl1039/obvious_fix_check.txt`, because an entry's charge divides and the stored rate is already in the step
- run it where I did not write the tests :: the focused set's 45 other test files, 723 collected, 723 passed, `research/cl1039/focused_after_fix.txt`
- reproduce on the unchanged code first :: the live measurement ran on HEAD 1eb1feb7 before any edit, `research/cl1039/measure_live_2026-12-04.py`; the plants were RED on 1eb1feb7 (commit `15173e80`'s message)
- walk it on the AST, not on a string :: NOT PERFORMED. The wiring test reads `_budget_for`'s source text, not its AST; the behaviour is pinned by the replay tests instead
