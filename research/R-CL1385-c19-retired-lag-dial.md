# R-CL1385: component 19 reads a retired door's lag dial as a live input (F130 / CL-1385, session A13, 2026-12-11)

Row CL-1385 (vault `05-build/open-items.md`), logged by A4 under F130 after CL-1194's build (853f8023). Ruling column:
**no**; class eng. Section 14 of `research/R-CL1194-c19-labeller-version.md` logged it rather than built it, reading each
way out as beyond an engineering fix. Section 5 below says why this build reads it differently.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/monitors.py` `c19` reads
`lag = ctx.json("data/forward/regime_lag_dial.json")` as one of its two live inputs. Since 853f8023 a record with no
labeller version reads AMBER, and this record cannot get one. Measured on the live stores (section 9):
`AMBER | lag dial names no labeller version (made before FILTERED-2 or by an unstamped writer; measured_on 2026-08-28)`.

1. **Our own cached data.** The dial on the live tree: `measured_on 2026-08-28`, `trial_id
   ESTIMATOR-CONFIG-SESSION-DAILY-2026-08-28`, file mtime 2026-08-28. It has never been rewritten.
2. **The failing thing's own docstring.** `scripts/loop_background.py` `class_dial`: *"RETIRED 2026-11-16 (CL-719,
   ruled option (A); CL-715 resolved by retirement). `judge_survivor` no longer calls this ... Nothing in the loop calls
   it."* `_class_dial_measure` was the dial's only code reader, as the session class's seed:
   `base = json.loads((REPO / "data" / "forward" / "regime_lag_dial.json")...)["regime_lag_dial_bars"]`.
3. **Provenance and its scope.** The dial was hand-made for one door (F28's regime-lag dial, R-CL-12), measured under
   FILTERED-1. Its scope was that door.
4. **Who consumes the value.** In the code, only health: c19, `_m_regime_lag` (Q19.P1), `SNAPSHOT_G[19]` (Q19.G1),
   `WIRING[19]` (Q19.A1). No decision path reads it (grep of `adaptive_apex/`, `scripts/`, `tools/`). **This step
   answers it:** the only readers left treat a retired record as live.
5. **The store that records what happened.** `adaptive_apex/health/store_liveness.py` `RETIRED` records the class-dial
   stores as retired by 9e5049c7 (CL-719) and is in force from 2026-11-19 (`in_force_from("9e5049c7")`, measured). The
   seed file itself is not recorded there.
6. **The ledger.** CL-719 ruled option (A), ledger 37c72257 (dated note under addendum 1222): *"scope the regime-lag
   door to strategies that consume a regime label and record it vacuous with its reason elsewhere ... retire the class
   dial with the median door ... any future regime-consuming decision ... carries its own lateness check against its own
   forward paper P&L before it is wired."*

## 2. Check what exists (S3)

`tools/capability_inventory.py --check "regime lag"`: `research/regime_lag.py` (the measurer), `health/blank_fields.py`,
`research/forward_feedback.py`, `research/hold_route.py`, `research/robustness_gate.py`, `research/station_doors.py`.
None records that a health input is retired. `store_liveness.RETIRED` already holds that record for stores (CL-723:
the commit that stopped the store, its basis and reason, in force only from the first adopted release carrying that
commit, and a contradiction when the store is written later). **Reused, not duplicated.**

## 3. Differential

- **G1: the dial lacks a writer.** If this were the gap, the fix is a FILTERED-2 re-measure. Against it: the re-measure
  registers an `ESTIMATOR_CONFIG` trial, which moves the deflation hurdle (`trial_registry.TrialType`), and the number
  feeds no door since CL-719 (A). It would measure a number nobody may act on.
- **G2: component 19 has no way to know an input was retired.** Every lens reads the file as current: A1 GREEN
  ("snapshot store present"), G1 GREEN (it carries `trial_id`, `measured_on`), P1 records `regime_lag_bars 0` as
  tonight's live lag, and c19 is AMBER with no act that clears it. Supported by section 9: each of the four readings
  is a retired record treated as live.

The evidence that separates them is step 4 of the route: no decision consumes the value. G1 would write a figure for no
reader. **G2 is the gap.**

## 4. Gap (R3)

**What is missing:** a reader-side record that a health input was retired by a ruling, so that component 19 stops
judging the retired dial as a live measurement while still counting it and still catching a write to it.
**What the system does today in its absence:** c19 reads AMBER forever. The A, G and P lenses read GREEN or record a
lag of 0 bars from a FILTERED-1 hand measurement made in August, as if it described tonight's labeller. A health check
that can only read AMBER teaches the board to ignore its AMBER.

**What the mechanism does that the check does not require:** the check needs c19 clearable. The build also:
(a) records the dial in the one retirement record with its basis, so `store_liveness` counts it too;
(b) takes force only from the adopted release that stopped its reader, so before that the dial is judged as before;
(c) names a write to the retired dial after that day AMBER, as a contradiction (R4 clause (a));
(d) ~~moves Q19.A1 to the regime loop's call log~~ (dropped in proof, section 14): has Q19.A1 name where the
labels-produced question is answered, `HC.store_liveness` on `data/loop_state/regime_loop_calls.jsonl`;
(e) moves Q19.G1 to the accuracy record's `labeller_version` and `measured_on` (*"Each label cites the window and
estimator version?"*);
(f) has Q19.P1 say why it is unmeasured: the F28 dial it compares against is retired, and no decision is wired.

## 5. Classification

None of the delegation interval's STOP classes. No money, venue order, universe or compliance effect. No number moves in
a decision path: health readings only, and no figure is set. No append-only rewrite.

**Why this is not a governance change (G3), against section 14 of the CL-1194 note.** `amos_health_checker_v10.yaml`
component 19 asks four questions, and this build makes each lens read the record that question names. The productive
question, *"Live lag vs assumed F28 lag"*, has no assumed F28 lag to compare against since CL-719 (A) retired it.
CL-719 (A) says what to do with it: *"record it vacuous with its reason."* The governing text is unchanged. The
regime-lag check in `planted_truth` (*"detector finds planted switches within the lag F28 later assumes"*) is a
planted-path check and is not touched by this build.

The other way out, a FILTERED-2 re-measure, is not built: section 3 G1.

## 6. Pre-mortem

Assume this failed in a month. Why?
- **A regime consumer is wired** (CL-04's sizing shadow is the nearest) and still reads nothing on component 19,
  because the dial reads retired. Guard: P1's reason names CL-719's own clause, that such a consumer carries its own
  lateness check. The dial is not resurrected for it.
- **Someone re-writes the dial by hand.** The retirement then reads AMBER as a contradiction, by (c). Tested.
- **The release record cannot be read on some host.** Then `in_force_from` is None, the dial is judged as before
  (AMBER), and nothing is silenced. Tested.
- **The regime loop stalls.** ~~Q19.A1 now sees it~~ `HC.store_liveness` sees it, as CL-131 ruled; Q19.A1 names that
  reading instead of reading GREEN on the dial for 105 days whatever the loop did.
- **The 53 MB call log is slow to read.** A1 reads only the file's age. The one-time `backfill` reads row dates once,
  under its marker. G1 reads the accuracy record, not the call log.

## 7. Research, graded (searched for and read for earlier notes, cited where)

| Grade | Source | Finding | Use |
|---|---|---|---|
| A | Ancker et al., *Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system*, BMC Med Inform Decis Mak 17:36 (2017) | each REPEATED alert lowered acceptance of later alerts; repeats drove fatigue more than volume | decides: an AMBER that no act can clear is a repeated alert, and it degrades every other AMBER |
| A | Polyzotis, Zinkevich, Roy, Breck and Whang, *Data Validation for Machine Learning*, MLSys 2019 (graded A in R-CL1194 section 7) | validation alerts on real drift and does not block | the contradiction case (c) alerts AMBER and blocks nothing |
| B | Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016, ch. 6 "Monitoring Distributed Systems" (Google, which sells cloud operations) | *"Every page should be actionable"*; rules that alert on nothing actionable should be removed | shapes: c19's AMBER has no act behind it, so the input is retired, not left alerting |
| B | Sculley et al., *Hidden Technical Debt in ML Systems*, NeurIPS 2015 (B as graded in R-CL1194: a firm selling ML infrastructure) | "underutilized data dependencies" and stale signals should be found and removed | shapes: the dial is a dependency kept for no consumer |
| C | the "never silence an alert" practitioner rule (common on-call lore) | **ARGUES THE OTHER WAY:** removing an alert hides the next real failure | taken as a constraint, not leaned on: the dial is COUNTED, not dropped; a write to it is named; before the release carries 9e5049c7 it is judged as before |

Decide on A: an alert with no clearing act is a cost, and a validation alert should name real drift. B shapes it:
retire the input on the record. C is honoured as a constraint.

## 8. Reconciliation

- **Code (what runs):** c19 and component 19's lenses read the dial as live. `class_dial` is retired, and
  `store_liveness.RETIRED` names the class-dial stores but not the dial's seed file.
- **Vault and ledger (what was ruled):** CL-719 (A) retired the dial with its door and said to record it vacuous with
  its reason. The governing checker asks component 19 about labels produced, label provenance, and live lag against F28.
- **Research:** retire an alert that has no act behind it, and keep alerting on real drift.

They disagree on whether the dial is live. **Cause: unbuilt intent.** CL-719's retirement reached the judge and the
liveness census but not health component 19, the last reader. The CL-1194 note read the retirement as a governance
change (G3). Read against the checker's own four questions (section 5), it applies an existing ruling.

## 9. Measured on our stores

Measured on the live tree (`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`) at this worktree's HEAD bcfe8c44,
read-only, scratch script `cl1385_live.py`, health root a temp dir:

| reading | before the build |
|---|---|
| c19 | `AMBER` lag dial names no labeller version ... measured_on 2026-08-28 |
| Q19.A1 | `GREEN` snapshot store present (age 105.3d) on `regime_lag_dial.json` |
| Q19.G1 | `GREEN` snapshot carries its provenance (trial_id, measured_on), on the dial |
| Q19.P1 | `SKIPPED` c19.regime_lag_bars: recorded 0, limits unmeasured |
| `in_force_from("9e5049c7")` | 2026-11-19 (both with and without the live root named) |
| accuracy record | written 2026-12-10 19:46, FILTERED-2 (CL-1194) |
| `regime_loop_calls.jsonl` | last row recorded_at 2026-12-11T00:00:55Z, `labeller_version FILTERED-2`, 53.6 MB |

n = 1 record per input. The after-column is section 13.

## 10. Contract

- **Goes quiet:** c19's uncleareable AMBER on the lag dial, and the three lenses reading the retired dial as live.
- **Must not move:** c19's RED cases, the CL-1194 behaviour when the retirement is not in force (every test in
  `tests/test_cl1194_c19_labeller_version.py`), the accuracy-record staleness AMBER, `store_liveness`'s existing
  retirements, and `loop_background`.
- **By:** the first nightly on a release carrying this build.

## 11. Plants

`tests/test_cl1385_c19_retired_dial.py`: RED plants and GREEN twins, each run on HEAD c447f199 (after `worktree.py sync`) before the build.

**Simulation leg (planted run):** tests/test_cl1385_c19_retired_dial.py

No figure, threshold or policy in a decision path moves, so no Monte Carlo gate is owed (drill step 13). The planted
run is the leg.

## 12. Break-test before adopting (drill step 14)

| Item | Reading |
|---|---|
| reused holdout | none: nothing is fitted or selected |
| hindsight labels | none read; the accuracy record's oracle question stays Q8's, untouched |
| small N per cell | n/a: a reader routing, one record per input |
| uncounted trials | none: no trial is registered. The re-measure that would have registered one is NOT built (section 3) |
| cost differences | none |
| a settled ruling it re-opens | none: it applies CL-719 (A) to its last reader. F60 is untouched. The checker YAML is unchanged (section 5) |
| an existing module it duplicates | none: `store_liveness.RETIRED` and `in_force_from` are reused for the record and its clock |

## 13. Triangulation, and the reading after the build

**After the build,** on the same live stores (same scratch script, temp health root):

| reading | after |
|---|---|
| c19 | `GREEN` causal-vs-hindsight accuracy scored per instrument by FILTERED-2; lag dial retired (CL-719 ..., in force 2026-11-19): counted, not judged |
| Q19.A1 | ~~`SKIPPED` on `regime_loop_calls.jsonl`~~ (the first build; section 14) `SKIPPED` naming `HC.store_liveness` on `regime_loop_calls.jsonl` (CL-131) |
| Q19.G1 | `GREEN` on the accuracy record (`labeller_version`, `measured_on`) |
| Q19.P1 | `SKIPPED` VACUOUS: the assumed F28 lag dial is retired (CL-719 ...), with CL-719's own clause on future consumers |

**Plants:** `tests/test_cl1385_c19_retired_dial.py`, ~~12 tests: on HEAD c447f199, 8 RED plants failed and 4 GREEN twins
passed~~ (the first build's file; the final file after section 14) 13 tests: run against HEAD c447f199's `adaptive_apex` exported
to the scratchpad, 8 RED plants failed and 5 GREEN twins passed. (One test written as a twin, `q19_g1_green_on_a_stamped_accuracy_record`, failed on HEAD because HEAD's G1 reads
the dial. It was renamed a plant before the build.) After the build, ~~12 of 12~~ 13 of 13 pass, beside
`tests/test_cl1194_c19_labeller_version.py`, `tests/test_cl723_store_retirement.py` and
`tests/test_health_second_sweep.py` (52 passed together).

**Agreement:** the three legs agree. The ruling (CL-719 (A)) retired the dial and asks for it to be recorded vacuous
with its reason. The code's last readers were health component 19's four readings. The research says an alert with no
clearing act is a cost, and that real drift still alerts. The measurement shows all four readings treated a FILTERED-1
August record as live, and after the build each reads the record its governing question names. Where they DISAGREE:
the CL-1194 note (section 14) read retiring the input as a change to the governing checker. This note reads the checker's
component 19 questions and finds the productive one made vacuous by CL-719 itself. That reading is carried in the
addendum's RULINGS seam, so it can be overturned.

## 14. Break-test finding in proof: Q19.A1 may not wire the call log (a settled ruling it re-opened)

The first build pointed `WIRING[19]`'s A-lens at `data/loop_state/regime_loop_calls.jsonl`. The focused set's live lane
went RED on `tests/test_cl123_regime_loop_lifecycle.py::test_the_census_actually_sees_the_moved_store[regime_loop_calls.jsonl]`
(passed at c447f199): *"if a component already wires it, store_liveness skips it and the freshness question belongs to
that component instead"*. That test pins Hussain's CL-131 ruling (ledger addendum 633, "adopt it"): the call logs were
moved under `data/` so that `store_liveness`'s census watches them. Wiring the log to component 19 takes it out of that
census, which is drill step 14's "a settled ruling it re-opens". **Fixed by narrowing, not by editing the test:**
`WIRING[19]` is restored byte for byte, and `_q19_alive` overrides Q19.A1. While the dial's retirement is in force it
reads SKIPPED, naming `HC.store_liveness` on the call log as the place the question is answered. Before then it reads
the dial exactly as before. The plant and twin for A1 were rewritten for that (`test_plant_q19_a1_names_store_liveness_not_the_retired_dial`,
`test_twin_q19_a1_reads_the_dial_while_its_retirement_is_pending`); the plant fails on c447f199. After: the CL-123 file
34 passed, its live lane 3 of 3.

**Learn (drill step 23):** the miss was step 14's settled-ruling item, checked against rulings about the DIAL (CL-719)
and not against rulings about the store the build moved a reader ONTO. The CL-123 pin caught it, as designed.
