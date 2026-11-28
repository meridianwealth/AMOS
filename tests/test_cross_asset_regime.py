"""The cross-asset estimator: does it still see what one instrument cannot?

**WHY THIS MODEL EXISTS.** `c1_1_oracle` requires
`regime_declared == "HIGH_VOLATILITY_DISLOCATION"`, and R-VOC-4 rules that
state emittable only by a model reading cross-asset inputs. The single-asset
estimator may not emit it *by ruling*, so C1 was unscoreable however good that
model became.

**THE FAILURE THIS GUARDS AGAINST IS NOT INACCURACY.** It is a dislocation
state that fires on ordinary drawdowns — which would make it a second, worse
RISK_OFF_TREND and quietly cost the vocabulary a name. Dislocation is a
CONJUNCTION: the term structure inverted AND names moving together. The tests
below hold that conjunction in place.
"""
import pytest

from adaptive_apex.contracts.regime import (
    CROSS_ASSET_STATES, MAX_SUPPORT_STATES, SINGLE_ASSET_STATES,
)
from adaptive_apex.runtime import cross_asset_regime as ca
from adaptive_apex.runtime.parameter_store import (
    ParameterSetAbsent, ParameterStore,
)
from adaptive_apex.runtime.regime_assess import RegimeAssess
from adaptive_apex.runtime.regime_estimator import RegimeEstimatorError

CALM = {"vix": 13.0, "term_ratio": 0.86, "participation": 0.20,
        "rho_proxy": 0.08}
SCARED = {"vix": 30.0, "term_ratio": 0.93, "participation": 0.75,
          "rho_proxy": 0.30}
DISLOCATED = {"vix": 45.0, "term_ratio": 1.15, "participation": 0.85,
              "rho_proxy": 0.70}


def panel(n=600, start="2014-01-01", row=None):
    """A panel with a CONTINUOUS spread, not a few repeated rows.

    **Two fixture defects were found here before this shape, and neither was
    a model defect.** A panel of one repeated row puts every fitted quantile
    exactly on that row's value. A panel of three DISTINCT rows at 81/14/5%
    puts the 80th percentile back on the calm value, because when 81% of days
    share a value that value IS the 80th percentile.

    Real panels are continuous — 3,926 rows of live VIX — so the fixture is
    too: a deterministic sawtooth over a realistic range, with the stressed
    tail large enough that the 0.70/0.80 quantiles land above calm.
    """
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    if row is not None:
        return {(d0 + dt.timedelta(days=i)).isoformat(): dict(row)
                for i in range(n)}
    out = {}
    for i in range(n):
        f = (i % 50) / 49.0                       # 0..1 sawtooth, no RNG
        out[(d0 + dt.timedelta(days=i)).isoformat()] = {
            "vix": 11.0 + 18.0 * f,               # 11 .. 29
            "term_ratio": 0.82 + 0.14 * f,        # 0.82 .. 0.96, no inversion
            "participation": 0.10 + 0.60 * f,     # 0.10 .. 0.70
            "rho_proxy": 0.05 + 0.35 * f,         # 0.05 .. 0.40
        }
    return out


