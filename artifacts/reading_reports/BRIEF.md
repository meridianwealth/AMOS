# Reading brief — verify my attributions against the papers' own text

Context. I (an AI session) researched edge hunting, screening and judging for a trading
estate (AMOS: long-only, no leverage, daily bars, crypto + fx + equities, small universe,
Sharia-screened) and attributed claims to papers I had NOT read in full — I used search
summaries. The owner has now downloaded the papers. Your job: read the assigned text
files (extracted from the PDFs, in this folder) in full and, for each paper, report:

1. Full citation (authors, title, venue, year) from the text itself.
2. For EACH attribution listed below for that paper: is it ACCURATE, PARTLY ACCURATE, or
   WRONG — with a direct QUOTE (≤ 40 words) and page/section reference from the text
   that supports or refutes it. Report any NUMBERS I cited and what the paper actually
   says.
3. The paper's OWN stated limitations, assumptions, data (market, period, frequency).
4. Where the paper's claim would BREAK or not transfer to our setting: daily bars,
   long-only, no leverage, no shorting, small universe (tens of instruments), crypto/fx
   /single equities, 3,300-bar development windows, costs of ~11 bps per round trip.
5. Any replication, critique or follow-up you can find by WEB SEARCH (give URLs) that
   contradicts or qualifies the paper's main claim.
6. One or two sentences on what in the paper we SHOULD have used and did not.

Be exact, be sceptical, quote rather than paraphrase. Do not pad. If an attribution is
not addressed by the paper at all, say so. Output as markdown with one section per paper.

## Attributions, by paper (what I claimed)

### afa_pres_speech.dvi — Cochrane 2011, Discount Rates
- "expected returns are discount-rate variation — premia, not forecastable cash flows"
- that this motivates hunting PREMIA (hold routes) rather than only timing rules

### On the Impossibility of Informationally Efficient Markets — Grossman-Stiglitz 1980
- "an edge is the return to costly information, so it must be paid for by someone"
- used to justify that a hunt must budget its looks (information is costly)

### The Limits of Arbitrage — Shleifer-Vishny 1997
- "edges persist where arbitrage is costly — idiosyncratic risk, illiquidity, short constraints"
- used as a prior on WHERE to look (illiquid, high idiosyncratic risk, constrained markets)

### Microsoft Word - 00 Book Master — Harris, Trading and Exchanges (draft)
- "utilitarian traders pay for informed traders' edge; trading with them is not zero-sum"
- used to say an edge must identify who pays for it. (Only read the chapters on
  trader types, zero-sum, informed vs uninformed, utilitarian traders.)

### The High-Frequency Trading Arms Race — Budish, Cramton, Shim 2015
- latency arbitrage is a race measured in microseconds, ~20% of volume, a tax on liquidity
- used to say a daily estate cannot compete on speed and must not hunt speed edges

### content — Hanson & Sunderam 2014, The Growth and Limits of Arbitrage
- "crowding, measured by short interest, lowers strategy returns; arbitrage capital grew into value and momentum"
- used to model CROWDING: a found edge halves for the next looker

### The Disappearing Index Effect — Greenwood & Sammon
- "the index-inclusion effect has decayed to ~zero"
- used to say the estate's event family's own edge may be gone

### 2105.01380 — Falck, Rej, Thesmar, Why and how systematic strategies decay
- "the year of publication alone explains 30% of the variance of Sharpe decay"
- two hypotheses: arbitrage capital inflow vs in-sample overfitting from multiple testing
- used to say a found edge decays and re-looking is the costliest look

### snoop01 — Hsu & Kuan, Re-examining the profitability of technical analysis with White's Reality Check (and Hansen's SPA)
- "SPA is more powerful and less sensitive to poor rules than the Reality Check"
- used to justify the reality check over a PARAMETER GRID as the only defence when a rule's parameter is searched

### rnoti-p458 — Bailey, Borwein, López de Prado, Zhu 2014, Pseudo-Mathematics and Financial Charlatanism
- "overfitting probability rises with the number of configurations tried and is never reported"
- "Minimum Backtest Length" (MinBTL): five years supports at most ~45 independent configurations
- used for MinBTL and for the deflation of a searched candidate

### ssrn-2474755 — Harvey & Liu 2014, Evaluating Trading Strategies
- "haircut Sharpe ratio: Sharpe ratios are overstated under multiple testing; the haircut gives what a single test would have produced"
- used to justify t ≥ 3 style hurdles as CLAIM hurdles, not screen hurdles

