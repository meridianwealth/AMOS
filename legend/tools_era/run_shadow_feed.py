from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline


class ShadowFeedRunner:
    """
    Thin runner wrapper over the authoritative runtime pipeline.
    """

    def __init__(self):
        self.pipeline = RuntimePipeline()

    def process_event(self, instrument: InstrumentSpec, market_event: dict):
        return self.pipeline.process_market_event(
            instrument=instrument,
            market_event=market_event,
        )


if __name__ == "__main__":
    instrument = InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue="coinbase",
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )

    market_event = {
        "symbol": "BTC-USD",
        "venue": "coinbase",
        "liquidity_role": "maker_like",
        "close_d": 105.0,
        "ema_50_d": 100.0,
        "ema_200_d": 92.0,
        "adx_14_d": 28.0,
        "atr_20_d": 2.5,
        "close_4h": 106.0,
        "highest_high_20_4h": 104.0,
        "atr_20_4h": 1.2,
        "true_range_4h": 1.8,
        "volume_4h": 1500.0,
        "volume_sma_20_4h": 900.0,
        "spread_bps": 45.0,
        "slippage_bps": 20.0,
    }

    runner = ShadowFeedRunner()
    result = runner.process_event(instrument=instrument, market_event=market_event)
    print(result)