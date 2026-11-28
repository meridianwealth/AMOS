"""F59 repair — compress L42's `Item` cell to the 120-char rule (REG-37c).

MY REGRESSION, and the handover named this check by name. The F59 fold wrote
an `Item` cell of 145 characters; `tests/test_register_schema_conformance.py`
`test_every_row_built_today_is_one_line` requires every row carrying a BUILT
claim to be at or under `ITEM_MAX_CHARS = 120`, and says in its own docstring
that a ratchet cannot excuse it because the forward half is the rule. The
narrative belongs in the addendum the Source column names, which is where it
already is (667).

ONE cell on ONE row. Every other line is proved byte-identical and this
refuses rather than writes on any mismatch. The register is read immediately
before the write, because peers are editing it concurrently.

    py -3.14 tools/fold_pending/F59_fix_item_cell.py
    py -3.14 tools/fold_pending/F59_fix_item_cell.py --write
"""
from __future__ import annotations

import argparse
import io
import os
import pathlib

REG = (pathlib.Path(os.path.expanduser("~")) / "Documents" / "AMOS-vault"
       / "05-build" / "open-items.md")

SEQ = "L42"
OLD = ("D7 grades TWO adaptation classes Stage-1 shadow-testable and nothing "
       "proposed in the first, so exit measure 7 could not close by running "
       "(CL-168)")
NEW = ("No generator for D7 first Stage-1 adaptation class, so exit measure 7 "
       "could not close by running (CL-168)")
LIMIT = 120


def read():
    return io.open(REG, encoding="utf-8", newline="").read().split("\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    assert len(NEW) <= LIMIT, f"the replacement is {len(NEW)} chars"
    before = read()
    hits = [i for i, s in enumerate(before)
            if s.startswith(f"| {SEQ} ") and OLD in s]
    if len(hits) != 1:
        raise SystemExit(f"REFUSE: {SEQ}'s row with the old Item cell matched "
                         f"{len(hits)} time(s); it may already be repaired")
    i = hits[0]
    if before[i].count(OLD) != 1:
        raise SystemExit("REFUSE: the old text appears more than once on the row")

    after = list(before)
    after[i] = before[i].replace(OLD, NEW)

    changed = [j for j in range(len(before)) if before[j] != after[j]]
    if changed != [i]:
        raise SystemExit(f"REFUSE: lines {changed} changed; expected only [{i}]")
    cells_b = before[i].split("|")
    cells_a = after[i].split("|")
    if len(cells_b) != len(cells_a):
        raise SystemExit("REFUSE: the cell count changed")
    moved = [k for k in range(len(cells_b)) if cells_b[k] != cells_a[k]]
    if len(moved) != 1:
        raise SystemExit(f"REFUSE: {len(moved)} cells changed, expected 1")
    print(f"  {SEQ} at line {i + 1}: Item cell {len(OLD)} -> {len(NEW)} chars "
          f"(limit {LIMIT})")
    print(f"  PROVED: {len(before)} line(s), exactly 1 changed, exactly 1 cell "
          f"(index {moved[0]}) within it")

    if not args.write:
        print("  DRY RUN — nothing written")
        return 0
    if read() != before:
        raise SystemExit("REFUSE: the register changed while this ran; re-run")
    io.open(REG, "w", encoding="utf-8", newline="").write("\n".join(after))
    print(f"  WRITTEN: {REG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
