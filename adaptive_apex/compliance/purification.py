from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PurificationPolicy:
    """
    Metadata container only for Phase 1.

    Actual purification calculations can be implemented later once
    your equity income pipeline is wired in.

    **Does "screened" still carry a purification obligation?** ARCH-06's
    ratified screened/compliant split (2026-07-30) puts this on its §6 sweep
    list as an open question — purification is a compliance-derived concept,
    so it could reasonably defer to G1-CERT alongside the ruling itself.

    **Interim answer, and it is the conservative one: the obligation stands
    under screening.** It is not deferred. Two reasons, neither of them this
    module's to overturn:

      * Approval Pack v1.0 §7 states an interim purification hierarchy — a
        company-specific factor where available, else verified impermissible
        income over total revenue, else a 5% fallback on cash distributions,
        broker interest quarantined at 100%, and *"unknown purification is not
        assumed to be zero."* That is screening-tier methodology, and it exists
        precisely so purification does not wait on a ruling.
      * DR02 carries "purification of incidental impermissible income" to the
        appointed authority as item 4, recording it as **outstanding and
        blocking a cost component** — outstanding, not suspended.

    Deferring it to G1-CERT would mean no purification obligation until an
    authority is appointed, which is the strictly weaker reading of two, and
    the one this system should not pick for itself. **Flagged provisional: a
    governance call for the appointed authority, not settled here.**
    """
    enabled: bool = True
    method_name: str = "manual_provider_rate"
    default_rate_bps: float = 0.0
    notes: str = "Set per approved Sharia screening provider."