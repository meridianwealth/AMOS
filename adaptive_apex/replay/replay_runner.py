from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.replay.replay_feature_enricher import ReplayFeatureEnricher


class ReplayRunner:
    def __init__(
        self,
        replay_adapter,
        pipeline: RuntimePipeline | None = None,
        instrument: InstrumentSpec | None = None,
    ):
        self.replay_adapter = replay_adapter
        self.pipeline = pipeline or RuntimePipeline()
        self.feature_enricher = ReplayFeatureEnricher()

        self.instrument = instrument or InstrumentSpec(
            symbol="BTC-USD",
            # Matches CSVReplayAdapter's default: the replay is priced against
            # a real venue's registered cost schedule, not a placeholder.
            venue="kraken",
            asset_class="crypto",
            instrument_type="spot",
            sharia_approved=True,
        )

    def run(self, max_events: int | None = None) -> list[dict]:
        results = []

        for i, event in enumerate(self.replay_adapter.iter_market_events()):
            if max_events is not None and i >= max_events:
                break

            market_event = self._event_to_market_event(event)
            market_event = self.feature_enricher.enrich(market_event)

            result = self.pipeline.process_market_event(
                instrument=self.instrument,
                market_event=market_event,
            )

            results.append(self._serialize_result(result))

        return results

    def _event_to_market_event(self, event) -> dict:
        # R-BV-1 (2026-08-13): the _d and _4h field families on this path are
        # computed from ONE series — values are equal by construction. A strategy
        # reading both families is testing a single-resolution strategy under
        # dual-resolution names. Results from such runs are INVALID (not removed)
        # per ruling R-BV-1. First applications: trend_breakout_v1 INVALID,
        # mean_reversion_v2 INVALID, S023/breadth_thrust_v1 unaffected.
        # This block is retired only by the R3 build that removes the duplication.
        return {
            "symbol": event.symbol,
            "venue": event.venue,
            # Apex's live/paper orders are market orders; replay mirrors that.
            "liquidity_role": "taker",
            "ts": event.ts,

            # Base OHLCV
            "open": event.open,
            "high": event.high,
            "low": event.low,
            "close": event.close,
            "price": event.price,
            "volume": event.volume,

            # Daily feature contract
            "open_d": event.open,
            "high_d": event.high,
            "low_d": event.low,
            "close_d": event.close,
            "volume_d": event.volume,

            # 4h feature contract fallback
            "open_4h": event.open,
            "high_4h": event.high,
            "low_4h": event.low,
            "close_4h": event.close,
            "volume_4h": event.volume,
        }

    def _serialize_result(self, result) -> dict:
        return {
            "symbol": result.symbol,
            "venue": result.venue,
            "status": result.status,
            "stage": result.stage,
            "decision": self._to_plain(result.decision),
            "intent": self._to_plain(result.intent),
            "economics": self._to_plain(result.economics),
        }

    def _to_plain(self, value: Any) -> Any:
        if value is None:
            return None

        if is_dataclass(value):
            return asdict(value)

        if isinstance(value, dict):
            return {k: self._to_plain(v) for k, v in value.items()}

        if isinstance(value, list):
            return [self._to_plain(v) for v in value]

        return value