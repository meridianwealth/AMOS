# R-CL1569-1: the fabric's tail linkage 0.85 is applied to patch baskets where no link reaches it (F359 / CL-1569). The four steps

Session A14, worktree wt-A14, cluster F359-FABRIC-TAXONOMY-LINKAGE-SCOPE (handed by amos-assistant 2026-12-23). The row carries ruling YES: `FABRIC_TAIL_LINKAGE` is an a-priori figure in a decision path (the taxonomy cut and P-R15's effective patch count), and moving it is Hussain's call. This note brings that ruling to him READY. Nothing is built before he rules.

**Four-step: step 2 of 4**

Ruling asked here:
- **R-CL1569-1**: what may the fabric's return taxonomy and P-R15's effective patch count be cut with on PATCH baskets, now that the stated linkage 0.85 cuts nothing?

Measured at HEAD d005f975 of this worktree, read-only, on the live tree's cache (C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache) and its universe `data/prospecting/universe_u-2026-12-23.json` (sha256 prefix 5ca66cc51635acb5). Driver: `research/data/R-CL1569/step1.py` (seed 20261223, chosen a priori as the run date). Record: `research/data/R-CL1569/step1_2026-12-23.txt` (sha256 prefix fda4ad223e2dabbb). The row's own measurement is `research/data/R-LINKAGE/measure_2026-12-23.txt`.

## Route (R4, with file and quote)

The claim: `adaptive_apex/prospecting/taxonomy.py` cuts every patch into its own bloc. The quote, line 38-43: *"Tail linkage for patch blocs — a priori 0.85, grade E: the estimator's own measurement shows tail correlation runs roughly double the full-sample figure on this universe, so the 0.70 full-sample linkage maps to ~0.85 in the tail."*

- Step 1 (our own data): the row's measurement. 48 patch baskets, 936 measured tail pairs, max 0.787, so 0.85 joins nothing.
- Step 2 (the docstring): the module is FOR *"the winner's curse P-R15 exists to control"* and P-R20's drift. A cut with no blocs serves neither.
- Step 3 (the provenance AND ITS SCOPE) answers. The "roughly double" figure is `research/tail_correlation.py`'s measurement on five ETFs: *"mean pairwise full-sample rho = 0.246 against a mean pairwise lower-tail rho of 0.452"*. That is a MEAN over mostly low correlations. The same docstring's per-pair table shows the opposite at the top: *"EFA SPY +0.886 +0.857 -0.029"* and *"SPY VNQ +0.750 +0.674 -0.076"*. So the mapping "0.70 full maps to ~0.85 tail" was out of its own scope at the source, before it was carried from instruments to patch baskets. Clause (c): grade E explains why no measurement backs the figure. It places no bound on how wrong it is.
- Step 4 (who consumes): `scripts/run_prospecting.py` prints `effective_patch_count` and `record_version` writes `taxonomy_history.jsonl` with `linkage_above_every_link`. *"Nothing decides on the history yet (CL-1408's question)."* So today the harm is a vacuous record, not a wrong decision. Once CL-1408's learners feed P-R15, every patch would read as an independent chance.
- Step 5 (the store): `data/prospecting/taxonomy_history.jsonl` is absent on the live tree (the adopted release predates the wiring 2a1879a4). There is no recorded cut to compare.

There is a second finding at step 4. P-R15 says (fabric contract C-L5, `research/R-FABRIC-CONTRACT-2026-12-10.md` line 136): *"compute the effective patch count by reusing the creation loop's clustering ("no fourth copy")"*. The creation loop's clustering is `research/trial_clustering.cluster_trials`, whose default is `method="ONC"` (*"R-CL-18's pre-registered default"*). The taxonomy calls `tail_clusters` instead, the ruled FALLBACK (`"hierarchical"`), and that fallback is the only path that needs a linkage. Clause (a): the contract and the code disagree on WHICH estimator is reused, and that disagreement is part of the finding.

## Differential

- (i) **The figure is wrong:** 0.85 is too high for patch baskets, and a lower figure would cut correctly.
- (ii) **The estimator cannot carry any fixed figure on this data:** a single-linkage threshold over 936 noisy pairs either joins nothing or chains, so no number is honest.
- (iii) **The wrong estimator was reused:** P-R15 points at the creation loop's ONC, which needs no linkage.
- (iv) **The clock:** cross-market baskets close at different hours, so daily correlation is attenuated and the cut is low for a reason that is not the threshold.

Step 1 separates them. (i) fails: 0.70 and 0.60 do not cut stably (1.2, O1 and O2). (iii) fails on its own terms: ONC splits pure noise into 26 blocs (1.2, O3). (iv) is real but small: weekly joins lift the cross-region mean from 0.219 to 0.258 (1.1). (ii) stands, and the measurements show why: the tail estimator itself reads a Gaussian 0.70 as 0.47 (1.1).

## Gap

Missing: a way to count the independent patches that (a) is honest about the noise band of the estimator it reads, and (b) does not rest on a threshold calibrated on another object.

What the system does today in its absence: it cuts at 0.85, every patch is its own bloc, `effective_patch_count` equals the patch count, and the drift record can never record a bloc. The record says so (`linkage_above_every_link`). Nothing decides on it yet.

## Classification

Drill step 6: a NEW NUMBER in a decision path (P-R15's winner's-curse denominator once CL-1408 feeds it, and the P-R20 drift record). **STOP. Ruling YES.** Retiring the figure for another estimator also re-reads P-R15's "reuse the creation loop's clustering", which is a ruled contract. That too is his. Nothing is built before the ruling.

## Pre-mortem

Assume the fix failed a month from now. Why?
1. A lower linkage chained half the universe into one bloc on a noise link. The effective count then fell to a handful, and the winner's-curse denominator shrank, which is the anti-conservative direction.
2. The count moved tick to tick on sampling noise alone. The drift record filled with "moved" rows that were not drift.
3. The chosen estimator differed from the creation loop's. Two "effective N" figures then diverged, and nobody could say which one P-R15 meant.
4. A linkage was re-derived each tick from the data's own quantile. It then always cut, so it could never say "these patches are independent", which is the vacuity of the other sign.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show

**The tail estimator attenuates high correlations.** Tail vs full-sample on the 936 measured patch pairs, by full-sample bin (M1):

| full-sample bin | pairs | mean full | mean tail | tail / full |
|---|---|---|---|---|
| 0.0-0.1 | 139 | 0.045 | 0.215 | 4.79 |
| 0.2-0.3 | 191 | 0.254 | 0.345 | 1.36 |
| 0.4-0.5 | 121 | 0.445 | 0.479 | 1.08 |
| 0.5-0.6 | 66 | 0.550 | 0.536 | 0.97 |
| 0.6-0.7 | 17 | 0.643 | 0.619 | 0.96 |
| 0.7-0.8 | 8 | 0.732 | 0.642 | 0.88 |

"Roughly double" is true only near zero. Above 0.5 the tail reads LOWER than the full sample, so an equivalent of full-sample 0.70 is about 0.64 in the tail on our baskets, not 0.85.

**The same holds on a synthetic pair of known correlation** (M2, 9,000 dated days, five draws each):

| true rho | Gaussian tail mean | Student-t(4) tail mean |
|---|---|---|
| 0.5 | 0.275 | 0.513 |
| 0.7 | 0.469 | 0.598 |
| 0.9 | 0.725 | 0.810 |

A joint-exceedance correlation is a correlation on a truncated sample, which is biased toward zero for a Gaussian pair. Fat tails lift it, which is the Longin-Solnik effect the module cites, but not to the full-sample level. Even a t(4) pair at 0.9 reads 0.81 < 0.85. **On this estimator, 0.85 is reachable only by a pair whose true correlation is above about 0.9.**

**The noise band is wide** (M3). With each basket's dates shuffled (marginals kept, dependence broken), three draws: tail correlation over about 720 measured pairs has p50 near 0, p99 0.31-0.33, and **max 0.38, 0.57 and 0.58**. A single-linkage cut below about 0.6 can join two patches on noise alone.

**The clock** (M4): same-region pairs (155) average 0.404 daily and 0.412 weekly. Cross-region pairs (973) average 0.219 daily and 0.258 weekly. Asynchronous closes attenuate cross-region daily correlation by about 0.04 on average. That is real but small next to the threshold question.

**The estimators disagree by an order of magnitude** on the same 48 baskets (M5, M6):

| estimator | effective patches of 48 |
|---|---|
| tail single-linkage at 0.85 (today) | 48 |
| tail single-linkage at 0.70 | 39 |
| tail single-linkage at 0.60 | 21 |
| ONC on tail correlation (creation loop default) | 2 |
| Kish design effect, mean tail rho 0.363 | 2.7 |
| participation ratio, tail matrix (not PSD: min eigenvalue -0.711) | 6.86 |
| participation ratio, full-sample matrix (PSD, min eigenvalue 0.151) | 9.40 |
| participation ratio, shuffled null tail matrix | 36.11 |

### 1.2 The options, each broken alone

Stability is read on two calendar halves cut at one date for every basket (2011-05-11, the median of all basket dates): the number of patches whose bloc-mates are the same in both halves.

- **O0, keep 0.85 (today).** 48 blocs, stable 41/44 because it groups nothing. Broken: vacuous. It can never record a bloc and it credits 48 independent chances where every other estimator reads 2 to 39. Its provenance is out of scope at the source (Route, step 3).
- **O1, 0.70 in the tail (the shortlist's full-sample figure, reused).** 39 blocs, one chain of 9: CA unclassified, EU energy, UK energy, US defense, US discretionary, US energy, US industrials, US materials, US unclassified. Halves 41 vs 23 blocs, stable 16/44. Broken: unstable, and `tail_clusters`'s own docstring refuses this reuse (*"silently reusing 0.70 would apply a threshold calibrated for one distribution to another"*).
- **O2, a measured equivalent (about 0.60 to 0.64 from 1.1).** At 0.60: 21 blocs, one chain of 24. Halves 29 vs 7 blocs, stable 6/44. Broken: the threshold sits inside the noise band's max (0.57-0.58), and single linkage chains through it.
- **O3, ONC (P-R15's literal "the creation loop's clustering").** 2 blocs (32 and 16), halves 2 and 2, stable 0/44. On the shuffled null it returns **26 blocs, the largest of 3**, from data with no dependence at all. Broken: it imposes structure on noise, and its split of the real data does not survive a change of period.
- **O4, a count with no threshold: the participation ratio of the correlation spectrum** (`research/family_collinearity.participation_ratio`, the estate's one eigenspectrum, CL-18). Full-sample matrix 9.40, tail matrix 6.86, halves 9.15 and 4.65 on the tail matrix, null 36.11. Broken in part: the tail matrix is assembled pairwise and is not positive semi-definite (min eigenvalue -0.711), so its spectrum is not a spectrum of any joint distribution. The full-sample matrix is PSD. PR is a COUNT, not a partition, so it serves P-R15's denominator and cannot serve P-R20's drift record, which needs blocs.
- **O5, keep the cut and record it as "not cut" when the linkage is above every link.** That is today's `linkage_above_every_link` flag, made to block the count rather than merely annotate it. It leaves P-R15 with no denominator. That is honest but empty.

### 1.3 What step 1 leaves standing

No fixed single-linkage threshold is both outside the noise band and below the strongest real link. The noise max reaches 0.58, the real max is 0.787, the real chain forms at 0.70, and the halves disagree at every level that groups anything. ONC finds structure in noise. The one estimator with no threshold, PR, is stable in sign (far below its null 36) and differs between halves by a factor of two on the tail matrix.

The question that step 2 has to answer from sources: is there a published route to an effective count for correlated series that is (a) threshold-free or noise-calibrated, and (b) separate from the PARTITION that P-R20's drift record needs?

## 2. Step 2: sources at the breaks, fetched and quoted

Each source was fetched to the job scratchpad and read in full. Each is cited by URL and the sha256 prefix of the bytes read. The texts are not committed. Grades are on addendum 411's scale.

| source | what it is | grade | bytes read |
|---|---|---|---|
| Boyer, Gibson & Loretan, "Pitfalls in tests for changes in correlations", Fed IFDP 597 (1997, rev. 1999), https://www.federalreserve.gov/pubs/ifdp/1997/597/ifdp597.pdf | a theorem with proof (App. A), tables, an FX illustration | **B**: an unrefereed discussion paper; sells nothing (central-bank staff); its Theorem 1 is reproduced by step 1's M2 | f70113bb0713bf72 |
| Nyholt, "A simple correction for multiple testing for SNPs in linkage disequilibrium with each other", Am J Hum Genet 74:765-769 (2004), https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1181954/ | eigenvalue-variance effective number, checked against 50,000 permutations | **A**: peer-reviewed; replicated on the same eigenvalues by Li & Ji (2005) Table 1 | 35dc41071d42f1e9 |
| Li & Ji, "Adjusting multiple testing in multilocus analyses using the eigenvalues of a correlation matrix", Heredity 95:221-227 (2005), https://www.nature.com/articles/6800717 | a corrected effective number, checked against permutation | **A**: peer-reviewed, permutation-validated. **Argues the other way** against Nyholt/Cheverud | 1ec24051a80d7551 |
| Higham, "Computing the nearest correlation matrix: a problem from finance", IMA J Numer Anal 22:329-343 (2002); preprint MIMS EPrint 2006.70, https://eprints.maths.manchester.ac.uk/232/1/paper3.pdf | why a pairwise-built matrix is not a correlation matrix, and the repair | **A**: peer-reviewed, with proofs | 65f31d5557693fb7 |
| Longin & Solnik, "Extreme correlation of international equity markets", J Finance 56 (2001) | the tail-correlation asymmetry `tail_correlation.py` cites | **NOT USED**: not read in full this session | — |
| López de Prado & Lewis, "Detection of false investment strategies using unsupervised learning methods", Quantitative Finance 19 (2019) | ONC, the creation loop's default | **NOT USED**: full text not obtained (asked of amos-assistant). ONC's behaviour is measured on our stores in step 1 instead | — |
| Burns, Engle & Mezrich, "Correlations and volatilities of asynchronous data", J Derivatives (1998) | cross-market clock attenuation | **NOT USED**: paywalled, not read. The clock effect is measured in step 1 (M4) | — |

**Boyer, Gibson & Loretan, against O0 and O2 (a linkage read off the tail estimator).** Their Theorem 1: for a bivariate normal pair, the correlation conditional on `x` lying in a set A is *"ρ_A = ρ (ρ² + (1 − ρ²) Var(x)/Var(x | x ∈ A))^(−1/2)"*, so |ρ_A| is below |ρ| whenever the conditioning set narrows x's variance. Their Table 1 puts a true 0.95 at **.781** conditional on x in its lowest decile, and a true 0.50 at **.231**. Their conclusion: *"This result is a direct consequence of the (implicit) selection bias that occurs when a sample is split according to the realized or observed values alone."* Footnote 3 states that they do not treat the JOINT event (both legs below), which is the one our estimator uses. Step 1's M2 measured that case: a Gaussian 0.70 reads 0.47 and a 0.9 reads 0.725. **What this does to the options:** a tail figure is not on the full-sample scale, and no fixed mapping between the two exists without a model of the joint distribution. The 0.85's derivation ("0.70 full maps to ~0.85 tail") assumed such a mapping, and the theorem gives it the opposite sign for any ρ that would matter. This is the analytic reason behind step 1's finding.

**Nyholt (2004), toward O4 (a count without a threshold).** *"if no correlation exists among variables, all of the λs will be equal to one, and the set of λs will have no variance"*. Hence *"the ratio of observed eigenvalue variance, Var(λobs), to its maximum (M) gives the proportional reduction in the number of variables in a set"*. Checked against 50,000 permutations: *"the Meff-Šidák rate, although slightly conservative in the presence of higher order intermarker LD (i.e., very strong LD across >2 SNPs) provides a good approximation to the permuted rate."* (Keavney data: thresholds .005 Šidák, .011 Meff, .015 permutation.) **This is a published effective number of independent CHANCES for multiplicity control.** It is the object P-R15's winner's-curse denominator names, and it needs no linkage.

**Li & Ji (2005), arguing against Nyholt on our shape of data.** *"our experience suggests that Cheverud's (2001) estimate of Meff is overly large, especially when there are a substantial number of moderately correlated tests."* Their Equation 5 counts each eigenvalue's integral part as whole tests and its fractional part as a partial test. Checked against permutation, it held the error rate where Equation 1 (Nyholt's) did not in multilocus data. Our baskets are exactly that shape: 936 pairs, median tail 0.366, most in 0.1-0.5. **What it does to O4:** the choice of formula is not neutral. The two disagree by about 40% on our matrix (below).

**Higham (2002), against O4 on the tail matrix.** *"One way to deal with this problem is to compute the sample correlations of pairs of stocks using data drawn only from the days on which both stocks have data available. The resulting matrix of correlations will be only an approximate correlation matrix, because it has been built from inconsistent data sets."* That is exactly how `tail_correlations` builds its pairs (pairwise-aligned days, and a different joint-exceedance subset per pair). Higham's remedy is the nearest correlation matrix by Dykstra-corrected alternating projections (his Algorithm 3.3). **What it does to O4:** a spectrum read off the raw pairwise matrix is not a spectrum of any joint distribution. On the tail matrix it is badly so (3 to 4 negative eigenvalues, min −0.71 to −0.86). On the full-sample matrix it is mild (min +0.151 on all dates; one negative, −0.307, in the first calendar half).

### 2.1 What the sources' formulas read on our matrices

Driver `research/data/R-CL1569/step2.py`, record `research/data/R-CL1569/step2_2026-12-23.txt` (sha256 prefix 764ac8293082a28f). Same baskets, same calendar halves (cut 2011-05-11), the shuffled null at seed 20261223.

| matrix | PR (CL-18) | Nyholt | Li & Ji | negative eigenvalues |
|---|---|---|---|---|
| full-sample, all dates | 9.40 | 43.90 | 32.00 | 0 |
| full-sample, half 1 / half 2 | 8.97 / 7.62 | 40.10 / 42.70 | 30.61 / 29.00 | 1 / 0 |
| tail, all dates | 6.86 | 42.00 | 31.23 | 3 |
| tail, half 1 / half 2 | 9.15 / 4.65 | 40.19 / 38.68 | 31.61 / 26.44 | 3 / 4 |
| full-sample, shuffled null | 47.69 | 47.99 | 48.00 | 0 |
| tail, shuffled null | 35.35 | 47.64 | 46.94 | 3 |

What it says:
- On the null, the full-sample matrix gives every formula its right answer, about 48. The tail matrix's PR drops to 35 on pure noise, so **the tail matrix carries its own noise floor into any count read off it**.
- PR answers a different question from the multiplicity formulas: CL-18 uses it for *"how many directions matter"*, and it reads 9.4. The two published multiplicity formulas read 32 (Li & Ji) and 44 (Nyholt). Li & Ji's argument applies to our shape.
- The full-sample Li & Ji count is stable across halves (30.6, 29.0). The tail-matrix PR is not (9.15, 4.65).

### 2.2 What step 2 does to the step-1 options

- **O0 (0.85)** is refuted analytically, not only measured: Boyer et al. show the tail figure sits below the full-sample one for any ρ that matters, so the "~double" mapping cannot hold where the threshold lives.
- **O1, O2 (a lower fixed linkage)**: no source supplies a mapping from full-sample to tail at the top. A number chosen between the noise max (0.58) and the real max (0.787) would be grade E with a measured instability (step 1).
- **O3 (ONC)**: no full text read, so nothing in the literature rescues it. On our stores it splits noise into 26 blocs.
- **O4 (a spectral count)**: supported for P-R15's denominator by two A sources, on the FULL-SAMPLE matrix (PSD, null-unbiased). The formula is contested (Li & Ji against Nyholt), and the transfer from SNP tests to patch baskets is out of the sources' scope (R4 step 3). The tail matrix needs Higham's repair before any spectrum is read, and even then its null floor is about 35 of 48.
- **P-R20's drift record needs a PARTITION, not a count**, and no source read here supplies one that is stable on our data. Step 3 has to keep the two apart.
