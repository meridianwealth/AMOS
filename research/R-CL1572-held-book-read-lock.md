# R-CL1572: the CL-1442 break reading took the writer's lock on a research read

Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-23. Found from amos-assistant's
relay: closes F236 -633, F184 -388 and F239 -389 read
`tests/test_f70_data_acts.py::test_the_presample_rejudge_runs_the_loops_judge_counted_and_writes_where_it_writes`
RED "at HEAD and in the live tree" with
`AssertionError: {'allowed': 217, 'bytecode': 0, 'coordinated': 0, 'hermetic': False, ...}`.

## Route (R4)

The claim: the presample rejudge's run writes outside its own root in the live
tree. File and quote: `tests/test_f70_data_acts.py:359`,
`assert fenced["refused"] == [] and fenced["unmediated"] == [], fenced`, with
its docstring's claim "every store in tmp".

1. Our own data: run in the live tree at d005f975 (PYTHONDONTWRITEBYTECODE,
   basetemp in the job scratchpad): FAILS. The fence's record, grouped:
   98 x `('os.mkdir', ...\data\cache)` and 98 x
   `('open', ...\data\cache\splits\<sym>_splits.csv.rwlock)` (DPLM_LSE 5,
   CHRW_US 4, MCK_US 4, PSO_US 4, AAPL_US 4, AVGO_US 4, COST_US 4, ...).
   The same test in wt-A7 at a4133410: 1 passed. The sealed lane record at
   a4133410 (`data/governance/test_durations.jsonl`, lane hermetic): passed.
2. The failing thing's own docstring: `write_fence` CL-233, "A harness that
   reads the LIVE market cache through `locked_append.pair_lock` makes two
   writes the default refuses: it opens the cache file's `.rwlock` sidecar in
   `a+b` mode ... and calls `os.mkdir` on the cache folder". The strict
   default is the test's own choice; the writes are the pair lock's.
3. Provenance: the stack, captured by an `open` spy in the live tree:
   `loop_background._held_book` -> `held_book.load_research_series` ->
   `adjusted_source.resolve` -> `_read_breaks` ->
   `split_records.adjusted_break_reading` -> `_ratio_records` ->
   `market_data._read_cached` -> `locked_append.pair_lock`
   `open(...CHRW_US_splits.csv.rwlock, "a+b")`. `_ratio_records` and
   `_session_closes` were added by c02ff031 (F70 / CL-1442, this session).
4. Who consumes: the held book (every judged survivor's g4 figure); the read
   is research, not a writer of the cache.
5. Not reached. 6. Not reached. 7. Not reached.

Answered at step 3: the locked read is mine (CL-1442). The CL-1114 switch
(043a5621) is NOT the cause: the red reproduces at 322584e6, which predates
it; the S9 re-plant f6266ddf touched only `scripts/mc_f70_data_acts.py`.

## Differential (FIX_DRILL step 4)

- G1 (chosen): CL-1442's two new readers use the writer-side locked door
  where the rest of the same read path reads share-delete and lock-free.
  Evidence: `adjusted_source._rows` opens the daily plainly;
  `adjusted_source._read_sidecar` reads "share-delete, as every cache reader
  (CL-351)"; `split_records._kept_vintages` (same CL-1442 build) reads with
  `read_shared_text`. Only `_ratio_records` and `_session_closes` lock.
- G2 (rejected): the test is too strict and should arm `coordination=True`.
  Rejected: that changes the check to accommodate the build (R3), and the
  test's claim ("every store in tmp", CL-566) is a ruled owner's claim. Also
  the lock buys nothing here: no writer of this path's files is in the read.
- G3 (rejected): the live cache is missing something the worktree has.
  Rejected by the stack: the worktree passes because it has NO
  `data/cache/splits`, so `_ratio_records` returns [] before reading.

## Gap (FIX_DRILL step 5, R3)

Missing: a lock-free read of the split records and intraday session closes
for the CL-1442 break reading. Today: every held-book series read opens a
`.rwlock` sidecar beside the live split file and makes the cache folder, a
write on a research read; any harness that arms the strict fence over the
live tree reads non-hermetic, and no worktree build sees it.

## Classification (FIX_DRILL step 6)

No money, venue order, universe, compliance, amendment, append-only rewrite,
external send or new number. A read's mechanism changes; every value read is
unchanged (measured below). Within the delegation interval.

## Pre-mortem (FIX_DRILL step 7)

Assume it failed in a month: (a) a torn read during a split-file publish
drops a record, so one series is served whole for one read: bounded, it is
exactly pre-CL-1442 behaviour, and `cut_adjusted` never raises; (b)
`read_shared_text` does not finish a pending publish as `_read_cached` does,
so a read lands on the older committed file: the newer record arrives at the
next read; (c) a census of cache readers pins `_read_cached` call sites:
checked, `tests/test_cache_pair_write.py` pins `market_data`'s own sites, not
`split_records`'s; the focused set runs the census tests.

## Research (FIX_DRILL step 8)

No external research: the question is internal (which reader this estate's
read path uses). Sources are the estate's own rulings: CL-61 (writers and
readers of a cache PAIR lock), CL-351 (share-delete readers), CL-566 (the
presample rejudge writes only under its root). No literature was read or
leaned on (addendum 1833): the rows below are CARRIED from
`research/R-CL351-cache-pair-journal.md`, where they were graded, and were not
re-read for this note.

