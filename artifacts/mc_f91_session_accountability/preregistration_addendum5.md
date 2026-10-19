# F91 / CL-325 follow-up — pre-registration addendum 5, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code below
exists. Its SHA-1 goes into `prereg_addendum5_sha1.txt` beside it.

## The defect (raised by amos-assistant on prod-8a's F86 close at dd743f3)

T refuses before running anything when a CLUSTER file differs from HEAD: "not
a reading at HEAD". F86 shares `adaptive_apex/governance/id_registry.py`, and
that file differs from HEAD only by prod-07's uncommitted F35 dispositions.
Those lines are not F86's work, and F86 is forbidden to touch them (R3).

## The attribution, and the hole it must not open

A differing cluster file is attributed per TOP-LEVEL UNIT that the diff
touches, using the claims ledger's own mapper (`fold_claims.touched_symbols`)
and its fold:

- **PEER**: every touched unit is held, granted, by another session, and the
  closing session neither holds NOR WAITS ON a unit of that file the diff
  touches. The file is then read at HEAD and NAMED.
- **OWN**: the closer holds or waits on a touched unit. T FAILS: its own
  uncommitted work is not landed. A claim-by-unit rule alone would read the
  closer's lines inside a peer-held unit as the peer's. prod-18's own
  uncommitted F91 dispositions in `CL_DISPOSITION`, which prod-07 holds while
  prod-18's claim WAITS, are exactly that case. The WAIT clause exists to
  refuse it.
- **UNATTRIBUTED**: a touched unit nobody holds, the import block (a shared
  region, never claimed), or a file that does not parse. T FAILS and names it.
  An unproven line is never read as a peer's.

When any cluster file reads PEER, the live tree is not a reading at HEAD: a
peer's line could also MASK a red. The whole selection then runs in a
throwaway worktree of HEAD, which is the conservative direction.

## Plants

| Plant | Must read | Twin must read |
|---|---|---|
| Q5 a cluster file differs only in a unit held by s2; HEAD green | T PASS, the file named as a peer's | the closer's OWN claimed unit differs: T FAIL, OWN |
| Q5b the differing unit is held by nobody | T FAIL, UNATTRIBUTED | — |
| Q5c the unit is held by s2 and the closer WAITS on it | T FAIL, OWN | — |
| Q5d the peer's line makes a red test pass in the live tree; red at HEAD | T FAIL (read at HEAD) | — |

Refutation: any plant or twin misreads, a worktree is left behind, or any
existing F91 test or plant changes its reading.
