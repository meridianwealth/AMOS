# F91 / CL-325 — pre-registration addendum 6, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code below
exists. Its SHA-1 goes into `prereg_addendum6_sha1.txt` beside it.

## What addendum 5's live reading found

Addendum 5's attribution read F86's differing `id_registry.py` correctly as
PEER (held by prod-7a). The whole-selection run in a bare worktree of HEAD
then read `tests/test_f55_order_admission.py::test_the_live_store_holds_one_live_order_per_condition`
red, because the worktree has no ignored live store. The pre-registered
"conservative direction" therefore blocks real closes on every test that reads
a live store. That is the wrong price.

## The fix: the HEAD worktree reaches the live stores as a release does

The HEAD worktree is made the way the release model (CL-244) makes a release:
- `git worktree add --detach --no-checkout`, then the worktree's own index
  is read from HEAD and every path EXCEPT `data/` and `artifacts/` is checked
  out (`checkout-index --stdin`);
- `data/` and `artifacts/` are junctioned onto the live tree with
  `release.make_junction`, so the folders are `release.JUNCTIONS`.

The code is HEAD's, and the stores are the live ones.

**Cleanup order, the safety rule.** Each junction is removed FIRST, by
`release.remove_junction`, which removes only the link. The worktree is
removed only after both links are verified gone. If any junction removal
fails, the worktree is LEFT IN PLACE and named; it is never force-removed
over a junction. No sparse-checkout is used, because in a worktree it would
write the shared config the live tree reads.

## Plants

| Plant | Must read |
|---|---|
| Q6 a test reading an ignored store under `data/` (present in the live tree, absent from git) | green in the HEAD worktree, so T PASS |
| Q6 safety | after the run, the live store file still exists with the same bytes, the worktree is gone from `git worktree list`, and no junction remains |
| Q4, Q5, Q5d (addenda 4 and 5) | unchanged |

Refutation: Q6 or its safety leg misreads, any live file changes or
disappears, or any existing F91 test changes its reading.

## Still open, not this fix's to close

The register ratchet (`tests/test_one_register.py`, the two unfolded-fault
tests) compares the code's dispositions with the LIVE vault, which no repo
worktree pins. At HEAD it reads red whenever a peer has uncommitted
dispositions, whichever repo state is read. That is a property of the test,
and it is raised separately, not hidden here.
