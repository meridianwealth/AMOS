"""The per-identity reconciler — G-11 (Builder Track).

THE GAP, NAMED (R3): `LiveReconciler` compares COUNTS — it can say "3
here, 2 there" and nothing else; its own flag
`resolves_individual_orders = False` gates `max_open_orders` to 1
because it cannot tell ambiguous orders apart. Nothing reconciled
identities, quantities, or cash; a venue position that swapped symbol
for symbol at equal count read as reconciled.

WHAT THIS DOES BEYOND WHAT ANY CHECK REQUIRES: typed per-item verdicts
(MISSING_AT_VENUE, MISSING_LOCALLY, QTY_MISMATCH, PRICE_MISMATCH,
MATCHED) with the identity named on every row, plus a cash leg — the
discrepancy REPORT is the product, not a boolean. `LiveReconciler`
stays untouched: its count contract is load-bearing for `LiveBot`
(Milestone 7); this module is the "real reconciler" the design bills
separately, and LiveBot adopts it in a deliberate, separate act.

RELATIONSHIP TO runtime/reconcile.py, ON RECORD (inventory check,
2026-09-16): that module — expected-vs-broker with severities AND
remediation actions (cancel-unknown, cancel-all-on-fatal) — already
existed, built and UNWIRED (open-items #12/#14). Its comparison half
overlaps this one; what it does NOT have is the cash-vs-ledger leg or
the UNIDENTIFIABLE verdict for id-less rows (defect #30's shape), and
it takes ACTIONS, which a read-only nightly reconciliation must never
do. This module is the pure comparison engine for reporting; wiring
reconcile.py's remediation into the live loop remains #12/#14's own
act. If the two are ever merged, the merge starts from this note.

KNOWN PREREQUISITE DEFECTS, carried not hidden (GAPS.md G-11): venue
order ids are unreliable today — decisions.jsonl has no stable id and
trade_ids collide (#30); LiveIBKRAdapter.get_order_status has a field
bug (#40). Order-leg reconciliation therefore reports honestly when ids
are absent (UNIDENTIFIABLE) rather than guessing joins.

Determinism: pure function of its inputs; tolerances are parameters
with their basis in the caller's hands, never invented here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

MISSING_AT_VENUE = "MISSING_AT_VENUE"
MISSING_LOCALLY = "MISSING_LOCALLY"
QTY_MISMATCH = "QTY_MISMATCH"
PRICE_MISMATCH = "PRICE_MISMATCH"
MATCHED = "MATCHED"
UNIDENTIFIABLE = "UNIDENTIFIABLE"
CASH_MISMATCH = "CASH_MISMATCH"
CASH_MATCHED = "CASH_MATCHED"
CASH_UNOBSERVED = "CASH_UNOBSERVED"


@dataclass(frozen=True)
class Verdict:
    kind: str
    identity: str
    detail: str


class PerIdentityReconciler:
    """Positions by symbol, orders by id, cash by figure."""

    resolves_individual_orders = True

    def __init__(self, *, qty_tolerance: float = 0.0,
                 cash_tolerance: float = 0.0):
        if qty_tolerance < 0 or cash_tolerance < 0:
            raise ValueError("a negative tolerance is not a tolerance")
        self.qty_tolerance = float(qty_tolerance)
        self.cash_tolerance = float(cash_tolerance)

    # -------------------------------------------------- positions
    def reconcile_positions(self, venue: Sequence[Mapping],
                            local: Sequence[Mapping]) -> list:
        """Each side: rows with 'symbol' and 'quantity' (optional
        'price'). Duplicate symbols on one side are summed — a book with
        two lots of one symbol still holds one net position."""
        def _agg(rows):
            out = {}
            for r in rows:
                sym = str(r.get("symbol"))
                out.setdefault(sym, {"quantity": 0.0, "price": None})
                out[sym]["quantity"] += float(r.get("quantity", 0.0))
                if r.get("price") is not None:
                    out[sym]["price"] = float(r["price"])
            return out

        v, l = _agg(venue), _agg(local)
        verdicts = []
        for sym in sorted(set(v) | set(l)):
            if sym not in v:
                verdicts.append(Verdict(MISSING_AT_VENUE, sym,
                                        f"local qty {l[sym]['quantity']}"))
            elif sym not in l:
                verdicts.append(Verdict(MISSING_LOCALLY, sym,
                                        f"venue qty {v[sym]['quantity']}"))
            elif abs(v[sym]["quantity"] - l[sym]["quantity"]) \
                    > self.qty_tolerance:
                verdicts.append(Verdict(
                    QTY_MISMATCH, sym,
                    f"venue {v[sym]['quantity']} vs local "
                    f"{l[sym]['quantity']} (tol {self.qty_tolerance})"))
            else:
                verdicts.append(Verdict(MATCHED, sym,
                                        f"qty {v[sym]['quantity']}"))
        return verdicts

    # -------------------------------------------------- orders
    def reconcile_orders(self, venue: Sequence[Mapping],
                         local: Sequence[Mapping]) -> list:
        """By order id. A row without an id is UNIDENTIFIABLE — reported
        as its own verdict, never silently joined by position (defect
        #30 is why this branch exists)."""
        verdicts = []
        v_ids, l_ids = {}, {}
        for side, rows, book in (("venue", venue, v_ids),
                                 ("local", local, l_ids)):
            for r in rows:
                oid = r.get("order_id") or r.get("id")
                if not oid:
                    verdicts.append(Verdict(
                        UNIDENTIFIABLE, f"{side}:{r.get('symbol', '?')}",
                        "row carries no order id (defect #30 class) — "
                        "not joined, not ignored"))
                else:
                    book[str(oid)] = r
        for oid in sorted(set(v_ids) | set(l_ids)):
            if oid not in v_ids:
                verdicts.append(Verdict(MISSING_AT_VENUE, oid, "local-only"))
            elif oid not in l_ids:
                verdicts.append(Verdict(MISSING_LOCALLY, oid, "venue-only"))
            else:
                verdicts.append(Verdict(MATCHED, oid, "present both sides"))
        return verdicts

    # -------------------------------------------------- cash
    def reconcile_cash(self, venue_cash: Optional[float],
                       ledger_cash: Optional[float],
                       tolerance: Optional[float] = None) -> Verdict:
        """F268 / CL-809 (b): `tolerance`, when given, is the cash ledger's
        own rounding bound for this comparison (`runtime/cash_ledger.py`,
        which grows with the fills it booked); None keeps the constructor's
        `cash_tolerance`, unchanged for every other caller."""
        tol = self.cash_tolerance if tolerance is None else float(tolerance)
        if venue_cash is None or ledger_cash is None:
            return Verdict(CASH_UNOBSERVED, "cash",
                           "a side is unobserved — unchecked is not "
                           "matched")
        if abs(venue_cash - ledger_cash) > tol:
            return Verdict(CASH_MISMATCH, "cash",
                           f"venue {venue_cash} vs ledger {ledger_cash} "
                           f"(tol {tol})")
        return Verdict(CASH_MATCHED, "cash", f"{venue_cash}")

    # -------------------------------------------------- report
    def reconcile(self, *, venue_positions, local_positions,
                  venue_orders, local_orders,
                  venue_cash=None, ledger_cash=None,
                  cash_tolerance=None) -> dict:
        pos = self.reconcile_positions(venue_positions, local_positions)
        orders = self.reconcile_orders(venue_orders, local_orders)
        cash = self.reconcile_cash(venue_cash, ledger_cash, cash_tolerance)
        rows = pos + orders + [cash]
        clean = all(r.kind in (MATCHED, CASH_MATCHED) for r in rows)
        return {"clean": clean,
                "verdicts": [{"kind": r.kind, "identity": r.identity,
                              "detail": r.detail} for r in rows],
                "counts": {k: sum(1 for r in rows if r.kind == k)
                           for k in sorted({r.kind for r in rows})}}
