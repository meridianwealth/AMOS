"""Venue fills into Phase 6 telemetry — read-only, attributed or held.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Phase 6's intake seam takes rows of
`kind: REAL` and nothing produced them: `kraken_adapter` notes its private API
"for future use" with no implementation, and `ibkr_state_provider` reads
fills nobody converts. The venue adapters existed for MARKET DATA and ORDERS;
the telemetry leg — fills back out, measured, into the loop — is this module.

**READ-ONLY BY CONSTRUCTION.** The two endpoints used are Kraken
`TradesHistory` and IBKR `/iserver/account/trades` — both queries, neither
able to place, amend or cancel anything. This module imports no order path
and carries none.

ATTRIBUTION, OR HOLDING — NEVER GUESSING
=========================================
A fill becomes telemetry only when it can be ATTRIBUTED to a loop strategy,
because `Telemetry.strategy_id` is what the router keys the F28 profile on.
**Attribution is mechanical, through `contracts/order_tagging`:** where the
venue echoes back a client order id, `attribute_fill` parses it, and a tag of
the AMOS1 scheme yields the strategy id AND the signal timestamp — which is
what finally makes `observed_delay` measurable. *(Added 2026-11-12, CL-538:
no venue echoes the tag; each echoes the 32-hex id the runner sent, so the
id is resolved through the order journal, `read_journal_index`.)* A ref that is not ours, or no
ref at all, leaves the fill unattributed and HELD as evidence, never
converted: a fill assigned by guesswork would be forward evidence
manufactured at the seam. Nothing in the loop has traded yet, so today every
venue fill is historical and held — the correct outcome, not a failure.

WHAT A FILL CAN AND CANNOT MEASURE, STATED PER FIELD
=====================================================
* `observed_cost_bps` — MEASURABLE from Kraken's own fee and cost fields
  (`fee / cost`, in bps). For IBKR, commission appears per execution where
  the account reports it; absent, the field is None, not zero — the ISUS
  schedule's own lesson (unmeasured components are exclusions, never zero).
* `observed_delay_bars` — measurable ONLY where the fill carries an AMOS1
  tag, whose `signal_at` travels the round trip: delay = fill time minus
  signal time, converted to bars by the caller's bar length. An untagged
  fill's delay is None — the venue knows when it filled; only the tag knows
  when the signal fired.
* `observed_drawdown`, regime fields — the loop's own accounting, not the
  venue's. None here always.

CREDENTIALS
============
Read from the environment by the same names `kraken_adapter` documents.
**Never logged, never echoed, never stored** — the standing rule. Error
messages name the VARIABLE, not the value.

DETERMINISM
===========
The conversion functions are pure and tested; the network calls are isolated
in two thin fetchers a test never touches.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence
from adaptive_apex.governance.locked_append import open_append


class VenueTelemetryMisuse(Exception):
    """The capture was asked to do something it must not."""


@dataclass(frozen=True)
class VenueFill:
    """One fill, venue-normalised. Fields None where the venue reports nothing."""

    venue: str
    fill_id: str
    symbol: str
    side: str
    executed_at: str
    quantity: Optional[float]
    price: Optional[float]
    notional: Optional[float]
    fee: Optional[float]
    #: The strategy this fill belongs to, from order tagging. None = held.
    strategy_id: Optional[str] = None
    #: The client order id the venue echoed back, where it did. Attribution
    #: parses THIS, through contracts/order_tagging — never guesswork.
    client_order_ref: Optional[str] = None
    #: The signal timestamp recovered from the tag, compact form.
    signal_at_compact: Optional[str] = None
    #: CL-713 (2026-11-13): units of `price` (so of `notional`) per unit of the
    #: money `fee` is stated in. 1.0 where the venue states both in one
    #: currency (Kraken: `fee` and `cost` are both the quote currency). None
    #: where it is not established, and `fee_bps` is then None — never the
    #: fee divided by a notional in another unit (an IBKR LSE fill: pounds
    #: over pence, 100x too cheap).
    price_units_per_money_unit: Optional[float] = 1.0
    #: F79 / CL-1351 (2026-12-11): the liquidity role the VENUE stated for this
    #: fill: True maker, False taker, None where the venue stated none. Kraken
    #: TradesHistory carries `maker` (boolean, "true if trade was executed with
    #: user as the maker, false if taker"; added 2024-02-01 by Kraken's API
    #: changelog). Never inferred from the fee: on this account 40 bps has been
    #: both roles (taker June 2026, maker November 2026).
    maker: Optional[bool] = None

    @property
    def fee_bps(self) -> Optional[float]:
        if self.fee is None or not self.notional or self.price_units_per_money_unit is None:
            return None
        return 10_000.0 * self.fee * self.price_units_per_money_unit / self.notional


# ------------------------------------------------------------------ fetchers

#: Kraken's documented page: "Number of trades returned per page (1–100).
#: Values above 100 get clamped to 100." (api-reference, get-trades-history).
KRAKEN_PAGE = 100
#: A ceiling on pages per call so a venue that keeps answering with a cursor
#: cannot hold the capture forever: 200 pages is 20,000 fills, two orders of
#: magnitude above this account (11 fills, measured 2026-10-15).
KRAKEN_MAX_PAGES = 200


def _kraken_post(path: str, payload: dict, *, api_key: str, api_secret: str) -> dict:
    """One signed POST to Kraken's private API, the parsed body returned."""
    import requests

    body = urllib.parse.urlencode(payload)
    message = path.encode() + hashlib.sha256(
        (payload["nonce"] + body).encode()).digest()
    signature = base64.b64encode(
        hmac.new(base64.b64decode(api_secret), message, hashlib.sha512).digest())
    response = requests.post(
        "https://api.kraken.com" + path, data=payload,
        headers={"API-Key": api_key, "API-Sign": signature.decode()},
        timeout=20)
    return response.json()


