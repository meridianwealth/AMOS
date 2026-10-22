# Reading brief 2 — Report C: Moreira-Muir, Harvey et al., Frazzini-Pedersen

Reader: Fable 5.1 subagent, 2026-10-02. Each paper read in full from the supplied text file.
Page numbers are the paper's own. Quotes are verbatim (OCR ligatures normalised).

## Summary table

| Paper | Attribution | Verdict |
|---|---|---|
| Moreira-Muir | alpha 4.9%, appraisal 0.33, +25% Sharpe (market) | ACCURATE |
| Moreira-Muir | "scales UP to 2–3x in calm markets" | PARTLY — P50 0.93, P75 1.59, P90 2.64, P99 6.39; 2–3x is the 90th percentile, not the calm-market norm |
| Moreira-Muir | "so the gain NEEDS leverage" / "void under a no-leverage cap" | WRONG — the paper tests the cap at 1 explicitly: alpha 2.12% (s.e. 0.71), Sharpe 0.52 (unchanged), break-even cost 110 bps |
| Moreira-Muir | "undetectable at daily n with GARCH (0.05, 0.90)" | NOT ADDRESSED — monthly rebalancing only; no GARCH; no daily-rebalance test |
| Harvey et al. | Sharpe up for risk assets (equities, credit) via the leverage effect | ACCURATE |
| Harvey et al. | negligible for bonds, currencies, commodities | ACCURATE (and for currencies/commodities the sign of the induced bet is mean-reversion, p.31) |
| Harvey et al. | reduces tail risk everywhere | ACCURATE (left AND right tails cut; vol-of-vol down) |
| Harvey et al. | crypto / crypto-like assets | NOT ADDRESSED — no mention of crypto anywhere in the paper |
| Harvey et al. | used for "vol_target is a premium-across-names family, not a timing family" | NOT SUPPORTED — the paper is single-asset time-series only; its explanation of the gain IS a timing effect (induced time-series momentum) |
| Frazzini-Pedersen | low-beta assets earn higher risk-adjusted returns | ACCURATE (alphas and Sharpes, NOT raw returns — raw returns are flat across deciles) |
| Frazzini-Pedersen | BAB positive in every 20-year subperiod | ACCURATE (stated p.2; the table is in the internet appendix, not in the text supplied) |
| Frazzini-Pedersen | explained by leverage constraints | ACCURATE as the paper's thesis; heavily contested since (five critiques below) |
| Frazzini-Pedersen | used as mechanism for a LOW-VOL premium across names | PARTLY — paper is about beta, and says the beta effect survives controlling for idiosyncratic vol; FX BAB is insignificant (t=1.23) |
| Frazzini-Pedersen | "this estate's own constraint" | PARTLY, and the sign is the other way: a no-leverage long-only investor is, in this model, the CONSTRAINED agent who pays the premium, not the one who harvests it |

---

## 1. Moreira & Muir — Volatility Managed Portfolios

### 1.1 Citation
Alan Moreira and Tyler Muir, "Volatility Managed Portfolios", NBER Working Paper 22208, April 2016, revised June 2016 (text supplied is the WP). Published: Journal of Finance 72(4), 2017, 1611–1644 (cited as such by Harvey et al., p.33).

### 1.2 Attributions

**(a) "scaling exposure by inverse recent variance raises Sharpe and produces alpha (market: alpha 4.9%, appraisal ratio 0.33, 25% Sharpe increase)" — ACCURATE.**
Quote (p.1): "For the market portfolio our strategy produces an alpha of 4.9%, an Appraisal ratio of 0.33, and an overall 25% increase in the buy-and-hold Sharpe ratio."
Table 1 (p.30): Mkt alpha 4.86 (s.e. 1.56), beta 0.61, rmse 51.39, N 1,065, R2 0.37. Table 2 (p.31): original Sharpe 0.42, appraisal 0.33. Table 5 (p.34): managed Sharpe 0.52 (0.52/0.42 = 1.24). Note the paper itself prints the market appraisal ratio as 0.34 on p.8 and in Table 5, and 0.33 on p.1 and Table 2 — rounding of 4.86/51.39 x sqrt(12) = 0.328.

