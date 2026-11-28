"""Point-in-time adjusted-close reconstruction tests.

Distinct from survivorship-bias coverage (delisted-security presence) —
these test look-ahead bias: whether a corporate action not yet knowable as
of a simulated decision date leaks backward into that date's reconstructed
price series.
"""

from __future__ import annotations

from datetime import date

from adaptive_apex.data_vendors.base import CanonicalBar, CorporateAction
from adaptive_apex.data_vendors.pit_reconstructor import reconstruct

VENDOR = "eodhd"


def _bar(symbol: str, d: date, close: float) -> CanonicalBar:
    return CanonicalBar(
        symbol=symbol, date=d, open=close, high=close, low=close,
        close=close, adjusted_close=close, volume=1000.0, source_vendor=VENDOR,
    )


def test_future_split_does_not_leak_backward_into_a_predating_as_of():
    """A split announced (ex_date) after `as_of` must not affect the
    reconstructed series at `as_of` — the exact look-ahead-bias vector the
    survivorship-bias sample-pulls (Lehman/JCP/AAPL) never test."""
    symbol = "AAPL"
    bars = [
        _bar(symbol, date(2020, 8, 1), 400.0),
        _bar(symbol, date(2020, 8, 20), 400.0),
    ]
    split_after_as_of = CorporateAction(
        symbol=symbol, ex_date=date(2020, 8, 31), action_type="split",
        split_factor=4.0, dividend_amount=None, source_vendor=VENDOR,
    )
    as_of = date(2020, 8, 20)

    result = reconstruct(symbol, as_of, bars, [split_after_as_of])

    assert len(result) == 2
    for bar in result:
        assert bar.adjusted_close == bar.close, (
            "a split with ex_date after as_of must not adjust bars at or "
            "before as_of"
        )


def test_split_before_as_of_is_applied_to_earlier_bars():
    """The positive case: a split with ex_date on/before as_of must be
    reflected in bars strictly before it, same convention every vendor's
    own retroactive adjusted_close uses — just bounded by as_of instead of
    by 'today'."""
    symbol = "AAPL"
    bars = [
        _bar(symbol, date(2020, 8, 1), 400.0),   # before the split
        _bar(symbol, date(2020, 9, 1), 100.0),   # after the split
    ]
    split = CorporateAction(
        symbol=symbol, ex_date=date(2020, 8, 31), action_type="split",
        split_factor=4.0, dividend_amount=None, source_vendor=VENDOR,
    )
    as_of = date(2020, 9, 1)

    result = reconstruct(symbol, as_of, bars, [split])

    by_date = {b.date: b for b in result}
    assert by_date[date(2020, 8, 1)].adjusted_close == 100.0
    assert by_date[date(2020, 9, 1)].adjusted_close == 100.0


def test_bars_after_as_of_are_excluded_from_reconstruction():
    symbol = "AAPL"
    bars = [
        _bar(symbol, date(2020, 8, 1), 400.0),
        _bar(symbol, date(2020, 9, 15), 100.0),
    ]
    as_of = date(2020, 8, 20)

    result = reconstruct(symbol, as_of, bars, [])

    assert [b.date for b in result] == [date(2020, 8, 1)]


def test_dividend_before_as_of_reduces_adjusted_close():
    symbol = "JCP"
    bars = [_bar(symbol, date(2019, 1, 1), 100.0)]
    dividend = CorporateAction(
        symbol=symbol, ex_date=date(2019, 6, 1), action_type="dividend",
        split_factor=None, dividend_amount=2.0, source_vendor=VENDOR,
    )
    as_of = date(2019, 12, 1)

    result = reconstruct(symbol, as_of, bars, [dividend])

    assert result[0].adjusted_close < 100.0


def test_corporate_action_requires_matching_field_for_its_type():
    import pytest

    with pytest.raises(ValueError):
        CorporateAction(
            symbol="X", ex_date=date(2020, 1, 1), action_type="split",
            split_factor=None, dividend_amount=None, source_vendor=VENDOR,
        )
