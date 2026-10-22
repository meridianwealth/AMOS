# Reading report A — reversal and MA papers, read in full against the attributions

Reader: subagent A. Files read in full: Decomposing Short-Term Return Reversal.txt (1530 lines), ssrn-1605049.txt (1390 lines), Han_Yang_Zhou.txt (1549 lines), Forecasting the Equity Risk Premium_ The Role of Technical I.txt (1945 lines). Page numbers are the printed page numbers in each text. Quotes are verbatim (ligatures and extraction spacing normalised).

---

## 1. Da, Liu & Schaumburg — Decomposing Short-Term Return Reversal

**Citation (from text).** Zhi Da (Notre Dame), Qianqiu Liu (Hawaii), Ernst Schaumburg (FRB New York), "Decomposing Short-Term Return Reversal", Federal Reserve Bank of New York Staff Reports no. 513, September 2011, marked "preliminary findings". Published (web): "A Closer Look at the Short-Term Return Reversal", Management Science 60(3), 658–674, 2014. https://academicweb.nd.edu/~zda/Reversal.pdf

### Attributions

**A1. "short-term reversal is paid liquidity provision, so it survives only net of the spread" (used via Nagel).** Verdict: **PARTLY**, and the wrong part matters for a long-only estate.
- The paper does NOT say reversal is liquidity provision. Liquidity explains the LONG side only; the short side is sentiment: "liquidity shocks are likely to drive the reversals on recent losers while investor sentiment is more likely to drive reversals on recent winners" (s.7, p.27). On Nagel: "Our novel decomposition allows us to extend Nagel's (2011) analysis by showing that liquidity provision appears more important for explaining the reversal on recent losers" (p.5).
- The long-side mechanism is regime-conditional: the long-leg alpha loads "positively and significantly on the lagged detrended Amihud and lagged realized volatility on the S&P500 index" (p.25, Table 8 Panel C). "it is easier to provide liquidity as a buyer (since you need to own the stock first in order to provide liquidity as a seller)" (p.25).
- "Survives net of the spread" is not their framing. One cost figure: turnover x quoted spread, "46 x 90.2% + 43 x 90.8% = 80.5 basis points per month", against a DR-strategy 3-factor alpha of 1.34%/month, "transaction cost adjusted alpha ≈ 0.54% per month, t-value of 3.9" (p.23). No impact, no commission. This net figure is for the DR-sorted strategy, not the raw price-reversal strategy, whose alpha is **0.33%/month, t = 1.37** (Table 4 Panel A) — below the 0.80% cost.

**Numbers to carry.** Decomposition 1982–2009 monthly (Table 2A): total π = 0.53% (t 2.66); across-industry Ωm = −0.30% (t −4.15); Ωµ ≈ 0.00%; cash-flow ΩCF = −0.47% (t −8.22); residual ΩDR = 1.29% (t 9.32). Sub-periods (2B): π = 1.18% (t 4.74) 1980s; **0.12% (t 0.42) 1990s; 0.40% (t 0.90) 2000–09**. Strategies (Table 4): standard decile L/S raw 0.67%, 3F alpha 0.33% (t 1.37), 5F −0.19%; within-industry 3F 0.92% (t 5.11); DR-sorted 3F 1.34% (t 9.28), 5F 0.91%. Decay (Table 5A): 1.57% month 1, 0.40% month 2, ≈0 after. Turnover ≈90%/month; spreads 46/43 bps in extreme deciles (Table 6).

**Formulas.** w_it = −(1/N)(r_{i,t−1} − r^M_{t−1}) (eq 1); π_t = −(1/N) Σ (r_{i,t−1} − r^M_{t−1}) r_it (eq 2); split into within-industry π^j and across-industry Ω_m (eqs 3–5); Campbell–Shiller r = µ + CF + DR (eq 6) gives Ω_µ, Ω_CF, Ω_DR (eqs 7–8); scale by M_t = ½ Σ|w| (eq 9). CF from analyst revisions (eqs 10–11; ρ = 0.95, ψ = 5%); DR = r − µ − CF (eq 12), "non-cash-flow news" incl. measurement error.

