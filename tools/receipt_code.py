"""Which code wrote the harness ledger's receipts — F107 (CL-376, CL-377).

    py -3.14 tools/receipt_code.py                 # every run day
    py -3.14 tools/receipt_code.py --on 2026-10-23 # one run day
    py -3.14 tools/receipt_code.py --on 2026-10-23 --json

Reads the ledger and its run-identity record (`adaptive_apex/health/receipt_identity.py`);
writes nothing. A row with no claim is UNATTRIBUTED and counted, never guessed:
every row from before 2026-10-23, and every row a writer on older code appends
(a release built before F107), reads that way.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import HEALTH_DATA_DIR  # noqa: E402
from adaptive_apex.health.receipt_identity import code_line, day_report  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", default=None, help="run day (ISO); omit for every day")
    ap.add_argument("--root", default=HEALTH_DATA_DIR)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rep = day_report(a.on, root=a.root)
    if a.json:
        print(json.dumps(rep, indent=1, sort_keys=True))
        return 0
    print(code_line(rep))
    for r in rep["runs"]:
        print(f"  {r['run_id']}: {r['writer']} ({r['kind']}) "
              f"{r['release_id'] or r['commit']} python {r['python']}, {r['rows']} rows, "
              f"faithful={r['faithful']}, checked by {r['not_named_by']}")
        for path, state in r["not_named"]:
            print(f"      {state:<20} {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
