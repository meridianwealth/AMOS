# R-FABRIC-CONTRACT-2026-12-10 — the Edge Prospecting Fabric's contract, derived from its design

**Four-step: step 1 of 4**

Session A6, 2026-12-10. A document task handed by amos-assistant from Hussain's
2026-12-10 words: *"let's use the design as a benchmark for the contract first, then
lets refine the contract, once done then we can start investigating the fabric
properly"*.

**Scope of this note.** This note is the first of those three acts only: the contract
DERIVED from the design. It does not say whether the fabric meets any clause; that
is the investigation, after Hussain has refined the contract. Where a clause names
a store, it names WHERE the observable would be read. Store keys were read on
2026-12-10 only to name the field, not to grade it. "Not among the store keys read"
is a statement about `data/prospecting/` on that date (the live tree,
`Adaptive_Apex_OneClick_Prod/data/prospecting/`). It is not an absence claim about
the estate: the creation-side, trial-registry and telemetry stores were not searched,
and searching them belongs to step 3.

**The benchmark.** `amos_edge_prospecting_v4.yaml` (repo root, 426 lines), with its
`amendment_2026_09_03_v5` block, which merges `amos_edge_prospecting_v5_overlay.yaml`
(42 lines). Both files were read in full. Quotes are from the v4 file unless they are
marked "overlay". The targeting table stamps `spec_version: amos_edge_prospecting_v4`
(`targeting_table.json`, generated_on 2026-12-10). The running loop is
`scripts/loop_fabric.py` and its runner is `scripts/run_prospecting.py`.

**S3 inventory, run before writing** (`tools/capability_inventory.py --check`):
fabric 84 modules, prospecting 69, targeting 25, contract 84. None of them is a fabric
contract. The test-shaped neighbours are `health/spec_requirements.py` (SELF-DECLARED
PLACEHOLDER, "Requirements DERIVED from the three loop specs — by node, station and…")
and `health/component_implementation.py`. The step-3 investigation should read both
before it builds any contract test: the first is the seam this contract would fill
(S5).

**Provenance key (R1).** Every pass condition carries one of these:
- **[D]** a figure or rule stated in the design, quoted or cited by node or ruling;
- **[DD]** derived from data, with the data named;
- **[AP]** chosen a priori here, with the reason;
- **[OPEN]** the design states the rule but gives no figure. The clause is a question
  for step 2 and is listed in section 3.

---

## 0. Purpose and objective, quoted from the design

**Purpose** (`meta.purpose`): *"Decide WHERE the next unit of attention goes — which
market, which segment inside it, which instrument — so the loops spend their bounded
budgets where the probability of extracting net profitable edge is highest. Attention
allocation is itself a first-class edge: measured, scored, and improved like
everything else."*

**Objective, P-R1** (`meta.objective_function`): *"Net extraction efficiency: matured,
shortfall-adjusted live P&L contribution per unit of total budget spent, attributed
back to the prospecting decisions that led to it."*

**Proxy ladder** (same node): *"Because P&L arrives late, a proxy ladder carries the
early signal — edge concentration found -> strategies passed -> live vindicated
contribution — with DYNAMIC weights that shift toward realized P&L as verdicts
mature. Weights re-ruled at phase boundaries only, shrunk toward priors (the
R-CL-17/18 pattern); within a phase the weights are frozen. Raw information volume
carries no weight at all."* The P-R1 ruling restates it: *"matured shortfall-adjusted
live contribution per unit budget, proxy ladder early, weights dynamic but
phase-frozen and shrunk"*.

**Cadence split** (`placement_ruling.cadence_by_lane`): *"measurement lane (daily
tick): index recompute, screen verdicts, level moves, shadow promotions, spend within
ceilings · research lane (boundaries): objective weights, envelope slices, burst
multiple"*.

**Its own decisions are scored** (`meta.first_class_edge`): *"every focus decision
carries its expected value at decision time and is vindicated or not against what the
passed-over patches did in shadow."*

**Status, as the design states it** (v4 header line 5): *"Status: PLAN."* The first
deliverable (`placement_ruling.build_slot`) is *"L0 sentinel + screening gate +
targeting table over current vendor scope; the return router's inputs are empty until
the tester produces telemetry"*. Question Q3 asks which of the two the contract is
held against.

---

## 1. Step 1 — the clause set derived from the design

Each clause gives what the fabric must DO or PRODUCE, the observable and where it
lives, the pass condition with its provenance, and its tier. The tier vocabulary is
the hand's: OUTPUT, DISCIPLINE, LEARNING, GOVERNANCE. Clauses on how the attention
index is built are tagged OUTPUT, because the index orders the table that creation
receives. Q19 asks whether they want a tier of their own.

### 1.1 OUTPUT — what the fabric delivers to creation

