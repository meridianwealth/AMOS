"""
Production vendor registry wiring — where a new vendor gets registered once
it's built and onboarded. See docs/adding-a-data-vendor.md for the full
runbook this file is step 6 of ("register with the vendor registry").
"""

from __future__ import annotations

from typing import Optional

from .eodhd_adapter import EODHD_CAPABILITIES, EodhdAdapter, VENDOR_NAME
from .registry import VendorLicense, VendorRegistry
from .verification_gate import VendorVerificationRegistry

# EODHD licensing/usage-terms metadata.
#
# **Not yet independently verified against EODHD's own published Terms of
# Service — flagged rather than asserted.** The values below are the
# conservative default for this class of vendor (redistribution
# prohibited, internal use only) pending someone actually reading and
# citing the current ToS page. Do not treat this record as a confirmed
# legal review; it is a placeholder that is deliberately safe, not a
# finding.
EODHD_LICENSE = VendorLicense(
    redistribution_allowed=False,
    internal_use_only=True,
    export_restrictions=None,
    source_ref="EODHD Terms of Service — NOT YET independently verified/cited; "
                "conservative default pending direct ToS review",
    notes="EOD Historical Data — All World tier, $19.99/mo (Module-3-market-data-spec.md "
          "Part C, decided 2026-07-30). Confirm redistribution/export terms directly "
          "from eodhd.com before relying on this record for anything beyond internal "
          "backtesting use.",
)


def build_default_vendor_registry(
    verification_registry: Optional[VendorVerificationRegistry] = None,
) -> VendorRegistry:
    """The production registry: EODHD registered, nothing else. A future
    vendor (Norgate) is added here the same way, per the onboarding runbook —
    this function is the one place that changes.

    `verification_registry` defaults to a fresh, empty
    `VendorVerificationRegistry` — i.e. every vendor starts unverified, and
    every live fetch raises until a human calls `register_verified` on the
    *same* registry instance after logging the real sample-pull result.
    An in-memory registry resets per process: wiring this to a persisted
    record (so verification survives a restart) is a real operational
    decision still open, not resolved by this default — flagged rather than
    silently assumed solved.
    """
    verification_registry = verification_registry or VendorVerificationRegistry()
    registry = VendorRegistry()
    registry.register(
        name=VENDOR_NAME,
        adapter_factory=lambda: EodhdAdapter(verification_registry=verification_registry),
        capabilities=EODHD_CAPABILITIES,
        license=EODHD_LICENSE,
    )
    return registry
