# R-CL1496: the commit route and the shape check never read a fault-log row's SHAPE (F46 / CL-1496)

Session A11, worktree wt-A11, 2026-12-22. Cluster F46-REGISTER-SHAPE-UNWATCHED, hand held since batch B-2026-11-30;
its close -379 was cancelled by amos-assistant on 2026-12-21 so that this row could join. CL-1496 was logged by this
session on 2026-12-21 (vault 85a7eb4c; door lines carried by A12 at 9e56be07) after its own F67 commit ae042223 landed
two mis-shaped fault rows. Claim taken at 910772a0, then synced to 62616e1b before building. Not ruling-held: the row
says `Needs a ruling: no`, and the build moves no ruled figure.

## Route (R4)

**The claim, file and quote.** `adaptive_apex/governance/register_schema.py` `violations` (at 62616e1b):
*`for i in _parse_table_site(text, ISSUANCE_SITES[0]):`* then *`if not i.shape_ok: out.add(("row-shape", ...))`*.
The fault log is `FAULT_LOG_SITE = ISSUANCE_SITES[-1]` (`id_registry.py:592`), which this loop never reads. And
`adaptive_apex/governance/register_shape.py` `diagnose` returns *`ShapeReport(register, SOUND, ...)`* whenever no
table carries a re-render fingerprint, no delimiter row is malformed and every declared header parses. No row's cell
count is read.

- **Step 1, our own cached data.** Vault ae042223 (2026-12-21, F67): CL-1131 and CL-1133 carry 11 cells under the
  fault log's 10-cell header (`level|cross_up`, `enter|strict`, bare). Replayed on this tree: HEAD's `regressions`
  over ae042223^ to ae042223 returns no row-shape reason, and HEAD's `diagnose` reads SOUND.
- **Step 2, the owner's docstring.** `register_schema.py`: *"It also refuses a row the commit makes MIS-SHAPED (a cell
  count unlike the header)"*, and in its stated limits *"It reads only the table the test reads"*. The two sentences
  together are the gap: the shape refusal was scoped to the live table because the SCHEMA checks are the test's, and
  shape was carried along with them. `register_shape.py`: *"`diagnose(text)`: per table, RE-RENDERED or not"*.
  Shape there means a writer's fingerprint, not a row's width.
- **Step 3, the provenance and its scope.** CL-1009 (F46, 2026-12-01) built the route guard against
  `tests/test_register_schema_conformance.py`, which reads only the live table. CL-107 (L08) made `Issuance.cell`
  raise on any site's mis-shaped row. The guard's scope came from the test; the hazard's scope is every site.
- **Step 4, who consumes the value.** `tools/handoff_check.py` crashed (`RowShapeUnknown` at open-items.md:1726).
  `fold_claim` reported *"its register row could not be read"*. `red_routing.row_reads_open` reads an unreadable row
  as OPEN (`red_routing.py:167-170`). The dispatcher and the rulings queue drop or misread it.
- **Answered at step 4.** The defect survives: a fault-log row's shape is read by every consumer and by no guard.

## Differential

Four candidate gaps, and the evidence that separates them.

1. **The route reads shape on one table of four** (`register_schema.violations`). Evidence: the ae042223 replay. The
   route returned nothing for the two rows, and it returns `row-shape` for the same edit made in the live table
   (`tests/test_cl1009_register_schema_route.py::test_a_misshaped_row_is_refused`). **Confirmed.**
2. **The monitor reads writer fingerprints and not row widths** (`register_shape.diagnose`). Evidence: HEAD's
   `diagnose(ae042223)` reads SOUND while `Issuance.cell` raises on both rows. **Confirmed**, and independent of 1:
   a working-copy write that is never committed passes no route at all.
