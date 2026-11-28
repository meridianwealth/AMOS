"""CSV storage layer tests: write-then-read-back, atomicity, idempotency,
and the overwrite-anomaly guard — the storage-layer half of the "a
successful fetch is not a successful, verified store" requirement.
"""

from __future__ import annotations

import csv

import pytest

from adaptive_apex.data_vendors.base import CanonicalBar, CorporateAction
from adaptive_apex.data_vendors.storage import (
    StorageIntegrityError,
    load_actions,
    load_bars,
    store_actions,
    store_bars,
)
from datetime import date

VENDOR = "eodhd"
SYMBOL = "AAPL"


def _bar(d: date, close: float) -> CanonicalBar:
    return CanonicalBar(
        symbol=SYMBOL, date=d, open=close, high=close, low=close, close=close,
        adjusted_close=close, volume=1000.0, source_vendor=VENDOR,
    )


def test_store_then_load_round_trips_exactly(tmp_path):
    bars = [_bar(date(2020, 1, 1), 100.0), _bar(date(2020, 1, 2), 101.5)]
    n = store_bars(tmp_path, VENDOR, SYMBOL, bars)
    assert n == 2
    reloaded = load_bars(tmp_path, VENDOR, SYMBOL)
    assert reloaded == sorted(bars, key=lambda b: b.date)


def test_re_running_the_same_ingest_is_idempotent(tmp_path):
    bars = [_bar(date(2020, 1, 1), 100.0)]
    store_bars(tmp_path, VENDOR, SYMBOL, bars)
    store_bars(tmp_path, VENDOR, SYMBOL, bars)
    assert len(load_bars(tmp_path, VENDOR, SYMBOL)) == 1


def test_partial_refetch_does_not_delete_dates_it_did_not_mention(tmp_path):
    store_bars(tmp_path, VENDOR, SYMBOL, [
        _bar(date(2020, 1, 1), 100.0),
        _bar(date(2020, 1, 2), 101.0),
        _bar(date(2020, 1, 3), 102.0),
    ])
    # a later re-fetch only returns one of the three dates
    store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 2), 101.0)])
    reloaded = load_bars(tmp_path, VENDOR, SYMBOL)
    assert {b.date for b in reloaded} == {date(2020, 1, 1), date(2020, 1, 2), date(2020, 1, 3)}


def test_overwriting_an_existing_date_with_a_wildly_different_close_raises(tmp_path):
    store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 100.0)])
    with pytest.raises(StorageIntegrityError):
        store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 1.0)])
    # the bad overwrite must not have landed
    assert load_bars(tmp_path, VENDOR, SYMBOL)[0].close == 100.0


def test_overwrite_anomaly_guard_can_be_explicitly_acknowledged(tmp_path):
    store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 100.0)])
    store_bars(
        tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 1.0)],
        allow_overwrite_anomaly=True,
    )
    assert load_bars(tmp_path, VENDOR, SYMBOL)[0].close == 1.0


def test_a_small_legitimate_price_move_does_not_trip_the_anomaly_guard(tmp_path):
    store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 100.0)])
    store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 103.0)])
    assert load_bars(tmp_path, VENDOR, SYMBOL)[0].close == 103.0


def test_a_crash_mid_write_leaves_the_previous_good_file_untouched(tmp_path, monkeypatch):
    store_bars(tmp_path, VENDOR, SYMBOL, [_bar(date(2020, 1, 1), 100.0)])

    original_writerow = csv.DictWriter.writerow
    call_count = {"n": 0}

    def _flaky_writerow(self, row):
        call_count["n"] += 1
        if call_count["n"] == 2:
            raise RuntimeError("simulated crash mid-write")
        return original_writerow(self, row)

    monkeypatch.setattr(csv.DictWriter, "writerow", _flaky_writerow)

    with pytest.raises(RuntimeError):
        store_bars(tmp_path, VENDOR, SYMBOL, [
            _bar(date(2020, 1, 1), 100.0),
            _bar(date(2020, 1, 2), 101.0),
        ])

    monkeypatch.undo()
    # the file from before the crash must be intact, not half-written
    reloaded = load_bars(tmp_path, VENDOR, SYMBOL)
    assert reloaded == [_bar(date(2020, 1, 1), 100.0)]
    # no stray temp file left behind
    tmp_files = list((tmp_path / VENDOR).glob("*.tmp"))
    assert tmp_files == []


def test_corporate_actions_round_trip_splits_and_dividends(tmp_path):
    actions = [
        CorporateAction(symbol=SYMBOL, ex_date=date(2020, 8, 31), action_type="split",
                         split_factor=4.0, dividend_amount=None, source_vendor=VENDOR),
        CorporateAction(symbol=SYMBOL, ex_date=date(2020, 11, 6), action_type="dividend",
                         split_factor=None, dividend_amount=0.205, source_vendor=VENDOR),
    ]
    n = store_actions(tmp_path, VENDOR, SYMBOL, actions)
    assert n == 2
    reloaded = load_actions(tmp_path, VENDOR, SYMBOL)
    assert reloaded == sorted(actions, key=lambda a: a.ex_date)


def test_a_split_and_a_dividend_on_the_same_date_do_not_collide(tmp_path):
    same_day = date(2020, 8, 31)
    actions = [
        CorporateAction(symbol=SYMBOL, ex_date=same_day, action_type="split",
                         split_factor=4.0, dividend_amount=None, source_vendor=VENDOR),
        CorporateAction(symbol=SYMBOL, ex_date=same_day, action_type="dividend",
                         split_factor=None, dividend_amount=0.10, source_vendor=VENDOR),
    ]
    store_actions(tmp_path, VENDOR, SYMBOL, actions)
    reloaded = load_actions(tmp_path, VENDOR, SYMBOL)
    assert len(reloaded) == 2


def test_loading_from_a_nonexistent_file_returns_an_empty_list(tmp_path):
    assert load_bars(tmp_path, VENDOR, "NEVERSTORED") == []
    assert load_actions(tmp_path, VENDOR, "NEVERSTORED") == []
