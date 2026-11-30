# R-CL880-1: what H45's live half reads from the forward record, and what writes the record — the four steps run fresh

F230-REJECTED-CELL-OUTCOMES / CL-880. Session A9, worktree wt-A9, 2026-11-30. **Status: research. Nothing is built.**

**Four-step: step 1 of 4**

**Why this note.** R-CL880-1 was self-resolved as a PROVISIONAL at ledger addendum 1405 (build e2098593):
*"H45's live half reads a pooled per-door separation, never a false-negative rate, and the record has no
schedule yet; until a standing task runs `scripts/forward_follow_record.py`, which is Hussain's to start, H45's
live half reads one SKIPPED receipt saying no record exists."* Hussain sent back every provisional that had not
run the four steps (ledger 6d451fde); this one stays in force as built and owes them. The source research,
`research/R-CL880-rejected-cell-outcomes.md` (aac75347), is not changed here. F230 was handed again for this
ask in batch B-2026-11-30.

**The decision has two parts.**

Part A, what H45's live half reads from the forward record:

- **A1 (P)**: a per-cell forward LABEL (the lower 95% bound of the cell's forward mean above zero, at least 20
  bars), fed to the shipped `gate_measurement.measure_gate`, which reports a false-negative rate per door.
- **A2 (D)**: the pooled per-door SEPARATION, as built (`forward_separation.separation`): per date, refused
  minus passed mean forward return, a date counting only with 20 cells a side, UNMEASURED below 20 dates.
- **A3 (M)**: nothing until a cell matures: H45's live half stays SKIPPED until cells reach a minimum track
  record length (MinTRL, Bailey and Lopez de Prado 2012).
- **A4 (S)**: a Storey (2002) share of non-null cells per side, from per-cell one-sided p-values, lambda 0.5.

Part B, what writes the record and when:

- **B1**: no schedule (as built): the record exists only when someone runs the script.
- **B2**: inline in the nightly health checker.
- **B3**: started detached by the nightly, as the promotion run is, and read by the next night.
- **B4**: a new standing scheduled task, which Hussain starts.

H45's ruled floor of 20 (addendum 222) and its no-path rule (no code path from a measurement to a threshold)
do not move under any option (R3).

## 1. Step 1 — break each option alone, on our stores

### 1.1 What the stores say

Read 2026-11-30. Derived from data. The measurement is `research/measure_rcl880_1_options.py`, read-only on the
live tree: it runs the SHIPPED `forward_separation.build_record` as of 2026-11-29 over
`data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl` and the cached daily closes (never a fetch). Its summary
is `artifacts/rcl880_1_options/step1_2026-11-29.json` (seed 20261130) and `step1_2026-11-29_seed655.json` (seed
655, fresh); both read one record, sha256 95b8b815...

- **The record.** 3,393 judged cells. **2,355 are excluded** with *"PaperMisuse: cost_side must be positive"*:
  every row written before 2026-10-12 carries no charge on the row, and the walk reads the charge only from the
  row. That is a fault of its own, logged through the door as **CL-1003** (K05, F230; vault 87db5a78, door lines
  a24f681e). 19 more have no forward bar yet. Of the 1,019 walked, 928 take their candidate from the judged
  object and 91 are derived.
- **Depth.** The median walked cell has **0** forward bars, p75 7, p90 11, maximum **47**; 121 cells hold 20 or
  more, none 60. The earliest walked verdict's data ends 2026-10-12.
- **What the record costs.** One build took **10,981 s (3 h 03 min)** on 2026-11-30, on a working day's machine
  shared with peer sessions; the record is written only where the caller says.
- **What the nightly reads today.** `data/health/harness_ledger.jsonl` holds ten `H45.live` receipts, one a
  night 2026-11-21 to 2026-11-30, every one **SKIPPED** *"UNMEASURED - no forward record of the judged cells
  exists yet"*. `data/health/forward_follow/` does not exist.
- **The nightly's budget.** The scheduled task "AMOS Health Checker Nightly" starts 02:30 with an
  `ExecutionTimeLimit` of **PT3H** (read from the task, 2026-11-30). On 2026-11-30 its first write was 02:30 and
  its last (`runner.log`) 04:54: **2 h 24 min** of the 3 h, leaving 36 min.

