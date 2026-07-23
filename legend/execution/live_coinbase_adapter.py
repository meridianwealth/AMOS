from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Any

import requests

from adaptive_apex.connectors.coinbase_adapter import CoinbaseAdapter, normalize_quote
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase


@dataclass(frozen=True)
class CoinbaseLiveConfig:
    api_base_url: str
    api_key: str
    api_secret: str
    api_passphrase: str | None = None
    timeout_s: int = 10
    verify_tls: bool = True
    auth_mode: str = "disabled"  # disabled | exchange_hmac


class LiveCoinbaseAdapter(LiveAdapterBase):
    """
    Fail-closed Coinbase live adapter.

    Current safety behaviour:
    - auth_mode='disabled' blocks all private/account/order methods
    - failed connect marks adapter unhealthy
    - submit_order always checks adapter health before doing anything
    - market data can still work through public CoinbaseAdapter
    """

    def __init__(
        self,
        cfg: CoinbaseLiveConfig,
        market_adapter: CoinbaseAdapter | None = None,
    ):
        self.cfg = cfg
        self.market_adapter = market_adapter or CoinbaseAdapter()
        self.session = requests.Session()
        self.is_healthy: bool = False
        self.last_error: str | None = "NOT_CONNECTED"

    def connect(self) -> None:
        if self.cfg.auth_mode == "disabled":
            self.is_healthy = False
            self.last_error = "COINBASE_PRIVATE_AUTH_DISABLED"
            return

        try:
            _ = self.get_account_snapshot()
            self.is_healthy = True
            self.last_error = None
        except Exception as exc:
            self.is_healthy = False
            self.last_error = str(exc)

    def get_latest_market_event(self, symbol: str) -> dict:
        ticker = self.market_adapter.get_ticker(symbol)
        quote = normalize_quote(symbol, ticker)

        return {
            "ts": quote["ts"],
            "symbol": symbol,
            "venue": "coinbase",
            "liquidity_role": "maker_like",
            "close": quote.get("last"),
            "close_4h": quote.get("last"),
            "spread_bps": float(quote.get("spread_bps") or 0.0),
            "slippage_bps": 5.0,
            "fees_bps": 10.0,
            "raw_event": quote,
        }

    def get_account_snapshot(self) -> dict:
        self._require_private_ready()
        rows = self._signed_request("GET", "/accounts")

        if isinstance(rows, list):
            return {"accounts": rows, "account_count": len(rows)}
        if isinstance(rows, dict):
            return rows
        return {"raw": rows}

    def get_open_positions(self) -> list[dict]:
        self._require_private_ready()
        snapshot = self.get_account_snapshot()
        accounts = snapshot.get("accounts", [])

        positions = []
        for row in accounts:
            currency = str(row.get("currency", ""))
            balance = self._safe_float(row.get("balance", 0.0))
            if balance > 0.0:
                positions.append(
                    {
                        "symbol": currency,
                        "quantity": balance,
                        "side": "LONG",
                        "venue": "coinbase",
                        "raw": row,
                    }
                )
        return positions

    def submit_order(self, order_request: dict) -> dict:
        self._require_private_ready()

        payload = {
            "product_id": order_request["symbol"],
            "side": str(order_request["side"]).lower(),
            "type": "market",
            "size": str(order_request["quantity"]),
        }

        # MVP safety: allow validation/dry run behaviour if caller passes it.
        if bool(order_request.get("validate", False)):
            return {
                "order_id": "VALIDATION_ONLY",
                "status": "VALIDATED_NOT_SUBMITTED",
                "submitted_ts": str(time.time()),
                "raw": {"payload": payload},
            }

        raw = self._signed_request("POST", "/orders", json_body=payload)

        return {
            "order_id": str(raw.get("id") or raw.get("order_id") or "UNKNOWN"),
            "status": str(raw.get("status") or "SUBMITTED"),
            "submitted_ts": str(raw.get("created_at") or time.time()),
            "raw": raw,
        }

    def get_order_status(self, order_id: str) -> dict:
        self._require_private_ready()
        raw = self._signed_request("GET", f"/orders/{order_id}")
        return {
            "order_id": str(raw.get("id") or order_id),
            "status": str(raw.get("status") or "UNKNOWN"),
            "raw": raw,
        }

    def cancel_order(self, order_id: str) -> dict:
        self._require_private_ready()
        raw = self._signed_request("DELETE", f"/orders/{order_id}")
        return {
            "order_id": str(order_id),
            "status": "CANCEL_REQUESTED",
            "raw": raw,
        }

    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        self._require_private_ready()
        raw = self._signed_request("GET", "/orders?status=open")
        rows = raw if isinstance(raw, list) else []

        if symbol is not None:
            rows = [r for r in rows if str(r.get("product_id")) == str(symbol)]

        return [
            {
                "order_id": str(r.get("id") or "UNKNOWN"),
                "symbol": str(r.get("product_id") or ""),
                "side": str(r.get("side") or "").upper(),
                "quantity": self._safe_float(r.get("size")),
                "status": str(r.get("status") or "UNKNOWN"),
                "venue": "coinbase",
                "raw": r,
            }
            for r in rows
        ]

    def _require_private_ready(self) -> None:
        if self.cfg.auth_mode == "disabled":
            raise RuntimeError("Coinbase private API is disabled. Fail-closed.")

        if not self.is_healthy and self.last_error not in {None, "NOT_CONNECTED"}:
            raise RuntimeError(f"Coinbase adapter unhealthy: {self.last_error}")

        if self.cfg.auth_mode != "exchange_hmac":
            raise RuntimeError(f"Unsupported Coinbase auth_mode={self.cfg.auth_mode}")

    def _signed_request(
        self,
        method: str,
        path: str,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        body_text = json.dumps(json_body, separators=(",", ":")) if json_body else ""
        headers = self._build_exchange_hmac_headers(
            method=method,
            path=path,
            body_text=body_text,
        )

        url = self.cfg.api_base_url.rstrip("/") + path
        response = self.session.request(
            method=method.upper(),
            url=url,
            headers=headers,
            data=body_text if body_text else None,
            timeout=self.cfg.timeout_s,
            verify=self.cfg.verify_tls,
        )
        response.raise_for_status()

        if not response.text.strip():
            return {}
        return response.json()

    def _build_exchange_hmac_headers(
        self,
        method: str,
        path: str,
        body_text: str = "",
    ) -> dict[str, str]:
        if not self.cfg.api_passphrase:
            raise RuntimeError("Coinbase Exchange HMAC auth requires api_passphrase")

        try:
            secret_bytes = base64.b64decode(self.cfg.api_secret)
        except Exception as exc:
            raise RuntimeError(
                "Coinbase api_secret is not valid base64. "
                "This likely means you are not using Coinbase Exchange HMAC credentials."
            ) from exc

        timestamp = str(time.time())
        prehash = f"{timestamp}{method.upper()}{path}{body_text}"

        signature = hmac.new(
            secret_bytes,
            prehash.encode("utf-8"),
            hashlib.sha256,
        ).digest()

        return {
            "Content-Type": "application/json",
            "CB-ACCESS-KEY": self.cfg.api_key,
            "CB-ACCESS-SIGN": base64.b64encode(signature).decode("utf-8"),
            "CB-ACCESS-TIMESTAMP": timestamp,
            "CB-ACCESS-PASSPHRASE": self.cfg.api_passphrase,
        }

    @staticmethod
    def _safe_float(x: Any, default: float = 0.0) -> float:
        try:
            return float(x)
        except (TypeError, ValueError):
            return default