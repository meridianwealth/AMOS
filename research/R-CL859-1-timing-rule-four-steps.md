# R-CL859-1: which rule decides D2 against D1 in the CL-655 gate (four steps)

Session A10, worktree wt-A10, F158-VRP-PATH-CACHE-KEY / CL-859, 2026-12-21. The row's build is at addendum 1398.
Its open choice, R-CL859-1, was self-resolved to the status quo there and carried no four-step note. That is
why F158's close failed A (`handoff_check`, F272 / CL-1043). This note is those four steps. Its source record is
`research/R-CL859-timing-verdict.md` sections 10 and 11 (pre-registration 5febc1b1, run 1
`research/R-CL859-gate/mc_cl859_run1_5febc1b1.json`).

**The choice.**
- **(P)** keep the point ratio, as built.
- **(I)** the paired interval at 15 pairs, as pre-registered.
- **(I+)** the paired interval at 31 pairs (order statistics 10 and 22), pre-registered and re-run before
  adoption.

The decision is `scripts/mc_cl655_vrp_path_key.decide`: D2 only if it is exact AND the upper end of the reading
is under the pre-registered 0.10. No line, scenario or threshold of CL-655 moves under any option.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**Measurements.**
- **M1, run 1's record**, derived from data: 60 runs per state, seeds 655, 20261111 and 20261120, 64 CPUs,
  24 burners in the loaded state.
  - The point rule picked D2 9 times quiet and once loaded. D2's true overhead is about 0.30.
  - The interval rule at 15 pairs never picked D2.
  - The cheap design (shipped against itself, true overhead 0) was picked by the interval rule 54 of 60 times
    quiet and 57 of 60 loaded, so it missed 6 and 3.
  - The cheap design's widest upper bound was 0.165 quiet. The median interval width was 0.115 quiet and 0.052
    loaded.
- **M2, measured on this host on 2026-12-21** with `research/cl859_1/measure_step1.py --reps 5`. The record is
  `artifacts/cl859_1_timing_rule/step1_2026-12-21.json`. The state was quiet apart from peer sessions, with no
  burners. It used the built `_paired_overhead` and `median_interval`, 5 seeds each:

| design | pairs | wall time per reading | median width | widest upper bound | picks D2 |
|---|---|---|---|---|---|
| cheap (true 0) | 15 | 0.17-0.20 s | 0.079 | 0.055 | 5 of 5 |
| cheap (true 0) | 31 | 0.23-0.29 s | 0.053 | 0.055 | 5 of 5 |
| D2 (~0.30) | 15 | 0.30-0.34 s | 0.123 | 0.391 | 0 of 5 |
| D2 (~0.30) | 31 | 0.40-0.47 s | 0.071 | 0.362 | 0 of 5 |

- **Small N: 5 readings per cell.** These widths shape the options and decide nothing. On these five seeds,
  31 pairs cut the median width by about a third on both designs, and cost about 0.1 s per reading.

**Who consumes the decision** (R4 step 4): the CL-655 gate's `run`. It names the design that the VRP path's
cache key ships with (D1_shipped or D2). A D2 pick is a recommendation to change shipped code. A D1 pick keeps it.

| Option | Breaks measured on our stores |
|---|---|
| **P**, the point ratio | **BP1, wrong picks:** 10 of 120 runs picked D2, a design about 30% dearer (M1), 9 of them in the QUIET state. Load is not the only cause, because one timing of a walk is noisy on this host at rest. **BP2:** the point ratio has no width, so a reader cannot tell a near-zero overhead from a lucky draw. The record carries the interval beside it only because CL-859's build put it there |
| **I**, the interval at 15 pairs | **BI1, conservative misses:** the free design was not picked in 6 of 60 quiet runs and 3 of 60 loaded (M1 J3), because the upper bound reached 0.165. A miss keeps the shipped code, so it costs a cheaper design not taken and never a regression. **BI2:** it failed its own pre-registered bar (J3), so adopting it as is would override a RED result by preference |
| **I+**, the interval at 31 pairs | **BI+1, unproven:** the narrowing is measured on 5 quiet seeds only (M2), so whether it cures J3's 6 of 60 is not known. It needs its own pre-registered run, the same 60 by 60 under both states. **BI+2, cost:** about 0.1 s more per reading (M2), and one gate run takes several readings. That is negligible against the gate's runtime. **BI+3, a new number?** 31 and the order statistics 10 and 22 are chosen a priori by the same Thompson (1936) rule as 15. The decision line 0.10 is unchanged. Changing n is a change to the measurement, not to the threshold |

**What step 1 settles.**
- P makes the costly error: it ships dearer code, on 10 of 120 runs.
- I makes only the cheap error, but it failed its own bar.
- I+ is the measured cure for I's width. It is unproven until it runs against the same bar.

*Dated note, 2026-12-21 (session A10), RETRACTING this note as a duplicate (S6):* R-CL859-1's four steps were
already done and READY in `research/R-CL859-1-interval-rule-four-steps.md`, committed 2026-11-30 by this same
session: steps 1-3 at 22fb2e87, 6b670d08 and b08b1a04, the pre-registration at b810c0bc, and results at 091fa17c
and ae5f5d9b (I+r adopted after both runs). ~~This note is R-CL859-1's four steps~~. It is not: it was started
without the S3 check against `research/`, which would have found that note. Drill step 3 was skipped, and that is
named here.
- Its step 1 measurement (`artifacts/cl859_1_timing_rule/step1_2026-12-21.json`) stands as a measurement. It
  agrees with that note's run: 31 pairs narrow the interval.
- **This note is no ruling's four-step note**, and nothing cites it. Addendum 1398's dated note of 2026-12-21
  cites the READY note.
