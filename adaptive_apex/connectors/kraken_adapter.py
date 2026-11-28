"""
adaptive_apex/connectors/kraken_adapter.py

Kraken connector.

CURRENT CAPABILITIES: read-only market data via Kraken's PUBLIC ticker endpoint.
No authentication required for current functionality.

FUTURE CAPABILITIES: authenticated operations (orders, balances) will require
KRAKEN_API_KEY and KRAKEN_API_SECRET environment variables. Credentials are
loaded lazily in __init__ and validated only when an authenticated method is
actually called — importing this module never crashes on missing credentials.

CREDENTIAL HANDLING:
    Never put credentials in system.yaml or any versioned file.
    Use a gitignored .env file or shell environment variables.
"""

from __future__ import annotations

import os
import time
from adaptive_apex.contracts import origin_time as _origin
from typing import Optional

import requests

from adaptive_apex.connectors.base import BaseConnector


class KrakenAdapter(BaseConnector):
    name = "kraken"

    PUBLIC_TICKER_URL = "https://api.kraken.com/0/public/Ticker"
    PRIVATE_BASE_URL = "https://api.kraken.com/0/private"  # for future use

    def __init__(self, config: object = None) -> None:
        """
        Args:
            config: Accepted for factory-pattern compatibility with
                    other adapters. Currently unused — Kraken credentials
                    come from environment variables, and public endpoints
                    require no config. Reserved for future use.
        """
        self._config = config
        # Loaded lazily — module import never crashes on missing credentials.
        # Validation happens in _require_credentials(), called only by
        # authenticated methods (none implemented yet).
        self._api_key: Optional[str] = os.environ.get("KRAKEN_API_KEY")
        self._api_secret: Optional[str] = os.environ.get("KRAKEN_API_SECRET")

    def get_capabilities(self) -> dict:
        return {
            "market_data": True,
            "execution": False,  # not implemented yet
        }

    def _require_credentials(self) -> tuple[str, str]:
        """
        Call from any method that needs authenticated access.
        Raises immediately and clearly if credentials are missing.
        """
        if not self._api_key or not self._api_secret:
            raise RuntimeError(
                "Kraken authenticated operation requires KRAKEN_API_KEY "
                "and KRAKEN_API_SECRET environment variables. "
                "Set them in your .env file or shell before invoking "
                "any authenticated method."
            )
        return self._api_key, self._api_secret

    @staticmethod
    def _to_kraken_symbol(symbol: str) -> str:
        # Internal symbol style: BTC-USD, ETH-USD, SOL-USD
        mapping = {
            "BTC-USD": "XXBTZUSD",
            "ETH-USD": "XETHZUSD",
            "SOL-USD": "SOLUSD",
        }
        return mapping.get(symbol, symbol.replace("-", ""))

    def get_market_event(self, symbol: str) -> dict:
        """
        PUBLIC endpoint — no authentication required.
        Returns a market event dict for the given symbol.
        """
        venue_symbol = self._to_kraken_symbol(symbol)

        r = requests.get(
            self.PUBLIC_TICKER_URL,
            params={"pair": venue_symbol},
            timeout=10,
            headers={"User-Agent": "AdaptiveApex/1.0"},
        )
        r.raise_for_status()
        data = r.json()

        errors = data.get("error", [])
        if errors:
            raise ValueError(f"Kraken returned error for {symbol}: {errors}")

        result = data.get("result", {})
        if not result:
            raise ValueError(
                f"No Kraken result for symbol={symbol}, pair={venue_symbol}"
            )

        pair_key, pair_data = next(iter(result.items()))

        bid = float(pair_data["b"][0])
        ask = float(pair_data["a"][0])
        last = float(pair_data["c"][0])
        mid = (bid + ask) / 2.0

        event = {
            "event_id": f"kraken-{symbol}-{int(time.time() * 1000)}",
            "symbol": symbol,
            "source": "kraken",
            # Apex's live/paper orders against Kraken are market orders.
            "liquidity_role": "taker",
            "quote": {
                "bid": bid,
                "ask": ask,
                "mid": mid,
                "last": last,
            },
            "venue_symbol": venue_symbol,
            "venue_pair_key": pair_key,
        }
        # F14 / CL-72: `ts` is the ORIGIN time, never our poll; our clock
        # rides as `observed_at` (`contracts/origin_time.py`).
        if getattr(self, "_origin_seen", None) is None:
            self._origin_seen = _origin.UnchangedSince()
        return _origin.stamp(event, observed_at=time.time(),
                             content=pair_data,
                             tracker=self._origin_seen, key=symbol)