# R-CL1304 — purged k-fold and CPCV: research leg before the build (F300 / CL-1304, session A15, 2026-12-24)

Status: RESEARCH ONLY, no claim held (the build claim was refused under CL-692 at CR-20261224T215045Z-80, this
context having built F16). Base 755b31a5f. Committed so the reading survives the clear. Drill steps done
here: 3 (check what exists, partial) and 8 (research, partial). Route, differential, gap, classification,
pre-mortem, measurement, contract, plants, simulation, break-test: NOT YET, owed at the build.

## 1. What exists (drill step 3, partial)

`tools/capability_inventory.py --check`: `cpcv` finds only `research/walk_forward.py` (its own sentence);
`purge` and `embargo` each find 10 modules (among them `research/fold_refit.py`, `research/holdout.py`,
`research/holdout_discipline.py`, `research/selection_overfit.py`, `research/forward_edge_check.py`);
`combinatorial` finds `research/pbo.py` and `research/walk_forward.py`; `cross validation` none; `k-fold` four
`mc_` scripts only (per the row).

  * `adaptive_apex/research/walk_forward.py` lines 30-40: purge and embargo are defined as different things,
    neither defaulted silently; *"CPCV IS THE MORE RIGOROUS ALTERNATIVE AND IS NOT BUILT HERE"*, and
    `research/pbo.py`'s CSCV *"covers the combinatorial ground for the overfitting question specifically"*.
  * `adaptive_apex/research/pbo.py` lines 87-95: CSCV at S=16 (C(16,8) = 12,870 splits); warns S=4 is *"a coin
    toss dressed as a probability"* (chosen a priori there).
  * `adaptive_apex/health/benchmark.py` line 3513 names the gap: "purged k-fold / CPCV never designed into
    selection".
  * Earlier notes: `research/R-CL1269-split-reliability-and-holdout-design.md` line 255 marked Arian et al. 2024
    and AFML 2018 "NOT USED, not read"; `research/R-CL140-141-holdout-and-dominance.md` lines 200-210 carry the
    dependence objection to CSCV (splits share blocks of one return series; no p-value attached for that reason).

The seam for the build: purge/embargo arithmetic exists in `walk_forward.py` and `fold_refit.py`; the
combinatorial enumeration exists in `pbo.py`. A CPCV recorder should READ both, not copy them (break-test
item: an existing module it duplicates).

## 2. Sources, graded (A/B/C/E, addendum 411), from a research leg run 2026-12-24

Retrieval limits, stated: every PDF fetched came back unreadable; O'Reilly (AFML), ScienceDirect and SSRN
refused (403). **López de Prado's AFML ch. 7 and ch. 12 were NOT read**; the path count phi = k/N * C(N,k) is
checked only by arithmetic against S3 and S7, not quoted from him. **Arian, Norouzi Mobarekeh & Seco, KBS 2024
(doi 10.1016/j.knosys.2024.112477) was reached by search snippets only: NOT USED.** Bailey et al. quotes are
from our own store (`research/R-CL774-gate/sources.md` line 10), not re-fetched.

