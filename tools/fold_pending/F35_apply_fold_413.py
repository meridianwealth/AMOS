r"""F35 sixth fold (2026-10-28, session adaptive-apex-oneclick-prod-e0): mark CL-413 FIXED on the vault fault log,
in the shape its folded siblings (CL-307, CL-313, CL-394) carry — the Status cell only; no register row is owed.

    py -3.14 tools/fold_pending/F35_apply_fold_413.py <addendum N> [--in FILE] [--stdout] [--write]

`--in` reads another version of the register (the vault HEAD's, for a HEAD-plus-mine blob); `--stdout` prints the
built text instead of writing the vault (the caller redirects it to a scratch file). Proves every other line byte-identical and refuses on any mismatch (the
L09 rule); builds the whole text before the open and replaces durably (F52).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance import ruling_record as RR             # noqa: E402
from adaptive_apex.governance.vault_path import vault_root           # noqa: E402

STATUS_COL = 9
ROW = "CL-413"


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    out = list(lines)
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells")
    if c[STATUS_COL].strip() != "OPEN |":
        raise SystemExit(f"{ROW}: Status cell is {c[STATUS_COL].strip()!r}, not 'OPEN |' — already marked? refusing")
    c[STATUS_COL] = (f"~~OPEN~~ FIXED 2026-10-28 (F35, addendum {n}): a partial word is scoped to its sentence "
                     f"(`ruling_record.whole_reading`); ids only from ruled sentences, an id-less qualifier refuses, "
                     f"a scoped reading binds only its own quote |")
    out[i] = " | ".join(c)
    built = "\n".join(out)
    diff = [(a, b) for a, b in zip(lines, out) if a != b]
    assert len(lines) == len(out) and len(diff) == 1, "exactly the one row changes"
    ca, cb = RR.row_cells(diff[0][0]), RR.row_cells(diff[0][1])
    assert ca[:STATUS_COL] == cb[:STATUS_COL], "only the Status cell changes"
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("addendum", type=int)
    ap.add_argument("--in", dest="src")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    path = vault_root() / RR.OPEN_ITEMS_REL
    text = Path(a.src or path).read_bytes().decode("utf-8")
    built = apply(text, a.addendum)
    if a.stdout:
        sys.stdout.buffer.write(built.encode("utf-8"))
        return 0
    print(ROW, "->", RR.row_cells(RR.find_row(built, ROW)[1])[STATUS_COL])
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
