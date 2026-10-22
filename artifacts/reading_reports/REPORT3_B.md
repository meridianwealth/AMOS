# Reading report 3-B — Hobbs-Sargent-Carlin 2012, Schmidli 2015 slides, PracTools design-effect vignette, Garivier-Moulines 2008 (read against addendum 486 and the two-way-ratchet request)

Reader: Fable 5.1 subagent, 2026-10-02, read-only. Returned as a message; saved verbatim in substance by the session. All four read in full (36 + 18 + 10 + 24 pages) via pdftotext with key pages re-extracted by pypdf for Greek symbols.

## 1. 12-BA722.pdf — Hobbs, Sargent & Carlin 2012

**Citation.** "Commensurate Priors for Incorporating Historical Information in Clinical Trials Using General and Generalized Linear Models", Bayesian Analysis 7(3), 639–674, DOI 10.1214/12-BA722. (The original commensurate prior is Hobbs, Carlin, Mandrekar & Sargent 2011, Biometrics 67:1047–1056, which this paper modifies.)

**Attribution "Hobbs et al. 2012 — the commensurate prior": ACCURATE as a name; the mechanism was never carried over.** p.644: "The authors define the location commensurate prior for µ to be the product of the historical likelihood and a normal prior on µ with mean µ0 and precision or 'commensurability parameter' τ."

**Transcribed.** Prior (eq. 1, p.645): q(θ|τ, y, y0) ∝ N(µ | µ0, 1/τ) p(µ0) p(σ, σ0) ∏ N(y0j | µ0, σ0²) ∏ N(yi | µ + λdi, σ²). p.645: "For one historical study a one-to-one relationship exists between τ and the meta-analytic between-study variance, σ_η²: τ = 1/(2σ_η²). Larger values of τ indicate increased commensurability, and induce increased borrowing of strength from the historical data." Marginal (eq. 4, p.647): m(y, y0|τ) ∝ N{µ̂ − µ̂0 | 0, σ²/(n − n_d) + v0 + 1/τ}. **Empirical-Bayes estimate, eq. (5), p.647:**

```
ν̂ = arg max_{ν∈[lν,uν]} m(y, y0 | 1/ν) = max[ min{ ∆̂² − σ²/(n − n_d) − v0 , u_ν } , l_ν ],  ν = 1/τ, ∆̂ = µ̂ − µ̂0
```

"Restricting ν ∈ [2(0.05²), 2(10²)] … usually captures the effective range of borrowing of strength" → [l_ν, u_ν] = [0.005, 200]. Gamma prior full conditional (eq. 7, p.649): q(τ | ∆, y, y0) ~ Γ(c τ̃ + 1/2, ∆²/2 + c). **Spike-and-slab on τ (eq. 8, p.649) — the only discrete-step construction in the four papers:**

```
Pr(τ < S_l) = 0;  Pr(τ < u) = p0 {(u − S_l)/(S_u − S_l)}, S_l ≤ u ≤ S_u;  Pr(τ > S_u) = Pr(τ = K) = 1 − p0
```

(S_l 0.005, S_u 2, K 200, p0 0.99 / 0.7). p.649: "given little evidence for heterogeneity, the marginalized likelihood prefers a large value for τ, but is virtually flat over a vast portion of the parameter space... choose one carefully selected large value of τ (a 'spike'), that characterizes commensurability." Multiple historical studies (p.646): assumes homogeneity among them; "If the historical studies are markedly heterogenous, one may need to consider whether the historical data satisfies Pocock's 'acceptability' conditions". p.655: "the τ_gs are assumed a priori independent" — no pooling across parameters.

Robust mixture weight update, prior ESS, Kish, discounting: NOT ADDRESSED. Chi-square homogeneity gate: NOT ADDRESSED, and the paper argues the opposite — continuous data-estimated commensurability, with Table 2 showing homogeneity-vs-no-borrowing as the two bad corners.

