# REPORT G7 — five statistical papers, read against the attributions

Read on 2026-10-02 from the extracted text files in this folder. "L###" is the line in the text file, so the owner can check each quote without the PDF. Verdicts are on the ATTRIBUTION, not on the paper.

Headline for the two adaptations the brief flagged:

- **Bootstrap on a leave-one-out Sharpe RATIO (Ledoit–Wolf): MISUSE.** The paper's object is the DIFFERENCE, its standard error is the delta-method gradient of that specific function, and it says in so many words that a non-studentized bootstrap buys nothing. A ratio of Sharpes has a denominator that passes through zero for exactly the strategies we care about.
- **exp(entropy) of positive mean contributions across bucket members (Meucci): MISUSE.** The paper's measure is defined over UNCORRELATED principal portfolios and over VARIANCE shares; it explicitly rejects entropy over raw member weights because that "does not account for the volatilities and the correlations". Our adaptation returns 6 for six names with correlation 0.9. Polakow–Gebbie independently warns against exactly this.

---

## 1. Wang & Ramdas (2022) — False discovery rate control with e-values

**Citation (from text, L1–47, L1632–1634).** Ruodu Wang and Aaditya Ramdas, "False discovery rate control with e-values", *Journal of the Royal Statistical Society Series B* 84(3), 822–852, 2022. DOI 10.1111/rssb.12489. Received 18 Nov 2020, accepted 19 Nov 2021.

### Attributions

**(a) "e-values control FDR in sequential/online settings; the e-BH procedure" — PARTLY ACCURATE.**
The e-BH procedure is a *batch* procedure over K hypotheses fixed in advance; its headline property is dependence, not sequence:
> "the e-BH procedure controls the FDR at the desired level—with no correction—for any dependence structure between the e-values." (abstract, L33–35)

The sequential connection is only that the *inputs* can be stopped e-processes (Section 2 item 3, L186–194), and that Section 7 runs a bandit where arms are visited in a fixed order and each arm is stopped early — but e-BH is still applied once, at the end, to the K stopped values (L1279–1280). The procedure is defined by k*_e = max{k : k e_[k]/K ≥ 1/α} (Eq. 1, L113–119). *Online* FDR — hypotheses arriving indefinitely with decisions made as they arrive — is not in this paper; that is Xu & Ramdas (2024) e-LOND, and anytime-valid FDR over a running e-BH is Fischer & Ramdas (2025) "stopped e-BH" (links below).

**(b) "used to say a standing hunt can spend an alpha budget per look and earn some back per discovery" — WRONG as an attribution to this paper.**
Nothing in the paper has a budget that is spent per look or replenished per discovery; that is alpha-investing (Foster & Stine 2008) and its e-value descendant e-GAI (2025). What the paper does have is self-consistency — more discoveries lower the bar for all of them, in one batch:
> "an e-testing procedure is said to be self-consistent at level α ... if ... every rejected e-value e_k satisfies e_k ≥ K/(αR)." (Section 5, L531–534)

and a *post-selection* rule that lets you shrink the set first and test at an amended level:
> "run the e-BH procedure on S at the amended level α̃ := α|S|/K." (L621)

Both are static. K is the number of hypotheses *in the batch*; a hunt that keeps adding candidates is adding to K and must recompute.

**Numbers I cited:** none. The paper's: boosting factor "between 1.3 and 10 is common in stylized settings" (L657–658); FDR bound K0 α / K (Theorem 2, L524–525); realised FDP of e-BH in the bandit sims ~1.5% at nominal α = 5% (Table 2, L1419), i.e. conservative by a factor of three; crypto example K = 496 coins, T = 78 months, Jan 2015–Jun 2021, 126 alive at the end (L1389–1394).

### The paper's own limitations, assumptions, data
- e-values are *less powerful* than p-values when the model is right: "p-values will often yield more 'powerful' (single/multiple) tests when the underlying modelling assumptions are true" (L296–298).
- The FDR bound "is usually quite loose since y_α ... is typically much smaller than α" (L921–923).
- Approximate e-values with E[E] ≤ 1+ε propagate *linearly* into the FDR level (Remark 7, L694–706) — so a mis-specified null (e.g. a wrong cost) moves the FDR directly.
- Real-data example: "We ignore transaction costs" (L1404); "our goal is not to predict future price movements, on which we do not have much to say" (L1401–1402); dead coins treated as e < 1/α (L1476–1479).
- Simulations: arms independent, log-normal rewards, α = 0.05, K = 500, n = 50 (L1366–1374).

