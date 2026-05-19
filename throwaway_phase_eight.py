from datetime import datetime, timedelta, UTC

from adaptive_apex.runtime.trade_lifecycle import (
    TradeLifecycleManager,
    build_open_position_from_intent,
)
from adaptive_apex.runtime.attribution import build_trade_attribution

intent = {
    "symbol": "BTC-USD",
    "side": "buy",
    "direction": "long",
    "qty": 0.01,
    "notional": 1000.0,
    "entry_offset_bps": 0.0,
    "time_in_force": "GTC",
    "allow_partial_fills": True,
    "stop_bps": 113.2075471698113,
    "target_bps": 150.0,
    "horizon_days": 15,
    "expected_net_edge_bps": 92.4,
    "edge_to_cost": 3.8875,
    "trade_score": 0.6958,
    "model_name": "trend_breakout_v1",
}

entry_price = 106.0
entry_time = datetime.now(UTC)

position = build_open_position_from_intent(
    intent=intent,
    entry_price=entry_price,
    entry_time=entry_time,
)

print("OPEN POSITION")
print(position)
print()

manager = TradeLifecycleManager()

# Simulate later price reaching target
later_time = entry_time + timedelta(days=3)
market_price = position.target_price + 1.0

should_exit, reason = manager.should_exit(position, market_price, later_time)
print("EXIT CHECK")
print(should_exit, reason)
print()

if should_exit:
    position.close(price=market_price, ts=later_time, reason=reason)

print("CLOSED POSITION")
print(position)
print()

attribution = build_trade_attribution(position)
print("ATTRIBUTION")
print(attribution)