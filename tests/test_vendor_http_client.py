"""Data-connection robustness suite — runs against `VendorHttpClient`, the
shared plumbing every data-vendor adapter uses, not against EODHD
specifically. A future vendor built on this client inherits this coverage
by construction rather than needing it copy-pasted.

Tests data correctness (Lehman/JCP/AAPL) does not exercise: auth failure,
rate limiting, timeouts, dropped connections, malformed responses, retry
bounds, and key redaction. All mocked — no network access, no live key.
"""

from __future__ import annotations

import requests

from adaptive_apex.data_vendors.exceptions import (
    MalformedVendorResponseError,
    VendorAuthenticationError,
    VendorConnectionDroppedError,
    VendorRateLimitError,
    VendorTimeoutError,
)
from adaptive_apex.data_vendors.http_client import RetryPolicy, VendorHttpClient, redact

import pytest

FAKE_KEY = "sk-totally-fake-secret-key-12345"


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, headers=None, raise_on_json=False):
        self.status_code = status_code
        self._json_data = json_data
        self.headers = headers or {}
        self._raise_on_json = raise_on_json

    def json(self):
        if self._raise_on_json:
            raise ValueError("Expecting value: line 1 column 1 (char 0)")
        return self._json_data


class _FakeSession:
    """`.get` replaced with a side_effect list: each call pops the next
    scripted response or exception."""

    def __init__(self, effects):
        self._effects = list(effects)
        self.call_count = 0

    def get(self, url, params=None, timeout=None):
        self.call_count += 1
        effect = self._effects.pop(0)
        if isinstance(effect, Exception):
            raise effect
        return effect


def _client(effects, max_attempts=3, sleep_calls=None):
    session = _FakeSession(effects)
    sleep_calls = sleep_calls if sleep_calls is not None else []
    client = VendorHttpClient(
        api_key=FAKE_KEY,
        session=session,
        retry_policy=RetryPolicy(max_attempts=max_attempts, base_delay_seconds=0.01,
                                  max_delay_seconds=0.05),
        sleep_fn=lambda d: sleep_calls.append(d),
    )
    return client, session, sleep_calls


def test_auth_failure_raises_immediately_and_is_never_confused_with_empty_data():
    client, session, sleep_calls = _client([_FakeResponse(status_code=401)])
    with pytest.raises(VendorAuthenticationError):
        client.get("https://example.test/eod/AAPL", params={"api_token": FAKE_KEY})
    assert session.call_count == 1        # not retried
    assert sleep_calls == []


def test_auth_failure_403_also_raises_authentication_error():
    client, session, _ = _client([_FakeResponse(status_code=403)])
    with pytest.raises(VendorAuthenticationError):
        client.get("https://example.test/eod/AAPL")


def test_rate_limit_retries_then_raises_with_retry_after_captured():
    client, session, sleep_calls = _client(
        [_FakeResponse(status_code=429, headers={"Retry-After": "2"})] * 3,
        max_attempts=3,
    )
    with pytest.raises(VendorRateLimitError) as exc_info:
        client.get("https://example.test/eod/AAPL")
    assert session.call_count == 3
    assert exc_info.value.retry_after_seconds == 2.0
    assert len(sleep_calls) == 2   # bounded — one fewer sleep than attempts


def test_rate_limit_backoff_is_bounded_not_unbounded():
    client, session, sleep_calls = _client(
        [_FakeResponse(status_code=429)] * 5, max_attempts=5,
    )
    with pytest.raises(VendorRateLimitError):
        client.get("https://example.test/eod/AAPL")
    assert all(d <= 0.05 for d in sleep_calls), "backoff exceeded the configured cap"


def test_timeout_is_retried_then_raises_a_distinct_timeout_error():
    client, session, sleep_calls = _client(
        [requests.exceptions.Timeout("timed out")] * 3, max_attempts=3,
    )
    with pytest.raises(VendorTimeoutError):
        client.get("https://example.test/eod/AAPL")
    assert session.call_count == 3


def test_network_drop_mid_request_is_distinct_from_timeout():
    """A dropped/reset connection and a timeout are different failure
    classes — must not collapse into the same exception type."""
    client, session, _ = _client(
        [requests.exceptions.ConnectionError("connection reset by peer")] * 3,
        max_attempts=3,
    )
    with pytest.raises(VendorConnectionDroppedError):
        client.get("https://example.test/eod/AAPL")
    assert session.call_count == 3


