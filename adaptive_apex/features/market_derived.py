import time
import math
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any


def eqs_proxy(spread_bps: Optional[float], assumed_slippage_bps: float = 0.0) -> float:
    """
    Shadow-mode EQS proxy.
    Higher spread => lower EQS. Assumed slippage is 0 unless you want to model it.
    """
    if spread_bps is None:
        return 0.0
    eqs = 100.0 - (spread_bps * 2.2 + assumed_slippage_bps * 3.2)
    return max(0.0, min(100.0, eqs))


def shadow_labels() -> Dict[str, Any]:
    """
    Kernel label-integrity requires labels. In shadow, keep EV neutral.
    """
    return {"would_fill": 1, "net_after_costs_bps": 0.0, "net_after_costs_r": 0.0}


def compute_entropy_volatility(
    adapter,
    product_id: str,
    lookback_minutes: int = 360,
    granularity: int = 300,
    low_vol: float = 0.0006,
    high_vol: float = 0.0040
) -> float:
    """
    Volatility-based entropy 0..100 from candle log-return std dev.
    Coinbase candles rows: [time, low, high, open, close, volume]
    """
    end_dt = datetime.now(timezone.utc)
    start_dt = end_dt - timedelta(minutes=lookback_minutes)

    start = start_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    end = end_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    candles = adapter.get_candles(product_id, granularity=granularity, start=start, end=end)
    if not candles or len(candles) < 20:
        return 40.0

    candles = sorted(candles, key=lambda r: r[0])
    closes = [float(r[4]) for r in candles if r and len(r) >= 5 and r[4] is not None]
    if len(closes) < 20:
        return 40.0

    rets = []
    for i in range(1, len(closes)):
        p0, p1 = closes[i - 1], closes[i]
        if p0 > 0 and p1 > 0:
            rets.append(math.log(p1 / p0))

    if len(rets) < 10:
        return 40.0

    mean = sum(rets) / len(rets)
    var = sum((x - mean) ** 2 for x in rets) / max(1, (len(rets) - 1))
    vol = math.sqrt(var)

    scaled = (vol - low_vol) / (high_vol - low_vol)
    entropy = 100.0 * max(0.0, min(1.0, scaled))
    return float(max(5.0, min(95.0, entropy)))


_entropy_cache = {}  # product_id -> {"value": float, "ts": float}


def get_entropy_volatility_cached(adapter, product_id: str, refresh_seconds: int = 60) -> float:
    now = time.time()
    cached = _entropy_cache.get(product_id)
    if cached and (now - cached["ts"]) < refresh_seconds:
        return cached["value"]

    try:
        val = compute_entropy_volatility(adapter, product_id)
    except Exception:
        val = 40.0

    _entropy_cache[product_id] = {"value": val, "ts": now}
    return val