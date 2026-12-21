# R-CL1476: a run-room command's limit is watched by nothing, so the export button's margin shrinks unseen until a run times out (F120-NIGHTLY-OVER-ITS-LIMIT)

Session A6, worktree wt-A6, 2026-12-21. Row CL-1476 (`05-build/open-items.md`),
logged by session A2 and joined to F120-NIGHTLY-OVER-ITS-LIMIT. One ask,
**R-CL1476-1**: what the watch reads, and the line at which it warns. Research
only until section 4's pre-registration is committed.

**Four-step: step 2 of 4**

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
| B | Same chapter, **ARGUES THE OTHER WAY** | "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts"; the symptom-versus-cause distinction "is one of the most important distinctions in writing good monitoring" | Same as above. | A duration warning is a cause, not a symptom. Against PAGING on it, and against a complex rule. |
| B | Google SRE Workbook ch. 5, "Alerting on SLOs" (https://sre.google/workbook/alerting-on-slos/), **ARGUES THE OTHER WAY** | "Precision is low: The alert fires on many events that do not threaten the SLO."; "Precision: The proportion of events detected that were significant." | Error-rate SLOs only. | Against grading one sample. Precision and recall are the scoring yardstick for the gate. |
| B | Brendan Gregg, "The USE Method" (Gregg sells books and consulting) (https://www.brendangregg.com/usemethod.html) | "a total utilization of, say, 70% can hide short bursts of 100% utilization" | Device utilisation, not job time against a limit. | Against reading an average. The worst sample is the one that meets the limit. |
| B | Wikipedia, "Shewhart individuals control chart" (secondary; cites Wheeler, *Understanding Variation*, 2000) (https://en.wikipedia.org/wiki/Shewhart_individuals_control_chart) | limits are "adding or subtracting 2.66 times the average moving range to the process average" | Encyclopaedia, no minimum N. | An XmR limit comes from the job's own spread and never looks at the kill limit. That is right for "did it change", wrong for "will it time out". `health/checkers/alive.py` `xmr_limit` already exists. |
| UNFETCHED | Dai, He, Gu, Lu, "Understanding Real-World Timeout Problems in Cloud Server Systems", IC2E 2018 (https://tingdai.github.io/files/understanding_IC2E18.pdf) | not read (PDF binary) | — | Background only, not leaned on. |
| UNFETCHED | Dean & Barroso, "The Tail at Scale", CACM 56(2) 2013, abstract only (https://research.google/pubs/the-tail-at-scale/) | "It is challenging to keep the tail of the latency distribution low ... as overall utilization increases." | Abstract only. | Load inflates the tail: the live 141 s against 61 s in isolation is that effect. |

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