def fetch_kraken_fills(*, api_key: str, api_secret: str,
                       nonce: Optional[int] = None,
                       start: Optional[float] = None,
                       post=None, turn=None) -> tuple:
    """Kraken TradesHistory — a QUERY; cannot place or cancel anything.

    PAGED (F72, CL-227): the venue's documented cursor pagination
    (`with_cursor`, then `cursor` = the previous page's `cursor.next`) is
    followed until the venue returns no cursor, so a window holding more than
    one page loses nothing. Before this the newest 50 were read and the rest
    silently dropped. `start` is the venue's own parameter — "Starting unix
    timestamp or trade tx ID of results (exclusive)" — and the caller passes
    the newest held instant less an overlap, de-duplicating by fill id.

    `nonce` and `post` are injectable for tests; live callers omit them and
    the wall clock is read HERE, at the I/O boundary, which the determinism
    rule permits — a nonce is transport, not a decision input.

    F28 / CL-1109 (2026-12-22): a live caller (no `nonce`) takes the KEY's
    machine-wide turn for each page (`execution/key_turn.py`), held across
    sign-and-send, so the capture cannot push the live adapter's or the fee
    measure's nonce below the key's last. `turn` is injectable for tests.
    """
    path = "/0/private/TradesHistory"
    send = post or (lambda p: _kraken_post(path, p, api_key=api_key, api_secret=api_secret))
    trades: dict = {}
    cursor = None
    for page in range(KRAKEN_MAX_PAGES):
        payload = {"with_cursor": "true", "limit": str(KRAKEN_PAGE)}
        if start is not None:
            payload["start"] = str(start)
        if cursor:
            payload["cursor"] = str(cursor)
        if nonce is not None:
            payload = {"nonce": str(nonce + page), **payload}
            data = send(payload)
        else:
            if turn is None:
                from adaptive_apex.execution.key_turn import KeyTurn
                turn = KeyTurn(api_key)
            with turn.turn() as n:
                payload = {"nonce": str(n), **payload}
                data = send(payload)
        if data.get("error"):
            raise VenueTelemetryMisuse(
                f"Kraken TradesHistory error: {data['error']}. Credentials are "
                "read from KRAKEN_API_KEY / KRAKEN_API_SECRET; values are never "
                "printed.")
        result = data.get("result", {}) or {}
        trades.update(result.get("trades", {}) or {})
        cursor = (result.get("cursor") or {}).get("next") if isinstance(
            result.get("cursor"), dict) else result.get("cursor")
        if not cursor:
            break
    else:
        raise VenueTelemetryMisuse(
            f"Kraken TradesHistory still returned a cursor after {KRAKEN_MAX_PAGES} "
            "pages: the capture refuses to read an unbounded history.")
    return normalise_kraken(trades)


#: IBKR's documented maximum: "Specify the number of days to receive
#: executions for, up to a maximum of 7 days. If unspecified, only the
#: current day is returned." (Web API reference, as transcribed by ibind.)
IBKR_LOOKBACK_DAYS = 7


