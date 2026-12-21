"""CL-1470: binary search over a given ordered list of commits (oldest first) whose first is above the margin and
whose last is below, running research/cl1470/find_flip.count on each export. Research only.
    py -3.14 research/cl1470/flip_over.py SCRATCH C1 C2 ... CN
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import find_flip as F  # noqa: E402

scratch, revs = sys.argv[1], sys.argv[2:]
lo, hi = -1, len(revs) - 1          # -1 stands for 4f6d0408 (read above: 53); revs[-1] is HEAD's last closure commit
while hi - lo > 1:
    mid = (lo + hi) // 2
    o = F.count(scratch, revs[mid])
    print(json.dumps({k: o.get(k) for k in ("commit", "k4|B-END", "k4|B-HOLD", "below", "error")}), flush=True)
    if o.get("error"):
        sys.exit(1)
    if o["below"]:
        hi = mid
    else:
        lo = mid
print(json.dumps({"first_below": revs[hi], "last_above": revs[lo] if lo >= 0 else "4f6d0408"}), flush=True)
