"""
adaptive_apex/indicators/indicator_engine.py

Stateful rolling indicator engine.

PURPOSE
-------
This module is the answer to the question:
"Who computes ema_50_d, ema_200_d, adx_14_d, atr_20_d, etc. before
FeatureEngine.enrich() is called?"

Answer: IndicatorEngine.

It owns rolling bar history for daily and 4H timeframes, computes all
indicators required by FeatureEngine.enrich(), and produces a ready-to-use
market_event dict.

WARMUP REQUIREMENT
------------------
- Daily: 200 bars minimum  (EMA_200 seed period)
- 4H:     20 bars minimum  (ATR_20, highest_high_20, volume_sma_20)

Call is_ready() before build_market_event(). If False, do not trade.
"""

from __future__ import annotations

from collections import deque
from typing import Optional

from adaptive_apex.research.bar_data import Bar


# ─────────────────────────────────────────────────────────────────────────────
# Internal building blocks
# ─────────────────────────────────────────────────────────────────────────────

class _EMAState:
    """Standard EMA. k = 2 / (period + 1). Seeded with SMA of first `period` values."""

    def __init__(self, period: int) -> None:
        if period < 1:
            raise ValueError(f"EMA period must be >= 1, got {period}")
        self._period = period
        self._k = 2.0 / (period + 1)
        self._seed_buf: list[float] = []
        self._value: Optional[float] = None

    @property
    def value(self) -> Optional[float]:
        return self._value

    @property
    def is_ready(self) -> bool:
        return self._value is not None

    def update(self, close: float) -> None:
        if self._value is None:
            self._seed_buf.append(close)
            if len(self._seed_buf) >= self._period:
                self._value = sum(self._seed_buf) / len(self._seed_buf)
        else:
            self._value = close * self._k + self._value * (1.0 - self._k)


class _WilderState:
    """
    Wilder's smoothing (used by ATR and ADX components).
    First value = SMA(period), then: smoothed = ((period-1)*prev + x) / period.
    Equivalent to EMA with k = 1/period.
    """

    def __init__(self, period: int) -> None:
        if period < 1:
            raise ValueError(f"Wilder period must be >= 1, got {period}")
        self._period = period
        self._seed_buf: list[float] = []
        self._value: Optional[float] = None

    @property
    def value(self) -> Optional[float]:
        return self._value

    @property
    def is_ready(self) -> bool:
        return self._value is not None

    def update(self, x: float) -> None:
        if self._value is None:
            self._seed_buf.append(x)
            if len(self._seed_buf) >= self._period:
                self._value = sum(self._seed_buf) / len(self._seed_buf)
        else:
            self._value = ((self._period - 1) * self._value + x) / self._period


# ─────────────────────────────────────────────────────────────────────────────
# Daily timeframe state
# ─────────────────────────────────────────────────────────────────────────────

class _DailyState:
    """
    Manages daily indicators: close_d, ema_50_d, ema_200_d, atr_20_d, adx_14_d.
    Binding warmup: EMA_200 needs 200 closes.
    """

    EMA_FAST_PERIOD: int = 50
    EMA_SLOW_PERIOD: int = 200
    ATR_PERIOD: int = 20
    ADX_PERIOD: int = 14

    def __init__(self) -> None:
        self._ema_fast = _EMAState(self.EMA_FAST_PERIOD)
        self._ema_slow = _EMAState(self.EMA_SLOW_PERIOD)
        self._atr = _WilderState(self.ATR_PERIOD)

        # ADX components
        self._smooth_tr = _WilderState(self.ADX_PERIOD)
        self._smooth_plus_dm = _WilderState(self.ADX_PERIOD)
        self._smooth_minus_dm = _WilderState(self.ADX_PERIOD)
        self._adx = _WilderState(self.ADX_PERIOD)

        self._prev_bar: Optional[Bar] = None
        self._last_close: Optional[float] = None

    @property
    def is_ready(self) -> bool:
        return (
            self._ema_slow.is_ready
            and self._atr.is_ready
            and self._adx.is_ready
        )

    def push(self, bar: Bar) -> None:
        self._ema_fast.update(bar.close)
        self._ema_slow.update(bar.close)
        self._last_close = bar.close

        if self._prev_bar is not None:
            prev = self._prev_bar

            tr = max(
                bar.high - bar.low,
                abs(bar.high - prev.close),
                abs(bar.low - prev.close),
            )
            self._atr.update(tr)

            up_move = bar.high - prev.high
            down_move = prev.low - bar.low

            plus_dm = up_move if (up_move > down_move and up_move > 0.0) else 0.0
            minus_dm = down_move if (down_move > up_move and down_move > 0.0) else 0.0

            self._smooth_tr.update(tr)
            self._smooth_plus_dm.update(plus_dm)
            self._smooth_minus_dm.update(minus_dm)

            if self._smooth_tr.is_ready and self._smooth_tr.value > 0.0:
                plus_di = 100.0 * (self._smooth_plus_dm.value or 0.0) / self._smooth_tr.value
                minus_di = 100.0 * (self._smooth_minus_dm.value or 0.0) / self._smooth_tr.value
                di_sum = plus_di + minus_di

                if di_sum > 0.0:
                    dx = 100.0 * abs(plus_di - minus_di) / di_sum
                    self._adx.update(dx)

        self._prev_bar = bar

    def snapshot(self) -> dict:
        if not self.is_ready:
            raise RuntimeError(
                "Daily indicators not warmed up. EMA_200 requires 200+ daily bars."
            )
        return {
            "close_d": self._last_close,
            "ema_50_d": self._ema_fast.value,
            "ema_200_d": self._ema_slow.value,
            "atr_20_d": self._atr.value,
            "adx_14_d": self._adx.value,
        }


