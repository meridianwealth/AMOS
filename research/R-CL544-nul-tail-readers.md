# R-CL544 — a hard stop's NUL tail no longer stops a standing loop (F98, CL-544)

Session A7, worktree wt-A7, 2026-11-11. Handed by Hussain at A7's terminal, recorded by amos-assistant.

## Route (R4, the defect claim with its file and quote)

**Claim.** A hard machine stop leaves NUL bytes at the end of an append-only store, and every reader that parses each line dies on it.
- `adaptive_apex/research/trial_registry.py` `read`: `row = json.loads(line)`, with no guard.
- `scripts/loop_background.py` `progress_done`: `done.add(json.loads(line)["cell"])`.

Step 1, our own data, answered it. The ledger (addendum 1069 and its two dated notes) records two stops, on 2026-11-04 and 2026-11-05. After each, the creation loop raised `JSONDecodeError: Expecting value: line 1 column 1 (char 0)` at every scheduled start until a person cut the tail by hand: about 22 hours the second time. Step 2, the readers' own docstrings, say nothing about damage. Step 3, provenance: the write census (`adaptive_apex/governance/store_write_census.py`) says of itself *"A single-write append is kill-safe but not power-loss-safe (a crash can leave a torn tail; research note E3)"*. That is the declared limit whose READ half nobody built. By clause (c), a declared gap explains why no measurement exists, never the value, so the claim SURVIVES.

## Differential

1. **The readers are the gap.** They parse unguarded. Evidence for: the traceback ends at `json.loads(line)` in each, and the plants below raise exactly that error on the pre-fold code.
2. **The writer is the gap:** the appends should be durable, so no NUL run could exist. Evidence against: the residue is the file system's (NTFS zero-fills from the valid data length after a crash; OSR 2015). Making every append durable means an fsync per row, on loops that append hundreds of thousands of rows. That trades throughput for something a reader handles for free, and it still leaves every row ALREADY damaged unreadable.
3. **The startup is the gap:** the loop should cut the tail itself before it reads. Evidence against: cutting rewrites an append-only store, a HALT class (drill step 6, append-only rewrite). Hussain gave his word per instance twice and declined standing leave (addendum 1069, notes of 2026-11-06).

Separated by: (1) needs no write and no ruling, removes the outage, and keeps the cut a person's act; (2) and (3) each fail one of those. Building (1) does not preclude (2).

## Gap (R3)

**Missing:** a reading of a row store as a crash leaves it, used by every standing loop, and a census that keeps it so. **Today, in its absence:** the first NUL raises, the manager restarts the loop, it raises again within seconds, and the loop does no work until a person cuts the store. A4's CL-556 built a tolerant reader for the nightly's GROUNDED step only (`record_resolvers.read_rows`). That reader drops a whole line that starts with NULs, so it would also drop the row a restarted loop appends straight onto the NUL run.

**What the mechanism does that the check does not require.**
- It keeps the glued row.
- It reads 52 sites across 37 files (the census measured 56 sites in all), not the 3 the row names.
- It names every unreadable piece on the loop's stderr.
- A census pinned by a test catches the next unguarded reader.

## Classification

No money path is moved. No venue order, universe, compliance or §51/§46.3 amendment. It writes nothing, so it rewrites no append-only store and sends nothing externally. No NEW NUMBER enters a decision path. One judgement is involved: rows the residue destroyed are already gone, and the loop now runs past them where before it stopped. That reads the data honestly and is not a ruling, because the manual cut Hussain approved twice loses the same rows. The cut stays a person's act.

## Pre-mortem — "this fix failed in a month: why?"

1. A NEW reader is added unguarded. The census test fails on it, by name.
2. A reader is guarded but SILENT, and a lost row goes unnoticed. The nightly `row_integrity` names every unparsable line in every `data/` store every night, and `rows()` writes one stderr line per damage.
3. Splitting on NUL fabricates a row. This is ruled out on 4,800 drawn worlds. The richer "scan for an object at every brace" design DID fabricate rows and was rejected (Simulation).
4. A lost progress row makes the loop re-run a cell, which is a second look at a holdout. The manual cut does exactly the same, and the trial pool counts the second look. See Break-test.
5. The residue sits in the store forever and `row_integrity` reads it nightly. That is intended: the cut is a person's act, and the nightly is what keeps it in view.

