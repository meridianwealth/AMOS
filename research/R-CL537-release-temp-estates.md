# R-CL537 — the release tool's temporary estates (F137, CL-537)

Session A3, worktree wt-A3, 2026-11-13. Hand: F137-RELEASE-TEMP-ESTATES, dispatched
2026-11-13 from batch B-2 (Hussain: "yes").

## 1. Route (R4)

**Claim (the row):** *"`tools/release.py` makes its inventory and gate estate under a
`tempfile.mkdtemp` base (`amos-release-inventory-*`) and nothing removes it"*. The row
names the locus as `tools/release.py`: *"the file holds no `rmtree` of it"*.

1. **Our own data, measured 2026-11-13 at about 19:20Z** on
   `C:\Users\info\AppData\Local\Temp` (census script kept with the session):
   - **558 `amos-release-inventory-` folders.** 543 are readable, every one of them
     holding an `estate_copy`, and 15 cannot be read (made by the elevated tasks).
     Two copies sampled with `du` measured **2.5 GB and 2.1 GB**.
   - **337 `amos-release-base-` folders:** 311 empty, 22 unreadable, and 4 holding a
     junction into ANOTHER inventory folder.
   - **25 `amos-replay-` folders.**
   - **New inventory folders per day, 11-06 to 11-13:** 35, 62, 44, 16, 105, 69, 38
     and 26. The row counted 147 on 11-04.
   - **C: had 661 GB free** (`df`, 83% used). The row recorded 2,994 GB free on 11-03.
2. **The failing thing's own docstring.** `_hermetic_release` says it makes *"An estate
   COPY ... so ten real loops can run one pass each"*. Neither it nor any caller says
   who removes the copy. `gate_copy.run`'s docstring is the one that does: *"The copy
   is removed after, junctions first"*.
3. **Provenance and scope.** Python's `tempfile` documentation says *"The user of
   mkdtemp() is responsible for deleting the temporary directory"*, so the duty lies
   with each caller.
4. **Who consumes it.** The callers, read one by one:
   - `handoff_check.run_fold_gates`, both sides of every close;
   - `handoff_check.attribute_fold_gates`;
   - `tools/release.py`'s `_gate_body`, `_twin_identity`, `_compared_suite`,
     `replay_against_current` and `cmd_inventory --hermetic`;
   - `tools/promote.py`'s `build_record`.

   None of them removes its copy. `gate_copy.run` is the one that does.
