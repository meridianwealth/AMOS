"""CL-818 / CL-843 own measurement, read-only: how long a session has been silent before it came back,
against how long the holders read STOPPED_HOLDER have been silent. Reads the same records as
tools/stall_reader.py (board, builder progress, close queue, Commit-Session trailers) through
adaptive_apex/governance/stall_reader.py's loaders. Writes nothing; prints one table.

    py -3.14 research/measure_cl818_dead_holder_gaps.py [--since 2026-10-15] [--now EPOCH]
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.governance import stall_reader as SR  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-10-15")
    ap.add_argument("--now", type=float, default=None)
    a = ap.parse_args(argv)
    now = a.now if a.now is not None else time.time()
    live = Path(LR.live_root(None))
    d = SR.load(live, live, since=a.since, registry=None)
    by = defaultdict(list)
    for x in d["activity"]:
        by[SR.norm_session(x.session)].append(x.t)
    open_holders = {SR.norm_session(h.session) for h in d["hands"] if h.closed_on is None}
    rows = []
    resumed = []
    for s, ts in by.items():
        ts = sorted(t for t in ts if t <= now)
        if not ts:
            continue
        gaps = [b - a_ for a_, b in zip(ts, ts[1:])]
        mg = max(gaps) if gaps else 0.0
        resumed += gaps
        rows.append((s, len(ts), mg / 3600, (now - ts[-1]) / 3600, s in open_holders))
    rows.sort(key=lambda r: -r[3])
    print(f"sessions {len(rows)}; resumed gaps n={len(resumed)}")
    if resumed:
        rs = sorted(resumed)
        for q in (0.90, 0.99, 0.999):
            print(f"  resumed gap q{q}: {rs[min(len(rs) - 1, int(q * len(rs)))] / 3600:.1f} h")
        print(f"  resumed gap max: {rs[-1] / 3600:.1f} h")
    print("session\tn_events\tmax_resumed_gap_h\tsilent_now_h\tholds_open_hand")
    for r in rows:
        print(f"{r[0]}\t{r[1]}\t{r[2]:.1f}\t{r[3]:.1f}\t{r[4]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