### Answer to the QUESTION (oscillator-extreme on daily closes, no volume)
1. A raw price extreme is the paper's STANDARD strategy, a mixture of opposite signs: industry momentum (−), cash-flow under-reaction (−, "about 89% of the total reversal profit" in absolute terms, p.3), non-fundamental residual (+). "the standard reversal profit becomes smaller and insignificant after the 1980s" (p.16). A price-only oscillator cannot separate a move with news (continues) from one without (reverts). The separator in this paper is a news/cash-flow proxy, NOT volume. Volume is never a signal here; turnover/Amihud are characteristics (Table 6) and a lagged aggregate regime variable (Table 8).
2. Volume-conditioning: **NOT ADDRESSED**. Addressed and transferable: (a) demean within the peer group before ranking (industry here; asset class for us) — alone lifts alpha 0.33% → 0.92%; (b) the long leg is the liquidity-compensated leg and is stronger when lagged illiquidity and realized vol are high — a regime-conditional long-only rule.
3. The identity is cross-sectional, monthly, N-stock ("holds as an identity both period-by-period and on average", p.10). It says nothing about a single-instrument daily oscillator; transfer is by analogy only.

### Limitations, assumptions, data
US stocks with I/B/E/S coverage, price ≥ $5, Jan 1982–Mar 2009, MONTHLY, ~2,350 stocks/month, ~75% of US cap. 11 industries. Expected return from rolling 5-yr FF3 betas with full-sample premia (p.11). DR is a residual (p.14). Cost = quoted spread x turnover only. Preliminary staff report.

### Where it breaks for AMOS
- No analyst forecasts for crypto/fx: the CF component (89% of the mass) is unmeasurable, so a price-only screen is the strategy shown insignificant since 1990 in liquid names.
- Monthly cross-section of thousands vs daily single instruments among tens; L/S vs long-only; 43–46 bps/month spread cost vs 80 bps/side crypto.
- Sign may flip in crypto at short horizons: Liu–Tsyvinski find Bitcoin's weekly return positively predicts 1–4 week returns; Dobrynskaya finds crypto momentum to ~1 month then reversal; Zaremba et al. 2021 find the daily reversal "more pronounced among small cryptocurrencies".

### Replications / critiques (web)
- Hameed & Mian 2015 JFQA 50, 89–117: intra-industry reversals "driven by order imbalances and noninformational shocks", "stronger following aggregate market illiquidity". https://econpapers.repec.org/RePEc:cup:jfinqa:v:50:y:2015:i:1-2:p:89-117_00
- Medhat & Schmeling 2022 RFS 35(3), 1480–1526: reversal only among LOW-turnover stocks; high-turnover show short-term MOMENTUM, strongest in largest/most liquid names. https://ideas.repec.org/a/oup/rfinst/v35y2022i3p1480-1526..html — direct answer to "is volume-conditioning required": without turnover you cannot tell the sign.
- Conrad, Hameed & Niden 1994 JF 49, 1305–1329: high-volume losers reverse more; low-volume continue.
- Cheng, Hameed, Subrahmanyam & Titman 2017 JFQA (institutional exits). https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/shortterm-reversals-the-effects-of-past-returns-and-institutional-exits/7B9F21C81D419D4C51430E2CC376A649
- Nagel 2012 RFS 25(7), 2005–2039. https://econpapers.repec.org/RePEc:oup:rfinst:v:25:y:2012:i:7:p:2005-2039
- Crypto: Zaremba et al. 2021 IRFA 78 https://ideas.repec.org/a/eee/finana/v78y2021ics1057521921002349.html ; Dobrynskaya https://conference.hse.ru/files/download_file_ex?hash=FAE0AB2DC7A67656E89A0B1CB27D8C7D&id=3B5EE9A5-0B18-458A-9458-B4ED0F6C6664 ; Liu & Tsyvinski NBER w24877 https://www.nber.org/system/files/working_papers/w24877/w24877.pdf

