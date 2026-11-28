# Pre-registration — CL-245 (F75): the weekly cost job's cadence read from its own record

Written 2026-10-28 by session adaptive-apex-oneclick-prod-c5, BEFORE the gate
`scripts/mc_cl245_weekly_cadence.py` existed. The build it tests
(`scripts/cost_sensitivity_weekly.py` `cadence_due`, `last_completed_run`,
`main`) was written and unit-tested first; only the replay over the real run log
(101 completed runs, 2026-09-19 to 2026-10-27; the guard allows 6) had been
measured.

## The world

The gate drives the REAL `main` of `scripts/cost_sensitivity_weekly.py` with
`--continuous --interval-seconds 604800`, on a simulated clock (`time.sleep` and
the date read at the loop's edge are the simulation's), against a temporary
record folder and latest copy. The re-judge (`run_once`) is a stub that takes
2 hours of simulated time and, when it finishes, writes the dated summary by the
first-record-stands rule and replaces the latest copy, exactly as the real one
does.

- Horizon: 182 days per world.
- RESTARTS: Poisson in time at rate lambda per day, lambda in {0.1, 1, 3}
  (chosen a priori to bracket the measured churn: 101 completed runs in 39 days,
  about 2.6 a day, is a lower bound on starts). A restart kills the running
  process at once and a new one starts at the same instant with `--run-on` the
  simulated date (the manager's LAUNCH_DATE). A run in progress is lost and
  writes nothing.
- DRY RUNS: a person's `--dry-run` at rate 0.05 per day, which writes the dated
  summary (marked dry) by first-record-stands and replaces the latest copy
  (marked dry), and does not touch the loop.
- Worlds: 40 per lambda per seed. Fixed seeds 7, 11, 245; one fresh seed, the
  run day spelled 281028 (never a date-spelled fixed seed).

## Invariants (every world, every lambda, every seed)

- **I1 never twice in a week:** the run_on dates of consecutive COMPLETED real
  runs differ by 7 days or more.
- **I2 never a lost week:** after the first completed run, no gap between
  consecutive completed real runs, and no gap from the last one to the horizon,
  is longer than 7.5 days. The half-day margin covers re-runs after kills
  (anacron's rule re-runs at once) and the date granularity.
- **I3 compute:** completed plus killed runs per 7 days is at most 1.5 on
  average over the world at every lambda (the old loop's is about lambda x 7).

## Plants (each must turn the gate RED; the twin, the build as written, GREEN)

- `--plant-no-guard`: the cadence is bypassed (the old loop). Must break I1.
- `--plant-start-record`: the run is recorded when it STARTS (write-ahead, the
  probe's rule), so a killed run counts. Must break I2.
- `--plant-full-sleep`: a not-due start sleeps a full interval, not the
  remainder. Must break I2.
- `--plant-count-dry`: a dry run's summary counts as a run. Must break I2.
- `--plant-folder-only`: the latest copy is not read, so a day whose folder a
  dry run took is never counted. Must break I1 or I3 (the day's restarts re-run
  the job).

Exit 0 GREEN only if I1-I3 hold in every world of every seed and every plant
reads RED. A decision rule is not changed after a run: a defect found is an
amendment below, dated, naming whose defect (build or gate) it fixes.

## Amendment 1 (2026-10-28, before any run; the GATE's defect)

`--plant-folder-only` is close to unfireable in the random worlds: the loop
wakes at the due day's first instant and runs at once, so a dry run almost never
takes the due day's folder before the real run. A plant that cannot fire proves
nothing. Added: one deterministic scenario, S-DRY-FIRST: no random restarts,
the first run on day 0, a dry run at day 7 00:00 (it is applied before the
loop's wake at that instant), and one restart at day 7 05:00. I1-I3 are read on
it as on every world, and every plant is run on it as well.

## Amendment 2 (2026-10-28, after one smoke run at 3 worlds per lambda; the BUILD's defect)

The twin broke I2 in 23 of 28 worlds with no kill at all (max gap 7.64-7.87
days): a not-due start slept `wait_days x 86400` from the restart instant, so it
woke on the due DATE at the restart's time of day, and every restart pushed the
schedule later. The build now sleeps to the start of the due day (a clock read
at the loop's edge, orchestration only); the gate's simulated clock answers
`datetime.now` as it answers `date.today`. No invariant, bound, rate or plant
changed. Smoke figures are not evidence; the full run follows.

## Amendment 3 (2026-10-28, after the second smoke run; the BUILD's defect)

The twin broke I1 once (seed 245, lambda 0.1): a dry run took the due day's
folder before the real run, a second dry run the next day replaced the latest
copy, and with both pieces of evidence gone the next restart re-ran the job two
days after the last. The real job behaved so: `run_once` wrote a dry run's
summary under the run's own record name. A dry run is not a run: it now writes
`summary_dry.json` beside the record, and the stub does the same. A sixth
plant, `--plant-dry-takes-record` (the old naming), must turn the gate RED (I1
or I2). In S-DRY-FIRST the dry run no longer takes the folder, so
`--plant-folder-only` is read on whether it still fires; if it cannot fire it
is reported unfireable rather than counted, since the defect it guards is now
closed at the source. No invariant, bound or rate changed.

Decided in the same amendment, before any further run: `--plant-folder-only` is
run on the OLD naming (a dry run takes `summary.json`), because what the latest
copy still defends is the history, folders a dry run took before this fold; on
the new naming it cannot fire and would prove nothing.

## Amendment 4 (2026-10-28, after the third smoke run; the GATE's defect)

`--plant-dry-takes-record` read GREEN: the defect needs TWO dry runs in a row
(the first takes the due day's folder, the second replaces the latest copy),
which the random worlds produced once by chance. Added a second deterministic
scenario, S-DRY-TWICE: the first run on day 0, dry runs at day 7 00:00 and day
8 06:00, one restart at day 9 05:00. Read like every world, every plant run on
it. No invariant, bound or rate changed.

## Amendment 5 (2026-10-28, after the full run; a finding, NOT a change)

The full run (seeds 7, 11, 245 and fresh 281028; 40 worlds per lambda; record
`run_seeds_7_11_245_281028.json`) reads RED on I3 alone: in 5 of 482 worlds,
all at lambda 3, completed plus killed runs per week were 1.54 to 1.69 against
the registered 1.5 (14 to 18 kills over 26 weeks). I1 and I2 held in every
world, and all six plants read RED. The bound was this session's own a-priori
arithmetic and it was wrong: at lambda 3 a two-hour run is killed with
probability 1 - exp(-0.25) = 0.22, so the MEAN is about 1.28 a week, and 26
weeks put the tail above 1.5. Each of those extra runs re-measures a week whose
run was killed, which is the rule chosen (anacron's). The old loop's figure at
lambda 3 is about 21 a week. The bound is NOT changed after the run, and the
gate stands RED on I3 at lambda 3 as the record of it.
