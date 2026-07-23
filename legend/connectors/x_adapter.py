import os
import time
import requests

from adaptive_apex.connectors.base import BaseConnector


class XAdapter(BaseConnector):
    name = "x"
    SEARCH_URL = "https://api.x.com/2/tweets/search/recent"

    def __init__(self, config=None):
        super().__init__(config)
        cfg = config or {}
        self.bearer_token = (
            cfg.get("bearer_token")
            or os.getenv("X_BEARER_TOKEN")
            or os.getenv("TWITTER_BEARER_TOKEN")
            or ""
        ).strip()
        if not self.bearer_token:
            raise ValueError("Missing X bearer token. Set X_BEARER_TOKEN.")

    def get_capabilities(self):
        return {
            "market_data": False,
            "sentiment": True,
            "execution": False,
        }

    @staticmethod
    def _query_for_symbol(symbol: str) -> str:
        # BTC-USD -> BTC, ETH-USD -> ETH
        base = symbol.split("-", 1)[0]
        return f"({base} OR ${base}) -is:retweet lang:en"

    @staticmethod
    def _simple_sentiment_score(text: str) -> float:
        text_l = text.lower()
        positive = ["bull", "bullish", "buy", "moon", "pump", "breakout", "strong", "uptrend"]
        negative = ["bear", "bearish", "sell", "dump", "crash", "weak", "downtrend", "rug"]

        pos = sum(1 for w in positive if w in text_l)
        neg = sum(1 for w in negative if w in text_l)

        total = pos + neg
        if total == 0:
            return 0.0
        return (pos - neg) / total

    def get_market_event(self, symbol: str):
        query = self._query_for_symbol(symbol)

        r = requests.get(
            self.SEARCH_URL,
            params={
                "query": query,
                "max_results": 25,
                "tweet.fields": "created_at,lang,public_metrics",
            },
            headers={
                "Authorization": f"Bearer {self.bearer_token}",
                "User-Agent": "AdaptiveApex/1.0",
            },
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()

        tweets = data.get("data", []) or []
        combined_text = " ".join(t.get("text", "") for t in tweets).strip()

        sentiment_score = self._simple_sentiment_score(combined_text)
        mention_count = len(tweets)

        # Temporary bridge to current runner: use mention count as flat quote-like value.
        # This is for adapter validation only, not real trading pricing.
        last = float(mention_count)

        return {
            "event_id": f"x-{symbol}-{int(time.time() * 1000)}",
            "ts": time.time(),
            "symbol": symbol,
            "source": "x",
            "quote": {
                "bid": last,
                "ask": last,
                "mid": last,
                "last": last,
            },
            "sentiment_score": sentiment_score,
            "mention_count": mention_count,
            "query": query,
        }