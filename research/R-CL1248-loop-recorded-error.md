# R-CL1248: a standing loop that records its own failure on every cycle is graded GREEN and alerted by nothing (F211-REGIME-STALL-UNGRADED)

- **Session:** A6, worktree wt-A6, 2026-12-18.
- **Row:** CL-1248 (K12, F211). It joined F211's hand after close F211-20261203T135532Z-458 was submitted. amos-assistant, 2026-12-18: *"yes, take F211 / CL-1248 now ... Run the four steps to READY, build PROVISIONAL, then send W6 ... Keep the row on F211."* Hussain, 2026-12-18, relayed verbatim by amos-assistant: *"can we make sure all the rulings are solved provisionally using the four step method and no build blocks on a ruling and the closes get submitted"*.
- **Read at:** HEAD 3bd21c50. Live tree read-only, loops on release r20261207-0ba5bb7.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim:** a loop that writes its own failure onto its progress row, cycle after cycle, is graded GREEN by the loop-stage census and reaches no page.

**File and quote:**
- `scripts/loop_fabric.py`, at the presence refresh: *"except Exception as exc:  # refresh failure is loud, never fatal"*, then `row["presence_refresh_error"] = ...`. It is written to the row and nowhere else. "Loud" names a reader that does not exist.
- `scripts/loop_tester.py` and `scripts/loop_fabric.py`, at `stamp_error`: *"F14: stamped before the row is written, so a stamp failure can be carried ON the row rather than discovered nowhere."* A repo-wide grep finds no reader of `stamp_error` in `adaptive_apex/`, `tools/` or `scripts/`.
- `adaptive_apex/health/loop_stages.py`, its grade table: *"stage5_cross GREEN learning code in the closure reads a store of EACH other loop, and those stores have rows"*. The grade reads path literals and row counts. It never reads whether the read worked.

**Step 1 (our own data):** the claim survives, measured below.

