# R-CL1415 — a hand-off is dated by the day the strategy was born, and the trial row records that day beside the day it is about (F335-HANDOFF-SPAWN-DATE, session A12, 2026-12-11)

One engineering row, dispatched 2026-12-11 from batch B-2026-12-11c (Hussain, "yes"). Built on bcfe8c44 in
`adaptive_apex/research/trial_registry.py` (record version 4: `registered_on`, and the one reader
`registered_day`), `adaptive_apex/research/spawn.py` (`spawn` takes and writes `registered_on`),
`scripts/loop_background.py` (`run_cell_pipeline` passes the pass day to `spawn` and `respawn`),
`adaptive_apex/prospecting/handoff.py` (`spawned_strategies`, `sync`) and
`adaptive_apex/prospecting/ledger_folds.py` (`pipeline_latency`).

## 1. Route (R4)

**The claim:** `adaptive_apex/prospecting/handoff.py` at bcfe8c44, `spawned_strategies`:
`"date": str(r.get("date") or "")`, and `sync`: `recorded_on=on, occurred_at=s["date"] or on`; the vault row
(open-items.md, CL-1415) quotes the same two lines. `ledger_folds.pipeline_latency` takes the first
`occurred_at` per stage per patch.

Step 1 (our own cached data) answers. `data/prospecting/fabric_ledger.jsonl` (live tree, read-only): 9,712
hand_off LOOKs, none with recorded_on minus occurred_at of 0 days. `data/trials/kc4_pool.jsonl`: 35,352
REGISTERED episode rows; 168 have a trial date before 2026; `S-BG-6093` is `"date": "2025-07-04 00:00"`,
`ALPHA-USD.CC 4h`. Step 2 (the docstrings) explains the cause. `scripts/loop_background.py` `--continuous`
help: *"cells re-key by each instrument's latest bar date, so a new data day is a NEW dated question"*, and
`cell_run_on = data_date if args.continuous else run_on`, passed to `spawn(... spawned_on=use_run_on ...)`.
`spawn.py` registers `Trial(date=spawned_on ...)`. So the trial's `date` is by design the day the trial is
ABOUT (its data), and nothing on the row records the day of the act. The same split was found for judged rows
under F176 / CL-697 (`row["judged_on"] = run_on`, *"A row's `run_on` is the cell's DATA date in continuous
mode ... lag up to 1,696 days"*) and for held-out batches under CL-916 (`registration_record.POOL_DATE_BASIS`,
*"in the loop's continuous mode that is the cell's data date, not the wall-clock day of registration"*). Step
3 (provenance and scope): `handoff.py`'s docstring says the row is *"occurred at the spawn date"*; the data
it reads cannot supply one. The claim survives, and its cause is upstream of the reader.

## 2. Differential

(G1) The hand-off reader picks the wrong field, and a right one exists on the pool row. Refuted: the row's 13
to 15 keys hold no registration day (keys counted over all 35,352 rows). (G2) The pool row does not record
its birth day; the trial date is a data date in continuous mode. Confirmed by the code path in section 1 and
by measurement: for the 297 judged strategies whose pass row carries `judged_on`, the pool date is the same
day for 272, one day earlier for 22 and 2 to 7 days earlier for 3, so the date is right where the series is
fresh and wrong only where the cell's last bar is old (stale series: 54 hand-offs dated 2022-2025). (G3) The
fold reads `occurred_at` with no regard to how it was found. Confirmed: it cannot tell a bar date from a birth
day, so it is fixed too. (G4, considered) Recover legacy birth days from `registration_record.jsonl`, whose
`registered_on` is the run day for held-out batches `BG-<sid>`. Partial: only strategies that reached a batch
have one. Left as a leftover; it would not fix the record going forward. G2 is the gap; G3 is its reader.

## 3. Gap (R3)

**Missing:** a record, on the spawn's own trial row, of the day the spawn was made, and readers that take a
birth day only from it.
**What the system does today in its absence:** every reader of "when was this strategy born" takes the
trial's `date`, which in continuous mode is the cell's latest bar. The fabric hands a strategy off years
before the fabric existed, and the latency fold reads a hand-off before the patch's first sentinel (14 of 18
patches with a hand-off, measured).
**What the mechanism does that the check does not require:** it records the birth day at the one door every
spawn goes through (`spawn`), so every future reader has it, not only the hand-off. It gives the pool ONE
reader (`registered_day`) that refuses to fall back to the data date. It marks every new hand-off with how its
date was found, and it reads every legacy hand-off as an upper bound, counted in the fold's status, instead of
silently dropping or trusting it.