### Where it breaks / transfers in our setting
- **It transfers unusually well in one respect**: Example 1 and Section 8 ARE our problem. Null per strategy: E[X_{k,j} | F_{j−1}] ≤ 1 (gross growth ≤ 1 given the past); e-value = terminal wealth, E_k = ∏ X_{k,j} (L272–273, L1460–1468). A long-only, no-leverage strategy has nonnegative wealth, so this is a valid e-value with *no* distributional assumption and *any* serial dependence — volatility clustering is irrelevant. Computed on **net** wealth (after the 11 bps round trip), the null becomes "no edge net of our costs", which is the right null.
- **Power is the problem.** With K = 30 strategies and α = 0.05, a single rejection needs e ≥ K/(αR) = 600, i.e. the strategy must have multiplied wealth 600× over the window. Over 3,300 bars at daily crypto volatility that is not a test, it is a formality. The empirical-Bernstein e-value in the side note (L279–292, exp(λ(X−1) − ψ(λ)(X−1)²) mixed over λ) is far more powerful and is the one to use; boosting (Section 4.2) needs the null distribution, which we do not have.
- **Selection.** The e-value is valid for a strategy *fixed before the data*. A parameter searched on the same window is e-hacking (Ramdas et al. §6.4 below); the fix is a pre-specified mixture over the grid (averaging is always valid, L709–717 of the Ramdas paper).
- The dependence robustness is exactly what a small universe of correlated strategies needs; this is the paper's genuine gift to us.

### Replications / critiques (web)
- Conservatism is the known weakness; Lee & Ren (2024) "Boosting e-BH via conditional calibration": https://arxiv.org/pdf/2404.17562 — e-BH "often achieves an FDR much lower than the target level".
- Randomised e-values to recover power: https://arxiv.org/html/2305.11126 ; improved thresholds: https://arxiv.org/pdf/2408.11307.
- Online e-values (what attribution (a) actually needed): Xu & Ramdas (2024) e-LOND https://proceedings.mlr.press/v238/xu24a/xu24a.pdf — and its own power loss motivates e-GAI https://arxiv.org/abs/2506.01452 ; stopped e-BH (anytime-valid FDR) https://arxiv.org/html/2502.08539.

### What we should have used and did not
The terminal-net-wealth e-value of Example 1 / Section 8 as the *claim* statistic per strategy, with the empirical-Bernstein variant for power, and e-BH over the bucket for the multiplicity — not as a per-look budget. For a standing hunt, cite Xu–Ramdas e-LOND, not this paper.

---

## 2. Ramdas, Grünwald, Vovk & Shafer (2023) — Game-Theoretic Statistics and Safe Anytime-Valid Inference

**Citation (L1–7).** Aaditya Ramdas, Peter Grünwald, Vladimir Vovk and Glenn Shafer, "Game-Theoretic Statistics and Safe Anytime-Valid Inference", *Statistical Science* 38(4), 576–601, 2023. DOI 10.1214/23-STS894. A survey; no data of its own.

### Attributions

**(a) "e-processes and confidence sequences give valid inference at any stopping time" — ACCURATE.**
> "measures of statistical evidence and certainty—e-processes for testing and confidence sequences for estimation—that remain valid at all stopping times, accommodating continuous monitoring ... and optional stopping or continuation for any reason." (abstract, L8–12)

Definitions: e-process, E[E_τ] ≤ 1 for every stopping time τ and every P in the null (L513–518); confidence sequence, P(∀t ≥ 1: φ(P) ∈ C_t) ≥ 1−α (L671–677); Ville's inequality P(sup_t M_t ≥ α) ≤ 1/α (L566–573).