def test_a_transient_failure_followed_by_success_recovers_without_raising():
    client, session, sleep_calls = _client(
        [requests.exceptions.ConnectionError("reset"),
         _FakeResponse(status_code=200, json_data={"ok": True})],
        max_attempts=3,
    )
    result = client.get("https://example.test/eod/AAPL")
    assert result == {"ok": True}
    assert session.call_count == 2
    assert len(sleep_calls) == 1


def test_malformed_non_json_response_raises_immediately_not_retried():
    client, session, sleep_calls = _client(
        [_FakeResponse(status_code=200, raise_on_json=True)], max_attempts=3,
    )
    with pytest.raises(MalformedVendorResponseError):
        client.get("https://example.test/eod/AAPL")
    assert session.call_count == 1   # malformed data is not transient — no retry
    assert sleep_calls == []


def test_retry_bound_terminates_and_does_not_call_more_than_max_attempts():
    client, session, _ = _client(
        [requests.exceptions.Timeout("t")] * 10, max_attempts=3,
    )
    with pytest.raises(VendorTimeoutError):
        client.get("https://example.test/eod/AAPL")
    assert session.call_count == 3   # never exceeds max_attempts, no infinite loop


def test_server_error_5xx_is_retried_then_raises():
    client, session, _ = _client([_FakeResponse(status_code=503)] * 3, max_attempts=3)
    with pytest.raises(VendorConnectionDroppedError):
        client.get("https://example.test/eod/AAPL")
    assert session.call_count == 3


# ---- key redaction ----------------------------------------------------

def test_redact_strips_the_secret_from_a_string():
    text = f"authentication failed calling https://x.test?api_token={FAKE_KEY}"
    redacted = redact(text, FAKE_KEY)
    assert FAKE_KEY not in redacted
    assert "***REDACTED***" in redacted


def test_redact_is_a_no_op_when_secret_is_none_or_empty():
    assert redact("hello", None) == "hello"
    assert redact("hello", "") == "hello"


def test_auth_error_message_never_contains_the_raw_api_key():
    client, session, _ = _client([_FakeResponse(status_code=401)])
    with pytest.raises(VendorAuthenticationError) as exc_info:
        client.get(f"https://example.test/eod/AAPL?api_token={FAKE_KEY}")
    assert FAKE_KEY not in str(exc_info.value)


def test_rate_limit_error_message_never_contains_the_raw_api_key():
    client, session, _ = _client([_FakeResponse(status_code=429)] * 3, max_attempts=3)
    with pytest.raises(VendorRateLimitError) as exc_info:
        client.get(f"https://example.test/eod/AAPL?api_token={FAKE_KEY}")
    assert FAKE_KEY not in str(exc_info.value)


def test_timeout_error_message_never_contains_the_raw_api_key():
    client, session, _ = _client([requests.exceptions.Timeout("t")] * 3, max_attempts=3)
    with pytest.raises(VendorTimeoutError) as exc_info:
        client.get(f"https://example.test/eod/AAPL?api_token={FAKE_KEY}")
    assert FAKE_KEY not in str(exc_info.value)


def test_connection_dropped_error_message_never_contains_the_raw_api_key():
    client, session, _ = _client(
        [requests.exceptions.ConnectionError("reset")] * 3, max_attempts=3
    )
    with pytest.raises(VendorConnectionDroppedError) as exc_info:
        client.get(f"https://example.test/eod/AAPL?api_token={FAKE_KEY}")
    assert FAKE_KEY not in str(exc_info.value)


def test_malformed_response_error_message_never_contains_the_raw_api_key():
    client, session, _ = _client([_FakeResponse(status_code=200, raise_on_json=True)])
    with pytest.raises(MalformedVendorResponseError) as exc_info:
        client.get(f"https://example.test/eod/AAPL?api_token={FAKE_KEY}")
    assert FAKE_KEY not in str(exc_info.value)


def test_https_only_base_url_used_by_the_eodhd_adapter():
    from adaptive_apex.data_vendors.eodhd_adapter import EODHD_BASE_URL
    assert EODHD_BASE_URL.startswith("https://")
