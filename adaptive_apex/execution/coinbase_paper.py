import time
from dataclasses import dataclass, field
from typing import Any, Dict

from adaptive_apex.connectors.coinbase_adapter import CoinbaseAdapter, CoinbaseConfig, normalize_quote
from adaptive_apex.features.market_derived import eqs_proxy, get_entropy_volatility_cached
from adaptive_apex.runtime.io import utc_now_iso
from adaptive_apex.runtime.paper_simulator import OrderIntent, PaperSimConfig, simulate_limit_fill
from adaptive_apex.execution.fees import FeeEngine


@dataclass
class CoinbasePaperExecConfig:
    """
    Config for paper execution + derived market features.
    """
    entropy_refresh_seconds: int = 60
    entropy_lookback_minutes: int = 360
    entropy_granularity_s: int = 300  # 5m candles
    entropy_low_vol: float = 0.0006
    entropy_high_vol: float = 0.0040
    paper_cfg: PaperSimConfig = field(default_factory=PaperSimConfig)
    coinbase_cfg: CoinbaseConfig = field(default_factory=CoinbaseConfig)
    execution_venue: str = "coinbase"

class CoinbasePaperExecutor:
    """
    - Pulls Coinbase Exchange quotes/candles
    - Normalizes quote
    - Adds derived features (eqs, entropy)
    - Executes paper intents through simulate_limit_fill
    """

    def __init__(self, cfg: CoinbasePaperExecConfig = CoinbasePaperExecConfig()):
        self.cfg = cfg
        self.paper_cfg = cfg.paper_cfg
        self.adapter = CoinbaseAdapter(cfg.coinbase_cfg)
        self.fee_engine = FeeEngine()
        self.execution_venue = cfg.execution_venue
    def get_market_event(self, product_id: str) -> Dict[str, Any]:
        ticker = self.adapter.get_ticker(product_id)
        q = normalize_quote(product_id, ticker)

        spread_bps = q.get("spread_bps")
        eqs = eqs_proxy(spread_bps)

        entropy = get_entropy_volatility_cached(
            adapter=self.adapter,
            product_id=product_id,
            refresh_seconds=int(self.cfg.entropy_refresh_seconds),
        )

        ts = utc_now_iso()
        event_id = f"{ts}|{product_id}"

        return {
            "event_id": event_id,
            "ts": ts,
            "symbol": product_id,
            "spread_bps": spread_bps,
            "derived": {"eqs": float(eqs), "entropy": float(entropy)},
            "quote": q,
        }

    def execute_intent(self, intent: OrderIntent, quote: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes a paper intent using the latest normalized quote.
        Returns a fill dict.
        """
        t0 = time.perf_counter()
        fill = simulate_limit_fill(self.paper_cfg, intent, quote, latency_ms=0.0)
        fill["latency_ms"] = (time.perf_counter() - t0) * 1000.0

        fill["qty"] = float(intent.qty)
        fill["notional"] = float(intent.notional)
        fill["bars_to_expiry"] = int(intent.bars_to_expiry)

        liquidity_role = "maker_like"
        fee_bps = self.fee_engine.get_fee_bps(
            venue=self.execution_venue,
            liquidity_role=liquidity_role,
        )

        if int(fill.get("would_fill", 0)) == 1 and fill.get("fill_price") is not None:
            filled_qty = float(fill.get("qty", 0.0) or 0.0) * float(fill.get("fill_ratio", 0.0) or 0.0)
            fill_price = float(fill.get("fill_price", 0.0) or 0.0)

            fees_quote = self.fee_engine.calc_fee_quote(
                venue=self.execution_venue,
                qty=filled_qty,
                price=fill_price,
                liquidity_role=liquidity_role,
            )
        else:
            fees_quote = 0.0

        fill["execution_venue"] = self.execution_venue
        fill["liquidity_role"] = liquidity_role
        fill["fee_bps"] = float(fee_bps)
        fill["fees_quote"] = float(fees_quote)

        return fill