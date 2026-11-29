# R-CL975 (2026-11-29) — the stage-head A/B (run-5 decision 7): what the ruled ordering can move, and how it can be scored

Session A12, worktree wt-A12, cluster F08-HUNT-BY-SHAPE (CL-975 joined 2026-11-20).
RESEARCH ONLY, to station 3: the cluster's claim is refused while CL-22 and CL-76
read unruled on the record (CL-971), so nothing in the code is changed here.
Measure script: `research/measure_cl975_stage_head.py` (read only, live stores).

## 1. Route (R4)

The defect claim, with its file and quote. Register row CL-975 (vault
`05-build/open-items.md`): *"No decision consumes any forecast today: the loop
registers and resolves cell predictions and orders nothing by them."* The ruling
is ledger note 905f4bc5, decision 7, verbatim: *"LF20: an A/B of stage-head
ordering against FIFO, or retire LF20's conviction questions. Recommend the
A/B."* Hussain took it as recommended (*"yes for items 12"*). The scoring words
*"on passes per look"* come from the proposal the decision was written from
(`governance/question_register/proposals/r20261111-b88fad4-run5.md` line 30),
not from the ruling line itself.

- Step 2, the module's own docstring: `adaptive_apex/research/cell_prediction.py`
  says the predictor is *"fitted once per sweep from a snapshot of the
  record"*, and its stage head is keyed `(effect, class, iv)`
  (`Predictor.predict`). The module claims calibration, not a decision. The
  claim survives: nothing reads a head to choose.
- Step 4, the consumers: `scripts/loop_background.py` calls `_PRED_SEAM.register`
  (in `run_cell_pipeline`) and `.resolve`. Neither reads `probs`. No other
  importer orders by it. **The claim stands.**

## 2. Check what exists

`tools/capability_inventory.py --check` was run for `A/B`, `ab_test`, `experiment`,
`stage head`, `prior_order`, `passes per look` and `interleav`. Three existing
mechanisms bear directly on this row:

1. **`adaptive_apex/research/spawn_priors.py` `order_effects` / `pooled_family_prior` /
   `family_prior_reading`** (F07 / CL-24, D7 §3.2, ratified addendum 796). It
   already orders *"the families inside each instrument cell, so the tier caps'
   slots go to the likelier families first"*. It acts only once its registered
   prequential criterion is met: *"within-arm AUC one-sided 95% lower bound >
   0.5 at >= FAMILY_PRIOR_WINDOW later passes"*. It is wired into
   `run_cell_pipeline` as `_EFFECT_ORDER`.
2. **`adaptive_apex/research/tier_budget.py` `switchback_baseline` / `assess`**
   (addendum 764). This is a seeded switchback over pairs of sweeps, read
   WORKS / HARMS / INCONCLUSIVE on a one-sided 95% bound. Its own docstring
   states two known gaps: *"at ~860 tries a quarter the switchback reads
   INCONCLUSIVE nearly always"* and *"the two halves draw on one cell pool
   (interference a switchback does not cover, Bojinov et al. 2023)"*.
3. **The queue's present order** (*"FIFO"* in the ruling's words) is not FIFO.
   It is the universe order, then `attention_order` (addendum 225), then
   `cf.prior_order` (R-CL-30), then the arm and tier caps of `hunt_plan` /
   `ha.tier_admit`. The control arm of any A/B is this composed order.

## 3. Measured on our stores (grade D, derived from data)

Command: `py -3.14 -I research/measure_cl975_stage_head.py`. It reads the live
tree's `data/loop_state/bg_predictions.jsonl`, `bg_passes.jsonl` and
`bg_hunt_allocation.jsonl` (run 2026-11-29). There are 48,150 resolved, scored
cells from 2026-08-28 to 2026-11-29.

