"""
Shared HTTP plumbing for every data-vendor adapter.

One place for: a timeout on every call, bounded retry/backoff on
rate-limiting and transient server/connection failures, and API-key
redaction applied to any exception message before it leaves this module.
Implemented once here rather than per-adapter, so a future vendor adapter
inherits this behavior by using `VendorHttpClient` rather than
reimplementing retry/timeout/redaction from scratch.

Retries are bounded by construction: `RetryPolicy.max_attempts` is a hard
ceiling, and the loop below cannot run past it — there is no retry path in
this file that does not terminate.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional

import requests

from .exceptions import (
    MalformedVendorResponseError,
    VendorAuthenticationError,
    VendorConnectionDroppedError,
    VendorRateLimitError,
    VendorTimeoutError,
)


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 1.0
    max_delay_seconds: float = 30.0


def redact(text: str, secret: Optional[str]) -> str:
    """Strip a secret out of a string before it is logged or raised.
    The one place the "key never appears in logs/exceptions" requirement
    is actually enforced, not just promised in a docstring elsewhere."""
    if not secret:
        return text
    return text.replace(secret, "***REDACTED***")


class VendorHttpClient:
    def __init__(
        self,
        api_key: str,
        timeout_seconds: float = 10.0,
        retry_policy: Optional[RetryPolicy] = None,
        session: Optional[requests.Session] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ):
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds
        self._retry_policy = retry_policy or RetryPolicy()
        self._session = session or requests.Session()
        self._sleep_fn = sleep_fn

    def _redact(self, text: str) -> str:
        return redact(text, self._api_key)

    def get(self, url: str, params: Optional[dict] = None) -> dict:
        """GET a JSON endpoint with bounded retry/backoff.

        Auth failures (401/403) and malformed responses raise immediately —
        neither is transient, so retrying either just delays an inevitable
        failure. Timeouts, dropped connections, 429s and 5xx are retried,
        bounded by `RetryPolicy.max_attempts`.
        """
        params = dict(params or {})
        last_exc: Exception | None = None

        for attempt in range(1, self._retry_policy.max_attempts + 1):
            try:
                response = self._session.get(
                    url, params=params, timeout=self._timeout_seconds
                )
            except requests.exceptions.Timeout as exc:
                last_exc = VendorTimeoutError(
                    self._redact(f"timeout calling {url}: {exc}")
                )
            except requests.exceptions.ConnectionError as exc:
                last_exc = VendorConnectionDroppedError(
                    self._redact(f"connection dropped calling {url}: {exc}")
                )
            else:
                if response.status_code in (401, 403):
                    raise VendorAuthenticationError(
                        self._redact(
                            f"authentication failed ({response.status_code}) "
                            f"calling {url}"
                        )
                    )
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    retry_after_seconds = (
                        float(retry_after) if retry_after is not None else None
                    )
                    last_exc = VendorRateLimitError(
                        self._redact(f"rate limited (429) calling {url}"),
                        retry_after_seconds=retry_after_seconds,
                    )
                elif response.status_code >= 500:
                    last_exc = VendorConnectionDroppedError(
                        self._redact(
                            f"server error ({response.status_code}) calling {url}"
                        )
                    )
                else:
                    try:
                        return response.json()
                    except ValueError as exc:
                        raise MalformedVendorResponseError(
                            self._redact(f"non-JSON response from {url}: {exc}")
                        ) from None

            if attempt < self._retry_policy.max_attempts:
                delay = min(
                    self._retry_policy.base_delay_seconds * (2 ** (attempt - 1)),
                    self._retry_policy.max_delay_seconds,
                )
                self._sleep_fn(delay)

        assert last_exc is not None
        raise last_exc
