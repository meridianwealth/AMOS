"""T-R8 wired — the measured paper/live exchange rate, and the ledger gate
that demands its ruling reference (audit edges T5 and C1/T1's ledger half;
item 14 S2, 2026-09-18).

THE GAP, NAMED (R3). `promotion_judge.exchange_rate_from_measurement`
existed, ruled (T-R8 resolved, addendum 183) and UNCALLED; `t1_paper.
EXCHANGE_RATE_RULING` — the string the ledger's refusal gate demands —
had zero readers; `t1_paper.py`'s docstring claimed the running score was
"recorded through RunningScoreLedger (wired, not duplicated)" and the
module did not import it. What the system did in the gap's absence: every
period row carried a 0.5-weighted score with no field saying so, so a
later rate change would have re-based two thousand rows silently.

THE MECHANISM.
  * `measure(...)` — T2's act: per (family, venue) pool the measured
    ratio, both sides gated by T-R3 precision, recorded in t2_status.json.
    Live shortfalls come from `live_orders.jsonl` rows that carry a
    numeric `shortfall_bps`; a row without one is COUNTED, not read as
    zero. Today there are no live rows, so every pool records
    "provisional 0.5 stands" with both CI reasons — the honest state.
  * `rate_for(...)` — T1's read: the rate and its ruling reference for a
    (family, venue), the measured record's basis when replaced, else
    T-R8's verbatim provisional ruling.
  * `ledger_update(...)` — the F25 gate: `RunningScoreLedger.initialise`
    from the creation score (F25 = F24, no forward trade needed) and
    `update_from_forward` with the evidence reference and the ruling
    reference. The ledger is in-memory by design; the durable record is
    the period row's `learning` block, which is why the gate's result and
    the rate travel on the row.

DETERMINISM: no clock; dates ride on the rows. No randomness.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.forward_feedback import (
    ForwardFeedbackRefused, RunningScoreLedger)
from adaptive_apex.testing.promotion_judge import (
    JudgeMisuse, exchange_rate_from_measurement)
from adaptive_apex.testing.t1_paper import EXCHANGE_RATE_RULING, PAPER_WEIGHT


def _num(v) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


class FillCostMisuse(ValueError):
    """A fill whose cost cannot be computed as defined — never guessed."""


#: CL-276 (2026-10-15): the reference a venue fill's cost is measured from.
REFERENCE_MID, REFERENCE_LAST = "mid", "last"


def realised_fill_cost(*, side: str, fill_px: float, filled_qty: float,
                       fee: float, reference_px: float) -> dict:
    """CL-276: one venue fill's realised cost, one-way, in bps of the fill's
    value — the unit the paper sample, condition (c) and the registry share
    (research/R-CL276-venue-fill-cost.md §0):

        explicit = fee / (fill_px * filled_qty) * 1e4     (fee in the quote ccy)
        implicit = sgn * (fill_px - reference_px) / reference_px * 1e4

    `reference_px` is the venue's quote MIDPOINT at order submission
    (Peterson & Sirri 2003 assign the benchmark quote at order arrival).
    Delay and opportunity are NOT in it: T2 counts explicit + implicit on
    paper too. T-R2's `shortfall_vs_twin` is a different quantity (live minus
    the twin's fill) and is never this."""
    if side not in ("buy", "sell"):
        raise FillCostMisuse(f"side must be buy or sell, not {side!r}")
    vals = {"fill_px": fill_px, "filled_qty": filled_qty, "fee": fee,
            "reference_px": reference_px}
    for k, v in vals.items():
        if _num(v) is None:
            raise FillCostMisuse(f"{k} is not a number: {v!r}")
    if fill_px <= 0 or filled_qty <= 0 or reference_px <= 0 or fee < 0:
        raise FillCostMisuse(f"a fill needs positive price, quantity and reference "
                             f"and a non-negative fee: {vals}")
    sgn = 1.0 if side == "buy" else -1.0
    explicit = float(fee) / (float(fill_px) * float(filled_qty)) * 1e4
    implicit = sgn * (float(fill_px) - float(reference_px)) / float(reference_px) * 1e4
    return {"cost_bps": explicit + implicit, "explicit_bps": explicit,
            "implicit_bps": implicit, "side": side}


