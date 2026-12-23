# R-CL1626 — the board reads "folded" from CL_DISPOSITION and Status only, never the committed fold note

Session A8, F238-WC-HEAD-DISAGREE hand #3, 2026-12-23. Row CL-1626 (vault 219e653c, door lines 5bc27906,
draft and evidence 78e16b30 under `research/data/R-FOLDREAD/`). Asked for by Hussain through amos-assistant:
"fix it so i can track progress". Owner eng, no ruling (the row's own `needs_ruling: no`).

## Route (R4, in order; the claim with its FILE and QUOTE)

The claim: `tools/fold_clusters.py` `open_rows` reads a row open when
`i.local not in CL_DISPOSITION or status_reads_open(i)` (its body at e01aabc9), so a row BUILT, fold-noted and
close-queued, whose Status cell reads FIXED, reads as open work to `open_rows`, `open_in`, `done_keys` and
`--status`.

1. **Our own data.** `research/data/R-FOLDREAD/count_1cde5c25.txt`: "to do 175 status-OPEN row 77
   disposition-only 98"; re-measured at e01aabc9: "to do 174 status-OPEN row 77 disposition-only 97"
   (`research/data/R-CL1626/count_before_e01aabc9.txt`). Did not answer it away: 97 clusters to do on no reading
   but the missing disposition line.
2. **The failing thing's own docstring.** `open_rows`: *"a disposition says a fold was RECORDED; the Status cell
   says whether the row is finished."* Written before CL-676 moved the builder's record of the fold into the fold
   note; the docstring names one record of the fold and there are now two.
3. **The provenance and its scope.** `adaptive_apex/governance/fold_runner.py` header: *"after a close is written
   CLOSED, the runner applies that cluster's note"*. So `CL_DISPOSITION` is the APPLIED fold, written only after
   the close; the note is the builder's record from the moment it lands. Scope of `CL_DISPOSITION` = closed and
   applied; scope of the question "is this open work" = built or not.
4. **Who consumes the value.** `adaptive_apex/governance/dispatcher.py` (`live_rows = fc.open_rows()`,
   `finished = fc.done_keys()`, and the CL-890 union `live_rows = set(live_rows) | set(copies.open_committed
   or ())`), `tools/close_queue.py`, `tools/fold_claim.py`, `tools/assignments.py`, the `--status` resume view,
   amos-assistant's sweeps. Check R (`handoff_check.verify`) already subtracts `noted_rows` for ONE cluster.
5. **The store that records what happened.** The 119 fold notes committed at the working line
   (`fold_note.line_notes`): 115 accepted by `fold_note.check`, 4 refused
   (`research/data/R-CL1626/notes_census.txt`).
6. **The ledger.** CL-676 RULED (ledger 1493bd2b, "the close runner folds a PASSED cluster"); CL-770 (a Status
   OPEN row is never folded); CL-1563 (addendum 1915: readers outside the close read the note committed at the
   working line). No ruling says the board must wait for the runner.

Answered at step 3 and 4: two owners of "is this row finished" disagree (R4 clause (a)): check R reads the note,
the board does not. The defect claim SURVIVES.

## Differential

- **(a) The board's reader is missing the note** (this row): predicts that every disposition-only cluster has an
  accepted note disposing its rows. Measured: after reading the accepted notes, disposition-only clusters 97 -> 0.
- **(b) The close runner's backlog** (folds not applied because closes queue ~110 deep): predicts the
  disposition-only set shrinks as closes run, with no reader change. True but not the gap: the runner applying
  the fold later does not make the board right NOW, and a red close never applies it. The runner is working as
  ruled (CL-676).
- **(c) Notes being written without the work done** (builders noting rows not built): predicts disposition-only
  rows with Status OPEN. Measured: none; every noted row the board now folds reads FIXED/not OPEN (by
  construction the reader requires it, CL-770 kept, plant `test_plant_a_noted_row_whose_status_reads_open_stays_open`).

(a) is the gap; (b) is the reason it showed; (c) is excluded by the rule.

## Gap (R3)

**Missing:** a board-wide reader of the committed fold notes in `tools/fold_clusters.py`, applied by the one rule
every derived view uses (`open_rows` and `_open_by_rule`).
**Today, in its absence:** every reader of the board (`--status`, `done_keys`, `open_in`, the dispatcher's board
pass, `register_copies`) counts 334 built-and-noted rows as open faults (598 read open, 264 truly open), and 97
clusters as "to do" that only wait for their close; check R reads the same clusters folded.
**What the mechanism does that the check does not require:** it reads the notes ONCE per view at the working
line (two git processes), judges each by the close's own `fold_note.check`, applies the same rule to both copies
of the register (so the CL-890 union cannot re-add the rows), names an unreadable line loudly instead of reading
every note as absent, and keeps a planted world planted (an explicit index reads no live notes).

## Classification (drill step 6)

Engineering. No money, venue order, universe or compliance act; no §51/§46.3 amendment; no append-only rewrite;
no external send; no new number in a decision path (a reading of existing records). The row says
`needs_ruling: no`. Not parked.

## Pre-mortem — "this was built and failed within a month: why?"

1. **A close comes back RED and its rows read folded.** The board reads them DONE while the close says
   NOT_CLOSED. Mitigation: the red route is the close queue's (`RED BACK` on the start lines, `close_queue
   status`), which this does not touch; check R already read these rows folded, so nothing new is hidden from
   the close. LIMIT, carried.
2. **The notes cannot be read** (detached main tree, git missing). Then nothing is subtracted, the rows read as
   before, and `--status` prints `!! the fold notes at the working line are UNREAD (...)`. Plant
   `test_plant_unread_notes_are_named_and_rows_read_as_before`.
3. **A re-handed cluster's old note is refused whole** ("CL-n is not a row of X's current hand"): 4 notes today
   (F140, F249, F272, F72). Their rows read as before (open unless in `CL_DISPOSITION`). The same rule as check
   R, deliberately: two readers, one rule. LIMIT, carried.
4. **Cost.** One `line_notes` read (two git processes) plus one `assignments.load` per view; `--status` measured
   ~6 s end to end, as before within noise (`research/data/R-CL1626/count_after_fix.txt` run: 5.97 s vs 4.57 s
   before, one extra reading outside a view in the measuring script).
5. **A caller hands `one_read` a LIVE-built index** (fault_intake's scorer, assignment_health's `_noted`,
   `noted_reader`): it is treated as planted and reads no notes. For those three the result is the reading of
   before (a scorer's surfaces; check-R paths that subtract `noted_rows` themselves). LIMIT, carried.

## Measured on our stores (derived from data, live estate, read-only, 2026-12-23)

Measured on this tree at e01aabc9 against the live register and the notes committed at the working line:

| Reading | Before (HEAD) | After (fix) |
|---|---|---|
| open faults (`open_rows`) | 598 | 264 |
| clusters DONE | 153 | 250 |
| clusters to do | 174 | 77 |
| to do with a Status-OPEN row | 77 | 77 |
| to do on a missing disposition alone | 97 | 0 |

Files: `research/data/R-CL1626/count_before_e01aabc9.txt`, `count_after_fix.txt`, `status_header_before.txt`,
`status_header_after.txt`, `notes_census.txt`. The 77 Status-OPEN clusters are unchanged: no row the register
calls OPEN moved.

## Research, graded

| Grade | Source (what it sells) | Quote | Bears on |
|---|---|---|---|
| A | git-cat-file(1), `--batch` (primary documentation; sells nothing) | *"Print object information and contents for each object provided on stdin."* | every note at one commit in one process (the reader reused from CL-1563) |
| D | our own measurement above | 598 -> 264 open; 97 -> 0 disposition-only | exposure, and that the reader explains the whole excess |
| D | **Argues the other way:** `fold_runner.py`'s own design, *"after a close is written CLOSED, the runner applies that cluster's note"* | the APPLIED fold waits for the close; a red close never folds | a row is not finally folded until the close; answered by reading the note only as check R does (the same `fold_note.check`), and leaving `CL_DISPOSITION`, the runner and the close untouched |

No literature figure is proposed, so nothing else was read (addendum 1833: full text or NOT USED). The git quote
is from the installed documentation, read in full for CL-1563 the same day.

## Reconciliation

- **Code:** check R subtracts the note (`noted_rows`); the board does not.
- **Vault/ledger:** CL-676 made the note the builder's record and the runner's input; CL-1563 made the committed
  note at the working line the one reading outside the close.
- **Research:** one object store, one commit: a reading at the line's tip is the same for every tree.

They disagree because of an **unbuilt intent**: CL-676 moved the record of the fold and moved check R with it,
but not the board module that derives open and done; the board kept reading the old record only.

## Simulation leg and agreement

No figure, threshold or policy moves: a reader is pointed at a record the close already reads. The planted run
and the live census stand in for a Monte Carlo.

**Simulation leg (planted run):** tests/test_cl1626_fold_note_read.py

Plants on HEAD e01aabc9: 8 failed, 1 twin passed (`research/data/R-CL1626/plants_on_head_e01aabc9.txt`). After
the fix 9 of 9 pass.

**Agreement:** All three legs agree the builder's committed note is the record of a fold until the runner applies
it, and that two readers of one fact must use one rule; the code disagreed only in the board module, the one place
CL-676 did not reach. Where they still differ: the runner's design says a fold is final only after the close; the
board now reads "built, awaiting close" as not-open work, and says how many rows rest on the note alone.

## Break-test before adopting (drill step 14)

- **Reused holdout / hindsight labels / small N / uncounted trials:** no statistic is fitted; n/a.
- **Cost differences:** none (no cost figure).
- **A settled ruling it re-opens:** CL-676 (runner folds after close) untouched; CL-770 kept (a Status OPEN row is
  never folded; plant); CL-1563 reused, not reopened.
- **An existing module it duplicates:** the git reader is MOVED from `handoff_check.line_notes` to
  `fold_note.line_notes` (body unchanged, `handoff_check.line_notes` returns it; plant
  `test_plant_handoff_check_line_notes_is_the_one_reader`), so there is one reader. `fold_note`, `live_root`,
  `worktrees` and `git_env` were already in the alerts and executor loops' import closure (measured
  2026-12-23 with `store_write_census.loop_reach`); `handoff_check` stays out (CL-731).
- **What broke and was fixed in the build:** the first `--status` line counted rows already in `CL_DISPOSITION`
  (339); it now counts rows folded by the note ALONE (334).

## Contract (drill step 11)

Quiet: the `--status` "to do" count stops carrying disposition-only clusters (97 -> 0 at e01aabc9).
Unmoved: the 77 clusters with a Status-OPEN row; check R and B verdicts; the close runner's folds.
By: the next nightly after the close of F238.
