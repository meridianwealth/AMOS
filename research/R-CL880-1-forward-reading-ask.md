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

## 3. Step 3 — the survivors re-broken on our stores, and the recommendation

### 3.1 The measurement

`research/measure_rcl880_1_step3.py`, read-only on the live tree, on the step-1 record (sha256 95b8b815...);
summary `artifacts/rcl880_1_options/step3_2026-11-29.json` (seed 20261130). Derived from data.

### 3.2 A2 and A5: the built reading, and what it could have seen

The four MEASURED doors' standard errors, recovered from their own readings (|mean| / |t|), are 6.3 to 7.9
bps a bar. **The minimum detectable separation at 80% power is 17.7 to 22.1 bps a bar** (kc1 17.7, kc2 18.9,
parameter_plateau 20.9, cost_speed_limit 22.1). A forward return 20 bps a bar better on the refused side is
about 50% a year: today's reading cannot see any separation that matters to a strategy, and says "no
separation" in words a reader takes as a clean bill. To see the separation it reads at 80% power, kc2 needs
about 408 dates, kc1 825, parameter_plateau 3,031, cost_speed_limit 7,674.

**A2 breaks on exactly this; A5 does not.** A5 changes nothing in the reading and adds one figure to each
receipt. Its own break: a reader may take the MDS as a promise of what the door does (Cohen's argument
against power statements read as findings); the receipt says it is a bound on the reading, not on the door.

### 3.3 A6: the cell as the unit

Cells with 20+ returns: 121. Three doors MEASURED (20+ a side): parameter_plateau +0.9 bps (t 0.19),
cost_speed_limit +3.6 (t 0.39), kc2 -4.4 (t -0.49); kc1 is UNMEASURED (19 passed), and five others with it.
MDS 13.3 to 25.8 bps a bar. **It breaks on its clusters: 17 verdict dates**, below the range Cameron and
Miller (2015) treat as few, where the clustered error is biased down and over-rejects; the remedy (a wild
cluster bootstrap) is a new mechanism for a reading that, at 121 cells, measures fewer doors than A2. It
does not add a door A2 lacks, and it reads no better. Not adopted now; it is the reading for when cells are
deep, and that is stated as a LIMIT.

### 3.4 A7: near the threshold

Walked cells of 20+ returns within 10% of a door's threshold, refused and passed: sample_sufficiency 2 and
2, cost_speed_limit 3 and 4, kc1 2 and 2, kc2 3 and 2, kc3 1 and 0, regime_lag 0 and 0; within 25%, at most
16 and 5 (cost_speed_limit). **Dead at this N**: a local linear fit either side needs tens of cells a side
(Imbens and Lemieux 2008). It also reads only verdicts from late 2026-09 on, which CL-1003 already halves. It
stays the best-designed reading for a door's own question and is named for when the record is deep.

### 3.5 B5: the short walk

On 20 walked cells (seed 20261130), the shipped `follow` on the series truncated to start K bars before the
cell's last consumed bar, against the full walk:

