"""L0 sentinel and the emission tick — stage 1 of the prospecting build.

Pins P-R30 (quality before anomaly, in the type), the zero-KC4 posture
(statistics only — the sentinel returns moments, never a verdict), P-R9
(absent data is reported, never silently skipped), P-R29 (the lane folds
from the ledger, last entry governs), Q3 (the emitted table is shadow mode),
and Q5 at the tick level (pending rows get statistics but never table rows).
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.prospecting.emission import (
    build_universe_v1,
    manual_lane_state,
    run_tick,
)
from adaptive_apex.prospecting.fabric_ledger import (
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.screening_gate import (
    ScreeningBuckets,
    ScreenOnTouchGate,
    crypto_screener_v1,
    equity_screener_v1,
)
from adaptive_apex.prospecting.sentinel import (
    SentinelMisuse,
    SentinelReading,
    compute_sentinel,
)
from adaptive_apex.prospecting.targeting_table import load as load_table


def _series(n=300, jump_at=None):
    # Dates count back from the tick date the tests use (2026-09-01) so
    # the planted world is date-coherent: the original synthetic dates
    # ended ~10 months before the tick, which the sentinel's staleness
    # check (addendum 226) rightly fails — the tests' intent (moments,
    # anomaly sigma, tick emission) never depended on stale dates.
    import datetime as _dt
    end = _dt.date(2026, 9, 1)
    out, price = [], 100.0
    for i in range(n):
        price *= 1.001 if i % 2 else 0.999
        if jump_at is not None and i == jump_at:
            price *= 2.0  # an 8+ sigma print against this quiet series
        out.append(((end - _dt.timedelta(days=n - 1 - i)).isoformat(),
                    price))
    return out


def test_sentinel_returns_moments_and_no_verdict():
    r = compute_sentinel(_series(), instrument="BTC-USD", venue="kraken",
                         computed_on="2026-09-01")
    assert r.quality_passed and r.bars_used == 300
    assert r.daily_vol is not None and r.daily_vol > 0
    # Zero KC4: the reading carries no edge claim of any kind.
    assert not any(hasattr(r, a) for a in ("sharpe", "signal", "entry", "verdict"))


def test_quality_fails_before_any_statistic_and_states_why():
    r = compute_sentinel(_series(50), instrument="X", venue="v",
                         computed_on="2026-09-01")
    assert not r.quality_passed and "50 bars" in r.quality_reasons[0]
    assert r.daily_vol is None  # no statistic from a failed probe

    bad = _series() + [("2025-12-31", float("nan"))]
    r2 = compute_sentinel(bad, instrument="X", venue="v",
                          computed_on="2026-09-01")
    assert not r2.quality_passed


def test_anomaly_on_a_failed_quality_reading_cannot_be_constructed():
    with pytest.raises(SentinelMisuse, match="P-R30"):
        SentinelReading(instrument="X", venue="v", computed_on="2026-09-01",
                        bars_used=10, first_date=None, last_date=None,
                        daily_vol=None, median_abs_return=None,
                        quality_passed=False, anomaly_flag=True)


def test_a_splice_scale_discontinuity_fails_quality_not_flags_anomaly():
    """Found live on the first tick (2026-09-01): the EODHD .CC composite
    splices a pre-2023 series onto Arbitrum under the same ARB ticker; the
    ±8.0 log-return seam put a false vol at rank 1 of the table. A >e^3
    single-bar move is a data error (quality fail), never an anomaly flag."""
    spliced = _series(300)
    date, price = spliced[150]
    spliced[150] = (date, price * 3000)  # a seam, not a market event
    r = compute_sentinel(spliced, instrument="ARB-USD", venue="kraken",
                         computed_on="2026-09-01")
    assert not r.quality_passed
    assert any("splice" in reason for reason in r.quality_reasons)
    assert not r.anomaly_flag and r.daily_vol is None


def test_a_jump_flags_an_anomaly_with_its_sigma_stated():
    r = compute_sentinel(_series(jump_at=200), instrument="X", venue="v",
                         computed_on="2026-09-01")
    assert r.quality_passed and r.anomaly_flag and "sigma" in r.anomaly_note


def test_the_universe_v1_carries_both_crypto_groups_and_the_equity_table():
    snap = build_universe_v1(version="u1", taken_on="2026-09-01")
    patches = snap.patches()
    assert "crypto/global/spot-route" in patches
    assert "crypto/global/research-only" in patches  # B enters, gate stalls it
    assert any(p.startswith("equity/US/") for p in patches)


def _tick(tmp_path, provider, pins=()):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    for e in pins:
        ledger.append(e)
    gate = ScreenOnTouchGate(ScreeningBuckets(), {
        "equity": equity_screener_v1(pass_valid_until="2026-12-31"),
        "crypto": crypto_screener_v1(pass_valid_until="2026-12-31"),
    })
    snap = build_universe_v1(version="u1", taken_on="2026-09-01")
    table_path = tmp_path / "targeting.json"
    summary = run_tick(snapshot=snap, gate=gate, ledger=ledger,
                       provider=provider, on="2026-09-01",
                       table_path=table_path)
    return summary, ledger, table_path


def test_a_tick_emits_a_shadow_table_and_ledgers_every_look(tmp_path):
    covered = {"BTC-USD", "ETH-USD", "DOGE-USD", "AAPL.US", "JPM.US"}

    def provider(node):
        return _series() if node.instrument in covered else None

    summary, ledger, table_path = _tick(tmp_path, provider)
    table = load_table(table_path)
    assert table.mode == "shadow"  # Q3: sole_source cannot be claimed here
    on_table = {r.instrument for r in table.rows}
    assert {"BTC-USD", "ETH-USD", "AAPL.US"} <= on_table
    assert "DOGE-USD" not in on_table  # pending got stats, never a row (Q5)
    assert "JPM.US" not in on_table    # fail shelf: no stats, no row

    entries = FabricLedger.read_all(ledger.path)
    looks = [e for e in entries if e.event is FabricEvent.LOOK]
    assert len(looks) == 4  # BTC, ETH, DOGE, AAPL — JPM is refused pre-look
    assert all(e.stage == "sentinel" and e.cost_vector for e in looks)
    # P-R9: everything uncovered is proposed, not skipped.
    proposals = [e for e in entries
                 if e.event is FabricEvent.ACQUISITION_PROPOSAL]
    assert len(proposals) == summary["unfetched_p_r9"] > 0


def test_park_removes_and_pin_ranks_first_from_the_ledger(tmp_path):
    def provider(node):
        return _series() if node.instrument in ("BTC-USD", "AAPL.US") else None

    pins = (
        FabricEntry(entry_id="park-eq", event=FabricEvent.PARK,
                    recorded_on="2026-09-01", occurred_at="2026-09-01",
                    patch_id="equity/US/tech",
                    reason="Hussain: equities wait for the ratio adapter"),
        FabricEntry(entry_id="pin-crypto", event=FabricEvent.PIN,
                    recorded_on="2026-09-01", occurred_at="2026-09-01",
                    patch_id="crypto/global/spot-route",
                    reason="Hussain: majors this phase"),
    )
    _, _, table_path = _tick(tmp_path, provider, pins=pins)
    table = load_table(table_path)
    instruments = [r.instrument for r in table.rows]
    assert "AAPL.US" not in instruments          # parked patch left the table
    assert table.rows[0].instrument == "BTC-USD"  # pinned patch ranks first
    assert table.rows[0].pinned and "majors" in table.rows[0].pin_reason


def test_the_lane_folds_last_entry_per_patch(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    for i, event in enumerate((FabricEvent.PIN, FabricEvent.PARK)):
        ledger.append(FabricEntry(
            entry_id=f"lane-{i}", event=event,
            recorded_on="2026-09-01", occurred_at=f"2026-09-01T0{i}:00",
            patch_id="crypto/global/spot-route", reason="because"))
    state = manual_lane_state(ledger.path)
    assert state["crypto/global/spot-route"].event is FabricEvent.PARK
