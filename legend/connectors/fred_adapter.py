import os
import time
import requests

from adaptive_apex.connectors.base import BaseConnector


class FredAdapter(BaseConnector):
    name = "fred"
    BASE_URL = "https://api.stlouisfed.org/fred/series/observations"

    def __init__(self, config=None):
        super().__init__(config)
        cfg = config or {}
        self.api_key = (
            cfg.get("api_key")
            or os.getenv("FRED_API_KEY")
        )
        if not self.api_key:
            raise ValueError("Missing FRED API key. Set FRED_API_KEY.")
        self.series_map = cfg.get(
            "series_map",
            {
                "BTC-USD": "FEDFUNDS",
                "ETH-USD": "DGS10",
                "SOL-USD": "UNRATE",
            },
        )

    def get_capabilities(self):
        return {
            "market_data": False,
            "macro": True,
            "execution": False,
        }

    def get_market_event(self, symbol: str):
        series_id = self.series_map.get(symbol, symbol)

        r = requests.get(
            self.BASE_URL,
            params={
                "series_id": series_id,
                "api_key": self.api_key,
                "file_type": "json",
                "sort_order": "desc",
                "limit": 1,
            },
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()

        observations = data.get("observations", [])
        if not observations:
            raise ValueError(f"No FRED observations returned for series_id={series_id}")

        obs = observations[0]
        value = obs.get("value")
        if value in (None, "."):
            raise ValueError(f"No usable FRED value for series_id={series_id}")

        last = float(value)

        return {
            "event_id": f"fred-{series_id}-{int(time.time() * 1000)}",
            "ts": time.time(),
            "symbol": symbol,
            "source": "fred",
            "series_id": series_id,
            "quote": {
                "bid": last,
                "ask": last,
                "mid": last,
                "last": last,
            },
            "observation_date": obs.get("date"),
        }