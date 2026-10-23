"""F106 SEALED-SUITE fold (CL-378; session prod-18, 2026-10-23): the vault register, row by row.

    py -3.14 tools/fold_pending/F106_sealed_suite_vault.py <open-items.md> <addendum N> [--write]

Edits the Status cell of CL-378 and inserts row L84 `CR-SEALED-SUITE` directly
after the last L row. REFUSES, writing nothing, unless the target is found
exactly once in its expected form, L84 is not yet issued, and every other line
is byte-identical before and after. Runs on the working copy or on a HEAD copy
(for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import os
import sys

ROW_ID, CR = "L84", "CR-SEALED-SUITE"
ITEM = ("Tests wrote live stores outside data/health, and 120 live-state checks read as code failures or "
        "hid as skips")


def status_cells(add: str) -> dict:
    tail = f"as `{CR}` (row {ROW_ID}, {add})"
    return {
        "CL-378": (f"FOLDED 2026-10-23 {tail} — a test's write under data/ or artifacts/ is refused "
                   "(both junction spellings), in the tree and on both sides of the release gate; 120 "
                   "live-state tests declared and run in their own read-only lane; the suite runs sealed "
                   "from one commit (tools/sealed_suite.py); 57 exemptions for the polluters CL-386, "
                   "CL-333, CL-387, CL-389, shrink-only"),
    }


def new_row(add: str) -> str:
    status = (
        f"BUILT 2026-10-23 ({add}). `adaptive_apex/governance/suite_store_guard.py` (self-contained "
        "audit hook; lock sidecars, folders and bytecode counted); `conftest.py` (the boundary, the lanes, "
        "the exemption list); `adaptive_apex/governance/suite_lanes.py` with `tests/live_state_tests.json` "
        "(120, measured on two roots twice) and `tests/live_store_exemptions.json` (57, shrink-only); "
        "`adaptive_apex/governance/sealed_suite.py` and `tools/sealed_suite.py`; "
        "`adaptive_apex/governance/suite_compare.py` `run_compared(guard_stores=True)`, `stores` in the "
        "fingerprint. Research `research/R-CL378-sealed-suite.md`. LEFTOVERS: - the 57 exempted polluters "
        "— `FAULT CL-386` `FAULT CL-333` `FAULT CL-387` `FAULT CL-389` - a root-level source the "
        "record-writer census flags cannot be declared — `FAULT CL-390` - the write fence refuses a "
        "long-path-prefixed write inside its own root — `FAULT CL-391` - a test passing vacuously on both "
        "roots is invisible to a two-root diff — `LIMIT — measured by no leg` - a non-Python child's write "
        "is unmediated — `LIMIT — PEP 578` - the release gate reaches the guard only at the next adoption "
        "— `LIMIT — adoption is Hussain's` - R-CL378-1 and R-CL378-2 — `PROVISIONAL R-CL378-1` "
        "`PROVISIONAL R-CL378-2`")
    cells = [ROW_ID, "DONE", CR, ITEM, "engineering", status, "nothing blocks it", "2",
             "governance", "M14", PINNED, VERIFIED, add]
    return "| " + " | ".join(cells) + " |"


#: Filled at fold time from the measured counts (see the addendum).
PINNED = ("`tests/test_suite_store_guard.py` (21); `tests/test_suite_lanes.py` (7); "
          "`tests/test_suite_compare.py` (+3)")
VERIFIED = ("`scripts/mc_cl378_sealed_suite.py` GREEN (arena: 4 plant-twin pairs x 2 fixed seeds and the "
            "policy MC; real: the sealed lanes at the build commit; record under the gate's own name in "
            "artifacts)")


def apply(text: str, add: str) -> str:
    if len(ITEM) > 120:
        raise SystemExit(f"REFUSED: Item is {len(ITEM)} chars, REG-37c allows 120")
    lines = text.split("\n")
    if any(l.startswith(f"| {ROW_ID} |") for l in lines):
        raise SystemExit(f"REFUSED: {ROW_ID} is already issued")
    out = list(lines)
    touched = set()
    for i, line in enumerate(lines):
        for cl, cell in status_cells(add).items():
            if line.startswith(f"| **{cl}** | "):
                if not line.endswith("| OPEN |"):
                    raise SystemExit(f"REFUSED: {cl}'s Status cell is not OPEN")
                out[i] = line[: -len("OPEN |")] + cell + " |"
                touched.add(i)
    if len(touched) != 1:
        raise SystemExit(f"REFUSED: {len(touched)} status cells found, expected 1")
    for i, (a, b) in enumerate(zip(lines, out)):
        if i not in touched and a != b:
            raise SystemExit(f"REFUSED: line {i + 1} changed outside the targets")
    ls = [i for i, l in enumerate(out) if l.startswith("| L") and l[3:5].strip().isdigit()]
    last = max(ls)
    out.insert(last + 1, new_row(add))
    if len(out) != len(lines) + 1:
        raise SystemExit("REFUSED: line count moved beyond the one inserted row")
    return "\n".join(out)


def main() -> int:
    path, add, write = sys.argv[1], f"addendum {sys.argv[2]}", "--write" in sys.argv
    with open(path, "rb") as fh:
        raw = fh.read()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    new = apply(text, add)
    data = (new.replace("\n", "\r\n") if crlf else new).encode("utf-8")
    print(f"1 status cell edited, {ROW_ID} inserted; every other line identical "
          f"({len(text.splitlines())} lines before)")
    if write:
        tmp = path + ".f106tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
