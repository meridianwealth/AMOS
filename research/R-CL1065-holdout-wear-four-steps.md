# R-CL1065-1: how worn is each instrument's one held-out period, and is one 25% cut right, the four steps

Cluster F217-TIMING-LEAK-AND-ROLLING-HOLDOUT, row CL-1065 (logged by amos-assistant on Hussain's word,
2026-12-04). Session A10, worktree wt-A10, 2026-12-04. Research first; no claim (A13 holds the cluster for
door lines).

**Four-step: step 4 of 4**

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
- The fraction: no source measures one. Two abstract-only sources (both NOT USED, abstract only) disagree on a single most-recent cut, each
  in its own setting. §46.9's 0.25 stands, and any change remains §51's.

## 3. Step 3: refined options and the recommendation

Measured by `research/R-CL1065-gate/step3_measure.py` (read-only, live root, 2026-12-04); output
`research/R-CL1065-gate/step3_run.log`. Derived from data.

### 3.1 A correction to step 1, found here

Step 1's 1st-use rate of **2.28% is an artefact of my own measurement.** `step1_measure.py` sorted each
period's rows as tuples `(run_on, door, final)`, so rows sharing a `run_on` (one sweep writes many) were
tie-broken by the door's STRING, and "FAILED" sorts before "PASSED". A failed row was therefore always
counted first. Sorted by `run_on` alone (stable, in store order), the 1st-use rate is 79 of 1,448 (5.5%),
against 7.3% for the 2nd–5th and 6.1% for the 6th–20th uses. Step 1's section 1.3 rise is therefore mostly
gone. Step 1 stays as written, per this note's own append-only use; this paragraph is its correction. The
step skipped was the measurement's own check: rows with equal times have no order, and none should have
been invented.

### 3.2 What the de-confounded reading shows

- By convention version: version None 6.2% / 7.8% / 6.3% / 0.4% (1st / 2–5 / 6–20 / 21+); version 1
  1.0% / 5.0% / 5.3% / 0%.
- By run month (the largest): September 5.7% / 6.9% / 3.5% / 0.5%; November 1.0% / 5.8% / 5.2% / 0%;
  October 13.0% / 8.5% / 11.8% / 0%.
- By family it is mixed: some rise (divergence 0% → 14% → 17%, stoch_rsi 4.8% → 9.2% → 14.9%), others fall
  (ts_momentum 8.1% → 5.2% → 1.5%, ma_crossover 3.8% → 5.0% → 2.0%).
- **There is no consistent rise with order of use within a stratum.** The 21+ band is about 0% everywhere,
  and those are a few periods (DOGE-USD.CC sub-day and similar), so an instrument effect is not separable
  from an order effect.
- With step 1's aggregate (0.80% judged final passes against 1.04% on NULL plants), **no wear in the
  dangerous sense is visible today.** That is a reading of what has happened. It is not a bound on what
  could (R4 (c)): no store measures adaptive read-back, and the NULL rate's transfer to our instruments is
  unmeasured.

### 3.3 Read-back, the crux from step 2

- Non-adaptive, as read: the spawner's try order (`prior_order`, *"never visible to the judge"*) and the
  pilot's thresholds (`min_trades_for`).
- CL-774's retry reads a held-out FAILURE back, then requires a block of NEW bars before a counted retry.
  The boundary is `int(total * (1 - 0.25))`, so as a series grows the held-out period moves forward and
  overlaps, but is not identical to, the one that failed. This IS a read-back onto an overlapping period,
  bounded by the MinTRL block (R-CL774-1 (d)). The wear reading must count it.
- `testing/reentry.py` reads `bg_failures`, and `family_fade_report` reads forward telemetry. Whether either
  steers a new candidate onto the same period is not settled here. The wear reading names both as possible
  read-backs, and the gate plants that case.

### 3.4 The refined options

- **R-a (as built):** per-cell read counts only. Dropped: it cannot see a period's uses across families.
- **R-b (recommended):** a WEAR READING, record only, no criterion. Per held-out period (instrument,
  interval, boundary as derived from `data.consumed` and `performance.holdout.n`):
  - uses, held-out door passes and judged final passes, against the expected false finals at the judge's
    own NULL-plant rate with a binomial upper bound;
  - one aggregate line (observed against expected);
  - read-backs named per use (a retry after a failure, a re-entry).
  It is reported beside the health checker's plant tally and decides nothing.
