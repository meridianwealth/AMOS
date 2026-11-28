"""The rule programme: what is designed where, and what a building session can pick up (F142 / CL-577).

    py -3.14 tools/rule_programme.py coverage       # the (interval, market) table
    py -3.14 tools/rule_programme.py owed           # the work: BENCH a named candidate, or RESEARCH an empty cell
    py -3.14 tools/rule_programme.py wired FAMILY   # every table an admitted family must be in, and what it misses

`coverage` and `owed` count a rule only where the hunt runs it on the data day `--as-of` (default: today, read here
at the command line and passed in, never inside the fold): a paused or unwired family is listed as HELD with the
hunt's reason and does not count toward the target (CL-622). `--admitted` prints the admitted fold instead.

To add a rule: research it, add it to `adaptive_apex/research/rule_library.py` `CANDIDATES`, pre-register, run
`scripts/run_rule_bench.py`, enter the verdict in `config/rule_programme.yaml`, and if it was admitted, walk `wired`
until it prints nothing. Read `research/R-CL577-rule-programme.md` first. Settings and entry are engineering's
(R-CL577-1); a gate, a threshold or a bar is Hussain's.
"""
from __future__ import annotations

import argparse
import datetime
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_programme as rp  # noqa: E402


def _holds(a, prog):
    if a.admitted:
        return None
    return rp.hunt_holds(prog, a.as_of, root=REPO)


def cmd_coverage(a) -> int:
    prog = rp.load(REPO)
    holds = _holds(a, prog)
    print(f"RULE COVERAGE ({prog.version}, {prog.ruling}): {rp.summary_line(prog, holds, a.as_of)}")
    for c in rp.coverage(prog, holds):
        line = f"  {c.interval:4s} {c.market:7s} {c.state:6s} designed: {', '.join(c.designed) or 'none'}"
        if c.held:
            line += f"; held: {', '.join(f for f, _w in c.held)}"
        if c.blocked_candidates:
            line += f"; blocked: {', '.join(c.blocked_candidates)}"
        if c.refused:
            line += f"; refused: {', '.join(c.refused)}"
        print(line)
        if c.state == rp.CLOSED:
            print(f"       reopens when: {c.reopen_when}")
        for f, w in c.held:
            print(f"       held {f}: {w}")
    return 0


def _registered_round_trips(as_of: str):
    """Each market's registered round trip in bps, for the bench's own cost reference instrument, and the markets
    the registry would not price. Equity is not asked: its closure reopens on a measured spread, not a round trip."""
    from adaptive_apex.research import cell_cost as cc
    import scripts.run_rule_bench as bench
    have, unpriced = {}, []
    for market in ("crypto", "fx"):
        got = cc.registry_cost(bench.COST_REFERENCE[market], as_of=as_of)
        if got.priced:
            have[market] = got.round_trip * 10_000.0
        else:
            unpriced.append((market, got.reason))
    return have, unpriced


def cmd_owed(a) -> int:
    prog = rp.load(REPO)
    work = list(rp.owed(prog, _holds(a, prog)))
    registered, unpriced = _registered_round_trips(a.as_of)
    work += list(rp.reopen_due(prog, registered))      # R-CL777-1: a closure whose condition came true is owed work
    for o in work:
        print(f"{o.act:8s} {o.interval:4s} {o.market:7s} {o.detail}")
    for market, why in unpriced:
        print(f"UNREAD   {market}: the registry gave no round trip, so its closures' reopen figures were not read "
              f"({why})")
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
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("coverage", "owed"):
        sp = sub.add_parser(name)
        sp.add_argument("--as-of", default=datetime.date.today().isoformat(),
                        help="the data day the hunt state is read for (default today)")
        sp.add_argument("--admitted", action="store_true",
                        help="count every admitted rule, reading no hunt state")
    sub.add_parser("wired").add_argument("family")
    a = ap.parse_args()
    return {"coverage": cmd_coverage, "owed": cmd_owed, "wired": cmd_wired}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
