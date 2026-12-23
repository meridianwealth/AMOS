# R-CL1569-1: the fabric's tail linkage 0.85 is applied to patch baskets where no link reaches it (F359 / CL-1569). The four steps

Session A14, worktree wt-A14, cluster F359-FABRIC-TAXONOMY-LINKAGE-SCOPE (handed by amos-assistant 2026-12-23). The row carries ruling YES: `FABRIC_TAIL_LINKAGE` is an a-priori figure in a decision path (the taxonomy cut and P-R15's effective patch count), and moving it is Hussain's call. This note brings that ruling to him READY. Nothing is built before he rules.

**Four-step: step 3 of 4**

**BOTH STEP-4 GATES ARE VOID** (sections 5 and 7: the RED plant was mis-derived twice, and no third amendment was made). Nothing below is a gated recommendation. Section 8 is the ask as it stands, routed by amos-assistant as a design question flagged "gates VOID".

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

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

The one constant serves TWO uses, and steps 1 and 2 separate them:
- **P-R15's COUNT** (the winner's-curse denominator: how many independent chances the fabric holds). A threshold-free spectral count answers it, and two A sources support it. Today it is read as "number of blocs".
- **P-R20's PARTITION** (which patches move together, so drift is a recorded version change). It needs blocs. No source read supplies a stable partition on our data, and every threshold cut measured in step 1 is either vacuous or unstable.

Today `effective_patch_count(snapshot)` couples the two: the count IS the number of blocs. That coupling is why a vacuous partition makes a vacuous count.

### 3.2 The refined options

