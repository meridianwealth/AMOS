"""
Tests for PaperLiveRunner: the thin orchestrator that wires a live Kraken feed
into PaperBot for paper-trading without real orders.

Covers:
  - Bar dedup (at most one evaluation per UTC calendar day)
  - Warmup gate (N evaluations blocked before dispatching to bot)
  - Cost injection (Kraken taker fees/slippage overridden; real spread preserved)
  - Counters (bars_evaluated, last_bar_date)
  - Integration: full entry → hold → exit cycle via real PaperBot + stub pipeline
"""
from __future__ import annotations

import tempfile

from dataclasses import dataclass
from typing import Iterator

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.trade_recorder import TradeRecorder
from adaptive_apex.runtime.paper_live_runner import PaperLiveRunner


# ── Fake OHLCBar (matches attribute contract of technical_indicators) ─────────

@dataclass
class FakeBar:
    open: float
    high: float
    low: float
    close: float
    volume: float
    ts: int = 0


def _make_bars(n: int, price: float = 50000.0) -> list[FakeBar]:
    return [
        FakeBar(
            open=price, high=price * 1.01, low=price * 0.99,
            close=price, volume=100.0,
        )
        for _ in range(n)
    ]


# ── Fake live adapter ─────────────────────────────────────────────────────────

class FakeLiveAdapter(LiveAdapterBase):
    """Deterministic adapter — no network calls."""

    def __init__(self, spread_bps: float = 6.0, price: float = 50000.0):
        self.spread_bps = spread_bps
        self.price = price

    def connect(self):
        pass

    def get_latest_market_event(self, symbol: str) -> dict:
        return {
            "symbol": symbol,
            "venue": "kraken",
            "price": self.price,
            "spread_bps": self.spread_bps,
            "ts": "2026-06-10T00:00:00Z",
        }

    def get_ohlc_bars(self, symbol: str, interval_minutes: int) -> list:
        # 720 daily bars satisfies ema_200 requirement; 100 bars for 4H
        return _make_bars(720 if interval_minutes >= 1440 else 100, self.price)

    def get_account_snapshot(self) -> dict:
        return {}

    def get_open_positions(self) -> list:
        return []

    def submit_order(self, order_request: dict) -> dict:
        raise AssertionError("submit_order must never be called in paper-live mode")

    def get_order_status(self, order_id: str) -> dict:
        return {}

    def cancel_order(self, order_id: str) -> dict:
        return {}

    def list_open_orders(self, symbol=None) -> list:
        return []


# ── Fake enricher (no live adapter calls, returns fixed event shape) ──────────

class FakeEnricher:
    """Returns a fully-featured event dict without calling the adapter."""

    def __init__(self, spread_bps: float = 6.0, price: float = 50000.0):
        self.spread_bps = spread_bps
        self.price = price

    def enrich(self, adapter, market_event: dict) -> dict:
        e = dict(market_event)
        e.update({
            "close_d": self.price,
            "ema_50_d": self.price,
            "ema_200_d": self.price * 0.9,
            "adx_14_d": 35.0,
            "atr_20_d": 1000.0,
            "close_4h": self.price,
            "highest_high_20_4h": self.price * 0.95,
            "atr_20_4h": 500.0,
            "true_range_4h": 600.0,
            "volume_4h": 200.0,
            "volume_sma_20_4h": 100.0,
            "zscore_4h": 0.0,
            "spread_bps": self.spread_bps,
            "fees_bps": 10.0,       # will be overridden by runner
            "slippage_bps": 2.0,    # will be overridden by runner
        })
        return e


# ── Recording bot (unit-test double) ─────────────────────────────────────────

class RecordingBot:
    """Captures events dispatched by the runner; returns fixed HOLDING status."""

    def __init__(self):
        self.received: list[dict] = []

    def on_market_event(self, instrument, market_event: dict) -> dict:
        self.received.append(dict(market_event))
        return {"status": "NO_TRADE", "symbol": market_event["symbol"], "venue": market_event.get("venue")}


# ── Stub pipeline (for integration test with real PaperBot) ──────────────────

