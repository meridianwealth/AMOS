from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle

#: A model whose scorecard row has NOT been established.
#:
#: **Recorded, never inferred.** The library
#: (`ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx`, 244 rows — archived
#: 2026-08-27; the live file of the old name is now the creation loop's
#: F-series template and holds no v1.7 rows) and the
#: implemented models drifted apart because nothing linked them: `ema_regime_v3`
#: was ruled into `strategy.active` and only afterwards found to have no slotted
#: row, its four nearest analogues all rejected by the panel. Nothing surfaced
#: that, because nothing connected a model to a row.
#:
#: **An unknown recorded as unknown is worth more than a plausible wrong ID.**
#: Nearest-mechanism candidates exist for three of the four unknowns and every
#: one of them is inference from prose rather than measurement — S076 was the
#: closest offered for `trend_breakout_v1` and differs materially from it
#: (Donchian 20-55 with an ATR stop, against a 20-bar high breakout with an
#: ADX/EMA filter). Writing that ID down would create a link the evidence does
#: not support, and the next reader could not tell it from a measured one.
SCORECARD_ID_UNKNOWN = "UNKNOWN"


class BaseAlphaModel(ABC):
    """The alpha contract, and the model's own declaration of identity.

    WHY `scorecard_id` LIVES HERE AND NOT ON THE REGISTRY
    ------------------------------------------------------
    Argued from the code, and the code settles it two ways.

    **1. The registry does not hold every model.** `_STRATEGY_REGISTRY` names
    three — `trend_breakout_v1`, `mean_reversion_v2`, `ema_regime_v3` — while
    five classes subclass this one. `BreadthThrustModel` and
    `EmpiricalBucketForecastModel` are not registered at all. Putting the field
    on the registry would therefore **exclude the only model whose ID is
    actually known** (S023), which is the reverse of the point.

    **2. The registry's own docstring rules it out**: *"Deliberately
    lightweight: no metadata, no lifecycle, no instantiation parameters."* A
    scorecard row is metadata about the strategy, not about its registration —
    a model has the same library identity whether or not anything selects it.

    So: **one place, and it is the class** (R-002). The registry stays a
    name-to-class lookup.

    **THERE IS NO DEFAULT, DELIBERATELY.** `scorecard_id` is annotated and not
    assigned, so it does not exist until a subclass sets it. A default —
    including `SCORECARD_ID_UNKNOWN` — would let a model that declares nothing
    inherit a value that reads as a considered "unknown", and silence would be
    indistinguishable from a decision. `tests/test_scorecard_traceability.py`
    checks each concrete subclass's own `__dict__`, so an inherited value does
    not satisfy it either.
    """

    #: `"S023 · v1.7"` — the row's `Strategy ID & version`, verbatim — or
    #: `SCORECARD_ID_UNKNOWN`. Declared by every concrete subclass; see above
    #: for why there is no default.
    scorecard_id: ClassVar[str]

    @abstractmethod
    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        raise NotImplementedError