**(b) "an anytime-valid trigger that may be checked after every look" — ACCURATE, with three conditions I did not carry.**
The trigger itself is in the paper: "reject the null (and stop) the first time the process reaches or exceeds 1/α" (L633–634). The conditions:
1. The bet must be fixed *before* the outcome and have E_P[S_t | F_{t−1}] ≤ 1 for *every* P in the null (Eq. 1, L246–253). A "look" that re-fits the strategy on the data it then scores is not a bet.
2. Validity is relative to the *filtration*: "The choice affects both safety (the set of stopping times τ for which the expected value of E_τ does not exceed one under the null)" (§8.2.2, L2398–2405). A stop rule that peeks at other strategies, or at information the e-process never saw, is outside the guarantee.
3. §6.4: "A statistician is e-hacking, for example, whenever they implement many betting strategies with given data and report only the one that yields the greatest wealth." (L2173–2176) — this is a parameter grid. Averaging is the sanctioned route and "the e-values to mix and the weights for the mixture must be chosen without looking at the data" (L715–717).

**(c) "a trigger that was 'honest but blind to uninformative evidence'" — NOT IN THE PAPER in those words; PARTLY ACCURATE as a paraphrase of one real property.**
The real property: these are power-one tests that never accept. "Our framework resembles the 'power-one tests' of Darling and Robbins (1968), where we do not commit to a stopping rule, and could keep going if we do not reject" (L643–645). Also: evidence "may decrease as we collect more data" and the running maximum "is not an e-process" (L539–546). So an e-process trigger can say "reject" or "not yet", never "nothing here, abandon". If that is what "blind to uninformative evidence" meant, it is right and matters for a hunt that must kill dead candidates. If it meant something else, the paper does not support it.

**Numbers I cited:** none. The paper's: anytime-valid CSs "tend to get between 1.5 and 2 times as wide" than fixed-n CIs (Appendix B, L2674–2676); CS width scales as σ t^{−1/2} √(log t + log α^{−1}) (L1521–1523).

### The paper's own limitations, assumptions
- Price of safety (Appendix B, L2618–2697): at fixed n, the GRO e-variable has less power than the UMP Neyman–Pearson test; the authors argue the comparison is "only of limited use" because SAVI optimises a different criterion (log-wealth growth).
- Sub-Gaussian / bounded-variance CSs (§5.1, §5.2) need σ supplied in advance: "it is provably impossible to learn σ from the data itself" (L1584–1585). Only the *bounded* case (§5.3, X ∈ [0,1]) is variance-adaptive.
- Heavy tails: §5.2's Catoni-style supermartingale needs only a conditional variance bound and "the sub-Gaussian assumption can be relaxed with almost no practical consequence" (L1567–1569).
- "Bernoulli" appears only as the logrank reduction (L1270) and Wald's 2×2 table (L1377); there is no dedicated Bernoulli section.

### Where it breaks / transfers in our setting
- Serial dependence is fine: every supermartingale in §5 is stated with a *conditional* null E[X_i | F_{i−1}] = μ, so volatility clustering does not break validity. Heavy tails need §5.2, with a variance bound chosen a priori and stated (R1).
- **Resolution at 3,300 bars (derived from Eq. 22, L1508–1517; chosen inputs stated):** with daily σ ≈ 3% (crypto), α = 0.05, t = 3,300, the half-width is roughly 0.03 × √((ln 3300 + ln 20)/3300) ≈ 0.03 × 0.058 ≈ 17 bps/day. A net daily mean edge worth having at an 11 bps round trip is of order 2–10 bps/day. So a CS over one development window will generally *include zero* for every candidate; the trigger will mostly say "not yet", which is property (c) above biting.
- Bounded-means machinery (§5.3) assumes X ∈ [0,1]; long-only daily gross returns are bounded below by 0 but not above, so the plug-in martingale K_t needs a cap or the §5.2 route.
- Appendix B's 1.5–2× width is the honest cost of letting the hunt look after every bar instead of once.

### Replications / critiques (web)
- "Anytime validity is free: inducing sequential tests" (JRSSB 2026) https://academic.oup.com/jrsssb/article/88/4/1366/8493290 — any fixed-N test can be matched by an anytime-valid test *after* N observations, which qualifies the "price" the authors discuss.
- Time-sensitive anytime-valid testing (2026) https://arxiv.org/html/2605.06521v1 ; regularised e-processes https://arxiv.org/pdf/2410.01427 — both exist because the base methods lose power.
- Carefree multiple testing with e-processes https://pith.science/paper/2501.19360.

