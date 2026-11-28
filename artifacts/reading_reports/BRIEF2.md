# Reading brief 2 — the per-shape SCREEN papers: verify my attributions against the text

Context. An AI session built per-shape edge SCREENS for a trading estate (AMOS: long-only,
no leverage, daily bars, crypto + fx + single equities, tens of instruments, 3,300-bar
development windows, ~11 bps round-trip cost on equities/fx, 80 bps per side on crypto)
and attributed claims to papers it had read only through search extracts. The owner has
downloaded the papers. Read your assigned text files IN FULL and, for each paper, report:

1. Full citation (authors, title, venue, year) from the text.
2. For EACH attribution below: ACCURATE / PARTLY / WRONG / NOT ADDRESSED, with a direct
   QUOTE (≤ 40 words) and page or section reference. Report any NUMBERS I cited vs the
   paper's. Where I IMPLEMENTED a statistic from the paper, transcribe the paper's exact
   formula (estimator, standard error, test statistic, critical values) so my
   implementation can be checked line by line.
3. The paper's own stated limitations, assumptions, data (market, period, frequency).
4. Where the claim BREAKS or does not transfer to our setting (above).
5. Replications, critiques, follow-ups found by WEB SEARCH (URLs) that contradict or
   qualify the main claim.
6. One or two sentences on what in the paper we SHOULD have used and did not.

Be exact, sceptical; quote rather than paraphrase; do not pad. If an attribution is not
addressed, say so. Markdown, one section per paper, plus a summary table.

## Attributions, by paper

### Decomposing Short-Term Return Reversal — Da, Liu & Schaumburg (NY Fed SR 513, 2011)
- I used, via Nagel 2012, "short-term reversal is paid liquidity provision, so it survives
  only net of the spread". I did not read this paper. QUESTION: what does its decomposition
  (liquidity vs information / news components) imply for an OSCILLATOR-EXTREME screen on
  daily closes with no volume data? Is a volume-conditioned reversal screen required?

### ssrn-1605049 — de Groot, Huij & Zhou 2012, Another look at trading costs and short-term reversal profits
- "costs decide it; 30–50 bps per week net of costs in large caps with smarter construction;
  the cost impact is mostly excessive trading in small caps"
- used to build a screen arm that charges the round-trip spread per position flip (the
  reversal must survive the spread)

### Han_Yang_Zhou — Han, Yang & Zhou 2013, A New Anomaly: the cross-sectional profitability of technical analysis (JFQA)
- "moving-average timing works on high-volatility sorts; abnormal returns rise with
  volatility; greater than momentum's for high-vol portfolios"
- used as a prior that ma_cross shapes should be looked at first on high-volatility names

### Forecasting the Equity Risk Premium — Neely, Rapach, Tu & Zhou (St Louis Fed WP; Mgmt Sci 2014)
- "technical indicators (MA, momentum) forecast the equity premium in predictive
  regressions, matching macro variables; complementary over the cycle"
- used as literature support that MA-cross signals are legitimate predictors (the ma_cross shape)

### doi_10.1016_j.jfineco.2005.05.008 — Campbell & Yogo 2006, Efficient tests of stock return predictability (JFE)
- "with a persistent predictor whose innovations correlate with returns the conventional
  t over-rejects; a PRETEST decides whether the t is valid; the Bonferroni Q test is the
  efficient test"
- I IMPLEMENTED only the pretest's SHAPE: refuse the OLS t when |delta_hat| > 0.5 and
  rho_hat > 0.95 (route to a bootstrap). Report their actual pretest and Q test formulas
  and critical values so this can be judged.

### ssrn-1293592 — Amihud & Hurvich 2004, Predictive Regressions: a reduced-bias estimation method (JFQA)
- "augmented regression: add the proxy v_t = x_t − rho_c x_{t−1} with rho_c = rho_hat +
  (1+3 rho_hat)/n + 3(1+3 rho_hat)/n²; a heuristic standard error that performs well"
- I IMPLEMENTED the augmented regression with the rho correction above but used the plain
  OLS standard error, and it OVER-REJECTED (16–18% at nominal 5% when delta = −0.9).
  Transcribe their standard-error formula exactly.

### SSRN-id2517662 — Kostakis, Magdalinos & Stamatogiannis 2015, Robust econometric inference for stock return predictability (RFS)
- "IVX: an instrument z_t = Σ (1 − c/n^alpha)^{t−j} Δx_j with c = 1, alpha = 0.95; a Wald
  statistic valid across unknown persistence (stationary, near-unit, unit root)"
- I IMPLEMENTED IVX with those settings and a Wald ≥ 3.84; measured size 4–9%, power ~77%.
  Transcribe their estimator, variance and any finite-sample correction (they mention one).

### event_study_chapter_1_2008_vol_1 — Kothari & Warner 2007, Econometrics of Event Studies (Handbook ch. 1)
- "the classic test (mean CAR over an estimation-window sd); event-induced variance breaks
  it (BMP standardised cross-sectional t); Corrado's rank test is outlier-robust; clustered
  event dates break the standard tests"
- used to pick Corrado's rank test as the event screen's verdict and a shifted-calendar
  bootstrap for overlapping windows (my construction). Also: short-horizon event windows
  (≤ 40 days) are the reliable ones; long-horizon tests are unreliable.

### w22208 — Moreira & Muir, Volatility Managed Portfolios (NBER 22208; J. Finance 2017)
- "scaling exposure by inverse recent variance raises Sharpe and produces alpha (market:
  alpha 4.9%, appraisal ratio 0.33, 25% Sharpe increase); the managed portfolio scales UP
  to 2–3× in calm markets, so the gain needs LEVERAGE"
- used to say the vol-timing gain is void under a no-leverage cap and undetectable at daily
  n with GARCH (0.05, 0.90)

### The Impact of Volatility Targeting — Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & van Hemert 2018 (JPM)
- "volatility targeting improves Sharpe for risk assets (equities, credit) via the leverage
  effect; negligible for bonds, currencies, commodities; reduces tail risk everywhere"
- used in ruling (d): vol_target is a premium-across-names family, not a timing family

### main — Frazzini & Pedersen 2014, Betting Against Beta (JFE)
- "low-beta assets earn higher risk-adjusted returns; BAB factor positive in every 20-year
  subperiod; explained by LEVERAGE CONSTRAINTS (constrained investors overweight high beta)"
- used as the mechanism for the low-vol premium across names and as 'this estate's own
  constraint'

### ssrn-980865 — Blitz & van Vliet 2007, The Volatility Effect
- "global low-vol minus high-vol decile alpha spread ~12% a year 1986–2006; explanations:
  leverage restrictions, inefficient two-step investment, behavioural biases"
- used for the low-vol tercile's ALPHA on the universe as a screen; I planted a world where
  Sharpe decreases in volatility (0.9 at the lowest to 0.1 at the highest)

### UDE_160323 — Novy-Marx 2016, Understanding defensive equity
- "high-vol and high-beta stocks tilt to small, unprofitable growth firms; those tilts
  explain the poor performance of aggressive stocks and the abnormal performance of
  defensive strategies"
- used to BOUND the low-vol claim: 'real as a cross-name tilt and partly a quality premium
  in disguise'

### Momentum Crashes — Daniel & Moskowitz (NBER 20439; JFE 2016)
- "momentum crashes when the market rebounds after severe declines; past losers behave
  like a short call option; option-like payoff; a dynamic (vol-scaled) momentum strategy
  roughly doubles the Sharpe"
- used to build a CRASH world (the last 300 dev bars reverse) and to say a screen on dev
  cannot see a crash in the tail. I did not test their dynamic strategy.
