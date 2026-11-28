"""F22 fourth fold (CL-357, CL-358, CL-365, CL-366; session prod-2f, 2026-10-23):
the vault register's cells, row by row.

    py -3.14 tools/fold_pending/F22_fourth_fold_vault.py <open-items.md> <addendum N> <CR-007 row id> [--write]

Edits exactly five lines of the given copy of `05-build/open-items.md` — row
L48 and the Status cells of the four rows — and REFUSES, writing nothing,
unless each target line is found exactly once in its expected form and every
other line is byte-identical before and after. Runs on the working copy or on a
HEAD copy (for a HEAD-plus-mine blob) alike. The addendum number and the new
row's id are arguments because both are issued inside their own locks.
"""
from __future__ import annotations

import os
import sys


def plan(add: str, new_row: str):
    folded = {
        "CL-357": "the test plants its own root (no chain omits the key, a chain with nothing qualifying emits []) "
                  f"and its expired premise is struck; what QUALIFIES as learning is {new_row}, Hussain's",
        "CL-358": "a copy carries its OWN repository (git_env.private_clone) and no harness hands a child the live "
                  "GIT_DIR: one scrub everywhere, a census held at zero (102 sites before), a report-mode repo watcher",
        "CL-365": "a change no gate ran on reads UNGATED, never PASS; package __init__.py files are in the closure (the "
                  "old one selected 0 of the 60 gates that run contracts/__init__.py) and are named when ungated",
        "CL-366": "the selection is the plan: a selected gate without a known verdict reads INCOMPLETE, named; 48 of 48 "
                  "replayed lost results read PASS before",
    }
    l48 = [
        ("standing loop is replaced only onto committed code that passes a preflight.*",
         "standing loop is replaced only onto committed code that passes a preflight.* *2026-10-23 (" + add + "): "
         "CL-357, CL-358, CL-365 and CL-366 folded - a copy carries its own repository and no harness may hand a "
         "child the live GIT_DIR (one scrub, a census at zero, a report-mode repo watcher); the release gate reads "
         "INCOMPLETE and UNGATED instead of a vacuous PASS; the emitter test plants its own chain.*"),
        ("`tests/test_daemon_code_held.py` (5) |",
         "`tests/test_daemon_code_held.py` (5), `tests/test_git_env.py` (8), `tests/test_repo_watch.py` (14), "
         "`tests/test_git_env_census.py` (5), `tests/test_release_gates.py` (28) |"),
        ("`scripts/mc_f22_third_fold.py` GREEN: 6 of 6 plants RED, two runs identical | addendum 681; addendum 762 |",
         "`scripts/mc_f22_third_fold.py` GREEN: 6 of 6 plants RED, two runs identical; "
         "`scripts/mc_cl358_git_isolation.py` GREEN 8 of 8 (fb81af0 reproduced in a sealed world, nothing under the "
         "new route); `scripts/mc_cl365_366_release_reading.py` GREEN 5 of 5 (28 replayed days) | "
         "addendum 681; addendum 762; " + add + " |"),
    ]
    return folded, l48


def apply(text: str, add: str, new_row: str) -> str:
    folded, l48 = plan(add, new_row)
    lines = text.split("\n")
    out = list(lines)
    touched = set()
    for i, line in enumerate(lines):
        if line.startswith("| L48 | "):
            new = line
            for a, b in l48:
                if new.count(a) != 1:
                    raise SystemExit(f"REFUSED: L48 does not hold {a[:60]!r} exactly once")
                new = new.replace(a, b)
            out[i] = new
            touched.add(i)
        for cl, what in folded.items():
            if line.startswith(f"| **{cl}** | "):
                if not line.endswith("| OPEN |"):
                    raise SystemExit(f"REFUSED: {cl}'s Status cell is not OPEN")
                out[i] = line[: -len("OPEN |")] + (
                    f"FOLDED 2026-10-23 as `CR-HARNESS-HYGIENE` (row L48, {add}) — {what} |")
                touched.add(i)
    if len(touched) != 1 + len(folded):
        raise SystemExit(f"REFUSED: {len(touched)} target lines found, expected {1 + len(folded)}")
    for i, (a, b) in enumerate(zip(lines, out)):
        if i not in touched and a != b:
            raise SystemExit(f"REFUSED: line {i + 1} changed outside the targets")
    assert len(lines) == len(out)
    return "\n".join(out)


def main() -> int:
    path, add, new_row, write = sys.argv[1], f"addendum {sys.argv[2]}", sys.argv[3], "--write" in sys.argv
    with open(path, "rb") as fh:
        raw = fh.read()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    new = apply(text, add, new_row)
    data = (new.replace("\n", "\r\n") if crlf else new).encode("utf-8")
    print(f"5 lines edited; every other line identical ({len(text.splitlines())} lines)")
    if write:
        tmp = path + ".f22tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
