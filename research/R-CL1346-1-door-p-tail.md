# R-CL1346-1 — which p feeds the weekly BHY: door_p kept, a resampling p, or door_p with a validity range

F18-STATISTICAL-POLICY / CL-1346, session A2, worktree wt-A2. Handed by amos-assistant on 2026-12-10 (creation
batch B-2026-12-10, Hussain "yes"). The judge's verdict is STANDS NARROWED, RULING NEEDED (depth judge g4,
ruling 1: `audit/handbacks/depth_judge/R10 judge scope 4 of 6 (part 2 of 2).txt`, section 4 item 1).

**Four-step: step 4 of 4**

## 1. The question

`batch_control.door_p` = 1 - PSR(SR, 0) (`deflated_sharpe.probabilistic_sharpe`, the normal approximation with
sample skew and NON-excess kurtosis). It is stamped on every judged creation row at `scripts/loop_background.py`
(the `_door_series` stamp), and `batch_control.close_week` feeds it to BHY at q 0.05
(`look_ledger.phase_end_control`). BHY's rank-1 bar in this estate's weeks is about 2e-5 to 8e-4 (m 18 to 377,
per the row). BY 2001 requires each null p to be super-uniform. The full-text quote of Theorem 1.3 is at
`research/R-CL77-1-phase-end-bhy-reach-four-steps.md` line 157.

The ruling is whether the weekly BHY keeps door_p, replaces it with a resampling p, or keeps it with a stated
validity range (p = 1 outside it).

