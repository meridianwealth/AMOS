# REPORT G5 — attribution check against the papers' own text

Papers read: w25398.txt (GKX), w30217.txt (KMZ), "Machine Learning vs. Economic Restrictions_ Evidence from St.txt" (ACM, in full), ssrn-3517595.txt (LdP slides, in full). Page refs are the page numbers printed in each file. Quotes verbatim (ligatures normalised).

## 1. w25398 — Gu, Kelly, Xiu, "Empirical Asset Pricing via Machine Learning"

Citation: Shihao Gu, Bryan Kelly, Dacheng Xiu, Empirical Asset Pricing via Machine Learning, NBER WP 25398, Dec 2018, rev. Sept 2019. Published RFS 33(5), 2223-2273 (2020) (per ACM ref list p.2618).

(a) "trees and neural nets double the performance of regression strategies; gains from nonlinear interactions" — PARTLY ACCURATE.
- Abstract p.1: "in some cases doubling the performance of leading regression-based strategies ... trace their predictive gains to allowance of nonlinear predictor interactions". Interactions half accurate (p.5: GLM with splines "but with no predictor interactions ... fails to robustly outperform the linear specification").
- "Double" holds for NNs only. Table 7 p.42: VW 10-1 Sharpe 0.61 OLS-3, 1.35 NN4 (not NN3), 0.98 RF, 0.81 GBRT. Trees: "improvements are at best marginally significant" (p.29); NN over trees "not statistically significant" (p.29); Bonferroni: "neural networks become only marginally significant over penalized linear models" (p.30).
- Numbers: monthly R2oos 0.16% OLS-3, 0.40% NN3, 0.33-0.34% RF/GBRT (Table 1 p.26); EW NN4 Sharpe 2.45, 1.69 ex-microcaps (Table A.10, p.41); S&P timing 0.77 vs 0.51 (p.5).

(b) Negative use "ML finds structure that may not survive costs in a small universe" — NOT ADDRESSED; the paper leans the other way.
- No transaction-cost analysis. Only mention p.41: "value-weight portfolios are less sensitive to trading cost considerations". Turnover "consistently between 110% and 130% per month" (p.44), unpriced.
- Liquidity: "especially successful among large stocks, with R2oos ranging from 0.52% to 0.70% ... reassurance that machine learning is not merely picking up small scale inefficiencies driven by illiquidity" (p.28); "most valuable for forecasting larger and more liquid stock returns" (p.45). The cost/microcap case is ACM's, not GKX's.
- Small universe not addressed: "nearly 30,000 individual stocks over 60 years" (p.4); fn 28 p.24: "using a larger sample helps avoid overfitting by increasing the ratio of observation count to parameter count".

Own limits/data: CRSP 1957-2016 monthly, ~6,200 stocks/month, 920 covariates (p.24); train 1957-74, validate 1975-86, test 1987-2016; refit yearly; "we do not use cross-validation in order to maintain the temporal ordering" (fn 32 p.25). "Shallow learning outperforms deeper learning ... likely an artifact of the relatively small amount of data and tiny signal-to-noise ratio" (p.5); "these improved predictions are only measurements" (p.7); R2 vs zero forecast, ~3% inflation vs historical mean (fn 34 p.28). No costs, no shorting constraints.

Breaks for AMOS: cross-sectional ranking across thousands of names — no cross-section with tens of instruments; 3,300 daily bars (~13 yrs) vs millions of stock-months for 0.4%/mo R2. Long-only: headline is long-short; Fig 9 p.44 "the short side of all portfolios is essentially flat in the post-2000 sample" — long leg carried recent gains, no long-only Sharpe reported. Costs: 110-130%/mo turnover at 11 bps rt is ~1.3-1.4%/yr vs 2.3%/mo gross (survivable); at crypto 80 bps/side ~19-21%/yr (not). Crypto/fx not studied; predictors equity-specific.

Critiques: ACM 2023 (below) https://dl.acm.org/doi/10.1287/mnsc.2022.4449 ; Tidy Finance replication https://blog.tidy-finance.org/posts/gu-kelly-xiu-replication/ ; "Role of Research Design Choices" https://www.researchgate.net/publication/397383497 ; Lommers et al. https://arxiv.org/abs/2103.00366