## Research, graded

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | Pillai et al., "All File Systems Are Not Created Equal", OSDI 2014 (peer-reviewed; six file systems and eleven applications, 60 vulnerabilities), §2, §4 | "it would be possible for the size of the file to be updated without the new data reflected to disk; in this case, the files could contain garbage" (size-atomicity). LevelDB's recovery "does not properly handle this situation". "Filling the appended portion with zeros instead of garbage still causes failure" | Decides: a reader of an append-only log must expect a damaged tail, and zeros are not a safe special case unless the reader handles them |
| B | OSR, *Maintaining Valid Data Length* and *Logical and Physical File Sizes*, The NT Insider 2015 (practitioner; OSR sells Windows file-system driver consulting and training) | On NTFS the valid data length is journaled separately from end of file, and "with a journaling technique the file blocks are zeroed from VDL to EOF after a crash" | Shapes the damage model: on this platform the residue is ZEROS from a byte to the end of the file, as measured here 7 of 7 times |
| B | Chen, *The Old New Thing*, "Why does SetFileValidData…", 2015 (Microsoft, which sells Windows) | Extending a file does not write zeros at once. NTFS zero-fills lazily and never shows other data | Agrees with OSR; the same model |
| B | LevelDB `doc/log_format.md` (Google; open source, nothing sold for it) | A zeroed region is reported and skipped, and the reader resyncs at the next record boundary | Shapes the reader: skip the damage, report it, resync at the next record. Here the record boundary is the newline, or the end of a NUL run |
| B | RFC 8259 §7 (IETF standards track; nothing sold) | Control characters in a JSON string MUST be escaped | Decides the split is safe: a raw NUL is never inside a row, so splitting on NUL runs never cuts one. Python's `json.dumps` writes `\u0000`; pinned in the tests |
| B | RFC 9413 §4.2, §5.1 (IETF informational, 2023; nothing sold) — **the source that argues the other way** | "Tolerating unexpected input instead conceals problems"; virtuous intolerance gives the producer's implementer feedback | Shapes the limit: tolerate ONLY by naming. Its feedback channel exists here (nightly `row_integrity`), and the producer is the file system after a crash, which no intolerance can fix |
| C | "Just fsync every append" folklore | Prevention at the writer | Not leaned on. It costs a disk flush per row and repairs nothing already damaged (Differential 2) |
| E | The rate of hard stops on this machine and how many rows each costs | Worth pre-registering: count `jsonl_rows` stderr lines and `row_integrity` NUL findings per quarter | Recorded, not decided on |

## Reconciliation (code, vault, research)

- **Code.** `order_event_log.read` and `outbox.read_with_torn` already read a torn tail as an event. A4's `record_resolvers.read_rows` reads a NUL line for the nightly. The loops' own readers did neither.
- **Vault.** The CL-544 row says *"Filesystems may zero-fill the end of a file extended before a crash, so a torn tail on these stores is an expected event and not a corruption"*.
- **Research.** Pillai, OSR and Chen say the same, with the mechanism.

