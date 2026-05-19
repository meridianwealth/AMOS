import os
import requests
from dataclasses import dataclass
from typing import Any, Dict, Optional, List
import time


"""
IBKR Client Portal Gateway Adapter (Scaffold, Fail-Closed)

Assumes IBKR Client Portal Gateway is running locally.
This module is a minimal connector scaffold: health checks + basic market snapshot + place order endpoints.
Trading must still pass internal gates (EQS/Entropy/Overfit/etc.) in the decision spine.
"""

@dataclass
class IBKRConfig:
    gateway_url: str
    timeout_s: int = 10
    verify_tls: bool = False

class IBKRAdapter:
    def __init__(self, cfg: IBKRConfig):
        self.cfg = cfg
        self.s = requests.Session()
        self.s.verify = cfg.verify_tls

    def _url(self, path: str) -> str:
        return self.cfg.gateway_url.rstrip("/") + path

    # -------- Health --------
    def tickle(self) -> Dict[str, Any]:
        r = self.s.get(self._url("/v1/api/tickle"), timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    def is_authenticated(self) -> bool:
        r = self.s.get(self._url("/v1/api/iserver/auth/status"), timeout=self.cfg.timeout_s)
        r.raise_for_status()
        j = r.json()
        return bool(j.get("authenticated"))

    def get_market_event(self, symbol: str, conid: Optional[str] = None) -> Dict[str, Any]:
        if conid is None:
            raise ValueError(f"IBKR get_market_event requires a conid for symbol={symbol}")

        snap = self.snapshot([conid], fields="31,84,86")
        if not snap:
            raise ValueError(f"No snapshot data returned for symbol={symbol}, conid={conid}")

        row = snap[0]

        def _to_float(v):
            if v is None:
                return None
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).replace(",", "").strip()
            if not s:
                return None
            return float(s)

        last = _to_float(row.get("31"))
        bid = _to_float(row.get("84"))
        ask = _to_float(row.get("86"))

        if bid is None:
            bid = last
        if ask is None:
            ask = last

        ts = row.get("_updated") or row.get("timestamp") or str(time.time())

        quote = normalize_quote(
            symbol=symbol,
            bid=bid,
            ask=ask,
            last=last,
            ts_utc=str(ts),
        )

        return {
            "event_id": f"ibkr-{symbol}-{int(time.time() * 1000)}",
            "ts": time.time(),
            "symbol": symbol,
            "source": "ibkr",
            "quote": {
                "bid": quote["bid"],
                "ask": quote["ask"],
                "mid": quote["mid"],
                "last": quote["last"],
            },
            "spread_bps": quote["spread_bps"],
            "raw_snapshot": row,
            "conid": conid,
        }

    def heartbeat(self) -> Dict[str, Any]:
        r = self.s.get(self._url("/v1/api/iserver/heartbeat"), timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    # -------- Market data (minimal) --------
    def search_contract(self, symbol: str, sec_type: str = "STK") -> Any:
        r = self.s.get(self._url("/v1/api/iserver/secdef/search"),
                       params={"symbol": symbol, "secType": sec_type},
                       timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    def snapshot(self, conids: List[str], fields: str = "31,84,86") -> Any:
        r = self.s.get(self._url("/v1/api/iserver/marketdata/snapshot"),
                       params={"conids": ",".join(conids), "fields": fields},
                       timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    # -------- Orders (minimal) --------
    def place_order(self, account_id: str, order: Dict[str, Any]) -> Any:
        r = self.s.post(self._url(f"/v1/api/iserver/account/{account_id}/order"),
                        json=order, timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    def reply(self, reply_id: str, confirmed: bool = True) -> Any:
        r = self.s.post(self._url(f"/v1/api/iserver/reply/{reply_id}"),
                        json={"confirmed": bool(confirmed)}, timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

def normalize_quote(symbol: str, bid: Optional[float], ask: Optional[float], last: Optional[float], ts_utc: str) -> Dict[str, Any]:
    mid = None
    spread_bps = None
    if bid and ask and bid > 0 and ask > 0:
        mid = (bid + ask) / 2.0
        spread_bps = (ask - bid) / mid * 10000.0 if mid else None
    return {
        "ts": ts_utc,
        "symbol": symbol,
        "bid": bid,
        "ask": ask,
        "last": last,
        "mid": mid,
        "spread_bps": spread_bps,
        "source": "IBKR"
    }