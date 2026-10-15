# R-F77-2 break test — pre-registration (written 2026-10-15, BEFORE any run)

Session prod-f77. R-F77-2 was the one F77 reading NOT in addendum 715's break
test (its prereg names R-F77-1, -3, -4 only). Under addendum 718 rule 4 it is
break-tested before it is presented.

Ruling under test: "the record is taken on the first NIGHT a period is open, not
on the weekly heavy tier the cluster note names."

## Facts read before registering (they set the world parameters)
* Real nightly record, `data/health/harness_ledger.jsonl` run_on days 2026-09-04..
  2026-10-15: 40 of 42 nights ran (missing 09-06, 10-03) -> p_miss = 2/42.
* Real weekly heavy tier, `data/health/runner.log` `[tier=weekly-heavy]`: every
  Sunday 09-13..10-11 (5 of 5). A missed Sunday costs a week.
* Cost of one take: about 22 s measured (addendum 712); the bound is
  TAKE_TIMEOUT_S = 900 s. v10 carries no nightly wall-time budget (searched
  "budget" / "heavy": the only budgets are H31's false-alarm budget and R-CL-14's
  tester tier budget).
* A late take's effect on the record's VALUE: prod-35's
  `f77/r4_error.json`, |dER| at 7 days' lag <= 0.0041 and at 14 days <= 0.0111 on
  the five reference series, against R5's sd 0.10. So lateness up to two weeks is
  not a value cost; this test does not re-measure it.

## Policies (each through the REAL `breadth_schedule.status` / `judge`)
* N (ruled): attempt on every night the period is DUE.
* W (the cluster note): attempt only on the Sunday heavy night.
* R (H29's rotation reading of "heavy"): attempt on a night with probability 1/7.
Each policy's grace is chosen by the SAME rule the gate fixed for N: the smallest of
(1, 3, 7, 14, 30) days with zero false RED in `measured` and at most one per 100
periods in `stressed`. A policy is never judged at another policy's grace.

## Worlds
`real` (p_miss 2/42, no outage, no failure), the gate's `stressed`, `broken`
(every take fails), `hang` (real misses; a take fails with p 0.5 and each failed
attempt costs the 900 s timeout). Seeds 11, 7, 20261015; 200 worlds x 30 years each.

## Metrics
M1 lateness, days from anniversary to the take: p50, p99, max.
M2 missed periods (no record in the period).
M3 false RED per 100 periods at the policy's own grace (real, stressed).
M4 detection: in `broken`, days from the period opening to its first RED.
M5 cost: in `hang`, nightly seconds spent on failed attempts per period (mean, max).

## Refutation rule (chosen a priori)
REFUTED if W or R, at its own grace, is within 2 days of N on M1 p99 in stressed,
no worse on M2, AND within 2 days of N on M4 (the nightly attempt buys nothing);
or if N's M3 is worse than W's by >= 1 per 100 periods in any world.
HOLDS WITH LIMIT if N's mean M5 exceeds W's by more than 3,600 s per period
(an hour of unattended nightly time a year; a priori, the point a reader of the
runner log would notice). Otherwise HOLDS.
Basis of 2 days: below the grace step (1 -> 3) the sweep itself can resolve.
