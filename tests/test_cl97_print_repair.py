"""F18 / CL-97, R-CL97-1 (session A2, 2026-12-02; PROVISIONAL under ledger
0766b79b): a daily bad print is repaired ONLY where the instrument's own 1h
record refutes it, to the previous close, the date kept, and recorded.

Plants (RED before `adaptive_apex/series/print_repair.py` existed and the loop
called it) and twins (healthy, same path). Research and gate:
research/R-CL97-1-bad-print-alter.md, scripts/mc_cl97_1_corroborated_repair.py.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import math
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
END = dt.date.fromisoformat("2026-09-30")
SYM, CLS = "CHFZAR.FOREX", "equities_singles"
SPIKE = 120                      # the planted bar's index

_SANDBOX: dict = {}


@pytest.fixture(autouse=True)
def _stage_sandbox(tmp_path_factory):
    """As `tests/test_cl941_cl948_first_block.py`: the loop's stores in a
    scratch of this test's own, so no live store is written."""
    from adaptive_apex.research.loop_sandbox import station_one_stores
    _SANDBOX["data"] = tmp_path_factory.mktemp("stage") / "data"
    try:
        with station_one_stores(_SANDBOX["data"]):
            yield
    finally:
        _SANDBOX.clear()


def _policy():
    from adaptive_apex.research.outlier_policy import load_policy
    return load_policy(str(REPO))


def _days(n=600):
    # F03 / CL-1483 (2026-12-22): WEEKDAY dates. An FX venue trades no weekend,
    # and creation now drops a weekend-dated daily bar as the forward path does.
    days, d = [], END
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    return [day.isoformat() for day in reversed(days)]


def _true(n=600):
    # a gently wandering series: a neighbourhood with dispersion, so the rule judges
    return [100.0 * math.exp(0.01 * math.sin(i / 3.0) + 0.0001 * i) for i in range(n)]


def _hourly(closes, days):
    """One 1h row per day at 20:00, carrying that day's close."""
    return [(f"{d} 20:00", c) for d, c in zip(days, closes)]


def _glitch():
    """A daily print 2x the truth for one bar; the 1h record shows the truth."""
    days, true = _days(), _true()
    daily = list(true)
    daily[SPIKE] = true[SPIKE] * 2.0
    return list(zip(days, daily)), _hourly(true, days)


def _real():
    """A REAL one-bar spike-and-revert: the 1h record shows it too."""
    days, true = _days(), _true()
    true[SPIKE] = true[SPIKE] * 2.0
    return list(zip(days, true)), _hourly(true, days)


# ──────────────────────────────────────────────── the module, directly

def test_plant_a_refuted_print_is_set_to_the_previous_close():
    from adaptive_apex.series import print_repair as pr
    series, hourly = _glitch()
    out, rd = pr.repair(series, _policy(), pr.day_returns(hourly))
    assert rd["state"] == pr.REPAIRED and len(rd["repaired"]) == 1
    assert out[SPIKE][1] == series[SPIKE - 1][1], "previous close: no new price that day"
    assert [d for d, _ in out] == [d for d, _ in series], "dates and count kept"
    rec = rd["repaired"][0]
    assert rec["rule"] == "print_repair" and rec["original"] == series[SPIKE][1]
    assert abs(rec["h1_day_return"]) < 0.5 * abs(rec["jump"])


def test_twin_a_real_spike_the_1h_record_shows_is_never_touched():
    """The store's NOK.US 2021-01-27 case: flagged, and real."""
    from adaptive_apex.series import print_repair as pr
    series, hourly = _real()
    out, rd = pr.repair(series, _policy(), pr.day_returns(hourly))
    assert out == series
    assert rd["state"] == pr.WATCHED and rd["repaired"] == []
    assert any(w["why"] == "the 1h record shows the move" for w in rd["watched"])


def test_twin_no_1h_reading_is_not_a_refutation():
    from adaptive_apex.series import print_repair as pr
    series, _ = _glitch()
    out, rd = pr.repair(series, _policy(), {})
    assert out == series
    assert any(w["why"] == "no 1h reading that day" for w in rd["watched"])


def test_twin_a_level_that_persists_is_not_a_print():
    from adaptive_apex.series import print_repair as pr
    days, true = _days(), _true()
    daily = [p * (2.0 if i >= SPIKE else 1.0) for i, p in enumerate(true)]
    out, rd = pr.repair(list(zip(days, daily)), _policy(),
                        pr.day_returns(_hourly(true, days)))
    assert out == list(zip(days, daily)) and rd["repaired"] == []


def test_twin_a_clean_series_reads_CLEAN():
    from adaptive_apex.series import print_repair as pr
    days, true = _days(), _true()
    out, rd = pr.repair(list(zip(days, true)), _policy(),
                        pr.day_returns(_hourly(true, days)))
    assert out == list(zip(days, true)) and rd["state"] == pr.CLEAN


def test_day_returns_read_the_last_hour_of_each_day():
    from adaptive_apex.series import print_repair as pr
    rows = [("2026-01-01 10:00", 1.0), ("2026-01-01 20:00", 2.0),
            ("2026-01-02 09:00", 9.0), ("2026-01-02 20:00", 4.0)]
    assert pr.day_returns(rows) == {"2026-01-02": pytest.approx(math.log(2.0))}


def test_the_rule_built_is_the_rule_simulated():
    """The module's numbers are the pre-registered gate's (R-CL97-1 step 4)."""
    from adaptive_apex.series import print_repair as pr
    spec = importlib.util.spec_from_file_location(
        "mc_cl97_1", REPO / "scripts" / "mc_cl97_1_corroborated_repair.py")
    mc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mc)
    assert (pr.SHAPE, pr.REFUTE) == (mc.SHAPE, mc.REFUTE)


# ──────────────────────────────────────────────── the loop's own stage

def _loop():
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    redirect_loop_paths(mod, _SANDBOX["data"])
    return mod


def _prepare(mod, series, hourly):
    mod.mark = lambda *a, **k: None
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: list(series)
    mod._cached_hourly_rows = lambda spec, run_on: list(hourly)
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    return mod.prepare_instrument({"symbol": SYM, "screening": "test"}, cls=CLS,
                                  args=_Args(), run_on=END.isoformat(), hunt_ivs={})


def test_plant_the_loop_judges_the_repaired_series_and_records_it():
    mod = _loop()
    series, hourly = _glitch()
    cell = _prepare(mod, series, hourly)
    assert cell is not None
    by_date = dict(cell.series)
    d = series[SPIKE][0]
    assert by_date[d] == pytest.approx(series[SPIKE - 1][1])
    rd = mod._PRINT_REPAIR_READINGS[(SYM, "1d")]
    assert rd["state"] == "REPAIRED" and rd["repaired"][0]["date"] == d


def test_twin_the_loop_leaves_a_real_spike_alone():
    mod = _loop()
    series, hourly = _real()
    cell = _prepare(mod, series, hourly)
    assert dict(cell.series)[series[SPIKE][0]] == pytest.approx(series[SPIKE][1])


def test_plant_the_judged_row_carries_the_reading():
    src = LOOP.read_text(encoding="utf-8")
    assert '"print_repair": _PRINT_REPAIR_READINGS.get(' in src
