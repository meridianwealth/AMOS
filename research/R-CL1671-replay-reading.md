# R-CL1671 — the nightly replay of judged rows has no health-checker reader

F01-JUDGE-VALIDATION-SET / CL-1671 (K07), session A12, worktree wt-A12, 2026-12-24. Residual of CL-1294 build 2
(b0d9befa0, addendum 2006). amos-assistant's word on the W6 for addendum 2006 (2026-12-24 ~04:00Z): the reading
must NAME that manifests written before CL-1269 cannot reproduce door values, count them apart, and keep them
quiet; a post-CL-1269 non-reproduction goes AMBER.

## 1. Route (R4)

**The claim:** `scripts/run_health_checker.py` has no step that reads `data/loop_state/replay_nightly.jsonl`.
The file and the quote are in the door's draft (`research/cl1294/fault_draft_replay_reading_unread.json`): *"the
job prints it into its own run log each night, but no step of `scripts/run_health_checker.py` asks it"*.

1. Our own cached data: `git grep replay_record\|replay_nightly -- adaptive_apex scripts tools` finds the writer,
   the daemon manager's `LOOPS["replay_nightly"]`, `trading_constraint` and `runtime_reach`. No health step.
2. The failing thing's own docstring: `research/replay_record.py` names `reading` as *"THE DECLARED READER"*,
   and its only caller is `scripts/replay_nightly.py --reading`.
3. Provenance and scope: R-CL1294 s6 pre-mortem 6 named the health reading as the mitigation, and s12 says it
   is unbuilt.
4. Consumers: none outside the job.

**The step that answered:** step 1, and step 4 confirms it. The claim survives.

## 2. Check what exists (drill step 3)

* `tools/capability_inventory.py --check replay` lists 271 modules. The health ones that touch it are these:
  * `health/opportunity_replay.py`, H37: known market moves replayed through ten stages. It is a different
    object.
  * `health/door_records.py` `HC.door.replay`: a door's stored value against its threshold. That is arithmetic,
    with no re-execution.
  * Neither one replays a judged row on code.
* The record on the live root: `data/loop_state/replay_nightly.jsonl` is **absent** (2026-12-24). No release
  carrying b0d9befa0 has been adopted yet.
* `replay_record.row_for` did not carry the ladder's `unrecorded_inputs`. The reader needs that field to tell a
  pre-CL-1269 manifest apart, so this build adds it. A row written without the field is read from the ladder's
  reason text (*"inputs were RECONSTRUCTED, not read: …"*).

## 3. Differential (drill step 4)

* **(a) A missing reader, K07.** The record is sound, and nothing reads it.
* **(b) A missing signal in the record.** The record cannot tell a pre-CL-1269 non-reproduction from a real one.
* **Evidence that separates them:**
  * `row_for` carried `cause` and `reason` but not `unrecorded_inputs`. The ladder computes that field
    (`judged_replay.attribute`), and the record dropped it.
  * So the gap is BOTH: (a) is the row, and (b) is a smaller fault inside the same build. The reason text holds
    the same information, so (b) was recoverable, but only by parsing.
* Both are closed here. (b) is closed by carrying the field, with the reason text as the fallback.

## 4. Gap (R3)

* **What is missing:** a nightly reader that turns a verdict moved by code, or a replay that no longer runs on
  today's code, into a receipt.
* **What the system does today without it:**
  * the replay writes its rows, and nobody's checker reads them;
  * a CODE flip waits for a person to run `--reading`;
  * the d7cd61107 breakage (every arm raising) would repeat unseen. That is the CL-1670 shape, and it went
    unseen for a day for exactly this reason.

## 5. Classification (drill step 6)

* No money, venue order, universe, compliance, §51/§46.3 amendment or external send.
* No append-only rewrite: the yaml gets a dated append only.
* No new number in a decision path: the receipt is born in SHADOW, `GATES` is False, and it introduces no
  threshold. Any single actionable row is AMBER, and that condition is a category, not a figure.
* **Not parked.**

## 6. Pre-mortem (drill step 7)

1. **Every night reads AMBER on the old manifests.** All 93 live manifests predate CL-1269 (s9). So the
   first reading would be 0 of N values reproduced. → This is the twin: UNATTRIBUTABLE on the reservation
   alone is counted apart and stays quiet.
2. **A real non-reproduction hides among those rows.** → It cannot. The ladder reads NONDETERMINISTIC only when
   every input was recorded, and that case is raised.
3. **An adopt leaves the old release's AMBER standing.** → Only the newest release in the record is graded.
   Older releases are named as history.
4. **The job stops and the reading stays GREEN on old rows.** → It prints the last date. The job's liveness is
   the daemon manager's, not this reading's (a limit stated in the module).
5. **The same row repeats AMBER every night until the next release.** Ancker et al. 2017 measured repeats
   lowering acceptance (s7). → It is one receipt a night with the rows named inside it, and it is in shadow
   until the detector gate adopts it. Suppressing repeats would hide a standing fault, so it is not built.

## 7. Research, graded (drill step 8)