### What we should have used and did not
§5.2's bounded-variance supermartingale as the per-strategy e-process (not sub-Gaussian), a pre-registered mixture over the parameter grid instead of a grid search (§2.9), and the explicit statement that the trigger never accepts — so a separate, pre-declared *kill rule* is needed and is not supplied by this literature.

---

## 3. Ledoit & Wolf (2008) — Robust performance hypothesis testing with the Sharpe ratio

**Citation (L1–4, L48, L56).** Oliver Ledoit and Michael Wolf, "Robust performance hypothesis testing with the Sharpe ratio", *Journal of Empirical Finance* 15 (2008) 850–859. DOI 10.1016/j.jempfin.2008.03.002. Received 7 May 2007, accepted 18 Mar 2008.

### Attributions

**"the Jobson–Korkie test is invalid for heavy tails / time series; use a studentized circular block bootstrap for the DIFFERENCE of two Sharpe ratios, resampling the two series jointly" — ACCURATE.**
> "Unfortunately, this test is not valid when returns have tails heavier than the normal distribution or are of time series nature." (abstract, L15–16)
> "we suggest to construct a studentized time series bootstrap confidence interval for the difference of the Sharpe ratios and to declare the two ratios different if zero is not contained in the obtained interval." (L17–19)
> "we use the circular block bootstrap of Politis and Romano (1992), resampling now blocks of pairs from the observed pairs (r_ti, r_tn)′" (§3.2.2, L379–381)

**The adaptation — bootstrap on a leave-one-out Sharpe RATIO — is a MISUSE, on four counts:**
1. *Wrong functional.* The method is built for Δ = f(υ) with f(a,b,c,d) = a/√(c−a²) − b/√(d−b²) (Eq. 2, L149–153) and its standard error is the delta method with ∇f for *that* f (Eq. 4–5, L173–200). A ratio Sh_i/Sh_n is a different smooth function; its gradient blows up as Sh_n → 0, and the Sharpe of a candidate under test, or of a bucket minus one name, is frequently near zero. The difference has no such singularity. (The paper does say the machinery "could be modified to make inference for ... many other performance measures" (L623–626) — modified, with the correct gradient, not re-used.)
2. *Studentisation is the whole point.* If the ratio was bootstrapped as a percentile interval: "a non-studentized bootstrap does not provide improved inference accuracy compared to 'standard' inference based on asymptotic normality" (Remark 3.3, L466–468). Each bootstrap replicate needs its own standard error (L462–464).
3. *Block size.* The paper calibrates b with Algorithm 3.1 from a fitted semi-parametric model and says for daily data "one might want to use a bivariate GARCH model instead" of a VAR (L428–430). If the LOO bootstrap used a fixed or default block, it is not the paper's method.
4. *Multiplicity.* Leave-one-out over N names is N pairwise tests. The paper tests ONE pair and does not touch multiple comparisons (it cites Romano–Shaikh–Wolf 2008 for data snooping, L674).

What *is* legitimate: feeding the pair (r_full, r_minus-k) to the paper's test as two "strategies". High correlation between the two is not a problem — the test's Ψ̂ carries the covariance, and a small variance of the difference is exactly what the studentisation picks up.

**Numbers I cited:** none. The paper's (Table 1, L578–599): under t6-VAR at nominal 5%, JKM rejects 14.5%, HAC 7.9%, Boot-IID 7.3%, Boot-TS 5.1%. Under t6-IID: JKM 10.7%, Boot-TS 5.0%. Hedge-fund application: JKM p = 1.0%, Boot-TS p = 29.4% (Table 3, L633).

### The paper's own limitations, assumptions, data
- Strict stationarity: "the bivariate return distribution does not change over time" (L69–71).
- Moments: finite E r⁴ for i.i.d.; "finite 4 + δ moments ... together with an appropriate mixing condition" for time series (L168–172); second-order superiority proofs need 35 + δ moments, "too strong for most financial applications" (L316–318).
- HAC "is often liberal when sample sizes are small to moderate" (L298–300).
- Data: simulations T = 120 ("ten years of monthly data", fn 11, L481), GARCH coefficients from *weekly* US/UK indices (L525–527, fn 12); applications monthly, 01/1994–12/2003, two mutual funds and two hedge funds (L557–562).
- Scope disclaimer: "the task of choosing the appropriate performance measure is up to the finance practitioner, not the statistician" (L63–65).

