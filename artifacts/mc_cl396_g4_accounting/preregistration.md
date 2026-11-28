# Pre-registration — CL-396, g4's accounting of the held book

F02-GATES-THAT-CANNOT-FAIL, row CL-396 (logged by prod-8a, 2026-10-26).
Session adaptive-apex-oneclick-prod-49, 2026-10-26. Written BEFORE any code
of the build or the gate; its SHA-1 is recorded beside it in
`prereg_sha1.txt`. Gate: `scripts/mc_cl396_g4_accounting.py`.

## The gap

`adaptive_apex/research/judge.py` `g4_correlation_to_book` skips a held-book
member for which `tail_correlations` yields no pair (`if not pairs:
continue`). That happens when the candidate and the member share fewer than
60 dates (`MIN_ALIGNED_OBSERVATIONS`), or share 60 or more and one leg has
zero variance on them (`pearson` returns None). The member is in
`book_size` and in neither the measured count nor `unmeasured_pairs`, and
the reason never names it. Station-1 measurement on our own stores
(2026-10-26, HEAD a40c895d): an intraday candidate (the 1h keys of a cached
KO series) shares **0** dates with every member of the live six-member held
book, so the record reads book_size 6, unmeasured_pairs 0, and a reason
blaming thin TAILS. 2,665 of 5,521 rows in the creation loop's failure
ledger are intraday cells. Leave-one-out on the daily book itself drops
nothing (30 pairs: 24 measured, 6 unmeasured for a thin tail).

## Arms

- **D0 (HEAD):** the function as committed at a40c895d.
- **D1 (count only):** a skipped member counted in `unmeasured_pairs`, no
  cause, no weight.
- **D2 (the build):** every member accounted exactly once as measured or
  unmeasured; each unmeasured member NAMED with its cause from a closed
  vocabulary (`calendar`, `thin_overlap`, `degenerate`, `thin_tail`,
  `degenerate_tail`) and its weight; the unmeasured share of the book's
  WEIGHT; and the worst-case interval for the full-book weighted mean with
  each unmeasured member anywhere in [-1, 1] (Horowitz and Manski's
  no-assumption bound). The measured mean itself is unchanged.
- **D3 (contrary, Stambaugh-flavoured):** a thin member is imputed from the
  full-sample Pearson on whatever overlap exists (2 or more dates) and
  averaged in at its weight. Reported only: it re-opens R-CL-25, which
  removed exactly this kind of blend, so it cannot be adopted here whatever
  it measures.

## Worlds

Seeds: fixed 20261026 and 7; fresh: 396 (the row number, fixed now, never
the run day). 300 worlds per scenario per seed. Each world has a candidate of
3,000 daily returns and a book of 4 to 8 members with lognormal weights
(sigma 0.75). A member's returns are rho*c + sqrt(1-rho^2)*e plus a common
crash shock on 5% of days, so tails co-move more than the body (the
Longin-Solnik shape). rho is drawn from U(-0.2, 0.9).

- **S1 MCAR:** each member is thin (10 to 59 shared dates) with probability
  0.3, independent of rho.
- **S2 MNAR:** a member is thin with probability 0.15 + 0.5 * max(rho, 0),
  so the members most like the candidate are the ones most often thin (young
  siblings of the same family).
- **S3 mixed causes:** one member each, planted as calendar (keys
  "YYYY-MM-DD HH:00", 4 a day), thin_overlap, degenerate (flat on the
  overlap) and long; the rest long.

The full-information reference for a world is the weighted mean of the raw
tail estimate of every member computed on a 3,000-date counterfactual
version of that member (same rho, same seed stream), as if no member were
thin.

## Invariants (all must hold on every seed for GREEN)

- **I1 accounting:** D2 has book_size == measured + unmeasured and
  unmeasured == number of named members on every world. D0 breaks it on at
  least one world of S1, S2 and S3 each (the plant).
- **I2 the interval is sound:** in every world, D2's interval contains the
  value its own definition bounds — the weighted mean with each MEASURED
  member at its estimate and each unmeasured member at its counterfactual
  raw tail estimate. Must be 100%. Arithmetic, stated as such.
- **I3 the point is unchanged:** D2's `correlation_to_book` equals D0's on
  every world where D0 returns one (|difference| < 1e-12). The build moves
  no existing number.
- **I4 causes:** on S3, each planted member's cause equals its planted cause
  in 100% of worlds.
- **I5 the share is load-bearing (a FINDING, direction predicted):** on S2,
  the absolute error of the measured mean against the full-information
  reference rises with D2's unmeasured weight share: Spearman rank
  correlation positive with a one-sided permutation p < 0.01 (2,000
  permutations, seeded). If this fails, it is recorded, and the share stays
  for I1/I2's reasons.
- **I6 live leg (read-only):** on the live held book, a real cached intraday
  series as candidate reads every member unmeasured with cause `calendar`
  and weight share 1.0; leave-one-out on the daily book holds I1 on every
  member.
- **I7 determinism:** two runs on the same seed give byte-identical
  summaries.

## Plants (each must go RED) and twins (each must stay GREEN)

- **P-drop:** HEAD's skip (D0) — I1 RED.
- **P-onecause:** every unmeasured member reported as `thin_tail` — I4 RED.
- **P-countshare:** the share computed by COUNT, not weight — I2 RED on
  unequal weights.
- **P-collision:** a member literally named "candidate" — D0 collapses the
  two series onto one key and skips it; D2 must measure it (I1 RED on D0).
- **Twin:** S1 with the thin probability 0 — D0, D1 and D2 agree on every
  world and I1 holds on all three.

## Contrary arm, reported

D3 against D0: RMSE of each point against the full-information reference on
S1 and S2, with a paired bootstrap 95% interval of the difference (2,000
resamples, seeded). Materiality: a difference counts only if the interval
excludes 0 AND the RMSE difference is at least 0.02. Ties go to the default
(D0's point, which D2 keeps). Whatever it shows, D3 is not adopted (R-CL-25).

## Decision rule

Adopt D2 iff I1, I2, I3, I4, I6 and I7 hold on every seed, every plant is
RED and the twin is GREEN. I5 and the contrary arm are reported findings and
do not gate the verdict.