def fetch_ibkr_fills(state_provider, *, days: Optional[int] = IBKR_LOOKBACK_DAYS) -> tuple:
    """IBKR executions via the existing state provider's read-only
    `/iserver/account/trades` call, asked for the venue's maximum lookback
    (`days`) so a cycle missed for less than a week loses nothing. Needs the
    local gateway up. A provider without `fills_recent` (an older scaffold) is
    read through `get_broker_state`, current day only."""
    reader = getattr(state_provider, "fills_recent", None)
    if reader is not None:
        return normalise_ibkr(reader(days=days) or [])
    snapshot = state_provider.get_broker_state()
    return normalise_ibkr(snapshot.get("fills") or [])


# -------------------------------------------------------------- normalisers

def normalise_kraken(trades: Mapping) -> tuple:
    """Kraken's TradesHistory dict into VenueFills. Pure; tested."""
    fills = []
    for fill_id, t in sorted(trades.items()):
        cost = _f(t.get("cost"))
        fills.append(VenueFill(
            venue="kraken", fill_id=str(fill_id),
            symbol=str(t.get("pair", "")), side=str(t.get("type", "")),
            executed_at=str(t.get("time", "")),
            quantity=_f(t.get("vol")), price=_f(t.get("price")),
            notional=cost, fee=_f(t.get("fee")),
            client_order_ref=(str(t["cl_ord_id"]) if t.get("cl_ord_id")
                              else None),
            # CL-1351: the venue's own boolean only; anything else is unstated
            maker=t.get("maker") if isinstance(t.get("maker"), bool) else None))
    return tuple(fills)


def normalise_ibkr(trades: Sequence[Mapping]) -> tuple:
    """IBKR's trades list into VenueFills. Commission absent -> None, not 0.

    CL-1351: `maker` stays None: no role field of `/iserver/account/trades`
    is read, so none is stated.

    CL-713: `fee` is the commission as the venue states it, in the LISTING
    currency; `price` is in the venue's price unit (pence on an LSE line). The
    scale between them comes from `execution/cost_registry.
    PRICE_UNITS_PER_LISTING_UNIT` for a stock (`sec_type` STK: the listing-
    currency reading was measured on stocks only, CL-277); otherwise None, so
    `fee_bps` is None. Read at call time: this module imports no order path,
    and the registry at module level would grow its closure."""
    from adaptive_apex.execution.cost_registry import PRICE_UNITS_PER_LISTING_UNIT
    fills = []
    for t in trades:
        qty = _f(t.get("size"))
        px = _f(t.get("price"))
        scale = (PRICE_UNITS_PER_LISTING_UNIT.get(("ibkr", str(t.get("symbol", ""))))
                 if str(t.get("sec_type") or "").upper() == "STK" else None)
        fills.append(VenueFill(
            venue="ibkr", fill_id=str(t.get("execution_id", "")),
            symbol=str(t.get("symbol", "")),
            side=str(t.get("side", "")),
            executed_at=str(t.get("trade_time", "")),
            quantity=qty, price=px,
            notional=(qty * px) if qty and px else None,
            fee=_f(t.get("commission")),
            client_order_ref=(str(t["order_ref"]) if t.get("order_ref")
                              else None),
            price_units_per_money_unit=scale))
    return tuple(fills)


#: A venue id two journal rows tie to different strategies (CL-538): held.
CONFLICT = ("<conflict>", None)


class JournalIndex(dict):
    """venue client order id -> (strategy_id, signal_at_compact), from the
    order journal (CL-538). `CONFLICT` where rows disagree. `unreadable_lines`
    counts the corrupt lines and the torn tail the journal reader named."""

    unreadable_lines: int = 0


def _row_identity(row: Mapping):
    """(strategy_id, signal_at_compact) one journal row asserts, CONFLICT
    where its own `strategy_id` and its tag disagree, None where it says
    nothing. T2's rows carry `strategy_id`; the live bot's carry the tag."""
    from adaptive_apex.contracts.order_tagging import parse_client_order_id

    tag = parse_client_order_id(row.get("tag"))
    named = row.get("strategy_id")
    named = str(named) if named else None
    if tag is not None and named is not None and tag.strategy_id != named:
        return CONFLICT
    sid = named or (tag.strategy_id if tag is not None else None)
    if sid is None:
        return None
    return (sid, tag.signal_at_compact if tag is not None else None)