### Where it breaks / transfers in our setting
- 3,300 daily bars is a much larger T than anything the paper studies; the bootstrap's small-sample advantage over HAC matters less, but daily GARCH is far stronger than the weekly-calibrated DGP, so the block calibration (Algorithm 3.1 with a GARCH fit) is more, not less, necessary.
- Crypto daily returns have kurtosis well beyond t6; the finite-fourth-moment condition is borderline and the paper offers no fix (it is the asymptotic premise).
- Stationarity over a window that spans several regimes is the assumption most likely false for us; nothing in the test detects it.
- Costs, long-only, universe size: irrelevant to the test; compute the Sharpes on net returns and the test is unchanged.

### Replications / critiques (web)
- Ledoit & Wolf (2018) generalise to any smooth function of moments — the route an honest "ratio" test would take: https://doi.org/10.2139/ssrn.3272196.
- Replication code for LW 2008/2011/2018: https://github.com/pfnaibert/LW-SR-VAR ; Wolf's own code via his publications page https://www.econ.uzh.ch/en/people/faculty/wolf/publications.html.
- Ardia & Boudt (2015) extend to modified Sharpe ratios: https://www.sciencedirect.com/science/article/abs/pii/S1544612315000264.
- I found no published replication that contradicts the main claim; the method is widely adopted. Say so rather than invent a critique.

### What we should have used and did not
The paper's own studentised *difference* test with GARCH-calibrated block size on the (full, minus-k) pair, from the published code; and Romano–Wolf stepdown over the N leave-one-out tests, which the authors themselves point to.

---

## 4. Meucci (2009/2010) — Managing Diversification

**Citation (L1–6, L27–28).** Attilio Meucci, "Managing Diversification", *Risk* 22(5), 74–79, 2009; SSRN 1358533, text version dated 27 Sept 2010.

### Attributions

**"effective number of bets = exp(entropy of the diversification distribution over principal portfolios), bounded 1..N" — ACCURATE (with the bound N − K under K constraints).**
> "N_Ent ≡ exp(−Σ_{n=K+1}^{N} p_n ln p_n), where the unconditional case corresponds to K = 0." (Eq. 18, L422–430)
> "N_Ent = 1 in fully concentrated positions, i.e. when all the risk is completely due to one single principal portfolio. On the other hand, N_Ent achieves its maximum value N − K" (L433–436)

with p_n ≡ w̃_n² λ_n / Var{R_w} over the *principal portfolios* w̃ = E⁻¹w (Eq. 7, L160–162).

**The adaptation — exp(entropy) of positive mean CONTRIBUTIONS across bucket members — is a MISUSE, on three counts:**
1. *It is the measure the paper rejects.* The whole construction exists because members are correlated: "although the securities in the market are correlated, it is always possible to determine sources of risk that are uncorrelated, and therefore additive" (L101–103). On weight-based entropy: "other definitions such as Bera and Park (2004) act on the portfolio weights, and thus do not account for the volatilities and the correlations in the market" (L440–443). Entropy over per-member contributions is a weight-based measure. Six names at pairwise ρ = 0.9 with equal contributions score 6 under the adaptation and roughly 1–2 under Meucci.
2. *Wrong quantity.* p_n is a variance share and is an r-square: "the generic term p_n equals the r-square from a regression of the total portfolio return on the n-th principal portfolio" (L164–166); the distribution is "always positive and always add up to one" (L410). Mean contributions are signed; restricting to the *positive* ones discards members and biases the count up. Nothing in the paper supports a signed or truncated distribution.
3. *Return and diversification are deliberately separate axes.* Expected return enters only through the mean-diversification frontier, argmax N_Ent(w) subject to μ′w ≥ φ (Eq. 19, L458–461). "Effective number of bets of mean contributions" collapses the two axes the paper keeps apart.

**Numbers I cited:** none. The paper's: 30 mid-caps equal-weighted vs cap-weighted benchmark, N_Ent ≈ 5.5 relative bets (L454); Russell 3000 fund, N_Ent ≈ 9 rising to ≈ 110 with two trades (L601–606).

