# Reading report 3-A — Efron-Morris 1977, Morris 1983, Jones-Shanken 2005, Harvey-Liu 2018 (read against addendum 486 and the two-way-ratchet request)

Reader: Fable 5.1 subagent, 2026-10-02, read-only. Returned as a message; saved verbatim in substance by the session. Page numbers are the papers' own.

## 0. Read status

| File | Identified as | Pages | Read |
|---|---|---|---|
| Steins_Paradox_in_Statistics.pdf | **cannot be read** — 9-page image-only scan (Xerox WorkCentre 7665, 2007), zero extractable characters; no rasteriser on this machine | 9 | NO |
| morris.pdf | Morris 1983, JASA 78(381), 47–55 | 10 | YES, full |
| doi_10.1016_j.jfineco.2004.08.009.pdf | Jones & Shanken 2005, JFE 78, 507–552 | 46 | YES, full |
| OP-REVF180014.pdf | **Harvey & Liu 2018, Review of Financial Studies 31(7), 2499–2552** — not Review of Finance | 54 | YES, full |

Efron & Morris 1977 was NOT read. Its attribution was checked against Morris 1983, same author, same algebra, same 18-batter example ("the batting averages Y_i after the first 45 at bats, that is, in the equal variance case (Efron and Morris 1975)", p.52). Everything on paper 1 is marked [indirect].

## 1. Efron & Morris 1977 — NOT READ

Attribution "James-Stein, pool toward the group in proportion to each cell's sample size": **WRONG [indirect, high confidence]**. (a) The 1977 baseball example is the EQUAL-variance case (every batter at 45 at-bats), where the shrinkage is one common number: Morris p.48, after (1.12): "the shrinkage B = V/(V + A) not depending on i"; p.52: "The shrinking rule … has B̂ = .675". (b) Sample-size-proportional shrinkage is the UNEQUAL-variance case, and Morris p.49: "Stein's estimator should not be used in the unequal variances case. Then, other estimators are required, and they turn out to be more difficult to evaluate mathematically." Our 12 cells have unequal look counts (and Kish-effective counts certainly do): the James-Stein formula cited does not apply; Morris (5.4)/(5.5) with iteration does.

## 2. Morris 1983

**Citation.** "Parametric Empirical Bayes Inference: Theory and Applications. CARL N. MORRIS. Journal of the American Statistical Association, March 1983, Volume 78, Number 381, Applications Section", pp. 47–55; presented at the August 1982 ASA meeting as a General Methodology Lecture.

**Attribution "parametric empirical Bayes, the prior's strength as a pseudo-count of observations" → PARTLY (PEB accurate; pseudo-count NOT ADDRESSED).** p.51: "Parametric empirical Bayes (PEB) is needed to deal effectively with those cases in which k is too small for Bayes's theory to approximate well." Morris parameterises prior strength as a VARIANCE A, never as a number of prior observations; the only count-like language is actuarial credibility (p.49). p.49: "the empirical Bayes model in Section 1 concentrates on estimating the first two moments of the prior distribution and, does not use its form." The pseudo-count parameterisation is explicit in Jones & Shanken (A.3)/(A.6) — credit is misassigned.

**Transcribed formulas (pp. 47–48, 53).**

```
(1.1)  Yi | θi ~ N(θi, Vi), independent, Vi KNOWN
(1.5)  θ̂i = (1 − Bi) Yi + Bi θ̃i,  0 ≤ Bi ≤ 1
(1.6)  θi | β, Ai ~ N(zi'β, Ai)
(1.8)  θi* = (1 − Bi) Yi + Bi zi'β
(1.9)  Bi = Vi / (Vi + Ai)                          ← the shrinkage factor
(1.10) Yi | β, Ai ~ N(zi'β, Vi + Ai)
(1.12) θi* = (1 − B) Yi + B zi'β,  B = V/(V + A)     [equal-variance case]
(1.13) S = Σi (Yi − zi'b)²                          [between-cell dispersion]
(1.14) E B̂ = B if B̂ = (k − r − 2) V / S
(1.19) B̂ = ((k − r − 2)/(k − r)) · V / (V + Â⁺)
(1.20) Â = S/(k − r) − V,  Â⁺ = max(0, Â)
(1.16) E(θ̂i − θi)² = V(1 − B) + ((r + 2)/k) V B
(1.17)              = V(1 − ((k − r − 2)/k) E B̂)     "less than V provided r ≤ k − 3"
Unequal variances (p.53):
(5.1) θ̂i = (1 − B̂i) Yi + B̂i (zi'β̂);  (5.2) β̂ = (Z'DZ)⁻¹ Z'DY, D = Diag(W);  (5.3) Wi = 1/(Vi + Â)
(5.4) Â = Σ Wi{ (k/(k−r))(Yi − zi'β̂)² − Vi } / Σ Wi   [Â forced ≥ 0]
(5.5) B̂i = ((k − r − 2)/(k − r)) · Vi/(Vi + Â);  (5.9) V̄ = Σ Wi Vi / Σ Wi
```

