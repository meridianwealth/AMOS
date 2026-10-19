# F91 / CL-325 — pre-registration addendum 4, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code below
exists. Its SHA-1 goes into `prereg_addendum4_sha1.txt` beside it.

## The defect (CL-325, logged by prod-2f, inherited by F91)

`_check_tests` runs the selected tests in the LIVE tree. A TEST file off HEAD
is pinned to HEAD's blob (addendum 1), but every module those tests import is
read from the live tree, peers' uncommitted lines included. So a cluster that
is committed and green at HEAD reads a red T over another session's
uncommitted edit, which the closer may not touch (R3). prod-2f measured it on
F20 and F05 through tests/test_one_register.py, and prod-18 reproduced it in a
minimal real git repo: an unrelated module, with one uncommitted line, turned
T red.

## The fix

When T reads red in the live tree, re-run EXACTLY the failing node ids in a
throwaway worktree of HEAD (`git worktree add --detach`, removed afterwards).
- A red that passes there is named "red only in the live tree (green at
  HEAD)" and does not count against this cluster.
- A red that also fails at HEAD stays red, and R-F91-7's excuse rule then
  reads it as before.

**The direction is conservative.** The worktree has no ignored live stores,
so a test that needs one fails at HEAD and stays red. It is never excused by
the re-run.

## Plants

| Plant | Must read | Twin must read |
|---|---|---|
| Q4 an uncommitted line in a module the test imports (not a cluster file, not a test file) breaks the test; HEAD is green | T PASS, naming the node id as red only in the live tree | the same test red AT HEAD too: T FAIL naming it |
| Q4b the worktree is removed after the run | no worktree left registered | — |

Refutation: Q4 or its twin misreads, a worktree is left behind, or any
existing F91 test or plant changes its reading.
