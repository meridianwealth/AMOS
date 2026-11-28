"""F22 sixth fold (CL-383 folded; session prod-2f, 2026-10-23): the vault
register's cells, row by row.

    py -3.14 tools/fold_pending/F22_sixth_fold_vault.py <open-items.md> <addendum N> [--write]

Edits exactly two lines of the given copy of `05-build/open-items.md` — row
L48 and the Status cell of CL-383 — and REFUSES, writing nothing,
unless each target line is found exactly once in its expected form and every
other line is byte-identical before and after. Runs on the working copy or on a
HEAD copy (for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import os
import sys


def apply(text: str, add: str) -> str:
    status = {
        "CL-383": ("FOLDED 2026-10-23 as `CR-HARNESS-HYGIENE` (row L48, " + add + ") — the three tests "
                   "compare a commit by IDENTITY (git resolves both references), never by an abbreviation "
                   "whose length grows with the repository"),
    }
    l48_old = "addendum 681; addendum 762; addendum 861; addendum 862 |"
    l48_new = "addendum 681; addendum 762; addendum 861; addendum 862; " + add + " |"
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