**For the count (P-R15):**
- **C0**: blocs at 0.85, today. Always 48 on our data.
- **C1 Li & Ji on the full-sample matrix**, repaired to the nearest correlation matrix (Higham's Algorithm 3.3) where it is not PSD. Reads 32.0 on our data, with halves 30.6 and 29.0, and the null 48.0. Threshold-free.
- **C2 Li & Ji on the TAIL matrix**, Higham-repaired. Reads 31.2 on our data (before repair), with halves 31.6 and 26.4, and the null 46.9. It keeps R-CL-17's downside measure.
- **C3 Nyholt on the full-sample matrix**, repaired. Reads 43.9. Li & Ji argue it overcounts on this shape.
- **C4 PR (CL-18's `participation_ratio`)** on the full-sample matrix. Reads 9.4. It answers "directions", not "chances". It is carried as the comparison because it is the estate's existing figure.
- **C5 ONC blocs** (P-R15's literal "the creation loop's clustering"). Reads 2, and 26 on pure noise.

**For the partition (P-R20):**
- **P0**: keep the tail cut at 0.85 with its `linkage_above_every_link` flag. That is honest that it groups nothing.
- **P1**: full-sample single linkage at 0.70 through `compliance/shortlist.clusters`, the existing module. It applies the figure on the scale it was chosen on (*"0.70 is the point at which a pair shares about half its variance"*). It was not measured in step 1. The gate measures it.
- **P2**: ONC's partition.
- **P3**: the tail cut at 0.70. Step 1 measured it unstable (16/44); it is carried as the measured comparison.

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout.** No holdout decides anything here. The measured matrix was read in steps 1 and 2, so in the gate it is a calibration world, not a test. The decision rests on planted worlds with known truth (4.1).
- **Hindsight labels.** The real data has no labels. Truth in the gate is planted, and the true effective count is computed from the planted correlation (the max-statistic false-positive rate inverted through Šidák, the way Nyholt and Li & Ji validate against permutation). It is never read off an estimator.
- **Small N per cell.** 48 patches. The true count comes from ~~20,000~~ 200,000 multivariate-normal draws per world *(corrected 2026-12-23 after V1: the gate's TRUTH_DRAWS and section 4.2 say 200,000)*, and each estimator from 8 sampled histories per world per seed. Both are stated, and the spread is printed beside every median.
- **Uncounted trials.** Every option above is scored and printed, including C4, C5, P2 and P3, which are not expected to win. Nothing is dropped after seeing results.
- **Cost differences.** No trading cost. Compute is a 48x48 eigensolve and a projection loop per tick, against today's 1,128-pair tail scan.
- **A settled ruling it re-opens.** (a) **R-CL-17** rules clustering on DOWNSIDE correlation. C1, C3, C4 and P1 read the full sample and re-open it for this use; C2 does not. (b) **P-R15's** *"reusing the creation loop's clustering ("no fourth copy")"*: any spectral count (C1 to C4) departs from that wording, and C5 is its literal reading. Both are named for Hussain. Neither is resolved here.
- **An existing module it duplicates.** The eigensolve and PR are `research/family_collinearity.py` (reused, not copied). P1 is `compliance/shortlist.clusters`. The Li & Ji and Nyholt formulas and the nearest-correlation repair do not exist in the estate (inventory `--check` for "nearest correlation", "semidefinite", "Higham", "Meff": no module). They would be added beside `participation_ratio` in `family_collinearity.py`, the one eigenspectrum home, not as a fourth copy.

### 3.4 The recommendation

**Recommended: decouple the count from the partition.**
1. **P-R15's effective patch count = Li & Ji's effective number on the Higham-repaired TAIL matrix (C2)**, with C1 (full-sample) as the fallback if C2 fails the gate. The tail version is preferred because it keeps R-CL-17's downside measure and needs no linkage. Li & Ji is preferred to Nyholt because our matrix is the "substantial number of moderately correlated tests" case on which they show Nyholt overcounts. The shuffled-null count is printed beside the figure every tick, so a count near the null reads as "no structure found", not as "48 independent chances proven".
2. **P-R20's partition: adopt P1 (full-sample 0.70 via `shortlist.clusters`) only if the gate finds it recovers planted blocs AND returns singletons on independent patches.** Otherwise keep P0 (0.85 with its flag), with the constant's derivation struck and the flag read as "no partition", since a partition that cannot be made honest is dropped (addendum 411).
3. **`FABRIC_TAIL_LINKAGE`'s comment is corrected either way**: its "~double" derivation is out of scope at the source (Route, step 3; Boyer et al. Theorem 1).

Reason: the count is what a decision will read (P-R15, once CL-1408's learners feed it), and a threshold-free count with a null beside it removes the new-number problem from that path entirely. The partition only feeds a record, so it can wait for an estimator that passes. **This is a recommendation, not a ruling.** C2 vs C1 is R-CL-17's question, and replacing "reuse the creation loop's clustering" with a spectral count re-reads P-R15. Both are Hussain's. Step 4 tests the recommendation against its alternatives before it reaches him.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1569_patch_count.py` exists)

**Simulation leg:** scripts/mc_cl1569_patch_count.py

The recommendation moves what a figure is computed FROM (P-R15's count) and may move a threshold's scale (P-R20's partition). So step 4 is a sampled simulation with planted truth, a fixed seed and a fresh one.

### 4.1 The worlds

M = 48 patches, as on the live universe. Each world is a planted correlation matrix Σ. Daily returns are a common-mixing multivariate Student t with 4 degrees of freedom (z = L g · sqrt(4 / χ²₄), L the Cholesky factor of Σ, scale 0.01), so the correlation is Σ and the tails are fat, as in M2. Each history is n = 2,600 dated weekdays (the shortest live basket measured is 2,630). **Ragged:** patches 36 to 47 start at day 1,300, as the crypto patches start late on the live tree, so pairwise matrices are built on inconsistent date sets (Higham's case).

| world | Σ | partition truth |
|---|---|---|
| W-IND | identity | 48 singletons |
| W-B4 | 4 blocs of 12, within 0.60, between 0.10 | the 4 blocs |
| W-B12 | 12 blocs of 4, within 0.80, between 0.15 | the 12 blocs |
| W-B24 | 24 blocs of 2, within 0.70, between 0.20 | the 24 pairs |
| W-FAC | equicorrelation 0.30 | none (not scored for partition) |
| W-OURS | the live full-sample basket matrix (step 2), Higham-repaired | none (not scored for partition) |

R1 basis for the within and between values: **chosen a priori** to span what step 1 measured on the live baskets (pair median 0.23 full-sample and 0.37 tail, max 0.79), from a loose bloc (0.60) to a tight one (0.80). W-OURS is calibration and not a holdout (3.3).

### 4.2 The truth

The true effective count of a world is computed from Σ alone, never from an estimator. It is the number of independent tests that gives the same family-wise false-positive rate as the 48 correlated ones, which is how Nyholt and Li & Ji validate against permutation.

Draw Z ~ N(0, Σ) 200,000 times (seed of the run). FWER = P(max_i Z_i > z_(1−α_p)), with α_p = 0.05/48 one-sided. Then M_true = ln(1 − FWER) / ln(1 − α_p).

R1 basis for α_p: **chosen a priori** as the Bonferroni level for 48 patches, the level at which a winner's-curse correction operates on this universe.

### 4.3 The estimators under test

On each sampled history, through the estate's own code where it exists:
- **C0**: `len(tail_correlation.tail_clusters(series, linkage=0.85))`, as `taxonomy.cut_return_taxonomy` cuts today.
- **C1**: Li & Ji on the nearest correlation matrix to the pairwise FULL-SAMPLE matrix.
- **C2**: Li & Ji on the nearest correlation matrix to the pairwise TAIL matrix (`tail_correlations`; an unmeasured pair = 0, R-CL-25).
- **C3**: Nyholt on the same repaired full-sample matrix as C1.
- **C4**: `family_collinearity.participation_ratio` on the same repaired full-sample matrix.
- **C5**: `len(trial_clustering.cluster_trials(series).clusters)` (ONC, the creation loop's default).

The partitions:
- **P0**: `tail_clusters` at 0.85.
- **P1**: `compliance.shortlist.clusters` at its default 0.70 (full-sample).
- **P2**: `cluster_trials(series).clusters` (ONC).
- **P3**: `tail_clusters` at 0.70.

The nearest correlation matrix is Higham's Algorithm 3.3 (Dykstra-corrected alternating projections, W = I), held in the gate only. Stop at a relative change of 1e-9 or 1,000 iterations, whichever comes first. A matrix already PSD with unit diagonal is returned unchanged.

Li & Ji: Σ_i [I(|λ_i| ≥ 1) + (|λ_i| − floor(|λ_i|))]. Nyholt: 1 + (M − 1)(1 − Var(λ)/M), with the sample variance of the eigenvalues.

### 4.4 Seeds and draws

8 sampled histories per world per seed. Seed 20261223 (fixed; the run date, chosen a priori) and a FRESH seed drawn from `secrets.randbits(32)` at run time and printed. Both are run in the one invocation.

### 4.5 The decision rule (fixed now)

The count error of an estimator on a world is the median over its 8 draws of |ln(estimate / M_true)|.
- **D1, count passes:** the count error is ≤ ln 1.5 on EVERY world, on BOTH seeds. R1 basis: **chosen a priori**. Nyholt's own validation calls a per-test threshold of .011 against permutation's .015 (a factor of about 1.4) *"a good approximation"*, and 1.5 admits that much and no more.
- **D2, which count:** RECOMMEND C2 if it passes D1. Otherwise RECOMMEND C1 if it passes. Otherwise report every estimator that passes and recommend none of them as ruled-ready: the count stays at C0 with its flag, and the finding goes to Hussain as "no honest count yet".
- **D3, partition:** P1 passes if, on both seeds, the median share of patches whose estimated bloc-mates equal the planted ones is **≥ 0.9 on W-IND** and **≥ 0.8 on each of W-B4, W-B12 and W-B24**. R1 basis: **chosen a priori**. A partition wrong on more than one patch in five cannot carry a drift record whose unit is a patch moving, and on independence it must leave nine in ten alone.
- **D4, which partition:** RECOMMEND P1 if it passes D3. Otherwise P0 stays, with its flag read as "no partition". P2 and P3 are scored and reported, and are not candidates (step 1 broke both).
- **Gate self-checks (the plants; the run is VOID if any fails):**
  - RED: C0 must FAIL D1 on W-B12, or the scorer cannot see the defect this row names.
  - GREEN twin: C0 must have count error ≤ ln 1.5 on W-IND, the one world where 48 is the truth.
  - An ORACLE returning M_true must pass D1.
  - A CONSTANT 2 must fail D1.

**Reported, not gated:** every estimator on the live baskets (the step-1 inputs, read-only), and the P1 partition on the live baskets with its largest bloc.

### 4.6 What is NOT claimed

- That M_true by this definition is the only right denominator for P-R15. It is the multiplicity definition the two A sources validate against, chosen here and put to Hussain with the rest.
- That a planted world with fixed blocs resembles the live fabric beyond the measured range it was drawn to span.
- Anything about the creation loop's own use of ONC on TRIALS. Step 1's 26-blocs-on-noise reading is on patch baskets of 2,600 to 11,000 days. Whether it holds for trial series is a separate routing (R4), outside this row.

## 5. Step 4 results, against the pre-registration at 692650c31 (gate alone at 40c930f61, corrected alone at bab6e4b2f): VOID

Record: `research/data/R-CL1569/gate_2026-12-23.txt` (sha256 prefix 855c6ab11628fb67). Fixed seed 20261223, fresh seed 2353043341. The first invocation (`research/data/R-CL1569/gate_run1_crash_2026-12-23.txt`) died before printing any result line: Cholesky refused the Higham-repaired live matrix, which is PSD but singular, as Higham's Theorem 2.5 says it generally is. The correction at bab6e4b2f changed only the factorisation.

**VERDICT: VOID.** The RED plant failed: C0 did NOT fail D1 on W-B12. The other three plants held. By the pre-registered rule, D2 and D4 below are printed but are NOT a recommendation.

| world | M_true (seed 1 / seed 2) | C0 err | C1 err | C2 err | C3 err | C4 err | C5 err |
|---|---|---|---|---|---|---|---|
| W-IND | 48.02 / 48.38 | 0.001 / 0.008 | 0.022 / 0.029 | 0.001 / 0.008 | 0.003 / 0.011 | 0.110 / 0.135 | 2.262 / 2.213 |
| W-B4 | 33.40 / 33.75 | 0.363 / 0.352 | 0.330 / 0.341 | 0.142 / 0.085 | 0.267 / 0.254 | 1.317 / 1.348 | 2.122 / 2.021 |
| W-B12 | 32.45 / 32.74 | 0.293 / 0.351 | 0.261 / 0.270 | 0.147 / 0.212 | 0.329 / 0.318 | 0.974 / 1.004 | 1.038 / 1.004 |
| W-B24 | 39.46 / 40.07 | 0.185 / 0.170 | 0.051 / 0.053 | 0.134 / 0.179 | 0.142 / 0.129 | 1.063 / 1.043 | 0.905 / 2.998 |
| W-FAC | 37.52 / 37.70 | 0.246 / 0.231 | 0.084 / 0.089 | 0.128 / 0.196 | 0.155 / 0.149 | 1.402 / 1.412 | 2.932 / 2.937 |
| W-OURS | 37.37 / 37.55 | 0.240 / 0.235 | 0.187 / 0.176 | 0.140 / 0.144 | 0.156 / 0.151 | 1.421 / 1.429 | 2.234 / 2.128 |

The band is ln 1.5 = 0.405. The partition's exact-mates medians for P1 (seed 1 / seed 2): W-IND 1.000 / 1.000, W-B4 0.000 / 0.000, W-B12 1.000 / 1.000, W-B24 0.542 / 0.562. So P1 fails D3. Live (reported): C0 48, C1 32.0, C2 29.0, C3 43.87, C4 9.36, C5 2. P1 on the live baskets: 40 blocs, the largest of 8 US/EU equity patches.

### 5.1 Why the plant failed, and what that says

The plant's premise, written before the run, was that a world of 12 tight blocs holds far fewer than 48 independent chances. **Under the pre-registered truth it does not.** At α_p = 0.05/48, the max-statistic of 12 blocs of four at within 0.80 behaves like 32 to 33 independent tests, not 12. At the extreme quantile a Bonferroni level reads, correlations below about 0.9 leave the max nearly as free as independence. So today's 48 is within 1.5× of the truth on every world tested, and it errs in the SAFE direction (more chances, a harsher deflation). The plant was mis-specified, not the scorer: the ORACLE and CONSTANT plants held.

What the void run shows, as reading only:
- **The count harm of 0.85 is modest and conservative** at the multiplicity level. The row's defect stands for the PARTITION (no bloc can ever be recorded) and for the coupling. It does not stand as a large count error.
- **P-R15's literal reading (C5, ONC) and the estate's PR (C4) are anti-conservative by a factor of ~~2.5 to 20~~ about 2.2 to 19 (medians over draws, W-FAC included) on every world with structure *(corrected 2026-12-23 after V1)*.** If either fed the winner's-curse denominator it would under-deflate. That is the unsafe direction, and the opposite of what step 3 feared from C0.
- **C2 (Li & Ji on the repaired tail matrix) has the smallest worst-world error** (0.212), then C3 (0.329), C1 (0.341) and C0 (0.363).
- **P1 cannot be the partition:** it cannot join a 0.60 bloc at 0.70, and it halves the pairs.

The run decides nothing. An amendment follows (section 6), pre-registered before its gate.

## 6. Step 4 amendment 1: pre-registration (committed BEFORE its gate `scripts/mc_cl1569_patch_count_a1.py` exists)

**Simulation leg:** scripts/mc_cl1569_patch_count_a1.py

**What changes, and only this.** One world is added, and the RED plant moves to it.
- **W-B12T**: 12 blocs of 4, within **0.90**, between 0.15. R1 basis: **derived from data**. Step 1's M2 measured the tail estimator at 0.725 (Gaussian) and 0.81 (t4) for a true 0.90, both below 0.85, so this is the tightest within-value from M2 at which today's cut still joins nothing. It is the world in which the row's defect, a bloc 0.85 cannot see, is planted.
- **RED plant (replaces section 4.5's):** C0 must FAIL D1 on W-B12T, on both seeds.
- **Partition truth on W-B12T:** the 12 blocs. It is scored and REPORTED. D3 stays as pre-registered on W-IND, W-B4, W-B12 and W-B24.

**What does NOT change:** the truth (4.2, α_p = 0.05/48, 200,000 draws), the band ln 1.5, D1 to D4 (D1 now over SEVEN worlds, the added one included), the estimators and partitions, 8 draws per world per seed, fixed seed 20261223 and a fresh seed. The GREEN, ORACLE and CONSTANT plants are unchanged.

**The gate under test** is `scripts/mc_cl1569_patch_count.py` at git blob 9e15a6988bcbb6918e7c2eafb441628fed55577f (the corrected file at bab6e4b2f). The amendment's own gate is a wrapper that imports it unchanged, adds W-B12T and applies the plants above. Section 5's void run is NOT pooled with this one. Every world is re-run on both seeds.

**What this does not cure, stated now:** whether the multiplicity truth at the Bonferroni level is the right denominator for P-R15 (4.6). Section 5.1 shows it makes moderate correlation nearly free. That is a question for Hussain, not for this gate.

## 7. Step 4 amendment 1 results, against the pre-registration at ac42bdb96 (wrapper gate alone at 683520056): VOID

Record: `research/data/R-CL1569/gate_a1_2026-12-23.txt` (sha256 prefix badc64ba2f5c182a). Fixed seed 20261223, fresh seed 1070351902. The six original worlds reproduce section 5 on the fixed seed, line for line.

**VERDICT: VOID.** The RED plant failed again. On W-B12T (M_true 26.52 / 25.98), C0's median is 36 (range 28 to 45), count error 0.305, inside the band. The derivation in section 6 used M2's MEAN tail reading for a 0.90 pair (0.725 to 0.81). Single linkage joins a bloc on its MAXIMUM pair, and among the six pairs of a four-patch bloc the maximum crosses 0.85 often enough to cut C0 to 36. The plant was mis-derived a second time, and the scorer did not fail: the GREEN, ORACLE and CONSTANT plants held.

Read only: D1 over seven worlds passes C0, C1 and C2, and fails C3 (0.537 on W-B12T), C4 and C5. Worst-world count error over both seeds: **C2 0.248**, C0 0.363, C1 0.395, C3 0.537, C4 1.421, C5 3.181. P1 fails D3 again. On W-B12T, P1 and P2 recover the blocs (1.000) and P0 does not (0.167 / 0.250).

### 7.1 What two void runs establish, and what they do not

**No third amendment is made in this note.** Re-deriving a plant until it fails would be moving the check toward a result (R3: nothing about the check may change to accommodate a build). What both runs agree on, as reading only:

1. **The row's COUNT defect could not be planted at the multiplicity truth.** Across ~~eight planted structures and the live matrix~~ seven worlds (six planted and the live matrix), today's 0.85 count is within 1.5× of M_true and ~~always ABOVE it~~ at or above it (on W-IND, 48 against M_true 48.02 to 48.38; above it on every other world), the conservative direction *(corrected 2026-12-23 after V1)*. Where blocs are tight enough to cut M_true a lot, single linkage begins to join them. That window may not exist at α_p = 0.05/48. The row's defect stands for the PARTITION (P0's exact-mates are ~~0.000 on every bloc world but the tightest~~ 0.000 to 0.083 on every bloc world but the tightest, and 0.167 / 0.250 there *(corrected 2026-12-23 after V1)*) and for the coupling. It does not stand as a large count error.
2. **The dangerous candidates are the alternatives, not 0.85.** P-R15's literal reading (C5, ONC) and the estate's PR (C4) undercount by ~~2.5× to 24×~~ about 2.2× to 19× (medians over draws, W-FAC included) on structured worlds *(corrected 2026-12-23 after V1: 24× was not a structured world)*. Fed to a winner's-curse denominator, either would under-deflate.
3. **C2 is the most accurate count in every run** (worst 0.248), but its margin over C0 is a matter of accuracy, not safety.
4. **No partition passes.** P1 fails on loose blocs (0.000 at 0.60) and pairs (about 0.5).

**Agreement:** the three legs agree that 0.85 cuts nothing on patch baskets and that its "~double" derivation is out of scope (code and record in step 1, Boyer et al. in step 2, the gate's P0 readings). They also agree that no fixed linkage gives a stable partition. They DISAGREE on harm. Step 3 read the vacuous cut as a vacuous COUNT. The gate, at the multiplicity truth, reads that count as conservative and close, and the sources' own spectral counts as accurate but not safer. Which denominator P-R15 means (multiplicity at the Bonferroni level, or "directions" as CL-18's PR measures) is the open question, and it is Hussain's.

**Status: NOT READY.** The step-3 recommendation (C2) is not confirmed by a valid gate. Routing goes to amos-assistant with this note.

## 8. Ask as it stands (routed by amos-assistant, 2026-12-23: no amendment 2 until this is answered)

**Both step-4 gates are VOID** (sections 5 and 7). This is a design question, not a gated recommendation.

**The question for Hussain.** Which denominator should P-R15's winner's-curse count use?
- (i) **The multiplicity truth**: the number of independent tests giving the same family-wise false-positive rate at the Bonferroni level for the patch count (section 4.2). The two A sources (Nyholt 2004; Li & Ji 2005) validate their effective numbers against this.
- (ii) **"Directions"**: how many independent directions the patch set spans, as CL-18's participation ratio measures it.

They differ by a factor of about 3 to 4 on the live baskets (Li & Ji 32 against PR 9.4). Any RED plant for a further gate depends on this answer, because M_true is defined by it.

**Today's state, unchanged until he rules:**
- `FABRIC_TAIL_LINKAGE = 0.85` is KEPT. Its comment's "~double" derivation is to be corrected: it is out of scope at its source (Route, step 3; Boyer et al. Theorem 1).
- The taxonomy's `linkage_above_every_link` flag is read as **"no partition"**. P-R20's drift record has no honest partition yet (no candidate passed D3).
- **ONC (C5) and PR (C4) are barred from P-R15's count.** Both undercount, which is the unsafe direction for a winner's-curse correction.

**READING ONLY (from VOID runs, not gated):**
- Worst-world count error over both seeds and seven worlds: C2 (Li & Ji on the Higham-repaired tail matrix) 0.248, C0 (today's 0.85) 0.363, C1 (Li & Ji, full-sample) 0.395.
- ONC and PR undercount by about 2.2× to 19× on structured worlds.

**Literature:** López de Prado & Lewis, "Detection of false investment strategies using unsupervised learning methods", Quantitative Finance 19(9):1555-1565 (2019), doi:10.1080/14697688.2019.1622311 (Crossref-checked 2026-12-23). NOT USED until read in full. Requested through amos-assistant.
