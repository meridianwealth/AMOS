# R-CL1074 — a live store under a Windows-reserved folder name never reached the evidence snapshot (F58 / CL-1074)

Session A4, worktree wt-A4, 2026-12-04. Found while measuring the evidence branch for CL-1072. Logged
through the door as CL-1074 into F58, which A4 owns. It is built in the same F58 hand.

## 1. Route (R4, in order; the step that answered)

**The claim, with its file and quote.** `adaptive_apex/governance/evidence_snapshot.py` `_take_once`, as it
stood at 890d20ab:

```
lines = [f"100644 {blob}\t{PREFIX}{rel}" ...]
_git(repo, "update-index", "--add", "--index-info", ...)
```

There was no check of what landed. `holds` read *"The manifest entry for `path` in snapshot `commit`"*: the
manifest only.

- Step 1 (our cached data): the evidence branch. The tip's MANIFEST lists 196 stores, and the tip tree lists
  195 paths (194 stores plus MANIFEST.json). The two missing are `data/aux/attempts.jsonl` and
  `data/aux/vintages.jsonl`. `git cat-file -t` on both manifest blobs fails. **Step 1 answered.**
- Step 2 (docstring): the module says each store sits *"at `live-stores/<its data/ path>`"*. That is
  contradicted by the tree. Clause (a): a contradiction between two owners IS the finding.
- Reproduced in a fresh scratch repo with git 2.53.0.windows.1: `update-index --add --index-info` printed
  *"Ignoring path live-stores/data/aux/a.jsonl"* and exited 0.

## 2. Check what exists (S3)

- `tools/capability_inventory.py --check "evidence snapshot"` finds no tree verification anywhere.
- `live_tree.evidence_manifest` reads the manifest only.
- No module maps or encodes reserved names (`--check reserved`, read 2026-12-04).

## 3. Differential

- **(a) git silently drops a reserved-name path, and the writer never checks the tree.** This is the locus.
  The scratch reproduction separates it: the same plumbing call, a reserved name dropped and an ordinary name
  kept.
- **(b) The aux stores were written after the snapshot and never captured.** Refuted: the manifest records
  them captured on 2026-11-19, with a blob and sha256, so they were read and hashed.
- **(c) git's gc deleted tree entries.** Refuted: gc never edits a tree. The blobs were pruned because no
  tree ever referenced them, so the prune is a consequence of (a), not its cause.
- **Chosen: (a).** The fix has two parts: mark the reserved component, and prove the tree before the ref
  moves. Marking alone would fix aux and leave the next silent drop unseen.

## 4. Gap (R3)

**Missing:**
- a snapshot tree path that git for Windows and a Windows unzip both accept for a reserved-name folder;
- a proof, before the ref moves, that the tree holds every blob the manifest claims;
- a `holds` that reads the tree.

**What the system does today in its absence:** it lists the stores as held, never stores them, lets gc prune
the bytes, and vouches for them in every citation and `restore`.

**What the mechanism does that the check does not require:**
1. The tree proof catches ANY future silent drop (a new git rule, a path character), not only reserved names.
2. The hole heals: any carried manifest entry the parent tree does not hold is re-captured at the next take,
   whether or not that take named it.
3. The mark is recorded per entry (`tree`), so readers of old snapshots are unaffected and the export
   (CL-1072) reads the same field.

## 5. Classification

This is a governance-tool fix to the evidence writer. No money path, venue order, universe, compliance rule,
ruled number or amendment is touched. The evidence branch gains commits and none is rewritten. Inside the
delegation interval.

## 6. Pre-mortem

*Assume that a month from now this fix has failed. Why?*

- **A real folder named `_rn_aux` appears.** It would collide. No such path exists under `data/` (Glob,
  2026-12-04), and the prefix is chosen so as not to look like a data name.
- **The tree proof refuses every take because of some ordinary path.** That would stop the evidence record,
  but loudly: the nightly receipt reads ERROR (`run_health_checker.py` catches and reports), never a silent
  hole.
