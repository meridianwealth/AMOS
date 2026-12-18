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


#: F14 / CL-1217, R-CL1217-1 V0 (PROVISIONAL; research/R-F14-16-rulings-1111-1217.md section 3): the one
#: vendor the Stage 1 paper book's legs AND its buy-and-hold comparator are both read from. T1 steps each leg
#: on the cache `market_data` writes, and S1-1's comparator is `milestone_score._closes` over the same cache.
CROSS_CHECKS_RUN = 0


def book_declaration(root: str = None) -> str:
    """The sentence a Stage 1 measure carries so its value cannot read as more than it is (V0). It declares
    the common mode: the strategy series and the comparator come from one vendor, so where no second witness
    has cross-checked them a vendor fault and a strategy result cannot be told apart. It detects nothing.
    V1, a bought second feed, is a spend that is Hussain's alone (WO-2026-09-16-BT-G04).

    F14 / CL-1217 V2c (PROVISIONAL; research/R-CL1217-V2-broker-witness.md): given the estate `root`, it
    reads `witness_cross`'s store and says how many leg-days the executing broker has cross-checked, with
    the spread (Kraken-routed `.CC` legs only; it flags nothing). Equity and fx stay at 0 until the IBKR
    settled-daily reader exists. With no `root`, or an empty store, it reads as V0 did."""
    per = "; ".join(f"{c} {witness_count(c)} of {REQUIRED}" for c in ("equity", "fx", "crypto"))
    s = None
    if root is not None:
        try:
            from adaptive_apex.data_vendors.witness_cross import summary
            s = summary(root)
        except Exception:                                   # noqa: BLE001
            s = None
    if not s or not s.get("leg_days"):
        return (f"single witness: legs and comparator both read EODHD, {CROSS_CHECKS_RUN} cross-checks run "
                f"({per} available), so a vendor fault and a strategy result cannot be told apart (CL-1217 V0)")
    spread = "; ".join(f"{b.capitalize()}: median {v['median_bp']:.1f} bp, max {v['max_bp']:.1f} bp over {v['n']}"
                       for b, v in sorted(s["brokers"].items()))
    return (f"legs and comparator read EODHD; {s['leg_days']} leg-days cross-checked against the executing "
            f"broker ({spread}), recorded only, nothing flagged; equity and fx 0, so on those legs a vendor "
            f"fault and a strategy result cannot be told apart (CL-1217 V2c)")
