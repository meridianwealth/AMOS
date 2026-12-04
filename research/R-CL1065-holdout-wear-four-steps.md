# R-CL1065-1: how worn is each instrument's one held-out period, and is one 25% cut right, the four steps

Cluster F217-TIMING-LEAK-AND-ROLLING-HOLDOUT, row CL-1065 (logged by amos-assistant on Hussain's word,
2026-12-04). Session A10, worktree wt-A10, 2026-12-04. Research first; no claim (A13 holds the cluster for
door lines).

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The claim: vault `05-build/open-items.md`, CL-1065, *"the SHARED use of one held-out period by every candidate
across sweeps, families and re-runs is not counted or measured anywhere"*. Step 2 (the failing thing's own
docstring): `adaptive_apex/research/holdout.py` carries `HOLDOUT_FRACTION = 0.25` as ARCH-06 §46.9's own figure.
Step 5 (the store): `selection_overfit.holdout.reads_of_this_holdout` and `holdout_discipline.reads_before`
already count reads, but per CELL (instrument, family, interval), not per held-out PERIOD (instrument,
interval). **That partial count is the finding (R4 (b)):** the uses of one period across families are counted
nowhere, so the row's claim survives.

## Classification

A measurement, not a change. Any change to §46.9's held-out (the fraction, or one cut) is a §51 amendment and
Hussain's (R3), never taken in a build. A new criterion in the judge would be a new number in a decision path,
so a HALT class.

## 1. Step 1: break each option alone, on our stores

Measured by `research/R-CL1065-gate/step1_measure.py` (read-only, live root, 2026-12-04); output
`research/R-CL1065-gate/step1_run.log`. Derived from data. The held-out test is g1's `sample_sufficiency`
door, the only g1 door that reads the cut (`scripts/loop_background.py` 2631-2640, 2837, 2880). KC4 SPA reads
the development window.

### 1.1 What the stores say

- 7,108 judged rows (`bg_failures` 7,051, `bg_passes` 57) over **1,448 held-out periods** (instrument,
  interval). Uses per period: median 4, max 64 (DOGE-USD.CC 1h). 143 periods have 10 or more uses.
- Held-out door PASSED by order of use on its period: **1st use 2.28%** (33 of 1,448), **2nd–5th 7.76%**
  (264 of 3,402), **6th–20th 7.73%** (153 of 1,980), **21st–100th 0.36%** (1 of 278).
- The judge on honest NULL plants (`data/plants/verdicts_*.jsonl`, matched to `truth_*.json`): **held-out door
  PASSED 16 of 168 (9.5%)**, **final pass 2 of 192 (1.04%)**.
- Live: held-out door 451 of 7,108 (6.3%), **final 57 of 7,108 (0.80%)**. At the NULL final rate, 7,108
  judgements would yield **~74 false passes; 57 were observed.**

### 1.2 (a) As built: no wear reading (the per-cell read counts only)

**Breaks.** It cannot see the 1st-use vs later-use difference above: the count is per cell, and a period's
2nd use is usually a different family's 1st read of its cell.

### 1.3 (b) Read wear as the held-out pass rate by order of use on the period

**Breaks as a wear reading on its own.** The rise from 2.28% to 7.7% is the shape wear predicts. It is
CONFOUNDED: the order of use is also time. A period's 1st use is its oldest judgement, under older judge code,
and the families swept first differ from later ones. The 21st+ band's fall to 0.36% runs AGAINST wear. The
measure needs the confound removed before it can be read.

### 1.4 (c) Read wear as observed judged passes against the expected false passes at the NULL rate, per period

**Holds in aggregate, breaks per period.** In aggregate, 57 observed against ~74 expected: the live final pass
rate (0.80%) is NOT above noise (1.04%). That is no evidence of reuse inflation; it is no evidence of edge
either. Per period, expected false passes at 64 uses are 0.67, so a single pass cannot be read. The NULL
rate is measured on synthetic `PLANT-*.US` series, not on our instruments or intervals: its transfer is
unmeasured (R4 (c): that is an absence, never a bound).

### 1.5 (d) Replace the one 25% cut with fresh periods (rolling, R-CL-18's window)

**Not testable as a reading; it is a §51 change.** Step 1 notes only that 143 periods carry 10+ uses, so
a rolling cut would retire most uses' period within the paper window. Carried to step 3 as an option for
Hussain, never built.

### 1.6 What survives, and what step 2 must answer

(c) survives as the honest headline: the aggregate is at or below noise. (b)'s rise needs de-confounding
(compare within one judge-code version and one family). Step 2 must answer:
1. How does the literature measure reuse of a holdout: reusable holdout / thresholdout (Dwork et al. 2015),
   adaptive data analysis bounds?
2. What does it say about the fraction and about a single cut?
3. At least one source arguing that reuse is harmless when every use is counted (e.g. a multiple-testing
   view in which the per-test correction suffices).
