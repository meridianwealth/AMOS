from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
import requests

from adaptive_apex.runtime.reconcile import BrokerStateProvider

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

    # ---- endpoint-mapped methods (implement for your gateway) ----
    def _account_summary(self) -> Dict[str, Any]:
        # TODO: map to working account summary endpoint
        return {"equity": None, "cash": None, "currency": None}

    def _positions(self) -> List[Dict[str, Any]]:
        # TODO: map to working positions endpoint
        return []

    def _orders(self) -> List[Dict[str, Any]]:
        # TODO: map to working open orders endpoint
        return []

    def _fills_recent(self) -> List[Dict[str, Any]]:
        # TODO: map to working executions/fills endpoint
        return []

def _safe_json(r: requests.Response) -> Any:
    try:
        return r.json()
    except Exception:
        return None