**Two-way: yes, by a clamp, not a ratchet.** p.647: "For sufficiently small |∆̂|, m(y, y0|τ) is monotonically increasing as a function of τ... It follows that arg max_{τ>0} m(y, y0|τ) = ∞, if ∆̂² < σ²/(n − n_d) + v0." Conflict pulls it back ("larger values of |∆̂|, yield more peaked, unimodal functions"). Thresholds: the clamp ("Bounding the MMLE precludes full homogeneity when evidence for heterogeneity is not strong", p.647) and the spike. **No hysteresis.** Warnings: p.648 "EB inference typically 'underestimates' variability in θ"; p.666 "coverage probabilities of EB intervals are sometimes too small"; p.649 "poor results if the model is incorrectly specified."

**Limitations.** One or few historical studies; Gaussian/GLM, Bernoulli via a Bayesian-CLT normal approximation on the logit scale (p.658–659); l_ν, u_ν "should be selected via formal evaluation of the induced frequentist operating characteristics" (p.647). Data: two colorectal-cancer trials (n0 224, n 362).

**Breaks for AMOS.** At n ≈ 20, p ≈ 0.5: σ²/n ≈ 0.0125, v0 ≈ 0.0083, so eq. (5) moves off l_ν only when |∆̂| > 0.144 — blind to 10-point gaps and triggered by noise ~1 phase in 5. 12 independent τ_g re-run every phase with no multiplicity control. No time index; nothing authorises a 0.9 discount. Under a coin, ∆̂ ≈ 0 everywhere ⇒ full borrowing forever (maximal credulity).

**Should use.** Eq. (5) as written — a clamped discrepancy net of the noise floor, recomputed each phase — and the spike-and-slab (eq. 8) as the discrete-step device, with 1 − p0 the standing probability of "borrow fully".

## 2. Schmidli 2015 BayesPharma slides

