"""CL-788 (F46-REGISTER-SHAPE-UNWATCHED), station 1 measurement: every splitter of the
fault log (vault 05-build/open-items.md) read against the register's own cell parser,
`adaptive_apex.governance.id_registry._cells`, on the live file and on planted rows.

Read-only. Run:  py -3.14 research/measure_cl788_fault_log_splitters.py [VAULT]

The oracle is `_cells` (escape-aware, GFM 4.10). Each splitter's cells are compared on the
three cells a reader routes by: the id (col 0), Needs a ruling (col 7) and Status (col 9),
after un-escaping `\\|` in the splitter's output (a raw splitter keeps the escape bytes;
that is a difference of bytes, not of routing).
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance.id_registry import _cells as oracle          # noqa: E402
from adaptive_apex.governance.vault_path import vault_root                  # noqa: E402
from scripts.backfill_external_discoveries import split_row as backfill     # noqa: E402

WIDTH = 10


def s_rulings(line):            # adaptive_apex/alerts/rulings.py _fault_rows
    c = [x.strip() for x in line.split(" | ")]
    c[0] = c[0].strip("| *")
    c[-1] = c[-1].strip(" |")
    return c


def s_ruling_record(line):      # adaptive_apex/governance/ruling_record.py row_cells
    c = [x.strip() for x in line.split(" | ")]
    c[0] = c[0].strip("| *")
    c[-1] = c[-1].strip(" |")
    return c


def s_role_cases(line):         # adaptive_apex/governance/role_cases.py candidates
    return [c.strip() for c in line.strip().strip("|").split(" | ")]


def s_struck_list(line):        # adaptive_apex/health/struck_list.py _cells (no escape)
    return [c.strip() for c in line.strip().strip("|").split("|")]


def s_backfill(line):           # scripts/backfill_external_discoveries.py split_row
    return backfill(line, WIDTH)


SPLITTERS = {"rulings._fault_rows": s_rulings, "ruling_record.row_cells": s_ruling_record,
             "role_cases.candidates": s_role_cases, "struck_list._cells": s_struck_list,
             "backfill.split_row": s_backfill}


def key(cells):
    def g(i):
        return cells[i].replace("\\|", "|").strip(" *|") if i < len(cells) else None
    return (g(0), g(7), g(WIDTH - 1) if len(cells) >= WIDTH else None)


def compare(lines, label):
    rows = [l.rstrip("\n") for l in lines if l.startswith("| **CL-")]
    print(f"\n== {label}: {len(rows)} fault rows")
    shape = {"oracle != 10 cells": 0, "rows with an escaped pipe": 0, "rows with a bare in-cell pipe": 0}
    for r in rows:
        o = oracle(r)
        if len(o) != WIDTH:
            shape["oracle != 10 cells"] += 1
        if "\\|" in r:
            shape["rows with an escaped pipe"] += 1
    print("   shape:", {k: v for k, v in shape.items() if k != "rows with a bare in-cell pipe"})
    for name, fn in SPLITTERS.items():
        bad, short = [], 0
        for r in rows:
            o = oracle(r)
            c = fn(r)
            if len(c) < WIDTH:
                short += 1
            # rulings.py keeps only rows with >= 10 cells and reads c[7], c[9]: compare those
            if key(c) != key(o):
                bad.append(key(o)[0])
        print(f"   {name:26s} disagree on id/needs/status: {len(bad):3d}   (<10 cells: {short})"
              + (f"   e.g. {bad[:6]}" if bad else ""))
    return rows


PLANT_BASE = ("| **CL-9001** | fault text | `x.py` | today | evidence | why | eng | "
              "**YES** — Hussain's call | — | OPEN |")
PLANTS = {
    "GREEN twin (as written today)": PLANT_BASE,
    "GREEN escaped pipe in Evidence": PLANT_BASE.replace("| evidence |", "| `|e| \\| 2` |"),
    "RED bare ' | ' in Evidence (unescaped)": PLANT_BASE.replace("| evidence |", "| a | b |"),
    "RED bare '|x|' in Fault (abs value)": PLANT_BASE.replace("| fault text |", "| fault |x|>2 |"),
    "RED tight separators (re-render, no pad)": PLANT_BASE.replace(" | ", "|"),
    "RED escaped ' \\| ' in Why": PLANT_BASE.replace("| why |", "| a \\| b |"),
}


def plants():
    print("\n== plants: does each splitter route the plant as the oracle does? (id, needs, status)")
    for name, line in PLANTS.items():
        o = key(oracle(line))
        row = "  ".join(f"{k.split('.')[0][:13]}={'ok' if key(fn(line)) == o else 'WRONG'}"
                        for k, fn in SPLITTERS.items())
        print(f"   {name:44s} oracle cells={len(oracle(line)):2d}  {row}")


def main():
    vault = sys.argv[1] if len(sys.argv) > 1 else str(vault_root())
    path = os.path.join(vault, "05-build", "open-items.md")
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    rows = compare(lines, path)
    bare = [oracle(r)[0] for r in rows if len(oracle(r)) > WIDTH]
    print("   rows the oracle reads with MORE than 10 cells (a bare pipe):", bare or "none")
    plants()


if __name__ == "__main__":
    main()
