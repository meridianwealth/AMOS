"""Vendor registry tests — capability declaration, licensing metadata, and
the "absence is not permission" resolution behavior shared with
CostRegistry/EligibilityRegistry."""

from __future__ import annotations

import pytest

from adaptive_apex.data_vendors.default_registry import build_default_vendor_registry
from adaptive_apex.data_vendors.eodhd_adapter import EodhdAdapter
from adaptive_apex.data_vendors.exceptions import VendorCapabilityAbsent


def test_default_registry_has_eodhd_registered():
    registry = build_default_vendor_registry()
    assert "eodhd" in registry.registered_vendors


def test_resolving_an_unregistered_vendor_raises_rather_than_defaulting():
    registry = build_default_vendor_registry()
    with pytest.raises(VendorCapabilityAbsent):
        registry.resolve("norgate")


def test_eodhd_capabilities_are_declared_not_assumed():
    registry = build_default_vendor_registry()
    caps = registry.capabilities_of("eodhd")
    assert caps.full_backfill is True
    assert caps.delisted_lookup is True
    assert caps.point_in_time_constituents is False
    # 2026-09-17: the ALL-IN-ONE plan was purchased and /fundamentals
    # measured HTTP 200 (ledger addendum 292). This assertion previously
    # read `is False` and was retired deliberately, by function, on the
    # day the plan landed — not weakened, re-pointed at the new truth.
    assert caps.fundamentals is True


def test_require_capability_raises_for_an_undeclared_capability():
    registry = build_default_vendor_registry()
    with pytest.raises(VendorCapabilityAbsent):
        registry.require_capability("eodhd", "point_in_time_constituents")
    # does not raise for a capability that is actually declared
    registry.require_capability("eodhd", "delisted_lookup")


def test_eodhd_license_metadata_is_present_and_conservative_by_default():
    registry = build_default_vendor_registry()
    license = registry.license_of("eodhd")
    assert license.redistribution_allowed is False
    assert license.internal_use_only is True


def test_resolve_returns_a_real_eodhd_adapter_instance(monkeypatch):
    monkeypatch.setenv("EODHD_API_KEY", "test-key-not-real")
    registry = build_default_vendor_registry()
    adapter = registry.resolve("eodhd")
    assert isinstance(adapter, EodhdAdapter)
