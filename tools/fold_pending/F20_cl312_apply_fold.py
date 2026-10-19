"""F20-HEALTH-ESTATE / CL-312: the fault row's cells and a dated note on the
register row it folds onto, I12 HC-WIRED-REACH. Session prod-2f, 2026-10-19.
Row-by-row and REFUSING: every line this script does not own must be
byte-identical before and after, and each target must be found exactly once
in its expected shape, or nothing is written.

    py -3.14 tools/fold_pending/F20_cl312_apply_fold.py [--target PATH] [--addendum N]

`--target` applies to a copy (a HEAD-plus-mine blob built from `git show`)
instead of the live register; the live register is the default.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"
ROW = "HC-WIRED-REACH"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=str(REG))
    ap.add_argument("--addendum", default="794")
    a = ap.parse_args()
    target = Path(a.target)
    n = a.addendum
    raw = target.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    def one(prefix: str) -> int:
        hits = [i for i, l in enumerate(lines) if l.startswith(prefix)]
        if len(hits) != 1:
            raise SystemExit(f"REFUSED: {prefix!r} found {len(hits)} times")
        return hits[0]

    # ---- the fault row: ruling-cell note, disposition, Status OPEN -> FOLDED
    i = one("| **CL-312** |")
    row = lines[i].rstrip()
    parts = row.rsplit("|", 3)
    if len(parts) != 4 or parts[3] != "" or parts[2].strip() != "OPEN":
        raise SystemExit(f"REFUSED: CL-312 does not end with an OPEN status cell: {row[-60:]!r}")
    prefix, disp = parts[0], parts[1].strip()
    pre, ruling = prefix.rsplit("|", 1)
    note = (f"*Dated note 2026-10-19 (prod-2f):* FIXED — the citation scan reads a SITE, never a "
            f"sentence: a DECLARED name (a module stem or a def/class under the code roots) is reached "
            f"only by a REFERENCE in the closure (an identifier, an import, its own module, an exact key), "
            f"and its prose sites there are listed as `prose_in_closure`; a name nothing declares keeps the "
            f"citation channel and its row says `reach_basis: citation`. Replanting either 2026-10-17 "
            f"sentence moves no grade (`tests/test_cl312_citation_site.py`); zero live grades moved. The "
            f"receipt this row names, `HC.wired_reach`, exists nowhere — the receipt is `H35a.requirements`. "
            f"Gate `scripts/mc_cl312_citation_site.py` GREEN, 4 of 4 plants RED; row I12, addendum {n}.")
    disp_new = "I12" if disp == "—" else f"I12 {disp}"
    fold = f"~~OPEN~~ FOLDED 2026-10-19 onto `{ROW}` (row I12, addendum {n})"
    lines[i] = f"{pre}|{ruling.rstrip()} {note} | {disp_new} | {fold} |"
    touched.add(i)

    # ---- the register row I12: a dated note in its Status cell, the source addenda
    j = one("| I12 | DONE | HC-WIRED-REACH |")
    cells = lines[j].split("|")
    if len(cells) != 15 or cells[6].strip() != "BUILT 2026-10-02 (addendum 506)" \
            or cells[13].strip() != "496, 506":
        raise SystemExit(f"REFUSED: I12 is not in the expected shape: {[c.strip()[:40] for c in cells]}")
    cells[6] = (" BUILT 2026-10-02 (addendum 506). *Dated note 2026-10-19 (prod-2f):* CL-312 fixed "
                "under this row — reach is by SITE: a declared name by a reference, a name nothing "
                f"declares by its citation, said on every row as `reach_basis`; zero live grades moved "
                f"(addendum {n}) ")
    cells[13] = f" 496, 506, {n} "
    lines[j] = "|".join(cells)
    touched.add(j)

    after_wo = [l for k, l in enumerate(lines) if k not in touched]
    before_wo = [l for k, l in enumerate(before) if k not in touched]
    if len(lines) != len(before) or after_wo != before_wo:
        raise SystemExit("REFUSED: a line this script does not own would change")
    out = nl.join(lines).encode("utf-8")
    tmp = target.with_suffix(target.suffix + ".cl312tmp")
    tmp.write_bytes(out)
    os.replace(tmp, target)
    print(f"applied: CL-312 cells (line {i + 1}), I12 dated note (line {j + 1}); "
          f"{len(before)} lines unchanged in count; target {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
