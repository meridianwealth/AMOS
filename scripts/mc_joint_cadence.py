"""MC V-gate for C8 joint-cadence derivation. Seed 20260916.
Three arms matching R-C8's break-test: regular spacing measured right;
clustering (<5 distinct dates) refused; irregular spacing robust."""
from __future__ import annotations
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.reporting.l_emitter import _median_cadence_h

SEED = 20260916


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    fails = []
    rng = random.Random(SEED)

    # arm 1: exactly 3-day spacing -> median 72 h
    import datetime as d
    base = d.date(2026, 1, 1)
    reg = [(base + d.timedelta(days=3 * i)).isoformat() for i in range(20)]
    h = _median_cadence_h(reg)
    if h != 72.0:
        fails.append(f"arm1: regular 3d spacing -> {h}h, expected 72.0")
    print(f"arm1: 3-day spacing -> {h}h (expect 72.0)")

    # arm 2: clustering (3 distinct dates, many repeats) -> None (gate)
    clust = ["2026-01-01"] * 10 + ["2026-01-02"] * 8 + ["2026-01-03"] * 5
    h2 = _median_cadence_h(clust)
    if h2 is not None:
        fails.append(f"arm2: <5 distinct dates gave a median {h2}, expected None")
    print(f"arm2: 3 distinct dates -> {h2} (expect None/gate)")

    # arm 3: irregular spacing + one outlier -> median of gaps, robust
    days, cur = [], base
    gaps_true = []
    for _ in range(30):
        g = rng.choice([1, 2, 2, 3, 5])
        cur = cur + d.timedelta(days=g)
        gaps_true.append(g)
        days.append(cur.isoformat())
    days.append((cur + d.timedelta(days=400)).isoformat())   # outlier gap
    gaps_true.append(400)
    gaps_true.sort()
    expect_h = round(gaps_true[len(gaps_true) // 2] * 24.0, 1)
    h3 = _median_cadence_h(days)
    if h3 != expect_h:
        fails.append(f"arm3: irregular -> {h3}h, expected {expect_h}h "
                     "(median must ignore the 400-day outlier)")
    print(f"arm3: irregular+outlier -> {h3}h (expect {expect_h}h, "
          "outlier ignored by the median)")

    print()
    if fails:
        print(f"MC JOINT-CADENCE RED — {len(fails)}:")
        for f in fails:
            print("  " + f)
        return 1
    print(f"MC JOINT-CADENCE GREEN — seed {SEED}: spacing measured, "
          "clustering refused, outlier-robust")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