p.53, iteration: "Actually Â, β̂ must be determined by guessing at A, and then computing (5.3), (5.2), and (5.4) to improve the guess. These steps may be iterated until Â converges, usually taking about four to eight cycles."

**Observations to dominate the prior.** No count stated. Derived (not quoted): Bernoulli with n looks, Vi = p(1−p)/n; a prior "worth n0 looks" means A = p(1−p)/n0, so B = n0/(n+n0). "30 effective looks" asserts Â = p(1−p)/30; Morris's point is to ESTIMATE Â from S across the cells. With k = 12, r = 1: (k − r − 2)/(k − r) = 9/11 = 0.818 — the prior's weight is capped at 81.8% no matter how alike the cells look.

**Two-way question.** Confirmed, and the brief's formula is the complement of Morris's: B̂ = (k − r − 2)V/S is the weight ON the prior/group (r = 1, k = 12: B̂ = 9V/S); S falls → B̂ rises. The brief's "1 − (k−3)σ²/S" is Morris's 1 − B̂, the weight on the cell's OWN data, which falls when S falls — the mechanism is right, the symbol is wrong; fix before coding. p.48: "Stein showed that B is further improved if B̂ ≤ 1 is forced whenever S is too small." p.52: "The only flaw with (4.3) is that these confidence intervals are too wide, not too narrow, when S (1.13) is small" — conservative in the regime where the ratchet raises the prior's weight. **Hysteresis or step rule: NONE.** Only the one-sided kink Â⁺ = max(0, Â). A stepped ratchet is a decision rule; p.54: "Most statisticians are more comfortable specifying probabilistic models for θ … than they are choosing among loss functions … choosing loss functions is pure guesswork." Sequential re-estimation: not addressed. p.54 warning: "if one includes with the 18 baseball players of Section 4 a 19th estimate of the success rate of a new product, or even the batting average of a pitcher, one probably will harm estimation of both groups" — crypto-momentum and equity-reversion pooled into one Â is the 19th-item error.

**Limitations.** Vi known (p.47); 0 < r ≤ k − 3; normality, independence, exchangeability relaxable "provided k is large enough" (p.51); EB interval coverage unproven ("No formal proof has yet been given", p.52; "Evidence for this claim is incomplete", p.53); intervals correlated across cells (p.52); "Should statisticians use PEB everywhere? Probably not, for there is a limiting factor." (p.54). Data: 18 batters; Ty Cobb k = 24 seasons, r = 3 quadratic, .56 ≤ B̂i ≤ .79.

