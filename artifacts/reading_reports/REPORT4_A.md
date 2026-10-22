# Reading report 4-A — Jensen, Kelly & Pedersen 2023, "Is There a Replication Crisis in Finance?" (read for the estate's decay model)

Reader: Fable 5.1 subagent, 2026-10-02. Source actually read: NBER WP 28432 (February 2021) and its online appendix (data.nber.org/data-appendix/w28432), both in full via pdftotext; the Journal of Finance PDF returned 403. Page and equation numbers are the WP's; percentages are "WP 2021" until checked against the published tables. Returned as a message; saved verbatim in substance by the session.

**Citation.** Jensen, Theis Ingerslev, Bryan T. Kelly and Lasse Heje Pedersen, "Is There a Replication Crisis in Finance?", Journal of Finance 78(5), 2023, 2465–2518, DOI 10.1111/jofi.13249; NBER WP 28432. Abstract: "The majority of asset pricing factors: (1) can be replicated, (2) can be clustered into 13 themes, the majority of which are significant parts of the tangency portfolio, (3) work out-of-sample in a new large data set covering 93 countries, and (4) have evidence that is strengthened (not weakened) by the large number of observed factors." Attribution note: JKP cite neither Harvey & Liu 2018 nor Jones & Shanken 2005 — same model family, separate lineage.

## The hierarchical model, transcribed

Single factor (§1.1, pp. 10–11): (1) f_t = α + β r^m_t + ε_t, ε_t ~ N(0, σ²), σ and β "observable"; prior "α ~ N(0, τ²). The mean of zero implies that CAPM holds on average"; (2) α̂ = (1/T) Σ (f_t − β r^m_t) ~ N(α, σ²/T);

```
(4)-(5) E(α | α̂) = κ α̂,   κ = τ² / (τ² + σ²/T) = 1 / (1 + σ²/(τ² T))
(6)     Var(α | α̂) = κ σ²/T = 1 / (1/(σ²/T) + 1/τ²)
```

"The more data we have (higher T), the less shrinkage there is ... the stronger is the prior of zero alpha (i.e., lower τ), the heavier is the shrinkage" (p. 11).

Alpha-hacking (Proposition 1, p. 12): in-sample f_t = α + β r^m_t + ε̃_t + u, u ~ N(μ, σ_u²), total in-sample variance σ̄² = σ² + σ_u²; out of sample ε_t ~ N(0, σ²). Footnote 14: the inflation "cannot be detected by looking at the in-sample variance of residual returns since the alpha-hacking term u does not depend on time t."

```
(8)  E(α | α̂) = −α₀ + κ^hacking α̂,  κ^hacking = 1/(1 + σ̄²/(τ² T)),  α₀ = κ^hacking μ ≥ 0
```

Proposition 6 (appendix A, eq. A.1, p. 53) — backtest plus live period:

```
E(α | α̂, α̂^oos) = κ^oos ( w (α̂ − μ) + (1 − w) α̂^oos ),  w = (σ²/T^oos) / (σ̄²/T + σ²/T^oos)
κ^oos = 1 / ( 1 + 1 / ( τ² ( [σ̄²/T]⁻¹ + [σ²/T^oos]⁻¹ ) ) )
```

"10 years of backtest plus 10 years of live performance is more meaningful that 20 years of backtest" (p. 53). μ and σ_u are never estimated; the hacking test is the cross-sectional regression of OOS on IS alpha, "looking for the signatures of alpha-hacking in the form of a negative intercept term or a slope coefficient that is too small" (p. 12).

