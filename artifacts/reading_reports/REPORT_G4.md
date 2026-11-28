# REPORT G4 — Yan-Zheng, Novy-Marx, Hou-Xue-Zhang, Chen-Velikov

Read in full: `Fundamental Analysis.txt`, `Pseudo-Predictability in Conditional Asset Pricing Tests_ Ex.txt`, `ssrn-3073681.txt`. Read per brief (intro, §2 procedures/microcaps, §3.1 big picture, §3.3, §4 conclusion) plus targeted greps: `Toc-33-5.txt`. Page numbers are the papers' own printed page numbers where the text carries them.

Summary of verdicts:

| Paper | Attribution | Verdict |
|---|---|---|
| Yan-Zheng | 18,000 signals; survive bootstrap; stronger after high sentiment / announcement days / limits to arbitrage | ACCURATE |
| Yan-Zheng | "data mining is legitimate ONLY under the universe's own null" | PARTLY — the paper says the universe null is necessary to *account for* mining; it never says "only", and it concedes its universe is incomplete |
| Novy-Marx | president, weather, sunspots, planets "significantly" predict anomaly performance under OLS | ACCURATE |
| Novy-Marx | naive predictive regressions on persistent predictors manufacture discoveries | ACCURATE, with one correction: the bias is driven by persistence in *expected returns* interacting with a persistent regressor, not by the regressor alone |
| HXZ | 447 anomalies; 64% insignificant; 85% at t≥3; microcaps 3% of cap, 60% of names | ACCURATE for the 2017 NBER working paper; the file we hold is the RFS 2020 version, which says 452 / 65% / 82% at \|t\|≥2.78 / 3.21% / 60.7% |
| HXZ | concentration in a FEW names is the ordinary false anomaly → leave-one-name-out check | NOT ADDRESSED. The paper is about *microcaps as a size class* (60% of names) and its remedy is NYSE breakpoints + value weights + WLS. Leave-one-out is my extrapolation, not theirs |
| Chen-Velikov | strongest anomalies keep ~10 bps net of spreads, post-pub decay, modern era | ACCURATE |
| Chen-Velikov | "a found edge is a shrinking edge" | PARTLY — the paper attributes most of the gap to costs (40%) and to in-sample selection bias (the found edge was never that large), not only to decay |

---

## 1. Yan & Zheng — Fundamental Analysis and the Cross-Section of Stock Returns: A Data-Mining Approach

