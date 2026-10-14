# CL-219 — which door should count the rules tried on one instrument? (pre-registration, 2026-10-14)

Written BEFORE `scripts/mc_cl219_design.py` ran. Its sha1 goes into
`prereg_sha1.txt`. No decision line moves after a result is seen; a line found
wrong is recorded as wrong, never re-cut.

## The question

The live judge's `final` is `g1 PASSED and kc4`, where KC4 is Hansen's SPA
(R-KILL-1) at alpha 0.05 (R-KILL-4) over the candidate family's OWN grid. Many
rules (families) are judged on one instrument and each is accepted on its own,
so no door's bar rises with the number of rules tried there (CL-219). R-KILL-4
rules the pool `k` as *"EVERY CONFIGURATION COMPARED IN THE RUN — for a swept
strategy, its own grid plus every other configuration the same act
evaluated"*. Four designs for KC4's door, every other door unchanged:

- **D0 CURRENT** — global SPA over the candidate's own grid; passes when the
  consistent p <= 0.05.
- **D1 WIDE-GLOBAL** — R-KILL-4's pool read literally: global SPA over the
  candidate's own grid plus every other rule's candidate configuration on the
  instrument; passes when the consistent p <= 0.05.
- **D2 WIDE-CANDIDATE** — the same pool, but the CANDIDATE must clear the bar:
  its own studentised mean must reach the (1 - 0.05) quantile of the
  bootstrapped maximum over the pool under Hansen's consistent recentring
  (the first step of a stepwise SPA; Romano & Wolf 2005, Hsu, Hsu & Kuan 2010).
- **D3 SIDAK-COUNT** — D0's p against a Sidak level 1 - 0.95^(1/k), k the
  number of rules on the instrument.

## The worlds (fixed now)

One instrument, K rules, each with a grid of G = 5 configurations (the
candidate is the grid's FIXED middle member, as `GRIDS[family][1]` is, never
the best on the data). Development window 750 bars, holdout 375. Returns: a
common factor across rules with correlation 0.45 (B2's world), within a
rule's grid correlation 0.85, unit-variance daily noise scaled to 1% a day.
Edge: rule 0's whole grid carries a mean of annual Sharpe 1.0 in BOTH windows
(an edge that persists). g1 is emulated as the candidate's own holdout
one-sided t > 1.645.

- W1 K=4, all null. W2 K=8, all null. W3 K=16, all null.
- W4 K=4, one edge. W5 K=8, one edge. W6 K=16, one edge.
- W7 K=16, one edge, 8 POOR rules (annual Sharpe -0.75): Hansen's
  robustness to poor models.
- W8 K=8, one edge, t(4) innovations with GARCH(1,1) volatility (0.05, 0.90).
- W9 K=8, all null, development window 250 bars (small N).

SPA: stationary bootstrap, block 5.0 (R-KILL-4), 499 resamples in the
simulation (10,000 in production; stated, never hidden), 400 replications a
world, seed 20261014 and fresh seed 7.

## The metrics

- `kc4_fwer`: P(any NULL rule passes the KC4 door) — what the door claims.
- `final_fwer`: P(any NULL rule passes g1 and the KC4 door) — what spawns.
- `power`: P(the edge rule passes g1 and the KC4 door).

## The decision rule (fixed now)

1. A design HOLDS in a world when `kc4_fwer` <= 0.05 + 2 se.
2. A design is ELIGIBLE when it holds in every world, W1–W9.
3. Among eligible designs, the adopted one has the highest mean `power` over
   W4–W8; a design within 2 se of the best on that mean is TIED with it.
4. Ties break toward the design that takes SERIES rather than a count
   (`research/hansen_spa.py`: *"This takes series, never a count `k`"*), then
   toward the smaller change to the ruled door.
5. If no design is eligible, none is adopted and the finding is recorded.
6. D0 is reported in every world whether or not eligible: it is what runs.

## What would change the decision, recorded before the run

- If D1 fails rule 1 in the edge worlds (a null rule riding the edge rule's
  significance through the global maximum), the literal reading of R-KILL-4's
  pool is unsafe as a door for individual rules, and that is a finding about
  the reading, not a reason to re-cut the rule.
- If D2's power in W7 falls more than 10 points below its power in W6, the
  recentring does not buy Hansen's robustness here and that is recorded.
