from __future__ import annotations


class ReplayFeatureEnricher:
    # Rolling z-score lookback, in bars. Must match
    # adaptive_apex/features/h4.py:H4FeatureBuilder.ZSCORE_LOOKBACK and
    # adaptive_apex/indicators/indicator_engine.py:_H4State.ZSCORE_LOOKBACK.
    ZSCORE_LOOKBACK: int = 12

    def __init__(self):
        self.closes: list[float] = []
        self.highs: list[float] = []
        self.lows: list[float] = []
        self.volumes: list[float] = []

    def enrich(self, market_event: dict) -> dict:
        # R-BV-1 (2026-08-13): the _d and _4h field families on this path are
        # computed from ONE series — values are equal by construction. A strategy
        # reading both families is testing a single-resolution strategy under
        # dual-resolution names. Results from such runs are INVALID (not removed)
        # per ruling R-BV-1. First applications: trend_breakout_v1 INVALID,
        # mean_reversion_v2 INVALID, S023/breadth_thrust_v1 unaffected.
        # This block is retired only by the R3 build that removes the duplication.
        close = float(market_event["close"])
        high = float(market_event["high"])
        low = float(market_event["low"])
        volume = float(market_event["volume"])

        self.closes.append(close)
        self.highs.append(high)
        self.lows.append(low)
        self.volumes.append(volume)

        enriched = dict(market_event)

        prev_high_20 = self._previous_high(20)
        prev_high_available = prev_high_20 > 0.0
        breakout_distance_bps = (
            ((close - prev_high_20) / prev_high_20) * 10000.0
            if prev_high_available
            else 0.0
        )

        # =========================
        # DAILY FEATURES
        # =========================
        enriched["ema_50_d"] = self._ema(self.closes, 50)
        enriched["ema_200_d"] = self._ema(self.closes, 200)
        enriched["atr_14_d"] = self._atr(14)
        enriched["atr_20_d"] = self._atr(20)
        enriched["adx_14_d"] = self._adx(14)
        enriched["highest_high_20_d"] = prev_high_20
        enriched["volume_sma_20_d"] = self._sma(self.volumes, 20)

        # =========================
        # 4H FEATURES
        # =========================
        enriched["ema_20_4h"] = self._ema(self.closes, 20)
        enriched["ema_50_4h"] = self._ema(self.closes, 50)
        enriched["atr_14_4h"] = self._atr(14)
        enriched["atr_20_4h"] = self._atr(20)
        enriched["true_range_4h"] = self._true_range()
        enriched["highest_high_20_4h"] = prev_high_20
        enriched["prev_high_available_4h"] = prev_high_available
        enriched["breakout_distance_bps_4h"] = breakout_distance_bps
        enriched["volume_sma_20_4h"] = self._sma(self.volumes, 20)
        # Rolling z-score of the current close vs the prior M closes. Required by
        # mean_reversion_v2; without it the strategy can never trigger in replay.
        # Definition kept in lockstep with H4FeatureBuilder / IndicatorEngine.
        enriched["zscore_4h"] = self._zscore(self.ZSCORE_LOOKBACK)

        # =========================
        # EXECUTION FEATURES
        # =========================
        enriched["spread_bps"] = float(market_event.get("spread_bps", 5.0))
        enriched["eqs"] = float(market_event.get("eqs", 0.5))
        enriched["entropy"] = float(market_event.get("entropy", 0.5))

        return enriched

    # =========================
    # HELPERS
    # =========================

    def _sma(self, values: list[float], window: int) -> float:
        sample = values[-window:]
        return sum(sample) / len(sample) if sample else 0.0

    def _zscore(self, lookback: int) -> float:
        """Z-score of the current close vs the population mean/std of the prior
        `lookback` closes (current bar excluded). 0.0 if insufficient data or
        zero variance. Matches indicator_engine._H4State.snapshot exactly.
        """
        prior = self.closes[-(lookback + 1):-1]  # the `lookback` closes before current
        if len(prior) < 2:
            return 0.0
        mean = sum(prior) / len(prior)
        var = sum((c - mean) ** 2 for c in prior) / len(prior)
        std = var ** 0.5
        if std <= 0.0:
            return 0.0
        return (self.closes[-1] - mean) / std

    def _ema(self, values: list[float], window: int) -> float:
        if not values:
            return 0.0

        alpha = 2.0 / (window + 1.0)
        ema = values[0]

        for value in values[1:]:
            ema = alpha * value + (1.0 - alpha) * ema

        return ema

    def _previous_high(self, window: int) -> float:
        if len(self.highs) <= window:
            return 0.0
        previous_window = self.highs[-(window + 1):-1]
        return max(previous_window) if previous_window else 0.0

    def _atr(self, window: int) -> float:
        if len(self.closes) < 2:
            return max(self.highs[-1] - self.lows[-1], 0.0)

        true_ranges = []
        start = max(1, len(self.closes) - window)

        for i in range(start, len(self.closes)):
            high = self.highs[i]
            low = self.lows[i]
            prev_close = self.closes[i - 1]

            true_range = max(
                high - low,
                abs(high - prev_close),
                abs(low - prev_close),
            )
            true_ranges.append(true_range)

        return sum(true_ranges) / len(true_ranges) if true_ranges else 0.0

    def _adx(self, window: int) -> float:
        """
        Replay-only ADX approximation using Wilder-style directional movement.

        This fixes the invalid placeholder value of 0.0. It is still a replay
        feature estimate, not a broker/exchange execution feature.
        """
        if len(self.closes) <= window:
            return 0.0

        plus_dm_values = []
        minus_dm_values = []
        tr_values = []

        start = max(1, len(self.closes) - window)
        for i in range(start, len(self.closes)):
            high = self.highs[i]
            low = self.lows[i]
            prev_high = self.highs[i - 1]
            prev_low = self.lows[i - 1]
            prev_close = self.closes[i - 1]

            up_move = high - prev_high
            down_move = prev_low - low

            plus_dm = up_move if up_move > down_move and up_move > 0 else 0.0
            minus_dm = down_move if down_move > up_move and down_move > 0 else 0.0
            true_range = max(
                high - low,
                abs(high - prev_close),
                abs(low - prev_close),
            )

            plus_dm_values.append(plus_dm)
            minus_dm_values.append(minus_dm)
            tr_values.append(true_range)

        atr_sum = sum(tr_values)
        if atr_sum <= 0.0:
            return 0.0

        plus_di = 100.0 * sum(plus_dm_values) / atr_sum
        minus_di = 100.0 * sum(minus_dm_values) / atr_sum
        di_sum = plus_di + minus_di
        if di_sum <= 0.0:
            return 0.0

        return 100.0 * abs(plus_di - minus_di) / di_sum

    def _true_range(self) -> float:
        if len(self.closes) < 2:
            return max(self.highs[-1] - self.lows[-1], 0.0)

        high = self.highs[-1]
        low = self.lows[-1]
        prev_close = self.closes[-2]

        return max(
            high - low,
            abs(high - prev_close),
            abs(low - prev_close),
        )
