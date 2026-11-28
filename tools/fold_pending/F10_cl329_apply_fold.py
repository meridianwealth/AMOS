r"""F10 / CL-329 (2026-10-19, session adaptive-apex-oneclick-prod-07): mark CL-329 FOLDED onto
`L67 CR-COST-KNOWLEDGE-AND-BOUNDS` on the vault fault log — the Status cell only.

    py -3.14 tools/fold_pending/F10_cl329_apply_fold.py <addendum N> [--write] [--vault PATH]

Proves every other line byte-identical and refuses on any mismatch; builds the whole text
before the open and replaces durably (F52).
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
ROW = "CL-329"


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells")
    if c[STATUS_COL].strip() != "OPEN |":
        raise SystemExit(f"{ROW}: Status cell is {c[STATUS_COL].strip()!r}, not 'OPEN |' — refusing")
    c[STATUS_COL] = (f"~~OPEN~~ FOLDED 2026-10-19 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (row L67, addendum {n}) "
                     f"— creation's fx floor on the registry's MINIMUM form (`cost_registry.minimum_form`): "
                     f"8.0 bps at USD 5,000, not 8.4; two pins re-pointed, one shown invariant; no live "
                     f"judged charge moved (the floor bound on 0 of 2 rows) |")
    out = list(lines)
    out[i] = " | ".join(c)
    built = "\n".join(out)
    diff = [(a, b) for a, b in zip(lines, out) if a != b]
    assert len(lines) == len(out) and len(diff) == 1, "exactly one row changes"
    ca, cb = RR.row_cells(diff[0][0]), RR.row_cells(diff[0][1])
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
    print(ROW, "->", RR.row_cells(RR.find_row(built, ROW)[1])[STATUS_COL][:120])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime.durable_replace import replace
    tmp = str(path) + ".f10.tmp"
    with open(tmp, "wb") as fh:
        fh.write(built.encode("utf-8"))
    replace(tmp, str(path))
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
