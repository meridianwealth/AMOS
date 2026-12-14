# R-CL1130: a strategy with no declared interval was stepped as daily on a guess (F131 / CL-1130)

Session A11, worktree wt-A11, 2026-12-14. Eng row, no ruling. Built under the cluster's PROVISIONAL claim for
R-CL1179-1 (`research/R-CL1179-weekly-monthly-arms.md`).

## Route (R4)

The claim, with its file and quote: `scripts/t1_paper_run.py:288` `interval = s.get("interval") or "1d"`. The same
default sits in `scripts/t0_parity_run.py:71`, `adaptive_apex/testing/intake.py:367` and `:389`, and
`adaptive_apex/testing/reentry.py:168`.
- Step 1 (our data): `data/tester/registry.jsonl` holds 49 strategies. 3 carry no interval: S-BG-0238 and S-BG-0239
  (AMD.US, verified 2026-08-30) and BH-ISUS-001 (ISUS, verified 2026-08-30). `bg_passes.jsonl` holds 6 rows with no
  interval; the newest has run_on 2026-08-31.
- Step 2 (the docstring): `VerifiedStrategy.interval` says *"Older feed rows carry no interval; '1d' records what was
  already true of them"*.
- Step 3 (provenance and its SCOPE): the claim is true only of rows dated before 2026-09-01. Commit 86073a8c
  (addendum 162, "The pipeline hunts all timeframes") is the first that could build or fetch another bar size. Before
  it, the hunter built every cell as `f"{sym} 1d"`. The code applies the default with no date scope.
- Step 5 (the record of what happened): the pool's spawn records (`data/trials/kc4_pool.jsonl`) state the bar size of
  every one of the 49 strategies. The three undeclared rows read `"AMD.US 1d"`, `"AMD.US 1d"` and `"ISUS 1d"`.

The defect SURVIVES, narrowed. The three live rows were judged on 1d, so the value is right today. The mechanism is
wrong: the default has no scope and no record, and it ignores the spawn record that does state the size. A later row
with no interval would be stepped daily with nothing said. Clause (c): the docstring's "older feed rows" explains why
the field is absent. It places no bound on rows written later.

## Differential

- **G1, the default is unscoped (chosen).** Rows before 2026-09-01 are daily by fact. Rows after are not. Nothing
  separates the two, and nothing records the substitution. Evidence: the docstring's own words, commit 86073a8c, and
  the 46 declared rows (all written by the `asdict` admit since 2026-09-03).
- **G2, the writer omits the field.** Rejected as the cause today: every admission since 2026-09-03 writes `interval`
  (`admit` writes `asdict(strategy)`), and no feed row after 2026-08-31 lacks it. It is kept as the hazard G1 must
  catch.
- **G3, the registry is the wrong owner of the bar size.** Partly right. The spawn record is the frozen specification
  (`spec_hash_from_pool` hashes `instrument_bar_size`), so it is an owner. The registry row and the spawn record are
  two owners that nothing compared.

## Gap

Missing: ONE owner for "the bar size this row was judged on", reading the frozen spawn record, scoped by date, and
refusing when it cannot tell or when two owners disagree. Today, in its absence, five readers each substitute "1d" and
record nothing.

## Classification

Not money, a venue order, the universe, compliance, an amendment, an append-only rewrite or an external send.
2026-09-01 is not a new number: it is the date of commit 86073a8c, read from the record. The T2 live station
(`scripts/t2_live_run.py:1750`, which already refuses non-daily live) is NOT touched, because it is the live-order path.

## Pre-mortem

Assume this failed within a month. Why?
- **A live T1 strategy is held.** This happens if a registry row's interval contradicts its spawn record, or if the
  pool is unreadable at run time for a row dated after the cutover. Measured: 0 of 49 contradict, and all 49 have a
  spawn bar. An unreadable pool falls back to the date rule, and the three legacy rows still resolve.
- **The pool read is slow.** It takes about 6 s per T0 or T1 run (measured), plus one more read per intake verify.
  `spec_hash_from_pool` already reads the pool there. Carried as a LIMIT.
- **A creation-side reader still defaults.** There are about 30 `get("interval") or "1d"` readers of `bg_passes`
  rows under `adaptive_apex/research/`. They read creation records, not the tester registry, and the intake door now
  stops an undeclared row from reaching the stations. Carried as a LIMIT, not built here.

## Research

The R4 routing answered this row at steps 1 to 5, inside the estate. No external source governs which bar size a
record was judged on. That is a fact of our own records, graded D. The governing principle is the estate's own:
R-002's "one owner per figure", and clause (a) of R4.

