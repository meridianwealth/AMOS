# Deviation from prereg.md (recorded 2026-10-15, after a 1-rep smoke run and BEFORE the counted run)

A defect in the check, found by running it: STEP swept the pair's correlation over 0.40..0.60
only, which brackets the status-quo cut (0.50) and no other. So S2 (cut 0.70) and S3 (cut
0.30) read a small STEP because their own step sits outside the sweep (smoke: S2 0.025, S3 0.0).
Moving the cut moves the step; it does not remove it. The counted run sweeps 0.20..0.90 in 0.02
steps. This is stricter on S2, S3 and S4 and unchanged for S0 and S1. Nothing else changed:
acts, bars, seeds, reps, draws and the pass bars are as pre-registered. The smoke run's output
is kept as `smoke.json` and is not counted.
