import requests
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

# Coinbase Exchange REST API base URL (public market data)
# Docs: /products/{product_id}/ticker and /products/{product_id}/candles
# (Used for read-only shadow mode)
@dataclass
class CoinbaseConfig:
    base_url: str = "https://api.exchange.coinbase.com"
    timeout_s: int = 10

class CoinbaseAdapter:
    """
    Coinbase Exchange API adapter (market data only).
    - get_ticker: bid/ask/last/volume
    - get_candles: OHLCV candles (e.g. daily, 5m, etc.)
    """
    def __init__(self, cfg: CoinbaseConfig = CoinbaseConfig()):
        self.cfg = cfg
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": "adaptive_apex/coinbase-shadow"})

    def _url(self, path: str) -> str:
        return self.cfg.base_url.rstrip("/") + path

    def get_ticker(self, product_id: str) -> Dict[str, Any]:
        r = self.s.get(self._url(f"/products/{product_id}/ticker"), timeout=self.cfg.timeout_s)
        r.raise_for_status()
        return r.json()

    def get_candles(
        self,
        product_id: str,
        granularity: int = 300,
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: int = 300,
    ) -> List[list]:
        """
        Fetch candles for a product.

        Returns a list of rows:
          [time, low, high, open, close, volume]

        Notes:
        - Coinbase Exchange candles API typically supports granularity in seconds (60, 300, 900, 3600, 21600, 86400).
        - Some variants ignore start/end and use a default window; we handle both.
        """
        # Choose base URL depending on how your adapter is set up
        # If your adapter already has self.base_url, use that.
        base = getattr(self, "base_url", "https://api.exchange.coinbase.com")

        url = f"{base}/products/{product_id}/candles"

        params = {"granularity": int(granularity)}
        if start is not None:
            params["start"] = start
        if end is not None:
            params["end"] = end

        # Some Coinbase endpoints don’t accept "limit" here; safe to omit if unsure.
        # We'll include it only if you want; if it errors, remove it.
        # params["limit"] = int(limit)

        r = self.s.get(url, params=params, timeout=self.cfg.timeout_s)
        r.raise_for_status()
        data = r.json()

        # Data is usually list of lists: [[time, low, high, open, close, volume], ...]
        return data

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def safe_float(x) -> Optional[float]:
    try:
        if x is None:
            return None
        return float(x)
    except Exception:
        return None

def normalize_quote(product_id: str, ticker: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize Coinbase ticker into a consistent shape used by the shadow runner.
    Coinbase ticker includes: price, bid, ask, volume, time, etc.
    """
    bid = safe_float(ticker.get("bid"))
    ask = safe_float(ticker.get("ask"))
    last = safe_float(ticker.get("price"))
    vol_24h = safe_float(ticker.get("volume"))

    mid = None
    spread_bps = None
    if bid and ask and bid > 0 and ask > 0:
        mid = (bid + ask) / 2.0
        spread_bps = ((ask - bid) / mid) * 10000.0 if mid else None

    return {
        "ts": utc_now_iso(),
        "symbol": product_id,
        "bid": bid,
        "ask": ask,
        "last": last,
        "mid": mid,
        "spread_bps": spread_bps,
        "volume_24h": vol_24h,
        "source": "COINBASE_EXCHANGE",
        "raw": ticker,  # keep for debugging (optional)
    }