| Reading | Value |
|---|---|
| M1 cells reaching the judge | 3,883 (8.06%); AUC of registered P(judged) = **0.762** |
| M1 strict pass proxy (judged, g1 PASSED, KC4 PASS) | 11 (0.023%); AUC 0.856 |
| M1 cells joined to a `bg_passes` row (instrument, interval, family, date) | **9** (0.019%); AUC 0.848 |
| M1 by P(judged) quintile | judged rate 0.9% / 2.8% / 6.9% / 8.7% / 21.0%; joined passes 0 / 0 / 0 / 4 / 5 |
| M2 sweeps since 2026-10-30 with a deferral | **97 of 97**; 25,493 cells run, 479,874 deferred (**95.0%** deferred) |
| M3 looks per arm, two-proportion (alpha 0.05 two-sided, power 0.80, a priori, conventional) | judged-per-look doubling: **256**; strict pass top-quintile vs pool: 30,166; passes-per-look doubling: **125,939** |
| M4 fit×arm groups where each family carries exactly one P(judged) | **1,415 of 1,415**; mean 6.0 families and 4.3 instruments registered per group |
| `bg_passes.jsonl` by month | 2026-08: 6, 2026-09: 14, 2026-10: 37, 2026-11: **0** (file last written 2026-10-29) |

Readings:
- **(a) The head carries signal.** It ranks cells that reach the judge well
  (0.76) and puts every observed pass in its top two quintiles. The pass-side
  AUC rests on n=9, which is small N.
- **(b) Ordering has leverage only where a cap binds.** The caps bind in every
  sweep: 95% of eligible cells are deferred.
- **(c) M4 is the load-bearing finding. The stage head cannot rank
  instruments.** Its key is `(effect, class, interval)`, so within one hunt arm
  every instrument of a family gets the same P(judged). "Ordering by the stage
  head" can therefore only mean ordering *families*. Inside the present
  instrument-major walk, that is exactly the seam `order_effects` already owns
  (§2.1).
- **(d) The ruled endpoint is slow at present yield.** About 850 cells run per
  day across all arms (25,493 in 30 days). A half split gives about 425 per arm
  per day, so passes-per-look needs roughly **300 days** to detect a doubling.
  At zero passes this month, the endpoint cannot move at all.

## 4. Differential (at least two candidate gaps, and what separates them)

- **G1, the register's reading: a forecast with no consumer.** Wire P(judged)
  into the queue and A/B it. Against this: M4 shows the only native consumer
  is family order inside an instrument, which an existing ruled mechanism
  already owns. Wiring it there duplicates `order_effects` and competes with
  its adoption gate.
- **G2: the forecast lacks the resolution the ruled use needs.** It ranks
  families, not cells. A cell-level ordering needs either an instrument-aware
  head or a cell-major walk, where the cap picks the top cells of the arm
  across instruments. Separating evidence: M4 (1,415 of 1,415), and the
  instrument-major loop in `main()` (`while any(idx[c] < len(queues[c]) ...)`,
  which prepares one instrument at a time).
- **G3: the A/B cannot read its ruled endpoint in useful time.** M3 and M1:
  0 passes in November, about 126k looks per arm for a doubling. Separating
  evidence: this holds whichever of G1 or G2 is built.

**G2 and G3 both stand. G1 alone is the narrowest build and would be scoped to
the check (R3).**

## 5. Gap, named (R3)

What is missing: a decision that consumes the stage head's skill, inside an
experiment whose arms can actually differ in which cells run, scored on an
endpoint that can move inside a quarter. What the system does today in its
absence: the head is fitted, registered, resolved and scored every sweep
(skill recorded), and the queue's order is set by attention, stamp priors and
the caps alone. The family-order seam sits in SHADOW, waiting on its own
criterion.

## 6. Classification (the delegation interval)

Not money, not a venue order, not compliance, not an append-only rewrite.
Three items touch the interval and are surfaced, not resolved (S10):

1. **The universe of what is tried.** A cell-major walk changes which instruments
   are prepared each pass. It can starve low-P families under the ruled tier
   split (addendum 764) and the P-R37 coverage quota. That is a settled ruling
   it may re-open.
2. **A new number in a decision path.** The A/B's horizon, stop rule and alpha
   are new figures. The ruling names no figure, so each needs an R1 basis and a
   pre-registration before any code.
3. **The endpoint.** Replacing "passes per look" as primary would re-open the
   ruled words. A surrogate may only stand beside it as pre-registered
   secondary, record only.

## 7. Pre-mortem: assume the A/B failed in a month. Why?

1. It was built inside `order_effects` (G1). At about 4.3 instruments per arm
   per pass, family order changes only which families of the last instrument
   run before a tier cap. Both arms ran nearly the same cells, and the reading
   was INCONCLUSIVE by construction.
