# CL-266 options — pre-registration (written 2026-10-15, BEFORE any run)

Session prod-f77, asked by session prod-35 for a recommendation Hussain can rule on.

The fault: R5's never-fall reads R-F13-2's representative rank, which is computed through a
HARD cluster cut at rho 0.50 (`breadth_admission.REP_CUT_RHO`). The rank steps by about one bet
when a pair crosses the cut, and adding a family can read FALL (`../repcut/`).

What the representatives exist FOR, from F13's own record (`research/R-F13-breadth-and-theme.md`
I8 and §4): pruning a near-duplicate, or pruning each cluster to one member (R3's cap, act D),
is NOT a fall, while losing an independent source IS. Under the raw rank, act D reads -1.77 FALL.
Any remedy must keep both.

## Candidate statistics (all go through the real `breadth_admission` functions)
* S0 — status quo: the representative rank at cut 0.50.
* S1 — the raw ruled rank (R5's literal words, no representatives).
* S2 — the representative rank at cut 0.70. S3 — the same at cut 0.30 (moving the cut).
* S4 — SOFT: the mean of the representative rank over the cuts 0.30, 0.35, ..., 0.70.
* S5 — CONJUNCTION: FALL only when S0 reads FALL AND S1 reads FALL, each by D8's own rule.

Every FALL is D8's: delta < -max(1.645 x paired bootstrap sd, 0.10), on one window.

## Acts (planted, 3,300 bars; F13's own world `scripts/mc_f13_breadth.py` `clustered`, sizes
4,3,3,2,2,2, within 0.85, across 0.35; plus F13's dupA and solo)
* A: drop a rho-0.999 duplicate -> must HOLD.  * B: drop the independent `solo` -> must FALL.
* C: drop one member of the 4-cluster -> must HOLD.  * D: prune every cluster to its head -> must HOLD.
* E: ADD a bridging family: two extra sources P, Q loading 0.67 on a shared factor, plus C
  loading 0.85 on it (the `../repcut/add.py` shape) -> must HOLD (an addition is never a fall).
* E0: the same with loading 0.80 (the control that already held) -> must HOLD.
* G: drop TWO whole clusters (the two 3-clusters, six families) -> must FALL.
* STEP (no bootstrap): `../repcut/step.py`'s world, 3 independent streams and a pair whose
  correlation is swept 0.40..0.60 in 0.02 steps; the largest one-step change in the statistic.

Seeds 11, 7 and 20261015; 40 reps per seed per act; 100 bootstrap draws (F13's gate uses 200;
halved for run time, and stated).

## Pass bars and the recommendation rule (chosen a priori)
A statistic PASSES when: B and G read FALL on >= 90% of reps; A, C, D, E and E0 read FALL on
<= 5%; and STEP is at most 0.10 (R5's own sd: no correlation drift of 0.02 may move the reading
by more than the floor). Basis: 90/5 are the rates F13's D-acts were judged at; 0.10 is R5's sd.
RECOMMEND the passing statistic closest to the ruled words. In order: S1 (R5's literal words),
then S5 (it keeps R-F13-2 and adds only a guard), then S4, then S2 or S3 (each changes a
parameter). If none passes, report each one's failures and recommend nothing as a fix.

Added before the first run: S5 is a decision RULE, not a statistic, so STEP does not apply to
it. Its continuity is judged through E and E0, the acts where S0's step would bite.
