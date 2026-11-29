"""F14 / CL-984: a caller that NAMES its daily price field is never served the
other field from the cache; a field change is a cache miss for it.

PLANT: the cache holds `close` (written by a no-field reader); the creation path
asks for `adjusted_close` and, before the build, was served the close. TWIN: the
cache already holds the named field and is served with no fetch; a caller that
names no field is served what the file holds, unchanged by this build.
"""

import json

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
    calls = []

    class Fake:
        def __init__(self, **k):
            pass

        def fetch_ohlcv(self, *a, **k):
            calls.append(a[0])
            return [Bar("2026-11-18", 100.0, 90.0), Bar("2026-11-19", 101.0, 91.0)]
    import adaptive_apex.data_vendors.eodhd_adapter as E
    monkeypatch.setattr(E, "EodhdAdapter", Fake)
    return tmp_path, calls


def _held(tmp_path, field):
    p = tmp_path / "ABBN_SW_daily.csv"
    md._publish(p, "date,value\n2026-11-18,100.0\n2026-11-19,101.0\n",
                {"symbol": "ABBN.SW", "vendor": "EODHD", "field": field})
    return p


def test_plant_a_named_field_is_not_served_the_other_field(world):
    tmp_path, calls = world
    p = _held(tmp_path, "close")
    got = md.get_daily({"symbol": "ABBN.SW", "field": "adjusted_close"}, fetched_on="2026-11-19")
    assert calls == ["ABBN.SW"]                                   # re-fetched
    assert got == [("2026-11-18", 90.0), ("2026-11-19", 91.0)]   # its own field
    side = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    assert side["field"] == "adjusted_close"


def test_twin_the_named_field_already_held_is_served_from_the_cache(world):
    tmp_path, calls = world
    _held(tmp_path, "adjusted_close")
    got = md.get_daily({"symbol": "ABBN.SW", "field": "adjusted_close"}, fetched_on="2026-11-19")
    assert calls == [] and got == [("2026-11-18", 100.0), ("2026-11-19", 101.0)]


def test_a_caller_that_names_no_field_reads_what_the_file_holds(world):
    tmp_path, calls = world
    _held(tmp_path, "adjusted_close")
    got = md.get_daily({"symbol": "ABBN.SW"}, fetched_on="2026-11-19")
    assert calls == [] and got[0] == ("2026-11-18", 100.0)       # not this build's choice
