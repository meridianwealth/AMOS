"""Deterministic paper-bot smoke test.

The venue is a required, explicit argument on every builder in this module and
is checked against the Milestone 4 cost registry before a single event is fed
to the bot. Until 2026-07-29 this file hardcoded ``venue="coinbase"`` in two
places while the registry has only ever held a Kraken schedule, so the run
either raised deep inside the pipeline or — before M4 landed — resolved a cost
from ``execution/fees.py``'s pre-M4 table, which is a second cost source and so
is R-002 itself. The preflight below makes the failure immediate and legible
rather than either of those.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.runtime.paper_bot import PaperBot

# The one venue the cost registry actually holds a measured schedule for. Named
# here rather than defaulted into the builders, so no call site can omit it and
# silently inherit a venue nobody chose.
SMOKE_TEST_VENUE = "kraken"

# The Kraken schedule is effective from 2026-05-31; events dated before that
# resolve to no schedule at all. These sit after it on purpose.
SMOKE_TEST_ACCOUNT_CLASS = "retail_spot"
SMOKE_TEST_NOTIONAL_USD = 1_000.0


def build_instrument(venue: str) -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue=venue,
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )


def require_cost_schedule(instrument: InstrumentSpec, as_of: date) -> None:
    """Fail loudly if the registry has no schedule for this venue.

    This deliberately calls ``resolve`` rather than reimplementing its matching
    rules, so the error raised here is the registry's own ``CostScheduleAbsent``
    — the same refusal any other caller would get. An unregistered venue stops
    the run; it never falls through to a default.
    """
    build_default_registry().resolve(
        instrument_id=instrument.symbol,
        venue_id=instrument.venue,
        account_class=SMOKE_TEST_ACCOUNT_CLASS,
        side="BUY",
        size_usd=SMOKE_TEST_NOTIONAL_USD,
        as_of_timestamp=as_of,
    )


def build_test_events(venue: str) -> list[dict]:
    """
    Deterministic MVP paper-bot smoke test:
    1. Entry event -> should ENTER if your alpha + economics gates allow it
    2. Hold event  -> should HOLD if target/stop not yet hit
    3. Exit event  -> should EXIT via TAKE_PROFIT if target is exceeded

    Notes:
    - spread/slippage are kept low on purpose so the trade has a chance to pass
    - daily + 4H trend inputs are made strong on purpose
    - timestamps sit after the Kraken schedule's 2026-05-31 effective date
    """
    base = {
        "symbol": "BTC-USD",
        "venue": venue,
        "liquidity_role": "taker",
        "fees_bps": 10.0,
    }

    return [
        {
            **base,
            "ts": "2026-06-01T08:00:00Z",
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
            "ts": "2026-06-02T08:00:00Z",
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
            "ts": "2026-06-03T08:00:00Z",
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


def event_date(event: dict) -> date:
    return datetime.fromisoformat(event["ts"].replace("Z", "+00:00")).date()


def main(venue: str = SMOKE_TEST_VENUE) -> None:
    instrument = build_instrument(venue)
    events = build_test_events(venue)

    # Before anything runs: prove the registry can price this venue.
    require_cost_schedule(instrument, event_date(events[0]))

    bot = PaperBot(quantity=1.0)

    print("=== START PAPER BOT TEST ===")
    print(f"venue={venue} (cost schedule confirmed present)")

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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--venue",
        default=SMOKE_TEST_VENUE,
        help="venue to run against; must have a schedule in the M4 cost registry",
    )
    main(parser.parse_args().venue)
