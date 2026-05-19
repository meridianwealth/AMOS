import time
import requests

from adaptive_apex.connectors.base import BaseConnector


class BinanceAdapter(BaseConnector):
    name = "binance"
    BASE_URL = "https://api.binance.com/api/v3/ticker/bookTicker"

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

        return {
            "event_id": f"binance-{symbol}-{int(time.time() * 1000)}",
            "ts": time.time(),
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
    