2. It read passes per look with 0 passes in a month. That is INCONCLUSIVE for
   months, and someone peeked and stopped early (Johari et al.: *"Type I error
   can easily increase fivefold"*).
3. It shared one cell pool across arms. The treatment harvested the high-P
   families first and depleted the control's queue, which inflated the lift
   (Johari, Li, Liskovich & Weintraub, interference). `tier_budget` names the
   same gap for its own switchback.
4. Judged-per-look rose and passes did not (Fleming & DeMets's bypass). The
   surrogate was read as the result.
5. The head retrains each sweep on the cells the treatment chose to run, so its
   later P(judged) is fitted on a selected sample (Perdomo et al.,
   performativity).

## 8. Sources, graded

| Grade | Source | What it bears on | Depth and caveat |
|---|---|---|---|
| B | Johari, Li, Liskovich & Weintraub, "Experimental Design in Two-Sided Platforms: An Analysis of Bias", arXiv 2002.05670v5 (manuscript MS-RMA-20-02481, venue not confirmed in this run) | §1: *"there is interference between treatment and control, and in general the LR estimator will be biased for the true GTE"*. The abstract finds randomizing one side alone biased in a constrained market. With 95% deferred, our capped slots are the scarce side. | primary, first 100k of 228k characters; graded B, not A, because the venue is unconfirmed and the finding is not replicated; nothing sold |
| B | Liu, Mao & Kang (LinkedIn), "Trustworthy Online Marketplace Experimentation with Budget-split Design", arXiv 2012.08724 (KDD 2021 per search, not confirmed) | §3: *"split the budget of each campaign"*, one marketplace per bucket. Unbiased only if a restricted campaign *"behaves in a similar manner to its original campaign"* (Assumption 3). This is the precedent for halving each arm's cap. | primary; sells LinkedIn's ad marketplace, the thing tested |
| A | Prentice, "Surrogate endpoints in clinical trials: definition and operational criteria", Stat Med 8(4):431-440, 1989 | *"a rather restrictive criterion is proposed for use of the adjective 'surrogate'"*: the surrogate test must *"yield a valid test of the null hypothesis of no association"* with the true endpoint | abstract only (paywalled); A by citation history, not checked here |
| A | Fleming & DeMets, "Surrogate End Points in Clinical Trials: Are We Being Misled?", Ann Intern Med 125(7):605-13, 1996. **Argues against leaning on the surrogate.** | the intervention may act through pathways that bypass the surrogate; *"A correlate does not a surrogate make"* | secondary: the quote is from search excerpts, the article was not read (403) |
| B | Johari, Pekelis & Walsh, "Always Valid Inference", arXiv 1512.04922v3 | §1: *"Type I error can easily increase fivefold"* under peeking. The mSPRT gives always-valid p-values. Scope (§3): i.i.d. exponential-family data; *"data-dependent bandit schemes"* are left to future work (§6.1). | primary, first 100k of 162k characters; built for a commercial A/B platform the authors sell |
| A | Perdomo, Zrnic, Mendler-Dünner & Hardt, "Performative Prediction", ICML 2020, PMLR 119:7599-7609 | *"When predictions support decisions they may influence the outcome they aim to predict"* | abstract; peer-reviewed, not replicated |
| E | Bastani, Bayati & Khosravi, "Mostly Exploration-Free Algorithms for Contextual Bandits", arXiv 1704.09011. **Argues starvation is not certain.** | greedy can be rate optimal given *"covariate diversity"* | abstract; venue unconfirmed, so worth pre-registering (a random slice), not leaning on |
| B | statsmodels `test_poisson_2indep` docs (v0.13.5), citing Gu, Ng, Tang & Schucany, Biometrical J 50(2), 2008 | the exact conditional test for two rare rates: *"exact conditional test based on binomial distribution"* | vendor spec of an open-source tool, nothing sold; Gu 2008 itself not read |

Decide on A: the surrogate cannot replace the endpoint (Prentice; Fleming &
DeMets), and the predictor's use feeds its own training (Perdomo). Let B shape
the design: split the cap rather than share the pool (Liu; Johari et al.),
never peek at a fixed-horizon test, and use an exact rate test at small counts.

## 9. Reconciliation (code, vault, research)

- **Code against ruling.** The ruling says "stage-head ordering". The code's
  head has no instrument resolution (M4). The ruling was written from a
  proposal measuring the head's *skill* (+0.35), not its *resolution*.
  Cause: **an unbuilt intent resting on an unstated assumption**, that a
  skilled head can order the queue at the queue's own grain.
- **Code against code.** `order_effects` already consumes a *pass-rate* family
  prior through a ruled adoption gate. A stage-head family order would be a
  second, competing prior on the same seam. Cause: **two owners of one
  decision**. By R4 (a), that contradiction is the finding, not a question of
  which is right.
- **Research against the existing switchback.** `tier_budget` declares its
  shared-pool interference and its INCONCLUSIVE-at-low-counts gap. The budget-
  split literature names the remedy for the first. The second is G3 here.

## 10. What a faithful build would be (proposal, not adopted; the break-test and MC are owed)

1. **Unit: instruments, randomized by a seeded hash, with each hunt arm's cap
   split in half** (the budget-split design). The arms draw on disjoint cell
   pools, so neither depletes the other.
2. **Treatment, per arm: cell-major selection.** Among the treatment half's
   eligible cells (done, re-ask floor, parks, tier caps and the coverage quota
   untouched), the cap goes to the highest P(judged) first, ties broken by the
   present order. **Control:** the present composed order, at half cap.
3. **Insurance (grade E, after Bastani et al.):** a fixed random slice of the
   treatment's cap stays in the present order, so the head keeps seeing cells
   it did not choose.
4. **Endpoint: passes per look, primary, as ruled,** with the exact conditional
   rate test at a fixed, pre-registered horizon (no peeking). Judged per look
   and the strict proxy are recorded beside it as secondary, read for nothing.
   **Stated in the same breath (R1): at present yield, the primary cannot read
   inside about 300 days.**
5. **Reuse, not rebuild:** `tier_budget.switchback_baseline`'s hashing pattern
   for the assignment, and `assess`'s reading form. No new reading vocabulary.

**Simulation leg:** scripts/mc_cell_prediction.py

That is the head's own V-gate (R24 literal, seed 20260916). It is what
established the stage head's out-of-sample skill over the pool, and that skill
is the premise the ruling rests on. It does **not** test the A/B. The A/B's own
gate is owed at drill step 13, before adoption, and does not exist yet. Its
plants: a no-skill head must read INCONCLUSIVE at
alpha or below; a shared-pool design must show the depletion bias the split
design removes; and the greedy arm without the random slice must show the
coverage loss the slice prevents.

**Agreement:** the code, the ledger and the measurement agree that the stage head
is skilled and unconsumed. They **disagree** on grain: the ruling reads
"ordering", and the head can only order families, a decision the ruled F07
seam already owns. The literature and the measurement agree that the ruled
endpoint cannot read in useful time at present yield. Neither is resolved here.

## 11. Where this leaves CL-975

This is buildable in shape, but two choices belong to Hussain (S10), routed
through amos-assistant:
- **(i) Grain.** Either a cell-major treatment walk (real leverage; it touches
  what is tried, under addendum 764's tier split and P-R37's quota), or family
  order through `order_effects` (no new owner, but near-zero leverage, and it
  competes with D7 §3.2's gate).
- **(ii) Horizon.** The A/B runs on the ruled primary for about 300 days,
  INCONCLUSIVE until then, or the decision's other limb applies (*"or retire
  LF20's conviction questions"*).

Recommendation (A12): (i) cell-major with the half-cap split and the random
slice; (ii) run it, with the horizon and its expected INCONCLUSIVE stated up
front. Under addendum 0766b79b this owes the four steps before it is presented.
The claim stays refused until CL-22 and CL-76 read ruled (CL-971).

RULINGS: none yet.

*Dated note, 2026-11-29 (session A12, four-step step 1 at 99488d97):* §11 above
called option (i)'s family-order route *"near-zero leverage"*, and §7 item 1 and
§10 lean on that. **That figure was an assertion, not a measurement.**
`research/measure_cl975_four_steps.py` S1 measured, over 1,415 arm-passes since
2026-10-30, that a pass's last instrument holds a mean 56% (median 50%) of its
registered cells. That is an upper bound on the cells whose running can depend
on family order inside an instrument. The true share needs the eligible
families per instrument, which the stores do not record. The comparison of the
two routes is carried in `research/R-CL975-1-stage-head-ab-grain-horizon-four-steps.md`.
