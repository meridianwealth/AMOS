# REPORT G6 - Neely 1999 comment; Neely & Weller 2011 survey; Arnott, Harvey & Markowitz 2019

Read in full from the extracted text files in this folder. Page references are the page numbers printed in the text (Neely comment: its own 1-16; Neely-Weller: its own 1-39; Arnott et al.: journal pages 64-74). Exhibit 2 of the Arnott paper was extracted with a glyph offset; I decoded it (shift +29) before quoting it.

---

## 1. ssrn-189488 - Neely (1999), comment on Allen & Karjalainen

**Citation (from the text).** Christopher J. Neely, "Using Genetic Algorithms to Find Technical Trading Rules: A Comment on Risk Adjustment", Federal Reserve Bank of St. Louis, Research Department. "Original Version: September 16, 1999 / Current Version: October 27, 1999." Working paper (SSRN 189488; St. Louis Fed WP 1999-015). Published later as Neely (2003), "Risk-adjusted, ex ante, optimal technical trading rules in equity markets", International Review of Economics and Finance 12, 69-87 - same conclusion.

**The paper it comments on:** Allen & Karjalainen (1999), JFE 51, 245-271.

### Attributions

| Claim | Verdict | Evidence |
|---|---|---|
| "genetically evolved trading rules show forecasting ability but not risk-adjusted excess returns net of costs" | **ACCURATE** | Abstract, p.1: "no evidence that the returns to these rules were higher than buy-and-hold returns but some evidence that the rules had predictive ability." And: "there is no evidence that the rules significantly outperform the buy-and-hold strategy on a risk-adjusted basis." Predictive content formalised p.10: "22 of the 25 available beta1 coefficients are positive and 14 of those are significant at the 5 percent level." |
| used to say "evolved rules predict but do not profit" | **ACCURATE, with two qualifications I did not carry** | (i) "Do not profit" means *do not beat buy-and-hold net of a 0.25% one-way cost*, and the rules trained on X* came close: Conclusion p.10, "Rules trained on X* measures had the best risk-adjusted performance by all the measures, approximately equaling the buy-and-hold return performance." Sharpe 0.12 vs 0.13 (p.8). (ii) **Cost is the binding term, not prediction**: p.8, "Almost all the X* statistics would have been positive though, if transactions costs had not been netted out." The paper's own line, p.10: "profitability is not necessary for a rule to have predictive content." |

**Numbers I cited:** none. Numbers the paper actually states: one-way cost 0.25% (AK also ran 0.1% and 0.5%; the comment reports only 0.25%, p.4); rules "long in the market about 50 percent of the time and traded 7.7 times a year" (p.5); mean Sharpe of GP rules "about 0.02, lower than the average 0.13" for buy-and-hold (p.6; B&H 0.06 over the full 1929-95, fn 10); Sharpe-trained rules spent 24% of time long (p.7); Cumby-Modest: 22/25 betas positive, 14 significant at 5% (p.10); ARIMA rules "even less successful than the rules constructed by genetic programming" (p.9).

### Paper's own data, assumptions, limitations

- **Data:** daily S&P 500 index, 1929-1995, **excluding dividends**; 30-day T-bill for the cash leg. Ten overlapping 7-year in-sample periods (5 years training + 2 years selection), out-of-sample to 1995 (p.3). 10 rules per in-sample period; only rules with positive in-sample excess return are kept.
- **Position set is long-or-cash only** - z_t in {0,1} (eq. 1-2, p.4, p.6). This is a long/flat, no-shorting design.
- **Stated limitations:** index excludes dividends, which flatters a dynamic rule (fn 1, p.1); "some predictability may be due to spurious autocorrelation" (p.1); no slippage (p.10); GP "is inherently stochastic" so results do not exactly replicate (fn 7, p.5); interest-rate convention differs from AK by <=0.5% (p.3); "risk is difficult to measure and any risk adjustment is subject to criticism" (p.10); "even positive X* results may be consistent with the EMH in the presence of a time-varying risk premium" (p.8); leveraging a higher-Sharpe rule up to B&H return "would have to know-or predict-the ex post moments" (fn 9, Ready 1998); "dynamic strategies are at an inherent disadvantage, as the market return will, on average, exceed the riskless return" (fn 11). For 1949-55 no rule passed the in-sample screen at all - reported as a result, not hidden (Table 2).

