# CL-1141: no health check measures whether the learners' predictions come true

Cluster F20-HEALTH-ESTATE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-11.

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1141: *"nothing scores the hunt arms' index, the fabric
attention index or the pass_yield fit's expected passes against the finds and judged passes later realised,
though the spec asks for "Index accuracy vs matured truth (correlation), on its control chart""*.

Step 3, provenance and its scope, `amos_health_checker_v10.yaml` component 8: *"productive: Index accuracy vs
matured truth (correlation), on its control chart."* Step 2, the nearest owner's docstring,
`adaptive_apex/health/learning_health.py` `analyze_fabric_learning`: `not_overfitting` is SKIPPED *"waiting on:
matured find outcomes vs the fabricsim planted reference"*. That is a declared gap, and clause (c) applies: it
explains why no measurement exists. It says nothing about whether the index predicts. The claim survives.

## Differential

- **D1, nothing reads the join.** The join exists in the stores and no check reads it. This predicts that
  the predictions and outcomes can be joined today. Measured below: true for the hunt arms (each plan
  carries `progress_rows_at_start`, an offset into `bg_progress.jsonl`). False for the fabric index and
  pass_yield, whose outcome store (`presence_records.json`) is overwritten in place, with no date and no
  patch id.
- **D2, there is no matured truth to score.** This predicts too few events for any score. Measured below:
  true at the FIND level (0 finds in 37,151 charged looks since the plans began carrying offsets on
  2026-11-11). False at the STAGE level (3,569 looks reached holdout discipline or later).

Both hold, for different learners and different outcomes. The gap therefore has two parts: a score that
nobody computes, and a store that nobody keeps.

## Gap

What is missing:

- a predicted-versus-realised score for the hunt arms' index, on a control chart;
- a dated per-patch outcome record, without which the fabric index and pass_yield can never be scored.

What the system does today: the health page reads the index only for motion (`not_frozen`) and for focus
against shadow (`improving`). An index whose ranking is uncorrelated with, or opposite to, what happens next
reads healthy.

## Classification

- Health check only. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only
  rewrite or external send.
- The check's alarm rule is a health threshold, not a trading decision. It is chosen by a gate (step 4),
  not a priori.
- Changing the allocator (for example, a uniform exploration share for unbiased evaluation, Li et al. 2011)
  would be a change to the decision path. It is NOT proposed here.

## Pre-mortem

Assume this failed in a month.

1. **The exploration bonus fakes a failure.** The index is a UCB value: shrunk yield x extractability x
   depletion, plus an exploration bonus. By design it ranks little-looked arms high, so a negative
   correlation with realised depth can be the bonus working, not the learner failing. This is answered by
   scoring the EXPLOIT term (the index without its bonus) beside the index, and the gate must show the alarm
   does not fire on a healthy explorer.
2. **Selection bias.** The allocator decides where looks go, so realised rates per arm are biased in a
   direction that depends on the design (Nie et al. 2018; Shin et al. 2019). This is answered by a
   simulated world with known arm rates, driven by the SHIPPED `arm_indices`, in which the gate measures
   the bias and the false-alarm rate directly.
3. **Too few events.** Collins et al. 2016 ask for 100 to 200 events. At the find level we have 0, so that
   reading is SKIPPED with its event count and never GREEN. The stage reading has thousands.

## Own measurement (derived from data, live stores, 2026-12-11)

`data/loop_state/bg_hunt_allocation.jsonl`: 437 plans, of which 129 (from 2026-11-11) carry
`progress_rows_at_start`. Windows run from each plan's offset to the next plan's in `bg_progress.jsonl`
(538,879 rows) and are folded by the shipped `fold_arms`:

- **Finds:** 1,935 arm-windows, 37,151 charged looks, **0 finds**.
- **Stage depth** (per charged look: screen or infeasible 0, toll gate 1, pilot 2, holdout discipline 3,
  judged 4, final pass 5): 94 plans have at least 3 arms with 5 or more looks.
  - Per-plan Spearman of arm index against mean depth: mean +0.108, median +0.140.
  - 62 plans positive, 31 negative.
  - The three newest plans (2026-12-10 to 12-11) read -0.69, -0.38 and -0.50.

Script: the session scratchpad's `m1141.py`, which reads the live stores read-only. It is to be carried
into the gate.

`data/prospecting/fabric_ledger.jsonl`:

- 4,774 INDEX_VALUE rows across 43 patches.
- No FIND or PASS event.
- The outcomes live in `presence_records.json`: 8,717 records keyed by instrument and family, overwritten
  in place, with no history.

