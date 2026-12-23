# R-CL1563 — the readers outside the close read a cluster's fold note from the caller's tree, not the working line

Session A8, F238-WC-HEAD-DISAGREE hand #3, 2026-12-23. Row CL-1563 (vault 80e8e710, door lines 93ae9858).
Engineering, no ruling (the row: `needs_ruling: no`).

## Route (R4, in order; the claim with its FILE and QUOTE)

**Claim.** `adaptive_apex/governance/handoff_check.py` `noted_reader(repo=None)` -> `noted_rows(cluster, rows,
repo)` -> `FN.check(cluster, root=repo or REPO)`, and `adaptive_apex/governance/fold_note.py` `check`:
`p = note_path(cluster, root)` ... `parse(p.read_text(encoding="utf-8"))`. `REPO` is
`Path(__file__).resolve().parents[2]`, the tree the running code sits in. So the readers outside the close
(`tools/dispatch.py` `_noted`, `tools/close_queue.py` `_fold_noted`, `tools/assignments.py` board) read the fold
note FILE on the disk of whichever tree ran them.

1. **Our own data.** The 2026-12-23 instance, from the fault draft
   `research/data/R-CL1506/fault_noted_reader_tree.json`: F03's fold note marking 1506 DONE landed at 9b7441fc;
   amos-assistant's tree (HEAD d1709e87) read *"REOPENED: its close F03-20261222T235456Z-629 is QUEUED while
   CL-1506 is open"* and its first hand of F238 to A8 was refused; after `tools/worktree.py sync` the hand went
   through.
2. **The docstring.** `noted_reader`: *"For the readers outside the close that must read 'is this row open' as
   check R does"*; `dispatcher.open_rows_reader`: *"less the rows `noted(key, rows)` says its committed fold note
   disposes"*. The intent is the COMMITTED note; the code reads a working file.
3. **Provenance and its scope.** CL-1019 (F265) built `noted_reader` for the dispatcher and the stale reader. Its
   scope was the subtraction, not where the note is read; nothing there declares the caller's tree to be the record.
4. **Who consumes it.** `dispatcher.open_rows_reader` (the REOPENED reading, which refuses hands), the close
   runner's `stale_reader` / `_cancel_reading` (which cancels a queued close it reads stale), and `assignments.py`
   status and park. A wrong reading here refuses a hand or cancels a close.
