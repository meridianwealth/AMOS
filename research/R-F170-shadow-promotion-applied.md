# R-F170 — a shadow promotion is APPLIED at the next cadence tick (F170-SHADOW-PROMOTION-NOT-APPLIED, CL-687)

Session A8, worktree wt-A8, 2026-11-13. Base ee485b97. Claim taken at build start on
`adaptive_apex/prospecting/focus_allocator.py`, `scripts/run_prospecting.py` and
`scripts/receipt_events.py`.

## 0. Pre-registration, and what was changed after it

The gate is `scripts/mc_f170_promotion_tenure.py`. Its header and its `R24` literal are the
pre-registration: four tenure policies, three world kinds, and the decision rule.

**The decision rule.**
- **(i) The plant.** `none` (the pre-fix allocator) reads an applied share below 1.0 → RED.
- **(ii) The build.** `one_tick` must:
  - read an applied share of 1.0 on every kind;
  - match the shipped allocator tick for tick on the shipped-path worlds;
  - lose less than `NO_LOSS` = 0.02 of hits-over-oracle against `none` on the healthy kind.
- **(iii) A tenure ruling.** One is asked only if a holding policy beats `one_tick` on
  hits-over-oracle by at least `MATERIAL` = 0.05 on every kind.

Both figures were chosen a priori (R1). 0.05 is the materiality the F87 gate used for the
same kind of question.

**Changed after the first smoke runs. Disclosed here because uncounted trials are item 4 of
the break test.** Neither change touched a policy or the materiality rule.

1. **The plant's criterion.** It was first "applied share 0", which assumed a static focus. In
   a world whose focus moves, a promoted patch can enter the next focus by chance (0.3–0.4 in
   the first smoke). The live fault's own measure is "share below 1": 0 of 24 live. The
   criterion was corrected to that.
2. **The worlds were calibrated twice toward the live fabric.**
   - First smoke: `ATTEMPTS` 5 and hit rate Beta(1, 9) with no history. The focus churned 7 of
     8 slots a tick.
   - Second: hit rate Beta(6, 4), giving the live pooled yield of 0.71.
   - Third: history 10–2,000 attempts, log-uniform (live trials run from 39 on EU/staples to
     about 1,700 on forex). `ATTEMPTS` became 1.
   - The fast churn is not fully removed: see LIMIT L1 in §8.
   - The promotion rate is matched. Live: 24 in 94 ticks, 0.26. Model: about 0.25 a tick.

## 1. Route (R4)

**The claim.** `adaptive_apex/prospecting/focus_allocator.py` `allocate_attention`:
- runs the shadow challenge after the FOCUS_DECISION rows are written;
- records *"at most ONE promotion per tick, and a promotion names the patch it displaced"*;
- returns `promoted`/`displaced`.