| ID | Source in design | The fabric must… | Observable (store · field) | Pass condition [provenance] |
|---|---|---|---|---|
| C-O1 | `placement_ruling.output_contract` | hand the data gate its instruments, and the data gate takes them from nowhere else ("the TARGETING TABLE is the data gate's SOLE instrument source") | `targeting_table.json` · `rows[].instrument`, `generated_on`; the data gate's record of where its input came from is not among the fabric store keys read (creation side, step 3) | every instrument the data gate receives is a row of the table current at that time, and no data-gate input has any other source [D] |
| C-O2 | `placement_ruling.output_canonical` | make every row provenance-carrying | `targeting_table.json` · `rows[]`: `patch_id`, `index_value`, `rank_basis`, `screen_ref`, `screen_status`, `bucket_id`, `bucket_weight`, `pinned`, `pin_reason`, `stamps`, `recorded_on` | 100% of rows carry non-blank provenance [D, "provenance-carrying"]; the required field LIST is not in the design, so the list above is [AP], taken from the fields the store writes today (Q1) |
| C-O3 | overlay `condition_stamps` (P-R38) | stamp every row with `vol_regime_label` (filtered, never revised backward), `liquidity_tier` (Amihud + volume, vetted venues only), `movement` (ATR/range as share of price), `spread_tier` and `timeframe_labels` | `rows[].stamps.*`, `stamps.stamped_on` | all 5 fields on 100% of rows, each with a value or a declared "unmeasured"; `stamped_on` is at most 1 day old [D, "refresh: daily"] |
| C-O4 | v5 `P-R34_timeframe_labels_SELF_RESOLVED` | label each (instrument, bar) SUITABLE when the median true-range share ≥ 1.0× the class round-trip cost, UNSUITABLE below it, UNMEASURED where OHLC or vetted volume is absent ("never guessed"); a label flips only after 5 consecutive days on the other side | `stamps.timeframe_labels.<bar>.label`, `.basis`; label history per day is not among the store keys read | the label agrees with the ≥ 1.0× rule on its own recorded basis; zero flips with fewer than 5 consecutive contrary days [D: 1.0× is `min_capture_toll_multiple`; 5 days is the design's figure] |
| C-O5 | `meta.placement`, P-R9 | emit a costed data-acquisition proposal where availability, not value, is the blocker ("instead of silently skipping") | `fabric_ledger.jsonl` · `event=ACQUISITION_PROPOSAL`, `cost_vector`, `patch_id` | every short-by-N or not-ready verdict on a high-value patch has a proposal with a cost [D]; "high value" has no threshold [OPEN, Q9] |
| C-O6 | P-R8 | allocate attention at every level of the hierarchy (class, market, segment, instrument), so a concentration inside a market is a patch of its own | `rows[].patch_id` (form `class/market/segment`), `FOCUS_DECISION.patch_id` | patches exist at every resolution the universe graph carries [D]; no coverage figure is given [OPEN, Q5] |
| C-O7 | `focus_allocator.index_policy` | rank patches by an attention index (expected objective gain per unit cost of the NEXT level) whose inputs are edge concentration, regime weight, crowding penalty, anomaly rate, extractability priors from the cost registry, screening yield and bounded semantic/demand priors | `fabric_ledger.jsonl` · `event=INDEX_VALUE`, `expected_value`, `ev_basis`; `rows[].index_value` | each index value records its inputs; the table order follows the index [D]; the input list is the design's |
| C-O8 | `extractability_term`, P-R22 | score only the long-extractable share of any effect; short-leg-dominated anomalies score near zero | index basis (`ev_basis`) | the long-leg factor is present in every index value [D]; P-R22 is a Sharia-anchored constraint that "cannot be relaxed by any loop, ruling or optimisation" [D]. "Near zero" has no figure [OPEN, Q10] |
| C-O9 | `extractability_term`, P-R23 | multiply the index by the fraction of edge life left after the measured pipeline latency for the family | `gate_feedback.json` · `pipeline_latency`, `latency_basis` | the life-remaining factor is present and its latency is measured from the latency ledger, not assumed [D] |
| C-O10 | `extractability_term`, P-R26 | multiply by 1 minus downside correlation to the live/passed book (the slot score's D) | index basis | the factor is present and uses the same object as the slot score's D [D] |
| C-O11 | `extractability_term`, P-R27 | multiply by a capacity ceiling from volume and impact against the envelope | index basis | the factor is present [D] |
| C-O12 | `depletion_curve`, P-R24 | give each patch a curve of diminishing returns per trial already spent in its cluster | `index_boundary_fits.jsonl` (the depletion scale is recorded there) | the curve enters the index [D]; its form is not fixed by the design [OPEN] |
| C-O13 | `crowding_term`, P-R13 | carry a crowding penalty (comomentum-style abnormal correlation, short interest, flow proxies) and tilt the prior toward low-crowding patches | `crowding_gate.json`; index basis | the penalty is present in the index [D]; its weight comes from the router (see C-L5) |
| C-O14 | `focus_allocator.index_policy` | give active attention to the top-k patches by index within the budget vector; every other patch stays passive with sentinel coverage | `table_k.json` · `k`; `FOCUS_DECISION` | active patches number at most k and all others keep L0 coverage [D]; the design gives no k [OPEN, Q5] |

### 1.2 DISCIPLINE — cadence, anti-churn, hysteresis, shadow, leaving

| ID | Source in design | The fabric must… | Observable | Pass condition [provenance] |
|---|---|---|---|---|
| C-D1 | `cadence_by_lane` | run the measurement lane once per daily tick: index recompute, screen verdicts, level moves, shadow promotions, spend within ceilings | `loop_progress.jsonl` · `cycle_on`, `full_tick`; `targeting_table.json` · `generated_on` | one full tick per calendar day [D, "daily tick"]; how many missed days are tolerated is [OPEN, Q5] |
| C-D2 | `cadence_by_lane`, P-R1 | change objective weights, envelope slices and the burst multiple only at research-lane boundaries; hold the weights frozen within a phase and shrink them toward priors | no store of P-R1 weights is among the store keys read | zero weight changes inside a phase [D]; the phase length is [OPEN, Q5] |
| C-D3 | `attention_ladder.rule`, P-R24 | move a patch at most one level per tick, only when its index justifies the cost step, with hysteresis | `fabric_ledger.jsonl` · `LOOK.stage` per `patch_id` per day | no patch moves more than 1 level per tick [D]; the hysteresis band has no figure [OPEN] |
| C-D4 | `attention_ladder.rule`, P-R31 | measure the cost ratio between ladder levels per instrument class from the ledger; ~10× stands until it is measured | `LOOK.cost_vector` by `stage` and class | a measured ratio per class is reported [D]; ~10× is the design's own a-priori placeholder [D, which says "chosen a priori, marked provisional"] |
| C-D5 | `attention_ladder.availability_probe` | before any patch climbs to L2, call the data gate's machinery in read-only estimate mode and write the answer into the index as its extractability term, with "no fourth copy" | `gate_feedback.json` · `ready_rate_by_patch`; `INDEX_VALUE.ev_basis` | 100% of first L2 looks are preceded by a probe on that patch, and the probe is the data gate's own module [D] |
| C-D6 | `leaving_rule`, P-R3 | leave a patch when its marginal edge-discovery rate per unit budget falls to the fabric-wide average, whatever the sunk cost | `FOCUS_DECISION` · `reason`, `expected_value` | every exit cites the rate against the average; no patch stays below the average past the next tick [D]; the window and units of the "average" are [OPEN, Q6] |
| C-D7 | `shadow_challenge`, P-R5 | spend a fixed envelope slice of sentinel/light-scan budget outside the focus, on fresh-seed rotation; promote a shadow patch that beats the weakest focused patch by the pre-registered margin; at most one promotion per tick, with the displaced patch named | `exploration_slice.json` · `slice_fraction`; `SHADOW_CHALLENGE`, `SHADOW_PROMOTION` · `displaced_patch_id`; `shadow_preregistration.md` | ≤ 1 `SHADOW_PROMOTION` per tick and 100% name `displaced_patch_id` [D]; the slice and the margin are not in the design (an envelope input and a pre-registration) [OPEN, Q7] |
| C-D8 | `edge_search_frontier`, starvation guard | keep every patch or anomaly seen but not followed on the frontier with its last index, last-look date and EV note ("nothing promising is ever silently dropped"); refresh any entry unvisited for a full phase once at sentinel level | `frontier.json` · `entries[].last_index`, `last_look_on`, `ev_note` | no entry with `last_look_on` older than one phase [D]; the phase length is [OPEN, Q5] |
| C-D9 | `evidence_density_floor` | let the active bucket grid expand only while trailing looks per active patch ≥ the floor; the governor refuses expansions below the floor, queues them on the frontier, and fails closed | `LOOK` counts per active patch; frontier entries | expansion only at ≥ 30 looks per active patch per evaluation window [D: "provisional 30… grade E, from the bucket Monte Carlo's scale… seed 99"]; the window is [OPEN, Q5] |
| C-D10 | overlay `family_coverage_matrix`, P-R37 | spawn at least once per untried family per phase, inside the UU/KU share of the tier budget and inside the density floor; rank by presence odds where measured and documented-effect priors where not | (family × bucket) tried/passed/never-tried matrix from the trial registry; `bucket_odds_v1.json`; the matrix itself is not among the store keys read | ≥ 1 spawn per untried family per phase [D]; "a floor that shrinks as coverage fills" has no schedule [OPEN] |
| C-D11 | `grid_with_tier_budget` | report allocation as the grid (tier KK/KU/UU × where) each phase; the tier split stays 50/35/15 under R-CL-14 | not among the store keys read | one grid report per phase [D]; the split is R-CL-14's figure [D, cited] |
| C-D12 | `sentinel_premises`, P-R30 | send every anomaly flag through the data-quality probe before it enters any index | not among the store keys read (no event kind for a DQ probe among the ledger's 8 kinds counted 2026-12-10) | 0 anomaly flags in any index without a prior probe [D] |
| C-D13 | `cold_start`, P-R28 | seed the first phase from the known-knowns inventory plus broad L0/L1 coverage | first-phase rows of `fabric_ledger.jsonl` | one-time; it is met or not at the first phase [D]. Whether a closed one-time clause stays in the contract is Q18 |
| C-D14 | `forgetting_rate`, P-R14 | run the change detector on patch yield as AMBER only | alert record; not among the fabric store keys | the detector never gates or halts [D] |

### 1.3 LEARNING — router, vindication, forgetting, shrinkage, buckets

| ID | Source in design | The fabric must… | Observable | Pass condition [provenance] |
|---|---|---|---|---|
| C-L1 | `return_router.what` | credit a live strategy's matured contribution to the patch, level decisions and screens that surfaced it, and debit a barren deep dive; maturation = max(triple-penance horizon, family MinTRL forward count); credits shrunk, phase-boundary, anti-chasing | `router_credits.jsonl` · `credits`, `maturity`, `boundary_on` | **DEFERRED for its inputs** (section 2, X1); once there are inputs: every matured strategy is routed at a boundary, maturity on the design's max(…) [D] |
| C-L2 | `return_router.decayed_member_flag` (R-CL-26) | carry the testing loop's decayed-member flag: family × bucket odds fall for that member; spawning, pooling and fits stop citing it until fresh evidence clears it; its membership weight is 0 (`standing_clauses`) | `decay_flags.json` · `flags`; `bucket_odds_v1.json` · `decay_zeroed` | a flagged member has weight 0 and no citation [D] |
| C-L3 | `forgetting_rate`, P-R14 | DERIVE the recency weight from the rotation frequency measured in the fabric ledger: γ = 1 − √(breakpoints/T)/4; τ = 2√(T ln T / breakpoints); re-ruled at boundaries | γ and τ are not among the store keys read | the recorded γ and τ equal the formulas on the recorded breakpoint count and T [D] |
| C-L4 | `crowding_term`, P-R13 | learn the crowding weight in the router, never hand-set it | `crowding_gate.json` | the weight has a router provenance, not a constant [D] |
| C-L5 | `shrinkage_and_exploration`, P-R15 | shrink patch estimates by hierarchical empirical Bayes across patches; keep an explicit, bounded exploration bonus; compute the effective patch count by reusing the creation loop's clustering ("no fourth copy") | `index_boundary_fits.jsonl` · `basis`, `beta` | shrinkage present; the bonus is bounded; clustering is imported, not copied [D]; the bound is [OPEN, Q10] |
| C-L6 | P-R16 | split contribution and attribution by membership weight for an instrument in several patches | `rows[].bucket_weight`; router credits | the weights sum to 1 per instrument and credits split the same way [AP: "prevents double credit and double count" implies the sum] |
| C-L7 | P-R17 | implement the index as discounted Thompson sampling / SW-UCB with cost normalisation and MVT leaving, graded E until measured | `rank_basis` text; `INDEX_VALUE.ev_basis` | the implementation is one of the two named and carries grade E until the router measures it [D] |
| C-L8 | `family_conditional_presence_screen` | per (family F, instrument i): a pre-registered predictability statistic on in-sample data only, a pre-registered threshold, BINARY presence per attempt; recorded as n_hits of n_attempts with dates, data snapshot hash and one KC4 trial id per attempt; posterior Beta(a,b) per family × bucket, grade E | `presence_records.json`; `presence_preregistration.md`; `bucket_odds_v1.json` · `odds` | 100% of attempts carry date, hash and trial id; zero held-out data touched [D] |
| C-L9 | `seeding_order` | seed presence in order: tier 1 re-cuts the 136 measured strategies at zero new trials; tier 2 the published-effect map; tier 3 fresh screens only for buckets tiers 1–2 leave empty | `presence_records.json` | no tier-3 screen in a bucket that tiers 1–2 filled [D] |
| C-L10 | `edge_family_buckets`, P-R33 | admit to a bucket by normalised Hamming over decisive shared families (P ≥ 0.8 or ≤ 0.2, undecided excluded and never rounded); threshold 0; minimum overlap 2, else UNCOMPARABLE; weight k/(k+2); recomputed at boundaries | `bucket_cut_v1.json`; `rows[].bucket_id`, `bucket_weight` | every membership satisfies 0.8/0.2, 0, ≥ 2 and k/(k+2) [D, ratified 2026-09-02]; recompute only at boundaries [D] |
| C-L11 | overlay `bucket_learning_loop`, P-R39 | compute bucket vindication as simplicity-gate passes (R-CL-28) over multi attempts per bucket, matured per M-R1 and EB-shrunk, reading outcomes only after the producing batch closed; re-rule P-R33 parameters at boundaries only | not among the store keys read | the metric is computed per bucket per boundary; zero reads of current held-out results [D] |
| C-L12 | overlay `passing_learning_loop`, P-R40 | compute targeting-table vindication (passes + matured shortfall-adjusted live contribution per row handed down) against the shadow-slice counterfactual, per stamp class and per level; move index and stamp weights one step per phase, shrunk toward initial; drop a row class one level after two phases below the shadow slice | `stamp_weights.json` · `weights`, `stepped_on`, `report.stepped`/`deferred` | ≤ 1 step per phase; the demotion fires after 2 phases below shadow [D]; the step size is [OPEN] |
| C-L13 | `universe_layer.data_gate_feedback` | take every data-gate verdict on a handed-over candidate back into the index: ready confirms extractability; short-by-N penalises the index AND emits the P-R9 proposal | `gate_feedback.json` · `ready_rate_by_patch`; `ACQUISITION_PROPOSAL` | 100% of verdicts are reflected in the patch's ready rate [D] |
| C-L14 | P-R21 | let LLM/semantic and market-demand signals in only as bounded priors, have the router track their calibration, and confine token spend to top-index patches | not among the store keys read | the prior bound and "top-index" set are [OPEN, Q10] |
| C-L15 | `sentinel_premises`, P-R25 | use the pre-registered limits-to-arbitrage feature set at L0/L1 (IVOL, illiquidity, institutional ownership, analyst coverage, price), net of costs, grade E | `rank_basis`; `universe_u-*.json` | all five features are pre-registered and present where data exists, and a missing one is declared [D] |

### 1.4 GOVERNANCE — compliance, budget, manual lane, documentation, authority

| ID | Source in design | The fabric must… | Observable | Pass condition [provenance] |
|---|---|---|---|---|
| C-G1 | `screening_gate.order_of_lookup`, P-R6 | look up the FAIL bucket first (permanent, or ratio not rectified → do not proceed), then PASS inside its validity window, then screen NOW (activity, then ratio, AAOIFI basis) and write the verdict to the correct shelf | `screen_buckets.json` · `verdicts[].bucket`, `basis`, `screened_on`, `valid_until` | zero attention spent on an instrument in a FAIL bucket [D] |
| C-G2 | `screening_gate.principle`, `compliance_baskets.pending_screen` | exclude nothing for being unscreened: screen at first touch and remember the verdict | `screen_buckets.json`; `rows[].screen_status` | every touched instrument has a verdict with date and basis [D]; whether a `pending_screen` row may be handed to creation is [OPEN, Q8] |
| C-G3 | `compliance_baskets`, `bucket_maintenance`, `anti_refetch_rule` | never re-fetch or re-screen `rejected_permanent`; re-screen `rejected_ratio` quarterly and on corporate events; give PASS a validity window and re-screen it on corporate events; never re-fetch a rejected instrument inside its cache window | `verdicts[].valid_until`, `screened_on` | no ratio verdict older than one quarter; no permanent verdict re-screened [D, "quarterly"]; the corporate-event source is not named in the design [OPEN, Q16] |
| C-G4 | `screening_gate.loop_property` | treat a FAIL as a routing event: attention goes to the next-best candidate in the same patch, and screening yield feeds the index | `loop_progress.jsonl` continues; `INDEX_VALUE.ev_basis` carries screening yield | a FAIL never ends a tick [D] |
| C-G5 | `background_pre_screener`, P-R36 | run a standing pre-screener as the lowest-priority budget consumer, spending only budget banked below the reserve price, in patch-index order (catalogue order inside a patch); global equities enter it only once the fundamentals feed (B1) supplies ratios, and until then stay screen-on-touch fail-closed | none of the 8 ledger event kinds counted 2026-12-10 marks pre-screener spend | zero pre-screener spend above the reserve; equities absent from its queue until B1 [D] |
| C-G6 | P-R32 | re-bucket a PASS that turns to FAIL on a corporate event; liquidating or purifying a live position stays the testing loop's obligation | `screen_buckets.json` history | re-bucketed on the next tick after the event [D for the duty]; the latency is [OPEN] |
| C-G7 | `resource_governor.outer_envelope`, P-R4 | never raise the outer envelope; any breach halts new looks (fail-closed) and reports | `envelope_phase1.json` · `budgets`; Σ `cost_vector` per type per phase | Σ spend ≤ the envelope on all 7 budget types; zero looks after a breach [D] |
| C-G8 | `inner_ceilings`, P-R18 | re-allocate inner ceilings continuously, average-cost constrained, with smoothed, rate-limited dual-price steps | `BUDGET_REALLOCATION` events | rate-limited [D]; the step size is research-lane with no figure [OPEN] |
| C-G9 | `reserve_price`, P-R11 | make a look only when expected gain per unit cost exceeds the current dual price for that budget type | `LOOK.expected_value`, `cost_vector`; the dual price at decision time is not among the ledger fields read | 100% of looks above the dual price [D]; "never a fixed number" [D] |
| C-G10 | `cost_accounting` | write the cost vector of every look at every level next to its findings | `LOOK.cost_vector`, `findings` | 100% of looks [D] |
| C-G11 | P-R7 | charge zero trials at L0/L1; enter every L2+ episode in the trial registry as edge_screen episodes are | `LOOK.stage`; trial registry (creation side) | every L2+ look has a registry trial; zero for L0/L1 [D] |
| C-G12 | `manual_lane`, P-R29 | let Hussain PIN or PARK a patch at any time, logged with a one-line reason and shown on the table | `rows[].pinned`, `pin_reason`; no PARK field among the row keys read | every pin and park has a non-empty reason and shows on the table [D] |
| C-G13 | P-R10 | write every look, index value, focus decision, shadow challenge, promotion and budget re-allocation to the fabric ledger at decision time | `fabric_ledger.jsonl` · `event` ∈ {LOOK, INDEX_VALUE, FOCUS_DECISION, SHADOW_CHALLENGE, SHADOW_PROMOTION, BUDGET_REALLOCATION}; `recorded_on` against `occurred_at` | 100% of decisions recorded on the day they are made [D, "at decision time"] |
| C-G14 | `meta.first_class_edge`, `fabric_scoring` | record the decision-time expected value beside every focus decision and keep the shadow-scan record as the counterfactual | `FOCUS_DECISION.expected_value`, `ev_basis`; `SHADOW_CHALLENGE` | 100% of focus decisions carry an EV [D]; the SCORING of them is deferred (X2) |
| C-G15 | `placement_ruling.write_authority` | own exactly two fact types, the targeting table and its own ledger, and never write the scorecard | `governance/store_write_census.py` reading of the fabric's writers | zero writes to the scorecard [D]; the "exactly two" part contradicts other nodes (Q2) |
| C-G16 | `performance_ranking_prohibition`, P-R35 | rank no instrument or patch by realised or simulated performance in any screening, bucketing or targeting decision; use structural and presence features only | `rows[].rank_basis`; `INDEX_VALUE.ev_basis`; `presence_records.json` | zero performance quantities in any ranking input, and "a P&L number appearing anywhere in a presence record is a defect" [D]; where this line sits against P-R40 and P-R1 is Q4 |
| C-G17 | `presence_screen.data_boundary` | never touch a held-out window, current or future; in-sample only; respect the embargo | `presence_records.json` dates and snapshot hashes against the held-out calendar | zero held-out reads [D] |
| C-G18 | `survivorship_guard`, P-R19 | version universe snapshots, keep delisted and dead instruments in sentinel history, and route coverage gaps to P-R9 | `universe_u-YYYY-MM-DD.json` (daily files present 2026-09-01 → 2026-11-10 in the listing read) | an instrument once in a snapshot is never dropped from sentinel history [D] |
| C-G19 | `taxonomy`, P-R20 | keep a dual, versioned taxonomy (semantic labels and return-based clusters) and record a semantic-label drift as a version change | not among the store keys read | each drift is a recorded version [D] |
| C-G20 | `universe_layer.catalogue_metadata`, `scope` | price availability into the index from vendor catalogue metadata (fields, depth, bar sizes, fetch cost, licence) without fetching data; keep the scope to everything the vendor grants, globally, with the near-term working set per the envelope ("initially ~10 FX pairs and ~10 commodities; equities and crypto unrestricted globally") | `instrument_universe_synced.yaml`, `instrument_universe_discovered.yaml`; `universe_u-*.json` | catalogue fields are present per instrument [D]; whether ~10/~10 is a cap or a floor is [OPEN, Q20] |
| C-G21 | P-R12 | log design Monte Carlos with seeds and parameters, use them as directions only until Phase-1 numbers exist, at zero KC4 | the design's own comment: *"harmony3.py not on this machine; figures carried from the ratified overlay"* | each cited simulation is reproducible from a logged seed and parameter set [D]; the harmony record cannot be reproduced on this machine (Q17) |
| C-G22 | `condition_stamps.use` (P-R38) | use stamps as priors and routing hints only, NEVER as gates, and give the judge no access ("a stamp used as a filter anywhere is a defect") | code reading: the judge's import closure and every reader of `stamps` (`governance/import_closure.py`) | zero gate or filter reads; zero judge reads [D] |

### 1.5 The count

| Tier | Clauses | Of which deferred (section 2) |
|---|---|---|
| OUTPUT | 14 (C-O1…C-O14) | 0 |
| DISCIPLINE | 14 (C-D1…C-D14) | 0 |
| LEARNING | 15 (C-L1…C-L15) | 1 in part (C-L1's inputs); C-L7 and C-L15 carry grade E by design |
| GOVERNANCE | 22 (C-G1…C-G22) | 1 in part (C-G14's scoring) |
| **Total** | **65** | plus 5 deferred clauses X1–X5 below |

**P-R coverage check.** P-R1 → §0 and C-D2. P-R2 → X3. P-R3 → C-D6. P-R4 → C-G7. P-R5 → C-D7.
P-R6 → C-G1 to C-G3. P-R7 → C-G11. P-R8 → C-O6. P-R9 → C-O5. P-R10 → C-G13. P-R11 → C-G9.
P-R12 → C-G21. P-R13 → C-O13 and C-L4. P-R14 → C-L3 and C-D14. P-R15 → C-L5. P-R16 → C-L6.
P-R17 → C-L7. P-R18 → C-G8. P-R19 → C-G18. P-R20 → C-G19. P-R21 → C-L14. P-R22 → C-O8.
P-R23 → C-O9. P-R24 → C-O12 and C-D3. P-R25 → C-L15. P-R26 → C-O10. P-R27 → C-O11.
P-R28 → C-D13. P-R29 → C-G12. P-R30 → C-D12. P-R31 → C-D4. P-R32 → C-G6. P-R33 → C-L10.
P-R34 → C-O4. P-R35 → C-G16. P-R36 → C-G5. P-R37 → C-D10. P-R38 → C-O3 and C-G22.
P-R39 → C-L11. P-R40 → C-L12. **P-R41 is WITHDRAWN** (overlay `credit_timing_note`) and has no
clause. Its absence is itself checkable: no credit-timing switch may exist.

**Canonical-node coverage check** (`placement_ruling.modules_canonical` + `output_canonical` + the v5 canonicals):
- universe graph with compliance baskets → C-G1 to C-G6, C-G18 to C-G20;
- attention ladder → C-D3 to C-D5, C-G11;
- restless-bandit index → C-O7 to C-O14, C-L5 and C-L7, X3;
- budget governor → C-G7 to C-G10, C-D9;
- frontier ledger → C-D8;
- decision ledger → C-G13 and C-G14;
- attribution router → C-L1 and C-L2, X1;
- targeting table → C-O1 to C-O4;
- bucket construction screens → C-L8 to C-L10, C-G16 and C-G17, C-D9;
- the v5 canonicals: family_coverage → C-D10; condition_stamps → C-O3 and C-G22; bucket_vindication → C-L11; passing_vindication → C-L12.

### 1.6 What tells whether the fabric is DOING ITS JOB (as distinct from following its rules)

| Output | Its observable | Does the design fix the target? |
|---|---|---|
| **K1 Net extraction efficiency (P-R1)**, the objective itself | matured shortfall-adjusted live contribution ÷ Σ budget spent, attributed to fabric decisions | **Open.** The design defines the quantity and fixes no level, no comparator and no horizon. Until verdicts mature it is unmeasurable by design (X1) |
| **K2 Proxy ladder rung 1: edge concentration found** per unit budget | L2/L3 `LOOK.findings` per unit `cost_vector` | **Open.** It names the rung, with no target and no prior weight |
| **K3 Proxy ladder rung 2: handed-down rows that PASS in creation and testing**, against the shadow slice (P-R40) | per row class and level: passes per row handed down, vindicated against `SHADOW_*` | **Partly fixed.** The comparator is fixed: beat the shadow slice. A class below it for 2 phases drops one level (fixed). The margin above shadow that counts as "doing its job" is not fixed |
| **K4 Screening coverage of the eligible universe** | screened ÷ eligible instruments (`screen_buckets.json` against the universe snapshot), split by asset class and by the B1 gate | **Open.** P-R36 says "both buckets grow continuously". There is no coverage target and no date |
| **K5 Targeting-table freshness** | age of `generated_on` and `stamps.stamped_on` | **Fixed:** daily (`refresh: daily`; measurement lane "daily tick") |
| **K6 Targeting-table churn** | rows entering and leaving per tick; shadow promotions per tick | **Partly fixed.** The cap is ≤ 1 shadow promotion per tick, and a level move is ≤ 1 per tick. Total row churn has no band, and too LITTLE churn (a frozen table) has no floor |
| **K7 Family coverage** (P-R37) | (family × bucket) never-tried share | **Partly fixed:** ≥ 1 spawn per untried family per phase. The design's own simulation figure, "coverage quota 91% vs 39% family coverage", is a simulation result and not a target |
| **K8 Allocation efficiency** (`fabric_scoring`) | decision-time EV against realised outcome | **Deferred by design** (X2) |
| **K9 Data-readiness yield** | ready ÷ handed-down per patch (`gate_feedback.json`) | **Open:** "the fabric learns which markets are data-rich" sets no target |

Of the nine, the design fixes a target only for freshness (K5) and fixes comparators
and caps for K3, K6 and K7. The objective (K1) and coverage (K4) are fully open. This
is the concrete form of Hussain's earlier concern that the fabric has no measurable
output standard.

---

## 2. Deferred clauses: what the design itself marks PLAN, deferred or grade E

These are NOT failures. Each is held as "deferred" until its named trigger arrives.

| ID | What | The design's words | Trigger that ends the deferral |
|---|---|---|---|
| X1 | Return router's INPUTS | `build_slot`: *"the return router's inputs are empty until the tester produces telemetry"*; header: tester-calibration input *"removed for now (2026-09-01) — re-attachable when that loop is built"* | the testing loop produces matured telemetry |
| X2 | `fabric_scoring` | *"the scoring channel itself is deferred with the tester-calibration loop"*; the EV recording (C-G14) is NOT deferred | the tester-calibration loop is built |
| X3 | Whittle index (P-R2) | P-R17: *"a Whittle index requires indexability and a dynamics model… claiming it unmeasured would be a grade inflation"*; `index_policy`: *"graded E until the return router measures it"* | the router measures the index (after X1) |
| X4 | Grade-E priors and parameters: the sentinel feature set (P-R25), the 0.8/0.2 cut (P-R33), the density floor of 30, the presence Beta priors, the semantic priors (P-R21) | each is marked "grade E" and "re-rulable at a boundary" | the first boundary with router or vindication evidence |
| X5 | P-R34's signature-plot noise-floor term | *"DEFERRED as a declared gap until intraday history suffices to estimate it"* | enough intraday history |
| — | "neutral priors" (named in the hand) | **Not found.** The word "neutral" does not occur in either design file. The priors the design does name: "shrunk toward priors" (P-R1), "documented-effect priors" (P-R37), "bounded semantic/market-demand priors" (P-R21), "extractability priors" (index). See Q11 | — |

---

## 3. FOR HUSSAIN — where the design is silent, ambiguous or contradicts itself

These are the questions for step 2. None is answered here.

**Contradictions**

- **Q2 — write authority against the canonical modules.** `write_authority`: *"the
  fabric owns exactly two fact types — the targeting table and its own ledger"*. But
  the same `placement_ruling` names a "Prospecting frontier ledger", screen buckets
  that are "cached… forever after", and acquisition proposals as outputs (`meta.placement`).
  Are the frontier, the screen buckets, the bucket odds and the stamp weights part of
  "its own ledger", or are they a breach of "exactly two"?
- **Q4 — the line between P-R35 and P-R40.** P-R35 forbids ranking "by realised or
  simulated performance metrics". P-R40 moves index weights by *"passes + matured
  shortfall-adjusted live contribution per row"*, and P-R1's objective is P&L. Is a
  pass rate a "performance quantity" under P-R35? Is learning a weight from realised
  contribution a "ranking" by it? Where exactly does the prohibition stop?
- **Q12 — P-R34's status.** The overlay header says *"P-R34 PENDING Hussain"*. The v4
  amendment says *"IN FORCE, self-resolved 2026-09-03… flagged for Hussain's review at
  the next boundary"*. A grep of `MILESTONE_LEDGER.md` for "P-R34" finds the flag
  (around line 26040) and no later review of it. Is P-R34 held as in force for the
  contract?

**Scope**

- **Q3 — PLAN or first deliverable?** The design says *"Status: PLAN"*, and its first
  deliverable is only *"L0 sentinel + screening gate + targeting table"*. Is the fabric
  held to all 65 clauses, or only to the first-deliverable clauses now, with the rest
  as the build's road map?
- **Q17 — what may stand on a simulation not on this machine.** The v5 figures rest on
  harmony3.py, which the design says is *"not on this machine"*. Can a contract clause
  stand on them, or do they stay context only?
- **Q18 — one-time clauses.** Does a clause that is met or failed only once (C-D13 cold
  start) stay in a standing contract?
- **Q19 — tiers.** Should the index-composition clauses (C-O7 to C-O14) be OUTPUT, as
  drafted here, or a fifth tier (INDEX)?
- **Q1 — the provenance field list.** The design says "provenance-carrying" and lists
  no fields. Which fields must a row carry?
- **Q8 — pending rows.** May a `pending_screen` instrument be handed to creation, or is
  handing it down the "touch" that must screen it first?
- **Q20 — the working set.** Is "~10 FX pairs and ~10 commodities" a cap, a floor or a
  starting point?

**Silent figures** (the design states the rule and gives no number)

- **Q5 — the clocks.** The design gives no phase length, no L0 "slow cadence", no
  evaluation window for the density floor, no number of missed daily ticks tolerated,
  no k for top-k, and no coverage of hierarchy levels.
- **Q6 — the leaving rule's average.** "Fabric-wide average" has no window, units or
  weighting.
- **Q7 — the shadow slice.** The design fixes neither the slice size nor the promotion
  margin; they are an envelope input and a pre-registration. Is the existing
  `shadow_preregistration.md` the governing figure?
- **Q9 — "high value".** P-R9's "where value is high" has no threshold.
- **Q10 — the unbounded bounds.** The exploration bonus is "bounded" (P-R15), semantic
  priors are "bounded" (P-R21), short-leg effects score "near zero" (P-R22), and token
  spend is confined to "top-index patches". None of these has a bound.
- **Q13 — the router's maturation.** The router's maturation is *"max(triple-penance
  horizon, family MinTRL forward count)"*. Is that the contract's figure, and what does
  the contract hold while neither horizon is stored?
- **Q14 — step sizes.** The dual-price step (P-R18), the P-R40 weight step and the
  hysteresis band on level moves (P-R24) are all "research-lane" with no figure.
- **Q15 — output targets.** Of the outputs in section 1.6, only freshness has a target.
  What targets does Hussain set for K1 (the objective), K4 (coverage), K6 (total churn
  band and a no-churn floor) and K9?
- **Q16 — corporate events.** What is the source of the "corporate events" that trigger
  re-screens (C-G3) and re-bucketing (P-R32), and what latency is allowed?
- **Q11 — "neutral priors".** The phrase does not occur in either design file. Which
  priors are meant?

---

**Stops here.** Steps 2 to 4 of the refinement are not started: Hussain refines this
clause set (step 2), and then the investigation runs (step 3). No code, store or
fault-log row was written for this note.

---

## 4. Step 2 — the contract refined by Hussain's twenty answers (2026-12-10)

**Four-step: step 2 of 4**

*Numbered 4 rather than 2 because sections 2 and 3 of this note already exist as
committed (862bca28). Step 1 above stands as committed; nothing in it is edited. Where
an answer changes a step-1 clause, the change is stated here and the step-1 row is read
together with it.*

Hussain answered all twenty questions on 2026-12-10, one by one, relayed by
amos-assistant. His words are quoted verbatim, misspellings included, from the relay
file amos-assistant handed to this session. Where he confirmed a reading
amos-assistant put to him, the reading is given as **agreed reading** and his
confirmation is quoted.

### 4.1 Each question, his words, and what it changes

| Q | His words, verbatim | Agreed reading (where one was confirmed) | What it changes in the clause set |
|---|---|---|---|
| Q1 | "yes to q1" | — (the recommendation was taken as put) | **C-O2** pass condition is now RULED: every targeting-table row carries (1) instrument and venue, (2) why it is listed and at what rank, (3) its Sharia screen and that screen's date, (4) the date the row was made, (5) which code wrote it, (6) which data it stood on, (7) a pointer to its `fabric_ledger.jsonl` decision record; every figure carries its basis. The [AP] field list of step 1 is replaced by these seven. |
| Q2 | "yes" | — | **C-G15** changes from "exactly two fact types" to a NAMED WRITE SET (4.2.2): every store the fabric writes counts as its own record, the contract names each one, and a write outside the list is a breach. `write_authority`'s "exactly two" stays in the design file as written; the ruling is recorded against it as a contract change. |
| Q3 | "agreed" | — | Every clause is marked **ACTIVE** or **PLAN** (4.2.1). The fabric is held to the whole design; PLAN clauses are the build's road map and are not graded in step 3. |
| Q4 | "they're two different things. Rule A is based on insample data looking. rule B talks about the results that get passed over to the fabric by learning loop." | Confirmed "yes": Rule A (P-R35) governs the fabric's own in-sample looking. It never computes, or ranks by, performance figures from in-sample data to choose targets. Rule B (P-R40, P-R1): result-based learning uses only what the learning loop hands back, after the judge has ruled. There is no contradiction. | **C-G16** is read with that line: zero performance quantities that the fabric computed itself in any ranking input; a pass or contribution figure handed back by the learning loop after the judge ruled may move weights (C-L12) and is not a breach. Step 3 checks that no performance figure in a fabric record is self-computed. |
| Q4, new clause | "if looking can also require a sentiment data pipeline for the fabric to look for edge in assets relevant to the current market as well. strictly modular" | Confirmed "yes": a sentiment pipeline under P-R21 (absent in code today). (1) Separate module with its own store and one interface; switching it off changes nothing else. (2) It steers attention only: it never gates, never screens and never reaches the judge. (3) Rule A applies: it carries no back-tested profit. (4) The learning loop tracks sentiment-led picks against the rest, and the weight shrinks at a boundary if they are no better. | New clause **C-L16** (4.2.3), marked **PLAN**. The vendor and its cost are Hussain's call at build time. |
| Q5 | "we can have this open as a fault in the fault log as these numbers are perhaps what make the scope shift towards other assets" | — | Logged as **CL-1392** (K00:design), cluster F318-FABRIC-CLOCKS-UNRATIFIED, parked on R-CL1392-1 (vault b36098ea, door lines aa507fe5). Phase length, L0 slow cadence, density-floor window, missed ticks tolerated, k and level coverage stay **OPEN** in C-O6, C-O14, C-D1, C-D2, C-D8 and C-D9, owned by CL-1392 (4.3). |
| Q6 | "ys forq6" | — | The leaving rule's average (C-D6): window, measure and weighting go to **CL-1392** / F318, OPEN (4.3). |
| Q7 | "yes for q7" | — | **C-D7** pass condition is now RULED from `data/prospecting/shadow_preregistration.md` with its 2026-11-17 ruled section (ledger note 13089836): the slice is 10% of L0/L1 looks per tick, comparator d at PROB 0.80, ≤ 1 promotion per tick. It changes only by re-ruling, counted under KC4. |
| Q8 | "yes it can get passed on to creation" (the recommendation, NOT to hand a `pending_screen` row down, was not taken) | Confirmed "yes": an unscreened (`pending_screen`) instrument MAY be handed to creation and researched at once. The screen must still run, and nothing on that instrument moves past creation (testing, paper, live) until it passes. On a fail the work is set aside with the reason recorded and goes no further. The screen guards what is traded, not what is researched. | **C-G2** pass condition: a `pending_screen` row may be handed down; every instrument that reaches testing, paper or live has a PASS dated before that move; every FAIL after hand-down has the work set aside with its reason. |
| Q9 | "yes" | — | **C-O5**: "high value" means the patch would rank inside the daily table cut (top-k, 120 on 2026-12-10) but for missing data. No new number. Each proposal is costed; the spend is Hussain's call. Below the cut the shortfall is recorded, not proposed. |
| Q10 | "yes for q10" | — | **C-O8**: an effect that rests on the short leg alone scores EXACTLY ZERO; a mixed effect credits only the long leg. This is a hard Sharia rule with no number. The exploration-bonus cap (C-L5, P-R15), the semantic-prior bound and the token-spend top-index count (C-L14, P-R21) go to **CL-1392** / F318, OPEN (4.3). |
| Q11 | "ys" | — | The "neutral priors" row of section 2 is **struck** by the dated note in 4.4. The phrase was amos-assistant's error in this session's step-1 brief, not the design's. Nothing else changes. |
| Q12 | "okay" (taken as keep it on) | — | **C-O4**: P-R34's timeframe-suitability labels are held IN FORCE, as a priority hint only; creation hunts all five timeframes anyway. |
| Q13 | "yes" | — | **C-L1**: maturation stays max(triple-penance horizon, family MinTRL forward count). While either leg is unrecorded the strategy gives NO credit and the row says why, never a zero (R4 clause c). Step 3 checks whether the testing loop records both legs; if it does not, that is a fault. |
| Q14 | "yes" | — | The P-R18 dual-price step (C-G8), the P-R40 weight step (C-L12) and the P-R24 hysteresis band (C-D3) go to **CL-1392** / F318, OPEN (4.3). |
| Q15 | "yes" | — | K1, K4, K6 and K9 get no target yet: step 3 measures each one's level from the fabric's own records since 2026-09-01, and Hussain sets each target with its current level in front of him (4.5). |
| Q16 | "retire the shria scren on corpoat event." (the recommendation to log a fault was not taken) | Confirmed "ys": the contract drops the corporate-event trigger for the Sharia re-screen (C-G3) and for pass-to-fail re-bucketing (P-R32). The quarterly re-screen is the only scheduled re-check. No fault is logged. The design file stays as written, with his ruling recorded against it as a contract change. | **C-G3**: corporate-event re-screen RETIRED; quarterly is the only re-check. **Stated limit, carried in the clause:** a stock that turns non-compliant mid-quarter can stay approved for up to about three months. **C-G6** (P-R32 event re-bucketing) is **RETIRED** by his ruling. The testing loop's duty to liquidate or purify a live position is not touched by this ruling. |
| Q17 | "rcommendation taken for q17" | — | **C-G21**: the harmony3.py figures are context only, never a pass mark. Their directions are kept. Any number in a clause comes from the fabric's own measured data, or from a simulation re-run on this machine with logged seeds and settings. |
| Q18 | "yes" | — | **C-D13** stays, as one-time: checked once against the 2026-09-01 record and the result kept, re-armed when the fabric starts from scratch or a whole new asset class or venue enters. |
| Q19 | "yes" | — | A fifth tier, **SCORING**, holds C-O7 to C-O14, so delivery (OUTPUT) and index composition (SCORING) are graded separately. The clause IDs are kept, so step-1 references stay valid. |
| Q20 | "yes" | — | **C-G20**: "~10 FX pairs and ~10 commodities" is a FLOOR on what the fabric WATCHES (screened and scored daily), not on what it hands to creation. It may watch more as budget allows; entry to the list stays on merit. Noted for step 3: universe u-2026-12-10 holds 1,187 nodes (crypto 556, equity 534, forex 76, commodity 21), and the 2026-12-10 targeting table of 120 rows is crypto 73, equity 47, with no FX and no commodity. |

### 4.2 The changes that follow

#### 4.2.1 ACTIVE or PLAN (Q3)

**The rule, chosen a priori here [AP], with its reason:** a clause is PLAN only where
the design itself defers it (section 2, X1 to X5, until its trigger arrives) or where
Hussain made it PLAN (C-L16). Every other clause is ACTIVE. That includes clauses whose
mechanism may not be built: an unbuilt mechanism under an ACTIVE clause grades
**unmet** in step 3, not PLAN. **Reason:** Q3 holds the fabric to the whole design. Using
PLAN for "not built yet" would let the absence of a mechanism remove its own grade,
which is the reading R4 clause (c) forbids.

| Status | Clauses |
|---|---|
| **PLAN** | C-L1's crediting (its inputs are X1; its maturation rule, Q13, is ACTIVE as a recording duty: no credit while a leg is unrecorded, with the reason on the row); C-L16 (sentiment); the scoring half of C-G14 (X2); the Whittle index named in C-L7 (X3) |
| **RETIRED** | C-G6 (P-R32 event re-bucketing), and the corporate-event half of C-G3 (Q16) |
| **ACTIVE, one-time** | C-D13 (Q18) |
| **ACTIVE** | every other clause: C-O1 to C-O14; C-D1 to C-D12, C-D14; C-L2 to C-L15 (C-L7 is graded on its named implementations, with grade E as the design requires); C-G1 to C-G5, C-G7 to C-G22 (C-G3 on its quarterly half, C-G14 on its EV recording) |

#### 4.2.2 The named write set (Q2) — C-G15 as refined

The fabric may write these stores and no others. The list is every non-snapshot file in
the live `data/prospecting/` on 2026-12-10 (listing read, live tree), sorted by role.
**Step 3 checks the list against the code's own writers** (the
`governance/store_write_census.py` reach of `scripts/loop_fabric.py`). A writer
outside the list, or a listed store the fabric does not write, is a step-3 finding, not
an edit to this list.

- **Its records (written by the fabric):** `targeting_table.json`, `fabric_ledger.jsonl`,
  `frontier.json`, `screen_buckets.json`, `bucket_odds_v1.json`, `bucket_cut_v1.json`,
  `presence_records.json`, `gate_feedback.json`, `index_boundary_fits.jsonl`,
  `router_credits.jsonl`, `stamp_weights.json`, `table_k.json`, `crowding_gate.json`,
  `decay_flags.json`, `exploration_slice.json`, `envelope_phase1.json`,
  `loop_progress.jsonl`, `fabric_run.log`, and the daily `universe_u-YYYY-MM-DD.json`
  snapshots (101 files on 2026-12-10).
- **Catalogue inputs it may refresh:** `instrument_universe_synced.yaml`,
  `instrument_universe_discovered.yaml`. Whether the fabric or catalogue discovery
  (`prospecting/catalogue_discovery.py`) is their writer is a step-3 question.
- **Ruled documents it READS and never writes:** `presence_preregistration.md`,
  `shadow_preregistration.md`, `cutover_preregistration.md`. Each changes only by
  ruling.
- **Never written by the fabric:** the scorecard (C-G15's original prohibition stands),
  and every store outside `data/prospecting/`.

`.lock` files are lock sidecars, not stores.

#### 4.2.3 The new clause C-L16 — sentiment pipeline (Q4), PLAN

| ID | Source | The fabric must… | Observable | Pass condition [provenance] |
|---|---|---|---|---|
| C-L16 | Hussain 2026-12-10 (Q4, confirmed "yes"), under P-R21 | when built: take sentiment as a strictly modular attention input, i.e. its own module and store behind one interface, so that switching it off changes nothing else; let it steer attention only (never gate, never screen, never reach the judge); let it carry no back-tested profit (Rule A); have the learning loop track sentiment-led picks against the rest and shrink its weight at a boundary when they are no better | its own store (not yet named); the judge's import closure (`governance/import_closure.py`); `FOCUS_DECISION.ev_basis` | **PLAN** (absent in code today). Once built: zero judge reads; zero gate or screen reads; switch-off leaves every other output byte-identical on a replay; the weight changes only at a boundary [D, Hussain's ruling] |

#### 4.2.4 The other refined clauses, in one place

- **C-O2** (Q1): the seven fields of 4.1, RULED.
- **C-O4** (Q12): P-R34 held in force, as a priority hint only.
- **C-O5** (Q9): "high value" = inside the daily cut but for missing data.
- **C-O8** (Q10): short-leg-only = exactly 0; mixed = long leg only.
- **C-D7** (Q7): `shadow_preregistration.md` (13089836) governs: 10% slice, d at 0.80, ≤ 1 promotion per tick.
- **C-D13** (Q18): one-time, re-armed on a fresh start, a new asset class or a new venue.
- **C-G2** (Q8): hand-down before the screen is allowed; nothing moves past creation without a PASS.
- **C-G3** (Q16): quarterly only; up to about three months' exposure, stated.
- **C-G6**: RETIRED (Q16).
- **C-G15** (Q2): the named write set of 4.2.2.
- **C-G16** (Q4): Rule A / Rule B line as agreed.
- **C-G20** (Q20): a WATCH floor of about 10 FX and about 10 commodities.
- **C-G21** (Q17): harmony3 figures are context only.
- **C-L1** (Q13): no credit while a maturation leg is unrecorded, with the reason on the row.

### 4.3 Figures owed — each OPEN, with its owner

| Figure | Clause | Owner |
|---|---|---|
| Phase length | C-D2, C-D8, C-D10 | CL-1392 / F318, R-CL1392-1 (Q5) |
| L0 slow cadence | C-D1, C-O14 | CL-1392 / F318 (Q5) |
| Density-floor evaluation window | C-D9 | CL-1392 / F318 (Q5) |
| Missed daily ticks tolerated | C-D1 | CL-1392 / F318 (Q5) |
| k for top-k | C-O14 (and C-O5 reads the cut it sets; 120 today, from `table_k.json`) | CL-1392 / F318 (Q5) |
| Coverage of hierarchy levels | C-O6 | CL-1392 / F318 (Q5) |
| Leaving-rule average: window, measure, weighting | C-D6 | CL-1392 / F318 (Q6) |
| Exploration-bonus cap | C-L5 | CL-1392 / F318 (Q10) |
| Semantic-prior bound | C-L14 | CL-1392 / F318 (Q10) |
| Token-spend top-index count | C-L14 | CL-1392 / F318 (Q10) |
| Dual-price step | C-G8 | CL-1392 / F318 (Q14) |
| P-R40 weight step | C-L12 | CL-1392 / F318 (Q14) |
| Hysteresis band on level moves | C-D3 | CL-1392 / F318 (Q14) |
| Output targets K1, K4, K6 (band and no-churn floor), K9 | section 1.6 | Hussain, after step 3 measures today's level (Q15) |

Not owed, because the design gives a form but no figure and no answer moved it: the
depletion curve's form (C-O12) and the P-R37 floor schedule (C-D10). Both stay [OPEN]
as in step 1 and are carried to the step-3 report.

### 4.4 Dated note — the "neutral priors" row struck (Q11)

*Dated note, 2026-12-10 (session A6, Hussain "ys" to Q11):* the row of section 2 that
begins *"— | "neutral priors" (named in the hand)"* is **struck from the contract**.
The phrase was amos-assistant's error in this session's step-1 brief. Step 1 recorded
that it does not occur in the design, and that check stands. Under the hand's
instruction the row is left where it was committed and is struck by this note, not by
an edit to step 1.

### 4.5 The count after step 2, and the outputs

| Tier | Clauses | ACTIVE | PLAN | RETIRED |
|---|---|---|---|---|
| OUTPUT | 6 (C-O1 to C-O6) | 6 | 0 | 0 |
| SCORING | 8 (C-O7 to C-O14) | 8 | 0 (the Whittle index is X3) | 0 |
| DISCIPLINE | 14 (C-D1 to C-D14) | 14 (C-D13 one-time) | 0 | 0 |
| LEARNING | 16 (C-L1 to C-L16) | 15 (C-L1 as its recording duty only) | 1 (C-L16), plus C-L1's crediting (X1) | 0 |
| GOVERNANCE | 22 (C-G1 to C-G22) | 21 (C-G3 quarterly half; C-G14 EV half) | C-G14's scoring half (X2) | 1 (C-G6), plus C-G3's corporate-event half |
| **Total** | **66** | **64** | **1 whole clause** (C-L16) and 3 part-clauses | **1 whole clause** (C-G6) and 1 part-clause |

The 64 ACTIVE clauses are what step 3 grades: met, unmet or unmeasured.

| Output | Target status after step 2 |
|---|---|
| K1 net extraction efficiency | target OPEN for Hussain after step 3 measures today's level; unmeasurable until verdicts mature (X1) |
| K2 edge concentration per unit budget | no target asked; measured in step 3 as context |
| K3 passes per handed-down row against the shadow slice | comparator FIXED (beat the shadow slice; drop a class one level after 2 phases below it) |
| K4 screening coverage | target OPEN for Hussain after step 3 measures today's level |
| K5 targeting-table freshness | FIXED: daily |
| K6 churn band and no-churn floor | caps FIXED (≤ 1 promotion and ≤ 1 level move per tick); band and floor OPEN for Hussain after step 3 |
| K7 family coverage | FIXED: ≥ 1 spawn per untried family per phase (the phase length owed by CL-1392) |
| K8 allocation efficiency | DEFERRED (X2) |
| K9 data-readiness yield | target OPEN for Hussain after step 3 measures today's level |

**What step 2 leaves for step 3** (from the answers): grade the 64 ACTIVE clauses with
file and quote; measure K1, K4, K6 and K9; explain why the 2026-12-10 table holds no FX
or commodity row; check the 12-09 five-patch swap with no shadow promotion against
`shadow_preregistration.md`; check whether the testing loop records both maturation
legs; check the 2026-09-01 cold start against C-D13; check the named write set against
the code's writers; check that no performance figure in a fabric record is self-computed.

RULINGS: Q1 to Q20 answered by Hussain on 2026-12-10, carried verbatim above; no
ruling is self-resolved in this step. The ACTIVE/PLAN rule (4.2.1) is chosen a priori
here and is stated so it can be checked.

---

## 5. Step 3 — the fabric investigated against the refined contract (2026-12-10)

**Four-step: step 3 of 4**

**Method.** The investigation was read-only against the live stores
(`Adaptive_Apex_OneClick_Prod/data/`) and the code at wt-A6 b9207645. The running
release r20261207-0ba5bb7 has the same fabric files, except that `presence_seeding.py`
does not yet carry A13's CL-1155 fix 1973bd47. Four read-only agents, one per tier
group, graded the 64 ACTIVE clauses of section 4.2.1 under R4. They gave **met** only
where the code implements the clause AND the store shows it happening; **unmet** with
file and verbatim quote, or the figure and the command that produced it; and
**unmeasured** with the search on record. Their results files are committed beside this
note and carry every quote and command:
`research/data/R-FABRIC-CONTRACT-2026-12-10/step3/OUTPUT_SCORING.md`, `DISCIPLINE.md`,
`LEARNING.md` and `GOVERNANCE.md`, with the helper scripts that produced each figure
(`os_*.py`, `disc_*.py`, `learning_k1.py`, `gov/*.py`). The shared brief is `BRIEF.md`.
**This session re-read the load-bearing quotes itself before writing this section:**
`emission.py:494-502` and `:529`, `attention_index.py:150`, `cold_start.py:59/64/68-76`,
`boundary_learning.py:162-170`, `creation_universe_sync.py` (no `valid_until`), and
`adaptive_apex/research/design_sims/harmony3.py` (present). All of them read as the
agents quoted them.

### 5.1 The grades

| Tier | ACTIVE | met | unmet | unmeasured |
|---|---|---|---|---|
| OUTPUT (C-O1 to C-O6) | 6 | 1 (C-O3) | 5 | 0 |
| SCORING (C-O7 to C-O14) | 8 | 3 (C-O11; C-O12, provisional on R-CL729-1; C-O14) | 5 | 0 |
| DISCIPLINE | 14 | 4 (C-D1, C-D8, C-D9, C-D12) | 10 | 0 |
| LEARNING | 15 | 1 (C-L10) | 12 | 2 (C-L2, C-L6) |
| GOVERNANCE | 21 | 10 (C-G1, G5†, G7, G10‡, G11†, G13, G14, G16, G21, G22) | 10 | 1 (C-G17) |
| **Total** | **64** | **19** | **42** | **3** |

† met only because the mechanism has never acted (vacuous). ‡ met with a caveat:
see defect 6 in 5.3.

**Unmet, one line each** (the quote for each is in the tier file):
- **OUTPUT:** C-O1 (creation takes instruments from outside the table; `loop_background.py` ~3697, *"a reordering, never a filter"*; 21 of 24 trials registered 2026-12-10 off today's table) · C-O2 (fields 5, 6 and 7 on 0 of 120 rows) · C-O4 (the 5-day hysteresis is never called; only 1d is labelled) · C-O5 (24,644 of 24,644 acquisition proposals have `cost_vector` null) · C-O6 (one hierarchy level only).
- **SCORING:** C-O7 (`index_value=reading.daily_vol`, `emission.py:529`: the table orders by volatility, not by the index) · C-O8 (`long_leg_share=1.0 neutral prior`, so a short-leg-only effect scores in full, against the ruled exact zero) · C-O9 (life remaining is a neutral prior; hand-off spawn dates are bar dates) · C-O10 (diversification is a neutral prior) · C-O13 (crowding reads 0.0 on 4,724 of 4,731 index rows).
- **DISCIPLINE:** C-D2 (a mid-phase fit, `fitted_on 2026-12-09, phase 2026-Q4`, on release r20261207, provisional R-CL729-1) · C-D3, C-D4 and C-D5 (`level_move` and `light_scan` have no callers; only the sentinel and hand_off stages are ever recorded) · C-D6 (no MVT leaving rule) · C-D7 (the slice is 1 patch per tick, not 10% of L0/L1 looks, median 1.8%; the rotation seed is a character sum; 10 of 25 always-passive patches were never challenged in 84 days) · C-D10 (quota never spent, 181 of 181 sweep ends `quota_spent []`) · C-D11 (the tier grid is computed and never stored) · C-D13 (see 5.2 e) · C-D14 (the change detector never runs).
- **LEARNING:** C-L1 (see 5.2 c) · C-L3 (γ and τ never derived) · C-L4 (the crowding weight is a constant) · C-L5 (the effective patch count is never called) · C-L7 (the named implementation is absent) · C-L8 (records carry the recut date and one trial id per multi-attempt cell, 5,392 records) · C-L9 (tier 3 never runs and tier 1a is empty) · C-L11 (`simplicity_verdicts.jsonl` absent; its writer hard-codes `batch_closed: False`) · C-L12 (`exploration_slice.json` has no `arms` key and no writer) · C-L13 (the ready rate never reaches the index) · C-L14 (mechanism absent) · C-L15 (the features are not pre-registered or present).
- **GOVERNANCE:** C-G2 (1 confirmed violation: ISUS has a FAIL dated 2026-08-28, moved to testing 2026-08-30, first PASS the 2026-11-19 ruling; 7 unmeasured because only the current verdict is kept) · C-G3 (74 FOREX approvals expired 2026-09-30, never re-screened and still synced to creation) · C-G4 (screening yield absent from all 4,731 index rows) · C-G8 and C-G9 (dual prices frozen at 0.0, already CL-1142) · C-G12 (nothing can write a PIN or a PARK; a PARK is dropped) · C-G15 (see 5.2 g) · C-G18 (`departures.py` has no importer; 18 nodes vanished 2026-11-20 still read "listed") · C-G19 (`taxonomy.py` has no importer and no store) · C-G20 (the floor is met at 73 FX and 21 commodities watched; catalogue metadata is unmet).

### 5.2 The special checks

**(a) Why the 2026-12-10 table holds no FX or commodity row.** There is no class filter.
All 76 forex and 21 commodity nodes are screened and pass the sentinel. The drop is the
cut, at `adaptive_apex/prospecting/emission.py:499-502`: *"patch_rank.get(r[0].patch_id,
10 ** 6), -(r[2].daily_vol or 0.0)))"* then *"rows = rows[:top_n]"*. Only the 8 focused
patches get a rank. Today all 8 are equity and fill ranks 1 to 47. Every other patch
ties at 10**6 and is ordered by raw daily volatility, so the remaining 73 slots go to
the most volatile crypto (the 120th row is RLC-USD at 0.073). The best commodity sits
at position 488, and FX volatility is about 0.007. Yet forex's index (0.2192) and
commodity spot metals' (0.1142) beat the crypto patches that fill 66 rows (0.0714 and
0.0301), so the cut overrules the fabric's own index. A reconstruction from the ledger
matches today's 120-instrument set exactly (`os_reconstruct_cut.py`). History: FX was on
the table only on 2026-11-22, 12-01 and 12-03, when a shadow promotion put
forex/global/majors into the focus. Commodity has never been focused or tabled. The
fabric keeps no table history (`handoff.py:28`), so the history rests on the focus
decisions and on 3,476 forex hand-off rows dated those three days. **The cold start
compounds it:** `cold_start.py` maps effects to `"fx"` while patch ids say `"forex"`,
so `seed_weight_for_class('forex') = 0.0`. Forex has never been seeded.