Should have used: the five planted-noise placebo characteristics that "appear among the least informative" (p.33, Fig A.3); Diebold-Mariano pairwise tests with Bonferroni (Table 3 p.29).

## 2. w30217 — Kelly, Malamud, Zhou, "The Virtue of Complexity in Return Prediction"

Citation: NBER WP 30217, July 2022 rev. Oct 2022; Journal of Finance 79(1), 459-503 (2024).

(a) "models with more parameters than observations predict returns better; simple models understate predictability" — PARTLY ACCURATE.
- Abstract p.1: "simple models severely understate return predictability compared to 'complex' models in which the number of parameters exceeds the number of observations" — accurate.
- "Predict better" slips: "the out-of-sample predictive R2 is substantially negative for the vast majority of models" (p.5); "A market timer can generate significant economic profits even when the predictive R2 is negative" (p.4). The claim is timing Sharpe under optimal shrinkage: Theorem 7 p.34, "with the optimal amount of shrinkage z*, the Sharpe ratio ... strictly monotone increasing and concave in q", conditioned on "signals are sufficiently mixed ... and tr(Psi12 Psi21) = o(P)".
- Numbers: SR improvement "roughly 0.47 per annum with t-statistics near 3.0" (p.5); IR ~0.3, alpha t 2.6-2.9 (T=12), IR ~0.25 for T=60/120 (p.42); P to 12,000 on T=12. Table 1 p.47: nonlinear c=1000 z=10^3 R2 0.6%, SR 0.47, IR 0.31; the shrunk linear kitchen sink SR 0.46, IR 0.33 — complex beats shrunk linear by 0.01 Sharpe; the claimed advantage is IR 0.26 (t=2.5) vs that linear model and tails ("worst month was a loss of 1.23 standard deviations" p.48).

(b) "strongest case FOR ML hunting, then set aside" — fair; caveat: single-asset timing only ("we focus on a single risky asset ... isolated to the time-series dimension" p.2; cross-section is "future work" p.55).

Own limits/data: CRSP VW index monthly 1926-2020, 15 Goyal-Welch predictors, vol-standardised, rolling T=12/60/120, RFF gamma=2, 1,000 draws (pp.37-40). Theory linear-in-features, asymptotic T to infinity with P/T to c; "Our results are not a license to add arbitrary predictors" (p.54); RFF "cannot learn the true function" (fn 33 p.38); "Average returns in the second sample are about half as large as the first" (p.52); TSMOM resemblance flagged and tested in Appendix G (p.53). No costs; leverage is the norm of beta (fn 37 p.43).

Breaks for AMOS: closest in form (one asset, timing, "long-only at heart" p.43) but the mechanism is contested as a 12-month-window artefact; Kelly-Malamud 2025 concede gains "do not scale" to long windows; at 3,300 daily bars shrunk linear matches. No position cap (only CT non-negativity, fn 38 p.44: SR 0.47 to 0.54). Daily turnover unmeasured. Crypto/fx not studied.

Critiques: Nagel 2025 NBER 34104 — the forecast "becomes a weighted average of the T training sample returns", a volatility-timed momentum strategy; on synthetic reversal data it still produces momentum and "performs poorly" https://www.nber.org/papers/w34104 ; Buncic 2025 — zero intercept plus aggregation scheme; linear with intercept gives Sharpe "up to 40% larger" https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5239006 ; Cartea-Jin-Shi 2025 — feature noise yields a finite optimal complexity https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5202064 ; Cartea-Shi "Mechanical Virtue of RFF" https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5930257 ; Kelly-Malamud 2025 reply https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5346842 ; replications https://github.com/rrikrv/voc-replication and https://github.com/zivmi/voc_reproduction

Should have used: the Appendix G alpha-vs-TSMOM test as the "is it just momentum?" check; Table 1's 0.01-Sharpe gap as the number that decides whether complexity earns its keep.

## 3. Avramov, Cheng, Metzker (2023), "Machine Learning vs. Economic Restrictions"

Citation: Management Science 69(5), 2587-2619, May 2023, doi 10.1287/mnsc.2022.4449 (received Apr 2021, accepted Sept 2021, online June 2022).

