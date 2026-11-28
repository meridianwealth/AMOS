"""
Vendor registry — onboarding a new data vendor means implement the
interface, add its config/license here, register it. No pipeline internals
should need touching in more than this one place.

Same shape as `execution/cost_registry.py::CostRegistry` and
`compliance/eligibility_registry.py::EligibilityRegistry`: register/resolve,
absence raises rather than defaulting, and a `lookup_trail` records every
resolution for provenance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .base import MarketDataAdapter, VendorCapabilities
from .exceptions import VendorCapabilityAbsent


@dataclass(frozen=True)
class VendorLicense:
    """Licensing/usage-terms metadata, captured once per vendor so
    onboarding the next one doesn't repeat the manual research pass every
    vendor evaluated so far (AlgoSeek, Alpaca, Tradier, QuantConnect)
    required."""
    redistribution_allowed: bool
    internal_use_only: bool
    export_restrictions: Optional[str]
    source_ref: str
    notes: str = ""


@dataclass(frozen=True)
class VendorRegistration:
    name: str
    adapter_factory: Callable[[], MarketDataAdapter]
    capabilities: VendorCapabilities
    license: VendorLicense


class VendorRegistry:
    def __init__(self):
        self._vendors: dict[str, VendorRegistration] = {}
        self._lookups: list = []

    def register(
        self,
        name: str,
        adapter_factory: Callable[[], MarketDataAdapter],
        capabilities: VendorCapabilities,
        license: VendorLicense,
    ) -> None:
        self._vendors[name] = VendorRegistration(
            name=name,
            adapter_factory=adapter_factory,
            capabilities=capabilities,
            license=license,
        )

    def resolve(self, name: str) -> MarketDataAdapter:
        reg = self._vendors.get(name)
        if reg is None:
            raise VendorCapabilityAbsent(
                f"No vendor registered as {name!r}. Known vendors: "
                f"{sorted(self._vendors)}. No default is applied."
            )
        adapter = reg.adapter_factory()
        self._lookups.append({"vendor": name})
        return adapter

    def capabilities_of(self, name: str) -> VendorCapabilities:
        reg = self._vendors.get(name)
        if reg is None:
            raise VendorCapabilityAbsent(f"No vendor registered as {name!r}.")
        return reg.capabilities

    def license_of(self, name: str) -> VendorLicense:
        reg = self._vendors.get(name)
        if reg is None:
            raise VendorCapabilityAbsent(f"No vendor registered as {name!r}.")
        return reg.license

    def require_capability(self, name: str, capability: str) -> None:
        """Raise unless the named vendor declares the given capability.
        The check the pipeline runs before relying on incremental refresh,
        delisted lookup, etc. — an unstated assumption about vendor support
        is exactly the failure mode this guards against."""
        caps = self.capabilities_of(name)
        if not getattr(caps, capability, False):
            raise VendorCapabilityAbsent(
                f"{name!r} does not declare capability {capability!r}: {caps}"
            )

    @property
    def lookup_trail(self) -> list:
        return list(self._lookups)

    @property
    def registered_vendors(self) -> list:
        return sorted(self._vendors)
