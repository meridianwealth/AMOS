import os
import time
import requests

from adaptive_apex.connectors.base import BaseConnector


class RedditAdapter(BaseConnector):
    name = "reddit"

    TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
    SEARCH_URL = "https://oauth.reddit.com/search"

    def __init__(self, config=None):
        super().__init__(config)
        cfg = config or {}

        self.client_id = (cfg.get("client_id") or os.getenv("REDDIT_CLIENT_ID") or "").strip()
        self.client_secret = (cfg.get("client_secret") or os.getenv("REDDIT_CLIENT_SECRET") or "").strip()
        self.username = (cfg.get("username") or os.getenv("REDDIT_USERNAME") or "").strip()
        self.password = (cfg.get("password") or os.getenv("REDDIT_PASSWORD") or "").strip()
        self.user_agent = (
            cfg.get("user_agent")
            or os.getenv("REDDIT_USER_AGENT")
            or "AdaptiveApex/1.0 by u/your_username"
        ).strip()

        missing = [
            name for name, value in {
                "REDDIT_CLIENT_ID": self.client_id,
                "REDDIT_CLIENT_SECRET": self.client_secret,
                "REDDIT_USERNAME": self.username,
                "REDDIT_PASSWORD": self.password,
            }.items() if not value
        ]
        if missing:
            raise ValueError(f"Missing Reddit credentials: {', '.join(missing)}")

        self._access_token = None
        self._token_expiry_ts = 0.0

    def get_capabilities(self):
        return {
            "market_data": False,
            "sentiment": True,
            "execution": False,
        }

    def _get_access_token(self) -> str:
        now = time.time()
        if self._access_token and now < self._token_expiry_ts - 30:
            return self._access_token

        r = requests.post(
            self.TOKEN_URL,
            auth=(self.client_id, self.client_secret),
            data={
                "grant_type": "password",
                "username": self.username,
                "password": self.password,
            },
            headers={
                "User-Agent": self.user_agent,
            },
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()

        token = data.get("access_token")
        expires_in = int(data.get("expires_in", 3600))
        if not token:
            raise ValueError(f"Reddit token response missing access_token: {data}")

        self._access_token = token
        self._token_expiry_ts = now + expires_in
        return token

    @staticmethod
    def _query_for_symbol(symbol: str) -> str:
        return symbol.replace("-USD", "").replace("-", "")

    @staticmethod
    def _simple_sentiment_score(text: str) -> float:
        text_l = text.lower()
        positive = [
            "bull", "bullish", "buy", "moon", "pump", "breakout", "strong", "uptrend",
        ]
        negative = [
            "bear", "bearish", "sell", "dump", "crash", "weak", "downtrend", "rug",
        ]

        pos = sum(1 for w in positive if w in text_l)
        neg = sum(1 for w in negative if w in text_l)

        total = pos + neg
        if total == 0:
            return 0.0
        return (pos - neg) / total

    def get_market_event(self, symbol: str):
        token = self._get_access_token()
        query = self._query_for_symbol(symbol)

        r = requests.get(
            self.SEARCH_URL,
            params={
                "q": query,
                "sort": "new",
                "limit": 25,
                "type": "link",
                "restrict_sr": False,
            },
            headers={
                "Authorization": f"bearer {token}",
                "User-Agent": self.user_agent,
            },
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()

        children = data.get("data", {}).get("children", [])
        posts = [c.get("data", {}) for c in children]

        combined_text = " ".join(
            f"{p.get('title', '')} {p.get('selftext', '')}" for p in posts
        ).strip()

        sentiment_score = self._simple_sentiment_score(combined_text)
        mention_count = len(posts)

        # Keep compatibility with current runner by returning quote-like fields.
        # This is a temporary bridge for adapter testing only.
        last = float(mention_count)
        return {
            "event_id": f"reddit-{symbol}-{int(time.time() * 1000)}",
            "ts": time.time(),
            "symbol": symbol,
            "source": "reddit",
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