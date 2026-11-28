from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AlphaDiagnostics:
    """
    Non-trading alpha observability object.

    This object must not approve trades, modify gates, or create execution intent.
    Its only job is to explain why the alpha model did or did not generate a
    long forecast and gross edge.
    """

    model_name: str

    trend_up: bool
    adx_14: float
    adx_min: float
    adx_pass: bool
    adx_nonzero: bool
    regime_valid: bool
    regime_reason: str
    regime_alignment: float

    breakout_up: bool
    prev_high_available: bool
    breakout_distance_bps: float
    range_expansion: bool
    volume_confirmed: bool
    trigger_valid: bool
    trigger_reason: str
    trigger_quality: float

    direction_long: bool
    gross_edge_bps: float
    gross_edge_generated: bool
    confidence: float
