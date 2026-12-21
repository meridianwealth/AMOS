# R-CL1116 — a T1 state row records when it was stepped and what the forward tail guard read (F16 / CL-1116, session A12, 2026-12-14)

~~DRAFT: research only. The build waits on the cluster's claim, which the fold refuses while CL-1199 (a
kept kind, same cluster) waits on its ruling.~~ *(struck 2026-12-21, session A12: CL-1199 was moved out of
F16 into F351-SIZER-FLOOR-UNIT under addendum 1798's standing rule (93d5760a), parked on R-CL1199-1; F16 was
claimed for CL-1116 alone and built, section 12.)*

## 1. Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-1116): *"A `data/tester/t1_state.jsonl` row records
the data date (`last_date`) and the release but not when the step ran, and no store counts the trusted
readings per step"*.

  * Step 2, the writer's own docstring: `adaptive_apex/testing/t1_paper.py` `step_paper` builds
    `snapshot = {"strategy_id": ..., "held": ..., "hold_px": ..., "equity": ..., "last_date": ...,
    "pending": ..., "trades_this_step": ..., "bars_this_step": ..., "bar_equity": ...}`; `_append` adds
    only `release` (`live_root.stamp_row`). No time field.
  * Step 5, the store: measured 2026-12-14 on the live `data/tester/t1_state.jsonl`: **31,402 rows, 1,660
    with a bar, 0 carrying any of `stepped_on`, `stepped_at`, `at`, `recorded_at`, `run_on`, `tail`,
    `trusted`.** The first half of the claim SURVIVES.
  * Step 5, the second half, a partial contradiction (R4 clause a, recorded as a finding): the PERIOD
    row's `running_score_basis.tail_exclusion` (`scripts/t1_paper_run.py`, `fs.record()`) carries each
    leg's reading (`state`, `trusted`, `bars_excluded`, `last_kept`). The newest 2,275 period rows in
    `data/tester/telemetry.jsonl` all read `OK`. But period rows are written CHANGE-ONLY
    (`per_bar_writes.IGNORED[PERIOD]` = `release` only), so a run of identical non-OK readings collapses
    to one row: the number of steps the guard ran on a non-OK reading cannot be counted. The claim
    survives in that narrower form.
  * Step 6: the bar-refresh log half is FIXED_SINCE_ANCHOR (F58 / CL-1072, the row says so); not re-done.

## 2. Differential

  * (a) The state row lacks a step time: lateness (stepped date minus bar date) is unreadable. Evidence
    for: 0 of 31,402 rows carry a time. Against: `bar_refresh.jsonl` carries `at` per refresh, but that
    is the fetch, not the step that consumed it.
  * (b) The non-OK reading count is lost by change-only writing, not by a missing field. Evidence: the
    period row has the field, and `repeats_last` drops an identical row.
  * (c) Rejected: that the step time belongs on the period row. A period row is per strategy, written on
    a word change; the state row is per leg and always written on a bar, which is the row a lateness
    reading needs.

## 3. Gap (R3)

**Missing:** on the T1 state row, when the step ran (the run's reading day and instant), and the forward
tail guard's reading at that step with a running count of non-OK readings. **Today:** a bar row says
which bar and which release, never when; the guard's reading reaches the period row only when it
changes, so a fail-open guard (CL-142) running for a week on a non-OK reading reads as one row.

## 4. Classification

Record fields on a telemetry store. No money, venue order, universe, compliance, amendment, append-only
rewrite, external send, or new number in a decision path: the fields are written after the step decides
and nothing reads them to decide. Within the delegation interval.

## 5. Pre-mortem

  * The stamp makes every cycle write a row (the stamp compared): guarded by adding `stepped_on` and
    `stepped_at` to `per_bar_writes.IGNORED[STATE]`, and a test that a second no-bar cycle writes nothing.
  * A cumulative non-OK count restarts at zero because the prior row is a legacy row: stated on the row as
    `tail_counted_since`, never back-filled.
  * The instant is read from the wall clock inside the step (S8): it is read ONCE in the runner's `main`,
    threaded as a parameter, and overridable by `--stepped-at` for tests.

## 6. Measurement on our stores

Measured 2026-12-14 on the live `data/tester/t1_state.jsonl` and `data/tester/telemetry.jsonl` (section 1,
step 5): 31,402 state rows, 0 with any time or tail-reading field; the newest 2,275 period rows all read
`OK`, written change-only. Re-read 2026-12-18 on the code synced to the live head: the two state-row writers
are `adaptive_apex/testing/t1_paper.py` lines 553 and 766 (`snapshot = {...}` then `repeats_last(prior,
snapshot, STATE_SHAPE)`), and `per_bar_writes.IGNORED[STATE]` holds `release`, `bars_this_step`,
`trades_this_step` and the rest of its frozenset, with no time field yet.

## 7. Sources, graded (A/B/C/E scale, addendum 411)

Cited from what each source is known to say; none re-fetched for this note. ~~A re-fetch is owed before the
build's addendum.~~ *(struck 2026-12-21, session A12: this note carries no ruling ask, so `ask_readiness`'s
R1 re-fetch is not owed, and no spend was approved for one. The four rows stay cited from memory,
unverified, and none of them is load-bearing for a figure: they name two time axes the code needs either
way.)*

