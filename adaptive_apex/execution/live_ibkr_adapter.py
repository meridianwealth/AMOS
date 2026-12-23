from __future__ import annotations

import math

from dataclasses import dataclass

from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter, IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import (
    IBKRStateProvider,
    IBKRStateConfig,
)
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.execution import order_session

# interval_minutes -> IBKR's own bar-size string, per its Web API docs
# (verified 2026-07-31, not yet exercised against a live gateway). Only the
# sizes actually needed anywhere in this codebase are mapped; an unmapped
# interval raises rather than silently guessing a nearest bar size.
_IBKR_BAR_SIZES = {
    1: "1min", 5: "5min", 15: "15min", 30: "30min",
    60: "1h", 240: "4h", 1440: "1d",
}


@dataclass
class IBKRBar:
    ts: float
    open: float
    high: float
    low: float
    close: float
    volume: float


# ---------------------------------------------------------------------------
# CL-228 (F63, 2026-10-15): the venue's order in the ESTATE's shape, with the
# venue's own execution time.
#
# THE GAP, NAMED (R3). `get_order_status` returned IBKR's raw status row, which
# by IBKR's own specification (IB REST API 2.41.0, `GET /iserver/account/order/
# status/{orderId}`) carries `cum_fill`, `average_price` and `order_time` — the
# SUBMISSION time, "in format YYMMDDhhmmss" — and NO execution time. The
# adapter had no `sync_order` / `poll_order`, so on IBKR the in-flight poll
# read nothing, nothing synced an order into the lifecycle, and no FILL row was
# ever written; had one been, `live_bot._journal_fill` would have stamped it at
# the submission (its `open_time` fallback) or not at all. Either way the IBKR
# leg of the bar-close-to-fill delay could never read FAST.
#
# WHERE THE EXECUTION TIME LIVES, per the same specification:
#   * `GET /iserver/account/trades` — one row per EXECUTION: `trade_time`
#     ("UTC date and time of the execution in format YYYYMMDD-hh:mm:ss"),
#     `trade_time_r` ("Unix timestamp of the execution time in milliseconds"),
#     `size`, `price`, `commission`, `order_id`, `order_ref` (the cOID). "Up
#     to a maximum of 7 days prior"; the current day when `days` is omitted.
#   * `GET /iserver/account/orders` — per order, `lastExecutionTime_r` ("Unix
#     timestamp of the last execution against the order"; the spec's example
#     pairs 240425160326 with 1714061006000, so the `_r` fields are ms and the
#     YYMMDDhhmmss ones are UTC).
#
# WHICH STAMP IS "THE FILL" — chosen a priori, then break-tested
# (`scripts/mc_cl228_ibkr_fill_time.py`): the LAST execution's time, the
# order's COMPLETION. The ratified rule asks whether a sub-hour cell's position
# can be ON in time, and a position is on only when its last slice lands; the
# first execution and Rule 605's share-weighted average (17 CFR 242.605, "the
# share-weighted average period from the time of order receipt to the time of
# order execution") are both EARLIER and so can only flatter FAST. Both are
# recorded beside it (`fill_time_first`, `fill_time_share_weighted`), never
# read as the fill. `close_time` is set only once the order is TERMINAL —
# while it still works, the completion is not yet known.
#
# WHAT IS NEVER DONE: `order_time` is never read as the fill. Its zone is not
# stated by the spec, so it is kept RAW (`order_time_raw`) and `open_time` is
# None — a venue time with an undocumented zone is a record, not an epoch.
# ~~`fee` is None here: the per-execution `commission` is carried raw on
# `executions` for CL-277 (cluster F79), which owns the venue's cost.~~
# *(Struck 2026-11-13, CL-277: the fee is read — see the block below.)*
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# CL-277 (F79-VENUE-FILL-FIELDS, 2026-11-13): the fill's COMMISSION, read.
#
# THE GAP, NAMED (R3). The adapter never summed a fill's commission, and both
# of T2's reads of a fill (`t2_live_run._await_fill` and the settlement
# re-read) call `get_order_status`, which normalised with NO executions — so
# every IBKR fill reached `exchange_rate_wire.live_costs` without a fee and
# was counted, never priced. Note: `research/R-CL277-ibkr-fill-commission.md`.
#
# THE UNIT TRAP. `realised_fill_cost` takes the fee in the unit the PRICE is
# in. IBKR prices an LSE line in pence and charges in pounds; the trades row
# states no currency for `commission` (IB REST API 2.41.0: "Commissions
# incurred by the execution", a bare string). Measured on the account's own
# what-ifs (`data/health/ibkr_cost_previews.jsonl`): the commission is stated
# in the LISTING currency (ISUS and SGLN in GBP, AMD.US in USD), and the price
# is 1/100 of that money on the LSE lines (price x quantity / amount = 99.7 to
# 99.8, the residual being ask against last) and 1/1 on AMD.US (1.001). So the
# fee is the summed commission times the listing's declared price units per
# unit of its money, and a listing with no declaration gets NO fee, with the
# reason — never an assumed 1, which would read an LSE fill 100x too cheap.
#
# WITHHELD, WITH THE REASON, whenever the commission cannot be read WHOLE:
# the order is not terminal (IBKR's tiered schedules charge a "Minimum per
# order", so the executions so far are not the order's fee); the executions
# read cover less than the filled quantity; any execution carries no number;
# any execution is not a stock (`sec_type` STK: the listing-currency reading
# was measured on stocks only — IBKR charges fx in USD, CL-330); the trades
# read failed or held none of this order's executions.
# ---------------------------------------------------------------------------

