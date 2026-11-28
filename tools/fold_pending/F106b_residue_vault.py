"""F106 SEALED-SUITE second fold (CL-411, CL-412; session prod-18, 2026-10-27): the vault register, row by row.

    py -3.14 tools/fold_pending/F106b_residue_vault.py <open-items.md> <addendum N> <build commit> [--write]

Edits the Status cells of CL-411 and CL-412 and nothing else. REFUSES, writing
nothing, unless each target row is found exactly once with its Status cell
reading OPEN, and every other line is byte-identical before and after. Runs on
the working copy or on a HEAD copy (for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import sys

CR, ROW_ID = "CR-SEALED-SUITE", "L84"


def status_cells(add: str, commit: str) -> dict:
    tail = f"in {commit}, folded as `{CR}` (row {ROW_ID}, {add})"
    return {
        "CL-411": (f"FIXED 2026-10-27 {tail}: the test plants its own charter and estate root (the dependency was "
                   "the charter sibling, not data/); the class behind it is closed in the sealed runner: history "
                   "carried, the child guard rooted at the lane's stores, the guard bound without the tree "
                   "package, 63 charter and live-store readers declared, a hermetic failure printed and exit 3 "
                   "(115 -> 11 failures at the proof commit)"),
        "CL-412": (f"FIXED 2026-10-27 {tail}: MEASURED, not a regression; S-BG-7669's exit was fresh (10-15 is "
                   "the series bar after 10-14) and filled once, and the guard rightly did not fire; 17 of 17 "
                   "carried decisions FRESH_CONSUMED; the tripwire is replaced by a per-event check of the "
                   "guard's own rule (adaptive_apex/testing/pending_carry.py, gate "
                   "scripts/mc_cl412_carried_decisions.py)"),
    }


def apply(text: str, add: str, commit: str) -> str:
    lines = text.split("\n")
    out = list(lines)
    touched = set()
    for i, line in enumerate(lines):
        for cl, cell in status_cells(add, commit).items():
            if line.startswith(f"| **{cl}** | "):
                if not line.endswith("| OPEN |"):
                    raise SystemExit(f"REFUSED: {cl}'s Status cell is not OPEN")
                out[i] = line[: -len("OPEN |")] + cell + " |"
                touched.add(i)
    if len(touched) != 2:
        raise SystemExit(f"REFUSED: {len(touched)} status cells found, expected 2")
    for i, (a, b) in enumerate(zip(lines, out)):
        if i not in touched and a != b:
            raise SystemExit(f"REFUSED: line {i + 1} changed outside the targets")
    if len(lines) != len(out):
        raise SystemExit("REFUSED: the line count changed")
    return "\n".join(out)


def main(argv) -> int:
    if len(argv) < 4:
        print(__doc__)
        return 2
    path, add, commit, write = argv[1], argv[2], argv[3], "--write" in argv
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    new = apply(text, add, commit)
    changed = sum(1 for a, b in zip(text.split("\n"), new.split("\n")) if a != b)
    print(f"{path}: {changed} line(s) would change; every other line byte-identical")
    if write:
        tmp = path + ".f106b.tmp"
        with open(tmp, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        from os import replace
        replace(tmp, path)
        print("written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