### 1.2 A1 (P), the per-cell label

**Breaks.** Of the 83 cells with 20 or more finite forward returns (the same 83 under every door; 121 hold 20
bars, the rest carry missing returns),
**0** are labelled positive; a null record expects 2.1 (2.5% of 83). `measure_gate` therefore reports **no
false-negative rate** on any door (`fn_rate_reported` None: no positives to miss) and a false-positive rate that
is only each door's pass rate among the 83 (0.0 for G1 and final, 1.0 for regime_lag). Today it reads nothing.

The harm is later, and it is the one the source note's gate found (9c8f23c6, C1 RED): once labels appear, a
per-cell label at 20 to 47 bars is mostly noise, and the reported false-negative rate converges on the door's
own refusal rate among labelled cells (here 0.36 to 1.0), not on how often the door refuses an edge. A number
named "false-negative rate" that is really a refusal rate is the worst outcome H45 can produce: it reads as a
measurement and is the denominator of one.

### 1.3 A2 (D), the pooled separation (as built)

**Reads.** Four doors are MEASURED (22 to 28 dates of 20+ a side), each **no separation at the 95% level**:
kc1_risk_gate t -0.46 (refused minus passed -2.90 bps a bar), kc2_return_floor t -0.67 (-4.48 bps),
cost_speed_limit t -0.16 (-1.26 bps), parameter_plateau t +0.27 (+2.01 bps). Five are UNMEASURED with the reason
stated: G1 and final (62 and 48 passed cells, 0 dates), regime_lag (nothing refused), kc3_fragility (12 dates)
and sample_sufficiency (11).