#: ~~`IBKR_PRICE_UNITS_PER_MONEY_UNIT`, declared here (bc732042)~~ — moved the
#: same day (CL-713) to `execution/cost_registry.PRICE_UNITS_PER_LISTING_UNIT`,
#: beside `LISTING_CURRENCY`, so the read-only venue telemetry can read the one
#: table without importing this order path. Its R1 basis travelled with it.
#: Read at call time: a module-level import would add seven modules to this
#: adapter's import closure.
def _price_units_per_money_unit(symbol):
    from adaptive_apex.execution.cost_registry import PRICE_UNITS_PER_LISTING_UNIT
    return PRICE_UNITS_PER_LISTING_UNIT.get(("ibkr", str(symbol or "")))
#: The security types whose commission currency was measured as the listing's.
_FEE_SEC_TYPES = frozenset({"STK"})
#: The trades read's look-back for a fee, in days: the spec's maximum ("up to
#: a maximum of 7 days prior"), so a fill settled on a later day than it
#: executed still finds its executions. Chosen a priori as the venue's bound.
TRADES_LOOKBACK_DAYS = 7


def _fill_fee(word: str, filled: float, symbol, execs: list, read: bool) -> dict:
    """`fee` (in the price's unit, as `realised_fill_cost` takes it), the
    venue's own sum `fee_money`, the scale between them, and `fee_why` when
    the fee is withheld. Pure."""
    out = {"fee": None, "fee_money": None, "fee_price_units_per_money_unit": None,
           "fee_basis": None, "fee_why": None}
    if word not in _TERMINAL_WORDS:
        out["fee_why"] = ("order not terminal: IBKR charges a minimum per ORDER, so the "
                          "executions so far are not its commission")
        return out
    if not read:
        out["fee_why"] = "the order's executions were not read, so its commission is unknown"
        return out
    if not execs:
        out["fee_why"] = "no executions of this order on the trades read"
        return out
    bad = [e for e in execs if str(e.get("sec_type") or "").upper() not in _FEE_SEC_TYPES]
    if bad:
        out["fee_why"] = (f"sec_type {bad[0].get('sec_type')!r}: the commission's currency is "
                          "measured for stocks (STK) only")
        return out
    nums = [_num(e.get("commission_raw")) for e in execs]
    if any(n is None for n in nums):
        out["fee_why"] = "an execution carries no commission number"
        return out
    covered = sum(e["size"] or 0.0 for e in execs)
    if abs(covered - filled) > 1e-9 * max(1.0, abs(filled)):
        out["fee_why"] = f"the executions read cover {covered:g} of {filled:g} filled"
        return out
    out["fee_money"] = sum(nums)
    scale = _price_units_per_money_unit(symbol)
    if scale is None:
        out["fee_why"] = (f"the price unit of {symbol!r} against the money its commission is "
                          "charged in is not declared (cost_registry.PRICE_UNITS_PER_LISTING_UNIT)")
        return out
    out["fee"] = out["fee_money"] * scale
    out["fee_price_units_per_money_unit"] = scale
    out["fee_basis"] = ("the executions' summed commission, in the listing currency, times "
                        "the listing's price units per unit of that currency")
    return out

#: IBKR's order-status words (IB REST API 2.41.0 "Order Status Value"), lower-
#: cased, to the estate's. An unmapped word reads UNKNOWN, never a guess.
IBKR_STATUS_WORDS = {
    "filled": "FILLED",
    "cancelled": "CANCELLED", "canceled": "CANCELLED", "apicancelled": "CANCELLED",
    "inactive": "INACTIVE", "rejected": "REJECTED",
    "submitted": "OPEN", "presubmitted": "OPEN",
    "pendingsubmit": "PENDING", "pendingcancel": "PENDING_CANCEL",
}
#: Statuses after which the completion time can be read (the order will not
#: trade again). Mirrors `TERMINAL_ORDER_STATUSES` on the adapter, in the
#: estate's words.
_TERMINAL_WORDS = frozenset({"FILLED", "CANCELLED", "INACTIVE", "REJECTED"})
#: The `_r` fields are epoch MILLISECONDS; a value this large cannot be seconds
#: (1e11 s is the year 5138). Shared with `live_bot._epoch`'s rule.
_MS_FLOOR = 1e11


def _num(v):
    """A venue number — often a string, sometimes with thousands commas."""
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _epoch_s(v):
    """A venue `_r` stamp as epoch SECONDS (ms divided by 1000), or None."""
    x = _num(v)
    if x is None:
        return None
    return x / 1000.0 if x > _MS_FLOOR else x


def _side(v) -> str | None:
    s = str(v or "").strip().lower()
    return {"b": "buy", "buy": "buy", "bot": "buy", "s": "sell", "sell": "sell",
            "sld": "sell"}.get(s, s or None)


