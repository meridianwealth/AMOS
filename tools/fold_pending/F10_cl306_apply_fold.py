"""F10 LOOP-COST-INPUT: CL-306 folded onto L67 (the check repair of the gate's
clean kappa subset).

Session adaptive-apex-oneclick-prod-07, 2026-10-17. Row-by-row and REFUSING:
every line this script does not own must be byte-identical before and after,
and each target must be found exactly once in its expected shape, or nothing
is written. Two cells move: CL-306's Status (OPEN -> FOLDED) and a dated note
appended inside L67's build cell.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

STATUS_306 = (
    "~~OPEN~~ FOLDED 2026-10-17 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (row L67, addendum {N}) - a CHECK repair, "
    "its own act (R3): the two owners of 'clean' were ONE rule (\\|first fill - touch\\| < 0.05 bps, snapshot < 2 s) "
    "and the gate's restatement `r.get(k) or 9` read an exact-touch 0.0 as 9 bps, dropping 106 of 110 runs. "
    "`kappa_estimate.clean_subset` is now the one owner (`CLEAN_TOUCH_TOL_BPS`, `CLEAN_MAX_AGE_S`), the gate "
    "reads it, and I9 FAILS as UNMEASURED on a subset too small to bound instead of passing vacuously; plant "
    "`clean-emptied` replants the bug and goes RED. Reconciled on the live store: n 110, median 0.74, lower 95% "
    "bound 0.35 - the note's and R-CL223-1's figures, reproduced; the decision (touch stands) holds at every "
    "tolerance tried. No ruling re-opens"
)

L67_NOTE = (
    " *(2026-10-17, addendum {N}: CL-306 folded onto this row - the clean kappa subset has one owner, "
    "`adaptive_apex/execution/kappa_estimate.py` `clean_subset`; the gate's I9 reads it and cannot pass on no "
    "bound; R-CL223-1's n 110 / 0.35 reproduced on the live store.)*"
)


def main(argv) -> int:
    if len(argv) != 2 or not argv[1].isdigit():
        print("usage: F10_cl306_apply_fold.py <addendum N>"); return 2
    n = argv[1]
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-306** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-306 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith("| OPEN |"):
        print("REFUSE: CL-306's last cell is not OPEN"); return 1
    lines[i] = lines[i][: -len("| OPEN |")] + "| " + STATUS_306.format(N=n) + " |"
    touched.add(i)

    hits = [i for i, l in enumerate(lines) if l.startswith("| L67 | DONE | CR-COST-KNOWLEDGE-AND-BOUNDS |")]
    if len(hits) != 1:
        print(f"REFUSE: L67 found {len(hits)} times"); return 1
    j = hits[0]
    sep = " | nothing blocks it |"
    if lines[j].count(sep) != 1 or "CL-306 folded onto this row" in lines[j]:
        print("REFUSE: L67's boundary not found exactly once, or the note is already there"); return 1
    lines[j] = lines[j].replace(sep, L67_NOTE.format(N=n) + sep)
    touched.add(j)

    if len(lines) != len(before):
        print("REFUSE: line count moved"); return 1
    for idx, (a, b) in enumerate(zip(before, lines)):
        if a != b and idx not in touched:
            print(f"REFUSE: line {idx + 1} would change and is not mine"); return 1
    tmp = REG.with_suffix(".md.f10cl306tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    os.replace(tmp, REG)
    print(f"APPLIED: CL-306 status cell (line {i + 1}); L67 note (line {j + 1}); addendum {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
