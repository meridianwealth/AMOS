"""F22 third fold (addendum 762): the vault register's cells, row by row.

    py -3.14 tools/fold_pending/F22_third_fold_vault.py <open-items.md> [--write]

Edits exactly seven lines of the given copy of `05-build/open-items.md` — row
L48 and the Status cells of CL-233, CL-234, CL-236, CL-244, CL-288 and CL-290 — and
REFUSES, writing nothing, unless each target line is found exactly once in its
expected form and every other line is byte-identical before and after. Runs on
the working copy or on a HEAD copy (for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import sys

ADD = "addendum 762"
FOLDED = {
    "CL-233": "the counterfactual re-judge judges every cell, and the worker's start-up, inside the write fence (coordination mode for the cache's pair lock); a refused cell's verdict is withheld",
    "CL-234": "the freeze replaces every name a reader looks up and a PEP 578 tripwire records any data/ read that got past it; a real build_l leaves it empty",
    "CL-236": "every lineage row names its writer; the 3,190 planted rows are VOID by an append-only, hash-checked record the reader honours",
    "CL-244": "a running loop is replaced only onto committed code that passes the preflight; a start is never refused and a dirty one keeps its patch",
    "CL-288": "the receipt names a hold the deploy gate began today and keeps a hold that survived a nightly AMBER (a check repair, its own act)",
    "CL-290": "FIXED in the same build: coordination mode also allows CPython's bytecode temp write and a __pycache__ mkdir, counted; the strict default is CL-289, OPEN",
}

L48_EDITS = [
    ("the no-op gate reads GREEN on a comment-only edit.*",
     "the no-op gate reads GREEN on a comment-only edit.* *2026-10-16 (" + ADD + "): CL-233, -234, -236, "
     "-244 and CL-288 folded - the counterfactual re-judge is fenced per cell, the store freeze covers every "
     "looked-up name with a tripwire, lineage rows name their writer and the planted rows are VOID, and a "
     "standing loop is replaced only onto committed code that passes a preflight.*"),
    ("(a) the weekly counterfactual re-judge is not fenced (multi-process);",
     "~~(a) the weekly counterfactual re-judge is not fenced (multi-process);~~ *(done 2026-10-16, " + ADD + ")*"),
    ("`tests/test_l_metamorphic.py` | `scripts/mc_f22_harness_hygiene.py`",
     "`tests/test_l_metamorphic.py`, `tests/test_counterfactual_fence.py` (5), `tests/test_frozen_stores.py` (11), "
     "`tests/test_lineage_provenance.py` (7), `tests/test_deploy_gate.py` (12), `tests/test_daemon_code_held.py` (5) | "
     "`scripts/mc_f22_harness_hygiene.py`"),
    ("two runs identical apart from scheduler counts | addendum 681 |",
     "two runs identical apart from scheduler counts; `scripts/mc_f22_third_fold.py` GREEN: 6 of 6 plants RED, "
     "two runs identical | addendum 681; " + ADD + " |"),
]


def apply(text: str) -> str:
    lines = text.split("\n")
    out = list(lines)
    touched = set()
    for i, line in enumerate(lines):
        if line.startswith("| L48 | "):
            new = line
            for a, b in L48_EDITS:
                if new.count(a) != 1:
                    raise SystemExit(f"REFUSED: L48 does not hold {a[:50]!r} exactly once")
                new = new.replace(a, b)
            out[i] = new
            touched.add(i)
        for cl, what in FOLDED.items():
            if line.startswith(f"| **{cl}** | "):
                if not line.endswith("| OPEN |"):
                    raise SystemExit(f"REFUSED: {cl}'s Status cell is not OPEN")
                out[i] = line[: -len("OPEN |")] + (
                    f"FOLDED 2026-10-16 as `CR-HARNESS-HYGIENE` (row L48, {ADD}) — {what} |")
                touched.add(i)
    if len(touched) != 1 + len(FOLDED):
        raise SystemExit(f"REFUSED: {len(touched)} target lines found, expected {1 + len(FOLDED)}")
    for i, (a, b) in enumerate(zip(lines, out)):
        if i not in touched and a != b:
            raise SystemExit(f"REFUSED: line {i + 1} changed outside the targets")
    assert len(lines) == len(out)
    return "\n".join(out)


def main() -> int:
    path, write = sys.argv[1], "--write" in sys.argv
    with open(path, "rb") as fh:
        raw = fh.read()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    new = apply(text)
    data = (new.replace("\n", "\r\n") if crlf else new).encode("utf-8")
    print(f"{1 + len(FOLDED)} lines edited; every other line identical ({len(text.splitlines())} lines)")
    if write:
        tmp = path + ".f22tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        import os
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
