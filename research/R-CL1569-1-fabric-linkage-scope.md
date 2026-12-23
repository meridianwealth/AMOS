# R-CL1569-1: the fabric's tail linkage 0.85 is applied to patch baskets where no link reaches it (F359 / CL-1569). The four steps

Session A14, worktree wt-A14, cluster F359-FABRIC-TAXONOMY-LINKAGE-SCOPE (handed by amos-assistant 2026-12-23). The row carries ruling YES: `FABRIC_TAIL_LINKAGE` is an a-priori figure in a decision path (the taxonomy cut and P-R15's effective patch count), and moving it is Hussain's call. This note brings that ruling to him READY. Nothing is built before he rules.

**Four-step: step 1 of 4**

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