(a) "deep-learning profits live in microcaps, distressed stocks and high-volatility states and die under reasonable costs; excluding them attenuates profitability" — ACCURATE on microcaps/distress/attenuation; PARTLY on "high-volatility states" and "die under costs".
- Abstract p.2587: "extract profitability from difficult-to-arbitrage stocks and during high limits-to-arbitrage market states. In particular, excluding microcaps, distressed stocks, or episodes of high market volatility considerably attenuates profitability."
- Numbers: GKX VW 1.56%/mo, FF6 0.92%; ex-microcaps FF6 "a statistically insignificant 0.31% per month" (p.2593); FF6 "66% (71%, 48%) lower ... 53% (77%, 75%) lower ... 78% (69%, 94%) lower" for GKX (CPZ, CA) (p.2588); "None of the deep learning methods generates significant value-weighted FF6-adjusted returns at the 5% level after excluding distressed firms" (p.2588); low VIX "insignificant at 0.22% ... increases dramatically to 1.66%" (p.2588).
- High-vol holds for GKX/CPZ only; IPCA/CA "could even outperform in low limits-to-arbitrage market states" (p.2588).
- Costs: break-even "0.94% (1.12%, 0.53%, 0.48%) ... full sample and 0.36% (0.34%, 0.54%, 0.26%) ... excluding microcaps" vs estimated "0.5% to 0.67%" — "mostly below or approximately the same ... would make it difficult for most machine learning signals to leave alpha on the table" (pp.2601-02); caveat: "do not imply that machine learning-based trading strategies are unprofitable for all traders" (p.2602). Turnover GKX 87-98%/mo, CPZ 163-168%, IPCA 113-119%, CA 148-157% (p.2601).
- Omitted by me: linear IPCA survives all restrictions, "0.43% and 0.61% per month" (p.2599); the long leg carries alpha, "0.77% per month, whereas ... short leg ... insignificant -0.15%" (p.2593); industry-relative restores "0.34% per month (t statistic = 3.32)" ex-microcaps (p.2614); post-2001 still works (p.2609); downgrade exclusion "is not a real-time trading strategy, as we look ahead" (p.2593).

(b) "ML-hunted edges will not survive the estate's costs and universe" — OVER-EXTENDED. The mechanism is a microcap/distressed/short-leg corner of a 5,000-8,000-name US cross-section; our universe has no such corner; the long-leg and post-2001 findings favour us. What transfers is alpha divided by turnover, not the verdict.

Own limits/data: US stocks, 920 predictors, OOS 1987-2017 monthly, 21,882 stocks, 5,117-7,877/mo (p.2591); CPZ 1967-2016; KNS daily, OOS 2005-17 (p.2603). "we do not aim to identify the best method" (p.2588, fn 24); NMV costs "discard the price impact ... underestimate" for large traders and "overestimate" for sophisticated ones (fn 29 p.2617); Brandt cost model T_t 2.6 to 1 (p.2602); asks for "external validity ... different universes of stocks, markets, asset classes, and sample periods" (p.2615).

Breaks for AMOS: a composition effect with nothing to exclude in tens of liquid names; long-only helps (protocol point 6); daily rebalancing raises turnover above the monthly 87-98%; at 11 bps rt the hurdle is far below the paper's 0.5-0.67%; at 160 bps it binds hard.

Critiques: Chen-Pelger-Zhu 2023 keep "a high annual Sharpe ratio of the SDF portfolio at 1.73 after removing 40% of the smallest stocks" (quoted by ACM p.2590) https://pubsonline.informs.org/doi/abs/10.1287/mnsc.2023.4695 ; Cong et al. AlphaPortfolio https://acfr.aut.ac.nz/__data/assets/pdf_file/0008/573128/AlphaPortfolio-updated.pdf ; cost-aware ML ex-microcaps https://iksa.or.kr/file/download/9320 ; Esakia 2026 http://wp.lancs.ac.uk/fofi2026/files/2026/03/FoFI-2026-012-Mikheil-Esakia.pdf

Should have used: the six-point protocol (p.2590): "(1) constructing value-weighted portfolios after excluding difficult-to-arbitrage stocks, (2) considering portfolio turnover and the corresponding transaction costs, (3) ensuring that the proposed tangency portfolio mitigates extreme long-short positions, (4) excluding high limits-to-arbitrage market states, (5) emphasizing performance over recent years, and (6) focusing on long positions"; break-even cost = alpha / turnover (fn 28 p.2617).

