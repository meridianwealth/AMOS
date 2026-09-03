"""The data gate's read-only estimate mode and the splice-seam waiver —
stage 3 of the prospecting build (same module, two callers, no fourth copy).

Pins: the probe reuses `evaluate` (its checks ARE the gate's checks), the
trade estimate follows R-CL-22's bars-x-turnover wording, the caveat rides
every estimate, and the splice seam found live on 2026-09-01 (ARB/VET/STX/
TAO ticker collisions) is now on the hard gate's record as a WAIVER — the
posture (record, don't flip ready) is deliberate and traced in the module.
"""

from __future__ import annotations

import pytest

from adaptive_apex.research.data_gate import (
    AvailabilityEstimate,
    estimate,
    evaluate,
)


def _closes(n=600, splice_at=None):
    from datetime import date, timedelta
    out = {}
    price = 100.0
    for i in range(n):
        price *= 1.001 if i % 2 else 0.999
        if splice_at is not None and i == splice_at:
            price *= 3000.0
        out[(date(2024, 1, 1) + timedelta(days=i)).isoformat()] = price
    return out


def _probe(**over):
    kwargs = dict(
        instrument="BTC-USD", dated_closes=_closes(),
        fields_present=("close",), bar_size="1d",
        provenance="survivorship-free vendor composite, probe read",
        tradeable=True, family_trips_per_bar=0.05, fetch_cost=0.0)
    kwargs.update(over)
    return estimate(**kwargs)


def test_the_probe_reuses_the_gates_own_checks():
    est = _probe()
    assert isinstance(est, AvailabilityEstimate)
    names = {c.name for c in est.checks}
    # The gate's checks, verbatim — not a parallel re-implementation.
    assert {"history_length", "interior_gaps", "ohlc_fields",
            "point_in_time_declaration", "tradeable",
            "splice_seam"} <= names


def test_the_trade_estimate_is_bars_times_turnover_r_cl_22():
    est = _probe()
    assert est.estimated_trades == pytest.approx(600 * 0.05, abs=0.11)
    assert est.bars_available == 600


def test_the_caveat_rides_every_estimate():
    assert "hard gate runs unchanged" in _probe().caveat


def test_an_ineligible_instrument_probes_not_ready():
    assert _probe(tradeable=None).would_be_ready is False


def test_the_splice_seam_is_recorded_as_a_waiver_not_a_kill():
    verdict = evaluate(
        instrument="ARB-USD", dated_closes=_closes(splice_at=300),
        fields_present=("close",), bar_size="1d",
        provenance="survivorship-free vendor composite",
        tradeable=True, regime_labels={}, family_trips_per_bar=0.05,
        minimum_trades_per_cell=30,
        minimum_trades_provenance="test fixture, a priori")
    seam = next(c for c in verdict.checks if c.name == "splice_seam")
    assert not seam.met and seam.waiver
    assert "20x" in seam.consequence
    # Deliberate posture: the seam is recorded, ready is not flipped —
    # hardening existing verdicts is §46.3's route, not this act's.
    assert verdict.ready
    clean = evaluate(
        instrument="BTC-USD", dated_closes=_closes(),
        fields_present=("close",), bar_size="1d",
        provenance="survivorship-free vendor composite",
        tradeable=True, regime_labels={}, family_trips_per_bar=0.05,
        minimum_trades_per_cell=30,
        minimum_trades_provenance="test fixture, a priori")
    assert next(c for c in clean.checks if c.name == "splice_seam").met
