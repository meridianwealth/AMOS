# Reader B — transcribed formulas and attribution verdicts (Campbell-Yogo 2006, Amihud-Hurvich 2004, KMS 2015, Kothari-Warner 2007)

Extraction caveat: the KMS text lost every Greek letter; symbols reconstructed from context.

## 1. Campbell & Yogo (2006), JFE 81, 27-60

Verdicts: t over-rejects ACCURATE; "a pretest decides" ACCURATE as sentence, my implemented shape (|delta_hat|>0.5 and rho_hat>0.95) WRONG; "Bonferroni Q is the efficient test" PARTLY (Pitman-more-efficient than Bonferroni t; all feasible tests biased, p.55; invalid for stationary predictors, Phillips 2014).

Model: r_t = a + b x_{t-1} + u_t; x_t = g + rho x_{t-1} + e_t; delta = sigma_ue/(sigma_u sigma_e) < 0; rho = 1 + c/T.
t(b0) = (b_hat - b0)/[sigma_u (sum x_mu^2_{t-1})^(-1/2)]  (eq 4); null limit delta*tau_c/kappa_c + (1-delta^2)^(1/2) Z  (eq 11).

Table 1 (region (c_min, c_max) where nominal 5% one-sided t has size > 7.5%):
delta -1.000: (-83.088, 8.537); -0.975: (-81.259, 8.516); -0.950: (-79.318, 8.326); -0.925: (-76.404, 8.173); -0.900: (-69.788, 7.977); -0.875: (-68.460, 7.930); -0.850: (-63.277, 7.856); -0.825: (-59.563, 7.766); -0.800: (-58.806, 7.683); -0.775: (-57.618, 7.585); -0.750: (-51.399, 7.514); -0.725: (-50.764, 7.406); -0.700: (-42.267, 7.131); -0.675: (-41.515, 6.929); -0.650: (-40.720, 6.820); -0.625: (-36.148, 6.697); -0.600: (-33.899, 6.557); -0.575: (-31.478, 6.419); -0.550: (-28.527, 6.301); -0.525: (-27.255, 6.175); -0.500: (-25.942, 6.028); -0.475: (-23.013, 5.868); -0.450: (-19.515, 5.646); -0.425: (-17.701, 5.435); -0.400: (-14.809, 5.277); -0.375: (-13.436, 5.111); -0.350: (-11.884, 4.898); -0.325: (-10.457, 4.682); -0.300: (-8.630, 4.412); -0.275: (-6.824, 4.184); -0.250: (-5.395, 3.934); -0.225: (-4.431, 3.656); -0.200: (-3.248, 3.306); -0.175: (-1.952, 2.800); -0.150: (-0.614, 2.136); -0.125: none. Size < 7.5% for all c if |delta| <= 0.125.

Pretest (Sec 3.2): 100(1-alpha1)% CI for c from Stock (1991) confidence belts inverting DF-GLS; delta_hat from residuals of (1),(2); the t is accepted as valid if the CI for c lies strictly outside (c_min, c_max) at the nearest tabulated delta. Belt tables are in Campbell & Yogo (2005), not in the paper. Footnote 5: DF-GLS CI "should not be used on variables that would not ordinarily be tested for an autoregressive unit root".
At T = 3300: delta=-0.95 -> c_min=-79.3 -> rho=0.976; delta=-0.5 -> rho in (0.9921, 1.0018). rho_hat=0.95 is c=-165: outside every region (paper passes the t; my rule refuses). delta_hat=-0.45, rho_hat=0.995 (c=-16.5): my rule passes; Table 1 flags.

