"""F91: CL-315's two cells, FIXED onto L72 in the act that logged it (LEFTOVERS rule 1e).
Session adaptive-apex-oneclick-prod-18, 2026-10-17, addendum 785's dated note.
REFUSING: CL-315 found once with the door's tail, every other line byte-identical.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"
OLD_TAIL = "| — | OPEN |"
NEW_TAIL = ("| L72 | ~~OPEN~~ FIXED 2026-10-17 in d021d01, folded onto `CR-SESSION-ACCOUNTABILITY` "
            "(row L72, addendum 785) |")


def main() -> int:
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-315** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-315 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith(OLD_TAIL):
        print(f"REFUSE: CL-315's tail is not the door's: {lines[i][-80:]!r}"); return 1
    lines[i] = lines[i][: -len(OLD_TAIL)] + NEW_TAIL
    if any(a != b for j, (a, b) in enumerate(zip(before, lines)) if j != i) or len(lines) != len(before):
        print("REFUSE: another line would change"); return 1
    tmp = REG.with_suffix(".md.f91tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(REG))
    print(f"WROTE CL-315's two cells; {len(before) - 1} other lines proven identical")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.exit(main())