`scripts/run_prospecting.py` only prints them (*"shadow promotion: {result.promoted} displaced
{result.displaced}"*). The next tick is `indexed[:top_k]` again.

The steps, in order:
1. **Cached data.** Measured on the live fabric ledger (§4). The step answered, and the defect
   survives.
2. **The docstring.** It says the challenge runs and a promotion names the displaced patch. It
   says nothing of applying one. Silence is not an explanation (clause b).
3. **Provenance and its scope.** The spec, `amos_edge_prospecting_v4.yaml` fabric.shadow_challenge:
   *"A shadow patch whose measured yield beats the weakest focused patch by the pre-registered
   margin **is promoted at the next cadence tick** — at most one shadow promotion per tick,
   logged with the displaced patch named."* P-R5's basis: *"without a standing challenge the
   fabric overfits its own focus."* **The code and the spec disagree; by G1 the code changes.**
4. **Consumers.**
   - `adaptive_apex/health/learning_health.py` H32.fabric.improving counts a promotion as the
     index LOSING. That still holds.
   - `adaptive_apex/reporting/failure_learning.py` `shadow_line` writes *"each loss promoted the
     shadow patch over the one it displaced"* with status "learned". Before this build that
     clause described nothing that happened.
   - `scripts/receipt_events.py` `focus_set_changes` (CL-381) says *"A SHADOW_PROMOTION is not
     one"*. After this build, an applied promotion is a focus-set change that it chains.
   - The focus order feeds `emission.run_tick`'s table order. That reaches the creation loop's
     attention hand-off (`loop_background.py`, *"a reordering, never a filter"*) and the
     pre-screener's `patch_rank`.
5. **The store.** `data/prospecting/fabric_ledger.jsonl` (§4).
6. **The ledger.** Addendum 1182 (A4, F110) logged the fault through the door as CL-687. No
   ruling exists on the tenure; the register row says `eng | no`.

## 2. Differential

| candidate gap | evidence that separates it |
|---|---|
| **G1. Nothing applies the promotion** (the row's reading) | spec: "promoted at the next cadence tick"; code: the next tick re-ranks by the index alone; live: 0 of 24 entered |
| G2. The challenge is applied but its comparator is wrong: raw yield ignores the index's depletion (P-R24), so it promotes mined-out patches | live: every one of the 24 promoted patches ranked 12th or lower by the index at its promoting tick, and 18 ranked 31st or lower (of 32 to 43 patches). *(Corrected 2026-11-13, same session: this first read "21 of 24 rank 31–43 of 43"; recounted from the per-tick ranks in §4's measurement.)* Logged as CL-718. Forex/global/majors on 2026-11-12 had shrunk yield 0.7505, **depletion 0.014** and index 0.047, against EU/staples at depletion 0.381 and index 0.458. This is real (§5), but it is a property of the PRE-REGISTERED criterion. Changing it is a phase re-ruling (`shadow_preregistration.md`: "KC4-countable") and never in the same act as a build (R3) |
| G3. Promotions are applied by another reader, such as the table or the creation loop | grep: the only readers of SHADOW_PROMOTION are the three in step 4. None places a patch in focus |

**G1 is the gap.** G2 is recorded as a finding (§5, LEFTOVERS), not built.

## 3. Gap (R3)

**What is missing.** The step that turns a recorded promotion into a focus change at the next
cadence tick.

**What the system does today in its absence.** It writes a SHADOW_PROMOTION row. The next tick
selects top-k by the index, so the promoted patch stays out and the displaced one stays in.
The challenge cannot correct the focus it challenges. Every reader that treats a promotion as a
change is reading a decision that was never made.

## 4. Measured on our stores

All figures below are derived from data: `data/prospecting/fabric_ledger.jsonl` (live,
2026-11-13), grouped by tick id (the entry id's prefix before `-focus-` / `-promote-`).

**The ledger.**
- 94 ticks wrote FOCUS_DECISION rows (2026-09-02 → 2026-11-13). Every one has a focus of 8.
- 95 challenges, 24 BEATS, 24 SHADOW_PROMOTION rows.
- 19 focus-set changes in 94 ticks.

**The 24 promotions with a later tick:**
- 0 had the promoted patch in that tick's focus.
- 22 still had the displaced patch there.
- No promoted patch ever entered any later focus.

**A difference from A4's figure, recorded and not chosen between.** A4 measured "17 still had
the displaced patch" on 2026-11-12. Grouped by tick id, 22 of 24 did. 2026-09-09 alone holds
five ticks (b, d, e, f, h), so grouping by date gives a different count. The fault itself is
unchanged: 0 entered under either grouping.

**Replay of the fix on the same ticks.** The rule is the shipped `pending_promotion` rule plus
the slot choice.
- 24 of 24 would have entered: 22 into the displaced patch's slot and 2 into the weakest
  index slot.
- 0 would have lapsed and 0 were already focused.

**Cost.** `pending_promotion` on the live 76 MB ledger takes 0.37 s, including interpreter
start. It returned None, correctly: the newest allocating tick, 2026-11-13, promoted nothing.

## 5. Research, graded

Most sources are carried from the estate's own records and were **not re-read this session**;
the column says so.

| source | grade | what it says here | re-read? |
|---|---|---|---|
| Lattimore & Szepesvári, *Bandit Algorithms* (CUP 2020); Auer, Cesa-Bianchi & Fischer 2002 (UCB1) | A | an arm that is never pulled cannot be learned. A challenger that wins but gets no exposure leaves the estimate of it frozen at its prior. That is the "overfits its own focus" failure P-R5 names | no; UCB1 is cited in `attention_index.py` |
| Garivier & Moulines 2011 (sliding-window UCB) | A | non-stationary arms need continued exploration, and a fixed focus misses breakpoints | no; cited in `attention_index.py` |
| Charnov 1976, marginal value theorem | A | leave a patch when its marginal rate falls to the average. This is the basis of the `mvt_hold` alternative | no; cited in `attention_index.py` (P-R3) |
| **Dwork et al. 2015, "The reusable holdout" (Science)** | A | **argues the other way.** A holdout consulted to make decisions stops being an unbiased counterfactual: each use leaks. If promotions feed focus, the shadow slice is no longer pure. The spec's guards are the one-per-tick cap and fresh-seed rotation. Long holding tenures consult it more often | no; P-R5's own basis ("reusable-holdout/H9 lesson") |
| Champion/challenger in credit decisioning (FICO's decision-management practice literature) | **B: FICO sells the decision-management software it describes** | a challenger strategy gets a small fixed share and replaces the champion when it wins on a pre-set metric. Promotion is an act, not a report | no, from general knowledge; it shapes the design and decides nothing |
| T-R17 (`amos_testing_loop_v3.yaml`) | spec, a priori | *"replacement requires the challenger to beat the incumbent by a pre-registered margin"*, the anti-churn mirror P-R5 cites | yes, read this session |

**Decision on A.** A winning challenger must be exposed (applied), or the challenge is inert.
Dwork limits how often the shadow may be consulted, and the spec's one-per-tick cap is its
answer. Nothing in the A sources says how long an applied challenger must hold.

## 6. Reconciliation (code, vault, research)

- **Code** applied nothing. It runs top-k by index every tick.
- **The spec** (the intent) says promoted at the next cadence tick. It is silent on tenure.
- **Research** says exposure is necessary (A) and that repeated consultation of the
  counterfactual is a cost (A, against).

**Why the code and the spec disagree: an UNBUILT INTENT.** Stage 2's builder wrote the
challenge and its ledger row, and the run script printed the result. The step that applies it
was never written, and the test suite pinned the row, not the effect
(`test_shadow_promotion_is_at_most_one_and_names_the_displaced`).

**The reconciled design.**
- Apply at the next ALLOCATING tick. A frozen tick writes no focus and is not one.
- The promoted patch takes the displaced patch's slot, or the weakest index slot if the index
  has already dropped the displaced one.
- The focus size is unchanged.
- The governor authorises the slot like any other.
- The row names the promotion's tick and both patches.
- An absent patch LAPSES on the record.
- **Tenure is one tick.** After that, the existing behaviour (the index) stands, per G1's "where
  the architecture is silent". This choice is PROVISIONAL and the gate tests it (§7).

## 7. Simulation: `scripts/mc_f170_promotion_tenure.py`, GREEN

The run: seeds 7, 11 and 739933 (2026-11-13's ordinal), 60 worlds per kind per seed, 90
ticks, 30 patches, k = 8. Record: `artifacts/mc_f170_promotion_tenure.json`.

**Shipped path.** The `none` and `one_tick` legs ran the real `allocate_attention` on a real
FabricLedger on 2 worlds per kind per seed: **3,240 ticks, 0 mismatches** against the mirror.

| kind (3 seeds) | none: applied | one_tick: applied | hits/oracle none → one_tick | mvt_hold − one_tick | rechallenge_hold − one_tick |
|---|---|---|---|---|---|
| healthy | 0.059–0.081 | 1.0 | 0.817–0.822 → 0.821–0.824 | +0.022 to +0.027 | +0.009 to +0.010 |
| crowded | 0.057–0.084 | 1.0 | 0.770–0.787 → 0.774–0.789 | +0.018 to +0.023 | +0.005 to +0.006 |
| depleted | 0.042–0.063 | 1.0 | 0.759–0.765 → 0.765–0.770 | +0.019 to +0.024 | +0.010 to +0.012 |

Share of focus slot-ticks on patches with depletion ≤ 0.05: none 0.0, one_tick 0.009–0.015, rechallenge_hold 0.020–0.041, mvt_hold 0.053–0.070. Holding policies promote far less (mvt_hold 105–157 a cell, against 1,131–1,438 for one_tick) because holders occupy slots.

**Verdict.**
- The plant is RED on all 9 cells.
- The build applies 100%, loses nothing against `none`, and matches the shipped allocator.
- **No holding policy reaches the 0.05 materiality.** No tenure ruling is asked. `one_tick`
  stands as built and stays provisional.
- `mvt_hold`'s gain is consistent (+0.018 to +0.027, every cell) but small. It is recorded as
  a finding.
- **The cost of `mvt_hold`.** It raises the share of focus slots given to patches with
  depletion ≤ 0.05 from 0.009–0.015 to 0.053–0.070. That is G2's conflict, made bigger.

**Coverage check against the research.**
- Dwork's leak is bounded by the one-per-tick cap, which is unchanged.
- The bandit exposure requirement is met: every winner is exposed.
- MVT is simulated as an alternative.
- Non-stationarity is not simulated, because the worlds are stationary (L2).

## 8. Break test (seven items)

1. **Reused holdout.** The shadow slice now feeds focus once per promotion. This is the spec's
   own design, and the cap is unchanged. Holding tenures would consult it more, which is a
   point against them.
2. **Hindsight labels.** None. The promotion is read from rows written before this tick.
3. **Small N per cell.** 60 worlds × 90 ticks per cell; 105–1,747 promotions per cell (the least is mvt_hold's).
4. **Uncounted trials.** §0 discloses three smoke runs, two world recalibrations and one plant
   criterion correction. No policy or materiality figure moved.
5. **Cost differences.** None. Attention is unmetered this phase (run_prospecting's own
   declaration). The governor authorises the promoted slot like any other.
6. **A settled ruling it re-opens.** None:
   - slice 0.10, margin 0.20, the one-per-tick cap and the comparator are untouched;
   - R-CL-14's tier split is untouched;
   - tenure had no ruling.
7. **An existing module it duplicates.** None. `capability_inventory --check promotion` and
   `--check shadow` were run.
   - `research/hunt_allocation.py` runs the creation loop's own shadow: MVT focus with no
     promotion step, a different mechanism.
   - `attention_index.mvt_should_leave` is reused by the MC and not duplicated.

**LIMITs.**
- **L1.** The model's focus churns about 1.6–2.1 slots a tick against about 0.2 live. The model
  index is noisier than the live one, so in a stickier live focus each one-tick promotion is
  a larger share of all focus motion.
- **L2.** The worlds are stationary, so the breakpoint value of exposure (Garivier–Moulines) is
  not measured.
- **L3.** "Hits" are presence hits, the creation side's rung-1 measure. They are not edge.

## 9. Triangulation

**Agreement:**
- the spec, the A sources and the live replay all agree a winning challenger must enter the
  focus;
- the MC agrees the one-tick application costs nothing measurable against the index alone.

**Disagreement:**
- the spec is silent on tenure and the MC finds holding marginally better, below materiality;
- the challenge's raw-yield comparator disagrees with the index's depletion term (G2). That
  conflict between P-R5 and P-R24 is the finding, R4 clause (a), and it is the pre-registered
  criterion's to re-rule, not this build's.

## 10. Build (R3)

**What the mechanism does that the check does not require.** The check is "the promoted patch
is in the next tick's focus". The mechanism also:
- reads the promotion from the LEDGER, so no caller can drop it, and survives a frozen tick;
- replaces and never widens the focus, and picks the weakest slot when the displaced patch is
  already out;
- passes the governor;
- writes the reason on the FOCUS_DECISION row, which is the record CR-007's focus-change
  producer chains;
- marks the frontier note of the patch that gave way;
- records a lapse instead of skipping it;
- leaves the next challenge's comparator as the lowest-ranked focused patch.

**Plants.** `tests/test_f170_shadow_promotion_applied.py`:
- `test_plant_a_promotion_enters_the_next_ticks_focus` was RED on HEAD ee485b97 with
  *"assert 'equity/EU/semis' in ('crypto/global/spot-route', 'equity/US/tech',
  'equity/US/health')"*;
- the twin is `test_twin_with_no_promotion_the_focus_is_top_k_by_index`;
- six more pin the mechanism beyond the check.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Lattimore & Szepesvári, *Bandit Algorithms* (CUP 2020); Auer, Cesa-Bianchi & Fischer 2002 (UCB1) (line 131) |
| A | Garivier & Moulines 2011 (sliding-window UCB) (line 132) |
| A | Charnov 1976, marginal value theorem (line 133) |
| A | **Dwork et al. 2015, "The reusable holdout" (Science)** (line 134) |
