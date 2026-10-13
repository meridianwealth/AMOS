# F13 `BREADTH-AND-THEME` — the break tests owed (pre-registration, 2026-10-13)

Written BEFORE `scripts/mc_f13_breadth.py` ran. Its sha1 goes into
`prereg_sha1.txt`. No decision line moves after a result is seen; a line found
wrong is recorded as wrong, never re-cut.

The rulings read here are all RATIFIED (addendum 533 R1, R2, R3, R5, as revised;
ratification note dated 2026-10-03 in addendum 534's block). Nothing below
changes a ruled number. Each block decides how a ruled WORD is operationalised,
and says what result would make the reading dishonest.

Station-1 measurements that motivated these blocks (our own cache, 3,300 bars,
the 16 hunted families at their fixed candidates, gross, CL-18's five series):

- the capped price book (5 first-pass families) reads effective rank 3.6-4.1
  against 6.9-7.7 for the 16 — a fall of ~3.3, paired block-bootstrap sd
  0.12-0.23;
- leave-one-out contributions span -0.38 to +0.83; `dead_cat` has 0% exposure
  on EURUSD, SPY and XAUUSD and still "adds" ~0.8, because a constant stream's
  correlation is returned as 0.0;
- the live screen passes 7,458 of 9,799 looks in the KC4 pool and records no
  p-value.

## D1 · R2's screen conjunct — "passed CL-76's screen on at least one cell"

Two readings. LITERAL: at least one cell's own calibrated p <= 0.05. BHY: at
least one look of the family survives the ruled phase-end control
(`look_ledger.phase_end_control`, BHY at q 0.05 — CL-77 (a), ruled 2026-10-07)
over every look the family took.

World: a family screened on k in {1, 5, 20, 60, 200} cells. NULL family: every
p ~ U(0,1), independent, and a second arm with looks equicorrelated at rho 0.5
(Gaussian copula). EDGE family: a fraction f in {0.05, 0.10, 0.25} of cells
carry an edge whose per-look power at 5% is 0.5 (z-shift 2.31 one-sided), the
rest null. 4,000 reps per cell, seed 20261013.

- ADOPT BHY iff LITERAL admits the null family at > 0.05 for some k >= 20 AND
  BHY admits it at <= 0.05 (+ 2 Monte Carlo se) at every k, in both arms.
- DROP BHY (and record that the conjunct cannot be made load-bearing) iff BHY's
  power on the EDGE family with f = 0.10 at k = 60 is < 0.50.
- Otherwise record both and keep LITERAL with the finding stated.

## D2 · R5's "may never fall" — what counts as a fall

A membership act (add or remove families) is compared PAIRED: ER(new) and
ER(old) on the SAME window, so window drift cannot read as a fall. A FALL is
declared when ER(new) - ER(old) < -1.645 x the paired moving-block bootstrap sd
of that difference (block 20 bars, 200 resamples). Chosen a priori: one-sided
5%, the estate's ruled level.

World (planted, 3,300 bars, the clustered book of `family_collinearity
.planted_streams`): act A removes a stream identical to another up to rho 0.999
(the true ER change is ~0); act B removes the only member of a distinct
cluster; act C removes one member of a rho-0.85 cluster.

- The FALL rule is HONEST iff act A reads FALL in <= 5% (+ 2 se) of 300 reps and
  act B reads FALL in >= 80%.
- Act C is RECORDED, not decided: under the ruled statistic removing a
  rho-0.85 duplicate is a real fall of the quantity, which is the R3/R5
  collision measured. Its rate is reported either way.

## D3 · Which statistic counts independent bets (REPORTED ONLY — R2/R5 name the statistic)

Worlds with K in {3, 6} true independent sources, each carried by 1-4 streams
at within rho 0.85, plus (i) duplicates, (ii) low-exposure streams (in the
market 5% of bars), (iii) pure-noise streams. Statistics: effective rank (the
ruled one), participation ratio, eigenvalues above the Marchenko-Pastur edge,
and a correlation-cluster count (hierarchical, average linkage, cut at
distance sqrt(0.5 x (1 - 0.5))). Reported: mean and sd of each against K under
each contamination. No statistic is adopted by this block; the ruled one
stays. A statistic that tracks K under (i) and not under (iii) is evidence for
Hussain's reading only.

## D4 · Aggregating the admission delta across instruments

The candidate's delta is measured on every reference instrument in its scope
with >= 3,300 bars. R2 passes on the MEDIAN delta >= 0.5 (chosen a priori: a
family is a breadth source for the estate, not for one series). Planted: a new
theme on 5 of 5 instruments must pass; a variant on 5 of 5 must fail; a new
theme on 1 of 5 (instrument-specific) must fail. HONEST iff all three hold in
>= 95% of 300 reps.

## D5 · A stream with no exposure is not a bet

A zero-variance stream is EXCLUDED from the book and named, never entered with
correlation 0. No exposure floor above zero is imposed (chosen a priori: any
floor is a tuned constant; the exposure is reported beside each stream).
Planted: a book plus an all-zero stream must read the SAME effective rank as
the book alone, exactly.

## D6 · The theme coverage map (CL-32 / CL-33)

Planted permissions, never the live ones: (a) today's permissions -> every
in-vocabulary theme is REACHABLE or LIVE, every out-of-mandate theme OUT;
(b) a futures class planted as signed AND the gate's type list planted without
`future` -> commodity basis carry's requirements are met and it reads
OUT_OF_MANDATE with "a vocabulary act is owed", never LIVE and never REACHABLE;
(c) rates carry stays SHARIA_EXCLUDED under every planted permission;
(d) removing volume data from the permissions makes liquidity UNREACHABLE.
HONEST iff all four hold exactly.
