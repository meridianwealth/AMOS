from __future__ import annotations

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.research.bar_data import Bar
from adaptive_apex.research.forward_outcomes import compute_forward_outcome
from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    build_calibration_row,
)
from adaptive_apex.research.historical_features import HistoricalFeatureBuilder
from adaptive_apex.series.alignment import bar_close_time, visible_bars
from adaptive_apex.series.provenance import SeriesProvenance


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
        *,
        daily_provenance: SeriesProvenance,
        h4_provenance: SeriesProvenance,
    ) -> CalibrationDataset:
        """**BOTH PROVENANCES ARE REQUIRED AND HAVE NO DEFAULT.**

        R-TB-3 turns on when a bar CLOSED, and whether a stamp denotes the
        open or the close is a property of the source — `series/alignment.py`
        *"refuses to guess"* it, in its own words, because guessing wrong is a
        whole interval of lookahead. A default here would be that guess with a
        friendlier face, so the caller supplies the sidecars it already has.

        `Bar` carries a `datetime` stamp and no provenance, which is why the
        two travel as separate arguments rather than being read off the bars.
        """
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

            # ~~`daily_slice = [b for b in daily_bars if b.ts <= current_h4_bar.ts]`~~
            #
            # CONVERTED 2026-08-19 to R-TB-3's admission rule. **This is not a
            # new rule and nothing here is invented**: R-TB-3 was ratified by
            # Hussain on 2026-08-14, is registered IN_FORCE, is implemented in
            # `series/alignment.py` and is already enforced in
            # `replay/aligned_series_replay.py`. This was a ratified rule with
            # an unconverted call site — R-002's shape — and the fix is to
            # CONSULT the implementation, never to restate its arithmetic.
            #
            # WHAT THE OLD LINE ADMITTED, measured on the real series:
            # the daily file is OPEN-stamped, so `b.ts <= current_h4_bar.ts`
            # admitted a daily bar that had not closed on **6163 of 7395
            # decision moments (83.3%)** — never more than one bar stale, but
            # reaching **20 hours** at worst.
            #
            # 20 HOURS, NOT 24, and the reason is the decision moment: the
            # entry is taken at `current_h4_bar.close` (see `entry_price`
            # below), so the moment is the h4 bar's CLOSE, not its stamp. The
            # reach is `86400 - 14400*(j+1)` for the j-th 4h bar of the day:
            # 20/16/12/8/4/0. Measured reaches were exactly {20,16,12,8,4}
            # hours; the sixth is 0, which is the admissible case.
            #
            # The bias ran IN THE STRATEGY'S FAVOUR — a decision could see
            # part of the day it was about to trade through.
            decision_moment = bar_close_time(
                current_h4_bar.ts.timestamp(), h4_provenance)
            daily_slice = list(visible_bars(
                daily_bars,
                provenance=daily_provenance,
                as_of=decision_moment,
                timestamp_of=lambda b: b.ts.timestamp(),
            ).bars)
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

            # THE THREE MOMENTS, ruled 2026-08-19. All available here; none
            # is derivable from another once the row leaves this loop.
            #
            # `information_anchor` is `decision_moment` — the h4 bar's CLOSE,
            # already converted from its stamp by `bar_close_time` above.
            # **NOT `current_h4_bar.ts`**: the file is open-stamped, so the
            # stamp precedes availability by a whole interval, and using it
            # would put back the lookahead the daily-slice conversion removed.
            #
            # `entry_at` is the same moment. It is passed SEPARATELY rather
            # than reused, because that identity is a property of THIS
            # builder — it fills at the close of the bar it decided on — and
            # not of the row. A producer with real execution latency supplies
            # a later moment and `latency_seconds` reports it; collapsing the
            # two fields here would make that unrepresentable.
            #
            # `resolved_at` is the close of the LAST bar the outcome consumed.
            # `compute_forward_outcome` walks `future_prices` and stops early
            # on a stop or target, so the resolving bar is
            # `holding_period_bars` beyond the entry bar — clamped to the
            # slice actually supplied, so a truncated tail cannot name a bar
            # that was never read.
            resolving_index = min(i + max(int(outcome.holding_period_bars), 1),
                                  len(h4_bars) - 1)
            row = build_calibration_row(
                features=features,
                outcome=outcome,
                stop_bps=forecast.stop_bps,
                target_bps=forecast.target_bps,
                information_anchor=decision_moment,
                entry_at=decision_moment,
                resolved_at=bar_close_time(
                    h4_bars[resolving_index].ts.timestamp(), h4_provenance),
            )
            dataset.add_row(row)

        return dataset