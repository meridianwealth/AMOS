"""CL-483 (F96): a cache file's vintage ledger lives beside the FILE.

The ledger was keyed on the file's stem inside one module-level folder, so
(1) a publish into any other folder, a test's temporary cache included,
appended to the live ledgers, and (2) two files sharing a stem in different
folders (the loop's `X_daily.csv` and the presample or fx-candle store's
`X_daily.csv`) shared one ledger, each publish compared against the other
file and read RESPANNED. research/R-F96-suite-writes-repo-cache.md section 1.
"""
from __future__ import annotations

import pathlib

import pytest

from adaptive_apex.data_vendors import market_data as md


def _text(first: str, n: int) -> str:
    import datetime as dt
    d0 = dt.date.fromisoformat(first)
    rows = [f"{d0 + dt.timedelta(days=i)},{1.0 + i / 100:.4f}" for i in range(n)]
    return "date,value\n" + "\n".join(rows) + "\n"


@pytest.fixture
def live(tmp_path, monkeypatch):
    """Stand-ins for the live cache and its ledger folder: the test asserts
    what reaches them, so they are never the repository's own."""
    cache = tmp_path / "live_cache"
    cache.mkdir()
    monkeypatch.setattr(md, "CACHE", cache)
    monkeypatch.setattr(md, "VINTAGES", cache / "vintages")
    return cache


def test_cl483_plant_a_publish_elsewhere_leaves_the_live_ledgers_alone(live, tmp_path):
    other = tmp_path / "a_tests_own_cache"
    other.mkdir()
    md._publish(other / "PLANT_US_daily.csv", _text("2026-07-01", 2),
                {"symbol": "PLANT.US", "fetched_on": "2026-12-01"})
    assert not (live / "vintages").exists() or not any((live / "vintages").iterdir())
    assert len(md.read_vintages(other / "PLANT_US_daily.csv")) == 1
    assert md.vintage_path(other / "PLANT_US_daily.csv").parent == other / "vintages"


def test_cl483_plant_two_files_of_one_stem_keep_two_ledgers(live):
    series = live / "CHFZAR_FOREX_daily.csv"
    store = live / "fx_candles" / "CHFZAR_FOREX_daily.csv"
    store.parent.mkdir()
    md._publish(series, _text("2000-01-03", 300), {"symbol": "CHFZAR.FOREX", "vendor": "EODHD"})
    md._publish(store, _text("2026-07-01", 5), {"symbol": "CHFZAR.FOREX",
                                                "vendor": "eodhd-intraday-1m"})
    md._publish(series, _text("2000-01-03", 301), {"symbol": "CHFZAR.FOREX", "vendor": "EODHD"})
    rows = md.read_vintages(series)
    assert [r["vendor"] for r in rows] == ["EODHD", "EODHD"]
    assert rows[-1]["previous_digest"] == rows[0]["digest"]
    assert (rows[-1]["change"] or {}).get("kind") != "RESPANNED"
    store_rows = md.read_vintages(store)
    assert len(store_rows) == 1 and store_rows[0]["previous_digest"] is None


def test_cl483_twin_a_cache_root_series_keeps_its_ledger_where_it_was(live):
    series = live / "AMD_US_daily.csv"
    md._publish(series, _text("2020-01-01", 10), {"symbol": "AMD.US"})
    assert md.vintage_path(series) == live / "vintages" / "AMD_US_daily.jsonl"
    assert len(md.read_vintages(series)) == 1