3. **The writer**: a hand-edited cell bypasses the door's checks. Evidence: CL-1131/1133's cells were edited by hand
   (F67's Status and Item writes), not by `tools/log_fault.py`. True, but every hand edit of a vault register lands
   through `safe_commit --repo`, so the route is the one common point. A per-writer escape would need every writer
   to carry it. **Rejected as the locus; the route and the monitor cover it.**
4. **The readers should tolerate a wide row** (GFM drops excess cells). Evidence: CL-107's ruled posture, *"`cell()`
   refuses rather than returning whatever a shifted index lands on"*, and RFC 9413 (below). **Rejected**: it would
   re-open CL-107.

## Gap

**What is missing:** no mechanism reads a row's shape on the fault log (or the legacy and superseded tables) at commit,
and no mechanism reports any site's mis-shaped row as a shape fault. **What the system does today without it:**
the row lands; `register_shape` reads SOUND and the alarm stays silent. The first sign is a reader crashing
(`handoff_check`) or a row silently read as OPEN, in whichever session meets it next.

## Classification

Not in the stop list. No money, venue order, universe or compliance; no §51 or §46.3 amendment; no append-only
rewrite (no vault byte changes); no external send. **No new number in a decision path:** the one new choice is
the page tier for MISSHAPED (P2), a severity category in the alert path, not a figure any trading or gate decision
reads. Its basis is **chosen a priori**: P1 is reserved by `rules.register_shape`'s own docstring for the operator's
editor (his Ctrl+Z); a mis-shaped row is a session's hand-escape, the same remedy class `governing_copies` pages at P2.

## Pre-mortem

Assume this failed in a month. Why?

- **A mis-shaped row in another register** (retired-items, cost-and-paper). The route reads only `open-items.md`
  (`REGISTER_PATH`). The monitor reads every site register and pages P2. Stated, not refused.
- **A declared row hides a new breach.** `id_registry.MISSHAPED_ROWS` rows are not reported. A declared id that
  changes its cells while staying mis-shaped is not named. `tests/test_register_row_shape.py` holds the list equal
  to the files in both directions, so the list cannot grow silently.
- **A deliberate removal of a declared table** is refused as `site-absent`. The escape is the route's existing one
  (`--allow-register-schema <site key>`). A site removal is a governance act on `id_registry.ISSUANCE_SITES` anyway.
- **Cost.** Measured below: about 1 s more per `violations` call on the 4 MB register, so about 2 s per vault register
  commit. A slower route tempts a bypass. Recorded so a later session can see whether it does.
- **A P2 that nobody reads.** The working-copy case depends on the alerts loop. The commit route is the backstop for
  anything that is committed.

## Research

| Grade | Source | What it says | Bears on this build |
|---|---|---|---|
| B | GitHub Flavored Markdown Spec, *"Version 0.29-gfm (2019-04-06)"*, section 4.10 "Tables (extension)", examples 200 and 204, https://github.github.com/gfm/ (published by GitHub, which sells the hosting that renders it). Read in full for section 4.10 on 2026-12-22 | Example 200: *"Include a pipe in a cell's content by escaping it, including inside other inline spans:"*. Example 204: *"The remainder of the table's rows may vary in the number of cells. If there are a number of cells fewer than the number of cells in the header row, empty cells are inserted. If there are greater, the excess is ignored:"*. | The cure the refusal names (`\|`) is the spec's own. **Argues the other way:** a renderer silently drops the excess cells, so the file still LOOKS right in Obsidian while every reader here refuses it. That is why a human writing the cell cannot see the fault, and why a machine check is needed. |
| B | M. Thomson, D. Schinazi, RFC 9413 "Maintaining Robust Protocols", IAB stream, Informational, June 2023, section 5.1 "Virtuous Intolerance", https://www.rfc-editor.org/rfc/rfc9413.html (already cited by `register_shape.py`). Read in full on 2026-12-22 | *"Choosing to generate fatal errors for unspecified conditions instead of attempting error recovery can ensure that faults receive attention."* | Keeps the readers fail-closed (differential 4 rejected). The fix goes at the writer's gate and in the monitor, not in a tolerant reader. |
| C | R. Braden (ed.), RFC 1122 section 1.2.2 "Robustness Principle", 1989, https://www.rfc-editor.org/rfc/rfc1122.html (section 1.2.2 read in full on 2026-12-22): *"Be liberal in what you accept, and conservative in what you send"* | **Argues the other way:** readers could take the first N cells and read on. | Rejected for the reason RFC 9413 gives. Here it would also put a shifted cell into a Status read (CL-107's own finding). |
| NOT USED | J. Shore, "Fail Fast", IEEE Software 21(5), 2004, pp. 21-25, doi:10.1109/MS.2004.1331296 (paywalled; full text not read) | Not read in full, so no claim rests on it (addendum 1833). Its citation has been sent to amos-assistant to request the full text. | None. The gate's placement rests on the measurement below and on RFC 9413. |

**Decided on** our own measurement (D, below): the replay of ae042223 and the reader crash it caused. The B sources
shape where the check sits; Shore is NOT USED until its full text arrives. The A slot is empty: no peer-reviewed source studies table-row shape in Markdown
registers, and none is claimed.

**Simulation leg (planted run):** tests/test_cl1496_fault_log_row_shape.py

## Reconciliation

- **Code (what runs):** the route reads shape on the live table only; the monitor reads fingerprints only.
- **Vault and record (what was intended):** CL-1009's docstring says the route *"refuses a row the commit makes
  MIS-SHAPED"* without a scope, and CL-107 made every site's mis-shaped row unreadable.
- **Research:** escape the pipe; keep readers fail-closed.
- **Why they disagree:** an **unbuilt intent**. CL-1009 scoped shape with the schema checks to the test's table,
  and the docstring's own limit says so. The intent, a mis-shaped row is refused, was wider than the scope built.
- **A second owner found at build:** `id_registry.MISSHAPED_ROWS` declares five `retired-items.md` rows (CP-G1, CP-G2,
  CP-Q3, CP-Q4, REG-42) as known mis-shaped. It also records, under CL-161 / addendum 669, *"The retired-items rows
  are a closed register and stay declared"*. My first draft of the monitor reported them, and the two live-state
  tests went red. I had also drafted a fault for them (never written). Reading the declaration settled it: the monitor
  honours the declared list, and no vault byte changes.

## Measurement (measured on this tree)

- **ae042223 replay**, on the built code: `register_shape.diagnose` reads MISSHAPED with
  `line 1726 (CL-1131): 11 cells, header 10` and `line 1728 (CL-1133): 11 cells, header 10`. On 62616e1b's code it
  reads SOUND. `register_schema.regressions(ae042223^, ae042223)` returns two `row-shape` refusals (CL-1131, CL-1133).
  On 62616e1b's code it returns none.
- **Live vault (HEAD 732c6fd, 2026-12-22T01:34Z):** `py -3.14 tools/register_shape.py` reads every site register
  SOUND. `violations` on the live working copy: `{('status-vocabulary', 'CR-EVIDENCE-IN-TREE')}`, inherited, nothing
  new. `regressions(HEAD, working copy)` returns `[]`.
- **Without the declared-list exclusion**, `retired-items.md` reads MISSHAPED (the five declared rows). Measured in
  the focused run of the first draft: `tests/test_f46_register_shape.py::test_the_live_registers_read_sound` and
  `::test_the_alarm_fires_once_per_damaged_content_and_never_on_sound` FAILED. After the exclusion they pass.
- **Cost on the 4 MB register:** `violations` takes 0.50 s on 62616e1b and 1.60 s built. `diagnose` takes 2.27 s on
  62616e1b and 4.13 s built.
- **History:** the last 300 committed versions of `open-items.md` (2026-12-07T10:29 to 732c6fd), each through `register_shape.misshaped_rows` (scratchpad script, every table site, declared rows excluded): exactly ONE version carries an undeclared mis-shaped row, ae042223 (CL-1131, CL-1133), and its successor 3afb0aae is clean. The detector names the one incident and nothing else in sixteen days of history.

## Simulation

None: no figure, threshold or policy moves. The planted run is the test file named above.

## Plants

`tests/test_cl1496_fault_log_row_shape.py`, 17 tests. On 62616e1b's code (the four changed files swapped back to HEAD
bytes, then restored): **13 FAILED, 4 passed**. The 4 that pass on HEAD are twins and the census rule (escaped row
passes the route, inherited row passes, an allowed row passes, the alarm is silent on an escaped row). Built: **17 of
17 passed**.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply. Nothing is
  fitted or chosen from data.
