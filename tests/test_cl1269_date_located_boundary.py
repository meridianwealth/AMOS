"""F62 / CL-1269: a creation revisit reads the reserved holdout boundary, located by its DATE.

RULED by Hussain, ledger addendum 1743 (*"yes"*): build O3', the fixed revisit
boundary, with a DATE locator in place of the index confirmation. Development is
every bar dated before the reserved `boundary_date`; the verdict carries the
located index and its offset; no reservation is rewritten.

THE GAP: every stage of a visit cut its own sequence at 75% of TODAY's bars
(`holdout.boundary_for_dated`), so a revisit of a grown series trained on bars the
first visit had reserved as holdout. The reservation recorded the boundary and no
stage read it. Basis: research/R-CL1269-split-reliability-and-holdout-design.md
(sections 1.1, 3 and 6.1) and research/R-CL96-1-revisit-boundary-four-steps.md.

PLANTS fail on the tree before this build (the locator and the `reservation=` /
`located=` seams do not exist); TWINS pass on it (no reservation is the rolling cut,
unchanged). Every test plants its own data; none reads a live store.
"""
from __future__ import annotations

import ast
import datetime as dt
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import holdout as ho  # noqa: E402
from adaptive_apex.research import holdout_reservation as hr  # noqa: E402

LOOP = REPO / "scripts" / "loop_background.py"


def _days(start, n, *, skip_weekends=True):
    out, d = [], dt.date.fromisoformat(start)
    while len(out) < n:
        if not skip_weekends or d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _reserve(rows, *, instrument="X", bar_size="1d"):
    """The reservation the first visit writes, from that visit's own rows."""
    b = ho.boundary_for_dated(rows)
    return hr.Reservation(instrument, bar_size, ho._iso(rows[-1][0]), b.total, b.index,
                          ho._iso(b.boundary_label), "2026-10-08", "§46.9")


