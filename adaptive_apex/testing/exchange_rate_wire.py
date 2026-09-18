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


def live_shortfalls(live_rows: Sequence[Mapping]) -> Tuple[Dict[str, List[float]], int]:
    """strategy_id -> live shortfall bps from rows that carry a number;
    the count of rows that carry none (a gap, never a zero)."""
    out: Dict[str, List[float]] = {}
    without = 0
    for r in live_rows:
        v = _num(r.get("shortfall_bps"))
        sid = r.get("strategy_id")
        if v is None or not sid:
            without += 1
            continue
        out.setdefault(str(sid), []).append(v)
    return out, without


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