**Breaks for AMOS.** Bernoulli at n ≈ 20: Vi is estimated from the same counts as Yi (known-Vi violated; use arcsine/logit before (5.4)); Theorem 1 covers binomial/beta but as a minimaxity result, not a shrinkage formula. Unequal looks ⇒ (5.4)/(5.5). k = 12, r = 1 ⇒ Â = S/11 − V, an 11-d.f. estimate that will often hit Â⁺ = 0 and pin B̂ at 9/11. Decay: Morris puts drift in the prior MEAN (Ty Cobb: zi'β = β0 + β1 t + β2 t², r = 3), not in a count discount. Clustering: Kish-effective Vi slots in legitimately, but inflating Vi mechanically RAISES the prior's weight — a one-way push to audit.

**Should use.** Estimate the prior's weight from the 12-cell dispersion with (1.19)/(1.20) in the unequal-variance form (5.4)/(5.5), iterated — two-way by construction with the 9/11 ceiling; model decay as a trend in the prior mean.

## 3. Jones & Shanken 2005

**Citation.** "Mutual fund performance with learning across funds. Christopher S. Jones, Jay Shanken", Journal of Financial Economics 78 (2005) 507–552, doi:10.1016/j.jfineco.2004.08.009; received 17 January 2003, accepted 30 August 2004.

**Attribution "learn the prior across cells" → ACCURATE in substance, cited against itself on method.** p.508: "aggregating data on Windsor and all other funds yields important information about the abilities of fund managers as a group. Since Fidelity is a member of this group, this general knowledge should have some bearing on our beliefs about Fidelity." p.544: "learning gives rise to a data-based shrinkage factor, with each fund's estimate tilted toward the pooled estimate of μα, to a degree also determined by the data." **The correction** — footnote 3, p.509: "Empirical Bayes methods, while they could be applied to the other regression parameters of our model, are not appropriate in the context of our goal of estimating the cross-sectional distribution of (true) alphas, particularly given the relatively low precision with which individual alphas are generally estimated." Their remedy is full Bayes with hyperparameter uncertainty carried through Gibbs sampling. **The pseudo-count is here**, Appendix A p.546: "The parameterization we use is easily interpreted as the posterior distribution that would result (under the 'diffuse' prior p(σα) ∝ 1/σα) following the observation of the alphas of Nα funds, given a known value of μα." Nα = 100 (high skepticism), 10 (some).

**Transcribed formulas (pp. 546–548, 520).**

```
(A.2) μα ~ N(m_α, V_α);  (A.3) σα ~ IG(s̄_α, N_α);  (A.4) αj ~ N(μα, σα²);  (A.5) p(βj, σj) ∝ 1/σj
(A.6) p(σα | s̄α, Nα) ∝ σα^(−Nα) · exp(−Nα s̄α² / (2σα²))
(A.9) σα | · ~ IG( sqrt[(M ŝα² + Nα s̄α²)/(M + Nα)], M + Nα ),  ŝα² = (1/M)(α − μα i)'(α − μα i)
(A.13) μ̄α = (μ̂α M/σα² + m_α/V_α)(M/σα² + 1/V_α)⁻¹
(A.20) α̃j = (α̂j Tj/σj² + μα/σα²)(Tj/σj² + 1/σα²)⁻¹;  (A.21) αj | · ~ N(α̃j, (Tj/σj² + 1/σα²)⁻¹)
       own-data weight = (Tj/σj²)/(Tj/σj² + 1/σα²)
(3)   p(αM | F, r) ∝ p(rM | F, αM) · p(αM | F, r1 … r_{M−1}); effective-prior mean = posterior mean of μα,
      variance = posterior variance of μα + posterior mean of σα² (p.520)
```

Worked arithmetic pp. 533–534: prior precision 16,000 vs OLS precision 2,770 → weight 0.15 on the estimate; under learning (μα 1.48%, σα 1.5%) weight 0.38. p.512: "with enough funds the data will eventually dominate"; p.517: "For large M, the influence of the prior becomes negligible as well."

**Two-way question — the strongest evidence, continuous.** Thin/noisy data → prior weight up, p.509: "For funds with shorter return histories or high residual variance, the weight placed on the aggregate estimate can be even greater, and alphas can increase as well as decrease." Cells alike → prior weight up, p.523: "Simultaneously, shrinkage increases with M as σα, and hence the variance of the effective prior in Eq. (3), approaches zero." Evidence disagrees → weight down. Dogmatic prior, p.511: "prior independence amounts to a 'dogmatic' belief about the cross-sectional distribution of fund skill, i.e. a belief in which there is no perceived uncertainty about the values of μα and σα … the returns on other funds will have no impact on the estimation of a given fund's alpha." **A gate that blocks pooling until a chi-square rejects is a dogmatic prior while shut, and when the cells ARE homogeneous (σα ≈ 0) the test fails to reject, the gate stays shut, and pooling is withheld where it is most valuable — the gate has the sign backwards.** Hysteresis: NONE. Pre-commitment, p.515: "Of course, all of this exploration and refining of priors should occur, in principle, before making any inference or decision with the actual data."

**Limitations.** Residual independence across funds (relaxed §6.1: richer covariance → less shrinkage, p.538); normal alphas; diffuse priors on betas and residual variances; CRSP 1961–2001, 5,136 funds, avg 77.3 months; survivorship raises μα by 40–60 bps/yr (p.527); industry-factor puzzle (p.527); Gibbs 11,000 cycles.

**Breaks for AMOS.** M = 12 vs 5,136: p.517, "When M = 10, the locations of the first two distributions largely reflect the assumptions about σα in the informative priors"; posterior σα ≈ 6% when truth 0 at M = 10. Bernoulli, not normal-normal. Clustered looks violate residual independence; their fix REDUCES shrinkage (raises σα) — opposite to Kish inflation of Vi in Morris; the two mechanisms fight. No time dimension. No pretest anywhere.

**Should use.** (A.3)/(A.6) as the honest home of "30 effective looks" — a pseudo-count of CELLS with an inverse-gamma prior on σα; carry hyperparameter uncertainty (effective prior (3)).

## 4. Harvey & Liu 2018 (OP-REVF180014)

**Citation.** "Detecting Repeatable Performance. Campbell R. Harvey, Duke University. Yan Liu, Texas A&M University … doi:10.1093/rfs/hhy014 … The Review of Financial Studies v 31 n 7 2018", pp. 2499–2552. Abstract: "Past fund performance does a poor job of predicting future outcomes. The reason is noise. Using a random effects framework, we reduce the noise by pooling information from the cross-sectional alpha distribution to make density forecasts for each individual fund's alpha."

**(a) The two-way weight is their (D.3)**, Appendix D p.2542:

```
(D.1) μ̃_{i,l} = [σ̂_l²/(σ̂_l² + σ̂_i²/T)] ᾱ_i + [(σ̂_i²/T)/(σ̂_l² + σ̂_i²/T)] μ̂_l
(D.2) σ̃²_{i,l} = [1/σ̂_l² + 1/(σ̂_i²/T)]⁻¹
(D.3) ω̃_{i,l} = π̂_l φ(ᾱ_i − μ̂_l, σ̂_l² + σ̂_i²/T) / Σ_l π̂_l φ(ᾱ_i − μ̂_l, σ̂_l² + σ̂_i²/T)
      w^c_{l,i} = σ_l²/(σ_l² + σ_i²/T) [own estimate];  w^t = 1 − w^c (Appendix A, p.2538)
```

p.2542: "the drawing probability (i.e., ω̃_{i,l}) weights the original probability by φ(ᾱ_i − μ̂_l, σ̂_l² + σ̂_i²/T), which depends on the distance between ᾱ_i and μ̂_l … and the average of the variances"; "a smaller distance between ᾱ_i and μ̂_l implies a higher drawing probability". A per-cell mixture weight that falls as the cell's evidence moves away from a component and rises as it moves back — the same algebra as the Schmidli robust mixture weight; the chi-square gate in front of it is redundant at best, sign-wrong at worst.

**(b) Data dominance as a limit**, pp.2543–2544: "When T goes to infinity and based on Equations (D.1)-(D.3), the alpha distribution collapses to the point mass at ᾱ_i". t-haircut (D.4): μ̃_i/σ̃_i = (ᾱ_i/sqrt(σ̂_i²/T)) · [σ̂_1²/(σ̂_1² + σ̂_i²/T)]; "More time-series uncertainty results in a harsher discount."

**(c) The chi-square homogeneity test is the wrong instrument**, p.2522: "Standard model selection criteria … may not work well in our context … since the number of parameters grows with the number of funds in the cross-section, it is unclear what size of the cross-section would be regarded as large enough to warrant asymptotic approximations." Replacement: LR = −2(log L0 − log L1) with the null SIMULATED: one vs two components realised 45.60 vs simulated 95th percentile 3.64; under their correlation model the cutoffs become 12.08 and 21.72 (fn 37, p.2523) — **clustering roughly triples the critical value.**

**Two-way question.** Rises when thin (D.1); rises when cells alike (σ̂_l² ↓); falls when evidence disagrees, within a component via (D.1) and across via (D.3). Hysteresis: NONE; L fixed once by simulated LR; ordering constraint μ1 < … < μL. **Non-stationarity**, p.2532: "a relatively long holdout sample … may lead to alpha instability or performance reversion, especially for funds with extreme in-sample performance. As a result, it favors methods that imply a larger amount of shrinkage (such as JS) than what is optimal under the assumption of alpha persistence." Decaying edges argue for MORE shrinkage toward the pooled target — but toward the DATA-estimated population, not the published prior. **Asymmetric shrinkage**, p.2526: "the shrinkage effect seems to be stronger for large positive alphas than for large negative alphas … in a competitive market, it is more difficult to generate a positive alpha than a negative alpha of the same magnitude. As a result, our method downweights the time-series information of funds with positive alphas more aggressively." Table 6: OLS t > 2 moved toward zero by 5.7% p.a., t < −2 by 3.4%.

**Limitations.** Residual independence (quasi-likelihood under dependence; RMSE for σ1 rises 0.08% → 0.22% at ρ = 0.2, Table 2); Gaussian mixture alphas; **constant alpha required** (p.2533); benchmark-model risk (p.2546–2547); OOS "for illustration only" (p.2530); CRSP 1984–2011, 3,619 funds; two-component GMD μ1 = −2.277%, σ1 = 1.513%, π1 = 0.283; μ2 = −0.685%, σ2 = 0.586%.

**Breaks for AMOS — scope exclusion by name**, §F.3 pp.2547–2548: "it does not make sense to use the model in our paper since there are a limited number of gender types in the population (i.e., we do not have hundreds of gender types). It is not appropriate to view the means of the two groups -- male and female -- as coming from an underlying distribution"; "The NRA model applies when it is plausible to view the objects in the cross-section as coming from a certain underlying population." Twelve designed cells are nearer two gender types than 3,619 funds — the exchangeability of the 12 cells is an unexamined load-bearing premise of 486. Also: Bernoulli vs normal sufficient statistics; ≥ 8 months per fund minimum; σ̂_l² degrades fastest under residual correlation; fifth-moment identification from 12 cells is not a thing.

**Should use.** (D.3) as the two-way weight, no gate; a SIMULATED null for any homogeneity test under the actual cluster structure; asymmetric shrinkage.

## Summary table

| Paper | Attribution in 486 | Verdict | Load-bearing correction |
|---|---|---|---|
| Efron & Morris 1977 (unreadable scan) | "James-Stein, pool toward the group in proportion to each cell's sample size" | WRONG [indirect] | Equal-variance case, one common B; per-cell sample-size shrinkage is where Morris says Stein's estimator "should not be used"; use Morris (5.4)/(5.5) iterated |
| Morris 1983 | "PEB, prior's strength as a pseudo-count" | PARTLY | Strength is a variance A estimated from S; "1 − (k−3)σ²/S" is the own-data weight (symbol flipped); prior weight capped at 9/11 for k 12; 19th-item warning; decay in the prior mean |
| Jones & Shanken 2005 | "learn the prior across cells" | ACCURATE, cited against itself | EB plug-in "not appropriate" (fn 3); the pseudo-count is theirs ((A.3)/(A.6)); learning unconditional, no pretest; the gate is a dogmatic prior, sign-wrong when cells agree; p.515 pre-commit the rule |
| Harvey & Liu 2018 RFS (not Review of Finance) | none made | Decisive, unused | (D.3) IS the two-way weight; simulated null (clustered cutoffs 2–3×); asymmetric shrinkage; non-stationarity → more shrinkage toward the data population; §F.3 may exclude a 12-cell designed taxonomy |

Across all four: no hysteresis, no dead band, no step rule. The only discrete features are Morris's Â⁺ = max(0, Â) and Harvey-Liu's integer component count L. A stepped ratchet is a loss-function choice, pre-committed per Jones-Shanken p.515, unsupported by any of these papers.
