"""EODHD adapter tests — all against a fake injected HTTP client, no live
key or network access. Exercises the adapter's parsing/translation layer:
canonical-bar mapping, truncation detection, split-ratio parsing, and the
distinction between an invalid symbol and a verified-empty delisted
security.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.data_vendors.eodhd_adapter import EodhdAdapter, _parse_split_ratio
from adaptive_apex.data_vendors.exceptions import (
    InvalidSymbolError,
    MalformedVendorResponseError,
    TruncatedVendorDataError,
    VendorAuthenticationError,
    VendorVerificationAbsent,
)
from adaptive_apex.data_vendors.verification_gate import VendorVerificationRegistry


class _FakeHttpClient:
    """Records calls and returns canned payloads keyed by URL substring."""

    def __init__(self, responses: dict):
        self._responses = responses
        self.calls = []

    def get(self, url, params=None):
        self.calls.append((url, params))
        for key, payload in self._responses.items():
            if key in url:
                return payload
        raise AssertionError(f"no fake response registered for {url}")


def _adapter(responses: dict) -> tuple[EodhdAdapter, _FakeHttpClient]:
    fake = _FakeHttpClient(responses)
    # bypass_verification_gate=True: these tests exercise parsing/translation
    # logic, not the verification gate — that has its own test file
    # (test_vendor_verification_gate.py) plus wiring tests below.
    adapter = EodhdAdapter(
        api_key="test-key-not-real", http_client=fake, bypass_verification_gate=True
    )
    return adapter, fake


def test_adapter_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("EODHD_API_KEY", raising=False)
    with pytest.raises(VendorAuthenticationError):
        EodhdAdapter(api_key=None, http_client=_FakeHttpClient({}))


def test_fetch_ohlcv_parses_rows_into_canonical_bars():
    adapter, _ = _adapter({
        "/eod/": [
            {"date": "2020-08-28", "open": 499.23, "high": 500.13, "low": 495.75,
             "close": 499.23, "adjusted_close": 124.81, "volume": 100000.0},
        ],
    })
    bars = adapter.fetch_ohlcv("AAPL", date(2020, 8, 28), date(2020, 8, 28))
    assert len(bars) == 1
    bar = bars[0]
    assert bar.symbol == "AAPL"
    assert bar.date == date(2020, 8, 28)
    assert bar.close == 499.23
    assert bar.adjusted_close == 124.81
    assert bar.source_vendor == "eodhd"


def test_fetch_ohlcv_raises_on_missing_field():
    adapter, _ = _adapter({
        "/eod/": [{"date": "2020-08-28", "open": 499.23, "high": 500.13, "low": 495.75,
                    "volume": 100000.0}],  # close missing
    })
    with pytest.raises(MalformedVendorResponseError):
        adapter.fetch_ohlcv("AAPL", date(2020, 8, 28), date(2020, 8, 28))


def test_fetch_ohlcv_raises_on_non_list_payload():
    adapter, _ = _adapter({"/eod/": {"error": "not a list"}})
    with pytest.raises(MalformedVendorResponseError):
        adapter.fetch_ohlcv("AAPL", date(2020, 1, 1), date(2020, 1, 2))


def test_fetch_ohlcv_detects_gross_truncation_over_a_long_range():
    # Requesting a full year but the fake vendor returns only 3 rows.
    adapter, _ = _adapter({
        "/eod/": [
            {"date": "2020-01-02", "open": 1, "high": 1, "low": 1, "close": 1,
             "adjusted_close": 1, "volume": 1},
            {"date": "2020-06-01", "open": 1, "high": 1, "low": 1, "close": 1,
             "adjusted_close": 1, "volume": 1},
            {"date": "2020-12-30", "open": 1, "high": 1, "low": 1, "close": 1,
             "adjusted_close": 1, "volume": 1},
        ],
    })
    with pytest.raises(TruncatedVendorDataError):
        adapter.fetch_ohlcv("AAPL", date(2020, 1, 1), date(2020, 12, 31))


def test_fetch_ohlcv_does_not_flag_a_normal_short_range_as_truncated():
    adapter, _ = _adapter({
        "/eod/": [
            {"date": "2020-08-27", "open": 1, "high": 1, "low": 1, "close": 1,
             "adjusted_close": 1, "volume": 1},
            {"date": "2020-08-28", "open": 1, "high": 1, "low": 1, "close": 1,
             "adjusted_close": 1, "volume": 1},
        ],
    })
    bars = adapter.fetch_ohlcv("AAPL", date(2020, 8, 27), date(2020, 8, 28))
    assert len(bars) == 2


def test_split_ratio_parsing_matches_aapl_2020_four_for_one():
    assert _parse_split_ratio("4.000000/1.000000", "ctx") == 4.0


def test_split_ratio_parsing_raises_on_malformed_string():
    with pytest.raises(MalformedVendorResponseError):
        _parse_split_ratio("not-a-ratio", "ctx")


def test_fetch_corporate_actions_parses_splits_and_dividends_and_filters_by_range():
    adapter, _ = _adapter({
        "/splits/": [
            {"date": "2020-08-31", "split": "4.000000/1.000000"},
            {"date": "1987-06-16", "split": "2.000000/1.000000"},  # out of range
        ],
        "/div/": [
            {"date": "2020-11-06", "value": 0.205},
        ],
    })
    actions = adapter.fetch_corporate_actions(
        "AAPL", date(2020, 1, 1), date(2020, 12, 31)
    )
    types = {(a.action_type, a.ex_date) for a in actions}
    assert ("split", date(2020, 8, 31)) in types
    assert ("dividend", date(2020, 11, 6)) in types
    assert not any(a.ex_date == date(1987, 6, 16) for a in actions)
    split = next(a for a in actions if a.action_type == "split")
    assert split.split_factor == 4.0


def test_fetch_delisted_universe_parses_rows():
    adapter, _ = _adapter({
        "/exchange-symbol-list/": [
            {"Code": "LEH", "Name": "Lehman Brothers Holdings",
             "DelistingDate": "2008-10-06", "LastTradingDate": "2008-09-15"},
        ],
    })
    delisted = adapter.fetch_delisted_universe(date(2026, 1, 1))
    assert len(delisted) == 1
    assert delisted[0].symbol == "LEH"
    assert delisted[0].delisted_date == date(2008, 10, 6)


def test_fetch_delisted_universe_raises_when_delisting_date_field_absent():
    adapter, _ = _adapter({
        "/exchange-symbol-list/": [{"Code": "LEH", "Name": "Lehman Brothers"}],
    })
    with pytest.raises(MalformedVendorResponseError):
        adapter.fetch_delisted_universe(date(2026, 1, 1))


def test_resolve_symbol_raises_invalid_symbol_error_on_empty_result():
    adapter, _ = _adapter({"/search/": []})
    with pytest.raises(InvalidSymbolError):
        adapter.resolve_symbol("NOTAREALTICKERXYZ")


def test_resolve_symbol_returns_resolution_on_match():
    adapter, _ = _adapter({
        "/search/": [{"Code": "AAPL", "Exchange": "US", "isDelisted": False}],
    })
    resolution = adapter.resolve_symbol("AAPL")
    assert resolution.resolved_symbol == "AAPL"
    assert resolution.is_delisted is False


def test_smoke_test_raises_on_malformed_response():
    adapter, _ = _adapter({"/user": ["not", "a", "dict"]})
    with pytest.raises(MalformedVendorResponseError):
        adapter.smoke_test()


def test_smoke_test_passes_on_well_formed_response():
    adapter, fake = _adapter({"/user": {"apiRequests": 10, "dailyRateLimit": 100000}})
    adapter.smoke_test()
    assert fake.calls[-1][0].endswith("/user")


def test_api_key_never_appears_in_the_request_url_as_plaintext_param_name_only():
    """Sanity check that the key travels as a named query param (so the
    shared http_client's redaction can find and strip it) rather than being
    string-interpolated into the URL path itself."""
    adapter, fake = _adapter({
        "/eod/": [{"date": "2020-01-01", "open": 1, "high": 1, "low": 1,
                    "close": 1, "adjusted_close": 1, "volume": 1}],
    })
    adapter.fetch_ohlcv("AAPL", date(2020, 1, 1), date(2020, 1, 1))
    url, params = fake.calls[-1]
    assert "test-key-not-real" not in url
    assert params["api_token"] == "test-key-not-real"


# ---- verification-gate wiring ------------------------------------------
#
# The gate's own "absence is not permission" behavior is tested against
# VendorVerificationRegistry directly in test_vendor_verification_gate.py.
# These tests confirm the adapter actually *consults* it, rather than
# building a correct gate that nothing ever calls.

def test_constructing_without_a_registry_or_explicit_bypass_raises():
    with pytest.raises(VendorVerificationAbsent):
        EodhdAdapter(api_key="test-key-not-real", http_client=_FakeHttpClient({}))


def test_fetch_ohlcv_raises_when_vendor_is_not_yet_verified():
    registry = VendorVerificationRegistry()   # fresh — nothing verified
    adapter = EodhdAdapter(
        api_key="test-key-not-real", http_client=_FakeHttpClient({}),
        verification_registry=registry,
    )
    with pytest.raises(VendorVerificationAbsent):
        adapter.fetch_ohlcv("AAPL", date(2020, 1, 1), date(2020, 1, 2))


def test_fetch_ohlcv_succeeds_once_the_vendor_is_registered_as_verified():
    registry = VendorVerificationRegistry()
    registry.register_verified("eodhd", date(2026, 7, 30), log_ref="test-log-ref")
    fake = _FakeHttpClient({
        "/eod/": [{"date": "2020-01-01", "open": 1, "high": 1, "low": 1,
                    "close": 1, "adjusted_close": 1, "volume": 1}],
    })
    adapter = EodhdAdapter(
        api_key="test-key-not-real", http_client=fake, verification_registry=registry,
    )
    bars = adapter.fetch_ohlcv("AAPL", date(2020, 1, 1), date(2020, 1, 1))
    assert len(bars) == 1


def test_fetch_corporate_actions_is_also_gated():
    registry = VendorVerificationRegistry()
    adapter = EodhdAdapter(
        api_key="test-key-not-real", http_client=_FakeHttpClient({}),
        verification_registry=registry,
    )
    with pytest.raises(VendorVerificationAbsent):
        adapter.fetch_corporate_actions("AAPL", date(2020, 1, 1), date(2020, 1, 2))


def test_fetch_delisted_universe_is_also_gated():
    registry = VendorVerificationRegistry()
    adapter = EodhdAdapter(
        api_key="test-key-not-real", http_client=_FakeHttpClient({}),
        verification_registry=registry,
    )
    with pytest.raises(VendorVerificationAbsent):
        adapter.fetch_delisted_universe(date(2026, 1, 1))


def test_explicit_bypass_is_required_to_skip_the_gate_never_a_silent_default():
    """The bypass exists only for the sample-pull verification script
    itself. Confirms it must be passed explicitly (True) — omitting it
    entirely raises rather than silently defaulting to bypassed."""
    fake = _FakeHttpClient({
        "/eod/": [{"date": "2020-01-01", "open": 1, "high": 1, "low": 1,
                    "close": 1, "adjusted_close": 1, "volume": 1}],
    })
    adapter = EodhdAdapter(
        api_key="test-key-not-real", http_client=fake, bypass_verification_gate=True,
    )
    # succeeds despite no registry, because the bypass was explicit
    bars = adapter.fetch_ohlcv("AAPL", date(2020, 1, 1), date(2020, 1, 1))
    assert len(bars) == 1
