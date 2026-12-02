"""R-CL1015-1 step 1/3: does the suite's own record show a hinted node GREEN after its hint, at no probe cost?

Reads the live test_durations store (adaptive_apex/governance/test_durations.py RECORD_REL), read only. A run reads a
node GREEN when it ran the node's whole file (`whole_files`), on a clean tree (`clean`), the file is in `files`, and
the node is not in `failed` (and `failed_cut` is false). Prints, per node, each day's GREEN and RED readings after a
start time. The row carries the code commit only, NOT the vault commit the node read, so a reading is dated, not
placed on the merged (code, vault) timeline.

Usage: py -3.14 research/measure_rcl1015_1_record_greens.py NODE START_EPOCH [END_EPOCH]
"""
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

STORE = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/test_durations.jsonl")


def main(argv):
    node, start = argv[1], float(argv[2])
    end = float(argv[3]) if len(argv) > 3 else 9e18
    f = node.split("::", 1)[0]
    days = defaultdict(lambda: [0, 0])
    for ln in STORE.open(encoding="utf-8", errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        t = r.get("t") or 0
        if not (start <= t <= end) or f not in (r.get("files") or {}):
            continue
        if not (r.get("whole_files") and r.get("clean")) or r.get("failed_cut"):
            continue
        d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()
        days[d][1 if node in (r.get("failed") or []) else 0] += 1
    for d in sorted(days):
        print(f"{d}  GREEN {days[d][0]:3d}  RED {days[d][1]:3d}")
    print(f"total GREEN {sum(v[0] for v in days.values())}  RED {sum(v[1] for v in days.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
