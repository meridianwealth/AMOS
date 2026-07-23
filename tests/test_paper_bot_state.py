"""
Phase 2 tests: PaperBot snapshot_state / restore_state round-trips.

Covers:
  - Flat bot snapshots and restores cleanly (no positions, zero PnL)
  - Open position survives a full snapshot → restore round-trip
  - All OpenPaperPosition fields are preserved exactly
  - Portfolio lots and realized PnL are preserved
  - Restore then exit produces correct realized PnL (uses restored lots)
  - restore_state({}) returns RESTORE_BLOCKED
  - restore_state with a missing required field returns RESTORE_BLOCKED
  - Restored bot blocks a second entry (position still open)
"""
from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.trade_recorder import TradeRecorder


# ── Stub pipeline (always returns TRADE) ─────────────────────────────────────

@dataclass(frozen=True)
class _Alpha:
    direction: str = "long"
    gross_edge_bps: float = 300.0
    confidence: float = 0.9
    horizon_days: int = 10
    stop_bps: float = 200.0
    target_bps: float = 400.0
    regime_alignment: float = 0.8
    model_name: str = "stub"


@dataclass(frozen=True)
class _Cost:
    round_trip_cost_bps: float = 85.0


@dataclass(frozen=True)
class _Economics:
    expected_net_edge_bps: float = 215.0
    edge_to_cost: float = 3.6
    realistic_net_edge_bps: float = 100.0
    realistic_edge_to_cost: float = 3.2
    trade_score: float = 0.9
    pass_trade: bool = True
    reason: str = "OK"


class _StubPipeline:
    def process_market_event(self, instrument, market_event):
        symbol = str(market_event["symbol"])
        venue = str(market_event["venue"])
        return type("R", (), {
            "status": "PROCESSED", "stage": "COMPLETE",
            "symbol": symbol, "venue": venue,
            "compliance": None, "features": None,
            "alpha": _Alpha(), "cost": _Cost(), "economics": _Economics(),
            "decision": KernelDecision(
                action="TRADE", reasons=("PASS",),
                alpha=_Alpha(), cost=_Cost(), economics=_Economics(),
            ),
            "intent": {"action": "BUY", "symbol": symbol},
        })()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _instrument():
    return InstrumentSpec(
        symbol="BTC-USD", asset_class="crypto", instrument_type="spot",
        venue="kraken", sharia_approved=True,
    )


def _entry_event(price: float = 50000.0) -> dict:
    return {
        "ts": "2026-06-10T00:00:00Z",
        "symbol": "BTC-USD",
        "venue": "kraken",
        "close_4h": price,
        "spread_bps": 6.0,
        "fees_bps": 40.0,
        "slippage_bps": 5.0,
    }


def _exit_event(price: float) -> dict:
    return {
        "ts": "2026-06-20T00:00:00Z",
        "symbol": "BTC-USD",
        "venue": "kraken",
        "close_4h": price,
        "spread_bps": 6.0,
        "fees_bps": 40.0,
        "slippage_bps": 5.0,
    }


def _make_bot(tmp_path=None) -> PaperBot:
    recorder = TradeRecorder(output_dir=str(tmp_path)) if tmp_path else TradeRecorder(output_dir="artifacts/paper_test_tmp")
    return PaperBot(pipeline=_StubPipeline(), quantity=0.001, recorder=recorder)


# ── Tests: flat bot ───────────────────────────────────────────────────────────

def test_snapshot_flat_bot_has_no_positions(tmp_path):
    snap = _make_bot(tmp_path).snapshot_state()
    assert snap["positions"] == {}
    assert snap["portfolio_lots"] == {}
    assert snap["portfolio_realized_pnl"] == 0.0
    assert snap["portfolio_realized_trades"] == []


def test_restore_empty_state_returns_blocked(tmp_path):
    result = _make_bot(tmp_path).restore_state({})
    assert result["status"] == "RESTORE_BLOCKED"


def test_restore_flat_snapshot_is_clean(tmp_path):
    original = _make_bot(tmp_path)
    snap = original.snapshot_state()

    fresh = _make_bot(tmp_path)
    result = fresh.restore_state(snap)

    assert result["status"] == "RESTORED"
    assert result["open_positions"] == []
    assert fresh.open_positions_snapshot() == []


# ── Tests: open position round-trip ──────────────────────────────────────────

def test_snapshot_captures_open_position(tmp_path):
    bot = _make_bot(tmp_path)
    out = bot.on_market_event(_instrument(), _entry_event(50000.0))
    assert out["status"] == "ENTERED"

    snap = bot.snapshot_state()
    assert "BTC-USD" in snap["positions"]
    p = snap["positions"]["BTC-USD"]
    assert p["model_name"] == "stub"
    assert p["stop_bps"] == 200.0
    assert p["target_bps"] == 400.0
    assert p["horizon_days"] == 10


def test_restore_recovers_open_position(tmp_path):
    original = _make_bot(tmp_path)
    original.on_market_event(_instrument(), _entry_event(50000.0))
    snap = original.snapshot_state()

    restored = _make_bot(tmp_path)
    result = restored.restore_state(snap)

    assert result["status"] == "RESTORED"
    assert "BTC-USD" in result["open_positions"]

    positions = restored.open_positions_snapshot()
    assert len(positions) == 1
    assert positions[0]["symbol"] == "BTC-USD"
    assert positions[0]["entry_price"] == original.open_positions_snapshot()[0]["entry_price"]


