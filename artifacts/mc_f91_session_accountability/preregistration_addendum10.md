# F91 / CL-338 — pre-registration addendum 10, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code change
below. Its SHA-1 goes into `prereg_addendum10_sha1.txt` beside it.

## The defect (CL-338)

When a selected test file differs from HEAD, T writes HEAD's version into the
shared live `tests/` folder as `_handoff_head__<name>`, one fixed name per
file. It runs pytest on that copy and then deletes it. Two closes running at
once that select the same file write the same path. The first to finish
deletes the copy the other is still running. This was observed live on
2026-10-19: prod-8a's F86 close and prod-7a's F67 close, both selecting
`tests/test_one_register.py`.

## The rule

The copy's name carries the close's own process id and a counter:
`_handoff_head__<pid>_<n>__<name>`. It is created EXCLUSIVELY, so a name
already present is never overwritten, and the next counter is taken instead.
Only the copies this close made are removed. Another close's copy, under any
name, is never touched. Node ids are mapped back to the real file exactly as
before. The prefix is unchanged, and pytest's default `test_*.py` collection
still skips the copy.

## Plants

| Plant | Must read |
|---|---|
| Q9: a copy under the old fixed name and one under this process's first name already exist (another close's), byte content X | after this close's run both are still there with content X; T reads HEAD's version and passes |
| Q9 twin (the existing Q2): no other copy | this close's copy is removed afterwards |

On HEAD's code Q9 must be RED: the fixed name is overwritten and then deleted.

## Known limit

A close killed mid-run still leaves its own copy behind, now under its own
name, where no other close reads it. Nothing removes it.
