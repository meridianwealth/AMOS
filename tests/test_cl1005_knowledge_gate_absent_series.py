"""CL-1005 (F10-LOOP-COST-INPUT): `scripts/mc_f10_cost_knowledge_and_bounds.py`
read `d.case` (in `inv_calibration`) and `d.share_price` (in `inv_floor`) BEFORE any
`d is not None` guard. Where a registered name's 15-minute series cannot be read,
`cell_cost.derive_us_equity` returns None and the invariant died with an
AttributeError instead of a verdict.

The routing (`research/R-CL1005-1006-f10-knowledge-gate.md` section 1) found that
the release lane carries the four declared series, so its RED is CL-1006's
calibration miss and not this crash. This crash is the worktree's, or any copy
without a series. Pinned here: a missing series reads as UNMEASURED with its file
named, never as an AttributeError and never as a hold.
"""
from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_f10_cost_knowledge_and_bounds as gate  # noqa: E402


@pytest.fixture
def no_series(monkeypatch):
    monkeypatch.setattr(gate.cl, "derive_us_equity", lambda sym, **kw: None)


# ───────────────────────────────────── RED plants: each failed on HEAD 7cd9cf6a

def test_calibration_with_no_series_reads_UNMEASURED(no_series):
    ok, what = gate.inv_calibration()
    assert ok is False
    for sym, _c, _s in gate.REGISTERED_US:
        assert f"{sym}@v1 UNMEASURED" in what
        assert f"data/cache/{sym.replace('.', '_')}_15m.csv" in what


def test_floor_with_no_series_reads_UNMEASURED(no_series, monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "REPO", str(tmp_path))       # no cached US series to glob
    ok, what = gate.inv_floor()
    assert ok is False
    assert "UNMEASURED" in what and gate.REGISTERED_US[0][0] in what


# ───────────────────────────────────── GREEN twin: a series present takes the old path

def test_twin_a_present_series_that_misses_reads_MISS_not_UNMEASURED(monkeypatch):
    wrong = SimpleNamespace(case="THIN_ROLL", spread_bps=1.0, share_price=50.0, floor=0.0,
                            round_trip=0.0)
    monkeypatch.setattr(gate.cl, "derive_us_equity", lambda sym, **kw: wrong)
    ok, what = gate.inv_calibration()
    assert ok is False and "MISS want" in what and "UNMEASURED" not in what
