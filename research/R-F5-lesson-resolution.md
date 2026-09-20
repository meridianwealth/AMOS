# R-F5 — what closes a lesson: resolution by the lesson's own cause, from the records that show it closed

*2026-09-20, sixth session. Addendum 21 row F5 ("949 filed, 0 resolved"),
research first as ruled. Research → break-test → MC → build.*

## 1. What exists (measured, not recalled)

**The ledger.** `data/forward/lessons.jsonl`: 978 rows (976 REAL, 1
PLACEHOLDER, 1 undated); keys `lesson_id, kind, date, source, strategy_id,
cause, statement` — **there is no `resolved` field and never was**. C9's
`lessons_line` read `r.get("resolved")` on every row; "0 of 949 resolved"
was the count of a field that does not exist (the addendum-339 H33 class,
schema assumed not sampled — recorded as a defect in the C9 line, below).
Two writers, both append-only: `testing/intake.py` files
`INTAKE-DEFECT-<sid>-<day>` on a halted intake (*"no scorecard row exists …
Regenerate the scorecard from the records and re-verify"*);
`testing/t0_parity.py` files `T0-PARITY-<sid>-<day>` when a recorded signal
flips on recomputation. Causes: `intake_mismatch` 746 (ten strategies, up
to 108 rows each — one per cycle the halt persisted), `data_revision` 230
(ONE strategy, S-BG-7685, one row per data day the flip persisted), one
decay lesson with a `response_route`.

**What would show a lesson closed — by its own words.**
- An intake halt says the scorecard row is missing. The row is in
  `data/tester/registry.jsonl` (`strategy_id, scorecard_status, verified_on`).
  Five of the ten halted strategies have one today (S-BG-7669, 7685, 7900,
  7903, 8878), `verified_on 2026-09-11` — the day their last halt lesson was
  filed (the regeneration and the halt share a day: S-BG-8878's lesson and
  row are both 2026-09-11). The tester also records ADMISSIONS
  (`loop_progress.jsonl` `intake.admitted`, from 2026-09-18) — four
  strategies, none of them halted ones. The other five halted strategies
  (S-BG-0835, 0836, 1673, 1674, 3634; 2026-08-30 → 09-07) have no row and
  no admission: an honest open backlog.
- A parity flip says the recorded signal disagreed with recomputation. The
  T0 parity store (`data/tester/t0_parity.jsonl`: `strategy_id, data_date,
  verdict`) would show it closed when a LATER data day reads `PARITY_OK`.
  For S-BG-7685 none does — every later day still flips; 230 rows, all open.

**Who could write.** The lessons ledger is append-only and no writer
carries a resolution; the tester loop's `one_cycle` (`scripts/loop_tester.py`)
runs intake, the stations and forward learning, then writes a progress row
and emits — the natural place for a resolution pass, at the end of the
cycle, with the cycle day threaded in. `scripts/loop_tester.py` and
`adaptive_apex/testing/` are committed (ownership clear).

## 2. The gap, named

No mechanism said which filed lessons are closed, and the one surface that
tried read a field that never existed. In its absence 209 lessons whose
own stated remedy has visibly happened (the scorecard row exists) read as
open beside 767 that are genuinely open — the line "0 of 949 resolved"
could not distinguish a backlog from a ledger nobody reads.

## 3. Alternatives weighed

1. **Write `resolved` into the lessons rows.** The ledger is append-only;
   rewriting a row destroys the record. **Rejected** — a separate
   append-only store, one row per resolved lesson, keyed by `lesson_id`.
2. **Resolve intake halts when ANY registry row exists for the strategy.**
   A row dated before the halt is the row the halt could not see (a stale
   feed), not the regeneration it asked for. **Rejected** — the row's
   `verified_on` must be on or after the lesson (the same day allowed:
   measured); the MC plant is this alternative.
3. **Resolve by age** (a lesson older than N days closes). Time is not
   evidence. **Rejected.**
4. **Resolve `data_revision` when the flip count falls.** The verdict is the
   record: a later `PARITY_OK` day. **Adopted.**
5. **Resolve every cause.** The one decay lesson names a route but no
   record shows it taken; causes with no rule are LISTED as `unruled`,
   never silently open. **Adopted.**
6. **Have the emitter compute resolutions on read.** A resolution is an
   event with a day; the loop records it once, the emitter reads the
   store. **Adopted** — the loop appends, idempotently.

## 4. Proposal (built)

**OneClick `adaptive_apex/testing/lesson_resolution.py`** — `admissions`,
`parity_ok_days`, `registry_days`, `resolve(lessons, progress, parity,
registry)` → `{resolved: [{lesson_id, strategy_id, cause, filed,
resolved_on, rule, evidence}], unruled, open}`; `append_resolutions(root,
recorded_on)` appends only the lesson ids not yet on
`data/forward/lesson_resolutions.jsonl` (append-only, idempotent,
`resolved_on` = the evidence record's own date, `recorded_on` = the cycle
day threaded in; no clock); `resolved_ids(root)` (None when the store is
absent — "no resolution store", never "none resolved"). The tester loop's
`one_cycle` calls the appender after its progress row, guarded like the
emit. C9's `lessons_line` takes the resolution ids: `resolved` = REAL
lessons with a resolution on record; `failureLearning`'s sources gain the
store. Pins +5 (`tests/test_lesson_resolution.py`) and the C9 pin holds; MC
gate `scripts/mc_lesson_resolution.py` (300 GREEN; `--plant-any-date` RED
158/300).

**Charter:** no page change — the fl shelf's lessons line prints the
served words ("N lesson(s) closed with a resolution on record"); the sweep
and PR22 stand.

**Measured on the live root (dry run):** 209 of 976 REAL lessons resolve
(the five regenerated strategies), 767 stay open (the five never
regenerated; S-BG-7685's 230 flips), 0 unruled among the open.

## 5. What the mechanism does that no check requires (R3)

The day a scorecard is regenerated for a halted strategy, every halt
lesson it filed closes with the row as evidence at the next cycle; the day
S-BG-7685's parity reads OK, its 230 lessons close with that day; and the
line on the strategies page can now say which backlog is real — today, 767
lessons for six strategies — instead of a count of a field that never was.

## 6. Recorded, not built

- The decay lesson's `response_route` names an act ("retire; fade rate
  written back to g5 priors"); no record shows it taken — a rule for that
  cause needs the retirement record (the tester's).
- `L.lessons` (D2) could carry per-item resolution — a later small bind.
- The two writers file one lesson per cycle while a defect persists (108
  rows for one halt); a de-duplicating lesson id (per strategy per cause,
  with a `last_seen`) is a writer change — the backend track's.