**What f5c169cc ruled, read at the ledger (git show f5c169cc).** It ruled *"each weekly judged batch is controlled
with BHY at q 0.05"*. The note never names door_p or PSR. The p is A3's build choice (`6e6cec9b`). Its tail
calibration, `research/R-CL697-sample-size-and-basket.md` section 8 ("The PSR p-values are calibrated deep into the
tail for H and WFR"), was measured on simulated worlds only. That provenance holds within its scope, but
the scope never reached heavy tails (R4 step 3).

## 2. Step 1 — each option broken alone on the stores

**Measured on this tree, derived from data.** The scripts and their verbatim stdout are in `research/cl1346_runs/`
(a measurement agent for session A2, 2026-12-10, read-only on scratch copies, since deleted):
- `p1_population.py`, `p2_rebuild.py`, `p2b_fidelity_extra.py`, `p3_calibrate.py`, `p4_resampling_p.py`,
  `p5_summarise.py`, `p6_controls.py`, each with a `.txt` beside it. Seeds 1346 and 13466, fixed.
- The two large data files are not committed; they rebuild from the scripts. `population.json` has sha256
  e68442086ece0329 and `rebuilt.json` 0f089d248b8b9947. `calib_counts.json` (ceced748d00ea138) and
  `resampling_p.json` (66f0a9c41d3a3785) are committed.

**Population.** The store copy of `data/loop_state/bg_failures.jsonl` (sha256 c543068d827bf1da) holds 7,081 rows,
of which 274 carry door_p (judged 2026-11-19 to 2026-12-10; 138 daily, 136 intraday). The door's n has median 2,255
(range 315 to 34,668). The rebuilt door series' raw kurtosis has median 44.4 daily and 36.6 intraday. The minimum
stored door_p is 0.00165: no row is at or below 1e-3, and no week has closed. The defect is latent.

**Rebuild fidelity** (`p5_summarise.txt`, FIDELITY): all 274 rebuilt, with n matched 274 of 274. The correlation of
log door_p, rebuilt against stored, is 0.922 daily and 0.973 intraday. Holdout-only kurtosis matches with a median
ratio of 0.99. 46 of 257 cells are flagged as artefacts; dropping them changes little (rows "clean cells" below).

**Null rejection, observed over nominal.** Each series is centred and redrawn by circular block bootstrap (L 20),
50,000 draws per cell (`p5_summarise.txt`, NULL REJECTION). "cb" is the cell-resampled interval, which carries the
heterogeneity between cells.

| Group | p | 1e-3 | 1e-4 | 2e-5 |
|---|---|---|---|---|
| daily, all 121 | A door_p | 2.42 cb[1.49,3.82] | 8.79 cb[2.77,19.11] | 27.73 cb[5.13,68.24] |
| daily, clean 92 | A door_p | 2.01 cb[1.01,3.66] | 8.14 cb[1.61,20.65] | 27.91 cb[2.38,76.65] |
| daily, all | C K=50 | 0.94 | 1.78 cb[1.02,2.68] | 3.27 cb[1.56,5.64] |
| daily, all | C K=100 | 1.25 | 2.35 cb[1.43,3.58] | 4.10 cb[2.11,6.79] |
| daily, all | D k=8 (batch-means t) | 1.38 | 1.83 cb[1.07,3.17] | 2.75 cb[1.16,5.84] |
| intraday, all 136 | A door_p | 1.54 cb[1.23,1.88] | 3.07 cb[2.20,4.06] | 5.51 cb[3.74,7.64] |

**A, keep door_p: BREAKS.** At 2e-5, BHY's rank-1 bar, it rejects a true null about 28 times too often on daily
cells; the honest interval is 5 to 68. The error grows as alpha falls. Concentration: the ten worst daily cells
give 91% of rejections at 2e-5 (URI.US, VRTX.US, WAB.US aux_extreme, with kurtosis 600 to 760). Cells with kurtosis
in (20, 50] still run 5.2 times at 2e-5. Cause: heavy tails, not dependence. IID resampling reads the same as
CBB (8.74 against 8.79 at 1e-4). Harness control (`p6_controls.txt`): door_p on IID normal is nominal, 0.99 to 1.00.

**B, a resampling p: BREAKS on calibration and on cost.** The studentized block-bootstrap p (B 999, 100 outer
null draws per cell, `p4_resampling_p.txt`) over-rejects 2.81 [1.95,3.92] daily and 3.24 [2.35,4.34] intraday at
1e-3, no better than door_p. It cannot even reach the bar without B >= 49,999, because its floor is 1/(B+1). At that B,
one p costs 0.36 s (n 700) to 23.6 s (n 34,668) on this machine. Its size at 1e-4 and 2e-5 was NOT measured: that
needs millions of outer draws.

**C, door_p with a validity range (p = 1 when kurtosis > K): BREAKS both ways.** K 10 or 20 is valid, at 0.11 to 0.53
times nominal, but it sets 246 or 208 of the 274 real rows to p = 1, and 21 or 19 of the 23 rows with door_p <= 0.05.
That removes almost every candidate. K 50 or 100 keeps more (108 or 56 rows at p = 1), but still over-rejects 3.3
to 4.1 times at 2e-5. No K is both valid and useful.

**D, the batch-means t (k contiguous blocks, k-1 df), measured as a refinement candidate: closest, not valid.**
k 8 reads 1.83 at 1e-4 and 2.75 at 2e-5 on daily cells (cb lower bound 1.16). Intraday under IID resampling it
is nominal. Under AR(1) phi 0.3 it stays nominal where door_p reads 31 times (`p6_controls.txt`).

**Power** (drift added to annualised SR 1.0, daily, p <= 1e-3 / <= 2e-5): door_p 0.65 / 0.44; D k=16 0.57 / 0.25;
C K=100 0.49 / 0.33; C K=20 0.08 / 0.04. B reaches 0.72 / 0.49 on only 484 draws. Intraday: every candidate is at
or below 0.048 at 1e-3, so these windows cannot detect SR 1 at all, and the choice matters for daily cells.

**What step 1 settles.** None of the three options in the ruling's question is valid at BHY's operating point on
the estate's own series. The question as put (keep, resample, or range) has no answer that both controls the FDR
and keeps the candidates. Step 3 must look beyond the three. Two leads come from this step: a p whose size does
not depend on the fourth moment (D is closest), and an honest statement of the residual error that the control
carries meanwhile.

## 3. Step 2 — graded sources, full text, at each break

A research leg for session A2 read these on 2026-12-10. Its table and quotes are kept as returned in
`research/cl1346_runs/sources_leg_2026-12-10.md`. Every quote below came through the fetch tool's text extractor.
PDF text could not be extracted in that run, so the primary texts of Opdyke 2007, Bailey and Lopez de Prado 2012,
Ledoit and Wolf 2008, Ibragimov and Mueller 2010 and Athreya 1987 were NOT read. None of them is used.

| Grade | Source | URL | Depth | Bears on |
|---|---|---|---|---|
| A | Knijnenburg, Wessels, Reinders, Shmulevich (2009), *Bioinformatics* 25(12):i161-i168 | https://academic.oup.com/bioinformatics/article/25/12/i161/188104 | full text | B: resampling floor; GPD tail |
| A | Phipson and Smyth (2010), "Permutation P-values Should Never Be Zero" | https://ar5iv.labs.arxiv.org/html/1603.05766 | full text | B: exact resampling p; what an anti-conservative p does |
| A | Shao and Zhou (2016), *Bernoulli*, DOI 10.3150/15-BEJ719 | https://ar5iv.labs.arxiv.org/html/1405.1218 | first 100k characters | A: tail accuracy of a studentized normal approximation |
| B | Pav (2019), arXiv:1906.00573. Self-published; the author wrote the free SharpeR package, and nothing sold was found | https://ar5iv.labs.arxiv.org/html/1906.00573 | primary | A: argues the other way |
| E | Smerlak, arXiv:2302.08829v2 | https://arxiv.org/html/2302.08829v2 | primary | A: argues the other way |
| E | Peschel, Boulesteix, von Mutius, Mueller (2026), arXiv:2602.22975 | https://arxiv.org/html/2602.22975v1 | first half | B: argues against GPD |
| E | Barber and Samworth (2025), arXiv:2507.21465 | https://arxiv.org/html/2507.21465v1 | first 100k characters | what BHY needs |
| E | Armstrong, arXiv:2209.13686v2 | https://arxiv.org/html/2209.13686v2 | primary | what BHY needs |

Read at abstract depth only, NOT USED: Ibragimov and Mueller (2010), *JBES* 28(4),
https://spiral.imperial.ac.uk/entities/publication/651db680-95fd-4163-b596-ae55ddef49aa; Ledoit and Wolf (2008),
https://ideas.repec.org/a/eee/empfin/v15y2008i5p850-859.html; Athreya (1987), not read.

**At A's break (door_p's tail).** Shao and Zhou bound the relative error of a self-normalised normal approximation
only near the centre:
*"Cramér type moderate deviation theorems quantify the accuracy of the relative error of the normal approximation."*
The zone where it holds is *"holds uniformly for 0≤x≤o(n^{1/6})"* (iid, finite third moment). That is an order, not a
number. n^(1/6) is 3.6 at this estate's median n of 2,255, while BHY's bar sits near z 4.1 (2e-5). So no theorem
read here covers the region that decides a discovery. Arguing the other way, Pav finds the kurtosis-corrected
variance adequate:
*"with the correction it is slightly conservative."*
Its scope is multivariate t5, n 1,260 and conventional alpha. Smerlak says *"asymptotic theory provides a good
approximation of the distribution of Sharpe ratios"*, for the bulk only. Both agree with step 1 at the bulk:
door_p reads 1.18 at 1e-2. Neither reaches the tail or kurtosis 30.

