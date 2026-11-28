"""Staleness + identity quality checks (ledger addendum 226) — the
AUSD/USDS ticker-collision class, in the shape it ACTUALLY occurred:
reused vendor tickers on dead tokens (gradual death, no single-bar
splice) and fresh series tracking the wrong asset (JUP/ARB class).

Research basis on record in sentinel.py and addendum 226: Ince-Porter
2006 (grade A, vendor screens), Alexander-Dakos 2020 (grade A, crypto
vendor identity), Lo-MacKinlay/Lesmond (grade A, CONTRARY — thin
markets legitimately print stale-looking returns, answered here by the
thin-but-alive test and by park-never-delete semantics). Thresholds
grade D from the estate's own cache (bimodal recency; measured
collision ratios).
"""

from __future__ import annotations

import math

from adaptive_apex.prospecting.sentinel import (
    IDENTITY_MAX_RATIO, STALE_MAX_AGE_DAYS, compute_sentinel)


def _series(start_day, n, price_fn):
    """Daily series of n bars starting 2026-01-01 + start_day offset."""
    import datetime as dt
    d0 = dt.date(2025, 1, 1) + dt.timedelta(days=start_day)
    return [((d0 + dt.timedelta(days=i)).isoformat(), price_fn(i))
            for i in range(n)]


AS_OF = "2026-09-09"


def test_planted_dead_token_gradual_death_fails_quality_as_stale():
    """The REAL collision shape: a 2% daily death spiral ending years
    ago — no single bar trips the splice guard, but the series is stale
    and fails quality with the reason named."""
    series = _series(0, 300, lambda i: 1.0 * (0.98 ** i))   # ends 2025-10
    r = compute_sentinel(series, instrument="AUSD-USD", venue="kraken",
                         computed_on=AS_OF)
    assert not r.quality_passed
    assert any("stale series" in x for x in r.quality_reasons)
    assert r.daily_vol is None            # garbage never ranks


def test_planted_fresh_collision_fails_identity_with_reference():
    """The JUP/ARB class: series is CURRENT (staleness cannot catch it)
    but tracks a different asset — the venue reference exposes it."""
    series = _series(560, 60, lambda i: 0.0003 + 0.00001 * (i % 5))
    assert series[-1][0] >= "2026-08-01"          # fresh, by construction
    r = compute_sentinel(series, instrument="JUP-USD", venue="kraken",
                         computed_on=AS_OF, min_bars=30,
                         reference_price=0.25)
    assert not r.quality_passed
    assert any("identity mismatch" in x for x in r.quality_reasons)
    assert any("ticker collision" in x for x in r.quality_reasons)


def test_contrary_protection_thin_but_alive_asset_passes():
    """Lo-MacKinlay/Lesmond: an illiquid asset prints many zero returns
    — that is thin trading, not a defect. Recent bars + matching price
    must PASS quality (over-rejection would cost real coverage)."""
    series = _series(430, 190, lambda i: 0.05 if i % 7 else 0.0505)
    r = compute_sentinel(series, instrument="THIN-USD", venue="kraken",
                         computed_on=AS_OF, min_bars=30,
                         reference_price=0.0502)
    assert r.quality_passed, r.quality_reasons
    assert r.daily_vol is not None


def test_reference_absent_is_a_named_gap_not_a_silent_verdict():
    """No reference snapshot -> no identity claim either way; staleness
    still applies on its own evidence."""
    fresh = _series(560, 60, lambda i: 0.0003)
    r = compute_sentinel(fresh, instrument="X-USD", venue="kraken",
                         computed_on=AS_OF, min_bars=30,
                         reference_price=None)
    assert r.quality_passed          # nothing convicts it without a reference
    stale = _series(0, 60, lambda i: 0.0003)
    r2 = compute_sentinel(stale, instrument="X-USD", venue="kraken",
                          computed_on=AS_OF, min_bars=30,
                          reference_price=None)
    assert not r2.quality_passed     # staleness needs no reference


def test_drift_within_threefold_is_never_a_collision():
    """3x is generous to real drift (fresh median measured 1.04x): a
    fresh series 2.5x off the reference passes identity."""
    series = _series(560, 60, lambda i: 1.0)
    r = compute_sentinel(series, instrument="Y-USD", venue="kraken",
                         computed_on=AS_OF, min_bars=30,
                         reference_price=2.5)
    assert r.quality_passed, r.quality_reasons


def test_splice_guard_still_fires_on_single_bar_jumps():
    series = _series(560, 60, lambda i: 1.0 if i < 30 else 10000.0)
    r = compute_sentinel(series, instrument="Z-USD", venue="kraken",
                         computed_on=AS_OF, min_bars=30)
    assert not r.quality_passed
    assert any("splice" in x for x in r.quality_reasons)


def test_thresholds_are_the_ruled_measured_ones():
    assert STALE_MAX_AGE_DAYS == 30
    assert IDENTITY_MAX_RATIO == 3.0
