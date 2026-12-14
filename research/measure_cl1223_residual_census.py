"""CL-1223 D3 census (session A9, F257, 2026-12-14): settled Status cells that still assert an open residual.

Read-only. Reads the live register through `id_registry.build_index()` (the vault working copy), takes every CL- row's
Status cell with struck text removed (the readers' own reading), and splits the rows whose first word is NOT OPEN
(settled, to every first-word reader) by what the rest of the cell says:

  OPEN_TOKEN   an upper-case word OPEN appears after the first word (e.g. "FIXED PROVISIONAL ... Still OPEN: ...")
  PHRASE       no OPEN token, but a lower-case residual phrase from a fixed list (still open, remains open, not yet
               built, residual, waits on, left open, outstanding)
  CLEAN        neither

Each OPEN_TOKEN and PHRASE row is printed with its first 220 characters so a reader can say by eye whether the token is
an asserted residual or quoted history (a cell that says "was OPEN until ..."). That by-eye split is the census's
point: the step-1 pre-mortem says a phrase list FAILS, and this measures how badly, on our own register.

Usage: py -3.14 research/measure_cl1223_residual_census.py > research/cl946/cl1223_residual_census.txt
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance.id_registry import build_index  # noqa: E402
from adaptive_apex.governance.red_routing import _STRUCK_SPAN  # noqa: E402

OPEN_TOKEN = re.compile(r"\bOPEN\b")
PHRASES = ("still open", "remains open", "not yet built", "residual", "waits on", "left open", "outstanding")


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    idx = build_index()
    seen, out = set(), []
    counts = {"OPEN_ROW": 0, "OPEN_TOKEN": 0, "PHRASE": 0, "CLEAN": 0, "UNREADABLE": 0}
    rows = {"OPEN_TOKEN": [], "PHRASE": []}
    for i in idx.issuances:
        if not i.qualified.startswith("CL-") or i.qualified in seen:
            continue
        try:
            cell = i.cell("Status")
        except Exception:                                   # noqa: BLE001 - counted, not hidden
            counts["UNREADABLE"] += 1
            continue
        seen.add(i.qualified)
        live = _STRUCK_SPAN.sub("", cell or "").strip().lstrip("*_ ")
        if live.upper().startswith("OPEN"):
            counts["OPEN_ROW"] += 1
            continue
        first, _, rest = live.partition(" ")
        if OPEN_TOKEN.search(rest):
            k = "OPEN_TOKEN"
        elif any(p in rest.lower() for p in PHRASES):
            k = "PHRASE"
        else:
            k = "CLEAN"
        counts[k] += 1
        if k in rows:
            rows[k].append((i.qualified, first, " ".join(live.split())[:220]))
    out.append(f"CL- rows read: {len(seen)} (+{counts['UNREADABLE']} unreadable)")
    for k, v in counts.items():
        out.append(f"  {k:10s} {v}")
    for k in ("OPEN_TOKEN", "PHRASE"):
        out.append(f"\n== {k} ({len(rows[k])})")
        for local, first, text in sorted(rows[k], key=lambda r: int(r[0][3:]) if r[0][3:].isdigit() else 0):
            out.append(f"{local}\t{first}\t{text}")
    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
