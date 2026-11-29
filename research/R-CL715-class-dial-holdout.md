# R-CL715 — the class regime-lag dial reads the holdout (F01)

Session A2, worktree wt-A2, 2026-11-13. Row CL-715 (K05), logged by A2 through
the door in the F38 / CL-135 build. amos-assistant routed it as RESEARCH ONLY
to station 3: nothing is built here. This note is the station-3 record and the
recommendation.

## Route (R4)

**The claim, with its file and quote.** `scripts/loop_background.py`
`_class_dial_measure`: *"window = [{"ts": d, "close": p} for d, p in series]"*,
then *"m = measure_lag(filtered_labels(window), smoothed_labels(window))"*.
`series` is the whole series `judge_survivor` hands to `class_dial(...)`, and
its held-out bars are included. Beside it, `stale_share_shadow_for` says:
*"**The DEV window only.** Smoothed labels are hindsight by construction ... a
reading of them over the holdout would put held-out prices into a gate-1
record"*. It is called with `series[:dev_end_i]`.

1. **Our own cached data.** The F38 measurement
   (`research/R-CL135-rejudge-dial-race.md`, own-measurement leg, a scratch copy
   of the live cache) gives a median lag of 0.0 over the whole series and 0.0
   over the development window, on all 1,114 candidate crypto
   instrument-intervals.
2. **The failing thing's own docstring.** `_class_dial_measure`: *"The class's
   regime-lag dial: measured once, counted (R-CL-19)"*. It says nothing on the
   window. The shadow's docstring states the rule, and the dial breaks it.
3. **The provenance and its scope.** The trial basis the dial registers says
   *"measured on the class's first instrument in the background sweep, before
   any label was computed for it"*. Its scope is WHICH instrument and WHEN. It
   does not say which part of that instrument's series is read.
4. **Who consumes the value.** `assemble(median_lag_bars=dial)` drives the
   regime_lag door of gate 1 (`robustness_gate.py`,
   `median_lag_bars < median_hold_bars`). The value is cached per class in
   `data/loop_state/bg_regime_dials.json` and served to every later cell of
   the class.
