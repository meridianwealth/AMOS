r"""F65 fold (2026-11-03, session adaptive-apex-oneclick-prod-8a): CL-203 RULED (R-CL203-1, Hussain "yes", ledger
addendum 1046). Two cells of the one row change:

* `Needs a ruling`: its "no" is struck (the row was logged needing none; the question arose at the build, when F59's
  gate read RED on live code) and it reads **YES** with a dated RULED disposition citing 1046 — the cell writer left
  it, having no YES lead, and amos-assistant asked that the fold cite 1046 itself;
* `Status` becomes FIXED, disposed FOLDED_DONE (no register row), citing the measurement and the ruling.

    py -3.14 tools/fold_pending/F65_cl203_fold.py [--in FILE] [--stdout] [--write]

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

ROW = "CL-203"
NEEDS_COL, STATUS_COL = 7, 9
DISPOSITION = ("~~no~~ **YES** — R-CL203-1, raised 2026-11-03 at the F65 build: F59's gate reads RED on live code "
               "since F60 bounded the labeller, and accepting a RED is a ruling (CL-444)."
               ' *Dated note 2026-11-03:* RULED by Hussain, "yes", option 1 (R-CL203-1, addendum 1046): the '
               "occasion's statistic A0 stays as built, F59's gate is accepted RED under the CL-444 route, F65's gate "
               "pins the over-size side, and re-registering F59's gate is its own row (CL-516).")
STATUS = ("~~OPEN~~ FIXED 2026-11-03 (addendum 1054), as R-CL203-1 was ruled (1046): the occasion's size "
          "MEASURED on persistent and long-memory worlds at the live labeller (research/R-F65-occasion-size-long-"
          "memory.md; A0 inside alpha on the data-like classes, no arm passes, ac05e54f), the size domain carried in "
          "coverage_test's docstring, scripts/mc_f65_occasion_size.py the standing over-size gate, F59's gate "
          "ACCEPTED RED in accepted_reds; disposed FOLDED_DONE, no register row |")


def apply(text: str) -> str:
    lines = text.split("\n")
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells — refusing")
    if c[STATUS_COL].strip() != "OPEN |":
        raise SystemExit(f"{ROW}: Status is {c[STATUS_COL].strip()!r}, not 'OPEN |' — refusing")
    if c[NEEDS_COL].strip() != "no":
        raise SystemExit(f"{ROW}: the ruling cell is {c[NEEDS_COL].strip()[:60]!r}, not 'no' — refusing")
    c[NEEDS_COL] = DISPOSITION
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
