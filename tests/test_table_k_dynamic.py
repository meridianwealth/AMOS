"""Dynamic table size at boundary cadence (addendum 233; tablesim rev 2).

k = clamp(1.15 * p75(last-7-days measured consumption), 20, 120),
re-ruled once per ISO week, held between boundaries, persisted with its
basis; unreadable pool -> the ruled static 40.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "run_prospecting_mod",
    Path(__file__).resolve().parent.parent / "scripts" / "run_prospecting.py")
_mod = importlib.util.module_from_spec(_spec)
sys.modules["run_prospecting_mod"] = _mod
_spec.loader.exec_module(_mod)
measure_table_k = _mod.measure_table_k


def _pool(tmp_path, days_insts):
    p = tmp_path / "pool.jsonl"
    with open(p, "w", encoding="utf-8") as fh:
        for day, insts in days_insts.items():
            for i in insts:
                fh.write(json.dumps({
                    "event": "REGISTERED", "date": day,
                    "instrument_bar_size": f"{i}.CC 8h"}) + "\n")
    return p


def test_k_is_p75_scaled_and_clamped(tmp_path):
    days = {f"2026-09-0{d}": {f"I{n}" for n in range(counts)}
            for d, counts in zip(range(1, 8), (12, 20, 35, 35, 40, 46, 94))}
    pool = _pool(tmp_path, days)
    k = measure_table_k(pool, tmp_path / "k.json", "2026-09-09")
    # window sorted: 12,20,35,35,40,46,94 -> p75 = 46 -> 1.15*46 = 52.9 -> 53
    assert k == 53
    st = json.loads((tmp_path / "k.json").read_text())
    assert st["k"] == 53 and "p75" in st["basis"]


def test_boundary_cadence_holds_k_within_the_week(tmp_path):
    pool = _pool(tmp_path, {"2026-09-01": {f"I{n}" for n in range(30)}})
    k1 = measure_table_k(pool, tmp_path / "k.json", "2026-09-07")  # Mon W37
    # Consumption doubles mid-week; k must HOLD until the next boundary.
    pool2 = _pool(tmp_path, {"2026-09-08": {f"I{n}" for n in range(120)}})
    k2 = measure_table_k(pool2, tmp_path / "k.json", "2026-09-09")  # same wk
    assert k2 == k1
    k3 = measure_table_k(pool2, tmp_path / "k.json", "2026-09-14")  # next wk
    assert k3 != k1 and k3 == 120        # 1.15*120 clamped to cap


def test_clamps_floor_and_cap(tmp_path):
    tiny = _pool(tmp_path, {"2026-09-01": {"A"}})
    assert measure_table_k(tiny, tmp_path / "k1.json", "2026-09-09") == 20
    huge = _pool(tmp_path, {"2026-09-01": {f"I{n}" for n in range(500)}})
    assert measure_table_k(huge, tmp_path / "k2.json", "2026-09-09") == 120


def test_unreadable_pool_falls_back_to_the_ruled_static_40(tmp_path):
    k = measure_table_k(tmp_path / "nope.jsonl", tmp_path / "k.json",
                        "2026-09-09")
    assert k == 40
    st = json.loads((tmp_path / "k.json").read_text())
    assert "static 40" in st["basis"]
