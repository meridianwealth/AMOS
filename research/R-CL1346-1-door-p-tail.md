# R-CL1346-1 — which p feeds the weekly BHY: door_p kept, a resampling p, or door_p with a validity range

F18-STATISTICAL-POLICY / CL-1346, session A2, worktree wt-A2. Handed by amos-assistant on 2026-12-10 (creation
batch B-2026-12-10, Hussain "yes"). The judge's verdict is STANDS NARROWED, RULING NEEDED (depth judge g4,
ruling 1: `audit/handbacks/depth_judge/R10 judge scope 4 of 6 (part 2 of 2).txt`, section 4 item 1).

**Four-step: step 1 of 4**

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
