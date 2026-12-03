"""Where each health nightly's hours went, read from its step stamps (F120 / CL-1029).

    py -3.14 tools/nightly_phases.py                 # every stamped night in the live runner.log
    py -3.14 tools/nightly_phases.py --last 3 --top 10
    py -3.14 tools/nightly_phases.py --log PATH

Read-only. The reading is `adaptive_apex/health/nightly_phases.py`: a finished
step has seconds, a step open at a cut has a FLOOR ("at least"), and a night
written before CL-1029 carries no stamp and is not listed.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import nightly_phases as NP          # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log", default=None, help="runner.log (default: the live tree's)")
    ap.add_argument("--last", type=int, default=7, help="how many nights (newest last)")
    ap.add_argument("--top", type=int, default=5, help="how many steps per night")
    a = ap.parse_args(argv)
    path = a.log
    if path is None:
        from adaptive_apex.governance.live_root import live_root
        path = os.path.join(str(live_root()), "data", "health", "runner.log")
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    ns = NP.nights(text)
    if not ns:
        print(f"no stamped night in {path}: every night before CL-1029 is UNMEASURED")
        return 0
    for n in ns[-a.last:]:
        mins = f"{n['seconds'] / 60:.0f} min" if n["seconds"] is not None else "length unread"
        print(f"{n['started']}  {n['how'].upper():8}  {mins}")
        for k, v in sorted(n["steps"].items(), key=lambda kv: -kv[1])[:a.top]:
            print(f"    {k:10} {v:8.0f} s")
        for k, v in n["at_least"].items():
            print(f"    {k:10} at least {v:.0f} s  (open at the cut)")
        for k in sorted(set(n["open"]) - set(n["at_least"])):
            print(f"    {k:10} open, never finished")
    print(NP.report_line(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
