"""
Data-vendor adapter exception hierarchy.

Mirrors the `<Domain>Absent` / `<Domain>Misuse` convention already used by
`execution/cost_registry.py` (`CostScheduleAbsent`, `CostRegistryMisuse`) and
`compliance/eligibility_registry.py` (`EligibilityAbsent`, `RegistryMisuse`):
absence of a record is fatal, never a default, and caller misuse is a
distinct class from a genuine vendor-side failure.

Every one of these must be raisable without the API key ever appearing in
its message — see `http_client.py`'s redaction, which is what actually
enforces that; these classes only carry the message it builds.
"""

from __future__ import annotations


class DataVendorError(Exception):
    """Base class for every data-vendor adapter failure."""


class VendorAuthenticationError(DataVendorError):
    """Invalid or expired credentials. Never conflated with empty data —
    an auth failure and a delisted security returning no rows must not
    collapse into the same code path."""


class VendorRateLimitError(DataVendorError):
    """A 429 was returned. Carries how long the vendor asked us to wait."""

    def __init__(self, message: str, retry_after_seconds: float | None = None):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class VendorTimeoutError(DataVendorError):
    """No response within the configured timeout window."""


class VendorConnectionDroppedError(DataVendorError):
    """The connection was reset/dropped mid-request.

    Deliberately distinct from VendorTimeoutError: a timeout is "no response
    within N seconds," a dropped connection is "the socket closed under us."
    Different failure class, different diagnostic value, tested separately.
    """


class MalformedVendorResponseError(DataVendorError):
    """Response was not valid JSON, or had an unexpected schema (missing
    fields, wrong types)."""


class TruncatedVendorDataError(DataVendorError):
    """Fewer rows were returned than the requested date range implies."""


class InvalidSymbolError(DataVendorError):
    """A clearly-invalid/non-existent ticker.

    Distinct from a valid delisted security that legitimately has no data
    for some other reason — the two must never collapse into the same
    silent-empty-response code path (that ambiguity is exactly how
    survivorship bias re-enters a pipeline built to avoid it).
    """


class VendorNotFoundError(InvalidSymbolError):
    """The vendor answered 404 (or 410): it holds nothing under this name.

    F14 / CL-66 (2026-10-19). Until this class existed `http_client` handed a
    404 to `response.json()`, and EODHD's 404 body is the plain text
    ``Ticker Not Found.`` — so the refusal was raised as
    `MalformedVendorResponseError`, the status was lost, and the taxonomy
    could only file it as a FAULT. Measured on the creation loop's own record:
    13,223 rows across 206 symbols, each re-ask a CHARGED call (the vendor's
    own limits page: *"Failed lookups are charged"*).

    RFC 9110 §15.5.5: *"A 404 status code does not indicate whether this lack
    of representation is temporary or permanent"* — so this is a REFUSAL to be
    parked and re-asked late, never a permanent verdict.

    Carries `code` and `headers` because `refusal.refusal_from_exception`
    reads exactly those two attributes, the shape `urllib.error.HTTPError`
    has; a typed error without them would be classified=False again.
    """

    def __init__(self, message: str, *, code: int = 404, headers=None):
        super().__init__(message)
        self.code = code
        self.headers = dict(headers or {})


class VendorQuotaExhaustedError(DataVendorError):
    """The vendor answered 402: the plan's allowance is spent (QUOTA).

    EODHD's limits page: once the daily limit is spent *"requests are refused
    with HTTP 402"*, reset at midnight GMT. A resource reading, never a fault
    and never a reason to blame the symbol."""

    def __init__(self, message: str, *, code: int = 402, headers=None):
        super().__init__(message)
        self.code = code
        self.headers = dict(headers or {})


class VendorRequestRefusedError(DataVendorError):
    """Any other 4xx the client does not name: the request was refused as
    asked. Not retried (AWS Builders' Library: *"client errors should not be
    retried with the same request"*), and its status travels with it so the
    taxonomy, not this class, decides what it means."""

    def __init__(self, message: str, *, code: int, headers=None):
        super().__init__(message)
        self.code = code
        self.headers = dict(headers or {})


class VendorCapabilityAbsent(DataVendorError):
    """No such vendor is registered, or the registered vendor does not
    declare the requested capability. Deliberately fatal — see rule 1 of
    the registry pattern this mirrors: asked for something it does not
    have, it raises, no default and no nearest match."""


class VendorVerificationAbsent(DataVendorError):
    """No logged sample-pull verification exists for this vendor.

    Coded equivalent of the `STRATEGY_HISTORY.md` §18 checklist item.
    Absence of a verification record is not permission to fetch — same
    shape as `EligibilityAbsent`: nothing defaults to "probably fine."
    """
