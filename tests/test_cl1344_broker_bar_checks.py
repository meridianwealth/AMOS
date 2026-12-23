"""F268 / CL-1344: the broker bar reader refuses, by name, a read it cannot vouch for.

On HEAD, `runtime/broker_bars` parsed each venue row with a bare `float()` and checked
nothing else. So a NaN or infinite price, a high below the low, two bars with one start,
and a Kraken answer whose one series belonged to another pair all came back as closed
bars. `scripts/loop_bars.decide` then ran the strategy's rule on them.

The reader now refuses such a read with `BrokerBarsUnavailable`. The bar loop already
records that refusal as a MISSING tick and decides nothing (`loop_bars.run_firing`).
Kraken's one series must carry the key Kraken gives the pair asked for: its declared
internal code (`kraken_depth_adapter.PAIR_CODES`, e.g. `XXBTZUSD`), else the pair's own
name. Each plant is the
fault; each twin is the same path, healthy. Research:
`research/R-F268-broker-bar-checks.md`.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.runtime import broker_bars as bb

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
T0 = int(dt.datetime(2026, 12, 10, 8, 0, tzinfo=UTC).timestamp())


def _rows():
    # [time, open, high, low, close, vwap, volume, count]: 08:00, 09:00, 10:00 (forming)
    return [[T0, "1.4", "1.6", "1.3", "1.5", "1.5", "10.0", 5],
            [T0 + 3600, "1.5", "1.7", "1.5", "1.6", "1.6", "0.0", 0],
            [T0 + 7200, "1.6", "1.8", "1.6", "1.7", "1.7", "3.0", 2]]


def _kraken(rows, key="XXBTZUSD"):
    asked = []

    def fetch(url, params):
        asked.append(dict(params))
        return {"error": [], "result": {key: rows, "last": T0 + 3600}}
    return fetch, asked


def _ibkr(rows):
    def fetch(url, params):
        return {"mktDataDelay": 0, "barLength": 3600, "data": rows}
    return fetch


def _irows():
    ms = T0 * 1000
    return [{"t": ms, "o": 1.08, "h": 1.09, "l": 1.07, "c": 1.085, "v": 0},
            {"t": ms + 3_600_000, "o": 1.085, "h": 1.09, "l": 1.08, "c": 1.088, "v": 0},
            {"t": ms + 7_200_000, "o": 1.088, "h": 1.09, "l": 1.087, "c": 1.089, "v": 0}]


def _refused(fn, match):
    with pytest.raises(bb.BrokerBarsUnavailable, match=match):
        fn()


@pytest.mark.parametrize("col,val", [(4, "NaN"), (4, "inf"), (2, "inf"), (3, "-inf"),
                                     (1, "nan"), (6, "nan")],
                         ids=["close-nan", "close-inf", "high-inf", "low-minus-inf",
                              "open-nan", "volume-nan"])
def test_plant_a_non_finite_kraken_value_refuses_the_read(col, val):
    rows = _rows()
    rows[0][col] = val
    f, _ = _kraken(rows)
    _refused(lambda: bb.kraken_bars("BTC-USD.CC", "1h", NOW, f), "not finite")


@pytest.mark.parametrize("o,h,l,c", [("1.4", "0.4", "0.5", "0.45"), ("1.4", "1.45", "1.3", "1.5"),
                                     ("1.2", "1.6", "1.3", "1.5"), ("0", "0", "0", "0"),
                                     ("-1", "1.6", "-2", "1.5")],
                         ids=["high-below-low", "close-above-high", "open-below-low",
                              "zero-price", "negative-price"])
def test_plant_an_inconsistent_kraken_bar_refuses_the_read(o, h, l, c):
    rows = _rows()
    rows[0][1:5] = [o, h, l, c]
    f, _ = _kraken(rows)
    _refused(lambda: bb.kraken_bars("BTC-USD.CC", "1h", NOW, f), "inconsistent")


def test_plant_two_kraken_bars_with_one_start_refuse_the_read():
    rows = _rows()
    rows.insert(1, [T0, "9.9", "9.9", "9.9", "9.9", "9.9", "1.0", 1])
    f, _ = _kraken(rows)
    _refused(lambda: bb.kraken_bars("BTC-USD.CC", "1h", NOW, f), "same start")


@pytest.mark.parametrize("key", ["XETHZUSD", "ETHUSD", "XBTUSD", "BTC/USD"])
def test_plant_a_series_keyed_for_another_pair_refuses_the_read(key):
    f, _ = _kraken(_rows(), key=key)
    _refused(lambda: bb.kraken_bars("BTC-USD.CC", "1h", NOW, f), "not the pair asked")


@pytest.mark.parametrize("field,val", [("c", float("nan")), ("h", float("inf")),
                                       ("l", "inf"), ("o", "NaN")])
def test_plant_a_non_finite_ibkr_value_refuses_the_read(field, val):
    rows = _irows()
    rows[0][field] = val
    _refused(lambda: bb.ibkr_bars("EURUSD.FOREX", "1h", NOW, _ibkr(rows)), "not finite")


def test_plant_an_inconsistent_or_duplicated_ibkr_read_is_refused():
    rows = _irows()
    rows[0]["h"] = 1.0
    _refused(lambda: bb.ibkr_bars("EURUSD.FOREX", "1h", NOW, _ibkr(rows)), "inconsistent")
    rows = _irows()
    rows.insert(1, dict(rows[0], c=1.5, h=1.5))
    _refused(lambda: bb.ibkr_bars("EURUSD.FOREX", "1h", NOW, _ibkr(rows)), "same start")


def test_twin_a_clean_kraken_read_is_kept():
    f, _ = _kraken(_rows())
    r = bb.kraken_bars("BTC-USD.CC", "1h", NOW, f)
    assert [b.close for b in r.bars] == [1.5, 1.6] and r.dropped_open == 1


def test_twin_a_no_trade_interval_with_zero_volume_is_a_bar():
    """Kraken: an interval with no trades has O=H=L=C = the previous close, volume 0."""
    rows = _rows()
    rows[1][1:7] = ["1.5", "1.5", "1.5", "1.5", "0", "0.00000000"]
    f, _ = _kraken(rows)
    assert [b.close for b in bb.kraken_bars("BTC-USD.CC", "1h", NOW, f).bars] == [1.5, 1.5]


def test_twin_an_undeclared_pair_answers_under_its_own_name():
    f, _ = _kraken(_rows(), key="SOLUSD")
    assert len(bb.kraken_bars("SOL-USD.CC", "1h", NOW, f).bars) == 2


def test_twin_a_clean_ibkr_read_is_kept():
    r = bb.ibkr_bars("EURUSD.FOREX", "1h", NOW, _ibkr(_irows()))
    assert [b.close for b in r.bars] == [1.085, 1.088]
