# CL-219, round 3 — independent re-run after the crash (pre-registration, 2026-10-14, session prod-49)

Written BEFORE `scripts/mc_cl219_design.py` ran on the seed below. Its sha1 goes into
`prereg_v3_sha1.txt`. Rounds 1 and 2 were run by a session that ended in a machine crash; Hussain ruled in
session (2026-10-14, "Verify in place") that its work is unverified residue to be re-verified, not trusted.
This round exists only to re-verify, so it changes NOTHING about the worlds, arms, metrics or decision rules of
`preregistration.md` and `preregistration_v2.md`, which it adopts verbatim.

## What is run

- Round 1 (D0, D1, D2, D3) and round 2 (D0, D2, D2c, D2s), worlds W1–W9, 400 replications, 499 resamples.
- Seed **2718** — chosen a priori, never run by either session before this file was written (the residue's
  records are seeds 20261014 and 7 only; the artifact folder was listed before writing).

## The re-verification decision (fixed now)

1. The crashed session's adoption STANDS only if, on seed 2718, **D2 is eligible in round 1 AND in round 2**
   under the pre-registered rules (holds in all nine worlds: `kc4_fwer` <= 0.05 + 2 se).
2. If D2 is not eligible in either round, the build STOPS: nothing is wired, the finding is recorded, and the
   design question returns to research.
3. If another arm is eligible and strictly more powerful than D2 by more than 2 se on seed 2718, that is
   recorded as a disagreement between seeds, and D2 is still built only if rule 1 holds (the residue's two
   seeds and this one are read together; no arm is adopted on one seed).
4. Independently of the simulation, the SHIPPED door must equal the simulation's D2 arithmetic on the same draws
   (`scripts/mc_cl219_cross_rule_kc4.py` I1) and hold its rate in W3/W6/W9 (I2), or the build stops.