`data/prospecting/index_boundary_fits.jsonl`: one fit (2026-12-09).

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Gneiting, Balabdaoui and Raftery (2007), JRSS-B 69(2) | "maximizing the sharpness of the predictive distributions subject to calibration" | a rank score says whether the index ORDERS arms; it cannot say the index is calibrated |
| A | Li, Chu, Langford and Wang (2011), WSDM | the replay estimator is "provably unbiased" when "the logging policy chose each arm at each time step uniformly at random" | unbiased evaluation needs randomised logging, which this allocator does not do |
| A | Shin, Ramdas and Rinaldo (2019), NeurIPS (argues the other way) | "optimistic stopping and optimistic choosing both induce a positive bias" | realised rates on the allocator's own data are biased in a direction that depends on the design: the score must be calibrated in simulation |
| A | Collins, Ogundimu and Altman (2016), Stat Med 35(2) | external validation "requires a minimum of 100 events and ideally 200 (or more) events" | the find-level reading is UNMEASURED at 0 events |
| A | Snell et al. (2021), J Clin Epidemiol (argues the other way) | "Sample sizes of 100 (or even 200) events and non-events can give imprecise estimates, especially for calibration" | rules of thumb are not enough; simulate |
| A | Steiner, Cook, Farewell and Treasure (2000), Biostatistics 1(4) | (paraphrase, abstract) a risk-adjusted CUSUM scores each outcome against its own predicted risk | how to put a predicted-versus-realised score on a chart |

The research leg (2026-12-11) read most of these at abstract depth. The quotes are from abstracts or opened
sections, and none was relied on beyond its stated scope.

**Measured after the build, on the live stores, read-only (2026-12-11):**

- Every arm's shrunk yield is 0.0000, so the newest index is 0.3% exploit and 99.7% exploration bonus.
- The exploit term's per-plan Spearman with realised depth: mean -0.028 over 94 plans. The ranking the index
  gives is an exploration schedule; it carries no learned information about finds.
- The shipped reading: the newest point (-0.50) sits inside [-0.66, +0.89]. These are FIRM limits from 93
  plans, centre +0.11. The reading is SKIPPED "UNMEASURED at the index's own target (finds)".

## Simulation

**No Monte Carlo is run for this build, and why.**

- The alarm is the estate's existing chart rule: XmR rule 1, the newest point outside limits computed from
  the points before it, from `checkers/productive.py`. No new threshold is chosen.
- The receipt is born in SHADOW in `detector_changes.py`, so it cannot alarm until the detector gate's
  prospective check adopts it on an unseen instance. That gate is the estate's own simulation-free route to
  adoption.

The two a priori numbers are not alarm thresholds:

- `MIN_LOOKS` = 5: a mean depth below five looks is noise.
- `MIN_ARMS` = 3: a rank correlation of two points is +/-1.

Pre-mortem item 2 (selection bias) is therefore carried as a stated limit, not simulated. A simulated world
driven by the shipped `arm_indices` is the experiment owed before the receipt is adopted. That is grade E,
recorded as a LEFTOVER.

**Simulation leg (planted run):** tests/test_cl1141_index_accuracy.py

## Reconciliation

- **Code:** the predictions and outcomes are both stored, and nothing joins them. The fabric and
  pass_yield outcomes are not dated at all.
- **Vault:** component 8 asks for index accuracy vs matured truth on a chart, and the row names the three
  learners.
- **Research:** a rank score orders arms but is not calibration (Gneiting 2007). Adaptive data biases the
  realised rates (Shin 2019). A target with no events cannot be validated (Collins 2016).

**Agreement:**

- All three legs agree that the hunt index can be scored today and the other two cannot. The code and the
  research also agree that the score must be read beside what the index is made of.
- They disagree on the target. The spec says "matured truth", and the index's own target, finds, has 0
  events since the plans were keyed. The build scores a stage-depth proxy and says so on every receipt; the
  find-level reading stays UNMEASURED and never GREEN.
- For the fabric index and pass_yield, the build starts the dated truth they need
  (`data/health/presence_deltas.jsonl`, one row a night of the counts that moved). Their scoring waits on it
  maturing and is a LEFTOVER.

## Plants (run on HEAD and seen to fail)

`tests/test_cl1141_index_accuracy.py`, 6 tests:

- **On a HEAD export:** 6 failed, because the module is absent.
- **On the build:** 6 passed.
- **The GREEN twin:** the same 25-plan history with the newest plan in line is not AMBER, and without finds
  it is SKIPPED, never GREEN.
- **`tests/test_health_detector_changes.py`:** unchanged and passing with the three new registered changes
  (CL-1339, CL-1265, CL-1141).