| Grade | Source | Read from | What it settles here | Scope |
|---|---|---|---|---|
| A | **the source that argues the other way** (one cohort, not replicated): Ancker JS et al., *Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system*, BMC Med Inform Decis Mak 17:36, 2017, doi:10.1186/s12911-017-0430-8 | **full text**, by a research leg, https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5387195/fullTextXML | adding alarms has a cost. Repeats and alerts within one encounter lower acceptance: *"Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter"*. It also found *"no evidence of an effect of workload per se, or of desensitization over time for a newly deployed alert"* | clinicians answering alerts at the point of care, not engineers reading a nightly batch |
| A | (a systematic review of 69 papers that states its own bias) Chromik J et al., *Computational approaches to alleviate alarm fatigue in intensive care medicine: A systematic literature review*, Front Digit Health 4:843747, 2022 | **full text** of the review's body, by a research leg, https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2022.843747/full (the reference list was cut at the fetch limit) | the design condition: *"future efforts should focus more on the avoidance of clinically non-actionable alarms"*; *"Classifying alarms by clinical relevance (actionable or non-actionable) is an important next step"*; *"Solely reducing the number of alarms might not resolve the problem"* | ICU physiological alarms, not software monitoring |
| C (position paper) | Sculley et al., *Hidden Technical Debt in Machine Learning Systems*, NeurIPS 2015 | full text, read for `research/R-CL1294-testing-components-unreached.md` s7a (quoted there) | a recorded output with no declared consumer is debt; *"Comprehensive live monitoring of system behavior"* | ML systems at Google |

**What it changed:**
* The actionable/non-actionable split is the design. Only CODE, NONDETERMINISTIC and a failure on today's code
  raise, and every cause that is not a fault of the code the loops run is counted apart (Chromik).
* Repeats are one receipt a night, in shadow (Ancker; pre-mortem 5).
* Nothing is decided on these sources. The decision rests on the estate's own ladder and on amos-assistant's
  stated condition.

## 8. Reconciliation (drill step 9)

* **Code:** the replay is written and read by no checker.
* **Vault/ledger:** addendum 2006 and R-CL1294 s6 intended a health reading, and that intent is unbuilt.
* **Research:** says to raise the actionable only.
* **Where they disagree, and why:** the code lacks what the vault intended. That is an **unbuilt intent**, the
  cause named in addendum 411.
* The record also dropped a field the ladder computes (s3 (b)), a smaller unbuilt part of the same build.

## 9. Own measurement (drill step 10)

Measured on this tree with `py -3.14 research/cl1671/measure_cl1671.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`,
read-only. The output is `research/cl1671/measure_2026-12-24.json`. Derived from data, the stores are
`data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl`:

* **93 manifest rows. 93 of them carry no reservation, and none carries one.** Every replay the job would
  select tonight is a pre-CL-1269 manifest.
* The three replays measured on 2026-12-24 (`research/cl1294/replay/S-BG-353{11,13,29}.json`) are DATA ×1 and
  UNATTRIBUTABLE on `reservation` ×2.
  * All three agree on the verdict, and none reproduces the values.
  * Through the shipped `row_for` and this reader they read **GREEN**, with the two counted as written before
    CL-1269 (test `test_measured_replays_of_2026_12_24_read_green_on_the_shipped_path`).
* `data/loop_state/replay_nightly.jsonl` is absent, so the live receipt tonight reads SKIPPED, UNMEASURED.

## 10. Simulation (drill step 13)

**Simulation leg (planted run):** tests/test_cl1671_replay_reading.py

* **Not run.** No figure, threshold or policy moves: the reader classes the ladder's own causes and raises on
  categories.
* The plant/twin pair and the measured replays stand in (s9). Under H68 the detector gate's adoption is the
  receipt's own test.

## 11. Break-test (drill step 14)

* **Reused holdout:** none read.
* **Hindsight labels:** the causes are the ladder's, computed at replay.
* **Small N per cell:** none graded.
* **Uncounted trials:** none.
* **Cost differences:** none.
* **A settled ruling it re-opens:** none. Recorded-not-gated (addendum 620) holds, with `GATES` False and the
  receipt in shadow.
* **An existing module it duplicates:** none (s2). `replay_record.reading` stays the job's own per-release
  summary. This reader grades and does not recompute it.

**Agreement:** the code, the vault's intent and the research agree: raise the actionable and count the rest
apart. They disagree only on whether the record carried what the reader needs. It did not, and it does now.

## 12. Build (drill step 17), 2026-12-24, session A12

* **`adaptive_apex/health/replay_reading.py` (new):** `HC.replay.judged_rows`, component 41.
  * `judge` grades the newest release: AMBER on CODE, NONDETERMINISTIC or TODAY_BROKEN.
  * It counts apart PRE_CL1269, UNRECORDED_OTHER (named by input), DATA, INPUT and recorded-code-absent.
  * The record absent, or holding only job rows, reads UNMEASURED with its input named.
* **`adaptive_apex/research/replay_record.py` `row_for`:** carries `unrecorded_inputs`.
* **Registration:**
  * `scripts/run_health_checker.py` asks it beside `HC.research.declared_exceptions`, guarded so it raises an
    ERROR receipt and never ends the night;
  * `detector_changes.CHANGES` and `shadow_exit.REGISTERED_ON` 2026-12-24 register it, born in SHADOW;
  * `amos_health_checker_v10.yaml` gets a dated append, and the derived build MD is unchanged.
* **What it does that the check does not require:**
  * it raises a CODE flip and the replay breaking on today's code;
  * it names other unrecorded inputs;
  * it grades per release;
  * it reads rows written before the field existed.
* **Tests:** `tests/test_cl1671_replay_reading.py`, 15 collected and 15 passed.
  * On HEAD 920f3136e the file fails at collection (module absent): `research/cl1671/plants_on_head.txt`.
