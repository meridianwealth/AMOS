# R-CL946-O6 — the close queue measures its own lag and tells the submitter the wait

*Session A11, 2026-12-02. F257-CLOSE-QUEUE-BACKLOG, row CL-946 (batch B-2026-12-02b, "all 14 with the four research ones built provisionally"). This is the build note for option O6 of research/R-CL946-close-queue-backlog.md (section 1). That note holds four four-step cycles on the queue's throughput, and none of them built O6. The build is `wait_figures`, `wait_lines` and `_verdict_ends` in `adaptive_apex/governance/close_queue.py`, and `told_wait` in `tools/close_queue.py`, printed by `submit` and `status`. The plants are in `tests/test_cl946_wait_told.py`. The own-store measurement is `research/measure_cl946_wait_estimate.py`.*

## 1. Route (R4)

**The claim, with its file and quote.** Row CL-946 (vault `05-build/open-items.md`) says: *"nothing in the queue measures that lag, bounds it, or tells a submitter how long the wait is"*, and *"a session that submits is told only QUEUED"*. The code it names is `tools/close_queue.py` `cmd_submit`, which at HEAD aa04edfa prints *"QUEUED {id}: {cluster} at {head}. This session may clear its context."* and nothing about depth or rate. `cmd_status` prints one line per job.

1. **Our cached data.** The record `data/governance/close_queue.jsonl` (live tree) was read 2026-12-02T17:52Z: 1,574 rows, sha256 9b67872f3e2bb674. It holds 115 QUEUED and 2 RUNNING jobs. The oldest waiting job was submitted 13.9 days earlier. The claim is confirmed on the store.
2. **The failing thing's own docstring.** `close_queue.py` says *"`submit` ... records the close against the current commit and returns at once, and the session may clear"*. It promises a quick return, not a quick verdict. Its LIMITS name no lag. Nothing declares the wait unmeasured. Under clause (b), that silence is not an explanation.
3. **Provenance and its scope.** `CLOSE_SLOTS = 2` was chosen when *"runs took about an hour"* (the row). The told wait never had a provenance, because it never existed.
4. **Consumers.**
   - The submitting session. It clears on the strength of the line it is given.
   - amos-assistant, which relays verdicts and reads `status`.
   - Hussain, through the assistant, who asked how long closes take.
5. **The store of what happened.** The same record: `submitted`, `started`, `finished` and `canceled` rows, with their times.
6. **Ledger.** No ruling governs telling the wait. O6 was offered inside recommendation A (note section 5) and was withdrawn with A when A failed its pre-registered rule (section 7). Nothing ruled O6 out; A was withdrawn for its throughput clause, not because of O6.
7. **External research.** Section 7 below.

**The step that answered:** step 1 confirmed the claim, and steps 2 and 6 show that no owner covers it. The defect claim SURVIVES the routing.

## 2. Differential

- **G-a: the wait is unmeasured and untold.** No reader turns the record into a depth, a service rate or a lag, and no line reaches the submitter.
  - Evidence for: `cmd_submit` and `cmd_status` at aa04edfa. `research/measure_cl946_close_backlog.py` measures the lag, but it is a research script that nobody runs at submit.
- **G-b: the wait is too long (throughput).** Fewer closes finish than are submitted.
  - Evidence for: 2.7 ended a day against 8.3 submitted (section 4).
  - This is the gap that four cycles have researched. Each failed its pre-registered rule: A (section 7), trial E (section 15), H (section 24) and the batch close (section 29). The routings that remain are K1 (CL-990) and K2 (F74), which lie outside this cluster's files.
- **G-c: the wait is unbounded (no policy caps it).** For example, refusing a submit past a depth, or expiring a close past an age.
  - Any bound is a NEW NUMBER in a decision path (drill step 6). Section 1 broke O8, a run-time bound, on this record.

**What separates them:** G-a is the one gap that needs no ruling and moves no hour. G-b has been researched four times with no adoptable remedy. G-c is a policy question. **Built: G-a only.** G-b and G-c stay open on CL-946, stated in section 3.

## 3. Gap

**Missing:** a measurement of the queue's own lag and service rate, read from its record, and a statement of the wait to the session that submits.