**Citation (from the text).** Xuemin (Sterling) Yan and Lingling Zheng, "Fundamental Analysis and the Cross-Section of Stock Returns: A Data-Mining Approach", working paper dated **November 2015** (p.1). The published version is *Review of Financial Studies* 30(4), 2017, 1382–1423 (EconPapers: https://econpapers.repec.org/article/ouprfinst/v_3a30_3ay_3a2017_3ai_3a4_3ap_3a1382-1423..htm). Our file is the 2015 draft, so figures may differ slightly from the RFS print.

### Attributions

**(a) "18,000 fundamental signals; many survive a bootstrap that accounts for data mining; stronger after high sentiment, on announcement days, under limits to arbitrage" — ACCURATE.**

- Count: "The final number of fundamental signals included in our analysis is 18,113" (§2.2.1, p.9). Built as 240 accounting variables × 76 ratio configurations (15 base variables; level, Δ, %Δ, %ΔX, %ΔX−%ΔY, ΔX/lagY).
- Survive bootstrap: "the 99th percentile of t-statistics for equal-weighted 4-factor alphas is 6.28 for the actual data. In comparison, none of the simulation runs have a 99th percentile of t-statistics that is as high as 6.28" (p.3). Value-weighted: 99th pct t = 3.29, bootstrapped p = 0.015 (p.4); 95th pct t = 2.58, p = 0.7% (§3.1, p.16).
- Sentiment: top-10% signals earn "0.56% per month following high-sentiment periods, and 0.36% per month following low-sentiment period. The difference of 0.2% is statistically significant with a t-statistics of 3.15" (§3.4.2, p.27). VW top-1%: 0.88% vs 0.35%.
- Announcement days: "the EAR represents about 18% of the total long-short hedge returns" over 12 of 252 trading days, i.e. "almost three times higher during earnings announcement periods" (§3.4.3, p.28); VW 12–13%.
- Limits to arbitrage: "the 99th percentile of t-statistics for equal-weighted returns is 6.22 for small stocks, and only 3.18 for large stocks" (§3.4.1, p.24); similar splits on IVOL, institutional ownership, analyst coverage (Table 8).

**(b) "used to say data mining is legitimate ONLY under the universe's own null" — PARTLY ACCURATE.**

What the paper does say: "individual signals cannot be viewed in isolation; rather they should be evaluated relative to all other signals in the universe" (§2.4.1, p.12), and "to truly account for the data-mining effects, it is important that we consider not only published variables but also unpublished and unreported variables" (p.5). The null is built by demeaning each signal's long-short return by its estimated alpha and resampling *calendar months with replacement, drawing the entire cross-section at once* (1,000 runs of 606 months), which "preserve[s] the cross correlation of long-short returns" (§2.4.2, p.14).

What it does not say: that this is the *only* legitimate route. It explicitly runs Bonferroni, Holm and BHY as alternatives (§3.2) and reports that under value weighting "no more than 0.02% of the signals are significant under either of Bonferroni, Holm, and BHY tests" (p.19) — a sharp contradiction with its bootstrap, which it attributes to those tests being "too stringent" and dependence-blind. It also concedes the universe is incomplete for five listed reasons and that this "may bias our estimated p-values towards zero" (§2.2.2, p.10). So the paper's own evidence is that the verdict depends on *which* null you choose; "only" overstates it.

Numbers I did not cite but should have: Bonferroni cutoff t = 4.58 EW, under which 4.33% of 18,113 signals are significant (p.19); the split-sample persistence spread D10−D1 = 0.6%/month (§3.3.3, p.22).

### Own limitations, assumptions, data
- Data: CRSP monthly returns, Compustat annual; NYSE/AMEX/NASDAQ common stocks (share codes 10/11), financials excluded, price ≥ $1; **July 1963–December 2013, 606 months** (§2.1, p.7). June rebalance on year t−1 accounting, 12-month hold, decile long-short, **NYSE-Amex-NASDAQ breakpoints** (all stocks), both EW and VW.
- Stated: universe incomplete (min data, 15 bases, two years of data, Compustat-only, no complex transforms) (§2.2.2); permutation may include signals nobody tried → "loss of power" (p.10); alphas have "relatively poor sampling properties" so t-stats are the primary statistic (§3.5.1); "we cannot rule out risk-based explanations" (p.5).
- Unstated but material: **no transaction costs anywhere in the paper**; bootstrap resamples months iid (cross-sectional dependence kept, time-series dependence destroyed); the strongest results are EW and in small / low-IO / high-IVOL stocks — i.e. the segment HXZ and Chen-Velikov show is untradeable; only 1,000 simulation runs for a 99th-percentile statistic (the 10,000-run check is "untabulated", §3.5.4).

### Where it breaks for AMOS
- The entire design is a decile long-short over thousands of stocks with a cross-sectional percentile of 18,113 t-statistics. With tens of instruments and a handful of candidate signals, neither the deciles nor the cross-sectional percentile distribution exists. The "universe null" needs a universe.
- Signals are annual accounting ratios; none exist for crypto or fx.
- Long-short: the paper argues the premium is mostly *overpricing* ("overpricing should be more prevalent than underpricing because shorting is more costly", p.26). A long-only estate cannot harvest the short leg where the paper says the money is.
- Horizon: 50 years of monthly data. A 3,300-daily-bar window is ~13 years; the paper's own sub-period test needs two 25-year halves.
- Costs: 12-month holds with June rebalancing is low-turnover; at AMOS crypto costs (80 bps/side taker on BTC-USD/kraken per the registry) the 0.17%/month top-decile persistence return (p.22) is negative.

### Replications, critiques, follow-ups
- Hou, Xue & Zhang, NBER WP 23394 (2017), https://www.nber.org/system/files/working_papers/w23394/w23394.pdf — "Yan and Zheng construct high-minus-low deciles with NYSE-Amex-NASDAQ, as opposed to NYSE breakpoints, allowing microcaps to populate extreme deciles. This practice most likely exaggerates anomaly profits, especially in equal-weighted returns." (Extracted from the PDF text; this passage is in the working paper, not in the RFS text we hold.)
- Chen (2022), "Most claimed statistical findings in cross-sectional return predictability are likely true", https://arxiv.org/pdf/2206.15365 — uses YZ's data as a worst case: "at least one out of five accounting ratios produces a t-stat exceeding 2.0 (Yan and Zheng 2017; …)"; Table 2 re-runs YZ's 18,000 strategies under value weighting and factor adjustment: "at least 77% of findings are true under most specifications, though the bound falls to 59% controlling for FF3 + Momentum exposure." Also: "measures that target large stocks (e.g. value-weighted portfolios) produce much smaller t-stats."
- Chordia, Goyal & Saretto (2020), "Anomalies and False Rejections", RFS 33(5) 2134–2179, https://academic.oup.com/rfs/article-abstract/33/5/2134/5739455 — 2 million strategies mined from the same data; multiple-testing t thresholds of 3.84 (time-series) and 3.38 (cross-section); ~45% expected false rejections without adjustment. Qualifies YZ's "many survive".
- Chen & Zimmermann, "High-Throughput Asset Pricing", https://arxiv.org/abs/2311.10685 — 136,000 data-mined strategies: "91.0% of the top 1% come from the equal-weighted accounting family"; "the top 1% portfolio returns 8.17% per year from 1983-2005, compared to just 2.03% from 2005-2020."

### What we should have used
The split-sample transition matrix and performance-persistence sort (§3.3) — a cheap, parameter-free stability check that any candidate can be put through on its own history — and the fact that under value weighting the count of survivors under standard multiple testing is ≤0.02%: the right prior for a capacity-constrained book is the VW column, not the EW headline.

---

## 2. Novy-Marx — Pseudo-Predictability in Conditional Asset Pricing Tests

**Citation (from the text).** Robert Novy-Marx, "Pseudo-Predictability in Conditional Asset Pricing Tests: Explaining Anomaly Performance with Politics, the Weather, Global Warming, Sunspots, and the Stars", **NBER Working Paper 18063, May 2012** (JEL C53, G0, G12). Published as "Predicting anomaly performance with politics, the weather, global warming, sunspots, and the stars", *Journal of Financial Economics* 112(2), 2014, 137–146 (https://www.sciencedirect.com/science/article/abs/pii/S0304405X14000208).

### Attributions

**(a) "the party of the president, weather, sunspots, planetary conjunctions all 'significantly' predict anomaly performance under OLS" — ACCURATE.**

Abstract: "Standard OLS predictive regressions find that the party of the U.S. President, cold weather in Manhattan, global warming, the El Niño phenomenon, atmospheric pressure in the Arctic, the conjunctions of the planets, and sunspots, all have 'significant power' predicting the performance of anomalies."

Numbers (all §4, Tables 1–4, monthly bps): market excess return 10 bps under Republicans vs 89 bps under Democrats, 79 bps difference "significant at the 5% level" (p.12–13); BAB +165 bps under Republicans vs −11 under Democrats, t = −2.46 (Table 1); cold days in NYC predict market-equity strategy with t = 5.84 (Table 2); Mars–Saturn angle predicts market with t = 2.56 (Table 4A); sunspot number predicts UMD with t = 2.25 (Table 4C1).

**(b) "naive predictive regressions on persistent predictors manufacture discoveries" — ACCURATE, with a precision.**

The mechanism is persistence in the *dependent* quantity: "If a trading strategy's expected returns vary slowly over time, then OLS regressions confer spurious power explaining returns on any slow moving 'predictive variable'" (§1, p.1). In the simulation (a₁ = 0.985, σ_μ = 1%, σ_r = 16%, 40 years monthly) "The distribution is basically normal with a SD of 2.29, implying the precision with which the slopes are estimated is overstated by more than a factor of two" and OLS "reject[s] … at the 5% level 39% of the time" (§2, p.5); at signal-to-noise 0.25, SD 5.73 and 73% rejection (p.6). Two further causes the attribution omits: (i) seasonality — "these results are largely due to a strong January effect … present in many of the anomalies" (§4.2, p.16; Table 6); (ii) mining selects for persistent regressors: "Mining is more likely to uncover spurious, persistent regressors" (p.2).

### Own limitations, assumptions, data
- US monthly long-short VW extreme-decile strategies, NYSE breaks; July 1973–December 2010 (party dummy from January 1961); Baker-Wurgler sentiment index from July 1965.
- Simulations assume AR(1)/AR(2) expected returns and iid shocks.
- The paper is explicit that it has no fix: "The extensive literature on small-sample distributions offers no solutions, because the problem is ultimately one of potential misspecification" (§5, p.27). The proposed check — compare the observed t to the empirical distribution from "random regressors with autocorrelation structures similar to that observed in the candidate predictive variable" — "is only a necessary condition, not sufficient condition, for true significance" (p.28). First differences are "much safer" but "have less power" (§6, p.31).
- It does not claim sentiment is wrong: "This is not to say that the economic explanations provided in earlier papers … are incorrect" (p.3).

### Where it breaks for AMOS
This one transfers almost without modification, and gets *worse* at daily frequency. Any regression of a strategy's daily returns on a slow-moving state — an HMM regime probability, a realised-vol level, funding rate, breadth, on-chain activity, the cross-asset regime from `scripts/cross_asset_loop.py` — is exactly the misspecified regression. A regime variable with a half-life of months over a 3,300-bar window has a handful of effective observations, so the t-statistic inflation is larger than the ×2.3 the paper reports for monthly data. Cross-section, long-short and leverage are irrelevant to the mechanism; the lesson applies to time-series conditioning of a single long-only instrument. The one thing that does not transfer is the January-effect finding, which is a US-equity institutional seasonality; crypto and fx have their own (weekend, month-end, funding) and the paper's warning is that *any* conditioning variable with a seasonal component picks them up.

### Replications, critiques, follow-ups
- Stambaugh, Yu & Yuan (2014), "The long of it: Odds that investor sentiment spuriously predicts anomaly returns", JFE 114(3), 613–619, https://ideas.repec.org/a/eee/jfinec/v114y2014i3p613-619.html (NBER w18231) — direct rebuttal: "Extremely long odds accompany the chance that spurious-regression bias accounts for investor sentiment's observed role in stock-return anomalies"; "Obtaining just the predicted signs for the regression coefficients across the 11 anomalies examined … occurs only once for every 43 simulated regressors," from 200 million simulated regressors. Their point: a persistent regressor can produce one spurious t, not a *pattern* of signed coefficients across 11 strategies with the long/short asymmetry theory predicts. That is the standard of evidence Novy-Marx's own §5 asks for, applied.
- Ferson, Sarkissian & Simin (2003), "Spurious Regressions in Financial Economics?", JF 58, https://www.nber.org/system/files/working_papers/w9143/w9143.pdf — the original result Novy-Marx extends from the market to anomalies.

### What we should have used
The §5 procedure itself: before any conditional claim, simulate regressors with the candidate's own autocorrelation (the paper fits a pseudo-periodic AR(2) with a₂ = 0.981, period 187 months to the BW index) and require the observed t to be extreme in *that* distribution; and run the regression in first differences as the low-power sanity check. We cited the comedy and not the method.

---

## 3. Hou, Xue & Zhang — Replicating Anomalies

**Citation (from the text).** Kewei Hou, Chen Xue and Lu Zhang, "Replicating Anomalies", *The Review of Financial Studies* 33(5), 2020, 2019–2133, doi:10.1093/rfs/hhy131, "Received June 12, 2017; editorial decision October 29, 2018" (p.2019). The figures I cited come from the earlier **NBER Working Paper 23394 (May 2017)**, https://www.nber.org/papers/w23394.

### Attributions

**(a) "447 anomalies; 64% insignificant at 5% with NYSE breakpoints and value weights; 85% at t≥3; microcaps 3% of cap, 60% of names" — ACCURATE for the 2017 working paper, SUPERSEDED by the published version.**

NBER 2017 abstract (extracted from the PDF): "With microcaps alleviated via New York Stock Exchange breakpoints and value-weighted returns, 286 anomalies (64%) including 95 out of 102 liquidity variables (93%) are insignificant at the conventional 5% level. Imposing the cutoff t-value of three raises the number of insignificance to 380 (85%)." Microcaps there: "61% of the total number of NYSE-Amex-NASDAQ stocks, but only 3.3% of the total market capitalization."

RFS 2020 (our file): "65% of the 452 anomalies in our extensive data library, including 96% of the trading frictions category, cannot clear the single test hurdle of the absolute t-value of 1.96. Imposing the higher multiple test hurdle of 2.78 at the 5% significance level raises the failure rate to 82%" (abstract, p.2019). "Microcaps represent only 3.2% of the aggregate market capitalization but 60.7% of the number of stocks" (p.2020; Table 1 p.2029: 2,365 of 3,896 firms, 3.21% of cap). The published version replaced the t≥3 hurdle with HLZ's BHY-derived 2.78 and 3.39, and footnote 9 (p.2027) says those are "only heuristic" and that BHY applied directly to their 452 gives 3.47 and 4.27. Replication rate under NYSE-VW: 158/452 = 35% single-test, 17.9% at 2.78 (§3.1.1, p.2033). All-EW (max microcap weight): 58.6% single, 48% multiple.

**(b) "concentration in a few names is the ordinary false anomaly, so a cross-sectional screen needs a leave-one-name-out check" — NOT ADDRESSED by the paper; the attribution is wrong as a reading.**

The paper's claim is about a *size class*, not a few names: "With NYSE-Amex-NASDAQ breakpoints, microcaps can account for more than 60% of the stocks in extreme deciles. These microcaps can inflate the magnitude of anomalies, especially when combined with equal-weighted returns" (§2.2, p.2027). Table 2 (p.2031): momentum low decile is 8.0% microcaps under NYSE-VW vs 63.9% under All-EW. The remedy they advocate is procedural, chosen ex ante: "we advocate NYSE breakpoints and value-weighted returns in portfolio sorts as well as cross-sectional regressions with weighted least squares" (§4, p.2071). Nowhere is a leave-one-out or influence check proposed. The paper also warns of the opposite flexibility: regressions "with many variables are excessively flexible … two individually insignificant variables that are highly correlated can appear significant when used together" (p.2027). What the paper *does* give that is closer to my inference is the investment-capacity measure "min_i{Me_i/|w_i|}" (§2.3.2, p.2030): EW momentum low-decile capacity 0.02% of aggregate cap vs 5.95% VW — a result hinging on tiny names has no capacity, which is the economic reason to distrust it. If the leave-one-name-out rule is kept, it must be labelled "chosen a priori, by analogy to HXZ", not attributed.

### Own limitations, assumptions, data
- CRSP/Compustat, **January 1967–December 2016, 600 months**, financials and negative-BE excluded, no price screen, microcaps *included* (§2, p.2025). Decile sorts, 1/6/12-month horizons for monthly sorts; Newey-West t.
- Tests are on *raw* high-minus-low average returns, not alphas (JKP's critique below).
- Multiple-testing cutoffs heuristic (fn 9). Results are "quantitatively similar" in the original shorter samples (34.7% vs 35%, p.2033), so not an extended-sample artefact.
- No transaction costs are modelled; the microcap argument is capacity and dispersion, with costs cited to Novy-Marx & Velikov (p.2027).
- Dropping microcaps entirely lowers replication further to 30.5% (p.2033).
- Commonality: PC1 explains 25.9% of the 158 replicated anomalies' variance; within-category 53–60% except intangibles (§3.3, p.2070–71).

### Where it breaks for AMOS
- Nothing in the method transfers directly: decile sorts need thousands of names; AMOS has tens. "NYSE breakpoints" has no analogue in a small, multi-asset universe.
- What does transfer is the *category* result: "102 of 106 anomalies (96%) fail to replicate" in trading frictions — liquidity, turnover, Amihud, idiosyncratic/total volatility, max daily return, short-term reversal, high-low spread (p.2020–21). These are precisely the daily-bar, price-and-volume-derived signals a technical hunt on crypto/fx/single equities would generate. The paper's prior against them is strong and was not used.
- The protocol lesson transfers in spirit: the weighting and breakpoint choice decides the verdict (35% vs 58.6%), so a hunt must fix its aggregation rule before looking. For AMOS the analogues are equal vs notional weighting across bucket members and whether a bucket's spread is computed over all members or a filtered set.

### Replications, critiques, follow-ups
- Jensen, Kelly & Pedersen (2023), "Is There a Replication Crisis in Finance?", JF 78(5), 2465–2518, https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13249 (NBER w28432) — Bayesian hierarchical model over 153 factors in 93 countries; most factors replicate, hold up out of sample, and are strengthened by the number of factors. Their methodological objection: HXZ test raw returns, "but if we wish to learn about 'anomalies,' economic theory dictates the use of risk-adjusted returns"; a positive but attenuated post-publication alpha "is the expected outcome based on Bayesian learning."
- Chen & Zimmermann (2022), "Open Source Cross-Sectional Asset Pricing", Critical Finance Review 11(2), 207–264, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3604626 — for 161 characteristics clearly significant in the original papers, 98% reproduce at t > 1.96 when the original method is followed; slope of reproduced on original t = 0.88, R² = 82%. The disagreement with HXZ is which protocol counts as replication.
- Secondary commentary: https://antoniomarrazzo.substack.com/p/the-replication-crisis-paper-that (summarises the HXZ vs CZ/JKP split as 36% vs 98–100%).

### What we should have used
The trading-frictions failure rate as an explicit prior against volume/volatility/reversal signals, and the investment-capacity statistic min(Me_i/|w_i|) as a mechanical capacity screen; the paper does not supply the leave-one-out rule we credited to it.

---

## 4. Chen & Velikov — Zeroing in on the Expected Returns of Anomalies

**Citation (from the text).** Andrew Y. Chen (Federal Reserve Board) and Mihail Velikov (Pennsylvania State University), "Zeroing in on the Expected Returns of Anomalies", SSRN 3073681, draft dated **September 27, 2021**, "First posted to SSRN: November 2017" (p.1). Published in *Journal of Financial and Quantitative Analysis* 58(3), 2023, 968–1004 (https://www.cambridge.org/core/services/aop-cambridge-core/content/view/945133D5A3ECEEAF466AEE91551FD225/S0022109022000874a.pdf/zeroing-in-on-the-expected-returns-of-anomalies.pdf). The abstract numbers (4 / 10 / 20 bps) are unchanged in print.

### Attributions

**(a) "net of effective bid-ask spreads, post-publication decay and the modern era, the strongest anomalies keep ~10 bps" — ACCURATE.**

Abstract: "Net of these effects, the average anomaly's expected return is a measly 4 bps per month. The strongest anomalies net at best 10 bps after controlling for data-mining. Several methods for combining anomalies net around 20 bps."

The chain (Table 2, bps/month, cost-mitigated EW-allowed): gross in-sample 61 → net in-sample 44 → post-publication 9 → post-pub & post-2005 **4 (SE 2)**. Value-weighted only: **−2**. Original-paper implementations are unprofitable even in sample (68 gross, 74 bps return reduction, −7 net). Strongest: out-of-sample regression slope 0.44 (gross) → 0.28 (post-2005) → 0.07 (net, cost-mitigated), "implying a 93% decay" so the 90th-percentile in-sample net return of 91 bps implies ~6 bps (§4.1, p.19); empirical Bayes 90th-percentile 13.4 bps (ν=100) / 12.0 (ν=4), VW 13.0 / 10.7 (Table 4). "only 14 out of 204 anomalies produce t-stats > 2.0 in absolute value, not far from the 10 implied by a model in which there is no predictability" (§4.2.2, p.25).

**(b) "used to say a found edge is a shrinking edge" — PARTLY ACCURATE.**

The paper's own decomposition is three-way and the attribution collapses it into one: "the gross return is about 15% publication bias … trading costs account for another 40%, and … the remaining net returns (45%) are traded away over time" (§7, p.37). Two of those three are not "shrinkage after finding": costs were always there, and selection bias means the edge was never as large as measured — the empirical-Bayes section is about that, "mining for large mean returns also selects for large realizations of noise" (§4, p.18). The "traded away" 45% is the shrinking-edge claim and it is supported (Figure 5: trailing 5-year net return falls "from about 45 bps 5 years before publication to around 10 bps afterwards", p.16; Figure 8 inflection "around 2003"). The paper also refuses the strong form: "We cannot rule out the existence of profitable long-short strategies" (p.5), citing FNW's 210 bps/month "if trading on microcaps is allowed".

### Own limitations, assumptions, data
- 204 anomalies from Chen-Zimmermann (April 2021 release); CRSP monthly; HF effective spreads (TAQ/ISSM) 1983–2020, LF proxies before; cost = effective half-spread paid each time a weight changes (§2.2).
- Omits price impact and short-sale fees: "short-sale costs average roughly 10-20 basis points per month … and would likely wipe out the remaining profits" (p.2).
- Cost optimisation is in-sample over 21 mitigations; "Our cost-mitigated strategies exhibit look-ahead bias in the pre-2006 data" (fn 18, p.32).
- Post-2005 cutoff is a choice; "Post-2003 and post-2004 samples lead to similar results" (fn 1).
- Precision: "the standard error on an individual anomaly is on the order of 50 bps per month over a 15 year sample" (§6.2, p.36) — the whole method depends on averaging across 204.
- LF spread proxies: "Post-2003, spreads are biased upward by 25-50 basis points" vs TAQ (§2.2, p.10; Figure 2); the equal-weighted average of Gibbs, Corwin-Schultz, Abdi-Ranaldo and VoV correlates 0.90 with TAQ vs 0.85 for the best single proxy (Table 1).
- Combination strategies restricted to 58 pre-2006 anomalies, stocks below the 20th cap percentile dropped (§5.1).
- Reconciliation: FIM/BLNR institutional-cost results match once the sample period is matched (Table 7); cost-mitigated strategies *underperform* unmitigated ones post-2005, "consistent with the idea that arbitrageurs trade more on the liquid anomaly strategies" (p.31).

### Where it breaks for AMOS
- Cost scale. The paper's spread paid is 68–85 bps per side for academic implementations and 15–40 bps for cost-mitigated ones (Table 2, column c). The brief's ~11 bps round trip is far below that; the registry's crypto taker schedules (80 bps/side on BTC-USD/kraken) are *above* it. The paper's arithmetic — return reduction ≈ two-sided turnover × average spread paid — is the right model; the inputs for AMOS are not the paper's.
- Long-only removes the short-sale-fee caveat and halves the turnover base, but the half-spread-per-weight-change accounting applies unchanged.
- The empirical-Bayes shrink needs a population: ŝ = (1/T)/(σ̂²_SR + 1/T) with σ̂_SR estimated across 204 strategies (§4.2.1). With a handful of AMOS strategies σ_SR is not estimable from the estate's own data; the formula is usable only with σ_SR taken as a prior (the paper's estimate: 0.15 annualised, EW; 0.22 VW).
- The "modern era" break is US-equity microstructure (decimalisation, electronic trading). Crypto and fx have different regime breaks; a 2005 cutoff means nothing there, but the *principle* — do not estimate expected net return on data from a different cost regime — is the same thing the registry's bitemporal schedules exist for.
- The 50 bps/month standard error on one strategy over 15 years is the number that matters most: a single AMOS strategy on a 3,300-bar window cannot resolve a 10 bps/month edge.

### Replications, critiques, follow-ups
- DeMiguel, Martin-Utrera, Nogales & Uppal (2020), "A Transaction-Cost Perspective on the Multitude of Firm Characteristics", RFS 33(5), 2180–2222, https://econpapers.repec.org/article/ouprfinst/v_3a33_3ay_3a2020_3ai_3a5_3ap_3a2180-2222..htm — combining characteristics makes trades cancel, so costs raise the number of jointly significant characteristics from 6 to 15. Chen-Velikov reconcile by sample period (their Figure 8: DMNU's portfolio also flattens after 2003).
- Jensen, Kelly & Pedersen (2023), JF, https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13249 — attenuated-but-positive post-publication alpha is the Bayesian expectation, not evidence of zero; factors hold up OOS and globally.
- Frazzini, Israel & Moskowitz (2015), "Trading costs of asset pricing anomalies" (cited in paper) — size, value, momentum profitable net for a large institution; Chen-Velikov Table 7 shows the numbers agree over 1998–2013 and disagree only because 2006–2020 gross returns are −11, −4, +6 bps.
- Chen & Zimmermann, "High-Throughput Asset Pricing", https://arxiv.org/abs/2311.10685 — data-mined top-1% strategies 8.17%/yr 1983–2005 vs 2.03%/yr 2005–2020, consistent with the post-2005 collapse here.

### What we should have used
The Table 2 decomposition (gross, two-sided turnover, average spread paid, return reduction, net) as the reporting format for every candidate, and the slope 0.07 / empirical-Bayes shrink as the a-priori deflator on an in-sample net return. Separately and directly actionable: the paper's finding that the *average* of four low-frequency spread proxies beats any single one (0.90 vs 0.85 correlation with TAQ) and that single LF proxies run 25–50 bps high in modern data bears on `adaptive_apex/execution/spread_estimate.py`, which uses Corwin-Schultz alone for the fx crosses and Roll for US equities.