### Should have used
Within-group demeaning before ranking, and the regime gate (lagged illiquidity/realized vol) on the long leg — implementable without analysts. And Table 2 Panel B as the prior: price-only reversal in liquid names has had t < 1 since 1990.

---

## 2. de Groot, Huij & Zhou — Another look at trading costs and short-term reversal profits

**Citation (from text).** Wilma de Groot (Robeco), Joop Huij (Robeco; RSM Erasmus), Weili Zhou (Robeco), SSRN 1605049, "This version: July 2011". Published J. Banking & Finance 36(2), 371–382, 2012. https://ideas.repec.org/a/eee/jbfina/v36y2012i2p371-382.html

### Attributions

**B1. "costs decide it; 30–50 bps/week net in large caps with smarter construction; cost impact mostly excessive trading in small caps".** Verdict: **ACCURATE** for the headline; two qualifications.
- "the impact of trading costs on the strategies' profitability can largely be attributed to excessively trading in small cap stocks" (abstract). "reversal strategies generate 30 to 50 basis points per week net of trading costs" (abstract).
- Numbers (Tables 4–5, Nomura costs, weekly bps, 1990–2009): standard quintile L/S, 1,500 largest: gross 61.7, net **−103.7**, turnover 677%/wk; 500: gross 71.9, net −3.0; 100: gross 84.2, net 31.5 (t 3.7). Smart (hold until rank crosses 50th pct): 1,500 net −17.6; **500 net 30.5 (t 4.1), turnover 326%; 100 net 53.1 (t 6.4)**. Trade-rule sweep (Table 9): 20.1–35.3. Europe (Table 6): only 100 largest + smart positive, 21.6 (t 2.3).
- Qualification 1: over **2000–2009** (Table 8) smart-500 net is **22.1 bps, t = 1.7** — not significant at 5%; smart-100 is 59.0 (t 4.1). Modern-era evidence outside ~100 mega-caps is marginal by the paper's own table.
- Qualification 2: returns are "in excess of the equally-weighted return of all stocks in the cross-section" (p.14); the long leg alone (smart-500 13.7, smart-100 28.6 net) is excess-over-peers, not absolute.

**B2. "used to build a screen arm that charges the round-trip spread per position flip".** Verdict: **PARTLY** — charges a different thing and omits the paper's main lever.
- The cost is not a spread. Nomura model, App. B eq (4): **C_i = a + b1·spread_i + b2·(Trsize_i/volume_i) + b3·volatility_i + ε_i**, calibrated quarterly 1995–2009 on ~500,000 trades, decomposed into "the instantaneous impact due to crossing the bid-ask spread … the permanent impact … the temporary impact" (p.29), plus commission "5 basis points rate per trade … during the 1990s and a 3 basis points rate over the most recent 10 years" (p.8), USD 1m trade/stock, "closed within one day"; the model "imposes a quadratic relation between trading volume and transaction costs" (p.11). Costs looked up per stock per day by volume decile (Tables 1–3; 500-largest Nomura single-trip avg 25 bps D1 down to 6 bps D10) and charged on every entry and exit.
- Keim–Madhavan (App. A eqs 2–3): extraction garbled; visible buy coefficients 0.767, 0.336 (NASDAQ), 0.092, 0.084, 13.807 (on 1/P); sell 0.505, 0.058, 0.1214, 0.059, 6.1537 — verify against KM 1997 Table 5. KM yields NEGATIVE costs for liquid stocks ("negative cost estimates for almost half of the stocks in our sample during 2007", p.10); floored at zero.
- Missing lever: the construction rule. "Replacing a stock that moved from the top quintile to the second quintile only increases the profitability … if the costs of the buy and sell transactions are less than 15 [= (6 − 1) * 3] basis points together" (p.17). A flat round-trip per flip with a naive flip rule tests the strategy they show FAILS; the headline comes from halving turnover.
- They note and conservatively ignore a liquidity-provision discount: "the trading costs that are associated with a reversal strategy are likely to be somewhat lower … To be conservative we assume that there is no liquidity-provision premium" (p.9).

