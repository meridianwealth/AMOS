# R-CL1315 — a complexity penalty: what the judge's object costs in free parameters

F306-COMPLEXITY-PENALTY / CL-1315 (dispatched 2026-12-24 from batch B-2026-12-24a). Session A15,
worktree wt-A15, 2026-12-24, base 8bbf0398c. Build: `adaptive_apex/research/complexity_record.py`,
`scripts/complexity_profile.py`, the `complexity` block in `scripts/loop_background.py`
`judge_survivor`, tests `tests/test_cl1315_complexity_record.py`.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md` row CL-1315: *"Selection
carries no penalty for model complexity: the plateau door computes `parameter_count` and nothing
reads it"*, and *"Two candidates with the same score are not equally likely to be real when one has
twice the free parameters; without a penalty the hunt prefers whichever fit more."* Code:
`adaptive_apex/research/parameter_plateau.py` `evaluate` returns
`parameter_count=len({k for p in grid for k in p})`.

1. **Our own cached data.** The judged rows (`data/loop_state/bg_failures.jsonl`,
   `bg_passes.jsonl`, live tree, 7,220 rows, 1,209 first-read cells) answer part of it: see
   *Measured on our stores*.
2. **The failing thing's own docstring.** `parameter_plateau.py` says *"This never evaluates a
   parameter combination that was not pre-registered"* and *"Scores are supplied by the caller —
   this module runs no backtest, which is what keeps it from consuming trials."* It never claims to
   penalise complexity; the count is a report field.
3. **Provenance and its scope.** The judged candidate is not fitted: `run_specifications.candidate_for`
   (*"THE SPEC'S OWN VALUES WIN"*) returns the spec's or E15a convention's parameters, and
   `scripts/loop_background.py` sets `JUDGED_OBJECT = "station"` (*"the spec's averaged rule over
   the family's whole pre-registered grid"*, addendum 814). The verdict figure g2 is computed on
   `held` (line ~3431, `compute(held, effective_trials=g2_n, ...)`), the holdout, read once
   (CL-140 discipline).
4. **Who consumes the value.** Grep of `adaptive_apex/ scripts/ tools/` for `parameter_count`: only
   `scripts/calibration_run.py:250` prints it. On the station path the plateau is not run at all
   (`_sd.leave_one_bet_out` replaces it), so the count is never formed. **Confirmed: nothing reads it.**
5. **The store.** The judged row has no complexity field (fields listed from the newest row).
6. **The ledger.** No disposition on CL-1315; the row's own classification: *"a ruling only if a
   penalty is made to decide a verdict, since its size is a governance figure."*

**Half the claim survives, half does not.** "Nothing reads parameter_count" survives (step 4).
"The hunt prefers whichever fit more" does not: nothing in the judge fits — the object is
pre-registered and grid-averaged, the score is out-of-sample. **The row's lens citation is a
mis-citation (R4 (a), carried):** `data/health/protocol_lens.json` grades P6.1 FAILING because
*"HC.plants.doors AMBER on 2026-12-20: DEAD DOOR(S) ... ['regime_lag']"* — a dead regime-lag door,
not complexity. The FAILING grade is not evidence for this row.

## Differential

1. **Chosen — the count is formed and dropped, and parameters fixed before registration are
   counted by no trial.** Evidence: step 4; the registered grids (`research/data/R-CL1315/param_counts.txt`)
   decouple parameter count from grid size (abnormal_drop 3 parameters / 2 points / 1 axis;
   ma_cross 1 / 5 / 1), so the KC4 deflation, which counts grid points, does not scale with
   parameters. Nothing on the row says how complex the judged object was, so whether complexity
   costs anything can never be measured.
2. **Rejected — an in-sample noise-fit bias the judge carries.** Would require a fitted score.
   The judge's object is pre-registered and its score is a once-read holdout: Paulsen & Söhl's
   correction is for *"the in-sample Sharpe ratio ... obtained by optimizing over a k-dimensional
   parameter space"* (abstract). Separating evidence: `candidate_for`, `JUDGED_OBJECT`, `compute(held, ...)`.
3. **Rejected for now — a measured out-of-sample cost of complexity.** Would show as holdout
   Sharpe falling with parameter count. Measured: it does not beyond chance (family level ρ −0.17,
   p 0.23; cell level ρ +0.09). Power is limited (Simulation), so this rejects only a large cost.

## Gap (R3)

**Missing:** any record of the judged object's complexity — its parameter count, which parameters
the grid varied, which were fixed before registration, its axes after collinear collapse — and any
reader that measures whether complexity costs holdout performance. **Today, in its absence:**
`parameter_plateau.evaluate` forms the count on the candidate path and every caller drops it; on
the live station path it is never formed; a complexity penalty can only be asserted, never derived
from data, and a family's fixed parameters are invisible to every trial count.

## Classification

Not a decision path: the record and the reading gate nothing (`gates: False`; a stop-line test
fails if any code but the module and its script reads the block). No money, order, universe,
compliance, §51/§46.3 amendment, append-only rewrite or external send. Two new figures, both
labelling a reading, never a verdict: `ALPHA = 0.05` (chosen a priori: conventional, and R-CL-28's
simplicity-gate level) and `MIN_FAMILIES = 5` / `MIN_DISTINCT_COUNTS = 2` (chosen a priori: the
smallest family count at which a one-sided permutation test can reach 1/120 < ALPHA). **A penalty
that moves a verdict is NOT built** — by the row's own classification that is a governance figure,
and the evidence below does not support one. No ruling is self-resolved by this build.

## Pre-mortem

Assume this failed in a month. (a) A later session reads `complexity` into a door as a penalty
without a ruling — pinned by `test_twin_no_door_reads_the_block`. (b) The profile mixes rows built
under two conventions and reads a slope that is a grid change — the script splits recorded from
recomputed rows, and the reader refuses one family under two counts. (c) NO_COST_MEASURED is read
as "complexity is free" — it is a low-power reading (power ~0.2 at a quarter-sd cost per
parameter); the note and the module say so; R4 (c): absence of a measured cost is not a bound on it.
(d) Family identity confounds k (trend families are one-parameter) — the reading is at family
level and says so; it cannot separate k from family type, and does not claim to. (e) A record that
raises breaks the judge — wrapped, recorded as RAISED, tested by source pin.

## Research (graded)

| Grade | Source | Read | Used for |
|---|---|---|---|
| A | Paulsen, D. & Söhl, J. (2020), "Noise fit, estimation error and a Sharpe information criterion", *Quantitative Finance* 20(6); arXiv 1602.06186 v-of-2019-12-11 (local PDF sha256 2080bb2a273e20df, not committed) | full text | **decides scope**: abstract, *"When the in-sample Sharpe ratio is obtained by optimizing over a k-dimensional parameter space, it is a biased estimator for what can be expected on unseen data (out-of-sample)"*; §1, *"The thus optimized (in-sample) Sharpe ratio overestimates the Sharpe ratio that can be expected on unseen data"*; eq. (1), *"SRIC is an unbiased estimator of the out-of-sample Sharpe ratio"*. The k-penalty corrects a FITTED in-sample Sharpe; our verdict is an unfitted out-of-sample one |
| A | Arnott, R., Harvey, C.R. & Markowitz, H. (2019), "A Backtesting Protocol in the Era of Machine Learning", *J. Financial Data Science* 1(1):64-74 (local PDF e2136f113d01161f; authors disclose Research Affiliates roles; our notes grade it A and B, R-CL1131 carries that contradiction) | full text | **shapes**: p.72, *"If, however, a more elaborate machine learning model beats the linear regression model, it had better win by an economically significant amount before the switch to a more complex model is justified"* — a hurdle on SWITCHING between models for one task; and *"In out-of-sample testing, the model with the higher powers of X will often perform poorly"* — the cost shows OUT of sample, which is what `profile` measures. p.71, P6.1: *"Every new piece of information increases dimensionality and requires more data."* |
| A (argues the other way) | Kelly, B., Malamud, S. & Zhou, K. (2024), "The Virtue of Complexity in Return Prediction", *Journal of Finance* 79(1) (local PDF 19e8483df1e8bee7) | full text (abstract and introduction quoted) | abstract: *"Contrary to conventional wisdom, we theoretically prove that simple models severely understate return predictability compared to 'complex' models in which the number of parameters exceeds the number of observations."* Scope: ridge(less) regression with P > T; not rule-parameter grids. Reason not to impose a penalty a priori |
| A- (rebuttal, working paper) | Nagel, S. (2025), "Seemingly Virtuous Complexity in Return Prediction", BFI WP 2025-104 / NBER (local PDF bf5b10a42cfc0e87) | full text (abstract) | *"The strong performance of the RFF-based strategy thus stems not from its ability to extract predictive signals from the training data, but from the fact that a volatility-timed momentum strategy happened to perform well in historical data."* The opposing source's result is itself contested; neither side decides a rule-parameter question |
| D | Own measurement, `research/data/R-CL1315/` (live tree, 2026-12-24) | — | decides: no measured cost today, at the power stated |

Decided on A (Paulsen & Söhl's scope) and D; AHM shapes what to measure; KMZ/Nagel show the sign of
a complexity effect is contested, so a penalty imposed a priori would rest on neither side.

## Reconciliation

Code: the judge scores a pre-registered, grid-averaged object out of sample; the count is dropped.
Vault: the row asks for a penalty on "selection", and cites the protocol lens's P6.1 FAILING. Research:
the k-penalty corrects in-sample fitted Sharpe (Paulsen & Söhl); AHM's hurdle is out-of-sample
and comparative. **Why they disagree:** the row was written against a stale picture of selection —
an *assumption the code has since overturned*: addendum 814 made the judged object the grid average,
and the candidate was never fitted. The lens citation is a mis-read of a FAILING grade whose
reason is a dead regime-lag door. Reconciled picture: no in-sample penalty belongs on the verdict;
what is owed is the record and an out-of-sample measurement — AHM's test, run on our own book.

## Measured on our stores

"derived from data", live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, 2026-12-24:
- `research/data/R-CL1315/param_counts.txt` (`measure_param_counts.py`): 36 registered families,
  30 single; parameter count 1-4, axes 0-3, grid points 1-18, the three decoupled.
- `research/data/R-CL1315/holdout_by_k.json` (`measure_holdout_by_k.py`): 1,209 first-read cells;
  cell-level Spearman(k, holdout g2 Sharpe) +0.089; median per-bar holdout Sharpe by k:
  1 → −0.0048 (n 365), 2 → +0.0093 (230), 3 → +0.0027 (560), 4 → +0.0044 (54).
- `research/data/R-CL1315/profile_live_seed1315.json` and `_seed2026.json` (the shipped
  `scripts/complexity_profile.py`): recomputed source, 21 families, ρ −0.172, one-sided p 0.226
  (seed 1315) / 0.234 (seed 2026): **NO_COST_MEASURED**. Recorded source: no rows yet (INSUFFICIENT).
- Plants on HEAD 8bbf0398c: `research/data/R-CL1315/plants_on_head_8bbf0398c.txt` — 10 RED, the
  stop-line twin GREEN. On the build: 11/11.

## Simulation

The figures label a reading and move no verdict, so no `mc_` gate is owed for a decision path; the
reader's behaviour is simulated by the planted worlds and a power run.
**Simulation leg (planted run):** `tests/test_cl1315_complexity_record.py` (planted cost world →
COST_INDICATED; flat world → NO_COST_MEASURED at seeds 1315 and 2026; two-family pseudo-replication
→ INSUFFICIENT) and `research/data/R-CL1315/power_family_test.py` / `.json` on a book shaped like
today's (21 families, live k, between-family sd 0.0152): size 0.035 / 0.030 (seeds 1315 / 2026);
power 0.24 / 0.21 at 0.25 sd per parameter, 0.56 / 0.67 at 0.5 sd, 0.99 / 0.985 at 1 sd.
Scenario check against the research: AHM's out-of-sample complexity cost is the planted world;
Paulsen & Söhl's in-sample bias has no counterpart because the judge reads no in-sample score.

## Break-test before adopting

Reused holdout: the profile reads each cell's FIRST judged row only; it reads, never re-judges.
Hindsight labels: none. Small N per cell: the unit is the family (21), not the cell (1,209), and
the power is stated. Uncounted trials: the reading registers no trial and decides nothing; the
fixed parameters it names are exactly the uncounted degrees of freedom, now visible. Cost
differences: none, g2 is net of registry cost already. A settled ruling it re-opens: none — F12's
station (addendum 814) and R-CL-28's simplicity gate stand; the scalar `not_applicable` is R-CL-27's
ruled state, outside this row. An existing module it duplicates: none — `capability_inventory
--check` "complexity penalty" and "parameter_count": no match; `simplicity_gate.py` is the multi
1/N gate; `regime_fit.hannan_quinn` is an HMM criterion; `health/honesty.py` H62 is code complexity.

**Agreement:** the three legs agree that the judged verdict carries no in-sample fit to penalise
(code: pre-registered grid-averaged object on a once-read holdout; research: the k-penalty is an
in-sample correction; data: no out-of-sample cost measured) and that the count must be recorded and
read. **They disagree** on whether complexity costs out of sample at all (AHM yes, KMZ no, Nagel
contests KMZ), and our data cannot settle a small cost (power ~0.2 at a quarter-sd): so the build
records and measures, and any penalty that moves a verdict waits for a COST_INDICATED reading and
a ruling.
