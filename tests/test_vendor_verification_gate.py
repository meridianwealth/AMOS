"""Tests for the coded verification gate — the `STRATEGY_HISTORY.md` §18
checklist item's code equivalent. Same "absence is not permission" shape as
`EligibilityRegistry`: nothing here defaults to verified, and nothing but
an explicit, dated `register_verified` call ever makes `is_verified` true.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.data_vendors.exceptions import VendorVerificationAbsent
from adaptive_apex.data_vendors.verification_gate import VendorVerificationRegistry


def test_a_fresh_registry_treats_every_vendor_as_unverified():
    registry = VendorVerificationRegistry()
    assert registry.is_verified("eodhd") is False


def test_resolving_an_unverified_vendor_raises_rather_than_defaulting():
    registry = VendorVerificationRegistry()
    with pytest.raises(VendorVerificationAbsent):
        registry.resolve("eodhd")


def test_require_verified_raises_loudly_when_absent():
    registry = VendorVerificationRegistry()
    with pytest.raises(VendorVerificationAbsent):
        registry.require_verified("eodhd")


def test_registering_a_verification_makes_the_gate_pass():
    registry = VendorVerificationRegistry()
    registry.register_verified(
        "eodhd", date(2026, 7, 30), log_ref="Module-3-market-data-spec.md#log-2026-07-30"
    )
    assert registry.is_verified("eodhd") is True
    registry.require_verified("eodhd")   # does not raise

    record = registry.resolve("eodhd")
    assert record.verified_date == date(2026, 7, 30)
    assert record.log_ref == "Module-3-market-data-spec.md#log-2026-07-30"


def test_verification_is_per_vendor_not_global():
    registry = VendorVerificationRegistry()
    registry.register_verified("eodhd", date(2026, 7, 30), log_ref="ref")
    assert registry.is_verified("eodhd") is True
    assert registry.is_verified("norgate") is False
    with pytest.raises(VendorVerificationAbsent):
        registry.require_verified("norgate")