def _sid_of(r: Mapping) -> Optional[str]:
    sid = r.get("strategy_id")
    if not sid:
        order = r.get("order") if isinstance(r.get("order"), Mapping) else {}
        intent = order.get("intent") if isinstance(order.get("intent"), Mapping) else {}
        sid = intent.get("strategy_id")
    return str(sid) if sid else None


def _row_cost(r: Mapping) -> Tuple[Optional[float], str]:
    """(cost bps, reason). A recorded `shortfall_bps` wins; otherwise the
    cost is computed from the row's own fill and reference, or the reason
    it cannot be is returned — never a zero."""
    v = _num(r.get("shortfall_bps"))
    if v is not None:
        return v, "recorded"
    fill = r.get("fill") if isinstance(r.get("fill"), Mapping) else None
    if not fill:
        return None, str(r.get("fill_why") or "no fill recorded on the row")
    if not fill.get("filled"):
        return None, "the order did not fill"
    if _num(fill.get("fee")) is None:
        # CL-277 (2026-11-13): an adapter that withheld the fee says why (the
        # IBKR adapter: not terminal, executions short, a unit not declared);
        # the reason travels so the count names the cause, not only the gap.
        why = fill.get("fee_why")
        return None, ("the venue reported no fee for the fill"
                      + (f": {why}" if why else ""))
    if _num(r.get("reference_px")) is None:
        return None, "no reference quote was recorded at submission"
    # F268 / CL-1202: the reference must be the quote AT SUBMISSION (CL-276).
    # A venue that grades its quotes (IBKR field 6509, recorded as
    # `reference_grade`) and graded this one anything but REALTIME gave a
    # quote from another time, or one it would not vouch for: the move since
    # would enter the cost as if it were spread. It is a gap with its reason,
    # never a cost. No grade on the row (a venue with no grade field, or a
    # row from before the grade was recorded) reads as before.
    grade = r.get("reference_grade")
    if grade not in (None, "REALTIME"):
        return None, (f"the reference quote was graded {grade} by the venue "
                      "(IBKR field 6509), so it is not the quote at submission")
    try:
        c = realised_fill_cost(side=str(r.get("side") or "buy"),
                               fill_px=fill.get("avg_fill_price"),
                               filled_qty=fill.get("filled_quantity"),
                               fee=fill.get("fee"),
                               reference_px=r.get("reference_px"))
    except FillCostMisuse as exc:
        return None, f"malformed fill: {exc}"
    return c["cost_bps"], "computed"


def fold_settlements(live_rows: Sequence[Mapping]) -> List[Mapping]:
    """CL-493 (ruled in ledger addendum 1028): one row per ORDER. The T2
    runner appends a SETTLEMENT row (`settles`: the venue order id) when it
    re-reads a queued order after its fill wait. The settlement's fill and
    reason replace the order row's, so an order that filled at the open is
    counted once, with its fill. A settlement whose order row is absent is
    kept as its own row, never dropped."""
    settles = {str(r["settles"]): r for r in live_rows if r.get("settles")}
    out: List[Mapping] = []
    for r in live_rows:
        if r.get("settles"):
            continue
        res = r.get("result") if isinstance(r.get("result"), Mapping) else {}
        s = settles.pop(str(res.get("order_id")), None) if res.get("order_id") else None
        if s is None:
            out.append(r)
            continue
        merged = dict(r)
        merged.update({"fill": s.get("fill"), "fill_why": s.get("fill_why"),
                       "outcome": s.get("outcome"), "settled_as_of": s.get("as_of")})
        # the settlement's benchmark governs where it states one (an
        # auction fill is benchmarked at its own print, t2_live_run)
        for k in ("reference_px", "reference_basis", "submission_reference_px",
                  "reference_grade"):
            if k in s:
                merged[k] = s[k]
        out.append(merged)
    out.extend(settles.values())
    return out


def live_costs(live_rows: Sequence[Mapping]) -> Tuple[Dict[str, List[float]], List[Tuple[str, str]]]:
    """CL-276: strategy_id -> realised per-fill costs (bps, one-way), and the
    rows that carry none with their reasons. The one reader of
    `live_orders.jsonl`'s costs; `live_shortfalls` and T2's venue fidelity
    reading both take it. Settlement rows are folded first (CL-493)."""
    out: Dict[str, List[float]] = {}
    without: List[Tuple[str, str]] = []
    for r in fold_settlements(live_rows):
        sid = _sid_of(r)
        if not sid:
            without.append(("?", "no strategy id on the row or its order intent"))
            continue
        v, why = _row_cost(r)
        if v is None:
            without.append((sid, why))
            continue
        out.setdefault(sid, []).append(v)
    return out, without


