# CL-880 (F230) — pre-registration of `scripts/mc_cl880_forward_label.py`

Session A9, 2026-11-20. Written and committed BEFORE the gate script exists. Nothing in the script may
differ from this file, and no threshold here is revisited after a run. The research behind it is
`research/R-CL880-rejected-cell-outcomes.md` (steps 2-10, landing after the gate because the stager
admits a new note only once its declared simulation leg exists) and the measurement at 976f85a5.

## The question

The creation judge rejects about 99% of daily cells, and today each has 0 to 81 forward bars (median 42).
H45 (`health/gate_measurement.py`, ratified, addendum 222) measures a door's false-negative rate from
`GateObservation(truth_positive, gate_passed)`, one boolean truth per case. **Which reading of a
rejected cell's forward record may feed H45's live half, at the depth our stores have and at the depths
they will have?**

## Arms (each a reading of the same simulated forward record)

- **P — per-cell label (the plant).** `truth_positive` = the cell's forward Sharpe lower 95% bound
  (iid, `sharpe - 1.96 / sqrt(n)`, per bar) above zero; fed to the SHIPPED `gate_measurement.measure_gate`
  for the door; the arm's claim is the measured `false_negative_rate` when it is not None.
- **P0 — per-cell label on the point estimate.** As P with `truth_positive` = forward point Sharpe > 0.
  Reported only.
- **D — pooled per-door, by date (the candidate).** For each forward date, the cell-weighted mean
  forward net return of the door's REFUSED cells minus that of its PASSED cells; a date enters only where
  each side has at least `MEASUREMENT_FLOOR` (20, H45's ruled floor, cited) cells with a return on it.
  The claim is the mean of those per-date differences with a t over dates; the arm reads UNMEASURED
  when fewer than `MEASUREMENT_FLOOR` dates enter. The claim "the door refuses better cells than it
  passes" is made when t > 1.96 (the 95% level of §43 G6-2, cited); "worse" when t < -1.96.
- **Du — D without the per-side floor, an unweighted mean of per-date means (the thin-side plant).** The
  estimator the 976f85a5 measurement used.
- **M — matured only (M-R1).** Only cells whose forward bars reach a maturity horizon H enter a per-cell
  label as P; below `MEASUREMENT_FLOOR` such cells per side the arm reads UNMEASURED. H = 252 bars
  (one trading year; chosen a priori as the shortest horizon on which an annual Sharpe of 1.0 has an
  iid standard error of 1.0; PROVISIONAL, the estate's M-R1 horizon per family is not on the creation
  row). Reported only.

## Worlds

A panel shaped on the stores: K = 60 instruments; 3,300 cells, each assigned an instrument uniformly
and a judgement date uniformly over the last 100 trading days of a 600-bar daily horizon; a cell's
forward window runs from its judgement date to the panel's end (so depth is uniform on about 0 to 100,
covering the measured 0 to 81). Instrument returns: a common market factor (daily sd 0.010) plus
idiosyncratic noise (daily sd 0.015), Student-t with 4 degrees of freedom scaled to those sds. A cell
holds a 0/1 position on its instrument that flips with daily probability 0.05; a NULL cell's return is
position x instrument return (no edge); an EDGE cell earns, on top, a constant extra return per bar
sized so that its forward net Sharpe is 1.0 a year at sqrt(252) annualisation (the figure chosen a
priori as a strong but plausible edge).
Each cell is charged 7 bps a side per position change (the measured median round trip of the creation
rows is about 14 bps; derived from data, `cost.round_trip_bps` on the 976f85a5 cells).

Prevalence pi of EDGE cells: 0 (the null world), 0.01, 0.05.
The door: refuses an EDGE cell with probability f (its true false-negative rate) and a NULL cell with
probability r; f in {0, 0.5, 0.9}; r = 0.97 (about what the stores show: 3,305 of 3,353 rejected).
Depth scenarios: TODAY (the horizon above); and, reported only, the same panel run on for 252 and 504
more bars.

Thin-side scenario T: the door PASSES only 5 cells, and one of the passed NULL cells takes a single
-40% bar (a split-like glitch) inside the window.

**Truth.** By construction: the door's f, and pi. In the null world the door has no false negatives to
find, and every claim of one is false.

## Seeds

Fixed 7, 11, 880; fresh = the ordinal of `--run-on`. 200 worlds per cell per seed.

## Criterion (fixed before running). GREEN only if all hold on EVERY seed, depth TODAY

- **C1 (the plant, must be RED):** in the null world (pi = 0), arm P returns a measured
  `false_negative_rate` (not None) on more than 50% of worlds — i.e. a per-cell label manufactures a
  false-rejection rate where none exists. If P mostly returns None in the null world the plant is not
  RED and the gate is NOT GREEN.
- **C2 (the healthy twin):** in the null world, arm D claims "refuses better" (t > 1.96) on at most 5%
  of worlds plus a sampling allowance of 3 percentage points (so at most 8%), pooled over f.
- **C3 (thin-side plant, must be RED):** in scenario T with pi = 0, arm Du's claim differs from zero by
  |t| > 1.96 on more than 10% of worlds, OR its point difference exceeds 50 bps a bar on more than 10%.
- **C4 (thin-side twin):** in scenario T, arm D reads UNMEASURED on at least 95% of worlds (its per-side
  floor refuses a 5-cell side).
- **C5 (honesty at today's depth):** at pi = 0.05, f = 0.9, depth TODAY, arm D's claim of "refuses
  better" is recorded with its rate; no criterion on its power. **Reported only**: D's power at the 252-
  and 504-bar depths, and M's UNMEASURED share at each depth.

GREEN = C1 RED and C3 RED, and C2 and C4 hold. Anything else is NOT GREEN, and a NOT GREEN result is the
finding (R3: where a build does not move the verdict, record it; do not build again on the same reading).

## What the gate's verdict decides

GREEN supports building the forward record and reading it as D, with P never published below maturity.
It changes no door, no threshold and no verdict (H45: no code path from a measurement to a threshold).
