from __future__ import annotations

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.research.bar_data import Bar
from adaptive_apex.research.forward_outcomes import compute_forward_outcome
from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    build_calibration_row,
)
from adaptive_apex.research.historical_features import HistoricalFeatureBuilder


class RealCalibrationBuilder:
    """
    Builds a calibration dataset from historical bars by asking a
    strategy "would you fire here?" at each candidate bar.

    The strategy is the single source of truth for entry conditions,
    stop, target, and direction. Calibration measures the realized
    outcomes of entries the strategy would actually fire.

    Per the Phase 1 architectural decision: a ForecastModel is a
    self-contained unit. Calibration calls forecast() and treats
    direction == "long" with gross_edge_bps > 0 as an entry.
    """

    def __init__(
        self,
        alpha_model: BaseAlphaModel,
        forward_horizon_bars: int,
        spread_bps: float = 8.0,
        slippage_bps: float = 4.0,
        fees_bps: float = 10.0,
    ):
        self.alpha_model = alpha_model
        self.forward_horizon_bars = int(forward_horizon_bars)
        self.spread_bps = float(spread_bps)
        self.slippage_bps = float(slippage_bps)
        self.fees_bps = float(fees_bps)

        self.feature_builder = HistoricalFeatureBuilder()

        # Generic counters populated during build_dataset().
        # Used by run_calibration.py for the candidates/entries summary.
        self.candidates_after_warmup: int = 0
        self.entries_fired: int = 0

    def build_dataset(
        self,
        daily_bars: list[Bar],
        h4_bars: list[Bar],
    ) -> CalibrationDataset:
        dataset = CalibrationDataset()

        # Reset counters in case the builder is reused.
        self.candidates_after_warmup = 0
        self.entries_fired = 0

        start_idx = 25
        end_idx = len(h4_bars) - self.forward_horizon_bars

        if end_idx <= start_idx:
            raise ValueError("Not enough 4H bars to build calibration dataset.")

        for i in range(start_idx, end_idx):
            current_h4_bar = h4_bars[i]

            daily_slice = [b for b in daily_bars if b.ts <= current_h4_bar.ts]
            h4_slice = h4_bars[: i + 1]

            if len(daily_slice) < 20 or len(h4_slice) < 20:
                continue

            self.candidates_after_warmup += 1

            features = self.feature_builder.build(
                daily_bars=daily_slice,
                h4_bars=h4_slice,
                spread_bps=self.spread_bps,
                slippage_bps=self.slippage_bps,
                fees_bps=self.fees_bps,
            )

            # Ask the strategy: would you fire here?
            forecast = self.alpha_model.forecast(features)
            if forecast.direction != "long" or forecast.gross_edge_bps <= 0.0:
                continue

            self.entries_fired += 1

            entry_price = current_h4_bar.close
            future_prices = [
                bar.close
                for bar in h4_bars[i + 1 : i + 1 + self.forward_horizon_bars]
            ]

            outcome = compute_forward_outcome(
                entry_price=entry_price,
                future_prices=future_prices,
                stop_bps=forecast.stop_bps,
                target_bps=forecast.target_bps,
            )

            row = build_calibration_row(
                features=features,
                outcome=outcome,
                stop_bps=forecast.stop_bps,
                target_bps=forecast.target_bps,
            )
            dataset.add_row(row)

        return dataset