def live_shortfalls(live_rows: Sequence[Mapping]) -> Tuple[Dict[str, List[float]], int]:
    """strategy_id -> live shortfall bps from rows that carry a number or
    a fill to compute one from (CL-276, `live_costs`); the count of rows
    that carry none (a gap, never a zero)."""
    out, without = live_costs(live_rows)
    return out, len(without)


def measure(*, pools: Mapping, key_of: Mapping[str, tuple],
            live_by_sid: Mapping[str, Sequence[float]],
            dial_by_key: Mapping[tuple, float], on: str) -> Dict[str, dict]:
    """One record per pool key 'family|venue'."""
    live_by_key: Dict[tuple, List[float]] = {}
    for sid, key in key_of.items():
        live_by_key.setdefault(tuple(key), []).extend(live_by_sid.get(sid, []))
    out: Dict[str, dict] = {}
    for key, pool in pools.items():
        key = tuple(key)
        dial = dial_by_key.get(key)
        name = "|".join(str(k) for k in key)
        if dial is None:
            out[name] = {"replaced": False, "rate": PAPER_WEIGHT,
                         "basis": f"no cost dial for pool {name}; T-R3 "
                                  "cannot be evaluated"}
            continue
        try:
            rec = dict(exchange_rate_from_measurement(
                paper_shortfalls_bps=list(pool.values),
                live_shortfalls_bps=live_by_key.get(key, []),
                cost_dial_bps=float(dial), family=str(key[0]),
                venue=str(key[1]), measured_on=on))
        except JudgeMisuse as exc:
            rec = {"replaced": False, "rate": PAPER_WEIGHT,
                   "basis": f"refused: {exc}"}
        rec["paper_n"] = len(list(pool.values))
        rec["live_n"] = len(live_by_key.get(key, []))
        out[name] = rec
    return out


def rate_for(t2_status: Optional[Mapping], *, family: str, venue: str
             ) -> Tuple[float, str, bool]:
    """(rate, ruling reference, replaced) for a family x venue."""
    rates = (t2_status or {}).get("exchange_rates") or {}
    rec = rates.get(f"{family}|{venue}")
    if rec and rec.get("replaced") and _num(rec.get("rate")) is not None:
        return float(rec["rate"]), str(rec.get("basis", "")), True
    return PAPER_WEIGHT, EXCHANGE_RATE_RULING, False


def ledger_update(ledger: RunningScoreLedger, *, strategy_id: str,
                  creation_score: Optional[float], judged_on: Optional[str],
                  new_score: Optional[float], effective_at: str,
                  trade_evidence_ref: str, exchange_rate_ruling: str) -> dict:
    """F25 through the ledger's own gate; the result, never an exception."""
    out: dict = {"initialised": False, "updated": False}
    if creation_score is None:
        out["note"] = "no creation score on record (not a bg_passes row); F25 not initialised"
    else:
        try:
            ledger.initialise(strategy_id=strategy_id,
                              creation_score=float(creation_score),
                              judged_on=str(judged_on or effective_at),
                              recorded_at=effective_at)
            out["initialised"] = True
        except ForwardFeedbackRefused as exc:
            out["note"] = f"initialise refused: {exc}"[:160]
    if new_score is None:
        out["update_note"] = "score declared absent this period; ledger not updated"
        return out
    try:
        ledger.update_from_forward(
            strategy_id=strategy_id, new_score=float(new_score),
            effective_at=effective_at, recorded_at=effective_at,
            trade_evidence_ref=trade_evidence_ref,
            exchange_rate_ruling=exchange_rate_ruling)
        out["updated"] = True
        out["current"] = ledger.current(strategy_id)
    except ForwardFeedbackRefused as exc:
        out["update_note"] = f"update refused: {exc}"[:160]
    return out


def load_t2_status(path) -> Optional[dict]:
    p = Path(path)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return None
