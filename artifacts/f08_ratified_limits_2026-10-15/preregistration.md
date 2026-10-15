# Pre-registration — R-F08-2's two ratified limits, and CL-254's re-measure against the shipped door

Written 2026-10-15 by session prod-49 BEFORE `scripts/mc_f08_ratified_limits.py` was run for any number. The
built module is `adaptive_apex/research/cross_rule_door.py` (`effective_looks`, `rho_floor`, `p_any_crosses`,
`drift_explanation`, `own_grid_pass_rate`); the ruling is ledger addendum 715 (R-F08-2 RATIFIED as a stated cost
choice; limits (i) earlier looks weighted by effective breadth, (ii) refusals buy-and-hold explains recorded
DRIFT-REFUSED; re-open above an own-grid KC4 pass rate of 0.22). The break test that forced the limits is
`artifacts/breaktest_provisionals_2026-10-14/f08/`.

Already known before writing (from building the module, not from this gate): at k = 30 looks and rho 0.85 the
tail count is about 6.3 and the participation ratio is 1.37 (a quadrature probe in the session scratchpad).

Seeds: 20261015 (decides) and 11 (repeat). Chosen a priori; neither is used by any earlier F08 run (20261014, 7,
2718, 314159, 27182818, 4242).

## I1 — limit (i) keeps the family at alpha: the block's share bounds its crossing rate

A family of k + 5 interchangeable members on one instrument; 5 are the VISIBLE grid, k are the earlier looks.
Null means, Gaussian returns, T = 750 development bars. Per rep: `rho_floor` of the visible grid, the door's
count `effective_looks(0.05, 10, [(k, rho_floor)])`, the per-look level a = 0.05 / total, q = z(1 - a). The block
CROSSES when any of the k looks' t-statistics exceeds q. The share the door allotted is u_eff * a.

Worlds (k in {6, 30} each): equicorrelated rho 0.2, 0.45, 0.85, 0.95; TWO-CLUSTER (two equal clusters, within
0.9, between 0.3, members assigned to grid and looks at random); HETEROGENEOUS (one-factor loadings uniform on
[0.6, 0.98], so pairwise rho from 0.36 to 0.96). 2,000 reps per world.

**GREEN iff** in every world the crossing rate <= mean allotted share + 2 se (binomial se of the rate).

LIMIT world (reported, does NOT decide): GRID TIGHTER THAN THE LOOKS (grid at rho 0.9 among themselves, looks at
0.3) — the stated assumption fails there by construction, and the gate says by how much.

Plants (each must turn I1 RED in at least one world):
- `pr_count`: u_eff replaced by the participation ratio k / (1 + (k - 1) rho^2).
- `max_pair`: rho_floor read at the MOST correlated grid pair, no lower bound.

## I2 — limit (i) recovers the power the break test's A3 world lost

The break test's world machinery (`artifacts/breaktest_provisionals_2026-10-14/f08/sim.py`, imported read-only:
`draw_cell`, `boot_counts`, `spa_core`, `p_global`, `p_cand`, `g1_mintrl`, its screen threshold re-calibrated
the same way) in the CENTRAL world with 30 earlier looks of the candidate's own family. Arms: RECORD; GATE with
no earlier look; GATE with 30 raw (the break test's A3); GATE with 30 by effective breadth, `rho_floor` read per
cell from the candidate's own simulated grid. 4,000 cells, 199 resamples.

**GREEN iff** the effective-breadth arm's relative power loss against RECORD is at most the no-prior loss plus
half of (raw loss minus no-prior loss), i.e. it recovers at least half of what the 30 raw looks cost.

## I3 — limit (ii) sorts drift from timing

Instrument returns x_t = d + 0.01 e_t, T = 750. A rule's return is p_t x_t, p_t in {0, 1} from a two-state
Markov chain (stay probability 0.95, long share f uniform on [0.5, 0.95]).
- DRIFT-ONLY: d = 0.6 / sqrt(252) * 0.01 (annual SR 0.6, the break test's A1), p independent of x.
- TIMING ON A FLAT INSTRUMENT: d = 0; the rule is long on a bar with probability 0.5 + 0.1 sign(x_t) (a timing
  edge), no persistence needed.
2,000 rules per world; `drift_explanation` on each.

**GREEN iff** DRIFT-ONLY explains >= 0.80 and TIMING explains <= 0.10.
Reported, not deciding: TIMING ON A DRIFTING INSTRUMENT (both).
Plant `share_zero`: DRIFT_SHARE_MIN read as 0 — must turn I3 RED (TIMING explains > 0.10).

## I4 — determinism

Two runs at 20 reps per world, one seed: identical digests.

## C1 — CL-254: the theme cap re-measured against the SHIPPED door (measurement, not a gate)

B2's world exactly (`scripts/mc_f04_provisional.py`'s `b2_reask`: K = 8 variants, rho 0.45, R = 6 re-asks, a
judged share u = 0.30, an edge shift 2.5, addendum 642's FAILED-is-final, 2,000 reps), with the bar replaced by
the SHIPPED door's: a look passes iff its statistic exceeds the 95% quantile of the null maximum over the
ADMITTED pool (the variants the cap admits, plus 6 other rules on the instrument at rho 0.2 with the theme in
world W2; the theme alone in W1), computed once per configuration from 400,000 seeded draws. Caps k in
{2, 3, 4, 8}. Reported per k: family-wise false pass (null), power with one edge variant, false pass with an
edge. B2's decision rule D-B2 is applied between k = 2 and each wider k: two stays if its family-wise false pass
is lower by more than 2 se, OR the wider cap's power gain is smaller than its FWER cost.
The recommendation follows D-B2 in W2 (the shipped door's realistic pool); W1 is reported beside it. The cap is
Hussain's (addendum 694); this measures, it does not edit `config/theme_variants.yaml`.

## What this does not measure

The real between-look correlation of the library's earlier configurations (assumed at least the grid's least
correlated pair; I1's LIMIT world prices the failure); real drift exposure distributions; the real share of
edges among a theme's variants (B2's premise: the edge is equally likely in any of the eight).

## Change record (2026-10-15, after a smoke run, BEFORE any decision-seed run)

A smoke run at seed 5 (not a decision seed), 50 reps, read: I1 equi 0.85 k 30 crossing 0.02 against a share of
0.021; I3 drift-only explains 0.58, timing-flat 0.00. The I3 population above was mis-specified: the class is
computed ONLY on a refusal, and a refusal is a rule that reached the judge, whose development mean is positive.
An unconditional draw includes rules with a non-positive mean, which by the rule's first clause can never be
explained, and measures a population the class never meets.

Changed: I3's rules are drawn until 2,000 per world have a development t-statistic above 0.5 (the break test's
calibrated screen threshold, `artifacts/breaktest_provisionals_2026-10-14/f08/log_fresh_central.txt`, "picked
0.5"). The thresholds (>= 0.80, <= 0.10), the worlds, the plant and the seeds are unchanged. The smoke run's
numbers are kept here and decide nothing.
