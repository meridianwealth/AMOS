"""F40 / CL-137: the cross-asset estimator's logistic scales are FITTED in each
input's own robust dispersion (CROSS-2), and the loop keys its record on the
estimator version.

**THE DEFECT.** CROSS-1 scaled its four logistics by absolute constants with
no stated basis — 0.035 of VIX's standard deviation and 1.4 of the variance
ratio's — so on its own panel the VIX term was a step (inside its 5%-95% band
on 10.3% of held-out days) and the correlation and breadth terms never
saturated (100%). The call's confidence was set by whether VIX crossed 19.3.

**WHAT THESE PIN.** The scale is Qn x one shared width / ln 19, measured on
the fit span only; a set without scales is refused rather than defaulted;
CROSS-1 stays exactly reproducible; and the loop never skips or pools across
the two versions.
"""
import json
import math
import pathlib
import random
import sys

import pytest

from adaptive_apex.runtime import cross_asset_regime as ca
from adaptive_apex.runtime.parameter_store import ParameterStore
from adaptive_apex.runtime.regime_estimator import RegimeEstimatorError

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import cross_asset_loop as L  # noqa: E402


def naive_qn(xs):
    xs = sorted(xs)
    n = len(xs)
    h = n // 2 + 1
    k = h * (h - 1) // 2
    return 2.2219 * sorted(xs[j] - xs[i] for i in range(n)
                           for j in range(i + 1, n))[k - 1]


def panel(n=600, start="2014-01-01"):
    """The sawtooth the estimator's own tests use: continuous, no RNG."""
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    out = {}
    for i in range(n):
        f = (i % 50) / 49.0
        out[(d0 + dt.timedelta(days=i)).isoformat()] = {
            "vix": 11.0 + 18.0 * f, "term_ratio": 0.82 + 0.14 * f,
            "participation": 0.10 + 0.60 * f, "rho_proxy": 0.05 + 0.35 * f}
    return out