### The paper's own limitations, assumptions, data
- Requires only "a well-defined covariance" (L119–120); covariance "by exponential smoothing daily observations" (L197–198).
- Random-matrix caveat: "one might be skeptical about the statistical significance of the eigendirections relative to the smallest eigenvalues, as purported by random matrix theory" (L252–254) — handled by conditioning them out.
- Long-short allowed and used to raise N_Ent: "long-short positions alternate to increase diversification ... N_Ent approaches thirty" (L524–527).
- Frontier with transaction costs is intractable exactly; heuristic selection (L539–543).
- Data: 30 Russell 3000 mid-caps; a Russell 3000 fund; no out-of-sample test of anything.

### Where it breaks / transfers in our setting
- **Long-only, no leverage:** the paper's high N_Ent values are reached by shorting. A long-only bucket is bounded far below N − K in practice; with a dominant market factor (crypto), the unconditional N_Ent will sit near 1–2 whatever the names.
- **Appendix A.4 is the relevant case for us**: in a single-sector equal-beta market with a budget constraint, 1 is the leading eigenvector and "the budget constraint fully determines the exposure to the first factor and has no effect on the remaining factors" (L859–860). So the right number for a long-only bucket is the *conditional* N_Ent with K = 1 (Eq. 9 / Eq. 17), which asks how well the manager spreads the risk he can actually control.
- Small universe: a 6×6 covariance from 3,300 bars is well estimated (T/N ≈ 550); estimation error is not the issue, factor structure is.
- Costs: irrelevant to the measure; relevant only to the frontier (Eq. 22–24).

### Replications / critiques (web)
- PCA bets are unstable, non-unique and sign-ambiguous; Meucci himself moved to minimum-torsion factors: Meucci, Santangelo & Deguest (2015) https://www.risk.net/risk-management/2433224/risk-budgeting-and-diversification-based-on-optimised-uncorrelated-factors ; https://www.researchgate.net/publication/272236609_Measuring_Portfolio_Diversification_Based_on_Optimized_Uncorrelated_Factors.
- Counter-intuitive case: in a homogeneous market with tiny but equal correlation the PCA number of bets is 1, not ≈ N — Deguest, Martellini & Meucci, "Risk Parity and Beyond" https://www.ssrn.com/abstract=2355778 (PDF https://www.top1000funds.com/wp-content/uploads/2014/04/Risk-Parity-and-Beyond-From-Asset-Allocation-to-Risk-Allocation-Decisions.pdf).
- EDHEC on factor-based measures: https://climateinstitute.edhec.edu/publications/improved-risk-reporting-factor-based-diversification-measures.

### What we should have used and did not
Meucci's own N_Ent on the bucket covariance, conditional on the budget constraint (K = 1), or the minimum-torsion variant; and if what we actually want is concentration of *return attribution*, a plain Herfindahl over signed contributions, named as concentration and not as bets.

---

## 5. Polakow & Gebbie (2006/2008) — How many independent bets are there in an emerging market?

**Citation (L1–5; web).** Daniel Polakow and Tim Gebbie, "How many independent bets are there in an emerging market?", arXiv:physics/0601166v3, 11 Jan 2008 (the "March 12, 2018" date in the text is the arXiv compile stamp). Published as "How many independent bets are there?", *Journal of Asset Management* 9, 278–288 (2008), DOI 10.1057/jam.2008.26 — https://link.springer.com/article/10.1057/jam.2008.26.

### Attributions

**"SVD + Kaiser–Guttman criterion to count independent bets; effective breadth far lower than the asset count" — ACCURATE.**
> "We utilize a simple singular-value decomposition (SVD) and the Keiser-Gutman stopping criterion to select the integer-valued effective dimensionality of the correlation matrix of returns." (abstract, L12–16)
> "the Keiser-Gutman [4] stopping criterion to select those eigenvectors with eigenvalues greater than or equal to one" (L155–156)

