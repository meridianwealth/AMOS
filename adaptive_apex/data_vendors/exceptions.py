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