5. **The store.** The folders themselves (step 1).
   - Every readable inventory folder's junctions point inside itself. 902 junctions
     were read, and the census tool reads them back with the `\\?\` prefix.
   - A compared-suite base links into the twin's inventory copy, which is a sibling
     folder, not its own.
6. **The ledger.** Addendum 1074 logged the row. The F119 close's LEFTOVERS line says
   *"the close's own estate copies are still left in the temp folder, while this tool
   removes its own — CL-537"*. CL-664 (F161, the same day) gave gates and the suite an
   owned scratch root. That root does NOT reach these copies, because the PARENT makes
   them before any gate starts.

**Outcome: LIVE, larger than the row, and urgent.** The copies grow by about 90 to
240 GB a day on the disk the live stores share.

## 2. Differential

- **(A) The callers never remove** (the row's reading). Separated by reading each
  caller (step 4): no `rmtree`, no `remove_copy`, no scope.
- **(B) Removal is attempted and fails silently**, as in F161's mechanism (B), where
  read-only git objects defeated `rmtree(ignore_errors=True)`. Ruled out for these
  folders: a sampled leftover holds a WHOLE estate copy (2.1 to 2.5 GB), not a
  residue of read-only objects.
- **(C) Removal is not attempted because it is dangerous.** A copy holds junctions, and
  R-GIT-4 E6 measured git deleting through a junction. Read: nobody tried, and
  Python 3.14's `shutil.rmtree` does not follow a junction (measured, section 9). The
  danger is real only for a removal that walks into links, and the build guards it.
- **(D) A killed run.** Even a caller with a `finally` loses its copy when the process
  is killed (a close timed out, a session cleared). Nothing collects such a copy later.
  This is part of the gap: a `finally` alone does not close it.

## 3. Gap (R3)

**Missing:** an owner for each release estate (made with its owner recorded); a removal
at the end of the run that made it, junctions first, that refuses to cross a junction
out of the family and reports what it cannot remove; and a sweep that collects a copy
whose owner is dead.

**Today:** every caller except `gate_copy.run` leaves its copy. A killed run's copy is
never collected. Nothing counts them.

**What the mechanism does that the check does not require:**
- It collects a KILLED run's copy at the next make, not only a finished run's.
- It refuses a removal across a junction that leaves the family, where a plain delete
  would take whatever the link reached if the walker followed it.
- It makes every new maker answerable: a test fails when a function makes a release
  estate without a scope that removes it.

## 4. Classification

The build itself touches no money, venue order, universe or compliance; makes no §51 or
§46.3 amendment; rewrites nothing append-only; sends nothing outside; and puts no number
in a decision path.

**One act sits outside the build:** removing the folders that already exist, which this
run did not make. It was ASKED of Hussain through amos-assistant on 2026-11-13, and he
answered *"okay do it"*, with these constraints relayed:
- only folders older than 24 h with no live owner;
- unreadable folders are left alone and counted;
- junctions are re-checked at removal time, and any folder whose junction points
  outside its own folder is skipped;
- a dry-run listing comes first and is kept as a record.

The record is `artifacts/cl537_estate_cleanup/`.

## 5. Pre-mortem

"It failed in a month: why?"
- **(i) A sweep removed a copy a running close was reading.** Liveness was guessed.
  Hence a copy is swept only when `loop_record.process_alive` (pid AND create time)
  says DEFINITELY dead; unknown keeps it. Plant: `--plant-sweep-live`.
- **(ii) A removal deleted live data through a junction.** Hence links are unlinked
  first (the link only), only when each points inside the folder or a sibling of the
  family, and the rest is removed only once no link is left. Plant:
  `--plant-follow-junctions`.
- **(iii) A new caller of `_hermetic_release` arrived without a scope.** Hence the
  census test `test_every_maker_of_a_release_estate_has_a_scope_that_removes_it`.
- **(iv) A gate read its copy after the scope closed.** Each scope encloses every read
  of its copy:
  - the close: the gates and their recorder;
  - promote: the attribution's `_modules_of(root)`, which is why the scope is around
    `build_record` and not inside it;
  - the release gate: `gate()` ends after the suite and the gates.
- **(v) Debugging needs the copy.** `promote --keep` still keeps it, and
  `collected(keep=True)` is the seam.

## 6. Pre-registration of the gate

Written with the gate's docstring, before its recorded run; only a 2-world smoke run
preceded it. Each world has a fresh fake temp folder and a fake live store, and runs
k ~ U{2..6} close-like runs.
- **Each run** is a REAL child process running the shipped `_hermetic_release` inside
  `estate_copies.collected`, with the copy and export made small.
- **Per run:** probability 0.5 of a read-only file; 0.4 of a compared-suite base linked
  into the run's own copy; 0.3 that the run is killed inside the scope (never the last
  run).
- **Per world:** probability 0.5 of a legacy folder (no owner) linked onto the live
  store, and 0.3 of a live owner holding a copy.

Invariants:
- **I1** no finished run's copy is left;
- **I2** a killed run's copy is gone after a later run;
- **I3** a live owner's copy survives;
- **I4** a legacy folder is untouched;
- **I5** the live store is whole.

Plants, each must read RED:
- `--plant-no-scope` (I1);
- `--plant-no-owner` (I2);
- `--plant-sweep-live` (I3);
- `--plant-follow-junctions` (I5 or I4).

Seeds: 20261113, 537 and 11 fixed, plus a fresh one, 10 worlds each. Decision: adopt
iff I1 to I5 hold everywhere and every plant fires.

## 7. Research (graded; quotes read from the primary pages)

| Grade | Source | What it says | What it does to the build |
|---|---|---|---|
| A | Python `tempfile` documentation, `mkdtemp` | *"The user of mkdtemp() is responsible for deleting the temporary directory and its contents when done with it."* | The duty is the caller's. The build gives each caller a scope, rather than leaving it to a later cleaner. |
| A | Python `tempfile` documentation, `TemporaryDirectory` | *"On completion of the context or destruction of the temporary directory object, the newly created temporary directory and all its contents are removed from the filesystem."* | The context-manager shape. `collected()` is that shape, extended to every folder made inside the block, across nested calls. |
| A | Python `shutil` documentation, `rmtree` | *"Changed in version 3.8: On Windows, will no longer delete the contents of a directory junction before removing the junction."* | The stdlib does not follow junctions. Measured on this machine's 3.14.3 (section 9). The build still unlinks first, so safety does not rest on one interpreter version. |
| D | **The other way:** R-GIT-4 E6 (this estate's measurement) | `git worktree remove` deleted the store behind a junction, forced or not. | Some deleters DO walk into junctions. Hence unlink-first, the family boundary, and the `--plant-follow-junctions` plant. It is why the row says *"removal must take the estate's care with junctions rather than a plain recursive delete"*. |
| D | **The other way:** a kept copy is evidence | `gate_copy.run --keep` and `promote --keep` exist because a copy is read after a failure. | The keep paths are preserved. Removal is the default, not the only option. |

## 8. Reconciliation

- **Code** (what runs): one maker in eight removed its copy.
- **Vault** (what was ruled): the row; §28.F(iv)'s junction care; F161's stance that
  old scratch is removed only on Hussain's word.
- **Research** (what is known): the caller owns the folder, and a context manager is the
  documented shape.

They agree. The code's gap is an unbuilt intent: `gate_copy`'s removal, built for one
caller on 2026-11-10, was never extended to the others.

## 9. Measured on this tree (stores named)

The census of step 1, on the system temp folder of this account, 2026-11-13. The row's
size scan had not finished in 300 s, so the size comes from two sampled copies.

`shutil.rmtree` over a folder holding a junction on Python 3.14.3 was **measured** in
the session's scratchpad: the base was removed and the junction's target file survived.

The legacy clean-up's own figures (removed, skipped by reason, GB freed) are in
`artifacts/cl537_estate_cleanup/` and the addendum.

## 10. Simulation

`scripts/mc_cl537_release_temp_estates.py`, pre-registered in section 6. **GREEN on
seeds 20261113, 537, 11 and the fresh 1113, 10 worlds each, I1 to I5.** The record is
`artifacts/mc_cl537_release_temp_estates/gate_seeds_20261113_537_11_1113.json`.

Each plant read RED on its invariant:
- `--plant-no-scope`: I1;
- `--plant-no-owner`: I2;
- `--plant-sweep-live`: I3;
- `--plant-follow-junctions`: I5/I4.

The first `--plant-sweep-live` run read NOT FIRED. That was a defect of the plant: it
patched `_alive`, which `sweep` binds as a keyword default. It was corrected to patch
the bound default, and then read RED.

**Scenarios the research covered, checked against the gate:**
- the context-manager end (I1);
- a killed process (I2);
- a junction walker (I5);
- read-only files (worlds with probability 0.5).

## 11. Break test (step 14)

- **Reused holdout / hindsight labels / small N per cell:** none; no figure is fitted.
- **Uncounted trials:** the smoke run and the corrected plant are both stated above.
- **Cost differences:** none in money. Each removal costs the time of a junction walk
  over the copy, paid at the end of a run that already took minutes.
- **A settled ruling it re-opens:** none.
  - F161's stance (old folders only on Hussain's word) is kept, and his word was asked
    for and given.
  - `gate_copy.remove_copy`'s contract (refuse a link outside its copy) is kept: it now
    calls `estate_copies.remove` in its strictest form, and its tests are unchanged.
- **An existing module it duplicates:** it reuses rather than duplicates.
  - `scratch.make_root` (the owner record), `scratch.owner` and `scratch.remove_tree`
    (read-only-safe removal, never silent);
  - `loop_record.process_alive`;
  - `worktrees.links_in`.

  `gate_copy.remove_copy` now delegates. One removal remains.

**Agreement:** the A sources (the caller owns the folder; a context manager is the
shape), the measurement (558 copies, 2.1 to 2.5 GB each, none removed by any caller but
one) and the simulation (I1 to I5 GREEN, four plants RED) agree. Where they DISAGREE is
the junction risk. The stdlib does not follow junctions, but this estate measured a
deleter that does (R-GIT-4 E6). The build takes the stricter side: unlink first, a
family boundary, and a plant that proves a following deleter would be caught.
