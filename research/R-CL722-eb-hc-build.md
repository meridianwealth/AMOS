# R-CL722 — EB_HC built: T1's forward expectation, recorded, with its stop-out as a shadow

Session A6, worktree wt-A6, 2026-11-16. F184-FORWARD-EXPECTATION-BASIS, row CL-722. Dispatched from batch B-3d.
RULED: R-L02-3 option (a), Hussain *"a"* (ledger note under addendum 1222, 4464ddc7; recorder form 4b602d82).
The research, the break-test of his hypothesis and the pre-registered gate are A7's and are not redone here:
`research/R-L023-forward-expectation.md` and `scripts/mc_rl023_forward_expectation.py` (e17dee43). This note covers
the build only.

## Route (R4)

The claim: *"The forward judge's expectation of a pass is set from the creation backtest's figures, while the paper
engine that trades the pass earns materially less on the same h[oldout]"* (vault `05-build/open-items.md:1316`,
CL-722). Step 2, the failing thing's own docstring: `adaptive_apex/testing/forward_judge.py` reads each strategy
against *"R-CL-16's limit RECORDED AT CREATION on its pass row"*, and that limit is computed from the backtest's own
moments. Step 6, the ledger: the row is RULED (a). The ruling answered it.

**A contradiction between two owners, recorded (R4 clause a).** A7's release note (fix-loop builder log, 15:47Z)
says *"nothing buildable until that data lands"*; amos-assistant's dispatch (19:14Z) says *"not ruling-blocked ...
land now, live effect at next adopt"*. Reconciled here: the MECHANISM lands now; its VALUE waits on data by
construction (`prior_unfitted` until the prior's floor is met), and its decision use waits on a sitting.

**The hand's quote.** The dispatcher's hand quotes Hussain *"yes but we need to make s1-7 scorable as well"*. That
answer belongs to R-F53-3's S1-7 ruling (ledger, the dated note *"R-F53-3's S1-7 criterion RULED by Hussain after its
break-test"*, just before addendum 1247), routed to F32 with CL-195, not to this row. Recorded so nobody reads S1-7 as owed here.

## Differential

1. **The expectation is missing** (no module computes what a pass should earn forward): separated by
   `tools/capability_inventory.py --check` on "credibility", "forward expectation", "expected_sharpe" (no module) and
   "empirical bayes" (only `scripts/mc_prior_update.py`, a different question: when to update a prior). Confirmed.
2. **The expectation exists, unwired** (a built-not-called seam, S5): no placeholder or seam found in
   `forward_judge.py`, `stopout_distance.py`, `evidence_sizing.py`. Rejected.
3. **The inputs are missing** (the row cannot carry them): the judged row carries `performance.development`,
   `performance.holdout` (F09) and `paper_replay` (CL-721, be63db59). Rejected; but see the measurement: no row yet
   carries all three.

## Gap (R3)

What is missing: any computation of what a creation pass should earn forward. What the system does without it: T1's
forward judge holds each strategy only to limits frozen from the creation backtest, whose figures are all selected and
four of five in the judge's same-bar convention; in A7's gate the plain mean of them overstated forward Sharpe by
about +1.25.

**What the mechanism does that the check does not require:** it names, per strategy, WHICH state its expectation is
in (`no_figures`, `no_replay`, `prior_unfitted`, `measured`) so an absence is never read as a figure; it carries the
parts, the gap, Z and the prior on every reading, so any expectation can be recomputed from its record; it rescales
the replay's fixed sqrt(252) annualisation to the row's own interval; and it computes the R-CL-16 closed-form limit
at the expected mean as a shadow beside the frozen one.

## Classification

The expectation and its stop-out reading are RECORDED and read by no verdict: not a decision path. Two items WOULD be
decision-path and are parked for the sitting, not resolved:
- flipping `forward_judge.STOPOUT_BASIS` from `"frozen"` onto the EB_HC reading (the ruling says EB_HC is the
  stop-out basis *"built after R-L02-1's replay shadow has data"*; there is none yet);
- `PRIOR_MIN_CELLS = 30` (chosen a priori: the estate's 30-observation floor of CL-704, kept by CL-716, applied to
  cells), which reaches a decision only once the basis is flipped.

## Pre-mortem

Assume this failed in a month. (1) The replay shadow reached the loops but `paper_sharpe` stayed `None` on most rows
(refused or errored replays), so the prior never fits: the state reads `no_replay`/`prior_unfitted` and says so,
nothing silent. (2) The shipped estimator drifted from the gated one: pinned by the plant, which reproduces the gate's
EB_HC on its own worlds to 2e-6. (3) Hourly cells: the replay was compared unscaled. Pinned by
`test_replay_is_rescaled_to_the_rows_annualisation`. (4) Reading the 34 MB failures store each cycle slowed the
tester: a substring prefilter skips any line without `"paper_sharpe"`; measured 0.12 s on the live tree today.
(5) A mixed-interval prior: cells of different intervals pooled in one prior. Stated as a limit below.

## Research, graded

Not redone: A7's graded table (`research/R-L023-forward-expectation.md` §3: McLean & Pontiff 2016, Smith & Wallis
2009, Efron 2011, van Zwet & Gelman 2022, Buhlmann credibility, Harvey & Liu 2015, all A; Suhonen et al. 2017 and
Wiecki et al. 2016, B, the sellers named there). The source that argues the other way (Smith & Wallis on equal
weights) is carried: the estimator keeps the equal-weight mean and adds no fitted weights.

