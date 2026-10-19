import time
from adaptive_apex.contracts import origin_time as _origin
from datetime import datetime, timezone

import requests

from adaptive_apex.connectors.base import BaseConnector


class BinanceAdapter(BaseConnector):
    name = "binance"
    BASE_URL = "https://api.binance.com/api/v3/ticker/bookTicker"
    #: REMOVED 2026-09-26 (CP-VENDOR-1). A bar endpoint on a
    #: trading adapter is a second history channel waiting for
    #: a caller. `get_ohlcv` below raises and says where to go.

    def get_capabilities(self):
        return {
            "market_data": True,
            "execution": False,
        }

    @staticmethod
    def _to_binance_symbol(symbol: str) -> str:
        if symbol.endswith("-USD"):
            base = symbol[:-4]
            return f"{base}USDT"
        return symbol.replace("-", "")

    def get_market_event(self, symbol: str):
        venue_symbol = self._to_binance_symbol(symbol)

        r = requests.get(self.BASE_URL, params={"symbol": venue_symbol}, timeout=10)
        r.raise_for_status()
        data = r.json()

        bid = float(data["bidPrice"])
        ask = float(data["askPrice"])
        mid = (bid + ask) / 2.0

        event = {
            "event_id": f"binance-{symbol}-{int(time.time() * 1000)}",
            "symbol": symbol,
            "source": "binance",
            "quote": {
                "bid": bid,
                "ask": ask,
                "mid": mid,
                "last": mid,
            },
            "venue_symbol": venue_symbol,
        }
        # F14 / CL-72: `ts` is the ORIGIN time, never our poll; our clock
        # rides as `observed_at` (`contracts/origin_time.py`).
        if getattr(self, "_origin_seen", None) is None:
            self._origin_seen = _origin.UnchangedSince()
        return _origin.stamp(event, observed_at=time.time(),
                             content=data,
                             tracker=self._origin_seen, key=symbol)

    def fetch_klines(
        self,
        symbol: str,
        interval: str,
        start_time_ms: int | None = None,
        end_time_ms: int | None = None,
        limit: int = 1000,
    ) -> list[dict]:
        """
        Fetch OHLCV klines from Binance's public klines endpoint.

        Single call. Returns at most `limit` candles (Binance hard cap = 1000).
        For ranges that need more, the caller paginates by advancing
        start_time_ms past the last returned candle's open_time.

        Args:
            symbol: internal symbol (e.g. "BTC-USD"); translated to Binance pair.
            interval: Binance interval string ("1m","5m","15m","30m","1h",
                "2h","4h","6h","8h","12h","1d","3d","1w","1M").
            start_time_ms: optional UTC Unix epoch milliseconds.
            end_time_ms:   optional UTC Unix epoch milliseconds.
            limit:         number of candles, max 1000.

        Returns list of OHLCV dicts:
            {"ts": datetime (UTC), "open": float, "high": float,
             "low": float, "close": float, "volume": float}
        """
        raise NotImplementedError(
            "CP-VENDOR-1: this is a TRADING adapter and it cannot serve "
            "history. Bars come from adaptive_apex/data_vendors/"
            "market_data.py, the single history channel, which is what "
            "writes the disposable cache and the provenance sidecar and "
            "what applies the .CC routing rule. A fetch here would bypass "
            "all three, and it had zero callers when this was closed "
            "(2026-09-26) — the risk the row named was a FUTURE caller, "
            "which is you. If you need bars, call get_bars.")

        params: dict = {
            "symbol": self._to_binance_symbol(symbol),
            "interval": interval,
            "limit": min(limit, 1000),
        }
        if start_time_ms is not None:
            params["startTime"] = int(start_time_ms)
        if end_time_ms is not None:
            params["endTime"] = int(end_time_ms)

        r = requests.get(
            "",  # unreachable: get_ohlcv raises above
            params=params,
            timeout=15,
            headers={"User-Agent": "AdaptiveApex/1.0"},
        )
        r.raise_for_status()
        data = r.json()

        bars = []
        for row in data:
            # Binance kline row:
            # [open_time_ms, open, high, low, close, volume, close_time_ms,
            #  quote_asset_volume, num_trades, taker_buy_base, taker_buy_quote, ignore]
            bars.append({
                "ts": datetime.fromtimestamp(int(row[0]) / 1000.0, tz=timezone.utc),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": float(row[5]),
            })
        return bars