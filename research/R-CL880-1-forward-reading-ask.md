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
