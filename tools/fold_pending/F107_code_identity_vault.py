"""F107 CODE-IDENTITY fold (CL-372, CL-376, CL-377; session prod-c5,
2026-10-23): the vault register, row by row.

    py -3.14 tools/fold_pending/F107_code_identity_vault.py <open-items.md> <addendum N> [--write]

Edits the Status cells of CL-372, CL-376 and CL-377 and inserts row L82
`CR-CODE-IDENTITY` directly after the last L row. REFUSES, writing nothing,
unless each target is found exactly once in its expected form, L82 is not yet
issued, and every other line is byte-identical before and after. Runs on the
working copy or on a HEAD copy (for a HEAD-plus-mine blob) alike.
"""
from __future__ import annotations

import os
import sys

ROW_ID, CR = "L82", "CR-CODE-IDENTITY"
ITEM = ("Harness receipts named no code: a new key crashed the readers; dirty nightly bytes "
        "and five writers went unnamed")


def status_cells(add: str) -> dict:
    tail = f"as `{CR}` (row {ROW_ID}, {add})"
    return {
        "CL-372": (f"FOLDED 2026-10-23 {tail} — the reader reads a row whatever keys it carries and "
                   "counts the unknown ones (strict only on required fields), the crew page no longer "
                   "drops such a row in silence; identity is NOT a key on the row (ruled, addendum 859)"),
        "CL-376": (f"FOLDED 2026-10-23 {tail} — every nightly run records its code identity (HEAD or "
                   "release, the loaded sources' blob ids, the files HEAD does not carry) and KEEPS those "
                   "files' bytes; NAMED, not prevented: running the nightly from a release is R-CL244-10's "
                   "cutover"),
        "CL-377": (f"FOLDED 2026-10-23 {tail} — every receipt is claimed by its writing process (byte "
                   "offset + digest) in the run-identity record, which names the writer; rows from a "
                   "release built before this fold read UNATTRIBUTED until a release carrying it is adopted"),
    }


def new_row(add: str) -> str:
    status = (
        f"BUILT 2026-10-23 ({add}). `adaptive_apex/governance/run_identity.py` (identity, "
        "RunRecorder, attribute; uncommitted bytes kept once per blob); "
        "`adaptive_apex/governance/locked_append.py` `append_line` returns the byte offset; "
        "`adaptive_apex/health/ledger.py` `receipt_from_row`, `RowMalformed`, claims on append; "
        "`adaptive_apex/reporting/crew_projection.py`; `adaptive_apex/health/receipt_identity.py` "
        "and `tools/receipt_code.py`; the nightly's CODE line (`scripts/run_health_checker.py`). "
        "Research `research/R-F107-code-identity.md`. LEFTOVERS: - rows a release writes read "
        "UNATTRIBUTED until a release carrying this fold is adopted — `LIMIT — adoption is "
        "Hussain's (R-CL244)` - a crash between the ledger append and its claim leaves that row "
        "UNATTRIBUTED — `LIMIT — named by the reader, never guessed` - the nightly still runs the "
        "working copy — `LIMIT — R-CL244-10 cutover, Hussain's` - the other stores with no code id "
        "(trial pool, creation progress) — `LIMIT — split step 5's writer census` - R-F107-1, "
        "R-F107-2 and R-F107-3 — `PROVISIONAL R-F107-1` `PROVISIONAL R-F107-2` `PROVISIONAL R-F107-3`")
    cells = [ROW_ID, "DONE", CR, ITEM, "engineering", status, "nothing blocks it", "2",
             "governance", "M14", "`tests/test_run_identity.py` (25)",
             "`scripts/mc_f107_code_identity.py` GREEN (7 of 7 invariants, 5 of 5 plants RED; fixed "
             "seeds 20261023 and 7 plus fresh seeds; record under the gate's own name in artifacts)",
             add]
    return "| " + " | ".join(cells) + " |"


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
    if len(touched) != 3:
        raise SystemExit(f"REFUSED: {len(touched)} status cells found, expected 3")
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
    print(f"3 status cells edited, {ROW_ID} inserted; every other line identical "
          f"({len(text.splitlines())} lines before)")
    if write:
        tmp = path + ".f107tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
