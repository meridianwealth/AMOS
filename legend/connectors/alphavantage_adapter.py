import os
import time
import requests

from adaptive_apex.connectors.base import BaseConnector


class AlphaVantageAdapter(BaseConnector):
    name = "alpha_vantage"
    BASE_URL = "https://www.alphavantage.co/query"

    def __init__(self, config=None):
        super().__init__(config)
        self.api_key = (
            (config or {}).get("api_key")
            or os.getenv("ALPHAVANTAGE_API_KEY")
            or os.getenv("ALPHA_VANTAGE_API_KEY")
        )
        if not self.api_key:
            raise ValueError("Missing Alpha Vantage API key. Set ALPHAVANTAGE_API_KEY.")

    def get_capabilities(self):
        return {
            "market_data": True,
            "execution": False,
        }

    @staticmethod
    def _to_alpha_symbol(symbol: str) -> str:
        # Internal symbols like BTC-USD stay readable here.
        # Alpha Vantage crypto endpoint uses from/to currencies.
        return symbol

    def get_market_event(self, symbol: str):
        if "-" not in symbol:
            raise ValueError(f"Expected internal symbol like BTC-USD, got {symbol}")

        from_sym, to_sym = symbol.split("-", 1)

        r = requests.get(
            self.BASE_URL,
            params={
                "function": "CURRENCY_EXCHANGE_RATE",
                "from_currency": from_sym,
                "to_currency": to_sym,
                "apikey": self.api_key,
            },
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()

        fx = data.get("Realtime Currency Exchange Rate", {})
        rate = fx.get("5. Exchange Rate")

        if rate is None:
            note = data.get("Note")
            error = data.get("Error Message")
            info = data.get("Information")
            raise ValueError(
                f"Alpha Vantage returned no usable rate for {symbol}. "
                f"note={note} error={error} info={info} raw_keys={list(data.keys())}"
            )

        last = float(rate)

        # No real bid/ask in this endpoint, so use synthetic flat quote for adapter testing only.
        bid = last
        ask = last
        mid = last

        return {
            "event_id": f"alphavantage-{symbol}-{int(time.time() * 1000)}",
            "ts": time.time(),
            "symbol": symbol,
            "source": "alpha_vantage",
            "quote": {
                "bid": bid,
                "ask": ask,
                "mid": mid,
                "last": last,
            },
        }