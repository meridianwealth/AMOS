"""The live pilot book, read from the ONE order journal (F268 / CL-1187, CL-1168).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
T2 sent a fresh BUY pilot to every gate-passing daily strategy on EVERY `--live`
run: its only per-strategy guard held an order whose answer was UNKNOWN, so an
acknowledged or filled pilot never stopped the next one (CL-1187). And no sender
summed what was live: the ruled pilot envelope's 40 concurrent pilots and GBP
1,000 ceiling (`data/tester/t2_envelope_v1.json`, addendum 183) were read only
by a health check of the file's values (CL-1168). Hussain ruled CL-1117's fix
(the adapter config every real-order sender needs) HELD until both are fixed
(ledger addendum 1653, Ruling 1, "yes").

WHAT THIS DOES
--------------
`open_pilots(rows)` reads the order journal (`order_event_log`, every sender's
rows) into the strategies that HOLD or are WORKING a pilot; `refusal(...)` is
the one pre-trade check both senders ask before an ENTRY:

  * the strategy already holds or works a pilot      -> refused (CL-1187)
  * open pilots + 1 > `max_concurrent_pilots`         -> refused (CL-1168)
  * open GBP + this notional > `pilot_capital_ceiling_gbp` -> refused (CL-1168)

An order is WORKING from its intent until the journal says it was refused,
proven absent, or ended at the venue; one that ended WITH a fill is FILLED. A
strategy is open while any of its orders works, or while its last filled entry
is later than its last filled exit. An order whose answer is not in counts as
working: a lost answer never frees a slot.

PROVENANCE (R1)
---------------
No new number. The caps are the envelope's, ruled (addendum 183), read from the
file at the moment of the check; an unreadable or incomplete envelope refuses.
An order whose intent records no `notional_gbp` (the bar loop's) is counted at
the envelope's `pilot_notional_gbp`, the most any sender can send today
(`t2_live_gate.order_notional_gbp` caps both at the pilot, CL-1165). The word
sets are the senders' own (`bar_orders.TERMINAL_STATUSES`, T2's
`_ENDED_UNFILLED`). Research: `research/R-F268-pilot-book.md`.

Pure: rows and the envelope are given; no clock, no venue.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence

#: The venue's words for an order that will never trade again (the bar loop's
#: `TERMINAL_STATUSES` and T2's `_ENDED_UNFILLED`, together).
ENDED = frozenset({"FILLED", "CLOSED", "CANCELED", "CANCELLED", "EXPIRED", "REJECTED",
                   "INACTIVE", "NOT_FOUND"})
#: The journal kinds that end an order with nothing at the venue.
_GONE = frozenset({"SUBMIT_REFUSED", "RESOLVED_ABSENT"})
ENTRY_SIDES = frozenset({"BUY"})
EXIT_SIDES = frozenset({"SELL"})
#: The envelope fields a check needs.
CAP_FIELDS = ("pilot_notional_gbp", "max_concurrent_pilots", "pilot_capital_ceiling_gbp")


class EnvelopeUnreadable(Exception):
    """The ruled envelope could not be read whole: every entry is refused."""


def envelope_caps(path) -> dict:
    """The envelope's three caps, or EnvelopeUnreadable naming what is wrong."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EnvelopeUnreadable(f"{path}: {type(exc).__name__}: {str(exc)[:120]}") from exc
    out = {}
    for f in CAP_FIELDS:
        try:
            v = float(d[f])
        except (KeyError, TypeError, ValueError) as exc:
            raise EnvelopeUnreadable(f"{path}: {f} missing or not a number") from exc
        if v <= 0:
            raise EnvelopeUnreadable(f"{path}: {f} is {v}, not positive")
        out[f] = v
    return out


def _qty(v) -> float:
    try:
        return float(v or 0.0)
    except (TypeError, ValueError):
        return 0.0


