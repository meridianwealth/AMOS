"""The Kraken spot adapter — REST, and since 2026-10-07 a FULL venue contract.

F23 (CL-67, CL-71, CL-73; research `research/R-F23-testing-engine-log.md`):
until this date the class was a plain object with no base, so the four methods
`LiveAdapterBase` already declared — `get_open_positions`, `list_open_orders`,
`cancel_order`, `get_account_snapshot` — did not exist on the one venue the
config names. `LiveBot.reconcile()` raised AttributeError inside its `try` and
returned RECONCILE_FAILED on EVERY call, so a submit exception on Kraken
latched the bot until restart (CL-67's latch was permanent here, not "until
the next reconcile" as its row reads). `cancel_orders_for_suspended` found no
`cancel_order` and marked orders CANCELLED locally while they stayed live
(CL-71).

What changed, each against Kraken's own documentation (grade A for claims
about Kraken's behaviour, docs.kraken.com read 2026-10-07):
* inherits `LiveAdapterBase`; a broker adapter that omits a method now fails
  at CONSTRUCTION (`live_factory`), never at its first reconcile;
* every venue answer is a typed `VenueError` (`execution/venue_errors.py`)
  classed by operation, and transport failures are named, not bare;
* nonces come from one process-wide locked counter (Kraken: "use a counter
  with a mutex, not the system clock");
* AddOrder sends `cl_ord_id` (a 32-hex short UUID — an AMOS1 tag is longer
  than the 18-character free-text limit) and, when the caller supplies one, a
  `deadline` ("after which the matching engine should reject the new order
  request", min now+2 s, max now+60 s) — so an order whose answer was lost is
  PROVABLY dead once the deadline passes and a lookup finds nothing;
* `find_order_by_client_id` asks OpenOrders and ClosedOrders filtered by
  `cl_ord_id` ("Restrict results to given client order id");
* balances (`BalanceEx` with `hold_trade`, `Balance` as fallback), open
  orders, cancel by txid, `SystemStatus`, server `Time`, `CancelAllOrdersAfter`
  and the pair's own `ordermin` as the dust floor.

Spot holds ASSETS, not positions: a "position" here is the base-asset balance
of a configured symbol, reported once per base asset (two pairs on one base
share one balance — stated, not split).
"""
from __future__ import annotations

import math

import time
from adaptive_apex.contracts import origin_time as _origin
import hmac
import hashlib
import base64
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timezone

import requests

from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.execution.venue_call_counter import is_rate_limited
from adaptive_apex.execution.venue_errors import (
    CANCEL, READ, SUBMIT, TRANSPORT_CONNECTION, TRANSPORT_HTTP_429,
    TRANSPORT_HTTP_5XX, TRANSPORT_TIMEOUT, kraken_error, shared_nonce,
)
from adaptive_apex.execution.venue_errors import VenueError
from adaptive_apex.execution.key_turn import KEY_TURN_BUSY, KeyTurn, KeyTurnBusy
from adaptive_apex.runtime.order_rejection import RejectionClass

#: Kraken asset codes for the bases and quotes of the allowlisted symbols, as
#: the `Balance` endpoint names them.
_ASSETS = {"BTC-USD": ("XXBT", "ZUSD"), "BTC-GBP": ("XXBT", "ZGBP")}

#: Which operation a private path is, for classing its failures.
_OPERATION = {"AddOrder": SUBMIT, "CancelOrder": CANCEL,
              "CancelAllOrdersAfter": CANCEL}


# =========================
# CONFIG (FACTORY COMPATIBLE)
# =========================
@dataclass
class KrakenLiveConfig:
    api_base_url: str = "https://api.kraken.com"
    api_key: str = ""
    api_secret: str = ""
    timeout_s: float = 10.0              # expected by factory
    timeout_seconds: float = 10.0        # backward compatibility
    verify_tls: bool = True


@dataclass
class OHLCBar:
    ts: float
    open: float
    high: float
    low: float
    close: float
    vwap: float
    volume: float
    count: int


