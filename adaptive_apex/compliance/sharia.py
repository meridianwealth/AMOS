from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from adaptive_apex.compliance.eligibility_registry import (
    EligibilityRegistry,
    Status,
    build_default_registry,
)
from adaptive_apex.compliance.universe import InstrumentSpec

# AMOS section 5: statuses the registry can return that are genuinely
# unresolved rather than a definitive answer either way — EXPIRED (S2: past
# expiry, eligibility is unknown, not ineligible) and REVIEW (assessment
# in progress). Everything else PERMITS_NEW_EXPOSURE doesn't cover is a
# definitive block (BLOCK_NEW, HUMAN_ACTION_REQUIRED, REJECTED, LEGAL_FREEZE).
_UNKNOWN_STATUSES = {Status.EXPIRED, Status.REVIEW}


@dataclass(frozen=True)
class ComplianceDecision:
    allowed: bool
    reason: str
    purification_required: bool = False
    # Tri-state eligibility: True (registry resolved eligible), False
    # (registry resolved a definitive block), None (registry resolved but the
    # answer is genuinely unresolved — expired or under review). Wired to the
    # AMOS eligibility registry as of Milestone 5.
    eligible: bool | None = None


class ShariaComplianceGate:
    """
    Minimal pre-trade Sharia compliance gate.

    This does not decide whether a strategy has edge.
    It decides whether the instrument/account setup is allowed.
    """

    PROHIBITED_INSTRUMENT_TYPES = {"future", "option", "cfd", "perpetual", "swap"}
    PROHIBITED_LEVERAGE_FLAG = True

    def __init__(self, registry: EligibilityRegistry | None = None):
        self.registry = registry or build_default_registry()

    def evaluate(self, instrument: InstrumentSpec, *, as_of: date) -> ComplianceDecision:
        # Registry, not a bare boolean: an instrument/venue with no record
        # raises EligibilityAbsent (uncaught — absence of a record is not
        # eligibility, and no default is applied). This is the direct fix for
        # A2-4: unknown eligibility must never resolve to eligible.
        answer = self.registry.resolve(
            asset_id=instrument.symbol, venue=instrument.venue, as_of=as_of
        )
        if not answer.may_open_new:
            eligible = None if answer.effective_status in _UNKNOWN_STATUSES else False
            return ComplianceDecision(
                allowed=False,
                reason=f"ELIGIBILITY_{answer.effective_status.value}",
                purification_required=False,
                eligible=eligible,
            )

        # Below this point the registry has resolved the instrument eligible;
        # a further block is a contract-mechanics rule, not an eligibility
        # question, so `eligible` stays True.
        if instrument.uses_leverage is self.PROHIBITED_LEVERAGE_FLAG:
            return ComplianceDecision(
                allowed=False,
                reason="LEVERAGE_NOT_ALLOWED",
                purification_required=False,
                eligible=True,
            )

        if instrument.instrument_type.lower() in self.PROHIBITED_INSTRUMENT_TYPES:
            return ComplianceDecision(
                allowed=False,
                reason="PROHIBITED_INSTRUMENT_TYPE",
                purification_required=False,
                eligible=True,
            )

        if instrument.spot_only is False:
            return ComplianceDecision(
                allowed=False,
                reason="SPOT_ONLY_REQUIRED",
                purification_required=False,
                eligible=True,
            )

        if instrument.asset_class == "fx" and not instrument.swap_free:
            return ComplianceDecision(
                allowed=False,
                reason="SWAP_FREE_REQUIRED_FOR_FX",
                purification_required=False,
                eligible=True,
            )

        return ComplianceDecision(
            allowed=True,
            reason="OK",
            purification_required=instrument.purification_required,
            eligible=True,
        )