@dataclass(frozen=True)
class _StubAlpha:
    direction: str = "long"
    gross_edge_bps: float = 300.0
    confidence: float = 0.90
    horizon_days: int = 5
    stop_bps: float = 150.0
    target_bps: float = 250.0
    regime_alignment: float = 0.8
    model_name: str = "stub_alpha"


@dataclass(frozen=True)
class _StubCost:
    round_trip_cost_bps: float = 85.0


@dataclass(frozen=True)
class _StubEconomics:
    expected_net_edge_bps: float = 215.0
    edge_to_cost: float = 4.0
    realistic_net_edge_bps: float = 100.0
    realistic_edge_to_cost: float = 3.6
    trade_score: float = 0.9
    pass_trade: bool = True
    reason: str = "OK"


class _StubTradePipeline:
    def process_market_event(self, instrument, market_event):
        symbol = str(market_event["symbol"])
        venue = str(market_event["venue"])
        return type("R", (), {
            "status": "PROCESSED", "stage": "COMPLETE",
            "symbol": symbol, "venue": venue,
            "compliance": None, "features": None,
            "alpha": _StubAlpha(),
            "cost": _StubCost(),
            "economics": _StubEconomics(),
            "decision": KernelDecision(
                action="TRADE", reasons=("PASS",),
                alpha=_StubAlpha(), cost=_StubCost(), economics=_StubEconomics(),
            ),
            "intent": {"action": "BUY", "symbol": symbol},
        })()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_instrument() -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD", asset_class="crypto", instrument_type="spot",
        venue="kraken", sharia_approved=True,
    )


def _make_clock(dates: list[str]) -> Iterator[str]:
    """Iterator used as injectable clock — advances through the date list."""
    return iter(dates)


def _runner_with_recording_bot(
    dates: list[str],
    warmup_bars: int = 0,
    spread_bps: float = 6.0,
) -> tuple[PaperLiveRunner, RecordingBot, FakeLiveAdapter]:
    clock_iter = iter(dates)
    adapter = FakeLiveAdapter(spread_bps=spread_bps)
    enricher = FakeEnricher(spread_bps=spread_bps)
    bot = RecordingBot()

    runner = PaperLiveRunner(
        bot=bot,
        enricher=enricher,
        instrument=_build_instrument(),
        warmup_bars=warmup_bars,
        _clock=lambda: next(clock_iter),
    )
    return runner, bot, adapter


# ── Tests: dedup ──────────────────────────────────────────────────────────────

def test_same_day_second_tick_is_skipped():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10", "2026-06-10"],
    )

    first = runner.tick(adapter)
    second = runner.tick(adapter)

    assert first["status"] != "ALREADY_EVALUATED_TODAY"
    assert second["status"] == "ALREADY_EVALUATED_TODAY"
    assert second["date"] == "2026-06-10"
    assert len(bot.received) == 1  # only one dispatch


def test_new_day_evaluates_again():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10", "2026-06-11"],
    )

    runner.tick(adapter)
    second = runner.tick(adapter)

    assert second["status"] != "ALREADY_EVALUATED_TODAY"
    assert len(bot.received) == 2


def test_three_ticks_two_days_dispatches_twice():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10", "2026-06-10", "2026-06-11"],
    )

    runner.tick(adapter)       # day 1 — dispatched
    runner.tick(adapter)       # day 1 duplicate — skipped
    runner.tick(adapter)       # day 2 — dispatched

    assert len(bot.received) == 2


# ── Tests: warmup gate ────────────────────────────────────────────────────────

def test_warmup_blocks_bot_dispatch():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-08", "2026-06-09", "2026-06-10"],
        warmup_bars=2,
    )

    r1 = runner.tick(adapter)
    r2 = runner.tick(adapter)
    r3 = runner.tick(adapter)

    assert r1["status"] == "WARMUP"
    assert r1["bars_evaluated"] == 1
    assert r2["status"] == "WARMUP"
    assert r2["bars_evaluated"] == 2
    assert r3["status"] != "WARMUP"
    assert len(bot.received) == 1  # only the third tick reached the bot


def test_warmup_zero_dispatches_immediately():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10"],
        warmup_bars=0,
    )
    runner.tick(adapter)
    assert len(bot.received) == 1


# ── Tests: cost injection ─────────────────────────────────────────────────────

