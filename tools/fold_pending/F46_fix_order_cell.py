"""F46 — write the GENERATED `Order` value into row L44's one cell, proved.

    py -3.14 tools/fold_pending/F46_fix_order_cell.py [--write]

`F46_apply_fold.py` inserted L44 with an EMPTY Order cell; the column is
generated and `tools/register_order.py --check` computes `DONE` for it (its
Status is BUILT). A full `--write` regenerates every row while peers are
writing (CL-151), so this writes ONLY the value `register_order._orders`
computes, into ONLY L44's Order cell, and refuses unless every other line is
byte-identical and the check reads OK afterwards. Not a hand-chosen value.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
import register_order as RO  # noqa: E402

SEQ = "L44"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    path = Path(RO.DEFAULT_REGISTER)
    raw = path.read_bytes()
    _l, header, rows, _i = RO.parse(path)
    want = RO._orders(rows)[SEQ]
    lines = raw.decode("utf-8").splitlines(keepends=True)
    hit = [i for i, l in enumerate(lines) if l.startswith(f"| {SEQ} | ")]
    if len(hit) != 1:
        raise SystemExit(f"REFUSED: {len(hit)} {SEQ} rows")
    i = hit[0]
    prefix = f"| {SEQ} |  | "
    if not lines[i].startswith(prefix):
        raise SystemExit(f"REFUSED: {SEQ}'s Order cell is not empty: {lines[i][:30]!r}")
    new = f"| {SEQ} | {want} | " + lines[i][len(prefix):]
    out = list(lines)
    out[i] = new
    assert all(out[k] == lines[k] for k in range(len(lines)) if k != i)
    with tempfile.TemporaryDirectory() as d:
        probe = Path(d) / "open-items.md"
        probe.write_bytes("".join(out).encode("utf-8"))
        if RO.check_column(probe) != 0:
            raise SystemExit("REFUSED: the check does not read OK after the fix")
    print(f"OK: {SEQ} Order '' -> {want!r} (computed by register_order._orders); "
          f"{len(lines) - 1} other lines byte-identical")
    if a.write:
        if path.read_bytes() != raw:
            raise SystemExit("REFUSED: the register moved while this ran — re-run")
        path.write_bytes("".join(out).encode("utf-8"))
        print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
