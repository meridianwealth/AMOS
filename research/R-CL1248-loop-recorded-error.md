# R-CL1248: a standing loop that records its own failure on every cycle is graded GREEN and alerted by nothing (F211-REGIME-STALL-UNGRADED)

- **Session:** A6, worktree wt-A6, 2026-12-18.
- **Row:** CL-1248 (K12, F211). It joined F211's hand after close F211-20261203T135532Z-458 was submitted. amos-assistant, 2026-12-18: *"yes, take F211 / CL-1248 now ... Run the four steps to READY, build PROVISIONAL, then send W6 ... Keep the row on F211."* Hussain, 2026-12-18, relayed verbatim by amos-assistant: *"can we make sure all the rulings are solved provisionally using the four step method and no build blocks on a ruling and the closes get submitted"*.
- **Read at:** HEAD 3bd21c50. Live tree read-only, loops on release r20261207-0ba5bb7.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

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
| E | Our own records, pre-registered in step 4 | — | The page unit and run rule replayed over every cycle on record (2.1) | O3 |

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
2. **The unit is the LOOP episode**, a maximal run of in-error cycles. It is never per field and never per cycle. This is measured: 3 pages over history against 16 per field (step 1.2, 2.1), and it is bounded by Ancker (A, by analogy) and SRE ch. 6 (C).
3. **The run rule: N consecutive in-error cycles at the tail, N = `STATION_FAILING_N` (3)**, borrowed from the sibling page, so no new number. Kubernetes' default (B) is the same 3 and is unsourced; no source gives an N. Step 2.1 measured that at the loop unit the Workbook's reset objection changes no episode on record. The residue (a loop alternating clean and failing cycles never pages) is DECLARED in the reader's docstring and planted in the gate as a stated non-detection, not hidden.
4. **Consumer one, the census (O2), AMBER only.** `loop_stages` stage4_self and stage5_cross read GREEN only when the loop's progress ledger does NOT end in an open in-error run of N or more. Otherwise they are AMBER, and the detail names the fields, the run length, the onset day, and *"capped by a recorded failure; the stage it belongs to is not located"*. This never raises RED and never touches SKIPPED or an AMBER that is already there. R-12 (RATIFIED, *"AMBER-only"*) holds, because it only lowers GREEN.
5. **Consumer two, the page (O3), P1** in `adaptive_apex/alerts/rules.py`. One Candidate per loop whose ledger ends in an open in-error run of N or more. Key: `loop_error:<loop>:<onset cycle_on>:<onset byte offset>`. The byte offset is stable in an append-only file, so one episode is one alert for the queue's repeat and ack, and a new episode is a new alert. The body gives the fields, the run length, the onset, the newest error text (200 chars) and the ledger's path. P1 follows `tester_station_failing`'s precedent. A page on a loop's own failed function is the symptom of that loop (2.1); that reading is provisional.
6. **Where the reader lives:** `adaptive_apex/health/repeat_failure.py`, the module whose docstring declares the gap. It gets a dated note under "WHAT IT DOES NOT DO". The reader reads each ledger BACKWARD from its tail and stops at the first clean row. Creation's ledger is 117 MB and carries no error field, so it reads one row; an alert poll can never read whole files. `HC.repeat_failure`'s receipt is unchanged. O1 is dropped: it adds nothing O2 does not and lands in a standing AMBER of 126 lines.
7. **What stays:** A13's `H32.fabric.presence_fresh` (CL-1155) stays as it is. It is the field-specific nightly RED and this is the loop-general reader; neither replaces the other. O5 (fatal writers) is dropped. The `MemoryError` faults themselves are not this row (the CL-1099 and CL-1321 class). This row makes them visible.

**What the mechanism does that the check does not require (R3):** the register row names one field of one loop. This reads every error field of every standing loop, including the tester's seven and any field added later, and it pages a person, which the row's "alerted by nothing" requires and a colour alone does not.

**Why PROVISIONAL:** it adds a P1 page and changes a census grade. It adds no number (N is borrowed), touches no money, venue, universe or Sharia path, and amends no section. It is self-resolved under Hussain's 2026-12-18 instruction (*"all the rulings are solved provisionally using the four step method and no build blocks on a ruling"*) and routed to amos-assistant with this note. Two readings are provisional: (a) the page tier P1 and the reading of a recorded sub-task failure as the loop's symptom, and (b) N borrowed from the station rule.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout and hindsight labels:** nothing is fitted. N is borrowed, not tuned. The replay over N from 2 to 5 and K-of-M was run after N was named and changes nothing (2.1). Recorded as trials, below.
- **Small N per cell:** 3 episodes on record (2 fabric, 1 tester). That is too few to estimate a page rate. It is used only to show that the unit choice changes the count by about 5x (3 against 16). The gate's planted worlds carry the rest.
- **Uncounted trials:** counted. Run rules tried: N in {2, 3, 5} consecutive, K-of-M in {3/5, 3/10, 5/10}. Units tried: loop and field. Six rules by two units, all reported in `step1_page_replay_2026-12-18.json` and `step2_reset_2026-12-18.json`.
- **Cost differences:** none; no money path.
- **A settled ruling it re-opens:** none. R-12 (health AMBER only) holds by construction. CL-726's NIGHTLY_FAILING_N = 1 governs the nightly's page only, and is untouched.
- **An existing module it duplicates:** `HC.repeat_failure` reads `rc` only and is extended in its own module, not copied. `presence_fresh` reads one field and stays. `tester_station_failing` reads rc and is not touched. `capability_inventory --check` is to be run at step 4 and recorded.
- **What would make it dishonest:** a page per field or per cycle (fatigue), a whole-file read on every poll, or a census RED (R-12). Each is excluded by construction and planted in the gate.

**Agreement:** the code (the writers carry the failure on the row, by design), the ruling (R-12 AMBER only, a sibling P1 page with a run of 3) and the research (Yuan: a log-only handler ignores the error; Huang: a liveness grade reads healthy over it) agree that the census must not read GREEN over it and that someone must be told. They DISAGREE on whether a recorded error may page: SRE ch. 6 says page on symptoms, not causes. Our reading (2.1) is that the failed sub-task IS the loop's own learning function, so it is a symptom here. That is the provisional half of R-CL1248-1.