- **R-c:** a Thresholdout-style budget on each period (Dwork et al.). Dropped here: it changes what the
  judge reports, which is a new number in a decision path (HALT), and §46.9's held-out is §51's.
- **R-d:** a rolling or multiple cut. Not built; a §51 amendment, raised to Hussain with this note as its
  evidence, never taken with a build (R3).

### 3.5 Break-test before adopting (addendum 411's seven items)

- **Reused holdout:** the reading counts it; this is the row's own subject.
- **Hindsight labels:** none; a use is counted at its own run time.
- **Small N per cell:** a median of 4 uses per period, so a per-period reading is mostly UNREADABLE. R-b
  reports the binomial bound, and reads a period only above a stated use count. The aggregate carries the
  signal.
- **Uncounted trials:** the reading adds no trial; it reads the existing rows.
- **Cost differences:** none; the held-out door is cost-free (sample sufficiency).
- **A settled ruling it re-opens:** none. §46.9's fraction is untouched, and R-CL774-1 (d)'s retry is
  counted, not changed.
- **An existing module it duplicates:** `selection_overfit` counts reads per CELL, and R-b counts per PERIOD.
  It extends that module's holdout block rather than adding a new one (step 4's build). `plant_weekly` supplies
  the NULL rate, read, not copied.

### 3.6 The recommendation

