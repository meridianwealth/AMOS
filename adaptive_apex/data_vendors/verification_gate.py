"""
Coded equivalent of the `STRATEGY_HISTORY.md` §18 freeze-block checklist
item ("Module 3 complete — market data system spec signed, data
validated"). Follows `compliance/eligibility_registry.py::EligibilityRegistry`'s
"absence is not permission" shape exactly: nothing here defaults to
"probably fine." A vendor is verified only because a human called
`register_verified` after the real sample-pull log entry already exists —
the record is never created automatically, and never inferred from a
successful fetch.

This does not replace `STRATEGY_HISTORY.md` §18 as the authoritative
record — it is the thing that makes "the adapter checks the gate before
firing" true in code rather than true only by convention. The manual
checklist item still gets ticked separately, by a human, once the log
entry the code below also require exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .exceptions import VendorVerificationAbsent


@dataclass(frozen=True)
class VerificationRecord:
    vendor: str
    verified_date: date
    log_ref: str
    notes: str = ""


class VendorVerificationRegistry:
    def __init__(self):
        self._records: dict[str, VerificationRecord] = {}

    def register_verified(
        self, vendor: str, verified_date: date, log_ref: str, notes: str = ""
    ) -> None:
        """Called manually, once, after the sample-pull results are
        actually logged at `log_ref`. Never called automatically by a
        fetch succeeding — a successful fetch is not the same claim as
        "a human reviewed the returned data and logged it."
        """
        self._records[vendor] = VerificationRecord(
            vendor=vendor,
            verified_date=verified_date,
            log_ref=log_ref,
            notes=notes,
        )

    def resolve(self, vendor: str) -> VerificationRecord:
        rec = self._records.get(vendor)
        if rec is None:
            raise VendorVerificationAbsent(
                f"No logged sample-pull verification for vendor {vendor!r}. "
                "Absence of a verification record is not permission to "
                "fetch — log the dated, per-sample result first, then "
                "call register_verified()."
            )
        return rec

    def is_verified(self, vendor: str) -> bool:
        return vendor in self._records

    def require_verified(self, vendor: str) -> None:
        """The actual gate check: raises loudly rather than silently
        no-op'ing or falling back to cached/demo data."""
        self.resolve(vendor)