| Grade | # | Source | Depth | Verbatim | Supports | Scope |
|---|---|---|---|---|---|---|
| A | S1 (Machine Learning 109:1997-2028, 2020; stationary result agrees with Bergmeir et al. by its own account) | Cerqueira, Torgo, Mozetič, "Evaluating time series forecasting models", https://arxiv.org/html/1905.11744v1 | full | §4.2.1 "cross-validation procedures tend to under-estimate the error (i.e. are optimistic estimators)"; §4.2.2 on non-stationary series "CV is one of the worst estimator according to average rank"; §6 "out-of-sample applied in multiple testing periods (Rep-Holdout) is recommended" | **AGAINST** CV on non-stationary data; favours repeated order-preserving holdout | 62 real series, 949-3000 obs; synthetic 200 x 1000 MC; univariate forecast loss, not strategy selection; purged CV and CPCV NOT tested |
| C for the CPCV-vs-WF claim (one window, every agent lost money); E as a pre-registration candidate | S2 | Gort et al., "Deep RL for Cryptocurrency Trading", https://ar5iv.labs.arxiv.org/html/2209.05559 | full | "We perform the combinatorial cross-validation method with N=5 and k=2"; walk-forward "validates in one market situation, which can easily result in overfitting" | CPCV lower PBO (PPO 8.0% vs WF 17.5%, k-fold 7.9%) | 10 coins, 5-min bars, one test window 2022-05-01..06-27; CPCV-PPO -34.96%, WF -49.39%; slippage ignored; internal inconsistency (14 vs 10 submatrices) |
| C (unrefereed; sells nothing; uses CPCV, does not test it) | S3 | "Hopfield Networks for Asset Allocation", https://arxiv.org/html/2407.17645 | full | "10 training folds and 8 test folds, resulting in 36 back-test testing paths and 45 training combinations"; "For both the purging and embargoing periods we have set 21 days"; "possibly with small intersections among the testing paths" | a worked parameter set; concedes paths overlap | ETFs/stocks/commodities/FF, 15-50 y; mean and sd of path Sharpe, box plots; no costs; no purge sensitivity |
| C as evidence; authoritative only for its own defaults (open-source library, sells nothing) | S4 | skfolio `CombinatorialPurgedCV` and `optimal_folds_number`, https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html | spec | n_folds "Must be at least 3" (default 10); n_test_folds "Must be at least 2" (default 8); purged_size and embargo_size default 0 | defaults; purge/embargo must be set by the caller | no evidence of merit |
| NOT USED (snippets only) | S5 | Arian, Norouzi Mobarekeh, Seco, KBS 2024 | snippets | not quoted | (snippets: CPCV lower PBO, higher DSR; WF worst; purged k-fold ~ k-fold; synthetic Heston/Merton/drift-burst + S&P 500) | not leaned on |
| second-hand | S6 | arXiv 2512.12924 §2.2 | secondary | "Combinatorial Purged Cross-Validation shows superiority in mitigating over-fitting risks, though walk-forward remains the industry standard for realistic trading simulation" | restates S5 | not a measurement |
| C (blog by S2's authors) | S7 | Gort & Yang, Towards AI | secondary | walk-forward "Just one single scenario is tested, which is easily overfit"; "we take the embargo the same value as the purging" | restates the critique; phi[6,2] = 5 | book formula only as an image |
| A | S8 (our store only) | Bailey, Borwein, López de Prado, Zhu, "The Probability of Backtest Overfitting" (quotes in `research/R-CL774-gate/sources.md`) | our store | "this procedure does nothing to evaluate the correctness of a backtest" (s5.2); "it is quite likely that the researcher has used the 'hold-out' as part of the IS dataset" (s1) | CSCV scores the selection process; a fixed holdout is open to reuse | not re-verified this run |

## 3. Design parameters, each with its basis (R1)

  * **N, k:** seen N=10/k=8 (45 splits, 36 paths; S3, S4 defaults), N=5/k=2 (10 splits; S2); minimums N>=3,
    k>=2 (S4). No fetched source gives a principled rule: any choice at the build is CHOSEN A PRIORI with its
    reasoning, or derived from our own data (bars per group).
  * **Purge and embargo:** the only fetched value is 21 days for both, unexamined (S3); S7 sets embargo = purge
    for simplicity; S4 defaults both to 0. The AFML rule (purge = label horizon, embargo ~0.01T) was NOT
    retrieved: unsourced until the book is read. Our own definitions are `walk_forward.py`'s.
  * **Summary of the path distribution:** S3 reports mean and sd of path Sharpe; no fetched source uses a lower
    quantile. A recorder should keep every path's figure, not only a summary.
  * **Minimum observations per group:** no fetched source states one: unsourced.

## 4. Contrary evidence, and what it implies for the build (shaping only, nothing decided)

  * S1 (A) is the strongest evidence and it argues AGAINST CV on non-stationary series (optimistic), favouring
    repeated holdout. It did not test purged CV or CPCV. Implication: a CPCV distribution must be recorded
    BESIDE the walk-forward and holdout readings, never as a replacement, and must not decide a verdict without
    its own pre-registered gate and a ruling (the row's own wording agrees: "a ruling only if it is made to
    decide a verdict").
  * Paths are not independent (S3 concedes intersection; our R-CL140-141 records the same for CSCV): a path
    count is not a sample size, and no p-value or confidence statement may be read off the spread of paths.
  * Compute: C(N,k) fits per candidate (45 at 10/8), arithmetic, not measured; measure on our stores at the
    build.

## 5. Literature ask (rule of addendum 1833: ask rather than lean on abstracts)

Sent to amos-assistant for Hussain: full text of (1) López de Prado, *Advances in Financial Machine Learning*
(2018) ch. 7 and ch. 12; (2) Arian, Norouzi Mobarekeh & Seco, "Backtest overfitting in the machine learning
era", Knowledge-Based Systems 2024, doi 10.1016/j.knosys.2024.112477 (or SSRN 4778909); (3) a text-extractable
Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting"; (4) Bergmeir, Hyndman & Koo
2018, "A note on the validity of cross-validation for evaluating autoregressive time series prediction". The
build does not wait on them (a record-only recorder needs no figure from them); any parameter that would take
its basis from them is marked unsourced until they are read.

## 6. Legs, as they stand at this research step

Simulation leg, OWED at the build (planted run, tests/test_cl1304_cpcv_record.py, not yet written: a RED plant of a
candidate whose single holdout path passes while most CPCV paths fail, and its GREEN twin; no figure,
threshold or policy moves while the recorder decides nothing, so no `mc_` gate is owed unless a ruling makes
it decide).

**Agreement:** code (`walk_forward.py` names CPCV unbuilt; `benchmark.py` names the gap), vault (row CL-1304:
a single out-of-sample path cannot show how much of a pass is luck) and research (S2, S3, S8: one path is one
draw) agree that a distribution of out-of-sample results is missing; they DISAGREE on its worth, where the one
A-graded measurement (S1) finds CV optimistic on non-stationary series and favours repeated holdout. The
reconciled reading so far: record the path distribution beside the holdout and walk-forward readings, decide
nothing on it, and keep AFML's parameter rules unsourced until the book is read.
