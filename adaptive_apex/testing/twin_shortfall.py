"""F01 / CL-1294 component 5 — T-R2 per live fill: each live T2 fill
decomposed against its PAPER TWIN's fill in the four Perold parts
(`t2_live_gate.shortfall_vs_twin`), recorded beside the live row
(research/R-CL1294-testing-components-unreached.md s4, s10 item 3, s13).

THE GAP (R3, named before the build). `shortfall_vs_twin` exists, is tested,
and is called by no runner: `t2_live_run` costs a live fill against its own
quote (T-R8, `exchange_rate_wire.realised_fill_cost`, which says of itself
*"T-R2's `shortfall_vs_twin` is a different quantity (live minus the twin's
fill) and is never this"*), and never against the twin. And the live row could
not be joined to its twin: `live_orders.jsonl` carries no decision bar and no
decision price; only the order journal's SUBMIT_INTENT does, keyed by the
order's client id (and the row's shape is pinned by F132's J6 gate, so the
join reads the journal rather than widening the row).

WHAT THIS DOES.
* `decompose(live_rows, paper_rows)` takes the live rows (settlements folded,
  `exchange_rate_wire.fold_settlements`) and the twin's telemetry trade rows,
  and returns one record per live order: the four parts, or the STATED reason
  none is formed. The decision bar and price are the order journal's
  SUBMIT_INTENT's for the row's `order.client_order_id` (`intents`), or the
  row's own where it carries them. The twin is the paper trade of the SAME
  strategy on the SAME decision bar; none, or more than one, is said, never
  guessed.
* An order that filled in part is decomposed only where a close after the
  decision is on the row (`close_after`), because the unfilled remainder is
  marked there; otherwise its record says so.
* `fees_bps` is the venue's fee over the filled notional at the fill price, the
  estate's one fee convention (`shortfall_vs_twin`'s docstring).

RECORDED, NEVER GATING (`GATES` False): no T2 verdict, demotion or dial reads it.
A T-R2 bound as a T2 demotion is a new number in a decision path and parks at
the sitting (the note's s5 STOP line).

DETERMINISM: pure over the caller's rows; no clock, no randomness.
"""
from __future__ import annotations

from typing import Iterable, List, Mapping, Optional

from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, shortfall_vs_twin

#: recorded only: nothing reads this to decide (note s5)
GATES = False


def _num(v) -> Optional[float]:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def _sid(r: Mapping) -> Optional[str]:
    sid = r.get("strategy_id")
    if not sid:
        intent = ((r.get("order") or {}).get("intent") or {}) if isinstance(
            r.get("order"), Mapping) else {}
        sid = intent.get("strategy_id") if isinstance(intent, Mapping) else None
    return str(sid) if sid else None


def _twin_fill(trade: Mapping) -> Optional[float]:
    """The twin's volume-weighted fill price over its `fills`."""
    fills = [f for f in (trade.get("fills") or []) if isinstance(f, Mapping)]
    q = sum(_num(f.get("qty")) or 0.0 for f in fills)
    if not fills or q <= 0:
        return None
    pxq = [(_num(f.get("px")), _num(f.get("qty")) or 0.0) for f in fills]
    if any(p is None for p, _ in pxq):
        return None
    return sum(p * w for p, w in pxq) / q


def _client_id(r: Mapping) -> Optional[str]:
    order = r.get("order") if isinstance(r.get("order"), Mapping) else {}
    cid = order.get("client_order_id") or r.get("client_order_id")
    return str(cid) if cid else None


def intent_index(intents: Iterable[Mapping]) -> dict:
    """client_order_id -> the order journal's SUBMIT_INTENT row (the last kept)."""
    out = {}
    for e in intents or ():
        if isinstance(e, Mapping) and e.get("kind") == "SUBMIT_INTENT" and e.get("client_order_id"):
            out[str(e["client_order_id"])] = e
    return out