5. **The store.** Measured below: 32 worktrees, 19 read F03 differently from the line.
6. **The ledger.** Addendum 1896 (F03 hand #11) records 1506 FIXED and the fold note at 9b7441fc. The record is
   right; the reading is wrong. **Answered at step 5**: the defect survives every step, and clause (a) holds: the
   line's committed note and a tree's working file are two owners that disagree, and that disagreement is the finding.

## Differential

- **G1 (the row): the readers outside the close read the caller's working file.** Separating evidence: the same
  code, the same moment, asked from 32 trees, gives 3 answers for F03 (`trees_read_alike_2026-12-23.txt`). The
  answer depends on the asking tree, not on the record.
- **G2: the main tree's working file is the record, and only worktrees are wrong.** Rejected: the main tree's
  working file can hold an uncommitted edit (plant `test_plant_an_uncommitted_edit_in_the_main_tree_is_not_the_record`),
  and a RELEASE (no `.git`, CL-244) carries its own frozen copy: `releases/current` (0ba5bb7) carries 58 fold
  notes against the line's 115 today. Reading "the live tree's file" fixes worktrees and leaves both of these.
- **G3: the assistant should sync before it reads.** Rejected as the fix: `sync` is a person's act and the close
  runner's stale reader runs in the submitter's tree with no sync step. A reader that is right only after a sync
  is the defect with a procedure around it.

G1 holds, with G2's two extra exposures folded into the gap.

## Gap (R3)

**Missing:** a reading of the fold notes AS COMMITTED AT THE WORKING LINE for the readers that judge the estate
(not a close's head). **Today, in its absence:** each reader reads the note file of the tree it runs in; a tree
behind the line reads landed folds as undone (phantom REOPENED, refused hands, a stale-cancel risk on a queued
close), and a release reads the notes frozen at its build.

**What the mechanism does that the check does not require:** it reads every note in ONE snapshot per reader at ONE
commit (two git processes for the whole board, both pinned to the tip `worktrees.working_line` returns), so the
reading is consistent across clusters within a pass; it resolves the live tree the same way every other §28.F
reader does (`live_root.live_root`, so a release answers for its live tree); and it RAISES when no line can be
read, so `open_rows_reader` names the unread note in `unread` (R4 clause b) instead of reading nothing silently.

## Classification (drill step 6)

No money, venue order, universe or compliance; no new number in a decision path; no append-only rewrite; no
external send; no §51 / §46.3 amendment. The close's own check R is unchanged: `noted_rows` without
`line_notes_read` reads the tree it is handed, because a close judges the head it was given. **Engineering.**
No provisional.

## Pre-mortem — "this was built and failed within a month: why?"

- **The main tree is detached** (a rescue checkout, a release build). `working_line` raises; the dispatcher names
  every fold note unread and reads rows open (the reading of before), the close runner's cancel path already
  treats a broken reader as disputed (`tests/test_cl1489_cancel_stale_reading.py`). Loud, not silent.
- **A session's own unlanded fold note** is not on the line, so its cluster reads its rows open from the
  dispatcher until it lands. That is the record: a fold that has not landed has not happened. The close's
  check R still reads the session's own tree.
- **A planted estate** (the health benchmark's estate copy with a private clone) has its own `.git` and its own
  line, so it reads its own planted notes. A tree under no git raises.
- **The cost moves.** Measured: per-cluster `git show` cost 467 ms a read on the loaded machine (151.7 s across
  325 clusters); the snapshot is one read per reader, 0.72 s for the whole board
  (`line_read_cost_2026-12-23.txt`). A reader is made fresh per register re-read, so a snapshot is as fresh as
  the register reading beside it.

## Measured on our stores (derived from data, live estate, read-only, 2026-12-23)

`research/data/R-CL1563/trees_read_alike.py` asks every worktree git lists (32) about F03 with rows
{1171, 1483, 1506}: the old reader (own file) and the line reader asked from that tree.
**Old: 19 of 32 trees read differently from the line** (4 read 1171, 1483 only; 15 older trees carry no F03
note and read nothing; 13 agree). **Line reader: all 32 read 1171, 1483, 1506.** Output:
`trees_read_alike_2026-12-23.txt` (a first run minutes earlier read 20 of 32: trees were syncing meanwhile).
Release exposure: `releases/current` (0ba5bb7) holds 58 fold notes, the line 115.

## Research, graded

| Grade | Source (what it sells) | Quote | Bears on |
|---|---|---|---|
| A | git-worktree(1), "DESCRIPTION" (primary documentation of the tool; sells nothing) | *"A git repository can support multiple working trees, allowing you to check out more than one branch at a time."* | each tree has its own working files: a file read is a per-tree reading by design |
| A | git-cat-file(1), `--batch` (primary documentation) | *"Print object information and contents for each object provided on stdin."* | the whole board's notes in one process, at one commit |
| D | our own measurement above | 19 of 32 trees disagree; 467 ms vs 0.72 s | exposure and cost |
| D | **Argues the other way:** check R's own design, `handoff_check.verify` (`noted_rows(cluster, set(live), repo)`) | a close reads the tree it is handed | for a CLOSE, the caller's tree is the right record, so the change must not reach check R; it does not (twin `test_twin_the_close_reads_the_tree_it_is_given`) |

Both git quotes were read in full from the installed documentation (`share/doc/git-doc/git-worktree.html`,
`git-cat-file.html`, Git for Windows), 2026-12-23. No literature figure is proposed, so nothing else was read
(addendum 1833: full text or NOT USED).

## Reconciliation

- **Code:** `noted_reader` reads the caller's working file.
- **Vault:** CL-1019's intent and the dispatcher's docstring say "committed fold note"; §28.F says the control
  records are *"one copy for every agent"* (`live_root.main_tree_of`'s quote).
- **Research:** git keeps working files per tree; the committed object is the one shared copy.

They disagree because of an **unbuilt intent**: CL-1019 said "committed" and read a file, which agreed with the
line only while every caller was the live tree. Worktrees (§28.F, 2026-10-28) made most callers something else.

## Simulation leg and agreement

No figure, threshold or policy moves: a reader is pointed at the record it already claimed to read. The planted
run and the 32-tree census stand in for a Monte Carlo.

**Simulation leg (planted run):** tests/test_cl1563_noted_reader_line.py

Plants on HEAD 5fe02409: 7 failed, 2 twins passed (`research/data/R-CL1563/plants_on_head_5fe02409.txt`).
After the fix 9 of 9 pass.

**Agreement:** All three legs agree the record is the committed note: the code's docstrings say so, §28.F says one
copy for every agent, and git says working files are per tree. They **disagree** only on check R, where the
caller's tree IS the record (a close judges its handed head), and the build keeps that reading. The census agrees:
one answer from every tree after the change, against three before.

## Break-test before adopting (drill step 14)

- **Reused holdout / hindsight labels / small N per cell:** no fitted figure; the census is every tree git lists.
- **Uncounted trials:** one design built (the per-cluster read), measured, and replaced by the snapshot for cost;
  both are named above.
- **Cost differences:** 0.72 s per reader for the whole board, against 467 ms per cluster before batching.
- **A settled ruling it re-opens:** none. CL-676 (RULED 1493bd2b) has the CLOSE count its committed note; check R
  still reads its handed tree. CL-1019 is extended to what its own docstring says.
- **An existing module it duplicates:** `worktrees.working_line` gives the line (reused, not restated);
  `live_root.live_root` resolves the live tree (reused). No existing reader of a file at the line's tip was found
  (`tools/capability_inventory.py --check "working line"`, 11 modules read; `promotion.py` reads one file at a
  named commit, not the line).

## Contract (drill step 11; `fix_loop.py take CL-1563` refused: "not a live row in the queue (state absent);
only the checker opens rows")

- **Goes quiet:** a REOPENED reading of a cluster whose rows the LINE's fold note disposes, from any tree.
- **Must not move:** check R's reading (`noted_rows` with a tree, `tests/test_cl676_close_counts_the_note.py`);
  the nightly's reading (`assignment_health`, passes its own root); the cancel path's handling of a broken reader
  (`tests/test_cl1489_cancel_stale_reading.py`).
- **By:** 2026-12-31, on the next hand that runs from a tree behind the line.
