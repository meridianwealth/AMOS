# R-F127 — the hold route in the pass readers (CL-494, CL-495)

Session A4, worktree wt-A4, 2026-11-13. Research HEAD 4f4e1d6c.

## 1. Route (R4)

**CL-494 claim (the row):** `adaptive_apex/health/creation_funnel.py`
`measure_creation_funnel` takes every pass row as a creation pass: *"p_win = [r
for r in passes if _in_window(_day(r), today, window_days)]"* and *"if p_win:
state = FLOWING"*, with no read of `route`.

**CL-495 claim (the row):** `adaptive_apex/health/milestone_score.py`
`read_prl_trail` counts as due any strategy with a pass row: *"predicted =
{str(r.get("strategy_id")) for r in _jsonl(os.path.join(root, PASSES_REL)) if
r.get("strategy_id") and ..."}"*. Meanwhile `adaptive_apex/testing/g3_resolution.py`
`build_ledger` registers only *"if _num(r.get("g3")) is None: report["no_g3"].append(sid);
continue"*.

Steps, in order:

1. **Own cached data.** `data/loop_state/bg_passes.jsonl`, measured 2026-11-13:
   57 rows. 34 carry `route: hold-premium`, all with run_on 2026-10-29. 23 carry
   no route key, the newest being S-BG-18767 on 2026-10-02. All 57 have
   `final_pass` True. The 23 sweep rows carry `g3`; the 34 hold rows carry no
   `g3` key but a numeric `g3_predicted_retention` (1.50 on the first).
   `bg_failures.jsonl` holds 170 `hold-premium` rows (October) beside the
   hunt's rows. Both rows' claims hold, and the funnel's failure side is
   polluted too, which CL-494 did not record.
2. **Docstrings.** The funnel's own question is the hunt. Its gap paragraph is
   about *"zero G1 passes against 454 judged failures"*, and it says *"It is
   the ONLY reader"*. `milestone_score`'s comment predicts the defect's shape:
   *"counting it as due would manufacture a permanent NOT_MET"*.
3. **Provenance and scope.** `STARVE_WINDOW_DAYS = 7` was DERIVED from the
   loop's longest pass-to-pass gap (8 days), a TIMING-hunt gap. Hold passes
   were not in that history; their route began 2026-10-29.
4. **Consumers.** The funnel feeds `monitors.py` Q26.P1,
   `watcher.creation_starving` and `l_emitter._loops`, all through the one
   function. The prl reading feeds the milestone score's stage-exit reading.
   `g3_resolutions.jsonl` feeds `research/creation_feedback.py`
   (`shortfalls_by_family`, edge C8, pilot sizing).
5. **The store of what happened.** Replaying the record each day (section 10),
   HEAD's funnel read FLOWING on 7 days (2026-10-29 to 2026-11-04) while the
   hunt judged 82 to 119 rows with zero passes.
6. **Ledger.** No disposition on either row. Addendum 533 R4 opened
   `hold-premium` as a route; nothing rules that a nomination is hunt output.
7. **External research:** section 7.

**Clause (a) found a contradiction between two owners:**
`adaptive_apex/research/judge.py` `g3_persisted_fields`, *"ONE place defines
the persisted shape so the two writers (loop_background, calibration_run)
cannot drift"*. There is a third writer: `adaptive_apex/research/hold_route.py`
`judge_hold`, *"g3_predicted_retention": g3.predicted_retention*. So a hold
DOES carry a g3 prediction, under a key the ledger never reads, and without
`g3_in_sample`. That is a finding in its own right (section 4: raised as its
own row, not built here).

## 2. Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| CL-494-A: the funnel has no notion of a nomination | the 34 hold rows read as hunt passes; the 170 hold failures enter judged and failing doors | none | **the gap** |
| CL-494-B: the 7-day window is too short | the mask clears by itself when 2026-10-29 leaves the window | the window was derived from the hunt's own gaps; the mask returns at the next hold judgement whatever the window | rejected |
| CL-494-C: the funnel's 4 MB tail drops rows | measured: the tail starts 2026-11-10, so today's window reads 159 judged against 411 in the file | a different mechanism, which affects every route; it does not mask a drought by itself | a SEPARATE fault, logged by the door |
| CL-495-A: the reader's predicate is not the ledger's | the reader takes any pass row, while build_ledger takes final_pass AND g3 | none | **the gap** |
| CL-495-B: holds lack a g3 because hold_route writes the wrong key | measured: hold rows carry `g3_predicted_retention` 1.50 | registering holds' g3 feeds creation_feedback's sizing input, a decision-path act, and hold rows have no `g3_in_sample`, so every one would resolve unscored | real, but a SEPARATE row (section 4) |

## 3. Gap (R3)

**Missing (CL-494):** a definition of WHICH judged rows are the hunt, owned once,
read by the funnel on both ledgers. **Today:** every row is the hunt. A hold
judgement reads FLOWING, its doors become the hunt's cause, and its pass dates
the last pass.

**Missing (CL-495):** the reader's "due" is not the ledger's "registered". **Today:**
the first hold to reach 63 periods (HOLD-BTC-USD.CC-1d, 15 periods on
2026-11-13) makes the measure read NOT_MET for good.

**What the mechanism does that the checks do not require:**
- `creation_route.pass_kind` is one owner for every pass-ledger reader. Three
  more readers are found to need it (section 11), and they get rows that point
  at it rather than three private copies.
- The funnel REPORTS nominations beside the hunt (passes, judged, last
  nomination date) and counts rows whose route is outside route-v1, so setting
  them apart never hides them.
- The reading names what it leaves out (*"34 paper strategies with a pass row
  carry no registrable g3 prediction ... (hold-premium 34)"*), so the
  exclusion is visible on the score, not silent.
- The funnel's last-pass date is bounded to the day measured. A replay of
  2026-10-15 named 2026-10-29 on HEAD (days_since −18 in the plant).

## 4. Classification

No money, venue order, universe, compliance, amendment, append-only rewrite or
external send. **No new number:** no window, floor or horizon moves. A reader's
row filter changes, in two health readers, and both read the vocabulary's
ruled routes (addendum 533 R4).

**NOT taken by this build:** registering hold-premium g3 predictions. That
puts a new series into `creation_feedback`'s pilot-sizing input, and every hold
row would resolve unscored (no `g3_in_sample`). It is logged as its own row
through the door.

## 5. Pre-mortem

*Assume this failed in a month. Why?*
- **A new nominating route is added and not listed in `NOMINATION_ROUTES`**, so
  it counts as hunt again. Mitigation: `unlisted_route_rows` prints any route
  outside route-v1. A route added to the vocabulary is a new version (the
  module's own discipline), and the plant
  `test_cl494_plant_hold_nominations_do_not_read_as_the_hunt_flowing` stands
  on HOLD_PREMIUM.
- **Pre-route rows read as nominations.** They cannot: no key means hunt, as
  measured on all 23 rows and pinned by `test_cl494_twin_a_pre_route_row_is_a_hunt_row`.
- **The milestone reads MET while holds' predictions are never resolved.** It
  says so in its detail, and the separate row carries the question.
- **A consumer parses the funnel statement.** The new text is appended after
  the existing parts, and the funnel and watcher test files pass unchanged.

## 6. Pre-registration

The plants were written before the fix and run on HEAD 4f4e1d6c: **10 plants
RED, 3 twins GREEN**. The lookahead plant was run against HEAD's funnel copied
from `git show 4f4e1d6c` (days_since −18).

## 7. Research (graded)

Sources are cited from the author's reading. **Not re-read this session**: no
quote is offered as verbatim.

| Source | Grade | Finding |
|---|---|---|
| Montgomery, *Introduction to Statistical Quality Control*, rational subgroups and stratification | A (standard text; the method is replicated across SPC practice) | a chart over a mixture of two process streams can hide a shift in one stream behind the other; subgroup by the source of variation |
| Shewhart, *Economic Control of Quality of Manufactured Product* (1931) | A | rational subgrouping: group what shares a cause system |
| Beyer et al., *Site Reliability Engineering* (Google, 2016), alerting on symptoms | B (practitioner, self-published by a vendor selling cloud operations) | **argues the other way**: alert on what the user sees, the overall output, not on a sub-cause. Read here as: is "any pass" the symptom? |

**Reconciling the other way:** the SRE argument holds when the symptom is the
quantity someone decides on. The funnel's own docstring defines its decision:
whether the HUNT is starving (the gate that eats candidates, the toll-gate
share). A hold nomination is not hunt output. So under the SRE reading the
symptom is still the hunt, and the overall count is a mixture (Montgomery).
The fix keeps both: the hunt decides the state, and nominations are printed
beside it.

## 8. Reconciliation

- **Code**: two readers take every row.
- **Vault**: both rows describe exactly that, with live counts.
- **Research**: stratify by the cause system.

**They disagree on one point, the cure for CL-495.** The vault relay's fix,
*"filter `predicted` to pass rows with a g3"*, would be a second copy of the
ledger's predicate. The code shows the owner (`build_ledger`), so the fix is
one predicate both read (`g3_resolution.registers`). The cause is an unbuilt
intent: `judge.g3_persisted_fields` meant to be the one shape and was never
applied to `hold_route`.

## 9. Measured on this tree

Live stores at C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod, read
2026-11-13:
- `bg_passes.jsonl`: 57 rows. 34 hold-premium (all 2026-10-29, no `g3`), 23
  without a route key (all with `g3`, newest 2026-10-02).
- `bg_failures.jsonl`: 28,233,487 bytes. In the row's window (2026-10-27 to
  2026-11-02) it holds 106 sweep and 170 hold-premium rows. In 2026-11-07 to
  2026-11-13 the full file holds 411 sweep rows, while the funnel's 4 MB tail
  sees 159 (the tail's oldest row is 2026-11-10). That last point is the
  separate CL-494-C fault.
- Fixed funnel, live, 2026-11-13: STARVING, 0 passes / 159 judged, last pass
  2026-10-02, 42 days ago (HEAD said 2026-10-29, 15 days ago).
- Fixed prl reading, live, 2026-11-13: UNMEASURED AWAITING_HORIZON, *"34 paper
  strategies with a pass row carry no registrable g3 prediction and are never
  counted as due (hold-premium 34)"*. Furthest S-BG-7685 at 49 of 63.
  HOLD-BTC-USD.CC-1d has 15 periods.

## 10. Simulation (replay of the record)

No figure, threshold or window moves, so no Monte Carlo is owed. The policy
that moves is which rows count, and it is replayed on the real record:
HEAD's funnel (from `git show 4f4e1d6c`) against the fixed one, each day from
2026-10-02 to 2026-11-13, over the FULL files (tail bound lifted in both, so
CL-494-C cannot confound it). The script is kept in the session scratchpad;
the plants are the regression guard.

**Result: 43 days. FLOWING/FLOWING 7 (2026-10-02 to 10-08, the last real hunt
pass), STARVING/STARVING 29, FLOWING→STARVING 7 (2026-10-29 to 2026-11-04, hunt
judged 82 to 119 a day, 0 hunt passes, 204 nomination judgements).** No day
moved the other way. On every replayed day before 2026-10-29, HEAD's
last-pass date was 2026-10-29, a date after the day measured. That is the
lookahead bounded here.

**Scenarios the research covers:** a mixture masking a stream (covered by
plants 1 to 4); over-stratification losing the signal (twin: a real hunt pass
still reads FLOWING); a stream with no label (pre-route twin).

## 11. Break test (step 14)

- **Reused holdout, hindsight labels:** none. The labels are the route each
  row was written with at judgement.
- **Small N per cell:** the hunt keeps the existing floor of 20. Nominations
  are only printed.
- **Uncounted trials:** none are created.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. Addendum 533 R4 opened the route; this
  reads it and does not rule on it. The hold g3 question is NOT taken (section 4).
- **An existing module it duplicates:** `creation_route.fold_rows` and
  `fold_judged` fold by route for counts. `pass_kind` is the first
  hunt/nomination split. `judgement_record.judge_of` splits TIMING and HOLD by
  id prefix for its own record; it stays unchanged.
- **Readers found with the same mechanism (audit of 16 modules):**
  `alerts/activity.py` `_created`, `reporting/crew_activity.py` `make_parts`,
  and `reporting/l_emitter.py` `_trials`/`_joints`/`_door_rows` count
  nominations as hunt output. Logged by the door into this cluster.
  `health/station_footprint.py` was suggested and is NOT affected: hold rows
  carry no `record`, so `newest_run` never selects them while a sweep row
  carries a run.
- **The test edited:** `tests/test_f53_milestone_score.py` `_prl` wrote a pass
  row with no `final_pass` and no `g3`, a row the ledger never registers, so
  two tests asserted the defect's premise. Edited by function identity to the
  live shape (`final_pass` True, `g3` 1.0). No assertion changed; 23 collected
  before and after.

**Agreement:** the code, the vault rows and the stratification literature
agree that the hunt is its own stream. The replay of the record agrees (7
masked days, none moved the other way). They DISAGREE on CL-495's cure: the
relay's filter would copy the ledger's predicate, and the code puts it in one
owner. The SRE source argues for the overall count and is answered by the
funnel's own stated decision.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Montgomery, *Introduction to Statistical Quality Control*, rational subgroups and stratification (line 132) |
| A | Shewhart, *Economic Control of Quality of Manufactured Product* (1931) (line 133) |
| B | Beyer et al., *Site Reliability Engineering* (Google, 2016), alerting on symptoms (line 134) |