def _acknowledged_order(resp) -> tuple:
    """The acknowledgement and its venue order id, from a confirmation-resolved
    place-order answer (F268 / CL-1254). It never returns without an id.

    The id is read under `order_id` or `orderId`. These are the two keys
    `_resolve_order_confirmations` already treats as an answer. A bare `id`
    is a confirmation QUESTION's reply id in that resolver, never an order's
    id, so it is not read as one. A list's first item is the acknowledgement,
    as before.

    An answer with no id is not an acknowledgement. Before CL-1254 it was
    booked as `order_id` 'UNKNOWN', `status` 'SUBMITTED', so an error body
    read as a working order under an id nobody can query. It now raises a
    typed SUBMIT `VenueError` that says the order MAY exist (`order_may_exist`).
    An `error` text is UNCLASSIFIED: IBKR's place-order error vocabulary is
    unread (the Client Portal page is HTTP 403, research/R-F268-ibkr-idless-
    answer.md), so it is recorded by its string and never read as a refusal.
    Any other id-less body is AMBIGUOUS. Both senders send either one to their
    client-id lookup, never to SUBMIT_REFUSED: the bar loop (CL-1189) and T2
    (CL-536).
    """
    from adaptive_apex.execution.venue_errors import SUBMIT, VenueError
    from adaptive_apex.runtime.order_rejection import RejectionClass

    items = resp if isinstance(resp, list) else [resp]
    first = items[0] if items and isinstance(items[0], dict) else {}
    oid = first.get("order_id")
    if oid in (None, ""):
        oid = first.get("orderId")
    if oid not in (None, "") and str(oid).strip():
        return first, str(oid)
    error = first.get("error") if isinstance(first, dict) else None
    if error not in (None, ""):
        raise VenueError(venue="ibkr", operation=SUBMIT, codes=(str(error)[:200],),
                         rejection_class=RejectionClass.UNCLASSIFIED,
                         detail="the place-order answer carries an error and no order id; "
                                "the order may exist: look it up by client id")
    raise VenueError(venue="ibkr", operation=SUBMIT, codes=("NO_ORDER_ID",),
                     rejection_class=RejectionClass.AMBIGUOUS,
                     detail=f"the place-order answer carries no order id: {str(resp)[:160]}; "
                            "the order may exist: look it up by client id")


def normalize_ibkr_order(order_id: str, row: dict, executions) -> dict:
    """One IBKR order in the estate's status shape (`live_kraken_adapter.
    _normalize_order`'s keys), from EITHER documented row shape — the
    single-order status (`cum_fill`, `total_size`, `average_price`) or the
    orders-list row (`filledQuantity`, `totalSize`, `avgPrice`) — plus the
    order's own rows of `/iserver/account/trades`.

    `executions` is the trades answer as returned (a list), or anything else
    (a failed read, a dict error body), which is NO executions. Rows of other
    orders are not this order's. Every raw key of `row` is kept.
    """
    raw_word = str(row.get("order_status") or row.get("status") or "").strip()
    word = IBKR_STATUS_WORDS.get(raw_word.lower(), "UNKNOWN" if raw_word else "UNKNOWN")
    filled = _num(row.get("cum_fill") if "cum_fill" in row else row.get("filledQuantity")) or 0.0
    total = _num(row.get("total_size") if "total_size" in row else row.get("totalSize"))
    remaining = _num(row.get("size") if "size" in row and "cum_fill" in row
                     else row.get("remainingQuantity"))
    if remaining is None and total is not None:
        remaining = max(total - filled, 0.0)
    avg = _num(row.get("average_price") if "average_price" in row else row.get("avgPrice")) or 0.0

    execs = []
    if isinstance(executions, list):
        for e in executions:
            if not isinstance(e, dict):
                continue
            if str(e.get("order_id") or e.get("orderId") or "") != str(order_id):
                continue
            execs.append({
                "execution_id": e.get("execution_id"),
                "timestamp": _epoch_s(e.get("trade_time_r")),       # seconds, or None
                "trade_time": e.get("trade_time"),                   # the UTC string, raw
                "size": _num(e.get("size")),
                "price": _num(e.get("price")),
                "commission_raw": e.get("commission"),               # CL-277 reads this
                "sec_type": e.get("sec_type"),
                "symbol": e.get("symbol"),
                "order_ref": e.get("order_ref"),
                "exchange": e.get("exchange"),
                "side": _side(e.get("side")),
            })
    timed = [e for e in execs if e["timestamp"] is not None]
    first = min((e["timestamp"] for e in timed), default=None)
    last = max((e["timestamp"] for e in timed), default=None)
    weighted = None
    sized = [e for e in timed if e["size"]]
    if sized and sum(e["size"] for e in sized) > 0:
        weighted = sum(e["size"] * e["timestamp"] for e in sized) / sum(e["size"] for e in sized)
    last_r = _epoch_s(row.get("lastExecutionTime_r"))

    close_time, basis, why = None, "absent", None
    if word not in _TERMINAL_WORDS:
        why = "order not terminal: the completion is not yet known"
    elif last is not None:
        close_time, basis = last, "last_execution"
    elif last_r is not None:
        close_time, basis = last_r, "last_execution_time_r"
    elif execs:
        why = "executions carry no trade_time_r"
    else:
        why = "no executions on record for this order"

    symbol = row.get("symbol") or row.get("ticker") or next(
        (e["symbol"] for e in execs if e.get("symbol")), None)
    out = dict(row)
    out.update({
        "order_id": str(order_id),
        "broker": "ibkr",
        "status": word,
        "raw_status": raw_word.lower(),
        "requested_quantity": total if total is not None else filled,
        "filled_quantity": filled,
        "remaining_quantity": remaining if remaining is not None else 0.0,
        "avg_fill_price": avg,
        "notional_cost": (filled * avg) if filled and avg else 0.0,
        # ~~"fee": None, "fee_why": "... CL-277 (F79) owns the cost"~~ (CL-277, 2026-11-13)
        **_fill_fee(word, filled, symbol, execs, isinstance(executions, list)),
        "open_time": None,
        "order_time_raw": row.get("order_time"),
        "close_time": close_time,
        "fill_time_basis": basis,
        "fill_time_why": why,
        "fill_time_first": first,
        "fill_time_share_weighted": weighted,
        "last_execution_time": last if last is not None else last_r,
        "executions": execs,
        "symbol": symbol,
        "side": _side(row.get("side")),
        "order_type": row.get("order_type") or row.get("orderType") or row.get("origOrderType"),
        "client_order_id": row.get("order_ref") or row.get("cOID"),
        "raw": row,
    })
    return out


