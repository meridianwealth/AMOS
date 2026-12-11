# R-CL1407-1 — CL-1407: how does a patch climb the attention ladder, and how far may it climb today? (F327, session A15, 2026-12-11)

Ruling ask R-CL1407-1, four steps. Row CL-1407 (vault `05-build/open-items.md`): *"The attention ladder above
L0 does not run: `attention_index.level_move` (P-R24) and the L1 `light_scan` have no production caller and
the tick passes the allocator no `next_level_cost`"*. The row's own words name what it decides: the ladder
moves ATTENTION (an allocation), which the provisional claim refuses as a kept kind (F272 / CL-1043), so this
is an ask, not a self-resolved provisional. Measured data and scripts: `research/data/R-CL1407-1/`. Tree
d6a0d7cd; live stores read 2026-12-11 ~18:50Z.

## 1. Route (R4)

Claim: the ladder never moves a patch. FILE and QUOTE: `amos_edge_prospecting_v4.yaml` `attention_ladder.rule`:
*"a patch may only move one level per cadence tick, and only if its index justifies the cost step; the cost
ratios between levels are MEASURED from the fabric ledger per instrument class (~10x is the a-priori
placeholder until then, P-R31); every level records what it spent and found"*. `scripts/run_prospecting.py`
(the freeze guard before `allocate_attention`): *"level moves are the focus allocation"*. Step 1 (our data)
answered: the live `data/prospecting/fabric_ledger.jsonl` holds 104,491 LOOK rows, stage `sentinel` 94,779
and `hand_off` 9,712, **0 at L1, L2 or L3**, and every one carries the same all-zero cost vector, so no ratio
between levels can be measured from it. Step 2 (the docstrings) agrees and adds a reason: `light_scan.py`
names the gap it was built for (*"patches climb from L0 straight to L2 — a ~100x cost step — on volatility
alone"*) and has no production caller. The defect survives the routing: the ladder's parts exist, nothing
runs them.

## 2. Differential

- **G-A: the ladder is unwired.** `level_move` and `light_scan` have no production caller (row CL-1407's grep;
  re-checked on d6a0d7cd: `level_move` appears only at its def and the freeze board's name `level_moves`).
- **G-B: `level_move` itself is wrong for a level-dependent cost step.** It takes ONE `cost_step` and uses it
  both to climb out of the current level and to descend from it. With a step that grows per level (the design's
  ~10x), a patch that just climbed is judged against the NEXT level's step and falls back at once. Step 1
  replays it: 1,887 reversals within three ticks in 1,939 moves.
- **G-C: the cost step has no unit the index can be compared with.** The index is already *"expected objective
  gain per unit cost of the NEXT level"* (`focus_allocator.index_policy`). A cost step that multiplies by ~10
  per level, compared with a per-unit-cost figure, charges the cost twice. Step 1: no recorded index (max
  2.596) ever clears ten times the fabric mean (median 0.344).
- **G-D: the levels above L1 have no machinery to run.** L2 is *"the existing edge_screen machinery pointed at
  it; episodes enter the trial registry"* (KC4-counted) and is preceded by an availability probe that does not
  exist (`capability_inventory --check availability_probe` and `--check estimate_mode`: no module).
Evidence that separates them: G-A is measured (0 rows above L0). G-B is reproduced by replaying the shipped
function. G-C is measured on the recorded index values. G-D is an inventory result. All four are real, and
each needs a different part of the fix.

## 3. Gap (R3)

Missing: a per-patch ladder level, kept on the fabric ledger, moved at most one level a tick against a cost
step the index can be compared with, with the L1 look actually run (the light scan, zero KC4) and recorded
with what it spent and found; and a hold at L1 until L2's probe and machinery exist. Today, in its absence,
every patch is read at L0 and the top 8 by index are focused; no patch is ever scanned at L1, nothing records
a level, and C-D3, C-D4 and C-D5 cannot be met.

## 4. Classification (drill step 6)

An allocation of attention: which patches get the L1 scan's compute, and later the L2 trials (KC4-counted).
Not money, not a venue order, not compliance. It is a kept kind for the provisional claim (F272 / CL-1043:
the row's word "allocation"), so this is an ask with four steps, and the build waits his word. The hysteresis
band (0.15, a priori in `attention_index.HYSTERESIS`) is CL-1392's figure (fabric contract Q14) and is NOT
asked or moved here.

## 5. Pre-mortem

Assume in a month this failed. Why? (i) Patches flapped between L0 and L1 every tick, the scan's compute was
spent on entries and exits, and no level held long enough to mean anything (G-B); (ii) no patch ever climbed,
because the cost step was set in units the index cannot reach (G-C), and the ladder looked wired while doing
nothing; (iii) a patch reached L2 and spent KC4 trials with no availability probe before it (C-D5); (iv) the
L1 scan of a 331-member patch ran 331 scans and the tick overran; (v) a patch jumped two levels in a tick
when a later code path moved it again; (vi) the L1 finding was fed into the index, changing a ruled formula
without a ruling. Each is scored in step 1 or planted in step 4.

## 6. Step 1: each option broken alone on our stores

**Stores read.** The live `data/prospecting/fabric_ledger.jsonl` (2026-09-01 to 2026-12-11, 104,491 LOOK and
4,774 INDEX_VALUE rows) and the live `data/cache/*_daily.csv`. Scripts and outputs in
`research/data/R-CL1407-1/`: `measure_ledger.py`, `replay_options.py`, `measure_noise.py` (output
`measure_ledger_2026-12-11.txt`) and `measure_cost.py` (output `measure_cost_2026-12-11.txt`).

**What the store says before any option** (derived from data):
- 122 allocating ticks, 2026-09-02 to 2026-12-11, 22 to 43 patches a tick (median 43).
- A patch's index barely moves tick to tick: median absolute log change 0.0002, 90th percentile 0.011; 3.1%
  of changes exceed 0.15 (sd 0.151, carried by those jumps). The fabric mean index per tick: median 0.344
  (0.296 to 1.713).
- Focus is already stable: 78% of ticks bring no new patch into the top 8 (mean 0.6 entrants a tick), although
  the 8th and 9th index values sit a median 1.4% apart.
- **The L1 look costs about a thousand times the L0 look in compute**, not ten: on 12 cached daily series
  (531 to 9,702 bars) the sentinel took a median 3.1 ms and the light scan a median 3,024 ms, ratio median 959
  (714 to 3,410; crypto 714 to 3,410, equity 886 to 1,398, fx 1,038 to 2,005). Wall time on this machine, one
  run: a measurement for this note, not a decision input.
- Patch sizes on the last day: 43 patches, 941 members, median 3 members, maximum 331. A scan per member of a
  large patch is hundreds of scans; a scan of the patch basket is one.

**Each option replayed on the 122 recorded ticks** (`replay_options.py`, the shipped `level_move` and
`HYSTERESIS` 0.15; "flips" = a move reversed within three ticks):

| Option | Cost step | Patches at L1 or above per tick (median, max) | Focused patches at L1+ (median) | Moves | Flips | Highest level |
|---|---|---|---|---|---|---|
| O0 no ladder (today) | none | 0, 0 | 0 | 0 | 0 | L0 |
| O1 the design's letter, shipped `level_move` | median index x 10^level | 8, 15 | 0.50 | 1,939 | 1,887 | L1 |
| O1' the letter, descent judged against the step INTO the level | median x 10^level | 19, — | — | 46 | 3 | L1 (L2 never) |
| O1' with a 3x ratio | mean x 3^level | 18, — | — | 63 | 3 | L2 (one patch) |
| O2 opportunity rate (MVT), climb to L3 | fabric mean index, every level | 18, 25 | 1.00 | 160 | 3 | L3 |
| O2c opportunity rate, held at L1 | fabric mean index | 18, 20 | 1.00 | 58 | 3 | L1 |
| O5 only focused patches may climb, opportunity rate, held at L1 | fabric mean index | 8, 8 | 1.00 | 86 | 22 | L1 |
| O5k only focused patches, the 8th index as the step, held at L1 | 8th index | 8, 8 | 1.00 | 146 | 55 | L1 |

**Breaks, option by option:**
- **O0** meets nothing: no level, no L1 look, no ratio (C-D3, C-D4, C-D5 all unmet). It is today.
- **O1 as shipped** breaks on G-B: 97% of its moves are reversed within three ticks. The L1 scan's ~3 s per
  series would be spent on entries and exits.
- **O1'** (descent fixed) is stable, but with the design's 10x no patch ever reaches L2 on 122 ticks of real
  indices (G-C). With 3x one patch does. The ratio in index units is a NEW NUMBER with no basis: the measured
  compute ratio (~960x) would put L2 out of reach by three orders of magnitude.
- **O2** is stable (3 flips) and climbs above-average patches to L3 in three ticks: with no probe and no L2
  machinery (G-D), it would either spend KC4 trials unprobed or record levels that ran nothing.
- **O2c** is O2 held at L1: stable (3 flips in 58 moves), every focused patch reaches L1, about 18 patch
  scans a tick (one basket each: ~1 minute at the measured 3 s).
- **O5** ties the ladder to the top-k cut: the load is 8 scans, but flips rise sevenfold (22), because the
  focus boundary, 1.4% wide, decides who may climb, and the scan's level is lost whenever a patch leaves the
  top 8 by a hair. It also makes the ladder a copy of the focus cut, which is the freeze comment's reading
  ("level moves are the focus allocation") that the row says is not the design.
- **O5k** is worse on the same ground (55 flips).

**Four-step: step 1 of 4**

## 7. Step 2: sources, fetched and quoted

A research leg fetched and quoted these on 2026-12-11 (agent report kept in this section; our own stores were
checked first: `research/R-F183-shadow-comparator.md` row S8 already cites Kandasamy 2016 and records Charnov's
primary as unobtainable, *"no: 403"*). Grades on addendum 411's scale.

| # | Source | Depth / grade | Locator and verbatim quote | What it says about this ask | Scope limit |
|---|---|---|---|---|---|
| S1 | Kandasamy, Dasarathy, Schneider, Póczos (2016), "The Multi-fidelity Multi-armed Bandit", NIPS, https://ar5iv.arxiv.org/html/1610.09726 | primary (HTML) / **A** (peer-reviewed theory, not independently replicated) | §1/§4: MF-UCB *"reserves the higher fidelity plays for arms with rewards close to the optimal value"*; §3 eq. 4: the switching threshold *"γ^(m) = ψ⁻¹((λ^(m)/λ^(m+1))·ψ(ζ^(m)))"*, *"the given choice represents an optimal tradeoff under the given assumptions"*; caveat: *"It is possible for the lower fidelities to be misleading under this assumption"* | A costlier level is spent on candidates near the best, and the climb threshold is per level, set by the ADJACENT cost ratio acting on the cheap level's confidence width, not on the arm's value. Multiplying an index value by the cost ratio (O1) is not what the theory does (G-C). | needs a KNOWN bias bound ζ per level (we have none); stationary rewards, not restless; best-arm regret, not a portfolio |
| S2 | Dixit (1989), "Entry and Exit Decisions under Uncertainty", J. Political Economy 97(3):620-638, https://econpapers.repec.org/RePEc:ucp:jpolec:v:97:y:1989:i:3:p:620-38 | **NOT USED** (abstract depth only; marked 2026-12-11, see the dated note at the end) — **abstract only** / **A** (peer-reviewed, widely built on) | abstract: *"The solution is a pair of trigger prices for entry and exit."* *"These gaps produce "hysteresis."" "hysteresis is found to be significant" "even with small sunk costs."* | Separate climb and descent triggers are optimal when a switch has a sunk cost. Supports a band, and supports judging descent against its OWN trigger (the entry trigger and the exit trigger are different numbers), which is G-B's fix. Its width is not this ask's (CL-1392). | one firm, two states; band comes from sunk switching cost; body not read |
| S3 | Niño-Mora (2023), "Markovian restless bandits and index policies: A review", Mathematics 11:1639, https://arxiv.org/html/2601.13045v1 | primary for the review; **second-hand** for Whittle 1988 and Papadimitriou & Tsitsiklis 1999 / **A** | §3: *"index policies are generally not optimal for the resulting RMABP"*; §4: P&T *"showed the RMABP to be PSPACE-hard, even for projects with deterministic state transitions"* | **Argues the other way**: no index rule over restless patches, ladder or top-k, is optimal in general. The design already grades the policy E (*"graded E until the return router measures it"*); the ladder inherits that grade. | second-hand for both primaries; fixed number of active arms |
| S4 | Lagziel & Lehrer (2025), "Dynamics of Multi-Stage Screening", Economic Modelling 151, 107204, https://ideas.repec.org/a/eee/ecmode/v151y2025ics0264999325001993.html | **NOT USED** (abstract depth only; marked 2026-12-11, see the dated note at the end) — **abstract only** / A- (peer-reviewed, single study) | abstract: *"adding a single stage to a screening process may produce inferior results in terms of stochastic dominance"* | **Argues the other way**: a new stage that DISCARDS on noisy evidence can make survivors worse. Points at an L1 that records and does not cut. | independent noise, fixed discard per stage; no cost per level, no demotion |
| S5 | Wang, Gang, Sun, "Sparse Recovery With Multiple Data Streams", arXiv 1707.07215, https://ar5iv.arxiv.org/html/1707.07215 | primary (partial) / **E** (venue not confirmed; not leaned on) | §1.4: *"missed signals will not be revisited in subsequent stages"* | A one-way filter loses good candidates for good. Our L0 reads every patch every tick and a patch can climb again, so a miss is never final. | multiple testing, no cost per look |
| — | Charnov (1976), "Optimal foraging, the marginal value theorem" | **NOT USED**: primary unobtainable (ScienceDirect 403, PubMed bot wall; as in `R-F183-shadow-comparator.md` S10) | — | The opportunity-rate step (O2) rests on MVT, which the estate already cites as grade A in `attention_index.mvt_should_leave`'s docstring; this note does not re-read it and does not lean on it beyond that existing citation. | — |

No source sets a numeric climb threshold for an index of our kind, and none sets a band width: any figure is
chosen a priori or derived from data.

**Four-step: step 2 of 4**

## 8. Step 3: options refined, and the recommendation

Refinements tried and kept or dropped:
- **Descent judged against the step INTO the current level** (G-B; S2's two triggers). Kept, as a change to
  `level_move`: it takes the climb step and, separately, the step that admitted the current level. With a
  constant step the two are equal and nothing moves; with a per-level step it removes step 1's 1,887 reversals.
- **The opportunity rate as the step** (O2): the tick's fabric mean index, read from the INDEX_VALUE rows the
  allocator already writes. The index is per unit cost, so the step is the rate the fabric earns elsewhere,
  not a cost multiplied in again (G-C; S1 does not multiply an arm's value by the cost ratio either). Kept. It
  is derived each tick, not a chosen figure.
- **Held at L1** (G-D; C-D5): a patch that clears the step at L1 is recorded as *"L2 eligible, held: no
  availability probe (C-D5) and no L2 machinery"*, and nothing runs. Kept: O2 unheld climbs to L3 with no probe.
- **The L1 look is one light scan of the patch basket** (the basket the tick already builds for C-O10, read
  once), seeded by the tick ordinal. Kept: per member, a 331-member patch is ~331 scans at ~3 s (pre-mortem iv).
- **L1 records and does not cut or score** (S4: a stage that discards on noisy evidence can worsen survivors).
  The scan's finding is a LOOK row at stage `L1`; the index and the focus cut do not read it (feeding it in is a
  change to a ruled formula, his, not asked here). Kept.
- **The level lives on the ledger**: a patch is at L1 on this tick if it had an L1 LOOK on the last allocating
  tick; no second store of level state. Kept (R-002's shape is a second store).
- **A deterministic work count beside the UNMETERED compute** (C-D4): each L0 and L1 LOOK records its work
  (L0: bars read; L1: observations x (permutations + 1) x features), and the ladder reports the L1/L0 work ratio
  per class. Kept: wall time is a clock in a decision path (S8); a work count is not.
- **The existing freeze `level_moves`** gates the ladder as it gates the allocation. Kept.
- **The governor authorises each L1 look** (`authorise_look`, compute UNMETERED as F326 / CL-1406 writes it).
  Kept: no new spend route.
- **O5 (only focused patches climb)**: dropped as the recommendation, kept as the alternative. ~~Its load is
  lower (8 scans a tick against 18) but its flips are sevenfold (22 against 3) and it copies the top-k cut.~~
  *(struck 2026-12-11, see the dated correction at the end)* On step 1's replay of the recorded ticks its load
  is 8 scans a tick against O2c's 18, and it flips 22 times against O2c's 3; in the gate, 8 against about 14,
  and about 25 flips against about 3.5. It also copies the top-k cut.
- **O1' with a per-level ratio in index units**: dropped. Any ratio is a new number with no basis, the design's
  10x reaches L2 never, and the measured compute ratio (~960x) would reach it even less.

**RECOMMENDATION: O2c refined.** Each allocating tick, after the allocation:
1. read each patch's level from the ledger (L1 if it had an L1 LOOK on the last allocating tick, else L0);
2. move it with `level_move` against the step = the tick's fabric mean index, hysteresis `HYSTERESIS` as it
   stands (CL-1392's figure), at most one level, descent against the step into its level, never above L1;
3. for each patch at L1 after the move, run `light_scan` on its basket (seed = tick ordinal), authorised by the
   governor, and append a LOOK at stage `L1` with its findings, its work count, its move and, where it cleared
   the step at L1, the L2 hold; a patch that cannot be scanned (short basket) is a LOOK row saying so, never a
   silent skip;
4. report the L1/L0 work ratio per class each tick (C-D4), beside the design's a-priori 10x.
Focus, the shadow challenge and the table are unchanged.

What the mechanism does that the check does not require (R3): it runs the L1 scan and records what it spent
and found, so the router can later learn whether L1 findings predict L2 value; it measures the level cost ratio
per class in a deterministic unit; and it holds every L2 climb on the record with its reason. The check (C-D3)
asks only that no patch moves more than one level per tick.

**Break-test of the recommendation (addendum 411's seven items):**
- *Reused holdout / hindsight labels.* Nothing is fitted; the step is each tick's own mean index. Step 1's
  replay used the recorded indices only to measure moves and flips, not to choose a figure.
- *Small N per cell.* 122 ticks, 43 patches: enough to count flips (3 against 1,887); not enough to say L1
  scans find anything, which nothing here claims.
- *Uncounted trials.* Seven options and nine refinements, all above. The light scan is zero KC4 by its own
  docstring (*"No rule is run"*), so no trial enters the registry.
- *Cost differences.* ~18 scans a tick at ~3 s each, about a minute per tick on the measured series; O5 halves
  it. Compute is UNMETERED in the envelope, so the governor will not refuse it; the work count is what shows it.
- *A settled ruling it re-opens.* None: the hysteresis band stays CL-1392's; the index formula and the top-k
  cut are not touched; the freeze comment's reading ("level moves are the focus allocation") is the row's
  finding, not a ruling (no addendum rules it).
- *An existing module it duplicates.* `level_move`, `light_scan`, the C-O10 basket, `authorise_look`,
  `tick_ordinal` and the ledger are all reused; nothing new stores state.
- *The other way (S3).* No index rule over restless patches is optimal; the ladder is graded E like the
  policy it extends, and the router is what may later grade it.

**Stated limits.** C-D5 is met only vacuously (no L2 look happens). C-D4's ratio is measured in work units,
not money; the L1/L2 ratio stays unmeasurable until L2 runs. The L1 finding feeds nothing until a separate
ruling lets the index read it.

**Four-step: step 3 of 4**

## 9. Step 4: pre-registration (committed alone, before the gate)

Gate `scripts/mc_r_cl1407_1_ladder.py`, committed ALONE after this section. It imports one estate name,
`attention_index.HYSTERESIS` (0.15, CL-1392's figure, used as it stands); the ladder rules are written in the
gate so the plants can remove one guard at a time.

**World** (one per draw; 43 patches, step 1's median; 120 ticks). Each patch's true index starts at
exp(N(ln 0.317, 0.92)) (derived from data: step 1's median index 0.317 and the 10th-90th spread 0.093 to
0.982, log sd = ln(0.982/0.093)/2.56). Each tick it jumps with probability 0.031 to a fresh draw from the same
law (derived from data: step 1's share of tick-to-tick changes above 0.15), else is multiplied by exp(N(0,
0.01)) (derived from data: step 1's 90th percentile absolute change 0.011). The observed index is the true
one (the allocator writes what it computes). Each patch at L1 on a tick is unscannable with probability 0.10
(chosen a priori: a short basket).

**Policies.** Step = the tick's mean observed index unless stated; h = HYSTERESIS.
- **O2c (the recommendation, the twin):** climb if index > step(1+h), descend if index < step_into(1-h),
  one level a tick, never above L1; an unscannable L1 patch writes a row saying so.
- **O5:** as O2c, but only the 8 highest-index patches may hold or climb; the rest descend one level a tick.
- **O1:** the design's letter with the SHIPPED rule: step_L = median index x 10^L, one step used for climb and
  descent (the shipped `level_move`), up to L3.
- **O1':** as O1 with descent judged against step_(L-1), up to L3.

**Metrics per world.** MULTI: moves of more than one level in a tick. L2: patch-ticks at L2 or above (no
probe exists). FLIPS: moves reversed within three ticks. LOAD: mean L1 scans a tick. SILENT: unscannable L1
patch-ticks with no row. A **good spell** is a run of at least 5 ticks with the true index above the tick's
mean x (1+h); MISS: good spells in which the patch never reaches L1; LAG: mean ticks from a spell's start to the
patch's first tick at L1 within it.

**Plants (R24), each the twin with one guard removed, must RED:**
- **P-JUMP** (the move goes straight to the highest level whose step the index clears, cap L3): MULTI > 0.
- **P-NOHOLD** (cap L3 instead of L1): L2 > 0.
- **P-NOBAND** (h = 0): mean FLIPS greater than the twin's.
- **P-ONESTEP** (a per-level step, mean x 3^L, with ONE step for climb and descent, cap L3): mean FLIPS more
  than ten times the twin's plus one.
- **P-SILENT** (an unscannable L1 patch writes no row): SILENT > 0.
**Healthy twin:** O2c on the same worlds.

**Criteria, fixed now:**
- **K1** the twin: MULTI 0, L2 0 and SILENT 0 in every world on every seed.
- **K2** every plant REDs on every seed.
- **K3** on every seed, the twin's mean FLIPS is at most O5's, and its mean MISS is at most O5's.
- **K4** on every seed, the twin's mean LAG is at most 2 ticks.
- **K5** reported, not judged: mean LOAD per policy; O1's FLIPS; O1''s share of worlds that ever reach L2.
Seeds 1407 and 20261211 fixed, and a fresh seed drawn from the OS and printed; 300 worlds per seed.
**Prediction, fixed now:** K1-K4 hold. O5 flips more than O2c, because the top-8 boundary moves on every
jump while O2c's mean barely moves; O2c's LOAD is about 40% of patches against O5's 8; O1 flips on most moves.
A K1-K4 failure is recorded as found, and the recommendation is revisited in a new step 3, not tuned here.

## 10. Step 4: results (against the pre-registration 5045af81)

Gate `scripts/mc_r_cl1407_1_ladder.py` (e4918e66, committed alone, unedited since; smoke-run on one world for
crashes before its commit, no criterion read), run 2026-12-11. Record `artifacts/mc_r_cl1407_1/run_2026-12-11.txt`
(stdout, with the full JSON). **GREEN**: K1-K4 held on seeds 1407, 20261211 and fresh 51689399, and the
prediction held.

| Seed | K1 | K2 | K3 | K4 | FLIPS O2c / O5 / O1 | MISS O2c / O5 (of ~48 good spells) | LAG O2c / O5 | LOAD O2c / O5 / O1' |
|---|---|---|---|---|---|---|---|---|
| 1407 | pass | pass | pass | pass | 3.40 / 25.20 / 2,150 | 0.00 / 12.52 | 0.00 / 2.43 | 13.8 / 8.0 / 21.5 |
| 20261211 | pass | pass | pass | pass | 3.61 / 24.77 / 2,146 | 0.00 / 12.90 | 0.00 / 2.56 | 13.9 / 8.0 / 21.4 |
| 51689399 | pass | pass | pass | pass | 3.55 / 25.33 / 2,146 | 0.00 / 13.57 | 0.00 / 2.45 | 14.1 / 8.0 / 21.4 |

All five plants were RED on every seed: P-JUMP (about 123 multi-level moves a world), P-NOHOLD (about 1,640
patch-ticks at L2 or above with no probe), P-NOBAND (about 28.5 flips against the twin's 3.5), P-ONESTEP (about
1,210 flips) and P-SILENT (about 167 unscannable L1 patch-ticks with no row). The twin (O2c) had MULTI 0, L2 0
and SILENT 0 in every world.

**K5, reported.** LOAD (L1 scans a tick, 43 patches): O2c about 14, O5 8, O1' about 21. O1 (the letter with the
shipped `level_move`) flips about 2,150 times a world, matching step 1's 1,887 on the real ticks. O1' reaches
L2 in 67-70% of simulated worlds, although on the 122 recorded ticks it never did: the simulated index law has a
heavier upper tail than the recorded one, so this figure overstates O1''s reach on our data, and O1' is not
recommended either way (its ratio has no basis).

**What K4 does and does not show.** The observed index is the true one in this world (the allocator writes
what it computes), and a good spell begins when the index clears the same step O2c climbs on, so O2c's LAG of
0 is close to true by construction. K4 rules out a slower ladder; it does not test detection under noise the
recorded data does not show. O5's 2.4-tick LAG and ~13 missed spells a world come from its top-8 gate: a
patch above the fabric mean but outside the top 8 never climbs.

**Simulation leg:** scripts/mc_r_cl1407_1_ladder.py (R24 literal: RED plants P-JUMP, P-NOHOLD, P-NOBAND,
P-ONESTEP and P-SILENT; GREEN twin O2c; every policy on the same seeded world per draw; fixed seeds 1407 and
20261211 and a fresh seed). It covers the scenarios the research raised: S1's spending of the costlier level
on candidates near the best (MISS, LAG), S2's two triggers (P-ONESTEP, P-NOBAND), S4's worse survivors from a
stage that cuts (O5's MISS against O2c's), and C-D5's no L2 without a probe (P-NOHOLD).

**Agreement:** the three legs agree that the ladder must judge descent against its own trigger, not the next
level's, and that a per-level ratio in index units is the wrong step. The store shows the shipped
`level_move` reversing 1,887 of 1,939 moves and the design's 10x never reaching L2. S1 sets its per-level
threshold from the cost ratio acting on uncertainty, not on the arm's value. S2 gives entry and exit separate
triggers. The gate's P-ONESTEP REDs at about 1,200 flips. They DISAGREE on two points. On ratio: the design
says ~10x and the store measures ~960x in compute; the recommendation sets that aside for L1 by holding there
and records a work-count ratio instead. On optimality: S3 says no index rule over restless patches is optimal,
so the ladder can be shown stable and complete on our data but not shown to be the best use of L1. That part
is the router's, later.

## 11. Reconciliation (code, vault, research)

- **Code (what runs):** L0 on every node every tick, then top 8 by index; `level_move` and `light_scan` built,
  never called; the freeze comment reads "level moves are the focus allocation".
- **Vault (what was ruled):** the design's `attention_ladder.rule` (one level a tick, only when the index
  justifies the cost step, cost ratios measured, ~10x a priori, P-R31) and `availability_probe` (before L2);
  the contract rows C-D3, C-D4, C-D5; CL-1392 holds the hysteresis band (Q14).
- **Research:** S1 (a costlier level spent near the best, a per-level threshold), S2 (two triggers), S3 (no
  index rule is optimal), S4 (a cutting stage can worsen survivors).
- **Where they disagreed, and why:** an UNBUILT intent (the ladder was built in parts and never wired), and an
  assumption the measurement has overturned: the ~10x placeholder against ~960x measured for L1/L0 compute.
  The freeze comment is a stale reading of the design, not a ruling.

Own measurement: derived from data, the live `data/prospecting/fabric_ledger.jsonl` and `data/cache/*_daily.csv`
(step 1, `research/data/R-CL1407-1/measure_ledger_2026-12-11.txt` and `measure_cost_2026-12-11.txt`).

**Four-step: step 4 of 4**

*Dated correction, 2026-12-11 (session A15), from `tools/verify_claims.py` (record
`research/R-CL1407-1-attention-ladder.verify.json`):* one claim read WRONG. Step 3's *"Its load is lower (8 scans
a tick against 18) but its flips are sevenfold (22 against 3)"* was checked against the gate record, where O5's
load is 8 against O2c's ~14 and its flips ~25 against ~3.5. The step-3 figures are step 1's REPLAY on the 122
recorded ticks (`research/data/R-CL1407-1/measure_ledger_2026-12-11.txt`: O5 load 8, 22 flips; O2c load 18,
3 flips), not the gate's; both sources give the same direction (O5 about half the load, seven to eight times
the flips). The step-3 text stands as written; this note names its source. The UNVERIFIABLE rows are design
statements of the recommendation (not yet built) or step-1 figures held in `research/data/R-CL1407-1/`, not
in the gate record the checker read. Re-fetch (`R-CL1407-1-attention-ladder.refetch.json`): all five sources
re-read through a summary only (S2 and S4 abstract-only, as section 7 says); none was contradicted. Neither
changes the recommendation or the gate.

*Dated note, 2026-12-11 (session A15), from `tools/ask_readiness.py` (Q1, V1):* S2 (Dixit) and S4 (Lagziel &
Lehrer) were read at abstract depth only and are now marked **NOT USED** in section 7's table. Nothing in the
recommendation rests on them: the two-trigger fix rests on the store (1,887 reversals of 1,939 moves) and on
the gate's P-ONESTEP; the record-not-cut choice rests on step 1's O5 replay and the gate's MISS. Their quotes
stay in the table as pointers. The step-3 O5 sentence the verifier read WRONG is struck in place and restated
with both sources' figures (the replay's and the gate's).
