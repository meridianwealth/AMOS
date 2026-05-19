from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PurificationPolicy:
    """
    Metadata container only for Phase 1.

    Actual purification calculations can be implemented later once
    your equity income pipeline is wired in.
    """
    enabled: bool = True
    method_name: str = "manual_provider_rate"
    default_rate_bps: float = 0.0
    notes: str = "Set per approved Sharia screening provider."