class LiveIBKRAdapter(LiveAdapterBase):
    """
    Normalized live wrapper around the existing IBKR market + state pieces.

    Note:
    This is only as complete as the underlying IBKRStateProvider implementation.
    If positions/orders/account methods are still TODO underneath, those gaps
    will still remain here.
    """

    def __init__(
        self,
        market_cfg: IBKRConfig,
        state_cfg: IBKRStateConfig,
        symbol_to_conid: dict[str, str] | None = None,
    ):
        self.market = IBKRAdapter(market_cfg)
        self.state = IBKRStateProvider(state_cfg)
        self.symbol_to_conid = symbol_to_conid or {}

    def connect(self) -> None:
        self.market.tickle()
        if not self.market.is_authenticated():
            raise RuntimeError("IBKR not authenticated")

    def keepalive(self, force: bool = False) -> bool:
        """Keep the IBKR session alive; returns whether it actually tickled.

        The iserver session lapses when idle, and `connect()`'s single
        tickle does not hold it open (STRATEGY_HISTORY.md §32). Call this
        inside any loop that waits — fill polling especially, where a lapse
        between a filled buy and its liquidating sell would strand a real
        position. Cheap when the interval has not elapsed.
        """
        return self.market.keepalive(force=force)

    def is_session_live(self) -> bool:
        """Cheap, non-mutating truth check: is the trading session actually
        authenticated right now? `keepalive()` keeps a live session alive;
        it cannot resurrect a dead one, and this distinguishes the two."""
        return self.market.is_authenticated()

    def get_latest_market_event(self, symbol: str) -> dict:
        conid = self.symbol_to_conid.get(symbol)
        if not conid:
            raise ValueError(f"No IBKR conid configured for symbol={symbol}")

        event = self.market.get_market_event(symbol=symbol, conid=conid)
        quote = event.get("quote", {})
        last = quote.get("last")

        # 2026-09-17 (addendum 291): bid/ask at the TOP LEVEL, which is the
        # contract execution_probe._quote reads — before this they lived only
        # under raw_event.quote and the SGLN dry run refused with
        # NO_TWO_SIDED_QUOTE against a live two-sided book. quote_mode is
        # IBKR field 6509 ("R" real-time, "D" delayed...), so a record can
        # say what its reference quote was.
        raw = event.get("raw_snapshot") or {}
        return {
            "ts": event["ts"],
            "symbol": symbol,
            "venue": "ibkr",
            "liquidity_role": "taker",
            "bid": quote.get("bid"),
            "ask": quote.get("ask"),
            "quote_mode": raw.get("6509"),
            "close": last,
            "close_4h": last,
            # F268 / CL-1332: a spread the connector could not compute (one side
            # or both missing) stays None, never a 0.0 read as a free quote
            "spread_bps": (float(event["spread_bps"])
                           if event.get("spread_bps") is not None else None),
            "slippage_bps": 5.0,
            "fees_bps": 5.0,
            "raw_event": event,
        }

    def get_account_snapshot(self) -> dict:
        state = self.state.get_broker_state()
        return state.get("account", {})

    def get_open_positions(self) -> list[dict]:
        state = self.state.get_broker_state()
        return state.get("positions", [])

    def submit_order(self, order_request: dict) -> dict:
        # F286 / CL-1357: this adapter checked no quantity at all. The last
        # order boundary refuses a size that is not a finite positive number,
        # before anything else is read or sent.
        try:
            _qty = float(order_request.get("quantity"))
        except (TypeError, ValueError):
            _qty = float("nan")
        if not math.isfinite(_qty) or _qty <= 0.0:
            raise ValueError(f"IBKR order quantity {order_request.get('quantity')!r} "
                             "is not a finite positive number; nothing was sent")
        account_id = self.state.cfg.account_id
        if not account_id:
            raise ValueError("IBKR account_id is required for order submission")

        # 2026-09-17 (addendum 291): the probe submits by SYMBOL, as every
        # caller of this adapter does; resolve it through the same map the
        # quote path uses. Before this, a probe leg raised here and never
        # reached IBKR (safe, and useless).
        conid = order_request.get("conid") or self.symbol_to_conid.get(
            str(order_request.get("symbol", "")))
        if not conid:
            raise ValueError("IBKR order_request requires conid (or a symbol "
                             "present in symbol_to_conid)")

        # CL-479: the time in force is the order SESSION's
        # (`execution/order_session`). An unknown value is refused here rather
        # than left for the venue to read, and a market-on-open (OPG) order is
        # sent only when the CONTRACT's own rules list OPG for MARKET — an OTC
        # line, or an exchange with no opening cross, has none.
        tif = order_request.get("tif", "DAY")
        if tif not in order_session.IBKR_TIFS:
            raise ValueError(f"IBKR order tif {tif!r} is not one IBKR accepts "
                             f"({sorted(order_session.IBKR_TIFS)})")
        if tif == "OPG":
            try:
                rules = self.market.contract_info_and_rules(str(conid))
            except Exception as exc:  # noqa: BLE001 — unread rules refuse
                raise ValueError(f"market-on-open refused: the contract's rules "
                                 f"could not be read ({type(exc).__name__})") from exc
            tif_types = rules.get("tifTypes") if isinstance(rules, dict) else None
            if order_session.opg_permitted(tif_types) is not True:
                raise ValueError(f"market-on-open refused: contract {conid} tifTypes "
                                 f"{tif_types!r} do not allow OPG for MARKET")
        payload = {
            "orders": [
                {
                    "conid": int(conid),
                    "orderType": order_request.get("order_type", "MKT"),
                    "side": order_request["side"],
                    "quantity": order_request["quantity"],
                    "tif": tif,
                }
            ]
        }
        # F28 / CL-1085 (R-CL1085-1 G, ledger addendum 1911): the protective stop is IBKR's
        # `STP` (market on trigger), its trigger price in `price`, resting GTC. IBKR's trigger
        # method is NOT sent: its default (Last for a simulated stock stop, single bid/ask for
        # forex) is the ruling. Refused here, before anything is sent, unless it is a SELL with
        # a positive finite level.
        if str(order_request.get("order_type", "")).upper() == "STOP":
            try:
                level = float(order_request.get("stop_price"))
            except (TypeError, ValueError):
                level = float("nan")
            if not math.isfinite(level) or level <= 0:
                raise ValueError(f"an IBKR STOP needs a positive finite stop_price, got "
                                 f"{order_request.get('stop_price')!r}; nothing was sent")
            if str(order_request.get("side", "")).upper() != "SELL":
                raise ValueError("an IBKR STOP is the protective SELL of a held position; "
                                 "nothing was sent")
            if tif != "GTC":
                raise ValueError("a protective STOP rests until cancelled: tif GTC; nothing was sent")
            payload["orders"][0]["orderType"] = "STP"
            payload["orders"][0]["price"] = level
        elif order_request.get("stop_price") is not None:
            raise ValueError("stop_price holds for a STOP order only; nothing was sent")
        # F135 / CL-536: the venue's client order id, so an order whose answer
        # was lost can be looked up (`find_order_by_client_id`). IBKR: "must be
        # unique for a 24 hour span ... no longer than 64 characters" (IB REST
        # API 2.41.0, `singleOrderSubmissionRequest.cOID`); the estate's id is
        # 32 hex characters and digests the send time. Absent, nothing is sent.
        if order_request.get("client_order_id"):
            cid = str(order_request["client_order_id"])
            if len(cid) > 64:
                raise ValueError(f"IBKR cOID {cid!r} exceeds 64 characters")
            payload["orders"][0]["cOID"] = cid

        resp = self.market.place_order(account_id=account_id, order=payload)
        resp = self._resolve_order_confirmations(resp)
        first, order_id = _acknowledged_order(resp)
        out = {
            "order_id": order_id,
            "status": str(first.get("order_status") or first.get("status") or "SUBMITTED"),
            "submitted_ts": str(order_request.get("submitted_ts", "")),
            "filled": False,
            "avg_fill_price": None,
            "fill_ts": "",
            "session": order_request.get("session"),
            "raw": resp,
        }
        # 2026-09-17 (addendum 291): the probe's contract is `filled` +
        # `avg_fill_price`. Before this, submit returned only an id and a
        # status word, so a FILLED buy read as "did not fill" and the probe
        # would have stopped with a real position open and no sell. Poll the
        # order's own status for a bounded time; a MKT order in a live book
        # fills in seconds, and an unfilled one is reported as such - never
        # assumed either way.
        # Opt-in: only a caller that asked (the probe) waits; every other
        # caller keeps the immediate acknowledgement it was built against.
        # CL-1254: `order_id` is always the venue's own here; an id-less answer raised above.
        if order_request.get("await_fill"):
            out.update(self._await_fill(order_id, wait_s=float(
                order_request.get("fill_wait_s", 20.0))))
        return out

    def _await_fill(self, order_id: str, wait_s: float = 20.0) -> dict:
        """Poll GET /iserver/account/order/status/{id}, falling back to the
        account's order list, until the order reports Filled or the wait
        elapses. Prices come back as strings in the listing's quote unit
        (GBX for LSE), which is what the probe expects."""
        import time as _time
        deadline = _time.time() + wait_s
        last: dict = {}
        while True:
            row = self._order_status_row(order_id)
            if row:
                last = row
                status = str(row.get("order_status") or row.get("status") or "")
                px = (row.get("average_price") or row.get("avgPrice")
                      or row.get("avg_price"))
                try:
                    px = float(str(px).replace(",", "")) if px not in (None, "") else None
                except ValueError:
                    px = None
                if status.lower() == "filled" and px:
                    return {"filled": True, "avg_fill_price": px, "status": status,
                            "fill_ts": str(row.get("last_execution_time_r")
                                           or row.get("lastExecutionTime_r")
                                           or row.get("lastExecutionTime") or "")}
                if status.lower() in ("cancelled", "inactive", "rejected"):
                    return {"filled": False, "avg_fill_price": None, "status": status}
            if _time.time() >= deadline:
                return {"filled": False, "avg_fill_price": None,
                        "status": str(last.get("order_status") or last.get("status")
                                      or "UNFILLED_AFTER_WAIT")}
            _time.sleep(1.0)

    def _lookup_order(self, order_id: str) -> tuple:
        """`(row, outcome)` where outcome is `found`, `absent` or
        `lookup_failed: <reason>`.

        `Y01 CP-ORDSTATUS` (2026-10-01, addendum 473). **The three states the
        row names are only distinguishable if the failure is not thrown away**,
        and `_order_status_row` used to throw it away: a bare
        `except Exception: pass` made a timed-out request return `{}`, the
        same value as a successful request that found nothing. Nothing
        downstream could recover that, which is why `get_order_status` could
        not tell never-existed from lookup-failed however it was written.

        A 404 is the venue ANSWERING — it is `absent`, not a failure. Any other
        non-200, and any exception, is `lookup_failed` and carries its reason.
        """
        sess = self.state.s
        try:
            r = sess.get(
                self.state._url(f"/v1/api/iserver/account/order/status/{order_id}"),
                timeout=self.state.cfg.timeout_s)
        except Exception as exc:                  # noqa: BLE001 — reported, not swallowed
            return {}, f"lookup_failed: {type(exc).__name__}: {str(exc)[:120]}"
        if r.status_code == 200:
            try:
                j = r.json()
            except Exception as exc:              # noqa: BLE001
                return {}, f"lookup_failed: unparseable body: {type(exc).__name__}"
            if isinstance(j, dict) and j:
                return j, "found"
        elif r.status_code != 404:
            return {}, f"lookup_failed: HTTP {r.status_code}"

        try:
            open_orders = self.list_open_orders()
        except Exception as exc:                  # noqa: BLE001
            return {}, (f"lookup_failed: open-order list unavailable: "
                        f"{type(exc).__name__}")
        for o in open_orders:
            oid = str(o.get("orderId") or o.get("order_id") or o.get("id") or "")
            if oid == str(order_id):
                return o, "found"
        return {}, "absent"

    def _order_status_row(self, order_id: str) -> dict:
        """The row alone, empty when it cannot be had.

        Kept EXACTLY as it behaved before `Y01`: `_await_fill` polls this in a
        loop and must keep polling through a transient failure, so collapsing
        `absent` and `lookup_failed` to `{}` is correct HERE and wrong in
        `get_order_status`. The distinction lives in `_lookup_order`.
        """
        row, _outcome = self._lookup_order(order_id)
        return row

    def _resolve_order_confirmations(self, resp, max_replies: int = 5):
        """IBKR's place-order response can come back as one or more
        confirmation questions (each item carrying `id`/`message` rather
        than `order_id`) instead of an immediate acknowledgement - e.g. a
        first-time order or a risk/size warning. Each must be answered via
        `/iserver/reply/{id}` before the order is actually working. Not
        handling this silently stalls every real order behind an
        unconfirmed question; bounded (max_replies) so a malformed loop of
        questions cannot hang here indefinitely.
        """
        items = resp if isinstance(resp, list) else [resp]
        for _ in range(max_replies):
            pending = [item for item in items
                       if isinstance(item, dict) and item.get("id") and "order_id" not in item
                       and "orderId" not in item]
            if not pending:
                return items
            for item in pending:
                items = self.market.reply(reply_id=str(item["id"]), confirmed=True)
                if not isinstance(items, list):
                    items = [items]
        raise RuntimeError(
            f"IBKR order confirmation did not resolve after {max_replies} replies - "
            "possible malformed or unbounded confirmation loop"
        )

    def get_ohlc_bars(self, symbol: str, interval_minutes: int) -> list:
        conid = self.symbol_to_conid.get(symbol)
        if not conid:
            raise ValueError(f"No IBKR conid configured for symbol={symbol}")

        bar_size = _IBKR_BAR_SIZES.get(interval_minutes)
        if bar_size is None:
            raise ValueError(
                f"Unsupported interval_minutes={interval_minutes} for IBKR - "
                f"no mapped bar size (supported: {sorted(_IBKR_BAR_SIZES)})"
            )

        payload = self.market.history(conid=conid, bar=bar_size)
        rows = payload.get("data") if isinstance(payload, dict) else None
        if not rows:
            raise RuntimeError(f"IBKR history returned no rows for {symbol}")

        bars = []
        for row in rows:
            bars.append(IBKRBar(
                ts=float(row["t"]),
                open=float(row["o"]),
                high=float(row["h"]),
                low=float(row["l"]),
                close=float(row["c"]),
                volume=float(row["v"]),
            ))
        return bars

    def smoke_test(self) -> None:
        """Cheap connectivity+auth check - the same tickle/auth-status calls
        `connect()` makes, exposed as its own method so it can be run before
        a real backtest/order without the side effect of a full connect
        (mirrors EodhdAdapter.smoke_test's role)."""
        self.market.tickle()
        if not self.market.is_authenticated():
            raise RuntimeError("IBKR not authenticated")

    #: Statuses after which an IBKR order will never trade again. Lower-cased
    #: at the comparison because the venue is not consistent about case.
    TERMINAL_ORDER_STATUSES = frozenset({
        "filled", "cancelled", "apicancelled", "inactive", "rejected",
    })

    def get_order_status(self, order_id: str) -> dict:
        """`Y01 CP-ORDSTATUS` (2026-10-01, addendum 473) — THREE
        DISTINGUISHABLE STATES, where there was one.

        ~~Searched `list_open_orders()` only, so a FILLED or CANCELLED order
        could never be found and always returned UNKNOWN.~~

        `lifecycle` is the field to branch on, and it answers the question a
        caller actually has — should I retry?

              live           the venue holds it and it may still trade
              terminal       it will never trade again; `status` says which
              never_existed  the venue ANSWERED and has no such order
              lookup_failed  the question could not be asked; `reason` says why

        **`never_existed` and `lookup_failed` are the pair that used to be the
        same value**, and they call for opposite actions: the first means stop
        and look upstream, the second means ask again. `status` keeps the old
        string shape for any caller reading it, and is `NOT_FOUND` or
        `LOOKUP_FAILED` rather than `UNKNOWN` so a stale consumer fails loudly
        instead of silently treating a terminal order as missing.
        """
        row, outcome = self._lookup_order(order_id)
        if outcome == "found":
            status = str(row.get("order_status") or row.get("status") or "").strip()
            # CL-228 (2026-10-15): the estate's quantity fields ADDED, from
            # the same one read — so T2's `_await_fill` can see an IBKR fill
            # (`filled_quantity`, `avg_fill_price`) — while Y01's own shape
            # stays: `status` is the venue's word, `lifecycle` the branch.
            # No trades read here (`sync_order` makes it), so `close_time`
            # is None and says so.
            out = normalize_ibkr_order(str(order_id), row, None)
            # CL-277 (2026-11-13): a TERMINAL order with a fill also reads its
            # executions — ONE trades read, over the venue's 7-day bound — so
            # T2's two fill reads carry the commission. A poll of an order not
            # yet done stays the one read above. A failed trades read leaves
            # the fee withheld with the venue's answer as its reason.
            if out["status"] in _TERMINAL_WORDS and out["filled_quantity"] > 0:
                execs, exec_outcome = self.fill_executions(str(order_id), days=TRADES_LOOKBACK_DAYS)
                if exec_outcome == "found":
                    out = normalize_ibkr_order(str(order_id), row, execs)
                else:
                    out["fee_why"] = f"executions not read: {exec_outcome}"
            out["status"] = status or "UNKNOWN"
            out["lifecycle"] = (
                "terminal" if status.lower() in self.TERMINAL_ORDER_STATUSES
                else "live" if status else "unknown")
            return out
        if outcome == "absent":
            return {"order_id": str(order_id), "status": "NOT_FOUND",
                    "lifecycle": "never_existed",
                    "reason": "the venue answered and holds no such order"}
        return {"order_id": str(order_id), "status": "LOOKUP_FAILED",
                "lifecycle": "lookup_failed", "reason": outcome}

    # ------------------------------------------------- CL-228 (F63, 2026-10-15)

    def fill_executions(self, order_id: str, days: int | None = None) -> tuple:
        """`(rows, outcome)`: this order's rows of `GET /iserver/account/
        trades` (the current day's executions — the ones a fill in flight can
        have), or `[]` with `lookup_failed: <reason>`. A failed read is never
        an empty list of executions: the caller records the fill UNTIMED with
        the reason, not as having no executions.

        `days` (CL-277): the spec's "number of prior days prior to include in
        response, up to a maximum of 7"; None asks for the current day only,
        as before."""
        sess = self.state.s
        path = "/v1/api/iserver/account/trades"
        if days is not None:
            path += f"?days={int(days)}"
        try:
            r = sess.get(self.state._url(path),
                         timeout=self.state.cfg.timeout_s)
        except Exception as exc:                  # noqa: BLE001 — reported, not swallowed
            return [], f"lookup_failed: {type(exc).__name__}: {str(exc)[:120]}"
        if r.status_code != 200:
            return [], f"lookup_failed: HTTP {r.status_code}"
        try:
            j = r.json()
        except Exception as exc:                  # noqa: BLE001
            return [], f"lookup_failed: unparseable body: {type(exc).__name__}"
        if not isinstance(j, list):
            return [], "lookup_failed: trades body is not a list"
        return [e for e in j if isinstance(e, dict)
                and str(e.get("order_id") or e.get("orderId") or "") == str(order_id)], "found"

    def sync_order(self, order_id: str) -> dict:
        """The estate's sync shape (`live_kraken_adapter.sync_order`): the
        order's status normalised by `normalize_ibkr_order`, with its
        executions, in ONE status read plus ONE trades read. A status that
        could not be had is returned WITHOUT quantity fields, which
        `inflight_poll.is_answer` reads as not an answer — the next tick asks
        again. The fill's time is the venue's own, in seconds, or absent."""
        row, outcome = self._lookup_order(order_id)
        if outcome != "found":
            st = ({"order_id": str(order_id), "status": "NOT_FOUND", "lifecycle": "never_existed",
                   "reason": "the venue answered and holds no such order"}
                  if outcome == "absent" else
                  {"order_id": str(order_id), "status": "LOOKUP_FAILED",
                   "lifecycle": "lookup_failed", "reason": outcome})
            return {"order_id": str(order_id), "broker": "ibkr", "status": st, "fills": []}
        execs, exec_outcome = self.fill_executions(order_id)
        st = normalize_ibkr_order(str(order_id), row, execs if exec_outcome == "found" else None)
        if exec_outcome != "found":
            st["fill_time_why"] = f"executions not read: {exec_outcome}"
        st["lifecycle"] = ("terminal" if st["status"] in _TERMINAL_WORDS
                           else "live" if st["raw_status"] else "unknown")
        fills = [{"order_id": str(order_id), "broker": "ibkr", "symbol": st.get("symbol"),
                  "side": e["side"] or st.get("side"), "quantity": e["size"], "price": e["price"],
                  "timestamp": e["timestamp"], "execution_id": e["execution_id"],
                  "commission_raw": e["commission_raw"], "raw": e}
                 for e in st["executions"]]
        return {"order_id": str(order_id), "broker": "ibkr", "status": st, "fills": fills}

    def find_order_by_client_id(self, client_order_id: str,
                                symbol: str | None = None) -> dict | None:
        """F135 / CL-536: the venue's answer to "does an order with this cOID
        exist?", in the estate's status shape, or None when the venue answered
        and holds none.

        IBKR offers no lookup by cOID, so two reads are joined:

          * the account's EXECUTIONS over the venue's maximum of 7 days
            (`/iserver/account/trades`, whose `order_ref` is "the client-
            provided customer order identifier. Specified via cOID") — every
            order that traded at all;
          * the SESSION'S ORDERS (`/iserver/account/orders`: "currently
            working, or were filled/cancelled in the current brokerage
            session") — an order that rests unfilled.

        **The orders list is not documented to carry the reference** (the
        2.41.0 schema lists no `order_ref` on it; IBKR's v1.0 page is quoted
        as carrying it). So a session order of the same instrument that
        carries neither `order_ref` nor `cOID` might be ours and raises
        `LookupUndecidable`, never None: could not tell is not absent. With
        no instrument given, every unreferenced order is such a row.

        A failed read RAISES (the caller reads it as a failed lookup)."""
        from adaptive_apex.runtime.t2_unknown_orders import LookupUndecidable
        cid = str(client_order_id)
        execs = self.state.fills_recent(days=7) or []
        hits = [e for e in execs if isinstance(e, dict)
                and str(e.get("order_ref") or "") == cid]
        if hits:
            oid = str(hits[0].get("order_id") or hits[0].get("orderId") or "")
            row, outcome = self._lookup_order(oid)
            if outcome != "found":
                # The status row is gone (an earlier brokerage session): the
                # executions are the venue's record of what traded. The order
                # may have traded more than these show, so its word is not
                # FILLED; the fill it carries is the executions' own.
                row = {"order_ref": cid}
            st = normalize_ibkr_order(oid, row, execs)
            if outcome != "found" and st["executions"]:
                size = sum(e["size"] or 0.0 for e in st["executions"])
                notional = sum((e["size"] or 0.0) * (e["price"] or 0.0)
                               for e in st["executions"])
                st["filled_quantity"] = size
                st["avg_fill_price"] = (notional / size) if size else 0.0
                st["status_why"] = (f"status row unavailable ({outcome}); filled "
                                    "quantity read from the executions")
            st["client_order_id"] = cid
            return st
        orders = self.state._orders() or []
        conid = self.symbol_to_conid.get(str(symbol)) if symbol is not None else None
        unreferenced = []
        for o in orders:
            if not isinstance(o, dict):
                continue
            ref = o.get("order_ref", o.get("cOID"))
            if ref is not None and str(ref) == cid:
                oid = str(o.get("orderId") or o.get("order_id") or "")
                st = normalize_ibkr_order(oid, o, execs)
                st["client_order_id"] = cid
                return st
            if ref is None and (conid is None or str(o.get("conid")) == str(conid)):
                unreferenced.append(str(o.get("orderId") or o.get("order_id") or "?"))
        if unreferenced:
            raise LookupUndecidable(
                f"{len(unreferenced)} session order(s) of this instrument carry no "
                f"client reference ({', '.join(unreferenced[:5])}), so cOID {cid} "
                "cannot be ruled out")
        return None

    def poll_order(self, order_id: str) -> dict:
        """The in-flight poll's read (`runtime/inflight_poll.py`). Two GETs a
        poll; IBKR models no call counter here, so the poller's own
        NO_COUNTER_POLLS_PER_TICK (one order a tick) is the bound."""
        return self.sync_order(order_id)

    def cancel_order(self, order_id: str) -> dict:
        return self.state.cancel_order(str(order_id))

    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        state = self.state.get_broker_state()
        orders = state.get("orders", [])
        if symbol is None:
            return orders
        return [o for o in orders if str(o.get("symbol")) == str(symbol)]