- **A settled ruling it re-opens:** CL-161's *"retired-items rows ... stay declared"*. My first draft re-opened it by
  reporting them; the build honours `MISSHAPED_ROWS`. CL-107's fail-closed reader is untouched.
- **An existing module it duplicates:** none. Shape is read through `_parse_table_site` / `shape_ok`, the readers' own
  parser, and not re-derived. `register_schema` and `register_shape` each extend their own reading.

## What the mechanism does that the check does not require (R3)

The check needs ae042223 refused. The build also:

- reads shape on all three secondary table sites of the register, not only the fault log;
- refuses a declared table site the commit drops (`site-absent`), so the new read cannot pass a table by finding
  nothing;
- names the cause and the cure in the refusal;
- reports a mis-shaped row in the working copy before any commit (the monitor, every site register, P2);
- carries the rows in every `ShapeReport`, whatever the verdict;
- makes the repair door refuse a mis-shaped register by name, instead of attempting a restore it cannot prove.

**Agreement:** the code (route reads one table; monitor reads fingerprints), the record (ae042223 landed, readers
crashed until 3afb0aae) and the research (escape the pipe; fail closed) agree that a mis-shaped fault row must be
caught where it is written. They DISAGREE on one point: GFM renders the row without complaint, so the operator's view
of the file shows nothing wrong. That disagreement is the reason the check must be a machine's.

