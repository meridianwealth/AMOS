# F91 / CL-400: pre-registration addendum 15, written before its code

Written 2026-10-26 by adaptive-apex-oneclick-prod-18 before any code below.
The code at writing is HEAD 3172344b. This file's SHA-1 goes into
`prereg_addendum15_sha1.txt` beside it.

## The defect (CL-400, logged by prod-8a, 2026-10-26, closing F03)

`handoff_check.files_at_head` appends an existing path to `differ` whenever
`git ls-files --error-unmatch` refuses it ("untracked: not at HEAD"). It does
this for every such path. The CL-167 ruling (2026-10-12) put every live store
under `data/` out of git, so such a store can never be at HEAD. A cluster
whose declared files name one therefore reads T BAD forever. The only way
round that is editing the cluster's files to suit the check, which R3
forbids.

## Measured before the code

These are the live cluster table at HEAD 3172344b and `tools/fold_clusters.py`.
There are 113 clusters, and 8 of them name 10 files under `data/`:

- 7 of the 10 are ruled live stores (`live_stores.leaves_git` true). Each is
  ignored by git (`check-ignore` exit 0), untracked, and present on disk.
  Every one of them makes its cluster's T unpassable today.
- 3 are W write-once files: tracked, not ignored, unchanged at HEAD. They are
  read correctly already.

## The rule

`files_at_head` keeps its formula and its return shape, with one exception.
A path is left out of the HEAD comparison only when all three of the
following hold:

1. the estate's own classifier says the ruling takes it out of git
   (`live_stores.leaves_git`);
2. git does not track it (`ls-files --error-unmatch` refuses);
3. git itself ignores it (`check-ignore -q` exits 0).

Exit 1 (not ignored) and 128 (fatal) both read as NOT ignored, so an error
can only make a file differ and never hide one. Every path left out is
collected in an optional `out_of_git` list, and T names those paths in its
detail ("read live, out of git by ruling (CL-167)"). A path left out is never
silently dropped.

Every other path is compared as before. That includes:

- a ruled store that is tracked (drift);
- a ruled store that is not ignored (CL-237 drift);
- an ignored file that is not a ruled store (code or a fixture);
- a store that is absent from disk (equal, as before).

## Plants: an exhaustive matrix on real temporary git repositories

| Plant | Path state | Must read |
|---|---|---|
| P1 | a ruled store, ignored, untracked, present | NOT differ; named in `out_of_git` |
| P2 | a ruled store, NOT ignored, untracked | differ |
| P3 | a ruled store, tracked and modified | differ |
| P4 | a code file, ignored, untracked | differ |
| P5 | a fixture under `data/` (F class), ignored, untracked | differ |
| P6 | a W write-once file, tracked, unchanged | not differ, not named |
| P7 | a ruled store, absent from disk | not differ, not named |
| P8 | the ignore check fails fatally (128) on a ruled, untracked store | differ |

On HEAD's code P1 must be RED; every other plant must read the same on both.

**Mutants.** Two mutants must each be caught by some plant:

- `no_ignore_leg`: drop condition 3.
- `no_class_leg`: drop condition 1.

**The live leg.** Run on this tree's own cluster table: the 7 ruled stores are
left out and named, and the 3 W files read as not differing.

**The T leg.** Run `_check_tests` on a planted cluster whose files list one
ruled store and one unchanged code file. It must not return "not a reading at
HEAD", and its detail must name the store.