### Limitations, assumptions, data
1,500 largest US (Citigroup BMI) Jan 1990–Dec 2009 daily, FactSet; Europe 1,000 largest 1995–2009. Signal = past 5-day return, quintiles, EW, skip one day, daily rebalance (p.14). Cost model excludes "opportunity costs that result from unfilled trades" (p.29); KM coefficients from 1991–93; crisis periods may understate cost (checked by exclusion); FF regressions on weekly returns adj R² ≤ 5% (Table 10).

### Where it breaks for AMOS
- Arithmetic: gross 60–85 bps/WEEK at ~677% weekly turnover (≈3.4 round trips/wk). At 160 bps RT crypto the strategy is dead by two orders of magnitude; even smart (≈1.6 RT/wk) needs < 40 bps RT. Our 11 bps RT on equities/fx is in their Nomura D7–D10 range — the regime in which the result holds, but only for the mega-cap universe with turnover halved.
- Cross-sectional L/S across hundreds vs long-only among tens; weekly formation/daily rebalance vs daily bars with flips.
- Medhat & Schmeling 2022: the largest, most liquid US stocks show short-term MOMENTUM after a turnover sort — cuts against "reversal profits appear to be the highest among this group" (p.16).

### Replications / critiques (web)
- Novy-Marx & Velikov 2016 RFS 29(1), 104–147. https://www.nber.org/papers/w20721
- Chen & Velikov 2023 JFQA 58(3), 968–1004: net of spreads, post-publication, modern era "the average anomaly's expected return is 4 bps per month". https://www.cambridge.org/core/services/aop-cambridge-core/content/view/945133D5A3ECEEAF466AEE91551FD225/S0022109022000874a.pdf/zeroing-in-on-the-expected-returns-of-anomalies.pdf
- Blitz, Huij, Lansdorp & Verbeek 2013 JFM 16(3), 477–504 (same Robeco group, not independent). https://ideas.repec.org/a/eee/finmar/v16y2013i3p477-504.html
- Medhat & Schmeling 2022 (above); Hühn 2019 RFE https://onlinelibrary.wiley.com/doi/10.1002/rfe.1037

### Should have used
Hold-until-median (Table 9: net rises monotonically as turnover falls 479% → 170%), a per-instrument cost by liquidity bucket rather than one spread, and Table 8B's t = 1.7 as the modern-era prior.

---

## 3. Han, Yang & Zhou — A New Anomaly: The Cross-Sectional Profitability of Technical Analysis

**Citation (from text).** Yufeng Han, Ke Yang, Guofu Zhou, JFQA 48(5), Oct 2013, 1433–1461, doi:10.1017/S0022109013000586.

### Attributions

**C1. "MA timing works on high-vol sorts; abnormal returns rise with volatility; greater than momentum's for high-vol portfolios".** Verdict: **ACCURATE** as stated, with the paper's two exceptions.
- "the 10 MAP returns are positive and are increasing with the volatility deciles (except for the highest decile), ranging from 8.42% per annum to 18.70% per annum" (p.1435). CAPM alphas 9.31–21.76%, FF3 9.80–23.54% (Table 2). "the momentum anomaly earns roughly 12% annually, substantially less than the abnormal returns earned by the MA timing strategy on the highest-volatility decile portfolio" (p.1435).
- Exception 1: top decile below the 9th (18.32 vs 21.76); distance-to-default top decile drops to 1.76% ("trendless depressed prices", p.1444).
- Exception 2: the vol gradient is a short-lag phenomenon. "the magnitude of the abnormal returns does decrease as the lag length increases … and accelerates after L = 20" (p.1445). High–Low FF alpha: 10.25 (t 6.33) L=20; 7.06 L=50; **3.32 (t 1.81) L=100; 2.66 (t 1.41) L=200** (Table 4).