# ─────────────────────────────────────────────────────────────────────────────
# 4H timeframe state
# ─────────────────────────────────────────────────────────────────────────────

class _H4State:
    """
    Manages 4H indicators: close_4h, highest_high_20_4h, atr_20_4h,
    true_range_4h, volume_4h, volume_sma_20_4h, zscore_4h.

    ARCHITECTURAL NOTE: ZSCORE_LOOKBACK must stay in lockstep with
    H4FeatureBuilder.ZSCORE_LOOKBACK and the constant in
    adaptive_apex/research/historical_features.py. See audit Issue #22.
    """

    ATR_PERIOD: int = 20
    HIGH_PERIOD: int = 20
    VOL_PERIOD: int = 20
    ZSCORE_LOOKBACK: int = 12

    def __init__(self) -> None:
        self._atr = _WilderState(self.ATR_PERIOD)
        self._high_window: deque[float] = deque(maxlen=self.HIGH_PERIOD)
        self._volume_window: deque[float] = deque(maxlen=self.VOL_PERIOD)
        # +1 so we can exclude the current bar when computing z-score
        self._close_window: deque[float] = deque(maxlen=self.ZSCORE_LOOKBACK + 1)

        self._prev_bar: Optional[Bar] = None
        self._last_close: Optional[float] = None
        self._last_volume: Optional[float] = None
        self._last_true_range: Optional[float] = None

    @property
    def is_ready(self) -> bool:
        return (
            self._atr.is_ready
            and len(self._high_window) >= self.HIGH_PERIOD
            and len(self._volume_window) >= self.VOL_PERIOD
            and len(self._close_window) >= self.ZSCORE_LOOKBACK + 1
        )

    def push(self, bar: Bar) -> None:
        self._high_window.append(bar.high)
        self._volume_window.append(bar.volume)
        self._close_window.append(bar.close)
        self._last_close = bar.close
        self._last_volume = bar.volume

        if self._prev_bar is not None:
            tr = max(
                bar.high - bar.low,
                abs(bar.high - self._prev_bar.close),
                abs(bar.low - self._prev_bar.close),
            )
        else:
            tr = bar.high - bar.low

        self._last_true_range = tr
        self._atr.update(tr)
        self._prev_bar = bar

    def snapshot(self) -> dict:
        if not self.is_ready:
            raise RuntimeError(
                "4H indicators not warmed up. "
                f"Need 20+ 4H bars for ATR_20/highest_high_20/volume_sma_20, "
                f"and {self.ZSCORE_LOOKBACK + 1}+ for zscore."
            )

        # Compute z-score of current close vs the M bars BEFORE it.
        # _close_window holds M+1 closes; the last is the current bar.
        prior_closes = list(self._close_window)[:-1]   # the M bars before current
        current_close = self._last_close
        mean_close = sum(prior_closes) / len(prior_closes)
        var = sum((c - mean_close) ** 2 for c in prior_closes) / len(prior_closes)
        std_close = var ** 0.5
        zscore_4h = (
            (current_close - mean_close) / std_close
            if std_close > 0.0
            else 0.0
        )

        return {
            "close_4h": self._last_close,
            "highest_high_20_4h": max(self._high_window),
            "atr_20_4h": self._atr.value,
            "true_range_4h": self._last_true_range,
            "volume_4h": self._last_volume,
            "volume_sma_20_4h": sum(self._volume_window) / len(self._volume_window),
            "zscore_4h": zscore_4h,
        }

