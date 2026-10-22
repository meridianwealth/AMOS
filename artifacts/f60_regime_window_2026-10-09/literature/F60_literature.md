# F60 — literature leg: estimation window for a causal volatility-quantile threshold under unknown breaks

Compiled 2026-10-09. Scope: the CALM/VOLATILE labeller compares each bar's trailing-20-day annualised realised
vol against the 0.70 quantile of ALL past trailing-vol observations (expanding, min 252). Crypto vol has fallen,
so the realised VOLATILE share drifts to 0.08–0.20 against a declared 0.30.

**How sources were read.** PDFs were downloaded to `scratchpad/lit/pdf*/` and text extracted with pypdf to
`scratchpad/lit/txt/`. Every quote below was read in that extracted text. pypdf dropped some "ff"/"fi" ligatures in
the Pesaran–Timmermann working paper (e.g. it printed "trade-o", "dicult"); those are restored in the quotes and
nothing else is changed. Where only a working-paper version could be read, the version is named; the published
version may differ in wording. Page numbers are given as "PDF p." (page of the file read) and, where visible,
"printed p.".

**Grades.** A = peer-reviewed and replicated (the central result is reproduced in independent work, or is a
theorem under stated assumptions). B = practitioner-measured, self-published by someone selling something.
C = marketing or anecdote. E = worth pre-registering as an experiment (this includes single, unreplicated
peer-reviewed results, which are not A on this scale). Regulatory text is graded A **only as to what the rule
says**; it is a supervisory convention and carries no evidence of optimality.

---

## 1. Summary table