def orders(rows: Sequence[dict]) -> Dict[str, dict]:
    """Every intent on the journal, by client id, with what the journal says
    became of it: `state` WORKING, FILLED or GONE, and `filled` (the largest
    filled quantity any row reported)."""
    out: Dict[str, dict] = {}
    for r in rows:
        cid = r.get("client_order_id")
        if not cid:
            continue
        kind = r.get("kind")
        if kind == "SUBMIT_INTENT":
            out.setdefault(str(cid), {
                "client_order_id": str(cid), "strategy_id": r.get("strategy_id"),
                "side": str(r.get("side") or "").upper(), "seq": int(r.get("seq") or 0),
                "notional_gbp": r.get("notional_gbp"), "sender": r.get("sender"),
                "gone": False, "ended": False, "filled": 0.0, "filled_seq": 0})
            continue
        o = out.get(str(cid))
        if o is None:
            continue
        if kind in _GONE:
            o["gone"] = True
        elif kind in ("ORDER_STATUS", "FILL"):
            q = _qty(r.get("filled_quantity") if kind == "ORDER_STATUS" else r.get("quantity"))
            word = str(r.get("status") or "").upper()
            if q > 0 and q > o["filled"]:
                o["filled"], o["filled_seq"] = q, int(r.get("seq") or 0)
            if word in ENDED:
                o["ended"] = True
                if word == "FILLED" and not o["filled"]:
                    o["filled_seq"] = int(r.get("seq") or 0)
                    o["filled_word"] = True          # filled, quantity unread
    for o in out.values():
        filled = o["filled"] > 0 or bool(o.get("filled_word"))
        if o["gone"] and not filled:
            o["state"] = "GONE"
        elif o["ended"]:
            o["state"] = "FILLED" if filled else "GONE"
        else:
            o["state"] = "WORKING"
    return out


def open_pilots(rows: Sequence[dict]) -> Dict[str, dict]:
    """The strategies that hold or work a pilot: `{strategy_id: {"client_ids",
    "notional_gbp" (recorded, or None), "why"}}`."""
    by_sid: Dict[str, list] = {}
    for o in orders(rows).values():
        if o["strategy_id"]:
            by_sid.setdefault(str(o["strategy_id"]), []).append(o)
    out: Dict[str, dict] = {}
    for sid, os_ in by_sid.items():
        working = [o for o in os_ if o["state"] == "WORKING"]
        entries = [o for o in os_ if o["state"] == "FILLED" and o["side"] in ENTRY_SIDES]
        exits = [o for o in os_ if o["state"] == "FILLED" and o["side"] in EXIT_SIDES]
        last_in = max((o["filled_seq"] for o in entries), default=-1)
        last_out = max((o["filled_seq"] for o in exits), default=-1)
        held = last_in > last_out
        if not working and not held:
            continue
        live = working + ([max(entries, key=lambda o: o["filled_seq"])] if held else [])
        entry_live = [o for o in live if o["side"] in ENTRY_SIDES]
        notional = next((o["notional_gbp"] for o in entry_live
                         if o.get("notional_gbp") is not None), None)
        out[sid] = {"client_ids": [o["client_order_id"] for o in live],
                    "notional_gbp": notional,
                    "why": ("working " if working else "") + ("held" if held else "")}
    return out


def refusal(rows: Sequence[dict], strategy_id: str, *, caps: Mapping,
            notional_gbp: float, also_open: Optional[Mapping] = None) -> Optional[str]:
    """Why an ENTRY for `strategy_id` of `notional_gbp` may not be sent, or None.

    `also_open` adds strategies the caller is about to send in the same pass
    (`{strategy_id: notional_gbp}`), so a pass that sends many entries is
    capped as a whole."""
    book = open_pilots(rows)
    sid = str(strategy_id).split("|", 1)[0]
    if sid in book:
        return (f"CL-1187: strategy {sid} already holds or works a live pilot "
                f"({book[sid]['why'].strip()}; client ids {', '.join(book[sid]['client_ids'][-3:])}); "
                "no second entry is sent")
    pilot = float(caps["pilot_notional_gbp"])
    n = len(book) + len(also_open or {})
    gbp = sum(float(b["notional_gbp"]) if b["notional_gbp"] is not None else pilot
              for b in book.values()) + sum(float(v) for v in (also_open or {}).values())
    if n + 1 > caps["max_concurrent_pilots"]:
        return (f"CL-1168: {n} pilots are open or being sent; the ruled envelope allows "
                f"{int(caps['max_concurrent_pilots'])} concurrent pilots")
    if gbp + float(notional_gbp) > caps["pilot_capital_ceiling_gbp"]:
        return (f"CL-1168: GBP {gbp:.2f} is open or being sent; GBP {float(notional_gbp):.2f} "
                f"more passes the ruled ceiling of GBP {caps['pilot_capital_ceiling_gbp']:.2f}")
    return None
