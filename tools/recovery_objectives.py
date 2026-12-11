r"""The live stores' declared recovery objectives against what the backup record achieves
(F104 / CL-1198, R-CL1198-1, PROVISIONAL). Read-only.

    py -3.14 tools/recovery_objectives.py [--root TREE] [--census] [--now EPOCH] [--json]

TREE defaults to this repository's root. NOW defaults to the newest record row's epoch, so the
tool reads no wall clock. `--census` walks `data/` (the vendor cache excluded, as the copy excludes
it) and counts each store under its group, or as unclassified. The table and its limits are
`adaptive_apex/governance/recovery_objectives.py`'s docstring.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def census_paths(tree: str):
    data = os.path.join(tree, "data")
    for d, dirs, files in os.walk(data):
        rel_d = os.path.relpath(d, tree).replace("\\", "/")
        if rel_d == "data/cache" or rel_d.startswith("data/cache/"):
            dirs[:] = []
            continue
        for f in files:
            yield f"{rel_d}/{f}"


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    from adaptive_apex.governance import recovery_objectives as RO
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--census", action="store_true")
    ap.add_argument("--now", type=float, default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    path = os.path.join(a.root, RO.RECORD_REL)
    if not os.path.exists(path):
        print(f"no backup record at {path}: nothing is declared against anything")
        return 1
    rows = RO.load_rows(path)
    now = a.now if a.now is not None else max(float(r.get("epoch") or 0) for r in rows)
    out = RO.assess(rows, now, census=list(census_paths(a.root)) if a.census else None)
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        print(RO.render(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
