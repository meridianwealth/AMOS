from __future__ import annotations

from dataclasses import dataclass
from typing import Union

from adaptive_apex.contracts.resolution import AbsentResolution
from adaptive_apex.features.daily import DailyFeatures
from adaptive_apex.features.h4 import H4Features
from adaptive_apex.features.execution import ExecutionFeatures


@dataclass(frozen=True)
class FeatureBundle:
    """The features built for ONE event, across the resolutions it carries.

    R-TB-2 (2026-08-14): *"where a timeframe's series is absent, its features
    are simply not built — not defaulted, not fabricated, not inferred from
    another resolution."*

    So `daily` and `h4` may each hold an `AbsentResolution` instead of a
    feature object. **Field names and construction are unchanged** — every
    existing caller writing ``FeatureBundle(daily=..., h4=..., execution=...)``
    is untouched, and every consumer writing ``features.h4.zscore`` still
    works whenever h4 was built.

    When it was NOT built, that same expression raises `ResolutionAbsent`
    naming the resolution, what IS present, and that acquiring the series is
    the fix. That is the ruling's *"fails clearly rather than receiving a
    manufactured number"*, discharged at the line that wanted the value.

    `execution` is not resolution-bound — spread, EQS and entropy are
    properties of the venue at the moment of the decision, not of a bar
    interval — so it is always built and is never absent.
    """

    daily: Union[DailyFeatures, AbsentResolution]
    h4: Union[H4Features, AbsentResolution]
    execution: ExecutionFeatures

    @property
    def resolutions_built(self) -> tuple[str, ...]:
        """Which resolutions this bundle actually carries. The honest answer
        to "what does this event support", available without touching a field
        that might refuse."""
        built = []
        if not isinstance(self.daily, AbsentResolution):
            built.append("1d")
        if not isinstance(self.h4, AbsentResolution):
            built.append("4h")
        return tuple(built)
