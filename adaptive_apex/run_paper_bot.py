from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.paper_bot import PaperBot


def build_instrument() -> InstrumentSpec:
    return InstrumentSpec(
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


def build_test_events() -> list[dict]:
    """
    Deterministic MVP paper-bot smoke test:
    1. Entry event -> should ENTER if your alpha + economics gates allow it
    2. Hold event  -> should HOLD if target/stop not yet hit
    3. Exit event  -> should EXIT via TAKE_PROFIT if target is exceeded

    Notes:
    - spread/slippage are kept low on purpose so the trade has a chance to pass
    - daily + 4H trend inputs are made strong on purpose
    """
    base = {
        "symbol": "BTC-USD",
        "venue": "coinbase",
        "liquidity_role": "maker_like",
        "fees_bps": 10.0,
    }

    return [
        {
            **base,
            "ts": "2026-04-19T08:00:00Z",
            "close_d": 105.0,
            "ema_50_d": 100.0,
            "ema_200_d": 92.0,
            "adx_14_d": 38.0,
            "atr_20_d": 2.5,
            "close_4h": 111.0,
            "highest_high_20_4h": 100.0,
            "atr_20_4h": 1.2,
            "true_range_4h": 1.8,
            "volume_4h": 1800.0,
            "volume_sma_20_4h": 900.0,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
        },
        {
            **base,
            "ts": "2026-04-20T08:00:00Z",
            "close_d": 106.0,
            "ema_50_d": 101.0,
            "ema_200_d": 93.0,
            "adx_14_d": 37.0,
            "atr_20_d": 2.4,
            "close_4h": 111.5,
            "highest_high_20_4h": 101.0,
            "atr_20_4h": 1.2,
            "true_range_4h": 1.3,
            "volume_4h": 1500.0,
            "volume_sma_20_4h": 950.0,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
        },
        {
            **base,
            "ts": "2026-04-21T08:00:00Z",
            "close_d": 108.0,
            "ema_50_d": 102.0,
            "ema_200_d": 94.0,
            "adx_14_d": 36.0,
            "atr_20_d": 2.4,
            "close_4h": 113.5,
            "highest_high_20_4h": 102.0,
            "atr_20_4h": 1.2,
            "true_range_4h": 1.5,
            "volume_4h": 1600.0,
            "volume_sma_20_4h": 1000.0,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
        },
    ]


def main() -> None:
    instrument = build_instrument()
    bot = PaperBot(quantity=1.0)
    events = build_test_events()

    print("=== START PAPER BOT TEST ===")

    for i, event in enumerate(events, start=1):
        print(f"\n--- EVENT {i} | ts={event['ts']} ---")
        outcome = bot.on_market_event(instrument=instrument, market_event=event)
        print("OUTCOME")
        print(outcome)

        print("\nOPEN POSITIONS SNAPSHOT")
        print(bot.open_positions_snapshot())

        print("\nPORTFOLIO SNAPSHOT")
        print(bot.portfolio_snapshot())

    print("\n=== END PAPER BOT TEST ===")


if __name__ == "__main__":
    main()