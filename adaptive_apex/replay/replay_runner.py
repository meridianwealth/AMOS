from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.contracts.resolution import field_suffix
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.replay.replay_feature_enricher import (
    MultiResolutionFeatureEnricher,
    ReplayFeatureEnricher,
)


class SourceResolutionUnstated(ValueError):
    """An adapter was handed to a replay path without a verified resolution.

    §35: *"A path that cannot state a resolution honestly does not get a
    default resolution; it gets no observation until it can."* This is that
    sentence, enforced at the seam where the path is assembled rather than
    discovered later as a feature computed against an unstated interval.
    """


def require_source_resolution(adapter) -> str:
    resolution = getattr(adapter, "resolution", None)
    if not resolution:
        raise SourceResolutionUnstated(
            f"{type(adapter).__name__} does not state a resolution. An "
            "adapter earns one by loading its `.provenance.json` sidecar and "
            "passing the spacing cross-check (R-TB-1); until it does, there "
            "is no interval to name the feature families after, and naming "
            "them anyway is the R-BV-1 fabrication.")
    return str(resolution)


class ReplayRunner:
    def __init__(
        self,
        replay_adapter,
        pipeline: RuntimePipeline | None = None,
        instrument: InstrumentSpec | None = None,
    ):
        self.replay_adapter = replay_adapter
        self.pipeline = pipeline or RuntimePipeline()

        # THE RESOLUTION(S) COME FROM THE SOURCE, NOT FROM HERE (R-TB-1/2/3).
        #
        # An adapter states EITHER a single verified `.resolution` — one
        # series, one family — OR plural `.resolutions`, meaning it aligns N
        # registered series under R-TB-3 and hands over an already-aligned
        # decision moment. Neither is defaulted: an adapter with neither is
        # refused, because that default is the unsupported claim §35 refuses.
        self.resolutions = tuple(getattr(replay_adapter, "resolutions", ()) or ())
        self.aligned = bool(self.resolutions)

        if self.aligned:
            self.resolution = None
            self.resolution_suffix = None
            self.feature_enricher = MultiResolutionFeatureEnricher(self.resolutions)
        else:
            self.resolution = require_source_resolution(replay_adapter)
            self.resolutions = (self.resolution,)
            self.resolution_suffix = field_suffix(self.resolution)
            self.feature_enricher = ReplayFeatureEnricher(self.resolution)

        self.instrument = instrument or InstrumentSpec(
            symbol="BTC-USD",
            # Matches CSVReplayAdapter's default: the replay is priced against
            # a real venue's registered cost schedule, not a placeholder.
            #
            # *Dated note, 2026-11-20 (F205 / CL-929):* the default takes the
            # ADAPTER's venue, the one every event it emits carries, and keeps
            # "kraken" only for an adapter that states none. The pipeline
            # refuses a pair whose venues disagree (CL-800), so a literal here
            # refused every bar of an adapter at any other venue. The symbol
            # stays BTC-USD on purpose: a sidecar that declares another
            # symbol is refused at SYMBOL_IDENTITY (CL-927) rather than
            # replayed as BTC-USD, and the caller passes the instrument it
            # means.
            venue=getattr(replay_adapter, "venue", None) or "kraken",
            asset_class="crypto",
            instrument_type="spot",
            sharia_approved=True,
        )

    def run(self, max_events: int | None = None) -> list[dict]:
        results = []

        for i, event in enumerate(self.replay_adapter.iter_market_events()):
            if max_events is not None and i >= max_events:
                break

            if self.aligned:
                market_event = self.feature_enricher.enrich(
                    self._aligned_to_market_event(event),
                    bars=event.latest, advanced=event.advanced)
            else:
                market_event = self._event_to_market_event(event)
                market_event = self.feature_enricher.enrich(market_event)

            result = self.pipeline.process_market_event(
                instrument=self.instrument,
                market_event=market_event,
            )

            results.append(self._serialize_result(result))

        return results

    def _event_to_market_event(self, event) -> dict:
        """Base OHLCV plus the ONE resolution this adapter's source supports.

        The `_d` and `_4h` families were both written here from one series,
        making their values equal by construction — the R-BV-1 fabrication.
        The suffix now comes from the adapter's VERIFIED provenance (R-TB-1),
        so the resolution named on the event is one the source supports, and
        the resolution with no series behind it is simply not written.

        R-BV-1 WARNING BLOCK RETIRED HERE 2026-08-14, both §35 conjuncts met:
        the path states a sidecar-declared, spacing-checked resolution, and no
        longer maps one series into two. **The invalidity of runs already made
        is not retired** — see alpha/registry.py and README.md.
        """
        suffix = self.resolution_suffix
        market_event = {
            "symbol": event.symbol,
            "venue": event.venue,
            # Apex's live/paper orders are market orders; replay mirrors that.
            "liquidity_role": "taker",
            "ts": event.ts,

            # Base OHLCV — not resolution-bound; it is this bar.
            "open": event.open,
            "high": event.high,
            "low": event.low,
            "close": event.close,
            "price": event.price,
            "volume": event.volume,

            # What this path can honestly say it carries.
            "resolutions": (self.resolution,),
        }
        for field, value in (("open", event.open), ("high", event.high),
                             ("low", event.low), ("close", event.close),
                             ("volume", event.volume)):
            market_event[f"{field}{suffix}"] = value
        return market_event

    def _aligned_to_market_event(self, event) -> dict:
        """One decision moment across N resolutions, under R-TB-3.

        Each resolution contributes the OHLCV of its newest bar CLOSED AT OR
        BEFORE this moment — for the driving resolution that is the bar just
        closed, for a coarser one it is typically the previous period's, and
        the difference is the whole rule. Nothing is interpolated toward the
        moment; the age of each is carried on the event instead.

        The base OHLCV is the DRIVING resolution's, because the decision is
        being taken at that bar's close and its close is the price in force.
        """
        driving = self.replay_adapter.driving_resolution
        base_bar = event.latest[driving]

        market_event = {
            "symbol": event.symbol,
            "venue": event.venue,
            # Apex's live/paper orders are market orders; replay mirrors that.
            "liquidity_role": "taker",
            "ts": event.ts,

            "open": base_bar.open,
            "high": base_bar.high,
            "low": base_bar.low,
            "close": base_bar.close,
            "price": base_bar.price,
            "volume": base_bar.volume,

            "resolutions": tuple(self.resolutions),
            # R-TB-3's rider: reported, not carried forward.
            "resolution_staleness_seconds": event.staleness,
        }
        for resolution in self.resolutions:
            bar = event.latest[resolution]
            suffix = field_suffix(resolution)
            for name, value in (("open", bar.open), ("high", bar.high),
                                ("low", bar.low), ("close", bar.close),
                                ("volume", bar.volume)):
                market_event[f"{name}{suffix}"] = value
        return market_event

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