Hierarchical alphas (Proposition 3, pp. 15–17): (14) α_i = c + w_i, c ~ N(0, τ_c²), w_i ~ N(0, τ_w²); shocks variance σ², pairwise correlation ρ. Finite-N posterior mean (16) and the N → ∞ limit (17): E(α_i | ·) → [1/(1 + ρσ²/(τ_c² T))] ᾱ̂ + [1/(1 + (1−ρ)σ²/(τ_w² T))] (α̂_i − ᾱ̂); (18) Var decreasing in N; p. 17: "we cannot precisely estimate the overall alpha even with an infinite number of correlated factors—the correlated part never vanishes." Multi-level (Proposition 4, pp. 18–19): (21) α_i = α_o + c_j + s_n + w_i, α_o = 0 empirically; (23) Ω = M M' τ_c² + Z Z' τ_s² + I τ_w²; (24) E(α | α̂) = (Ω⁻¹ + T Σ⁻¹)⁻¹ (Ω⁻¹ 1 α_0 + T Σ⁻¹ α̂); (25) Var = (Ω⁻¹ + T Σ⁻¹)⁻¹.

Empirical-Bayes τ (§1.3, appendix B): crude τ_c² = (1/(J−1)) Σ (ĉ_j − c̄̂)², τ_w² = (1/(NK−N−J)) Σ ŵ_i² — "too crude, because they ignore sampling variation"; actual: maximise the marginal likelihood α̂ ~ N(0, Ω(τ_c, τ_s, τ_w) + Σ̂/T), every factor scaled to 10% annual idiosyncratic vol, block-equicorrelated Σ̂ by cluster, Σ̂/T from 10,000 bootstraps; no hyperprior. Table B.1 (monthly %, 10% vol): USA τ_c 0.374, τ_w 0.209; Developed 0.263 / 0.183; Emerging 0.307 / 0.233; joint 0.301 / 0.189, τ_s 0.091; US size groups τ_c 0.272–0.535.

Discovery (pp. 22–23): E(α_i|·)/√Var > 1.96, one-sided Bayesian p < 2.5%; Proposition 5: the Bayesian FDR is the average Bayesian p-value; empirically FDR 0.12%, FWER 11.96%; 118 of 153 world factors are discoveries.

## The numbers

Shrinkage at their T (fn 37, p. 38): κ = 1/(1 + σ²/(T τ²)) = 0.9 with σ² = 10%²/12, T = 420 months, τ = 0.43%/month. Toy (p. 40): a prior as informative as a 10-year sample gives κ = 1/2. Replication rates (Figures 1, 3, 5): HXZ raw baseline 35.0%; JKP raw 56.9%; CAPM alphas OLS 84.9%; Benjamini-Yekutieli 77.3%; EB-US 84.0%; EB-US conditioned on global 80.7%; World EB 84.9%; uncapped value weights 77.3%; developed ex-US EB-All 77.8%, emerging 76.5%; 10 of 13 themes ≥ 75% (exceptions seasonality, leverage, size). In-sample vs out-of-sample (§3.2, p. 37): "average in-sample alpha is 0.45% per month and the average out-of-sample alpha is 0.31% when looking post-original sample (or 0.32% when looking pre- and post-original sample), implying a decline of about a third" — against McLean-Pontiff's 58%. Sign survival 84.3% / 82.6% / 88.5%. OOS-on-IS slopes 0.43 (pre), 0.25 (post), 0.30 (combined), intercepts positive; Fig. C.5 quadratic post-sample y = 0.12 + 0.97x − 0.72x², t(x²) −4.10 — significant concavity. Global (Fig. 6): world-ex-US α = 0.067 + 0.73 US α, R² 0.49. Why more factors strengthen (pp. 6, 16, 20): precision rises via (18); point estimates fall; "the two effects almost exactly offset"; "if we observe a cluster of factors in which most perform poorly, then this evidence reduces the posterior alpha even for the few factors with strong performance" (p. 20).

## Data mining vs arbitrage

Not adjudicated. p. 38: the no-hacking benchmark slope is 0.9, "the slope coefficients in Figure 7 are too low relative to this Bayesian benchmark"; "while we can rule out pure alpha-hacking (or p-hacking), there is some evidence that the highest in-sample alphas may either be data-mined or arbitraged down." Pure hacking rejected (slope > 0, intercept positive). Footnote 10 cites Jacobs & Müller 2020. Factors EB discovers but BY rejects earn 0.42%/month out of sample (t 4.2).