**At B's break (resampling).** Knijnenburg: *"the smallest achievable P-value is 1/N"*. Phipson and Smyth: the exact
p is *"pu=(b+1)/(m+1)"*. Together they give step 1's floor of B >= 49,999 for 2e-5. Knijnenburg's GPD tail cuts
the cost: *"For not too small P-values, such as from 10−3 to 10−5, about 5 to 10 times fewer permutations are
necessary."* Its scope is iid permutation nulls. Peschel argues against it in the tail:
*"quickly generates zeros even for moderate sample sizes"*. No source read here says a bootstrap p is
calibrated in the far tail of heavy-tailed series, and step 1 measured it at about 3 times at 1e-3.

**What BHY needs, and what an anti-conservative p does.** Barber and Samworth state the requirement:
*"pᵢ is superuniform for any true null"*. Phipson and Smyth show the cost of a slightly anti-conservative p over
many tests: *"it is highly likely that at least one null hypothesis will be rejected at any reasonable
significance level"*. That a factor-c anti-conservative null p inflates BY's FDR bound by about c follows from the
proof's structure. No source read here states it, so it is chosen a priori, not cited.

**At D's break (batch-means t).** Its validity source, Ibragimov and Mueller, was read at abstract depth only and is
NOT USED. D rests on step 1's own measurement alone: it is grade D, our simulation.