**C2. "prior that ma_cross shapes should be looked at first on high-volatility names".** Verdict: **PARTLY**.
- The rule is price vs its own single MA, not a two-MA cross: "if the last closing price P_jt−1 is above the MA price A_jt−1,L, we will invest in the decile portfolio j … otherwise … the 30-day T-bill" (p.1437, eq 2); A_jt,L = (1/L) Σ_{i=0}^{L−1} P_jt−i (eq 1), L = 10 main.
- Assets are equal-weighted CRSP volatility-decile PORTFOLIOS (annual sort on prior-year daily sd), not single names. Own concern: "CRSP volatility decile portfolios are equal weighted, which raises a concern about the larger role the small stocks play" (p.1446); fix is VW SIZE deciles where the largest decile alpha is "only 3%–5% per annum" (p.1446).
- Mechanism named: information uncertainty; the biggest spread is the credit-rating sort (24.59%), not volatility (p.1444).
- The prior holds only for L ≈ 10–50 and as a statement about diversified portfolios of such names.

**Formulas.** MAP = R̃ − R (eq 3); daily CAPM (eq 4) and FF3 (eq 5) with Newey–West t; 4-factor (eq 7); Treynor–Mazuy (eq 8), Henriksson–Merton (eq 9); cost-adjusted eq (6): charge τ at each switch; **BETC** = τ at which mean MAP = 0, Table 6: MA(10) 28.80–64.47 bps/trade; MA(50) 48.01–111.52; MA(200) 33.80–76.35; MA(10) trades ~19–27% of days, MA(200) ~2–3%.

### Limitations, assumptions, data
Daily, July 1 1963–Dec 31 2009, CRSP NYSE/AMEX EW vol deciles (main), VW size deciles (robustness). "Determining the appropriate transaction cost level is always a difficult issue" (p.1448); fn 11 "unlikely to get resolved in our exploratory study". Fn 8: lag–profit relation "is no longer true for 3-day and 5-day lag lengths". "we acknowledge that we have examined only a few portfolio sortings" (p.1444). HM timing control (Table 9B): low-decile alphas become insignificant; high deciles keep 5.50–9.06%. Lagged market factors added "to deal with stale prices" (fn 6) — stale-price autocorrelation of EW daily indices acknowledged, not resolved.

### Where it breaks for AMOS
- Portfolio index vs single name: a daily EW index of small stocks has induced positive autocorrelation (stale prices, averaged bid–ask bounce) a 10-day MA exploits and no single tradable instrument has. Huang & Huang 2020 JEF 57, 16–32: MA profitability "reduces on tradable ETFs than on non-tradable indices". https://ideas.repec.org/a/eee/empfin/v57y2020icp16-32.html
- Cost gate by the paper's own table: τ = 80 bps/side on crypto exceeds every MA(10) BETC (max 64.47) and the high-decile BETCs at every lag; only MA(50) low-vol deciles (92–112) clear. On 5.5 bps/side equities/fx the gate passes. The "high-vol first" prior and our crypto cost are in direct conflict.
- Exit to T-bills (long-only with cash) transfers.

### Replications / critiques (web)
- Zakamulin 2014 JAM 15, 261–278; 2018 IRF 18(2), 317–327: MA timing "at best only marginally better than … buy-and-hold", statistically "indistinguishable" once look-ahead removed. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2743119 ; https://link.springer.com/article/10.1057%2Fjam.2014.25
- Zakamulin & Giner 2020 QF 20(6), 985–1007: MA and MOM largely equivalent. https://ideas.repec.org/a/taf/quantf/v20y2020i6p985-1007.html
- Han, Zhou & Zhu 2016 JFE 122, 352–375 (same authors). https://ideas.repec.org/a/eee/jfinec/v122y2016i2p352-375.html
- No independent replication on tradable single names found.

