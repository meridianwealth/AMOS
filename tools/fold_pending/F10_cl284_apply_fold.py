"""F10 LOOP-COST-INPUT, its last row: CL-284 folded onto L67.

Session adaptive-apex-oneclick-prod-07, 2026-10-17. Row-by-row and REFUSING:
every line this script does not own must be byte-identical before and after,
and each target must be found exactly once in its expected shape, or nothing
is written. Three cells move: CL-284's Status (OPEN -> FOLDED), L67's build
cell (a dated note appended inside it) and L69's LEFTOVERS tag for CL-284
(the ruling and the build dated inside the tag, the tag itself kept). The
ruling cell amos-assistant re-marked on 2026-10-16 is NOT touched.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

STATUS_284 = (
    "~~OPEN~~ FOLDED 2026-10-17 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (row L67, addendum {N}) - creation's "
    "LIQUID_TICK case REMOVED (ruled 2026-10-16, addendum 765, option a-prime): `derive_us_equity` charges an "
    "unregistered US name with a quote record (>= 5 pooled regular-hours samples inside the causal window, "
    "`cell_cost.quote_record` over the account's own sampler ledger) commission + the registry's p90 "
    "(R-F81-2) with the registry's live one-tick floor beneath it (R-F81-1, by the schedule's own "
    "`spread_floor_tick_usd`); otherwise THIN_ROLL regardless of volume; else FLOOR_OR_CONSTANT. "
    "Calibrated: at v2's date the derivation reproduces AMD 9.14 / CHRW 16.11 bps and the registry's all-in "
    "to 1e-6. Measured before/after on the 50 cached US names with ADV >= 1M (the old branch): 47 charged "
    "differently (44 to the 11.02 constant, Roll unidentified on a sub-bps bounce; 4 THIN_ROLL; 2 QUOTE, "
    "the registered pair); 0 judged cells carried the old case (no judged row carries any derived basis - "
    "the newest is 2026-10-14, before the 2026-10-16 opt-in). Gate re-run GREEN, 10 of 10, 6 of 6 plants RED"
)

L67_NOTE = (
    " *(2026-10-17, addendum {N}: CL-284 folded onto this row - R-CL224-1's LIQUID_TICK case removed by "
    "ruling 765; `derive_us_equity` reads the account's quote record first (`quote_record`, pooled p90 with "
    "the live tick floor), the thin rule regardless of volume second; the retired pin is replaced by its "
    "own retirement test; the gate's dated record of 2026-10-17 is cited in the addendum.)*"
)

L69_TAG_OLD = "branch still charges the floor the registry corrected - `RULING CL-284`;"
L69_TAG_NEW = ("branch still charges the floor the registry corrected - `RULING CL-284` *(ruled 2026-10-16, "
               "addendum 765; BUILT 2026-10-17 onto L67, addendum {N})*;")


def main(argv) -> int:
    if len(argv) != 2 or not argv[1].isdigit():
        print("usage: F10_cl284_apply_fold.py <addendum N>"); return 2
    n = argv[1]
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    # 1. CL-284's Status cell: the row's LAST cell must read exactly "OPEN"
    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-284** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-284 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith("| OPEN |"):
        print("REFUSE: CL-284's last cell is not OPEN"); return 1
    if "*Dated note 2026-10-16 (Hussain, via amos-assistant):* RULED" not in lines[i]:
        # the live working copy carries amos-assistant's re-mark (a vault commit
        # of it waits on Hussain); a HEAD-plus-mine blob built before that
        # commit does not - stated, never refused: the cell is not this script's
        print("NOTE: CL-284's ruling cell does not carry the assistant's re-mark (HEAD-plus-mine blob?)")
    lines[i] = lines[i][: -len("| OPEN |")] + "| " + STATUS_284.format(N=n) + " |"
    touched.add(i)

    # 2. L67's build cell: the dated note goes at the END of the cell, before
    #    the "| nothing blocks it |" boundary, which must occur exactly once
    hits = [i for i, l in enumerate(lines) if l.startswith("| L67 | DONE | CR-COST-KNOWLEDGE-AND-BOUNDS |")]
    if len(hits) != 1:
        print(f"REFUSE: L67 found {len(hits)} times"); return 1
    j = hits[0]
    sep = " | nothing blocks it |"
    if lines[j].count(sep) != 1 or "CL-284 folded onto this row" in lines[j]:
        print("REFUSE: L67's blocked-on boundary not found exactly once, or the note is already there"); return 1
    lines[j] = lines[j].replace(sep, L67_NOTE.format(N=n) + sep)
    touched.add(j)

    # 3. L69's LEFTOVERS tag for CL-284
    hits = [i for i, l in enumerate(lines) if l.startswith("| L69 | DONE | CR-US-EQUITY-SPREAD-POINT |")]
    if len(hits) != 1:
        print(f"REFUSE: L69 found {len(hits)} times"); return 1
    k = hits[0]
    if lines[k].count(L69_TAG_OLD) != 1:
        print("REFUSE: L69's CL-284 leftover tag not found exactly once"); return 1
    lines[k] = lines[k].replace(L69_TAG_OLD, L69_TAG_NEW.format(N=n))
    touched.add(k)

    # 4. PROOF: every other line byte-identical, in order, same count
    if len(lines) != len(before):
        print("REFUSE: line count moved"); return 1
    for idx, (a, b) in enumerate(zip(before, lines)):
        if a != b and idx not in touched:
            print(f"REFUSE: line {idx + 1} would change and is not mine"); return 1
    tmp = REG.with_suffix(".md.f10cl284tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    os.replace(tmp, REG)
    print(f"APPLIED: CL-284 status cell (line {i + 1}); L67 note (line {j + 1}); "
          f"L69 tag (line {k + 1}); addendum {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
