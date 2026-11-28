"""F14 / R-F14L-2, PROVISIONAL (Hussain's direction, ledger 0766b79b): the vintage
row keeps the newest bar's FULL stamp, and EODHD intraday arrival is summarised
from the ledger by `publication_lag`'s own reader.

PLANT: an intraday file published twice; before the build the row kept only the
date, so no arrival could be read. TWIN: a row without the stamp (written before
the build) is not an observation, never a lag of zero.
"""

import datetime as dt

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.runtime import publication_lag as pl
from adaptive_apex.series import vintage_arrival as va

UTC = dt.timezone.utc


def _pub(path, rows, observed):
    text = "date,value\n" + "".join(f"{d},{v}\n" for d, v in rows)
    md._publish(path, text, {"vendor": "eodhd-intraday", "fetched_on": observed[:10],
                             "observed_at": observed})


def test_plant_the_row_keeps_the_newest_bars_full_stamp(tmp_path):
    path = tmp_path / "AAA_US_1h.csv"
    _pub(path, [("2026-11-19 14:00", 1.0), ("2026-11-19 15:00", 1.1)], "2026-11-19T18:00:00+00:00")
    row = md.read_vintages(path)[-1]
    assert row["last"] == "2026-11-19"                    # the fingerprint's date, unchanged
    assert row["last_stamp"] == "2026-11-19 15:00"        # the full stamp, new


def test_plant_arrival_is_read_from_two_fetches_by_the_existing_reader(tmp_path):
    path = tmp_path / "AAA_US_1h.csv"
    rows = [("2026-11-19 14:00", 1.0), ("2026-11-19 15:00", 1.1)]
    _pub(path, rows, "2026-11-19T17:00:00+00:00")
    _pub(path, rows + [("2026-11-19 16:00", 1.2)], "2026-11-20T09:00:00+00:00")
    s = va.sightings(md.read_vintages(path), symbol="AAA.US")
    assert [x.closes[0] for x in s] == [dt.datetime(2026, 11, 19, 16, tzinfo=UTC),
                                         dt.datetime(2026, 11, 19, 17, tzinfo=UTC)]
    lags = pl.observed_lags(s)
    assert lags == {"eodhd-intraday": [(dt.datetime(2026, 11, 20, 9, tzinfo=UTC)
                                        - dt.datetime(2026, 11, 19, 17, tzinfo=UTC)).total_seconds()]}


def test_twin_a_row_without_the_stamp_is_not_an_observation():
    rows = [{"vendor": "eodhd-intraday", "file": "AAA_US_1h.csv", "observed_at": "2026-11-19T17:00:00+00:00",
             "last": "2026-11-19"},
            {"vendor": "eodhd-intraday", "file": "AAA_US_1h.csv", "observed_at": "2026-11-20T09:00:00+00:00",
             "last": "2026-11-19"}]
    assert va.sightings(rows, symbol="AAA.US") == []
    out = va.summary({"AAA.US": rows})
    assert out == {} or all(v.state == pl.UNMEASURED for v in out.values())


def test_the_15m_file_closes_five_minutes_after_its_stamp():
    rows = [{"vendor": "eodhd-intraday", "file": "AAA_US_15m.csv", "last_stamp": "2026-11-19 15:45",
             "observed_at": "2026-11-19T15:50:00+00:00"}]
    s = va.sightings(rows, symbol="AAA.US")
    assert s[0].closes[0] == dt.datetime(2026, 11, 19, 15, 50, tzinfo=UTC)


def test_a_bar_still_forming_at_the_fetch_and_other_vendors_are_skipped():
    forming = {"vendor": "eodhd-intraday", "file": "AAA_US_1h.csv", "last_stamp": "2026-11-19 15:00",
               "observed_at": "2026-11-19T15:30:00+00:00"}
    other = {"vendor": "binance-public-klines", "file": "BTC-USD_CC_1h.csv",
             "last_stamp": "2026-11-19 15:00", "observed_at": "2026-11-19T18:00:00+00:00"}
    daily = {"vendor": "EODHD", "file": "AAA_US_daily.csv", "last_stamp": "2026-11-19",
             "observed_at": "2026-11-20T09:00:00+00:00"}
    assert va.sightings([forming, other, daily], symbol="AAA.US") == []
