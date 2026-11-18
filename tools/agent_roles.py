r"""The agent role registry from the command line (F149 / CL-616).

    py -3.14 tools/agent_roles.py list
    py -3.14 tools/agent_roles.py show blind_reader
    py -3.14 tools/agent_roles.py assign blind_reader claude-haiku-5-5
    py -3.14 tools/agent_roles.py render --vendor claude-json --out <dir>
    py -3.14 tools/agent_roles.py check  --vendor claude-json --out <dir>
    py -3.14 tools/agent_roles.py render --vendor claude --role research_leg --out <dir>

`--role` renders or checks ONE role's file (CL-616 role 4: the research leg is called by the name
research-leg from one definition file, ruled 7ed71b49). Placing that file under `.claude/agents/` is
Hussain's act; `check --vendor claude --role research_leg --out .claude/agents` reads it and writes nothing.

`assign` answers whether a model may hold a role, from the recorded qualifications only, and exits 1
with the reason when it may not. `render` writes a vendor adapter into a directory it is given; it
refuses any path under `.claude/` (placing a role there is Hussain's act at the terminal) and any
existing file it did not generate. `check` exits 1 naming every rendered file that is missing, stale or
hand-edited. The source is `adaptive_apex/governance/agent_roles.py`; the renderer is
`adaptive_apex/governance/role_adapters.py`.
"""
from __future__ import annotations

import argparse
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import agent_roles as AR  # noqa: E402
from adaptive_apex.governance import role_adapters as RA  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("show"); s.add_argument("role")
    a_ = sub.add_parser("assign"); a_.add_argument("role"); a_.add_argument("model")
    for name in ("render", "check"):
        p = sub.add_parser(name)
        p.add_argument("--vendor", required=True, choices=RA.VENDORS)
        p.add_argument("--out", required=True)
        p.add_argument("--role", action="append", default=[],
                       help="render or check only this role (repeatable); claude and local vendors only")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "list":
            for k, r in sorted(AR.ROLES.items()):
                bad = AR.validate(r)
                quals = [q for q in AR.QUALIFICATIONS if q.agent_role == k]
                print(f"{k:20} tier {r.tier:7} {r.status:12} runner {r.runner:17} replay {r.replay}"
                      f"{'  INVALID: ' + '; '.join(bad) if bad else ''}")
                for q in quals:
                    print(f"    {AR.describe(q)}  [{q.evidence}]")
                if not quals:
                    print("    no model qualified")
            print("named, not defined (Hussain's ruling, CL-616): " + ", ".join(AR.NAMED_UNDEFINED))
            return 0
        if a.cmd == "show":
            r = AR.role(a.role)
            for f in r.__dataclass_fields__:
                print(f"{f}: {getattr(r, f)}")
            rp = AR.REPLAYS[r.replay]
            print(f"replay: {rp.what}; cases {list(rp.cases)}; pass when {rp.pass_rule}")
            return 0
        if a.cmd == "assign":
            q = AR.assign(a.role, a.model)
            print(f"QUALIFIED: {AR.describe(q)}  [{q.evidence}]")
            return 0
        if a.cmd == "render":
            for p in RA.write(a.out, a.vendor, only=tuple(a.role)):
                print(f"wrote {p}")
            return 0
        bad = RA.check(a.out, a.vendor, only=tuple(a.role))
        for b in bad:
            print(b)
        print("MATCHES the registry" if not bad else f"{len(bad)} file(s) differ")
        return 0 if not bad else 1
    except AR.RoleRefused as exc:
        print(f"REFUSED: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
