# Reading report D — Blitz & van Vliet 2007, Novy-Marx 2016, Daniel & Moskowitz 2014

Read in full from the three assigned text files. Quotes are verbatim; OCR word-breaks silently repaired.

---

## 1. ssrn-980865 — Blitz & van Vliet, The Volatility Effect

**Citation (from the text).** David C. Blitz and Pim van Vliet, "The Volatility Effect: Lower Risk without Lower Return", ERIM Report Series ERS-2007-044-F&A, July 2007 (first draft December 2006, this version April 2007). Published as Journal of Portfolio Management 34(1), Fall 2007, pp. 102–113 (JPM reference taken from Novy-Marx's bibliography, ref. [6]).

### Attributions

| Attribution | Verdict | Evidence |
|---|---|---|
| "global low-vol minus high-vol decile alpha spread ~12% a year 1986–2006" | ACCURATE | Abstract: "The annual alpha spread of global low versus high volatility decile portfolios amounts to 12% over the 1986-2006 period." §III: "The combined alpha spread for the low risk minus high risk portfolio amounts to 12.0%." Sample: month-ends "starting in December 1985 and ending in January 2006" (§II). It is a CAPM alpha against an equal-weighted universe; FF-adjusted spread is 8.1% (§V, Table 5). |
| "explanations: leverage restrictions, inefficient two-step investment, behavioural biases" | ACCURATE | Abstract: "(i) leverage restrictions, (ii) inefficient two-step investment processes, and (iii) behavioral biases of private investors." §VII. Offered as "Possible explanations", none tested. |
| Use: low-vol tercile's ALPHA on the universe as a screen | PARTLY | The paper's unit is an equal-weighted decile of ~200 large-caps ranked on "past 3 year volatility of weekly returns", monthly rebalanced, alpha from CAPM/FF time-series regression (eq. 2). A tercile of tens of instruments spanning crypto/fx/equities is not that object. |
| Use: planted world with Sharpe 0.9 (lowest vol) to 0.1 (highest) | PARTLY | Table 1 Sharpe D1→D10: 0.72, 0.57, 0.59, 0.44, 0.36, 0.37, 0.34, 0.41, 0.17, 0.05 (universe 0.40). Declining but not monotone. "the relation between historical volatility and subsequent return appears to be rather weak, except for a large underperformance of the bottom decile"; "their Sharpe ratios are driven primarily by the standard deviation in the denominator" (§III). |

**Numbers.** 12% matches. D1 raw excess return 7.3% vs universe 6.0% (+1.3%); D1 alpha 4.0% (t 3.1), D10 alpha −8.0%; betas 0.56 / 1.58; D1 SR 0.72 vs market 0.40 (5% significant); regional spreads 13.8% US, 10.2% Europe, 10.5% Japan; FF-adjusted 8.1% global, 7.0% US; 1-year-vol variant 11.2%; beta-sorted "about 3-7 percent smaller". US: "the top decile of low risk stocks underperforms relative to the market" in raw return (§IV).

**Statistics.** None implemented by me. Paper's Sharpe test: Jobson-Korkie (1981) with Memmel (2003) correction, eq. (1) (OCR-garbled; fragments match the standard form):

    z = (SR1 − SR2) / sqrt( (1/T) · [ 2(1 − ρ12) + ½ (SR1² + SR2² − 2 SR1 SR2 ρ12²) ] )

asymptotically N(0,1). Alphas: "Ri = αi + βi Rm + si SMB + hi HML + εi (2)", significance "in the straightforward manner from the regression" (plain OLS t).

### Limitations, assumptions, data
- FTSE World Developed constituents, ~2,000 large-caps, monthly rebalance, equal-weighted (cap-weighted "similar", not shown), "transaction costs are ignored throughout".
- Log excess returns over local risk-free = fully currency hedged (fn i).
- Scores compared "without imposing sector or country restrictions"; they flag country domination.
- Both halves 1986–95 and 1996–2005 show the effect; larger in the later half.
- Leverage: "50% leverage needs to be applied in order to obtain the same level of volatility as the market."

### Breaks for AMOS
1. Alpha is not return. Long-only, no leverage collects raw return: +1.3% globally, negative vs market in the US. "Exploiting the volatility effect is not easy for ... investors who ... are either not allowed or willing to apply leverage" (§VIII).
2. Half the alpha is the short side (D10 −8.0% vs D1 +4.0%; Novy-Marx: 57 of 68 bps from the short side).
3. Cross-asset-class sort = asset-class sort (low tercile is fx, high is crypto). Sort within class.
4. Breadth: deciles of ~200 vs terciles of ~10; the Sharpe gain is partly diversification.
5. 3-year weekly vol, monthly rebalance, no costs; 80 bps/side crypto cost is outside the regime.

### Replications / critiques
- Li, Sullivan, Garcia-Feijóo (2014) FAJ 70(1): no anomalous returns for equal-weighted long-short; alpha largely eliminated without low-priced stocks; transaction costs. https://www.ssrn.com/abstract=1738316
- Bali & Cakici (2008) JFQA 43: no robust IVOL-return relation; depends on breakpoints, weighting, screens. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=922092
- Fama & French (2016) RFS 29(1): RMW/CMA capture low-β and low-vol returns. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2503174
- Schneider, Wagner, Zechner (2020) JF 75(5): coskewness renders BAB/BAV alphas insignificant. https://onlinelibrary.wiley.com/doi/10.1111/jofi.12910
- Defence: Blitz, van Vliet, Baltussen (2020) JPM 46(2). https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3442749 ; Blitz & Vidojevic (2017) JEF 43. https://www.sciencedirect.com/science/article/abs/pii/S0927539817300476
- Crypto, contradictory: Burggraf & Rudolf (2021) FRL 40: >1,000 coins 2013–2019, "High volatility cryptocurrencies yield a higher return than low volatility cryptocurrencies". https://www.sciencedirect.com/science/article/abs/pii/S154461232030667X ; FRL 2026 "Revisiting the low-volatility anomaly in cryptocurrency markets" finds the opposite post-2017 for spot coins. https://www.sciencedirect.com/science/article/abs/pii/S1544612326003818

### Should have used
The Jobson-Korkie-Memmel Sharpe-difference z (eq. 1) as the long-only verdict statistic, not an alpha; and the paper's double-sort design translated to "sort within asset class".

---

## 2. UDE_160323 — Novy-Marx, Understanding defensive equity

**Citation.** Robert Novy-Marx, "Understanding defensive equity", University of Rochester and NBER, March 2016 (revision of NBER WP 20591, October 2014). No peer-reviewed journal version found by search. https://www.nber.org/papers/w20591 ; https://www.ssrn.com/abstract=2513151

### Attributions

| Attribution | Verdict | Evidence |
|---|---|---|
| "high-vol and high-beta stocks tilt to small, unprofitable growth firms; those tilts explain the poor performance of aggressive stocks and the abnormal performance of defensive strategies" | ACCURATE | Abstract verbatim: "High volatility and high beta stocks tilt strongly to small, unprofitable, and growth firms. These tilts explain the poor absolute performance of the most aggressive stocks ... these tilts also drive the abnormal performance of defensive equity". |
| Use: BOUND as "real as a cross-name tilt and partly a quality premium in disguise" | PARTLY | "Partly" understates: "accounting for size, relative valuations, and profitability completely explains the performance of defensive strategies" (§1); the FF3 alpha is "not indicative of a distinct anomaly, but simply a repackaging of an old, well known failure of the model" (§2.1). "Real as a tilt" only weakly: "This is not to say that an individual would not have benefited ... Defensive strategies are, however, an inefficient way to exploit these premia". "Quality" is my word; the paper's is operating profitability (GP−SGA)/A plus size and B/M. |

**Numbers.** Vol quintile L−H: raw 0.35%/mo (t 1.25); CAPM α 0.80 (t 3.70); FF3 α 0.68 (t 4.46), "Five-sixths of this alpha (57 out of 68 bps/month) is delivered ... by the aggressive stocks on the short side ... only one-sixth, or twelve basis points per month, coming from the actual defensive stocks". SMB −1.12, HML 0.42. Beta L−H FF3 α 0.33 (t 2.09; text calls it not significant — marginal). Within-size-decile DMA: mean FF3 α 0.65, but vs market + within-decile PMU + VMG mean α 0.21, GRS p 31.7%. Small-growth defensive $1→$431; large-value defensive $1→$0.27, "an 73% loss". Profitability "the single most significant predictor of low volatility, exceeding the power even of market capitalization" (Table 3: −0.45, t −10.6).

**Statistics implemented.** None.

### Limitations, assumptions, data
- NYSE/AMEX/NASDAQ, Jan 1968 – Dec 2015, monthly, value-weighted, NYSE breaks, one year of daily data, "ignore transaction costs".
- Start date "basically coincides with the date at which high volatility stocks began underperforming low volatility stocks, and thus bias the results toward finding impressive defensive strategy performance" (§2); pre-1968 defensive tilted to growth and did not outperform.
- "it is really a high volatility or high beta anomaly"; other four quintiles "all closely track the market".
- After style control, defensive performance "wholly concentrated in the small cap growth sector"; "aggressive stocks actually significantly outperform defensive stocks in large value".
- Dynamic FF3 hedging "does not improve performance" (§5).

### Breaks for AMOS
1. Controls (size, B/M, profitability) do not exist for crypto/fx; the bound is unmeasurable in the estate, and the paper gives no reason a vol sort on characteristic-less assets inherits the equity effect.
2. Long side is 12 bps/month; the long-only prior is "avoid the aggressive tail", not "harvest a premium".
3. Works among microcaps (small growth 37.7% of names, 5.3% of cap); our equities are four large US names.
4. Transfer warning: defensive route is "transactionally inefficient, entailing significant rebalancing and high transaction costs" (§1).

### Replications / critiques
- Supporting: Fama & French (2016) RFS; Novy-Marx & Velikov (2022) JFE 143(1) "Betting against betting against beta" — BAB driven by construction that effectively equal-weights, "$1.05 to stocks in the bottom 1% of total market capitalization". https://ideas.repec.org/a/eee/jfinec/v143y2022i1p80-106.html
- Contradicting: Blitz & Vidojevic (2017) JEF — Fama-MacBeth tests "do support the existence of a distinct low-risk anomaly"; Blitz, van Vliet, Baltussen (2020) JPM — "low-risk is distinct from the profitability effect"; Walkshäusl (2014) JPM 41(1). https://jpm.pm-research.com/content/41/1/45
- The paper anticipates BvV: "previous work, including Blitz and Van Vliet (2007) ... explicitly reject the hypothesis ... This earlier work fails to account for profitability".

### Should have used
Table 4 Panel E's form — regress the defensive strategy on similarly constructed characteristic strategies from the same universe. With only liquidity, size and asset class available cross-name, the bound should be stated "unmeasurable here", not "partly".

---

## 3. Momentum Crashes — Daniel & Moskowitz

**Citation.** Kent Daniel and Tobias J. Moskowitz, "Momentum Crashes", NBER Working Paper 20439, August 2014. Published JFE 122(2), 2016, 221–247. https://econpapers.repec.org/RePEc:eee:jfinec:v:122:y:2016:i:2:p:221-247 (published version may differ).

### Attributions

| Attribution | Verdict | Evidence |
|---|---|---|
| "momentum crashes when the market rebounds after severe declines" | ACCURATE | Abstract: "They occur in 'panic' states – following market declines and when market volatility is high – and are contemporaneous with market rebounds." §2.3: "Fourteen of the 15 worst momentum returns occur when the lagged two-year market return is negative. All occur in months where the market rose contemporaneously". |
| "past losers behave like a short call option" | PARTLY (sign) | "momentum strategies in bear markets behave like written call options on the market" (§1); "The predominant source of this optionality comes from the loser portfolio" (§3.2). Losers have the high up-beta (down 1.560, up 2.160, Table 4) — long-call-like; WML, short them, is the written call. |
| "option-like payoff" | ACCURATE | Table 3 col (3): bear-market WML beta −0.70 when market falls, −1.796 when it rises; β̂B,U = −0.815 (t −4.5). Absent in bull markets (§3.3); "outside of these periods, there is no evidence of any optionality" (§3.6). |
| "a dynamic (vol-scaled) momentum strategy roughly doubles the Sharpe" | PARTLY (conflation) | "approximately doubles the alpha and Sharpe Ratio" (abstract) for the dynamic strategy = forecast mean / forecast variance. "Vol-scaled" is the paper's constant-volatility comparator (Barroso–Santa-Clara), which dyn spans and beats. Table 10 US 1972–2013: WML 0.283, cvol 0.519, dyn 0.646. |
| Use: CRASH world "last 300 dev bars reverse"; "a screen on dev cannot see a crash in the tail" | NOT ADDRESSED / contradicted | Paper's crash is cross-sectional, short-leg, months long, "partly forecastable" from ex-ante I_B and σ̂²_m. |

**Numbers.** 1927:01–2013:03, 1,035 months, 183 bear months; WML SR 0.60 (Table 1) / 0.71 (§2.2 text) — both in the file; market 0.40; WML α 22.2–22.3%/yr, β −0.58; monthly skew −4.70. Worst months 1932-08 −74.36%, 1932-07 −60.98%. Losers +232% Jul–Aug 1932 vs winners +32%, market +82%; Mar–May 2009 losers +163%, winners +8%, market +26%. Dyn α vs Mkt+WML 23.74%/yr (t 11.99); vs Mkt+cvol 7.27% (t 6.86); cvol on dyn −0.72 (t −0.66). GAll* SR 1.223 (text says 1.18).

### Dynamic strategy — exact transcription

Eq. (5): w*_{t−1} = ( 1 / (2λ) ) · μ_{t−1} / σ²_{t−1}

"where μ_{t−1} ≡ E_{t−1}[R_WML,t] is the conditional expected return on the (zero-investment) WML portfolio over the coming month, σ²_{t−1} ≡ E_{t−1}[(R²_WML,t − μ_{t−1})²] is the conditional variance ... and λ is a time-invariant scalar that controls the unconditional risk and return of the dynamic portfolio." (R² is a WP typo; App. C eq. 10 has σ²_t = E_t[(r̃_{t+1} − μ_t)²].) App. C: "w*_t = (1/2λ) μ_t/σ²_t ... proportional to the expected excess return over the next period, and inversely proportional to the conditional variance."

Mean forecast: "the fitted regression of the WML returns on the interaction between the bear-market indicator I_B,t−1 and the market variance over the preceding 6-months – i.e., the regression estimated in the last column of Table 5". Eq. (4):

    R̃_WML,t = γ0 + γB·I_B,t−1 + γσ²m·σ̂²_m,t−1 + γint·I_B,t−1·σ̂²_m,t−1 + ε̃_t

I_B,t−1 = 1 if cumulative CRSP VW return over past 24 months < 0; σ̂²_m,t−1 = variance of daily market returns over the 126 days before month t. Table 5 (γ0, γB in % per month): col (5) γ0 2.129 (t 5.8), γB 0.023 (0.0), γσ²m −0.088 (−0.8), γint −0.323 (−2.2); col (4) γ0 1.973 (7.1), γint −0.397 (−5.7). Words match col (4), "last column" is (5). Coefficients are full-sample.

Variance forecast: GJR-GARCH on daily WML (eqs. 6–7):

    R_WML,t = μ + ε_t,  ε_t ~ N(0, σ²_t)
    σ²_t = ω + β σ²_{t−1} + ( α + γ · I(ε_{t−1} < 0) ) ε²_{t−1}

ML "over the full time series": μ̂ 0.86e−3, ω̂ 1.17e−6, α̂ 0.111, γ̂ −0.016 (t −1.6), β̂ 0.896. Then

    σ̂_{22,t+1} = 0.0010 + 0.6114 · σ̂_GARCH,t + 0.2640 · σ̂_126,t   (R²adj 0.617; t 3.0, 16.7, 7.2)

"The fitted estimate of σ̂_22,t+1 is then used as an input to the dynamic WML portfolio weight." λ "chosen so that the in-sample annualized volatility of the strategy is 19%" (§4.1); 23% for spanning tests. γ̂ < 0 in every asset class: a bad WML return lowers WML variance (opposite of the market leverage effect).

Henriksson-Merton form, eq. (3): R̃_WML,t = [α0 + αB·I_B,t−1] + [β0 + I_B,t−1(βB + Ĩ_U,t·βB,U)] R̃_m,t + ε̃_t; estimates α̂0 1.976, α̂B 0.583, β̂0 −0.032, β̂B −0.661, β̂B,U −0.815. Panic variable I_Bσ² ≡ (1/v̄_B)·I_B,t−1·σ̂²_m,t−1, v̄_B a full-sample constant.

### Limitations, assumptions, data
- CRSP common stock 1927–2013, value-weighted deciles on t−12 to t−2, monthly rebalance; international/other assets from Asness-Moskowitz-Pedersen data to May 2013.
- "These calculated returns do not incorporate transaction costs" (App. A.1).
- Forecast regression, GARCH, λ all full-sample; "implementable" is asserted, no recursive estimate shown.
- "the paucity of momentum crashes and the pernicious effects of data mining" is their stated reason for cross-market tests.
- Crash is short-side: losers "crashing up"; winners' up-beta increment only −0.215.
- Explanations "only a partial explanation"; variance-swap hedging "does not restore the profitability".
- fn 13: time-series momentum "beyond the scope of this paper".

### Breaks for AMOS
1. Long-only: the crash is the short leg. Winners rose in both episodes; a long-only winner sleeve underperforms in a rebound, it does not crash. "Last 300 dev bars reverse" is a different phenomenon.
2. "A screen on dev cannot see a crash in the tail" is the opposite of the thesis: crashes are forecastable from I_B and σ̂²_m, both ex-ante. A screen without a market-state variable will not see it.
3. ma_cross on single names is time-series momentum, excluded by fn 13; the conditional-beta mechanism is a cross-sectional artefact.
4. Breadth and costs: hundreds of names, no costs; monthly re-weighting at 80 bps/side unmodelled.
5. Estimation: four coefficients, two insignificant; 3,300 bars ≈ 157 months with few bear months cannot estimate γint, which the paper estimates on 1,035 months / 183 bear months.
6. Crypto evidence contradicts the mechanism (single-coin jump in the short leg).

### Replications / critiques
- Barroso & Santa-Clara (2015) JFE 116(1): constant-vol scaling alone roughly doubles Sharpe with little extra turnover.
- Cederburg, O'Doherty, Wang, Yan (2020) JFE 138(1): in real time vol management helps momentum but across 103 portfolios "performs poorly outside the sample"; "a more tempered interpretation". https://ideas.repec.org/a/eee/jfinec/v138y2020i1p95-117.html
- Hanauer & Windmüller (2023) JBF: US 1930–2017 and 48 markets; all three enhancements raise Sharpe, "no enhanced momentum strategy emerges as consistently superior". https://www.sciencedirect.com/science/article/abs/pii/S0378426622002928
- Bianchi, De Polis, Petrella, "Taming momentum crashes". https://strathprints.strath.ac.uk/90217/1/Bianchi-etal-SSRN-2022-Taming-momentum-crashes.pdf
- Butt et al., "Momentum crashes and variations to market liquidity", IJFE. https://e-space.mmu.ac.uk/633394/1/Momentum%20crashes%20IJFE.pdf
- Crypto: "Cryptocurrency momentum has (not) its moments", FMPM 2025: Dec 2020 crash "not related to market reversals but instead to an extreme price jump in a single cryptocurrency in the short leg". https://link.springer.com/article/10.1007/s11408-025-00474-9 ; Grobys & Sapkota (2019) Econ. Letters 180: 143 coins 2014–2018, no significant momentum. https://www.sciencedirect.com/science/article/pii/S0165176519301077

### Should have used
I_B (24-month market return < 0) and σ̂²_m (126-day market variance) and their interaction as conditioning variables; the spanning regression (Table 7) as the test of a conditioning rule; a crash world built from the paper's definition (bear state, high variance, broad-market rebound).

---

## Summary table

| Paper | Attribution | Verdict | Key correction |
|---|---|---|---|
| BvV 2007 | 12% alpha spread | ACCURATE | CAPM, long-short, EW deciles ~200; FF 8.1%; D1 raw +1.3%, negative vs market in US |
| BvV 2007 | three explanations | ACCURATE | conjectures; leverage is the paper's own reason gain is uncollectable without leverage |
| BvV 2007 | tercile alpha screen; Sharpe 0.9→0.1 world | PARTLY | paper 0.72→0.05 non-monotone, denominator-driven; sort within class; long-only collects return not alpha |
| NM 2016 | tilts explain both sides | ACCURATE | — |
| NM 2016 | "partly a quality premium" bound | PARTLY | paper says completely explained; long side 12/68 bps; controls unavailable for crypto/fx |
| DM 2014 | crashes on rebounds after declines | ACCURATE | 14/15 worst months after negative 2-yr market return, all up months |
| DM 2014 | losers = short call | PARTLY | losers long-call-like; WML is the written call |
| DM 2014 | option-like payoff | ACCURATE | bear markets only |
| DM 2014 | dynamic (vol-scaled) doubles Sharpe | PARTLY | dyn = μ/σ² distinct from cvol; US 0.283→0.519→0.646; full-sample fit |
| DM 2014 | CRASH world / screen cannot see tail | NOT ADDRESSED / contradicted | crash is cross-sectional, short-leg, forecastable ex-ante |
