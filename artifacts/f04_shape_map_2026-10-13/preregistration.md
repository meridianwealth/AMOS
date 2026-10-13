# F04 theme-pair selection: pre-registration (2026-10-13)

Written BEFORE `scripts/mc_f04_shape_map.py` I6 was run. Its sha1 goes into
`prereg_sha1.txt`. No decision line is moved after a result is seen.

## Question

Addendum 533 R3 (CL-44, RATIFIED 2026-10-03) caps a theme at TWO variants per
instrument on the first pass. WHICH two is not ruled. Measured before this file
(scratch, 51 random cached daily series, candidate parameters, gross returns):
the a priori pair per theme -- the theme's grade-A known-known anchor plus the
next known-known (momentum: ts_momentum + breakout; reversal:
stretch_reversion + rsi_reversion) -- correlates at 0.55 and 0.69, against
within-theme pairs as low as 0.14 and 0.07.

## Policies compared

- P0: today -- every family of the theme on every instrument (k = 8 / 7).
- P1: the a priori pair (anchor + fixed second known-known).
- P2: the anchor + the partner whose DEV-span return correlation with the
  anchor is lowest on THAT instrument, among the theme's families (second
  moments only; no mean, no P&L sign, no pass record is read).
- P3: the anchor + the lowest-correlation partner among partners whose dev
  exposure (fraction of bars in market) is at least half the anchor's.

## Worlds (real variant return series; planted edges)

For each of the 51 series and each theme, the variants' candidate-parameter
log returns on the last 3,000 bars. Dev = first 70%, judged = last 30%.
- W0 null: returns as they are, each variant's judged in-market returns
  demeaned (no edge anywhere).
- W1 one-variant edge: W0 plus a drift on the in-market bars of ONE variant
  drawn uniformly from the theme, sized d = 0.10 x that variant's in-market sd.
- W2 theme edge: the same drift on every variant of the theme.
Judge: one-sided t of the judged in-market mean, pass at Sidak alpha
1 - 0.95^(1/k), k = variants spawned on the instrument for that theme.
200 reps per world (W1's edge variant and the bootstrap of judged bars are the
randomness), seed 20261013.

## Measures

FWER per (instrument, theme) in W0; power = P(at least one spawned variant
passes) in W1 and W2; for W1 also P(the edge variant is spawned); and the mean
pairwise correlation of the spawned pair (diversity).

## Decision

D-I6: adopt P2 (or P3) over P1 ONLY IF, in BOTH themes: its FWER in W0 is
<= 0.05 + 2 se, its power in W1 AND W2 is >= P1's minus 2 se, and its mean
pair correlation is lower than P1's. If P2 and P3 both qualify, the one with
the higher W1 power wins; on a tie within 2 se, P3 (it cannot pick a variant
that is seldom in the market). Otherwise P1 stands. P0 is reported, never
adopted (the cap is ruled).
