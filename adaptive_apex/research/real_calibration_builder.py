from __future__ import annotations

from adaptive_apex.research.bar_data import Bar
from adaptive_apex.research.forward_outcomes import compute_forward_outcome
from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    build_calibration_row,
)
from adaptive_apex.research.historical_features import HistoricalFeatureBuilder


class RealCalibrationBuilder:
    """
    Builds a real calibration dataset from historical daily and 4H bars.
    """

    def __init__(
        self,
        stop_bps: float = 113.2075471698113,
        target_bps: float = 150.0,
        forward_horizon_bars: int = 8,
        spread_bps: float = 8.0,
        slippage_bps: float = 4.0,
        fees_bps: float = 10.0,
    ):
        self.stop_bps = float(stop_bps)
        self.target_bps = float(target_bps)
        self.forward_horizon_bars = int(forward_horizon_bars)
        self.spread_bps = float(spread_bps)
        self.slippage_bps = float(slippage_bps)
        self.fees_bps = float(fees_bps)

        self.feature_builder = HistoricalFeatureBuilder()

    def build_dataset(
        self,
        daily_bars: list[Bar],
        h4_bars: list[Bar],
    ) -> CalibrationDataset:
        dataset = CalibrationDataset()

        # We step through 4H bars as candidate entry points.
        # For each candidate time:
        # - build features using history up to that bar
        # - compute forward outcome using future bars after that bar
        start_idx = 25
        end_idx = len(h4_bars) - self.forward_horizon_bars

        if end_idx <= start_idx:
            raise ValueError("Not enough 4H bars to build calibration dataset.")

        for i in range(start_idx, end_idx):
            current_h4_bar = h4_bars[i]

            # Select daily bars up to current timestamp
            daily_slice = [b for b in daily_bars if b.ts <= current_h4_bar.ts]
            h4_slice = h4_bars[: i + 1]

            if len(daily_slice) < 20 or len(h4_slice) < 20:
                continue

            features = self.feature_builder.build(
                daily_bars=daily_slice,
                h4_bars=h4_slice,
                spread_bps=self.spread_bps,
                slippage_bps=self.slippage_bps,
                fees_bps=self.fees_bps,
            )

            # Optional: only keep candidate entries that resemble your strategy regime
            if not features.daily.trend_up:
                continue
            if not features.h4.breakout_up:
                continue

            entry_price = current_h4_bar.close
            future_prices = [bar.close for bar in h4_bars[i + 1 : i + 1 + self.forward_horizon_bars]]

            outcome = compute_forward_outcome(
                entry_price=entry_price,
                future_prices=future_prices,
                stop_bps=self.stop_bps,
                target_bps=self.target_bps,
            )

            row = build_calibration_row(
                features=features,
                outcome=outcome,
                stop_bps=self.stop_bps,
                target_bps=self.target_bps,
            )
            dataset.add_row(row)

        return dataset