Q-statistic (eq 9): Q(b0,rho) = sum x_mu_{t-1}[r_t - b0 x_{t-1} - beta_ue (x_t - rho x_{t-1})] / [sigma_u (1-delta^2)^(1/2) (sum x_mu^2)^(1/2)], beta_ue = sigma_ue/sigma_e^2.  (eq 10): [(b_hat - b0) - beta_ue(rho_hat - rho)] / [sigma_u (1-delta^2)^(1/2) (sum x_mu^2)^(-1/2)]. N(0,1) given rho.
Bonferroni CI (eqs 14-17): beta_bar(rho) = sum x_mu[r_t - beta_ue(x_t - rho x_{t-1})] / sum x_mu^2; lower(rho,a2) = beta_bar(rho) - z_{a2/2} sigma_u [(1-delta^2)/sum x_mu^2]^(1/2); upper = beta_bar(rho) + same; C_beta = [lower(rho_upper(a1_bar), a2), upper(rho_lower(a1_under), a2)].
Refinement Table 2 (a2 = 0.10; (a1_under, a1_bar)): -0.999: (0.050, 0.055); -0.975: (0.055, 0.080); -0.950: (0.055, 0.100); -0.925: (0.055, 0.115); -0.900: (0.060, 0.130); -0.850: (0.060, 0.150); -0.800: (0.065, 0.170); -0.750: (0.065, 0.190); -0.700: (0.070, 0.205); -0.650: (0.070, 0.225); -0.600: (0.075, 0.240); -0.550: (0.080, 0.260); -0.500: (0.080, 0.280); -0.450: (0.085, 0.295); -0.400: (0.090, 0.320); -0.350: (0.100, 0.345); -0.300: (0.105, 0.360); -0.250: (0.115, 0.375); -0.200: (0.130, 0.390); -0.150: (0.150, 0.400); -0.100: (0.175, 0.415); -0.050: (0.215, 0.425); -0.025: (0.250, 0.435). Gives a 5% one-sided Q-test (90% CI). Grid c in [-50, 5].
Table 3 finite-sample size: conventional t 0.27-0.42 (delta=-0.95, c in {0,-2}); Bonf Q <= 6.4% for n >= 100, up to 11.7% at n=50, c=-20. Pitman: infeasible t/Q = 4.8/1.8 = 2.7 at c=-2, delta=-0.95; Bonf t/Bonf Q = 1.24.
Appendix A, AR(p): Q numerator adds (T/2)(sigma_ue/(sigma_e omega))(omega^2 - sigma_v^2), with sigma_ue/(sigma_e omega) in place of beta_ue, omega = sigma_e/b(1)  (eq 24).

## 2. Amihud & Hurvich (2004), JFQA 39(4), 813-841 (file = May 2004 WP)

Verdicts: rho_c formula ACCURATE (also subtract theta_c); heuristic SE ACCURATE and it is what I omitted; the OLS SE is "downward-biased ... fails to take into account the additional variability due to the estimation of rho" (Sec III.A).

Model: y_t = a + b x_{t-1} + u_t; x_t = theta + rho x_{t-1} + v_t; iid bivariate normal; |rho| < 1; phi = sigma_uv/sigma_v^2.
(I) rho_hat, SE(rho_hat) from OLS of x_t on x_{t-1} with intercept. rho_c = rho_hat + (1+3 rho_hat)/n + 3(1+3 rho_hat)/n^2  (eq 7). theta_c = (1 - rho_c) sum_{t=1}^n x_t / n  (E3.2). v_c_t = x_t - theta_c - rho_c x_{t-1}.
(II) OLS y_t on x_{t-1}, v_c_t with intercept -> beta_c, phi_c, SE(beta_c).
Thm 2: E[beta_c - b] = phi E[rho_c - rho]. Thm 3: rho_c = rho_hat + w => beta_c = b_hat + phi_s w. Lemma 1: E[phi_c] = phi.
Lemma 2 (eq 8): E[beta_c - b]^2 = phi^2 E[rho_c - rho]^2 + E[SE(beta_c)]^2.
Var_hat(rho_c) = (1 + 3/n + 9/n^2)^2 Var_hat(rho_hat), Var_hat(rho_hat) = SE(rho_hat)^2 from the AR(1) OLS.
SE_c(beta_c) = sqrt{ phi_c^2 (1 + 3/n + 9/n^2)^2 SE(rho_hat)^2 + SE(beta_c)^2 }  (eq 10 / E5); t = beta_c / SE_c, two-tail.
Table 1: Case 1 (n=45, rho=.906, phi=-95.2): mean SE(beta_c)=5.505 vs SD(beta_c)=12.123; SE_c mean 10.316. Case 2 (n=379, rho=.990, phi=-92.2, implied delta~-0.90): SE(beta_c)=0.453 vs SD 1.288; SE_c 1.055.
Asymptotic ratio: phi^2 Var(rho_c)/SE(beta_c)^2 -> delta^2/(1-delta^2); at delta=-0.9 true SD ~ 2.3x OLS SE at any n -> ~39% two-sided rejection at |t|>1.96. My measured 16-18% is below this; check the planted delta (innovation correlation, not r-x correlation).
File inconsistency: line 788 prints the multi-predictor factor unsquared; eq 10 and E5 square it; squared is correct.

## 3. Kostakis, Magdalinos & Stamatogiannis (2015), RFS 28(5), 1506-1553 (file = SSRN 2517662 + Online Appendix)

Verdicts: instrument ACCURATE (C_z = -I, beta = 0.95; advise against beta < 0.9); Wald valid across persistence ACCURATE except P(iv) + conditional heteroskedasticity (needs M_tilde); 3.84 ACCURATE (two-sided chi2(1) 5%); size 4-9% PARTLY (univariate ceiling 0.073); power 77% NOT ADDRESSED as scalar.