# =========================
# ADAPTER
# =========================
class LiveKrakenAdapter(LiveAdapterBase):
    def __init__(self, config):
        if isinstance(config, dict):
            self.api_key = config["api_key"]
            self.api_secret = config["api_secret"]
            self.base_url = config.get(
                "api_base_url",
                config.get("base_url", "https://api.kraken.com"),
            )

            self.timeout_seconds = float(
                config.get("timeout_s", config.get("timeout_seconds", 10.0))
            )

            self.verify_tls = bool(config.get("verify_tls", True))
            symbols = config.get("symbols")

        else:
            self.api_key = config.api_key
            self.api_secret = config.api_secret
            self.base_url = getattr(config, "api_base_url", "https://api.kraken.com")

            self.timeout_seconds = float(
                getattr(config, "timeout_s",
                        getattr(config, "timeout_seconds", 10.0))
            )

            self.verify_tls = bool(getattr(config, "verify_tls", True))
            symbols = getattr(config, "symbols", None)

        self.session = requests.Session()
        # Health, as the bot reads it (`LiveBot._adapter_is_unhealthy`). The
        # adapter carried neither attribute before F23, so the bot's breaker
        # set nothing on the real venue (CL-67); the bot's probe restores it.
        self.is_healthy = True
        self.last_error = None
        self.symbols = tuple(symbols or ("BTC-USD",))
        self._nonce = shared_nonce()
        # F28 / CL-1109: the key's machine-wide turn, built on first use.
        self._key_turn = None
        # CL-226 (2026-10-14, F28-LIVE-PATH-RESIDUE): the model of Kraken's
        # per-API-key call counter (`execution/venue_call_counter.py`),
        # charged below at the ONE private-call choke point. None until the
        # runner gives it one with its clock; a None counter meters nothing.
        self.call_counter = None

    # =========================
    # CONNECT
    # =========================
    def connect(self) -> None:
        self._public_request("Time")

    # =========================
    # TRANSPORT
    # =========================
    def _send(self, method: str, url: str, operation: str, **kw) -> dict:
        """One HTTP round trip, its failures NAMED. A timeout or a dropped
        connection on a SUBMIT is an unknown outcome, never a refusal."""
        try:
            if method == "GET":
                resp = self.session.get(url, timeout=self.timeout_seconds,
                                        verify=self.verify_tls, **kw)
            else:
                resp = self.session.post(url, timeout=self.timeout_seconds,
                                         verify=self.verify_tls, **kw)
        except requests.Timeout as exc:
            raise kraken_error((TRANSPORT_TIMEOUT,), operation, str(exc)[:120])
        except requests.ConnectionError as exc:
            raise kraken_error((TRANSPORT_CONNECTION,), operation, str(exc)[:120])
        status = getattr(resp, "status_code", 200)
        if status == 429:
            raise kraken_error((TRANSPORT_HTTP_429,), operation)
        if isinstance(status, int) and status >= 500:
            raise kraken_error((TRANSPORT_HTTP_5XX,), operation, f"HTTP {status}")
        resp.raise_for_status()
        return resp.json()

    # =========================
    # PUBLIC REQUEST
    # =========================
    def _public_request(self, path: str) -> dict:
        url = f"{self.base_url}/0/public/{path}"
        data = self._send("GET", url, READ)
        if data.get("error"):
            raise kraken_error(data["error"], READ, f"public {path}")
        return data.get("result", {})

    # =========================
    # PRIVATE REQUEST
    # =========================
    def _private_request(self, path: str, data: dict | None = None) -> dict:
        if data is None:
            data = {}

        url_path = f"/0/private/{path}"
        url = f"{self.base_url}{url_path}"
        operation = _OPERATION.get(path, READ)

        # F28 / CL-1109 (2026-12-22): the nonce is the KEY's, across every
        # process on the machine that signs with it, and the turn is held
        # across sign-and-send so arrival order is issue order
        # (`execution/key_turn.py`). A turn not had in time was never signed
        # or sent: a certain not-placed, TRANSIENT on every operation.
        if self._key_turn is None:
            self._key_turn = KeyTurn(self.api_key)
        try:
            with self._key_turn.turn() as n:
                body = self._sign_and_send(n, url, url_path, path, operation, data)
        except KeyTurnBusy as exc:
            raise VenueError(venue="kraken", operation=operation,
                             codes=(KEY_TURN_BUSY,),
                             rejection_class=RejectionClass.TRANSIENT,
                             detail=str(exc)[:200]) from exc

        if body.get("error"):
            err = kraken_error(body["error"], operation, path)
            if self.call_counter is not None and is_rate_limited(err):
                self.call_counter.saturate()
            raise err

        return body.get("result", {})

    def _sign_and_send(self, n: int, url: str, url_path: str, path: str,
                       operation: str, data: dict) -> dict:
        """Sign with nonce `n` and send; called only inside the key's turn."""
        nonce = str(n)
        data["nonce"] = nonce

        postdata = urllib.parse.urlencode(data)

        message = nonce + postdata
        sha256 = hashlib.sha256(message.encode()).digest()

        secret = base64.b64decode(self.api_secret)
        mac = hmac.new(secret, url_path.encode() + sha256, hashlib.sha512)

        signature = base64.b64encode(mac.digest()).decode()

        headers = {
            "API-Key": self.api_key,
            "API-Sign": signature,
        }

        # CL-226: every private call is charged BEFORE it is sent — a call
        # the venue counts and we did not is the model under-charging, the
        # one failure it exists to prevent. A refusal for rate saturates it.
        if self.call_counter is not None:
            self.call_counter.charge(path)
        try:
            body = self._send("POST", url, operation, headers=headers, data=data)
        except Exception as exc:
            if self.call_counter is not None and is_rate_limited(exc):
                self.call_counter.saturate()
            raise
        return body

    # =========================
    # SYMBOL / TYPE MAPPING
    # =========================
    # Allowlist of symbols this adapter is permitted to trade.
    # Only BTC-USD has been validated. Any other symbol is a bug.
    # BTC-GBP added deliberately 2026-09-03 (the route this docstring
    # prescribes) for the operator-approved GBP10 round-trip probe: the
    # account's cash is ZGBP, so the native GBP pair avoids an FX leg.
    _ALLOWED_SYMBOLS = {"BTC-USD", "BTC-GBP"}

    def _to_kraken_pair(self, symbol: str) -> str:
        if symbol not in self._ALLOWED_SYMBOLS:
            raise ValueError(
                f"Symbol {symbol!r} is not in the allowlist {self._ALLOWED_SYMBOLS}. "
                f"This adapter has not been validated for other symbols. "
                f"To trade a new symbol, add it to _ALLOWED_SYMBOLS deliberately."
            )
        if symbol == "BTC-USD":
            return "XBTUSD"
        if symbol == "BTC-GBP":
            return "XBTGBP"
        return symbol.replace("-", "")

    def verify_credentials(self) -> dict:
        """
        Verifies that the configured API key/secret can actually authenticate
        against Kraken. Hits the Balance endpoint, which requires valid auth.
        Returns the balance dict on success; raises on failure.

        Use this for Gate 2 verification — connect() only checks public
        endpoints and gives false confidence about credential validity.
        """
        return self._private_request("Balance")

    def _to_kraken_order_type(self, order_type: str) -> str:
        """CL-901: an order type this adapter does not send is REFUSED. Until
        2026-11-20 the map ended `.get(..., "market")`, so any word it did not
        know went out as a MARKET order."""
        try:
            # F28 / CL-1085 (R-CL1085-1 G, ledger addendum 1911): STOP is the ruled protective
            # stop, Kraken's `stop-loss` (a market order on trigger), sent only with its trigger
            # price and the `index` trigger (`_stop_fields`).
            return {"MKT": "market", "LIMIT": "limit",
                    "STOP": "stop-loss"}[str(order_type).upper()]
        except KeyError:
            raise ValueError(
                f"Kraken order type {order_type!r} is not sent by this adapter "
                f"(MKT, LIMIT and STOP are); nothing was sent") from None

    #: Kraken AddOrder `trigger`: "index" or "last", default last (V1, docs.kraken.com
    #: add-order, read 2026-12-22). The adapter never leaves it to the venue's default.
    STOP_TRIGGERS = frozenset({"index", "last"})

    def _stop_fields(self, order_request: dict, order_type: str) -> dict:
        """F28 / CL-1085: a `stop-loss` order's fields, or {} for any other type. Every refusal
        happens before the payload exists, so a refused stop sends nothing.

        Kraken: `price` is the "Trigger price for `stop-loss` ..." (V1). The trigger price is
        FLOORED to the pair's tick for a SELL stop, so the stop never rests nearer the market
        than the strategy's own distance (R-CL1085-1 H1); a BUY stop is refused (spot, long only)."""
        stop_price = order_request.get("stop_price")
        if order_type != "stop-loss":
            if stop_price is not None or order_request.get("trigger") is not None:
                raise ValueError("stop_price and trigger hold for a STOP order only; "
                                 "nothing was sent")
            return {}
        if str(order_request.get("side", "")).lower() != "sell":
            raise ValueError("a STOP is the protective SELL of a held position; nothing was sent")
        if order_request.get("price") is not None:
            raise ValueError("a STOP carries stop_price, not price; nothing was sent")
        try:
            level = float(stop_price)
        except (TypeError, ValueError):
            level = float("nan")
        if not math.isfinite(level) or level <= 0:
            raise ValueError(f"a STOP needs a positive finite stop_price, got {stop_price!r}; "
                             "nothing was sent")
        trigger = order_request.get("trigger")
        if trigger not in self.STOP_TRIGGERS:
            raise ValueError(f"a STOP must state its trigger ({sorted(self.STOP_TRIGGERS)}), got "
                             f"{trigger!r}; nothing was sent")
        tif = order_request.get("tif")
        if tif is None or str(tif).upper() != "GTC":
            raise ValueError("a protective STOP rests until cancelled: timeinforce GTC; "
                             "nothing was sent")
        if order_request.get("post_only") or order_request.get("expire_after_s") is not None:
            raise ValueError("post_only and expire_after_s do not hold for a STOP; nothing was sent")
        decimals = self._price_decimals(str(order_request["symbol"]))
        scale = 10 ** decimals
        floored = math.floor(level * scale + 1e-9) / scale
        return {"price": f"{floored:.{decimals}f}", "trigger": str(trigger)}

    #: Kraken REST AddOrder, `expiretm`: "+<n> = expire <n> seconds from now,
    #: minimum 5 seconds" (primary source, the venue's page, read 2026-11-20).
    MIN_EXPIRE_AFTER_S = 5

    def _price_decimals(self, symbol: str) -> int:
        """The pair's own price precision, from the venue (`AssetPairs`
        `pair_decimals`), asked once per adapter. Absent is refused, never
        guessed: a price on the wrong tick is the venue's to reject, and a
        post-only price rounded here could cross the touch."""
        cache = self.__dict__.setdefault("_pair_decimals_cache", {})
        if symbol not in cache:
            pair = self._to_kraken_pair(symbol)
            raw = self._public_request(f"AssetPairs?pair={pair}")
            info = next(iter(raw.values()), {}) if raw else {}
            if info.get("pair_decimals") is None:
                raise ValueError(
                    f"the venue returned no pair_decimals for {symbol}; a limit "
                    f"price cannot be formatted, nothing was sent")
            cache[symbol] = int(info["pair_decimals"])
        return cache[symbol]

    def _limit_fields(self, order_request: dict, order_type: str) -> dict:
        """F206 / CL-803: the payload fields of a PRICED order, each refused
        rather than guessed. Kraken REST AddOrder, read 2026-11-20 (grade B,
        the venue's own page): `oflags` "post post-only order (available when
        ordertype = limit)"; GTD "must coincide with a desired expiretm";
        `expiretm` "+<n> = expire <n> seconds from now, minimum 5 seconds".
        Whether GTD combines with `post` the page does not say."""
        price = order_request.get("price")
        post_only = bool(order_request.get("post_only", False))
        expire = order_request.get("expire_after_s")
        tif = order_request.get("tif")
        tif = None if tif is None else str(tif).upper()
        if order_type != "limit":
            if price is not None:
                raise ValueError("a market order takes no price; nothing was sent")
            if post_only:
                raise ValueError("post_only holds for a LIMIT order only; nothing was sent")
            if expire is not None or tif == "GTD":
                raise ValueError("expire_after_s and GTD hold for a LIMIT order only; "
                                 "nothing was sent")
            return {}
        if price is None or float(price) <= 0:
            raise ValueError(f"a LIMIT order needs a positive price, got {price!r}; "
                             f"nothing was sent")
        if tif is None:
            # Kraken's default with timeinforce omitted is GTC. The venue is
            # never left to choose how long an order of ours rests.
            raise ValueError("a LIMIT order must state its timeinforce "
                             "(GTC, IOC or GTD); nothing was sent")
        if post_only and tif == "IOC":
            raise ValueError("post_only and IOC contradict each other: one may "
                             "only rest, the other may never rest; nothing was sent")
        if (tif == "GTD") != (expire is not None):
            raise ValueError("GTD and expire_after_s come together or not at all; "
                             "nothing was sent")
        out = {}
        if expire is not None:
            if isinstance(expire, bool) or int(expire) != expire:
                raise ValueError(f"expire_after_s must be whole seconds, got {expire!r}")
            if int(expire) < self.MIN_EXPIRE_AFTER_S:
                raise ValueError(
                    f"expire_after_s {expire} is under the venue's minimum of "
                    f"{self.MIN_EXPIRE_AFTER_S} seconds; nothing was sent")
            out["expiretm"] = f"+{int(expire)}"
        decimals = self._price_decimals(str(order_request["symbol"]))
        text = f"{float(price):.{decimals}f}"
        if abs(float(text) - float(price)) > 1e-9 * max(1.0, abs(float(price))):
            raise ValueError(
                f"price {price!r} is off the venue's tick ({decimals} decimals); "
                f"the caller owns the price and it is not rounded here")
        out["price"] = text
        if post_only:
            out["oflags"] = "post"
        return out

    # =========================
    # SUBMIT ORDER (VALIDATE SAFE)
    # =========================
    def submit_order(self, order_request: dict) -> dict:
        pair = order_request.get("kraken_pair") or self._to_kraken_pair(
            str(order_request["symbol"])
        )

        side = str(order_request["side"]).lower()
        if side not in {"buy", "sell"}:
            raise ValueError(f"Unsupported Kraken side: {side}")

        order_type = self._to_kraken_order_type(
            str(order_request.get("order_type", "MKT"))
        )

        quantity = float(order_request["quantity"])
        # F286 / CL-1357: `nan <= 0` and `nan > cap` are both False, so a NaN
        # size reached the payload as volume 'nan'. The last order boundary
        # refuses a size that is not a finite number.
        if not math.isfinite(quantity):
            raise ValueError(f"Quantity {quantity} is not a finite number")
        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        # Defensive cap to prevent runaway orders. The cap is intentionally
        # tiny because this codebase has never sent a real order before; we
        # are validating execution paths, not running production volume.
        # Raise this cap deliberately once execution is validated.
        # RULED 2026-12-22, R-CL1119-1 (Hussain, "ys", ledger addendum 1886;
        # research/R-CL1119-1-kraken-cap.md): KEPT at 0.001 BTC, which refuses
        # no order envelope v1 sends (the GBP 25 pilot is at most 0.00058 BTC
        # at the year's low); it is re-ruled in the same act as any larger
        # Kraken order size, never raised by hand.
        MAX_QUANTITY_BTC = 0.001
        if quantity > MAX_QUANTITY_BTC:
            raise ValueError(
                f"Quantity {quantity} exceeds defensive cap {MAX_QUANTITY_BTC} "
                f"(kept by ruling R-CL1119-1, ledger addendum 1886): a Kraken order "
                f"above it needs a ruled order size, and the cap is re-ruled in that act."
            )

        validate_only = bool(order_request.get("validate", False))

        # F206 / CL-803: every refusal of a priced order happens here, before
        # the payload exists, so a refused request sends nothing.
        tif = order_request.get("tif")
        if tif is not None and str(tif).upper() not in {"IOC", "GTC", "GTD"}:
            raise ValueError(f"Kraken timeinforce {tif!r} is not sent by this adapter")
        limit_fields = self._limit_fields(order_request, order_type)
        stop_fields = self._stop_fields(order_request, order_type)

        payload = {
            "pair": pair,
            "type": side,
            "ordertype": order_type,
            "volume": str(quantity),
        }
        payload.update(limit_fields)
        payload.update(stop_fields)

        if validate_only:
            payload["validate"] = "true"

        # F153 / CL-521 (RULED, ledger note under addendum 1065): a live
        # sub-day order is a marketable IOC with the engine deadline below;
        # Kraken's own default when timeinforce is omitted is GTC, which the
        # break-test refused (research/R-CL521-tif.md). Only IOC, GTC and (for
        # a LIMIT with an expiry, CL-803) GTD are sent; anything else was
        # refused above rather than guessed.
        if tif is not None:
            payload["timeinforce"] = str(tif).upper()

        # F23: the venue client id and the engine deadline (module docstring).
        # Both optional, so every older caller is unchanged.
        if order_request.get("client_order_id"):
            payload["cl_ord_id"] = str(order_request["client_order_id"])
        if order_request.get("deadline_epoch") is not None:
            payload["deadline"] = datetime.fromtimestamp(
                float(order_request["deadline_epoch"]), tz=timezone.utc
            ).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        raw = self._private_request("AddOrder", payload)

        if validate_only:
            return {
                "order_id": "KRAKEN_VALIDATE_ONLY",
                "status": "VALIDATED_NOT_SUBMITTED",
                "submitted_ts": str(time.time()),
                "raw": raw,
                "validated_payload": payload,
            }

        txids = raw.get("txid", [])

        if not txids:
            raise RuntimeError(f"No txid returned: {raw}")

        return {
            "order_id": str(txids[0]),
            "status": "SUBMITTED",
            "submitted_ts": str(time.time()),
            "client_order_id": payload.get("cl_ord_id"),
            "raw": raw,
        }

    # =========================
    # STATUS NORMALIZATION
    # =========================
    def get_order_status(self, order_id: str, *, closed_fallback: bool = True) -> dict:
        raw = self._private_request("QueryOrders", {"txid": order_id})
        if not raw and not closed_fallback:
            # CL-226 (2026-10-14): the in-flight poll's read. Its own next
            # tick is the retry, so it skips the ClosedOrders fallback, which
            # costs 4 on Kraken's counter (support centre; 2 by the developer
            # docs — research note R-CL226 §1) and was silent in this same
            # window on probe #2 below.
            return {"order_id": order_id, "status": "PENDING_LOOKUP",
                    "note": ("venue eventual-consistency window - QueryOrders "
                             "does not list the txid yet; poll again")}
        if not raw:
            # DEFECT FOUND BY THE GBP10 PROBES (2026-09-03, twice): a
            # market order that fills instantly can return an EMPTY
            # QueryOrders result in the first seconds — and probe #2
            # showed ClosedOrders can be silent in that same instant, so
            # a fallback alone still raised mid-flight between a filled
            # buy and its liquidating sell (the exact §32 hazard, twice).
            # The eventual-consistency window is the VENUE'S; the honest
            # answer during it is PENDING, never an exception — the
            # caller's poll loop exists precisely to retry.
            closed = self._private_request("ClosedOrders", {})
            raw = {k: v for k, v in (closed.get("closed") or {}).items()
                   if k == order_id}
            if not raw:
                return {"order_id": order_id, "status": "PENDING_LOOKUP",
                        "note": ("venue eventual-consistency window — "
                                 "neither QueryOrders nor ClosedOrders "
                                 "lists the txid yet; poll again")}

        order_data = raw.get(order_id)
        if not order_data:
            raise RuntimeError(f"No order data: {raw}")
        return self._normalize_order(order_id, order_data)

    @staticmethod
    def _normalize_order(order_id: str, order_data: dict) -> dict:
        """One Kraken order-info object in the estate's shape. QueryOrders,
        OpenOrders and ClosedOrders all return this object (CL-226: the
        client-id lookup now normalizes the listing's own row)."""
        status_map = {
            "pending": "PENDING",
            "open": "OPEN",
            "closed": "FILLED",
            "canceled": "CANCELLED",
            "expired": "EXPIRED",
        }

        kraken_status = str(order_data.get("status", "")).lower()

        vol = float(order_data.get("vol", 0))
        vol_exec = float(order_data.get("vol_exec", 0))
        price = float(order_data.get("price", 0))
        cost = float(order_data.get("cost", 0))
        fee = float(order_data.get("fee", 0))

        return {
            "order_id": order_id,
            "broker": "kraken",
            "status": status_map.get(kraken_status, "UNKNOWN"),
            "raw_status": kraken_status,
            "requested_quantity": vol,
            "filled_quantity": vol_exec,
            "remaining_quantity": max(vol - vol_exec, 0.0),
            "avg_fill_price": price,
            "notional_cost": cost,
            "fee": fee,
            "open_time": order_data.get("opentm"),
            "close_time": order_data.get("closetm"),
            "symbol": order_data.get("descr", {}).get("pair"),
            "side": order_data.get("descr", {}).get("type"),
            "order_type": order_data.get("descr", {}).get("ordertype"),
            "client_order_id": order_data.get("cl_ord_id"),
            # F206 / CL-803: what a RESTING order's answer carries. `reason`
            # is the venue's own wording, kept verbatim: Kraken enumerates no
            # set of values, so nothing here classifies it.
            "reason": order_data.get("reason") or None,
            "limit_price": LiveKrakenAdapter._positive_or_none(
                order_data.get("descr", {}).get("price")),
            "post_only": "post" in str(order_data.get("oflags", "")).split(","),
            "expire_time": LiveKrakenAdapter._positive_or_none(
                order_data.get("expiretm")),
            "raw": order_data,
        }

    @staticmethod
    def _positive_or_none(value):
        """Kraken writes "no limit price" and "no expiry" as 0; that is an
        absence, not a figure."""
        try:
            f = float(value)
        except (TypeError, ValueError):
            return None
        return f if f > 0 else None

    # =========================
    # FILL NORMALIZATION
    # =========================
    def get_order_fills(self, order_id: str) -> list[dict]:
        return self._fills_from_status(order_id, self.get_order_status(order_id))

    @staticmethod
    def _fills_from_status(order_id: str, status: dict) -> list[dict]:
        # CL-226 (2026-10-14): `.get`, not `[]`. The PENDING_LOOKUP answer
        # carries no quantity fields, and `sync_order` raised KeyError here in
        # exactly the window that answer exists for.
        if float(status.get("filled_quantity", 0.0) or 0.0) <= 0:
            return []

        return [
            {
                "order_id": order_id,
                "broker": "kraken",
                "symbol": status["symbol"],
                "side": status["side"],
                "quantity": status["filled_quantity"],
                "price": status["avg_fill_price"],
                "notional_cost": status["notional_cost"],
                "fee": status["fee"],
                "timestamp": status["close_time"] or status["open_time"],
                "raw": status["raw"],
            }
        ]

    #: F16 / CL-808 (b). TradesHistory's `start` is "Starting unix timestamp
    #: or trade tx ID of results (exclusive)" (docs.kraken.com, grade B), and
    #: a trade can carry the same second as its order's `opentm`, so the window
    #: opens one second before the order: chosen a priori from that wording.
    LEDGER_START_BEFORE_OPEN_S = 1.0
    #: pages of `LEDGER_PAGE` trades read before the read is reported
    #: UNANSWERED (never as "none"): chosen a priori; one order's window holds
    #: a handful of trades, so ten full pages means the window is wrong.
    LEDGER_MAX_PAGES = 10
    LEDGER_PAGE = 100                 # the venue's documented maximum ("1-100")

    def fill_executions(self, order_id: str, *, since: float | None = None) -> tuple:
        """F16 / CL-808 (b): `(rows, outcome)` - this order's trades in the
        venue's TRADE LEDGER (`TradesHistory`, whose every trade names its
        `ordertxid`, "Order responsible for execution of trade"), the
        independent record a zero fill is corroborated against. The contract
        is `live_ibkr_adapter.fill_executions`'s: a failed read is `[]` with
        `lookup_failed: <reason>`, never an empty list of executions.

        A QUERY: it cannot place or cancel anything. Kraken documents
        trade-history calls at +2 on the counter (+4 by the support centre;
        `venue_call_counter` charges 4), so the bot asks it only on the read
        that would confirm FLAT."""
        try:
            rows, cursor = [], None
            for _page in range(self.LEDGER_MAX_PAGES):
                payload = {"with_cursor": "true", "limit": str(self.LEDGER_PAGE)}
                if since is not None:
                    payload["start"] = str(float(since) - self.LEDGER_START_BEFORE_OPEN_S)
                if cursor:
                    payload["cursor"] = str(cursor)
                raw = self._private_request("TradesHistory", payload) or {}
                for tid, t in (raw.get("trades") or {}).items():
                    if str(t.get("ordertxid") or "") != str(order_id):
                        continue
                    rows.append({"order_id": order_id, "trade_id": tid,
                                 "quantity": float(t.get("vol") or 0.0),
                                 "price": float(t.get("price") or 0.0),
                                 "time": t.get("time")})
                c = raw.get("cursor")
                cursor = c.get("next") if isinstance(c, dict) else c
                if not cursor:
                    return rows, "found"
            return [], (f"lookup_failed: more than {self.LEDGER_MAX_PAGES} pages "
                        "of trades in the window")
        except Exception as exc:  # noqa: BLE001 - reported, not swallowed
            return [], f"lookup_failed: {type(exc).__name__}: {str(exc)[:120]}"

    # =========================
    # SYNC
    # =========================
    def sync_order(self, order_id: str, *, closed_fallback: bool = True) -> dict:
        # CL-226 (2026-10-14): ONE read. `status` and `fills` each asked the
        # venue, so a sync cost two QueryOrders (and two fallbacks inside the
        # consistency window) and its halves could describe two moments.
        status = self.get_order_status(order_id, closed_fallback=closed_fallback)
        return {
            "order_id": order_id,
            "broker": "kraken",
            "status": status,
            "fills": self._fills_from_status(order_id, status),
        }

    def poll_order(self, order_id: str) -> dict:
        """The in-flight poll's read (CL-226, `runtime/inflight_poll.py`):
        one QueryOrders and no ClosedOrders fallback — an empty answer is
        PENDING_LOOKUP and the poll's next tick asks again."""
        return self.sync_order(order_id, closed_fallback=False)

    def get_latest_market_event(self, symbol: str) -> dict:
        pair = self._to_kraken_pair(symbol)

        raw = self._public_request(f"Ticker?pair={pair}")

        if not raw:
            raise RuntimeError(f"Kraken ticker returned empty result for {symbol}")

        ticker_key = next(iter(raw.keys()))
        ticker = raw[ticker_key]

        bid = float(ticker["b"][0])
        ask = float(ticker["a"][0])
        last = float(ticker["c"][0])

        mid = (bid + ask) / 2.0
        spread_bps = ((ask - bid) / mid) * 10_000.0 if mid > 0 else 999_999.0

        event = {
            "symbol": symbol,
            "venue": "kraken",
            # Apex's live/paper orders against Kraken are market orders.
            "liquidity_role": "taker",
            "price": last,
            "bid": bid,
            "ask": ask,
            "mid": mid,
            "spread_bps": spread_bps,
            "raw": ticker,
        }
        # F14 / CL-72: `ts` is the ORIGIN time, never our poll. Kraken's
        # REST Ticker carries no timestamp, so the origin is the first poll
        # at which this exact ticker content was seen (UNCHANGED_SINCE): a
        # frozen feed now AGES, where `time.time()` made it read fresh.
        if getattr(self, "_origin_seen", None) is None:
            self._origin_seen = _origin.UnchangedSince()
        return _origin.stamp(event, observed_at=time.time(), content=ticker,
                             tracker=self._origin_seen, key=symbol)

    def get_ohlc_bars(
        self,
        symbol: str,
        interval_minutes: int = 5,
        limit: int = 120,
    ) -> list[dict]:
        pair = self._to_kraken_pair(symbol)

        raw = self._public_request(f"OHLC?pair={pair}&interval={interval_minutes}")

        if not raw:
            raise RuntimeError(f"Kraken OHLC returned empty result for {symbol}")

        ohlc_key = next(k for k in raw.keys() if k != "last")
        rows = raw[ohlc_key]

        if not rows:
            raise RuntimeError(f"Kraken OHLC returned no rows for {symbol}")

        bars = []

        for row in rows[-limit:]:
            bars.append(
                OHLCBar(
                    ts=float(row[0]),
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    vwap=float(row[5]),
                    volume=float(row[6]),
                    count=int(row[7]),
                )
            )

        return bars

    # =========================
    # F23 — THE VENUE CONTRACT (CL-71, CL-67, CL-73)
    # =========================
    def _symbol_of_pair(self, pair: str | None) -> str | None:
        p = str(pair or "").upper()
        for sym in sorted(self._ALLOWED_SYMBOLS):
            if p in {self._to_kraken_pair(sym), sym.replace("-", "")}:
                return sym
        return None

    def get_account_snapshot(self) -> dict:
        """Balances as the venue holds them. `BalanceEx` carries `hold_trade`
        ("available balance = balance + credit - credit_used - hold_trade");
        `Balance` is the fallback ("net of pending withdrawals")."""
        try:
            ex = self._private_request("BalanceEx")
            balances = {k: float((v or {}).get("balance", 0.0)) for k, v in ex.items()}
            held = {k: float((v or {}).get("hold_trade", 0.0)) for k, v in ex.items()}
            basis = "BalanceEx"
        except RuntimeError:
            raw = self._private_request("Balance")
            balances = {k: float(v) for k, v in raw.items()}
            held, basis = {}, "Balance"
        return {"venue": "kraken", "balances": balances, "held": held,
                "basis": basis}

    def get_open_positions(self) -> list[dict]:
        """The base-asset balance of each configured symbol, once per base
        asset. A zero balance is no position."""
        snap = self.get_account_snapshot()["balances"]
        out, seen = [], set()
        for sym in self.symbols:
            base, _quote = _ASSETS.get(sym, (None, None))
            if base is None or base in seen:
                continue
            seen.add(base)
            qty = float(snap.get(base, 0.0))
            if qty != 0.0:
                out.append({"symbol": sym, "quantity": qty, "price": None,
                            "asset": base})
        return out

    def get_cash(self) -> dict:
        """The quote balances of the configured symbols — the cash leg the
        reconciler read as CASH_UNOBSERVED by construction (addendum 451)."""
        snap = self.get_account_snapshot()["balances"]
        out = {}
        for sym in self.symbols:
            _base, quote = _ASSETS.get(sym, (None, None))
            if quote:
                out[quote] = float(snap.get(quote, 0.0))
        return out

    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        raw = self._private_request("OpenOrders", {})
        out = []
        for txid, o in (raw.get("open") or {}).items():
            sym = self._symbol_of_pair((o.get("descr") or {}).get("pair"))
            if symbol is not None and sym != symbol:
                continue
            out.append({"order_id": txid, "symbol": sym,
                        "quantity": float(o.get("vol", 0.0)),
                        "filled_quantity": float(o.get("vol_exec", 0.0)),
                        "status": "OPEN", "client_order_id": o.get("cl_ord_id")})
        return out

    def cancel_order(self, order_id: str) -> dict:
        raw = self._private_request("CancelOrder", {"txid": order_id})
        return {"order_id": order_id, "status": "CANCELLED",
                "count": int(raw.get("count", 0) or 0),
                "pending": bool(raw.get("pending", False))}

    def find_order_by_client_id(self, client_order_id: str) -> dict | None:
        """The venue's own answer to "does an order with this id exist?" —
        OpenOrders, then ClosedOrders, each filtered by `cl_ord_id`. None
        means BOTH lists answered and neither holds it; a failed lookup
        RAISES, because "could not ask" is not "absent"."""
        for path, key in (("OpenOrders", "open"), ("ClosedOrders", "closed")):
            raw = self._private_request(path, {"cl_ord_id": client_order_id})
            for txid, o in (raw.get(key) or {}).items():
                if str(o.get("cl_ord_id", client_order_id)) == client_order_id:
                    # CL-226 (2026-10-14): the listing's row IS the venue's
                    # answer. A second QueryOrders here cost 1 (+4 fallback)
                    # and, inside the consistency window, answered
                    # PENDING_LOOKUP for an order the listing had just shown
                    # — which `_adopt_unknown` then booked as its status
                    # (measured: `scripts/mc_cl226_inflight_poll.py`, lost).
                    st = self._normalize_order(txid, o)
                    if st.get("client_order_id") is None:
                        st["client_order_id"] = client_order_id
                    return st
        return None

    def system_status(self) -> dict:
        """`SystemStatus`: online / maintenance / cancel_only / post_only
        (and limit_only on the WS channel), with the venue's own timestamp."""
        raw = self._public_request("SystemStatus")
        return {"status": str(raw.get("status", "")).lower(),
                "timestamp": raw.get("timestamp")}

    def server_time(self) -> float:
        """Kraken's clock, unix seconds — the reference for clock skew."""
        return float(self._public_request("Time").get("unixtime"))

    def cancel_all_orders_after(self, timeout_seconds: int) -> dict:
        """The dead-man's switch: "a countdown timer which will cancel *all*
        client orders when the timer expires". 0 disarms it."""
        raw = self._private_request("CancelAllOrdersAfter",
                                    {"timeout": int(timeout_seconds)})
        return {"current_time": raw.get("currentTime"),
                "trigger_time": raw.get("triggerTime")}

    def dust_floor(self, symbol: str) -> float | None:
        """The venue's own minimum order volume for the pair (`AssetPairs`
        `ordermin`) — a residue below it cannot be traded away and is not a
        mismatch worth acting on.

        F26 / CL-1034: None when the answer carries no usable floor (the pair
        or the key absent, empty, unparseable, not finite, or not positive).
        It was read as 0.0, which the live lifecycle's DUST arm took as a
        MEASURED floor of zero and so adopted every short fill as OPEN; its
        consumer `LiveBot._dust_floor` records None as UNKNOWN, never zero
        (R-F28-1 condition 1, ledger addendum 1580)."""
        pair = self._to_kraken_pair(symbol)
        raw = self._public_request(f"AssetPairs?pair={pair}")
        info = next(iter(raw.values()), {}) if raw else {}
        value = info.get("ordermin") if isinstance(info, dict) else None
        try:
            floor = float(value)
        except (TypeError, ValueError):
            return None
        return floor if floor > 0 and floor != float("inf") else None

    def volume_increments(self, symbol: str) -> dict | None:
        """The pair's volume rules as Kraken DECLARES them (`AssetPairs`), for
        `runtime/pilot_quantity` (F268 / CL-1118, CL-1260): `lot_decimals`
        (*"Number of decimal places for volume (base asset terms)"*),
        `lot_multiplier`, `ordermin` (*"Minimum order size (in terms of base
        currency)"*) and `costmin` (*"Minimum order cost (in terms of quote
        currency)"*), docs.kraken.com get-tradable-asset-pairs, read whole
        2026-12-24 (research/R-F268-pilot-quantity.md). None where the answer
        carries no integer `lot_decimals`: missing is not zero decimals."""
        pair = self._to_kraken_pair(symbol)
        raw = self._public_request(f"AssetPairs?pair={pair}")
        info = next(iter(raw.values()), {}) if raw else {}
        if not isinstance(info, dict):
            return None
        try:
            decimals = int(info["lot_decimals"])
        except (KeyError, TypeError, ValueError):
            return None
        if decimals < 0:
            return None
        return {"lot_decimals": decimals, "lot_multiplier": info.get("lot_multiplier", 1),
                "ordermin": info.get("ordermin"), "costmin": info.get("costmin")}