**What the sources leave open, grade E.** No source read here measures any candidate near 1e-4 at kurtosis 30 to
100. That is the experiment step 4 pre-registers.

## 4. Step 3 — refine, and the recommendation

Step 1 shows the error comes from the fourth moment. door_p's variance term carries the sample kurtosis, and a
few bars with kurtosis in the hundreds make both the estimate and the normal tail wrong. Dependence is not the
cause: IID resampling equals CBB. A valid p must therefore not rest on the sample kurtosis of single bars. Three
refinements:

- **E2, the aggregated door, recommended if valid.** door_p is computed as today, by the same PSR function, but over
  non-overlapping sums of g consecutive bars, with g = floor(n / 64), so about 64 aggregated observations. Under
  independence, the excess kurtosis of a sum of g bars falls about as 1/g. This is chosen a priori from the
  cumulant additivity of independent sums, a textbook identity, not a cited source. ~~So the moment that breaks
  door_p is tamed,~~ *(Dated correction, 2026-12-10, session A2, after the verify record read it WRONG: this was a
  proposal; section 6 refutes it, E2 reading 33 times at 2e-5 daily.)* The hope was that the moment would be tamed
  while the statistic, its threshold and the BHY input keep their meaning (a one-sided p for
  Sharpe > 0). It costs nothing to compute and is deterministic.
- **E1, batch means capped.** D with k = 8, plus p = 1 when the door series' raw kurtosis exceeds 100: a series
  whose mean one bar carries is not evidence. D was the closest measured, at 2.75 times at 2e-5, and step 1 puts
  the worst cells at kurtosis 600 and above.
- **E3, the honest fallback.** Keep door_p, and record in each week's batch block the measured over-rejection at
  that week's rank-1 bar, so that the effective FDR is read beside q.

**Selection rule, fixed now.** E2 is adopted if it is valid. Else E1 is adopted if it is valid. Else E3 is adopted,
and the ruling goes to Hussain stating that no measured p is valid. "Valid" means that on the step-1 store series
(null, CBB L 20), on daily and intraday separately, the rejection ratio's point estimate is at most 1.5 at 1e-4 and
at 2e-5, and its cell-resampled upper bound is at most 3.0. The threshold 1.5 is chosen a priori: at a factor of 1.5,
BY's bound becomes at most 0.075 at q 0.05, by the a-priori scaling in section 3. Among valid candidates power
decides the order above, and E2 comes first because it keeps 64 observations where E1 keeps 8.

**What E2 does that the check does not require.** The row asks only that door_p stop over-rejecting. E2 keeps the
same statistic and the same meaning for every reader of `door_p` (the MinTRL equivalence at 0.05 is restated over
aggregated bars). ~~It also removes the dependence effect step 1's AR(1) control showed: block sums absorb short
memory.~~ *(Dated correction, 2026-12-10, session A2, after the verify record read it WRONG: this was a proposal.
Section 6 measured E2 on AR(1) at 1.47 to 1.55 at 1e-4 and 1.82 to 2.20 at 2e-5: the dependence effect is
reduced, not removed.)*

**Break-test, to pre-register:**
- a heavy-tailed null, a planted Student-t(2.5) with n 2,000, makes door_p read RED (ratio > 1.5 at 1e-4) and must
  read E2 at or below 1.5;
- IID normal reads nominal for every candidate, as the healthy twin;
- an AR(1) phi 0.3 null reads E2 at or below 1.5;
- power at annualised SR 1.0 on the daily store series is reported for each candidate, and E2 must keep at least
  half of door_p's power at 2e-5 (0.44 measured), or it is not adopted even if valid.

**Pre-adoption checklist.**
- Reused holdout: none; the store series are read for the null only, centred.
- Hindsight labels: none.
- Small N per cell: 64 aggregated observations is the stated design minimum, and a series with n < 128 (g < 2)
  keeps today's door_p (the 315-bar minimum gives g = 4).
