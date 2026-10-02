# REPORT_G3 — attribution check against the papers' own text

Papers: `snoop01.txt`, `rnoti-p458.txt`, `ssrn-2474755.txt`, `Presidential Address_ The Scientific Outlook in Financial Ec.txt`. Each read in full. Line numbers below are the text-file line numbers; page numbers are the paper's own where it prints them. Numerical claims were re-derived with a script (`minbtl_check.py`, same folder) where stated.

Setting referred to throughout: AMOS — daily bars, long-only, no leverage/shorting, tens of instruments, crypto/fx/single equities, 3,300-bar development windows (= 13.1 years of daily bars), ~11 bps round trip.

---

## 1. snoop01 — Hsu & Kuan, "Re-Examining the Profitability of Technical Analysis with White's Reality Check"

### 1.1 Citation from the text
Po-Hsuan Hsu (Columbia GSB) and Chung-Ming Kuan (Academia Sinica), *Re-Examining the Profitability of Technical Analysis with White's Reality Check*. **The text carries no venue and no date** (lines 1–18); it is a working paper (Academia Sinica WP 04-A003 per the RePEc listing). The published version is Hsu & Kuan (2005), *Reexamining the Profitability of Technical Analysis with Data Snooping Checks*, **Journal of Financial Econometrics 3(4), 606–628** — and the published title/abstract add Hansen's SPA; the working paper you downloaded does not use it.

### 1.2 Attributions

**(a) "SPA is more powerful and less sensitive to poor rules than the Reality Check" — PARTLY ACCURATE, and mis-sourced.**
This file's method is the Reality Check only. SPA appears in one postscript paragraph after the conclusions, as *future work*, reporting Hansen's claim, not testing it:
> "Hansen (2004) points out that the null hypothesis (1) is an inequality constraint and that White's Reality Check is a test based on the least favorable configuration ... the Reality Check test would be less powerful if there are many irrelevant alternatives models (rules)." (lines 660–666, p. 18–19)
> "It would be very interesting to re-examine the profitability of technical analysis using Hansen's test. This is a future research direction." (lines 670–672, p. 19)
So the claim is Hansen's (2005, JBES); Hsu-Kuan here only relay it. The published JFEC version does apply SPA, and Hsu-Hsu-Kuan (2010) later say explicitly: "Empirical studies, such as Hansen and Lunde (2005) and Hsu and Kuan (2005), also show that the SPA test is more powerful than the RC test" (HHK 2010, p. 1–2). If you want a citable source for the sentence, cite Hansen (2005) and Hsu-Kuan (2005, JFEC) — not this file.

**(b) "used to justify the reality check over a PARAMETER GRID as the only defence when a rule's parameter is searched" — PARTLY ACCURATE.**
The universe *is* a parameter grid (Appendix A lists every parameter value; e.g. MSP: "(10 + 55 + 45) × 4 × 4 = 1,760", line 688) and the RC is run over all 39,832 rules jointly (Table 1, lines 237–256), so "RC over a grid" is a faithful description of the method. But the paper does not call it the *only* defence. It names two approaches and the RC is the formal one:
> "there are basically two different approaches ... The first approach focuses on data and tries to avoid re-using the same data set ... A more formal approach is to consider all possible models and construct a test with properly controlled test size" (lines 110–119, p. 3)
It rejects Bonferroni for large M ("not appropriate when the number of hypotheses (models) being tested is large", line 121) and calls sample splitting "somewhat arbitrary" (line 117). It also keeps a genuine hold-out (2001–2002) *in addition to* the RC. So the paper's own practice is RC **plus** out-of-sample years, not RC alone.

**Numbers you cited:** none specific. Numbers the paper actually reports: 39,832 rules (18,326 simple + 18,326 contrarian + 3,180 investor strategies); STW had 7,846; best NASDAQ rule 2-day MA, 38.19% p.a., RC p = 0.00; Russell 2000 47.10%, p = 0.00; DJIA 14.67% (p = 0.39); S&P 500 15.38% (p = 0.22) (Table 2, lines 472–478). Sharpe of best rules: 1.96 (NASDAQ), 2.71 (Russell) annualised (line 500). With 5 bps one-way costs, NASDAQ best rule 11-yr average falls 38.2% → 27.9% and beats buy-and-hold in only 7 of 11 years (lines 607–611, Table 5).

