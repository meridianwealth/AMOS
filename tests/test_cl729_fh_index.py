"""F208 / CL-729 — the attention index's yield on the costly rung (`fh|300`), PROVISIONAL.

Research: research/R-CL729-fresh-four-steps.md (READY; gate scripts/mc_cl729_fresh_step4.py GREEN,
fh|300 chosen) on A2's research/R-CL729-index-terms.md. The module is
adaptive_apex/prospecting/pass_yield.py.

PLANT (the fault): two patches with the SAME hits in the same attempts, one with judged passes and one
without, read the SAME index on the shipped path: the index cannot see rung 2. GREEN TWIN: the same
pool, healthy, keeps its rung-1 units after the fh feed.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.prospecting import attention_index as AI
from adaptive_apex.prospecting import pass_yield as PY
from adaptive_apex.prospecting.attention_index import PatchEvidence, attention_index


def _ev(pid, n, hit, passes, *, measured=True):
    return PatchEvidence(patch_id=pid, looks=n, finds=float(round(hit * n)), spend=float(n),
                         trials_in_cluster=n, passes=passes if measured else None,
                         pass_attempts=n if measured else None)


def _store():
    """Today's live patches with >= 100 attempts, from artifacts/cl729_fresh/step1_forward_run1.json
    (F5 rows, 2026-12-02): attempts, hit yield, judged passes."""
    rows = {
        "equity/US/semis": (569, 0.7065, 9), "equity/HK/unclassified": (233, 0.8155, 0),
        "equity/KR/unclassified": (226, 0.6814, 2), "equity/CH/unclassified": (292, 0.6781, 2),
        "equity/UK/unclassified": (109, 0.6422, 1), "equity/US/unclassified": (6047, 0.62, 12),
        "equity/US/tech": (720, 0.5694, 0), "equity/US/health": (401, 0.5337, 0),
        "equity/US/energy": (186, 0.4731, 0), "equity/CA/unclassified": (597, 0.6114, 0),
        "crypto/global/board-admitted": (1544, 0.9676, 1), "crypto/global/spot-route": (2918, 0.8328, 0),
        "crypto/global/lookthrough-admitted": (291, 0.9519, 1), "crypto/global/research-only": (654, 0.9113, 0),
        "forex/global/majors": (2072, 0.7302, 9), "commodity/global/physical-etf": (726, 0.657, 0),
    }
    return [_ev(p, n, h, k) for p, (n, h, k) in rows.items()]


def _value(ev, pool, wl, **kw):
    return attention_index(ev, pool_yield_per_cost=pool, window_looks=wl, **kw).value


# ------------------------------------------------------------------ plant and twin
def test_plant_equal_hits_unequal_passes_index_must_tell_them_apart():
    """RED on the shipped path: `with_passes` and `none` differ only in judged passes, and the
    shipped index reads them equal. Under fh the patch with passes ranks above."""
    pool = [_ev("equity/A/x", 500, 0.6, 6), _ev("equity/B/x", 500, 0.6, 0),
            _ev("equity/C/x", 2000, 0.6, 5), _ev("equity/D/x", 800, 0.7, 3)]
    tot = sum(e.spend for e in pool)
    hit_pool = sum(e.finds for e in pool) / tot
    shipped = {e.patch_id: _value(e, hit_pool, int(tot)) for e in pool}
    assert shipped["equity/A/x"] == shipped["equity/B/x"]          # the fault, as shipped
    fed = PY.apply(pool, PY.fit_boundary(pool, phase="2026Q4"))
    fh = {e.patch_id: _value(e, hit_pool, int(tot), depletion_scale=300.0,
                             depletion_basis="derived from data") for e in fed}
    assert fh["equity/A/x"] > fh["equity/B/x"]


def test_twin_the_fh_feed_keeps_rung1_units():
    """GREEN twin: the attempt-weighted pool mean of the fed yield equals the pool hit yield, so the
    exploration bonus (P-R15) and the cost step keep their units; looks, spend and passes unchanged."""
    pool = _store()
    tot = sum(e.spend for e in pool)
    hit_pool = sum(e.finds for e in pool) / tot
    fed = PY.apply(pool, PY.fit_boundary(pool, phase="2026Q4"))
    assert sum(e.finds for e in fed) / tot == pytest.approx(hit_pool, rel=1e-12)
    for a, b in zip(pool, fed):
        assert (a.patch_id, a.looks, a.spend, a.passes, a.pass_attempts) == \
               (b.patch_id, b.looks, b.spend, b.passes, b.pass_attempts)


# ------------------------------------------------------------------ the fit
def test_store_fit_reads_the_measured_slope():
    fit = PY.fit_boundary(_store(), phase="2026Q4")
    lo, hi = fit.beta_interval
    assert lo > 0 and fit.beta == fit.beta_fitted
    assert 5.0 <= fit.beta <= 20.0                 # step 1 F5: 11.0 (6.25-15.5) on the full store
    assert fit.passes == 37 and fit.patches == 16


def test_a_slope_whose_interval_covers_zero_is_set_to_zero_and_said():
    flat = [_ev("equity/A/x", 600, 0.5, 2), _ev("equity/B/x", 600, 0.7, 2),
            _ev("equity/C/x", 600, 0.6, 1), _ev("equity/D/x", 600, 0.55, 2)]
    fit = PY.fit_boundary(flat, phase="2026Q4")
    assert fit.beta_interval[0] <= 0 <= fit.beta_interval[1]
    assert fit.beta == 0.0
    if fit.beta_fitted != 0.0:
        assert "covers 0" in fit.basis
    # beta = 0: the synthetic rate is the class rate, so fh is the class-shrunk posterior
    for ev in flat:
        assert PY.fh_rate(ev, fit) == pytest.approx((fit.class_rate["equity"] * PY.N0 + ev.passes)
                                                    / (PY.N0 + ev.pass_attempts))


def test_report_iv_names_the_store_conflict_and_acts_on_nothing():
    """LIMIT L7 as a report: HK (0 in 233, about 5 expected) is listed; the rate is still fh's."""
    pool = _store()
    fit = PY.fit_boundary(pool, phase="2026Q4")
    named = {r["patch_id"]: r for r in fit.report}
    assert "equity/HK/unclassified" in named
    assert named["equity/HK/unclassified"]["expected"] >= PY.REPORT_EXPECTED
    hk = next(e for e in pool if e.patch_id == "equity/HK/unclassified")
    syn = fit.class_rate["equity"] * math.exp(fit.beta * (hk.finds / hk.spend - fit.class_hit["equity"]))
    assert PY.fh_rate(hk, fit) == pytest.approx((syn * PY.N0) / (PY.N0 + hk.pass_attempts))