def one(live: Mapping, trades: List[Mapping], intent: Optional[Mapping] = None) -> dict:
    """The T-R2 record of ONE live order against the twin trades of its
    strategy (`trades`, already filtered to that strategy), with its
    SUBMIT_INTENT (`intent`) where the journal has one."""
    src = intent if isinstance(intent, Mapping) else {}
    bar = live.get("decision_bar") or src.get("decision_bar")
    dpx_raw = live.get("decision_price") if live.get("decision_price") is not None \
        else src.get("decision_price")
    out = {"strategy_id": _sid(live), "as_of": live.get("as_of"),
           "client_order_id": _client_id(live), "decision_bar": bar,
           "decision_from": ("row" if live.get("decision_bar") else
                             "journal SUBMIT_INTENT" if src.get("decision_bar") else None),
           "gates": GATES}

    def absent(why: str) -> dict:
        return {**out, "tr2": None, "absent": why}

    fill = live.get("fill") if isinstance(live.get("fill"), Mapping) else None
    if not fill or not fill.get("filled"):
        return absent(str(live.get("fill_why") or "the order did not fill"))
    if not bar:
        return absent("no decision bar: the row carries none and the order journal "
                      "has no SUBMIT_INTENT for its client id "
                      f"{_client_id(live) or '(none on the row)'}")
    dpx = _num(dpx_raw)
    if dpx is None or dpx <= 0:
        return absent("the live row carries no decision price")
    twins = [t for t in trades if str(t.get("decision_bar") or "") == str(bar)]
    if not twins:
        return absent(f"no paper twin trade on decision bar {bar}")
    if len(twins) > 1:
        return absent(f"{len(twins)} paper twin trades on decision bar {bar}: "
                      "which one is the twin is not chosen")
    tpx = _twin_fill(twins[0])
    if tpx is None:
        return absent("the twin trade carries no priced fill")
    px, fq = _num(fill.get("avg_fill_price")), _num(fill.get("filled_quantity"))
    oq = _num((live.get("order") or {}).get("quantity")) if isinstance(
        live.get("order"), Mapping) else None
    fee = _num(fill.get("fee"))
    if px is None or fq is None or fq <= 0:
        return absent("the venue fill carries no price or quantity")
    if oq is None or oq <= 0:
        return absent("the order carries no ordered quantity")
    if fee is None:
        return absent("the venue reported no fee for the fill"
                      + (f": {fill.get('fee_why')}" if fill.get("fee_why") else ""))
    close_after = _num(live.get("close_after"))
    if fq < oq and close_after is None:
        return absent("a part fill, and no close after the decision is on the row "
                      "to mark the unfilled remainder at")
    try:
        parts = shortfall_vs_twin(
            decision_price=dpx, live_fill=px, twin_fill=tpx,
            fees_bps=fee / (px * fq) * 1e4, filled_qty=min(fq, oq), ordered_qty=oq,
            close_after=close_after if close_after is not None else dpx,
            side=str(live.get("side") or "").lower())
    except LiveGateMisuse as exc:
        return absent(f"refused by shortfall_vs_twin: {exc}")
    return {**out, "tr2": parts, "twin_fill": tpx, "absent": None}


def decompose(live_rows: Iterable[Mapping], paper_rows: Iterable[Mapping],
              intents: Iterable[Mapping] = ()) -> dict:
    """{"rows": [one record per live order], "formed": n, "absent": n,
    "gates": False}. `live_rows` must have settlements folded already;
    `intents` are the order journal's rows (`order_event_log.read(...).rows`)."""
    idx = intent_index(intents)
    by_sid: dict = {}
    for t in paper_rows:
        if t.get("shape") == "trade" and t.get("strategy_id"):
            by_sid.setdefault(str(t["strategy_id"]), []).append(t)
    rows = [one(r, by_sid.get(_sid(r) or "", []), idx.get(_client_id(r) or ""))
            for r in live_rows]
    formed = sum(1 for r in rows if r["tr2"] is not None)
    return {"rows": rows, "formed": formed, "absent": len(rows) - formed, "gates": GATES}