## 4. ssrn-3517595 — López de Prado, "Clustered Feature Importance" (slides)

Citation: Marcos López de Prado, Clustered Feature Importance, presentation slides for "Advances in Financial Machine Learning", Cornell ORIE 5256; SSRN 3517595; "© 2017-2020 by True Positive Technologies, LP" (slide 35). 35 slides; no date, venue or review beyond the SSRN posting. The method is published in Machine Learning for Asset Managers (2020) ch.6 — not read.

(a) "MDI/MDA suffer substitution effects; cluster features first, then measure importance" — PARTLY ACCURATE.
- MDA accurate, slide 20: "When two important features share information, shuffling one may not result in a material reduction in model performance – MDA may wrongly dismiss one or both as uninformed"; same slide: "Typically MDA is more robust to substitution effects than p-values ... however this is a potential vulnerability."
- MDI is NOT in this file (the string is absent); the slides cover p-values and MDA only. The MDI claim is from the AFML book ch.8 / MLAM ch.6, not read.
- Cluster-first accurate: slide 25 single-linkage on d = sqrt(0.5(1-rho)); slide 31 on a variation-of-information matrix; slides 26/32 "Instead of shuffling each variable individually, we shuffle together all variables within a cluster".
- Evidence: two synthetic sets, "1,000 binary labels that can be clearly separated as a function of two informed features, I_0 and I_1" plus 2 redundant and 2 noise features (slides 22, 28). No financial data, no OOS returns test. Slide 20 caption has a typo ("X1 is undermined by X1").

(b) "any feature-importance hunter must cluster first" — supported in intent; the slides show one failure mode on a 6-feature toy and call clustering "One possibility is to shuffle together all features with mutual information" (slide 20). "Must" is mine.

Own limits: none stated. Conditions carried: "In the event that X exhibits serial dependence and y is formed on overlapping periods, the train set must be purged and embargoed (see CPCV)" (slide 17); "The patterns identified by feature analysts do not imply causation" (slide 4); cluster count "optimal" by an unstated criterion (slides 25, 31). Also: "Backtesting is not a research tool. It is a validation tool" (slide 5); base-rate example "at least 86% of the discoveries are false" (slide 11).

Breaks for AMOS: asset-agnostic in form. Binding: purge/embargo on multi-day daily labels; wide across-fold MDA variance at 3,300 bars; trivial or unstable clusters with few features; it identifies variables and says nothing about cost survival.

Critiques: Hooker-Mentch-Zhou 2021 (permute-and-predict extrapolates under correlation; condition-and-relearn instead; clustered MDA still permutes a cluster independently of other clusters) https://link.springer.com/article/10.1007/s11222-021-10057-z ; Man & Chan 2020 (financial RF): "We find LIME and SHAP to be more stable than MDA" but all three "predictive performances do not differ significantly" https://arxiv.org/abs/2005.12483 ; Benard et al. 2021 MDA inconsistency under dependence https://arxiv.org/pdf/2102.13347 ; Chamma et al. 2023 conditional permutation https://arxiv.org/pdf/2309.07593

Should have used: slide 17 purge/embargo and slide 19 CPCV as hard preconditions on any importance computed over overlapping daily labels; the across-fold MDA t-value (slide 16) as the reportable statistic.

## Cross-cutting
1. The chain GKX -> KMZ -> ACM is inconsistent as attributed: GKX's gains are in large liquid stocks; ACM's attenuation is a microcap/distress composition effect; KMZ is a 12-month-window timing result now attributed by Nagel to mechanical momentum. None tested a small liquid universe on daily bars long-only; the one that mentions long-only (ACM) finds the alpha in the long leg.
2. Wrong or loose numbers: "trees double" (0.81-0.98 vs 0.61; NN4 1.35); "predict better" (KMZ R2 negative); "die under costs" (break-even approx cost, with caveat); "MDI" (absent from the slides).
3. Not addressed by any of the four: crypto, fx, no-leverage, 11-bps costs, tens-of-instrument universes, 3,300-bar windows.
