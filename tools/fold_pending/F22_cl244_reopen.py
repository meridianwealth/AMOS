"""F22 HARNESS-HYGIENE, CL-244 REOPENED by Hussain for the full fix (ledger
addendum 783, 2026-10-17): the row's Status cell returns to OPEN with the dated
note the addendum words. R-CL244-1's deploy gate stands as the interim and is
not undone; the FOLDED text is kept inside the note, never deleted.

Session adaptive-apex-oneclick-prod-c5. Row-by-row and REFUSING: every line
this script does not own must be byte-identical before and after, the target
found exactly once in its expected shape, or nothing is written. Run it on the
vault working copy, and on a HEAD copy to build the HEAD-plus-mine blob.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))

OLD_TAIL = ("| FOLDED 2026-10-16 as `CR-HARNESS-HYGIENE` (row L48, addendum 762) — a running "
            "loop is replaced only onto committed code that passes the preflight; a start is "
            "never refused and a dirty one keeps its patch |")
NEW_TAIL = ("| OPEN — REOPENED 2026-10-17 by Hussain for the full fix (addendum 783): the "
            "release model of addendum 717, built by session prod-c5 under F22; R-CL244-1's "
            "deploy gate STANDS as the interim and is not undone *(was: FOLDED 2026-10-16 as "
            "`CR-HARNESS-HYGIENE` (row L48, addendum 762) — a running loop is replaced only "
            "onto committed code that passes the preflight; a start is never refused and a "
            "dirty one keeps its patch)* |")


def apply(reg: Path) -> int:
    raw = reg.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-244** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-244 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith(OLD_TAIL):
        print("REFUSE: CL-244's Status cell is not the FOLDED cell this script expects"); return 1
    lines[i] = lines[i][: -len(OLD_TAIL)] + NEW_TAIL
    if len(lines) != len(before):
        print("REFUSE: line count moved"); return 1
    for k, (a, b) in enumerate(zip(before, lines)):
        if a != b and k != i:
            print(f"REFUSE: line {k + 1} would change and is not mine"); return 1
    tmp = reg.with_suffix(".md.cl244tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(reg))
    print(f"CL-244 Status cell REOPENED in {reg} (line {i + 1}); every other line byte-identical")
    return 0


def main(argv) -> int:
    reg = Path(argv[1]) if len(argv) > 1 else VAULT / "05-build" / "open-items.md"
    return apply(reg)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