| Grade | Citation | What it says that matters to F60 | Status |
|---|---|---|---|
| A | Pesaran, M.H. & Timmermann, A. (2007), "Selection of estimation window in the presence of breaks", *J. Econometrics* 137:134–161 | Bias–variance trade-off: pre-break data can be optimal if the break is small. Break dates/sizes are poorly estimated, so they propose cross-validation over window start points and pooling across windows. Pooling works best when breaks are small. **When the break is only in the error variance, the expanding window does best.** | QUOTED (working paper, Jan 2006 version, UCSD) |
| A | Pesaran, M.H. & Pick, A. (2011), "Forecast combination across estimation windows", *JBES* 29(2):307–318 | AveW (an equal-weight average over windows from w_min up to the full window) has lower bias, and lower RMSFE for all but the smallest breaks. It is less sensitive to w_min than ExpS is to γ. **When variance FALLS after the break, windows that cover the high-variance past hurt AveW until the break is far enough back.** Empirical setup: a 156-week rolling window, w_min = 0.1, m = 10, ExpS γ ∈ {0.95, 0.99}. Best was AveW *within a rolling window*. | QUOTED (published version) |
| A | Pesaran, M.H., Pick, A. & Pranovich, M. (2013), "Optimal forecasts in the presence of structural breaks", *J. Econometrics* 177(2):134–152 | Optimal weights under continuous breaks recover exponential smoothing. "Robust weights" integrate over unknown break dates and need neither the dates nor a decay parameter. The ExpS γ that best approximates the optimal weights is **0.944–0.994**. Post-break-only forecasts are "highly inefficient" unless the break date is precise. | QUOTED (CWPE 1163 working paper, Oct 2011) |
| A | Clark, T.E. & McCracken, M.W. (2009), "Improving forecast accuracy by combining recursive and rolling forecasts", *IER* 50(2):363–395 | **Theorem: with no break, the recursive (expanding) scheme is always best.** With a break, the optimal strategy is to combine a post-break rolling forecast with the recursive forecast. In practice, impose an arbitrary break date "such as 10 years prior". | QUOTED (St Louis Fed WP 2008-028A) |
| A | Giraitis, L., Kapetanios, G. & Price, S. (2013), "Adaptive forecasting in the presence of recent and ongoing structural change", *J. Econometrics* 177(2):153–170 | Rolling windows, AveW and EWMA are robust to breaks, but an a-priori downweighting rate is "sub-optimal by its nature". They select it by cross-validation on in-sample one-step MSE, which is asymptotically optimal and "continues to be valid if a series is actually stationary". Exponential kernels have theoretical advantages over rolling windows. | QUOTED (City Univ. version, Jan 2013) |
| B | Boudoukh, J., Richardson, M. & Whitelaw, R. (1998), "The best of both worlds", *Risk* 11:64–67 | Age-weighted historical-simulation quantile: weights ∝ λ^age over the last K obs, quantile read from the cumulative weights. Tested with λ = 0.97 and 0.99, K = 250. The evaluation criterion is "unbiasedness", avg[I(t)] = x%, **which is exactly our realised-share-vs-declared-share criterion.** Graded B rather than A: published in a trade magazine, not peer-reviewed. The authors are academics and sell nothing, but the result is contested by Pritsker (A). | QUOTED (authors' manuscript, faculty.runi.ac.il) |
| A | Hull, J. & White, A. (1998), "Incorporating volatility updating into the historical simulation method for VaR", *J. Risk* 1(1) | Rescale historical returns by (current vol / vol then). Pritsker notes it equals FHS at a one-period horizon. | CITED AND NOT QUOTED (PDF not retrievable; content via Pritsker 2001 and search abstracts) |
| A | Pritsker, M. (2006), "The hidden dangers of historical simulation", *J. Banking & Finance* 30(2):561–582 | HS and BRW are **under-responsive** to changes in conditional risk, and respond **asymmetrically**. With 250-day HS the 1% VaR barely moved after the 1987 crash. FHS is promising but the length of the historical sample is unresolved; 2 years (500 days) may be too few for tails. | QUOTED (FEDS WP 2001-27 version) |
| A | Inoue, A., Jin, L. & Rossi, B. (2017), "Rolling window selection for out-of-sample forecasting with time-varying parameters", *J. Econometrics* 196(1):55–67 | Choose the window by minimising an approximate conditional MSFE. It beats the full sample under smooth or random-walk parameter change and is comparable to P&T methods under discrete breaks. Notes that P&T (2007) require serially uncorrelated errors and that GKP have no regressors. Its own comparison uses AveW with w_min = 0.2 and m = 10. | QUOTED (UPF WP 1435, Apr 2016) |
| A | Rossi, B. & Inoue, A. (2012), "Out-of-sample forecast tests robust to the choice of window size", *JBES* 30(3):432–453 | Results are sensitive to window size. Testing repeatedly across window sizes is **data snooping**. Evaluate over a range of windows instead. | QUOTED (UPF WP 1404) |
| A | Bouri, E., Gil-Alana, L.A., Gupta, R. & Roubaud, D. (2019), "Modelling long memory volatility in the Bitcoin market: evidence of persistence and structural breaks", *Int. J. Finance & Economics* 24(1):412–426 | BTC has structural breaks (Bai–Perron: 4–5 breaks, 2011–2015) and long memory in volatility. **Does NOT establish a secular decline in volatility.** The sample ends in 2016. | QUOTED (Univ. Pretoria repository) |
| E | Bouoiyour, J. & Selmi, R. (2016), "Bitcoin: a beginning of a new phase?", *Economics Bulletin* 36(3):1430–1440 | "the volatility of Bitcoin has declined at a rapid pace since January 2015", but the market is "far from being mature". A single study whose sample ends in 2015, so it is not evidence about 2018–2026. | QUOTED (abstract only, RePEc) |
| C | Industry commentary (e.g. Sygnum; trackers) saying BTC 30-day vol was ~106% at the 2021 ATH and ~40% at the March 2024 ATH | Consistent with the premise, but unreviewed. | CITED AND NOT QUOTED (search-summary only; not read at source) |
| E | Feng, Y., Zhang, Y. & Wang, Y. (2024), "Out-of-sample volatility prediction: rolling window, expanding window, or both?", *J. Forecasting* 43(3):567–582 | Switch to whichever of rolling or expanding did better recently. Reports a "momentum of predictability" that beats each window alone and their mean. Single study. | QUOTED (abstract only, RePEc) |
| E | Sahiner, M. (2022), "Forecasting volatility in Asian financial markets: evidence from recursive and rolling window methods", *SN Bus. & Econ.* 2(10) | The recursive (expanding) scheme ranks linear GARCH among the best, and the rolling scheme penalises them. **Evidence that expanding can win for volatility forecasting.** Single study. | QUOTED (abstract only, RePEc) |
| B | J.P. Morgan/Reuters (1996), *RiskMetrics — Technical Document*, 4th ed. | λ = 0.94 daily and 0.97 monthly, chosen by minimising variance-forecast RMSE across ~480 series. One λ is used for the whole matrix. 74-day cutoff at 1% tolerance for 0.94, 151-day for 0.97. Graded B because J.P. Morgan was distributing a product. | QUOTED |
| A | Basel Committee, MAR33.7–33.8 (FRTB internal models, consolidated framework, effective 1 Jan 2023) | Current ES uses the most recent 12-month observation period. A supervisor may require a shorter period on a "significant upsurge in price volatility", but no shorter than 6 months. The stressed period is the worst 12 months back to 2007, equally weighted. | QUOTED (A as to the rule only) |
| A | US 12 CFR 217.205(b)(2) (Fed market-risk rule, VaR-based measure; carries the Basel 1996/2006 VaR rule) | Historical observation period of at least one year. **A weighting scheme must have an effective observation period of at least one year in which the average time lag of the observations is at least six months**, or the bank must show its scheme is more effective. | QUOTED (A as to the rule only) |

---

## 2. Verbatim quotes, by source

### 2a. Pesaran & Timmermann (2007). Read: working paper, "Revised July 2005, This version January 2006" (rady.ucsd.edu)

- Abstract, PDF p.1: "In situations where a regression model is subject to one or more breaks it is shown that it can
  be optimal to use pre-break data to estimate the parameters of the model used to compute out-of-sample forecasts.
  … In practice when this assumption cannot be maintained and both the time and size of the breaks are unknown the
  optimal choice of the observation window will be subject to further uncertainties that make exploiting the
  bias-variance trade-off difficult. To that end we propose a new set of cross-validation methods for selection of a
  single estimation window and weighting or pooling methods for combination of forecasts based on estimation
  windows of different lengths."
- §1, PDF p.2 (printed p.1): "Provided that the break is not too large, pre-break data will be informative for
  forecasting outcomes even after the break. By trading off the bias and forecast error variance, one can
  potentially improve on the forecasting performance as measured by MSFE."
- §1, PDF p.3 (printed p.2): "One approach is to simply choose a single window size that leads to the lowest
  average out-of-sample loss over the cross-validation sample. This may work well if the break is well-defined and
  large. Another approach, which is likely to work better for relatively small breaks, is to combine forecasts based
  on different estimation windows, using equal weights or weights that are proportional [to the inverse of MSFE]".
  (The bracket completes a sentence that runs onto the next page.)
- §3.5, PDF p.14 (printed p.13), pooled forecast with unknown break, eq. (25), subject to a minimal window ω: "These
  forecasts build on the common finding in the literature on forecast combination that equal-weighted forecasts
  perform quite well and are difficult to beat".
- §4, PDF p.20–21 (printed p.19–20): "In general, when the break is confined to the error variances forecasts based
  on expanding ('full') estimation window seem to perform best."
- §4, PDF p.21 (printed p.20): "Among the methods that treat the time of a break as unknown, the pooled method
  performs relatively well when the break occurs either early (T1 = 25) or late (T1 = 75) during the sample, while
  the cross-validation approach performs best when a break occurs in the middle of the sample (T1 = 50)."
- §4, PDF p.22 (printed p.21): "We conclude the following from these simulations. First, which method is best
  depends on the setup of the simulation experiment — in particular, the timing, size and nature of the break. …
  In general, however, an approach that uses estimates of a possible break date and then applies cross-validation
  to determine the estimation window appears to be a more robust way to proceed."
- §5 Conclusion, PDF p.24 (printed p.23): "These methods can be implemented without any knowledge of breaks to the
  underlying parameters. For many break processes we found that combination and pooling methods work well,
  particularly when the break is sufficiently small and hence difficult to detect."

### 2b. Pesaran & Pick (2011), *JBES* 29(2), published version (repub.eur.nl)

- Abstract, p.307: "Averaging forecasts over different estimation windows leads to a lower bias and root mean square
  forecast error (RMSFE) compared with forecasts based on a single estimation window for all but the smallest
  breaks. An application to weekly returns on 20 equity index futures shows that averaging forecasts over
  estimation windows leads to a smaller RMSFE than some competing methods."
- §1, p.307: "In practice, the performance of this approach [ExpS] depends crucially on the choice of the parameter
  to downweight the past observations."
- §1, p.308: "Closely related to our approach is the suggestion by Clark and McCracken (2009) that averaging
  expanding and rolling windows can be useful for forecasting in the presence of structural breaks. This can be
  seen as a limited version of AveW forecasts where forecasts from only two different windows are combined."
- §3.1 (break in drift and volatility), p.312 (PDF p.6). **This is the passage most directly relevant to falling crypto
  vol.** "But the outcome is very different when the error variance decreases after the break. When the distance to
  the break, b, is small, many of the estimation windows in the AveW procedure cover periods of high variance,
  resulting in large MSFEs. However, as b increases, more of the estimation windows in the AveW procedure fall in
  the low-variance part of the sample, and AveW offers significant improvements over the single-window forecast."
- §4, p.314 (PDF p.8): "The ExpS forecasts are based on two different choices of the down-weighting parameter,
  namely γ = 0.95 and 0.99. The results suggest that whereas b and w_min have some influence on the final outcomes,
  the choice of the down-weighting parameter dominates the results. When γ = 0.95, the AveW forecast has a lower
  MSFE for small breaks, whereas the ExpS forecast has a lower MSFE for larger breaks. This comparison is reversed
  when γ = 0.99."
- §5, p.315 (PDF p.9), empirical design: "The first version averages forecasts from sub-windows within a rolling
  window of 156 weeks (equal to three years) using w_min = 0.1. This yields W_min = 15. The second AveW forecast
  averages forecasts from sub-windows in an expanding window using the same number of minimum observations,
  W_min = 15. We use m = 10 windows."
- §5, p.316 (PDF p.10): "Equally, using only short rolling windows increases the estimation uncertainty, which
  eliminates the benefits from the reduction in forecast bias. The same is true of down-weighting observations when
  the weights decay too rapidly. Using more slowly decaying weights tends to improve forecast accuracy in the MSFE
  sense. Overall, for the data considered here, the best results are obtained from averaging forecasts over
  estimation windows within a rolling window."
- §6 Conclusion, p.316: "the exponential smoothing forecast is more sensitive to the down-weighting parameter than
  the averaged forecast is to the choice of the minimum estimation window. … Averaging of forecasts over different
  estimation windows offers a simple approach to generating forecasts that are reasonably robust to structural
  breaks of unknown break dates and sizes. It is likely to be particularly effective when the last break date is
  relatively close to the point of the forecast and the break is of moderate magnitude. Although our theoretical
  analysis has been confined to point forecasts … averaging forecasts over estimation windows is likely to improve
  forecast accuracy in many settings, such as richer models or density forecasts, but we leave these topics for
  future research."
- (Also p.314: AveW is a "forgetting factor" model; each observation's implied weight is eq. (32), k(T,t,w_min).)

### 2c. Pesaran, Pick & Pranovich (2013). Read: Cambridge CWPE 1163, 30 Oct 2011 working-paper version

- Abstract, PDF p.2: "Under continuous breaks, our approach recovers exponential smoothing weights. … In practice,
  where information on structural breaks is uncertain a forecasting procedure based on robust weights is proposed."
- §1, PDF p.3 (printed p.2): "Like AveW forecasts, no estimates of the break date and size are required but
  exponential smoothing forecasts are highly sensitive to the down-weighting parameter."
- §1, PDF p.4 (printed p.3): "The robust weights are derived by integrating the optimal weights with respect to a
  uniformly distributed break dates. … For estimation of the robust weights knowing the break date is more
  important than knowing the size of the break, and that breaks in slopes are, in turn, more important than breaks
  in error variances." And: "when the break is small relative to the noise in the DGP, the robust weights produce
  the best forecasts as they do not rely on the imprecise estimates of the break date and size. When the break
  process is continuous, ExpS forecasts that estimate the down-weighting parameter perform well."
- §3.1, PDF p.26: "the down-weighting parameter γ in the exponential smoothing weight that best approximates the
  exact optimal weight varies between 0.944 and 0.994, and the ExpS weights generally give too low a weight to the
  most recent observations as compared to the optimal weights."
- §6 Conclusion, PDF p.44 (printed p.43): "Forecasts based on robust weights, which do not require knowledge of the
  break dates or a downweighting parameter, lead to forecasts than perform better that other feasible alternatives
  in a wide range of settings. In contrast, using only post-break data leads to highly inefficient forecasts unless
  the break date can be determined with great precision." (sic)

### 2d. Clark & McCracken (2009). Read: St Louis Fed WP 2008-028A (manuscript revised Sept 2007)

- Abstract, PDF p.2: "Monte Carlo experiments and several empirical examples indicate that combination can often
  provide improvements in forecast accuracy relative to forecasts made using the recursive scheme or the rolling
  scheme with a fixed window width."
- §2.3, PDF p.10: "Not surprisingly, we obtain the intuitive result that in the absence of any structural breaks the
  optimal observation window is [R = T]. In other words, in the absence of a break, the recursive scheme is always
  best." (The bracket replaces a formula that did not extract.)
- §3, PDF p.15: "In particular, the optimal strategy is to combine a rolling forecast that uses all post-break
  observations with a recursive forecast that uses all observations. In other words, under the assumptions on the
  breakpoint process considered here, the best strategy for minimizing the mean square forecast error in the
  presence of a structural break is not so much to optimize the observation window, but to focus instead on
  forecast combination."
- §5, PDF p.30 (printed p.28): "In light of the difficulty of empirically identifying breaks, unless the break
  evidence is overwhelming, it is likely better to impose an arbitrary break date such as 10 years prior to the
  forecast origin than to try to empirically identify the data."
- §6, PDF p.31 (printed p.29): "Our Monte Carlo results and results for a wide range of applications show that
  combining forecasts from models estimated with recursive and rolling samples consistently benefits forecast
  accuracy."

### 2e. Giraitis, Kapetanios & Price (2013). Read: City Research Online version, 23 Jan 2013

- Abstract, PDF p.2: "Methods that downweight older data, such as rolling regressions, forecast averaging over
  different windows and exponentially weighted moving averages, known to be robust to historical structural change,
  are found also to be useful in the presence of ongoing structural change in the forecast period. A crucial issue is
  how to select the degree of downweighting, usually defined by an arbitrary tuning parameter. We make this choice
  data-dependent by minimising forecast mean square error".
- §2.1, PDF p.5 (printed p.4), Example 1: "(ii) Exponential weighted moving average (EWMA) weights, with K(u)=e^−u …
  with ρ = exp(−1/H)". And: "Thus, contrary to the usual practice of using a preselected value of H, a data based
  selection method for H is indicated."
- §2.2, PDF p.6: H is obtained "by numerically minimising the mean squared forecast error of the in-sample
  forecasts", with the constraint "T^{2/3} < H_max < T_0 = o(T)".
- Remark 1, PDF p.8 (printed p.7): "The fact that λu is smaller for exponential weights than for rolling windows
  suggests that EWMA weighting leads to a smaller forecast error and may outperform the latter. … Monte Carlo
  simulations in Table 2 show that for an AR(1) model ut with parameter 0.7 the rolling window forecast does not
  outperform the sample mean, while the forecast based on EWMA weights reduces the relative MSE by 33%."
- §2.9, PDF p.18: "Importantly, the proposed forecasting approach continues to be valid if a series is actually
  stationary." And: "an exponential kernel has theoretical advantages over a rolling window and is a very good choice
  in general".
- §5 Conclusions, PDF p.26 (printed p.25): "However, the typical practice of setting a priori the degree of
  downweighting older data is sub-optimal by its nature."

### 2f. Boudoukh, Richardson & Whitelaw (1998). Read: the authors' manuscript "The Best of Both Worlds: A Hybrid Approach to Calculating Value at Risk"

- PDF p.1: "It estimates the VaR of a portfolio by applying exponentially declining weights to past returns and then
  finding the appropriate percentile of this time-weighted empirical distribution."
- PDF p.2–3: "the only way to put more weight on recent information within the HS approach is to use shorter
  historical windows. To sum up, with long histories the value of recent information diminishes, while with short
  histories we encounter estimation problems."
- §3, PDF p.6: "To each of the most recent K returns: R(t), R(t-1),...,R(t-K+1), assign a weight [(1-λ)/(1-λ^K)],
  [(1-λ)/(1-λ^K)]λ, ..., [(1-λ)/(1-λ^K)]λ^{K-1}, respectively. … Step 3: in order to obtain the x% VaR of the
  portfolio, start from the lowest return and keep accumulating the weights until x% is reached. Linear
  interpolation is used between adjacent points to achieve exactly x% of the distribution." Worked example:
  "λ=0.98, Κ=100".
- §4.1, PDF p.8. **This is the criterion that matches ours.** "The first desirable attribute is unbiasedness.
  Specifically, we require that the VaR estimate be the x% tail. Put differently, we require that the average of the
  indicator variable I(t) should be x%: avg[I(t)]=x%".
- §4.2, PDF p.9: "In the following tables we use a 250 trading day window throughout. This is, of course, an arbitrary
  choice". The tables use λ = 0.97 and 0.99.
- PDF p.10: "the 30% improvement of the hybrid method with lambda of 0.99 (with MAE of 1.32% for the AVG series' 1%
  tail) relative to the EXP method with the same smoother (with MAE of 1.87), is an understatement of the level of
  improvement."

### 2g. Hull & White (1998). CITED AND NOT QUOTED

The PDF could not be retrieved: ResearchGate and Rotman returned HTML, and the RePEc page returned 404. Content
known only second-hand. Pritsker (FEDS 2001-27, PDF p.3, quoted): "Hull and White (1998) empirically examine the
performance of the historical simulation method, the BRW method, and the Hull-White method, which is a variant of
the Filtered Historical Simulation method", and footnote 3: "The Filtered Historical Simulation and Hull-White
methods are the same when the time horizon over which VaR is calculated is one period." The search-engine summary
(not read at source) says the method rescales each historical return by the ratio of current to then-current
volatility (GARCH/EWMA), tested on 12 FX rates and 5 indices over nine years.

### 2h. Pritsker (2006). Read: FEDS 2001-27, 19 June 2001 working-paper version

- Abstract, PDF p.1: "The Historical Simulation and BRW methods are both under-responsive to changes in conditional
  risk; and respond to changes in risk in an asymmetric fashion: measured risk increases when the portfolio
  experiences large losses, but not when it earns large gains. The FHS method appears promising, but requires
  additional refinement to account for time-varying correlations; and to choose the appropriate length of
  historical sample period. Preliminary analysis suggests that 2 years of daily data may not contain enough extreme
  outliers to accurately compute 1% VaR at a 10-day horizon using the FHS method."
- PDF p.4–5: "The analysis in figure 1 provides results for the historical simulation method when VaR is computed
  using the most recent 250 days of returns. The figure also presents results for the BRW method when the most recent
  250 days of returns are used to compute VaR and the exponential decay factors are either λ = 0.99, or λ = 0.97.
  The size of the sample of returns and the weighting functions are the same as those used by BRW." And: "the
  historical simulation method assigns equal probability weight of 1/250 to each observation … the crash actually
  has almost no impact on the historical simulation estimate of VaR for the long portfolio."
- PDF p.5: "Unfortunately, the BRW method does not behave nearly as well as the example suggests."
- §5, PDF p.24–25 (printed p.23–24): "a number of the methods are under-responsive to changes in conditional
  volatility. Despite the under-responsiveness of these methods to changes in risk, there is strong reason to believe
  that backtesting methods have little power to detect the problems with historical simulation methods. … Results in
  this paper suggest that 500 days of daily data may not be enough to accurately compute VaR at a 10-day horizon
  because a sample period this short may not contain enough extreme observations."

### 2i. Inoue, Jin & Rossi (2017). Read: UPF WP 1435, April 2016

- Abstract, PDF p.2: "There is strong evidence of structural changes in economic time series, and the forecasting
  performance is often quite sensitive to the choice of such window size. … we propose to choose the optimal window
  size that minimizes the forecaster's quadratic loss function".
- §1, PDF p.4: "The five window selection methods developed in Pesaran and Timmermann (2007) require serially
  uncorrelated errors and strictly exogenous regressors. Pesaran, Pick and Pranovich's (2013) approach needs
  independent errors and exogenous regressors. Giraitis, Kapetanios and Price (2013) focus on models without
  regressors."
- §6, PDF p.22 (printed p.21): "Monte Carlo simulations show that using the window size chosen by our approximate
  conditional MSFE criterion improves the forecasting performance relative to using the full sample when the
  underlying model is generated by smoothly time-varying as well as random walk parameters. For processes generated
  by parameters with discrete breaks, the performance of the approximate conditional MSFE criterion is comparable to
  that of existing window selection methods designed for discrete breaks." And: "in practice, it is hard for
  forecasters to know whether the underlying model is subject to discrete breaks or smooth time variation."
- Table notes: "AveW: Pesaran and Pick's (2011) AveW method with wmin = 0.2 and m = 10".

### 2j. Rossi & Inoue (2012). Read: UPF WP 1404, April 2012

- Abstract, PDF p.1: "We show that the tests proposed in the literature may lack the power to detect predictive
  ability and might be subject to data snooping across different window sizes if used repeatedly."
- §1, PDF p.2: "The choice of the estimation window size has always been a concern for practitioners, since the use
  of different window sizes may lead to different empirical results in practice. … it is common to only report
  empirical results for one window size."

### 2k. Crypto volatility: structural breaks and decline

- Bouri et al. (2019), abstract (UP repository PDF p.1): "We also reveal evidence of structural changes in the
  dynamics of Bitcoin. … Further analyses show evidence of a long memory in the two measures of volatility (absolute
  and the squared returns)". Table 5 (PDF p.11), Bai–Perron break dates on the log price: "LBITS 4 6/15/2012;
  3/04/2013; 11/14/2013; 1/13/2015" and "LCOIN 5 5/10/2011; 3/01/2012; 1/26/2013; 11/18/2013; 1/11/2015". These are
  breaks in the *level/trend of price*, not a test of a declining volatility level.
- Bouoiyour & Selmi (2016), abstract (RePEc): "the volatility of Bitcoin has declined at a rapid pace since January
  2015. … Our results suggest that despite maintaining a moderate volatility, Bitcoin remains typically reactive to
  negative rather than positive news. Bitcoin market is still, therefore, far from being mature."
- **Finding:** no peer-reviewed, replicated source was found that establishes a secular (2018–2026) decline in
  BTC/ETH/SOL realised volatility. The premise rests on the estate's own measurement (grade D on the estate's own
  scale) and on grade-C commentary. Clause (c) of R4 applies: this absence is an absence of literature, not a bound
  on the drift.