def test_kraken_taker_fees_bps_overridden():
    runner, bot, adapter = _runner_with_recording_bot(dates=["2026-06-10"])
    runner.tick(adapter)

    received = bot.received[0]
    # FakeEnricher sets fees_bps=10.0; runner must override to Kraken taker (40 bps)
    assert received["fees_bps"] == PaperLiveRunner.KRAKEN_TAKER_FEES_BPS


def test_kraken_slippage_bps_overridden():
    runner, bot, adapter = _runner_with_recording_bot(dates=["2026-06-10"])
    runner.tick(adapter)

    received = bot.received[0]
    assert received["slippage_bps"] == PaperLiveRunner.SLIPPAGE_BPS


def test_real_spread_bps_preserved():
    """spread_bps from the adapter (live bid/ask) must not be overridden."""
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10"],
        spread_bps=7.5,
    )
    runner.tick(adapter)

    received = bot.received[0]
    assert received["spread_bps"] == 7.5


# ── Tests: counters ───────────────────────────────────────────────────────────

def test_bars_evaluated_counts_unique_days():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10", "2026-06-10", "2026-06-11"],
    )

    runner.tick(adapter)   # day 1
    runner.tick(adapter)   # duplicate → not counted
    runner.tick(adapter)   # day 2

    assert runner.bars_evaluated == 2


def test_last_bar_date_tracks_latest_unique_day():
    runner, bot, adapter = _runner_with_recording_bot(
        dates=["2026-06-10", "2026-06-11"],
    )

    assert runner.last_bar_date is None
    runner.tick(adapter)
    assert runner.last_bar_date == "2026-06-10"
    runner.tick(adapter)
    assert runner.last_bar_date == "2026-06-11"


# ── Integration: real PaperBot + stub pipeline ────────────────────────────────

def test_integration_entry_then_exit_via_real_paper_bot():
    """
    Full path: runner → real PaperBot (stub pipeline) → entry on bar 1,
    price moves to target, exit on bar 2.
    """
    entry_price = 50000.0
    target_price = entry_price * (1.0 + _StubAlpha.target_bps / 10000.0)

    clock_dates = iter(["2026-06-10", "2026-06-11"])
    adapter_entry = FakeLiveAdapter(spread_bps=6.0, price=entry_price)
    adapter_exit = FakeLiveAdapter(spread_bps=6.0, price=target_price * 1.01)  # above target
    enricher_entry = FakeEnricher(spread_bps=6.0, price=entry_price)
    enricher_exit = FakeEnricher(spread_bps=6.0, price=target_price * 1.01)

    # Explicit recorder, pointed at the test output directory. `PaperBot()`
    # defaults to `TradeRecorder()`, which writes to `artifacts/paper/` — and
    # that directory is append-only EVIDENCE (the nine Coinbase records behind
    # open item #31, the colliding trade_ids behind #30), not scratch space.
    # This test was the only writer leaking into it; every other test already
    # passes tmp_path or an explicit recorder. Open item #45.
    bot = PaperBot(
        pipeline=_StubTradePipeline(),
        quantity=0.001,
        # F165 / CL-386: a folder of the test's own. `artifacts/paper_test` was
        # cwd-relative, so in the live tree it appended to the live paper log.
        recorder=TradeRecorder(output_dir=tempfile.mkdtemp(prefix="paper_runner_")),
    )
    instrument = _build_instrument()

    # Two runners share the same bot; alternate enrichers to simulate price move
    runner1 = PaperLiveRunner(
        bot=bot, enricher=enricher_entry, instrument=instrument,
        _clock=lambda: next(clock_dates),
    )
    runner2 = PaperLiveRunner(
        bot=bot, enricher=enricher_exit, instrument=instrument,
        _clock=lambda: next(clock_dates),
    )

    out1 = runner1.tick(adapter_entry)
    assert out1["status"] == "ENTERED", f"expected ENTERED, got {out1}"

    out2 = runner2.tick(adapter_exit)
    assert out2["status"] == "EXITED", f"expected EXITED, got {out2}"
    assert out2["exit_reason"] == "TAKE_PROFIT"

    # No real orders should have been touched
    assert adapter_entry.submit_order  # attribute exists but was never invoked (AssertionError guard)
