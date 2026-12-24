"""F306 / CL-1315: does a family's holdout Sharpe fall as its free-parameter
count rises? Reads the creation judge's own rows and prints the family-level
profile of `adaptive_apex/research/complexity_record.profile`.

    py -3.14 scripts/complexity_profile.py --root <tree> --seed 1315 [--out PATH]

Each cell's FIRST judged row is used (later rows are re-reads of a holdout
already seen). A row written since CL-1315 carries its own `complexity` block;
an older row's count is recomputed from TODAY's registered grid
(`run_specifications.GRIDS`) and the output says which source each reading
stood on. Recorded and recomputed rows are never mixed in one reading: a grid
that changed between them would give one family two counts. Gates nothing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from adaptive_apex.research import complexity_record as cx  # noqa: E402

STORES = ("bg_failures.jsonl", "bg_passes.jsonl")


def _grid_counts() -> dict:
    import run_specifications as rs
    out = {}
    for fam, entry in rs.GRIDS.items():
        grid = list(entry[0]) if isinstance(entry, tuple) else list(entry)
        try:
            rec = cx.record(grid, judged_object="recomputed")
        except cx.ComplexityMisuse:
            continue
        out[fam] = (rec["parameter_count"], rec["axis_count"])
    return out


def cells(root: Path) -> dict:
    """First judged read per (family, instrument, interval), split by source."""
    counts = _grid_counts()
    seen, by_source, unread = set(), {"recorded": [], "recomputed": []}, 0
    for name in STORES:
        path = root / "data" / "loop_state" / name
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    unread += 1
                    continue
                fam = row.get("family")
                s = (row.get("g2_inputs") or {}).get("sharpe")
                key = (fam, row.get("instrument"), row.get("interval"))
                if fam is None or s is None or key in seen:
                    continue
                seen.add(key)
                block = row.get(cx.ROW_KEY)
                if isinstance(block, dict) and block.get("parameter_count") is not None:
                    by_source["recorded"].append({
                        "family": fam, "parameter_count": block["parameter_count"],
                        "axis_count": block.get("axis_count"), "holdout_sharpe": s})
                elif fam in counts:
                    k, a = counts[fam]
                    by_source["recomputed"].append({
                        "family": fam, "parameter_count": k, "axis_count": a,
                        "holdout_sharpe": s})
    return {"sources": by_source, "unreadable_lines": unread}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=REPO)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--permutations", type=int, default=4000)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    got = cells(a.root)
    report = {"root": str(a.root), "unreadable_lines": got["unreadable_lines"]}
    for source, rows in got["sources"].items():
        report[source] = (cx.profile(rows, seed=a.seed, permutations=a.permutations)
                          if rows else {"reading": "INSUFFICIENT", "cells": 0,
                                        "reason": f"no {source} rows"})
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.runtime.durable_replace import write_text
        write_text(a.out, text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