## Data, assumptions, limitations

153 factors, one-month holding, tercile spreads, capped value weights, CAPM alpha vs regional market; 93 countries; US from 1926, most developed from 1986, through 2019-12; 13 clusters by Ward linkage on one minus pairwise correlation of CAPM residuals (correlation clusters, not rule shapes). Assumptions: normal alphas and shocks; zero-mean prior "to enforce conservatism"; α_o = 0; betas known; 10% vol rescaling; block Σ; EB plug-in τ; clusters fixed; GROSS alphas — no transaction costs. Robustness: replication rate flat over τ_c ∈ [0.15%, 0.45%] (Fig. 9) — insensitivity of the RATE, not of the POINT estimates the estate sizes on; the Harvey unobserved-factor adjustment moves τ_c to 0.29% or 0.21%.

## Transfer to 14 to tens of strategies (reader's derivation, flagged)

The paper never discusses small N; its validating simulation uses 130 factors in 13 clusters over 68 years. A variance-component MLE with between-unit dispersion below sampling noise sits at zero — a τ̂ = 0 at N 14 is an absence of measurement, not a measurement (R4 clause c). Prior τ in Sharpe units from Table B.1 (σ = 2.887%/month): US total τ 0.43%/month → τ/σ 0.149 monthly → ≈ 0.52 annual Sharpe; joint regions ≈ 0.43; Harvey-conservative ≈ 0.36 — gross equity long-short CAPM alphas; for long-only, unlevered, cost-netted daily strategies the conservative end or below, chosen a priori. Shrinkage at the estate's T (daily, τ_SR 0.5): T 250 → κ 0.20; 500 → 0.33; 1,000 → 0.50; 2,500 → 0.71; at τ_SR 0.35: 0.11 / 0.20 / 0.33. Decay at N 14: the OOS-on-IS slope's SE is roughly three times theirs — unidentifiable; what is available is Proposition 6 with τ fixed and ONE pooled ratio Σ α̂_oos / Σ κ_i α̂_IS over true reserved windows, read against the Bayesian benchmark. Theme clusters → shape clusters: admissible only where members' residual returns co-move (their within-cluster correlation > 0.5 for 10 of 13); use clusters for Σ's blocks and a FIXED τ_c, never to estimate τ_c. Timing strategies, crypto, fx: silent (only fn 9 cites TSMOM and carry); the benchmark for a long-only timing rule is the estate's choice.

## What to use

Eq. (5)/(6) and Proposition 6 with τ fixed a priori in Sharpe units (0.35–0.5, stated as chosen); shrink each strategy's net Sharpe by κ = 1/(1 + 1/(τ² T)); measure decay only as the one pooled ratio; do not run the EB MLE of τ until several clusters have ten-odd members each.

| Item | Paper | Transfer at N ≈ 14 |
|---|---|---|
| Prior | α ~ N(0, τ²); hierarchical α_i = c_j + s_n + w_i, α_o = 0 | zero-mean prior on NET alpha vs buy-and-hold |
| Posterior mean / variance | κ α̂, κ = 1/(1 + σ²/(τ²T)); κσ²/T | scalar form per strategy |
| τ | MLE over 153 factors | not identifiable; fix a priori: annual-Sharpe sd 0.35–0.5 |
| Hacking | eq. (8); Prop. 6 for IS + OOS | weight live vs backtest by Prop. 6 |
| Shrinkage at their T | κ 0.9 at 420 months | κ 0.2–0.5 at 1–4 years of daily bars |
| OOS decay | IS 0.45 → OOS 0.31 %/month, "about a third"; MP's 58% not reproduced | one pooled ratio, never per strategy |
| Slope | 0.25–0.43 vs benchmark 0.9 | unidentifiable at N 14 |
| More factors | precision rises, points fall, "almost exactly offset" | needs many low-ρ strategies |
| Mining vs arbitrage | undecided | not resolvable from JKP |