| Grade | Source | Quote (as carried in R-CL351) | Scope here |
|---|---|---|---|
| A | Microsoft, CreateFileW, `dwShareMode` (vendor documentation, normative), NOT USED: not re-read, carried from CL-351 | "If this flag is not specified, but the file or device has been opened for delete access, the function fails." | Why the estate's lock-free reader is `read_shared_text` (share-delete): it never blocks a publish's rename, so dropping the lock costs the writer nothing. |
| A | [MS-FSCC] 2.4 FileRenameInformationEx, FILE_RENAME_POSIX_SEMANTICS, NOT USED: not re-read, carried from CL-351 | "Existing handles to the replaced file continue to be valid. Any subsequent opens of the target name will open the renamed file" | A share-delete reader during a publish reads one whole file, old or new: the pre-mortem's (b). |
| **argues the other way: NO SOURCE READ** | CL-61's own measurement (`research/R-CL61-cache-pair-write.md`) | without the reader's lock, 283 of 3,617 reads were clean | That measures a CSV+sidecar PAIR rewritten in place. These two readers read no sidecar, and CL-351 replaced in-place rewrites with a publish, so the torn-pair case does not reach them; a torn single read is bounded (pre-mortem (a)). |

**Graded leg: none read in full** (the A rows are carried from CL-351, not re-read).

**Simulation leg (planted run):** tests/test_cl1572_held_book_read_writes_nothing.py

## Reconciliation (FIX_DRILL step 9)

Code: the read path is lock-free except my two readers. Vault/ruling: CL-61
locks the readers that need a consistent CSV+sidecar PAIR; these two readers
never read a sidecar. CL-566 rules the rejudge hermetic. Agree once the two
readers read share-delete; the disagreement was my build, not the rulings.

## Measured on this tree (FIX_DRILL step 10)

Derived from data: `research/cl1570/measure_live.py` over the live
`data/cache/splits` (826 files): the fixed `_ratio_records` equals a parse of
the same bytes on 826 of 826, 0 raised; `.rwlock` count 826 before and after
(the standing loops' own reads made them; this run made none).
`research/cl1570/measure_live.out.json`. The real failing test, run in the
live tree with the worktree's package first on `sys.path`
(`split_records` from wt-A7): 1 passed in 35.3s.

## Contract (FIX_DRILL step 11)

Quiet: the presample rejudge test in the live tree and the sealed lane.
Unmoved: every held-book reading (826 of 826 record sets identical). By the
next nightly promotion after landing.

## Plants (FIX_DRILL step 12)

`tests/test_cl1572_held_book_read_writes_nothing.py`:
`test_plant_the_break_reading_writes_no_lock_beside_the_cache` (RED on
798d098d: `PermissionError: write fence (CL-85): open outside the allowed
roots refused: ...plnt_us_splits.csv.rwlock`); twins
`test_twin_the_reading_is_the_locked_readers_reading` and
`test_twin_absent_files_read_as_before` (green on the fix).

## Simulation (FIX_DRILL step 13)

Not owed: no figure, threshold or policy moves; the readings are measured
identical on all 826 live files, which is the stronger leg here.

## Break-test before adopting (FIX_DRILL step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost
differences: none apply (no figure). A settled ruling it re-opens: none,
CL-61 locks pair readers and these read no pair. An existing module it
duplicates: none, it uses `durable_replace.read_shared_text`, the estate's one
share-delete reader.

## Triangulation (FIX_DRILL step 15)

**Agreement:** the three legs agree. Store: 826/826 identical readings, the
real test green against the live cache. Code: the read path's every other
reader is share-delete. Rulings: CL-566's hermetic claim now holds in the
live tree. Where they disagreed before (my two locked readers), the fix
brings the code to the rulings.

## Dated note, 2026-12-23 (same session): the fault's id is CL-1601

This note, its test file and the build commit 8f1e6847 carry CL-1572, the
door's PROVISIONAL id at the dry run ("id is provisional until --write takes
the lock"). The door issued **CL-1601** at `--write` (vault
`05-build/open-items.md`, row CL-1601). Every "CL-1572" above means CL-1601.
The file names are kept as committed; the code comments and the test's
docstring were corrected to CL-1601 in the same act.
