"""F10 LOOP-COST-INPUT: CL-311 folded onto L67 (the kappa collector's lifecycle).

Session adaptive-apex-oneclick-prod-07, 2026-10-17. Row-by-row and REFUSING:
every line this script does not own must be byte-identical before and after,
and each target must be found exactly once in its expected shape, or nothing
is written. Three cells move: CL-311's Status (OPEN -> FOLDED), L67's
LEFTOVERS tag for the on-demand collector (dated built, the tag kept), and a
dated note appended inside L67's build cell. No cell here carries a bare pipe.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

STATUS_311 = (
    "~~OPEN~~ FOLDED 2026-10-17 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (row L67, addendum {N}) - the collector is the "
    "standing loop `kappa_collector` in `scripts/daemon_manager.py` `LOOPS` (one 30-minute PUBLIC-endpoint "
    "collection on BTC, ETH and SOL a day; registration IS the alarm, the ghost pattern carries its script, the "
    "store under data/health); `scripts/measure_kraken_kappa.py --continuous` reads the run day from the clock once "
    "per cycle at the I/O boundary and logs a failed cycle rather than raising; `kappa_estimate.newest_run_on` dates "
    "every pooled figure and the F10 gate's I9 says AS OF which run day its bound stands. The LIMIT L67 set for "
    "itself (first runs read before a loop is registered) was met by CL-306. Gate GREEN 10 of 10, 7 of 7 plants RED"
)

L67_TAG_OLD = ("the kappa collector runs on demand, not under the daemon manager - `LIMIT - by design, its first "
               "runs are read before a standing loop is registered`;")
L67_TAG_NEW = ("the kappa collector runs on demand, not under the daemon manager - `LIMIT - by design, its first "
               "runs are read before a standing loop is registered` *(read by CL-306; the loop registered 2026-10-17, "
               "CL-311, addendum {N})*;")

L67_NOTE = (
    " *(2026-10-17, addendum {N}: CL-311 folded onto this row - the kappa collector is the standing loop "
    "`kappa_collector`; R-CL223-1's bound is read as of the newest run day, a run a day from here.)*"
)


def main(argv) -> int:
    if len(argv) != 2 or not argv[1].isdigit():
        print("usage: F10_cl311_apply_fold.py <addendum N>"); return 2
    n = argv[1]
    for cell in (STATUS_311, L67_TAG_NEW, L67_NOTE):
        if cell.count("|") != cell.count("\\|"):
            print("REFUSE: a cell carries a bare pipe"); return 1
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-311** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-311 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith("| OPEN |"):
        print("REFUSE: CL-311's last cell is not OPEN"); return 1
    lines[i] = lines[i][: -len("| OPEN |")] + "| " + STATUS_311.format(N=n) + " |"
    touched.add(i)

    hits = [i for i, l in enumerate(lines) if l.startswith("| L67 | DONE | CR-COST-KNOWLEDGE-AND-BOUNDS |")]
    if len(hits) != 1:
        print(f"REFUSE: L67 found {len(hits)} times"); return 1
    j = hits[0]
    sep = " | nothing blocks it |"
    if lines[j].count(sep) != 1 or lines[j].count(L67_TAG_OLD) != 1 or "CL-311 folded onto this row" in lines[j]:
        print("REFUSE: L67's boundary or tag not found exactly once, or the note is already there"); return 1
    lines[j] = lines[j].replace(L67_TAG_OLD, L67_TAG_NEW.format(N=n)).replace(sep, L67_NOTE.format(N=n) + sep)
    touched.add(j)

    if len(lines) != len(before):
        print("REFUSE: line count moved"); return 1
    for idx, (a, b) in enumerate(zip(before, lines)):
        if a != b and idx not in touched:
            print(f"REFUSE: line {idx + 1} would change and is not mine"); return 1
    tmp = REG.with_suffix(".md.f10cl311tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    os.replace(tmp, REG)
    print(f"APPLIED: CL-311 status cell (line {i + 1}); L67 tag and note (line {j + 1}); addendum {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
