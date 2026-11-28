# CL-48 link 1 — pre-registration (§0), written BEFORE any simulation ran

*2026-10-16, session prod-f7, assigned by amos-assistant under addendum 763's
dated note. Research and break-test only. Nothing in the loop's decision path
changes. The sha1 of this file is recorded beside it in `prereg_sha1.txt`
before the gate's first run. Any later change is an ADDENDUM file with its
own hash, never an edit here.*

## The question

`adaptive_apex/research/creation_feedback.py` `tier_rerule` computes the
re-ruled 50/35/15 split and RECORDS it. Once every tier has 30 tries
(R-CL14-FLOOR, addendum 702, RULED and held fixed here), what happens to the
re-ruled split?
- **A, present-first:** it is presented to Hussain and applied only on his word.
- **B, auto-apply at the floor:** the loop applies `re_rule`'s split each phase.
- **C, auto-apply under a pre-registered test, with cooldown:** the loop applies
  `re_rule`'s split only when the test below rejects equal survival rates AND
  the difference is material, and never in the phase right after an applied move.

## Facts read before writing this (read-only, 2026-10-16)

1. **Nothing consumes the split.** `adaptive_apex/research/hunt_allocation.py`
   computes `tier_cells` and its plan says *"tier split R-CL-14 reported only"*.
   The tier is DERIVED from each spawn's origin (R-CL-05) and is never
   allocated. So "apply" needs an allocator that spends the split, and no such
   allocator exists. The simulation ASSUMES one, which spends each phase's tries
   exactly by the current split.
2. **The formula has no significance step,** and its baseline is an equal split.
   `tier_budget.re_rule` blends 0.5 x prior with 0.5 x (rates normalised to sum
   to one). Equal rates therefore move the split to about 42/34/24. That was
   measured in `research/R-CL14-TIER-FLOOR.md` §3 and is held unchanged here:
   the formula is not under test, only when its output is applied.
3. **Today the re-rule refuses whole:** unknown_unknown has 0 tries
   (`data/loop_state/bg_tier_rerule.json`, run_on 2026-10-15).

## Fixed inputs, each with its basis (R1)

| Input | Value | Basis |
|---|---|---|
| floor | 30 tries per tier, read from `creation_feedback.TIER_MIN_FORWARD` | RULED, R-CL14-FLOOR, addendum 702 |
| shrinkage | 0.5, the build's `TIER_SHRINKAGE` | a priori in the build, unruled; not varied here |
| base survival per try | 23 / 11,062 = 0.208% | derived from data: every `pilot:`/`judged:` row in `data/loop_state/bg_progress.jsonl` and its FINAL PASSes, 2026-10-16 |
| phase | one calendar quarter; horizon 8 phases | the hunt's own phase tag, as in `scripts/mc_tier_floor.py` |
| paces (tries a phase) | 860; 5,000; 20,000 | 860 is derived from data: 38 dated attempts over 2026-10-13..16, about 9.5 a day, times 91. 20,000 is the 2026-08-28..10-02 pace (`R-CL14-TIER-FLOOR.md` §3). 5,000 is chosen a priori, in between |
| reps per cell | 2,000 | a priori; the MC standard error of a 5% rate is 0.49 points |
| seeds | 20261016 and 7 | a priori; invariant verdicts must agree on both |

## Option C's numbers, each with its basis (R1)

- **Test:** homogeneity of the 3 x 2 table of (survived, not survived) per tier,
  on CUMULATIVE counts. Exact conditional multinomial test (survivors given
  their total, split in proportion to tries) when any expected count is below 5.
  Likelihood-ratio G-test with chi-square(2) otherwise (Cochran's rule). The
  rule is chosen a priori: the exact test is correct at counts this sparse, and
  G is its large-sample limit.
- **Per-look alpha:** 0.05 / 8 = 0.00625. The test is repeated at each of 8
  phases, so Bonferroni over the horizon holds the family false-move rate at or
  below 0.05. Chosen a priori: 0.05 is the estate's usual alpha (R-KILL-4).
- **Materiality:** the ratio of the highest to the lowest tier rate must be at
  least 1.5, each rate estimated as (k + 0.5) / (n + 1) (Jeffreys). Chosen a
  priori: a tier that yields at least 50% more survivors per try is the smallest
  difference worth moving budget. At the measured 0.2% base rate a smaller
  difference cannot be told from noise inside the horizon at the low paces.
  1.25 and 2.0 are REPORTED, not asserted.
- **Cooldown:** after an applied move, the next phase may not move. Chosen a
  priori; a tier-split-specific placeholder that DEFERS to addendum 763's
  general rule (prod-e0's) once ruled.
- **What C applies when it fires:** `re_rule`'s split from cumulative counts,
  unchanged. The formula's target always stays relative to the opening prior,
  so applied moves do not compound.

## A cannot be simulated as a person

The gate bounds A: **A-hold** (he declines every presentation, so the split
stays at the opening) and **A-lag** (he accepts every presentation one phase
later, so A-lag is B delayed by a phase). The real A lies between these bounds,
and the gate grades only the bounds.

## Worlds (true rate multiples of the base, KK / KU / UU)

null: 1/1/1 at base rates 0.208%, 0.1% and 0.4%. Gap worlds: UU 0x; UU 0.5x;
UU 2x; UU 4x; KK 1.5x; KK 2x. Floor world: KK 4x with UU STARVED at 10 tries a
phase whatever the split (it clears 30 in phase 3), pace 20,000.

## Invariants — ASSERTED (each may read RED)

- **I0 (floor held):** in the floor world, no option applies a split different
  from the opening while any tier's cumulative tries are below 30, in any rep.
- **I1 (null: no false re-rule):** for option C, in each null world at each
  pace, P(any applied move away from the opening split over 8 phases) is at
  most 0.05 + 2 x MC SE.
- **I2 (power):** for option C, in worlds UU 0x and UU 4x at paces 5,000 and
  20,000, P(an applied move by phase 4) is at least 0.80, and P(the phase-8
  split is within 0.05 max-abs share of `re_rule` at the TRUE rates) is at
  least 0.80.
- **I3 (cooldown):** under C, no rep applies changes in two consecutive phases.
- **I4 (stable):** every asserted invariant reads the same on both seeds.

## REPORTED, never asserted

- I1's false-move rate for B and A-lag. **Predicted before running:** near 1.0,
  because B moves on the formula's equal-split pull even with zero noise.
  Decomposed into deterministic pull plus noise.
- Power in the other gap worlds and at pace 860.
- Survivors over the horizon per option and world, against A-hold. This is the
  cost of being wrong each way.
- C at materiality 1.25 and 2.0.
- Item 3: the split each option would produce on the REAL counts, with UU's
  hypothetical first 30 / 300 tries.

## Plants — each must read RED on EXACTLY its invariant, the rest GREEN

| Plant | Change | Must be RED on |
|---|---|---|
| `no_test` | C without the homogeneity test | I1 |
| `never_fires` | C with alpha 0 | I2 |
| `floor_5` | C passing a floor of 5 to `re_rule` | I0 |
| `no_cooldown` | C with cooldown 0 | I3 |

## Refutation of the recommendation (written before the numbers)

If C fails I1 or I2 on either seed, C is not recommended, and the note reports
which invariant failed. Nothing about the invariants, worlds, alpha or
materiality is changed afterwards to make C pass. A change would be a dated
addendum file and would be disclosed as post-hoc.
