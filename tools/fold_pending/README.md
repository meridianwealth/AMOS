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
- `stage_slice.py <N> <paths...>` — stages `MILESTONE_LEDGER.md` as HEAD plus
  one addendum slice while the duplicate-535 check is red on HEAD.

The record is `MILESTONE_LEDGER.md` addendum 580; the method is the vault VIEW
`05-build/fault-build-order.md`.
