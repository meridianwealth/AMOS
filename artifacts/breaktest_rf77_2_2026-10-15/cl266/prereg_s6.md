# CL-266, second round — pre-registration of S6 (written 2026-10-15, BEFORE any S6 run)

## What the first round left open (`results.json`, `attack_s5.json`)
Under the counted first round, only S5 (FALL iff the cut-0.50 representative rank AND the raw rank
both FALL) passed. But `attack_s5.py` was NOT pre-registered: it was written after that run and
is reported as such. In it, swapping the independent source for two or more rho-0.7 copies of
existing families made S5 read FALL on 0% of reps, against S0's 100%. The raw rank credits
copies as partial bets, so S5 hides a real loss whenever a copy is added beside it. So no
first-round option is recommendable.

## S6 — one partition for both sides
Cluster ONCE, on the union of the old and new memberships, by `breadth_admission.clusters` at the
same cut of 0.50. Each side's statistic is then the ruled effective rank of that side's
representatives, built from the union's clusters restricted to the side's own members (a cluster
with no member on a side contributes nothing to that side). In each bootstrap draw the partition
is re-computed on the resampled union, the same draw for both sides. FALL is D8's rule, as before.
The intent: an added family can merge clusters only on BOTH sides, so it cannot make a fall; a lost
source is its own cluster in the union, so its loss is still a fall; a copy joins its source's
cluster, so it is never credited.

## Acts and bars
Every act of the first round (A, B, C, D, E, E0, G, same world, same seeds 11, 7 and 20261015,
40 reps, 100 draws), plus H, the attack, now counted: drop `solo` and add k copies at rho, for
(k, rho) in (2, 0.70), (3, 0.70), (2, 0.90), on 20 reps per seed. S0, S5 and S6 are all scored on H.
DSTEP (no bootstrap; `../repcut/add.py`'s world, seeds 11 and 7): add C with its loading on the
shared factor swept 0.70..0.95 in 0.01 steps. Score the largest change in the paired point delta
between consecutive loadings, for S0 and S6. In the first round's STEP world, a delta is identically
zero, because no membership changes.

S6 PASSES when: B, G and every H read FALL on >= 90%; A, C, D, E and E0 read FALL on <= 5%; and
DSTEP <= 0.10. The bars are the first round's, unchanged. If S6 passes, it is the recommendation.
If it fails, the recommendation is to keep S0 with CL-266 named as its known limit, and this
record says so.