### Where it breaks / does not transfer to AMOS

- **Transfers better than most papers in this set:** daily bars, long/flat, no leverage, single instrument, a fixed train/select/test split - the design is close to ours.
- **Cost:** 25 bps per position change vs our ~11 bps round trip; at 7.7 trades/yr their drag was ~385 bps/yr. Our drag per trade is lower, but a crypto rule trading more often faces the same arithmetic. The paper's own finding - X* positive gross, negative net - says the screen must be run net.
- **Window:** their training window is 5y + 2y, about 1,760 daily bars; ours is 3,300. Their OOS is 15-60 years. Nothing in the paper supports reading a 3,300-bar backtest as evidence; the predictive-content result emerged over 25 rule-sets and decades.
- **Benchmark:** the whole test is *relative to buy-and-hold*. In crypto, B&H drift is enormous, so a long/flat rule faces fn 11's "inherent disadvantage" in extreme form; "beats B&H" and "has positive expected net return" are different claims and the paper treats them as different.
- **Fitness criterion changes the rule found:** excess-return fitness gave 50% long, Sharpe fitness 24% long, X* fitness 45% long with no degenerate rules (Tables 2-4). A hunt that scores on one criterion is searching a different space than one that scores on another.

### Replications / critiques (web)

- Neely (2003) published version, same conclusion: no risk-adjusted outperformance. https://www.sciencedirect.com/science/article/abs/pii/S1059056002001296
- Wang (2000), S&P 500 futures: GP cannot find rules that beat B&H (cited in later GP literature). Summary of the pattern: https://link.springer.com/chapter/10.1007/978-0-387-76682-9_5
- Papers claiming GP *can* beat B&H with modified fitness or lower frequency - Becker & Seshadri (2003) https://www.researchgate.net/publication/220881662 ; Lohpetch & Corne (2010) https://link.springer.com/chapter/10.1007/978-3-642-12242-2_18 . These do not apply a multiple-testing correction across the rule populations, which is the exact gap Neely's comment does not close either (it uses OOS, not Reality Check/SPA).
- Neely & Weller (2003), JIMF 22, 223-237: GP rules on half-hourly FX, 1996 - "no evidence of positive excess returns" once costs and normal trading hours are imposed (cited in the survey, p.10).
- Original: Allen & Karjalainen SSRN https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6996

### What we should have used and did not