- Uncounted trials: the three candidates are named here and counted.
- Cost: none.
- A settled ruling it re-opens: f5c169cc rules BHY at q 0.05 and never names the p. The p's method is the judge's
  ruling 1, which this note answers. It is built PROVISIONAL.
- An existing module it duplicates: none; it reuses `probabilistic_sharpe` and `batch_control.door_p`.

**Recommendation: E2, on the rule above,** built PROVISIONAL in `batch_control.door_p` (an aggregation argument) and
at the loop's stamp. Overturn = revert.

## 5. Step 4 — pre-registration

**Simulation leg:** scripts/mc_r_cl1346_1_door_tail.py

Written and committed BEFORE its gate, `scripts/mc_r_cl1346_1_door_tail.py`, which is committed alone after this
section. The gate implements door_p (A), E1 and E2 exactly as section 4 states them, in numpy, and imports no
estate module, so the build cannot change what it measures. It prints to stdout and writes nothing.

**The input, committed with this section.** `research/cl1346_runs/rebuilt.json.gz` (sha256 c8aff9be831a6081 of the
gzip; the JSON inside is the step-1 rebuild, sha256 0f089d248b8b9947), which holds 274 door series. The gate checks
both hashes and refuses to score on a mismatch. Cells are as in step 1 (`p3_calibrate.py`): ok, n >= 30, and a
non-constant series. The 46 artefact-flagged cells are kept and reported separately as well.

**The draws.** Seed 1346, fixed; fresh seed 20261210, declared.
- Store null: each series centred, then CBB L 20, 50,000 draws per cell.
- Store power: each series centred, plus drift to annualised SR 1.0, then CBB L 20, 5,000 draws per cell, daily
  only.
- Controls: 2,000,000 fresh draws each, n 2,000. IID normal; Student-t with 2.5 df; AR(1) with phi 0.3 and normal
  innovations.

**Plants and controls.**
- RED plant: Student-t(2.5). door_p's ratio at 1e-4 MUST exceed 1.5. If it does not, the plant is malformed and
  the run is RED.
- Healthy twin: IID normal. A, E1 and E2 MUST each read a ratio in [0.7, 1.3] at 1e-3.
- E2 MUST read at most 1.5 at 1e-4 on the t(2.5) plant and on the AR(1) control.

**Criteria, fixed now.** These are section 4's selection rule, verbatim in effect. A candidate is VALID iff, on the
store null, on daily and intraday cells separately, its pooled ratio is at most 1.5 at 1e-4 and at 2e-5, and its
cell-resampled 95% upper bound (1,000 resamples of cells, seed 1346) is at most 3.0. E2 is ADOPTED iff it is valid,
E2's own control conditions hold, and its daily store power at 2e-5 is at least half of door_p's on the same draws.
Else E1 is adopted iff it is valid. Else E3 is adopted. The run is GREEN iff the plant and the twin hold and E2 is
adopted; it is AMBER iff they hold and E1 or E3 is adopted; it is RED otherwise. The fresh seed must reach the same
adoption, or the run is RED.

