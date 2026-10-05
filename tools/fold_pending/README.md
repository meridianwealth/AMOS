# fold_pending — prepared, NOT applied

Scripts a fold session prepared when station 7 could not run because the pen on
`open-items.md` or a ruling was not yet given. Each is applied ONCE by the
session that holds the pen, then moved out (the ledger note under the fold's
addendum records when). They are not tools: nothing imports them and the suite
does not run them.

- `L01_apply_fold.py <open-items.md> <addendum N>` — the Seq row L01, the dated
  notes at the end of CL-37/CL-38/CL-89's Evidence cells, CL-89's Status →
  CLOSED; asserts nothing else moved. Dry-run on a vault copy 2026-10-05.
- `L01_patch_fold_code.py` (from the repo root, after Hussain's ruling on the
  one-open-site test) — `FAULT_LOG_HEADER`, the `CL` Site, `CL_DISPOSITION`,
  the `tests/test_one_register.py` amendment and extension (the unfolded-set
  ratchet's baseline is MEASURED from the register at apply time), and the
  `tools/id_namespace.py` print. Replace `%%N%%` with the addendum number.
- `stage_slice.py <N> <paths...>` — stages `MILESTONE_LEDGER.md` as HEAD plus
  one addendum slice while the duplicate-535 check is red on HEAD.

The record is `MILESTONE_LEDGER.md` addendum 580; the method is the vault VIEW
`05-build/fault-build-order.md`.
