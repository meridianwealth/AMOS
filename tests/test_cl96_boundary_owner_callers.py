"""CL-96 (F62-BOUNDARY-OWNER-CALLERS): the boundary owner's two stage contracts,
passed by the loops that call them.

THE GAP: `ScreenRecord.development_bars` (I45) and `run_pilot(reservation=)` (I46)
were built and passed by no production caller. Every creation screen's basis read
"(span not stated)" and every pilot read "holdout boundary UNVERIFIED: no
reservation on record", even where `holdout_reservations.jsonl` held one
(S-BG-29606, VRT.US 1d, 2026-11-19).

THE RULING IT KEEPS: R-L02-1 (ledger 1f14895b) made the reservation RECORDING only.
So the creation loop hands the pilot its reservation in `reservation_mode="record"`:
a MISMATCH is stated on the verdict and NOT refused. Refusing is R-CL96-1, Hussain's.
research/R-CL96-boundary-owner-callers.md is the basis.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import holdout_reservation as hr  # noqa: E402
from adaptive_apex.research.pilot_test import PilotRefused, run_pilot  # noqa: E402
from adaptive_apex.research.spawn import spawn  # noqa: E402

LOOP = REPO / "scripts" / "loop_background.py"
KK = REPO / "scripts" / "loop_kk_queue.py"
FIRST = REPO / "scripts" / "loop_first_pass.py"

E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)", "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full", "E14_benchmark": "buy-and-hold of the same instrument",
}

RES = hr.Reservation("SPY", "1d", "2026-10-01", 100, 75, "2026-05-01", "2026-09-01", "§46.9")


def _pilot(tmp_path, n_bars, holdout_at, reservation, **kw):
    pool = tmp_path / "spawn_pool.jsonl"
    strategy = spawn(pool, strategy_id="P96", spawned_on="2026-10-04", shape="breakout",
                     convention_cutoff="2026-10-01", instrument="SPY", bar_size="1d",
                     origin="mechanism-cited", origin_reference="Dennis & Eckhardt (1983)",
                     mechanism_stated=True, e_fields=E_FIELDS, route="harness")
    returns = [0.01 if i % 5 == 0 else 0.0 for i in range(n_bars)]
    labels = {f"{i:06d}": (("bull" if (i // 25) % 2 else "bear"), "FILTERED") for i in range(n_bars)}
    return run_pilot(pool, strategy=strategy, in_sample_returns=returns, holdout_start_index=holdout_at,
                     minimum_trades=10, minimum_trades_provenance="measured: phase1 turnover table",
                     trips_per_bar=0.2, regime_labels=labels, run_on="2026-10-05",
                     reservation=reservation, **kw)


# ------------------------------------------------------------------ the pilot's record mode

def test_plant_a_moved_boundary_in_record_mode_is_stated_not_refused(tmp_path):
    """The rolling boundary of a revisit (90 of a grown series against the reserved 75) is
    the case R-CL96-1 asks about: recorded on the verdict, the pilot not halted."""
    v = _pilot(tmp_path, 90, 90, RES, reservation_mode="record")
    assert v.outcome == "continue"
    assert "holdout boundary MISMATCH" in v.reason and "bar 75" in v.reason
    assert "recorded only" in v.reason and "R-L02-1" in v.reason


def test_plant_record_mode_states_a_matching_reservation_as_verified(tmp_path):
    v = _pilot(tmp_path, 75, 75, RES, reservation_mode="record")
    assert "holdout boundary VERIFIED" in v.reason


def test_twin_the_default_mode_still_refuses_a_moved_boundary(tmp_path):
    """I46's own contract is unchanged: a caller that does not ask for record mode is refused."""
    with pytest.raises(PilotRefused, match="not the reserved one"):
        _pilot(tmp_path, 90, 90, RES)


def test_plant_record_mode_with_no_reservation_still_reads_unverified(tmp_path):
    v = _pilot(tmp_path, 75, 75, None, reservation_mode="record")
    assert "holdout boundary UNVERIFIED" in v.reason


def test_plant_an_unknown_reservation_mode_is_refused_by_name(tmp_path):
    with pytest.raises(PilotRefused, match="reservation_mode"):
        _pilot(tmp_path, 75, 75, RES, reservation_mode="advisory")


# ------------------------------------------------------------------ the creation loop

def _func(path, name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def _calls(fn, name):
    return [c for c in ast.walk(fn) if isinstance(c, ast.Call)
            and (getattr(c.func, "id", None) == name or getattr(c.func, "attr", None) == name)]


def _kw(call, name):
    return next((k.value for k in call.keywords if k.arg == name), None)


def test_plant_every_creation_screen_states_its_development_span():
    calls = _calls(_func(LOOP, "run_cell_pipeline"), "ScreenRecord")
    assert len(calls) == 3
    for c in calls:
        v = _kw(c, "development_bars")
        assert v is not None and ast.unparse(v) == "dev_n", ast.unparse(c)


def test_plant_a_screen_its_span_cannot_hold_is_marked_on_the_cell():
    """I45 refuses a window at or beyond the span; the loop marks the cell rather than
    letting the refusal end the sweep."""
    fn = _func(LOOP, "run_cell_pipeline")
    handlers = [h for h in ast.walk(fn) if isinstance(h, ast.ExceptHandler)
                and h.type is not None and "ScreenMisuse" in ast.unparse(h.type)]
    assert handlers, "a ScreenMisuse at the screen is caught in the cell"
    body = ast.unparse(handlers[0])
    assert "mark(" in body and "continue" in body


def test_plant_the_creation_pilot_is_handed_its_reservation_record_only():
    calls = _calls(_func(LOOP, "run_cell_pipeline"), "run_pilot")
    assert len(calls) == 1
    c = calls[0]
    assert _kw(c, "reservation") is not None
    mode = _kw(c, "reservation_mode")
    assert isinstance(mode, ast.Constant) and mode.value == "record"


def test_twin_the_reservation_is_read_after_it_is_written():
    """The pilot reads the record the cell's first visit wrote, so the write comes first."""
    src = _func(LOOP, "run_cell_pipeline")
    lines = {name: min(c.lineno for c in _calls(src, name))
             for name in ("reserve_dated", "run_pilot")}
    assert lines["reserve_dated"] < lines["run_pilot"]


def test_plant_the_one_shot_screens_state_their_span():
    kk = _calls(ast.parse(KK.read_text(encoding="utf-8")), "ScreenRecord")
    # the per-instrument screen; the pair screen's raw-bar boundary is CL-185's, not this row's
    # dated 2026-12-23 (F17 / CL-1625): the screen reads its position through `e_fields_for`
    per_instrument = [c for c in kk if "e_fields_for(family" in ast.unparse(c)]
    assert per_instrument and all(_kw(c, "development_bars") is not None for c in per_instrument)
    fp = _calls(ast.parse(FIRST.read_text(encoding="utf-8")), "ScreenRecord")
    assert fp and all(_kw(c, "development_bars") is not None for c in fp)
