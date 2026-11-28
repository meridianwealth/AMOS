# F216 / CL-777, wave 4: amendment 1 to the pre-registration (2026-11-20, session A3), written after the bench's verdict lines and before any overlap figure of `abnormal_day_momentum` was read

The pre-registration (ba49f9b6) is not edited. This file adds one reading and changes no door, threshold or candidate.

**What was seen when this was written:** the six verdict lines and each record's mechanics and cost reading. For
`abnormal_day_momentum` the three records carry `max_excess_phi: null` and `nearest: null`. No `median_phi` or `null_phi`
value of that rule had been opened.

**Why it is null (read in the code, `scripts/run_rule_bench.py` `bench_family`):** the null overlap is computed with
`_with_cell(rule.candidate, "NULL", "1d")` on `rule_bench.null_worlds`, whose worlds are daily. A rule that exists only
on sub-day bars never holds on a daily world, so every null phi is undefined, every excess is undefined, and
`rule_bench.verdict` skips the duplicate door when `max_excess_phi` is None. The duplicate door was therefore NOT READ
for this rule, and the bench's ADMIT at fx 8h passed a door that never opened. That is a defect of the bench for a
sub-day-only rule, logged through the door as a fault of its own; it is not repaired inside this wave.

**The added reading, fixed now:** for `abnormal_day_momentum` on each of its three cells, the excess phi is recomputed
exactly as `bench_family` computes it (`rule_bench.overlap`, `rule_bench.excess_overlap`, the same book, the same
`NULL_WORLDS`, `NULL_BARS`, seed and per-bar volatility rule), with one change: the null worlds are stamped at the cell's
own interval (24-hour stamps from 2020-01-01, the per-bar volatility being the cell's median annual vol over the square
root of its bars a year), and the rule is given that interval. The book families read closes only and are unaffected.
- If the recomputed maximum excess phi is at or above DUPLICATE_PHI (0.40) on a cell, the rule is REFUSE_DUPLICATE there,
  whatever the bench record says.
- If it is under 0.40, the bench's verdict stands.
- If it is undefined again, the rule is NOT admitted on that cell and the cell stays owed.
The record is written beside the bench records as `overlap_abnormal_day_momentum.json`. This reading can only refuse.
