"""MX-10's witness registry — G-04's buildable half (Builder Track).

THE GAP, NAMED (R3): MX-10 requires three-witness price feeds with
provenance diversity; VERIFIED comes only from the venue. Today every
mark is single-witness EODHD and ships [SIM] — correctly — but nothing
DECLARED the witness coverage per asset class, so "how far from three
witnesses are we, where?" had no owner and no answer. This registry is
that declaration, consultable by emitters and checkers.

WHAT IT DELIBERATELY DOES NOT DO: it does not fetch anything, and it
does not upgrade any mark's status — a registry row saying two
witnesses EXIST for crypto is not a cross-check having RUN. The
cross-check engine arrives when the second feed is wired end to end;
witness_status() words are written so they cannot be read as more than
they are. The missing equity/fx feeds are a NAMED RESEARCH REQUEST
(WO-2026-09-16-BT-G04) — vendor terms live behind accounts only the
operator holds (R-gate rule 7).

R1 provenance: every row names where its claim comes from.
"""

from __future__ import annotations

#: witness -> (kind, basis). "available" means the estate already has a
#: working fetch path on disk; nothing here is aspirational.
WITNESSES = {
    "crypto": (
        {"name": "EODHD", "kind": "vendor",
         "basis": "adaptive_apex/data_vendors/market_data.py — the "
                  "cache-through fetcher every loop uses"},
        {"name": "kraken_public", "kind": "venue-reference",
         "basis": "scripts/fetch_kraken_reference.py — the sentinel's "
                  "identity/staleness snapshot; venue-published"},
    ),
    "equity": (
        {"name": "EODHD", "kind": "vendor",
         "basis": "adaptive_apex/data_vendors/market_data.py"},
    ),
    "fx": (
        {"name": "EODHD", "kind": "vendor",
         "basis": "adaptive_apex/data_vendors/market_data.py"},
    ),
    "commodity": tuple(),   # class BLOCKED by ruling — no feed is a
                            # decision on record, not an oversight
}

REQUIRED = 3   # MX-10's own number (S3 witness plan: "volume B2 first")


def witness_count(asset_class: str) -> int:
    return len(WITNESSES.get(asset_class, ()))


def witness_status(asset_class: str) -> str:
    """A sentence an emitter can carry verbatim without overclaiming."""
    rows = WITNESSES.get(asset_class)
    if rows is None:
        return (f"{asset_class}: unknown class — no witness row, "
                "fail-closed")
    n = len(rows)
    names = ", ".join(r["name"] for r in rows) or "none"
    if n == 0:
        return (f"{asset_class}: 0 of {REQUIRED} witnesses — class "
                "blocked by ruling, no feed sought")
    return (f"{asset_class}: {n} of {REQUIRED} witnesses available "
            f"({names}) — marks stay [SIM]; VERIFIED only from the "
            "venue (MX-10); cross-check engine not yet wired")
