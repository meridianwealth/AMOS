"""The rule programme: what is designed where, and what a building session can pick up (F142 / CL-577).

    py -3.14 tools/rule_programme.py coverage       # the (interval, market) table
    py -3.14 tools/rule_programme.py owed           # the work: BENCH a named candidate, or RESEARCH an empty cell
    py -3.14 tools/rule_programme.py wired FAMILY   # every table an admitted family must be in, and what it misses

To add a rule: research it, add it to `adaptive_apex/research/rule_library.py` `CANDIDATES`, pre-register, run
`scripts/run_rule_bench.py`, enter the verdict in `config/rule_programme.yaml`, and if it was admitted, walk `wired`
until it prints nothing. Read `research/R-CL577-rule-programme.md` first. Settings and entry are engineering's
(R-CL577-1); a gate, a threshold or a bar is Hussain's.
"""
from __future__ import annotations

import argparse
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_programme as rp  # noqa: E402


def cmd_coverage(_a) -> int:
    prog = rp.load(REPO)
    print(f"RULE COVERAGE ({prog.version}, {prog.ruling}): {rp.summary_line(prog)}")
    for c in rp.coverage(prog):
        line = f"  {c.interval:4s} {c.market:7s} {c.state:6s} designed: {', '.join(c.designed) or 'none'}"
        if c.blocked_candidates:
            line += f"; blocked: {', '.join(c.blocked_candidates)}"
        if c.refused:
            line += f"; refused: {', '.join(c.refused)}"
        print(line)
        if c.state == rp.CLOSED:
            print(f"       reopens when: {c.reopen_when}")
    return 0


def cmd_owed(_a) -> int:
    work = rp.owed(rp.load(REPO))
    for o in work:
        print(f"{o.act:8s} {o.interval:4s} {o.market:7s} {o.detail}")
    if not work:
        print("nothing owed: every cell is at its target or closed with a reason")
    return 0


def cmd_wired(a) -> int:
    gaps = rp.wiring_gaps(a.family, REPO)
    for g in gaps:
        print("MISSING", g)
    if not gaps:
        print(f"{a.family}: in every owner")
    return 1 if gaps else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("coverage")
    sub.add_parser("owed")
    sub.add_parser("wired").add_argument("family")
    a = ap.parse_args()
    return {"coverage": cmd_coverage, "owed": cmd_owed, "wired": cmd_wired}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
