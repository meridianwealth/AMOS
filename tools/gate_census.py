"""F118 / CL-1218 — the gate estate's census, and whether the retirement list stands.

    py -3.14 tools/gate_census.py [--live PATH] [--json] [--list CLASS]

Reads `data/governance/gate_verdicts.jsonl` under the LIVE tree (default: the live tree beside this checkout's
common git dir, else this tree) and the `scripts/mc_*.py` of THIS tree, and prints per class the gate count and
gate-hours, the retired gates with their authority, and every refusal of `gate_retirement.refusals`. It retires
nothing: a candidate is named, and its retirement takes an entry in `gate_retirement.RETIRED` with its authority.
Exit 0 when the list stands, 1 when any entry is refused.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import gate_retirement as GR  # noqa: E402
from adaptive_apex.governance import gate_verdicts as GV  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853 (CL-1627)
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--live", help="the live tree whose verdict store is read (default: gate_verdicts.record_path())")
    ap.add_argument("--json", action="store_true", help="print the whole census as JSON")
    ap.add_argument("--list", metavar="CLASS", help="list the gates of one class with runs, hours and last day")
    a = ap.parse_args(argv)
    store = Path(a.live) / GV.RECORD_REL if a.live else GV.record_path()
    rows = GV.read(store)
    gates = sorted(f"scripts/{p.name}" for p in (ROOT / "scripts").glob("mc_*.py"))
    c = GR.census(rows, gates)
    ledger = (ROOT / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    refused = GR.refusals(ROOT, ledger)
    if a.json:
        print(json.dumps({**c, "refusals": refused}, indent=1, sort_keys=True))
        return 1 if refused else 0
    print(f"store {store} ({len(rows)} rows); {len(gates)} gates on disk; head gate-hours {c['hours']}")
    for k, t in c["totals"].items():
        print(f"  {k:<13} {t['gates']:>4} gates  {t['hours']:>8.1f} h")
    print(f"  rows for gates no longer on disk: {len(c['gone'])}")
    print(f"retired: {len(GR.RETIRED)}")
    for g, e in sorted(GR.RETIRED.items()):
        print(f"  {g}  {e.reason}  {e.authority} (addendum {e.addendum}, {e.declared})  successor {e.successor}")
    if a.list:
        for g, p in c["gates"].items():
            if p["class"] == a.list.upper():
                print(f"  {g}  runs {p['runs']}  {p['seconds'] / 3600:.1f} h  last {p['last']}  {p['verdicts']}")
    print("refusals: " + ("none" if not refused else ""))
    for r in refused:
        print(f"  REFUSED {r}")
    return 1 if refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
