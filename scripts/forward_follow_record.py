"""F230 / CL-880: write the forward record of every judged daily creation cell, as of a date.

    py -3.14 scripts/forward_follow_record.py --as-of 2026-11-20 [--root PATH]

Reads the judged-row stores and the daily series cache under `--root` (default: the live tree,
`governance/live_root.live_root`), never fetches, and writes ONE dated record,
`data/health/forward_follow/run_<as-of>.json`, through `forward_separation.write_forward_record`.
Record only: nothing reads it but H45's live half (`forward_separation.live_receipts`), which decides
nothing. Takes about 20 minutes over the 3,353 daily cells of 2026-11-20 (measured, 976f85a5's walk).
"""
from __future__ import annotations

import argparse
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    from adaptive_apex.health import forward_separation as FS
    if a.root:
        root = pathlib.Path(a.root)
    else:
        from adaptive_apex.governance.live_root import live_root
        root = pathlib.Path(live_root())
    rec = FS.build_record(root, as_of=a.as_of, run_on=a.as_of)
    path = FS.write_forward_record(rec, root)
    print(f"forward record: {rec['cells_total']} cells, depth {rec['depth']}, "
          f"excluded and counted {rec['excluded_and_counted']} -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
