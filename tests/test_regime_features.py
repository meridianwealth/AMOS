"""R-EST-7 — the feature vector, its stationarity, and its R-TB-3 compliance."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from adaptive_apex.research.regime_features import (
    DRAWDOWN_LOOKBACK,
    FEATURE_NAMES,
    FEATURE_SPECS,
    RV_LOOKBACK,
    WARMUP_BARS,
    build_features,
    feature_correlations,
)
from adaptive_apex.research.regime_fit import MIN_WINDOW_BARS
from adaptive_apex.series.provenance import load_provenance

REPO = Path(__file__).resolve().parents[1]
BTC_1D = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"


def _trusted_closes():
    provenance = load_provenance(BTC_1D)
    rows = [json.loads(line) for line in
            BTC_1D.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r["close"] for r in rows[:provenance.trusted_bars]]


# ═══════════════ the specification


def test_the_observable_is_a_vector_not_a_scalar():
    """R-EST-7: at minimum log returns PLUS a realized-volatility measure."""
    assert FEATURE_NAMES == ("log_return", "log_realized_vol", "drawdown")
    assert len(FEATURE_SPECS) == 3
    assert {s.name for s in FEATURE_SPECS} == set(FEATURE_NAMES)


def test_every_feature_records_a_stationarity_basis():
    """A trending indicator misleads the model and must be differenced or
    detrended — so each feature says why it is stationary."""
    for spec in FEATURE_SPECS:
        assert len(spec.stationarity_basis) > 100, spec.name


def test_no_feature_declares_a_forward_reach():
    for spec in FEATURE_SPECS:
        assert spec.reaches_forward is False, spec.name


def test_the_lookbacks_are_the_proposed_values():
    """R1: both are chosen a priori with bases in `regime_features`."""
    assert RV_LOOKBACK == 20            # ~1 month; SE of sd ≈ 16% at n=20
    assert DRAWDOWN_LOOKBACK == 60      # ~1 quarter
    assert WARMUP_BARS == 60            # the binding one


# ═══════════════ R-TB-3 compliance, asserted by PERTURBATION


def test_no_feature_reaches_forward():
    """**THE R-TB-3 CHECK, AND IT IS A PERTURBATION NOT AN INSPECTION.**

    Changing a LATER close must not move any earlier feature row. A window
    that accidentally centred itself, or an off-by-one that included `t+1`,
    fails here — and neither is visible by reading a slice expression.
    """
    closes = _trusted_closes()[:400]
    base, _ = build_features(closes)

    perturbed = list(closes)
    perturbed[300] *= 1.5                       # a violent late change
    after, _ = build_features(perturbed)

    # Row i covers close index i + WARMUP_BARS. The change is at close 300, so
    # rows covering closes < 300 must be untouched.
    last_clean = 300 - WARMUP_BARS
    for i in range(last_clean):
        assert base[i] == pytest.approx(after[i], abs=1e-15), (
            f"feature row {i} moved when a LATER close changed — a feature "
            "is reading the future")
    assert base[last_clean] != pytest.approx(after[last_clean], abs=1e-12)


def test_each_row_uses_only_bars_at_or_before_its_own():
    """The boundary stated positively: the realized-volatility window ends AT
    the current bar, and the drawdown peak is taken over a window ending at
    the current bar."""
    closes = _trusted_closes()[:200]
    rows, first = build_features(closes)
    assert first == WARMUP_BARS

    # Rebuilding from a TRUNCATED series must reproduce every row that the
    # truncation still covers — the prefix property, at the feature layer.
    for cut in (120, 160, 199):
        short, _ = build_features(closes[:cut + 1])
        for i in range(len(short)):
            assert short[i] == pytest.approx(rows[i], abs=1e-15)


# ═══════════════ the real series


def test_the_usable_span_clears_the_floor_after_warm_up():
    """The warm-up shortens the fit's span, and the cost is REPORTED."""
    closes = _trusted_closes()
    rows, _ = build_features(closes)

    assert len(closes) == 1237                  # trusted prefix (R-TB-4)
    assert len(rows) == 1177                    # 1236 returns less 59
    assert len(rows) == (len(closes) - 1) - (WARMUP_BARS - 1)
    assert len(rows) >= MIN_WINDOW_BARS, "R-EST-5's 250-bar floor"


def test_the_features_are_not_collinear():
    """**MEASURED, NOT ASSUMED.** A multivariate Gaussian HMM with
    near-collinear features has a near-singular covariance and fits something
    meaningless, so the number belongs in the record."""
    rows, _ = build_features(_trusted_closes())
    matrix = feature_correlations(rows)

    for i in range(3):
        assert matrix[i][i] == pytest.approx(1.0)
        for j in range(3):
            if i != j:
                assert abs(matrix[i][j]) < 0.5, (
                    f"{FEATURE_NAMES[i]} and {FEATURE_NAMES[j]} correlate at "
                    f"{matrix[i][j]:.3f} — too close for a full-covariance fit")

    # And specifically: the drawdown is NOT a third volatility measure.
    assert abs(matrix[1][2]) < 0.4


def test_the_drawdown_is_bounded_and_therefore_cannot_trend():
    rows, _ = build_features(_trusted_closes())
    drawdowns = [row[2] for row in rows]
    assert max(drawdowns) <= 0.0
    assert min(drawdowns) > -1.0


def test_the_volatility_feature_is_the_log_not_the_level():
    """Raw realized volatility is right-skewed; a Gaussian emission would put
    a state on the skew — the same failure as the first fit."""
    rows, _ = build_features(_trusted_closes())
    logs = [row[1] for row in rows]
    assert all(v < 0 for v in logs)             # sd < 1, so log sd < 0
    levels = [math.exp(v) for v in logs]

    def skew(xs):
        n = len(xs)
        m = sum(xs) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / n)
        return sum((x - m) ** 3 for x in xs) / (n * sd ** 3)

    assert abs(skew(logs)) < abs(skew(levels)), (
        "the log transform did not reduce skew — check the feature")


# ═══════════════ refusals


def test_a_non_positive_close_is_refused():
    with pytest.raises(ValueError, match="invent an observation"):
        build_features([100.0] * 60 + [0.0, 100.0])


def test_a_series_too_short_for_the_warm_up_is_refused():
    with pytest.raises(ValueError, match="warm-up"):
        build_features([100.0] * 10)