def test_an_unmeasured_patch_is_left_out_of_the_fit_and_reads_its_synthetic_rate():
    pool = _store() + [_ev("equity/US/payments", 0, 0.0, 0, measured=False)]
    fit = PY.fit_boundary(pool, phase="2026Q4")
    assert fit.patches == 16
    new = pool[-1]
    assert PY.fh_rate(new, fit) == pytest.approx(
        fit.class_rate["equity"] * math.exp(fit.beta * (0.0 - fit.class_hit["equity"])))


def test_a_class_with_no_passes_floors_not_zero():
    pool = _store()
    fit = PY.fit_boundary(pool, phase="2026Q4")
    com = next(e for e in pool if e.patch_id.startswith("commodity/"))
    assert PY.fh_rate(com, fit) > 0.0


def test_no_measured_patch_refuses():
    with pytest.raises(PY.PassYieldMisuse):
        PY.fit_boundary([_ev("equity/A/x", 10, 0.5, 0, measured=False)], phase="2026Q4")


# ------------------------------------------------------------------ frozen for the phase
def test_the_fit_is_frozen_for_its_phase_and_refit_at_the_next(tmp_path):
    path = tmp_path / "index_boundary_fits.jsonl"
    pool = _store()
    a = PY.frozen_fit(path, pool, phase="2026Q4", on="2026-12-02")
    moved = [PatchEvidence(**{**e.__dict__, "passes": 0}) for e in pool]
    b =PY.frozen_fit(path, moved, phase="2026Q4", on="2026-12-15")
    assert b == a                                      # same phase: the stored fit, not a refit
    c = PY.frozen_fit(path, _store()[:8], phase="2027Q1", on="2027-01-02")
    assert c.phase == "2027Q1" and c != a
    rows = path.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 2


# ------------------------------------------------------------------ the index's scale
def test_no_scale_passed_is_the_shipped_index_exactly():
    ev = _ev("equity/A/x", 240, 0.6, 2)
    r = attention_index(ev, pool_yield_per_cost=0.5, window_looks=1000)
    assert f"(scale {AI.DEPLETION_SCALE} a priori)" in r.basis
    assert AI.DEPLETION_SCALE == 24.0


def test_a_passed_scale_needs_its_basis_and_is_written_into_the_basis():
    ev = _ev("equity/A/x", 240, 0.6, 2)
    with pytest.raises(AI.AttentionIndexMisuse):
        attention_index(ev, pool_yield_per_cost=0.5, window_looks=1000, depletion_scale=300.0)
    r24 = attention_index(ev, pool_yield_per_cost=0.5, window_looks=1000)
    r300 = attention_index(ev, pool_yield_per_cost=0.5, window_looks=1000, depletion_scale=300.0,
                           depletion_basis="derived from data")
    assert r300.value > r24.value
    assert "(scale 300.0 derived from data)" in r300.basis


def test_store_ranking_under_fh_puts_measured_passes_above_hit_permissive_crypto():
    """A8's surrogate paradox on today's store: under fh every crypto patch (hit 0.83-0.97, 2 passes
    in 5,407) ranks below US/semis (9 in 569)."""
    pool = _store()
    tot = sum(e.spend for e in pool)
    hit_pool = sum(e.finds for e in pool) / tot
    fed = PY.apply(pool, PY.fit_boundary(pool, phase="2026Q4"))
    fh = {e.patch_id: _value(e, hit_pool, int(tot), depletion_scale=300.0,
                             depletion_basis="derived from data") for e in fed}
    assert all(fh["equity/US/semis"] > v for p, v in fh.items() if p.startswith("crypto/"))
