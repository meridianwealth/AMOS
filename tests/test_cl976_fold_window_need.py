"""F176 / CL-976 (K11): a walk-forward fold's training-only re-ask reads its window need off ITS OWN training span.

`run_cell_pipeline`'s `_fold_select` closed over `_need=need`, and `need` is computed from the DEVELOPMENT span's
turnover, a span that holds every fold's test window. So a fold's "infeasible window" verdict read turnover off the
bars it is later tested on. These tests run `_fold_select`'s own source, taken from the loop by its name, against a
planted span: the plant is RED on the base 9b6566be, the twin is GREEN on both.
"""
from __future__ import annotations

import ast
import pathlib
import types

from adaptive_apex.research.pilot_test import trade_unit, window_bars_for

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"


def _fold_select_source() -> str:
    tree = ast.parse(LOOP.read_text(encoding="utf-8"))
    pipe = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_cell_pipeline")
    fn = [n for n in ast.walk(pipe) if isinstance(n, ast.FunctionDef) and n.name == "_fold_select"]
    assert len(fn) == 1, "run_cell_pipeline must define exactly one _fold_select"
    return ast.unparse(fn[0])


def _positions(n, period):
    """A long position held `period` bars, then flat `period` bars: one round trip every 2*period bars."""
    return [1 if (k // period) % 2 == 0 else 0 for k in range(n)]


def _make(dev_positions, train_positions, min_trades=6):
    """Build `_fold_select` from the loop's own source, with the enclosing names the loop would hold."""
    dev_unit = trade_unit(dev_positions, prior=0)
    need = window_bars_for(minimum_trades=min_trades, trips_per_bar=dev_unit.trips_per_bar)
    n = len(train_positions)
    dates = [f"d{k:05d}" for k in range(n)]
    posmap = {k: p for k, p in enumerate(train_positions)}
    iidx = {d: k for k, d in enumerate(dates)}
    calls = []
    fr_stub = types.SimpleNamespace(
        capture_per_trip=lambda *a, **k: calls.append("capture") or 1.0,
        screen=lambda *a, **k: types.SimpleNamespace(present=True, undecidable=None))
    ns = {"posmap": posmap, "iidx": iidx, "need": need, "min_trades": min_trades, "_cost_band": None,
          "toll_multiple": 1.0, "cost": 0.0, "_trade_unit": trade_unit, "window_bars_for": window_bars_for,
          "_fr": fr_stub, "series": [(d, 100.0) for d in dates], "rs": types.SimpleNamespace(WARMUP=0)}
    exec(compile(_fold_select_source(), str(LOOP), "exec"), ns)
    return ns["_fold_select"], dates, need, calls


def test_plant_a_fold_whose_own_span_trades_too_slowly_is_refused_on_its_own_turnover():
    """Development span: a round trip every 10 bars, so the development need is small. The fold's training span
    (600 bars) trips once every 200 bars: at six trades its own need is far over 600. The loop must refuse the
    fold as an infeasible window on ITS span; reading the development need, it went on to the toll gate."""
    sel, dates, dev_need, calls = _make(_positions(3000, 5), _positions(600, 100))
    own_need = window_bars_for(minimum_trades=6, trips_per_bar=trade_unit(_positions(600, 100), prior=0).trips_per_bar)
    assert dev_need <= 600 < own_need                      # the planted gap: the two needs disagree on this span
    ok, why = sel(dates)
    assert ok is False and why.startswith("infeasible window"), why
    assert f"{own_need} bars needed" in why and calls == []


def test_twin_a_fold_whose_own_span_trades_fast_enough_goes_on():
    """The same span shape, trading as fast as the development span: its own need fits, so the window check
    passes and the fold goes on to the capture and the gates, as before."""
    sel, dates, dev_need, calls = _make(_positions(3000, 5), _positions(600, 5))
    ok, why = sel(dates)
    assert ok is True and why == "", why
    assert calls == ["capture"]


def test_the_loop_reads_the_window_need_off_the_fold_and_binds_no_development_need():
    src = _fold_select_source()
    assert "_need=need" not in src
    assert "window_bars_for(" in src and "_tu.trips_per_bar" in src
