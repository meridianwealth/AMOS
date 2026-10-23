"""F22 fifth fold (CL-371 folded, CL-370's dependency recorded; session prod-2f,
2026-10-23): the vault register's cells, row by row.

    py -3.14 tools/fold_pending/F22_fifth_fold_vault.py <open-items.md> <addendum N> [--write]

Edits exactly three lines of the given copy of `05-build/open-items.md` — row
L48 and the Status cells of CL-370 and CL-371 — and REFUSES, writing nothing,
unless each target line is found exactly once in its expected form and every
other line is byte-identical before and after. Runs on the working copy or on a
HEAD copy (for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import os
import sys


def apply(text: str, add: str) -> str:
    status = {
        "CL-371": ("FOLDED 2026-10-23 as `CR-HARNESS-HYGIENE` (row L48, " + add + ") — the test reads a "
                   "RECORDED write time keyed to the file's content digest, never the mtime a clone or an "
                   "export rewrites; a refetch still fails it, by its bytes"),
        "CL-370": ("OPEN (" + add + ": waits on R-CL244-12, the regression-only gate's rule, PROVISIONAL "
                   "and in prod-c5's break test for Hussain; it changes how ruling 1's gate clause is read, "
                   "addendum 835, so the mechanism is built to the ruled text, never ahead of it)"),
    }
    l48_old = "addendum 681; addendum 762; addendum 861 |"
    l48_new = "addendum 681; addendum 762; addendum 861; " + add + " |"
    lines = text.split("\n")
    out = list(lines)
    touched = set()
    for i, line in enumerate(lines):
        if line.startswith("| L48 | "):
            if line.count(l48_old) != 1:
                raise SystemExit("REFUSED: L48 does not end with the fourth fold's addendum list exactly once")
            out[i] = line.replace(l48_old, l48_new)
            touched.add(i)
        for cl, cell in status.items():
            if line.startswith(f"| **{cl}** | "):
                if not line.endswith("| OPEN |"):
                    raise SystemExit(f"REFUSED: {cl}'s Status cell is not OPEN")
                out[i] = line[: -len("OPEN |")] + cell + " |"
                touched.add(i)
    if len(touched) != 3:
        raise SystemExit(f"REFUSED: {len(touched)} target lines found, expected 3")
    for i, (a, b) in enumerate(zip(lines, out)):
        if i not in touched and a != b:
            raise SystemExit(f"REFUSED: line {i + 1} changed outside the targets")
    return "\n".join(out)


def main() -> int:
    path, add, write = sys.argv[1], f"addendum {sys.argv[2]}", "--write" in sys.argv
    with open(path, "rb") as fh:
        raw = fh.read()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    new = apply(text, add)
    data = (new.replace("\n", "\r\n") if crlf else new).encode("utf-8")
    print(f"3 lines edited; every other line identical ({len(text.splitlines())} lines)")
    if write:
        tmp = path + ".f22tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
