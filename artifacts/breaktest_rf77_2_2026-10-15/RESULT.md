# R-F77-2 break test — result (2026-10-15, session prod-f77)

Ruling: the yearly breadth record is taken on the first NIGHT a period is open, not on
the weekly heavy tier. Pre-registration `prereg.md` (hash and time in `prereg.sha256`,
written before any run); one deviation, `DEVIATION.md` (it favours the alternative).
Script `sim.py`, the real `breadth_schedule.status` and `judge`; results `results.json`;
seeds 11, 7, 20261015; 200 worlds x 30 years per policy, world and seed.

**VERDICT: HOLDS** on all three seeds.

| | N (ruled, nightly) | W (weekly heavy, Sunday) | R (1/7 rotation) |
|---|---|---|---|
| grace by the gate's own rule | 1 | none of 1-30 qualifies | none |
| M1 lateness p99, real / stressed (days) | 1 / 16-17 | 12-13 / 26-27 | 30-32 / 41-44 |
| M2 missed periods | 0 | 0 | 0 |
| M3 false RED per 100 periods, real / stressed | 0 / 0.28-0.48 | 0 / 2.1-2.4 (at grace 30) | 4.5-6.3 / 16.5-20.8 |
| M4 broken: days to first RED, p50 / max | 2 / 4-5 | 31 / 33 | 31 / 33-34 |
| M5 hang: failed-attempt seconds per period, mean | 893-919 | 887-931 | 875-900 |

Against the rule: W is 9-10 days worse on stressed p99 lateness and 29 days slower to
detect, so the nightly attempt buys something (clause 1 not met); N's false RED is lower
than W's, not higher (clause 2 not met); N's hang cost is within 44 s of W's per period
against the 3,600 s limit (no limit). The weekly tier cannot meet the gate's false-RED bar
at ANY grace up to 30 days, because one missed Sunday (real rate 2 of 42 nights) costs a
week; that is the finding the docstring's "buys nothing" sentence asserted without a test.

Stated, and equal for every policy: a take that hangs costs its 900 s timeout every night
it is attempted (up to 14,400 s in one period in the hang world), inside the nightly.
Not a refutation; no nightly wall-time budget exists in v10 to measure it against.
