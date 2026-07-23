import time
import requests

from adaptive_apex.connectors.base import BaseConnector


class YahooAdapter(BaseConnector):
    name = "yahoo"

    QUOTE_URL = "https://query1.finance.yahoo.com/v7/finance/quote"

    def get_capabilities(self):
        return {
            "market_data": True,
            "execution": False,
        }

    def get_market_event(self, symbol: str):
        # Yahoo already uses BTC-USD format for crypto
        venue_symbol = symbol

        r = requests.get(
            self.QUOTE_URL,
            params={"symbols": venue_symbol},
            timeout=10,
            headers={"User-Agent": "AdaptiveApex/1.0"},
        )
        r.raise_for_status()
        data = r.json()

        results = data.get("quoteResponse", {}).get("result", [])
        if not results:
            raise ValueError(f"No Yahoo data for symbol={venue_symbol}")

        q = results[0]

        bid = q.get("bid")
        ask = q.get("ask")
        last = q.get("regularMarketPrice")

        # Fallback if bid/ask missing (common on Yahoo)
        if bid is None or ask is None:
            if last is None:
                raise ValueError(f"No usable price for symbol={venue_symbol}")
            bid = last
            ask = last

        bid = float(bid)
        ask = float(ask)
        mid = (bid + ask) / 2.0
        last = float(last if last is not None else mid)

        return {
            "event_id": f"yahoo-{symbol}-{int(time.time() * 1000)}",
            "ts": time.time(),
            "symbol": symbol,
            "source": "yahoo",
            "quote": {
                "bid": bid,
                "ask": ask,
                "mid": mid,
                "last": last,
            },
            "venue_symbol": venue_symbol,
        }