**(b) The 2026-12-09 five-patch swap with no shadow promotion.** BR/materials,
CN/tech, crypto/commodity-gold, EU/staples and UK/energy left the focus. HK, EU/semis,
KR, US/semis and NL entered. It was not a promotion, a re-cut or a `table_k` change.
Release r20261207-0ba5bb7 made F208's index the default, and on its first tick two
terms changed for all 43 patches: the yield became the judged-pass yield, and the
depletion scale moved from 24 to 300 (`index_boundary_fits.jsonl`, *"fitted_on
2026-12-09, phase 2026-Q4"*). Neither change alone moves any entrant into the focus.
Against `shadow_preregistration.md` it is outside the shadow mechanism altogether: the
cap and comparator d were not involved. Against C-D2 it is a weight change inside a
phase, carried by provisional R-CL729-1, which is unruled.

**(c) Does the testing loop record the two maturation legs (Q13)?** **No.** The
triple-penance horizon is computed (`drawdown_limit.py:261`, surfaced as
`stopout_distance.py:143` `tuw_limit_bars`) but is held in no store: a grep of every
json and jsonl file under `data/` finds it nowhere. Nothing computes a family MinTRL
forward count; creation records only an in-sample MinTRL, as text in the pass row's
reason. The router fills both legs with the maturation date,
`boundary_learning.py:168-169`: *"triple_penance_horizon_end=matured_on,"* and
*"min_trl_forward_end=matured_on,"*. So it would credit on 63 periods and 30 fills with
both legs missing, and an immature row gives the proxy shortfall as its reason, never
"leg unrecorded". **A fault under Q13**, distinct from CL-1134 (the maturation is
unreachable) and CL-1137 (the credits have no reader).

**(d) K levels for Hussain's targets (Q15).** See 5.4.

**(e) The 2026-09-01 cold start against C-D13: unmet.** The tick of 09-01 looked at 100
of 129 instruments, covering 22 of 35 patches. No L1 look has ever run. The seed module
arrived on 09-03, after unseeded first ticks on 09-02, and nothing records the seed.
Forex is never seeded (a). Per Q18 this result is kept, and the clause re-arms on a
fresh start, a new asset class or a new venue.

**(f) Rule A (C-G16, Q4): met.** `rank_basis` is built from daily volatility
(`emission.py:523-526`). `ev_basis` is a shrunk find yield (`attention_index.py:210-219`),
where a find is a 6σ tail flag or a presence hit handed back by creation. The 8,717
presence records carry counts, dates and hashes and no P&L field. No performance
figure in a fabric record is self-computed.

**(g) The named write set (C-G15, Q2): unmet against the list of 4.2.2.** The fabric's
reach writes 8 stores outside it:
- `data/cache` daily CSVs from governed fetches, and `data/cache/kraken_asset_pairs.json`;
- `data/compliance/kraken_listing_queue.jsonl` and `review_queue.jsonl`;
- `data/health/lineage.jsonl`, `activity_stamps.jsonl`, `runtime_reach.jsonl`, and freeze refusals.

Four listed stores are not written by fabric code:
- `crowding_gate.json`, `exploration_slice.json` and `envelope_phase1.json`, which have no writer at all;
- `fabric_run.log`, which is the daemon manager's stdout redirect.

Both universe YAMLs are written only by the fabric, through `write_discovered` and
`write_synced`, each called once from `scripts/run_prospecting.py` (lines 200 and 562).
There are zero scorecard writes. **The list in 4.2.2 was drawn from a directory
listing, and step 3 shows that was the wrong basis.** Correcting it is a question for
Hussain (5.5), not an edit to the list.

### 5.3 Defects confirmed in step 3, and their routing

Already on the record, confirmed and not re-logged: CL-1134, CL-1137 (router), CL-1142
(dual prices), CL-1155 (the presence refresh, failing since 2026-12-08 and, before
that, from 2026-10-08 to 11-11 over 849 cycles), CL-76, CL-718 and CL-729 (provisional
index terms).

New defects. Each is drafted for the fault door with file and quote, under
`C:/dev/AdaptiveApex/_drafts/A6_fabric_step3/`. The row ids are recorded by a dated note
under this section once the rows land:
1. the extractability terms are fixed at a 1.0 neutral prior, so short-leg-only effects score in full (against Q10's hard Sharia rule);
2. the table cut orders unfocused patches by volatility and writes volatility as `index_value`, which keeps FX and commodity off the table;
3. ruled provenance fields 5 to 7 are absent from every row;
4. forex is never seeded at cold start (`"fx"` against `"forex"`);
5. expired FOREX approvals are never re-screened and still reach creation;
6. unmetered costs are written as 0.0, and acquisition proposals are never costed (R4 clause c);
7. the attention ladder never runs;
8. built fabric learners are never wired into the tick;
9. built governance modules (departures, taxonomy, pin/park, pre-screener) are never wired;
10. the shadow slice deviates from its pre-registration;
11. the P-R39 and P-R40 vindication loops cannot compute;
12. the family-coverage quota is never spent;
13. presence records cannot show attempt dates or one trial per attempt;
14. no store holds either maturation leg, and the router stubs both (F283, this session's own cluster);
15. P-R34's hysteresis is never called, and only 1d is labelled;
16. hand-off spawn dates are bar dates;
17. creation takes instruments from outside the table, against the design's "SOLE instrument source" (a design-against-code question for Hussain).

### 5.4 Today's levels for the targets Hussain sets (Q15)

| Output | Level on 2026-12-10, with basis |
|---|---|
| **K1** net extraction efficiency | **Unmeasurable today, for a stated reason.** `router_credits.jsonl` has one row (2026-10-01: 0 matured, 1,890 immature, `credits {}`). Of 8,467 strategies handed down, 10 reached the tester, and the best has 72 periods and 5 fills, so nothing meets 63 periods and 30 fills, and nothing would route at the 2027-01-01 boundary. The budget side is unrecorded: sentinel cost is 0.0, "compute UNMETERED" (`learning_k1.py`). |
| **K4** screening coverage | **99.1%** (1,176 of 1,187): commodity 21/21, forex 76/76, crypto 552/556, equity 527/534. It was 91.5% on 09-03, 95.2% on 09-09, 98.6% from 09-11 and 99.1% on 10-08 (git snapshots). The same 11 instruments have been pending since 09-03 (`os_k4_coverage.py`, `os_k4_git.py`). |
| **K6** churn | **Not directly measurable: no per-day table history is kept** (`handoff.py:28`; git holds 7 snapshots up to 10-08). On the focus set as a proxy over 99 days: median 0 changes a day, max 8, 79 days with zero. 31 shadow promotions in all, ≤ 1 per tick and up to 5 a day, none since 12-02 (`disc_daychurn.py`, `disc_focus.py`). |
| **K9** data-readiness yield | **0.8925** (7,513 ready of 8,418 measured hand-offs, plus 49 unmeasured). `gate_feedback.json` counts every daily acquisition proposal as not-ready, which drags its per-patch rates down (crypto board-admitted reads 0.039 there, 0.521 on hand-offs). The yield never reaches the index (`os_k9_yield.py`). |

### 5.5 What step 3 found wrong in the contract itself

- **C-L6 against C-L10.** Step 1's [AP] pass condition for C-L6 ("the weights sum to 1
  per instrument") contradicts C-L10's ratified k/(k+2) weight on the same field
  `bucket_weight`. Both cannot hold. C-L10 is ratified, so C-L6's [AP] reading is wrong;
  the corrected reading would normalise only when credit is split.
- **C-G15's list (4.2.2)** was drawn from a directory listing. The code's writers differ
  (5.2 g).
- **Q17's premise.** `harmony3.py` IS on this machine
  (`adaptive_apex/research/design_sims/harmony3.py`). The ruling still stands (context
  only, unless re-run here with logged seeds), but "cannot be reproduced on this
  machine" in C-G21 was stale.
- **C-D9's unit.** The floor is enforced per plan in creation
  (`budget_governor.py:59`, `GRID_FLOOR_LOOKS_PER_PATCH = 30.0`), not per active patch
  per window in the fabric. It is graded met, with the unit difference stated.

RULINGS: none self-resolved in this step. The questions for Hussain are listed in the
W6 report: one question per line, each with its basis in this section.

*Dated note, 2026-12-11 (session A6), the row ids of 5.3:* all seventeen defects are
logged through the fault door. CL-1401 was logged by this session (vault 3bbb83ab,
door lines d469fb39). The other sixteen were logged by amos-assistant from this
session's drafts (vault 8f8e827b, door lines 45dc36b0) and released to the pool. By
the numbering of 5.3:
1 → CL-1402 (F321-INDEX-EXTRACTABILITY-UNMEASURED) · 2 → CL-1403 (F322-TABLE-CUT-BY-VOLATILITY) ·
3 → CL-1417 (F323-TABLE-ROW-PROVENANCE) · 4 → CL-1404 (F324-COLD-START-CLASS-KEY) ·
5 → CL-1405 (F325-EXPIRED-APPROVAL-TO-CREATION) · 6 → CL-1406 (F326-UNMETERED-COST-AS-ZERO) ·
7, 8, 9 and 15 → CL-1407, CL-1408, CL-1409 and CL-1410, one cluster, F327-ATTENTION-LADDER-UNWIRED
(the mechanism is built but never called by the tick; the departures part of 9 was already
CL-1367, F314) · 10 → CL-1411 (F330-SHADOW-SLICE-OFF-PREREG) ·
11 → CL-1412 (F331-VINDICATION-INPUTS-UNWRITTEN) · 12 → CL-1413 (F332-FAMILY-QUOTA-UNSPENT) ·
13 → CL-1414 (F333-PRESENCE-ATTEMPT-IDENTITY) · 14 → CL-1401 (F283-ROUTER-MATURATION-UNREACHABLE) ·
16 → CL-1415 (F335-HANDOFF-SPAWN-DATE) · 17 → CL-1416 (F336-CREATION-OFF-TABLE-SOURCE, needs Hussain's
ruling). The five questions for Hussain (5.5 and section 5's W6 report) are queued with
amos-assistant. Per amos-assistant, no step 4 is owed for this document task: this
four-step note ends at step 3 by design.

### 5.6 Dated addition, 2026-12-14 (session A6): the three step-3 follow-ups, ruled, and what each changes

Hussain answered the three step-3 follow-ups on 2026-12-11. Each answer below is verbatim from
amos-assistant's record of the sitting, copied whole into
`research/data/R-FABRIC-CONTRACT-2026-12-10/fabric_contract_answers_2026-12-11.txt` because
the scratch original could be cleaned away. Each changes the contract by this dated
addition. Nothing above is rewritten (S6).

**S3-1. C-G15's named write set is corrected to what the code writes. RULED "yes".**
4.2.2's list was drawn from a directory listing, and 5.2 (g) showed that was the wrong
basis. The list now follows the code's writers:
- **Added (8, written by the fabric's reach):** `data/cache` daily CSVs from governed
  fetches; `data/cache/kraken_asset_pairs.json`; `data/compliance/kraken_listing_queue.jsonl`;
  `data/compliance/review_queue.jsonl`; `data/health/lineage.jsonl`,
  `data/health/activity_stamps.jsonl` and `data/health/runtime_reach.jsonl`; and the
  freeze refusals.
- **Dropped (4, not written by fabric code when step 3 ran):** `crowding_gate.json`,
  `exploration_slice.json`, `envelope_phase1.json` and `fabric_run.log` (the daemon
  manager's stdout redirect).
- **Logged separately, as the ruling says:** a READ of a file that has no writer.
- **Since then:** A14's c69f5410 (F330 / CL-1435, addendum 1741) gave `exploration_slice.json`
  a writer: `boundary_learning.rederive_slice` through `exploration_slice.build_slice`, at
  each boundary, in the learning loop and not the fabric tick. So it stays off the
  fabric's list. C-G15 now passes when the fabric's reach writes exactly the corrected
  set, and never the scorecard.

**S3-2. The two frozen files.**
- `crowding_gate.json` is a one-off switch-on gate record, correct as written once.
  Crowding has been deliberately UNMEASURED in the index since 2026-09-02. Step 3's
  earlier reading of it as a stale read was wrong, and that was corrected to Hussain at
  the sitting.
- `exploration_slice.build_slice` had no caller. That was logged as CL-1435 (F330) on
  his "yes", and it is now FIXED (above).
- Crowding's absence from the index was logged as CL-1436 (new cluster F341) on his
  "yes", with four-step research into a crowding measure that works. CL-1436 reads OPEN
  on 2026-12-14.

**S3-3. C-L6 against C-L10: two separate records, no split. RULED** (A6's
recommendation, to normalise only when credit is split, was NOT taken): *"it should
give the stock's credit to the stock and group performance's credit to the group
performance. we'll have data for both this way and that's why we want machine learning
models to use it to learn effectively"*. The agreed reading, confirmed "yes":
- No split of a stock's profit.
- Record 1: each stock's own performance is credited to the stock.
- Record 2: each group's own group-level performance, measured across its members, is
  credited to the group.
- **C-L6's [AP] pass condition "the weights sum to 1 per instrument" is withdrawn.**
- C-L10's k/(k+2) stays, as membership STRENGTH and not as a share of credit.
- Both records exist so learning models train on stock-level and group-level data. This
  ties to F283 and F327.

**Owed by S3-3, stated and not built here.** `adaptive_apex/prospecting/return_router.py`
`MaturedOutcome.__post_init__` still refuses an outcome whose membership weights do not
sum to 1 (*"membership weights sum to {total}, not 1 — double credit is refused, not
averaged away (P-R16)"*). It also has one router-credit stream, not the two records. That
is code that contradicts a ruled contract clause. It goes through the fault door as its
own row, a build with plants, not an edit made in this note. Its row id will be added
below this addition when logged.

The count after this addition: C-L6 changes its pass condition and keeps its ID. C-G15
keeps its ID with the corrected list. No clause is added or removed.

*Dated note, 2026-12-14 (session A6), the row id of 5.6's owed change:* the S3-3 router
change is logged through the fault door as **CL-1458** (K02, cluster
F283-ROUTER-MATURATION-UNREACHABLE, owner A15 as amos-assistant assigned it), from A6's
draft.
