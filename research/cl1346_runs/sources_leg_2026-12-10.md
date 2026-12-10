# CL-1346 graded-sources leg, 2026-12-10 (research-leg agent for session A2; kept as returned, summarised by row)

PDF text extraction failed in this run for: Opdyke 2007, Bailey & Lopez de Prado 2012, BY 2001, Ledoit & Wolf 2008,
Ibragimov & Mueller 2010, Athreya 1987, Hall, Davison & Hinkley, Lahiri, Politis & Romano. NONE of these is used.
BY 2001 Theorem 1.3 is quoted in full text already at research/R-CL77-1-phase-end-bhy-reach-four-steps.md:157.

| # | Source | URL | Depth | Grade |
|---|---|---|---|---|
| 1 | Knijnenburg, Wessels, Reinders, Shmulevich (2009), Bioinformatics 25(12):i161-i168 | https://academic.oup.com/bioinformatics/article/25/12/i161/188104 | full text | A |
| 2 | Peschel, Boulesteix, von Mutius, Mueller (2026), permApprox, arXiv:2602.22975 | https://arxiv.org/html/2602.22975v1 | first half | E |
| 3 | Phipson & Smyth (2010), arXiv:1603.05766 | https://ar5iv.labs.arxiv.org/html/1603.05766 | full text | A |
| 4 | Barber & Samworth (2025), arXiv:2507.21465 | https://arxiv.org/html/2507.21465v1 | first 100k chars | E |
| 5 | Armstrong, arXiv:2209.13686v2 | https://arxiv.org/html/2209.13686v2 | primary | E |
| 6 | Shao & Zhou (2016), Bernoulli, DOI 10.3150/15-BEJ719 | https://ar5iv.labs.arxiv.org/html/1405.1218 | first 100k chars | A |
| 7 | Pav (2019), arXiv:1906.00573 | https://ar5iv.labs.arxiv.org/html/1906.00573 | primary | B (self-published; author of the free SharpeR package, nothing sold found) |
| 8 | Smerlak, arXiv:2302.08829v2 | https://arxiv.org/html/2302.08829v2 | primary | E |
| 9 | Ibragimov & Mueller (2010), JBES 28(4) | https://spiral.imperial.ac.uk/entities/publication/651db680-95fd-4163-b596-ae55ddef49aa | abstract-only, NOT USED | - |
| 10 | Ledoit & Wolf (2008), JEF 15:850-859 | https://ideas.repec.org/a/eee/empfin/v15y2008i5p850-859.html | abstract-only, NOT USED | - |
| 11 | Athreya (1987), Ann. Statist. 15(2) | https://projecteuclid.org/euclid.aos/1176350371 | NOT READ | - |

Verbatim quotes (as extracted by the fetch tool):
- Knijnenburg s1: *"the smallest achievable P-value is 1/N"*; s2.3.1: *"We propose to use the 250 most extreme permutation values as exceedances"*, *"There is a bias-variance trade-off in selecting the exceedances threshold."*; s3.1.2: *"For not too small P-values, such as from 10−3 to 10−5, about 5 to 10 times fewer permutations are necessary."*; s3.1.1: *"For values of N <250 the GPD approximation performs worse than the standard empirical approach."* Scope: iid permutation nulls, gene expression.
- Peschel s1: Knijnenburg's power transform *"changes the scale of the statistic and can distort inference"*; s6: GPD refinements *"frequently produced zero pp-values due to negative shape estimates"*; s4.2: *"quickly generates zeros even for moderate sample sizes"*.
- Phipson & Smyth s5: exact p is *"pu=(b+1)/(m+1)"*; s2: *"substituting unbiased estimators for exact pp-values often increases the type I error rate of the test."*; s3: *"it is highly likely that at least one null hypothesis will be rejected at any reasonable significance level"* (FWER, 50,000 tests).
- Shao & Zhou abstract: *"Cramér type moderate deviation theorems quantify the accuracy of the relative error of the normal approximation."*; intro: *"holds uniformly for 0≤x≤o(n^{1/6})"* (iid self-normalized sums, finite third moment).
- Pav s2.1: *"the "kurtosis factor", equal to one third the kurtosis of the marginals"*; s4.1.4: *"without the correction, the procedure is slightly anti-conservative"*, *"with the correction it is slightly conservative."* Scope: multivariate t5, n 1260, conventional alpha. ARGUES THE OTHER WAY at conventional alpha.
- Smerlak intro: *"Assuming returns with finite variance, its sampling distribution can be described with standard asymptotic theory"*; s II.3: *"asymptotic theory provides a good approximation of the distribution of Sharpe ratios"* (bulk only). ARGUES THE OTHER WAY.
- Barber & Samworth eq.(1): *"pᵢ is superuniform for any true null"*.
- Armstrong s1: *"the Benjamini and Hochberg (1995) procedure does not in general have FDR control with fixed m"* (p's valid only on average).

Gaps: no source measures PSR or bootstrap tail accuracy near 1e-4 at kurtosis 30-100, n 250-2000. Unsourced: BY FDR scaling by c when P(p<=t) <= c t.