z_t = R_nz z_{t-1} + dx_t, z_0 = 0, R_nz = I + C_z/n^beta  (eqs 4-5) => z_t = sum_{j<=t} (1 - n^-0.95)^(t-j) dx_j.
Demean Y_t = y_t - ybar_n, X_{t-1} = x_{t-1} - xbar_{n-1}; Z not demeaned.
A_IVX = Y'Z (X'Z)^-1  (eq 17).
Sigma_ee, Sigma_eu, Sigma_uu = n^-1 sum of OLS residual products (eq 13). Newey-West Bartlett, lag M_n = n^(1/3): Lambda_uu = n^-1 sum_{h=1}^{M} (1 - h/(M+1)) sum_{t>h} u_t u'_{t-h}; Omega_uu = Sigma_uu + Lambda_uu + Lambda_uu'; Lambda_ue = n^-1 sum_h (1-h/(M+1)) sum_t u_t e'_{t-h}; Omega_eu = Sigma_eu + Lambda_ue'  (eqs 14-15).
W_IVX = (H vec A - h)' Q_H^-1 (H vec A - h)  (eq 19)
Q_H = H [(Z'X)^-1 kron I_m] M [(X'Z)^-1 kron I_m] H'
M = Z'Z kron Sigma_ee - n zbar_{n-1} zbar'_{n-1} kron Omega_FM  (eq 20)
Omega_FM = Sigma_ee - Omega_eu Omega_uu^-1 Omega_eu'  (eq 21)
Univariate: M = [sum z^2_{t-1} - n zbar^2 (1 - rho_eu_hat^2)] sigma_e^2, rho_eu_hat = Omega_eu / sqrt(sigma_e^2 Omega_uu).
Finite-sample correction = the zbar term: "removes the finite-sample effects of estimating an intercept ... more prominent for highly persistent regressors that are strongly correlated with the predictive model's innovations". Remark A(b): remainder O_p(n^-(1-beta)/2) = n^-0.025 at beta=0.95 -> does not decay; mandatory.
Heteroskedasticity-robust: M_tilde = n Sigma_n - n zbar zbar' kron Omega_FM, Sigma_n = n^-1 sum (z_{t-1} z'_{t-1} kron e_t e'_t).
Theorem 1: W => chi2(q) for P(i)-P(iv) under homoskedastic INNOV(i); P(i)-P(iii) under INNOV(ii).
MC: DGP e_t, eta_t NID(0,1); x_t = (1 + C/n) x_{t-1} + u_t; u_t = Psi u_{t-1} + eta_t; rho in {-.95,-.5,0,.5,.95}; C in {0,-5,-10,-15,-20,-50}; n in {100,250,500,1000}; Psi in {0,.5}; 10,000 reps; two-sided 5%; local alternatives A = (b/n) sqrt(1-rho^2), b in {0,2,...,32,40,60,100}. Table 1 size 0.047-0.072; Table 2 0.047-0.073; W_UR (multivariate) ~0.08. GARCH DGP (OA 2.7): a1=0.13, b1=0.85, no size distortion. beta sweep (OA 2.6): 0.10-0.98, size ~5%, power monotone in beta.

## 4. Kothari & Warner (2007), Handbook of Corporate Finance Vol. 1 Ch. 1, DOI 10.1016/S1873-1503(06)01001-4

Verdicts: classic CAR test ACCURATE (eqs 5-6); event-induced variance ACCURATE; BMP NOT ADDRESSED (never cited); Corrado rank "outlier-robust" PARTLY (fn 6 only, motivated by variance); clustering ACCURATE (eq 10 inflation [1+(N-1)rho]^(1/2)); "<= 40 days" PARTLY (split is 12 months); shifted-calendar bootstrap NOT ADDRESSED (chapter prefers HAC on a calendar-time series; Mitchell-Stafford critique of bootstrap calibration).
AR_t = N^-1 sum e_it (3); CAR = sum AR_t (4); test = CAR / sqrt(L sigma^2(AR_t)) (5-6); sigma_AR = [sigma^2/N + ((N-1)/N) rho sigma^2]^(1/2) (9); ratio [1+(N-1)rho]^(1/2) (10): rho=0.02, N=100 -> 1.73. No rank/BMP formula in the chapter.
Data: CRSP 1990-2002 daily, mean daily SD 0.053 (deciles 0.014-0.118); 10% one-day effect: 6 stocks -> 100%; 6 months: 200 stocks -> 65%.
Sec 4.2.1(iii): events "defined on the basis of unusual prior performance" make "historical estimates ... notoriously biased" - our oscillator-extreme events are this case.
