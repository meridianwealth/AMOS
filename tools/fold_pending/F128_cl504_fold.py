r"""F128 fold (2026-11-04, session adaptive-apex-oneclick-prod-e0): CL-504 BUILT, disposed FOLDED_DONE, no register
row. Only the row's Status cell changes; its other cells, and every other line, stay byte-identical.

    py -3.14 tools/fold_pending/F128_cl504_fold.py --addendum N [--in FILE] [--stdout] [--write]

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

ROW = "CL-504"
STATUS_COL = 9
STATUS = ("~~OPEN~~ FIXED 2026-11-04 (addendum {n}, commit bd2cd248): MCK.US, PSO.US, ABBN.SW, DPLM.LSE and 009150.KO "
          "registered as R-CL504-1 option B ruled, each spread point a one-sided 99% Roll-15m bound, interim, UNMEASURED "
          "and PROVISIONAL pending confirm; `CostSchedule.sell_transaction_tax_bps` carries Korea's tax on the sale; T2 "
          "prices the five only once a release carrying this is adopted, its verdict not yet re-read; "
          "`scripts/mc_cl504_bound_coverage.py`; disposed FOLDED_DONE, no register row |")


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells, refusing")
    if c[STATUS_COL].strip().rstrip("|").strip() != "OPEN":
        raise SystemExit(f"{ROW}: Status is {c[STATUS_COL].strip()[:60]!r}, not OPEN, refusing")
    c[STATUS_COL] = STATUS.format(n=n)
    out = list(lines)
    out[i] = " | ".join(c)
    built = "\n".join(out)
    ca, cb = RR.row_cells(lines[i]), RR.row_cells(out[i])
    assert len(ca) == len(cb) and all(ca[m] == cb[m] for m in range(len(ca)) if m != STATUS_COL), \
        "a cell other than the status changed"
    assert all(a == b for k, (a, b) in enumerate(zip(lines, out)) if k != i) and len(lines) == len(out)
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
    print(ROW, "status ->", RR.row_cells(RR.find_row(built, ROW)[1])[STATUS_COL][:90])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