### Should have used
Table 6 (BETC per trade by decile and lag) as the cost gate; Table 4's random-switching control as the null; the finding that the vol gradient is insignificant for L ≥ 100.

---

## 4. Neely, Rapach, Tu & Zhou — Forecasting the Equity Risk Premium: The Role of Technical Indicators

**Citation (from text).** Christopher J. Neely (FRB St Louis), David E. Rapach (Saint Louis U.), Jun Tu (SMU), Guofu Zhou (WUSTL), FRB St Louis WP 2010-008H, March 2010, revised Aug 3 2013. Published Management Science 60(7), 1772–1791, 2014. https://ideas.repec.org/a/inm/ormnsc/v60y2014i7p1772-1791.html

### Attributions

**D1. "technical indicators forecast the equity premium in predictive regressions, matching macro; complementary over the cycle".** Verdict: **ACCURATE**.
- "Technical indicators display statistically and economically significant in-sample and out-of-sample forecasting power, matching or exceeding that of macroeconomic variables" (abstract). "technical indicators better detect the typical decline in the equity risk premium near business-cycle peaks, while macroeconomic variables more readily pick up the typical rise … near cyclical troughs" (abstract).
- Numbers: 13/14 significant in-sample; "a buy signal predicts that the next month's equity risk premium is higher by 48 to 94 basis points" (p.9); R² 0.34–1.03%, MA(2,12) largest (Table 2). OOS 1966–2011: all 14 R²_OS positive, max 0.80% VOL(1,12), 0.78% MA(2,12); PC-TECH 0.65%; PC-ALL 1.79% (Table 4). PC-ALL **11.24% in recessions, −2.80% in expansions** (p.22). CER gains up to 317 bps, 282 net of 50 bps costs (Table 5).

**D2. "support that MA-cross signals are legitimate predictors (ma_cross shape)".** Verdict: **PARTLY**.
- Shape matches: S_t = 1 if MA_s,t ≥ MA_l,t (eq 4), MA_j,t = (1/j) Σ_{i=0}^{j−1} P_t−i (eq 5), s = 1,2,3, l = 9,12 — in MONTHS, on the S&P 500 level. "We compute technical indicators using monthly data … In ongoing research, we are investigating the use of weekly and daily data" (fn 7, p.8). Daily single-name use is explicitly outside the paper.
- It is a regime signal: "predictability is highly concentrated during recessions for all of the technical indicators" (p.9); in-sample R²_EXP negative for 12/14 technical indicators (Table 2); OOS expansion R² negative for 12/14 (Table 4). Buy signals "between 66% and 72% of the time" (p.8).
- "Legitimate" rests on one-sided HC t with wild-bootstrap p-values for Stambaugh bias (p.5) and a Clark–McCracken reality check over 31 forecasts "with a bootstrapped p-value of 0.03" (p.23). Fn 3: Amihud–Hurvich / Campbell–Yogo inferences "qualitatively similar to those based on the wild bootstrap".

**Formulas.** r_t+1 = α_i + β_i x_i,t + ε (eq 1); S replacing x (eq 10); momentum S = 1 if P_t ≥ P_t−m, m = 9,12 (eq 6); OBV eqs 7–9; PC regressions eqs 12–14, K by adj R²; sub-sample R²_c (eq 11); OOS recursive eqs 23–25 vs historical average eq 26; R²_OS and Clark–West MSFE-adjusted; CER = µ − ½γσ², γ = 5, w_t = (1/γ) r̂/σ̂², 5-yr variance window, **w ∈ [0, 1.5]** (eq 29; fn 31 "preventing more than 50% leverage").

