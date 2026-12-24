"""Is a register row's fix in the code the standing loops run? F295 / CL-1285.

    py -3.14 scripts/fix_adoption.py                 # the census: counts by reach, the carrying release
    py -3.14 scripts/fix_adoption.py --row CL-1285   # one row: its cited commits and their reach
    py -3.14 scripts/fix_adoption.py --json OUT      # every row's reach, written to OUT

Reads the live tree's adopted release (`data/governance/releases.json`), the built releases beside
it, the live tree's git history and the vault's fault log. Writes nothing unless --json is given.
The module is `adaptive_apex/governance/fix_adoption.py`; read its docstring.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance import fix_adoption as FA  # noqa: E402
from adaptive_apex.governance.live_root import live_root  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--row", help="one row, e.g. CL-1285")
    ap.add_argument("--json", help="write every row's reach to this path")
    ap.add_argument("--named", type=int, default=FA.NAMED_MAX, help="rows named before a count")
    a = ap.parse_args(argv)
    try:
        c = FA.read_census(live_root(a.root))
    except LookupError as e:
        print(f"UNREAD: {e}")
        return 2
    if a.row:
        hit = [r for r in c.reaches if r.row == a.row]
        if not hit:
            print(f"{a.row}: not read (its Status reads OPEN, or the row is absent or of unknown shape)")
            return 1
        r = hit[0]
        print(f"{r.row} {r.word}: {r.state} against {c.adopted_release} ({(c.adopted_commit or '')[:9]})")
        for s in r.cited:
            tag = ("outside" if s in r.outside else "off line" if s in r.off_line
                   else "outside, a record only (set aside)" if s in r.record_only else "in release")
            print(f"  {s[:9]} {tag}")
        if r.state in (FA.NOT_ADOPTED, FA.PARTLY):
            print(f"  carried by: {r.carried_by or 'no built release yet'}")
        return 0
    for line in FA.describe(c, named=a.named):
        print(line)
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"adopted_release": c.adopted_release, "adopted_commit": c.adopted_commit,
                       "line_commit": c.line_commit, "built": list(c.built),
                       "rows": [asdict(r) for r in c.reaches]}, indent=1), a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
