r"""One cluster per context window (F172 / CL-692): the refusals, and the switch.

    py -3.14 tools/clear_rule.py status                      # the switch, ignored flips, unrelayed refusals
    py -3.14 tools/clear_rule.py ack CR-... --by amos-assistant   # a refusal relayed to Hussain
    py -3.14 tools/clear_rule.py flip --to OFF --by ADD-N     # only on a ruling that names CLEAR-SWITCH-OFF

RULED by Hussain 2026-11-13 (amos-assistant's ledger note dba4b93c under addendum 1182): the rule refuses a second
build claim in one context window (`tools/fold_claim.py`); the switch reads ON until a flip authorised by his
committed ruling says otherwise, the flip run by amos-assistant on that ruling. Module:
`adaptive_apex/governance/clear_rule.py`; design: `research/R-CLEAR-PER-CLUSTER.md`. The time is read once, here.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import clear_rule as CR           # noqa: E402


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _actor():
    from adaptive_apex.governance import session_identity as SI
    r = SI.live_reading(None)
    return r.refusal, (r.observed.name if r.observed is not None else None)


def main(argv=None, live=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    k = sub.add_parser("ack")
    k.add_argument("id")
    k.add_argument("--by", required=True)
    f = sub.add_parser("flip")
    f.add_argument("--to", required=True, choices=CR.STATES)
    f.add_argument("--by", required=True, help="the ruling: ADD-N, R-...-n or RT-n, naming CLEAR-SWITCH-<state>")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from adaptive_apex.governance import adopt_authority as AA
    from adaptive_apex.governance import live_root as LR
    live = Path(live) if live is not None else Path(LR.live_root(REPO))
    refusals, switch = live / CR.REFUSALS_REL, live / CR.SWITCH_REL
    ledger_text = AA.committed_ledger(live)
    if a.cmd == "status":
        sw = CR.switch_state(switch, ledger_text)
        print(f"SWITCH: {sw.state} ({len(sw.flips)} authorised flip(s))")
        for n, why in sw.invalid:
            print(f"  IGNORED row {n}: {why}")
        open_ = [r for r in CR.refusals(CR._read(refusals)[0]).values() if not r["acked"]]
        for r in open_:
            print(f"{r['event'].upper():9s} {r['id']} {r['session']} {r['cluster']} after "
                  f"{', '.join(r.get('built') or [])} at {r['t']}")
        if not open_:
            print("no unrelayed refusal")
        return 0
    if a.cmd == "ack":
        try:
            CR.ack(refusals, a.id, by=a.by, t=_now())
        except KeyError as exc:
            print(f"REFUSED: {exc}")
            return 1
        print(f"ACKED {a.id}")
        return 0
    why_not, name = _actor()
    if why_not:
        print(why_not)
        return 1
    try:
        row = CR.flip(switch, to=a.to, token=a.by, ran_by=name, ledger_text=ledger_text, t=_now())
    except (PermissionError, ValueError) as exc:
        print(f"REFUSED: {exc}")
        return 1
    print(f"FLIPPED to {row['to']} on {row['by']} (addendum {row['addendum']}): \"{row['quote']}\"")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