Numbers: 41 JSE stocks → "no more than 8 dimensions. This translated into an effective breadth of about 3. The conventional use ... would estimate breadth here at √41 = 6" (L186–191); adding 8 bonds → 9 dimensions, breadth 3 vs 7 (L199–201); adding 13 international assets → 13 dimensions, "breadth is closer to 4" vs ≈ 8 (L298–300). Note the paper's "breadth" is √(dimensions) — it takes the square root of the retained-eigenvalue count as Grinold's √BR. So "far fewer bets" is 8 vs 41 at the dimension level and 3 vs 6 at the IR level; do not mix the two.

**"used to say a bucket of six correlated names is far fewer than six bets" — the direction is SUPPORTED; the tool is weaker than I implied.**
- KG is integer-valued and hard-thresholded at 1: an eigenvalue of 1.05 counts, 0.95 does not. On six names it returns 1, 2 or 3 with no error bar. The paper offers no test, no interval, no stability check: "The period of 4.3 years is arbitrarily chosen" (L174–175).
- The paper itself warns against the entropy adaptation in §4 above: "Many definitions of entropy assume, a priori independence amongst the states (here bets) of the system, this as we argue may in fact end up being problematic" (L164–167).

**Numbers I cited:** none beyond the direction. The paper's are above.

### The paper's own limitations, assumptions, data
- Data: daily, "4.3 years (March 2003 – present)", 41 most-liquid JSE stocks (Top-40), 8 government bonds, 13 hard-currency international indices (L172–176, L193–195, L261–267). One emerging market, one period.
- Correlation-matrix SVD; no shrinkage, no rolling window, no significance.
- Lemma 1.2: "Skill is not generally or simply scalable over breadth" (L121–124) — a claim argued, not measured ("A prefatory analysis of several South African fund managers", L400).
- Preprint quality: "Keiser-Gutman" throughout, a dangling reference "[3, ?]", results given from scree plots only.

### Where it breaks / transfers in our setting
- With N = 6 and T = 3,300, the Marchenko–Pastur noise edge is (1 ± √(6/3300))² ≈ 0.92–1.09 (derived), so the known KG over-retention problem is *small* for us — but the hard threshold still turns a continuous spectrum into a coin-flip at eigenvalues near 1. For six crypto names with one dominant factor, KG will typically return 1 or 2; that is the right order of magnitude, badly resolved.
- The breadth → IR step (Grinold's law) assumes a constant IC across bets, which the paper itself disputes (Lemma 1.2) — so the square-root step should not be carried into our sizing.
- Long-only / no-shorting: the paper's pair-trade remark ("a pair-trading strategy ... creates a dimension of independence", L412–414) is a route closed to us.

### Replications / critiques (web)
- KG "regularly overestimates the number of factors to retain" in simulation: Braeken & van Assen, "An Empirical Kaiser Criterion" https://www.apa.org/pubs/journals/features/met-met0000074.pdf ; "Abandon the eigenvalue-greater-than-one criterion" https://www.researchgate.net/publication/223726896.
- Dichotomous behaviour of KG under equi-correlation (exactly the one-factor case we face): https://arxiv.org/pdf/2210.12580.
- Parallel analysis / Marchenko–Pastur reference values as the replacement (EFAtools EKC): https://rdrr.io/cran/EFAtools/man/EKC.html.

### What we should have used and did not
Parallel analysis or the Marchenko–Pastur edge instead of the fixed 1.0 threshold; report the integer count beside Meucci's continuous conditional N_Ent so the two agree or disagree visibly; and take the paper's own warning about entropy over non-independent states as a stop sign for the adaptation in §4.

---

## Cross-cutting

1. Two of the five attributions were to a paper that *does* what I claimed but not for the object I applied it to (Ledoit–Wolf: difference not ratio; Meucci: variance shares of uncorrelated bets, not signed mean contributions of correlated names). Both adaptations invert the paper's central idea rather than extend it.
2. The e-value attributions were to the right literature but the wrong papers: the "budget per look, earn back per discovery" idea is Foster–Stine alpha-investing / e-GAI; "online" FDR with e-values is Xu–Ramdas e-LOND. Wang–Ramdas is a batch procedure whose real gift is the terminal-wealth e-value of Example 1, which we did not use.
3. The one genuinely clean transfer is Ramdas et al.'s anytime-valid trigger — subject to pre-fixed bets, a declared filtration, no grid-hacking, and the honest arithmetic that at 3,300 daily bars a confidence sequence will usually include zero for an edge of the size our costs leave.
