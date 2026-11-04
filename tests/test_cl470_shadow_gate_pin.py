"""F118 / CL-470 (R-CL470-1, RULED by Hussain, ledger addendum 1013): the shadow
gate's worlds stand on a pinned fit, the real series is reported and never gated,
and the shift world shifts INTO starvation.

Before: the worlds were fitted from the funnel's last 60 days ending on the wall
clock's day, so one creation-loop event moved the verdict on unchanged code.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def gate():
    spec = importlib.util.spec_from_file_location("_mc_shadow_cl470", REPO / "scripts" / "mc_shadow_proposals.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _run(gate, monkeypatch, capsys, real):
    monkeypatch.setattr(gate.sp, "state_history", lambda root, today, days=0: [{"state": s} for s in real])
    from adaptive_apex.governance import gate_report
    monkeypatch.setattr(gate_report, "write_record", lambda *a, **k: None)
    rc = gate.main()
    return rc, json.loads(capsys.readouterr().out)


def test_the_pinned_series_is_the_matrix_the_ruling_quotes(gate):
    assert gate.FIT_AS_OF == "2026-10-28" and len(gate.FIT_SERIES) == 60
    row = gate.fit_matrix(gate.FIT_SERIES)[gate.sp.STARVING]
    assert [round(row[s], 3) for s in (gate.sp.STARVING, gate.sp.IDLE, gate.sp.FLOWING)] == [0.909, 0.045, 0.045]


def test_plant_a_live_funnel_event_cannot_move_the_fit_or_the_verdict(gate, monkeypatch, capsys):
    """2026-10-29's event, 26 passes in a day, turned this gate RED on unchanged
    code. Two opposite live series now give one fit and one verdict."""
    rc1, a = _run(gate, monkeypatch, capsys, [gate.sp.FLOWING] * 70)
    rc2, b = _run(gate, monkeypatch, capsys, [gate.sp.STARVING] * 70)
    assert a["fitted_matrix"] == b["fitted_matrix"] == gate.fit_matrix(gate.FIT_SERIES)
    assert (rc1, a["verdict"], a["gate"]) == (rc2, b["verdict"], b["gate"])
    assert a["verdict"] == "GREEN"


def test_plant_iii_the_real_branch_scores_once_it_has_the_days(gate, monkeypatch, capsys):
    """It read 60 days and needed more than 64, so it could never score."""
    assert gate.REAL_DAYS_NEEDED == max(gate.WINDOWS) + gate.H + 2
    _rc, rep = _run(gate, monkeypatch, capsys, [gate.sp.FLOWING] * gate.REAL_DAYS_NEEDED)
    assert "mean_brier" in rep["real"] and "note" not in rep["real"]


def test_twin_iii_a_short_real_series_reads_unscored_with_its_count(gate, monkeypatch, capsys):
    _rc, rep = _run(gate, monkeypatch, capsys, [gate.sp.FLOWING] * 10)
    assert rep["real"]["note"].startswith("UNSCORED: 10 measured days")
    assert "mean_brier" not in rep["real"] and rep["real"]["reported_never_gated"] is True


@pytest.mark.parametrize("fitted", [0.3, 0.6, 0.75, 0.909, 0.99])
def test_plant_iv_the_shift_deepens_starvation_at_any_fitted_row(gate, fitted):
    assert fitted < gate.shifted_stay(fitted) < 1.0
    assert (1 - gate.shifted_stay(fitted)) == pytest.approx((1 - fitted) / 2)


def test_twin_iv_the_old_constant_read_as_a_shift_out_at_the_pinned_fit(gate):
    """Why (iv) exists: 0.6 is below the pinned row, so it shortened starvation."""
    fitted = gate.fit_matrix(gate.FIT_SERIES)[gate.sp.STARVING][gate.sp.STARVING]
    assert 0.6 < fitted < gate.shifted_stay(fitted)


def test_the_gate_reads_no_clock_for_its_worlds(gate):
    src = (REPO / "scripts" / "mc_shadow_proposals.py").read_text(encoding="utf-8")
    body = src[src.index("def main()"):]
    assert "fit_matrix(real)" not in body and "real[-1]" not in body
