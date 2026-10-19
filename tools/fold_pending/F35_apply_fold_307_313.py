r"""F35 fourth fold (2026-10-19, session adaptive-apex-oneclick-prod-07): mark CL-307 and
CL-313 FIXED on the vault fault log, in the shape their folded siblings (CL-132, CL-196,
CL-231) carry — the Status cell only; no register row is owed (the sitting is DONE).

    py -3.14 tools/fold_pending/F35_apply_fold_307_313.py <addendum N> [--write] [--vault PATH]

Proves every other line byte-identical and refuses on any mismatch (the L09 rule);
builds the whole text before the open and replaces durably (F52).
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance import ruling_record as RR             # noqa: E402

STATUS_COL = 9


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    out = list(lines)
    for row in ("CL-307", "CL-313"):
        i, line = RR.find_row(text, row)
        c = RR.row_cells(line)
        if len(c) != 10:
            raise SystemExit(f"{row}: {len(c)} cells")
        status = c[STATUS_COL].strip()
        if status != "OPEN |":
            raise SystemExit(f"{row}: Status cell is {status!r}, not 'OPEN |' — already marked? refusing")
        c[STATUS_COL] = f"~~OPEN~~ FIXED 2026-10-19 (addendum {n}) |"
        out[i] = " | ".join(c)
    built = "\n".join(out)
    # proof: exactly two lines differ, each one of the named rows, each in its Status cell only
    diff = [(a, b) for a, b in zip(lines, out) if a != b]
    assert len(lines) == len(out) and len(diff) == 2, "exactly the two rows change"
    for a, b in diff:
        ca, cb = RR.row_cells(a), RR.row_cells(b)
        assert ca[:STATUS_COL] == cb[:STATUS_COL], "only the Status cell changes"
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("addendum", type=int)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--vault", default=os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
    a = ap.parse_args(argv)
    path = Path(a.vault) / RR.OPEN_ITEMS_REL
    text = path.read_bytes().decode("utf-8")
    built = apply(text, a.addendum)
    for row in ("CL-307", "CL-313"):
        print(row, "->", RR.row_cells(RR.find_row(built, row)[1])[STATUS_COL])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime.durable_replace import replace
    tmp = str(path) + ".f35.tmp"
    with open(tmp, "wb") as fh:
        fh.write(built.encode("utf-8"))
    replace(tmp, str(path))
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
