# R-C8 — joint cadence (the crew pulse can't pulse)

Filed 2026-09-16. Proportionate (Tier-3 store) one-pager.

## Gap
`L.joints` carries hand-off COUNTS but no medians → the crew graph shows "no cadence
history — not pulsing", and `alive.median` reads "not reporting". A joint's pulse rate IS
its measured cadence (MX-28), so without cadence there is honestly nothing to animate.

## Alternatives
- **A. New cadence event-log** recording each hand-off with a timestamp going forward.
  Pure, but EMPTY until events accrue — no immediate value, and the events already happened.
- **B. DERIVE cadence from the dated events already in the ledgers** — bg_passes.run_on
  (Look→Make), registry.verified_on (Make→Prove), findings/work-order dates (Health→work).
  Median inter-event interval = the cadence. Immediate value, reuses stores (R-002 lesson:
  no second copy of state) [S1: all three ledgers carry dates, verified in-repo]. **Chosen.**
- **C. Leave as-is** — that is the gap.

Prove→gate has NO dated history store (t2_status is a snapshot) — it stays honestly
"no cadence" under B. Honest partial coverage, not a faked number.

## Break-test of B (lie/die/drift)
- **Lie**: same-day clustering → many events one date → median interval 0 → a meaningless
  fast pulse. Guard: require ≥5 DISTINCT dates before reporting; median over distinct-date
  intervals; floor at a plausible minimum.
- **Die**: ledger absent → no cadence (the existing gate holds).
- **Drift**: a new hand-off event type → the deriver reads dates generically (any ISO date
  field), so it extends without code change; a malformed date is skipped, counted.

## MC (scripts/mc_joint_cadence.py, seed 20260916)
1. Synthetic event dates at a known spacing (every 3 days) → assert derived median ≈ 3d.
2. Clustered dates (<5 distinct) → assert NO median (honest gate), never 0.
3. Irregular spacing → assert median is the true median of the gaps, robust to one outlier.
Scenario cross-check: covers the three break-test cases (clustering, absence, irregularity).

## Emit shape
`_joints` gains a median where derivable, emitted as "median N.N h" so the UI's existing
`cwJoints` parser (`median\s*([\d.]+)\s*(h|m)`) reads it and the graph pulses at that rate.
`alive.median` reads the same derivation. No contract change (joints stay [name, text]).
