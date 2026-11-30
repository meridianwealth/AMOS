# R-CL837-E1 — the run-to-run flake rate of the live-state tests, measured (F234 / CL-837, session A1, 2026-11-30)

**Why this exists.** R-CL837-1 (option B, the live leg of a builder's focused run) was RATIFIED
by Hussain on 2026-11-20 (ledger note 618e2c53) *"with its limits"*, one of them: *"the
run-to-run flake rate E1 is owed"*. The four-step note
`research/R-CL837-1-live-leg-four-steps.md` defines E1 as *"the run-to-run flake rate of the
137 live-state ids on an unchanged commit"* and says it *"decides whether the label can ever
carry weight"*. This note is that measurement. It decides nothing and changes no code.

**Method (derived from data).** `research/measure_cl837_e1_flake.py` runs the estate's own
sealed live lane (`sealed_suite.run`, lane `live`, 8 workers) over every file
`tests/live_state_tests.json` declares (67 files, 137 declared nodes, 186 collected
outcomes), five times back to back at ONE commit, 130e9f06, against the live stores of
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`, on 2026-11-30 between about 17:10Z and
17:47Z. Read-only: the lane's store guard and write fence refuse every store write. A move is
a declared node whose outcome changes between red (failed or error) and passed between two
consecutive runs; skipped pairs are not counted. Raw per-run outcomes:
`research/measure_cl837_e1_flake.json`.

**Sources, graded** (A/B/C/E, addendum 411). The second row was read for the four-step
note on 2026-11-20 and is carried from its step 2 table, not re-read here.

| Grade | What the author sells, or their interest | Source | Finding | Scope |
|---|---|---|---|---|
| A | academic (peer-reviewed, JAMA); the rule is a standard binomial bound, re-derived in every biostatistics text | Hanley & Lippman-Hand 1983, JAMA 249(13):1743-1745, "If nothing goes wrong, is everything all right? Interpreting zero numerators" | with 0 events in n independent trials, the 95% upper confidence bound on the event rate is about 3/n (the "rule of three") | independent trials; here consecutive runs of one node are treated as independent, which a store moving slowly makes optimistic |
| A | academic (UIUC; NSF and DARPA) | Luo, Hariri, Eloussi, Marinov 2014, FSE, "An Empirical Analysis of Flaky Tests", §1 | *"flaky tests waste time when they fail even unaffected by the recent changes"* | 201 fix commits, 51 Apache projects. Why a run-to-run rate on an unchanged commit is the figure a pre-landing red's label needs |

**Result.**

| figure | value |
|---|---|
| runs that RAN | 5 of 5 (403, 417, 415, 378, 375 s) |
| outcomes per run | 186 passed, 0 failed, 0 error, 0 skipped (every run) |
| declared nodes / consecutive pairs | 137 / 548 |
| moves | 0 |
| phi, point | 0.0 |
| phi, 95% upper bound | 3 / 548 = 0.0055 (rule of three; Hanley & Lippman-Hand 1983, JAMA 249:1743, grade A) |

**What it says, and its limits.**
* No live-state node flipped in 37 minutes at one commit. The flake rate is bounded below
  0.0055 per node per run at 95%.
* **The bound does not reach the step-4 gate's critical grid point.** The gate found K3
  failing for both B and G *"wherever phi >= 0.001"*. 0.0055 does not exclude 0.001, so the
  label stays a HINT, as ratified: nothing refuses on it, and this measurement gives no
  ground to change that. Excluding phi = 0.001 at 95% with zero moves needs about 3,000
  pairs, about 22 runs of this lane (about 2.4 hours), chosen a priori from the same rule of
  three. That is not run here: no decision now waits on it, because the label decides
  nothing (K4).
* Every outcome was a pass. A flake that turns a red green cannot show in a window with no
  red, so this measures green-to-red flips only.
* One commit, one late afternoon, minutes apart. Store movement between runs counts as a
  flake here, as it does for the live leg. A day-apart rate is a different figure (the
  four-step note's line 144) and is not measured here.
* The 186 outcomes include undeclared nodes in the declared files. phi is computed over the
  137 declared nodes only.

**Agreement:** the measurement agrees with the ratified reading: the label may be shown and
nothing refused on it. It neither confirms nor refutes the gate's K3 finding at phi = 0.001,
because the bound is wider than that.

**Simulation leg (planted run):** tests/test_cl837_live_lane_check.py (no figure, threshold or policy moves here; the plants are the build's, 27 collected, 27 passed at 130e9f06)
