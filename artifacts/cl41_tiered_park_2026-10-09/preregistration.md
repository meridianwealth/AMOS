# CL-41 tiered park — pre-registration (2026-10-09)

Written BEFORE `scripts/mc_cl41_tiered_park.py` is run. Its sha1 is recorded in the
script, which refuses to run if this file's bytes differ. Nothing below is ruled; it is
the criterion the break test attacks.

## 1. The criterion under test

The park line is unchanged as a verdict. CL-41's prototype parks a cell when even a true
Sharpe-1.5 edge would fail the door more often than it passes, or when the 30-round-trip
pilot window does not fit. A parked cell is not killed.

**Candidates** are the cells that could be helped by data:

- C-SHORT: judged, not passed, and the sample-sufficiency door of its verdict of record
  read SHORT (a finite MinTRL above the holdout, so the holdout Sharpe is above zero).
- C-PARK: cells the prototype parks on depth (span under 4.8 years, so door power at
  Sharpe 1.5 is under 0.50) and cells parked because the pilot window does not fit.

Passed cells are never candidates (CL-140 (b)). NEVER cells are not candidates.

**Tier 1, "FIX NOW — worth the data"**, holds if either clause holds:

- (ii) OWN, the near-pass: C-SHORT, every other gate door PASSED, KC4 passed, and the
  calendar multiple (MinTRL over holdout) is at most **4.0**. The basis for 4.0 is chosen
  a priori: it is `sufficiency_attribution.CALENDAR_BANDS`' second band, two doublings.
- (i) SIBLING: the cell's family has a non-void PASS on a different instrument or a
  different interval.

Everything else in the candidate set is tier 2.

**Order within tier 1** (the milestone proxy): first, cells whose (family, venue) pool
already exists in the paper book, by pooled n descending. The reason is that measure 3,
"repeatable paper outcome", wants one pool at n 30. Then by fetch cost ascending. Tier 2
follows, by fetch cost ascending.

**Judgement after the fetch:** the door is read on a block of data not used to select the
cell. That block is either (F) new calendar sized ex ante, MinTRL-sized at a registered
Sharpe of 1.0 (2.7 holdout-years at 50% power), or (P) a pre-sample backward block with
the configuration frozen and the original boundary fixed by date. Each look is a counted
trial.

## 2. Worlds (planted)

The judge is modelled as follows. The holdout annual Sharpe estimate is drawn from
N(s, 1/H) for H holdout years. H is drawn from the estate's own recorded holdout spans.
The door is the estimate times √H, compared with z(0.95). The other doors pass with
probability q0 for a zero-edge cell and q1 for a true edge, independently. The family
layout copies the estate's: the same families with the same cell counts.

| World | What is planted |
|---|---|
| W0 | null everywhere |
| WS | SCATTERED: 1% of cells carry an edge s ~ U(0.5, 1.5), uniform across families |
| WF | FAMILY-CONCENTRATED: the same number of edged cells, all in 3 families chosen at random |
| WW | WEAK: as WF, but s ~ U(0.2, 0.5) |

- **Door discrimination:** q0 = 0.08 (a priori, near the estate's 5.8 to 12%), with q1 in
  {0.08, 0.3, 0.6}. q1 = q0 means the other doors do not discriminate.
- **Calibration check, reported and not fitted:** each world's pass rate and family
  concentration are compared against the estate's own figures.

## 3. Break tests and the bars that decide them (fixed now)

- **B1, noise.** The lift of tier 1 is P(edge | tier 1) / P(edge | candidate), per clause
  and per world.
  - FAIL-B1 if clause (ii)'s lift is below 1.5 in WF and WS at q1 = 0.3.
  - Clause (i) is reported as chasing noise if its lift is below 1.25 in WS.
- **B2, budget.** With a budget of B fresh looks (B in {10, 25, 50, 100}), compare
  confirmed true edges against false confirmations for these orders: TIERED, OWN-ONLY,
  SIBLING-ONLY, RANDOM, FIFO, COST (fetch cost ascending) and ORACLE.
  - FAIL-B2 if TIERED confirms fewer true edges than RANDOM at any B in WF or WS, with the
    gap beyond the 95% Monte Carlo interval.
- **B3, holdout reuse.** These are the false pass rates of a null tier-1 cell under each
  design:
  - J-REUSE: the old holdout extended by its own shortfall;
  - J-COUNT: backward history prepended, with the boundary recut by count and a grid of
    k = 8 configurations correlated at 0.5;
  - F and P: fresh blocks.
  - FAIL-B3 for a design whose rate exceeds 0.06. The nominal rate is 0.05, plus the
    simulation's margin.
- **B4, uncounted trials.** P(at least one null confirmed) over a batch of B looks, with
  looks uncounted (z of 0.95 each) and with looks counted (Bonferroni over the batch).
  - FAIL-B4 for the uncounted form if the rate exceeds 0.05.
- **B5, near threshold.** The tier-1 count on the estate and clause (ii)'s lift in WF are
  computed at near thresholds {1.5, 2, 4, 10, inf}, and with the near-pass widened to
  allow one other failed door.
  - The result is FRAGILE if adjacent thresholds change the estate count by more than 3x.
- **B6, CL-140.** These conditions are checked:
  - no passed cell is a candidate;
  - for every estate tier-1 C-SHORT cell, its own shortfall block is compared with the
    MinTRL-sized block registered at 1.0.
  - FAIL-B6 if a design sizes the fetch from the cell's own observed Sharpe.

## 4. Verdict rule (fixed now)

- **HOLDS:** no FAIL fires on the primary design (clause (i) and clause (ii), order
  TIERED, judgement F with counted looks).
- **HOLDS WITH FIXES:** FAILs fire only on components that a stated fix removes, and the
  fixed form is measured in the same run.
- **FAILS:** FAIL-B1 fires on clause (ii), or FAIL-B2 fires on the fixed TIERED order.

Seed 20261009. 2,000 replications per world.
