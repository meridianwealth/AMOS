"""F184 / CL-978 (R-CL978-1, option (a), PROVISIONAL under ledger 0766b79b; session A6):
the walk-forward-only Sharpe is RECORDED on every new judged row, the forward
expectation's record says truly what its walk-forward test stands on, and the
re-admission of the real walk-forward into EB_HC is BUILT but held OFF (its
switch is a ruling, `forward_expectation.WALK_FORWARD_READMITTED`).

PLANTS (red on HEAD 83265cea): the record drops the folds' own Sharpe (the loop
keeps only walk-forward PLUS holdout, `research/R-CL978-walk-forward-basis.md`
step 1), and the expectation's words say "the gate's wf = dev", true of the
gate and false of the system since CL-697.
TWINS (green on HEAD and after): with the switch OFF no figure moves, and
EB_HC still reproduces the gated estimator exactly.
"""
from __future__ import annotations

import math

import pytest


def _reading(oos_folds, held):
    from adaptive_apex.research import fold_refit as fr
    folds = tuple(fr.FoldRead(index=i, train_bars=100, test_bars=len(r), selected=bool(r),
                              reason="", returns=tuple(r)) for i, r in enumerate(oos_folds))
    return fr.RefitReading(folds=folds, held=tuple(held), purge=2, embargo=2, plan_summary="t")


def _sharpe(xs):
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m / math.sqrt(v)


def _row(sid, dev, ho, n_dev=750, n_ho=250, replay=0.3, bpy=252, wf=None, wf_bars=None):
    r = {"strategy_id": sid,
         "performance": {"development": {"n": n_dev, "sharpe_annualised": dev, "bars_per_year": bpy},
                         "holdout": {"n": n_ho, "sharpe_annualised": ho, "bars_per_year": bpy}},
         "paper_replay": {"state": "replayed", "paper_sharpe": replay}}
    if wf_bars is not None:
        r["sample_reading"] = {"reading": "walk_forward_refit_plus_holdout", "oos_bars": wf_bars,
                               "walk_forward_only": {"sharpe_per_bar": wf, "bars": wf_bars}}
    return r


# ---- plants ----------------------------------------------------------------

def test_plant_record_carries_the_walk_forward_only_sharpe_apart_from_the_holdout():
    oos = [[0.01, -0.005, 0.02, 0.0], [0.004, 0.011, -0.002]]
    held = [-0.03, -0.02, 0.01]
    rec = _reading(oos, held).record()
    wfo = rec["walk_forward_only"]
    flat = [x for f in oos for x in f]
    assert wfo["bars"] == len(flat) == rec["oos_bars"]
    assert math.isclose(wfo["sharpe_per_bar"], _sharpe(flat))
    # the concatenation is NOT what is recorded here (the holdout drags it down)
    assert not math.isclose(wfo["sharpe_per_bar"], _sharpe(flat + held))


def test_plant_expectation_words_name_what_the_walk_forward_stands_on():
    from adaptive_apex.research import forward_expectation as fx
    rows = [_row(f"S{i}", 1.0 + i / 20, 0.5, wf=0.03, wf_bars=300) for i in range(40)]
    prior = fx.fit_prior(list(fx.cells(rows).values()))
    e = fx.expectation(rows[0], prior)
    words = e["carried_as"]["walk_forward"]
    assert "the gate's wf = dev" not in words
    assert "standing in" in words and "CL-697" in words
    assert e["walk_forward_only"]["read"] is False
    assert math.isclose(e["walk_forward_only"]["annualised"], 0.03 * math.sqrt(252), rel_tol=1e-6)
    assert prior.record()["walk_forward"]["cells"] == 40


# ---- twins -----------------------------------------------------------------

def test_twin_record_with_no_fold_read_names_the_absence_never_a_zero():
    rec = _reading([[], []], [0.01, 0.02]).record()
    assert rec["walk_forward_only"]["bars"] == 0
    assert rec["walk_forward_only"]["sharpe_per_bar"] is None


def test_twin_switch_off_moves_no_figure():
    from adaptive_apex.research import forward_expectation as fx
    assert fx.WALK_FORWARD_READMITTED is False
    with_wf = [_row(f"S{i}", 1.0 + i / 20, 0.5 - i / 50, wf=-0.05, wf_bars=300) for i in range(40)]
    without = [_row(f"S{i}", 1.0 + i / 20, 0.5 - i / 50) for i in range(40)]
    pa = fx.fit_prior(list(fx.cells(with_wf).values()))
    pb = fx.fit_prior(list(fx.cells(without).values()))
    assert (pa.m, pa.tau2, pa.mean_v) == (pb.m, pb.tau2, pb.mean_v)
    for a, b in zip(with_wf, without):
        ea, eb = fx.expectation(a, pa), fx.expectation(b, pb)
        assert ea["eb_hc"] == eb["eb_hc"] and ea["parts"] == eb["parts"]
        assert ea["version"] == fx.VERSION


def test_readmission_reads_the_real_walk_forward_only_at_the_floor():
    """The built-but-OFF path: forced on, it reads the walk-forward-only figure
    (gap-converted, shipped v) once PRIOR_MIN_CELLS cells carry it, labels a
    fold-less row as dev, and changes VERSION. Below the floor it reads dev."""
    from adaptive_apex.research import forward_expectation as fx
    rows = [_row(f"S{i}", 1.0 + i / 20, 0.5, wf=0.02, wf_bars=300) for i in range(fx.PRIOR_MIN_CELLS)]
    rows.append(_row("Z", 1.0, 0.5, wf=None, wf_bars=0))
    figs = list(fx.cells(rows).values())
    on = fx.fit_prior(figs, readmit=True)
    assert on.wf_read and on.record()["walk_forward"]["cells"] == fx.PRIOR_MIN_CELLS
    e = fx.expectation(rows[0], on)
    f = figs[0]
    assert math.isclose(e["parts"]["walk_forward"], round(0.02 * math.sqrt(252) - f.gap, 6), abs_tol=1e-6)
    assert e["v"] == round(f.v, 6)                       # v unchanged, as recommended
    assert e["version"] == fx.VERSION_WF and e["walk_forward_only"]["read"] is True
    z = fx.expectation(rows[-1], on)
    assert z["parts"]["walk_forward"] == z["parts"]["dev"]
    assert "no fold" in z["carried_as"]["walk_forward"]
    below = fx.fit_prior(figs[:fx.PRIOR_MIN_CELLS - 1], readmit=True)
    assert not below.wf_read


def test_twin_gated_eb_hc_still_reproduced():
    np = pytest.importorskip("numpy")
    import scripts.mc_rl023_forward_expectation as mc
    from adaptive_apex.research import forward_expectation as fx
    rng = np.random.default_rng(101)
    figs, _t, _p = mc.world(rng, 2000, mc.WORLDS["MAIN"])
    want = mc.candidates(figs)["EB_HC"]
    rows = [_row(f"S{i}", float(figs["dev"][i]), float(figs["holdout"][i]), mc.N_DEV, mc.N_HO,
                 replay=float(figs["replay"][i])) for i in range(len(want))]
    prior = fx.fit_prior(list(fx.cells(rows).values()))
    got = np.array([fx.expectation(r, prior)["eb_hc"] for r in rows])
    assert np.allclose(got, want, atol=2e-6)