def _func(path, name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def _calls(fn, name):
    return [c for c in ast.walk(fn) if isinstance(c, ast.Call)
            and (getattr(c.func, "id", None) == name or getattr(c.func, "attr", None) == name)]


def _kw(call, name):
    return next((k.value for k in call.keywords if k.arg == name), None)


# ------------------------------------------------------------------ the locator

def test_plant_a_grown_series_keeps_the_reserved_boundary_not_todays_75_percent():
    first = [(d, 0.0) for d in _days("2020-01-01", 800)]
    res = _reserve(first)
    grown = first + [(d, 0.0) for d in _days("2023-01-26", 200)]
    vb = ho.visit_boundary(grown, res)
    assert vb.state == ho.VISIT_LOCATED
    assert vb.index == res.boundary_index and vb.offset == 0
    assert vb.rolling_index == ho.boundary_for_dated(grown).index > vb.index
    assert all(d < res.boundary_date for d, _ in grown[:vb.index])
    assert grown[vb.index][0] == res.boundary_date
    assert vb.holdout_share == pytest.approx((1000 - 600) / 1000)


def test_plant_bars_inserted_before_the_boundary_move_the_index_and_never_the_date():
    """The 2026-12-08 FX publish inserted Sunday bars before the boundary (AUDNZD +429):
    the recorded index then names another day, and development would run into the holdout."""
    first = [(d, 0.0) for d in _days("2015-01-01", 2000)]
    res = _reserve(first)
    sundays = [(d, 0.0) for d in _days("2015-01-01", 2800, skip_weekends=False)
               if dt.date.fromisoformat(d).weekday() == 6 and d < "2016-06-01"]
    restated = sorted(first + sundays)
    assert restated[res.boundary_index][0] != res.boundary_date   # the index moved
    vb = ho.visit_boundary(restated, res)
    assert vb.state == ho.VISIT_LOCATED
    assert vb.offset == len(sundays) > 0
    assert restated[vb.index][0] == res.boundary_date
    assert all(d < res.boundary_date for d, _ in restated[:vb.index])
    assert "offset" in vb.reason and str(vb.offset) in vb.reason


def test_plant_a_trimmed_head_moves_the_index_back_and_the_date_holds():
    first = [(d, 0.0) for d in _days("2015-01-01", 2000)]
    res = _reserve(first)
    trimmed = first[856:]
    vb = ho.visit_boundary(trimmed, res)
    assert vb.state == ho.VISIT_LOCATED and vb.offset == -856
    assert trimmed[vb.index][0] == res.boundary_date


def test_plant_intraday_takes_the_first_bar_of_the_reserved_day_so_the_holdout_only_grows():
    bars = []
    for d in _days("2026-01-05", 40):
        bars += [(f"{d}T{h:02d}:00:00", 0.0) for h in range(0, 24, 4)]
    res = _reserve(bars, bar_size="4h")
    vb = ho.visit_boundary(bars, res)
    assert vb.state == ho.VISIT_LOCATED
    assert bars[vb.index][0][:10] == res.boundary_date
    assert vb.index <= res.boundary_index
    assert res.boundary_index - vb.index < 6                     # under one day's bars
    assert all(d[:10] < res.boundary_date for d, _ in bars[:vb.index])


def test_twin_no_reservation_is_the_rolling_cut_unchanged():
    rows = [(d, 0.0) for d in _days("2020-01-01", 1000)]
    vb = ho.visit_boundary(rows, None)
    assert vb.state == ho.VISIT_UNRESERVED
    assert vb.index == ho.boundary_for_dated(rows).index and vb.offset is None


def test_twin_a_date_not_in_the_series_is_unlocated_and_falls_back_with_its_reason():
    rows = [(d, 0.0) for d in _days("2020-01-01", 1000)]
    res = hr.Reservation("X", "1d", rows[-1][0], 1000, 750, "2020-01-04", "2026-10-08", "§46.9")
    vb = ho.visit_boundary(rows, res)                 # 2020-01-04 is a Saturday
    assert vb.state == ho.VISIT_UNLOCATED
    assert vb.index == vb.rolling_index and vb.offset is None
    assert "2020-01-04" in vb.reason and "R-L02-1" in vb.reason


def test_twin_a_date_at_the_first_row_leaves_no_development_and_is_unlocated():
    rows = [(d, 0.0) for d in _days("2020-01-01", 100)]
    res = hr.Reservation("X", "1d", rows[-1][0], 100, 75, rows[0][0], "2026-10-08", "§46.9")
    vb = ho.visit_boundary(rows, res)
    assert vb.state == ho.VISIT_UNLOCATED and vb.index == vb.rolling_index


def test_twin_the_reservation_is_read_and_never_rewritten(tmp_path):
    path = tmp_path / "holdout_reservations.jsonl"
    first = [(d, 0.0) for d in _days("2020-01-01", 800)]
    ho.reserve_dated(str(path), first, instrument="X", bar_size="1d", reserved_on="2026-10-08")
    before = path.read_bytes()
    res = hr.lookup(str(path), "X", "1d")
    ho.visit_boundary(first + [(d, 0.0) for d in _days("2023-01-26", 200)], res)
    assert path.read_bytes() == before


# ------------------------------------------------------------------ the reservation check

def test_plant_a_located_boundary_reads_LOCATED_with_its_offset_not_MISMATCH():
    first = [(d, 0.0) for d in _days("2015-01-01", 2000)]
    res = _reserve(first)
    vb = ho.visit_boundary(first[856:], res)
    state, reason = hr.check(res, holdout_start_index=vb.index, n_in_sample=vb.index,
                             located=vb)
    assert state == "LOCATED" and "offset -856" in reason


def test_twin_a_slice_that_does_not_end_at_the_located_boundary_is_still_a_mismatch():
    first = [(d, 0.0) for d in _days("2015-01-01", 2000)]
    res = _reserve(first)
    vb = ho.visit_boundary(first[856:], res)
    state, _ = hr.check(res, holdout_start_index=vb.index + 5, n_in_sample=vb.index + 5,
                        located=vb)
    assert state == "MISMATCH"
    assert hr.check(res, holdout_start_index=res.boundary_index,
                    n_in_sample=res.boundary_index)[0] == "VERIFIED"


def test_plant_the_pilot_states_LOCATED_and_is_not_refused_under_enforce(tmp_path):
    from adaptive_apex.research.pilot_test import run_pilot
    from adaptive_apex.research.spawn import spawn
    e = {"E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
         "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
         "E11_holding": "none (conditional exit)", "E12_lookback": "20 bars + 252 warm-up",
         "E13_sizing": "full", "E14_benchmark": "buy-and-hold of the same instrument"}
    strategy = spawn(tmp_path / "spawn_pool.jsonl", strategy_id="P1269", spawned_on="2026-10-04",
                     shape="breakout", convention_cutoff="2026-10-01", instrument="SPY",
                     bar_size="1d", origin="mechanism-cited",
                     origin_reference="Dennis & Eckhardt (1983)", mechanism_stated=True,
                     e_fields=e, route="harness")
    days = _days("2020-01-01", 120)
    res = hr.Reservation("SPY", "1d", days[99], 100, 75, days[75], "2026-09-01", "§46.9")
    shifted = days[5:]                                     # five head bars respanned away
    vb = ho.visit_boundary([(d, 0.0) for d in shifted], res)
    assert vb.index == 70
    n = vb.index
    v = run_pilot(tmp_path / "spawn_pool.jsonl", strategy=strategy,
                  in_sample_returns=[0.01 if i % 5 == 0 else 0.0 for i in range(n)],
                  holdout_start_index=n, minimum_trades=10,
                  minimum_trades_provenance="measured: phase1 turnover table",
                  trips_per_bar=0.2,
                  regime_labels={f"{i:06d}": (("bull" if (i // 25) % 2 else "bear"), "FILTERED")
                                 for i in range(n)},
                  run_on="2026-10-05", reservation=res, located=vb)
    assert "LOCATED" in v.reason and "offset -5" in v.reason


# ------------------------------------------------------------------ the loop's stages

def test_plant_the_station_develops_only_on_bars_before_the_reserved_date():
    from adaptive_apex.research import station_doors as sd
    days = _days("2018-01-01", 1300)
    series = [(d, 100.0 * (1.0 + 0.001 * ((i % 7) - 3))) for i, d in enumerate(days)]
    labels = {d: ("bull", "FILTERED") for d in days}
    warm = 252
    first_dated = [(d, 0.0) for d in days[warm:1000]]
    res = _reserve(first_dated)

    def fn(view, i, p, pos):
        return 1 if (i // p["n"]) % 2 else 0

    grid = [{"n": 5}, {"n": 9}]
    b = sd.build(series, fn, grid, cost=0.0, labels=labels, warmup=warm, reservation=res)
    dev_dates = [d for d, _ in b.dated[:b.dev_n]]
    assert dev_dates[-1] < res.boundary_date <= b.dated[b.dev_n][0]
    twin = sd.build(series, fn, grid, cost=0.0, labels=labels, warmup=warm)
    assert twin.dev_n == ho.boundary_for_dated(list(twin.dated)).index > b.dev_n


def test_plant_the_registration_row_counts_the_located_holdout(tmp_path, monkeypatch):
    import scripts.loop_background as lb
    pool = tmp_path / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    monkeypatch.setattr(lb, "POOL", pool)
    monkeypatch.setattr(lb, "log", lambda *a, **k: None)
    days = _days("2018-01-01", 1000)
    res = _reserve([(d, 0.0) for d in days[:800]])
    row = lb._registration_record("BG-S-1269", "2026-12-11", "trend", "AMD.US", "1d",
                                  days, 252, 10, registered_day="2026-12-11",
                                  reservation=res)
    assert row["effective_n_planned"]["value"] == float(1000 - res.boundary_index)
    twin = lb._registration_record("BG-S-1269T", "2026-12-11", "trend", "AMD.US", "1d",
                                   days, 252, 10, registered_day="2026-12-11")
    assert twin["effective_n_planned"]["value"] == float(
        1000 - ho.boundary_for_dated([(d, 0.0) for d in days]).index)


def test_plant_the_judge_cuts_every_stage_at_the_visit_boundary_and_says_so():
    fn = _func(LOOP, "judge_survivor")
    assert any(a.arg == "reservation" for a in fn.args.args + fn.args.kwonlyargs)
    src = ast.unparse(fn)
    assert "boundary_for_dated(" not in src
    for name in ("_registration_record", "build"):
        calls = [c for c in _calls(fn, name) if _kw(c, "reservation") is not None]
        assert calls, f"{name} is handed the reservation"
    assert "'holdout_boundary': _holdout_boundary" in src


def test_plant_the_cell_pipeline_hands_every_stage_one_located_boundary():
    fn = _func(LOOP, "run_cell_pipeline")
    js = _calls(fn, "judge_survivor")
    assert js and all(_kw(c, "reservation") is not None for c in js)
    pilots = _calls(fn, "run_pilot")
    assert pilots and all(_kw(c, "located") is not None for c in pilots)
    assert _calls(fn, "visit_boundary"), "the visit's boundary comes from the locator"
    lines = {name: min(c.lineno for c in _calls(fn, name))
             for name in ("reserve_dated", "visit_boundary", "run_pilot")}
    assert lines["reserve_dated"] < lines["visit_boundary"] < lines["run_pilot"]


# ------------------------------------------------------------------ the replay (CL-827)

def test_plant_the_inputs_manifest_records_the_reservation_the_judge_cut_at():
    from adaptive_apex.research import judged_replay as jr
    res = hr.Reservation("X", "1d", "2026-10-01", 100, 75, "2026-05-01", "2026-09-01", "§46.9")
    assert "reservation" in jr.MANIFEST
    ident = jr.reservation_identity(res)
    assert ident["supplied"] and ident["boundary_date"] == "2026-05-01"
    assert ident["boundary_index"] == 75
    assert jr.reservation_identity(None)["supplied"] is False


def test_plant_a_replay_rebuilds_the_reservation_from_the_rows_manifest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "replay_judged_row_cl1269", REPO / "scripts" / "replay_judged_row.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from adaptive_apex.research import judged_replay as jr
    res = hr.Reservation("X", "1d", "2026-10-01", 100, 75, "2026-05-01", "2026-09-01", "§46.9")
    row = {"strategy_id": "S-1", "instrument": "X", "family": "trend", "run_on": "2026-10-01",
           "interval": "1d", "inputs": {"reservation": jr.reservation_identity(res),
                                        "cost": 0.001}}
    got, _made = mod.recorded_spec(row)
    assert got["reservation"]["boundary_date"] == "2026-05-01"
    assert got["reservation"]["boundary_index"] == 75
    row["inputs"]["reservation"] = jr.reservation_identity(None)
    assert "reservation" not in mod.recorded_spec(row)[0]


# ------------------------------------------------------------------ CL-1447: the thin flag

def test_plant_a_thin_holdout_reads_thin_on_the_boundary_owner():
    rows = [(d, 0.0) for d in _days("2020-01-01", 100)]          # 25 holdout rows
    b = ho.boundary_for_dated(rows)
    assert b.holdout < ho.THIN_HOLDOUT_ROWS and b.thin_note
    assert b.thin is True
    assert getattr(b, "thin", False) is True                    # the callers' reading


def test_twin_a_full_holdout_is_not_thin():
    rows = [(d, 0.0) for d in _days("2020-01-01", 1000)]
    assert ho.boundary_for_dated(rows).thin is False
    assert ho.visit_boundary(rows, None).thin is False


def test_plant_the_visit_reports_thin_on_its_own_located_holdout():
    first = [(d, 0.0) for d in _days("2020-01-01", 100)]
    res = _reserve(first)
    assert ho.visit_boundary(first, res).thin is True


def test_plant_the_creation_screen_calibration_reads_the_visits_thin_flag():
    fn = _func(LOOP, "run_cell_pipeline")
    cals = [c for c in _calls(fn, "Calibration") if _kw(c, "holdout_is_thin") is not None]
    assert cals and all(ast.unparse(_kw(c, "holdout_is_thin")) == "_visit.thin" for c in cals)