**(b) "the managed portfolio scales UP to 2–3x in calm markets" — PARTLY.**
Quote (p.12): "The median weight is near 1. The 75th, 90th, and 99th percentiles are 1.6, 2.6, and 6.4. Thus our baseline strategy uses modest leverage most of the time but does imply rather substantial leverage in the upper part of the distribution".
Table 5 Panel A (p.34), market, baseline 1/RV2: P50 0.93, P75 1.59, P90 2.64, P99 6.39. So "2–3x" is the 90th percentile; three-quarters of months are at or below 1.6x; half are BELOW 1. Using 1/RV (vol, not variance): P50 1.23, P75 1.61, P90 2.08, P99 3.36. AR(1) expected variance: P99 4.58.

**(c) "so the gain needs LEVERAGE" and "the vol-timing gain is void under a no-leverage cap" — WRONG.**
The paper tests precisely this cap and reaches the opposite conclusion.
Quote (p.12): "we consider our original strategy, but cap the weights to be below 1 or 1.5. Capturing a hard no-leverage constraint ... Sharpe ratios do not change but of course the leverage constrained have lower alphas because risk weights are, on average, lower. Still alphas of all of these strategies are statistically significant."
Table 5 Panel A, row min(c/RV2, 1) "No Leverage": alpha 2.12 (s.e. 0.71), Sharpe 0.52, appraisal 0.30, P50 0.93, P75/P90/P99 = 1.
Table 4 (p.33), same row: |dw| 0.16/month, E[R] 5.61%, alpha 2.12% gross; 2.10% / 1.93% / 1.85% net of 1 / 10 / 14 bps; break-even trading cost 110 bps (versus 56 bps for the unconstrained baseline — the cap makes it MORE cost-robust, because turnover falls from 0.73 to 0.16).
Quote (p.12): "We show that the typical investor can benefit from our strategy even under a tight leverage constraint."
Quote (p.14): "While in theory leverage constraints could explain our findings, we find that most investors can benefit of volatility timing under very tight leverage constraints. Therefore constraints does not seem a likely explanation for our findings."
Where the attribution has a grain of truth: the UTILITY gain under a cap does depend on the investor's target exposure. Quote (p.13): "an investor who is risk neutral will desire infinite risk exposure, and will hence do zero volatility timing, because wt will always be above the constraint." Figure 4 (p.39) shows the no-leverage line falling toward zero as the target buy-and-hold weight rises toward 1. For an investor whose UNCONSTRAINED target is already 100% invested, a cap at 1 leaves only the de-levering side (weights below 1 in high-variance months), and that is exactly what the capped row measures: the mechanism survives as a Sharpe gain through risk reduction in high-vol months, with lower alpha because average exposure is lower (5.61% vs 9.47% expected return). "Void" is not the paper's finding; "halved alpha, same Sharpe, cheaper to run" is.

**(d) "undetectable at daily n with GARCH (0.05, 0.90)" — NOT ADDRESSED.**
No GARCH anywhere in the paper (grep confirms). The conditioning variable is the previous month's realized variance of 22 daily returns, eq. (2) p.6; the alternative is an AR(1) / three-lag regression on log realized variance (Appendix A.1, p.43, Table 8). Rebalancing is monthly; the only horizon study goes LONGER, not shorter (Section 3.6, Figure 6: alphas significant at 10% for up to 18 months for the market, decaying with horizon). The claim about daily rebalancing and GARCH detectability is the session's own and cannot be cited to this paper.

