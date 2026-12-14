# R-CL1452 — the estate copy survives a file a live writer renames away mid-walk

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1452, 2026-12-14. Built on
0d140b5d. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/benchmark.py` (0d140b5d)
`make_estate_copy`: `shutil.copytree(src, os.path.join(dest, d), ignore=_ignore)`, with no handling
of an error, over the LIVE code root and the LIVE stores. Close
`F190-20261120T113450Z-317` died in 3 runs; run 1 raised `shutil.Error` on
`data/loop_state/bg_data_gate.json.15780.tmp`, `[WinError 2] The system cannot find the file
specified` (`data/governance/close_runs/F190-20261120T113450Z-317-run1.txt`).

- Step 1, our own data: every close record under `data/governance/close_runs/` (285 files) was
  read for a copy that lost a file (`research/cl1452/measure_vanish.py`, output
  `measure_vanish_out.txt`). **10 vanished paths, 6 runs, 4 closes** (F178 -219, F38 -226,
  F190 -317, F48 -320), three kinds: `<name>.<pid>.tmp` 4, `.pending` 2,
  `tests/_handoff_head__*.py` 4. The last kind is in the CODE tree, not the stores: another
  close's temporary test file (amos-assistant relayed the same F48 finding on 2026-12-14).
- Step 2, the docstring: *"Code, config, specs and stores into dest. Reads live (the code root)
  and stores only."* Nothing about a writer. `_write_births`, in the same module, already says
  *"gone from the live tree since it was copied: no birth to carry"*: the module's own intent is
  that a file vanishing during the copy is ordinary.
- Step 3, provenance: `copytree` is the standard library's (section 6, source 1). It finishes
  every entry and then raises one `shutil.Error` listing each failure; nothing here read it.
- Step 4, the consumers: `tools/release.py` `_hermetic_release` (a close's gate attribution,
  `handoff_check.attribute_fold_gates`), `scripts/run_health_benchmark.py`,
  `scripts/fix_blast.py`, `scripts/run_aimed_plants.py`. On the release path the same race is in
  `tools/release.py` `_copy_artifacts` (an `os.walk`, then `stat` and `copy2` per file).

**Answered at step 1, with a correction to the row's reading.** The row names `.tmp` and asks
for `_ignore` to skip it. The measurement says a `.tmp` skip covers 4 of 10 paths and 3 of 6
dead runs; the `.pending` and `_handoff_head__` vanishes would still kill closes.

## 2. Differential

| Candidate | Evidence | Verdict |
|---|---|---|
| D1. `_ignore` lacks a transient-name skip (the row's reading) | covers 4 of 10 measured paths. Worse, residue is STATE the copy's checks read: `store_invariants`, `structure`, `stage_plants` and others grep for `.pending`/`.tmp` names (Grep, section 10), so a stable residue file must still be copied (guard test) | rejected as the gap; a name skip would also blind the copy to crash residue (F161, F274 are about exactly that) |
| D2. The copy treats ANY listed-then-vanished file as a fatal error | 10 of 10 measured paths are not-found on a listed entry. The real-writer E2E reproduces it (section 8) | **The reading.** |
| D3. The copy is not a snapshot, so it can also tear a file mid-append | true, and not this fault: no close record shows a torn read; an atomic writer never exposes a torn target. Recorded as out of scope (section 5, item 4) | not this gap |

## 3. Gap (R3)

**Missing:** a copy of a LIVE tree has no notion that a file it listed may be gone by the time
it copies it. **Today, in its absence:** one vanished file anywhere under a copied folder (stores
or code) raises `shutil.Error` after the whole walk, the hermetic release dies, the close run
dies with no verdict, and three such runs end the close DIED. More loops and more concurrent
closes make it more frequent.

**What the mechanism does that the check does not require.**
- It covers every vanish, in the code tree as well as the stores, and a folder removed after
  listing, not only the `.tmp` the row names.
- It judges a vanish at the failure itself (destination folder present, source not found), so a
  writer that brings the same `.tmp` name straight back (one pid, one file, rewritten in a loop)
  is still read as a vanish. The first build looked again afterwards and the E2E killed it
  1 in 10 (section 8).
- The copy DECLARES what it lost: `.estate_scope.json` gains `vanished`. Inside the scope it
  still reads as deleted, as the source had deleted it; nothing is marked or hidden.
- The release tool's own artifacts walk (`_copy_artifacts`), on the same path, gets the same
  rule.
- Any other failure, on a file that is still there, is raised as before (guard test, a real
  share-mode-0 hold).

## 4. Classification

No money, venue, universe or compliance. No §51 or §46.3 amendment. No external send. No
append-only record rewritten. **No new number.** Harness only: the copy a gate, a close or the
nightly benchmark runs in.

## 5. Pre-mortem: "it failed in a month — why?"

1. **It hid a real loss.** A vanish is only recorded when the destination folder exists and the
   source is not found, i.e. the source moved. A permission or sharing failure is a different
   error and is raised (guard). Every vanish is written into `vanished`, never dropped silently.
2. **A tracked code file vanished mid-walk.** Then the copy's private repository reads it as
   deleted, which is what the source tree held at that moment; `vanished` names it.
3. **Windows reports a vanish another way** (ERROR_PATH_NOT_FOUND, 3, for a folder removed under
   the walk). `_NOT_FOUND` takes Errno 2 and WinError 2 and 3; anything else is raised.
4. **The copy tears a file being appended.** Not this fault, not changed: no record shows it, and
   atomic writers never expose a torn target. A point-in-time copy would need a filesystem
   snapshot (VSS), which is a different build.
5. **The copy holds a source open and makes a WRITER fail** (Windows refuses a rename onto a file
   open without delete sharing). Not measured here; a candidate for the door if a loop records
   such a failure.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| A | 1 | Python docs, shutil. https://docs.python.org/3/library/shutil.html | copytree: "If exception(s) occur, an Error is raised with a list of reasons." shutil.Error: "Subclass of OSError collecting exceptions raised during a multi-file operation. For copytree(), the exception argument is a list of 3-tuples (srcname, dstname, exception)." | Why the copy finishes the walk and dies only at its end, and why a filter over the list is exact. |
| B | 2 | rsync(1), EXIT VALUES, rsync 3.0.6 (the rsync project, open source; nothing sold). https://linux.die.net/man/1/rsync | "24 Partial transfer due to vanished source files" | **The source arguing the other way, in part:** the standard copier of live trees does not treat a vanish as success either; it finishes the copy and reports it as partial. This build agrees on the first half (finish, do not die) and keeps the second by recording `vanished`, rather than returning a clean scope. |

Research on record, not repeated: `research/R-CL931-copy-scope.md` (the copy scope),
`research/R-CL993-benchmark-copied-a-worktree.md` (the stores root).

## 7. Reconciliation

- **The code** copies live trees with a copier that dies on any listed-then-gone file, while the
  same module's `_write_births` already tolerates exactly that.
- **The vault row** reads it as a `.tmp` naming gap and proposes a skip.
- **The research** (source 1) says copytree collects and raises at the end; (source 2) says a
  live-tree copier reports a vanish as partial, not fatal.

The row and the measurement disagree because of an **unmeasured scope**: the row was written
from F190's two runs, both `.tmp`. The code's gap is an **unbuilt intent**: `_write_births` was
written for a vanish, the copy itself never was.

## 8. Measured

Measured on this machine, 2026-12-14, Python 3.14, NTFS under `%TEMP%`.

- **M1** (`research/cl1452/measure_vanish_out.txt`): section 1, step 1.
- **E2E** (`research/cl1452/e2e_race.py`, `R24 = 1452`, fixed seed 1452 and fresh seed 9371):
  a real writer thread writes `hb.json.<pid>.tmp` and `os.replace`s it onto `hb.json` in 30
  folders while the copy walks 300 files; 10 trials per cell.
  - First build (judged a vanish by looking again, `e2e_race_out.txt`): HEAD behaviour died 4/10
    and 3/10; the build died 0/10 and **1/10**. The 1 is the reused `.tmp` name (section 3); it
    became the name-reuse plant.
  - Rebuilt (judged at the failure, `e2e_race_out2.txt`): HEAD behaviour died 4/10 and 5/10;
    the build died **0/10 and 0/10**.
  - Small N per cell, stated: 10. The deterministic plants carry the proof; the E2E shows the
    race is real on this filesystem and that the build survives it.

**Simulation leg (planted run):** tests/test_cl1452_estate_copy_tmp_race.py, and the E2E above.

## 9. Break-test

- Reused holdout, hindsight labels, uncounted trials: not statistical, N/A. Small N per cell:
  stated in section 8.
- Cost differences: none; one `try` per file.
- A settled ruling it re-opens: none. CL-931's scope keeps its rule that an absence inside the
  scope reads as deleted; `vanished` only names it.
- An existing module it duplicates: `capability_inventory.py --check "estate copy"` lists 15
  modules; none copies a live tree (`estate_copies.py` owns and sweeps the release's temporary
  estates, `gate_copy.py` runs a gate in one). A Grep for `shutil.copytree` across
  `adaptive_apex/`, `scripts/`, `tools/` finds one other live-tree walk only, `_copy_artifacts`,
  fixed here; `benchmark.py`'s second copytree copies an existing copy, not a live tree.

**Agreement:** our close records (10 vanishes, 6 runs), the code (a copier with no vanish path)
and the research (copytree raises at the end; rsync treats a vanish as partial, not fatal) agree
on D2. **Disagreement:** the vault row's `.tmp`-skip reading, set aside by M1 and by the residue
readers, and the first build's after-the-fact check, set aside by the E2E.

## 10. Proof

- `tests/test_cl1452_estate_copy_tmp_race.py`: 11 collected. On 0d140b5d (`plants_on_0d140b5d.txt`)
  the 5 vanish plants fail with `shutil.Error` and the release plant with FileNotFoundError; the
  twins and guards pass. The name-reuse plant fails on the first build. After the build, 11/11.
- With the copy's neighbours (`test_cl931_copy_scope`, `test_cl993_benchmark_live_stores`,
  `test_cl896_copy_baseline`, `test_cl537_release_temp_estates`, `test_f105_money_path_root`):
  71/71.
- Focused (`tools/suite_time.py focused --scanners --run`, `research/cl1452/focused_raw2.txt`):
  3,180 collected, 3,170 passed, 4 failed, 6 errors. Two failures are `test_f98_store_writes`: the
  store-write census keys its COPY declaration on the function and line, and the copy moved into
  `_vanish_tolerant_copy`; the declaration now follows it (same class, same reason). Re-run alone
  (`rerun_alone.txt`): 74 of 75 pass. The one left is `test_done_index` on CL-1346, A2's row in the
  live register marked BUILT today: PEER, not this build.
- Live lane: 4 collected, 4 passed.