### 2l. Evidence that expanding windows can win (the "against shortening" side, beyond P&T and Pritsker)

- Clark & McCracken (2009), §2.3: "in the absence of a break, the recursive scheme is always best" (quoted above;
  a theorem under their assumptions, grade A).
- P&T (2007), §4: "when the break is confined to the error variances forecasts based on expanding ('full')
  estimation window seem to perform best" (quoted above).
- Sahiner (2022), abstract (RePEc): "linear GARCH models are penalized more by the rolling window method, while
  recursive method places them amongst the best performers, highlighting the importance of choosing a proper
  approach." (E: single study)
- Feng, Zhang & Wang (2024), abstract (RePEc): "Our method is based on how well these two windows performed in terms
  of prediction during a recent period of past time. We will continue to use whichever one has performed better in
  the past. Results show that our strategy significantly outperforms the individual and mean combination models.
  Whether the window is rolling or expanding, the relatively better performance is persistent." (E: single study)
- P&P (2011), p.316: short windows and fast decay lose ("using only short rolling windows increases the estimation
  uncertainty, which eliminates the benefits from the reduction in forecast bias").

### 2m. Regulatory primary text

- Basel MAR33.7 (PDF p.4–5): "The observation horizon for determining the most stressful 12 months must, at a minimum,
  span back to and include 2007. Observations within this period must be equally weighted. Banks must update their
  12-month stressed periods at least quarterly".
- MAR33.6 (PDF p.4): "ESF,C is the ES measure based on the current (most recent) 12-month observation period with the
  full set of risk factors".
- MAR33.8 (PDF p.5): "The supervisory authority may also require a bank to calculate its ES using a shorter observation
  period if, in the supervisor's judgement; this is justified by a significant upsurge in price volatility. In this
  case, however, the period should be no shorter than six months."
- 12 CFR 217.205(b)(2) (eCFR, current): "The VaR-based measure must be based on a historical observation period of at
  least one year. … For a Board-regulated institution that uses a weighting scheme or other method for the historical
  observation period, the Board-regulated institution must either: (i) Use an effective observation period of at
  least one year in which the average time lag of the observations is at least six months; or (ii) Demonstrate to the
  Board that its weighting scheme is more effective than a weighting scheme with an average time lag of at least six
  months representing the volatility of the Board-regulated institution's trading portfolio over a full business
  cycle."
- (The original Basel 1996/2006 text, bcbs24/bcbs128 para 718(Lxxvi)(d), could not be fetched: bis.org/publ returned
  a JS challenge. The CFR rule above is its US transposition. The Basel wording itself is CITED AND NOT QUOTED.)

### 2n. RiskMetrics Technical Document (1996), 4th ed. (B, J.P. Morgan/Reuters product)

- §5.3.2 (printed p.97): "We then discuss how RiskMetrics chooses its two optimal decay factors; one for the daily
  data set (λ = 0.94), and the other for the monthly data set (λ = 0.97)."
- §5.3.2 (printed p.97): "RiskMetrics applies one optimal decay factor to the entire covariance matrix."
- §5.3.2.1: "In practice we find the optimal decay factor λ* by searching for the smallest RMSE over different values
  of λ." And: "the decay factor should allow enough stability in the variance and covariance forecasts so that these
  forecasts are useful for risk managers who do not update their systems on a daily basis."
- PDF p.51 (methodology comparison table): "Correlations estimated using exponentially weighted daily historical
  observations with decay factors of 0.94 (for trading, 74 day cutoff 1%) and 0.97 (for investing, 151 day cutoff at
  1%)."

---

## 3. Synthesis

### 3.1 A translation the literature does not do for us

Every A-grade window paper optimises the **MSFE of a point forecast of a conditional mean**. Our object is
different. It is a **0.70 quantile used as a classification threshold**, and its success criterion is that the
realised exceedance share equals a declared 0.30. The closest criterion in the literature is BRW's
"unbiasedness", avg[I(t)] = x% (§2f), which is the VaR hit rate (Kupiec). Two consequences follow:

1. **The P&T finding that "when the break is confined to the error variances, expanding seems best" does NOT
   transfer.** In P&T the variance break is a nuisance around a conditional mean being forecast. For us the
   thresholded variable *is* volatility, so a fall in vol is a shift in the **level (location)** of the series being
   quantiled. That is the analogue of P&T's break in the *mean*, where downweighting and combination help. Reading
   P&T as "keep the expanding window" would be a category error. *(This reasoning is a priori, mine, and not stated
   by any source.)*
2. **Under a downward level shift, any window that spans the high-vol past biases the threshold upward.** That
   pushes the VOLATILE share below target, which is exactly the observed 0.08–0.20. P&P (2011) say this explicitly for
   falling variance: "many of the estimation windows in the AveW procedure cover periods of high variance". AveW over
   windows that *include the expanding window* inherits part of the bias. Their own best empirical result was AveW
   **within a rolling window**, not within the expanding one.

### 3.2 What is known to work under unknown breaks (A-grade)

- **Combination across windows** (P&T 2007; P&P 2011; C&M 2009) beats any single window "for all but the smallest
  breaks" and needs no break date. It is less sensitive to its tuning (w_min) than EWMA is to γ (P&P §6).
- **Exponential downweighting with a data-chosen rate** (GKP 2013; PPP 2013). A fixed a-priori rate is
  "sub-optimal by its nature" (GKP). Cross-validated selection is asymptotically optimal and remains valid under
  stationarity. Exponential kernels dominate rolling windows in theory (GKP Remark 1).
- **Robust weights integrated over unknown break dates** (PPP 2013). These need neither the break date nor a decay
  parameter, and win when the break is small relative to noise.
- **Post-break-only estimation is inefficient** unless the break date is precise (PPP; P&T).

### 3.3 What argues the other way

- **No break → expanding is optimal** (C&M theorem). Any downweighting pays a variance cost under stationarity, so
  a remedy must be checked on a planted stationary world as well as on a planted break.
- **HS and age-weighted HS react slowly and asymmetrically** (Pritsker, A). The BRW scheme's hit-rate unbiasedness
  result (B) is contested. Pritsker also notes that "backtesting methods have little power to detect" these
  problems. That is a warning for us: a coverage test on our own history may not discriminate between remedies.
- **Tail quantiles need long samples** (Pritsker: 500 days may be too few for a 1% tail). This bites much less at a
  0.70 quantile, but our trailing-20-day vol is heavily autocorrelated (overlapping windows), so the effective
  sample is far smaller than the bar count. *(This is a priori reasoning, not from a source.)*
- **Window-size snooping** (Rossi & Inoue 2012). Choosing W or λ after looking at the realised share across many
  candidates is data snooping. Pre-register the candidate set and report all of them.
- **Expanding/recursive can win empirically for volatility models** (Sahiner 2022; partly Feng et al. 2024), both E.

### 3.4 Numeric values the sources actually report (each with its source)

| Quantity | Value | Source / basis |
|---|---|---|
| AveW minimum window fraction | w_min = 0.1 (W_min = 15 of a 156-week window); w_min = 0.2 in IJR's comparison | P&P 2011 p.315; IJR 2017 table notes |
| AveW number of windows | m = 10 ("results qualitatively similar" with more) | P&P 2011 p.315; IJR 2017 |
| AveW outer window (best empirical) | rolling 156 weeks = 3 years, weekly data | P&P 2011 p.315–316 |
| ExpS γ tested | 0.95 and 0.99. Slower decay "tends to improve" accuracy | P&P 2011 p.314, p.316 |
| ExpS γ approximating optimal weights | 0.944–0.994 | PPP 2013 §3.1, PDF p.26 |
| Arbitrary break date | "10 years prior to the forecast origin" (quarterly/monthly macro) | C&M 2009 PDF p.30 |
| GKP tuning constraint | T^{2/3} < H_max < T_0 = o(T); EWMA ρ = exp(−1/H) | GKP 2013 §2.2 |
| GKP gain | EWMA −33% relative MSE vs sample mean, AR(1) noise φ = 0.7; rolling window no gain | GKP 2013 Remark 1 |
| BRW age-weighted HS | K = 250 daily, λ ∈ {0.97, 0.99} (example λ = 0.98, K = 100) | BRW 1998 p.6, p.9 |
| RiskMetrics | λ = 0.94 daily (74-day 1% cutoff), 0.97 monthly (151-day) | RM 1996 §5.3.2, PDF p.51 (B) |
| Regulatory minimum | ≥ 1 year; weighted scheme average lag ≥ 6 months; FRTB current window 12 months, shortenable to ≥ 6 months on a vol upsurge | 12 CFR 217.205(b)(2); MAR33.6–33.8 |

**Derived from the regulatory rule (my arithmetic, labelled "derived"):** for an EWMA-weighted quantile over an
effectively infinite past, the mean age of an observation is λ/(1−λ) bars. An average lag of ≥ 6 months therefore
means λ ≥ 126/127 ≈ 0.9921 on 252 trading days/yr, or λ ≥ 182/183 ≈ 0.9945 on a 365-day crypto calendar. For a
rolling window W the average lag is (W−1)/2, so W ≥ 253 (trading) or W ≥ 365 (calendar). The RiskMetrics λ = 0.94
(mean age ≈ 16 bars) would **fail** this rule for a quantile threshold. It is a variance-forecast decay, not a
quantile-sample decay, and should not be imported as the threshold's λ.

### 3.5 What the A-grade sources would recommend for F60, stated as candidates (not a decision)

1. **AveW within a bounded rolling outer window** (P&P's best empirical result): m = 10 windows, w_min = 0.1–0.2 of
   the outer window, outer window a few years (P&P used 3 years of weekly data). Under a downward level shift this
   is the scheme the evidence favours over AveW-within-expanding (P&P p.312).
2. **Exponentially age-weighted quantile with λ chosen by cross-validation** (GKP), restricted a priori to the
   PPP-reported range 0.944–0.994 and/or the regulatory floor λ ≥ ~0.992. The CV loss must be our criterion
   (realised-share error or coverage), not MSE. GKP's asymptotic guarantee is for MSE, so this is an extension and
   must be tested.
3. **Combine expanding with a bounded rolling window** (C&M). It is cheap and protects the stationary case, but it
   carries a residual upward bias under a level fall.
4. **Keep expanding** is supported only if the series is in fact stationary. The estate's measured drift (D) says
   otherwise, so this option needs the break test of E3 below before it can be defended.
5. **Vol-normalised HS (Hull–White/FHS)** has no direct analogue when the thresholded variable is itself
   volatility. Its nearest form is a ratio of short to long vol, which is effectively option 1 or 2 by another
   name. CITED AND NOT QUOTED for Hull–White.

---

## 4. Experiments the sources suggest (grade E — pre-register before running)

- **E1 (replay, all candidates, one table).** For each traded crypto series, replay the labeller under: expanding
  (min 252); rolling W ∈ {252, 365, 504, 730, 1095}; age-weighted quantile λ ∈ {0.990, 0.992, 0.995, 0.997, 0.999};
  AveW (m = 10, w_min ∈ {0.1, 0.2}) within expanding and within rolling 3-year outer windows; C&M two-window
  combination. Primary metric: realised VOLATILE share vs 0.30, per calendar year and overall. Secondary metrics:
  Kupiec-type coverage corrected for serial dependence, label switch rate, and the lag to label a vol rise vs a vol
  fall (Pritsker asymmetry). **Report every candidate**, per Rossi–Inoue, and fix the set before running.
- **E2 (planted worlds; the stationary cost).** Simulated trailing-vol paths for (a) stationary, (b) one downward
  level break at known b, (c) smooth secular decline, (d) an upward break. Measure each remedy's share error. C&M
  predicts expanding wins in (a). P&P predict AveW-within-expanding stays biased in (b) until b is large. A remedy
  that fails (a) badly is not robust.
- **E3 (is the drift a break?).** Bai–Perron (or a CUSUM on log trailing RV) for BTC/ETH/SOL over the full history,
  to establish whether a secular decline/level break exists. No A-grade source covers 2018–2026 (§2k).
- **E4 (data-driven decay, GKP extended).** Choose λ (or W) by rolling cross-validation on the realised-share loss
  using only past data. Compare to fixed λ. Check that the selected λ is stable and does not collapse to the shortest
  admissible window.
- **E5 (Feng et al. switching).** Switch between rolling and expanding by recent share error. This is a cheap
  check of the "momentum of predictability" claim on our own series.
- **E6 (PPP robust weights).** Integrate step weights over a uniform prior on the break date. This needs no λ, so
  it serves as a tuning-free benchmark against which E1's λ choice can be judged.

## 5. Not read at source (CITED AND NOT QUOTED)

Hull & White (1998) full text; Barone-Adesi, Giannopoulos & Vosper (1999); the Basel 1996/2006 text of the
one-year rule (read via its US transposition instead); the published versions of P&T 2007, PPP 2013, C&M 2009,
GKP 2013, IJR 2017 and Pritsker 2006 (working-paper versions read; wording may differ); industry claims about BTC
vol decline (C).