### 1.3 Formulas implemented (for a line-by-line check)
- Managed return (eq. 1, p.5): f_sigma_{t+1} = (c / sigma_hat2_t(f)) * f_{t+1}, with c set so the managed series has the same unconditional standard deviation as the unmanaged one over the full sample. Footnote 5: "c has no effect on our strategy's Sharpe ratio".
- Variance proxy (eq. 2, p.6): RV2_t = sum over the 22 trading days d of the month of (f_{t+d} − mean of the month's daily returns)^2. (Printed with the sum limits garbled; it is the within-month sum of squared demeaned daily returns.)
- Test (eq. 3, p.6): f_sigma_{t+1} = alpha + beta f_{t+1} + eps_{t+1}; HC standard errors ("adjust for heteroscedasticity", Table 1 note). Factors annualised by multiplying monthly returns by 12, so the printed alpha is % per year and rmse is in the same annualised units.
- Appraisal ratio (p.8): alpha / sigma_eps, annualised as sqrt(12) x (monthly alpha / rmse). SR_new = sqrt(SR_old^2 + (alpha/sigma_eps)^2). Utility gain (eq. 4): (SR_new^2 − SR_old^2) / SR_old^2.
- Capped variants (Tables 4, 5): w_t = min(c / RV2_t, 1) and min(c / RV2_t, 1.5); 1/RV_t; and 1/E_t[RV2_{t+1}] from an AR(1) in log variance.
- Theory (eq. 8, p.18): alpha = − cov(mu_t/sigma2_t, sigma2_t) x c / E[sigma2_t]. When expected return is independent of variance (eq. after 8): alpha = c (E[mu_t]/E[sigma2_t]) J_sigma, with J_sigma = E[sigma2_t] E[1/sigma2_t] − 1 > 0, "increasing in the volatility of volatility".
- Horizon test (eq. 6, p.17): (c / sigma_hat2_t) f_{t->t+T} = alpha + beta f_{t->t+T} + eps, non-overlapping.

### 1.4 Data, assumptions, stated limitations
Data: Ken French monthly and daily Mkt, SMB, HML, Mom (1926–2015), RMW, CMA (1963–2015); Hou-Xue-Zhang ROE, IA (1967–2015); Lustig-Roussanov-Verdelhan FX carry HML (1983–2015, monthly returns, daily FX changes for the variance). 20 OECD indices (Appendix A.2; price-only for many). Options 1986–2012 (Constantinides et al.).
Stated limitations: c is chosen full-sample ("does not impact our results" on the Sharpe; it does scale the alpha). Transaction costs are reported for the market only: "we do not have good measures of transaction costs for implementing the original factors" (p.11). Costs assumed 1 / 10 / 14 bps — equity-index costs. Alphas weaker in 1956–1985 (Table 2 Panel B: market 2.06, s.e. 2.82): "our results rely on a large degree of variation in volatility to work" (p.10). Common-vol timing kills the FX carry alpha (Table 7: FX −1.28). SMB alpha is negative (−0.58) in Table 1 — not every factor works. The explanation is left open (Section 5.2).

### 1.5 Where it breaks or does not transfer to AMOS
- Rebalancing/horizon: the result is a monthly, 22-day-realized-variance result. The paper shows the alpha DECAYS as the holding period lengthens; it says nothing about shortening to daily. A daily-bar, daily-decision estate is outside the evidence either way.
- No leverage: handled above — the paper's capped row is the right benchmark, and it is positive. What the estate cannot do is the UP-scaling in calm months; what it can do is the de-levering in high-variance months, which Table 5 says carries the whole Sharpe gain.
- Costs: break-even for the capped strategy is 110 bps per unit turnover, with turnover 0.16 of notional per month on an equity index. At AMOS's 80 bps per side on crypto, the 14-bps column is irrelevant; a direct recomputation with 160 bps round-trip and the estate's own turnover is required before any claim.
- Single names and FX: the theory section (A.6.2, p.47) says vol timing "can 'work' for any asset with positive expected returns for which volatility is forecastable but doesn't predict returns" — but with an idiosyncratic-vol asset the alpha is driven by cov(sigma2_R, 1/(beta^2 sigma2_F + sigma2_R)) and is only economically meaningful for systematic factors. The paper never tests single stocks or single FX pairs; its FX result is for the carry FACTOR, and that is the one that disappears under common-vol scaling.
- Crypto: not addressed. The J_sigma term says the alpha should be LARGER where vol-of-vol is larger, which crypto has — but that is a prediction of the paper's identity, not an empirical finding, and it also requires that variance not forecast returns, which nobody in this paper tests for crypto.

### 1.6 Critiques and replications (web search)
- Cederburg, O'Doherty, Wang & Yan (2020), JFE 138(1), 95–117: 103 anomalies; "the significant in-sample benefits of volatility management hardly translate into out-of-sample gains" — real-time investors would not have captured them; momentum, profitability and BAB are the exceptions. https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117 ; summary https://alphaarchitect.com/the-performance-of-volatility-managed-portfolios/
- Barroso & Detzel (2021), JFE 140(3), 744–767: after transaction costs, vol-managing factors other than the market "generally produces zero abnormal returns and significantly reduces Sharpe ratios"; the managed MARKET survives costs. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3088828
- Liu, Tang & Zhou (2019), JPM 46(1), 38–51: the standard application "suffers from a look-ahead bias" (the full-sample c); after correction, max drawdown 68–93% and outperformance "only during the financial crisis period". https://www.ssrn.com/abstract=3283395
- DeMiguel, Martin-Utrera & Uppal (2024), J. Finance: conditional multifactor version "outperforms its unconditional counterpart even out-of-sample and net of costs". https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13395
- Xu (2024), "Improving Volatility-Managed Portfolios in Real Time": https://cfr.ivo-welch.info/forthcoming/papers/xu2024improving.pdf
These qualify (a); none restores the "void under a cap" claim in (c).

### 1.7 What we should have used
Table 4/5's min(c/RV2, 1) row is a published no-leverage benchmark with its own alpha, Sharpe, turnover and break-even cost — it is the estate's case, and the screen should have been calibrated to it (alpha halves, Sharpe unchanged, break-even 110 bps) rather than to the unconstrained 2–6x weights. The horizon decay (Figure 6) and the J_sigma identity give a testable prediction per name: gain is proportional to vol-of-vol, conditional on variance not forecasting return — which is a two-regression pre-screen, not a GARCH detectability assertion.

---

## 2. Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & van Hemert — The Impact of Volatility Targeting

### 2.1 Citation
Campbell R. Harvey, Edward Hoyle, Russell Korgaonkar, Sandy Rattray, Matthew Sargaison and Otto van Hemert, "The Impact of Volatility Targeting", The Journal of Portfolio Management 45(1), Fall 2018, 14–33. doi 10.3905/jpm.2018.45.1.014. All six authors are at or advise Man AHL / Man Group.

### 2.2 Attributions

**(a) "volatility targeting improves Sharpe for risk assets (equities, credit) via the leverage effect" — ACCURATE.**
Quote (p.14): "We find that Sharpe ratios are higher with volatility scaling for risk assets (equities and credit), as well as for portfolios that have a substantial allocation to these risk assets".
Mechanism, quote (p.29): "(1) only risk assets empirically display a so-called leverage effect, (2) the leverage effect effectively introduces some momentum, and (3) such a momentum overlay is beneficial for the Sharpe ratio."
Magnitude (p.19): "The Sharpe ratio improves from 0.40 (unscaled) to between 0.48 and 0.51 (volatility scaled) and is not very sensitive to the choice of volatility estimate." Footnote 14: daily regression of scaled on unscaled, intercept 0.64 bp, t = 3.05 (Newey-West, 30 lags), R2 0.73. Subsamples (p.22): "The Sharpe ratio improves in all cases, except during the 1957–1987 subsample period." Exhibit 20 (p.31): the 21-day momentum-correlation of 1/vol explains the cross-section of Sharpe improvement with R2 45% (20-day half-life) and 60% (90-day).
Note the gain is +0.08 to +0.11 in Sharpe units at a 10% vol target — a quarter of Moreira-Muir's headline, on the same equity data; the two papers differ by scaling with sigma (Harvey) vs sigma^2 (MM), monthly-realized vs EWMA-daily, and the full-sample k vs c.

**(b) "negligible for bonds, currencies, commodities" — ACCURATE.**
Quote (p.14): "For other assets, such as bonds, currencies, and commodities, volatility scaling has a negligible effect on realized Sharpe ratios."
Quote (p.25): "The Sharpe ratio improves slightly for equity indexes and credit when using volatility scaling, but it is similar for other assets."
Currencies specifically: nine forwards, all against USD, 1988–2017 (p.16). Quote (p.31): "for other assets the correlation is predominantly negative, introducing a bet on mean reversion." I.e. for currencies the leverage effect is absent, the 1/vol sizing is NEGATIVELY correlated with past returns, and the overlay is a counter-trend bet — not merely neutral. The per-currency figures in Exhibit 15 are a scatter (p.27); the PDF-to-text extraction garbled the exhibit numerals, so no per-currency Sharpe can be quoted from this file.
Bonds (p.24): scaling LOWERS the Sharpe over 1963–2017 because "The 1960–1980 period was characterized by both negative returns and low volatility"; neutral 1988–2017. Conclusion (p.32): "it is a mistake to extrapolate this effect to other assets".

**(c) "reduces tail risk everywhere" — ACCURATE, with one qualification.**
Quote (p.14): "volatility targeting consistently reduces the likelihood of extreme returns (and the volatility of volatility) across our 60 + assets."
Qualification, quote (p.20): "Hence, volatility scaling cuts both the left and right tails." Vol-of-vol for equities 4.6% to 1.8% (p.21). The measures are mean shortfall and mean exceedance at the monthly frequency; "skewness and kurtosis ... we have omitted them from our main analysis" (p.17).

**(d) crypto / crypto-like assets — NOT ADDRESSED.** The words crypto, bitcoin and digital do not occur in the paper. The closest analogue is the commodity energy sector (six energy contracts), for which the paper reports no Sharpe gain. Nothing in the paper licenses either sign for crypto.

**(e) "used in ruling (d): vol_target is a premium-across-names family, not a timing family" — NOT SUPPORTED by this paper.**
Everything in the paper is single-asset time-series scaling of one return by its own lagged vol (eq. p.16: r_scaled_t = k x (sigma_target / sigma_{t-2}) x r_t). There is no cross-sectional sort, no "premium across names". The paper's own account of WHY the Sharpe rises is a timing mechanism (induced time-series momentum). If the ruling means "vol_target does not forecast returns, it changes exposure", that is consistent with Exhibit 4 (p.19: "the mean return shows no clear pattern across different quintiles"), but "premium-across-names" is not a reading of this paper.

### 2.3 Formulas (for a line-by-line check)
- Scaled return: r_scaled_t = k x (sigma_target / sigma_{t-2}) x r_t, sigma_target = 10% annualised, k ~ 1 chosen full-sample so realized vol = 10%; vol known "a full 24 hours ahead of time, using returns up to t – 2" (p.16). Unscaled: r_unscaled_t = k x r_t.
- Vol estimator (p.16, fn 8): exponentially weighted standard deviation of daily returns with a stated ZERO mean (squared returns), half-lives from 10 to 90 days (fn 8, fn 16); 270 trading days of warm-up required; annualised by the number of data points. Intraday variant: five-minute squared returns 9:15–14:00 Chicago, summed to daily, then EWMA.
- Evaluation: Sharpe, vol-of-vol, mean shortfall and mean exceedance on one-month (21 weekday / 30 calendar day) overlapping returns; mean exposure and turnover on daily data. Turnover = mean absolute daily exposure change, annualised, divided by twice the mean exposure (round-trips of mean exposure per year, p.17).
- Costs: 1.0 bp equities, 0.5 bp bonds, 0.5 bp credit, 1.0 bp gold, 2.0 bp oil, 3.5 bp copper, of notional traded (p.17). Worked example fn 16: 2 x 1 bp x 71% mean exposure x 4.66 turnover = 0.066% per year at a 10-day half-life.
- Leverage-effect diagnostic (Exhibit 18): contemporaneous monthly correlation of return with variance level and with change in variance. Momentum diagnostic (Exhibit 19): correlation of 1/vol with past 21/65/130/260-day returns.

### 2.4 Data, assumptions, stated limitations
Data: Ken French value-weighted US equities daily from 1 July 1926; 10 industry portfolios; S&P 500 and 10-year Treasury futures from 1988 with 5-minute data; US bonds proxied from 10-year par yields from 1962 (fn 6); BofA-ML corporate index hedged with Treasuries; 50 futures/forwards from Cook et al. (2017), 1988–2017: 19 commodities, 9 currencies vs USD, 10 equity indices, 9 bonds, 3 rates. Stated limitations (p.32): US-only for the long equity and bond histories, "the United States is an ex post winner"; bonds may become credit-like; costs "reflect trading costs in these markets post the 2008 global financial crisis but are not necessarily representative ... further back in time" (fn 12); only "scratched the surface" on intraday; "the precise relation between returns, volatility, and the Sharpe ratio of volatility-scaled returns is a topic of ongoing research" (p.31).

### 2.5 Where it breaks or does not transfer to AMOS
- No leverage: the scaled series levers up in calm periods (mean notional exposure above 1 in Exhibit 5, "larger exposures are taken during low-volatility episodes", p.20). With a cap at 1 the estate keeps only the de-levering half; the paper does not report the capped case.
- Costs: the paper's cost basis is 0.5–3.5 bps of notional. At AMOS's 160 bps round-trip on crypto the worked example scales by ~80x: 2 x 80 bp x exposure x turnover. Even at a crypto-sized mean exposure (a 10% target on a 60–80% vol asset gives exposure ~0.15), 2 x 80 bp x 0.15 x 4.66 ~ 1.1% per year, which is the same order as the entire equity Sharpe gain (0.08–0.11 Sharpe at 10% vol ~ 0.8–1.1% per year). At 11 bps round-trip on equities/fx the cost is ~0.2–0.4% per year on a full-exposure name; still a material fraction of a gain that for fx the paper says is zero.
- Currencies: the paper says the overlay on currencies is a mean-reversion bet with no Sharpe gain. The estate's three fx crosses are therefore outside any supportive evidence; the paper is evidence AGAINST a vol_target gain on them.
- Crypto: untested. Whether crypto shows a leverage effect is disputed in the literature (see 2.6); if it does not, by the paper's own mechanism no Sharpe gain should be expected, and if it does, the 80-bps cost dominates.
- Single equities: the paper's equity evidence is on the index and 10 industry portfolios, not single names. Single-stock vol is dominated by idiosyncratic variance; the leverage effect is weaker and noisier at the name level.

### 2.6 Critiques and follow-ups (web search)
- Bongaerts, Kang & van Dijk (2020), FAJ 76(4), 54–71: "conventional volatility targeting fails to consistently improve performance in global equity markets and can lead to markedly greater draw-downs"; only adjusting in the extreme vol quintiles helps. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3636727
- Dachraoui (2018), JPM 44(5), cited by the paper itself (fn 22): optimality of target-vol depends on the leverage effect being present.
- Crypto leverage effect, mixed: no significant leverage effect at daily/high-frequency in some studies (e.g. https://arxiv.org/pdf/2004.05870), a significant one in GARCH-type forecasting studies (https://www.sciencedirect.com/science/article/abs/pii/S0378437119303073). No peer-reviewed vol-targeting result for crypto was found that matches Harvey et al.'s design; a 2026 arXiv note on routing-based vol control for Bitcoin exists (https://arxiv.org/pdf/2608.10375) but is not a replication.

### 2.7 What we should have used
Exhibit 19/20's diagnostic — the correlation of 1/vol with the past 21-day return per name — is a cheap pre-screen the estate can compute from daily closes alone, and the paper says it explains 45–60% of whether vol targeting helps. The screen should have used it per instrument instead of assigning the family a cross-name label; and the cost line (2 x cost x exposure x turnover) should have been recomputed at the estate's own 80 bps before anything was ruled.

---

## 3. Frazzini & Pedersen — Betting Against Beta

### 3.1 Citation
Andrea Frazzini and Lasse Heje Pedersen, "Betting against beta", Journal of Financial Economics 111(1), 2014, 1–25. doi 10.1016/j.jfineco.2013.10.005. Appendices B and C (robustness, subperiods, calibration) are in the internet appendix and are NOT in the supplied text.

### 3.2 Attributions

**(a) "low-beta assets earn higher risk-adjusted returns" — ACCURATE, with a load-bearing qualification.**
Quote (p.2): "We find that alphas and Sharpe ratios are almost monotonically declining in beta in each asset class."
Table 3 (p.13), US 1926–2012: Sharpe P1 0.70 to P10 0.28; CAPM alpha 0.52 to −0.10 %/month. Qualification: RAW excess returns are flat — P1 0.91 %/month, P10 0.97, peak 1.10 at P6 ("The average returns of the different beta portfolios are similar, which is the well-known relatively flat security market line", p.10). The low-beta decile does not earn a higher RETURN; it earns a similar return at 15.7% vol instead of 41.7%. A long-only, unlevered holder gets the Sharpe, not the return.

**(b) "BAB factor positive in every 20-year subperiod" — ACCURATE.**
Quote (p.2): "it realizes a significant positive return in each of the four 20-year subperiods between 1926 and 2012." The supporting table (B4) is in the internet appendix, not in the text supplied; verified by statement only.

**(c) "explained by LEVERAGE CONSTRAINTS (constrained investors overweight high beta)" — ACCURATE as the paper's thesis.**
Quote (p.1, abstract): "Because constrained investors bid up high-beta assets, high beta is associated with low alpha". Proposition 1(ii): alpha_s = psi_t (1 − beta_s); Proposition 2: E[r_BAB] = ((beta_H − beta_L)/(beta_L beta_H)) psi_t. Table 11: mutual funds and individuals hold betas above 1 (1.08–1.25), LBO targets and Berkshire below (0.82–0.96).
The paper's own caveat (p.3): "An interesting topic for future research is to empirically estimate agents' leverage constraints ... and study whether the magnitude of the BAB returns is consistent with the model or should be viewed as a puzzle"; the calibration "shows that, to match the strong BAB performance in the data, a large fraction of agents must face severe constraints."

**(d) "used as the mechanism for the low-VOL premium across names" — PARTLY.**
The paper is about beta = rho x sigma_i / sigma_m (eq. 14), not volatility, and takes care to separate the two. Quote (p.3): "Stocks with high idiosyncratic volatility have realized low returns ... but we find that the beta effect holds even when controlling for idiosyncratic risk." Footnote 2: the IVOL effect "disappears when controlling for the maximum daily return over the past month". A low-vol sort on a universe of tens of names across three asset classes is not a BAB sort; a beta needs a market, and for the estate's crypto+fx+single-equity mix there is no single market portfolio in this paper's sense (the paper uses asset-class-specific markets, p.9).
FX specifically — Table 8 (p.16), 1965–2012: BAB on foreign exchange, excess return 0.17 %/month (t = 1.23), alpha 0.19 (t = 1.42), Sharpe 0.22; commodities Sharpe 0.11 (t = 0.72); country bonds 0.14. Quote (p.14): "We are able to reject the null hypothesis of zero average return only for equity indexes". For the estate's fx crosses, this paper does not reject zero.

**(e) "this estate's own constraint" — PARTLY, and the direction matters.**
In the model the no-leverage agent (m^i = 1, "as Black (1972) assumes", p.4) is the CONSTRAINED investor who "overweight[s] high-beta assets, causing those assets to offer lower returns" (p.2). The BAB premium is harvested by the unconstrained agent who "lever[s] up" the low-beta side to beta 1 (eq. 9: $1.4 long low-beta, $0.7 short high-beta, p.9). A long-only, no-leverage estate cannot do either leg. What it CAN do is tilt toward low-beta names and accept the same expected return at lower vol — i.e. harvest a Sharpe, not a return, and only if it is NOT itself behaving as the paper's constrained agent (reaching for high-beta/high-vol names to hit a return target). So the paper describes the estate's constraint as the SOURCE of the premium, not as the thing that lets the estate collect it. If the estate's screen scores a low-vol tercile by alpha, that is defensible on (a); if it scores by return, Table 3 says the return is flat.

### 3.3 Formulas implemented (for a line-by-line check)
- Beta (eq. 14, p.8): beta_hat_TS = rho_hat x (sigma_hat_i / sigma_hat_m); sigma from one-year rolling daily log returns (min 120 days), rho from five-year rolling overlapping THREE-day log returns r3d = sum_{k=0..2} ln(1 + r_{t+k}) (min 750 days). Monthly fallback: 1-year/5-year windows, min 12/36 obs.
- Shrinkage (eq. 15, p.9): beta_hat = w beta_TS + (1 − w) beta_XS, w = 0.6, beta_XS = 1 for all assets and periods. (Vasicek alternative in fn 14: w_i = 1 − sigma2_{i,TS} / (sigma2_{i,TS} + sigma2_{XS}); pooled mean 0.61.)
- Portfolios (eq. 16, p.9): z = rank(beta), z_bar = mean rank; w_H = k (z − z_bar)^+, w_L = k (z − z_bar)^−, k = 2 / sum |z − z_bar|; split at the asset-class (or country) median; rebalanced monthly.
- BAB (eq. 17): r_BAB_{t+1} = (1/beta_L_t)(r_L_{t+1} − r_f) − (1/beta_H_t)(r_H_{t+1} − r_f), beta_L = beta' w_L, beta_H = beta' w_H.
- Tests: alpha = intercept of monthly excess return on market / FF3 / Carhart 4 / +Pastor-Stambaugh 5 factors; t-stats shown; realized loadings not shrunk (p.9). US BAB: FF3 alpha 0.73 %/month (t 7.39), 4-factor 0.55 (t 5.59), Sharpe 0.78, vol 10.75%.
- Time-series (Table 9): BAB_t on lagged TED level and change in TED; both NEGATIVE (−0.025, t −5.24; −0.019, t −2.58); the lagged-level sign is "inconsistent with the model" (p.3) under the straightforward reading.

### 3.4 Data, assumptions, stated limitations
US CRSP common stocks Jan 1926–Mar 2012 (23,538 stocks; betas vs CRSP VW); 19 MSCI developed markets Jan 1989(1984)–Mar 2012, Xpressfeed; Treasuries (Fama bond portfolios) 1952–2012 monthly; credit indices and rating portfolios 1973–2012 monthly; futures/forwards 1963–2012 daily (AQR internal data). All stocks equal-weighted within deciles (Table 3 note). Assumes a single margin requirement across securities within an asset class (p.4). The lagged-TED sign contradicts the model's stated prediction (p.3, p.15, "this is speculation"). Beta measurement error acknowledged (p.9, p.18).

### 3.5 Where it breaks or does not transfer to AMOS
- Long-only / no leverage: the factor is long-short and levered; the long-only unlevered implication is a Sharpe tilt with flat expected return (Table 3). Any screen that expects a RETURN premium from low vol is reading the paper backwards.
- Beta vs vol: with tens of names across crypto, fx and single equities, the "market" against which beta is measured is undefined; a vol sort is not the paper's object and the paper says the beta effect is distinct from IVOL.
- FX: BAB on currencies is not significant in the paper (t = 1.23). Crypto: not addressed. The one crypto-specific test found (Finance Research Letters 2021, 1,000 coins 2013–2019) finds NO low-vol effect and a significantly negative long-short return: https://www.sciencedirect.com/science/article/abs/pii/S154461232030667X
- Sample construction: equal-weighting and rank weighting put weight on micro-caps (Novy-Marx-Velikov: $1.05 per $1 in the bottom 1% of market cap). The estate's names are liquid; the paper's magnitudes should not be expected.
- The 3,300-bar windows are ~13 years; the paper's beta needs 5 years of history per name before the first sort.

### 3.6 Critiques and replications (web search)
- Novy-Marx & Velikov (2022), JFE 143(1), 80–106, "Betting against betting against beta": performance "driven by non-standard procedures ... that effectively, but non-transparently, equal weight stock returns"; beta-estimation biases; after costs BAB "earns these by tilting toward profitability and investment, exposures for which it is fairly compensated". https://mysimon.rochester.edu/novy-marx/research/BABAB.pdf ; https://econpapers.repec.org/article/eeejfinec/v_3a143_3ay_3a2022_3ai_3a1_3ap_3a80-106.htm
- Bali, Brown, Murray & Tang (2017), JFQA 52(6), 2369–2397: the beta anomaly "is no longer detected when beta-sorted portfolios are neutralized to lottery demand". https://econpapers.repec.org/RePEc:cup:jfinqa:v:52:y:2017:i:06:p:2369-2397_00
- Liu, Stambaugh & Yuan (2018), JFE 128(1), 1–15, "Absolving beta of volatility's effects": the beta anomaly comes from beta's correlation with IVOL (mispricing), not from beta. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2834365
- Schneider, Wagner & Zechner (2020), J. Finance 75(5), "Low-Risk Anomalies?": "controlling for skewness renders the alphas of betting-against-beta and betting-against-volatility insignificant". https://ssrn.com/abstract=2593519
- Cederburg & O'Doherty (2016), J. Finance, "Does it pay to bet against beta?": conditional-CAPM alphas of beta-sorted portfolios are not significant (found via the Cederburg et al. 2020 trail; not fetched).
- Cederburg et al. (2020) above: BAB is one of the few factors whose vol-managed version holds up out of sample.
Net: the EMPIRICAL pattern (flat SML, declining Sharpe in beta, US equities) is replicated; the LEVERAGE-CONSTRAINT MECHANISM the session leaned on is the contested part, with lottery demand, IVOL/mispricing, and coskewness each offered as the driver and each reported to absorb the alpha.

### 3.7 What we should have used
Table 3's raw-return row (flat across deciles) should have set the screen's expectation for a long-only estate: low-vol is a Sharpe tilt, not a return premium; the planted world "Sharpe 0.9 at the lowest vol to 0.1 at the highest" is consistent with the paper's Sharpe row (0.70 to 0.28) only if the return row is held flat, which the plant should assert. And the beta estimator of eq. 14–15 (separate 1-year vol / 5-year correlation on 3-day returns, shrunk 0.6 toward 1) is the published way to get a stable ranking; a raw vol sort is a different, weaker object.

---

## Cross-paper note for the ruling

The three papers are not mutually supporting in the way the attributions imply. Moreira-Muir say vol timing is a TIME-SERIES effect and "quite different" from BAB (p.14; BAB as a control leaves the alpha unchanged, Table 9). Harvey et al. say the time-series gain comes from induced momentum and is absent for currencies. Frazzini-Pedersen is a CROSS-SECTIONAL beta effect that a no-leverage investor pays rather than collects. The ruling (d) label "vol_target is a premium-across-names family, not a timing family" cannot be cited to any of the three; the two vol papers say the opposite about what the mechanism is, and the one cross-sectional paper is not about vol targeting.