**What the system does today in its absence:** `submit` prints QUEUED, and the session clears expecting a verdict soon. That verdict came back a median 290 h after submit for the closes that ended in the last 7 days. `status` lists 117 jobs and gives no rate.

**Built:**
- `close_queue.wait_figures(rows, now_t=..., job_id=..., window_days=7)` is pure (S8). It reads:
  - the closes that start before this one, in `tick`'s own order (`place_t`), less those held as stale, which `tick` skips;
  - how many are running, and the slot count from `slots`;
  - how many closes ended, and how many were submitted, per day over the window;
  - the median lag, submit to end, of the closes that ended in the window;
  - how long the oldest waiting close has waited;
  - the estimate: (running + ahead + 1) / ended-per-day, or None when nothing ended in the window.
- A close ENDS at a verdict, or at its last death as `fold` counts deaths (`_verdict_ends`). A death with runs left, or a machine stop, ends nothing, which is the same reading `fold` makes.
- `wait_lines` states the estimate as *"the recent rate applied to the depth, NOT a promise"*.
- `tools/close_queue.py` `told_wait` prints it at `submit`, for the job just queued, and at `status`, for a close submitted now. It never fails either command.

**What the mechanism does that the check does not require:** it reads the queue's OWN recent rate from the record, so the figure moves with the queue (a cured timeout, a third slot, a quiet week) and no number needs re-tuning. Its error on the record is measured and stated (section 4), so it is read as a rate, not a promise.

**Not built, and still open on CL-946:** G-b (throughput) and G-c (a bound). The row stays OPEN.

## 4. Measured on our stores

**Derived from data:** `research/measure_cl946_wait_estimate.py`, run 2026-12-02T17:52Z over `data/governance/close_queue.jsonl` (1,574 rows, sha256 9b67872f3e2bb674).

For every close submitted since 2026-11-10 (401 in all), the script compares two things:
- the estimate `wait_figures` would have printed at that submit, computed from the record up to and including that row;
- what actually happened to the close.

| Fate | Count |
|---|---|
| ENDED (a verdict or its last death) | 135 |
| CANCELED | 148 |
| still OPEN | 118 |

Realised wait divided by estimate, for the 135 ended closes:

| Window | Quartiles | Median | Share within 2x | Open closes already past their estimate |
|---|---|---|---|---|
| **7 days (built)** | 0.17 / 0.84 / 1.69 | **0.84** | 39% | 14 of 118 |
| 3 days | 0.29 / 0.41 / 0.70 | 0.41 | 30% | 24 |
| 14 days | 0.09 / 0.42 / 0.97 | 0.42 | 50% | 39 |

By submit week, with the 7-day window:

| Week | Ended | Median ratio | Quartiles | What happened |
|---|---|---|---|---|
| ISO 46 (11-10..16) | 70 | 0.20 | 0.13 / 0.45 | over-estimated about 5x: the queue drained faster than its trailing rate |
| ISO 47 (11-17..23) | 65 | 1.51 | 1.22 / 1.96 | under-estimated about 1.5x: the backlog grew |
| ISO 48-49 | 0 | — | — | 55 submitted; none has ended, 7 + 48 still open |

**What this says:**
- The estimate errs in BOTH directions, and it does so by the trend of the rate. A trailing rate lags a trend. That is the reason the line says "NOT a promise" and prints the rate and the depth beside the estimate.
- The ended set is survivor-biased: the 118 closes still open are the long waits. So the ratios above understate the under-estimation in the weeks that are still running.
- **The window is 7 days, chosen a priori** (see the comment on `WAIT_WINDOW_DAYS`). It is not fitted. The sensitivity is shown above: 7 days has the median nearest 1, and 14 days has more closes within 2x but over-estimates at the median. None of the three windows is accurate, which is a property of a non-stationary queue and not of the choice of window. The figure decides nothing (section 5).

**Live reading at build:** *"WAIT: 116 close(s) start before a close submitted now; 2 running of 2 slots. Over the last 7 days the queue ended 2.7 closes a day and took 8.4 a day; a close that ended waited 290 h from submit, at the median. The oldest close still waiting was submitted 13.9 days ago. At that rate its verdict is about 43.8 days away."*

