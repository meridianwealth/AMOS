r"""F07 second fold (2026-11-02, session adaptive-apex-oneclick-prod-2f): mark CL-475 and CL-488 FIXED on the vault
fault log, folded onto L95 `CR-HUNT-ALLOCATOR-LEARNER`, and add one dated sentence to L95's own cell saying the two
rows it carried as a ruling are ruled (R-CL475-1, addendum 1024) and built.

    py -3.14 tools/fold_pending/F07_cl475_apply.py <addendum N> [--in FILE] [--stdout] [--write]

`--in` reads another version of the register (the vault HEAD's, for a HEAD-plus-mine blob); `--stdout` prints the
built text. Proves every other line byte-identical and every other cell of the three rows unchanged; builds the
whole text before writing and replaces durably (F52).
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
ROW = "L95"
ROW_TEXT_COL = 5


def statuses(n: int) -> dict:
    return {
        "CL-475": (f"~~OPEN~~ FIXED 2026-11-02 (addendum {n}), folded onto {ROW} `CR-HUNT-ALLOCATOR-LEARNER`, as "
                   "R-CL475-1 was ruled (1024): no worker pool; an intraday instrument whose arm has spent the "
                   "sweep's cells is not prepared (`sweep_preparation.should_prepare`, 6,380 to 1,290 preparations on "
                   "tick 288's shape), the daily interval always is, and the gate record is carried across restarts "
                   "with each verdict's day |"),
        "CL-488": (f"~~OPEN~~ FIXED 2026-11-02 (addendum {n}), folded onto {ROW} `CR-HUNT-ALLOCATOR-LEARNER`, as "
                   "R-CL475-1 was ruled (1024): the budget is DAILY, the daily arms at capacity from the live arm "
                   "table (`hunt_allocation.day_budget`, 1,337 on 2026-11-02, restated on every plan with its "
                   "terms), each sweep spending what the run day has left (`spent_on_day`) |"),
    }


def row_sentence(n: int) -> str:
    return (f" 2026-11-02 (addendum {n}): the two rows its LEFTOVERS carried as a ruling, CL-475 and CL-488, were "
            "RULED as R-CL475-1 (addendum 1024) and BUILT: `hunt_allocation.day_budget` / `spent_on_day` and "
            "`adaptive_apex/research/sweep_preparation.py`, gate `scripts/mc_cl475_daily_budget.py`, tests "
            "`tests/test_cl475_daily_budget.py`.")


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    out = list(lines)
    changed = {}
    for row_id, cell in statuses(n).items():
        i, line = RR.find_row(text, row_id)
        c = RR.row_cells(line)
        if len(c) != 10:
            raise SystemExit(f"{row_id}: {len(c)} cells")
        if c[STATUS_COL].strip() != "OPEN |":
            raise SystemExit(f"{row_id}: Status cell is {c[STATUS_COL].strip()!r}, not 'OPEN |' — refusing")
        c[STATUS_COL] = cell
        out[i] = " | ".join(c)
        changed[i] = (row_id, STATUS_COL)
    j = [k for k, l in enumerate(out) if l.startswith(f"| {ROW} ")]
    if len(j) != 1:
        raise SystemExit(f"{ROW} found {len(j)} times — refusing")
    rc = RR.row_cells(out[j[0]])
    if "R-CL475-1" in rc[ROW_TEXT_COL]:
        raise SystemExit(f"{ROW} already carries the sentence — refusing")
    rc[ROW_TEXT_COL] = rc[ROW_TEXT_COL].rstrip() + row_sentence(n)
    out[j[0]] = " | ".join(rc)
    changed[j[0]] = (ROW, ROW_TEXT_COL)
    built = "\n".join(out)
    assert len(out) == len(lines)
    for k, (a, b) in enumerate(zip(lines, out)):
        if k in changed:
            ca, cb = RR.row_cells(a), RR.row_cells(b)
            col = changed[k][1]
            assert len(ca) == len(cb)
            assert all(ca[m] == cb[m] for m in range(len(ca)) if m != col), \
                f"{changed[k][0]}: a cell other than {col} changed"
        else:
            assert a == b, f"line {k + 1} changed"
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
    for row_id in statuses(a.addendum):
        print(row_id, "->", RR.row_cells(RR.find_row(built, row_id)[1])[STATUS_COL][:110])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
