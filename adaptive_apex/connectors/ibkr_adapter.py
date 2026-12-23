import os
import requests
from dataclasses import dataclass
from typing import Any, Dict, Optional, List
import time
from adaptive_apex.contracts import origin_time as _origin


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
    # Seconds between session keepalives. IBKR's Client Portal Gateway lapses
    # an idle iserver session; /tickle is the documented keepalive. 60s is
    # deliberately well inside the gateway's own tolerance rather than tuned
    # to its edge — a keepalive that only just makes it is not a keepalive.
    keepalive_interval_s: float = 60.0

class IBKRAdapter:
    """
    SESSION LIVENESS (added 2026-08-05): the iserver session is NOT durable.
    Observed directly: a session that reported `authenticated: true`
    immediately after a gateway restart was `authenticated: false` a few
    minutes later, and `POST /iserver/reauthenticate` returned "triggered"
    without reviving it — only a fresh browser login restored it
    (STRATEGY_HISTORY.md §32).

    `/tickle` is the documented keepalive, and before this change the
    adapter called it exactly once, inside `LiveIBKRAdapter.connect()`, and
    never again. Nothing kept the session alive. The `heartbeat()` method
    below was very likely intended as this keepalive but pointed at
    `/iserver/heartbeat`, which does not exist (it 404s live — see the
    method's own note), so it never worked as one.

    Why this matters beyond convenience: the authorized probe-trade sequence
    is buy -> confirm fill -> immediately sell. A session lapsing BETWEEN the
    buy filling and the sell submitting leaves a real, unintended open
    position with no working connection to close it. That is a materially
    worse outcome than the stalls already observed, which is why the
    keepalive is a precondition for the trade rather than a follow-up to it.

    The clock is injected (`clock`) rather than read directly, so the
    interval logic is deterministic and testable without sleeping — the same
    posture the rest of this codebase takes toward wall-clock reads.
    """

    def __init__(self, cfg: IBKRConfig, clock=None):
        self.cfg = cfg
        self.s = requests.Session()
        self.s.verify = cfg.verify_tls
        self._clock = clock or time.time
        # None means "never tickled", which is distinct from "tickled long
        # ago" — the first keepalive() must always fire rather than compare
        # against a fabricated zero.
        self._last_tickle_ts: Optional[float] = None

    def _url(self, path: str) -> str:
        return self.cfg.gateway_url.rstrip("/") + path

    # -------- Health --------
    def tickle(self) -> Dict[str, Any]:
        r = self.s.get(self._url("/v1/api/tickle"), timeout=self.cfg.timeout_s)
        r.raise_for_status()
        self._last_tickle_ts = self._clock()
        return r.json()

    def seconds_since_tickle(self) -> Optional[float]:
        """None if never tickled."""
        if self._last_tickle_ts is None:
            return None
        return self._clock() - self._last_tickle_ts

    def keepalive(self, force: bool = False) -> bool:
        """Tickle iff the keepalive interval has elapsed. Returns whether it
        actually tickled.

        Safe to call as often as you like — in a fill-polling loop, between
        order legs, anywhere a gap in activity could let the session lapse.
        Cheap when it decides not to fire (no network call at all).

        Errors are NOT swallowed. A failing keepalive means the session is
        in trouble, and during a live order sequence that is precisely the
        moment to stop rather than keep polling against a dead session.
        """
        if force or self._last_tickle_ts is None:
            self.tickle()
            return True
        if (self._clock() - self._last_tickle_ts) >= self.cfg.keepalive_interval_s:
            self.tickle()
            return True
        return False

    def is_authenticated(self) -> bool:
        r = self.s.get(self._url("/v1/api/iserver/auth/status"), timeout=self.cfg.timeout_s)
        r.raise_for_status()
        j = r.json()
        return bool(j.get("authenticated"))

    def get_market_event(self, symbol: str, conid: Optional[str] = None) -> Dict[str, Any]:
        if conid is None:
            raise ValueError(f"IBKR get_market_event requires a conid for symbol={symbol}")

        # F268 / CL-1202: field 6509 (the quote's grade) is asked for, so the
        # live adapter's `quote_mode` is the venue's answer, never a None the
        # request made certain.
        snap = self.snapshot([conid], fields="31,84,86,6509")
        if not snap:
            raise ValueError(f"No snapshot data returned for symbol={symbol}, conid={conid}")

        row = snap[0]

        # F268 / CL-1333, CL-1332 (research/R-F268-ibkr-quote-parse.md): each
        # field read by the ONE IBKR price rule (`connectors/ibkr_price`), the
        # prefix kept as the kind: a last of 'C38.27' (previous close) or
        # 'N/A' is no live trade and no longer discards a two-sided quote. A
        # missing bid or ask stays MISSING: it is never made up from the last
        # trade, so a last-only snapshot is no zero-width two-sided quote.
        from adaptive_apex.connectors.ibkr_price import parse_price
        last, last_kind = parse_price(row.get("31"))
        if last_kind != "last":
            last = None
        bid, bid_kind = parse_price(row.get("84"))
        ask, ask_kind = parse_price(row.get("86"))
        bid = bid if bid_kind == "last" else None
        ask = ask if ask_kind == "last" else None

        ts = row.get("_updated") or row.get("timestamp") or str(time.time())

        quote = normalize_quote(
            symbol=symbol,
            bid=bid,
            ask=ask,
            last=last,
            ts_utc=str(ts),
        )

        event = {
            "event_id": f"ibkr-{symbol}-{int(time.time() * 1000)}",
            "symbol": symbol,
            "source": "ibkr",
            "quote": {
                "bid": quote["bid"],
                "ask": quote["ask"],
                "mid": quote["mid"],
                "last": quote["last"],
                "last_kind": last_kind,
            },
            "spread_bps": quote["spread_bps"],
            "raw_snapshot": row,
            "conid": conid,
        }
        # F14 / CL-72: `ts` is the ORIGIN time, never our poll; our clock
        # rides as `observed_at` (`contracts/origin_time.py`).
        if getattr(self, "_origin_seen", None) is None:
            self._origin_seen = _origin.UnchangedSince()
        # IBKR's snapshot carries `_updated`, the venue's own update
        # time in epoch ms: a VENUE_TIME origin where present.
        return _origin.stamp(
            event, observed_at=time.time(),
            venue_time=_origin.venue_time_ms(row.get("_updated")),
            content=row, tracker=self._origin_seen, key=symbol)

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

    def history(self, conid: str, bar: str, period: str = "1d",
                outside_rth: bool = False) -> Any:
        """GET /iserver/marketdata/history — historical OHLC bars.

        `bar` is IBKR's own size string (e.g. "1min", "5min", "1h", "1d"),
        `period` how far back to request (e.g. "1d", "1w", "1y"). Per IBKR's
        Web API docs (interactivebrokers.com/campus, verified 2026-07-31,
        not yet exercised against a live gateway): GET-mode requests are
        capped at 5 concurrent per session.
        """
        r = self.s.get(self._url("/v1/api/iserver/marketdata/history"),
                       params={"conid": conid, "bar": bar, "period": period,
                               "outsideRth": str(outside_rth).lower()},
                       timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    # -------- Orders (minimal) --------
    def contract_info_and_rules(self, conid: str) -> Any:
        """GET /iserver/contract/{conid}/info-and-rules — the contract's own
        order rules, including `tifTypes` (e.g. "OPG/LIMIT,MARKET,a"). CL-479
        reads it before sending a market-on-open order (IBKR OpenAPI, read
        2026-11-02)."""
        r = self.s.get(self._url(f"/v1/api/iserver/contract/{conid}/info-and-rules"),
                       timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    def place_order(self, account_id: str, order: Dict[str, Any]) -> Any:
        r = self.s.post(self._url(f"/v1/api/iserver/account/{account_id}/orders"),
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