## 5. Classification

A display only. The checks against the drill's step 6:
- It touches no money, no venue order, no universe and no compliance.
- It is not a §51 or §46.3 amendment.
- It rewrites nothing append-only.
- It makes no external send.
- **It puts no new number in a decision path.** `WAIT_WINDOW_DAYS` shapes a printed line, and no code branches on the line or on the figure. `tick`, `slots`, `submit`'s refusals and the re-run rule are untouched.
- It re-opens no ruling: 773 (the owner submits), 1110 (the re-run), 1116, 990 and R-CL1001-1 all stand.

**No ask.** Built under Hussain's dispatch of 2026-12-02 ("all 14 with the four research ones built provisionally"). It is not PROVISIONAL on any ruling, because none governs it.

## 6. Pre-mortem

Assume this build has failed a month from now. Why?
- **It was read as a promise.** A session waits 40 days for "40 days" and the queue drains in 10, or the reverse. Mitigation: the words "NOT a promise", the rate printed beside the estimate, and this note's measured error.
- **The rate fell to zero over a quiet week, and nothing could be told.** The line then says the wait *"cannot be estimated from the record"*, and the twin test holds that.
- **It made a submit or a status fail.** `told_wait` catches everything and prints one line. A test passes a directory and a bad clock to prove it.
- **The record grew large enough that reading it at submit is slow.** `submit` already reads and folds the whole record. This adds one more fold, measured at well under a second on 1,574 rows.
- **It counted closes ahead that the runner will not start first.** It uses `tick`'s own order (`place_t`) and its stale skip, and a test plants a kept place.

## 7. Research, graded

A research-leg agent read the sources on 2026-12-02. Where it read a page's own text, the quote is marked VERIFIED. Where it saw only a relayed abstract, the quote is marked UNVERIFIED.

| Grade | Source | Depth | What it says | Scope |
|---|---|---|---|---|
| A | Little 2011, "Little's Law as Viewed on Its 50th Anniversary", *Operations Research* 59(3) | full text | The finite-window form *"holds under nonstationary conditions"*, but *"the determinism and exactness are after the fact ... we are in the measurement business, not the forecasting business"* (VERIFIED) | It relates averages over a window, not one job's wait. It bears on the MEASURED lag and rate, which are exact, and not on the estimate, which is a forecast |
| B (a working paper; it sells nothing) | Thiongane, Chan & L'Ecuyer, GERAD G-2016-59 | full text | Queue-length predictors (*"E[W|C] = (C+1)/(sμ)"*, the same form as ours) *"are known to be optimal for a simple system such as a single M/M/s queue in steady-state"*, but only *"with known and constant rates"*. Averaging over the last N jobs or the last T time *"usually does not improve the accuracy (and may degrade it) ... because the average version uses older information"* (VERIFIED) | Simulated call centres with 20 or more servers. The queue-length estimator's relative error there is 32% |
| A | Ibrahim & Whitt 2009, "Real-time delay estimation in overloaded multiserver queues with abandonments", *Management Science* 55(10) | abstract only, NOT USED for any claim | the estimators judged *"by the expected mean squared error in steady state"* (UNVERIFIED) | Steady state, many servers, with abandonment |
| A (contrary) | Armony, Shimkin & Whitt 2009, "The impact of delay announcements in many-server queues with abandonment", *Operations Research* 57(1) | full text | *"the customers respond to the announcements, the system performance depends on the customer response"*; *"The announced delay ... is not consistent with the actual delay ... after the customer response"*. And yet *"state-dependent announcements are more reliable than FD announcements"* (FD is a fixed long-run average) (VERIFIED) | s = 100, a modelled balking response, simulation only |

