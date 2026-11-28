"""How far is the current milestone? One row per done-measure, from its own record.

    py -3.14 scripts/score_milestone.py                  # today's reading, no write
    py -3.14 scripts/score_milestone.py --on 2026-09-17  # as it stood that day
    py -3.14 scripts/score_milestone.py --history        # the nightly record

The reading is `adaptive_apex/health/milestone_score.py` (F53 / CL-154). It
never prints a count of measures met: the rows are the answer, and declaring
the stage exited is Hussain's. The nightly health run writes the history; this
reads, and writes nothing.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import milestone_score as M  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--on", required=False,
                    help="the run date (ISO). Required unless --history: no clock is read.")
    ap.add_argument("--history", action="store_true")
    a = ap.parse_args()
    if a.history:
        for line in open(os.path.join(REPO, M.HISTORY_REL), encoding="utf-8"):
            r = json.loads(line)
            states = ", ".join(f"{x['state']}" + (f"({x['reason']})" if x["state"] == "UNMEASURED" else "")
                               for x in r["readings"])
            print(f"{r['run_on']}  criteria v{r['criteria_version']}  {states}")
        return 0
    if not a.on:
        ap.error("--on is required: the reading is as of a date you name")
    ms = M.score(REPO, a.on)
    print(ms.verdict_words())
    for f in ms.integrity:
        print(f"  SCORER OUT OF STEP: {f}")
    for row in M.rows(ms):
        print("  " + row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
