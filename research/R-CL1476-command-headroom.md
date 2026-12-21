# R-CL1476: a run-room command's limit is watched by nothing, so the export button's margin shrinks unseen until a run times out (F120-NIGHTLY-OVER-ITS-LIMIT)

Session A6, worktree wt-A6, 2026-12-21. Row CL-1476 (`05-build/open-items.md`),
logged by session A2 and joined to F120-NIGHTLY-OVER-ITS-LIMIT. One ask,
**R-CL1476-1**: what the watch reads, and the line at which it warns. Research
only until section 4's pre-registration is committed.

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/command_executor.py`
COMMAND_MAP CMD-006: `"<charter>/state/L.json", 120,` and, in
`_execute_journalled`, `common = {"rc": res["rc"], "dur_s": dur, "ended_at": ended_at}`.
The run's duration is written beside its limit and nothing compares the two.

1. **Our own cached data.** The live run store `data/runs/runs.jsonl` (75 rows,
   read 2026-12-21) holds two runs with a duration in three months: CMD-006
   verified in 3.248 s and CMD-007 in 2.587 s, both on 2026-09-19. Every other
   row is `expired` (35 CMD-006, 34 CMD-007). The button is almost never
   pressed, so a watch over run rows alone has nothing to read.
2. **The failing thing's own docstring.** `run_child` kills the child at
   `timeout_s`; `_execute_journalled` files a timed-out run `failed` with
   `why: timeout`. Both say what happens AT the limit. Neither says anything
   about approaching it.
3. **The provenance and its scope.** The 120 s was set in the charter repo's
   C1 executor build (commit 9ae040f4, OneClick addendum 323, 2026-09-19); its
   note `R-C1-executor` lives in the charter repo, not this tree. The one live
   run that day took 3.248 s, so the limit was about 37 times the emit then.
   Its scope is the emit of that day, not the emit of today's stores.
4. **Who consumes the value.** Three readers. The run room's button (a
   timed-out run is a failed export). `tests/test_command_executor.py::test_cmd_006_end_to_end_emits_into_a_temp_charter_and_verifies`,
   the only place the limit has actually bitten (CL-1342's red on F58's,
   F150's and F132's closes). And, not named on the row, every in-process
   `render_l` caller (`scripts/loop_executor.py` `_emit`,
   `scripts/run_health_watcher.py`, the loops): they run the same `build_l`
   with no limit, so they never fail, but they are the emit that actually runs
   all day.
5. **The store that records what actually happened.** The charter's
   `state/L.json`: `meta.emitted_at` is stamped from `now` at the START of
   `build_l` (`l_emitter.py` `build_l`, `"emitted_at": time.strftime(..., time.localtime(now))`),
   and the file's mtime is the moment `render_l` replaced it. Their difference
   is the last emit's own wall time. Measured in 1.1.
6. **The ledger.** The dated note under addendum 1755 (A2's cure, b4b4d6ee)
   records 71.4 s at ec7336c0^, 172.4 s at 26d5ab34 and 61.3 s at b4b4d6ee for
   `build_l` alone against the live stores with the charter in a scratch dir.
   No ruling covers a warning line on a command limit.
7. **External research.** Section 2.

The routing answered at step 5: the defect claim SURVIVES. The limit is real,
nothing reads the margin, and the store shows the margin is already gone (1.1).

### 1.1 Measured on this tree (live charter, read-only, 2026-12-21)

- `C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter\state\L.json`: seq
  32339, `meta.emitted_at` 2026-12-21T20:44:25 (machine local time is UTC,
  `time.timezone` 0), file mtime 20:46:46 UTC. **The last emit ran about
  141 s, past CMD-006's 120 s limit.** A button run started then would have
  timed out. This is one sample; the sampling run in 1.3 gives the spread.
- The child's own overhead is small: `python -c "import adaptive_apex.reporting.l_emitter"`
  took 0.13 to 0.15 s over three runs, so the button's time is the emit's
  time plus at most the lock wait (`_emit_lock_acquire` waits 3.0 s, then
  proceeds without the lock).
- A2's in-isolation 61.3 s and today's live 141 s differ by more than two
  times. In isolation nothing else builds; live, the loops, the watcher and
  the executor each call `render_l`, and the lock gives up after 3 s, so
  builds overlap. The live figure is the one a button run would meet.

### 1.2 A second defect found on the way (logged, not built here)

`l_emitter.py` `_emit_lock_acquire(state_dir, wait_s=3.0, stale_s=30.0)`:
*"on timeout the emit proceeds WITHOUT the lock (a loop is never blocked on
reporting)"*, and a lock older than `stale_s` is removed by the next writer.
The lock is held across `build_l`, which now runs 61 to 141 s. So every
concurrent emitter gives up after 3 s and builds unlocked, and any writer
arriving after 30 s deletes the live holder's lock as stale. The exclusivity C1
built the lock for (CR-023's seq, CL-201) assumed a build of a few seconds.
This is logged through the door as its own row; it is not CL-1476's gap.

### 1.3 R-CL1476-1, the options, each broken alone

**What the watch reads.**

- **R1, the run store only** (the row's literal reading: each terminal run's
  `dur_s` against its runner's `timeout_s`). Broken on the store: two runs in
  three months. CL-1342's 172 s overrun was never a run; it was a test red.
  R1 alone would have read nothing then and reads nothing now.
- **R2, the emit's own wall time as L.json records it** (mtime minus
  `meta.emitted_at`), read against CMD-006's `timeout_s`. It needs no new
  writer: both stamps already exist. Broken alone: it is one sample, the last
  emit, at whatever load that emit met; and it is specific to CMD-006.
- **R3, R2 sampled through the day** (the health watcher already runs every
  five minutes and already calls `render_l`; it records each new seq's wall
  time into a bounded store), graded on the worst of the recent window, plus
  R1 for every runner. Broken alone: a second store, and the watcher's own
  emit is one of the overlapping builds it measures.

**The line it warns at.**

- **T1, past a third of the limit (40 s for CMD-006).** Reuses addendum 984's
  ruled rule for gate budgets, "each budget is THREE times its recorded
  measurement", read backwards: a measurement over a third of its limit has
  less than the ruled margin. Broken alone: the rule was ruled for release
  gate budgets, not for run-room limits; applying it here is an extension.
- **T2, past half the limit (60 s).** Chosen a priori. Broken alone: no source;
  a new number in a health decision path.
- **T3, only at the limit.** The row's own complaint: the first warning is the
  failure.

**What else could close the gap, broken.**

- **Raise CMD-006's limit.** Broken: widens a limit to pass a run, which
  addendum 984's rule forbids for gates ("A budget is never widened to pass
  one run"), and leaves the margin unwatched at the new number.
- **Make `build_l` faster.** Broken as a close: it answers today's number and
  watches nothing, so the next growth is unseen again. It is a cure, owed
  separately; the watch is what names it.

## 2. Step 2 — the sources at each break, graded, and the stores re-read

The sources were found, fetched and quoted by a research leg (this session's
`research-leg` agent, 2026-12-21). It fetched through a summarising model, so
every quote below is verbatim as that model returned it, not checked against
the raw text. R1 re-fetches them. PDFs did not render and are marked UNFETCHED.

| Grade | Source | Quote | Scope | Bears on |
|---|---|---|---|---|
| A | He, Dai, Gu, "TFix+: Self-configuring Hybrid Timeout Bug Fixing for Cloud Systems", arXiv:2110.04101 (https://ar5iv.labs.arxiv.org/html/2110.04101) | "If the timeout value is set to be too small, the system will experience repeated failures due to frequent timeout."; "a fixed timeout setting cannot handle unexpected workload changes or environment fluctuations." | 91 timeout bugs in six Apache systems (16 reproduced). It SETS limits from a workload regression padded by 2x its worst fitting error. It does not warn. Preprint: peer review not confirmed, so A may be overstated. | That a limit fixed at one workload goes stale as the workload grows (1.0 step 3). Its 2x pad over a measured worst sits beside addendum 984's 3x. |
| B | Beyer et al., *Site Reliability Engineering*, ch. 6 (Google publishes it and sells cloud) (https://sre.google/sre-book/monitoring-distributed-systems/) | "Latency increases are often a leading indicator of saturation."; "It looks like your database will fill its hard drive in 4 hours."; "the idea that most of your requests are near the mean is just hopeful thinking" | Doctrine for request latency, no measured N. | Warn on the rising duration before the limit. Read the tail, not the mean. |
| B | Beyer et al., *Site Reliability Engineering*, ch. 6, the same chapter (https://sre.google/sre-book/monitoring-distributed-systems/), **ARGUES THE OTHER WAY** | "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts"; the symptom-versus-cause distinction "is one of the most important distinctions in writing good monitoring" | Same as above. | A duration warning is a cause, not a symptom. Against PAGING on it, and against a complex rule. |
| B | Google SRE Workbook ch. 5, "Alerting on SLOs" (https://sre.google/workbook/alerting-on-slos/), **ARGUES THE OTHER WAY** | "Precision is low: The alert fires on many events that do not threaten the SLO."; "Precision: The proportion of events detected that were significant." | Error-rate SLOs only. | Against grading one sample. Precision and recall are the scoring yardstick for the gate. |
| B | Brendan Gregg, "The USE Method" (Gregg sells books and consulting) (https://www.brendangregg.com/usemethod.html) | "a total utilization of, say, 70% can hide short bursts of 100% utilization" | Device utilisation, not job time against a limit. | Against reading an average. The worst sample is the one that meets the limit. |
| B | Wikipedia, "Shewhart individuals control chart" (secondary; cites Wheeler, *Understanding Variation*, 2000) (https://en.wikipedia.org/wiki/Shewhart_individuals_control_chart) | limits are "adding or subtracting 2.66 times the average moving range to the process average" | Encyclopaedia, no minimum N. | An XmR limit comes from the job's own spread and never looks at the kill limit. That is right for "did it change", wrong for "will it time out". `health/checkers/alive.py` `xmr_limit` already exists. |
| NOT USED | Dai, He, Gu, Lu, "Understanding Real-World Timeout Problems in Cloud Server Systems", IC2E 2018 (https://tingdai.github.io/files/understanding_IC2E18.pdf) | not read (PDF binary) | — | Background only, not leaned on. |
| NOT USED | Dean & Barroso, "The Tail at Scale", CACM 56(2) 2013, abstract only (https://research.google/pubs/the-tail-at-scale/) | "It is challenging to keep the tail of the latency distribution low ... as overall utilization increases." | Abstract only. | Load inflates the tail: the live 141 s against 61 s in isolation is that effect. |

**No source sets a warning line as a fraction of a timeout.** Neither a third
nor a half is sourced externally. T1's only basis is our own ruling (addendum
984: a budget is three times its measured runtime), read backwards and
extended from release-gate budgets to run-room limits. T2 has no basis at all.
Under R1, T1 is "chosen a priori, by extension of a ruled rule", and that
extension is the provisional part of R-CL1476-1.

**E, worth pre-registering:** replay planted duration histories under each line
(limit/3, limit/2, an XmR upper limit, only-at-the-limit) and score precision,
recall and warning lead before the first timeout. That is step 4's gate.

### 2.1 The stores, re-read at the breaks (2026-12-21, live, read-only)

- **Which code wrote the 141 s (assumption checked, amos-assistant's
  challenge).** The standing loops run `releases/current`, r20261207-0ba5bb7
  (commit 0ba5bb7, 2026-12-05). `git merge-base --is-ancestor` puts neither
  CL-1342's regression (ec7336c0, 26d5ab34) nor A2's fix (b4b4d6ee) in it. So
  the 141 s is pre-regression code, which A2 measured at 71.4 s alone. The
  doubling is overlap, load or store growth, not CL-1342. **A sample is
  meaningless without the code that produced it, so the watch records the
  emitter's release commit on every sample.**
- **How often an emit happens.** A 15-minute watch of L.json from 20:59Z saw
  no new seq after 32339. Three callers emit: `scripts/loop_executor.py` (on a
  run or an inputs-ledger change), `scripts/loop_tester.py` (once a cycle) and
  `scripts/run_health_watcher.py` (only when it files alarms). Emits are
  sporadic, so the nightly reading L.json once sees one sample at most. A
  reader that samples every five minutes (the watcher's own cycle) catches
  each new seq. This breaks R2 alone and keeps R3.
- **R1 re-read.** Two timed runs in `data/runs/runs.jsonl` in three months.
  R1 stays as the per-runner half: it costs one read, and it is the only
  record for the other eight runners.

**Agreement and disagreement:** the code (the duration and the limit are both
recorded, and nothing compares them), the vault (CL-1476's row; addendum 984's
3x rule) and the research (TFix+: a fixed limit goes stale as the workload
grows; SRE ch. 6: rising latency leads saturation) agree that the margin must
be watched before the limit. They DISAGREE on the line: research gives no
fraction, and our 3x rule was ruled for another scope. SRE ch. 6 also argues
against paging on a cause. So the watch files a receipt and a work order, and
it does not page.

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1476-1: RECOMMEND R3 read on T1, filed and never paged (PROVISIONAL, self-resolved)

**The mechanism**, new module `adaptive_apex/health/command_headroom.py`:

1. **The sampler.** On every health-watcher cycle (five minutes), it reads the
   charter's `state/L.json`: `meta.seq`, `meta.emitted_at` and the file's
   mtime. For a seq not yet recorded, it appends one row with the seq, the
   emit's wall time (mtime minus `emitted_at`), and the `release_id` and
   `commit` of `releases/current`, the code every standing emitter runs.
   Store: `data/health/command_headroom/emit_times.jsonl`, under a
   subfolder like `nightly_task`'s, so the store-liveness census learns no
   cadence from it. It never raises into the watcher.
2. **The receipt, `HC.command.headroom`,** read by the nightly:
   - **CMD-006, from the sampler.** The WORST emit among the samples written
     under the release that is current at grading time. A sample from other
     code is listed but not graded (2.1: a sample means nothing without its
     code).
   - **Every runner with a limit, from the run store.** The worst `dur_s` of
     its terminal runs, against its own `timeout_s`, and any run filed
     `why: timeout`.
   - **The readings:**
     - AMBER when a worst exceeds a third of its limit (T1).
     - RED when a worst reaches the limit, or a run timed out under the
       current release. The limit is the existing one; no new number.
     - SKIPPED, UNMEASURED, with no sample.
   - The line names each command, its worst, its N, its limit and the
     margin, so a reader sees how close each one is.
3. **Born in SHADOW (H68)** and registered in `health/detector_changes.py`.
   It files a receipt, and its AMBER or RED becomes a work order through the
   ordinary route. **It does not page**: a duration is a cause, not a
   symptom (SRE ch. 6, section 2), and the button's own failure is already
   filed loudly.

**What the mechanism does that the check does not require (R3).** The row's
check is "something compares `dur_s` with `timeout_s`". The mechanism also:

- measures the emit the button runs, all day, without anyone pressing it
  (R1 alone would have read nothing for CL-1342);
- ties every sample to the code that produced it, so a regression, a cure or a
  stale release is told apart from store growth;
- covers every runner in COMMAND_MAP, not only CMD-006.

**The line, T1 = a third of the limit (40 s for CMD-006).** Basis: addendum
984's ruled "each budget is THREE times its recorded measurement", read
backwards. A measurement past a third of its limit has less than the ruled
margin. That rule was ruled for release-gate budgets; extending it to
run-room limits is this reading's provisional half. It is chosen a priori,
before the replay in step 4, and it is not fitted to the 61 s or the 141 s.
**The consequence, stated now:** T1 reads AMBER at once on today's stores
(61.3 s alone, 141 s live). That is the row's own claim that the margin is
gone, not noise.

**Worst, not median.** Gregg (a 70% average "can hide short bursts of 100%"),
SRE ch. 6 ("near the mean is just hopeful thinking") and Dean & Barroso (load
inflates the tail) all bear on this. The button meets whatever load is
current, so the worst sample is the one that meets the limit. The Workbook's
precision objection to a single sample is answered by printing N and by
filing, not paging. A single slow sample makes a work order, not a 3 a.m.
call.

**Not XmR.** `health/checkers/alive.py` `xmr_limit` answers "did this
change", from the job's own spread, and never reads the kill limit. A duration
creeping up smoothly over months stays inside its own limits and times out
anyway. Kept as a named alternative in the gate.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout:** none. The gate's histories are planted on fresh seeds.
  The live 141 s is read once as a replay, and nothing is tuned on it.
- **Hindsight labels:** T1 comes from a ruling that predates this row
  (addendum 984, 2026-10-29). It was chosen in step 3, before step 4's
  replay. A planted history's truth (will it time out within the horizon) is
  computed from the plant, not from the rule.
- **Small N per cell:** the live store has one sample. The receipt prints N
  with every worst, and a reading on N=1 is said to be N=1. It files; it does
  not page.
- **Uncounted trials:** four lines are tried and all four are reported in
  step 4: T1, T2 (half), T3 (only at the limit) and XmR.
- **Cost differences:** none. No money, no venue, no order path.
- **A settled ruling it re-opens:** none. Addendum 984 is extended, not
  changed, and the extension is the provisional half. CMD-006's 120 s is
  left alone: widening it is refused (1.3).
- **An existing module it duplicates:** none found.
  `capability_inventory --check dur_s` returns no module. `nightly_task`
  reads the scheduler's limit for the nightly. `release_gates` budgets
  gates. `alive.xmr_limit` reads change, not margin. None reads a command's
  duration against its limit. `xmr_limit` is reused as the gate's
  alternative, not re-built.

**Agreement:** the code (the duration and the limit are both recorded, and
nothing compares them), the ruling (addendum 984's 3x margin) and the research
(TFix+: a fixed limit goes stale as the workload grows; SRE ch. 6: rising
latency leads saturation; Gregg: read the burst, not the average) agree on a
worst-sample watch that warns before the limit. They DISAGREE on two points.
No external source gives the fraction: T1 rests on our own ruling, extended,
and that is the provisional half of R-CL1476-1. And SRE ch. 6 argues against
alerting on causes at all, which the recommendation meets by filing rather
than paging.

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_rcl1476_headroom.py

The gate is committed ALONE, after this section and before any build code or
scored run. Fixed seeds 20261221 and 1476, plus one fresh seed at run time,
named in the results. M3 to M5 are exact, and one miss is RED. M2 carries the
stated thresholds below.

**What exists, checked at step 4** (`tools/capability_inventory.py --check`):
- `dur_s` and `over its limit` match no module.
- `headroom` matches twelve modules, none about a command's duration against
  its limit (`alerts/ask.py` is a money budget; `execution/venue_call_counter.py`
  is a venue's call counter).
- `timeout_s` matches sixteen modules. Each sets or applies a limit, and none
  compares a measured duration with it.
- `health/checkers/alive.py` `xmr_limit` is REUSED as the gate's XmR
  alternative, not re-built.

**The interfaces the build will expose, named now so the gate is written
against them,** in `adaptive_apex/health/command_headroom.py`:
- `WARN_FRACTION = 1/3`, with its basis on the line (addendum 984, extended;
  R-CL1476-1 provisional).
- `emit_wall(meta: dict, mtime: float) -> float | None`: mtime minus
  `meta.emitted_at` parsed as local time. None when either is missing or the
  difference is negative.
- `sample_emit(live, charter_root, observed_at, *, release=None) -> bool`:
  appends at most one row per new `seq` to `STORE_REL`
  (`data/health/command_headroom/emit_times.jsonl`). The row carries `seq`,
  `emitted_at`, `written_at`, `wall_s`, `release_id`, `commit` and
  `observed_at`. It returns True on an append. It never raises.
- `grade(samples, runs, command_map, release_id) -> (outcome, line, rows)`,
  PURE, no clock and no store:
  - CMD-006's worst is the max `wall_s` over the samples whose `release_id`
    equals `release_id`. Each runner's worst is the max `dur_s` over its
    terminal runs.
  - RED when a graded worst is >= its runner's `timeout_s`, or a run is filed
    `why: timeout`.
  - AMBER when a graded worst is > `timeout_s * WARN_FRACTION`.
  - GREEN when every graded worst is at or under the line.
  - SKIPPED when nothing is graded.
  - Samples under another release are listed in `rows` and never graded.
- `headroom_receipt(run_on, live=".", shadow=False) -> (CheckReceipt, line)`,
  question `HC.command.headroom`. In shadow, an AMBER or RED reads SKIPPED,
  naming what it would read.
- The health watcher calls `sample_emit` once a cycle. The nightly appends
  `headroom_receipt`. `health/detector_changes.py` registers the question,
  born in shadow.

**The invariants.**
- **M1, the live record, read-only.** `emit_wall` on the live L.json equals
  the mtime minus `emitted_at` computed independently. `grade` over the live
  run store and the one live sample is REPORTED with its N, not predicted.
- **M2, planted histories: does the line warn before the timeout?** 400
  worlds per seed. Each is a duration series of 60 samples against a 120 s
  limit. It has a base of 3 to 60 s; a smooth creep (linear or compounding,
  0 to 3% a sample); multiplicative load noise (lognormal, sigma 0.1 to
  0.4); and, in half the worlds, load bursts (1 sample in 10 multiplied by
  1.5 to 2.5). A world's truth is "times out" when any sample reaches 120 s.
  Each line is scored on the samples before the first timeout:
  - T1 (worst > 40 s), T2 (worst > 60 s), T3 (only at 120 s), and XmR (a
    sample over `xmr_limit` of the first 10).
  - Recall: the share of timing-out worlds warned at least one sample
    before their first timeout.
  - Precision: the share of warned worlds that do time out within the 60.
  - Lead: the median number of samples between the warning and the first
    timeout.
  - **Pass:** T1's recall >= 0.95, T1's recall >= T2's, and T1's recall >=
    XmR's on the smooth-creep worlds without bursts.
  - **Reported, not gated:** precision for every line. The receipt files and
    does not page, so a lower precision costs a work order, not a call.
    Materiality: 0.95 is chosen a priori as "misses at most one timing-out
    world in twenty".
- **M3, the grade is exact.** Over planted (samples, runs, release) worlds,
  `grade` equals a reference written from the rule in this section on every
  world:
  - every outcome at its boundary: worst = limit/3, just over it, = limit;
  - a timeout row;
  - empty inputs;
  - samples under another release only.
- **M4, the sampler is idempotent and never raises.** The same seq polled
  twice gives one row. A new seq gives one row. A missing L.json, a torn
  L.json, or one without `meta` gives no row and no exception.
- **M5, the gate's own plants.** Each must turn its invariant RED:
  - (a) the median in place of the worst turns M2 RED (recall on burst
    worlds) or M3 RED;
  - (b) grading samples across releases turns M3 RED;
  - (c) a sampler that appends on every poll turns M4 RED;
  - (d) the line at the limit (T3 as the AMBER line) turns M2 RED, because
    its lead is 0.

**Plants and twins in the test file** (`tests/test_cl1476_command_headroom.py`),
each plant RED on HEAD before the build (the module does not exist):
- P1: one sample of 61.3 s under the current release reads AMBER, naming
  CMD-006, 61.3, N=1 and the 120 s limit. TWIN: 3.2 s reads GREEN.
- P2: a sample of 141 s (over the 120 s limit) reads RED. TWIN: 39 s
  reads GREEN.
- P3: a run filed `why: timeout` reads RED, naming the runner. TWIN: a
  verified run at 2.6 s of 300 reads GREEN.
- P4: a 200 s sample under an OLD release beside a 10 s sample under the
  current one reads GREEN and lists the old sample. TWIN: both under the
  current release reads RED.
- P5: `sample_emit` on the same seq twice appends one row. TWIN: two seqs
  append two.

**Decision rule.** M1 reported; M2 to M5 pass, so R-CL1476-1's recommendation
stands as built. If M2 fails on T1 while T2 or XmR passes, the recommendation
is re-opened in step 3 and not built on T1. If M3 to M5 fail, the build is
wrong and is fixed before it lands.

## 5. Step 4c — results, against the pre-registration at 10198ac0 (gate committed alone at 4e1d6f84, build 936ab9b7)

**Simulation leg:** scripts/mc_rcl1476_headroom.py, run 2026-12-21 on the build 936ab9b7 with fixed seeds 20261221
and 1476 and the fresh seed 211476: **GREEN, 0 failures.** Record
`artifacts/mc_rcl1476_headroom/run_2026-12-21.json`.

- **M1, live, read-only.** `emit_wall` on the live L.json (seq 32339) gives 141.072 s, equal to the gate's own
  mtime minus `emitted_at`. The live grade, REPORTED and not predicted, is **RED**: "CMD-006 emit: worst 141.072 s
  of 120 s (N=1, line 40.0 s, margin -21.1 s)". The run store's two timed runs read 3.248 s of 120 s and 2.587 s
  of 300 s. The nightly's receipt on the live tree today reads GREEN only because no sample has been recorded
  yet: the sampler is not wired (section 6).
- **M2, planted histories (recall / precision / median lead in samples; timing-out worlds):**

  | seed | T1 (> 40 s) | T2 (> 60 s) | T3 (at 120 s) | XmR | T1 smooth | XmR smooth |
  |---|---|---|---|---|---|---|
  | 20261221 | 0.988 / 0.469 / 29.5 (160) | 0.956 / 0.533 / 25 | 0.0 / 1.0 / 0 | 0.575 / 0.427 / 23 | 1.0 | 0.75 |
  | 1476 | 0.968 / 0.551 / 26 (188) | 0.883 / 0.635 / 24 | 0.0 / 1.0 / 0 | 0.543 / 0.490 / 18 | 1.0 | 0.778 |
  | 211476 | 0.989 / 0.497 / 28 (174) | 0.960 / 0.578 / 25 | 0.0 / 1.0 / 0 | 0.523 / 0.458 / 23 | 1.0 | 0.683 |

  T1 passes on every seed: recall >= 0.95, at or above T2, and at or above XmR on smooth worlds.
  **Stated cost:** T1's precision is about 0.47 to 0.55. About half the worlds it warns on do not time out within
  60 samples, which is the price of the earlier warning. Precision was reported and not gated, because the
  receipt files and does not page.
- **M3 exact** on 312 worlds per seed, the boundaries included. **M4 exact.**
- **M5:** all four plants caught on every seed: (a) median, (b) all releases, (c) every poll and (d) the line at
  the limit, whose recall is 0.

**Agreement:** the code (built: the worst sample under the current release, against a third of each limit), the
ruling (addendum 984's 3x margin, extended) and the research (TFix+: a fixed limit goes stale; Gregg and SRE
ch. 6: read the burst, not the mean) agree with the replay. T1 warns about 28 samples ahead, where T3 warns at
the failure and XmR misses about half. They DISAGREE where section 3 said: no external source gives the
fraction, so T1 rests on our own rule extended (the provisional half of R-CL1476-1), and T1 buys its recall
with about 0.5 precision.

## 6. Step 4c — results, re-read against the gate as committed alone at ad46a6c4 and 2ca51c02 (pre-registration 10198ac0)

The gate's first commit, 4e1d6f84, also carried its NON_RECORD_SITES declaration in `gate_report.py`. The census
requires that declaration in the same commit, and ask_readiness G1 requires a gate commit that carries the gate
only. ad46a6c4 commits the gate alone, with a docstring amendment only. 2ca51c02 commits it alone again: R24's seeds entry is written as the literal [20261221, 1476], the values FIXED_SEEDS holds, because the R-24 (c) census reads R24 as a literal. Re-run at both commits. Re-run there on the build 936ab9b7 with
the same seeds (20261221, 1476, fresh 211476): **GREEN**. The M2 table and all four plants are identical, key for
key, to section 5's record, and the live replay reads RED as before.

**Corrections to section 2, dated 2026-12-21, made with this section.** The second SRE ch. 6 row now names its
URL, which it lacked. The two rows read at abstract depth or not at all (Dai et al. IC2E 2018; Dean & Barroso
2013) are now marked NOT USED, in place of UNFETCHED. Neither carries a decision: Dean & Barroso was cited only
for the live 141 s against 61 s, which is our own measurement (1.1).

**Agreement:** as in section 5. The code, the ruling (addendum 984, extended) and the research (TFix+, Gregg,
SRE ch. 6) agree on the built watch. They disagree on the fraction, which no external source gives, and that is
the provisional half of R-CL1476-1.