One run per seed, no re-runs, no amendments. On RED nothing is built.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl1346_1_door_tail.py` (200345c1), committed alone after the pre-registration (eebb71a0).
It was compiled, never run, before commit. Run once, both seeds, with the output kept verbatim in
`research/cl1346_runs/mc_r_cl1346_1_run.txt`: **AMBER, E3 adopted on both seeds** (rc 2). Input hashes matched.

| at 2e-5, store null (seed 1346 / 20261210) | daily | intraday | valid |
|---|---|---|---|
| A door_p | 27.73 / 27.65 (cb97.5 68) | 5.51 / 5.61 | no |
| E1 batch means k 8, capped at kurtosis 100 | 1.18 / 1.06 (cb97.5 1.45 / 1.30) | 1.55 / 1.69 (cb97.5 1.93 / 2.15) | no: intraday exceeds 1.5 |
| E2 aggregated door | 32.79 / 33.32 | 20.48 / 20.33 | no |

- **Plant and twin hold.** On t(2.5), door_p reads 6.24 and 5.86 at 1e-4, so the plant is RED as it should be. On IID
  normal, every candidate reads 0.95 to 1.08 at 1e-3.
- **E2 fails, and fails worse than door_p on daily cells.** It also misses its own controls: on IID normal it reads
  1.55 and 1.73 at 2e-5 (64 observations is too few for PSR's normal tail), and on t(2.5) it reads 6.26 and 5.87
  at 1e-4. Aggregation did not tame the cells that matter. A bar of kurtosis 600 stays the dominant one of the 64
  sums. Section 4's a-priori 1/g argument assumed many comparable bars and is refuted on these series.
- **E1 is valid on daily cells and nearly valid intraday,** where it reads 1.55 and 1.69 against the 1.5 bound. On
  t(2.5) (0.71 and 0.62) and AR(1) (0.90 and 0.88) it is calibrated. But its daily power at 2e-5 is 0.044, against
  door_p's 0.443: it would end discovery on daily cells, where step 1 shows every discovery is made.
- **Power, daily, SR 1.0:** A 0.443, E1 0.044, E2 0.409 at 2e-5.

**By the pre-registration, E3 is adopted:** door_p is kept, and each week's batch block records the measured
over-rejection at that week's own rank-1 bar. Nothing was re-run or amended. It is built PROVISIONAL. The ruling
goes to Hussain stating that no measured p is both valid and powerful. The real choice it leaves him is between
E3 (power kept, a recorded tail error of 5 to 28 times at the bar) and E1 (valid on daily cells, about a tenth
of the power).

**Agreement:** step 1, step 2 and the gate agree that door_p's tail error is real and driven by heavy tails, not
dependence (the AR(1) control separates them: A 31 times, E1 0.9). They DISAGREE on E2. Step 3's a-priori
aggregation argument predicted it would help, and the store measurement refutes it, which is recorded rather
than rebuilt (R3). E1's daily validity agrees with step 1's D at 1.83 once the cap removes the kurtosis-600
cells.

## 7. The build of E3 (F340 / CL-1346, session A1, worktree wt-A1, 2026-12-14), PROVISIONAL

Handed to A1 as F340-DOOR-P-TAIL-RECORD (batch B-2026-12-11c, Hussain "yes"), ruling-held: build the recommendation
of record PROVISIONAL. Sections 1 to 6 are A2's and are not re-researched; this section adds the build only.

**The gap (R3).** Missing: any reading of door_p's measured tail error where the weekly BHY is read. Today a closed
week's record says `procedure` "BHY ... q 0.05" and `q` 0.05 and nothing else. At a week of m 300 its rank-1 bar is
2.65e-5, where daily door_p rejects a true null about 23 times too often (section 6), so the level is near 1, not 0.05.

**What is built** (`adaptive_apex/research/batch_control.py`). door_p and the decision are untouched.
- `TAIL_CALIBRATION`: door_p's (row A) ratio and cell-bootstrap 97.5% upper at 1e-2, 1e-3, 1e-4 and 2e-5, daily and
  intraday, each the larger of the two seeds in `research/cl1346_runs/mc_r_cl1346_1_run.txt` (derived from data).
- `tail_reading(alpha, group)`: log-log interpolation inside [2e-5, 1e-2]. Outside it the reading is UNMEASURED,
  with ratio None, and names the nearest measured point; that is not a bound (R4 clause (c)).
- `week_tail`: at the week's rank-1 bar q / (m c(m)), a reading per frequency group present (group by `interval`, as
  the gate split cells: "1d" daily, else intraday; no interval read as daily, the larger error), the look-weighted
  factor, its upper (the largest group upper), and `effective_q` = q x factor. The scaling is section 3's a-priori
  one, not cited. Where any group present is unmeasured, the factor and `effective_q` are None.
- The week record (`WeekClose.record`, written to `bg_batch_control.jsonl` by the loop unchanged) carries it as
  `door_p_tail`. A PROMOTED row's block carries `tail_reading` at its own p.

**What it does that the check does not require.** The row asks for the error at the rank-1 bar. The build also
reads each promoted pass at its own p, so a reader of that pass (paper intake, the reports) sees how far its
discovery rests on the tail. It weights a mixed week by its looks, and it refuses a number outside the measured
alphas instead of extrapolating one.

**Measured on the stores (derived from data, the live `data/loop_state/bg_failures.jsonl`, 2026-12-14).** 311 judged
rows carry door_p, every one with an interval (1d 172, 4h 63, 8h 48, 1h 24, 15m 4). No pending store and no week
record exist yet, so no week has closed: the build changes no record now and reads the next close.

**Proof.** `tests/test_cl1346_door_p_tail_record.py`, 7 collected. On HEAD 0d140b5d, 5 failed (the plants) and 2 passed
(the twins: the decision is BHY on door_p unchanged, and door_p is 1 - PSR unchanged). On the build, 7 passed; with
`tests/test_cl697_batch_control.py`, 21 passed. One plant pins the table to the run text, so it cannot drift.
Simulation leg: the gate run of record (section 6) is the calibration; no new figure, threshold or policy moves a
decision, so no new MC.

**Break-test, the seven items.** Reused holdout: none, the record reads the gate's store null. Hindsight labels: none.
Small N per cell: the calibration is per frequency group over 121 and 136 cells, and its cell-bootstrap upper is
recorded beside each ratio, never dropped. Uncounted trials: none; no candidate is tried here. Cost differences:
none. A settled ruling it re-opens: f5c169cc (BHY at q 0.05) stands, the decision is BHY on door_p as before. An
existing module it duplicates: none (`capability_inventory --check` on "over-rejection", "tail error", "effective
fdr": no reader of door_p's calibration exists); it reuses `look_ledger.bhy_power_floor`.

**Pre-mortem.** If this fails in a month: (1) the door changes (E1 or another p ruled) and the table describes a p no
longer stamped. Read: the ruling that changes the p reverts this build with it, and the table names its run. (2) The
judged population moves to heavier cells and the table understates. Read: the reading is "measured on 274 rows to
2026-12-10", and its basis is named on every record. (3) A week's bar falls below 2e-5 (m above about 2,000) and the
record reads unmeasured, which is the honest reading.

**Agreement:** the build records what step 1, the sources and the gate agreed on (door_p's tail error is real and
heavy-tailed); it decides nothing they disagreed on (E2), and the open choice (E3 against E1) stays Hussain's.

### Break test F340-DOOR-P-TAIL-RECORD#1
- attack the check's own claim :: `tests/test_cl1346_door_p_tail_record.py::test_twin_the_decision_is_bhy_on_door_p_unchanged` (the claim "records without moving any decision" is attacked directly: promoted and refused sets equal look_ledger's own BHY on the same p, green before and after) and `::test_plant_the_calibration_is_the_gate_run_of_record` (every figure in the table is re-parsed from the run text, so the record cannot carry a number the gate did not print)
- include files I did not write :: `research/cl1346_runs/mc_r_cl1346_1_run.txt` (A2's gate run, parsed by the plant) and `tests/test_cl697_batch_control.py` (A3's suite, 14 of 14 green with the build)
- vary the world size :: `tests/test_cl1346_door_p_tail_record.py` (m 300 measured, m 3001 below the measured range read UNMEASURED, a mixed 150/150 week weighted by looks; the calibration itself spans 121 daily and 136 intraday cells)
- try the obvious fix and show it is wrong :: `research/cl1346_runs/mc_r_cl1346_1_run.txt` (the obvious fixes replace door_p: E2 aggregated reads 32.79 daily at 2e-5 and E1 cuts daily power to 0.044 from 0.443; a validity range C removes 21 of 23 candidates, section 2), so the build records the error and does not swap the p
- run it where I did not write the tests :: `tools/suite_time.py focused --scanners` (63 files: 1002 collected, 1002 passed; live lane 4 collected, 4 passed)
- reproduce on the unchanged code first :: commit 0d140b5d (5 plants RED, 2 twins green, before 525ffa4c)
- walk it on the AST, not on a string :: `tests/test_cl1346_door_p_tail_record.py::test_the_loop_persists_the_week_record_and_the_promoted_rows_whole` (walks scripts/loop_background.py for the open_append(BATCH_CONTROL) block and its record(closed_on=...) call, and round-trips the record through json)
