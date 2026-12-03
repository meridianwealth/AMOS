# R-CL975-build: the stage-head queue A/B, built PROVISIONAL on R-CL975-1 (F08 / CL-975, session A8, 2026-12-03)

*Session A8, worktree wt-A8, base 1f5c19c2. The design this build carries is R-CL975-1
(`research/R-CL975-1-stage-head-ab-grain-horizon-four-steps.md`, A12, READY on `tools/ask_readiness.py`
2026-12-03: pre-registration 7c0b87c9 with C1 amended 2e376577, gate `scripts/mc_cl975_queue_ab.py` 6d229cbb,
results 09d9a385). That note's research is read, not repeated. This note carries the drill's build stations.*

## Route (R4)

**The claim, with its file and quote.** The vault register's CL-975 row: *"No decision consumes any forecast
today: the loop registers and resolves cell predictions and orders nothing by them."* `scripts/loop_background.py`
at 1f5c19c2 calls `_PRED_SEAM.register(...)` inside `run_cell_pipeline`, and the cell walk
(`while any(idx[c] < len(queues[c]) ...)`) takes cells in queue order, charging `_run_by_arm` until
`_cap_by_arm` is reached, with no read of `_PRED_SEAM.predictor`.

* Step 1, our cached data: R-CL975-1 step 1 measured it (S1-S5, `research/measure_cl975_four_steps.py`).
* Step 2, the docstring: `cell_prediction`'s docstring says the heads are *registered* and *scored*; it names
  no consumer.
* Step 4, who consumes the value: `grep -n "_PRED_SEAM" scripts/loop_background.py` finds the fit, `register`,
  `resolve` and the campaign row only. **No consumer. That answered it**: the defect claim survives.
* Step 6, the ledger: ledger note 905f4bc5 rules the A/B (run-5 decision 7); R-CL975-1 is the design.

## Differential

1. **No consumer of the head (the claim).** Separated by step 4 above: there is none.
2. **The head is consumed through another seam.** Candidates: `spawn_priors.order_effects` (`_EFFECT_ORDER`)
   and `hunt_allocation`'s bandit. Read: `_EFFECT_ORDER` is filled from D7 §3.2's family prior when its reading
   is ADOPTED (SHADOW, 0 of 30), and the bandit's reward is passes per cell. Neither reads `cell_prediction`.
   Ruled out.
3. **The head is too unskilled to be worth reading.** Not the gap: the ruling chose to measure exactly that, and
   the recorded stage skill is +0.35. That is a question for the A/B, not a reason to skip building it.

## Gap

**What is missing:** a decision that reads the stage head, and the experiment that tells whether reading it raises
passes per look. **What the system does today without it:** every capped arm spends its cap on cells in queue
order. The head's skill is recorded and wasted, and LF20's conviction questions cannot be answered or retired.

## Classification

This is not money, not a venue order, not the universe and not compliance (the "screening" words in F08's other
rows mean the edge screen; `provisional_build.kept_kinds` reads CL-975 clean). It is not a §51 or §46.3 amendment.
It changes **which cells the creation loop tries**, in half of each capped arm. It adds **no new number to a decision
path** beyond R-CL975-1's pre-registered ones: the horizon of 146,552 looks per arm, alpha 0.05, the 50/50 split
and the halved cap. The split key `"R-CL975-1"` is a hash string, chosen a priori, and carries no tunable value.
The rounding rule gives the odd slot of an odd cap to the control (a priori: the present order keeps any
rounding). **PROVISIONAL** under Hussain's 2026-11-20 direction (ledger note 0766b79b). No reading adopts anything.
Nothing reaches the standing loops until he adopts a release.

## Pre-mortem

*Assume it failed in a month. Why?*
1. **The treatment half's walk prepares too many instruments.** Its cells are reached one at a time, so an
   instrument whose first cell was ineligible still cost a preparation. Guard: an instrument is prepared only when
   one of its cells is reached, and once per arm. The sweep_end row's `queue_ab.unreached` makes the cost visible.
2. **The halves leak.** A treatment instrument runs under the control's counters, or the merged record
   double-counts. Guard: the main walk skips treatment instruments before `should_prepare`. Only the treatment
   walk spends `ab.run["treatment"]`, and `merged_run` sums three disjoint dicts (tested).
3. **The head is unavailable for a sweep.** Then the treatment half runs in the main walk, in the present order,
   on its own half's counters, and the sweep row says `predicted: false`. Readers must exclude such sweeps from
   both halves' looks. That is stated in `SweepAB.record`, and the readout tool is still owed (see below).
4. **Someone reads the A/B early.** `readout` returns NOT_YET until both halves hold the horizon.
5. **The re-ask floor is shared across halves.** It is not: the split is by instrument, and the floor is per
   cell, so the two halves never share a cell (C2 GREEN).