| Grade | Source | What it says | Bearing |
|---|---|---|---|
| A | Snodgrass and Ahn, "A taxonomy of time in databases", SIGMOD 1985 | valid time (when a fact held) and transaction time (when the store recorded it) are different axes, and a store recording one cannot answer questions about the other | `last_date` is the bar's valid time; the missing field is the step's transaction time |
| A | Jensen et al., "The consensus glossary of temporal database concepts", Temporal Databases: Research and Practice, LNCS 1399, 1998 | the same two times, given standard definitions | names the two fields |
| A | Akidau et al., "The Dataflow Model", VLDB 2015 | event time and processing time differ, and lateness is processing time minus event time, measured per element | lateness is unreadable here without a processing time on each row (differential (a)) |
| B | Fowler, "Bitemporal History", martinfowler.com, 2021 (sells books and consulting) | argues the OTHER way: bitemporality adds real complexity, so record the second time only where a question needs it | it shapes the scope: one stamp on the row that a lateness question reads, not a bitemporal state store |

Decided on A: the row needs a transaction time. Shaped by B: one stamp (`stepped_on`, `stepped_at`) on the
state row only, never back-filled, and no second axis anywhere else.

## 8. Reconciliation

  * Code (what runs): the state row carries the bar's date and the release. It has no step time, and the
    tail reading reaches only the change-only period row.
  * Vault (what was ruled): the CL-1116 row asks for both. Its bar-refresh half is FIXED_SINCE_ANCHOR
    (F58 / CL-1072).
  * Research (what is known): the two times are separate axes (A). Record the second only where a question
    needs it (B).
  * Disagreement and why: the period row DOES carry the tail reading, which looks like the claim's second
    half is already met. The cause is unbuilt intent, not a stale document: the change-only rule (R-CL521-1
    (viii)) was built to cut write volume, and nothing was added to keep a count it collapses. A running
    count on the state row restores it without undoing the write rule.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1116_step_time_and_reading.py (written at the build, plant
first). No figure, threshold or policy moves, so no `mc_` gate is owed. The plants are a state row without
`stepped_on`/`stepped_at`, and a week of identical non-OK readings that must count 7, not 1. The twins are a
healthy row, and a second no-bar cycle that writes nothing.

## 10. Break-test (the seven items)

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply, because
no figure is fitted or judged. A settled ruling it re-opens: R-CL521-1 (viii), the per-bar write rule, is
kept: the stamp is IGNORED in the comparison, and the tail reading is compared, so a changed reading writes
a row, as the period row does today. An existing module it duplicates: the period row's
`tail_exclusion` is READ and not copied; the state row carries the step's reading and a count the period
row cannot keep.

## 11. Triangulation

**Agreement:** code, vault and research agree that the state row has no step time (0 of 31,402 rows) and
that one belongs there. They disagree only on the tail reading: the period row has it, but its change-only
write loses the count. Section 8 attributes that to unbuilt intent, and the build adds the count on the
state row without changing the period row.

## 12. Built (session A12, 2026-12-21, base c49536d5)

**What changed.**
  * `adaptive_apex/testing/t1_paper.py`: a pure `step_reading(prior, step_record)` and a `step_record=None`
    keyword on all four step functions (`step_paper`, `_step_paper_delayed`, `step_paper_averaged`,
    `_step_averaged_delayed`); the two sub-day dispatches forward it; each of the four snapshot sites merges
    `step_reading` before the per-bar comparison. Fields: `stepped_on`, `stepped_at`, `tail_reading`
    (`state`, `trusted`, `bars_excluded`, `enforced` from `ForwardSeries.record()`), `tail_non_ok_days`,
    `tail_non_ok_last`, `tail_counted_since`.
  * `adaptive_apex/testing/per_bar_writes.py`: `stepped_on` and `stepped_at` join `IGNORED[STATE]`; the tail
    fields are compared.
  * `scripts/t1_paper_run.py`: `--stepped-at` (default: one `datetime.now(utc)` read in `main`, S8), and the
    one `_step(...)` call passes `step_record={"stepped_on": --fetched-on, "stepped_at", "tail":
    tail_exclusion[key]}`.

**One change against the design of sections 5 and 9.** The count is of non-OK step DAYS, not steps: a count
of steps would change on every cycle and so write a row every cycle while the reading is non-OK (about 46 a
day), undoing R-CL521-1 (viii) exactly when the guard is unhappy. A day count changes at most once a day, so
a non-OK day writes at most one row per leg, and a week of identical non-OK readings counts 7, as section 9
asked. Pinned by `test_plant_the_count_writes_at_most_one_row_a_day_while_the_reading_is_non_ok`.

**What the mechanism does that the checks do not require (R3).** It makes lateness readable from any bar row
alone (`stepped_on` minus `last_date`) for every later reader, not only for the tests; and the count survives
a recovery (an OK reading keeps the days already counted), so a reader can tell "was never non-OK" from "was
non-OK for N days and recovered", which the change-only period row cannot.

**Limits, stated.**
  * The first step after deploy writes one row per leg (the prior row lacks the new fields, so the comparison
    differs), once. `tail_counted_since` names the day counting began; nothing before it is back-filled.
  * `bars_excluded` and `trusted` are compared, so a forming bar that appears and is held back writes a row
    when it appears; that is a real change in the reading, at most about once a day per leg.
  * Rows not written (a no-bar, unchanged cycle) carry no stamp: the stamp is on the rows that say something,
    which are the rows a lateness question reads.
  * `stepped_on` is the runner's reading day (`--fetched-on`); `stepped_at` is the run's start instant, not
    each leg's own instant (one read in `main`, by S8).

**Proof.** `tests/test_cl1116_step_time_and_reading.py`: 12 collected; on the HEAD code (c49536d5) 9 plants
RED and 3 twins GREEN; after the build 12 passed. Neighbours and the focused set are recorded in the
addendum.
