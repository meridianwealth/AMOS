from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AlphaForecast:
    """
    Canonical forward-looking alpha object.

    This is the object that should eventually replace fake/hardcoded
    strategy edge and label-derived kernel edge.
    """
    direction: str              # "long" or "flat"
    gross_edge_bps: float       # expected favorable move before costs
    confidence: float           # 0.0 .. 1.0
    horizon_days: int
    stop_bps: float
    target_bps: float
    regime_alignment: float     # 0.0 .. 1.0
    model_name: str
    #: **THE WINDOW THIS FORECAST WAS COMPUTED ON — DECLARED BY THE MODEL.**
    #:
    #: Family H1-1: *"a different indicator under the same name"*. A record
    #: that cannot say which window produced a signal cannot identify the
    #: indicator at all.
    #:
    #: **DECLARED, NEVER DERIVED FROM BEHAVIOUR.** A value inferred from what
    #: the model did could not disagree with what the model did, and H1-1
    #: exists precisely to catch that disagreement — deriving it would make
    #: the scenario a tautology.
    #:
    #: `None` where a model computes on no window (a constant forecast), which
    #: is a real answer rather than a missing one.
    lookback: int | None = None