"""F20 / CL-1328 (gate run 2 ADOPTED B0, research/R-CL1328-null-band-pooled.md): the weekly plant carries
48 NULL cells a seed, so the shipped NULL band on the newest seed catches a doubled false-admission rate.

Plant (RED on HEAD, 6 NULL symbols): the plan plants 12 NULL symbols, and a seed whose Judge admits 6 of 48
NULL cells (0.125, the 4-week detection the gate measured) reads AMBER through the shipped receipt.
Twins on the same path: 2 of 48 (the nominal rate, about) reads GREEN; the plan's original classes and their
order are unchanged, and so is the bucket harness that reuses PLAN.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))


def _ps():
    import plant_strategies as ps
    return ps


def test_plant_the_weekly_plan_carries_twelve_null_symbols():
    ps = _ps()
    full = ps.PLAN + getattr(ps, "NULL_EXTRA", [])
    assert sum(1 for c, _ in full if c == "NULL") == 12
    assert len(full) * len(ps.DEFAULT_FAMILIES) - 96 == 24      # 24 more cells a seed, all NULL


def test_plant_a_doubled_rate_on_48_cells_reads_amber():
    from adaptive_apex.health.plant_weekly import power_receipt
    r = power_receipt("2026-12-11", {"power": {"NULL": (6, 48)}}, "cl1328")
    assert r.outcome == "AMBER" and "NULL FALSE PASS" in r.detail


def test_twin_the_nominal_rate_on_48_cells_reads_green():
    from adaptive_apex.health.plant_weekly import power_receipt
    r = power_receipt("2026-12-11", {"power": {"NULL": (2, 48)}}, "cl1328")
    assert r.outcome == "GREEN"


def test_twin_the_original_plan_and_the_bucket_harness_are_unchanged():
    ps = _ps()
    assert [c for c, _ in ps.PLAN] == ["NULL"] * 6 + ["DRIFT"] * 9 + ["DECAY"] * 3 + ["TREND"] * 6
    src = (REPO / "scripts" / "plant_buckets.py").read_text(encoding="utf-8")
    assert "NULL_EXTRA" not in src
