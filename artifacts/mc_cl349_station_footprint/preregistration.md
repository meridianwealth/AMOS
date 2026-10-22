# Pre-registration — CL-349 (and CL-119): the batch-station monitors read the station's own footprint

Written 2026-10-22 by session adaptive-apex-oneclick-prod (F20-HEALTH-ESTATE), at HEAD 3248613,
BEFORE any code changed. Hashed beside this file (prereg_sha1.txt). Any later change to this text is
a dated strike, never a rewrite.

## The defect, with its file and quote (R4's form)

`adaptive_apex/health/monitors.py` `_batch_station`: *"if not ctx.exists(module)"* ... *"batches =
ctx.jsonl(\"data/batches/batch_001.jsonl\")"* ... *"return _c(GREEN, f\"{station}: module present and
batches on record"*. Serves Q24.C1 (edge map), Q25.C1 (family conventions), Q28.C1 (spec ensemble),
Q29.C1 (nested regime test). Neither input depends on the station being called;
`data/batches/batch_001.jsonl` was last written 2026-08-28.

## The mechanism under test

`adaptive_apex/health/station_footprint.py` (new): each station's FOOTPRINT is DECLARED — the judged-row
key the creation loop writes with the station's output (the spec's `checklist_fields_by_station`
names what each station must write; the loop's code names the key), a per-row classifier (RAN,
DECLINED with the station's own reason, ABSENT), and a writer marker (a regex the writing code
carries). The reading is over the judged rows (`bg_failures.jsonl`, `bg_passes.jsonl`) of the NEWEST
RUN only (`record.run_id` of the row with the greatest `record.t_end`; rows with no `record` fall back
to the newest `run_on`). A station with no declared key reads NOT_WIRED.

Verdicts, fixed a priori (deterministic per row, so no threshold and no N floor is needed: a row
written by a loop either carries the station's key or the code path that writes it did not run):

| condition | verdict |
|---|---|
| module file absent | RED (unchanged) |
| no footprint declared (no key) | RED, NOT_WIRED |
| no judged row readable in either store | SKIPPED, UNMEASURED — never GREEN (vacuity, Armoni et al. 2003) |
| any row of the newest run ABSENT | RED, k of n named, with the cause |
| every row present, none RAN (all declined) | AMBER, named |
| every row present, at least one RAN | GREEN, r of n, the run and its newest date named |

Cause of an ABSENT (diagnosis only, never the verdict — runtime decides, static explains):
the running creation daemon's code root (`data/daemon/creation.pid.json` `root`) has its
`scripts/loop_background.py` read as text: marker absent → DEPLOY_LAG; marker present → SKIPPED;
unreadable → UNLOCATED.

## Invariants (the gate `scripts/mc_cl349_station_footprint.py`, synthetic worlds, real reader)

- F1 PLANT: the footprint key dropped on k (1..n) rows of the newest run → RED for that station,
  naming k of n. Hit rate must be 1.0 over all worlds.
- F2 TWIN: the same rows rewritten with another row's RAN value of the same key → GREEN. False-alarm
  rate must be 0.0.
- F3 an empty window (stores absent, or present and empty) → SKIPPED with UNMEASURED, never GREEN.
- F4 window is the newest run: an OLDER run lacking the key with the newest run carrying it → GREEN;
  the newest run lacking it with older runs carrying it → RED.
- F5 every row DECLINED → AMBER.
- F6 a station with no declared key → RED NOT_WIRED whatever the rows say.
- F7 cause: marker absent in the running code → DEPLOY_LAG; present → SKIPPED; root unreadable →
  UNLOCATED.
- F8 determinism: the gate run twice on one seed writes identical results.
- F9 VACUITY OF THE OLD CHECK, MEASURED (E): the pre-build `_batch_station` (loaded from
  `git show 3248613:adaptive_apex/health/monitors.py`) on the F1 plants. Prediction: GREEN on every
  plant world that has a batch file, i.e. hit rate 0.

Plants against the gate itself (each must turn the gate RED on the invariant named):
`window_all_history` (reads every run; F4 RED), `empty_is_green` (F3 RED), `any_row_suffices`
(GREEN if any row carries the key; F1 RED for k < n), `cause_ignored` (always UNLOCATED; F7 RED).

Seeds: fixed 20261022 and 7; fresh 1022, run once and recorded. 300 worlds per seed: 1-4 runs,
1-25 rows per run, rows split between the two stores, a seeded share of DECLINED rows.

## The live reading, PREDICTED before the build (recorded so the build cannot be fitted to it)

Read-only over the real stores at 2026-10-22: Q24.C1 GREEN (edge-map key on every row of run
bg-20261020T113019Z-48400); Q25.C1 GREEN (mechanism key, same run); Q28.C1 RED, DEPLOY_LAG
(`judged_object` on 0 of the run's rows; the running release r20261017-556c49d predates its writer,
commit 4c2c6d8); Q29.C1 RED, NOT_WIRED (`run_station` has no caller; register row L21).

## The benchmark (E, pre-registered)

A K01 planter target `station_footprint`: drop `mechanism` or `regime_weights_in_sample` (seed-chosen;
never `judged_object` or the nested test, the logged instance) from the newest run's rows of
`data/loop_state/bg_failures.jsonl`; the twin replaces the value with another row's RAN value.
Expected grade CAUGHT (the receipt names the station), the twin raising nothing.

## What would refute the design

F1 < 1.0 or F2 > 0.0 on any seed; any GREEN on an empty window; the live reading differing from the
prediction for a reason other than the stores having moved since this text was written (then the
difference is reported, never fitted).

## Amendment 1 — 2026-10-22, same session, still BEFORE any code (the hash above is superseded by prereg_sha1.txt)

Read after the text above was hashed: each station's own v10 question (components 24, 25, 28, 29).
The footprint answers the precondition those questions share (did the station run on this row).
Where the row carries the value a question asks about, a RAN row is also checked, a priori, and a
failed check reads RED naming it:

- Q24 edge map ("Regime weights bounded? Each weight cites its cells and counts?"): every weight in
  [0, 1], and every weighted label has a cell with an integer observation count.
- Q25 family conventions ("Mechanism flag present and ruled?"): RAN means a mechanism-table version
  is on the row; a row with no version is DECLINED with its own note (no mechanism ruled), never RAN.
- Q28 spec ensemble ("Variants listed with parameters?"): a RAN row lists at least one member and at
  least one bet.
- Q29: no row carries its output, so nothing to check.

Added invariant F10: a RAN row failing its value check reads RED (plant `value_check_off` must turn
the gate RED on F10). The correctness clauses that need a planted mutation of the station itself
(Q24 "feed held-out → refused", Q28 "averaging, never selection") are NOT answered by this reader,
and the detail says so.