class IndicatorEngine:
    """
    Stateful rolling indicator engine. One instance per symbol per session.

    Owns bar history for daily and 4H timeframes.
    Feeds FeatureEngine.enrich() via build_market_event().

    Thread safety: NOT thread-safe. Push and read from a single thread.

    Usage:
        engine = IndicatorEngine(symbol="BTC-USD", venue="coinbase")

        # Warmup (historical bars, oldest first):
        for bar in daily_history:
            engine.push_daily(bar)
        for bar in h4_history:
            engine.push_h4(bar)

        # Runtime (on each new bar close):
        engine.push_daily(new_daily_bar)
        engine.push_h4(new_h4_bar)

        if engine.is_ready():
            market_event = engine.build_market_event(
                spread_bps=live_spread,
                slippage_bps=calibrated_slippage,
                liquidity_role="taker",  # from EQS gate, not hardcoded
            )
            features = FeatureEngine().enrich(market_event)
    """

    def __init__(self, symbol: str, venue: str) -> None:
        self.symbol = symbol
        self.venue = venue
        self._daily = _DailyState()
        self._h4 = _H4State()
        self._daily_count = 0
        self._h4_count = 0

    def push_daily(self, bar: Bar) -> None:
        """Call on each completed daily bar close. Bars in chronological order."""
        self._daily.push(bar)
        self._daily_count += 1

    def push_h4(self, bar: Bar) -> None:
        """Call on each completed 4H bar close. Bars in chronological order."""
        self._h4.push(bar)
        self._h4_count += 1

    def is_ready(self) -> bool:
        """True only when all indicators have sufficient history."""
        return self._daily.is_ready and self._h4.is_ready

    def warmup_status(self) -> dict:
        """Diagnostic snapshot for operator dashboard and system_doctor."""
        return {
            "symbol": self.symbol,
            "daily_bars_received": self._daily_count,
            "h4_bars_received": self._h4_count,
            "daily_ready": self._daily.is_ready,
            "h4_ready": self._h4.is_ready,
            "fully_ready": self.is_ready(),
            "daily_bars_still_needed": max(0, 200 - self._daily_count),
            "h4_bars_still_needed": max(0, 20 - self._h4_count),
        }

    def build_market_event(
        self,
        spread_bps: float,
        slippage_bps: float,
        liquidity_role: str,
    ) -> dict:
        """
        Produces the market_event dict expected by FeatureEngine.enrich().

        Args:
            spread_bps:    Current observed bid-ask spread in bps.
                           Source: live order book snapshot at bar close.
            slippage_bps:  Estimated slippage in bps.
                           Source: paper_calibration.json (p50 slippage).
            liquidity_role: "maker" or "taker".
                            MUST be derived from order type decision (EQS gate),
                            not hardcoded. Using "maker" when actually a taker
                            understates round-trip cost by 8-15 bps.

        Raises:
            RuntimeError if not warmed up.
            ValueError if liquidity_role is invalid.
        """
        if not self.is_ready():
            status = self.warmup_status()
            raise RuntimeError(
                f"IndicatorEngine not ready for {self.symbol}. "
                f"Daily: {status['daily_bars_received']}/200 bars. "
                f"4H: {status['h4_bars_received']}/20 bars."
            )

        if liquidity_role not in _VALID_LIQUIDITY_ROLES:
            raise ValueError(
                f"Invalid liquidity_role: {liquidity_role!r}. "
                f"Must be one of: {sorted(_VALID_LIQUIDITY_ROLES)}"
            )

        return {
            "symbol": self.symbol,
            "venue": self.venue,
            "liquidity_role": liquidity_role,
            **self._daily.snapshot(),
            **self._h4.snapshot(),
            "spread_bps": spread_bps,
            "slippage_bps": slippage_bps,
        }