## Research (graded)

The graded sources are R-CL975-1 §2's, read in full there. The rows this build leans on:

| Grade | Source | What it settles here | How read |
|---|---|---|---|
| A | Efraimidis & Spirakis 2006, "Weighted random sampling with a reservoir", *Inf. Proc. Letters* 97(5) | keys u^(1/w), or equivalently log w + Gumbel, taken top-k, are a weighted draw without replacement; the gate's `run_pool` "pp" mode uses the Gumbel form | the result as stated in the gate's code and R-CL975-1 step 3; not re-read here |
| B | Liu et al. (R-CL975-1 §2, at the CM-S break): a budget split removes the shared-pool interference | the instrument split, not a switchback | carried |
| B | statsmodels `test_poisson_2indep` docs (R-CL975-1 §2): the exact conditional test is binomial on the share of events | `exact_conditional_p`; with equal looks it is the gate's binomial(N, 1/2) | carried |

**The source that argues the other way:** Deng, Lu & Chen (arXiv 1602.05549, R-CL975-1 §2) defend continuous
monitoring under a known prior. The build reads once at the horizon, as ruled. It has no prior for the lift.

## Reconciliation

The **code** runs the composed order and nothing reads the head. The **vault** rules the A/B (905f4bc5), and
R-CL975-1 designs it. The **research** gives the draw and the exact test. They agree.

**One disagreement, and why.** R-CL975-1 lists *"the split's seed"* among what step 4 pre-registers. The
pre-registration fixes only the gate's simulation seeds, not the live split's. That is an unbuilt intent. The
build fixes the split by a hash of the literal `"R-CL975-1"` with the symbol. That carries no value to choose,
and it is stated here as a provisional choice, not as a ruled figure.

## Measured on our stores

Derived from data: R-CL975-1 step 1 (live stores, 2026-11-29). In 11 of 15 hunt arms the instruments seen in 30 days
exceed the half cap, so the draw has cells to order. forex@1d and equity@1d (38% of looks) have one or two
families, and PP and the present order nearly coincide there. Nothing new was measured for this build. Its own
measurement is the sweep_end `queue_ab` row, from the first sweep after a release carries it.

**Simulation leg:** scripts/mc_cl975_queue_ab.py

No figure, threshold or policy moves beyond the gate's. The gate's results (09d9a385) passed C1-C5 on three seeds.
`tests/test_cl975_queue_ab.py` checks that the build's readout agrees with the gate's `rejects` at equal looks.

**Agreement:** the code, the ruling and the gate agree on CM-B PP read once at H1, and the build carries exactly
that. They **disagree** on the size of the effect. The gate's skilled worlds lifted the expected pass rate only
about 6%, while the live arms have about 20 eligible cells per slot, which the gate did not vary. The live A/B is
the only measure of the effect, and INCONCLUSIVE at the horizon stays the most likely reading unless the lift
reaches about 2x where ordering can act.

## What is built, and what is owed

* `adaptive_apex/research/queue_ab.py`: the split, the halved caps, `p_judged`, the PP draw (`pp_keys`,
  `pp_select`), `SweepAB` (per-half counters, caps and tier states, folded back into the sweep_end shape) and the
  H1 `readout`. `ENABLED` is the one switch a HARMS reading turns off.
* `scripts/loop_background.py`: the main walk skips treatment-half instruments of capped arms when the head is
  fitted; `_ab_treatment_walk` walks them cell by cell in draw order, through `run_cell_pipeline(...,
  only_effects=...)`; the premium observation is one helper for both walks; the sweep_end row carries `queue_ab`.
* `tests/test_cl975_queue_ab.py`: 12 nodes. The plant
  (`test_plant_the_treatment_walk_spends_its_cells_in_the_heads_order`) and the twin
  (`test_twin_a_flat_head_spends_the_same_half_cap_over_many_families`) were both RED on HEAD 1f5c19c2
  (AttributeError: no `_ab_treatment_walk`).
* `queue_ab.tally` and `tools/queue_ab_readout.py` (read-only): the halves' charged looks, from the sweep_end
  rows whose A/B was predicted; their FINAL PASS rows from bg_progress by `half_of(instrument)`; and the passes
  left out, with the reason for each. Run on the live tree on 2026-12-03, it printed NOT_YET, 0 looks per half,
  and 23 passes left out as "before the A/B, or undated". The 23 matches R-CL975-1 step 1 S4's all-time count.
  Declared limit: a pass is dated by its row's `t`, so a sweep that crosses midnight UTC credits a pass to the
  day it was written.
* **Not modelled by the gate, and now live:** the tier split per half (`tier_cells` halved per tier with the odd
  slot to the control), and the head refitted every sweep on both halves' outcomes (Perdomo et al.).
