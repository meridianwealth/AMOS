# R-CL1289 — `latest_visible_bar` read the last bar in list order, not the newest

F299-HELPER-ASSUMES-INPUT-SHAPE / CL-1289, session A7, 2026-12-24. Built on e37086e0d (worktree wt-A7).

## Route (R4)

THE CLAIM, with its file and quote: `adaptive_apex/series/alignment.py`, `latest_visible_bar`:
`return window.bars[-1] if window.bars else None`, while `visible_bars` computes
`if newest is None or close > newest: newest = close` over bars kept in INPUT order. On bars stamped
36000, 28800, 32400 (close convention, as_of 36000) the helper returns `{'ts': 32400}` while
`newest_close` is 36000.0 (vault `05-build/open-items.md` row CL-1289; dossier FP33).

1. Our own cached data: the one live caller's inputs (step 10 below) are strictly ordered, so the defect
   is dormant, not absent. 2. The failing thing's own docstring: `latest_visible_bar` promises "the single
   most recent CLOSED bar"; list order delivers that only on sorted input, and nothing in the module states
   or checks that precondition. **Answered at step 2: the docstring's promise and the code disagree** —
   clause (a), a contradiction between two owners (the promise and `newest_close`) is the finding.
   3-6 read for completeness: no provenance or ruling makes ordering the caller's duty (R-TB-3 is silent
   on order); the consumer (`research/real_calibration_builder.py:111`) reads the window positionally.

## Differential (FIX_DRILL step 4)

- **G1 (narrow):** only `latest_visible_bar` is wrong; fix it to pick the bar with the max close.
- **G2 (root):** `VisibleWindow.bars` carries an unstated ordering contract that EVERY consumer reads
  positionally (`latest_visible_bar` by `[-1]`; the calibration builder hands the window to a feature
  builder that slices it). G1 would leave the builder's positional read wrong on the same input.
- **G3:** the input itself is a data defect that an upstream owner should already refuse.

Separating evidence: the calibration builder reads `list(visible_bars(...).bars)` and slices it, so a
G1-only fix leaves a positional reader wrong (G2 holds). The estate's chronology owners
(`provenance.verify_spacing`, `bar_completeness._chronology`) exist but the calibration path calls
neither on the window (G3 is real but not sufficient: the helper is the rule every decision goes through).
Chosen: G2, with G3's owners' rule reused rather than restated.

## Gap (FIX_DRILL step 5, R3)

MISSING: an ordering contract on the alignment rule's window. TODAY: `visible_bars` accepts any order,
returns bars in that order, and reports `newest_close` by max, so its two answers can name different bars;
`latest_visible_bar` hands out an older bar as the latest, silently.

What the mechanism does that the check does not require: it refuses at `visible_bars` (every consumer,
not the one helper the fixture called); it refuses a backward step among bars NOT yet visible (the series'
chronology is broken regardless of as_of); it judges order on CLOSE time under either convention; and it
refuses an ambiguous latest bar (two different bars at the newest close) instead of resolving it by list
order.

## Classification (FIX_DRILL step 6)

Engineering. No money, venue order, universe or compliance; no §51/§46.3 amendment; no append-only rewrite;
no external send; no new number in a decision path (a refusal reusing an existing rule, no threshold).

## Pre-mortem (FIX_DRILL step 7)

Assume it failed in a month: (i) a caller fed real data with a backward step and a run that used to finish
now raises — measured: the live caller's series carry 0 backward steps (step 10), and CL-1267 measured
0 of 3,690 cached series stepping backward; (ii) a caller passes intraday files with repeated stamps and the
newest-close tie refuses — only DIFFERING repeats refuse, and only at the newest close; CL-1393 collapses
them at the write; (iii) cost: one extra comparison per bar, O(n), same loop.

## Research (FIX_DRILL step 8)

