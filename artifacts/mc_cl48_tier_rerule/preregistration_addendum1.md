# CL-48 link 1 — pre-registration ADDENDUM 1 (2026-10-16), the ASSESSMENT leg

*Written after the first gate runs and BEFORE any run of the assessment leg.
Its sha1 is in `prereg_addendum1_sha1.txt`. `preregistration.md` is unchanged
and still governs I0 to I4.*

## Why this addendum exists — the re-scope, verbatim

Hussain, relayed by amos-assistant: *"can you do it so it should be applying
the split itself as well. and we should be able to assess how well the split
works. this is what core intelligence is and this is where we need to spend our
time"*. A becomes the control arm only. The question is now HOW the loop
applies the split itself (B or C) and HOW the applied split is ASSESSED.

## What was seen before writing this (disclosed)

- Gate seeds 20261016 and 7. C: I0, I1 and I3 GREEN. **I2 RED in one cell**,
  `uu_0x@5000` (moved by phase 4: 0.6415 and 0.659, bar 0.80). B and A-lag move
  in 100% of null worlds.
- Survivors per option and world. C at materiality 1.25 and 2.0. The real-record
  splits (`real_record.json`).
- One development run at seed 1, 40 reps, which showed the same I2 shortfall
  (0.75). It was deleted before the full runs, and is disclosed here.

**C is NOT redesigned to pass I2.** A per-tier one-vs-rest test (C') was worked
on paper and NOT run. At 5,000 tries a phase a dead UU at 15% share sees about
35 total survivors by phase 4 (4,250 KK+KU tries a phase x 0.208% x 4). An
exact conditional test at alpha 0.05/(8 x 3) needs 0.85^S < 0.00208, i.e.
S >= 38. The 2-df omnibus at 0.00625 needs S >= 32 one-sided. Both sit at the
data's information limit. I2's bar of 0.80 by phase 4 was set too high for
that cell. The bar is not changed; the RED stands and is reported.

## The definition, fixed before measuring

**"The applied split WORKS over an assessment window"** iff survivors per try
under the applied split exceed survivors per try under the ruled 50/35/15
baseline over the same window, with the one-sided 95% lower bound on the
difference above zero. "Survival" is the creation FINAL PASS that `tier_counts`
counts today. Forward survival replaces it once forward outcomes exist, which
is addendum 702's open LIMIT and is not decided here.

**Window:** the phases between one applied move and the next, minimum 1 phase.
Simulated as W = 2 phases. A placeholder that DEFERS to addendum 763's general
rule (prod-e0).

## The two estimators

- **E1, computed counterfactual.** All tries run at the applied split a. Then
  gain = sum_t (a_t - b_t) x k_t / n_t, with variance
  sum_t (a_t - b_t)^2 x r_t(1 - r_t) / n_t, r_t = (k_t + 0.5)/(n_t + 1).
  It assumes no interference: a tier's rate does not depend on its share.
- **E2, switchback.** Each phase is K = 10 blocks (sweeps). Each block is
  assigned, by seeded randomisation, exactly half to the applied split and half
  to the baseline split. gain = S_a/N_a - S_b/N_b, with binomial variances
  (Jeffreys). This follows Bojinov, Simchi-Levi & Zhao 2023 (Management Science
  69(7)), switchback designs under carryover. Blocks here carry no carryover by
  construction, which is a stated limit.
- Both declare WORKS iff gain - 1.645 x sd > 0.

## Interference ("crowding") worlds

A tier's rate in a block = r0_t x (x_ref_t / x_t)^gamma_t, where x_t is the
tier's tries in that block and x_ref_t its tries at the baseline split. gamma
is set on UU only, in {0.25, 0.5, 1.0}; gamma = 1 means UU yields a fixed
number of survivors whatever it is given. gamma = 0 is stationary. Chosen a
priori to bracket the case from no diminishing returns up to full saturation.
Measured rate dependence for the estate's tiers does not exist.

## The applied split in each assessment world

The split C or B would converge to: `re_rule` at the rates SEEN AT THE
BASELINE share (the world's r0). Worlds: null (applied = B's equal-rate target,
about 42/34/24, true gain 0); uu_4x; uu_0x; kk_2x; uu_2x with gamma 0.25, 0.5
and 1.0. TRUE gain is computed exactly from the world's rate functions at each
split.

## Invariants — ASSERTED

- **J1 (no false WORKS in the null):** in null at each pace, P(WORKS) is at
  most 0.05 + 2 x MC SE, for E1 AND E2.
- **J2 (interference does not fool the verdict):** in every crowding world
  whose TRUE gain is at most 0, E2's P(WORKS) is at most 0.05 + 2 x MC SE.
  **E1 is REPORTED here, predicted to exceed the bound where gamma makes the
  true gain negative but small.**
- **J3 (power):** in uu_4x (stationary) at pace 20,000, P(WORKS) is at least
  0.80 for E2 and for E1.
- **J4 (stable):** J1 to J3 read the same on seeds 20261016 and 7.

## REPORTED, never asserted

Power at paces 860 and 5,000. E1's bias against the true gain in each crowding
world. Switchback's cost: the true survivors forgone by running half the
window at the baseline. Dispersion of the UU share under B and C in the null
(B's share swings).

## Plants — each RED on exactly its invariant

| Plant | Change | RED on |
|---|---|---|
| `no_bound` | WORKS on the point estimate > 0 | J1 |
| `e2_is_e1` | E2's verdict replaced by E1's | J2 |
| `never_works` | WORKS never declared | J3 |

## Refutation

If E2 fails J1, J2 or J3 on either seed, the switchback is not recommended as
the verdict. E1 alone is then reported as an assumption-bearing reading, never
a verdict. Nothing above is changed afterwards. A further change would be
addendum 2, disclosed.