### Presidential Address — Harvey 2017, The Scientific Outlook in Financial Economics
- "unreported tests, no multiple-test adjustment, p-hacking → many published results will not hold"
- "minimum Bayes factor as an alternative to p-values"
- used to justify hypothesis-before-data and counting every trial

### Fundamental Analysis — Yan & Zheng 2017, A Data-Mining Approach
- "18,000 fundamental signals; many survive a bootstrap that accounts for data mining; stronger after high sentiment, on announcement days, under limits to arbitrage"
- used to say data mining is legitimate ONLY under the universe's own null

### Pseudo-Predictability — Novy-Marx 2014 (NBER version)
- "the party of the president, weather, sunspots, planetary conjunctions all 'significantly' predict anomaly performance under OLS"
- used to say naive predictive regressions on persistent predictors manufacture discoveries

### Toc-33-5 — Hou, Xue, Zhang 2020, Replicating Anomalies (RFS)
- "447 anomalies; 64% insignificant at 5% with NYSE breakpoints and value weights; 85% at t≥3; microcaps 3% of cap, 60% of names"
- used to say concentration in a few names is the ordinary false anomaly, so a cross-sectional screen needs a leave-one-name-out check

### ssrn-3073681 — Chen & Velikov, Zeroing in on the Expected Returns of Anomalies
- "net of effective bid-ask spreads, post-publication decay and the modern era, the strongest anomalies keep ~10 bps"
- used to say a found edge is a shrinking edge

### w25398 — Gu, Kelly, Xiu 2020, Empirical Asset Pricing via Machine Learning
- "trees and neural nets double the performance of regression strategies; gains from nonlinear interactions"
- used (negatively) to say ML finds structure that may not survive costs in a small universe

### w30217 — Kelly, Malamud, Zhou, The Virtue of Complexity
- "models with more parameters than observations predict returns better; simple models understate predictability"
- used as the strongest case FOR ML hunting, then set aside

### Machine Learning vs Economic Restrictions — Avramov, Cheng, Metzker 2023
- "deep-learning profits live in microcaps, distressed stocks and high-volatility states and die under reasonable costs; excluding them attenuates profitability"
- used to say ML-hunted edges will not survive the estate's costs and universe

### ssrn-3517595 — López de Prado, Clustered Feature Importance (slides)
- "MDI/MDA suffer substitution effects; cluster features first, then measure importance"
- used to say any feature-importance hunter must cluster first

### ssrn-189488 — Neely 1999, comment on Allen & Karjalainen
- "genetically evolved trading rules show forecasting ability but not risk-adjusted excess returns net of costs"
- used to say evolved rules predict but do not profit

### Technical Analysis in the Foreign Exchange Market — Neely & Weller (St Louis Fed survey)
- "technical trading in FX was profitable in the 1970s-80s and has decayed since; GP rules found profit out of sample 1981-95"
- used as 'the FX exception' and as a currency-momentum prior

### JFDS-Arnott — Arnott, Harvey, Markowitz 2019, A Backtesting Protocol in the Era of Machine Learning
- "a seven-point protocol: hypothesis before data, count every trial, one holdout read once, costs, no narrative after the fact"
- used as the hunt's protocol

### False discovery rate control with e-values — Wang & Ramdas 2022
- "e-values control FDR in sequential/online settings; the e-BH procedure"
- used to say a standing hunt can spend an alpha budget per look and earn some back per discovery

### Game-Theoretic Statistics and Safe Anytime-Valid Inference — Ramdas et al. 2023
- "e-processes and confidence sequences give valid inference at any stopping time"
- used for an anytime-valid trigger that may be checked after every look; and in the prior-update rule as a trigger that was 'honest but blind to uninformative evidence'

### doi_10.1016_j.jempfin.2008.03.002 — Ledoit & Wolf 2008, Robust performance hypothesis testing with the Sharpe ratio
- "the Jobson-Korkie test is invalid for heavy tails / time series; use a studentized circular block bootstrap for the DIFFERENCE of two Sharpe ratios, resampling the two series jointly"
- used for a bootstrap on a leave-one-out Sharpe RATIO (not difference) — flag whether that is a faithful use

### ssrn-1358533 — Meucci, Managing Diversification
- "effective number of bets = exp(entropy of the diversification distribution over principal portfolios), bounded 1..N"
- used (adapted) as exp(entropy) of positive mean CONTRIBUTIONS across bucket members — flag whether that adaptation is faithful

### 0601166 — Polakow & Gebbie, How many independent bets are there in an emerging market?
- "SVD + Kaiser-Guttman criterion to count independent bets; effective breadth far lower than the asset count"
- used to say a bucket of six correlated names is far fewer than six bets
