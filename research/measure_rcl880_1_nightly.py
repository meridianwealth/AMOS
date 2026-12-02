"""R-CL880-1 B7, built PROVISIONAL (F230, session A9): one nightly slice measured on the LIVE stores,
read-only. `forward_separation.build_record_nightly` on `--live` (its aux bound there,
`t0_parity.bound_aux`), as of `--as-of`, under `--budget` seconds of `time.monotonic` (this script is the
edge that owns the clock), then a second night on the first night's record as its prior. Both records and
a summary go to `--out` (never the live tree's data/health).

    py -3.14 research/measure_rcl880_1_nightly.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod \
        --as-of 2026-12-01 --budget 1200 --out <scratch dir>
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--budget", type=float, default=1200.0)
    ap.add_argument("--nights", type=int, default=2)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from adaptive_apex.health import forward_separation as FS
    from adaptive_apex.governance.gate_report import write_record
    from adaptive_apex.testing.t0_parity import bound_aux
    root, out = pathlib.Path(a.live), pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    prior, nights = None, []
    for n in range(1, a.nights + 1):
        with bound_aux(root):
            rec = FS.build_record_nightly(root, as_of=a.as_of, run_on=a.as_of, budget_s=a.budget,
                                          clock=time.monotonic, prior=prior)
        p = out / f"night{n}_run_{a.as_of}.json"
        write_record(json.dumps(rec, sort_keys=True) + "\n", p)
        seps = {g: FS.separation(rec["cells"], g) for g in FS.LIVE_GATES}
        nights.append({"night": n, "record": str(p), "walk": rec["walk"], "cells_total": rec["cells_total"],
                       "excluded_and_counted": rec["excluded_and_counted"], "depth": rec["depth"],
                       "separation": {g: {k: s.get(k) for k in ("state", "dates", "mean_diff_per_bar",
                                                                 "t", "mds_per_bar", "reading", "reason")}
                                      for g, s in seps.items()}})
        print(json.dumps(nights[-1]["walk"]), flush=True)
        prior = rec
    write_record(json.dumps({"as_of": a.as_of, "budget_s": a.budget, "live": str(root), "nights": nights},
                            indent=1, sort_keys=True) + "\n", out / "summary.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