## 4. Classification

No money, venue order, universe or compliance change. `pipeline_latency` feeds `gate_feedback.json` only
(`scripts/run_prospecting.py:651`), and no decision reads it: C-O9's life-remaining term is not built
(`life_remaining.py`: *"fabric-half latency waits on CL-1415"*). No §51 or §46.3 amendment. No append-only
rewrite: the pool gains a key going forward, and old rows are read as written (the same versioning as `route`
V2 and `w_form` V3). No external send. No new number. **Engineering's to build.** One reading is
engineering's own and stated in the code: a legacy row's hand-off keeps the trial date as `occurred_at` (a
lower bound, right to the day for 272 of 297 measured, and pinned by `test_learning_wires_fabric`), and the
fold reads it by its recorded day (an upper bound).

## 5. Pre-mortem

Assume it failed in a month. (a) Some other spawn caller passes a data date as `spawned_on` and no
`registered_on`. Its rows say None, never a wrong day, and the hand-off marks them as trial-dated. Every
other caller found passes `run_on` (section 6). (b) The release is not adopted, so the loop keeps writing rows
without the field. The hand-offs stay marked as trial-dated and the fold stays an upper bound, so nothing
reads wrong; it only stays coarse. (c) A reader keys on the finding text and the mark changes. The mark is
one constant pair in `handoff.py`, read by the fold through the same constants. (d) A `K02` constant-field
monitor flags the new field as constant. It is a day and varies by run.

## 6. Measured on this tree (own measurement leg)

Derived from data, live stores read-only (the release r20261207-0ba5bb7 writes them), on bcfe8c44 and after:

- `fabric_ledger.jsonl`: 9,712 hand_off LOOKs. Recorded minus occurred lag: 0 days 0, 1 day 885, 2-7 days
  1,601, 8-60 days 5,319, over 60 days 1,907.
- `kc4_pool.jsonl`: 35,352 REGISTERED episode rows; trial-date years 2026 35,184, 2022 79, 2025 38,
  2024 28, 2023 23.
- `bg_failures.jsonl` + `bg_passes.jsonl`: 297 judged strategies with `judged_on`; judged_on minus pool
  date: 0 days 272, 1 day 22, 2-7 days 3, never negative.
- `pipeline_latency` on the live ledger: on HEAD, 14 of 43 patches have a hand_off mark before the first
  sentinel, 3 of them before 2026 (`crypto/global/board-admitted` hand_off '2022-02-16 03:00', sentinel
  '2026-09-08'). After the build: 0 and 0; that patch reads hand_off '2026-09-18'. The status names all
  9,712 rows as recording no spawn day.
- Spawn callers: every `spawn(`/`respawn(` call in `scripts/` passes `run_on` or `as_of` as `spawned_on`,
  except `loop_background.run_cell_pipeline`'s `spawn`, which passes `use_run_on`; that call and its
  `respawn` now pass `registered_on=run_on`.

## 7. Sources (graded)

| Grade | Finding | Source |
|---|---|---|
| A | Two independent times on a fact: valid time (when it is true of the world) and transaction time (when the database recorded it); conflating them loses the ability to ask either question | Snodgrass, R. T. (1999), *Developing Time-Oriented Database Applications in SQL*, Morgan Kaufmann, ch. 2 and 8; Jensen et al. (1998), "The consensus glossary of temporal database concepts", in *Temporal Databases: Research and Practice*, LNCS 1399 |
| A | SQL:2011 standardises both as separate period columns (application-time and system-time), never one | Kulkarni, K. & Michels, J.-E. (2012), "Temporal features in SQL:2011", *SIGMOD Record* 41(3) |
| B | The same split in a practitioner's pattern: "actual" and "record" dates on every event | Fowler, M. (2021), "Bitemporal History", martinfowler.com (he sells books and consulting on enterprise patterns) |
| B | **Argues the other way:** bitemporality is costly and most systems need only one time; add the second only where a question needs it | Fowler, same article; Kimball, R. & Ross, M. (2013), *The Data Warehouse Toolkit*, 3rd ed., Wiley, transaction-fact tables with one date (sells training and consulting) |
| D | Our own: the pool's date is the data date in continuous mode; 54 hand-offs are dated 2022-2025 | section 6 |