## LEFTOVERS

- The route reads only `open-items.md`. A mis-shaped row committed to `retired-items.md` or
  `cost-and-paper-build-order.md` is paged P2 by the monitor and not refused. No row logged: no such row exists today
  (measured above), and those registers' writers are the fold's retirement acts.

### Break test F46-REGISTER-SHAPE-UNWATCHED#1
- attack the check's own claim :: `tests/test_cl1496_fault_log_row_shape.py::test_plant_a_table_site_dropped_by_the_commit_is_refused_and_one_already_absent_is_not` (the new read cannot pass a dropped table by finding nothing) and `::test_a_declared_mis_shaped_row_is_a_known_reading_not_new_damage` (a declared id is SOUND, the same row under an undeclared id is MISSHAPED)
- include files I did not write :: the live vault's four site registers through `py -3.14 tools/register_shape.py` (all SOUND), and the vault's own commit ae042223 through `::test_replay_ae042223_is_refused_and_named`
- vary the world size :: synthetic registers of one to three rows per table in the test file, against the live 4 MB `open-items.md` (`violations` 1.60 s, `regressions` 4.53 s, nothing new), and 300 committed versions of the live register (1 of 300 flagged: ae042223, the incident)
- try the obvious fix and show it is wrong :: two obvious fixes. (1) Report every `shape_ok` False row: the focused run of the first draft FAILED `tests/test_f46_register_shape.py::test_the_live_registers_read_sound` on retired-items' five declared rows, which re-opens CL-161 (`adaptive_apex/governance/id_registry.py` MISSHAPED_ROWS). (2) Refuse at the route on `register_shape.diagnose` not SOUND: it refuses for any inherited condition (no census) and costs 4.13 s more per side.
- run it where I did not write the tests :: `tests/test_f46_register_shape.py`, `tests/test_cl1009_register_schema_route.py`, `tests/test_cl788_fault_rows_and_loss_page.py`, `tests/test_cl432_f46_bases_pin.py`, `tests/test_register_schema_conformance.py` and the CL-1223 tests: 78 passed, 1 skipped, 2 failed on the first draft (the two named above); built: `py -3.14 tools/suite_time.py focused` over the 5 changed paths (46 files, loop and store-write census added): focused 876 collected, 875 passed, 1 skipped; live lane 3 collected, 3 passed (the two `test_f46_register_shape.py` live tests among them)
- reproduce on the unchanged code first :: 62616e1b: 13 of 17 FAILED (every plant), and its `register_shape.diagnose` reads ae042223 SOUND
- walk it on the AST, not on a string :: an `ast` walk of `adaptive_apex/`, `tools/` and `scripts/`: `_parse_table_site` is called 8 times in 4 files (`id_registry.py`, `register_schema.py`, `register_shape.py`, `scripts/mc_cl1223_settling_residual.py`); `build_index` 24 times in 19 files and `row_reads_open` 5 times in 2 files, the readers a mis-shaped row reaches