**Step 2 (the failing things' own docstrings):** `adaptive_apex/health/repeat_failure.py` DECLARES the gap: *"A failure that is not recorded as a return code — an exception swallowed into a prose log line, a lesson re-filed every day — is not seen."* Under clause (c), a declared gap explains the absence of a measurement, never the value of one. The declaration says no reader exists. It does not say ten days of a frozen presence map is acceptable.

**Step 3 (the provenance and its scope):** A13's `H32.fabric.presence_fresh` (`adaptive_apex/health/learning_health.py`, F10 / CL-1155, build 1973bd47) reads exactly one of these fields, `presence_refresh_error`, and grades it RED. Its scope is that one field of one loop. The tester's seven error fields (1.1) are outside it.

**Step 4 (who consumes the value):** the nightly receipt, and nothing that pages. `presence_fresh` has ONE row in `data/health/harness_ledger.jsonl` (run_on 2026-12-13, RED, 107 cycles). The 2026-12-18 nightly wrote 1,683 receipts and none for `presence_fresh`: the standing loops and the nightly run release r20261207-0ba5bb7, which predates 1973bd47. On 2026-12-13, `HC.authority` listed it as *"RED downgraded to AMBER by authority"*. Neither colour reaches `data/alerts/outbox.jsonl`.

**Step 5 (the store of what happened):** the outbox, read below. **Step 6 (the ledger):** R-12 is RATIFIED (*"Authority of every new rule | AMBER-only; files after three run days"*, vault `05-build/health-checker-closure-build-order.md`, ratified in the ledger's closure-order list). It binds any new HEALTH rule. A page rule in `adaptive_apex/alerts/rules.py` is a separate route with P1 precedents: `tester_station_failing` (a station rc run of `STATION_FAILING_N`) and `fee_schedule_change` (CL-1162).

**The step that answered:** step 1. The writers, the census and the outbox together show the gap. Step 2's declaration names it without excusing it.

### 1.1 Measured on this tree (live, read-only, 2026-12-18 ~17:40Z)

Derived from data. The scripts are `research/data/R-CL1248-1/step1_replay_2026-12-18.py`, `step1_error_fields_2026-12-18.py` and `step1_page_replay_2026-12-18.py`, each with its `.json` beside it. The 2026-12-10 first pass (`step1_replay.py`, `step1_stage_grades.*`) is kept as it was.

- **The fabric's run is still open.** `presence_refresh_error` was non-empty on the newest **176** of 2,579 cycles, from 2026-12-08 to 2026-12-18. Its newest text: *"SeedingMisuse: unrecognised outcome 'no completed round trip in the development span ...'"* (CL-1155, fixed in code at 1973bd47, unreleased). The field has been non-empty on 1,027 cycles in all. An earlier run of **849** cycles from 2026-10-08 ended before CL-459 and CL-839 were found by audit.
- **The census still reads GREEN.** `data/health/loop_stages.json` run_on 2026-12-18: *"fabric AMBER/GREEN/GREEN (filling/self/cross)"*. Stage 5 is GREEN while the loop's one cross read, presence recut from creation's `bg_progress`, raises on every cycle. 2026-12-10 pass: stage4/stage5 GREEN on 39 of 39 nights that fell inside an outage.
- **No page.** `data/alerts/outbox.jsonl` has 100 rows of kind `sent` since 2026-12-08. None names fabric, presence, SeedingMisuse or `stamp_error`. By key family: `clear_submit` 55, `ibkr` 14, `clear_refused` 10, `addendum` 9, `tester_station` 3, others ≤2.
- **The gap is wider than the fabric.** The tester carries **seven** error-named fields nested in its rows, each written and read by nothing that pages. Since 2026-12-14 each has been non-empty on 10 to 57 cycles, all with `MemoryError`: `forward_learning.g3_error` 57, `judge_error` 57, `monitor_error` 56, `proxy_fidelity.error` 48, `stamp_error` 40, `holder_restatement.errors` 15, `regime_sizing_shadow.error` 10. The memory faults themselves are the CL-1099 and CL-1321 class. What is new is that the loop's own record of them has no reader. No run is open at the tester's newest row.
- **Creation:** 546,951 rows and no error-named field. Creation writes per-cell rows and has no per-cycle error field to read. That is stated as scope, not as health.
- **`HC.repeat_failure` is not a place to add this.** On 2026-12-18 it is a standing AMBER naming **126** stations, nearly all `promotion_acts.jsonl` gate return codes. It reads `rc` fields only.

### 1.2 R-CL1248-1, the options, each broken alone

**Unit of a page (measured, `step1_page_replay`).** Replayed over the whole history, paging once per **loop episode** (a maximal run of cycles with any error field non-empty) sends **3 pages in 3.5 months**: fabric 2 (2026-10-08, 2026-12-08), tester 1 (2026-12-14). That count is the same for every N from 2 to 5. Paging per **field** sends 16 at N=3 and 25 at N=2, nearly all from one tester memory episode. The tester episode of 2026-12-14 overlaps its own `t1_rc` and `t2_rc` runs, which `tester_station_failing` already paged three times, so the net new pages over history are the fabric's 2.

**O1. Extend `HC.repeat_failure`** to error-named fields in the three progress ledgers (nightly, AMBER by R-12).
- *Breaks:* it lands inside a standing AMBER of 126 stations, where nobody acts on one more line. That is the drowning Ancker 2017 measures (step 2).
- *Breaks:* it is nightly, and under R-12 it files after three run days, so the fabric outage is filed on about day 4 at the earliest.
- *Holds:* it is the module whose docstring declares this gap.

**O2. The loop-stage census stops grading GREEN over a recorded failure.** A loop whose progress ledger ends in an open error run of N or more is graded at most AMBER on stage 4 and stage 5, with the field named.
- *Breaks:* the census cannot say which stage a field belongs to. No field-to-stage map exists, and declaring one is a list that goes stale. Capping both stages is honest only if the receipt says *"capped by a recorded failure, stage not located"*.
- *Holds:* this is the exact GREEN the register row names. It changes no grade when no failure is recorded.

**O3. A page rule** in `alerts/rules.py`. P1 once per loop episode, when an open run of in-error cycles reaches N (`STATION_FAILING_N`, borrowed, no new number). Keyed `loop_error:<loop>:<onset day>:<onset row>`. Runs already paged by `tester_station_failing` are excluded.
- *Breaks:* fatigue, if done per field (16 at N=3). Done per episode it is 3 over history, which the measurement above bounds.
- *Breaks:* the SRE school says page on symptoms, not causes (step 2). A recorded error is a symptom of the loop's own stated function failing, not an internal cause. Step 2 settles this.

**O4. Only release A13's field-specific check** (`presence_fresh`, already built).
- *Breaks:* it covers one field of one loop. The tester's seven fields stay unread. It pages nothing even once released, because it is a nightly colour that `HC.authority` downgraded on 2026-12-13. It closes CL-1155's watch, not this row.

**O5. Make the writers fatal**, so the daemon's down alarm sees them.
- *Breaks:* `loop_fabric.py` makes it never fatal by design (*"loud, never fatal"*), because a peripheral refresh must not stop the tick. It would turn a frozen map into a dead fabric. **Dropped.**

**Step-1 reading:** no option survives alone. O2 and O3 are complementary: O2 removes the false GREEN and O3 is the only route to a human. O1 adds nothing O2 does not, and it lands in the drowned receipt. O4 is A13's and stands beside this. Step 2 grades the sources at the breaks: paging on a recorded error, alert fatigue and its unit, and run-length thresholds.

## 2. Step 2 — the sources at each break, graded, and the stores re-read

A research leg fetched these on 2026-12-18 and re-checked the verbatim quotes from 2026-12-11. Yuan and Huang were read from the primary PDFs through a text proxy. Ancker was read in abstract only; full text was refused. Each quote is limited to the fetch tool's clause length.

| Grade | Source | Quote (verbatim) | Scope | Bears on |
|---|---|---|---|---|
| A | Yuan et al., "Simple Testing Can Prevent Most Critical Failures", OSDI 2014 (https://www.usenix.org/system/files/conference/osdi14/osdi14-paper-yuan.pdf) | "almost all (92%) of the catastrophic system failures are the result of incorrect handling of non-fatal errors" … "explicitly signaled in software"; "an error handler that only logs the error is also considered as ignoring the error."; "25% of the catastrophic failures were caused by ignoring explicit errors" | 198 user-reported failures in 5 systems, of which 48 were catastrophic, so 92% and 25% are shares of those 48. It studies causes, not monitoring, and measures no detection latency. | That an error written only to a record is "ignored": the `loud, never fatal` handler is the paper's log-only handler |
| A | Huang et al., "Gray Failure: The Achilles' Heel of Cloud-Scale Systems", HotOS 2017 (https://www.microsoft.com/en-us/research/wp-content/uploads/2017/06/paper-1.pdf) | "a key feature of gray failure is differential observability" … "the system's failure detectors may not notice problems even when applications are afflicted by them."; "an error-handling module relying on heartbeats will perceive the system as healthy." | Azure incidents, case studies, no rates. Mapping its "app" onto the loop's own sub-task, and its "observer" onto the stage census, is our reading, not the paper's. | O2: the census GREEN over the loop's own recorded failure is the differential observability it names |
| A | Ancker et al. 2017, BMC Med Inform Decis Mak 17:36 (doi 10.1186/s12911-017-0430-8) | "Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter"; "There was no evidence of an effect of workload per se, or of desensitization over time for a newly deployed alert." | 112 primary-care clinicians, EHR reminders, 2010–2013. It measures repeats within one encounter; reading it onto a pager is by analogy. **ARGUES THE OTHER WAY** against paging per field or per cycle. | O1 (a line added to a crowded receipt) and O3's unit |
| C | Beyer et al., *Site Reliability Engineering*, ch. 6 (Google; the book sells nothing directly, Google sells cloud monitoring) (https://sre.google/sre-book/monitoring-distributed-systems/) | "Every page should be actionable."; "it's better to spend much more effort on catching symptoms than causes;"; "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts," | Doctrine from production experience, with no figures. **ARGUES THE OTHER WAY**: a page on a cause. | O3 |
| C | Google SRE Workbook ch. 5, "Alerting on SLOs", Table 5-3 (https://sre.google/workbook/alerting-on-slos/) | "If the metric even momentarily returns to a level within SLO, the duration timer resets."; "An SLI that fluctuates between missing SLO and passing SLO may never alert." | Reasoning about error rates against an SLO, with no measurements. **ARGUES THE OTHER WAY** against an N-consecutive rule. | O3's run rule |
| B | Kubernetes probe docs (vendor specification; the CNCF project, no product sold, the default unsourced) (https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/) | "After a probe fails `failureThreshold` times in a row, Kubernetes considers that the overall check has failed" … "Defaults to 3." | Tool mechanism only; it restarts the container and notifies no human. | O3's N (a design default, not evidence) and O2's shape (not ready while failing) |
| B | Prometheus alerting rules (vendor specification; Prometheus is open source, sold as hosted service by others) (https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) | "Elements that are active, but not firing yet, are in the pending state." | Mechanism only; it names no duration. | O3: a pending stage before firing |

**E (our own records, not an external source, so not in the graded table):** the page unit and the run rule, replayed over every cycle on record and pre-registered in step 4 (2.1; `research/data/R-CL1248-1/step2_reset_2026-12-18.json`). *(Moved out of the table on 2026-12-18 after the results, because the table grades external sources only; `ask_readiness` R1 asks every row there for a fetchable locator.)*

**Corrections to the 2026-12-11 fetch** (`research/data/R-CL1248-1/step2_sources_fetched_2026-12-11.md`, kept as it was):
- The log-only handler has no figure of its own. It is one of three patterns that together make Yuan's 35%. The closest single figure is 25%, "ignoring explicit errors", which by the paper's definition includes log-only handlers.
- A secondary summary (acolyer.org, 2016) gives 34% and 57% where the PDF says 35% and 58%. It is not used.

### 2.1 The stores, re-read at the breaks (2026-12-18, live tree, read-only)

Script `research/data/R-CL1248-1/step2_reset_2026-12-18.py`, output `.json` beside it.

- **The Workbook's reset break, measured.** Per FIELD it bites: since 2026-12-14 the tester's fields flap, with longest field runs of 57, 57, 55, 22, 10, 4 and 2 cycles. Per LOOP it does not: any error field non-empty covers 57 unbroken cycles, and N=3 consecutive and K-of-M (3 of 5, 3 of 10, 5 of 10) page the same episodes. Those are fabric 2026-10-08 and 2026-12-08 and tester 2026-12-14. Pages per field: 25 at N=2, 16 at N=3, 9 at N=5. **The loop is the unit, so the reset objection is answered by the data.** Its residue is stated, not hidden: a loop that alternates one clean cycle with one failing cycle would never page. No such pattern is on record, and the step 4 gate plants one.
- **The symptom-or-cause break.** The fabric's presence refresh is not an internal detail. It is the step through which the fabric learns from creation, and the census grades that same learning as stage 5. When the refresh fails, the loop's own stated function fails: a symptom of THAT loop, even if it is a cause one level up. The tester's `forward_learning.*_error` fields are the same kind: its learning legs. That is a reading, so step 3 states it as provisional.

**Agreement and disagreement:**
- Yuan (A) and Huang (A) agree with the step-1 measurement: a log-only handler is an ignored error, and a liveness-based grade reads healthy over it.
- Ancker (A, by analogy) and SRE ch. 6 (C) bound the unit. A page per field or per cycle drowns; once per loop episode is what the data supports.
- The Workbook (C) argues against N-consecutive, and our data answers it at the loop level only.
- No source gives an N. Kubernetes' 3 is an unsourced default, matching our borrowed `STATION_FAILING_N`. That is why N is borrowed and not chosen here.

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1248-1: RECOMMEND O2 + O3, refined by step 2 (PROVISIONAL, self-resolved)

**One reader of a loop's recorded failure, used by two consumers: the stage census stops reading GREEN over it, and one page goes out per episode.**

1. **What counts as a recorded failure.** A row of a loop's progress ledger (`loop_stages.LOOPS[...]["progress"]`) is IN ERROR when any field named `error`, `errors`, `*_error` or `*_errors`, at any depth, is non-empty. The grammar is derived from the writers on record (step 1: eight such fields, no other naming), so a field added tomorrow is read without a list. Return codes are left to `HC.repeat_failure` and `tester_station_failing`, which already read them. The grammar matches no `rc` field, so nothing is double-paged per field.
2. **The unit is the LOOP episode**, a maximal run of in-error cycles. It is never per field and never per cycle. This is measured: 3 pages over history against ~~16~~ 18 per field (16 tester and 2 fabric; step 1.2, 2.1; *dated correction 2026-12-21: the V1 checker read 18 in research/data/R-CL1248-1/step2_reset_2026-12-18.json, tester consec_N3_field_pages 16 plus fabric 2; the 16 was the tester's alone*), and it is bounded by Ancker (A, by analogy) and SRE ch. 6 (C).
3. **The run rule: N consecutive in-error cycles at the tail, N = `STATION_FAILING_N` (3)**, borrowed from the sibling page, so no new number. Kubernetes' default (B) is the same 3 and is unsourced; no source gives an N. Step 2.1 measured that at the loop unit the Workbook's reset objection changes no episode on record. The residue (a loop alternating clean and failing cycles never pages) is DECLARED in the reader's docstring and planted in the gate as a stated non-detection, not hidden.
4. **Consumer one, the census (O2), AMBER only.** `loop_stages` stage4_self and stage5_cross read GREEN only when the loop's progress ledger does NOT end in an open in-error run of N or more. Otherwise they are AMBER, and the detail names the fields, the run length, the onset day, and *"capped by a recorded failure; the stage it belongs to is not located"*. This never raises RED and never touches SKIPPED or an AMBER that is already there. R-12 (RATIFIED, *"AMBER-only"*) holds, because it only lowers GREEN.
5. **Consumer two, the page (O3), P1** in `adaptive_apex/alerts/rules.py`. One Candidate per loop whose ledger ends in an open in-error run of N or more. Key: `loop_error:<loop>:<onset cycle_on>:<onset byte offset>`. The byte offset is stable in an append-only file, so one episode is one alert for the queue's repeat and ack, and a new episode is a new alert. The body gives the fields, the run length, the onset, the newest error text (200 chars) and the ledger's path. P1 follows `tester_station_failing`'s precedent. A page on a loop's own failed function is the symptom of that loop (2.1); that reading is provisional.
6. **Where the reader lives:** `adaptive_apex/health/repeat_failure.py`, the module whose docstring declares the gap. It gets a dated note under "WHAT IT DOES NOT DO". The reader reads each ledger BACKWARD from its tail and stops at the first clean row. Creation's ledger is 117 MB and carries no error field, so it reads one row; an alert poll can never read whole files. `HC.repeat_failure`'s receipt is unchanged. O1 is dropped: it adds nothing O2 does not and lands in a standing AMBER of 126 lines.
7. **What stays:** A13's `H32.fabric.presence_fresh` (CL-1155) stays as it is. It is the field-specific nightly RED and this is the loop-general reader; neither replaces the other. O5 (fatal writers) is dropped. The `MemoryError` faults themselves are not this row (the CL-1099 and CL-1321 class). This row makes them visible.

**What the mechanism does that the check does not require (R3):** the register row names one field of one loop. This reads every error field of every standing loop, including the tester's seven and any field added later, and it pages a person, which the row's "alerted by nothing" requires and a colour alone does not.

**Why PROVISIONAL:** it adds a P1 page and changes a census grade. It adds no number (N is borrowed), touches no money, venue, universe or Sharia path, and amends no section. It is self-resolved under Hussain's 2026-12-18 instruction (*"all the rulings are solved provisionally using the four step method and no build blocks on a ruling"*) and routed to amos-assistant with this note. Two readings are provisional: (a) the page tier P1 and the reading of a recorded sub-task failure as the loop's symptom, and (b) N borrowed from the station rule.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout and hindsight labels:** nothing is fitted. N is borrowed, not tuned. The replay over N from 2 to 5 and K-of-M was run after N was named and changes nothing (2.1). Recorded as trials, below.
- **Small N per cell:** 3 episodes on record (2 fabric, 1 tester). That is too few to estimate a page rate. It is used only to show that the unit choice changes the count by about ~~5x (3 against 16)~~ 6x (3 against 18; *dated correction 2026-12-21, as above: the per-field count includes fabric's 2*). The gate's planted worlds carry the rest.
- **Uncounted trials:** counted. Run rules tried: N in {2, 3, 5} consecutive, K-of-M in {3/5, 3/10, 5/10}. Units tried: loop and field. Six rules by two units, all reported in `step1_page_replay_2026-12-18.json` and `step2_reset_2026-12-18.json`.
- **Cost differences:** none; no money path.
- **A settled ruling it re-opens:** none. R-12 (health AMBER only) holds by construction. CL-726's NIGHTLY_FAILING_N = 1 governs the nightly's page only, and is untouched.
- **An existing module it duplicates:** `HC.repeat_failure` reads `rc` only and is extended in its own module, not copied. `presence_fresh` reads one field and stays. `tester_station_failing` reads rc and is not touched. `capability_inventory --check` is to be run at step 4 and recorded.
- **What would make it dishonest:** a page per field or per cycle (fatigue), a whole-file read on every poll, or a census RED (R-12). Each is excluded by construction and planted in the gate.

**Agreement:** the code (the writers carry the failure on the row, by design), the ruling (R-12 AMBER only, a sibling P1 page with a run of 3) and the research (Yuan: a log-only handler ignores the error; Huang: a liveness grade reads healthy over it) agree that the census must not read GREEN over it and that someone must be told. They DISAGREE on whether a recorded error may page: SRE ch. 6 says page on symptoms, not causes. Our reading (2.1) is that the failed sub-task IS the loop's own learning function, so it is a symptom here. That is the provisional half of R-CL1248-1.

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1248_loop_error.py

The gate is committed ALONE, after this section and before any build code or scored run. Fixed seeds 20261218 and 1248, plus one fresh seed at run time, named in the results. Every invariant is exact, and one miss is RED. Materiality: a second page for one episode, a whole-file read on an alert poll, a census RED, or a reader that disagrees with the forward replay is the defect itself, so no tolerance is meaningful.

**What exists, checked at step 4** (`tools/capability_inventory.py --check`):
- `recorded_error`, `loop_error` and `error_field` match no module.
- `tail_read` names `governance/jsonl_rows.py` (`parse_lines`: NUL and torn-tail aware). The reader REUSES it for the bytes it reads.
- `repeat_failure` names `health/repeat_failure.py` (extended here) and `health/forward_lane.py` (forward lanes, unrelated).
- `progress ledger` names `spec_requirements`, `checkers/productive`, `hunt_allocation` and others. None reads an error field.
- `learning_health.presence_refresh_receipt` reads one field forward over the whole fabric ledger, and stays as it is.

**The interfaces the build will expose, named now so the gate is written against them:**
- In `adaptive_apex/health/repeat_failure.py` (PURE: no clock, no store write):
  - `ERROR_FIELD`: the compiled grammar `(^error$|^errors$|_error$|_errors$)` on a key.
  - `error_fields(row) -> tuple[str, ...]`: the dotted paths, at any depth (lists as `[]`), whose key matches and whose value is not empty (`None`, `""`, `[]`, `{}`, `0`, `False` are empty). Sorted.
  - `LoopErrorRun`, frozen: `loop`, `ledger` (the relative path), `length`, `onset_day` (the onset row's `cycle_on`), `onset_offset` (the byte offset where the onset row begins), `fields` (the union over the run, sorted), `newest_error` (the newest row's first error value, as text, 200 chars), `bytes_read`.
  - `open_error_run(path, *, loop, ledger) -> LoopErrorRun | None` reads BACKWARD from the end in 64 KiB blocks and stops at the first row that parses clean, or at the start of the file. It returns the run at the tail when its length is >= 1, else None. A NUL run or torn tail is skipped (by `jsonl_rows.parse_lines`), never counted as a clean row and never as an error row.
  - `loop_error_runs(root, *, n) -> list[LoopErrorRun]`, one per loop in `loop_stages.LOOPS` whose tail run has length >= n, in `LOOPS` order.
- In `adaptive_apex/health/loop_stages.py`:
  - `cap_for_recorded_failure(outcome, detail, run) -> (outcome, detail)`. GREEN with a run gives AMBER, and the detail is prefixed with the run's fields, length and onset, plus *"capped by a recorded failure; the stage it belongs to is not located"*. Every other input is returned unchanged.
  - The stage4_self and stage5_cross receipts pass through it with `repeat_failure.open_error_run(...)` at `n = repeat_failure.RUN_FLOOR`.
- In `adaptive_apex/alerts/rules.py`:
  - `loop_recorded_error(root, *, n=STATION_FAILING_N) -> (candidates, notes)`, wired into `evaluate`. One P1 Candidate per run, with key `loop_error:<loop>:<onset_day>:<onset_offset>`, title `LOOP RECORDING ITS OWN FAILURE`, body (fields and length, onset, newest error, ledger path), source the ledger.

**The invariants.**
- **M1, the live record, read-only.** On each of the three live progress ledgers, `open_error_run` equals a forward whole-file reference replay (step 2's walker) EXACTLY on `length`, `onset_offset` and `fields`. The fabric's run is REPORTED (176 on 2026-12-18; it may since have changed), not predicted.
- **M2, planted ledgers.** 300 worlds per seed: 1 to 400 rows; error fields at depth 0 to 3 under matching and non-matching names (`error_count`, `errored`, `t0_rc`, `rc`); empty values of every kind; some ledgers ending in a NUL run or a torn tail. The backward reader equals the forward reference on every world, with the block size forced as low as 64 bytes so rows straddle block edges.
- **M3, one page per episode.** A ledger grows row by row, and `loop_recorded_error` is polled after each append. Per episode of length >= N there is exactly ONE distinct key, and it is stable while the episode grows. An episode of length < N produces no key. A new episode after a clean row produces a new key.
- **M4, the census never reds and only lowers GREEN.** Over every (outcome in GREEN/AMBER/RED/SKIPPED) x (run None / length < N / length >= N): the result is AMBER exactly when the outcome is GREEN and the run is >= N; otherwise the outcome is unchanged; RED is never produced.
- **M5, the poll reads the tail only.** On the live creation ledger (about 117 MB, no error field) `bytes_read` is <= 64 KiB. On a planted 50 MB ledger with a 3-row tail run it is <= 128 KiB.
- **M6, N agrees.** `rules.STATION_FAILING_N == repeat_failure.RUN_FLOOR`, so the census and the page turn together.
- **M7, the declared residue.** An alternating clean/failing tail pages nothing and caps nothing. That is asserted as the STATED non-detection (3.1 item 3), so a later change that silently closes or widens it is seen.
- **M8, the gate's own plants.** Each must turn its invariant RED:
  - (a) a key per field turns M3 RED (more than one key per episode);
  - (b) a key on the run's length or a row count from the tail turns M3 RED (the key slides);
  - (c) a forward whole-file reader turns M5 RED;
  - (d) a census cap that returns RED turns M4 RED;
  - (e) a grammar that also matches `rc` turns M2 RED (the forward reference uses the stated grammar).

**Plants and twins in the test file** (`tests/test_cl1248_loop_recorded_error.py`), each plant RED on HEAD before the build:
- P1: a fabric ledger ending in 3 rows carrying `presence_refresh_error` gives one P1 `loop_error:fabric:...`. TWIN: 2 such rows give none.
- P2: a tester row with only `forward_learning.g3_error` set counts as in error. TWIN: `error_count: 5` and `t1_rc: 1` alone do not.
- P3: `cap_for_recorded_failure("GREEN", ..., run of 3)` gives AMBER, naming the field. TWIN: no run leaves GREEN unchanged, and RED is never returned.
- P4: the key is the same at run lengths 3 and 5, and a new episode after a clean row gives a new key.
- P5: on a 20 MB planted ledger with a clean tail, `bytes_read` <= 64 KiB.

## 5. Step 4c — results, against the pre-registration at 67cf5c77

The gate `scripts/mc_cl1248_loop_error.py` was committed alone at 7601cfde, together with its temp-world write sites declared in `gate_report.NON_RECORD_SITES`, which the commit route requires. It read RED there ("the build is not landed"). It was run on the uncommitted build in wt-A6 at HEAD 7601cfde. The build is `repeat_failure.error_fields` / `open_error_run` / `loop_error_runs`, `loop_stages.cap_for_recorded_failure` wired into `grade`, and `rules.loop_recorded_error` wired into `evaluate`.

**Interface note:** `open_error_run` takes a `block` keyword (default 64 KiB). Section 4's M2 forces it as low as 64 bytes; the keyword is how it does so.

**First scored run: RED on M8 (a) only.** Record `artifacts/mc_cl1248_loop_error/run_2026-12-18.json`, seeds 20261218 and 1248 plus fresh 71248, kept as written.
- Every invariant was GREEN.
- Plant (a), a key per field, PASSED M3 on all three seeds. M3's planted episodes carried ONE field, so a key per field was one key per episode, and M3 could not tell the plant from the build.
- That is a defect of the gate's world, found by the gate's own M8 check. It is not a defect of the build.

**Amendment:** committed alone at 0da82a6e, together with the RED record. M3's rows now carry one or two of three error fields, as the tester's real episodes do. No invariant, threshold or line of build code changed.

**Second scored run: GREEN, 0 failures.** Record `artifacts/mc_cl1248_loop_error/run_2026-12-18_amended.json`, seeds 20261218 and 1248 plus fresh 91248.
- **M1 (live):** the backward reader equals the forward streaming reference exactly on all three ledgers.
  - Fabric: run **176**, onset offset 423711, onset day 2026-12-08, field `presence_refresh_error`. Reported, as pre-registered.
  - Tester and creation: no open run at the tail (`None` on both sides).
- **M2:** 0 disagreements in 300 worlds per seed, at block sizes of 64 bytes, a random size and 64 KiB, across NUL runs, torn tails and unterminated last rows.
- **M3:** one stable key per episode of length >= N; no key below N; a new key for each new episode.
- **M4:** GREEN becomes AMBER exactly when a run >= N; every other outcome is unchanged; never RED.
- **M5:** 65,536 bytes read on each live ledger, creation's 117 MB included; the planted 50 MB ledger is within 128 KiB.
- **M6:** `STATION_FAILING_N == RUN_FLOOR == 3`.
- **M7:** the alternating tail pages nothing and caps nothing, as declared.
- **M8:** all five plants turned their invariant RED on every seed: (a) key per field (M3), (b) key on length (M3), (c) forward whole-file read (M5), (d) a RED cap (M4), (e) a grammar matching `rc` (M2).

**The page on the live tree today** (read-only, `rules.loop_recorded_error`): ONE P1, `loop_error:fabric:2026-12-08:423711`, "LOOP RECORDING ITS OWN FAILURE".
- It reads: the fabric wrote an error onto each of its newest 176 cycles since 2026-12-08; field `presence_refresh_error`; the newest SeedingMisuse text; the ledger path.
- The tester has no page, because its MemoryError episode closed on 2026-12-17.

**Plants:** `tests/test_cl1248_loop_recorded_error.py` collects 15; all 15 pass on the build. On HEAD 7601cfde (no build) all 15 fail: the plants as intended, and the twins too, because the names they import are absent.

**Scenario coverage against the research:**
- Yuan's log-only handler (A): the reader reads exactly the field such a handler writes.
- Huang's differential observability (A): M4 and the wiring in `grade`.
- Ancker's repeat fatigue (A, by analogy) and SRE ch. 6's actionability (C): one page per loop episode, M3.
- The Workbook's duration reset (C, against): answered at the loop unit by the step-2 measurement, with the alternating residue declared and pinned (M7).
- Not covered, and stated: an error recorded only in prose (a log line, a tail), and creation's per-cell rows, which carry no per-cycle error field.

**Agreement:** the code (the writers put the failure on the row and the census read path literals), the ruling (R-12 holds: AMBER only, never RED; the page follows the sibling P1 with a run of 3) and the research (Yuan and Huang) agree on the built shape. They DISAGREE on whether a recorded sub-task error may page: SRE ch. 6 says page on symptoms. The build pages, on the reading that the failed sub-task is the loop's own learning function, and that reading is the provisional half of R-CL1248-1. The live replay is where they meet: one page, for the one loop whose learning has been frozen for 10 days.

*Dated note, 2026-12-18, same day, after the results above:* `ask_readiness` read G1. The gate's newest commit before the results, 0da82a6e, also carried the first run's RED record. The gate was committed alone again at 83636347, comment only. Re-run there on seeds 20261218, 1248 and 91248, its output is byte-identical to `artifacts/mc_cl1248_loop_error/run_2026-12-18_amended.json`, so the GREEN reading above is the reading of the gate as committed. The step-2 E row was moved out of the external table (see 2). R1 (re-fetch) and V1 (claim verify) are paid checker runs, so they wait on Hussain's word, asked through amos-assistant.

## 6. Step 4c — results, re-read against the gate as committed alone at 83636347 (pre-registration 67cf5c77)

These results stand on the gate's bytes as committed alone at 83636347. Run there with seeds 20261218, 1248 and fresh 91248, its output is byte-identical to the record `artifacts/mc_cl1248_loop_error/run_2026-12-18_amended.json`: **GREEN, 0 failures.**
- **M1:** the backward reader equals the forward reference on all three live ledgers (fabric run 176, onset offset 423711).
- **M2:** 0 disagreements in 900 worlds.
- **M3 to M7:** all hold.
- **M8:** all five plants are caught.

Section 5's account of the first run (RED on M8 (a) only, the gate's world too narrow; amended at 0da82a6e) stands as written. Nothing in the build changed between the runs. The plants, `tests/test_cl1248_loop_recorded_error.py` (15), fail on HEAD 7601cfde without the build and pass with it.

**Agreement:** as in section 5. The code, the ruling (R-12) and the research (Yuan, Huang) agree on the built shape. SRE ch. 6 disagrees on paging a recorded sub-task error. That disagreement is the provisional half of R-CL1248-1.

## 7. Step 4c — results on the landed build, against the gate as committed alone at 55e645b0 (pre-registration 67cf5c77)

**A deviation from section 4, stated:** the reader's functions (`ERROR_FIELD`, `error_fields`, `LoopErrorRun`, `open_error_run`, `loop_error_runs`, `RUN_FLOOR`) live in a new module, `adaptive_apex/health/loop_error.py`. `repeat_failure.py` RE-EXPORTS every name section 4 placed there.
- **Why:** the first focused run (`tools/suite_time.py focused --scanners`) read `tests/test_cl544_nul_tail_readers.py::test_no_standing_loop_reads_a_row_store_unguarded` red. Importing `repeat_failure` from `alerts/rules.py` puts the whole module, and `row_integrity`, which it imports, in the alerts loop's reach. Three raw `json.loads` line readers then became loop readers: `repeat_failure.open_runs`, the first cut's `_pieces`, and `row_integrity.scan_store`.
- **The fix:** the new module imports neither of those, and its per-line parse goes through `jsonl_rows.lines`, which the census counts as GUARDED.
- **The same run's other red,** `tests/test_cl539_alert_wording.py::test_every_rule_in_rules_py_has_a_wording`, was a missing `"loop_error:"` wording, now added in `alerts/wording.py`.
- **The gate:** amended alone at 55e645b0 to patch `open` and `ERROR_FIELD` on the module that OWNS the reader. Otherwise M5 would count 0 bytes and M8 (e) would miss.
- **Unchanged:** no invariant, threshold or interface name.

**Results on build 6732bd96:**
- **The gate at 55e645b0 is GREEN, 0 failures,** on seeds 20261218, 1248 and fresh 31248. Record `artifacts/mc_cl1248_loop_error/run_2026-12-18_moved_reader.json`.
  - M1: the reader equals the reference on all three live ledgers. The fabric run is now **177** cycles, onset offset 423711.
  - M2: 0 disagreements in 900 worlds.
  - M3 to M7 hold.
  - M8: all five plants caught on every seed.
- **Plants:** `tests/test_cl1248_loop_recorded_error.py` collects 15, and all 15 pass. All 15 failed on 7601cfde without the build.
- **Focused, `--scanners`, after the fix:** 1,889 collected, 1,888 passed, 1 skipped.
  - The live lane: 8 collected, 7 passed. Its failure, `tests/test_health_loop_stages.py::test_live_the_three_loops_derive_and_read_each_other`, was red before this change too (at e00db91c).
  - A sync (to 0ed75c92) landed peers' commits while that run was in flight; none of them touched a file of this build.

**Agreement:** as in section 5. The code, the ruling (R-12) and the research (Yuan, Huang) agree on the built shape. SRE ch. 6 disagrees on paging a recorded sub-task error, and that disagreement is the provisional half of R-CL1248-1. The census (store_read_census) found a defect in the first placement that neither the gate nor the plants could see. Moving the reader answers the census; the gate and the plants still pass.
