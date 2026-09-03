from __future__ import annotations

import time
import hmac
import hashlib
import base64
import urllib.parse
from dataclasses import dataclass

import requests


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


from dataclasses import dataclass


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
class LiveKrakenAdapter:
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

        else:
            self.api_key = config.api_key
            self.api_secret = config.api_secret
            self.base_url = getattr(config, "api_base_url", "https://api.kraken.com")

            self.timeout_seconds = float(
                getattr(config, "timeout_s",
                        getattr(config, "timeout_seconds", 10.0))
            )

            self.verify_tls = bool(getattr(config, "verify_tls", True))

        self.session = requests.Session()

    # =========================
    # CONNECT
    # =========================
    def connect(self) -> None:
        self._public_request("Time")

    # =========================
    # PUBLIC REQUEST
    # =========================
    def _public_request(self, path: str) -> dict:
        url = f"{self.base_url}/0/public/{path}"

        resp = self.session.get(
            url,
            timeout=self.timeout_seconds,
            verify=self.verify_tls,
        )
        resp.raise_for_status()

        data = resp.json()

        if data.get("error"):
            raise RuntimeError(f"Kraken public error: {data['error']}")

        return data.get("result", {})

    # =========================
    # PRIVATE REQUEST
    # =========================
    def _private_request(self, path: str, data: dict | None = None) -> dict:
        if data is None:
            data = {}

        url_path = f"/0/private/{path}"
        url = f"{self.base_url}{url_path}"

        nonce = str(int(time.time() * 1000))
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

        resp = self.session.post(
            url,
            headers=headers,
            data=data,
            timeout=self.timeout_seconds,
            verify=self.verify_tls,
        )
        resp.raise_for_status()

        data = resp.json()

        if data.get("error"):
            raise RuntimeError(f"Kraken API error: {data['error']}")

        return data.get("result", {})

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
        return {
            "MKT": "market",
            "LIMIT": "limit",
        }.get(order_type.upper(), "market")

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
        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        # Defensive cap to prevent runaway orders. The cap is intentionally
        # tiny because this codebase has never sent a real order before; we
        # are validating execution paths, not running production volume.
        # Raise this cap deliberately once execution is validated.
        MAX_QUANTITY_BTC = 0.001
        if quantity > MAX_QUANTITY_BTC:
            raise ValueError(
                f"Quantity {quantity} exceeds defensive cap {MAX_QUANTITY_BTC}. "
                f"If you are deliberately running larger size, raise this "
                f"constant in live_kraken_adapter.py."
            )

        validate_only = bool(order_request.get("validate", False))

        payload = {
            "pair": pair,
            "type": side,
            "ordertype": order_type,
            "volume": str(quantity),
        }

        if validate_only:
            payload["validate"] = "true"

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
            "raw": raw,
        }

    # =========================
    # STATUS NORMALIZATION
    # =========================
    def get_order_status(self, order_id: str) -> dict:
        raw = self._private_request("QueryOrders", {"txid": order_id})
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
            "raw": order_data,
        }

    # =========================
    # FILL NORMALIZATION
    # =========================
    def get_order_fills(self, order_id: str) -> list[dict]:
        status = self.get_order_status(order_id)

        if status["filled_quantity"] <= 0:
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

    # =========================
    # SYNC
    # =========================
    def sync_order(self, order_id: str) -> dict:
        return {
            "order_id": order_id,
            "broker": "kraken",
            "status": self.get_order_status(order_id),
            "fills": self.get_order_fills(order_id),
        }
    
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

        return {
            "symbol": symbol,
            "venue": "kraken",
            # Apex's live/paper orders against Kraken are market orders.
            "liquidity_role": "taker",
            "price": last,
            "bid": bid,
            "ask": ask,
            "mid": mid,
            "spread_bps": spread_bps,
            "ts": time.time(),
            "raw": ticker,
        }
    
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
