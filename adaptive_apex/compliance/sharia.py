from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.compliance.universe import InstrumentSpec


@dataclass(frozen=True)
class ComplianceDecision:
    allowed: bool
    reason: str
    purification_required: bool = False
    # Tri-state eligibility (True/False/None-for-unknown) opened alongside
    # `allowed` for Milestone 5's AMOS eligibility-registry rewiring; not
    # populated yet.
    eligible: bool | None = None


class ShariaComplianceGate:
    """
    Minimal pre-trade Sharia compliance gate.

    This does not decide whether a strategy has edge.
    It decides whether the instrument/account setup is allowed.
    """

    PROHIBITED_INSTRUMENT_TYPES = {"future", "option", "cfd", "perpetual", "swap"}
    PROHIBITED_LEVERAGE_FLAG = True

    def evaluate(self, instrument: InstrumentSpec) -> ComplianceDecision:
        if not instrument.sharia_approved:
            return ComplianceDecision(
                allowed=False,
                reason="NOT_SHARIA_APPROVED",
                purification_required=False,
            )

        if instrument.uses_leverage is self.PROHIBITED_LEVERAGE_FLAG:
            return ComplianceDecision(
                allowed=False,
                reason="LEVERAGE_NOT_ALLOWED",
                purification_required=False,
            )

        if instrument.instrument_type.lower() in self.PROHIBITED_INSTRUMENT_TYPES:
            return ComplianceDecision(
                allowed=False,
                reason="PROHIBITED_INSTRUMENT_TYPE",
                purification_required=False,
            )

        if instrument.spot_only is False:
            return ComplianceDecision(
                allowed=False,
                reason="SPOT_ONLY_REQUIRED",
                purification_required=False,
            )

        if instrument.asset_class == "fx" and not instrument.swap_free:
            return ComplianceDecision(
                allowed=False,
                reason="SWAP_FREE_REQUIRED_FOR_FX",
                purification_required=False,
            )

        return ComplianceDecision(
            allowed=True,
            reason="OK",
            purification_required=instrument.purification_required,
        )