- **The aux history between 2026-10-29 and today is not recoverable.** True, and stated in the row. The fix
  restores the record from the next take onward; it cannot restore pruned bytes.

## 7. Research, graded (searched 2026-12-04)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Microsoft Learn, *Naming Files, Paths, and Namespaces* (the platform owner's specification) | CON, PRN, AUX, NUL, COM0-COM9, LPT0-LPT9 and the superscript-digit forms are reserved in every directory, the rule applies to directory names too, and `NUL.txt` is treated like `NUL` | the full list is marked, by the stem before the first dot |
| A | git-config documentation, `core.protectNTFS` (the tool's owner): *"do not allow checkout of paths that would cause problems with the NTFS filesystem"*, true by default on Windows | git refuses paths NTFS cannot hold. That the refusal at `update-index --index-info` is a warning with exit 0 is OUR measurement (§1), not the documentation's | why the drop happened; the silent exit is why the tree proof is needed |
| B | Raymond Chen, *What's the deal with those reserved filenames like NUL and CON?*, The Old New Thing (Microsoft devblogs). He sells nothing; it is the vendor's own engineer's blog | **argues the other way**: the names are DOS-era compatibility, and the `\\?\` prefix can create such files | creating them via `\\?\` would let the tree keep `aux`, but a Windows unzip and `git archive` consumers still could not. Rejected for the export's sake |

## 8. Reconciliation

- **The code** (what runs) writes `data/aux` and trusts the call.
- **The vault and ruling** (what was ruled) say the snapshot holds each store at its path.
- **The platform's specification** says that path cannot exist on Windows.
- **Why they disagree:** an assumption about the platform that the ruling never had to state.
- **The reconciled picture:** the path is marked, and the tree is proved.

## 9. Measured on our stores

Measured on the live tree's `evidence/live-stores` (tip d901d632, then 429fb57e), 2026-12-04:

- the manifest lists 196 stores, and the tree holds 194 of them plus MANIFEST.json;
- both missing stores are under `data/aux/`;
- both of their blobs are absent from the object store;
- `git archive <tip> live-stores/data/aux/` fails with *"pathspec did not match any files"*;
- the 2026-12-04 hand archive has 13 zips for 14 areas, with no word about aux.

## 10. Simulation leg

No figure, threshold or policy moves, so the leg is a planted run.

**Simulation leg (planted run):** tests/test_cl1074_reserved_name_snapshot.py

- **Plant:** `test_cl1074_plant_a_reserved_name_store_is_in_the_snapshot_tree`. RED on HEAD 890d20ab. Run
  against HEAD's module copied to the scratchpad, it printed *"HEAD code: tree paths: ['MANIFEST.json']"*,
  *"holds says: True"* and *"PLANT on HEAD: RED"*.
- **Twin:** `test_cl1074_twin_an_ordinary_store_is_in_the_snapshot_tree`.
- **After the build:** the file passes together with the CL-1071 file, 20 of 20 at the first count.
- **What the other tests pin:**
  - a manifest entry the tree lacks is not held;
  - the next take heals the hole even when it names another store;
  - a write that drops a path is refused and the ref does not move;
  - restore reads the marked path.

## 11. Break-test before adopting (drill step 14)

- **Reused holdout, hindsight labels, small N, cost:** not applicable. No figure.
- **Uncounted trials:** one design. The `\\?\` alternative is rejected in §7.
- **A settled ruling it re-opens:** CL-167's layout (*"each store at live-stores/<its path>"*) gains a marked
  form for reserved names only. Every other store keeps its path, and the manifest's `layout` line is
  unchanged in meaning. Read as a narrowing forced by the platform, not a re-opening.
- **An existing module it duplicates:** none.

## 12. Triangulation

**Agreement:** The platform specification, the measurement and the planted run agree. Reserved-name paths
cannot be stored as written, the live branch lost exactly those, and the marked path plus the tree proof hold
them. Where they disagree: the Old New Thing shows such names can be made via `\\?\`. That is true, and it is
why the fix marks the name rather than relying on any one tool to refuse it.
