# R-CL245 — the weekly cost job reads its own record before it runs (CL-245, F75)

Session adaptive-apex-oneclick-prod-c5, 2026-10-28. F75 handed by Hussain
("yes" to "prod-c5 builds F75?", relayed by amos-assistant). The cluster's other
row, CL-353 (the weekly GBP 10 probe), was built on 2026-10-20 in 0f2d6e1 and
its evidence is `research/R-CL244-release-gates-and-probe-cadence.md`; this
note is CL-245's, and §4 says why the two jobs take OPPOSITE rules.

## 1. The gap, named before the build (R3)

CL-245: *"The 'weekly' cost-sensitivity re-judge runs in full on every daemon
start, then sleeps a week, so each restart of the loop re-runs it."*
`scripts/cost_sensitivity_weekly.py` `main` called `run_once` at once on every
start and only then `time.sleep(a.interval_seconds)`; nothing read when the last
run was. What the system does today in its absence: every restart re-runs a
re-judge of up to two hours on eight workers, and replaces the latest copy the
nightly reads.

What the mechanism does that no check requires: it reads the job's OWN record
of a FINISHED run (the dated summaries, plus the latest copy), sleeps to the
start of the due day rather than a fresh week, keeps a person's one-shot run
always available, and keeps a dry run off the run's record name.

## 2. Sources, graded

| Grade | Source | What it says here |
|---|---|---|
| A | anacron(8), the Linux man-pages project (man7.org), read 2026-10-28 | *"Anacron checks whether this job has been executed in the last n days"*; *"If a job has not been executed in n days or more, Anacron runs the job's shell command"*; *"After the command exits, Anacron records the date (excludes the hour) in a special timestamp file for that job."* The date is recorded at COMPLETION, by day, so an interrupted job runs again |
| A | systemd.timer(5), freedesktop.org, `Persistent=`, read 2026-10-28 | *"If true, the time when the service unit was last triggered is stored on disk"* and a missed run is caught up *"immediately"* at activation. The CONTRARY design: the record is the TRIGGER (the start), so a killed run counts as run |
| B | Gray and Reuter, *Transaction Processing*, 1993, write-ahead logging (cited in R-CL244 §2, not re-read here) | the intent is durable before the act; the right rule where the act must happen AT MOST once |

Decided on A. The two A sources disagree on WHEN the record is written, and
that disagreement is the choice this build makes (§4), not a conflict to
resolve: anacron's completion record suits a measurement that should run at
least once a week; the trigger record suits an act that must run at most once.

## 3. Measured on this tree (2026-10-28)

- `data/health/cost_sensitivity_run.log`: 101 completed-run lines from run_on
  2026-09-19 to 2026-10-27, on 26 distinct days (the row measured 94 by
  2026-10-13). Replaying the rule over that sequence allows 6:
  2026-09-19, 09-26, 10-03, 10-12, 10-20, 10-27.
- `artifacts/counterfactual/`: 30 dated summaries, none a dry run, none with a
  `run_on` other than its folder. On the live record `cadence_due` reads NOT
  due today: last completed run 2026-10-27, wait 6 days.
- No reader other than this job opens a dated `summary.json` (grep over
  `adaptive_apex/`, `scripts/`, `tools/`): the nightly reads only the latest
  copy (`adaptive_apex/health/full_assurance.py`), so naming a dry run's
  summary apart changes no reader.

## 4. Simulated, and the break test

`scripts/mc_cl245_weekly_cadence.py` drives the REAL `main` on a simulated
clock, pre-registered in `artifacts/mc_cl245_weekly_cadence/preregistration.md`
before the gate existed, with four dated amendments:

- BUILD (amendment 2): a not-due start slept `wait_days x 86400` from the
  restart instant, so every restart pushed the schedule toward the end of its
  day (gap 7.64-7.87 days with no kill). It now sleeps to the start of the due day.
- BUILD (amendment 3): a dry run wrote its summary under the run's record name,
  and two dry runs in a row hid a finished run, so the job ran twice in three
  days (seed 245). A dry run now writes `summary_dry.json`.
- GATE (amendments 1 and 4): two plants could not fire in random worlds; two
  deterministic scenarios (S-DRY-FIRST, S-DRY-TWICE) make them fire.

Full run: seeds 7, 11, 245 and fresh 281028, 40 worlds per lambda in {0.1, 1, 3} plus the two scenarios, 482 worlds: **I1 (never twice in a week) and I2 (never a lost week, max gap 7.5 days) hold in every world; all six plants RED** (no-guard I1 32/32, start-record I2 23/32, full-sleep I2 31/32, count-dry I2 32/32, folder-only I1 8/32, dry-takes-record I1 3/32). **The gate is RED on I3 alone**: in 5 of 482 worlds, all at lambda 3, completed plus killed runs were 1.54-1.69 a week against the pre-registered 1.5. The bound was this session's own a-priori arithmetic and it was wrong. At lambda 3 the MEAN is about 1.28, because 22% of two-hour runs are killed and each is re-run, which is anacron's rule doing its job. The old loop's figure is about 21. The bound was NOT changed after the run (amendment 5). Record: `artifacts/mc_cl245_weekly_cadence/run_seeds_7_11_245_281028.json`.

Why not write-ahead here, as the probe does: the `--plant-start-record` arm IS
the probe's rule applied to this job, and it breaks I2: a run killed by a
restart is counted as done and the week's measurement is lost. A lost week of a
measurement is the cost; for the probe, a double venue order is the cost. Each
job takes the rule whose failure is the cheaper one.

**Agreement:** the A sources, the measurement and the simulation agree. The log
replay (101 runs, 6 allowed) and the simulation's no-guard plant both show the
re-run on every start. The simulation confirms anacron's completion record:
the trigger record (systemd's, and the probe's write-ahead) loses weeks to
kills, which is the right price for a venue order and the wrong one for a
measurement. They disagree on nothing. The two build defects were found by the
simulation, not by the sources or the replay.

## 5. Known gaps, carried

- A missing or unreadable record RUNS the job (it fails open). This is chosen
  on purpose: it is a measurement, and the probe fails closed instead.
- A person's dry run still replaces the latest copy the nightly reads. That is
  the job's behaviour from before this fold and is not changed here.
- The probe (CL-353) sleeps a full interval after a not-due cycle, so its gap
  can reach almost two weeks. Ruling 4 bounds it at most once a week and sets
  no lower bound, so this is a LIMIT, not a defect.