### Limitations, assumptions, data
S&P 500 log excess return, monthly, 1950:12–2011:12; Goyal–Welch macro set; Google Finance volume; OOS 1966:01–2011:12 (552 obs). Monthly only. Recession-concentrated. Asset allocation allows 1.5x leverage. In-sample R² ≈ 0.5–1% monthly on an index. Elliott–Müller: "little evidence of structural instability" (fn 13).

### Where it breaks for AMOS
- Aggregate index monthly vs single crypto/fx/equity names daily: 1% monthly index R² does not survive single-name noise; no daily evidence offered.
- Value is a recession/peak signal on US equities; crypto/fx have no such anchor; economic value partly from w up to 1.5, which a no-leverage cap removes.

### Replications / critiques (web)
- Goyal, Welch & Zafirov 2024 RFS 37(11), 3490–3557: of 29 post-2008 predictors "more than one-third … no longer have empirical significance even in-sample"; the Neely et al. technical indicators are among the few retaining OOS performance (per search extract — verify in paper). https://academic.oup.com/rfs/article/37/11/3490/7749383
- Baetje & Menkhoff 2016 IJF: technical indicators "deliver stable economic value … 1966 to 2014", Sharpe 0.55 after costs. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2737275
- Dichtl, Drobetz, Neuhierl & Wendt 2021 IJF 37(1), 72–94: under multiple-testing control "almost all equity premium forecasts fail to beat the mean out-of-sample"; only sum-of-the-parts survives. https://ideas.repec.org/a/eee/intfor/v37y2021i1p72-94.html
- Zakamulin 2014/2018 (above).

### Should have used
The recession-concentration tables (expansion R² negative) and fn 7 (monthly only): the paper licenses ma_cross as a monthly index regime flag, not a daily single-name predictor. Secondarily, the wild-bootstrap size correction for persistent-predictor regressions.

---

## Summary table

| Paper | Attribution | Verdict | Load-bearing correction |
|---|---|---|---|
| Da, Liu & Schaumburg 2011/2014 | reversal = paid liquidity provision, survives only net of spread | PARTLY | Liquidity explains the LONG leg only, conditionally on lagged illiquidity/vol; short leg is sentiment. Price-only strategy insignificant since 1990 (t 0.42, 0.90); the net-of-cost claim is for the DR-sorted strategy needing analyst cash-flow news |
| same | implication for oscillator-extreme screen, no volume | NOT ADDRESSED (volume); ADDRESSED (news) | Separation is by cash-flow news, not volume; within-group demeaning and a regime gate transfer. Medhat–Schmeling: without turnover you cannot know the sign |
| de Groot, Huij & Zhou 2011/2012 | costs decide; 30–50 bps/wk net in large caps, smart construction | ACCURATE | 30–50 is 1990–2009 on the 500/100 largest; 2000–09 smart-500 is 22.1 bps, t 1.7 |
| same | screen charges round-trip spread per flip | PARTLY | Paper charges per-stock volume-decile impact model (spread + impact + commission); result comes from halving turnover via hold-until-median. At 160 bps RT crypto the arithmetic is hopeless |
| Han, Yang & Zhou 2013 | MA timing works on high-vol sorts, rises with vol, beats momentum | ACCURATE | except top decile; gradient dies for L ≥ 100 (t 1.81, 1.41) |
| same | prior: ma_cross first on high-vol names | PARTLY | Rule is price-vs-single-MA on EW decile PORTFOLIOS; BETC table: 80 bps/side exceeds every MA(10) break-even |
| Neely, Rapach, Tu & Zhou 2013/2014 | technical indicators forecast ERP, match macro, complementary | ACCURATE | — |
| same | support for ma_cross as legitimate predictor | PARTLY | Monthly S&P 500 only (fn 7); expansion R² negative 12/14; value partly from 1.5x leverage; Dichtl et al. 2021: most such forecasts fail under multiple-testing control |