**Citation.** Heinz Schmidli, "Robust meta-analytic-predictive priors in clinical trials with historical control information", Novartis, BAYES2015, 20 May 2015, Basel, 18 slides. The journal paper (Schmidli, Gsteiger, Roychoudhury, O'Hagan, Spiegelhalter, Neuenschwander 2014, Biometrics 70(4):1023–1032) is cited on slide 17 and is NOT in the PDF.

**"the robust mixture prior": ACCURATE in substance, WRONG in the weight.** Slide 12: "Further robustness and more rapid adaptation to prior-data conflicts by adding extra weakly-informative mixture component. e.g. pHR(θ*) = 0.9 pH(θ*) + 0.1 Beta(1,1)". The recommended vague weight is 0.1, not 0.2; the vague component is Beta(1,1) (ESS 2). How it is chosen: NOT ADDRESSED ("e.g."; "De Groot always carried an ε of probability for surprises in his pocket!").

**"posterior weight moves to a vague component when new data conflict": PARTLY — asserted and drawn (slide 14), no formula on any slide.** Slide 12: "Priors with heavy tails: prior information discarded with increasing conflict => appropriate in clinical trial setting". The conjugate result (supplied by the reader from the 2014 paper, NOT quoted from the slides): for prior Σ_k w_k Beta(a_k, b_k) and r passes of n looks, posterior Σ_k w̃_k Beta(a_k + r, b_k + n − r) with

```
w̃_k = w_k · m_k(r,n) / Σ_j w_j · m_j(r,n),   m_k(r,n) = C(n,r) · B(a_k + r, b_k + n − r) / B(a_k, b_k)
```

— must be verified against the 2014 Biometrics paper, which the estate does not hold.

**"prior ESS is the unit": ACCURATE.** Slide 11: "Conjugate prior: Beta(a,b) => ESS = a+b"; "Mixture of conjugate priors: ESS is sample size such that expected information of posterior under non-informative prior is same as information of informative prior — Morita, Thall and Müller (2008, 2012)". Slide 4: "Beta(11,32) worth 43=11+32 patients". Variance-matching and ELIR: NOT ADDRESSED. **The warning:** slide 11, the same MAP prior is ESS 81 as a 3-component mixture and ESS 18 as a single Beta(2.3,16); the weighted average of components' a+b is 62.9 — a mixture's ESS is neither the sum nor the weighted average and can exceed both.

Commensurate prior: competitor only (slide 5). Kish, discounting, chi-square gate, 0.9/phase: NOT ADDRESSED.

**Two-way.** Reversible by construction (from w̃_k ∝ w_k m_k): own data consistent with the informative component → w̃ moves toward it; small n → all m_k converge → w̃ → w, thin evidence leaves the weight untouched. Hysteresis/step/threshold: NONE. No conflict-detection threshold; no sequential guidance; slide 16: "In rare case of prior-data conflict: Inference with robust prior still valid; May lead to inconclusive trial results → adaptive design." Slide 13 (Senn): "Bayesian - One who, vaguely expecting a horse and catching a glimpse of a donkey, strongly concludes he has seen a mule" — Beta(2.3,16) + 15/20 ⇒ Beta(17.3,21).

**Limitations.** Exchangeability on the logit scale (slide 6); MAP prior by MCMC, approximated by a conjugate mixture fitted by KL (slide 8); data: 8 placebo-controlled trials N = 533 → Beta(11,32); Secukinumab 14/24 vs placebo 1/6 (Baeten et al. 2013 Lancet).

**Breaks for AMOS.** 0.2 unsourced. "Worth 30 effective looks" is not the mixture's ESS. One published prior per cell vs H ≥ 2 exchangeable studies (H = 1 pathology, Hobbs p.640). 12 cells × repeated phases: no memory, will chatter. p = 0.5 everywhere: Beta(1,1) and a published Beta centred near 0.5 have similar marginals — the mixture never moves. No time dimension.

**Should use.** The posterior weight formula from the 2014 paper; compute Morita ESS rather than asserting 30; guard the degenerate cases (thin data and p ≈ 0.5 leave w unmoved).

## 3. Design Effects and Effective Sample Size.pdf

**Citation.** Zipf, George, and Richard Valliant (2026), "Design Effects and Effective Sample Size", dated 2026-09-16 — the PracTools R-package CRAN vignette (Valliant, Dever & Kreuter 2023, PracTools v1.4), 10 pages. **Not Kish 1965**; it cites Kish 1965 among nine references.

**"Kish 1965 — ESS n/(1+(m−1)ρ)": PARTLY WRONG — the document attaches Kish's name to a different formula.** p.2: "The most common formula for the weighting component of the design effect is the one proposed by Kish (1965), where: deff_K = 1 + relvar(w) = 1 + CV²(w)" — the UNEQUAL-WEIGHTING design effect. The clustering form: "deff_clus,h = 1 + ρ_h(n̄_h − 1)", credited to Chen & Rust (2017) JSSAM 5(2):111–30, extending Gabler, Haeder & Lahiri (1999) Survey Methodology 25(1):105–6. Kish's name is attached to 1 + relvar(w), a stratification quote (p.76), and the "roh" mnemonic (p.9).

**Transcribed (p.1, p.3).** deff(θ̂) = V_complex(θ̂)/V_SRS(θ̂); n_eff = n/deff(θ̂) — "the size of an SRS that would yield the same variance". Combined (Chen-Rust): deff = Σ_h W_h² (n/n_h)(σ_h²/σ²)[1 + relvar_h(w)][1 + ρ_h(n̄_h − 1)]. **ρ is ρ_y** — p.9: "(Note that since an estimator is also based on a specific y, we could subscript ρ with a y to emphasize that dependence.)" The same NHANES PSUs give ρ_h ≈ −0.010 for height and +0.105 for BMI in the same stratum (deff 0.726 vs 6.822). Back-out (eq. 2, p.9): ρ = (deff_clus(θ̂) − 1)/(n̄ − 1).

Bayesian content: none.

**Two-way.** Not a weighting mechanism, but two warnings: ESS can EXCEED n (deffS 0.713, deffH 0.655, deffCR 0.726; p.5 "the effective sample size increases"); ρ can be NEGATIVE (p.9; 13 of 15 NHANES strata negative for height). p.9: "even a small positive roh can have a big impact on the design effect if n̄ is large." No step/hysteresis.

**Limitations.** Kish's deff "derived under some extremely restrictive assumptions … applies to a stratified, simple random sample" (p.2) and is "completely misleading" on real data (p.5). Deff is estimator- and variable-specific (p.1; mean 2.04 vs total 20.7, p.8). Chen-Rust assumes model (1); reuse across surveys has "serious limitations" (p.9).

**Breaks for AMOS.** A fixed m = 6 and fixed ρ is not defensible — ρ must be estimated per cell from the ledger's own look outcomes; binary y ties σ² to the mean; the weighting and stratification factors are dropped; n_eff deflates a VARIANCE, plugging it into a Beta-Binomial as a COUNT is a second approximation; ρ < 0 ⇒ ESS > n with no branch in 486; ~3 clusters per cell per phase makes ρ̂ noise.

**Should use.** deff_clus with ρ estimated per cell as a bounded range, an explicit ρ̂ < 0 branch; cite Chen & Rust 2017 / Gabler et al. 1999, Kish 1965 only for 1 + CV²(w).

## 4. 0805.3415.pdf — Garivier & Moulines 2008

**Citation.** "On Upper-Confidence Bound Policies for Non-Stationary Bandit Problems", arXiv:0805.3415v1 [math.ST], 22 May 2008 (the 2008 preprint, not the 2011 ALT version cited in 486).

**"discounted and sliding-window estimators": ACCURATE**, with the attribution of D-UCB more careful in the paper: p.4 "Kocsis and Szepesvári (2006) have proposed an adaptation of the UCB policies that relies on a discount factor γ ∈ (0,1)"; SW-UCB is theirs.

**Transcribed.** D-UCB (p.4): X̄_t(γ, i) = (1/N_t(γ, i)) Σ_{s≤t} γ^{t−s} X_s(i) 1{I_s = i}, N_t(γ, i) = Σ γ^{t−s} 1{I_s = i}, c_t(γ, i) = 2B√(ξ log n_t(γ)/N_t(γ, i)); γ = 1 ⇒ UCB-1. SW-UCB (p.5): X̄_t(τ, i) over the last τ rounds, c_t(τ, i) = B√(ξ log(t ∧ τ)/N_t(τ, i)). Theorem 1 (p.6): E[Ñ_T(i)] ≤ B(γ) T(1−γ) log(1/(1−γ)) + C(γ)√(T log(1/(1−γ))/(1−γ)). Theorem 7 (p.10): E[Ñ_T(i)] ≤ C(τ) T√(log τ/τ) + Υ_T τ + log²(τ). Remark 3 (p.9): γ = 1 − (4B)⁻¹√(Υ_T/T) gives O(√(T Υ_T) log T). Remark 9 (p.11): τ = 2B√(T log(T)/Υ_T) gives O(√(T Υ_T log T)), "slightly better than the D-UCB". Positive breakpoint density: γ = 1 − √r/(4B); τ = 2B√(−log r/r). Lower bound (Thm 13, Cor 14): max{E_P(R_T), E_P̄(R_T)} ≥ C(µ)√T. Doubling trick (Remark 6).

**Two-way: yes — the discount forgets in both directions**, and the padding width c_t grows as N_t shrinks: staleness widens the interval automatically. **The ceiling, p.8:** "As N_{t−D(γ)}(γ, j) ≤ (1 − γ)⁻¹, we get |M_t(γ,j)/N_t(γ,j) − µ_t(j)| ≤ Bγ^{D(γ)}(1−γ)⁻¹" — a geometric discounted count saturates at 1/(1−γ) (10 at γ 0.9). Lag D(γ) = log((1−γ) ξ log n_K(γ))/log γ; SW-UCB: "for t ∈ T(τ) … the bias exactly vanishes". No step/threshold/hysteresis. p.16: "the performance of the proposed policy depends on tuning parameters, the discount factor for D-UCB and the window size for SW-UCB. These tuning parameters may be adaptively set … This is the subject of on-going research." Remark 11: no breakpoints ⇒ τ = T ⇒ standard UCB.

**Limitations.** Bounded independent rewards, piecewise constant with abrupt breakpoints; drift deferred; Υ_T and T known for tuning; restless convention; simulations K = 3, T = 10⁴.

**Breaks for AMOS.** γ = 0.9 is not derivable and its clock is undefined: 1 − γ = 0.1 ⇒ T/Υ_T = 6.25, a regime change every 6 units; for T = 200 looks, Υ = 1 the paper gives γ = 0.982 per look or τ ≈ 65 looks. **Saturation caps the ratchet:** per-phase 0.9 on 20-look blocks saturates at 200 raw / ~100 Kish-effective looks, so against a 30-look prior the prior's share floors at 30/230 ≈ 13% (or 23%) and never reaches zero — a consequence of γ, invisible in the rule. Δ_T(i) → 0 under a coin makes every bound vacuous; √T is the floor under non-stationarity; 12 arms with Υ_T unknown; clustered looks break the independence the theorems need; discounting COUNTS fed to a Beta posterior is a stronger effect than widening an interval.

**Should use.** SW-UCB's structure (tighter, bias-free) and its padding function as the back-up mechanism — staleness widens the interval around the published prior rather than re-weighting it.

## Summary table

| Paper | Attribution | Verdict | Load-bearing correction |
|---|---|---|---|
| Hobbs, Sargent & Carlin 2012 | "the commensurate prior" | PARTLY | Name right, mechanism absent: clamped MMLE eq. (5) and spike-and-slab eq. (8), the only discrete-step rule in the list; at n ≈ 20 needs |∆̂| > 0.144 |
| Schmidli 2015 slides | "robust mixture, weight moves to vague under conflict" | PARTLY | No formula in the deck; must be sourced from Schmidli et al. 2014 Biometrics, not held |
| same | "vague weight 0.2" | WRONG | Slide 12: 0.1 Beta(1,1), "e.g.", no derivation |
| same | "prior ESS is the unit" | ACCURATE | Only Morita for mixtures; ESS 18 vs 81 for the same prior; "worth 30 looks" is not the mixture's ESS |
| Zipf & Valliant 2026 (PracTools vignette) | "Kish 1965 — n/(1+(m−1)ρ)" | PARTLY WRONG | Not Kish 1965; clustering form is Chen & Rust 2017 / Gabler et al. 1999; ρ is ρ_y per variable; ρ < 0 and ESS > n occur |
| Garivier & Moulines 2008 | "2011 — discounted and sliding-window" | PARTLY | Year wrong; D-UCB is Kocsis & Szepesvári 2006 |
| same | "γ = 0.9 per phase" | WRONG / unsourced | γ = 1 − (4B)⁻¹√(Υ_T/T); 0.9 ⇒ T/Υ_T = 6.25, unit never stated |
| same | (not noticed) | CRITICAL OMISSION | N_t(γ,·) ≤ (1−γ)⁻¹: the prior's share floors at ~13–23% |
| same | (not noticed) | CRITICAL OMISSION | Δ_T(i)⁻² in every bound; Corollary 14's √T floor under non-stationarity |
| all four | chi-square gate before borrowing | NOT ADDRESSED | No paper gates on a test; Hobbs's τ exists to avoid the dichotomy; the gate is an invention |
| all four | a stepped, hysteretic ratchet | NOT ADDRESSED | Every mechanism is smooth and memoryless; build from Hobbs eq. (8) + G-M padding, justify the band by simulation |