def fitted(p=None):
    p = p or panel()
    end = sorted(p)[len(p) // 2]
    store = ParameterStore()
    ps = ca.fit(p, fit_input_span_end=end, recorded_at=end,
                effective_from=end, decided_by="test", decision_basis="fixture")
    store.register(ps)
    return store, ps, end


# ── the conjunction that makes dislocation a distinct state ──────────────────

def test_a_frightened_but_orderly_market_is_RISK_OFF_not_dislocation():
    """**THE ONE THAT MATTERS.** A high VIX alone is fear, and RISK_OFF_TREND
    already names it. A dislocation state that fires here is a second, worse
    RISK_OFF_TREND and costs the vocabulary a name."""
    _, ps, _ = fitted()
    dist, _ = ca._distribute(SCARED, ps.parameters)
    assert max(dist, key=dist.get) == "RISK_OFF_TREND"
    assert dist["HIGH_VOLATILITY_DISLOCATION"] < dist["RISK_OFF_TREND"]


def test_inversion_without_co_movement_is_not_dislocation():
    """Half the conjunction is not the conjunction. Backwardation on names
    still moving independently is a vol-market event, not a market-wide one."""
    _, ps, _ = fitted()
    row = dict(SCARED, term_ratio=1.20, rho_proxy=0.05)
    dist, _ = ca._distribute(row, ps.parameters)
    assert max(dist, key=dist.get) != "HIGH_VOLATILITY_DISLOCATION"


def test_co_movement_without_inversion_is_not_dislocation():
    """The other half, asserted separately so a change to either input
    cannot pass by compensating in the other."""
    _, ps, _ = fitted()
    row = dict(SCARED, term_ratio=0.88, rho_proxy=0.80)
    dist, _ = ca._distribute(row, ps.parameters)
    assert max(dist, key=dist.get) != "HIGH_VOLATILITY_DISLOCATION"


def test_both_together_IS_dislocation():
    """The firing control. Without it, a model that never emitted the state
    would pass all three checks above."""
    _, ps, _ = fitted()
    dist, _ = ca._distribute(DISLOCATED, ps.parameters)
    assert max(dist, key=dist.get) == "HIGH_VOLATILITY_DISLOCATION"


def test_a_calm_market_is_RISK_ON():
    _, ps, _ = fitted()
    dist, _ = ca._distribute(CALM, ps.parameters)
    assert max(dist, key=dist.get) == "RISK_ON_TREND"


# ── the vocabulary R-VOC-4 permits, and what it withholds ────────────────────

def test_it_emits_cross_asset_states_and_no_single_asset_ones():
    _, ps, _ = fitted()
    dist, _ = ca._distribute(DISLOCATED, ps.parameters)
    assert set(dist) <= CROSS_ASSET_STATES
    assert not set(dist) & SINGLE_ASSET_STATES


def test_a_call_carries_no_more_states_than_section_21_permits():
    _, ps, _ = fitted()
    dist, _ = ca._distribute(DISLOCATED, ps.parameters)
    assert len(dist) <= MAX_SUPPORT_STATES


def test_the_two_unavailable_states_name_the_missing_input():
    """**"The model never emits it" and "the model cannot see it" are
    different facts.** A reader asking why LIQUIDITY_STRESS never fires must
    get an answer, not an absence."""
    assert set(ca.NOT_EMITTABLE) == {"LIQUIDITY_STRESS",
                                     "COMMODITY_OR_INFLATION_SHOCK"}
    for state, why in ca.NOT_EMITTABLE.items():
        assert len(why) > 30 and ("depth" in why or "commodity" in why)
    assert not set(ca.EMITTED) & set(ca.NOT_EMITTABLE)
    assert set(ca.EMITTED) | set(ca.NOT_EMITTABLE) == CROSS_ASSET_STATES


def test_the_inversion_threshold_is_structural_not_fitted():
    """1.0 is where the term structure INVERTS. Fitting it would move the
    definition of backwardation to wherever the sample happened to sit."""
    _, ps, _ = fitted()
    assert ps.parameters["term_inversion"] == 1.0


# ── point-in-time, on the same terms as the single-asset model ───────────────

def test_the_fit_reads_only_rows_at_or_before_its_span_end():
    """The caller may hand the whole panel; only the declared span is used,
    and the count of what was used is recorded on the set."""
    p = panel(n=800)
    end = sorted(p)[400]
    ps = ca.fit(p, fit_input_span_end=end, recorded_at=end,
                effective_from=end, decided_by="test",
                decision_basis="fixture")
    assert ps.parameters["fit_rows"] == 401
    assert ps.window_depth_bars == 401


def test_estimating_before_the_parameters_existed_is_refused():
    store, _, _ = fitted()
    est = ca.CrossAssetEstimator(store)
    with pytest.raises(ParameterSetAbsent):
        est.estimate([dict(CALM, ts="2013-01-01")], computed_at="2013-01-01")


def test_a_fit_on_too_few_rows_is_refused():
    p = panel(n=100)
    with pytest.raises(RegimeEstimatorError, match="order statistic of noise"):
        ca.fit(p, fit_input_span_end=sorted(p)[-1],
               recorded_at=sorted(p)[-1], effective_from=sorted(p)[-1],
               decided_by="test", decision_basis="fixture")


def test_the_model_version_carries_the_knowledge_time():
    store, _, end = fitted()
    est = ca.CrossAssetEstimator(store)
    rows = [dict(CALM, ts=d) for d in sorted(panel())]
    est.estimate(rows, computed_at=rows[-1]["ts"])
    assert "known=" in est.model_version and end in est.model_version


# ── the two uncertainty reasons route differently ────────────────────────────

def test_a_missing_column_is_DATA_GAP_not_INSUFFICIENT_HISTORY():
    """§21's set routes each reason to a different response: a missing column
    is a feed to repair, a short window is history to wait for. Collapsing
    them sends someone to fix the wrong thing."""
    store, _, _ = fitted()
    est = ca.CrossAssetEstimator(store)
    rows = [dict(CALM, ts=d) for d in sorted(panel())]
    rows[-1] = {"ts": rows[-1]["ts"], "vix": 15.0}      # term_ratio missing
    _, reason = est.estimate(rows, computed_at=rows[-1]["ts"])
    assert reason == "DATA_GAP"


def test_a_short_window_is_INSUFFICIENT_HISTORY():
    store, _, _ = fitted()
    est = ca.CrossAssetEstimator(store)
    rows = [dict(CALM, ts=d) for d in sorted(panel())]
    _, reason = est.estimate(rows[-10:], computed_at=rows[-1]["ts"])
    assert reason == "INSUFFICIENT_HISTORY"


# ── it still passes through the real service ─────────────────────────────────

def test_calls_are_well_formed_through_RegimeAssess():
    store, _, _ = fitted()
    svc = RegimeAssess(estimator=ca.CrossAssetEstimator(store))
    rows = [dict(CALM, ts=d) for d in sorted(panel())]
    c = svc.assess(rows, computed_at=rows[-1]["ts"])
    assert c.information_set == "FILTERED"
    assert abs(sum(c.distribution.values()) - 1.0) < 1e-9
    assert c.declared_regime in CROSS_ASSET_STATES


def test_no_state_gets_probability_zero():
    """A zero is the model asserting a state is IMPOSSIBLE, and
    `RegimeCall.conviction` derives from the distribution — so a hard zero
    reports maximal certainty exactly where the model extrapolates hardest."""
    _, ps, _ = fitted()
    for row in (CALM, SCARED, DISLOCATED):
        dist, _ = ca._distribute(row, ps.parameters)
        assert all(v > 0.0 for v in dist.values())


def test_it_reads_no_clock():
    import inspect
    src = inspect.getsource(ca)
    for forbidden in ("datetime.now", "date.today", "time.time", "utcnow",
                      "random."):
        assert forbidden not in src, f"{forbidden} reached the estimator"
