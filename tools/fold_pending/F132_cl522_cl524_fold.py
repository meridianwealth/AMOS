r"""F132 fold (2026-11-04, session adaptive-apex-oneclick-prod-8a): CL-522 and CL-524 FIXED, disposed FOLDED_DONE,
no register row. Only each row's Status cell changes; its other cells, and every other line, stay byte-identical.

    py -3.14 tools/fold_pending/F132_cl522_cl524_fold.py --addendum N [--in FILE] [--stdout] [--write]

Builds the whole text before writing, proves the above and that the register stays SOUND, and replaces durably (F52).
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
STATUS = {
    "CL-522": ("~~OPEN~~ FIXED 2026-11-04 (addendum {n}, commit 703c8f74): T2 parses each store once while it is "
               "unchanged, re-parsing on any change of size or mtime; the T2 run on the store of 2026-11-04 took 49.9 s "
               "at the commit before and 4.8 s after, its status file equal; one parse per run stays linear in the "
               "store, and the tail read is not taken; `scripts/mc_f132_t2_reads_and_journal.py`; disposed FOLDED_DONE, "
               "no register row |"),
    "CL-524": ("~~OPEN~~ FIXED 2026-11-04 (addendum {n}, commit 703c8f74): the T2 order path writes the one order-event "
               "journal, the intent fsynced before the send or the order refused, with the client id, the decision "
               "bar's close and price and the arrival quote, then the answer by the venue's class and the fill at the "
               "venue's time; no real order has yet run through it; `run_live_loop.py`'s lifecycle stays with CL-521, "
               "resolving an unknown order is CL-536; R-CL524-1 provisional; disposed FOLDED_DONE, no register row |"),
}


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    out = list(lines)
    touched = set()
    for row, status in STATUS.items():
        i, line = RR.find_row(text, row)
        c = RR.row_cells(line)
        if len(c) != 10:
            raise SystemExit(f"{row}: {len(c)} cells, refusing")
        if not c[STATUS_COL].strip().startswith("OPEN"):
            raise SystemExit(f"{row}: Status is {c[STATUS_COL].strip()[:60]!r}, not OPEN, refusing")
        rest = c[STATUS_COL].strip()[len("OPEN"):].strip().rstrip("|").strip()
        cell = status.format(n=n)
        if rest:                       # a dated note already in the cell stays, after the disposition
            cell = cell[:-2] + " " + rest + " |"
        c[STATUS_COL] = cell
        out[i] = " | ".join(c)
        touched.add(i)
    built = "\n".join(out)
    for k, (a, b) in enumerate(zip(lines, out)):
        if k in touched:
            ca, cb = RR.row_cells(a), RR.row_cells(b)
            assert len(ca) == len(cb) and all(ca[m] == cb[m] for m in range(len(ca)) if m != STATUS_COL), \
                "a cell other than the status changed"
        else:
            assert a == b, f"line {k + 1} changed"
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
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
    for row in STATUS:
        print(row, "status ->", RR.row_cells(RR.find_row(built, row)[1])[STATUS_COL][:90])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
