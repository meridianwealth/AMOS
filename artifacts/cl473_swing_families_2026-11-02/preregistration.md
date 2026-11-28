# CL-473 — pre-registration of the admission decision (I6)

Written 2026-11-02 by session adaptive-apex-oneclick-prod-c5, BEFORE any run of
`scripts/mc_cl473_swing_families.py` I6. Its sha1 is in `prereg_sha1.txt`
beside it, and the gate refuses to run I6 when the file no longer hashes to it.

## The question

Should two close-only swing families, `rsi2_trend` (Connors & Alvarez's RSI(2) with
the SMA(200) filter) and `double_seven` (Connors & Alvarez's Double 7s), be
admitted beyond the short-term-reversal first pass on DAILY EQUITY cells, which
takes that theme from 6 to 8 looked variants on such a cell?

The candidate set was chosen from the literature WITHOUT reading any return on
our stores (`research/R-CL473-swing-horizon.md` §2–§3). Only mechanics were
measured (turnover, hold, overlap), so no holdout was read.

## The world (C1's W2 world, `scripts/mc_f08_ratified_limits.py`, with the measured overlaps)

- **Old theme variants:** 6, equicorrelated at rho 0.45 (C1's own value).
- **New variants:** k_new in {0, 1, 2}.
  - Correlation with each old variant: 0.25. Derived from data: the median phi of the
    prototypes' positions against the three reversal anchors over 12 cached
    instruments is 0.19 (`mech_measure.json`). It is rounded UP, because a higher
    correlation is the case more favourable to the false-pass reading being
    small, so 0.25 is the stricter test of the counting.
  - Correlation between the two new variants: 0.37. Derived from data: their
    median phi is 0.367.
- **Other admitted rules on the cell:** 6, at correlation 0.2 with the theme (C1).
- **Re-asks and edge:** R = 6 re-asks, a judged share of U = 0.30, and an edge shift of 2.5.
  These are C1's values.
- **REPS:** 4,000 per arm.
- **The door's bar:** the 95% quantile of the null maximum over EVERY admitted
  (looked) statistic, as the shipped cross-rule door counts the planned set.

## Measured, per k_new

- the family false pass under the null (FWER);
- the power to pass an edge planted in an OLD variant;
- the power to pass an edge planted in a NEW variant.

## Decision rule D-473, fixed now

- **Admit both (k_new = 2)** if and only if the FWER at k_new = 2 has a one-sided
  95% upper bound (p + 1.645 se) at or below 0.05.
  - This is the bar Hussain ruled for widening a theme: CL-254, ledger addendum
    723, "the family false pass stays under its 0.05 limit".
  - It is NOT a "no measurable rise" rule, which he declined there.
- **The power loss on an old-variant edge is REPORTED, never gated,** because the
  ruled bar does not read it.
- **A tie, or a run that cannot compute, goes to the default arm:** no admission.

## The counting twin (the plant)

The same world, with the door's bar computed over the 6 old variants plus the
6 others only, while all 8 theme variants are looked. The pre-registered
expectation: its FWER exceeds the counted door's by more than 2 se. That shows
the counting, not the world, is what holds the bar.

## Seeds

- 20261102 decides.
- 41 repeats.
- The fresh seed is the run day's ordinal, reported only.
