"""F118 / CL-1023 (session A7): mc_hunt_by_shape's I1 computes each series' verdicts ONCE and derives both readings.

research/R-CL1023-hunt-by-shape-growth.md. Before the build, `main` called `i1_inherited_verdicts` twice: once
rule-keyed (the twin) and once shape-keyed (the plant). Each call read every sampled series and recomputed every
effect's positions, although the per-series verdicts the two share are identical; only the final keying differs.

RED plant (written before the build, failing on its HEAD): `i1_both` does not exist, and the twice-run path reads
every series twice.
GREEN twin: the readings `i1_both` returns equal, field for field, the readings of the two separate calls on the
same slice, and the plant still reads a non-zero disagreement, so it still turns RED.
"""
from __future__ import annotations

import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_hunt_by_shape as M  # noqa: E402


def _write_cache(root: Path, n_series: int = 4, n_rows: int = 1500, seed: int = 1023) -> None:
    rnd = random.Random(seed)
    for s in range(n_series):
        d, v = date(2015, 1, 2), 100.0
        lines = ["date,close"]
        drift = rnd.choice((-0.0004, 0.0, 0.0004))
        for _ in range(n_rows):
            while d.weekday() >= 5:
                d += timedelta(days=1)
            v *= math.exp(drift + rnd.gauss(0.0, 0.012))
            lines.append(f"{d.isoformat()},{v:.6f}")
            d += timedelta(days=1)
        (root / f"SYN{s:02d}_US_daily.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    root = tmp_path_factory.mktemp("cl1023_cache")
    _write_cache(root)
    old = M.CACHE
    M.CACHE = root
    try:
        yield M._load_loop()
    finally:
        M.CACHE = old


def test_cl1023_i1_both_equals_the_two_separate_readings(world):
    lb = world
    twin = M.i1_inherited_verdicts(lb, every_k=1)
    plant = M.i1_inherited_verdicts(lb, every_k=1, plant_shape_keyed=True)
    both_twin, both_plant = M.i1_both(lb, every_k=1)
    assert both_twin == twin
    assert both_plant == plant
    assert twin["series_used"] == 4 and twin["inherited"] == 0 and twin["disagree"] == 0
    assert plant["inherited"] > 0
    assert plant["disagree"] > 0, "the plant must still turn RED on the shared verdicts"


def test_cl1023_i1_both_reads_each_series_once(world, monkeypatch):
    lb = world
    calls = []
    real = M._read_series
    monkeypatch.setattr(M, "_read_series", lambda p: (calls.append(Path(p).name), real(p))[1])
    M.i1_both(lb, every_k=1)
    assert sorted(calls) == sorted(p.name for p in M.CACHE.glob("*_daily.csv"))