**Breaks.** (i) It answers a different question from H45's: whether the door separates, not how often it
refuses an edge; the receipt says so in its own `inputs_note`, which is the cost and not a hidden one. (ii)
**It reads under a third of the record**: with 69% of cells excluded by CL-1003, every MEASURED door rests on
cells judged since 2026-10-12, so a door's behaviour before then is not in it. (iii) At 22 to 28 dates and
|t| < 0.7 the reading has little power: a separation the size of the -4.48 bps a bar it reads would need about nine
times the dates to reach 95% ((1.96 / 0.67) squared; t scales with the square root of dates), so "no separation" today is "not
yet distinguishable", which the receipt must not read as "the door is harmless". (iv) The dates overlap: a cell
walked 20 bars sits in 20 dates, so adjacent dates are not independent and the t overstates its evidence
(the source note's limit, stated again).

### 1.4 A3 (M), nothing until a cell matures

**Breaks.** MinTRL for an annual Sharpe of 1.0 against 0 at one-sided 95% is **682** daily bars (derived from
the formula; the Sharpe of 1.0 is the source gate's `MU_EDGE`, chosen a priori there). The deepest cell holds
47. The earliest walked verdict (data ending 2026-10-12) reaches 682 trading days in **2029**. Until then the
receipt is SKIPPED every night, and the forward record, which only accrues from the day it starts, is either
written for nothing or not written at all. A3 is honest and reads nothing for about three years.

### 1.5 A4 (S), the Storey share

**Breaks.** On the record, every door's share of non-null cells is **inside its own bootstrap null** on both
seeds: the record reads 0.00 to 0.09 on each side; the null (each cell's demeaned returns resampled, 200 draws)
has a mean of 0.04 to 0.20 and a 95th percentile of **0.16 to 0.60**, and reads exactly 0 on about half of its
draws. So S cannot tell a door that refuses no edge from one that refuses a fifth of them at this N, and its
zeros carry no information. (The first draft's null removed each cell's mean and read it once; a demeaned
cell's t is exactly 0, every p is 0.5 and the estimator read 1.0. That null was broken by construction and is
replaced, not reported.) The bootstrap drops serial dependence, so even this null is optimistic.

### 1.6 B1, no schedule (as built)

**Breaks.** Measured: ten nights, ten SKIPPED receipts, no record. The forward record only accrues from the
day it starts; every night without it is a night of cells whose path is still recoverable from the cache but
whose verdict-time state (the row, the code) drifts. Nothing in the estate starts it.

### 1.7 B2, inline in the nightly

**Breaks.** One build (3 h 03 min) is longer than the nightly's whole limit (3 h) and five times its slack
(36 min). Inline, it kills the nightly at its limit, and every receipt after H45's step is lost. Dead on the
measurement, before any argument.

### 1.8 B3, detached from the nightly

**Breaks, less.** The nightly would start the build and not wait; the next night reads the record. The record
then lags a day, and on a night the build overruns 24 h (not seen: 3 h measured) two builds overlap. The build
runs 02:30 to about 05:30, beside the backup (05:30, 3 h limit) and the promotion run, on a machine whose load
already spread one timing gate's single reading from -0.04 to 0.84 for one true value near 0.32
(`research/R-CL859-1-interval-rule-four-steps.md` section 1.1). It also makes the nightly a launcher of a three-hour process, which nothing in its contract says
today.

### 1.9 B4, a new standing task

**Breaks, as a cost of who acts.** A new scheduled task is a change to the standing estate, which is Hussain's
to start (CL-244's cutover rule). It needs a time that does not collide with the nightly (02:30 to about 05:00),
the backup (05:30) or the loop manager, and its own timeout and receipt. Until he starts it, B4 is B1.

### 1.10 What step 1 leaves standing

Part A: A1 reads nothing today and a mislabelled number later; A3 reads nothing for about three years; A4 has
no power at this N. **A2 is the only option that reads anything today**, and it reads "not yet distinguishable"
on four doors, on under a third of the record. Part B: B2 is dead; B1 is what runs, and reads nothing; B3 and B4
differ in who starts the process and when, and neither is mine to start. Every option in Part A also reads
through CL-1003: fixing the excluded cells changes N by a factor of about three, and that is a separate row.

Step 2 brainstorms what none of these covers; step 3 re-breaks the survivors and recommends; step 4
pre-registers a simulation before any run.

## 2. Step 2 — what none of the options covers, and the options it adds

### 2.1 Two facts step 1 did not have

Read 2026-11-30 ~17:40Z, derived from data, read-only on the live tree (a scratchpad profile of the shipped
`forward_separation.follow` on 40 verdicts drawn with seed 20261130):

- **Where the three hours go.** A walked cell costs **13.8 s** on average (15 of the 40), about half of it
  `pit_replay.judged_positions` over the instrument's WHOLE cached history (mean 7,605 bars, from the 1990s)
  and the rest `replay_window` over the same span. A cell excluded by CL-1003 costs **0.08 s** (24 of 40).
  So the build's cost is almost all walked cells: 1,019 x 13.8 s is about 14,000 s, which is the 10,981 s
  measured, to the machine's load. **When CL-1003 is fixed and its 2,355 cells walk, one build is about
  13 hours.** Every schedule option in step 1 was broken at one third of its real cost.
- **A contradiction between two owners (R4 clause (a)).** Addendum 1405 says of
  `scripts/forward_follow_record.py`: *"writes the record, about 20 minutes over today's cells."* Step 1
  measured 3 h 03 min ten days later. The two are not a question of which is right; they are a finding: the
  cost grows with every judged cell (869 new verdicts in November alone), and nothing in the record says how
  fast. A schedule chosen on either figure is chosen on a number that has already moved.
- **What the rows carry for a near-threshold reading.** 1,892 of the 3,393 verdicts (those from late
  2026-09 on) carry `g1_door_values` with both a `value` and a `threshold` for cost_speed_limit, kc1_risk_gate
  and kc2_return_floor (1,892 each); kc3_fragility 1,029, sample_sufficiency 1,171, regime_lag 1,800;
  parameter_plateau **none** (its reading is a grid shape, not a number).

### 2.2 What none of A1 to A4 and B1 to B4 covers

1. **A reading that says how large a separation it could have seen.** A2's "no separation at the 95% level"
   at 22 dates and at 2,200 dates read the same words. Nothing reports the smallest separation the reading
   could detect; so "not yet distinguishable" (1.3 (iii)) is invisible on the receipt.
2. **A unit of analysis that is not overlapping dates.** A2 counts dates; a cell walked 40 bars sits in 40
   of them (1.3 (iv)). No option takes the CELL as the unit.
3. **The cells that tell the most about a door are the ones near its threshold.** A door's question is
   whether it refused cells that were nearly as good as those it passed; far from the threshold the two sides
   differ for reasons that have nothing to do with the door (family, instrument, regime). No option compares
   like with like.
4. **The cost of the writer is treated as fixed.** B1 to B4 differ only in WHEN a 3-hour (and, after
   CL-1003, 13-hour) build runs. None asks why a forward walk of at most 47 new bars replays 7,600.
5. **Nothing accrues the record a little at a time.** Every B option builds the whole record in one run or
   not at all.
6. **CL-1003 is upstream of every reading.** Each A option reads under a third of the cells, all judged
   since 2026-10-12; none says so on its receipt.

### 2.3 The options this adds

Part A:

- **A5 (D+power)**: A2 as built, and every MEASURED or UNMEASURED receipt also states the **minimum detectable
  separation** at its dates (the separation that would read t = 1.96 + 0.84, 80% power, at the reading's own
  standard error; Cohen 1988). Covers 1.
- **A6 (cells)**: the cell as the unit: each walked cell's mean forward return a bar, refused against passed,
  a two-sample comparison with standard errors clustered by verdict date (Cameron and Miller 2015), floor of
  20 cells a side as H45's. Covers 2. Its cost: a 2-bar cell and a 47-bar cell weigh the same unless weighted.
- **A7 (near threshold)**: a regression-discontinuity reading per door that carries a numeric value and
  threshold: the forward return of cells just either side of the threshold, within a bandwidth, local linear
  (Imbens and Lemieux 2008; Lee and Lemieux 2010). Covers 3. Possible on six doors, not on
  parameter_plateau, and only on verdicts from late 2026-09.
- **A8 (sequence)**: read nothing new until CL-1003 lands; the receipt names it as the reason. Named so it
  is broken: it is A3 with a nearer date.

Part B:

- **B5 (short walk)**: walk each cell from the start of the window its positions actually depend on (the
  warm-up and the family's longest lookback before `data_last`), not from the first cached bar; the forward
  returns must equal the full walk's, proved by an equivalence census before adoption. Covers 4. If the
  window is a few hundred bars, a cell costs a fraction of a second and the whole record fits the nightly's
  slack, even after CL-1003.
- **B6 (accrue)**: each night walks cells for a fixed budget (oldest-unwalked first, then the stalest),
  writes them, and the reader reads the newest walk of each cell. The record accrues without a new task and
  never overruns the nightly. Covers 5. Its cost: a cell's walk can be days staler than its neighbours'.
- **B7 (B5 then B2)**: the short walk, inline in the nightly, measured against its slack, with B6's budget
  as the guard. Named so step 3 breaks the combination rather than its parts.

### 2.4 Sources for the added options

Graded on the A/B/C/E source scale (addendum 411). These are cited from the literature as known to this
session; the exact passages are read before step 3 relies on any of them.

| Grade | Source | What it supports here | What argues the other way |
|---|---|---|---|
| A | Imbens and Lemieux (2008), *J. Econometrics* 142, "Regression discontinuity designs: a guide to practice" | A7: local linear estimation either side of a known threshold, bandwidth choice | Lee and Lemieux (2010): the design needs units unable to sort precisely around the threshold; a door's value is computed, not chosen, so sorting is unlikely, but the sample near the threshold is small |
| A | Cameron and Miller (2015), *J. Human Resources* 50, "A practitioner's guide to cluster-robust inference" | A6: clustering by verdict date; few clusters bias the standard error down | the same paper: below about 30 to 50 clusters the clustered error is unreliable; 22 to 28 dates is below that |
| A | Cohen (1988), *Statistical Power Analysis for the Behavioral Sciences* | A5: the minimum detectable effect at 80% power | none against the arithmetic; the argument is only that a power statement is read as a promise |
| A | Bailey and Lopez de Prado (2012), *J. Risk* 15, "The Sharpe ratio efficient frontier" | A3's MinTRL (step 1) | the MinTRL assumes iid returns; serial correlation lengthens it |
| E | B5's short walk | that positions depend only on a bounded window | worth pre-registering: a family whose state is path-dependent (a trailing stop, a regime filter fitted on all history) would read a different position on a truncated series, which is exactly what the equivalence census must catch |

Step 3 re-breaks A2, A5, A6, A7 and B3, B4, B5, B6, B7 on our stores and recommends; A1, A3, A4, A8, B1 and
B2 are broken and are not carried forward except as the baseline each survivor is read against.
