r"""F26 fold (2026-11-03, session adaptive-apex-oneclick-prod-8a): CL-465 RULED (R-CL465-1, Hussain "yes", ledger
addendum 1039) and BUILT (161655a0). Two cells of the one row change:

* `Needs a ruling` keeps everything it says and gains a dated RULED disposition citing 1039 — `tools/record_ruling.py`
  refuses this cell because its lead is the struck "no" before **YES**, and amos-assistant asked that the fold cite
  1039 itself;
* `Status` becomes FIXED, disposed FOLDED_DONE (no register row), citing the build and the fold's note.

    py -3.14 tools/fold_pending/F26_cl465_fold.py [--in FILE] [--stdout] [--write]

Proves every other line byte-identical and every other cell of the row unchanged, that the sitting's reader
(`alerts.rulings.ruling_cell`) classes the new ruling cell RULED, and that the register stays SOUND; builds the whole
text before writing and replaces durably (F52).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts.rulings import RULED, ruling_cell        # noqa: E402
from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance import ruling_record as RR             # noqa: E402
from adaptive_apex.governance.vault_path import vault_root           # noqa: E402

ROW = "CL-465"
NEEDS_COL, STATUS_COL = 7, 9
DISPOSITION = (' *Dated note 2026-11-03:* RULED by Hussain, "yes", option 1 (R-CL465-1, addendum 1039): the gate is '
               "amended by ruling to run both venue shapes at the bot's own K; built in 161655a0.")
STATUS = ("~~OPEN~~ FIXED 2026-11-03 (addendum 1034 and its dated note), as R-CL465-1 was ruled (1039): the order-race "
          "gate runs a Kraken-faithful venue and the no-echo venue at account_sync's K, CL-179's signature read "
          "KNOWN_CL179 and its gap named, the oracle pinned (161655a0); GREEN with eight of eight plants RED; disposed "
          "FOLDED_DONE, no register row |")


def apply(text: str) -> str:
    lines = text.split("\n")
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells — refusing")
    if c[STATUS_COL].strip() != "OPEN |":
        raise SystemExit(f"{ROW}: Status is {c[STATUS_COL].strip()!r}, not 'OPEN |' — refusing")
    if "R-CL465-1, raised 2026-11-03" not in c[NEEDS_COL] or "addendum 1039" in c[NEEDS_COL]:
        raise SystemExit(f"{ROW}: the ruling cell is not the raised-and-unruled cell this fold expects — refusing")
    c[NEEDS_COL] = c[NEEDS_COL].rstrip() + DISPOSITION
    c[STATUS_COL] = STATUS
    out = list(lines)
    out[i] = " | ".join(c)
    built = "\n".join(out)
    assert len(out) == len(lines)
    for k, (a, b) in enumerate(zip(lines, out)):
        if k == i:
            ca, cb = RR.row_cells(a), RR.row_cells(b)
            assert len(ca) == len(cb)
            assert all(ca[m] == cb[m] for m in range(len(ca)) if m not in (NEEDS_COL, STATUS_COL)), \
                "a cell other than the ruling and the status changed"
        else:
            assert a == b, f"line {k + 1} changed"
    cls, why = ruling_cell(RR.row_cells(built.split("\n")[i])[NEEDS_COL])
    if cls != RULED:
        raise SystemExit(f"the sitting would read the ruling cell {cls} ({why!r}), not RULED — refusing")
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    path = vault_root() / RR.OPEN_ITEMS_REL
    text = Path(a.src or path).read_bytes().decode("utf-8")
    built = apply(text)
    if a.stdout:
        sys.stdout.buffer.write(built.encode("utf-8"))
        return 0
    cells = RR.row_cells(RR.find_row(built, ROW)[1])
    print(ROW, "ruling ->", ruling_cell(cells[NEEDS_COL])[0], "| status ->", cells[STATUS_COL][:90])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
