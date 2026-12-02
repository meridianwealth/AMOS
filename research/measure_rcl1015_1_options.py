"""R-CL1015-1 step 1: each option's probe count on the close record's 11 hinted test causes, derived from data.

Reads the hinted causes through research/measure_cl987_cl1015.py's parser (head state n, hint state h). Counts, per
option, the probes after the head and unlinked-layout probes, assuming the history is monotone above the hint (the
best case for every option; the record cannot show otherwise because the hinted path probed nothing above h):
  B  plain bisection:  start + ceil(log2 n) + 2 confirming
  T  today (CL-878):   start + the pair twice = 5
  S  narrowed:         start + (h-1) + ceil(log2(n-h+1)) + 2 confirming
  G  gallop:           T's 5 + the gallop probes n-1, n-2, n-4, ... while above h
Usage: py -3.14 research/measure_rcl1015_1_options.py [CLOSE_RUNS_DIR]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_cl987_cl1015 as M  # noqa: E402


def costs(n, h):
    b = 1 + math.ceil(math.log2(n)) + 2
    t = 5
    s = 2 + math.ceil(math.log2(n - h + 1)) + 2
    g, step = 5, 1
    while n - step > h:
        g += 1
        step *= 2
    return {"B": b, "T": t, "S": s, "G": g}


def main(argv):
    d = Path(argv[1]) if len(argv) > 1 else M.DEFAULT
    rows = []
    for f in sorted(d.glob("*.txt")):
        for h in M.m2(f.read_text(encoding="utf-8", errors="replace")):
            rows.append((f.name.split("-run")[0], h["red"].split("::")[-1][:50], h["head"], h["hint"], costs(h["head"], h["hint"])))
    tot = {k: 0 for k in "BTSG"}
    for close, node, n, h, c in rows:
        print(f"{close:34s} {node:50s} n={n:5d} h={h:5d}  " + "  ".join(f"{k}={c[k]:2d}" for k in "BTSG"))
        for k in tot:
            tot[k] += c[k]
    print(f"TOTAL over {len(rows)} hinted causes: " + "  ".join(f"{k}={tot[k]}" for k in "BTSG"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
