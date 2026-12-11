"""F14 / CL-1268 and CL-1290: the daily fetch's price field
(research/R-CL1268-CL1290-daily-field.md).

CL-1268. A vendor bar whose asked field is 0, absent or not finite is REFUSED and
named in the sidecar. It is never replaced by the raw close, never dropped without
a trace, and never entered as NaN.

CL-1290. ONE field declaration per daily file. For a symbol whose two vendor fields
are one series (FX and crypto: no corporate actions, not `.US`), a caller naming
`adjusted_close` is served from, and written to, the declared `close` file. A caller
naming a field that is a genuinely different series from the declared one is served
its field, but never published over the declared file.

PLANTS fail on the code before the fix; TWINS pass on both.
"""

import json
import math

import pytest

from adaptive_apex.data_vendors import market_data as md


class Bar:
    def __init__(self, d, close, adj):
        self.date, self.close, self.adjusted_close = d, close, adj


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    monkeypatch.setattr(md, "_split_adjusted", lambda s, series: series)
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    state = {"calls": [], "bars": [Bar("2026-11-18", 100.0, 90.0),
                                   Bar("2026-11-19", 101.0, 91.0)]}

    class Fake:
        def __init__(self, **k):
            pass

        def fetch_ohlcv(self, symbol, start, end, **k):
            state["calls"].append((symbol, str(end)))
            return [b for b in state["bars"] if b.date <= str(end)]
    import adaptive_apex.data_vendors.eodhd_adapter as E
    monkeypatch.setattr(E, "EodhdAdapter", Fake)
    return tmp_path, state


def _side(p):
    return json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))


def _held(tmp_path, stem, symbol, field, rows="2026-11-18,100.0\n2026-11-19,101.0\n"):
    p = tmp_path / f"{stem}_daily.csv"
    md._publish(p, "date,value\n" + rows, {"symbol": symbol, "vendor": "EODHD", "field": field})
    return p


# ---------------------------------------------------------------- CL-1268

def test_plant_a_zero_adjusted_close_is_refused_not_replaced_by_the_raw_close(world):
    tmp_path, state = world
    state["bars"] = [Bar("2026-11-18", 100.0, 90.0), Bar("2026-11-19", 101.0, 0.0)]
    got = md.get_daily({"symbol": "SPY.US"}, fetched_on="2026-11-19")
    assert got == [("2026-11-18", 90.0)]                  # 101.0, the raw close, never enters
    side = _side(tmp_path / "SPY_US_daily.csv")
    assert side["refused_bars"]["count"] == 1
    assert side["refused_bars"]["dates"] == ["2026-11-19"]
    assert side["refused_bars"]["field"] == "adjusted_close"


def test_plant_a_nan_value_is_refused_not_entered(world):
    tmp_path, state = world
    state["bars"] = [Bar("2026-11-18", 100.0, float("nan")), Bar("2026-11-19", 101.0, 91.0)]
    got = md.get_daily({"symbol": "SPY.US"}, fetched_on="2026-11-19")
    assert got == [("2026-11-19", 91.0)]
    assert not any(math.isnan(v) for _d, v in got)
    assert _side(tmp_path / "SPY_US_daily.csv")["refused_bars"]["dates"] == ["2026-11-18"]


def test_plant_a_zero_close_is_named_not_dropped_silently(world):
    tmp_path, state = world
    state["bars"] = [Bar("2026-11-18", 0.0, 0.0), Bar("2026-11-19", 1.2, 1.2)]
    got = md.get_daily({"symbol": "EURUSD.FOREX"}, fetched_on="2026-11-19")
    assert got == [("2026-11-19", 1.2)]
    side = _side(tmp_path / "EURUSD_FOREX_daily.csv")
    assert side["refused_bars"] == {"count": 1, "field": "close", "dates": ["2026-11-18"],
                                    "reason": side["refused_bars"]["reason"]}


def test_twin_healthy_bars_are_served_unchanged_and_name_no_refusal(world):
    tmp_path, _state = world
    got = md.get_daily({"symbol": "SPY.US"}, fetched_on="2026-11-19")
    assert got == [("2026-11-18", 90.0), ("2026-11-19", 91.0)]
    assert "refused_bars" not in _side(tmp_path / "SPY_US_daily.csv")


# ---------------------------------------------------------------- CL-1290

def test_plant_fx_named_adjusted_close_is_served_the_declared_close_file(world):
    """The CHFZAR mechanism: the tester wrote `close`; the creation reader names
    `adjusted_close` with an older fetched_on. It must neither refetch nor flip
    the file's field, nor drop the newest bar."""
    tmp_path, state = world
    p = _held(tmp_path, "CHFZAR_FOREX", "CHFZAR.FOREX", "close")
    got = md.get_daily({"symbol": "CHFZAR.FOREX", "field": "adjusted_close"},
                       fetched_on="2026-11-18")
    assert state["calls"] == []
    assert got[-1] == ("2026-11-19", 101.0)
    assert _side(p)["field"] == "close"


def test_plant_fx_named_adjusted_close_writes_the_declared_field(world):
    tmp_path, state = world
    md.get_daily({"symbol": "CHFZAR.FOREX", "field": "adjusted_close"}, fetched_on="2026-11-19")
    assert _side(tmp_path / "CHFZAR_FOREX_daily.csv")["field"] == "close"


def test_plant_two_writers_leave_one_field_on_the_file(world):
    """The tester refresh (no field, refresh) and the creation read (named
    adjusted_close) in either order: the file's field never alternates."""
    tmp_path, state = world
    p = tmp_path / "BTC-USD_CC_daily.csv"
    seen = []
    for spec, kw in [({"symbol": "BTC-USD.CC"}, {"refresh": True}),
                     ({"symbol": "BTC-USD.CC", "field": "adjusted_close"}, {"refresh": True}),
                     ({"symbol": "BTC-USD.CC"}, {"refresh": True})]:
        md.get_daily(spec, fetched_on="2026-11-19", **kw)
        seen.append(_side(p)["field"])
    assert seen == ["close", "close", "close"]


def test_plant_a_different_series_is_served_but_never_published_over_the_declared_file(world):
    tmp_path, state = world
    p = _held(tmp_path, "SPY_US", "SPY.US", "adjusted_close",
              rows="2026-11-18,90.0\n2026-11-19,91.0\n")
    got = md.get_daily({"symbol": "SPY.US", "field": "close"}, fetched_on="2026-11-19")
    assert got == [("2026-11-18", 100.0), ("2026-11-19", 101.0)]   # its own field
    assert _side(p)["field"] == "adjusted_close"                    # the file is not taken over
    assert "2026-11-19,91.0" in p.read_text(encoding="utf-8")


def test_twin_a_declared_field_named_by_its_caller_is_published_as_before(world):
    tmp_path, state = world
    p = _held(tmp_path, "ABBN_SW", "ABBN.SW", "close")
    got = md.get_daily({"symbol": "ABBN.SW", "field": "adjusted_close"}, fetched_on="2026-11-19")
    assert got == [("2026-11-18", 90.0), ("2026-11-19", 91.0)]
    assert _side(p)["field"] == "adjusted_close"


def test_twin_fx_file_left_on_adjusted_close_is_still_served_without_refetch(world):
    tmp_path, state = world
    _held(tmp_path, "CHFZAR_FOREX", "CHFZAR.FOREX", "adjusted_close")
    got = md.get_daily({"symbol": "CHFZAR.FOREX", "field": "adjusted_close"},
                       fetched_on="2026-11-19")
    assert state["calls"] == [] and got[0] == ("2026-11-18", 100.0)