def read_journal_index(path) -> JournalIndex:
    """The order journal read back for attribution (CL-538). Read-only, via
    `runtime/order_event_log.read`. Both venues echo the 32-hex id every
    runner sends (`execution/venue_errors.venue_client_order_id`), never the
    tag, so THIS is where a venue fill finds its strategy: the journal pairs
    the id with the tag before the send (CL-70). A missing journal is an
    empty index; a venue id two rows tie to different strategies is CONFLICT
    and is held, never picked."""
    from adaptive_apex.runtime import order_event_log as oel

    index = JournalIndex()
    result = oel.read(str(path))
    index.unreadable_lines = len(result.corrupt_lines) + int(result.torn_tail)
    for row in result.rows:
        cid = row.get("client_order_id")
        if not cid:
            continue
        ident = _row_identity(row)
        if ident is None:
            continue
        have = index.get(str(cid))
        if have is None:
            index[str(cid)] = ident
        elif have is CONFLICT or ident is CONFLICT or have[0] != ident[0]:
            index[str(cid)] = CONFLICT
        elif have[1] is None or ident[1] is None:
            index[str(cid)] = (have[0], have[1] or ident[1])
        elif have[1] != ident[1]:
            index[str(cid)] = CONFLICT
    return index


def attribute_fill(fill: VenueFill, *,
                   journal: Optional[Mapping] = None) -> VenueFill:
    """Attribution through the contract — mechanical, never guessed.

    Parses the fill's echoed client order id via `contracts/order_tagging`.
    An AMOS1 tag attributes the fill and recovers the signal timestamp. ~~any
    other ref (or none) returns the fill unchanged, to be held.~~ *(Struck
    2026-11-12, CL-538: no venue echoes the tag — each carries the 32-hex id
    the runner sent — so this alone attributed nothing.)* A ref that is not a
    tag is looked up in `journal` (`read_journal_index`); a ref the journal
    does not carry, or ties to two strategies, returns the fill unchanged, to
    be held.
    """
    from dataclasses import replace as _replace

    from adaptive_apex.contracts.order_tagging import parse_client_order_id

    tag = parse_client_order_id(fill.client_order_ref)
    if tag is not None:
        return _replace(fill, strategy_id=tag.strategy_id,
                        signal_at_compact=tag.signal_at_compact)
    if journal is None or not fill.client_order_ref:
        return fill
    ident = journal.get(str(fill.client_order_ref))
    if ident is None or ident == CONFLICT:
        return fill
    return _replace(fill, strategy_id=ident[0], signal_at_compact=ident[1])


def delay_bars(*, signal_at_compact: str, executed_at_epoch: float,
               bar_seconds: float) -> Optional[float]:
    """Fill time minus signal time, in bars. None where it cannot be told.

    A NEGATIVE delay — a fill before its own signal — returns None with the
    strong smell it deserves left to the caller's logs: it means clock skew
    or a mis-tagged order, and reporting it as zero would hide either.
    """
    import calendar
    import time as _time

    if bar_seconds <= 0:
        raise VenueTelemetryMisuse(f"bar_seconds {bar_seconds} is not a bar")
    try:
        signal_epoch = calendar.timegm(
            _time.strptime(signal_at_compact, "%Y%m%dT%H%M%S"))
    except (TypeError, ValueError):
        return None
    delta = executed_at_epoch - signal_epoch
    if delta < 0:
        return None
    return delta / bar_seconds


def _f(value) -> Optional[float]:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------- telemetry conversion

def fill_to_telemetry_row(fill: VenueFill, *, telemetry_id: str,
                          bar_seconds: Optional[float] = None,
                          executed_at_epoch: Optional[float] = None) -> dict:
    """One ATTRIBUTED fill into one `kind: REAL` intake row.

    Refuses an unattributed fill: assigning a strategy by guesswork would be
    forward evidence manufactured at the seam. Unmeasurable fields are None,
    each for the reason the module docstring states per field.
    """
    if not fill.strategy_id:
        raise VenueTelemetryMisuse(
            f"fill {fill.fill_id} ({fill.venue} {fill.symbol}) has no "
            "strategy attribution. It belongs in the holding file, not the "
            "telemetry seam — a guessed attribution is manufactured evidence.")
    return {
        "telemetry_id": telemetry_id, "kind": "REAL",
        "date": fill.executed_at, "strategy_id": fill.strategy_id,
        "observed_cost_bps": fill.fee_bps,
        "observed_delay_bars": (
            delay_bars(signal_at_compact=fill.signal_at_compact,
                       executed_at_epoch=executed_at_epoch,
                       bar_seconds=bar_seconds)
            if (fill.signal_at_compact and bar_seconds
                and executed_at_epoch is not None) else None),
        "observed_parameter_drift_steps": None,
        "observed_regime_lag_bars": None,
        "observed_drawdown": None,          # the loop's accounting, not the venue's
        "regime_edge_faded": None,          # F50 / CL-1242: unmeasured, never "not faded"
        "running_score_fell": False,
        "source": (f"{fill.venue} fill {fill.fill_id}: {fill.side} "
                   f"{fill.quantity} {fill.symbol} @ {fill.price}, "
                   f"fee {fill.fee} ({fill.fee_bps and round(fill.fee_bps, 2)} bps)"),
    }


