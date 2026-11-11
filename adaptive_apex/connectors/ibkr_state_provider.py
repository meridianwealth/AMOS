from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
import requests

from adaptive_apex.runtime.reconcile import BrokerStateProvider
from adaptive_apex.connectors.ibkr_session import body_error, http_error

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

@dataclass
class IBKRStateConfig:
    gateway_url: str
    timeout_s: int = 10
    verify_tls: bool = False
    account_id: Optional[str] = None

class IBKRStateProvider(BrokerStateProvider):
    """Scaffold for 'full state endpoints'. Map the correct endpoints for your gateway in the methods below."""

    def __init__(self, cfg: IBKRStateConfig):
        self.cfg = cfg
        self.s = requests.Session()
        self.s.verify = cfg.verify_tls

    def _url(self, path: str) -> str:
        return self.cfg.gateway_url.rstrip("/") + path

    # ---- required interface ----
    def get_broker_state(self) -> Dict[str, Any]:
        account = self._account_summary()
        positions = self._positions()
        orders = self._orders()
        fills = self._fills_recent()
        return {"ts": utc_now_iso(), "account": account, "positions": positions, "orders": orders, "fills": fills}

    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        # Replace with correct cancel endpoint for your gateway.
        r = self.s.delete(self._url(f"/v1/api/iserver/account/orders/{order_id}"), timeout=self.cfg.timeout_s)
        return {"ok": r.status_code < 400, "status": r.status_code, "json": _safe_json(r), "text": r.text if r.status_code>=400 else None}

    def cancel_all_orders_for_symbol(self, symbol: str) -> Dict[str, Any]:
        st = self.get_broker_state()
        out = {"ok": True, "symbol": symbol, "canceled": [], "errors": []}
        for o in st.get("orders", []):
            if str(o.get("symbol", "")).upper() == symbol.upper():
                oid = str(o.get("order_id"))
                res = self.cancel_order(oid)
                if res.get("ok"):
                    out["canceled"].append(oid)
                else:
                    out["errors"].append({"order_id": oid, "res": res})
                    out["ok"] = False
        return out

    # ---- endpoint-mapped methods ----
    #
    # Mapped against IBKR's published Web API docs (interactivebrokers.com/
    # campus, verified 2026-07-31) - NOT yet exercised against a live
    # gateway. Treat as a documented-but-unverified mapping, the same status
    # EODHD's adapter carried before its own live sample-pull: a live
    # connectivity test is what actually confirms these paths and response
    # shapes, not this comment.
    #
    # F72 / CL-530 (2026-11-11): every read below RAISES on a failed answer
    # (`ibkr_session.http_error`: 401/403 `NotAuthenticated`, 429/5xx
    # TRANSIENT, other 4xx UNCLASSIFIED) instead of returning an empty list or
    # a None summary. An empty answer from a logged-out gateway read as an
    # account with no fills, positions or orders: the fill capture wrote IBKR
    # OK over fifteen days of 401s, and the live reconcile would have compared
    # our book against a picture the venue never gave. `LiveBot.reconcile`
    # already catches a raised read and holds (RECONCILE_FAILED). A method
    # with no account id configured still answers without asking: that is a
    # read not made, not a read that failed.
    def _account_summary(self) -> Dict[str, Any]:
        # GET /portfolio/{accountId}/summary
        if not self.cfg.account_id:
            return {"equity": None, "cash": None, "currency": None}
        r = self.s.get(self._url(f"/v1/api/portfolio/{self.cfg.account_id}/summary"),
                        timeout=self.cfg.timeout_s)
        if r.status_code >= 400:
            raise http_error(r.status_code, "portfolio/summary")
        data = _safe_json(r) or {}
        _raise_body(data, "portfolio/summary")
        equity = data.get("netliquidation", {}).get("amount")
        cash = data.get("totalcashvalue", {}).get("amount")
        currency = data.get("netliquidation", {}).get("currency")
        return {"equity": equity, "cash": cash, "currency": currency}

    def _positions(self) -> List[Dict[str, Any]]:
        # GET /portfolio/{accountId}/positions/{pageId} - /portfolio/accounts
        # must be called first per IBKR's docs to initialize the session's
        # portfolio context before position queries return real data.
        if not self.cfg.account_id:
            return []
        self.s.get(self._url("/v1/api/portfolio/accounts"), timeout=self.cfg.timeout_s)
        r = self.s.get(
            self._url(f"/v1/api/portfolio/{self.cfg.account_id}/positions/0"),
            timeout=self.cfg.timeout_s,
        )
        if r.status_code >= 400:
            raise http_error(r.status_code, "portfolio/positions")
        data = _safe_json(r) or []
        _raise_body(data, "portfolio/positions")
        return data

    def _orders(self) -> List[Dict[str, Any]]:
        # GET /iserver/account/orders
        r = self.s.get(self._url("/v1/api/iserver/account/orders"), timeout=self.cfg.timeout_s)
        if r.status_code >= 400:
            raise http_error(r.status_code, "iserver/account/orders")
        data = _safe_json(r) or {}
        _raise_body(data, "iserver/account/orders")
        return data.get("orders", []) if isinstance(data, dict) else (data or [])

    def _fills_recent(self) -> List[Dict[str, Any]]:
        # GET /iserver/account/trades - up to 7 prior days; omit `days` for
        # current-day executions only, per IBKR's docs.
        return self.fills_recent(days=None)

    def fills_recent(self, *, days: Optional[int] = None) -> List[Dict[str, Any]]:
        """The account's executions: today's when `days` is None, else the
        last `days` (the venue's maximum is 7). A read; it places nothing.
        F72 / CL-227: the fill capture asks for the maximum so a missed cycle
        inside a week loses nothing."""
        params = {"days": int(days)} if days else None
        r = self.s.get(self._url("/v1/api/iserver/account/trades"),
                       params=params, timeout=self.cfg.timeout_s)
        if r.status_code >= 400:
            raise http_error(r.status_code, "iserver/account/trades")
        data = _safe_json(r) or []
        _raise_body(data, "iserver/account/trades")
        return data

def _raise_body(data: Any, endpoint: str) -> None:
    err = body_error(data, endpoint)
    if err is not None:
        raise err

def _safe_json(r: requests.Response) -> Any:
    try:
        return r.json()
    except Exception:
        return None
