# R-CL1063: the loop's bars a year, measured on the series, not 24/7 for every class

Cluster F217-TIMING-LEAK-AND-ROLLING-HOLDOUT, row CL-1063 (logged by A13 under F10 / CL-1061, 2026-12-04).
Session A10, worktree wt-A10, 2026-12-04. An engineering row, no ruling (register: eng, needs_ruling no).

## Route (R4, with file and quote)

The claim: vault `05-build/open-items.md`, CL-1063, *"The loop's annualisation table `BARS_PER_YEAR` counts
24/7 hours for every class at sub-day intervals"*. Step 2, the failing thing's own words:
`scripts/loop_background.py` `BARS_PER_YEAR = {"15m": 4 * 24 * 365, "1h": 24 * 365, ...}`, whose comment
scoped the 24/7 count to crypto (*"intraday crypto is 24/7 so its grains count real hours"*). Step 4, who
consumes it: `run_cell_pipeline` hands `BARS_PER_YEAR[hunt_iv]` to `judge_survivor` as `bars_per_year`. That
value is recorded on `performance.holdout` and read by `holdout_discipline.mintrl_at_target`
(`sr = target_annual / math.sqrt(float(bars_per_year))`), which sizes R-CL774-1 (d)'s retry block. It also
sets the trips-a-year cap. **Answered at step 2, clause (a):** the table's own comment (crypto) contradicts
its use (every class), and `session_floor_bars` (F14 / CL-16) already derives a session venue's bars per date
from the data.

## Differential

- **G1, the table is wrong for session venues** (the row's claim). Separated by measuring the live cache: AMD.US
  1h reads 1,975 bars a year, EURUSD 1h 6,188, BTC-USD 1h 8,760; the table gives 8,760 for all three.
- **G2, the consumer is wrong** (MinTRL should not scale with bars a year). Rejected: MinTRL in bars at a
  per-bar Sharpe of target/sqrt(bpy) is the ruled form (R-CL774-1 (d), addendum 1542), so the input is what
  is wrong.

## Gap (R3)

**Missing:** a bars-a-year figure for the series being judged. **Today without it:** a US-equity 1h cell that
failed must roll about 4.4x the bars the ruled target needs before a counted retry, and FX about 1.4x;
`sharpe_annualised` on those rows is overstated by sqrt(8760/actual), and the trips-a-year cap reads 4.4x
too many trips. **What the mechanism does that the check does not require:** it measures every sub-day class
from its own data (no per-venue table to maintain), reads the table when a series has no full calendar year
(never a guess), and caps at 24/7, so no crypto figure moves.

## Classification

A wrong input corrected to the series' own measurement: the same pattern `session_floor_bars` set (CL-16),
and the register marks the row eng, no ruling. No new threshold is chosen: the target Sharpe, MinTRL's form
and the trips cap's number are unchanged. No money, order, universe or compliance; no §51 amendment.

## Pre-mortem

- A series with a gap year reads low. That is bounded by the median over full years, and by the cap.
- A venue that changed its hours. The median follows the most common year: stated.
- A 1d cell. It is untouched (the 252 convention is the table's own, and crypto 1d's).

## Reconciliation

The code (the table) said 24/7 for every class; the vault (the row) and the table's own comment said crypto
only. The cause is an unbuilt intent: `session_floor_bars` built the data-derived reading for the hunt floor
and not for annualisation. Research: Bailey & López de Prado 2012, eq. 13 (MinTRL, as cited by the row)
fixes the per-bar Sharpe's dependence on the sampling frequency. It was not re-read here; it is the ruled
form (addendum 1542) and is not changed.

## Measurement on our stores

Derived from data, live cache 2026-12-04 via `series_bars_per_year`: AMD_US_1h 1,975; EURUSD_FOREX_1h 6,188;
BTC-USD_CC_1h 8,760 (table 8,760 for each). The row's own count (2023/2024/2025): AMD 1,994 / 2,004 / 1,950;
EURUSD 6,095 / 6,261 / 6,188; BTC 8,759 / 8,784 / 8,760.

**Simulation leg (planted run):** tests/test_cl1063_bars_per_year.py. Its plants were run on HEAD: 8
collected, 8 failed (`series_bars_per_year` absent). After the change: 8 passed. The plant is a 7-bars-a-date,
252-dates session series reading 1,764; the twin is a 24/7 series reading 8,760 exactly, on the same function.

**Agreement:** the code's own comment, the register row and the live cache agree that the sub-day table is
true of crypto only. They disagree on nothing measured. One thing is not measured: how many recorded retry
decisions this would have changed. Rows already on the store keep the bars_per_year they recorded.

## Sources, graded

| Grade | Source | Quoted | Depth, and what it settles here |
|---|---|---|---|
| A | Lo, A. W. 2002, "The Statistics of Sharpe Ratios", Financial Analysts Journal 58(4):36-52, https://ideas.repec.org/a/taf/ufajxx/v58y2002i4p36-52.html | "monthly Sharpe ratios cannot be annualized by multiplying by √12 except under very special circumstances" | ABSTRACT depth, carried from `research/R-CL799-breadth-restated.md` section 7 (fetched 2026-11-19), not re-fetched. Annualising uses the number of periods actually in a year, so the count must be the series' own, and a 24/7 count on a session series is the wrong q. It does not settle the iid caveat, which is unchanged here |