Decided on A (keep the day the act was recorded apart from the day the act is about). B's counter-argument
shapes the scope: the second time is added only where a question needs it (latency), on one row type, at its
one door. Sources are cited from reading memory, not fetched in this session, so they carry the grade of
their kind and no page reference.

## 8. Reconciliation

Code: the trial's `date` is the cell's data date in continuous mode, and the hand-off reads it as a birth
day. Vault: CL-1415 names the symptom. CL-697 and CL-916 named the same split on judged rows and batch rows and
fixed each with a run-day field (`judged_on`, `registered_on`); the episode row was never given one (an
unbuilt intent). Research: keep the two times apart. Reconciled: the episode row gets `registered_on`, named as
CL-916 named it, with None for "not given", and readers stop treating the data date as a birth day.

## 9. Simulation

No threshold, figure or policy moves. The record gains a field, and the fold reads a bound in place of a
bar date. So this leg is a planted run.

**Simulation leg (planted run):** tests/test_cl1415_handoff_spawn_day.py

On bcfe8c44: 8 plants RED (row records `registered_on`; `registered_day` never falls back; `spawn` takes it;
the loop passes `run_on` to `spawn` and `respawn`; hand-off dated by the birth day; an unrecorded birth day
marked as the trial date and folded by its recorded day; pre-rule row folded by its recorded day; marked row
folded by its spawn day). 2 twins GREEN (birth day equal to the trial date; other stages keep `occurred_at`).
Record: scratchpad `cl1415_red_on_bcfe8c44.txt`. Built: 10 of 10, with the six hand-off and fabric
neighbours, `test_prospecting_enrichment`, `test_trial_registry` and every `test_*spawn*` file: 244 passed.
The research's scenarios are covered: a fact with both times, a fact with only the old time (legacy), and a
reader that asks the other question (other stages).

## 10. Break-test before adopting

- Reused holdout / hindsight labels / small N per cell / uncounted trials: no fitted figure. The 297-row
  measurement describes the data date's error. It sets nothing.
- Cost differences: none; no cost path reads either date.
- A settled ruling it re-opens: none. The trial date's meaning (CL-697's "a new data day is a NEW dated
  question") is kept whole; the new field sits beside it.
- An existing module it duplicates: `registration_record.py` records `registered_on` for held-out BATCHES,
  not spawn episodes. `life_remaining.creation_latency` reads the pool's `date` as the spawn day (A8's open
  F321 / CL-1433), so it is a consumer to move onto `registered_day`, not a duplicate. `capability_inventory
  --check` on `registered_on`, `spawn_day`, `spawned_on`, `bitemporal` and `transaction time` found no
  episode birth-day field.
- Regression found and fixed in the build: the first version dated a legacy hand-off by the tick, which
  turned `test_learning_wires_fabric.py::test_handoff_joins_on_the_table_needs_a_patch_and_upgrades_unmeasured_once`
  red (it pins `occurred_at` to the trial date). The measurement says the trial date is the better point for a
  legacy row (right to the day for 272 of 297), so the test was kept and the rule changed: the legacy row keeps
  the trial date, marked as a lower bound, and only the fold reads it by its upper bound.
- Second regression, found by the focused set: `test_f88_creation_form::test_plant_the_loop_assesses_in_shadow_before_the_spawn_pilot_and_judge`
  pins the source text `form=_form_rec)` as the spawn call's last argument. `registered_on=run_on` was moved
  before `form=`; the test is untouched.

**Agreement:** the code, the vault and the sources agree that a judged row and a batch row each need the day of
the act beside the day of the data; they disagree only on the episode row, where the code never got the field.
The build gives it one. Legacy rows cannot be repaired, because the information was never written, so they
are bounded and counted.

## 11. Limits and leftovers

- 9,712 hand-offs already in the ledger, and any written before the release carrying this build is adopted,
  keep `occurred_at` = trial date. The fold reads them by recorded day, an upper bound that is 8 to 60 days
  late for most rows (section 6). Latency from them is coarse until new spawns accrue.
- `life_remaining.creation_latency` (F321 / CL-1433, A8's open cluster) still reads the pool's `date` as the
  spawn day. LEFTOVER for its owner: read `trial_registry.registered_day` and exclude a row without one.
- Legacy birth days could be recovered for strategies that reached a held-out batch, from
  `registration_record.jsonl` `BG-<sid>` `registered_on` (G4). Not built.
