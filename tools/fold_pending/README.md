# fold_pending — prepared, NOT applied

Scripts a fold session prepared when station 7 could not run because the pen on
`open-items.md` or a ruling was not yet given. Each is applied ONCE by the
session that holds the pen, then moved out (the ledger note under the fold's
addendum records when). They are not tools: nothing imports them and the suite
does not run them.

- L01's two scripts were APPLIED 2026-10-05 (Hussain: "you do it") and removed
  here in the same act; commit 238860a holds them if a later cluster wants the
  shape (a row-and-notes applier that asserts nothing else moved; a code patch
  whose ratchet baseline is MEASURED from the register at apply time).
- `L02_apply_fold.py` was applied the same day and is KEPT here as the worked
  example the next cluster copies: it writes one Seq row and appends a dated
  note to the END of each folded fault row's Evidence cell, then asserts that
  exactly those rows and no others changed. Run it against a COPY of the vault
  first (see the memory note on the USERPROFILE override).
- ~~`stage_slice.py <N> <paths...>` — stages `MILESTONE_LEDGER.md` as HEAD plus
  one addendum slice while the duplicate-535 check is red on HEAD.~~
  *(struck 2026-10-06, F21 / CL-103: documented here as intended, it dropped
  every other session's uncommitted addendum from the commit — eleven for
  three days. It now REFUSES and points to `tools/stage_ledger.py`, which
  proves the working tree a superset of HEAD and stages the ledger WHOLE; a
  new duplicate is refused against HEAD's own set, so 535 no longer needs a
  workaround.)*

The record is `MILESTONE_LEDGER.md` addendum 580; the method is the vault VIEW
`05-build/fault-build-order.md`.

*Dated addition, 2026-10-07 (F27 / CL-117):* **a fault is no longer LOGGED from
here.** `CL111_log_fault.py` and `CL112_log_fault.py` were two of the
hand-rolled loggers CL-117 counted, and both now refuse and point to the one
door, `tools/log_fault.py`: it validates the row against every reader of the
log, proposes clusters without picking one, issues the id inside a lock, and
writes the vault row, the `FAULT_CLASS` entry and the cluster in one act. The
`L..._apply_fold.py` scripts are FOLD appliers (Seq rows and fold notes), not
loggers, and stay hand-rolled; that duplication is named in the F27 addendum
as surviving, not fixed.