**What the research supports:**
- A state-dependent estimate (depth over rate) is the right FORM when rates are known (B). It is more reliable than a fixed average (A, Armony).
- **Its accuracy is not established for a queue whose rate drifts** (B: optimal only with constant rates). That matches our backtest: the error follows the trend of the rate (section 4).
- **The measured figures are exact (A, Little), and the estimate is a forecast.** So the line prints the measurements (depth, rates, median lag, oldest wait) as facts, and the estimate as *"NOT a promise"*.
- **The contrary source:** an announcement changes behaviour, so it can be wrong because it is acted on. Here, the response it invites is a session holding work or cancelling a close. A cancel shortens the queue, so the told wait errs toward long. That is recorded as a limit, not cured.
- The B source's finding that windowed averages degrade with stale data argues for a short window. Our backtest says the 3-day window is the worse of the three (section 4), so the a priori 7 days stands, with the sensitivity shown.

**Scope gap, recorded rather than filled:** no source measured anything like our queue: 2 slots, runs of hours, about 8 arrivals a day, retries, and overload by about 3x with no abandonment to stabilise it. **Worth pre-registering (E):** a state-conditioned estimator (the average realised wait of past closes submitted at a similar depth), scored against this backtest. It is not built here.

## 8. Reconciliation

- **Code** (what runs): the queue measures nothing about itself. The lag figures exist only in research scripts, run by hand.
- **Vault** (what was ruled): the row names the untold wait as part of the defect. Nothing ruled it out.
- **Research:** section 7.

**Where they disagreed, and why:** an unbuilt intent. O6 was carried inside recommendation A and fell with A's throughput clause, although O6 itself was never broken on throughput, because it claims none (section 1: *"O6 is honest but moves no hour"*).

## 9. Simulation leg, break test

**Simulation leg (planted run):** tests/test_cl946_wait_told.py; the backtest research/measure_cl946_wait_estimate.py

No figure, threshold or policy in a decision path moves, so no `mc_` gate is owed (FIX_DRILL step 13). The evidence is:
- the RED plant, which fails on HEAD's module (6 of 6 tests, run with `close_queue.py` at aa04edfa swapped in) and passes on the build;
- the GREEN twin, an empty window that gives no estimate;
- the backtest over the record (section 4).

**Break test (step 14):**
- **Reused holdout:** the backtest reads the same record the window comment cites. The window was chosen a priori and not fitted to it, and the alternative windows are shown.
- **Hindsight labels:** each estimate reads only the rows up to its own submit.
- **Small N per cell:** two scored weeks with 70 and 65 ended closes; the weeks since have none ended. Reported per week, not only pooled.
- **Uncounted trials:** three windows were read, and all three are shown.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none (section 5).
- **An existing module it duplicates:** checked with `tools/capability_inventory.py --check` for `close queue lag`, `service rate`, `queue depth`, `close_backlog` and `close_phases`.
  - `health/checkers/alive.py` records stage queue depths for the standing loops' liveness, not for the close queue.
  - `governance/close_phases.py` splits one close's hours by phase.
  - `research/measure_cl946_close_backlog.py` is a hand-run research measure.
  - None of them tells a submitter anything. Nothing is duplicated.

**Agreement:** code, vault and research agree that a submitter should be told the wait, and that the measured lag and rate are facts the record already holds. They disagree on the estimate. The research's form (depth over rate) is optimal only with constant rates, and our record's rate is not constant: the backtest errs about 5x one week and 1.5x the other way the next. They are reconciled by printing the measurements as facts and the estimate as a rate applied to the depth, NOT a promise, with its measured error kept in this note.

## 10. Focused set and what stays open

- **Focused set:** every test file that imports the close queue, 29 files, plus the new file. Run on this tree: 612 collected, 610 passed, 2 failed.
  - `tests/test_cl667_dispatch_on_submit.py::test_h2_an_accepted_submit_hands_once_after_the_queued_line` was MINE: the WAIT lines were printed between QUEUED and the hand. The fix moved them after the hand, and the test was not changed. On re-run, that file and the new one gave 74 collected, 74 passed.
  - `tests/test_stop_hook_rearm.py::test_the_project_allow_rules_are_exactly_the_ruled_seven` fails identically with HEAD's bytes of both edited files swapped in, so it is NOT this build's. It reads the project's `.claude` allow rules, which are not in this build's files.
- **CL-946 stays OPEN** for G-b (throughput: routings K1 CL-990 and K2 F74 stand) and G-c (a bound, which would be a new number in a decision path and is not built).
