"""F22 seventh fold (CL-370 folded, R-CL244-12 ruled in addendum 869; session
prod-2f, 2026-10-23): the vault register's cells, row by row.

    py -3.14 tools/fold_pending/F22_seventh_fold_vault.py <open-items.md> <addendum N> [--write]

Edits exactly two lines of the given copy of `05-build/open-items.md` — row
L48 and the Status cell of CL-370 — and REFUSES, writing nothing, unless each
target line is found exactly once in its expected form and every other line
is byte-identical before and after. Runs on the working copy or on a HEAD copy
(for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import os
import sys

WAITING = "| OPEN (addendum 862: waits on R-CL244-12"


def apply(text: str, add: str) -> str:
    cell = ("FOLDED 2026-10-23 as `CR-HARNESS-HYGIENE` (row L48, " + add + ") — R-CL244-12 RULED (addendum 869): "
            "base and candidate in ONE run on ONE environment with the network denied by the gate, a regression "
            "counted only after a same-run retry, FLAKY and UNSTABLE named, the blind spot by name, a quarantine "
            "read from the candidate's commit")
    l48_old = "addendum 681; addendum 762; addendum 861; addendum 862; addendum 867 |"
    l48_new = "addendum 681; addendum 762; addendum 861; addendum 862; addendum 867; " + add + " |"
    lines = text.split("\n")
    out = list(lines)
    touched = set()
    for i, line in enumerate(lines):
        if line.startswith("| L48 | "):
            if line.count(l48_old) != 1:
                raise SystemExit("REFUSED: L48 does not end with the sixth fold's addendum list exactly once")
            out[i] = line.replace(l48_old, l48_new)
            touched.add(i)
        if line.startswith("| **CL-370** | "):
            k = line.rfind(WAITING)
            if k < 0 or not line.endswith(" |") or line.count(WAITING) != 1:
                raise SystemExit("REFUSED: CL-370's Status cell is not the recorded wait on R-CL244-12")
            out[i] = line[:k] + "| " + cell + " |"
            touched.add(i)
    if len(touched) != 2:
        raise SystemExit(f"REFUSED: {len(touched)} target lines found, expected 2")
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
    print(f"2 lines edited; every other line identical ({len(text.splitlines())} lines)")
    if write:
        tmp = path + ".f22tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