5. **The store that records what happened.** The live dial store was written
   2026-10-03 and has not changed since. It holds 15 keys, all `0.0`. Because
   of the early return (`if cls in dials: return dials[cls]`), the window
   question only bites when a key is new, the store is reset, or a harness
   seeds a scratch store (F38's `loop_sandbox.measure_class_dials`).
6. **The ledger.** CL-03 (addendum 623, folded as CR-GATES-CAN-FAIL in
   addendum 661) records that this median cannot fail. The stale share is
   ruled, at 0.25, IN SHADOW, on the cell's own dev window. Re-opening it is
   Hussain's.

Clause (a) answers it: two owners of one estimator disagree on whether the
holdout may be read. That disagreement is the finding. Clause (c) bounds it: a
measured 0.0 on both windows says the leak moves no verdict TODAY. It does not
say the leak is harmless once the statistic can differ.

## Check what exists

- `capability_inventory --check "dev window"` (run 2026-11-13) lists scripts
  that read a dev window (`mc_f02_gates.py`, `mc_edge_screen.py` and others).
  None of them measures a class dial on one. The dev-window slice already
  exists at the call site (`series[:dev_end_i]`, used by the shadow).
- `adaptive_apex/research/holdout.py` `boundary_for_dated` is the one owner of
  the split. Every input of the split is the series and its regime labels
  (dates from `rs.WARMUP`, filtered to labelled dates), so a seed with no cell
  in hand can derive it.
- `loop_sandbox.loop_dial_statistic` (F38) copies the loop's statistic and is
  pinned to it by `test_the_seed_measures_with_the_loops_own_function`. Any
  window change must move both, or that test goes red (by design).

## Differential

- **(a) The window: the dial reads held-out bars.** Separated by the code read
  above. This is the row.
- **(b) The instrument: a class figure from one instrument gates all of
  them.** Even on the first instrument's dev window, its dev dates can cover
  another instrument's holdout dates when the first instrument's series is
  shorter, because its boundary then falls later in calendar time. This is a
  residual cross-sectional reach. It is R-CL-19's design ("per instrument
  class"), so fixing it means a per-cell dial and re-opens R-CL-19. It is not
  this row. Stated as a limit.
- **(c) The statistic: the median cannot fail (CL-03).** It explains why (a)
  is latent. It does not explain (a) away (clause c).

## Gap (R3)

**Missing:** an exclusion of held-out bars from the one gate-1 input that is
computed from hindsight labels and is not the cell's own.
**What the system does today in its absence:** the first instrument's whole
series, holdout included, sets a class figure that every later cell's
regime_lag door reads. The figure is 0.0 either way today.

## Classification

The change would restrict an existing measurement to the window that
CR-HOLDOUT-DISCIPLINE (addendum 649) and the shadow's docstring already
require. It sets no new number or threshold: every stored dial is 0.0 on both
windows, so it moves no verdict. It amends nothing (no §51 or §46.3), sends
nothing outside, and rewrites no append-only record. The stored dials would
STAY as measured, with a dated note.

Still, it changes the input of a gate-1 door in a decision path. amos-assistant
routed the row as research only. **So it is proposed here as a self-resolved
PROVISIONAL (addendum 718), with its break test, and not built.**

## Pre-mortem (of the proposed fix)

1. **The loop and the seed split differently.** The seed has no cell, so it
   must derive `dev_end` the loop's way. Guard: one helper,
   `loop_sandbox.dev_window(series, labels)`, used by both, and F38's parity
   test extended to the windowed statistic.
2. **The stored dials read as dev-window figures.** They were measured on the
   whole series on 2026-10-03. Guard: a dated note on the store's provenance in
   the addendum. They are not re-measured, because the values are identical
   (0.0) and a re-measure would register 15 new trials for no change.
3. **The window is too short to measure.** A dev window of fewer than two
   shared labelled bars makes `measure_lag` raise `RegimeLagMisuse`. Today a
   raise in the dial takes the judge down. Guard: the cell's own minimum (the
   harness's 504 bars; dev is 70% of that) keeps it well clear. Plant a short
   series anyway.
4. **The statistic changes later (the CL-03 re-open) and nobody revisits this
   row.** If the median door is replaced by the stale share, which already
   reads the cell's own dev window, the class dial stops gating and CL-715 is
   moot. The fix costs nothing in that world and protects the other one.

## Research (graded)

| # | Source | Grade | Finding | Use |
|---|---|---|---|---|
| 1 | Kaufman, Rosset, Perlich & Stitelman, "Leakage in data mining", ACM TKDD 6(4), 2012 | A | leakage is any information the model could not have had at prediction time; it is defined by the information, not by whether it is a "label" | a hindsight label over held-out prices is that information |
| 2 | Moscovich & Rosset, "On the cross-validation bias due to unsupervised preprocessing", JRSS B 84(4), 2022 | A | preprocessing fitted on the full data, without labels, can bias validation; the bias can be large and of either sign | the dial is an unsupervised preprocessing figure fitted on data that includes the holdout |
| 3 | Hastie, Tibshirani & Friedman, *The Elements of Statistical Learning*, 2nd ed., 2009, §7.10.2 | A | ARGUES THE OTHER WAY: unsupervised screening that does not use the class labels may be done before the data are split | the dial does not use the strategy's returns, so on this reading it is admissible. Source 2 measures where this reading fails, and the shadow's own ruling chose the stricter reading |
| 4 | López de Prado, *Advances in Financial Machine Learning*, Wiley 2018, ch. 7 (purging and embargo) | B (practitioner; sells the book and his firm's research services) | in serial financial data, information near and after the split leaks through overlapping labels | shapes the cross-sectional limit (Differential b), not the decision |

The decision rests on 1 and 2, with 3 as the opposing reading. 4 only shapes it.
No C source is used.

## Reconciliation

- **Code:** the dial reads the whole series. The shadow, on the same
  estimator, reads the dev window.
- **Vault and ledger:** CR-HOLDOUT-DISCIPLINE (addendum 649) and the shadow's
  ruling (addendum 623 / 661) say the holdout is not read for a gate-1 record.
  R-CL-19 says one config per class and is silent on the window.
- **Research:** 1 and 2 against 3.
- **Why they disagree:** an **unbuilt intent**. The dial predates the holdout
  discipline's enforcement (2026-10-03 store against 2026-10-08 fold), and the
  later rule was applied to the new shadow but never carried back to the older
  dial.

## Measured on this tree

Derived from data:
- `data/loop_state/bg_regime_dials.json` (live, read-only): 15 keys, all
  `0.0`, file dated 2026-10-03 03:12.
- The F38 own-measurement leg (a scratch copy of the live cache, 2026-11-13):
  0.0 on the whole series and on the dev window, for all 1,114 candidate
  instrument-intervals (1d 199, 1h 242, 4h 223, 8h 196, 15m 254).
- CL-03's row records 16-29% of transitions never caught, and a worst lag of
  22 bars, on the session class's own dial file.

Nothing new was measured: the F38 leg answers the window question exactly.

## Simulation

Not run: no figure, threshold or policy moves. The windowed statistic is 0.0
on every candidate measured. A build would carry a plant pair: a series whose
holdout alone holds a regime change the filter misses (RED: the whole-series
dial differs from the dev-window dial) and its twin.

## Break test (of the proposal)

- **Reused holdout:** that is what the fix removes.
- **Hindsight labels:** the dial is BUILT on hindsight labels by design (they
  are the truth). The fix keeps them out of the holdout only.
- **Small N per cell:** one instrument per class sets the dial, by R-CL-19.
  Unchanged, and stated (Differential b).
- **Uncounted trials:** none added. The stored dials are not re-measured.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It applies CR-HOLDOUT-DISCIPLINE. A
  per-cell dial would re-open R-CL-19, which is why that is not proposed.
- **An existing module it duplicates:** none. It uses `boundary_for_dated` and
  the slice the shadow already uses.

**Agreement:** code (the shadow), the ledger's holdout rulings and the
research (1, 2) agree that a gate-1 input may not read held-out prices. Code
(the dial) and research 3 disagree, and that disagreement is the row. It is
resolved for the stricter reading because the estate already chose it for the
same estimator.

## Recommendation

PROVISIONAL, for Hussain's confirmation through amos-assistant:

1. Measure the class dial on the first instrument's DEV window, the same
   `series[:dev_end_i]` the shadow reads.
2. Move F38's seed with it through one shared `dev_window` helper.
3. Keep the 15 stored dials as measured, with a dated provenance note.

The change is verdict-neutral today (0.0 on both windows, all 1,114), and the
residual cross-instrument reach stays a LIMIT under R-CL-19.

Alternative: leave it until the CL-03 re-open decides whether the median door
survives. If the stale share replaces it, CL-715 closes as moot.

Recommended: the first. It is small, it costs no trials, and it holds in both
worlds.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Kaufman, Rosset, Perlich & Stitelman, "Leakage in data mining", ACM TKDD 6(4), 2012 (line 124) |
| A | Moscovich & Rosset, "On the cross-validation bias due to unsupervised preprocessing", JRSS B 84(4), 2022 (line 125) |
| A | Hastie, Tibshirani & Friedman, *The Elements of Statistical Learning*, 2nd ed., 2009, §7.10.2 (line 126) |
| B | López de Prado, *Advances in Financial Machine Learning*, Wiley 2018, ch. 7 (purging and embargo) (line 127) |


## CL-977 — a second replay re-reads the holdout before its look check (A2, 2026-11-20): route and plan

**Route (R4).**
* The claim, with file and quote. `adaptive_apex/research/pit_replay.py`
  `replay_judged` runs `replay_window` over the whole window FIRST, and
  only then counts the replay ledger's prior looks (`prior`).
* On a prior look it returns `state="already_replayed"`, *"a second look
  is a counted relook, never a re-run"*, with `paper_sharpe`,
  `paper_net_return` and the rest filled from the fresh computation.
* Step 4, the consumer: `adaptive_apex/research/forward_expectation.py`
  reads `_READ_STATES = ("replayed", "already_replayed")`, so the
  re-computed figures of an uncounted look reach the expectation.
* Step 5, the store (derived from data, the live failures and passes
  ledgers, 2026-11-20): 69 judged rows carry a `paper_replay` block, all
  `replayed`; none is `already_replayed` yet. **Latent.**

**Gap (R3).** The look check comes after the look. Nothing stops a second
reading of the window, and nothing marks its figures as unusable.

**Differential.**
* (a) The check is merely misplaced: move it before `replay_window`.
* (b) The consumer is wrong to read `already_replayed`. On a prior look,
  the only honest figures are the FIRST look's, recorded on the replay
  ledger.
* Both hold. The fix needs the check first AND a block that carries the
  recorded figures with their look number, never a recomputation.

**Classification (drill step 6):** the replay is recorded only and
`forward_expectation` *"reaches NO decision today"*. No new number. The row
needs no ruling.

**Plan:**
* Compute the window key (`strategy_id`, `window_start`, `window_end`)
  before `replay_window`. The window is fixed by `dev_n` and the series.
* On a prior look, return the block with the FIRST look's recorded figures
  from the ledger, marked `figures_from: "ledger, look 1"`, and do not
  compute.
* `forward_expectation` keeps reading `already_replayed`, which now
  carries the recorded figures.
* Plants: a RED one where a second call recomputes (a spy on
  `replay_window` is called twice), and one where the second look's
  figures differ from the first when the series moved. A GREEN twin: the
  first look is unchanged.

## CL-977 and CL-988 — the build (A2, 2026-11-29)

**Pre-mortem.** If this fix had failed a month from now, why?
* The early window key drifted from `replay_window`'s own. The key
  (`series[WARMUP + dev_n]`, `series[-1]`) is read from the same
  expressions `replay_window` uses.
* A caller's dates were not text, so the early key missed the ledger's.
  The late check stays as a fallback, and even there it carries the
  ledger's figures, never the recomputed ones.
* The index counted wrong. Found while building: CL-988, below.

**Research (graded).**

| # | Source | Grade | Finding | Use |
|---|---|---|---|---|
| 1 | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", J. Computational Finance 20(4), 2017 | A | each look at the same out-of-sample data is a trial; uncounted looks inflate the chance a selected rule is overfit | a relook that recomputes is an uncounted trial |
| 2 | Dwork et al., "The reusable holdout", Science 349(6248), 2015 | A | a holdout can be reused only through a mechanism that limits what each reuse reveals; plain re-reading does not | answering a relook from the first look's record reveals nothing new |
| 3 | Same source 2, read the other way | A | ARGUES THE OTHER WAY: a holdout CAN be reused, with a controlled answer | the estate's one-look rule (addendum 380) is the stricter choice, already ruled; not re-opened here |

The decision rests on 1 and 2. 3 is the opposing reading, and the ruling chose the stricter one. No C source.

**Reconciliation.**
* Code: the look is counted after the look.
* Ledger: addendum 380 and `record_replay`'s docstring say *"a second look
  is a counted trial, never a free re-run"*.
* Research: 1 and 2.
* Why they disagree: an **unbuilt intent**. The rule was kept at the
  writer (`record_replay` refuses), but the reader block that CL-721 added
  computed before it asked.

**Measured on this tree** (derived from data, the live
`data/trials/pit_replays.jsonl`, read-only, 2026-11-29): 201 rows, 201
windows, every row `look_number` 1. No relook has happened yet, so the
fault is **latent** and no recorded figure is wrong.

**CL-988, found by the plant's ledger-index arm.** `replay_judged` passed
the index's own `looks` dict to `record_replay` as `known`.
`record_replay` added 1, and the index's next `refresh` folded the same
line and added 1 again. One look read as two in the standing loop's
`_REPLAY_LOOKS`. Logged through the door as CL-988 (F01). Fix:
`record_replay` gets a copy, so only the fold counts the look.

**Simulation.** None owed: no figure, threshold or policy moves (drill
step 13). The block is recorded only.

**Break test.**
* Reused holdout: this IS the fix for it.
* Hindsight labels: none read.
* Small N per cell, and cost differences: not applicable, no figure.
* Uncounted trials: a relook is now neither computed nor written.
* A settled ruling it re-opens: none. It enforces addendum 380 and
  R-L02-1.
* An existing module it duplicates: none. It reuses `ReplayLedgerIndex`
  and `_rows`.

**What the mechanism does that the check does not require.** It carries
the first look's admissibility, its look number (`figures_from`) and its
window. It keeps the fallback honest when the early key misses. It fixes
the index's count (CL-988), which no CL-977 check asked for.

**Agreement:** the code, the ledger (addendum 380, R-L02-1) and the
research (1, 2) agree: a relook is answered from the record. They
disagreed only on *when* the code asked, which is the fix.