def test_restore_preserves_all_position_fields(tmp_path):
    original = _make_bot(tmp_path)
    original.on_market_event(_instrument(), _entry_event(50000.0))
    snap = original.snapshot_state()

    restored = _make_bot(tmp_path)
    restored.restore_state(snap)

    orig_pos = original.position_book.get("BTC-USD")
    rest_pos = restored.position_book.get("BTC-USD")

    assert rest_pos.symbol == orig_pos.symbol
    assert rest_pos.venue == orig_pos.venue
    assert rest_pos.quantity == orig_pos.quantity
    assert rest_pos.entry_price == orig_pos.entry_price
    assert rest_pos.entry_ts == orig_pos.entry_ts
    assert rest_pos.stop_bps == orig_pos.stop_bps
    assert rest_pos.target_bps == orig_pos.target_bps
    assert rest_pos.horizon_days == orig_pos.horizon_days
    assert rest_pos.model_name == orig_pos.model_name
    assert rest_pos.expected_gross_edge_bps == orig_pos.expected_gross_edge_bps
    assert rest_pos.realistic_edge_to_cost == orig_pos.realistic_edge_to_cost


def test_restore_preserves_portfolio_lots(tmp_path):
    original = _make_bot(tmp_path)
    original.on_market_event(_instrument(), _entry_event(50000.0))
    snap = original.snapshot_state()

    restored = _make_bot(tmp_path)
    restored.restore_state(snap)

    assert "BTC-USD" in restored.portfolio._lots
    lots = restored.portfolio._lots["BTC-USD"]
    assert len(lots) == 1
    assert lots[0].price == original.portfolio._lots["BTC-USD"][0].price
    assert lots[0].quantity == original.portfolio._lots["BTC-USD"][0].quantity


# ── Tests: restored bot exit produces correct PnL ────────────────────────────

def test_restore_then_exit_at_target_correct_pnl(tmp_path):
    """Restored bot exits at target price and PnL uses restored lot cost basis."""
    entry_price = 50000.0
    target_bps = _Alpha.target_bps  # 400 bps
    target_price = entry_price * (1.0 + target_bps / 10000.0)  # 50200.0

    original = _make_bot(tmp_path)
    original.on_market_event(_instrument(), _entry_event(entry_price))
    snap = original.snapshot_state()

    restored = _make_bot(tmp_path)
    restored.restore_state(snap)

    # Price moves to 2% above target to guarantee TAKE_PROFIT
    out = restored.on_market_event(_instrument(), _exit_event(target_price * 1.02))
    assert out["status"] == "EXITED"
    assert out["exit_reason"] == "TAKE_PROFIT"

    realized = out["realized"]
    assert realized["realized_pnl_quote"] > 0.0
    # avg_entry_price from the restored lot should match the original fill price
    assert abs(realized["avg_entry_price"] - original.portfolio._lots["BTC-USD"][0].price) < 1.0


# ── Tests: behavior after restore ────────────────────────────────────────────

def test_restored_bot_blocks_duplicate_entry(tmp_path):
    """A restored open position prevents a new entry on the same symbol."""
    original = _make_bot(tmp_path)
    original.on_market_event(_instrument(), _entry_event(50000.0))
    snap = original.snapshot_state()

    restored = _make_bot(tmp_path)
    restored.restore_state(snap)

    # next event: position is open, should HOLD not enter again
    out = restored.on_market_event(_instrument(), _entry_event(50100.0))
    assert out["status"] == "HOLDING"


def test_restore_missing_required_field_blocked(tmp_path):
    snap = {
        "positions": {
            "BTC-USD": {
                "symbol": "BTC-USD",
                # missing: venue, quantity, entry_price, entry_ts
            }
        },
        "portfolio_lots": {},
        "portfolio_realized_pnl": 0.0,
        "portfolio_realized_trades": [],
    }
    result = _make_bot(tmp_path).restore_state(snap)
    assert result["status"] == "RESTORE_BLOCKED"
    assert "missing_fields" in result["reason"]


# ── Tests: realized PnL preserved across restart ─────────────────────────────

def test_snapshot_preserves_realized_pnl_after_completed_trade(tmp_path):
    """Realized PnL from a completed trade is included in the next snapshot."""
    entry_price = 50000.0
    target_price = entry_price * (1.0 + _Alpha.target_bps / 10000.0) * 1.02

    bot = _make_bot(tmp_path)
    bot.on_market_event(_instrument(), _entry_event(entry_price))
    bot.on_market_event(_instrument(), _exit_event(target_price))

    snap = bot.snapshot_state()
    assert snap["portfolio_realized_pnl"] > 0.0
    assert len(snap["portfolio_realized_trades"]) == 1

    restored = _make_bot(tmp_path)
    restored.restore_state(snap)
    assert restored.portfolio._realized_pnl == snap["portfolio_realized_pnl"]
    assert len(restored.portfolio._realized_trades) == 1