### 1.3 Paper's own data, assumptions, limitations
- Data: daily closes of DJIA, S&P 500, NASDAQ Composite, Russell 2000, 1989–2002; in-sample 1990–2000 (n = 2,779), OOS 2001 (248) and 2002 (252) (lines 406–409). Russell 2000 has no volume so only 35,776 rules (line 419).
- Bootstrap: stationary bootstrap, 1,000 draws, q = 0.01 (results "similar" for q = 0.1, 0.5) (lines 432, 460–461). Significance level 1% (line 467).
- Positions are {1, 0, −1}: the universe uses **short** positions (line 141), and for the pattern classes (HS/TA/RA/DTB/BTB) they use a "double position when there is a long signal, one position when there is no signal, and no position when a short signal" (lines 428–429) — i.e. a 2x long overlay on a buy-and-hold base.
- Costs: "deduct 0.05% from transaction price for each one-way trade. Such a cost rate is applicable for market-makers" (lines 600–601); footnote 5: "this cost is underestimated for non-floor traders because other costs, such as brokerage commissions and bid-ask spreads, are inevitable" (lines 627–629).
- Power: the authors themselves concede "our finding of no profitable rules for DJIA and S&P 500, as in STW, may be due to power deficiency of White' Reality Check" (lines 669–670).
- The RC is run on *gross* returns; costs enter only in the best-rule vs buy-and-hold comparison (Section 4.4), never in the snooping test itself.
- The hold-out verdict is mixed and stated as such: "Although the best rules do not uniformly dominate the buy-and-hold strategy in all periods" (line 617); 2002 Russell best rule −34.4% gross, −44.0% net vs −21.7% buy-and-hold (Table 5, line 648).

