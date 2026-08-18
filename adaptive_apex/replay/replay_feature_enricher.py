from __future__ import annotations

from adaptive_apex.contracts.resolution import field_suffix

#: Which feature family each resolution's suffix names, and what that family
#: is FOR. Two entries today, one per series this estate has ever held.
#:
#: R-TB-2's "adding a resolution is never a rewrite" is met at the SERIES
#: layer, where `SeriesSet` admits any interval with no code change. Here, a
#: third resolution needs its family defined — additive, one entry, but not
#: free. Stated rather than claimed away.
_FAMILY_FOR_SUFFIX = {
    "_d": "slow regime features: EMA-50/200, ADX-14, ATR-14/20, 20-bar high, "
          "volume SMA-20",
    "_4h": "fast timing features: EMA-20/50, ATR-14/20, true range, 20-bar "
           "high, breakout distance, volume SMA-20, rolling z-score",
}


class FeatureFamilyUndefined(ValueError):
    """A series was registered at a resolution the feature layer cannot build."""


class InstrumentSwitched(ValueError):
    """One enricher was fed bars from two instruments.

    THE DEFECT THIS CLOSES (2026-08-18)
    ------------------------------------
    `enrich` appended to the rolling arrays unconditionally, with no notion of
    WHICH instrument a bar belonged to. Five BTC bars followed by one ETH bar
    produced `ema_50_d = 15900.0` and `atr_14_d = 3222.0` — a volatility
    manufactured entirely from the 16500-to-1200 asset change, with no error.

    **AND THE ONE CHECK THAT COULD CATCH IT IS DISARMED BY THE SAME EVENT.**
    `DataIntegrityGate` keys its price history per SYMBOL and defers
    plausibility below `MIN_OBSERVATIONS`. Measured on identical prices:

        one symbol, 25 bars then a 1200 print -> PLAUSIBILITY_FAILED
        same bars, the 1200 print labelled ETH -> ok, checks=('required_fields',)

    The switch alone turns a caught outlier into a clean pass, because a fresh
    symbol key has no history and both plausibility AND staleness silently
    defer. The corruption disables its own detector, which is why this is
    guarded where the state lives rather than left to a downstream gate.

    FIRES ONLY WHEN A SYMBOL IS SUPPLIED AND DIFFERS
    -------------------------------------------------
    Two callers legitimately supply none, and neither may break:

    * `MultiResolutionFeatureEnricher` hands each per-resolution enricher a
      bare `{close, high, low, volume}` — it has already checked the symbol at
      its own level, on the event it received.
    * a bar with no `symbol` key at all is not a claim about an instrument,
      and inventing a violation from an absence would refuse the very
      callers this guard exists to protect.

    **`run_strategy_tester --symbol` is NOT affected and must never be.**
    `csv_replay_adapter.py:104-109` documents that override as legitimate —
    replaying one venue's bars against another's schedule is a stated choice.
    That path relabels every bar CONSISTENTLY, so the symbol never switches
    mid-stream and this guard stays silent, which is the correct outcome.
    """


class ReplayFeatureEnricher:
    """Builds ONE resolution's feature family from ONE series.

    THE FABRICATION THIS REPLACES
    ------------------------------
    This class used to compute both the `_d` and the `_4h` families from a
    single rolling window over a single series — so `atr_20_d` and `atr_20_4h`
    were EQUAL BY CONSTRUCTION, and `ema_50_d` and `ema_50_4h` likewise. A
    strategy reading both was testing a single-resolution strategy under
    dual-resolution names, which is the ground R-BV-1 invalidated backtests on.

    It now takes the resolution its series was VERIFIED to be (R-TB-1) and
    emits that family only. A path with one series emits features for one
    resolution; the other is simply not built — not defaulted, not inferred.

    `resolution` has no default. A defaulted resolution is precisely the
    unsupported claim §35 refuses.

    R-BV-1 WARNING BLOCK RETIRED HERE 2026-08-14, both §35 conjuncts met.
    **The invalidity of runs already made is not retired** — those records
    live in alpha/registry.py, alpha/__init__.py, trend_breakout_v1.py and
    README.md, and no code change can retire a fact about a past run.
    """

    # Rolling z-score lookback, in bars. Must match
    # adaptive_apex/features/h4.py:H4FeatureBuilder.ZSCORE_LOOKBACK and
    # adaptive_apex/indicators/indicator_engine.py:_H4State.ZSCORE_LOOKBACK.
    ZSCORE_LOOKBACK: int = 12

    def __init__(self, resolution: str):
        self.resolution = str(resolution)
        self.suffix = field_suffix(self.resolution)
        if self.suffix not in _FAMILY_FOR_SUFFIX:
            raise FeatureFamilyUndefined(
                f"no feature family is defined for resolution "
                f"{self.resolution!r} (suffix {self.suffix!r}). Defined: "
                f"{sorted(_FAMILY_FOR_SUFFIX)}. The series may be registered "
                "and verified — this is the feature layer saying it does not "
                "yet know what to compute at that interval, which is an "
                "additive gap, not a defect in the data.")

        self.closes: list[float] = []
        self.highs: list[float] = []
        self.lows: list[float] = []
        self.volumes: list[float] = []

        #: The instrument these rolling arrays describe, fixed by the first
        #: bar that names one. `None` means no bar has claimed an instrument
        #: yet — not that the arrays are empty.
        self.symbol = None

    def _check_instrument(self, symbol) -> None:
        """Fix the instrument on the first bar that names one; refuse a switch.

        See `InstrumentSwitched` for why an ABSENT symbol is not a violation.
        """
        if symbol is None:
            return
        if self.symbol is None:
            self.symbol = symbol
            return
        if symbol != self.symbol:
            raise InstrumentSwitched(
                f"this enricher holds {len(self.closes)} bar(s) of "
                f"{self.symbol!r} and was handed a bar of {symbol!r}. The "
                "rolling EMA/ATR/ADX windows would span two instruments and "
                "emit plausible numbers computed across the switch — and the "
                "integrity gate cannot catch it, because it keys history per "
                "symbol and defers plausibility on a fresh key.")

    def enrich(self, market_event: dict) -> dict:
        self._check_instrument(market_event.get("symbol"))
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
        # THIS SERIES' FAMILY — ONE, NOT BOTH
        # =========================
        if self.suffix == "_d":
            enriched["ema_50_d"] = self._ema(self.closes, 50)
            enriched["ema_200_d"] = self._ema(self.closes, 200)
            enriched["atr_14_d"] = self._atr(14)
            enriched["atr_20_d"] = self._atr(20)
            enriched["adx_14_d"] = self._adx(14)
            enriched["highest_high_20_d"] = prev_high_20
            enriched["volume_sma_20_d"] = self._sma(self.volumes, 20)
        else:
            enriched["ema_20_4h"] = self._ema(self.closes, 20)
            enriched["ema_50_4h"] = self._ema(self.closes, 50)
            enriched["atr_14_4h"] = self._atr(14)
            enriched["atr_20_4h"] = self._atr(20)
            enriched["true_range_4h"] = self._true_range()
            enriched["highest_high_20_4h"] = prev_high_20
            enriched["prev_high_available_4h"] = prev_high_available
            enriched["breakout_distance_bps_4h"] = breakout_distance_bps
            enriched["volume_sma_20_4h"] = self._sma(self.volumes, 20)
            # Rolling z-score of the current close vs the prior M closes.
            # Required by mean_reversion_v2. Definition kept in lockstep with
            # H4FeatureBuilder / IndicatorEngine.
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


