r"""RULED, NOT APPLIED — the census of held switches against the ledger's rulings (F273 / CL-1045).

    py -3.14 tools/ruled_acts.py                      # every declared switch, UNAPPLIED first, and the recall guard
    py -3.14 tools/ruled_acts.py --rows CL-979,CL-984 # only those rows' switches
    py -3.14 tools/ruled_acts.py --cluster F14-VENDOR-FETCH-AND-TIME
                                                      # that cluster's rows; exit 1 if any act is still owed

Exit 0 when nothing is UNAPPLIED, MISSING or undeclared in what was read; 1 otherwise. A reading, never a write:
the act stays with the row's owner (`adaptive_apex/governance/ruled_acts.py` says why).
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import ruled_acts as RA  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=ROOT)
    ap.add_argument("--rows", default="")
    ap.add_argument("--cluster", default="")
    a = ap.parse_args(argv)
    with open(os.path.join(a.repo, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace") as fh:
        ledger = fh.read()
    owners = RA.board_owners(a.repo)
    switches = list(RA.HELD_SWITCHES)
    if a.rows:
        want = {r.strip().upper() for r in a.rows.split(",") if r.strip()}
        switches = [s for s in switches if s.row.upper() in want]
    if a.cluster:
        switches = [s for s in switches if owners(s.row)[0] == a.cluster]
    rows = RA.census(a.repo, ledger, switches=switches, owners=owners)
    bad = [r for r in rows if r.state in (RA.UNAPPLIED, RA.MISSING)]
    print(f"RULED, NOT APPLIED: {len(bad)} of {len(rows)} declared switches owe an act or are missing")
    for r in rows:
        print(f"  {r.line()}")
    extra = [] if (a.rows or a.cluster) else RA.undeclared(a.repo)
    if extra:
        print(f"UNDECLARED held literals citing a ruling ({len(extra)}): declare each in HELD_SWITCHES or NOT_SWITCHES")
        for u in extra:
            print(f"  {u['path']}:{u['line']} {u['name']} = {u['value']!r} {u['ids']}")
    return 1 if (bad or extra) else 0


if __name__ == "__main__":
    sys.exit(main())