| K bars | forward returns EQUAL to the full walk | mean seconds a cell |
|---|---|---|
| 250 | 0 of 20 (every one "no forward bar yet": the engine's WARMUP is 252, so the walk never starts) | 0.00 |
| 500 | **20 of 20**, max absolute difference 0 | **0.17** |
| 1000 | 20 of 20 | 0.49 |
| 2000 | 20 of 20 | 1.12 |
| full (about 7,600) | the reference | 3.24 on this run (13.8 in the step-2 profile, under heavier load) |

At 500 bars a cell costs about one twentieth of the full walk. **The whole record after CL-1003 (3,393 cells)
would cost about 10 minutes**, which fits the nightly's 36-minute slack.

**Its break: the sample covers 10 of the 22 families that walk** (rsi2_trend, stoch_rsi, opex_week,
volume_spike, ma_crossover, vcp, dead_cat, divergence, rsi_reversion, ma_cross). It does not cover
seasonality (123 walked cells), aux_extreme (52), macd, stretch_reversion, hull_ma, bollinger_squeeze,
breakout, ts_momentum, lead_lag, abnormal_fall_fx, abnormal_drop or martingale_dca, and a martingale or an
auxiliary-series family is exactly where a position could depend on state older than 500 bars. Equality on
20 cells is evidence, not proof: the window may be adopted only per family, on a census of EVERY walked cell
of that family, and a family that differs on any cell keeps the full walk. That census is the step-4 gate.

### 3.6 B3, B4, B6, B7: who writes the record, and when

- **B3 (detached)** survives step 1 only because the build was three hours. With B5 the build is minutes and
  the detached process buys nothing but a day's lag and a launcher the nightly's contract does not name.
  Dropped in favour of B7.
- **B4 (a new standing task)** is Hussain's to start and remains correct if B5's census fails for most cells;
  it is the fallback, not the recommendation.
- **B6 (budgeted accrual)** alone keeps the three-hour walk and spreads it; at 13.8 s a cell a 20-minute
  budget walks about 90 cells a night and the post-CL-1003 record takes over a month to cover once. As a
  GUARD on B7 it is what makes the inline run safe: the nightly stops walking at its budget and the next
  night continues.
- **B7 (B5 inline, with B6's budget as its guard)**: about 10 minutes a night, inside the nightly's slack,
  needing no new standing task. Its breaks: it adds a step to the nightly whose time grows with the judged
  cells (the 2.1 lesson, so the step records its own time on its receipt and the budget caps it); and it is
  correct only for the families the census passes.

### 3.7 The pre-adoption break-test (addendum 411's seven items), on A5 with B7

- **Reused holdout**: nothing chosen on the record reaches a verdict (`decides: False`, as built).
- **Hindsight labels**: none; A5 labels no cell.
- **Small N per cell**: the reason A1, A4, A6 and A7 fail; A5 states its own resolution instead of hiding it.
- **Uncounted trials**: no trial is registered and nothing is re-judged; the 500-bar window is one parameter
  and is chosen by the census, not by fit to a reading.
- **Cost differences**: the walk charges the row's own cost, as built; CL-1003 is the separate row that
  decides where the charge of a pre-2026-10-12 row comes from, and this ask does not prejudge it.
- **A settled ruling it re-opens**: H45's floor of 20 and its no-path rule (addendum 222), CL-140 (a)'s
  verdict of record, M-R1, all kept. The nightly gains a step; health-checker upgrades need no ruling (Hussain,
  2026-10-05), but the schedule is the question this ask puts to him, so it is not assumed.
- **An existing module it duplicates**: the engine (`pit_replay`), the candidate derivation and the reader
  (`forward_separation`) are reused; B5 is a slice of the series handed to the same `follow`.

### 3.8 Recommendation

**Part A: A5.** H45's live half keeps reading the pooled per-door separation as built (A2), and every receipt
also states the minimum detectable separation at its own dates, as a bound on the reading. A6 and A7 are
named LIMITS, the readings for when the record is deep.

**Part B: B7, adopted per family.** The forward record is written inside the nightly, each cell walked from
a 500-bar window wherever a census of every walked cell of its family reads the window equal to the full
walk, the full walk elsewhere, under a time budget that stops and resumes the next night. **If the census
passes too few families for the record to fit the budget, B4 (a standing task Hussain starts) is the
fallback.**

Prediction, stated before step 4: the census passes at least 18 of the 22 families, and the nightly step
runs under 20 minutes on today's 1,019 walkable cells.

### 3.9 The sources, as read for this step (and two corrections to section 2.4)

Read 2026-11-30 by a research leg. Bibliographic details and abstracts were read directly; the body text of
all four PDFs could not be extracted on this machine, so **every passage below beyond an abstract is
SECONDARY** (a search engine's snippet of the full text), and is graded as such here.

- Imbens and Lemieux (2008), *J. Econometrics* 142(2), 615-635. Abstract read; local linear estimation near
  the threshold and a cross-validated bandwidth: snippet only. A7's verdict (3.4) does not rest on it: it
  rests on the counts (2 to 16 cells a side).
- Lee and Lemieux (2010), *J. Econ. Literature* 48(2), 281-355. Abstract read (*"details when RD is likely to
  be valid or invalid given economic incentives"*); the imprecise-control condition: snippet only.
- Cameron and Miller (2015), *J. Human Resources* 50(2), 317-372. Abstract read (*"default standard errors
  can greatly overstate estimator precision"*). The snippet reads *"Depending on the situation 'few' may
  range from less than 20 to less than 50 clusters in the balanced case"*, with over-rejection. **A6's 17
  verdict dates are below both ends**, and the dates are not balanced (cells cluster on batch days), which
  MacKinnon and Webb (2017), *J. Applied Econometrics* 32(2), 233-254 (A, abstract read), show makes a
  cluster-count rule optimistic: unbalanced clusters over-reject more, and the wild cluster bootstrap that
  repairs it *"fails when a small number of clusters is treated"*. This strengthens 3.3, it does not move it.
- Bailey and Lopez de Prado (2012), *J. Risk* 15(2), 3-44. Abstract read: the PSR and the track-record
  length it implies model *"negative skewness with positive excess kurtosis"*.

**Correction 1, to section 2.4's last A row.** It said the MinTRL *"assumes iid returns; serial correlation
lengthens it"*. That was not read in the source and is unverified; struck in substance here, and not relied
on. **Correction 2, to step 1 (1.4).** The 682 bars used the normal-returns form; the source's own form
adjusts for skew and kurtosis, and fat-tailed, negatively skewed daily returns lengthen it. 682 is therefore a
floor, and A3's "about three years" an understatement; A3's verdict does not move.

## 4. Step 4 — pre-registration of the gate, committed with it before its first run

**Simulation leg:** `scripts/mc_rcl880_1_reading_and_walk.py` (compile-checked, never run before this commit);
its records go to `artifacts/mc_rcl880_1/`.

What it decides: whether the step-3 recommendation (A5, and B7 per family) may be put to Hussain as tested.
Seeds: **20261111** (R24, fixed) and **20261202** (fresh, chosen a priori and used by nothing before). Every
bar below is fixed now and is not moved after a run (R3).

- **K1, the census catches what it must.** On a seeded synthetic series of 3,000 bars, the SHIPPED
  `forward_separation.follow`, with the engine's position function replaced: a path-dependent rule (long when
  the close is above the series' FIRST close) must read **DIFFERS** between the full walk and the 500-bar walk
  (RED plant); a bounded-lookback twin (long when above the close 20 bars back) must read **EQUAL**. Both
  seeds. If K1 fails, the census is not a test of the window, and B5 is not put forward.
- **K2, A5's figure means what it says.** Synthetic records of 30 dates, 25 cells a side, sigma 0.02 a bar,
  read through the SHIPPED `forward_separation.separation`, 400 runs a state. At a true separation of 0 the
  share of runs reading a separation is **at most 0.08** (the reading uses 1.96 over about 30 dates, where a
  Student t would use 2.05, so slightly above 0.05 is expected and is the reading's, not A5's). At a true
  separation equal to the null runs' median MDS (2.8 x se), the share detected is **0.70 to 0.90**. Both seeds.
  If K2 fails, A5 is not put forward as stated; the MDS multiplier is a §46.3-route question, not changed here.
- **K3, the live census.** Read-only, the step-1 record: every walked cell's 500-bar walk against the record's
  full walk; a difference is re-walked full on today's cache and counts WINDOW_DIFFERS only if the full walk
  still differs from the short one (otherwise SERIES_MOVED). **A family adopts the window only with 0
  WINDOW_DIFFERS and every cell's row found.** Prediction (section 3.8): **at least 18 of the 22 families**.
- **K4, the time.** The census's short-walk seconds projected to all 3,393 judged cells: the prediction is
  **under 20 minutes**; B7 is put forward only **under the nightly's 36-minute slack**, else B4 is the
  recommendation.

**The decision rule.** K1 and K2 pass on both seeds, and K4 is under 36 minutes: the ask goes to Hussain as
section 3.8 states it, with the families K3 adopts named. K1 fails: B5 is dropped and B4 recommended. K2 fails:
A2 as built is recommended with the MDS failure stated. A missed prediction (fewer than 18 families, or over 20
minutes) is recorded as missed and changes only the list of families, not the bars.

**Materiality.** K1 decides whether a 500-bar window can be trusted at all; K3 decides which families get it;
K4 decides between B7 and asking Hussain to start a task; K2 decides whether a receipt may print a figure a
reader will act on. Each bar changes what is asked, so none is decorative.

*Dated correction, 2026-11-30 (after the first plants run, before any live run):* K1's plant world stubbed
the engine's parameter derivation to an empty map; the engine read `params["entry"]` and both walks raised
(`KeyError: 'entry'`, recorded in `artifacts/mc_rcl880_1/plants_seed20261111.json` and `_seed20261202.json`),
so K1 compared nothing and read BOTH_EMPTY: a broken plant, not a verdict. The gate now uses the real
`derived_params` (offline for a synthetic instrument: `{'trend': 200, 'entry': 10, 'exit_ma': 5}`). No bar,
seed or decision rule moved. K2 ran on that first run and is kept as read. The rerun's records are kept
alongside the first.

## 5. Results, round 1 — K2 passes, K1 fails on an inert plant

Read 2026-11-30, the gate at 14aef885, both seeds. Records: `artifacts/mc_rcl880_1/plants_seed20261111.json`
and `plants_seed20261202.json` (the first run), and the rerun after the dated correction, kept as
`plants_rerun_seed20261111.json` and `plants_rerun_seed20261202.json`.

- **K2 PASSES on both seeds.** Null share reading a separation 0.0625 (R24) and 0.04 (fresh), bar at most
  0.08; detection at the null's median MDS (0.0029 a bar) 0.785 on both, bar 0.70 to 0.90. A5's figure means
  what it says on records of this shape.
- **K1 FAILS on both seeds, as pre-registered.** The RED plant read EQUAL (38 forward returns each side). The
  planted rule DID change positions (on 27 and 38 of the last 45 bars, checked directly), yet the walks were
  equal; an all-long and an all-flat position read the same zero returns. **Cause, read in the code:**
  `pit_replay.replay_window` takes its equity from the paper engine (`step_paper`, driven by family and
  params); the `positions` argument the plant replaced only counts round trips. **The plant was put in a
  layer the walk does not read**, so it was inert. It says nothing about the census, and nothing about the
  window.
- **What the decision rule says, as of round 1:** K1 failed, so B5 is not put forward on this round. K3 and K4
  were not run.

## 6. Round 2 pre-registration — the K1 plant in the layer the walk reads

Committed with the gate change BEFORE the round's first run. The round is counted: this is the second
attempt at K1, and both are reported.

- **K1b** (`scripts/mc_rcl880_1_reading_and_walk.py` `k1b`, run with `plants --round 2`): the engine itself is
  replaced (`PR.step_paper` and `PR.step_paper_averaged`): a path-dependent engine (long when the prior close
  is above the FIRST close of the series it is handed) must read **DIFFERS** between the full and the 500-bar
  walk; a bounded-lookback engine (long when above the close 20 bars back) must read **EQUAL**, with forward
  returns present. The plant checks its own fault occurred (positions differ on at least one forward bar),
  else it reads PLANT_INERT, which is a failure. Same seeds, 20261111 and 20261202.
- **Unchanged:** K2 as read in round 1; K3, K4, the bars, the prediction and the decision rule of section 4,
  with K1b in K1's place.
- **What this round can and cannot show.** K1b shows the census flags a walk whose output depends on bars
  older than the window. It does not show the real engine is bounded: that is K3's job, on every walked cell.

*Dated correction, 2026-11-30 (after round 2's first run, before any live run):* the replacement engine
returned `equity_points` only; `replay_window` also reads `r["trades"]`, so both walks raised
(`KeyError: 'trades'`) and read BOTH_EMPTY: a broken plant world again, not a verdict. The plant's own check
showed the fault DID occur (positions differ on 22 and 34 forward bars; 0 for the twin, as it should). The
engine now returns its position changes as `trades`. No bar, seed or rule moved. Every key `replay_window`
reads from an engine's result was listed from its source first this time: `equity_points` and `trades`
only. **Lesson for the record:** two plant worlds broke on the engine's interface in a row; a plant that
replaces a function must be built from that function's consumer's reads, listed, not from its name.

## 7. Results, round 2 — every bar met; the recommendation stands, with two families on the full walk

Read 2026-11-30 ~19:10Z, the gate at e0c3566a. Records: `artifacts/mc_rcl880_1/plants_round2_seed*.json`
(the broken first run, kept as read), `plants_round2_fixed_seed20261111.json` and
`plants_round2_fixed_seed20261202.json`, and `live_2026-11-29.json`.

- **K1b PASSES on both seeds.** The path-dependent engine reads DIFFERS (its positions differ on 22 and 34
  forward bars); the bounded-lookback twin reads EQUAL (0 differ), 39 forward returns each. The census flags a
  walk whose output depends on bars older than the window.
- **K2 PASSES on both seeds** (round 1, kept as read).
- **K3, the live census, 1,015 walked cells.** **20 of the 22 families adopt the 500-bar window**: every
  cell EQUAL to the record's full walk, or SERIES_MOVED (2 cells, bollinger_squeeze and rsi2_trend: the full
  walk on today's cache equals the short one, so the cache moved, not the window). **Two families keep the full
  walk:** ma_crossover (1 of 32 cells WINDOW_DIFFERS) and rsi_reversion (2 of 25). Prediction (18 or more):
  **met**.
- **K4.** The short walks took 314 s over 1,015 cells; projected to all 3,393 judged cells, **1,050 s (17.5
  minutes)**. Prediction (under 20 minutes): **met**; the adoption bar (under 36): met.

**Disclosed after the run, not a bar moved:** K4 as pre-registered counted only the short walks. The two
full-walk families are 57 of 1,015 cells today; scaled to 3,393 that is about 190 cells at 3.2 s (a quiet
machine, section 3.5) to 13.8 s (a loaded one, section 2.1): **about 10 to 44 more minutes**, so the nightly
step is about 28 minutes quiet and over the 36-minute slack loaded. That is exactly what B6's budget guard
(section 3.6) is for: the step stops at its budget and the next night continues. It is why the guard is part
of B7, not an option beside it.

**Limits, carried with the result.**
- Equality is per family on the cells that exist: martingale_dca adopts on 1 cell, abnormal_drop on 3,
  dead_cat on 8. A family's later cells may differ. **B7 must therefore re-check**: each night a rotating
  sample of short walks is compared with the full walk, and a family that differs once falls back to the full
  walk (the census becomes the guard, not a one-off).
- The window is a property of the engine's code as of this run; an engine change re-opens it (the nightly
  re-check above catches it within the rotation's period).
- Every reading still stands on under a third of the cells until CL-1003 lands; that row is separate.

### 7.1 The ask, as it goes to Hussain

**R-CL880-1** (F230 / CL-880). The forward record of judged cells, which H45's live half reads, has no writer:
ten nights of SKIPPED receipts (2026-11-21 to 11-30). Recommendation, tested by the four steps above:

- **Part A — A5.** H45's live half keeps the pooled per-door separation as built, and every receipt also
  prints the smallest separation its dates could detect (today 18 to 22 bps a bar). Gate: K2 passed both seeds.
- **Part B — B7.** The record is written inside the nightly health checker: each cell walked from a 500-bar
  window (20 of 22 families; ma_crossover and rsi_reversion on the full walk), under a time budget that stops
  and resumes the next night, with a nightly rotating re-check that sends a family back to the full walk on any
  difference. Gates: K1b, K3, K4 passed. Projected 17.5 minutes of short walks after CL-1003.
- **Fallback — B4:** a new standing scheduled task, which only Hussain can start, if he would rather keep the
  nightly's run time unchanged.

The other options and why each was dropped are in sections 1 to 3. Two plant worlds failed on the engine's
interface before the census was tested (sections 5 and 6); both are recorded, and the round is counted.

*Dated correction, 2026-12-01 (F230 / CL-1016, session A9), changing no figure above but stating what those figures rest on:*
the K3 readings in this section and in section 9 were taken in worktree wt-A9, where the aux-fed rules read the
frozen `artifacts/*_raw.csv` aux (last rows 2026-08-24/25) instead of the live root's `data/aux`. **For the 19
price families nothing moves.** For the three aux-fed families (aux_extreme, lead_lag, volume_spike), "20 of
22" stood on stale inputs until round 4 re-walked them on live aux (pre-registration section 10, 2cc00d66; gate
3d0db7eb; results section 11). **Round 4 confirms all three adopt the 500-bar window (0 WINDOW_DIFFERS on 124
cells walked on live aux), so 7.1's "20 of 22" stands, now measured on live inputs for all 20**; 35 volume_spike
cells' forward returns did change on live aux, and step 1's options read the same states on the corrected
record (section 11, K6).

## 8. Step 4 — pre-registration, round 3: the same gate, committed alone, run again

**Why a third round.** `tools/ask_readiness.py` read the note NOT READY after section 7 on two findings, both
correct: C1, section 7 cited no pre-registration commit; G1, every commit of the gate (86d4dbc9, 14aef885,
0f29ed8f, e0c3566a) also carried this note, and the estate's rule is that a gate is committed ALONE, after its
pre-registration and before any scored run. History cannot be renamed into compliance, so the gate is run
again in the form the rule asks: this section alone, then the gate alone, then the run, then the results
citing this commit.

**Pre-registered, unchanged from sections 4 and 6:** K1b (the engine-layer plant and its twin), K2 (null at most
0.08, detection 0.70 to 0.90 at the null's median MDS), K3 (a family adopts the 500-bar window only with 0
WINDOW_DIFFERS), K4 (projected time under 36 minutes; the prediction under 20), the decision rule, seeds
20261111 and 20261202, the step-1 record as of 2026-11-29. The gate's only change, in its own commit: a
`--round 3` that runs K1b and K2 together and writes records named `round3`.

**Prediction: the round-3 records reproduce rounds 1 and 2 exactly** (K1b and K2 figures to the digit;
20 of 22 families, the same two on the full walk, the same 3 non-EQUAL cells). The gate is deterministic in
its seeds and the record; **any difference is a finding**, stated, and is not averaged with the earlier
rounds. The time (K4) will move with the machine's load and is reported as read.

*Dated addition, 2026-11-30, after the round-3 results (e7aac3ef), changing nothing above:* "the same gate"
in this section is `scripts/mc_rcl880_1_reading_and_walk.py`, as sections 4 and 6 name it and as the gate's
own round-3 commit db116912 says; the section did not repeat the path, and `tools/ask_readiness.py` reads a
pre-registration's gate from its own section only (finding G1). Named here so the record says which file was
pre-registered; no bar, seed, rule or result moves.

## 9. Results, round 3 — reproduced; the time prediction missed under load

Read 2026-11-30 ~19:45Z. **Pre-registration 00a0cd23; the gate as run db116912, committed alone after it.**
Records: `artifacts/mc_rcl880_1/plants_round3_seed20261111.json`, `plants_round3_seed20261202.json` and
`live_round3_2026-11-29.json`.

- **K1b PASSES on both seeds**, identical to round 2: the plant reads DIFFERS (positions differ on 22 and 34
  forward bars), the twin EQUAL (0).
- **K2 PASSES on both seeds**, identical to round 1: null share 0.0625 and 0.04 (bar at most 0.08); MDS
  0.00287 and 0.00287 a bar; detection 0.785 and 0.785 (bar 0.70 to 0.90).
- **K3 reproduces exactly**: the per-family counts are equal to round 2's, key for key. **20 of 22 families
  adopt the 500-bar window**; ma_crossover (1 of 32) and rsi_reversion (2 of 25) keep the full walk.
  Prediction (18 or more): met.
- **K4: 396 s of short walks over 1,015 cells, projected 1,324 s (22.1 minutes) for 3,393 cells.** The
  adoption bar (under 36 minutes): **met**. The prediction (under 20 minutes): **MISSED on this round** (it
  read 17.5 minutes in round 2 on the same cells). The difference is the machine's load: the walks are
  identical and only their time moved by 26%. Recorded as missed; it changes nothing in the decision rule,
  and it is the same fact section 7 disclosed: a nightly step's time moves with load, which is why B7 carries
  a budget that stops and resumes.

**The decision rule, read on round 3:** K1b and K2 pass on both seeds, and K4 is under 36 minutes, so the ask
goes to Hussain as section 7.1 states it, with the 20 families named in `live_round3_2026-11-29.json`. The
projected time in 7.1 reads **17.5 to 22.1 minutes of short walks** (rounds 2 and 3), plus the two full-walk
families, under the budget.

## 10. Step 4 — pre-registration, round 4: the aux-fed cells on the live root's aux (F230 / CL-1016)

Written 2026-12-01 by session A9, **before any round-4 run and before the gate's round-4 edit is committed.**

**The defect this round exists for (CL-1016, vault row a9c645f5, door lines 83265cea).** Rounds 1 to 3 and the
step-1 record ran in worktree wt-A9. The rows and series came from `--live`, but the rules'
`scripts/run_specifications.py` `load_aux()` resolves `aux_feeds.resolve(str(REPO), ...)` on the HOSTING
tree, and in a worktree that is the frozen `artifacts/*_raw.csv` originals: last rows 2026-08-25 (onchain),
2026-08-24 (breadth), 2026-08-24 (etf_volume), 2026-08-25 (leader_prices), where the live `data/aux` copies
run to 2026-12-01, 2026-11-27, 2026-11-30 and 2026-11-30 (measured 2026-12-01). Both legs read the same stale
aux, so each comparison was internally consistent, **but the 126 aux-fed cells in the step-1 record
(aux_extreme 52, lead_lag 13, volume_spike 61; 124 of them walked) were not walked on live inputs.** The 19
price families read no aux and are untouched. The nightly forward itself is not affected: a release's `data/`
is the live tree's.

**The gate:** `scripts/mc_rcl880_1_reading_and_walk.py`, edited for round 4 and committed in its own commit
after this section: the live leg runs under the new seam `adaptive_apex/testing/t0_parity.py`
`bound_aux(<live root>)` (every aux read bound to the named root, restored on exit), the plants under
`t0_parity.hermetic_aux` (a synthetic price family; no aux read). `live --round 4` re-walks ONLY the cells of
`family_scope.AUX_FED_FAMILIES` in the step-1 record, on the live root's aux, as of 2026-11-29, and writes
`artifacts/mc_rcl880_1/live_round4_2026-11-29.json` and the corrected record (the aux cells' forwards
replaced; the price cells carried byte for byte).

**K5, pre-registered (K3's rule, unchanged):** per aux-fed family, the full walk on live aux against the
500-bar walk on live aux. A family adopts the window only with 0 WINDOW_DIFFERS, 0 NO_ROW and at least one cell
walked on live aux. **AUX_MOVED** counts the cells whose full walk on live aux differs from the record's: it is
the size of the defect, read, not scored.

**K6, pre-registered:** step 1's options re-read on the corrected record with
`research/measure_rcl880_1_options.py --record-in <corrected> --tag cl1016`, both seeds (20261111 and
20261202), beside the original step-1 summaries.

**Predictions, chosen a priori from the rules' code read 2026-12-01:** (a) **AUX_MOVED > 0 in every one of
the three families**, because their forward bars lie after 2026-08-25, where the frozen inputs stop and the
rules held their last position (`r_aux_extreme`: `if now is None: return pos`); (b) **all three adopt**:
volume_spike's `look` is 63 bars and lead_lag's `N` at most 21, both under 500, and aux_extreme's 252/756-bar
`look` is read from the aux dict by date, not from the price window, so the 500-bar cut reaches it only through
its entry/exit hysteresis; (c) **no option of step 1 changes state** (A2 stays no separation at the 95% level
on every gate).

**The decision rule:** a family that fails K5 moves from B7's 500-bar list to its full-walk list, and the
recommendation in section 7.1 is restated with the new lists and the round-4 time added; a K6 state change on
any option sends the recommendation back to step 3, stated, before the ask returns to READY. Either way the
result is written as section 11, and a dated correction under section 7 points to it. Seeds, bars, K1b to K4
and their round-3 readings are unchanged and are not re-run: the plants read no aux (K1b, K2), and K3/K4's
price families read none.

## 11. Results, round 4 — the aux-fed families on live aux: all three adopt; the recommendation stands

Read 2026-12-01. **Pre-registration 2cc00d66 (section 10); the gate as run 3d0db7eb, committed after it.**
Records: `artifacts/mc_rcl880_1/live_round4_2026-11-29.json` (its `aux_paths` name the live root's four
`data/aux` files, so the seam took), and step 1 re-read as `artifacts/rcl880_1_options/step1_2026-11-29_*cl1016.json`.
The corrected record itself (the step-1 record with the 126 aux-fed cells re-walked) is in the session's
scratchpad, as the step-1 record is; the summaries carry its sha256.

- **K5, all three aux-fed families ADOPT the 500-bar window**: aux_extreme 52 of 52 walked on live aux EQUAL,
  lead_lag 12 of 12, volume_spike 60 of 60; 0 WINDOW_DIFFERS, 0 NO_ROW. One lead_lag cell and one volume_spike
  cell are empty on both records (no forward, as before). Prediction (b): **met.** Short walks on live aux:
  185 s for the 124 cells.
- **AUX_MOVED, the size of the defect.** The gate reads lead_lag 1, volume_spike 36, aux_extreme 0, **but its
  count takes a cell that is empty on both records (BOTH_EMPTY) as moved**, so it over-counts by one in lead_lag
  and one in volume_spike. Comparing the two records cell by cell: **volume_spike 35 cells' forward returns
  changed on live aux (same dates, different values), 25 unchanged; lead_lag 0; aux_extreme 0; the 3,267 price
  cells byte-identical.** Prediction (a), moved in every family: **MISSED for aux_extreme and lead_lag.** Not
  explained in this round. Read on the rule's code, one candidate for aux_extreme is a position held flat on
  both inputs (`r_aux_extreme` holds its position when a date has no value, and enters only at the trailing
  95th percentile). It is not verified, and it is recorded as a miss, not as a reason.
- **K6, step 1's options on the corrected record: no state changes on any seed** (the pre-registered 20261111
  and 20261202, plus step 1's own 20261130 and 655 for a like-for-like reading, beyond the pre-registration).
  A1: 88 labelled cells (was 83), 0 labelled positive (null expects 2.2), FN still below the floor. A2: every
  measured gate still reads no separation at the 95% level (t: kc1 -0.40, was -0.46; kc2 -0.61, was -0.67;
  cost_speed_limit -0.17, was -0.16; parameter_plateau +0.27, was +0.27). A3: unchanged. A4: no record share
  above its bootstrap null's 95th percentile on any gate, side or seed. Prediction (c): **met.**

**The decision rule, read on round 4:** no aux-fed family fails K5 and no option changes state, so **the
recommendation in 7.1 stands as written (A5 + B7, B4 the fallback), with its 20 families now measured on live
inputs.** The dated correction under section 7 says so where 7.1 is read.

## 12. Step 4 — pre-registration, round 5: round 4 again, with the gate committed alone

Written 2026-12-01 by session A9, **before the gate's round-5 commit and before any round-5 run.**
`tools/ask_readiness.py` read round 4 NOT READY (finding G1): the gate's commit 3d0db7eb also carried the seam
(`adaptive_apex/testing/t0_parity.py` `bound_aux`), the step-1 script and the CL-1016 tests. The estate's rule
is that a gate is committed ALONE. History cannot be renamed into compliance, so, as round 3 did, the round is
run again in the order the rule asks: this section alone, then the gate alone, then the run, then the results.

**The gate:** `scripts/mc_rcl880_1_reading_and_walk.py`. Its only change, in its own commit: (i) `--round 5`,
which runs round 4's `live_aux` unchanged and writes `live_round5_<as-of>.json`; (ii) **AUX_MOVED no longer
counts a cell that is empty on both records** (BOTH_EMPTY), the over-count section 11 read and stated before
this section was written. No other line moves; the seam, the record, the as-of date and the live root are
round 4's.

**Pre-registered, unchanged from section 10:** K5 (K3's rule per aux-fed family), K6 (step 1's options re-read
on the corrected record, seeds 20261111 and 20261202, written with `--tag cl1016r5`), the decision rule.

**Prediction: round 5 reproduces round 4 exactly** (K5 per-family counts key for key; the corrected record's
sha256 equal to round 4's; K6 states and figures to the digit on both seeds), **and AUX_MOVED reads
volume_spike 35, lead_lag 0, aux_extreme 0**, the cell-by-cell count section 11 made by hand. Any difference
is a finding, stated, and is not averaged with round 4. The time will move with the machine's load and is
reported as read.

## 13. Results, round 5 — round 4 reproduced; the recommendation stands

Read 2026-12-01. **Pre-registration 962a9b00 (section 12); the gate as run b4cf0b48, committed alone after it.**
Records: `artifacts/mc_rcl880_1/live_round5_2026-11-29.json` and
`artifacts/rcl880_1_options/step1_2026-11-29_seed20261111_cl1016r5.json`, `..._seed20261202_cl1016r5.json`.

- **The corrected record is byte-identical to round 4's** (sha256 aecfed63c4bcaa2d...).
- **K5 reproduces key for key**: aux_extreme 52 of 52 EQUAL, lead_lag 12 of 12, volume_spike 60 of 60; 0
  WINDOW_DIFFERS, 0 NO_ROW; **all three adopt the 500-bar window.** Short walks: 192.7 s (185.0 s in round 4;
  load).
- **AUX_MOVED reads volume_spike 35, lead_lag 0, aux_extreme 0**, as predicted: the gate's count now equals
  the cell-by-cell count section 11 made by hand.
- **K6 reproduces to the digit on both seeds**: every field of the two step-1 summaries except the carried
  cost equals round 4's; no option changes state.

**Prediction: met in full. The decision rule, read on round 5:** no aux-fed family fails K5 and no option
changes state, so **the recommendation in 7.1 stands as written: A5 + B7, with B4 as the fallback. B7's 20
families are now measured on live inputs** (19 price families in rounds 2 and 3, 3 aux-fed families here).
Round 4 (section 11) is kept as read. Its figures are the same as this round's, but this round is the one run
in the order the rule asks.

## 14. The build, PROVISIONAL — A5 and B7 built under F230, the live act held for the ruling

Built 2026-12-02 by session A9 under the standing rule that a ruling never parks a build (feedback of
2026-12-01): the recommendation of 7.1 is built and landed PROVISIONAL, and **only the live act, the nightly
writing the record, waits on Hussain** (`forward_separation.NIGHTLY_WRITES = False`; his yes is that one line
set True, cited to the ruling). Nothing in this section changes a bar, a seed or a result above.

**The gap (R3).** H45's live half has a reader (`forward_separation.live_receipts`) and no writer on any
schedule: every `H45.live` receipt since 2026-11-21 reads SKIPPED, no forward record exists. And every
MEASURED reading, once a record exists, says "no separation" with no statement of what its dates could
have seen (3.2: 17.7 to 22.1 bps a bar, about 50% a year).

**What was built.** `adaptive_apex/health/forward_separation.py`:
- **A5**: `separation` returns `se_per_bar` and `mds_per_bar` (2.80 x se, K2-calibrated); every MEASURED
  receipt says *"the smallest separation these N dates could detect at 80% power is X bps a bar (a bound on
  this reading, not a claim about the door)"*.
- **B7**: `build_record_nightly` (the 20 census families on the 500-bar window, every other family on the full
  walk; first a rotating re-check, one cell per window family a night walked both ways, demoting a family on
  its first difference and carrying the demotion; then the never-walked cells, then the stalest; stops at its
  budget, carrying unreached cells' last forward with their `walked_as_of`), `nightly_budget`,
  `write_record_whole` (through `gate_report.write_record`, the estate's one record writer) with `readable_prior` (a torn newest record is passed over, never trusted) and `nightly_step` (on the root's own aux, `t0_parity.bound_aux`).
  The record's walk (cells, seconds, budget, demotions) rides on every `H45.live` receipt that reads it.
- `scripts/run_health_checker.py`: the step is step 10, **the last act of the run**, after every receipt, the
  fix loop and the page.

**A break found at build time, and what it changed.** 7.1 put B7 "inside the nightly's 36-minute slack". On
2026-12-01 the nightly was **cut at its PT3H limit** (`HC.nightly.task_result`, run_on 2026-12-02: *"last
completed run 2026-12-01T02:30:04: TERMINATED AT THE LIMIT (0x41306)"*). The slack is not reliable, so as
built: (i) the step runs last, so a long walk can cost no receipt; (ii) its budget, 1,200 s (chosen a priori,
the 3.8 prediction), is capped by what the run has left of its task's limit less a 600 s reserve (chosen a
priori), and is zero when nothing is left (the record then stands as last written); (iii) the record is read by
the NEXT night's receipts, a one-day lag stated on every receipt. B4 (a standing task) remains the fallback.

**Own measurement, on the live stores** (`research/measure_rcl880_1_nightly.py`, read-only on the live tree,
records in the session scratchpad, as of 2026-12-01, budget 1,200 s, two nights; derived from data):

| night | cells | walked (window / full / re-checked) | seconds | complete | demoted |
|---|---|---|---|---|---|
| 1 (no prior) | 3,402 | 3,402 (2,783 / 619 / 20) | 550.8 | yes | none |
| 2 (night 1 as prior) | 3,402 | 3,402 (2,783 / 619 / 20) | 724.4 (load) | yes | none |

The whole record fits one night at 9 to 12 minutes, against the 17.5 to 22.1 projected (rounds 2 and 3): the
2,355 cells with no cost on their row are refused by the engine at once (*"PaperMisuse: cost_side must be
positive"*), which is CL-1003's row and is excluded and counted, as before. A5 on night 1: cost_speed_limit t
-0.16, MDS 20.6 bps a bar (27 dates); kc1 t -0.57, MDS 16.5 (24); kc2 t -0.70, MDS 17.7 (25);
parameter_plateau t +0.34, MDS 19.7 (30); G1, final, regime_lag, kc3 and sample_sufficiency UNMEASURED. Both
nights read the same; no state differs from step 1 (section 11, K6).

**Break-test (addendum 411's seven), on the build.** Reused holdout, hindsight labels: none, `decides: False`
throughout. Small N: A5 states it. Uncounted trials: none; the window list is the census's, not refit.
Cost: the row's own, as built; CL-1003 untouched. Settled ruling: H45's floor and no-path rule kept; the
schedule is the ask, so its live act is held. Duplicated module: `follow_windowed` repeats the gate's three-line
`short_walk` so the library does not import a gate script; the gate is unchanged.

**What the mechanism does that no check requires.** It re-checks its own premise every night and demotes a
family on the first difference, and it bounds itself by the run's remaining time, not by a slack figure.

**Limits.** A demotion is never undone in code. The re-check reaches each family one cell a night. Carried
cells stop at their own `walked_as_of`. Plants: `tests/test_rcl880_1_nightly_forward.py` (11; 9 of the first 10 RED on HEAD
347b573d, the UNMEASURED twin green on both; the 11th, a torn newest record passed over, added with the writer's route).
