"""The phase ledger's nightly job (F08 / CL-77, R-CL77-2 W1b, PROVISIONAL).

    py -3.14 scripts/run_phase_ledger.py --on 2027-01-02
    py -3.14 scripts/run_phase_ledger.py --on 2027-01-02 --budget-draws 20000000

Closes every ended phase still open (BHY over all its looks, capped looks topped
up to `draws_needed(m)`, written to `data/loop_state/phase_end_control.jsonl`),
then continues the current phase's capped snapshots toward
`look_ledger.continuation_cap`, and appends its report to
`data/loop_state/phase_continuation.jsonl`. RECORD-ONLY: no spawn and no
promotion reads either store.

`--on` is required (S8: the run date is a parameter, never the clock). The
budget is in DRAWS and is reported, not enforced, unless given (R-CL77-2's
provisional default). The CPU seconds are reported beside it and decide nothing.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.locked_append import append_line  # noqa: E402
from adaptive_apex.research import phase_ledger as PL  # noqa: E402

STATE = REPO / "data" / "loop_state"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--on", required=True, help="the run date, YYYY-MM-DD")
    ap.add_argument("--state", default=str(STATE))
    ap.add_argument("--budget-draws", type=int, default=None)
    a = ap.parse_args(argv)
    t0 = time.process_time()            # reported only; decides nothing
    report = PL.nightly(a.state, on=a.on, budget_draws=a.budget_draws)
    report["cpu_seconds"] = round(time.process_time() - t0, 3)
    append_line(pathlib.Path(a.state) / PL.CONTINUATION_BASENAME,
                json.dumps(report, sort_keys=True))
    for s in report.get("closed", []):
        print(s)
    print(f"phase {report['phase']}: cap {report.get('cap')}, "
          f"{report.get('draws_spent', 0)} draws in {report['cpu_seconds']}s CPU, "
          f"{len(report.get('still_capped', []))} still capped, "
          f"{len(report.get('lost', []))} lost")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