### 1.4 Where it breaks for AMOS
- **Long-only kills half the universe and the RC null changes.** 18,326 of the rules are contrarian (short the long signal) and all simple rules can go short. A long-only estate's benchmark is not "no position" but "flat or long", and the max-statistic over a long-only universe is a different test — the paper's p-values do not transfer.
- **Their winners are 2-day MA rules** — near-daily turnover. At 10 bps round trip (their 5 bps one-way, close to AMOS's 11) the NASDAQ rule lost ~10 pp/yr to costs (38.2 → 27.9). The paper's cost footnote says this is a *floor*. A daily-bar estate on crypto spreads should expect worse.
- **Index-level, not single-name.** Rules were tested on four indices with 2,779 in-sample days. AMOS tests single equities/crypto pairs with ~3,300 days — comparable length but far higher idiosyncratic noise; the "thick set of rules" evidence they rely on for the young indices will be thinner.
- **The finding did not survive its own follow-up.** Hsu-Hsu-Kuan (2010) re-ran a stepwise SPA on the same US growth indices and their ETFs: "the Step-SPA test identifies zero significant rule for all three U.S. ETFs under any performance measure" (HHK 2010 §5.1). The young-market edge this paper found was gone once a liquid tradeable instrument existed. That is the pattern AMOS should expect for any crypto edge once a liquid venue lists the pair.
- **Multiple-index snooping is not controlled.** The RC controls snooping across *rules* per index; running it on four indices and reporting the two that reject is a second layer the paper does not adjust for.

### 1.5 Replications / critiques (web)
- Hansen (2005), "A Test for Superior Predictive Ability", JBES 23(4) — the SPA test; the power claim lives here.
- Hsu, Hsu & Kuan (2010), "Testing the predictive ability of technical analysis using a new stepwise test without data snooping bias", J. Empirical Finance 17(3). Working paper: https://www.nottingham.ac.uk/research/groups/grangercentre/documents/confs/paper-kuan-july-2009.pdf — pre-ETF NASDAQ: 33 significant rules by mean return, 1 by Sharpe; post-ETF: zero for all three US ETFs. Same 5 bps cost.
- Bajgrowicz & Scaillet (2012), "Technical trading revisited: False discoveries, persistence tests, and transaction costs", JFE 106(3), 473–491, https://ideas.repec.org/a/eee/jfinec/v106y2012i3p473-491.html — DJIA 1897–2011, FDR: "an investor would never have been able to select ex ante the future best-performing rules"; low costs "completely offset" performance.
- Published version with SPA: Hsu & Kuan (2005) JFEC 3(4) 606–628, https://ideas.repec.org/a/oup/jfinec/v3y2005i4p606-628.html

### 1.6 What we should have used and did not
The paper's hold-out design (RC on 1990–2000 **and** a sequestered 2001–2002 read once) and its honesty that the hold-out verdict was mixed — not just the RC. And the follow-up (HHK 2010) that the edge vanished on the tradeable instrument, which is the actual lesson for a crypto hunt.

---

## 2. rnoti-p458 — Bailey, Borwein, López de Prado & Zhu (2014), "Pseudo-Mathematics and Financial Charlatanism"

### 2.1 Citation from the text
David H. Bailey, Jonathan M. Borwein, Marcos López de Prado, Qiji Jim Zhu, *Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance*, **Notices of the AMS, Vol. 61, No. 5, May 2014, pp. 458–471**, DOI 10.1090/noti1105 (lines 1–6, 45, 85).

### 2.2 Attributions

**(a) "overfitting probability rises with the number of configurations tried and is never reported" — PARTLY ACCURATE (two wording slips).**
> "A researcher that does not report the number of trials N used to identify the selected backtest configuration makes it impossible to assess the risk of overfitting." (lines 624–627, p. 463)
> "Because N is almost never reported, the magnitude of overfitting in published backtests is unknown." (lines 628–630)
Slip 1: "almost never", not "never". Slip 2: this paper does not compute an overfitting *probability*; it derives the **expected maximum in-sample Sharpe** as a function of N (Proposition 1, eq. 4–5) and says "there will be a nonnull probability of selecting IS a strategy with null expected performance OOS" (lines 465–468). The probability itself (PBO) is explicitly deferred: "We leave to Bailey et al. [1] the derivation of a more precise measure of backtest overfitting" (lines 565–566).

**(b) "Minimum Backtest Length (MinBTL): five years supports at most ~45 independent configurations" — ACCURATE, with three qualifiers you must carry.**
> "if only five years of data are available, no more than forty-five independent model configurations should be tried or we are almost guaranteed to produce strategies with an annualized Sharpe ratio IS of 1 but an expected Sharpe ratio OOS of zero." (lines 539–544, p. 463)
Qualifiers in the same passage: (i) it is for the threshold E[max SR IS] = 1 — a different hurdle gives a different N; (ii) "Proposition 1 assumed the N trials to be independent, which leads to a quite conservative estimate ... the number of independent trials N involved could be derived using a dimension-reduction procedure, such as Principal Component Analysis" (lines 544–550); (iii) "MinBTL should be considered a necessary, nonsufficient condition to avoid overfitting" (lines 563–565). Formula: MinBTL ≈ (E[max_N]/E[max_N]*)² with upper bound 2 ln N / E[max_N]² (eq. 6, lines 509–528). I re-derived: N = 45 → 5.0 years; N = 7 → 1.9 years ("two-year long backtest", line 376); N = 10 → E[max] = 1.57 (line 461); N = 128 → 2.6 (line 606). All match.

**(c) "used for MinBTL and for the deflation of a searched candidate" — PARTLY ACCURATE.**
The deflation *principle* is here: "the more trials a financial analyst executes, the greater should be the IS Sharpe ratio demanded by the potential investor" (lines 1127–1130, p. 468). The deflation *formula* (Deflated Sharpe Ratio: PSR evaluated at E[max_N] with variance of trials and skew/kurtosis) is in a different paper — Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", J. Portfolio Management 40(5), https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf. If the estate's deflator is cited to this Notices paper, the citation is wrong.

**Numbers you cited:** 5 years / 45 configs — correct. Other numbers in the paper: Example 6, 8,800 configurations on 1,000 random-walk daily prices (~4 yrs) yields SR 1.27, PSR-stat 2.83 (< 1% prob. true SR ≤ 0) (lines 1046–1062, p. 467). The AR(1) example: ϕ = 0.995 → half-life 138 observations (line 866).

### 2.3 Paper's own data, assumptions, limitations
- No market data at all. Everything is simulated: IID Normal, μ = 0, σ = 1, T = 1000, N = 1000 Gaussian random walks (lines 404–406, 700–705); AR(1) ϕ = 0.995 (line 834).
- SR distribution: Lo (2002) asymptotic N(SR, (1 + SR²/2q)/y) (eq. 3, lines 335–347); under the null SR = 0, "increasing q does not reduce the variance" (lines 430–431) — so daily vs monthly bars do not help MinBTL.
- E[max] uses the Gumbel/Fisher–Tippett limit, valid "for N sufficiently large" (line 1261). My check against exact integration: N = 2 → 0.52 vs 0.56 exact; N = 5 → 1.19 vs 1.16; N ≥ 20 within 0.04. Fine for N ≥ 10, wrong direction at N = 2.
- Compensation effects (Propositions 3 and 5): with a global constraint or AR(1) memory, IS optimisation is *harmful* OOS: "the more we optimize IS, the worse the OOS performance" (lines 800–802, p. 465) and "good backtest performance is an indicator of negative future results" (lines 963–964, p. 466). The authors say this is "present in the performance of most hedge fund strategies" (lines 880–881) without evidence.
- Stated as suspicion not finding: "We strongly suspect that such backtest overfitting is a large part of the reason why so many algorithmic or systematic hedge funds do not live up to the elevated expectations" (lines 1131–1135).
- Scope: a polemic in a mathematics society bulletin, peer-reviewed by the Notices (lines 1424–1426), not a finance journal.

### 2.4 Where it breaks for AMOS
- **Window length.** 3,300 daily bars = 13.1 years. With the paper's formula and E[max SR IS] = 1 threshold, N ≈ 3,800 independent trials (upper-bound form exp(y/2) ≈ 700). But the estate's hurdle is not SR = 1 gross; if the relevant threshold is a net SR of ~0.5, the same formula gives **N ≈ 17** independent configurations before E[max] reaches it. The MinBTL number is only as good as the hurdle you plug in — state which hurdle every time.
- **Independence.** A parameter grid of MA lengths is nearly perfectly correlated across neighbours; the paper tells you to use PCA to get N_eff and that the raw count is "quite conservative". The estate must record N_eff, not N, or the deflation over-penalises; but if trials span *families* (momentum, breakout, seasonality) they are closer to independent and the raw count applies.
- **Long-only / no shorting** removes the Side parameter (Example 6's {−1, 1}) and the contrarian half of any grid — halves N but does not change the mechanism.
- **Compensation effects are the live risk** for a daily estate with mean-reverting (constrained) return series: Props 3/5 say the best IS configuration is expected to be *worse* than a random one OOS. That is not "a found edge decays"; it is "the search itself selects for future losses". This is the strongest claim in the paper and the estate's "re-looking is the costliest look" is a weaker form of it.
- **Costs are absent.** Nothing in the paper is net of costs; the 11 bps question is not addressed.
- **Crypto's non-normality** is acknowledged as a reason the SR is "misleading" (lines 299–303) and handed to the PSR (fn 5, lines 1074–1078) — the paper offers nothing further.

### 2.5 Replications / critiques (web)
- Bailey, Borwein, López de Prado & Zhu (2017), "The Probability of Backtest Overfitting", J. Computational Finance 20(4) — the companion PBO/CSCV paper; https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf. Known limitations of CSCV: contiguous blocks treated as exchangeable (serial correlation and regime change bias the result); only the trials you *show it* enter the estimate; independent-trial assumption makes DSR conservative on correlated grids (summarised at https://github.com/CH4RL3I/backtest-overfitting and https://medium.com/balaena-quant-insights/the-probability-of-backtest-overfitting-pbo-9ba0ac7fb456).
- Harvey & Liu (2014), "Evaluating Trading Strategies" (paper 3 below) treats PBO as complementary and computes PBO = 0.45 on their 200 random strategies (ssrn-2474755 lines 428–432) — i.e. the two frameworks agree on the toy case.
- Harvey & Liu (2015), "Backtesting", J. Portfolio Management 42(1) — the multiple-testing (not hold-out) route to the same problem.
- I found no peer-reviewed refutation of Proposition 1 or MinBTL as mathematics; the critiques are about the independence assumption and about the companion PBO's CSCV, not this paper's formula.

### 2.6 What we should have used and did not
Propositions 3 and 5 (compensation effects) — the paper's own result that under memory the IS-best configuration is OOS-worst — and the PCA-based N_eff instruction attached to MinBTL. We used the headline number and dropped both qualifiers.

---

## 3. ssrn-2474755 — Harvey & Liu (2014), "Evaluating Trading Strategies"

### 3.1 Citation from the text
Campbell R. Harvey (Duke, NBER, Man Group) and Yan Liu (Duke, Texas A&M), *Evaluating Trading Strategies*, "Version: August 25, 2014. First posted to SSRN: July 31, 2014" (lines 3–12, 32). **No venue in the text.** Published as J. Portfolio Management 40(5), 108–118, 2014 (40th Anniversary issue), https://jpm.pm-research.com/content/40/5/108.abstract.

### 3.2 Attributions

**(a) "haircut Sharpe ratio: Sharpe ratios are overstated under multiple testing; the haircut gives what a single test would have produced" — first half ACCURATE, second half PARTLY ACCURATE (the direction is backwards).**
> "When it is known that many strategies and combinations of strategies have been tried, we need to adjust our evaluation method for these multiple tests. Sharpe Ratios and other statistics will be overstated." (lines 15–18, abstract)
The mechanism: multiply the p-value by M (Bonferroni) or apply Holm/BHY, convert the adjusted p to a t, convert that t to an SR:
> "the original p-value is 0.004 and when multiply by 200 the adjusted p-value is 0.80 and the corresponding t-statistic is 0.25 ... how large the Sharpe Ratio should be in order to generate a t-statistic of 0.25. The answer is 0.08." (lines 349–352, p. 11)
So the haircut SR is "the SR that would carry, under a single test, the evidential weight the observed SR carries under M tests" — not "what a single test would have produced". A single test would have produced 0.92; that is the problem.

**(b) "used to justify t ≥ 3 style hurdles as CLAIM hurdles, not screen hurdles" — NOT ADDRESSED by the paper; the paper recommends the opposite tool.**
The paper never mentions t ≥ 3 and never distinguishes claim from screen. Its hurdles are M-dependent: "the Bonferroni requires a statistic of at least 2.8 for 10 tests. For 1,000 tests, the statistic must exceed 4.1" (lines 213–214, p. 7); for 200 tests, 3.66 (line 337). And its recommendation is the *least* stringent method:
> "We believe the BHY approach is the most appropriate for evaluating trading strategies." (lines 285–286, p. 9)
> "Evaluating a trading strategy is not a mission to Mars." (line 216, p. 7)
The t ≥ 3 figure is Harvey-Liu-Zhu (2016, RFS) for *published factors*; attributing it to this paper is a mis-citation. The only sentence here that supports a raised hurdle is "Two sigma is no longer an appropriate benchmark for evaluating trading strategies" (lines 484–485).

**Numbers you cited:** none specific. Paper's numbers: SR 0.92 over 10 years → t = 2.91 (line 114; the text later says "2.92", line 338 — internal inconsistency); 200 random daily strategies, 15% vol, zero mean (lines 144–145); Bonferroni-adjusted SR 0.08, haircut 91% (line 354); Capital IQ 484 strategies, top three SR 0.83/0.37/0.67, BHY-adjusted 0.52/0.00/0.34, haircuts 37%/100%/49% (lines 378–385; the 100% is printed as "(0.42 – 0)/0.42" against an SR of 0.37 — a typo); Bonferroni haircuts 47%/100%/90% (fn 18); PBO = 0.45 on 16 partitions (fn 19).

### 3.3 Paper's own data, assumptions, limitations
- Data: (i) 200 *simulated* daily strategies, 10 years, 15% vol, zero mean, uncorrelated (lines 144–147, 360–361); (ii) S&P Capital IQ, 484 US equity strategies, monthly, 269 months for two groups and 113 for one (fn 17), **before costs** ("as such, the Sharpe Ratios will be overstated", line 377), assuming "there are no missing tests" (line 382).
- t = SR × √years (line 113) — IID assumption; the daily version is (μ/σ)√(252 × years) (fn 9).
- Stated limitations (lines 469–479): "the Sharpe Ratio is not appropriate because the distribution of the strategy returns is not Normal"; "our work focuses on individual strategies" and ignores portfolio contribution. Correlation among tests is *not* handled here — deferred to Harvey & Liu (2014b) (lines 361–363). BHY-vs-Holm leniency "depends on the specific distribution of p-values, especially when the number of tests M is small" (fn 16).
- The Type I/II claim — "When we increase the hurdle, we greatly reduce the Type I error at minimal cost to the Type II" (lines 298–299) — is supported only by a schematic (Exhibit 3), no calculation. Harvey & Liu themselves revisit this in "False (and Missed) Discoveries in Financial Economics" (JF 2020): "Evaluating current methods, we find that they lack power to detect outperforming managers" (abstract, https://arxiv.org/abs/2006.04269).
- OOS honesty: "with only 60 monthly observations in the OOS period, a true strategy will have a good chance to fail the OOS test" (lines 402–403).

### 3.4 Where it breaks for AMOS
- **The haircut needs M and the whole p-value vector.** Holm and BHY sort *all* tried strategies' p-values; a hunt that keeps only winners cannot compute them. The estate must log every trial's p-value, not just its count.
- **t = SR√T on daily crypto.** Fat tails and volatility clustering violate the IID step; the paper's own limitation 1. A block-bootstrap t (as in paper 1) is the honest substitute.
- **Small true edges.** With 13.1 years, t = 3 needs net SR ≈ 0.83 and t = 2 needs 0.55 (re-derived). If the estate's realistic net edges are SR 0.3–0.5, the "minimal Type II cost" claim is false in this setting — the hurdle sits inside the true-edge distribution, not beyond it.
- **Costs.** All numbers here are gross; the 11 bps question is not touched. The Capital IQ example is explicitly gross.
- **Portfolio of strategies.** Paper's own limitation 2: an uncorrelated SR-0.3 strategy may be worth more than a correlated SR-0.6 one; the haircut says nothing about this, which is the estate's bucket question.

### 3.5 Replications / critiques (web)
- Chen & Zimmermann (2020), "Publication Bias and the Cross-Section of Stock Returns", Rev. Asset Pricing Studies 10(2), 249–289, https://www.ssrn.com/abstract=3187703 — "Publication bias adjusted returns are only 12% smaller than in-sample returns"; among predictors that survive review "a low t-stat hurdle of 1.8 controls for multiple testing using statistics recommended by Harvey, Liu, and Zhu".
- Chen (2024), "Do t-Statistic Hurdles Need to be Raised?", arXiv 2204.10275v4, https://arxiv.org/abs/2204.10275 — "published t-stats are biased upward by at most 28% and ... the FDR for published predictors is at most 22%, with 95% confidence"; "t-hurdles that control the FDR at 5% range from 0 to 3.0 (90% C.I.)"; "most estimates in Harvey et al. (2016) and Chordia et al. (2020) assume that t-stat hurdles need to be raised".
- Jensen, Kelly & Pedersen (2023), "Is There a Replication Crisis in Finance?", J. Finance 78(5), 2465–2518, https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.13249 — Bayesian hierarchical model: most factors replicate, work OOS in 93 countries, and evidence is "strengthened (not weakened) by the large number of observed factors".
- Harvey & Liu (2020), "False (and Missed) Discoveries in Financial Economics", J. Finance 75(5), https://arxiv.org/abs/2006.04269 — the authors' own correction toward Type II.
These contest the *published-literature* version of the claim. They do not rescue a private hunt: Chen's point is that publication bias makes the hurdle unidentified — a hunt that logs every trial has no publication bias and *can* identify its FDR, which is the argument for logging, not for t ≥ 3.

### 3.6 What we should have used and did not
BHY over the full logged p-value vector (the paper's actual recommendation) in place of a fixed t ≥ 3; and the paper's two stated limitations — non-normal returns and portfolio contribution — which are exactly the crypto and bucket problems.

---

## 4. Presidential Address — Harvey (2017), "The Scientific Outlook in Financial Economics"

### 4.1 Citation from the text
Campbell R. Harvey, *Presidential Address: The Scientific Outlook in Financial Economics*, **The Journal of Finance, Vol. LXXII, No. 4, August 2017, pp. 1399–1440**, DOI 10.1111/jofi.12530 (lines 1–7, 44–45). Editor: Stefan Nagel.

### 4.2 Attributions

**(a) "unreported tests, no multiple-test adjustment, p-hacking → many published results will not hold" — ACCURATE.**
> "With the combination of unreported tests, lack of adjustment for multiple tests, and direct and indirect p-hacking, many of the results being published will fail to hold up in the future." (lines 10–12, abstract, p. 1399)

**(b) "minimum Bayes factor as an alternative to p-values" — PARTLY ACCURATE.** His word is "alternative" in the abstract ("I offer a simple alternative (the minimum Bayes factor)", line 16), but the proposal everywhere else is a *supplement* and a *screen*:
> "The minimum Bayes factor ... combined with prior odds provides a simple solution that can be reported alongside the usual p-value." (lines 27–29, Summary)
> "Alongside the usual test statistics, present Bayesianized p-values." (lines 1511–1512, p. 1434)
> "I argue that the MBF and SD-MBF be used in an initial step to screen out those effects that are highly unlikely to be true." (lines 1448–1449, p. 1432)
Formulas: MBF = exp(−Z²/2) (line 1033); SD-MBF = −e × p × ln(p) (line 1058); Bayesianized p = MBF × prior odds / (1 + MBF × prior odds) (lines 1107–1108). Thresholds (Table III, lines 1209–1218): for 5% posterior probability of the null, t = 2.43 (MBF) / 2.93 (SD-MBF) at even odds; 2.94 / 3.41 at 4:1 against; 3.43 / 3.86 at 19:1. Re-derived: matches.

**(c) "used to justify hypothesis-before-data and counting every trial" — ACCURATE, with one load-bearing caveat you dropped.**
> "Before looking at the data, establish a research framework that includes: economic foundation, hypotheses to be tested, data collection methods ... tests to be executed, statistical methods, plan for reporting results, and robustness checks." (lines 1473–1477, p. 1433)
> "Report all results, not just a selection of significant results." (lines 1492–1493)
> "Take priors into account. An effect that results from a theoretical prediction should be treated differently from an effect that arises from data mining." (lines 1503–1505)
The caveat: Harvey explicitly says a raised hurdle is **not** the answer and can make mining worse:
> "making a decision based on t > 3 is not sufficient either. In particular, raising the threshold for significance may have the unintended consequence of increasing the amount of data mining" (lines 84–87, p. 1400)
> "I fear that an unintended consequence of the paper's message is increased data mining in an effort to meet higher thresholds" (lines 1532–1534, p. 1434)
For a standing hunt with a fixed hurdle this is the central warning: the hunt mines until it crosses.

**Numbers you cited:** none specific. Paper's numbers: ticker-letter factor t = 3.23 from 3,160 long-short portfolios × 2 periods × 2 weights × 2 rebalances = 25,280 choices (lines 37, 57–60); false-discovery formula FDR = α / (π/(1−π)·β + α) (lines 774–776); Table I: at α = 0.05, power 1.0, 99:1 odds → 83% false positives (line 810); SD-MBF at t = 2.6 (p = 0.014) = 0.162 → 14% null at even odds (fn 19).

### 4.3 Paper's own data, assumptions, limitations
- Data: meta-analysis of published factor t-stats 1963–2012 from HLZ (2016) (Figures 1 and 6); Fanelli (2010, 2012) cross-discipline publication data; four published factors re-scored in Table IV. No new market data; the ticker exercise is a demonstration on CRSP.
- Stated limitations (Section VIII, lines 1397–1459): MBF "crucially depends on the frequentist p-value and therefore suffers from many of the same issues"; "we may 'reject the null' too often under the MBF ... too aggressive"; SD-MBF needs a prior "symmetric and descending around the null" (lines 1243–1250); two-sided tests assumed, one-sided changes MBF to exactly 1 when the sign contradicts the prior (fn 20); the decision is "not definitive ... This ambiguity is the price that we have to pay for not explicitly specifying the alternative" (lines 1445–1447). He has "no solution for this agency problem" (line 1553).
- Scope: the whole address is about *published academic research* and journal incentives (Sections I, III, IX.B). The transfer to an in-house hunt is by analogy — the hunt's unlogged trials are its file drawer.
- The MBF is a *bound* (the most the data can move you), not a Bayes factor — Harvey says so (lines 988–995); Bayarri et al. (2016) is cited for SD-MBF ≈ full Bayes factor "when p-values are low" (lines 1453–1455).

### 4.4 Where it breaks for AMOS
- **Prior odds are the input nobody supplied.** Table III needs π per hypothesis family. A grid-searched technical rule on a single crypto pair is a long shot (Harvey's own "A stretch" bucket is 2%); at 49:1 the SD-MBF t-threshold for 5% posterior null is 4.11. At π = 2%, α = 5%, power 0.8, the FDR formula gives 75% false discoveries (re-derived; Table I row). The estate's hurdle arithmetic has to start from a stated π, and R1 requires its basis.
- **Fixed hurdle + standing hunt = Harvey's feared outcome.** Lines 84–87 and 1532–1534 describe exactly a loop that keeps searching until t crosses a bar. Logging every trial (his recommendation) only helps if the *count* feeds the hurdle (paper 3) or the prior (this paper); counting alone does nothing.
- **"Theory-hacking" (lines 1505–1507).** A hunt that writes a mechanism story after a grid finds a winner is HARKing (lines 287–295); the estate's intake checklist must date-stamp the hypothesis before the first run or the prior is contaminated.
- **Daily bars / small universe.** Not addressed; the p-value machinery is frequency-agnostic. The relevant limitation is Harvey's own point 10: "with enough data, you can reject almost any null" (lines 468–470) — 3,300 daily bars can make an economically trivial edge "significant"; the address says report magnitude, not just t.
- **Costs, long-only, leverage:** not addressed at all.

### 4.5 Replications / critiques (web)
- Jensen, Kelly & Pedersen (2023), J. Finance 78(5) — directly contests the "many published results will fail to hold up" premise with a Bayesian hierarchical model and 93-country OOS; https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.13249. Note the irony: JKP is itself a Bayesian prior-based method, which is what Harvey asks for; it reaches the opposite verdict because its prior is estimated from the factor population rather than set as a long shot.
- Chen & Zimmermann (2020), RAPS 10(2) — bias-adjusted returns only 12% lower than in-sample; https://www.ssrn.com/abstract=3187703.
- Chen (2024), arXiv 2204.10275 — the hurdle is weakly identified under publication bias; FDR among published predictors ≤ 22%.
- Harvey, Liu & Zhu (2016), RFS 29(1) is the source of the t > 3 figure Harvey says here is "not sufficient either".
- The disagreement among HXZ (2020), JKP (2023) and CZ (2020) is attributed in the literature to "measurement choices rather than evidence of a corrupted literature" (summary via search; see the JKP replication code at https://github.com/bkelly-lab/ReplicationCrisis).
- I found no peer-reviewed critique of the MBF proposal itself in finance; the statistical lineage (Edwards–Lindman–Savage 1963; Berger–Sellke 1987; Bayarri–Berger 1998; Sellke–Bayarri–Berger 2001) and its known objection — the bound is attained only by a prior that puts all mass at the MLE, so it overstates evidence against the null — are acknowledged inside the paper (lines 988–995, 1419–1420).

### 4.6 What we should have used and did not
The Bayesianized p-value with a *stated, dated prior per hypothesis family* (Table III as the hurdle generator, not t ≥ 3), and the two sentences that a raised fixed threshold increases mining. We cited the paper for hypothesis-first and trial-counting — both correct — and used it to support the one policy it explicitly says is insufficient.

---

## Cross-paper notes for the owner

1. **Three of the four attributions are sourced to the wrong paper for the specific sentence.** SPA-power → Hansen (2005) / Hsu-Kuan (2005 JFEC), not the working paper; deflation formula → Bailey & LdP "Deflated Sharpe Ratio" (2014), not the Notices paper; t ≥ 3 → HLZ (2016), not Harvey-Liu (2014), and Harvey (2017) calls it insufficient.
2. **None of the four papers is net of realistic costs.** Hsu-Kuan use 5 bps one-way and call it an underestimate; the other three are gross or simulated. Nothing here speaks to 11 bps on crypto.
3. **None is long-only.** Hsu-Kuan's universe shorts; Bailey's Example 6 has a Side parameter; Harvey-Liu's strategies are long-short equity; Harvey's ticker factor is long-short.
4. **Two of them hand you a tool you did not use:** Bailey's compensation-effect propositions (IS-best is OOS-worst under memory) and Harvey's prior-odds hurdle table.
5. **The literature contradicting these papers (JKP 2023, Chen-Zimmermann 2020, Chen 2024) argues about the published cross-section, where the file drawer is unobservable.** A hunt that logs every trial does not have that problem, so the contradiction does not license a lower hurdle — it licenses an *identified* one, computed from the log (BHY over all trials, or Bayesianized p with a stated π).