## Reconciliation

- **Code** (what runs): the forward judge reads frozen creation limits; no expectation exists. The judged row has
  carried `paper_replay` since be63db59, but the standing loops run a release, so no stored row has one yet.
- **Vault** (what was ruled): R-L02-3 (a): EB_HC, recorded, no creation gate, stop-out basis once the shadow has
  data.
- **Research** (what is known): the gate's EB_HC, with the prior fitted on every judged cell before selection.
- **Where they disagree, and why:** the ruling places EB_HC on the judged row; this build records it in the forward
  judge's verdicts instead, computed from fields the judged row already carries. Why: (i) the prior is a property of
  ALL judged cells at the time of reading, and Z is recomputed as cells accrue (A7 §6), so a value frozen on the row
  at judgement would carry the prior of that day, unfitted for months; (ii) `judge_survivor` is held by A3
  (F176) and its inputs are already on the row. **Provisional, surfaced with this build.** If he wants the figure
  frozen on the row as well, it is one call in `judge_survivor` once A3 releases.

## Measured on our stores (read only, the live tree, 2026-11-16)

- `data/trials/pit_replays.jsonl`: absent. The replay ledger has no row.
- `data/loop_state/bg_failures.jsonl`: 6,544 rows, 925 carry dev and holdout Sharpes, 0 carry a replay.
- `data/loop_state/bg_passes.jsonl`: 57 rows (newest 2026-10-29), 0 carry the performance block.
- `forward_expectation` over the live tree: 0 judged cells carry a replay, the prior is unfitted, and the 57 creation
  rows read `no_figures` (Counter `{'no_figures': 57}`).
- **So today every expectation is an honest absence.** The 57 existing passes will never carry one: their rows
  predate F09 and CL-721, and a replay of their selection window now would be a counted relook.

## Simulation leg

No figure, threshold or policy moves: the expectation is recorded and the stop-out basis is unchanged. The plant is
the simulation's link: `test_plant_shipped_estimator_reproduces_the_gated_eb_hc` runs A7's own `world` and
`candidates` (MAIN, seeds 101 and 739937, 4,000 cells) and asserts the shipped estimator equals the gated EB_HC to
2e-6. So the estimator that won is the one shipped, on the shipped path (walk-forward carried as dev and full history
as the bar-weighted pool, exactly as the gate built them). The scenarios the research covered (MAIN, SPARSE, NOBOUNCE,
DECAY) are the gate's; DECAY stays EB_HC's weak world, stated in A7's note.

## Break-test (seven items)

- Reused holdout: reads the holdout and replay figures the judge already recorded; nothing re-reads a window.
- Hindsight labels: none; no truth label exists on real data.
- Small N per cell: today N = 0; the floor names it and the state says it.
- Uncounted trials: none run here; the plant re-runs the gate's generator, not a new trial.
- Cost differences: the convention gap IS the fill-cost difference, measured per pass.
- A settled ruling it re-opens: none. R-F50-4's frozen basis stands until a sitting flips it; R-L02-2 stands (the
  replay is never forward evidence: it enters an expectation, not a sizing count).
- An existing module it duplicates: none (inventory above); `evidence_sizing` sizes on forward observations, and
  `drawdown_limit.quantile_loss_path` is reused, not copied.

## Agreement

**Agreement:** code, ruling and research agree on the estimator (the plant proves the shipped one is the gated one).
They DISAGREE on where the figure lives (the judged row versus the forward judge's verdicts) and on when the stop-out
basis flips (the ruling's "after the shadow has data" against a data count of zero today). Both are provisional and
surfaced; neither is resolved here.

## Limits

- One prior across intervals and families: a mixed pool. A per-interval prior is the obvious refinement once the
  shadow is bimodal or interval-dependent (A7 §8 names a mixture prior).
- The stop-out shadow uses the development window's sd and lag-1 autocorrelation with the expected mean, closed form
  only; the bootstrap half of R-CL-16 is resampled from returns whose mean is the backtest's, so it is not carried.
- None of this is checkable on T1 within a year (A7 §5).
