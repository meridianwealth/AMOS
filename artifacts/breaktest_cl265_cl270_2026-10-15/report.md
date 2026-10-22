# CL-265 confirmation and CL-270 re-earn paths — report (2026-10-15, session prod-07)

Asked by prod-35, relaying Hussain. Nothing in the estate was built or changed.

**Files.**
- `prereg.md` was hashed BEFORE any run of this folder's code (`prereg_sha256.txt`).
- Part 1 re-ran the committed `artifacts/breaktest_cl265_2026-10-15/sim.py`, unchanged (`part1_sim_sha256.txt`), on two fresh seeds (`part1_seeds.txt`).
- Parts 2 and 3 are `sim2.py` on two further fresh seeds (`part23_seeds.txt`). It imports the REAL `compute_rung` and `plants_green`.
- The fold is `analyse2.py`, which writes `results.json`.
- The raw run files were not kept. Their hashes are in `runs_sha256.txt`, and they rebuild from the seeds.

## Part 1 — CL-265 candidate F (replay plus a never-lowered row floor): HOLDS

2,400 runs. Each cell gives mean wrongly-open hours (runs with any) / mean wrongly-closed hours (runs with any).

| case | n | B flat COMMANDS | D replay | F replay + floor |
|---|---|---|---|---|
| 1 deleted in stand-down | 2105 | 0 / 0 | 0 / 0 | 0 / 0 |
| 2 deleted in ASK | 502 | 0 / 1362 (502) | 0 / 0 | 0 / 0 |
| 3a everything deleted, stand-down | 2105 | 0 / 0 | 908 (2105) / 0 | 0 / 0 |
| 3b everything deleted, ASK | 502 | 0 / 1559 (502) | 118 (35) / 0 | 0 / 1559 (502) |
| 4a rung torn | 2400 | 0 / 285 (502) | 0 / 0 | 0 / 0 |
| 4c both torn | 2400 | 0 / 285 (502) | 0.1 (1) / 0 | 0.9 (2) / 17 (502) |
| 5b rewound + deleted | 2400 | 0 / 309 (502) | 76 (157) / 0 | 1.3 (5) / 302 (502) |

The pre-registered conditions:
- F1 (zero wrongly-open in 1, 2, 3a, 3b, 4a): passed.
- F2 (5b at or below D, and at or below 10% of A, which is 549 h): passed.
- F3 (zero wrongly-closed in 1, 2, 4a): passed.
- F4 (never more wrongly-closed than B): passed.

**F HOLDS.** Its price, measured as declared:
- It stays closed until a person acts wherever the history was deleted or rewound while the tier was open (3b, 5b).
- A torn last ledger line trips the floor (4c: 17 h on average).

## Part 2 — CL-270: three re-earn paths, plus as-built and one exploratory path

2,400 worlds: 12 cells × 100 runs × 2 seeds, 270 days each, with the true quality alternating GOOD and BAD.

| path | admissible cells (R1 relapse ≤ 2, R2 false-stand-down re-open ≤ 35 d median, R3 effort) | what binds |
|---|---|---|
| P0 as built | 0 of 12 | R2: a false stand-down re-opens never; the median is 195 to 246 days, censored at the run's end |
| P1 owner re-arm | 6 of 12 | R1 in every cell at 2 asks a day: relapse 3.2 to 4.5 answers per caught bad spell (the owner re-arms a truly bad tier 1 time in 5) |
| **P2 plant-only lift after a clean 28-day window** | **12 of 12** | none; relapse 0.0, re-open median 28 to 35 days, effort 0 |
| P3 rated probation | 0 of 12 | R1 everywhere (probation answers reach the owner while bad); R2 and R3 in most cells; and with no ratings (the live record) it is P0 |
| P1b re-arm that restarts the window (EXPLORATORY, outside the rule) | 6 of 12 | R1 as P1, worse (6 to 8 answers) |

**Found by running the model:** a bare re-arm (P1) is undone at the next weekly sweep while the GREEN is still inside the 28-day window. So one false stand-down becomes a chain of stand-downs, each with its own review: about 1.5 acts per stand-down, and about 19 acts per 270 days in Part 3. P1b removes the chain (about a quarter as many stand-downs, for example 347 against 1,453 in the first cell) and pays for it in relapse.

**Recommended by the pre-registered rule: P2.**

## Part 3 — joint: F's floor and the re-earn path

History-loss events arrive about once per 120 days. In variant J1, the owner's re-arm also accepts the floor. In variant J2, the floor's accept is its own act.

| (path, variant) | closed-while-GOOD days per 270 | relapse per caught bad spell (asks 0.3 / 2.0 a day) | owner acts per 270 days |
|---|---|---|---|
| P0, J2 | 151 | 0.22 / 1.05 | 2.1 |
| P1, J1 | 46 | 0.43 / **2.77** | 18.8 |
| P1, J2 | 45 | 0.49 / **2.83** | 21.2 |
| **P2, J2** | **90** | 0.24 / 1.14 | **2.1** (the floor's accepts only) |
| P3, J2 | 132 | 3.24 pooled | 17.6 |
| P1b, J1 (exploratory) | 20 | 0.74 / **4.73** | 9.4 |

The pooled relapse would admit P1 at 46 closed days. Per ask rate, though, P1 breaks R1 at 2 asks a day, as it did in Part 2. Read per cell, which is how Part 2's rule reads, P2 is the only path that meets R1 and R3 everywhere. Among those, the least closed time is P2 at 90 days, against P0's 151.

## Joint recommendation (one, for both rulings)

- **CL-265 (what a lost or unreadable rung file reads): candidate F.**
  - Rebuild the rung by replaying `compute_rung` over the recorded sweeps.
  - Read COMMANDS while either ledger holds fewer rows than the most it was ever seen to hold, until the owner restores or accepts it.
  - The accept is the owner's one act per history loss: about 2 a year in the model's loss rate, not a measured rate.
- **CL-270 (how the tier re-earns ASK): P2.**
  - A stand-down caused only by plants lifts at the first sweep after a full 28-day window with no GREEN plant.
  - It needs no owner act, and it reads only the plants ledger, so F's replay reproduces it exactly.
  - F's floor stays a separate lift (J2), because P2 has no owner act to merge it into.
- **Rating-caused stand-downs stay absorbing under P2.** That is the honest gap. They were rare in this world: 3 or 4 false stand-downs in about 2,200 stayed closed past 200 days. The live record has zero ratings, so they cannot occur today.
- If Hussain wants a route for them, the owner re-arm is the natural one. But the re-arm needs a window restart, or the next sweep undoes it, and it then relapses (P1b). That combination is not break-tested here.

## Limits

- The quality chain, the plant GREEN rates, the ask and rating rates, the owner's review delays and accuracy, and the loss rate are scenario values, not measurements. The live record is 5 sweeps, 1 GREEN and 0 ratings.
- P2's re-open time is bounded below by the ruled 28-day window, by design. A shorter window is a change to ruling (e), not to this path.
- RELAPSE counts answers given while truly BAD after a bad spell was caught. Open-while-BAD hours also include each new bad spell's detection lag, which every path pays and no path here changes.