class MultiResolutionFeatureEnricher:
    """One `ReplayFeatureEnricher` per registered resolution, advanced under
    R-TB-3 rather than in lockstep.

    THE STATE-ADVANCE RULE IS THE ALIGNMENT RULE
    ---------------------------------------------
    Each resolution's rolling state (EMA, ATR, the 20-bar high window, the
    12-bar z-score window) advances ONLY when a bar of that resolution has
    closed. Through a trading day the 4-hour enricher advances six times and
    the daily enricher not at all, and the daily feature values on those
    intermediate events are YESTERDAY's — unchanged, because that is what the
    last closed daily bar says.

    **Reusing the previous family's values is not carrying a bar forward.**
    Carrying forward would be pretending a new bar had closed, or advancing a
    stale one toward the decision moment; this asserts only that the last
    closed bar's features still stand, which is true, and the event carries
    that bar's staleness alongside so the age is visible rather than implied.
    """

    def __init__(self, resolutions):
        # Sorted, so the merge order is fixed and two runs of one input
        # produce byte-identical events — the determinism harness's own
        # premise, which an iteration-order dependency would quietly break.
        self._per = {r: ReplayFeatureEnricher(r) for r in sorted(resolutions)}
        self._family: dict[str, dict] = {r: {} for r in self._per}

        #: The instrument this merge describes. Checked HERE rather than
        #: threaded down, because the aligned event carries the symbol
        #: (`replay_runner.py:156`) while the per-resolution calls below
        #: deliberately do not — they pass bare OHLCV. Guarding at the level
        #: that already has the value costs a read; threading it would change
        #: two signatures to learn nothing more.
        self.symbol = None

    @property
    def resolutions(self) -> tuple:
        return tuple(self._per)

    def enrich(self, market_event: dict, *, bars, advanced) -> dict:
        """Merge every resolution's family into one market event.

        `bars` maps resolution → the newest VISIBLE bar; `advanced` names the
        resolutions whose bar closed at this moment.

        **The instrument is checked before any family advances.** A merge is
        exactly where cross-instrument corruption became invisible: each
        per-resolution enricher is fed from one file and stays internally
        consistent, so no rolling window fuses — the fault is that families
        from different instruments are merged under ONE symbol. Checking here
        catches what checking inside them cannot.
        """
        symbol = market_event.get("symbol")
        if symbol is not None:
            if self.symbol is None:
                self.symbol = symbol
            elif symbol != self.symbol:
                raise InstrumentSwitched(
                    f"this merge holds {self.symbol!r} and was handed an "
                    f"event for {symbol!r}. Every merged event carries one "
                    "symbol, so the families of two instruments would be "
                    "stamped with a single name and nothing downstream could "
                    "separate them.")

        for resolution in self.resolutions:
            if resolution not in advanced:
                continue
            bar = bars[resolution]
            out = self._per[resolution].enrich({
                "close": bar.close, "high": bar.high,
                "low": bar.low, "volume": bar.volume,
            })
            suffix = self._per[resolution].suffix
            self._family[resolution] = {
                k: v for k, v in out.items() if k.endswith(suffix)
            }

        enriched = dict(market_event)
        for resolution in self.resolutions:
            enriched.update(self._family[resolution])

        # Execution features are NOT resolution-bound — spread, EQS and
        # entropy are properties of the venue at the decision moment, not of a
        # bar interval — so they are written once here rather than once per
        # family, where the last family merged would have silently won.
        enriched["spread_bps"] = float(market_event.get("spread_bps", 5.0))
        enriched["eqs"] = float(market_event.get("eqs", 0.5))
        enriched["entropy"] = float(market_event.get("entropy", 0.5))
        return enriched
