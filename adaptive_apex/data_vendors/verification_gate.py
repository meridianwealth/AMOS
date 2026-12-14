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


# ---------------------------------------------------------------------------
# F14 / CL-1201 (O3, PROVISIONAL; research/R-CL1201-verification-gate.md): the logged verifications as
# DATA, per (vendor, scope), and the production registry built from them.
#
# THE GAP (R3). Every production EODHD read passed `bypass_verification_gate=True`, which the adapter's own
# contract reserves for the sample-pull script, so the gate checked nothing. The record it would have checked
# existed (STRATEGY_HISTORY.md section 19, the 2026-08-21 log) but lived only in a document. Its scope is US
# end-of-day equity alone, while the loops read crypto, forex, intraday, non-US and aux too. The intraday
# path reaches the vendor by raw urllib, where no adapter flag can reach it.
#
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. It names each scope's state on every EODHD sidecar
# (VERIFIED with its log, or UNVERIFIED), covering the intraday path. It never lets the vendor-level pass
# stand alone. And it enforces one scope at a time, only once that scope's sample pull is logged.
# ---------------------------------------------------------------------------

#: The logged verifications, one row per (vendor, scope). Primary source: the log each row cites. Adding a
#: row is a human's verdict on a logged sample pull ("the box gets checked because the log entry exists,
#: not the other way around"), never a build's.
RECORDED = {
    ("eodhd", "us_eod"): VerificationRecord(
        vendor="eodhd", verified_date=date(2026, 7, 31),
        log_ref="STRATEGY_HISTORY.md section 19; artifacts/eodhd_sample_pull_verification_2026-08-21.md",
        notes="LEH.US and JCP.US delisted coverage, AAPL.US adjusted-close scaling; US end-of-day equity only"),
}

#: The scopes the EODHD paths read. The vendor's own page names a different upstream source per scope
#: (research/R-CL1201-verification-gate.md section 2), so a check on one says nothing of another.
SCOPES = ("us_eod", "us_intraday", "crypto", "forex", "non_us_equity", "aux")

#: Scopes whose unverified fetch is REFUSED. Empty: RECORD mode, so no read changes (PROVISIONAL O3).
#: Placing a scope here changes what the loops can read, which is Hussain's.
ENFORCED_SCOPES: frozenset = frozenset()

VERIFIED = "VERIFIED"
UNVERIFIED = "UNVERIFIED"


def scope_of(symbol: str, interval: str = "1d") -> str:
    """The verification scope of one read: the exchange suffix, then whether it is intraday. A daily or ohlcv
    read is end-of-day; `aux` is named by its caller, never inferred from a symbol."""
    s = (symbol or "").upper()
    intraday = str(interval).lower() not in ("1d", "d", "daily", "ohlcv", "eod")
    if s.endswith(".CC"):
        return "crypto"
    if s.endswith(".FOREX"):
        return "forex"
    if s.endswith(".US") or "." not in s:
        return "us_intraday" if intraday else "us_eod"
    return "non_us_equity"


def scope_reading(scope: str, vendor: str = "eodhd") -> dict:
    """What a sidecar carries: the scope, its state, and the log a VERIFIED state stands on. UNVERIFIED is a
    declared absence of a check (R4 (c)), never a reading that the data is wrong or right."""
    rec = RECORDED.get((vendor, scope))
    if rec is None:
        return {"scope": scope, "state": UNVERIFIED, "enforced": scope in ENFORCED_SCOPES,
                "why": "no logged sample pull covers this scope (CL-1201)"}
    return {"scope": scope, "state": VERIFIED, "verified_date": rec.verified_date.isoformat(),
            "log_ref": rec.log_ref, "enforced": scope in ENFORCED_SCOPES}


def require_scope(scope: str, vendor: str = "eodhd") -> dict:
    """The per-scope gate. Raises `VendorVerificationAbsent` only for an ENFORCED scope with no record;
    otherwise returns the reading for the sidecar."""
    r = scope_reading(scope, vendor)
    if r["state"] == UNVERIFIED and scope in ENFORCED_SCOPES:
        raise VendorVerificationAbsent(
            f"scope {scope!r} of vendor {vendor!r} is ENFORCED and no logged sample pull covers it "
            "(CL-1201): log the sample pull, add its RECORDED row, then fetch")
    return r


def production_registry(vendor: str = "eodhd") -> VendorVerificationRegistry:
    """The registry the production adapters are built with, from `RECORDED`: a vendor with any logged scope
    passes the adapter's vendor-level check, and the per-scope truth travels on each sidecar
    (`scope_reading`), so the vendor-level pass is never read alone."""
    reg = VendorVerificationRegistry()
    for (v, _scope), rec in RECORDED.items():
        if v == vendor:
            reg.register_verified(v, rec.verified_date, rec.log_ref, rec.notes)
    return reg