| Grade | Source | Verbatim | Bears on |
|---|---|---|---|
| A | Bailey, Borwein, Lopez de Prado & Zhu, "The Probability of Backtest Overfitting", J. Computational Finance 20 (2017), https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf (full text read in research/R-HORIZON-RESOLUTION-2026-12-11.md, its table) | configurations include *"holding periods, sampling frequencies"* | the bar size is part of what a strategy IS; stepping it on another size is a different configuration from the one judged |

**Simulation leg (planted run):** tests/test_cl1130_undeclared_interval.py

## Reconciliation

- **Code:** five readers default to "1d".
- **Vault:** the row names one of them.
- **Record:** the spawn record states the size for every admitted strategy.
- **Where they disagree, and why:** the docstring was true when it was written (2026-09-03) of every row then
  unwritten. It became an unscoped default once intraday cells existed. That is a stale document, the first of
  addendum 411's three causes.

## Measurement (measured on this tree)

Measured on the live stores, read-only, 2026-12-14:
- Registry: 49 strategies; 46 declared; 3 resolved from their spawn records (1d); 0 refused; 0 contradictions.
- bg_passes: 51 rows with an interval and 6 without; the newest without has run_on 2026-08-31.
- Pool: about 270,000 spawn rows; the bar-size index builds in about 6 s.

## Plants

- `test_plant_an_undeclared_post_cutover_row_with_no_spawn_bar_is_refused`
- `test_plant_a_row_whose_interval_contradicts_its_spawn_record_is_refused`
- `test_plant_intake_refuses_a_feed_row_whose_interval_contradicts_its_spawn`
- `test_plant_the_stations_read_the_bar_size_from_its_owner` (T0, T1)

Each has a twin on the same path. On the HEAD code, all 10 nodes fail, because the owner is absent. On the build,
10 of 10 pass.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable. No figure or
  verdict moves.
- **A settled ruling it re-opens:** none. The 2026-09-03 docstring's claim is kept and scoped.
- **An existing module it duplicates:** `spec_hash_from_pool` reads the same spawn row. This module adds the bar-size
  index beside it in the same module and does not create a second reader.
- **Existing tests:** 14 fixtures in 4 files build post-cutover feed rows with no interval. Each one's pool states
  `"<sym> 1d"`, so they resolve through the spawn record. The 53-file run is recorded in the addendum.

## What the mechanism does that the check does not require (R3)

The row asks only that T1 stop defaulting silently. The build also does five things:
- It reads the frozen spawn record as an owner of the bar size.
- It refuses a row whose two owners disagree.
- It scopes the legacy default to the date it is true of.
- It closes the same default at the intake and re-entry doors, so an undeclared row cannot reach the registry.
- It records every resolved-not-declared basis in the T0 and T1 snapshots.

**Agreement:** the code, the record and the row agree that the three undeclared rows were judged on 1d, from their
spawn records and their dates. They disagree on the mechanism, and that disagreement is the defect: the code applies
the docstring's claim to every date, and the spawn record, which states the size, was never read.

### Break test F131-INTRADAY-HORIZON#1
- attack the check's own claim :: `tests/test_cl1130_undeclared_interval.py::test_plant_a_row_whose_interval_contradicts_its_spawn_record_is_refused` (a row whose declared size disagrees with its own spawn record is refused, not trusted)
- include files I did not write :: `tests/test_tester_intake.py` (the 53 test files touching intake, re-entry, T0 and T1: 976 collected; the first, date-only design failed 14 fixtures there, which built post-cutover rows with no interval, and that is why the spawn record became the second owner)
- vary the world size :: `research/R-CL1130-undeclared-interval.md` Measurement (the live registry, 49 rows, against the full pool of about 270,000 spawn rows: 46 declared, 3 resolved, 0 refused) and `scripts/mc_cl1179_weekly_arms.py` on three seeds at 400 worlds each
- try the obvious fix and show it is wrong :: `adaptive_apex/testing/intake.py` (the obvious fix, a date-only rule, refused 14 fixture rows whose spawn records state 1d; it was replaced by the spawn record read before the date rule, `spawn_bar_sizes`)
- run it where I did not write the tests :: `tools/suite_time.py` (focused with its sealed live lane: 43 collected, 41 passed, and the 2 failures were red at a8082da2 too; then 1 collected, 1 passed for T1)
- reproduce on the unchanged code first :: `a8082da2` (all 10 nodes of test_cl1130 and all 6 of test_cl1179 fail on that commit's code, where the owner and the reader are absent)
- walk it on the AST, not on a string :: NOT PERFORMED (the station plants read source text; a renamed call would read as missing, which fails loudly rather than passing)
