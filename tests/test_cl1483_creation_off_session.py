"""F03 / CL-1483: the creation loop's daily series is cut to the venue's trading
WEEKDAYS, as the forward path's is (CL-1113), so creation and paper judge one
series. The holiday leg is NOT applied at creation: the calendar answers past
years with later rules (measured: 17,955 pre-2022 US sessions would be deleted;
logged through the door). Research: research/R-F03-11-bare-key-and-fx-session.md.

Plants are RED on the tree before the build; twins are GREEN on both.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
END = dt.date.fromisoformat("2026-09-30")
CLS = "equities_singles"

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


def _loop():
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    redirect_loop_paths(mod, _SANDBOX["data"])
    return mod


def _calendar_days(n=760):
    """Every calendar day, weekends included, each with a small real move."""
    return [((END - dt.timedelta(days=n - 1 - i)).isoformat(), 100.0 + i * 0.01 + (i % 3) * 0.003)
            for i in range(n)]


def _weekdays(n=760):
    return [(d, p) for d, p in _calendar_days(n) if dt.date.fromisoformat(d).weekday() < 5]


def _prepare(mod, sym, series):
    mod.mark = lambda *a, **k: None
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: list(series)
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    return mod.prepare_instrument({"symbol": sym, "screening": "test"}, cls=CLS,
                                  args=_Args(), run_on=END.isoformat(), hunt_ivs={})


def _weekend(dates):
    return [d for d in dates if dt.date.fromisoformat(d).weekday() >= 5]


# ───────────────────────────── plants: creation judges the forward stage's series

def test_plant_creation_drops_weekend_FX_bars():
    cell = _prepare(_loop(), "CHFZAR.FOREX", _calendar_days())
    assert cell is not None
    assert _weekend([d for d, _ in cell.series]) == []


def test_plant_creation_records_what_it_dropped_by_name():
    mod = _loop()
    _prepare(mod, "CHFZAR.FOREX", _calendar_days())
    rd = mod._OFF_SESSION_READINGS[("CHFZAR.FOREX", "1d")]
    assert rd["dropped"] == len(_weekend([d for d, _ in _calendar_days()]))
    # F14 / CL-1517 (session A5, 2026-12-22): the holiday leg is applied at
    # creation now that the calendar is dated; the weekend count above is unchanged
    # (an FX venue has no holiday table).
    assert rd["holidays"] is True


def test_plant_the_weekday_leg_keeps_a_pre_2022_juneteenth_session():
    from adaptive_apex.testing.forward_series import off_session
    bars = [("2020-06-18", 1.0), ("2020-06-19", 1.01), ("2020-06-20", 1.02), ("2020-06-22", 1.03)]
    kept, dropped = off_session(bars, "AAPL.US", "1d", holidays=False)
    assert dropped == ("2020-06-20",)
    assert "2020-06-19" in [d for d, _ in kept]


# ───────────────────────────── twins

def test_twin_a_weekday_FX_series_comes_through_with_its_dates():
    s = _weekdays()
    cell = _prepare(_loop(), "CHFZAR.FOREX", s)
    assert [d for d, _ in cell.series] == [d for d, _ in s[-len(cell.series):]]


def test_twin_crypto_keeps_every_day():
    s = _calendar_days()
    cell = _prepare(_loop(), "BTC-USD.CC", s)
    assert cell is not None
    assert len(_weekend([d for d, _ in cell.series])) > 0


def test_twin_the_forward_default_still_drops_holidays():
    from adaptive_apex.testing.forward_series import off_session
    bars = [("2026-06-18", 1.0), ("2026-06-19", 1.01), ("2026-06-22", 1.02)]
    assert off_session(bars, "AAPL.US", "1d")[1] == ("2026-06-19",)


def test_twin_a_sub_day_interval_is_untouched():
    from adaptive_apex.testing.forward_series import off_session
    bars = [("2026-09-26T10:00:00", 1.0), ("2026-09-27T10:00:00", 1.1)]
    assert off_session(bars, "EURUSD.FOREX", "1h") == (bars, ())
