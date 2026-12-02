# R-CL774 graded sources (the research leg's return, session A10, 2026-12-02)

Grades on addendum 411's scale. Quotes as the leg fetched them. Not reached: Masters 2018/2020, Aronson 2006, Hansen 2005, López de Prado AFML ch. 7/11.

## Q1: can a timing permutation detect a holdout leak?

| Grade | Source | Quote (location) | Scope |
|---|---|---|---|
| A | White 2000, Econometrica 68(5) | "Data snooping occurs when a given set of data is used more than once for purposes of inference or model selection." (abstract, p.1097); "we also assume that a method for generating a collection of l model specifications has been specified" (s3, p.1109) | valid only over the full known search; detects nothing about which data the selection read |
| A | Bailey, Borwein, López de Prado and Zhu, The Probability of Backtest Overfitting | "we refer to overfitting in relation to the strategy selection process, not a strategy" (s2.1); "this procedure does nothing to evaluate the correctness of a backtest" (s5.2); "it is quite likely that the researcher has used the 'hold-out' as part of the IS dataset" (s1) | CSCV scores the grid; a holdout-informed pick outside the recorded trials is invisible (agrees with R-F01's bit-identical PBO) |
| A | Kaufman, Rosset and Perlich, Leakage in Data Mining (KDD 2011) | "Exploratory data analysis (EDA) can be a powerful tool for identifying leakage." (s5); "A brute-force solution to this task is often infeasible." (s5); a time-based separation "is physically impossible to circumvent" (s4.2) | feature leakage; avoidance primary, detection incomplete |
| A | Kapoor and Narayanan 2023, Patterns (authors' page only) | "We find 41 papers from 30 fields where errors have been found, collectively affecting 648 papers." | remedy is procedural; full text not read |
| A | Bailey, Borwein, López de Prado and Zhu 2014, Pseudo-Mathematics (Notices AMS) | "Because the hold-out method does not take into account the number of trials attempted before selecting a model, it cannot assess the representativeness of a backtest." (s2) | no detector of a holdout used in selection |
| E | bioLeak, arXiv 2604.10965 (preprint) | "the permutation-gap test detects prediction-label association rather than leakage specifically." (s6.2); "Look-ahead leakage is largely undetectable at s = 0." (s6.3) | the one permutation-as-leak-diagnostic found; argues it is not leak-specific |
| C | neurotrader888/mcpt (code) | the optimiser re-run inside each permutation: `_, best_perm_pf = optimize_donchian(train_perm)` | practice only |
| C | Malizzi, The P-Test (newsletter) | "The optimizer itself is part of the problem. You must allow it to search again." | anecdote |

Against the estate's own D: `research/R-F01-selection-overfit.md` measured +1.326 sd and says why: "the leaked pick's edge lives in the holdout, so its development-window timing is ordinary and the permutation correctly reports no timing information where the honest pick looks skilled." No external source replicates a permutation statistic as a leak detector.

## Q2: MinTRL-sized held-out window

| Grade | Source | Quote (location) | Scope |
|---|---|---|---|
| A | Bailey and López de Prado 2012, The Sharpe Ratio Efficient Frontier, J. of Risk 15(2) | "How long should a track record be in order to have statistical confidence that its Sharpe ratio is above a given threshold?" (s4, p.11); "a 2.73 years track record is required for an annualized Sharpe of 2 to be considered greater than 1 at a 95% confidence level." (s5); MinTRL = 1 + [1 - g3 SR + (g4 - 1)/4 SR^2] (Z/(SR - SR*))^2 (eq. 13, Appendix A.3 code) | ex post on an OBSERVED SR; s5 sizes only at hypothetical SRs; infinite when SR <= SR*; never says "out-of-sample" |
| A | Bailey and López de Prado 2014, The Deflated Sharpe Ratio | "The more times we apply holdout, the more likely an invalid strategy will pass the test" | re-reading cost; no size |
| A | Dwork et al. 2015, The reusable holdout (arXiv 1506.02629v2) | "in practice the holdout dataset is rarely used only once." (s1); tolerance "scales as 1/sqrt(n)" (s4.1) | iid; budgeted reuse; no fraction |
| A | Harvey and Liu 2015, Backtesting, JPM | "In holding out some data, researchers increase the chance of missing true discoveries for the shortened in-sample data." (p.17) | argues against a historical holdout; no size |
| A | Arnott, Harvey and Markowitz 2019, JFDS | "the only true out of sample is the live trading experience." (4a); "The sample should never change after the research begins." (3a) | against a sample redefined after research begins |
| A (second-hand) | PBO paper s1 | "hold-out should not be applied to an analysis with less than 1,000 observations" | a floor, citation not checked |
| A (preprint read) | Cerqueira, Torgo and Mozetič, arXiv 1905.11744 | "the most accurate estimates are produced by out-of-sample methods that preserve the temporal order of observations." (abstract); 70/30 by design (s3.4.2) | ARGUES THE OTHER WAY: a fixed time-ordered split is adequate; forecasting, not rule selection |

Disagreements: holdout worth having (Bailey, Harvey and Liu: no / Cerqueira: yes); re-reads (Dwork: budgeted yes / Arnott et al., DSR: each is a trial); detect or prevent (all read sources: prevent); MinTRL as an a priori window (paper illustrates it at hypothetical SRs, never sets it out as a method).
