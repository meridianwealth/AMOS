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

## 2. Step 2: sources at the breaks, fetched and quoted

A research leg ran on 2026-12-04. Its fetch tool truncates quotes to about 125 characters, and every PDF
failed, so the depth is marked per row.

| Grade | Source | Depth | Quoted (verbatim) | Bears on |
|---|---|---|---|---|
| A | Dwork, Feldman, Hardt, Pitassi, Reingold, Roth, "Generalization in adaptive data analysis and holdout reuse", NeurIPS 2015; https://arxiv.org/html/1506.02629 | PRIMARY, partial (100k of 159k characters) | "Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself"; §1: for a set fixed in advance "it is easy to account for such multiple testing" ... "However such static approaches do not apply if the estimates or hypotheses tested on the holdout are chosen adaptively"; adaptive means "the choice of hypotheses depends on previous analyses performed on the dataset"; §1.1.1: "The number of queries that Thresholdout can answer is exponential in n as long as the number of times that the analyst overfits is at most quadratic in n." | THE CRUX: reuse matters only when candidates are chosen using earlier held-out answers |
| A | Blum & Hardt, "The Ladder", arXiv 1502.04585; https://arxiv.org/html/1502.04585 | PRIMARY for Thm 3.1 | participants "may begin to overfit to the holdout data that supports the leaderboard"; the difficulty is "its sequential and adaptive nature"; Thm 3.1 error O(log^(1/3)(kn)/n^(1/3)) | adaptive reuse again; a ranking, not a pass/fail gate |
| B | Harvey, "Backtesting", Man Institute (Man Group, an investment manager, sells funds); https://www.man.com/maninstitute/backtesting | SECONDARY (the author's summary of Harvey & Liu 2015) | "Our results show that the multiple testing haircut is nonlinear." "Finally, some judgment is needed specifying the number of tests." | counting every test is the correction; in-sample only |
| C | Hyndman & Athanasopoulos, FPP 3e §5.8; https://otexts.com/fpp3/accuracy.html | PRIMARY (a convention, unmeasured) | "The size of the test set is typically about 20% of the total sample, although this value depends on how long the sample is and how far ahead you want to forecast." | the fraction is a convention everywhere read; nothing measured grounds 20-30% |

**NOT USED, abstract only:** Dwork et al. arXiv 1411.2664 ("assumes a fixed collection of hypotheses to be
tested"); Bailey, Borwein, López de Prado & Zhu 2017, PBO (hold-out techniques "tend to be unreliable"; the
reason was not read); Bergmeir, Hyndman & Koo 2018 (K-fold valid for purely autoregressive models: **argues
against a single last cut**, stationary case only); Cerqueira, Torgo & Mozetič 2020 ("out-of-sample methods
that preserve the temporal order" are most accurate on non-stationary data: **argues for a single
most-recent cut**). **NOT REACHED:** the False Strategy Theorem. **No source was found arguing outright that
reuse is harmless.** The nearest is Dwork et al.'s own concession above (static testing is "easy to account
for"). That stands in as the other-way reading.

### 2.1 What the sources change against step 1

- **The crux moves from the literature to our code.** By Dwork et al.'s own definition, reusing one held-out
  period is harmless if no candidate is chosen using an earlier held-out answer. It is then static multiple
  testing, and counting every test against the noise rate, as step 1's reading (c) does, is the adequate
  accounting. Wear in the dangerous sense needs a READ-BACK: a held-out outcome that steers what is tried
  next on the same period.
- **A first read of the code (2026-12-04, at 4cde567a), recorded and not yet complete:**
  - The spawner's try order, `research/creation_feedback.prior_order`, reads instrument targeting stamps
    (P-R38), not held-out outcomes, and says of itself *"never visible to the judge"*.
  - `min_trades_for` refuses to move a threshold on the sweep's own results: *"a threshold that moved on the
    sweep's own results would be an adaptive trial"*.
  - Outcome readers DO exist: CL-774's retry after a failed held-out read, `family_fade_report` (forward
    telemetry, not held-out), `testing/reentry.py` (reads `bg_failures`).
  - Whether any of them steers a NEW candidate onto the SAME period is step 3's first check.
- Step 1's (b) rise (2.28% to 7.7%) is therefore read in two ways that step 3 must separate. Under adaptive
  read-back it would be wear; with no read-back it is code age or family mix.
- The fraction: no source measures one. Two abstract-only sources disagree on a single most-recent cut, each
  in its own setting. §46.9's 0.25 stands, and any change remains §51's.