**R-b.** Build the per-period wear reading as a record only. Today it reads NOT WORN in aggregate: 57
judged passes against ~74 expected from noise. Raise R-d (the cut itself) to Hussain as a §51 question with
this note as its evidence, never in this build. Step 4 pre-registers the gate: a planted WORN period
(candidates steered by earlier held-out answers) must read worn, and a FRESH twin (the same number of
non-adaptive uses) must read fresh.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1065_holdout_wear.py` exists)

The gate this governs is `scripts/mc_cl1065_holdout_wear.py`. It is committed alone after this, and is not
edited before the results. Everything below is fixed now.

### 4.1 What is under test

R-b's wear reading on ONE held-out period: flag WORN when the observed held-out passes over U uses exceed
the one-sided 99% binomial upper bound at the no-wear pass rate p0. The test is whether it tells adaptive
reuse from non-adaptive reuse.

### 4.2 World (fixed)

- One held-out period of H = 500 bars, returns r_t ~ N(0, 1): pure noise, so every pass is false.
- K = 10 noise features x_t ~ N(0, 1), independent of r.
- A candidate is a weight vector w; its position is sign(w·x_t); its held-out return is position × r_t.
- A held-out PASS is the one-sided t-statistic of those returns > 1.645 (a stand-in for the held-out door).
- Per draw a fresh period is drawn. D = 200 draws per (arm, U). U ∈ {20, 64, 200}: 64 is the most-used
  period on our stores (step 1).

### 4.3 Arms

- **GREEN twin T-FRESH (non-adaptive):** U candidates, each w drawn i.i.d. N(0, I), independent of every
  earlier answer.
- **RED plant P-WORN (adaptive read-back):** the first w is drawn as in T-FRESH. Each next candidate is the
  best-so-far w (by held-out t-statistic) plus N(0, 0.3²·I) noise. That is the read-back: each choice uses
  earlier held-out answers.
- **same_path:** both arms are scored by the same `reading()` call. p0 is the T-FRESH pass rate measured in
  the gate on its fixed seed, as production would use the NULL-plant rate.

### 4.4 Seeds

Fixed 1065 and 20261204. One fresh seed is passed by `--seed`, and must differ from both fixed seeds: the
gate refuses with exit 2 if it does not. The rule must hold on all three.

### 4.5 The decision rule (fixed now)

**ADOPT R-b** if and only if, on every seed:
1. T-FRESH is flagged WORN in at most 5% of draws at every U; and
2. P-WORN is flagged WORN in at least 90% of draws at U = 64 and at U = 200.

U = 20 is reported and is not a criterion: the power there is what the stores' median of 4 uses already
says is low. If (1) fails, the reading cries wolf and is NOT adopted. If (2) fails, it cannot see wear at
our scale and is NOT adopted. Each failure is reported as found, and nothing is re-run with changed worlds.

### 4.6 Store replay (reported, not a criterion)

The gate also prints the aggregate reading on the live stores: judged finals against expected false finals
at the NULL-plant final rate, with the same binomial bound.

## 5. Step 4 results, against the pre-registration at e098dabb (gate committed alone at 4d5aba11)

**Simulation leg:** scripts/mc_cl1065_holdout_wear.py (R24 literal; run at 4d5aba11, output
`research/R-CL1065-gate/run_4d5aba11.json`, seeds 1065, 20261204 and fresh 2026120414).

**Verdict by the pre-registered rule: NOT ADOPTED.** Both clauses failed on every seed. p0 (T-FRESH's single
use pass rate, measured in the gate) = 0.045.

| U | bound (passes reading WORN) | T-FRESH flagged (≤ 5% required) | P-WORN flagged (≥ 90% required at 64, 200) | mean passes fresh / worn |
|---|---|---|---|---|
| 20 | 5 | 0.5–2.0% | 19–24.5% (not a criterion) | ~1.0 / ~2.8 |
| 64 | 8 | **5.5–8.0%** | **55.5–61.5%** | ~3.3 / ~19.4 |
| 200 | 17 | **11.5–13.5%** | **78.0–78.5%** | ~9.9 / ~96 |

**Store replay (reported, not a criterion):** 7,108 judged, 57 final passes; NULL-plant final rate 2 of 192
(0.0104), so 74.0 false finals expected and the bound is 96. The reading says NOT WORN. By this gate's own
results, that reading is not one to lean on.

**What failed, and why (the finding, R3):**
- **The binomial count is the wrong null for reuse of ONE period.** Uses of one held-out period share its
  single noise path, so their passes are CORRELATED. A fresh rule that happens to fit the period's noise
  makes its near-relatives fit too. The count of passes is therefore overdispersed against Binomial(U, p0),
  and a non-adaptive period crosses the bound in up to 13.5% of draws. A per-use noise rate (here, or the
  NULL-plant rate in production) does not count independent tries. This applies equally to step 1's
  aggregate comparison (57 against ~74), which therefore stands as a description and NOT as evidence of
  "no wear". Step 3's "reads NOT WORN" is withdrawn to that weaker form.
- **Adaptive wear is visible in the MEAN (6–10x more passes) but bimodal per period.** The hill-climb either
  takes off or stalls, so a per-period count misses up to 44% of worn periods at U = 64.

**Agreement:** the legs agree that reuse is harmless only without read-back, and that per-cell counting cannot
see a period's uses: the literature (Dwork et al.) by definition, the code by the per-cell keys, and the
simulation by P-WORN's 6–10x mean. **They disagree on the instrument:** step 3 assumed a binomial count against
a per-use noise rate would read wear, and the simulation breaks that assumption at the correlation the
literature's static case does not discuss.

### 5.1 What this does to R-CL1065-1

R-b is NOT adopted and nothing is built. Per R3, the build that would not move the verdict is not attempted
again on the same reading. What the evidence points to, for a FRESH pre-registration and never in this act:
a per-period null drawn on the period ITSELF (fresh random rules re-scored on that period's own held-out
bars, so the correlation is in the null), in place of a per-use rate. R-d (the cut itself) is raised to
Hussain as a §51 question, with this note as evidence. The reading is not one to rest a "not worn" on today.

*Dated note, 2026-12-04 (session A10), after `tools/refetch_check.py`'s independent run
(`R-CL1065-holdout-wear-four-steps.refetch.json`):* all four external rows of section 2 read **SUMMARY-ONLY**.
The checker saw their quotes only through a fetch tool's summary, so section 2's PRIMARY depth is
unconfirmed verbatim, and the rows are listed for Hussain by the record's own rule. The verdict does not lean
on them: NOT ADOPTED rests on the pre-registered simulation (section 5) and the store measurements, grade D.

## 6. Step 4: pre-registration, run 2 (committed BEFORE its gate `scripts/mc_cl1065_period_null.py` exists)

Run 1 (section 5) failed because a binomial count against a per-use rate ignores the correlation of uses
that share one period. Run 2 tests the reading section 5.1 named. Its gate is
`scripts/mc_cl1065_period_null.py`, committed alone after this and not edited before its results.
Everything below is fixed now.

### 6.1 The reading under test (R-b2)

For one period with U observed uses and k observed passes, draw M = 100 null use-sets. Each is U FRESH random
rules (w ~ N(0, I)) scored on the period's OWN held-out bars and features, so the null carries the period's
correlation. The reading is WORN when k exceeds the 99th percentile of the null's pass counts (strictly
greater).

### 6.2 World, arms and seeds: as run 1 (section 4.2 to 4.4), unchanged

H = 500, K = 10, U ∈ {20, 64, 200}, the same T-FRESH twin and P-WORN plant (step sd 0.3), and the same pass
(one-sided t > 1.645). **D = 100 draws per (arm, U)**, not 200, chosen a priori for run time (the null
multiplies the work by M). Fixed seeds 1065 and 20261204, and one fresh seed by `--seed`, refused (exit 2)
if it equals a fixed seed or run 1's fresh seed 2026120414.

### 6.3 The decision rule (fixed now)

**ADOPT R-b2** if and only if, on every seed:
1. T-FRESH is flagged WORN in at most 5% of draws at every U; and
2. P-WORN is flagged WORN in at least 90% of draws at U = 64 and at U = 200.

If either fails, R-b2 is NOT adopted and is reported as found. No third reading is tried in this note.

### 6.4 What is NOT claimed

The gate's null re-draws rules from the gate's own generator. In production the null would need rules from
the creation loop's own family generators on the instrument's own features. Whether that generator's
fresh rules are as correlated as a period's real uses is not tested here, and is stated as a limit.

## 7. Step 4 results, run 2, against the pre-registration at 2ec8c6d7 (gate committed alone at 60a789c6)

**Simulation leg:** scripts/mc_cl1065_period_null.py (R24 literal; run at 60a789c6, output
`research/R-CL1065-gate/run_60a789c6.json`, seeds 1065, 20261204 and fresh 2026120416).

**Verdict by the pre-registered rule: NOT ADOPTED.** Clause 1 held on every seed; clause 2 failed on every seed.

| U | T-FRESH flagged (≤ 5% required) | P-WORN flagged (≥ 90% required at 64, 200) | mean passes fresh / worn |
|---|---|---|---|
| 20 | 0–2% | 15–29% (not a criterion) | ~1.1 / ~2.5 |
| 64 | **0–2%** | **49–66%** | ~3.2 / ~17.3 |
| 200 | **1–3%** | **75–88%** | ~10.6 / ~95 |

**What the run adds:**
- **The per-period null fixes run 1's false alarm.** Drawing the null on the period's own bars puts the
  correlation of shared uses into it, and fresh reuse is flagged in at most 3% of draws (run 1: up to 13.5%).
  That is the calibration a wear reading needs, and it now exists in simulation.
- **It does not see every adaptive period.** At our largest observed use count (64), a hill-climb that reads
  earlier held-out answers is flagged in about half of draws. The plant is bimodal: where the climb stalls,
  its pass count stays inside the null. Whether a stalled climb has WORN the period in any sense that matters
  is not settled by this gate, and the rule was fixed before the run. So it is a failure, recorded as one.
- Per section 6.3, no third reading is tried in this note.

**Agreement:** the three legs agree that reuse matters only with read-back, and the gate now shows a
calibrated per-period null that reads fresh reuse as fresh. They still DISAGREE on detection: the
simulation shows adaptive wear at a 6–10x mean, which the per-period reading catches in only 49–88% of
periods.

### 7.1 What this does to R-CL1065-1

- Nothing is built.
- The calibrated half (R-b2's null) is recorded for a successor: a wear reading built on it would have few
  false alarms but would miss up to half of adaptively worn periods at U ≈ 64.
- Step 3.3's read-back audit stays the stronger lever. Where no path steers a new candidate by an earlier
  held-out answer on the same period, wear in the dangerous sense cannot arise at all.
- R-d (the cut) stays with Hussain as §51, presented as: keep the cut unchanged; no source measures a
  fraction; revisit when a per-period reading passes its gate.
