from __future__ import annotations

from adaptive_apex.contracts.resolution import AbsentResolution
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.features.daily import DailyFeatureBuilder
from adaptive_apex.features.h4 import H4FeatureBuilder
from adaptive_apex.features.execution import ExecutionFeatureBuilder

#: The resolution each feature family is built from, and the market-event key
#: whose presence means that resolution's series reached this event.
#:
#: **Registering a series is configuration; defining a feature FAMILY is one
#: entry here.** R-TB-2 requires adding a resolution to be "never a rewrite",
#: and this is the honest statement of where that stands: `SeriesSet` admits
#: any resolution with no code change at all, and the feature layer covers two
#: of them today. A third — 1h, say — would need its family added to this
#: table and a builder written for it. That is additive, not a rewrite, and it
#: is stated here rather than claimed away.
_FAMILIES = (
    ("1d", "close_d"),
    ("4h", "close_4h"),
)


class FeatureEngine:
    """
    Orchestrates the feature builders and returns a typed FeatureBundle.

    **BUILDS THE TIMEFRAMES THE EVENT ACTUALLY CARRIES.** This method used to
    build daily, h4 and execution unconditionally, which is why removing the
    replay path's duplication would otherwise have made every single-series
    replay event raise inside `H4FeatureBuilder.build` at
    ``float(market_event["close_4h"])``.

    Presence is READ, not assumed: a family is built when its resolution's key
    is on the event and skipped when it is not. That is an observation of the
    event, not a default — the honesty of *who wrote those keys* is enforced
    upstream, at the adapter that must state a verified resolution before it
    may emit anything (R-TB-1).

    A path may also DECLARE what it carries by setting `resolutions` on the
    event. Where it does, the declaration is cross-checked against the keys
    and a declared-but-absent resolution is refused — the same
    declaration-plus-measurement pairing the sidecar loader uses, for the same
    reason: a declaration nothing checks is a comment.
    """

    def __init__(self):
        self.daily_builder = DailyFeatureBuilder()
        self.h4_builder = H4FeatureBuilder()
        self.execution_builder = ExecutionFeatureBuilder()

    def enrich(self, market_event: dict) -> FeatureBundle:
        present = tuple(res for res, key in _FAMILIES if key in market_event)

        declared = market_event.get("resolutions")
        if declared is not None:
            missing = [r for r in declared if r not in present]
            if missing:
                raise KeyError(
                    f"event declares resolutions {list(declared)} but carries "
                    f"no keys for {missing}. A declared resolution whose "
                    "fields are absent is a claim the event does not support; "
                    "it is refused rather than quietly built from whatever is "
                    "there (R-TB-1's cross-check, applied at the feature "
                    "boundary).")

        daily = (self.daily_builder.build(market_event) if "1d" in present
                 else AbsentResolution("1d", present, "in this market event"))
        h4 = (self.h4_builder.build(market_event) if "4h" in present
              else AbsentResolution("4h", present, "in this market event"))
        execution = self.execution_builder.build(market_event)

        return FeatureBundle(
            daily=daily,
            h4=h4,
            execution=execution,
        )
