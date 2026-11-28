# F91 / CL-337 — pre-registration addendum 9, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code change
below. Its SHA-1 goes into `prereg_addendum9_sha1.txt` beside it.

## The defect (CL-337, reported by prod-8a)

T's verdict does not say, for each red, where it was read red. The rerun
branch lists the reds still red at HEAD under "failing test(s) of this
cluster's selection" and prints only the first three. A red green at HEAD is
named in a note that is also cut at three. The peer-worktree branch never
says its reds were read only at HEAD. Nothing in the verdict records any of
this per red, so a closer re-runs the reds by hand.

## The rule

Every red that T meets gets exactly one READING:
- `HEAD_AND_LIVE`: red in the live tree, and the CL-325 rerun at HEAD is red too.
- `LIVE_ONLY`: red in the live tree, and the rerun at HEAD is green.
- `HEAD_WORKTREE`: read only in a worktree of HEAD (the addendum-5 branch).
- `LIVE_NOT_RERUN`: red in the live tree, and no rerun at HEAD was possible
  (an injected runner).

The verdict carries `reds` = {node id: reading}. The T detail names EVERY red
with its reading in words. No list of reds is cut. Whether T passes or fails
is unchanged: excuses (R-F91-7) and the HEAD rule (CL-325) decide exactly as
before.

## Plants

| Plant | Must read |
|---|---|
| Q8: five reds, all red at HEAD | T fails; the detail names all five, each "red at HEAD and in the live tree"; `reds` holds five HEAD_AND_LIVE |
| Q8b: three reds, two green at HEAD | T fails on the one; the detail names all three with their readings; `reds` holds 2 LIVE_ONLY and 1 HEAD_AND_LIVE |
| Q8c: a red in the peer-worktree branch | `reds` holds HEAD_WORKTREE; the detail says "read only in a worktree of HEAD" |
| Q8 twin: no red | `reds` is empty and the verdict's text is unchanged from before |

A mutant that cuts the list at three must turn Q8 RED. A mutant that drops
the reading must turn Q8b RED. The existing Q4, Q5 and Q7 plants must stay
green unchanged.