def held_status(fill: VenueFill) -> str:
    """Why `fill` is held, from what the fill itself carries (F79 / CL-1145).

    ~~"order tagging arrives with the deployment spec"~~ *(struck 2026-12-11,
    CL-1145: tagging and journal attribution were built by CL-538 on
    2026-11-13, so that reason no longer held.)* Two causes remain, and the
    row says which."""
    if not fill.client_order_ref:
        return ("HELD: no strategy attribution — the venue echoed no client "
                "order id, so no order of ours "
                "can be named; a guessed attribution would be manufactured evidence")
    return (f"HELD: no strategy attribution — the order journal did not "
            f"attribute client order ref "
            f"{fill.client_order_ref} at capture (not journaled, unreadable or "
            "CONFLICT); fill_capture.reattribute_held retries it every cycle")


def held_row_fill(row: Mapping) -> VenueFill:
    """A held row read back as the VenueFill it was written from (CL-1145).
    A row written before a field was kept reads that field as the VenueFill
    default it was written with (unit 1.0, no ref, no role)."""
    return VenueFill(
        venue=str(row.get("venue", "")), fill_id=str(row.get("fill_id", "")),
        symbol=str(row.get("symbol", "")), side=str(row.get("side", "")),
        executed_at=str(row.get("executed_at", "")),
        quantity=_f(row.get("quantity")), price=_f(row.get("price")),
        notional=_f(row.get("notional")), fee=_f(row.get("fee")),
        client_order_ref=(str(row["client_order_ref"])
                          if row.get("client_order_ref") else None),
        price_units_per_money_unit=_f(row.get("price_units_per_money_unit", 1.0)),
        maker=row.get("maker") if isinstance(row.get("maker"), bool) else None)


def hold_unattributed(path, fills: Sequence[VenueFill], *,
                      captured_on: str,
                      extra: Optional[Mapping[str, Mapping]] = None) -> int:
    """Unattributed fills into the holding file — evidence, not telemetry.

    Idempotent by (venue, fill_id). `extra` (F80 / CL-280) maps a fill_id to
    fields the venue stated beside the fill and VenueFill does not carry (a
    statement's `quote_ccy`, its `source`, its `time_basis`); they are added
    to that row and never override a field above.

    F79 (2026-12-11): the row keeps every field the fill carries, each written
    even when None, so an absent key means only "written before F79":
    `client_order_ref` (CL-1145: the key a later journal re-attributes by,
    `fill_capture.reattribute_held`), `price_units_per_money_unit` (CL-1350:
    units of `price` and `notional` per unit of the money `fee` is in; the
    venue book divides by it) and `maker` (CL-1351: the role the venue
    stated). `status` names why this fill is held (`held_status`).
    """
    p = Path(path)
    seen = set()
    if p.exists():
        from adaptive_apex.governance import jsonl_rows as _jr
        for row in _jr.rows(p):
            seen.add((row["venue"], row["fill_id"]))
    written = 0
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        for fill in fills:
            if fill.strategy_id or (fill.venue, fill.fill_id) in seen:
                continue
            row = {
                "venue": fill.venue, "fill_id": fill.fill_id,
                "symbol": fill.symbol, "side": fill.side,
                "executed_at": fill.executed_at, "quantity": fill.quantity,
                "price": fill.price, "notional": fill.notional,
                "fee": fill.fee, "fee_bps": fill.fee_bps,
                "price_units_per_money_unit": fill.price_units_per_money_unit,
                "client_order_ref": fill.client_order_ref,
                "maker": fill.maker,
                "captured_on": captured_on,
                "status": held_status(fill),
            }
            for k, v in dict((extra or {}).get(fill.fill_id) or {}).items():
                row.setdefault(k, v)
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()  # F98 / CL-336: one write call per record
            written += 1
    return written
