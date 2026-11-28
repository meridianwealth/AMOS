# CL-219, round 2 — the screen's selection, and which rules the pool must count (pre-registration, 2026-10-14)

Written AFTER round 1 (`design_seed20261014_reps400.json`, `design_seed7_reps400.json`, both adopting D2) and
BEFORE `scripts/mc_cl219_design.py --round 2` ran. Its sha1 goes into `prereg_v2_sha1.txt`. Round 1's decision
stands as recorded; this round asks what it did not.

## What round 1 lacked

1. **Selection.** In the live loop a rule reaches the judge only after the screen and the pilot, both on the
   DEVELOPMENT window — the very window KC4 reads. Round 1 judged every rule. Here a rule reaches the judge only
   when its candidate's development mean is above zero (the live screen's `m_on > m_off`, CL-22, in its simplest
   form).
2. **Which rules the pool counts.** D2's pool held every rule PLANNED on the instrument. A pool of only the rules
   that REACHED the judge is the uncounted-trials failure the method warns against; a pool without the candidate's
   own grid is the narrower reading of R-KILL-4.

## Arms (every other door unchanged)

- **D0** — as round 1 (what runs).
- **D2** — as round 1: own grid + every PLANNED rule's candidate; the candidate must clear the maximum.
- **D2c** — every planned rule's candidate, WITHOUT the candidate's own grid.
- **D2s** — own grid + the candidates of the rules that REACHED the judge only.

Worlds W1–W9 exactly as round 1, with the screen applied; 400 replications; seeds 20261014 and 7.

## Metrics

- `kc4_fwer`: P(any NULL rule reaches the judge AND passes the KC4 door).
- `final_fwer`: P(any NULL rule reaches the judge and passes g1 and the KC4 door).
- `power`: P(the edge rule reaches the judge and passes g1 and the KC4 door).

## Decision rule (fixed now)

1. HOLDS in a world when `kc4_fwer` <= 0.05 + 2 se.
2. ELIGIBLE when it holds in every world.
3. Highest mean power over W4–W8 among eligible arms; within 2 se of the best is TIED.
4. Ties break toward the pool closest to R-KILL-4's ruled definition (*"its own grid plus every other
   configuration the same act evaluated"*): D2, then D2c, then D2s.
5. If D2s is eligible and D2 is not, that is recorded as a finding against counting planned rules, never acted on
   in this round.
6. The adopted arm of this round is what is built only if it is also the adopted arm of round 1 or strictly
   dominates it here (holds where it holds, power not lower by more than 2 se). Otherwise round 1's D2 is built
   and the disagreement is recorded.
