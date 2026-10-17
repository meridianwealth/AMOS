"""L73 CR-RELEASE-MODEL's Item cell shortened to the register's 120-character
item rule (`tests/test_register_schema_conformance.py`
`test_every_row_built_today_is_one_line` read it at 124 the same day it was
written; session prod-c5, 2026-10-17, addendum 790's dated note). Wording
unchanged in meaning. Refusing: one cell of one line, every other line
byte-identical, or nothing is written.

    py -3.14 tools/fold_pending/F22_cl244_apply_item_fix.py [REGISTER_PATH]
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
OLD = ("| L73 | 86 | CR-RELEASE-MODEL | The standing loops ran the shared working tree: no frozen code "
       "identity, a save one restart from live (CL-244, addendum 717) |")
NEW = ("| L73 | 86 | CR-RELEASE-MODEL | The standing loops ran the shared working tree: no frozen code "
       "identity, one save from live (CL-244, addendum 717) |")


def apply(reg: Path) -> int:
    raw = reg.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    hits = [i for i, l in enumerate(lines) if l.startswith("| L73 ")]
    if len(hits) != 1:
        print(f"REFUSE: L73 found {len(hits)} times"); return 1
    i = hits[0]
    # the Order cell is GENERATED and may differ between copies: match the prefix loosely on it
    import re
    m = re.match(r"^\| L73 \| (\S+) \| CR-RELEASE-MODEL \| The standing loops ran the shared working tree: no frozen code identity, a save one restart from live \(CL-244, addendum 717\) \|", lines[i])
    if not m:
        print(f"REFUSE: L73's head is not the cell this script expects: {lines[i][:160]!r}"); return 1
    old = m.group(0)
    new = old.replace("a save one restart from live", "one save from live")
    item = new.split(" | ")[3]
    if len(item) > 120:
        print(f"REFUSE: the new Item is still {len(item)} characters"); return 1
    before = list(lines)
    lines[i] = new + lines[i][len(old):]
    for k, (a, b) in enumerate(zip(before, lines)):
        if a != b and k != i:
            print(f"REFUSE: line {k + 1} would change and is not mine"); return 1
    tmp = reg.with_suffix(".md.cl244item")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    sys.path.insert(0, str(REPO))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(reg))
    print(f"L73's Item shortened to {len(item)} characters in {reg} (line {i + 1}); every other line byte-identical")
    return 0


def main(argv) -> int:
    reg = Path(argv[1]) if len(argv) > 1 else VAULT / "05-build" / "open-items.md"
    return apply(reg)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
