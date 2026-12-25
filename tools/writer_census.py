"""Which live stores carry rows of two releases interleaved? — F107 / CL-1281.

    py -3.14 tools/writer_census.py                 # the live tree's data/
    py -3.14 tools/writer_census.py --data DIR      # any data directory
    py -3.14 tools/writer_census.py --json

A READING of the per-row `release` stamps (`adaptive_apex/governance/
writer_census.py`): each store where a release wrote again after another had,
annotated when a rollback act names that pair (an annotation: every return is
counted). Reads only; writes nothing.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.governance import writer_census as WC  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", help="a data directory (default: the live tree's data/)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    live = str(LR.live_root(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    data = a.data or os.path.join(live, "data")
    out = WC.census(data, rollbacks=WC.rollback_pairs(live))
    if a.json:
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0
    st = out["stores"]
    print(f"{len(st)} store(s) under {data} carry a return to an earlier release")
    for rel, v in sorted(st.items()):
        print(f"  {rel}: {len(v['returns'])} return(s); releases {', '.join(v['releases'])}")
        for b in v["returns"][:6]:
            note = " (a rollback act names this pair; the act has a date, not a time)" if b["rollback_act"] else ""
            print(f"      rows {b['first']}-{b['last']} {b['release']} after {b['after']}{note}")
    if out["skipped"]:
        print(f"  skipped (over {WC.MAX_BYTES // (1024 * 1024)} MB or unreadable): {', '.join(out['skipped'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
