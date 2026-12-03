# R-CL1038: the backup's removals cannot clear git's read-only objects

Session A15, worktree wt-A15, 2026-12-03. F104-NO-BACKUP, row CL-1038 (logged by A10, 2026-12-02).

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/backup.py` `remote_drill`, before cloning:
`if os.path.exists(dst): shutil.rmtree(dst)`. On Windows git writes its object files read-only, and
`shutil.rmtree` without an error handler raises on them.

1. Our own data: A10's measurement on the row (`PermissionError: [WinError 5] Access is denied:
   '...rehearsal\restore.git\objects\0b\806e17f3...'` from line 939, a second `store_archive.py remote-verify`
   on one scratch). Reproduced today (below).
2. The docstring: *"Clone the declared ref back from the declared URL ... into `scratch` as a bare
   repository"*. It promises a verdict (`RemoteDrillResult`); it says nothing of a scratch already used.
3. Provenance and scope: the nightly (`scripts/run_backup.py`) hands each run a fresh
   `tempfile.TemporaryDirectory`, so the nightly never reaches the branch. Scope of the defect: any caller
   that reuses a scratch.
4. Consumers: `scripts/run_backup.py` (nightly), `tools/store_archive.py remote-verify --scratch DIR`
   (operator rehearsal, CL-702).
5. The store: no nightly row shows the crash (the nightly path never reaches it).
6. The ledger: no ruling on how backup removes its own folders.

The claim survives. It is also WIDER than the row: `backup.py` removes folders at five sites, all with bare
`shutil.rmtree`, one of them with `ignore_errors=True`.

## Check what exists (S3)

`tools/capability_inventory.py --check rmtree` and a grep for `onexc=` / `S_IWRITE`:
`adaptive_apex/governance/scratch.py` `remove_tree` (CL-664, F161) is the estate's one removal that clears
the read-only bit and retries, never raises, and RETURNS what it could not remove. `vault_path._rmtree` and
a dozen gates carry private copies. Nothing new is built: backup calls `remove_tree`.

## Differential

- **G1, the row's reading:** one site (`remote_drill`) crashes on a reused scratch.
- **G2, the wider reading:** every removal in `backup` uses an rmtree that cannot clear read-only files, and
  the one that "handles" it (`prune`'s partials, `ignore_errors=True`) fails silently and still lists the
  partial as cleared.
Evidence that separates them: plant each site. Measured (below): all five sites fail on HEAD, so G2 holds.

## Gap (R3)

**Missing:** a removal in `backup` that clears git's read-only objects, and a VERDICT when a removal cannot
finish. **Today, in its absence:** `remote_drill` and `restore_drill` raise on a reused scratch instead of
returning a verdict; `copy_estate` raises on a killed partial holding read-only files; `prune` raises on an
old copy holding one, and with `ignore_errors=True` leaves a partial on disk while reporting it cleared.

**What the mechanism does that the check does not require.** The row asks only that a second
`remote_drill` on one scratch returns a verdict. The build also (a) covers the four sibling sites; (b) never
clones into leftovers: a clear that cannot finish is `ok=False` with the path named; (c) makes `prune` report
only what is gone and names the rest under `not_cleared`, which the nightly row now records.

## Classification

Not a HALT class: no money, venue, universe or compliance act; no amendment; no append-only rewrite; no
external send; no new number. It changes how the backup removes its OWN scratch and expired copies; what is
kept (`keep_set`, the newest verified copy) is untouched.

## Pre-mortem

Assume this failed in a month:
1. `remove_tree` removes something it should not. It removes exactly the path it is handed, as `rmtree`
   did; the paths are unchanged. Twin t2: a kept copy with a read-only file is untouched.
2. A clear that cannot finish (a file held open by an antivirus scan) now reads `ok=False` some night.
   That is the intended side: a verdict naming the path, not a crash and not a clone into leftovers.
3. `not_cleared` grows and nobody reads it. It is on the nightly row; the watcher does not grade it yet
   (stated limit below).

## Research (graded)

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | Python 3 documentation, `shutil`, "rmtree example" (primary, the library's own text) | full section | *"This example shows how to remove a directory tree on Windows where some of the files have their read-only bit set. It uses the onexc callback to clear the readonly bit and reattempt the remove."* | the remedy `scratch.remove_tree` already implements |
| A | Microsoft Win32 documentation, `DeleteFile` (primary) | full page | *"To delete a read-only file, first you must remove the read-only attribute."* | why bare `rmtree` raises on git's objects on Windows |
| B — **argues the other way** | Python `tempfile.TemporaryDirectory` (its cleanup resets permissions and retries; documentation and CPython source, no seller) | full section | the nightly's fresh temporary directory cleans itself up, so the nightly never reaches the bare `rmtree` | the defect does not touch the nightly; it touches reuse (rehearsals, re-runs) and `prune` |

No external source measures this estate's sites; that is our own measurement below.

## Reconciliation

- **Code:** five bare `shutil.rmtree` sites in `backup.py`; `scratch.remove_tree` exists and is used by the
  suite and gates.
- **Vault:** CL-1038 names one site; CL-664's row (F161) named *"`shutil.rmtree(..., ignore_errors=True)`,
  which on Windows leaves git's read-only object files and says nothing"* as an estate defect.
- **Research:** the library's own recipe clears the bit and retries.
**Where they disagree, and why.** The row is narrower than the code (an unbuilt intent: CL-664 built the
one removal and `backup` never adopted it). Decided on the code: all five sites.

## Own measurement (measured on this tree, 2026-12-03)

Derived from data: a synthetic repository in the scratchpad, `backup.remote_drill` run twice on one scratch
at c3e52660: run 1 `ok True`; run 2 `PermissionError [WinError 5] Access is denied: ...\scratch\t.git\...`.
Then `tests/test_cl1038_backup_readonly_clear.py` on HEAD: 7 plants FAILED, 2 twins passed. With the fix:
9 passed; `tests/test_backup.py`, `test_backup_store_restore.py`, `test_cl749_remote_restore_drill.py`,
`test_cl727_g4_acknowledged.py` and the new file: 78 passed.

## Simulation

**Simulation leg (planted run):** tests/test_cl1038_backup_readonly_clear.py (no figure, threshold or policy moves, drill step 13; no `mc_` gate is owed); the plants are
the proof, each site planted on the real code path with its twin.

**Agreement:** the code (five bare removals), the vault (CL-664 named the silent `ignore_errors` failure as
an estate defect; CL-1038 names one site) and the research (the library's own read-only recipe) agree that
every backup removal must clear read-only files and report what it could not remove. They disagree only on
scope (the row names one site of five); decided on the code and the plants.

## Limits

- `not_cleared` is recorded on the nightly row, not graded by `backup`'s watcher; an AMBER on it would be a
  new health question through the detector gate.
- The held-file plants (p3, p7) run on Windows only; the read-only plants run everywhere.