def fit(p, *, end=None, **kw):
    end = end or sorted(p)[len(p) // 2]
    return ca.fit(p, fit_input_span_end=end, recorded_at=end,
                  effective_from=end, decided_by="test",
                  decision_basis="fixture", **kw)


# ── Qn ────────────────────────────────────────────────────────────────────────

def test_qn_is_exact_against_the_naive_order_statistic():
    rng = random.Random(40)
    for t in range(120):
        n = rng.randint(2, 80)
        xs = ([rng.gauss(0, 1) for _ in range(n)] if t % 3 == 0 else
              [round(rng.random() * 4) for _ in range(n)] if t % 3 == 1 else
              [rng.lognormvariate(0, 1.5) for _ in range(n)])
        assert ca.qn_scale(xs) == naive_qn(xs)


def test_qn_is_consistent_for_the_gaussian():
    rng = random.Random(41)
    assert ca.qn_scale([rng.gauss(0, 2.0) for _ in range(4000)]) == \
        pytest.approx(2.0, rel=0.05)


def test_qn_barely_moves_when_two_percent_of_rows_spike_and_the_sd_does():
    import statistics
    rng = random.Random(42)
    xs = [math.exp(rng.gauss(2.8, 0.3)) for _ in range(2000)]
    spiked = xs[:1960] + [max(xs) * 3] * 40
    assert ca.qn_scale(spiked) / ca.qn_scale(xs) - 1 < 0.10
    assert statistics.pstdev(spiked) / statistics.pstdev(xs) - 1 > 0.40


# ── the fit ───────────────────────────────────────────────────────────────────

def test_cross2_records_each_scale_as_width_times_qn_of_the_fit_rows():
    p = panel()
    end = sorted(p)[len(p) // 2]
    ps = fit(p, end=end)
    assert ps.model_version == ca.MODEL_VERSION == "CROSS-2"
    rows = [r for d, r in p.items() if d <= end]
    for c in ca.REQUIRED:
        want = ca.SOFT_BAND_WIDTH * naive_qn([r[c] for r in rows]) / math.log(19)
        assert ps.parameters[ca.scale_key(c)] == pytest.approx(want, rel=1e-12)


def test_rows_after_the_fit_span_cannot_move_a_scale():
    p = panel()
    end = sorted(p)[len(p) // 2]
    moved = {d: (dict(r, vix=r["vix"] * 5, rho_proxy=0.99) if d > end else r)
             for d, r in p.items()}
    a, b = fit(p, end=end).parameters, fit(moved, end=end).parameters
    assert all(a[ca.scale_key(c)] == b[ca.scale_key(c)] for c in ca.REQUIRED)


def test_every_term_is_the_same_number_of_dispersions_wide():
    p = panel()
    end = sorted(p)[len(p) // 2]
    ps = fit(p, end=end).parameters
    rows = [r for d, r in p.items() if d <= end]
    widths = {c: ps[ca.scale_key(c)] * math.log(19) / ca.qn_scale(
        [r[c] for r in rows]) for c in ca.REQUIRED}
    assert max(widths.values()) == pytest.approx(min(widths.values()))


def test_a_column_with_no_dispersion_is_refused_not_defaulted():
    p = {d: dict(r, participation=0.4) for d, r in panel().items()}
    with pytest.raises(RegimeEstimatorError, match="no dispersion"):
        fit(p)


def test_an_unknown_model_version_is_refused():
    with pytest.raises(RegimeEstimatorError, match="unknown model version"):
        fit(panel(), model_version="CROSS-9")


def test_a_cross2_set_states_its_width_as_a_gap():
    gaps = " ".join(fit(panel()).stated_gaps)
    assert "chosen a priori" in gaps and "Qn" in gaps


# ── the calls ─────────────────────────────────────────────────────────────────

def _cross1_by_hand(row, p):
    """CROSS-1's arithmetic, written out, so the rebuilt set is checked
    against the model as it was rather than against itself."""
    s = lambda v, t, sc: 1 / (1 + math.exp(-max(-60, min(60, (v - t) / sc))))
    vh = s(row["vix"], p["vix_high"], 0.25)
    inv = s(row["term_ratio"], 1.0, 0.06)
    tog = s(row["rho_proxy"], p["rho_high"], 0.30)
    wk = s(row["participation"], p["participation_weak"], 0.25)
    dis = inv * tog
    d = {"HIGH_VOLATILITY_DISLOCATION": dis,
         "RISK_OFF_TREND": max(0.0, (vh + wk) / 2 - dis),
         "RISK_ON_TREND": max(0.0, 1 - vh - wk / 2)}
    d = {k: max(v, ca.FLOOR) for k, v in d.items()}
    t = math.fsum(d.values())
    return {k: v / t for k, v in d.items()}


def test_a_rebuilt_cross1_set_reproduces_cross1_calls_exactly():
    p = panel()
    ps = fit(p, model_version=ca.CROSS_1).parameters
    for row in list(p.values())[::7]:
        got, _ = ca._distribute(row, ps)
        want = _cross1_by_hand(row, ps)
        assert all(got[k] == pytest.approx(want[k], abs=1e-15) for k in want)


def test_a_set_carrying_no_scales_is_refused():
    p = panel()
    bare = {k: v for k, v in fit(p).parameters.items()
            if not k.startswith("scale_")}
    with pytest.raises(RegimeEstimatorError, match="no logistic scale"):
        ca._distribute(next(iter(p.values())), bare)


@pytest.mark.parametrize("col,a,b", [("vix", 1.7, -3.0),
                                     ("rho_proxy", 0.4, 0.1),
                                     ("participation", 2.5, 0.0)])
def test_re_uniting_a_quantile_thresholded_input_leaves_every_call_unchanged(col, a, b):
    p = panel()
    moved = {d: dict(r, **{col: a * r[col] + b}) for d, r in p.items()}
    p0, p1 = fit(p).parameters, fit(moved).parameters
    for d in list(p)[::5]:
        x, _ = ca._distribute(p[d], p0)
        y, _ = ca._distribute(moved[d], p1)
        assert all(x[k] == pytest.approx(y[k], abs=1e-12) for k in x)


def test_cross1_was_not_invariant_which_is_the_defect():
    p = panel()
    moved = {d: dict(r, vix=1.7 * r["vix"] - 3.0) for d, r in p.items()}
    p0 = fit(p, model_version=ca.CROSS_1).parameters
    p1 = fit(moved, model_version=ca.CROSS_1).parameters
    diffs = [abs(ca._distribute(p[d], p0)[0]["RISK_ON_TREND"]
                 - ca._distribute(moved[d], p1)[0]["RISK_ON_TREND"])
             for d in list(p)[::5]]
    assert max(diffs) > 1e-3


def test_the_estimator_labels_itself_with_the_RESOLVED_sets_version():
    p = panel()
    end = sorted(p)[len(p) // 2]
    for mv in ca.MODEL_VERSIONS:
        store = ParameterStore()
        store.register(fit(p, end=end, model_version=mv))
        est = ca.CrossAssetEstimator(store)
        rows = [dict(r, ts=d) for d, r in sorted(p.items())]
        est.estimate(rows, computed_at=rows[-1]["ts"])
        assert est.model_version.startswith(f"{mv}@")


# ── the loop's record ─────────────────────────────────────────────────────────

def _log(tmp_path, rows):
    log = tmp_path / "calls.jsonl"
    log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return log


def _row(bar, version=None, definition=None):
    r = {"as_of_bar": bar, "declared_regime": "RISK_ON_TREND",
         "panel_definition": definition or L.DEFINITION}
    if version:
        r["estimator_version"] = version
    return r


def test_the_loop_writes_and_keys_on_the_current_estimator_version():
    assert L.ESTIMATOR_VERSION == ca.MODEL_VERSION
    assert L.LEGACY_VERSION == ca.CROSS_1
    assert L.row_version({"as_of_bar": "x"}) == ca.CROSS_1
    assert L.row_version(_row("x", ca.MODEL_VERSION)) == ca.MODEL_VERSION


def test_cross1_calls_on_the_same_panel_do_not_make_the_cross2_sweep_skip(tmp_path):
    log = _log(tmp_path, [_row("2024-01-02"), _row("2024-01-03"),
                          _row("2024-01-03", ca.MODEL_VERSION)])
    assert L.recorded_bars(log, definition=L.DEFINITION) == \
        {"2024-01-02", "2024-01-03"}
    assert L.recorded_bars(log, definition=L.DEFINITION,
                           version=ca.MODEL_VERSION) == {"2024-01-03"}
    assert L.recorded_bars(log, definition=L.DEFINITION,
                           version=ca.CROSS_1) == {"2024-01-02", "2024-01-03"}


def test_two_estimator_versions_are_scored_apart():
    import datetime as dt
    bars = [(dt.date(2024, 1, 1) + dt.timedelta(days=i)).isoformat()
            for i in range(20)]
    fc = {"RISK_ON_TREND": 0.6, "RISK_OFF_TREND": 0.3,
          "HIGH_VOLATILITY_DISLOCATION": 0.1}

    def call(b, v):
        return dict(_row(b, v), fragility={"p_exit_within_5": 0.2,
                                           "basis": "MODEL"},
                    forecast_5={"candidate": fc, "climatology": fc})
    rows = [call(b, None) for b in bars] + [call(b, ca.MODEL_VERSION)
                                            for b in bars[:12]]
    one = L.score_recorded_calls(rows, definition=L.DEFINITION,
                                 version=ca.CROSS_1)["n_scored"]
    two = L.score_recorded_calls(rows, definition=L.DEFINITION,
                                 version=ca.MODEL_VERSION)["n_scored"]
    assert (one, two) == (15, 7)


# ── the real panel: CL-137's measured direction ───────────────────────────────

def test_on_the_real_panel_no_term_is_a_step_or_a_constant_any_more():
    from adaptive_apex.runtime import cross_asset_panel as CP
    if not CP.LIVE.exists():
        pytest.skip("live PANEL-I1 not on this machine")
    panel_rows = CP.load(CP.LIVE)
    pos = {r["ts"]: i for i, r in enumerate(panel_rows)}
    cut = pos[CP.EFFECTIVE_FROM]
    fitd = {r["ts"]: r for r in panel_rows[:cut]}
    held = panel_rows[cut:]
    share = {}
    for mv in ca.MODEL_VERSIONS:
        p = ca.fit(fitd, fit_input_span_end=CP.FIT_SPAN_END,
                   recorded_at=CP.FIT_SPAN_END, effective_from=CP.EFFECTIVE_FROM,
                   decided_by="test", decision_basis="real panel",
                   model_version=mv).parameters
        share[mv] = {c: sum(0.05 < ca._soft(r[c], p[ca.THRESHOLD_OF[c]],
                                            scale=p[ca.scale_key(c)]) < 0.95
                            for r in held) / len(held) for c in ca.REQUIRED}
    # CL-137 as measured: VIX a near-step, two terms never leaving the band.
    assert share[ca.CROSS_1]["vix"] < 0.15
    assert share[ca.CROSS_1]["rho_proxy"] == share[ca.CROSS_1]["participation"] == 1.0
    # CROSS-2: every term both inside and outside its band on real days.
    assert all(0.10 < v < 0.90 for v in share[ca.MODEL_VERSION].values())