The paper separates **predictive content** (Cumby-Modest regression of next-day excess return on the signal, eq. 5) from **profitability** (excess over B&H, Sharpe, X*, Jensen's alpha). Our judge collapses these into one verdict; a "predicts but does not pay net of cost" state is a distinct, informative outcome and the paper's own headline. The X* statistic (eq. 3) is a risk adjustment built for a long/flat rule under a constant premium - directly our shape - and we did not use it.

---

## 2. Technical Analysis in the Foreign Exchange Market - Neely & Weller (2011)

**Citation (from the text).** Christopher J. Neely and Paul A. Weller, "Technical Analysis in the Foreign Exchange Market", Federal Reserve Bank of St. Louis Working Paper 2011-001B, January 2011, revised July 2011 (text dated July 24, 2011). "Prepared for Wiley's Handbook of Exchange Rates" (appeared as ch. 12, Handbook of Exchange Rates, Wiley 2012). It is a **survey**; its only new numbers are Table III (an illustration of LeBaron 1999 / Neely 2002) and Figure 3.

### Attributions

| Claim | Verdict | Evidence |
|---|---|---|
| "technical trading in FX was profitable in the 1970s-80s and has decayed since" | **PARTLY ACCURATE** - true for simple rules on major dollar rates; the paper says the opposite for complex rules and emerging-market currencies | Abstract: "simple technical trading rules on dollar exchange rates provided 15 years of positive, risk-adjusted returns during the 1970s and 80s before those returns were extinguished. More recently, more complex and less studied rules have produced more modest returns for a similar length of time." p.14: "traditional MA and filter rules had become unprofitable by the early 1990s." p.14: "more complex and less well-known rules retained substantial profitability." p.13: "major currencies no longer trend reliably but markets in newly trading currencies appear to display some profit opportunities." Conclusion p.23: "returns to more complex or sophisticated rules have persisted." |
| "GP rules found profit out of sample 1981-95" | **ACCURATE as a citation**, but it is the survey reporting Neely, Weller & Dittmar (1997), not a finding of this paper | p.12: "Neely, Weller and Dittmar (1997) use genetic programming to identify optimal rules for six exchange rates and find evidence of significant profitability for the out-of-sample period 1981 to 1995." |
| used as "the FX exception" | **PARTLY ACCURATE** | The exception is stated, p.2: "Park and Irwin (2007) conclude that technical analysis is profitable in foreign exchange and commodity futures markets but not in stock markets." But the paper's own account is that the exception, for the simple rules everyone tests, **closed around 1990**, and that what survives is in complex rules and EM currencies. Also: the survey's rules are **long-short by construction**, p.7: "The trading signals, zt, properly permit both long positions (i.e., zt = 1) and short positions (i.e., zt = -1) in the foreign currency." |
| used as "a currency-momentum prior" | **PARTLY ACCURATE / loosely addressed** | The paper is about technical trading rules on individual rates, not cross-sectional currency momentum (Menkhoff et al. 2012 is not cited). The one momentum result it cites is Okunev & White (2003), p.13: "excess returns of 45 to 60 basis points per month over the period 1980 to 2000" - with fn 9: "The returns were not adjusted for transaction costs." It does give a behavioural basis for trending (DHS 1998, Hong-Stein 1999, Friesen-Weller-Dunham 2009, p.19-20). |

**Numbers I cited:** "1970s-80s", "1981-95" - both in the paper as above. Numbers the paper actually states that I did not use: Levich & Thomas 1976-1990 "average excess returns of 8.1% per annum across six filters for the JPY" (p.9); Table III, MA(1,150) 1979-1992 gross 6.97% (DEM) / 8.35% (JPY), falling to 2.07% / 3.53% when intervention days are removed; Sharpe 0.59 / 0.76; 7.08 / 4.94 trades per year. **Cost ladder (p.8):** Frenkel-Levich ~15 bps; McCormick ~10 bps; Levich-Thomas 2.5 bps per futures transaction (4 bps "conservative"); 1990s studies 5 bps per change of position; "Since 2000, spot market participants have faced spreads of 2 basis points or less for transactions in the $5 million to $50 million range." Algorithmic share of yen/euro volume "from almost nothing to 60% or more" 2003-2007 (p.15). **Noise:** p.14, "The typical exchange rate has an annual standard deviation around 10%. Researchers would require long samples to reliably determine that a mean trading rule return declined by 2 or 3 percentage points per annum."

### Paper's own data, assumptions, limitations

- **Data:** survey of daily-data studies on major dollar rates (DEM, JPY, GBP, CHF) 1970s-2000s; Table III is daily DEM/USD and JPY/USD 1/2/1979-12/31/1992 (3,495 obs); Figure 3 is rolling one-year net returns 1976-2010 to the Levich-Thomas rule set on GBP, CHF, JPY, DEM-EUR vs USD. Returns include the interest differential (eq. 3) - the carry leg is inside every TTR return.
- **Stated limitations:** cross-rate evidence "is mixed" (p.10, Lee & Mathur: marginal profit on only two of six crosses); risk adjustment unresolved - "we do not yet know what explanatory power, if any, these factors have for TTR returns" (p.16); "An exclusive concentration on measures of risk, to the exclusion of Knightian 'uncertainty,' is likely to lead to a false sense of security" (p.17); the AMH "is not yet a well-developed theory capable of generating sharp predictions... does not predict the speed of decline of risk-arbitrage opportunities or the time to their extinction" (p.22); returns are noisy enough that decay is hard to date (p.14); time-varying risk premia "can account for much of the excess profitability" of some MA rules (Kho 1996, p.17).

### Where it breaks / does not transfer to AMOS

- **Costs:** every profitability figure in the survey was computed at 2.5-5 bps per position change on interbank-size tickets. Our three crosses carry registry spreads of 11.5 / 20.4 / 29.3 bps (Corwin-Schultz) plus commission - 3-10x the cost basis of the literature. At 5-7 trades/yr the drag difference is 100-200 bps/yr, which is the size of the whole net profit in Table III after intervention days are removed.
- **Crosses, not dollar rates:** our instruments (CHFSGD, CHFZAR, MXNZAR) are exactly the category the paper calls "mixed", with the EM leg the only part it says still trends.
- **Long-short vs long-only:** in FX, long one leg is short the other, so our "long-only" is less of a constraint than in equities - but a rule allowed to hold only one direction captures half the TTR return stream the survey measured and sits in the base currency's rate the rest of the time.
- **Window vs regime length:** 3,300 daily bars is about 13 years. The paper's central fact is a 15-year profitable regime followed by extinction; a 13-year window can sit entirely inside either, and the noise argument (p.14) says the window cannot tell you which.
- **Daily bars:** this part transfers - the surveyed literature is almost all daily (fn 6, p.7).

### Replications / critiques (web)

- Hsu, Taylor & Wang (2016), J. International Economics 102, 188-208: 30 currencies, 45 years, 21,000+ rules, stepwise SPA test - "evidence of substantial predictability and excess profitability in both developed and emerging currencies... time series and cross-sectional variation in subperiods." Qualifies the "extinguished" reading: with a broad rule set and a snooping-robust test, profitability is found in developed currencies too, though time-varying. https://ideas.repec.org/a/eee/inecon/v102y2016icp188-208.html
- Neely & Weller (2013), J. Banking & Finance 37, 3783-3798, "Lessons from the evolution of foreign exchange trading strategies": forex rule returns "dip significantly in the 1990s but recover by the end of the decade"; returns "have migrated to emerging markets to a considerable degree." https://ideas.repec.org/a/eee/jbfina/v37y2013i10p3783-3798.html
- Menkhoff, Sarno, Schmeling & Schrimpf (2012), JFE, currency momentum: 6-10% gross, ~4% net for the best strategy, 48 currencies 1976-2010, "severe limits to arbitrage"; extended negative stretches net of costs. https://faculty.washington.edu/ss1110/IF/Sarno%20Currency%20Momentum%20JFE%20(1).pdf ; https://cepr.org/voxeu/columns/limits-currency-momentum-trading
- Kozhan & Salmon (2010), cited in the paper itself (p.10, 15): GA rules profitable on GBP/USD ticks in 2003, "these profits disappear by 2008."
- Ghanem et al. (2024), Cogent Business & Management 11(1): 497 rules, 10 currencies, 2000-2022, 1-7 day holding - finds predictability, higher in EM; a predictive-content result, not a net-profit one, in a low-tier venue. https://ideas.repec.org/a/taf/oabmxx/v11y2024i1p2428781.html
- Neely, Weller & Ulrich (2009), JFQA 44, 467-488 - the true-OOS-after-publication test the survey rests on. https://ideas.repec.org/p/fip/fedlwp/2006-046.html
- The paper itself: https://files.stlouisfed.org/files/htdocs/wp/2011/2011-001.pdf

### What we should have used and did not

The cost ladder on p.8 - the literature's profits were computed at 2-5 bps per position change, so any FX prior should have been re-priced at our registry spreads before being called a prior at all. The noise argument on p.14 (10% annual SD, cannot detect a 2-3pp/yr decline without long samples) is a direct bound on what a 3,300-bar decay or regime test can claim. And the paper's actual test design - fixed rules from old papers run on data published after them (NWU 2009) - is the only snooping-free design it endorses; we did not adopt it.

---

## 3. JFDS-Arnott - Arnott, Harvey & Markowitz (2019)

**Citation (from the text).** Rob Arnott, Campbell R. Harvey and Harry Markowitz, "A Backtesting Protocol in the Era of Machine Learning", The Journal of Financial Data Science, Winter 2019 (vol. 1, no. 1), pp. 64-74.

### Attributions

| Claim | Verdict | Evidence |
|---|---|---|
| "a seven-point protocol" | **ACCURATE in count, WRONG in content** - the seven points are seven *categories*, each with 2-5 questions, not seven rules | p.72: "Exhibit 2 condenses the foregoing discussion into a seven-point protocol." Exhibit 2 (p.73, decoded): (1) Research Motivation, (2) Multiple Testing and Statistical Methods, (3) Data and Sample Choice, (4) Cross-Validation, (5) Model Dynamics, (6) Complexity, (7) Research Culture. |
| "hypothesis before data" | **ACCURATE** | Exhibit 2, 1b: "Did the economic foundation or hypothesis exist before the research was conducted?" p.68: "The hypothesis provides a discipline that reduces the chance of overfitting." |
| "count every trial" | **ACCURATE but incomplete** - the paper also requires counting *correlations* and *interactions* | Exhibit 2, 2a: "keep track of all models and variables that were tried, both successful and unsuccessful." p.69: "A bigger penalty in terms of threshold is applied to strategies that are relatively uncorrelated... if the 20 strategies tested had a near 1.0 correlation, then the process is equivalent to trying only one strategy." p.69: 20 variables with pairwise interactions "does not translate into only 22 tests... but into 190 possible interactions." |
| "one holdout read once" | **WRONG as stated - not in the paper** | The paper's position is stronger and different: p.70, "no true out-of-sample data exist; the only true out of sample is the live trading experience." It forbids *iteration* (p.71, "Recognize That Iterated Out of Sample Is Not Out of Sample... It is overfitting") but nowhere prescribes a single holdout read once. Exhibit 2, 4a: "Are the researchers aware that true out of sample tests are only possible in live trading?" |
| "costs" | **ACCURATE** | p.71: "Almost all of the investment research published in academic finance ignores transactions costs. Even with modest transactions costs, the statistical significance of many published anomalies essentially vanishes." Exhibit 2, 4c. |
| "no narrative after the fact" | **ACCURATE** | p.69, "Beware an Ex Post Economic Foundation": "It is also almost always a mistake to create an economic story-a rationale to justify the findings-after the data mining has occurred." |
| used "as the hunt's protocol" | **PARTLY** - we used five items from two of seven categories and omitted the rest | Omitted: define the sample ex ante and never change it (p.69-70); data quality/provenance (p.70); document transformations, robustness to minor changes (p.70); outlier and winsorisation rules fixed before modelling (p.70); structural change (p.71); crowding (p.71); "Refrain from Tweaking the Model" (p.71); curse of dimensionality, simplicity/regularisation, interpretability (p.71-72); research culture - "most experiments will fail" and "Delegated research needs to be carefully monitored" (p.72). |

**Numbers I cited:** none beyond "seven". Numbers the paper states: "Given 20 randomly selected strategies, one strategy will likely exceed the two-sigma threshold" (p.69); 190 interactions from 20 variables (p.69, fn 7); "about 55 years of high-quality equity data (or less than 700 monthly observations)" (p.66); Arnott, Beck & Kalesnik: eight factors "5.8% a year in the span before the factors' publication and a return of only 2.4% after publication. This loss of nearly 60% of the alpha" (fn 5, p.68); the ticker-letter strategy: "nearly 6% alpha a year", developed 1963-1988, "validated" 1989-2015 (p.65); Chordia, Goyal & Saretto: 2.1 million strategies, 17 survivors (p.67); Bem 2011 ESP odds "74 billion to 1" and not replicated (p.68).

### Paper's own data, assumptions, limitations

- **Data/scope:** no new empirical test. The one exhibit is a deliberately fake CRSP ticker-letter strategy (p.65-66). The framing is **monthly/quarterly US equity cross-section** (p.64: "most equity-based strategies... rely on monthly and quarterly data"; p.72: "just over 200 quarterly observations and fewer than 700 monthly observations").
- **Stated limitations:** "Our list of prescriptions and proscriptions is long, but hardly exhaustive" (p.73); "the goal is not to eliminate all false positives... The optimization of this trade-off is the subject of ongoing research (see Harvey and Liu 2018)" (p.73); "At first reading, our observations may seem trivial and obvious" (p.73); "Monte Carlo simulations... will produce results entirely consonant with the assumptions that drive the simulations" (fn 9, p.71). It is a checklist with no thresholds, no statistic, and no evidence that adopting it improves outcomes.

### Where it breaks / does not transfer to AMOS

- **Data regime:** the paper's "<700 observations" is monthly equity; our 3,300 daily bars per instrument is more rows but the same number of *independent* regimes, and daily bars at ~11 bps round trip make the cost category bite harder, not softer. The dimensionality warning stands.
- **Cross-section vs tens of instruments:** the paper's multiple-testing arithmetic (20 strategies -> 1 false positive at 2 sigma) is about *strategies*, and transfers directly to a hunt over rule x parameter x instrument cells. Its correlation adjustment is what makes "count every trial" usable at all in a small, correlated universe - and we counted trials without it.
- **"Out of sample is not really out of sample"** (p.70): crypto 2020-2026 is lived history for anyone building the hunt; the paper says that disqualifies the holdout as evidence and leaves only live/paper trading. That is consistent with G6-2 (realised NET Sharpe over a pre-registered window) and inconsistent with treating any backtest holdout as a claim.
- **Delegated research** (p.72): "Research assistants have an incentive to please their supervisor by presenting results that support the supervisor's hypothesis." A hunt run by subagents reporting to a parent is this case verbatim.
- **Long-only/no-leverage** are not addressed; the paper is about research process, not instrument constraints.

### Replications / critiques (web)

- No published direct rebuttal found. Related, qualifying:
- Kelly, Malamud & Zhou, "The Virtue of Complexity in Return Prediction", JF 2024 - argues against "Pursue Simplicity and Regularization" with over-parameterised models trained on as few as 12 monthly observations. https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13298
- Critiques of KMZ that in turn support the paper's caution: Nagel (2025), Buncic (2025), Cartea, Jin & Shi (2025) - Buncic shows the effect "vanishes when an intercept is included"; Nagel reads it as copying recent momentum. Summary and replication repo: https://github.com/vishwesh-V/virtue-of-complexity ; FEDS 2025-089 https://www.federalreserve.gov/econres/feds/files/2025089pap.pdf ; "(Mis)Understanding Benign Overfitting in Equity Return Prediction" https://arxiv.org/pdf/2608.23761
- Lopez de Prado & Zoonekynd, "Causal Factor Investing" (Quantitative Finance 2024; Cambridge Element 2023): argues an *ex ante economic story* is not enough - associational factor models produce a "factor mirage" unless the causal graph is specified. Qualifies category 1 of the protocol (a hypothesis is necessary, not sufficient). https://www.tandfonline.com/doi/full/10.1080/14697688.2024.2354849 ; https://www.adialab.ae/research-series/a-protocol-for-causal-factor-investing
- Recent application of search-aware evaluation to LLM-driven strategy discovery (title only verified): https://arxiv.org/pdf/2608.27734
- The paper: https://people.duke.edu/~charvey/Research/Published_Papers/P138_A_backtesting_protocol.pdf

### What we should have used and did not

The **correlation-adjusted trial count** (p.69) - a hundred near-identical parameter cells are one trial, ten uncorrelated hypotheses are ten, and the penalty follows the second number, not the first - and the **interaction count** (20 variables -> 190 tests) are the operable parts of the paper and we used neither. The protocol's categories 3 and 5 (sample fixed ex ante, transformations/winsorisation pre-declared, no tweaking a live model) should have been written into the hunt's spec as pre-registration fields rather than left to "count every trial".