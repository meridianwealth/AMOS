"""F109 ADOPT-AUTHORITY fold (CL-367; session prod-c5, 2026-10-26): the vault register, row by row.

    py -3.14 tools/fold_pending/F109_adopt_authority_vault.py <open-items.md> <addendum N> [--write]

Edits the Status cell of CL-367 and inserts row L85 `CR-ADOPT-AUTHORITY` directly
after the last L row. REFUSES, writing nothing, unless the target is found
exactly once in its expected form, L85 is not yet issued, and every other line
is byte-identical before and after. Runs on the working copy or on a HEAD copy
(for a HEAD-plus-mine blob) alike. The shape is F106's script's.
"""
from __future__ import annotations

import os
import sys

ROW_ID, CR = "L85", "CR-ADOPT-AUTHORITY"
ITEM = ("Adopt took any --by, trusted a stamp anyone could edit, and --interim skipped it; nothing recorded or "
        "read the acts")


def status_cells(add: str) -> dict:
    tail = f"as `{CR}` (row {ROW_ID}, {add})"
    return {
        "CL-367": (f"FOLDED 2026-10-26 {tail} — option (A) as RULED (addendum 874): adopt refuses unless --by "
                   "resolves on the committed ledger to a ruling by Hussain naming the release, and refuses a "
                   "stamp whose digest differs from its build record on the release-acts chain; --interim "
                   "bypasses neither; rollback is break-glass, recorded; HC.release.authority (shadow) names "
                   "every unauthorised act and every contradiction. Detected, not prevented: one account"),
    }


def new_row(add: str) -> str:
    status = (
        f"BUILT 2026-10-26 ({add}). `adaptive_apex/governance/adopt_authority.py` (resolve, bind, the "
        "release-acts chain under its lock with a genesis, the build record, check_adopt); "
        "`adaptive_apex/governance/release.py` adopt and rollback record on the chain; `tools/release.py` "
        "adopt refuses, rollback reads, genesis; `adaptive_apex/health/release_authority.py` "
        "HC.release.authority (shadow, anchors the chain head nightly). Research "
        "`research/R-F109-adopt-authority.md`. LEFTOVERS: - the shared receipt chain appends without a lock "
        "— `CL-393` - the ruled-by reader reads a negated verb — `CL-394` - a full forgery before the first "
        "anchor evades the nightly — `LIMIT — the anchor is on the same machine until the backup push is armed` "
        "- no immediate alert on a break-glass rollback — `LIMIT — the nightly names it; an alert rule is a "
        "separate question` - the act a ruling authorises (adopt or rollback) is not read — `LIMIT — the "
        "release is bound, the verb is not` - the hand-read ruling ids were labelled by the rule's author — "
        "`LIMIT — not blind` - R-F109-1 to R-F109-5 — `LIMIT — provisional, in force awaiting presentation`")
    cells = [ROW_ID, "DONE", CR, ITEM, "engineering", status, "nothing blocks it", "2",
             "governance", "M14", PINNED, VERIFIED, add]
    return "| " + " | ".join(cells) + " |"


#: Filled at fold time from the measured counts (see the addendum).
PINNED = "`tests/test_adopt_authority.py` (38)"
VERIFIED = ("`scripts/mc_f109_adopt_authority.py` GREEN (worlds: 19 scenarios x 2 fixed seeds against the "
            "pre-fold tool and the literal reading; real: the committed ledger and the live history; the gate's "
            "dated record under its own name)")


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
        tmp = path + ".f109tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
