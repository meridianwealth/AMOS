"""F91: CL-314 FOLDED (ruled, addendum 792; built 2ac5e37), and CL-323 / CL-324
FIXED in 2ac5e37 (logged in the same act, LEFTOVERS rule 1e), all onto L72.
Session adaptive-apex-oneclick-prod-18, 2026-10-19.
REFUSING: each id found once with the door's tail, every other line byte-identical.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"
OLD_TAIL = "| — | OPEN |"
TAILS = {
    "CL-314": ("| L72 | ~~OPEN~~ FOLDED 2026-10-19: RULED by Hussain (addendum 792, option a), "
               "built in 2ac5e37 onto `CR-SESSION-ACCOUNTABILITY` (row L72) |"),
    "CL-323": ("| L72 | ~~OPEN~~ FIXED 2026-10-19 in 2ac5e37, folded onto "
               "`CR-SESSION-ACCOUNTABILITY` (row L72) |"),
    "CL-324": ("| L72 | ~~OPEN~~ FIXED 2026-10-19 in 2ac5e37, folded onto "
               "`CR-SESSION-ACCOUNTABILITY` (row L72) |"),
}


def main() -> int:
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    changed = []
    for cid, tail in TAILS.items():
        hits = [i for i, l in enumerate(lines) if l.startswith(f"| **{cid}** |")]
        if len(hits) != 1:
            print(f"REFUSE: {cid} found {len(hits)} times"); return 1
        i = hits[0]
        if not lines[i].endswith(OLD_TAIL):
            print(f"REFUSE: {cid}'s tail is not the door's: {lines[i][-80:]!r}"); return 1
        lines[i] = lines[i][: -len(OLD_TAIL)] + tail
        changed.append(i)
    if len(lines) != len(before) or any(a != b for j, (a, b) in enumerate(zip(before, lines))
                                        if j not in changed):
        print("REFUSE: another line would change"); return 1
    out = nl.join(lines).encode("utf-8")
    tmp = REG.with_suffix(".md.f91tmp")
    tmp.write_bytes(out)
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(REG))
    print(f"WROTE {', '.join(TAILS)}'s two cells; {len(before) - len(changed)} other lines proven identical")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.exit(main())