| Grade | Source | Finding |
|---|---|---|
| B | pandas `Series.asof` documentation (pandas.pydata.org, read in full 2026-12-24) (library documentation; the pandas project sells nothing, but it is self-published and not peer-reviewed) | "Dates are assumed to be sorted. Raises if this is not the case." The as-of read REFUSES unsorted input rather than sorting it |
| B | pandas `merge_asof` documentation (read in full 2026-12-24) (as above) | "Both DataFrames must be first sorted by the merge key in ascending order"; `on`: "The data MUST be in ascending order." Ordering is a stated precondition; the page does not say it raises |
| — | polars `DataFrame.join_asof` documentation NOT USED: the fetch did not reach the parameter text (not read in full) | would bear on whether a library warns rather than refuses (the other way); nothing here rests on it |
| own code | `adaptive_apex/series/provenance.py` `verify_spacing` | refuses "a series that is unordered or has duplicates" |
| own code + record | `adaptive_apex/data_vendors/bar_completeness.py` `_chronology` (F43 / CL-1267) | a BACKWARD step makes a series untrusted; an EQUAL step is named, not refused |
| own code + record | `adaptive_apex/series/repeated_stamps.py` (F319 / CL-1393) | a conflicting repeat: choosing one "would declare a truth the vendor itself did not settle"; it "does not sort" |

Arguing the other way: G1 (sort, or pick by max) is the "cheapest repair" the audit row itself names, and
`merge_asof` only states a precondition. Rejected because a silent sort hides the upstream chronology fault
the estate's owners refuse, and pick-by-max leaves the window's positional readers wrong.

**Graded leg:** two B sources read in full (pandas `Series.asof`, `merge_asof`); no A source bears on the
ordering precondition of an as-of read; none leaned on beyond shaping.

**Simulation leg (planted run):** tests/test_cl1289_alignment_order.py, RED on e37086e0d
(`research/data/R-CL1289/plants_on_head_e37086e0.txt`), GREEN after (`plants_after_fix.txt`).

## Reconciliation (FIX_DRILL step 9)

Code (window in input order, newest by max) and vault rule R-TB-3 (which bars a decision may see) did not
disagree on visibility; they were silent on order, and the docstring's "most recent" promise is the unbuilt
intent. Research (pandas) and the estate's own owners agree: an as-of read refuses unordered input. The
built rule is CL-1267's (backward refused, equal tolerated), so two chronology rules in one estate do not
differ.

## Measured on this tree (FIX_DRILL step 10)

Derived from data: the live tree's `data/markets/real/BTCUSDT_BINANCE_1d.jsonl` (1,238 rows) and
`BTCUSDT_BINANCE_4h.jsonl` (7,427 rows), the inputs of `research/run_calibration.py`, the one caller:
0 backward steps, 0 equal steps each (read 2026-12-24). The refusal does not fire on the caller's data.
The audit fixture reproduced on HEAD: the plant returned the 32400 bar.

## Contract (FIX_DRILL step 11)

Quiet: CL-1289 (FP33 fixture refused, never answered with an older bar). Unmoved: every ordered-input answer
of `visible_bars` / `latest_visible_bar` (tests/test_series_provenance_and_alignment.py,
tests/test_calibration_admission_rule.py, tests/test_aligned_series_replay.py all unchanged and green).

## Plants (FIX_DRILL step 12)

RED plant: `tests/test_cl1289_alignment_order.py::test_plant_FP33_unordered_input_never_yields_the_older_bar`;
GREEN twin: `::test_twin_FP33_the_same_bars_in_order_yield_the_newest`. Second plant/twin:
`::test_plant_conflicting_bars_at_the_newest_close_refuse` /
`::test_twin_a_conflict_older_than_the_newest_close_is_not_this_helpers_call`.
On HEAD (refusal name shimmed so the plants judge behaviour, not an ImportError): 11 collected, 6 failed,
5 passed. After: 11 collected, 11 passed. Neighbouring files: 49 collected, 49 passed before; unchanged after.

## Simulation (FIX_DRILL step 13)

None: no figure, threshold or policy moves; the rule is a refusal reused from CL-1267.

## Break-test before adopting (FIX_DRILL step 14)

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable (no
figure, no fit). Settled ruling re-opened: none (R-TB-3's visibility rule is untouched; it is silent on order).
Module duplicated: none built — the chronology rule is CL-1267's, applied at the alignment rule's own entry,
and `visible_bars` cannot call `_chronology` directly (it reads vendor stamps, not close times by convention).

## Triangulation (FIX_DRILL step 15)

**Agreement:** code owners (verify_spacing, CL-1267), the pandas as-of documentation and the audit row all
agree that an as-of read must not rest on unchecked order; they DISAGREE on the remedy only in the audit
row's "sort" option, rejected above because sorting hides the fault CL-1267 refuses.