All three agree on the WHAT. They disagreed on the WHERE. The code had built tolerance store by store, so three stores had it and fifty-two read sites did not. That is an unbuilt intent (the write census's declared limit E3), not a stale document. CL-556's reader is the second disagreement: by the research (the row after the zeros is valid), dropping the whole NUL line is wrong. Its own plant set never appended after the NULs, so it could not see this. The reconciled picture: one reader, shared, that resyncs at the end of the NUL run (LevelDB's rule) and names the damage (RFC 9413's condition).

## Own measurement (on this tree's stores)

Measured on this tree, 2026-11-11, read-only over `data/` (a scan for NUL bytes in every `.jsonl` and every kept tail):
- **Every live store is clean today.**
- **The seven kept tails** (`*.nul-tail-2026-11-04` and `*.nul-tail-2026-11-06`) are 455 to 6,720 bytes, all NUL from the first byte.
- **The six stores they came from:** the KC4 pool, two creation loop-state stores, the fetch memory, and two vintage ledgers.
- **Every recorded cut:** the byte before the first NUL was a newline, as the addendum 1069 notes record.

The census, derived from the code on this tree: 56 per-line `json.loads` sites in 41 files across the members of `LOOPS`, none guarded. Four parse things that are not lines of a store: three HTTP pages in `market_data.py`, and in-memory values in `benchmark.py`. So 52 sites in 37 files read stores unguarded, against the 3 the row names.

## Simulation

`scripts/mc_cl544_nul_tail_readers.py` runs the shipped `jsonl_rows.read_rows` over real files. There are three fixed seeds × 400 worlds plus a fresh seed. Each world draws a damage model:
- none;
- a NUL run at a row boundary (the measured case);
- NULs from mid-row to the end (Pillai's size-atomicity);
- an interior NUL run (Pillai's content-atomicity, as zeros);
- a torn tail;

then appends 0 to 3 rows after the restart. Rows carry braces, quotes, backslashes, escaped NULs and non-ASCII inside strings.

A sixth damage model, `garbled`, inserts a whole newline-ended line of non-JSON. No crash leaves that. I6 asks that the loops' `rows()` raise exactly there (and where a torn fragment was glued by a later append, the carried limit) and never on crash residue.

| Run | Verdict | Violations |
|---|---|---|
| as built, seeds 20261111, 544, 98 (1,200 worlds) | GREEN | none |
| as built, fresh seed 20261111111 (1,600 worlds) | GREEN | none |
| `--plant-raise` (the pre-fold loop readers) | RED | I1 in 1,005 worlds |
| `--plant-drop-line` (CL-556's first form) | RED | I3 246, I4 246: the glued row lost |
| `--plant-cut` (the manual cut, as a reader) | RED | I4 426, I3 351 |
| `--plant-scan` (the "recover more" design: find an object at every brace) | RED | **I2 162: rows that were never written** |
| `--plant-lenient` (`rows()` that never raises) | RED | I6 328: garbage skipped in silence |

Records: `artifacts/cl544_nul_tail_readers/mc_cl544_2026-11-11.json` and `artifacts/cl544_nul_tail_readers/mc_cl544_2026-11-11_fresh.json`.

**The strict rule was found by RUNNING the migration, not by reading.** A first form tolerated every unreadable line, and `tests/test_cl50_convention_circuit.py` `test_a_broken_pool_is_a_raised_row_and_is_retried` failed: CL-50 plants `not json` in the KC4 pool and rules the family-convention step RAISED on it. That is RFC 9413's intolerance, already ruled in this estate for a case a crash does not produce. So the reconciled reader splits the two. Crash residue (NUL runs, fragments they cut, a torn last line) is read past and named. A whole newline-ended line of non-JSON still raises from `rows()`, as `json.loads` did. `read_rows`, used by the nightly, names it and never raises (CL-556's rule).

The last row is the double-down that failed. It was tried as an improvement on the literature: recover the row glued after a TORN (non-NUL) fragment as well. It fabricates nested objects out of fragments, so it is dropped. The carried limit is counted, not hidden: a torn tail followed by an append loses the first new row (`torn_glue_losses`, 120 of 1,200 worlds). On this platform the measured residue is NUL, 7 of 7, which the split recovers. A torn non-NUL fragment needs a killed multi-call append, which the write census keeps out of the loops.

Scenario coverage against the research: Pillai's size- and content-atomicity cases are both drawn. Block-atomicity (a whole block of garbage) is the interior run. LevelDB's resync-after-zeros is the glued-row case. No scenario the sources describe is missing; reordering across files is out of scope (one store per reader).

## Break-test before adopting (the seven items)

1. **Reused holdout.** Possible, and unchanged by this fold. A cell whose progress row was destroyed is re-run, which is a second look at its holdout, but the manual cut Hussain approved twice does exactly the same, and the KC4 pool counts the second look. Nothing here makes it more likely; it makes it sooner.
2. **Hindsight labels.** None.
3. **Small N per cell.** None; no statistic.
4. **Uncounted trials.** None added. A trial whose pool row was destroyed is uncounted under this reader and under the cut alike, and it is named on stderr and nightly.
5. **Cost differences.** None.
6. **A settled ruling it re-opens.** None. The per-instance cut rulings stand, and the cut is still a person's. Standing leave to cut was NOT given, and this does not take it: it writes nothing.
7. **An existing module it duplicates.** It would have, so it doesn't: `record_resolvers.read_rows` now IS `jsonl_rows.read_rows`. `row_integrity.scan_store` counts for the nightly and returns no rows (the same reason CL-556 gave). `order_event_log.read` keeps its own checksummed reader, because its rows carry a checksum this reader does not know.

**Agreement:** code, vault and research agree that a damaged tail is an expected event and must be read, not died on. They disagreed only on where tolerance lived and on the glued row. The simulation sides with the research on both. The one place the three sources do NOT settle the question, recovering past a torn non-NUL fragment, was measured and refused.

## Leftovers

Recorded in the addendum's LEFTOVERS block.
