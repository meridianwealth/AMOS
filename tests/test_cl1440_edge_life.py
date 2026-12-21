"""F321 / CL-1440 (PROVISIONAL R-CL1440-1): C-O9's edge life is measured from
forward evidence and reported in the basis, never applied as the factor.

Plants (RED on HEAD before the build, where the module or keyword is absent):
  a  the fit recovers a planted slope and its interval covers it
  b  a level discount (overfitting) does not move the slope
  c  life() withholds below the strategy floor, past the oldest age, without
     a latency, and where the interval is wider than MAX_HALF_WIDTH
  d  life_basis with the forward fold reports the fit and NOT_APPLIED, and
     no longer says no store can measure
  e  run_prospecting passes no life_remaining= (the factor is dropped)
Twin: life_basis without the fold keeps the 2026-12-11 text.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _strats(beta, k=1.0, n=12, mu=1e-3):
    out = []
    for i in range(n):
        fresh = [(a, k * mu * (1 + beta * a) + (3e-4 if (a + i) % 2 else -3e-4))
                 for a in range(0, 101)]
        out.append((f"S{i}", mu, 400, fresh))
    return out


def test_plant_a_fit_recovers_a_planted_slope():
    from adaptive_apex.prospecting import edge_life as EL
    f = EL.fit(*EL.normalise(_strats(-0.01)))
    assert f.strategies == 12 and f.bars == 12 * 101
    assert f.beta == pytest.approx(-0.01, abs=1e-3)
    r = EL.life(f, 2)
    assert r.lo <= 1 - 0.01 * 2 <= r.hi


def test_plant_b_level_discount_leaves_the_slope():
    from adaptive_apex.prospecting import edge_life as EL
    flat = EL.fit(*EL.normalise(_strats(0.0, k=0.74)))
    assert flat.beta == pytest.approx(0.0, abs=1e-3)
    assert EL.life(flat, 1).value == pytest.approx(1.0, abs=2e-3)


def test_plant_c_withholds():
    from adaptive_apex.prospecting import edge_life as EL
    f = EL.fit(*EL.normalise(_strats(-0.01)))
    assert EL.life(EL.fit(*EL.normalise(_strats(-0.01, n=9))), 1).value is None
    assert EL.life(f, f.max_age + 1).value is None
    assert "latency unmeasured" in EL.life(f, None).basis
    wide = EL.Fit(bars=500, strategies=12, excluded=0, beta=-0.01, se=1.0,
                  tcrit=2.0, max_age=100, reason=None)
    r = EL.life(wide, 1)
    assert r.value is None and "exceeds" in r.basis
    # a dev mean <= 0 is excluded and counted, never normalised
    pts, ex = EL.normalise([("X", -1e-3, 400, [(1, 1e-3)]), ("Y", 1e-3, 10, [(1, 1e-3)])])
    assert pts == [] and ex == 2


def test_plant_d_basis_reports_the_fold_and_not_applied():
    from adaptive_apex.prospecting import edge_life as EL
    from adaptive_apex.prospecting.life_remaining import (
        H_UNMEASURED, NOT_APPLIED, life_basis)
    f = EL.fit(*EL.normalise(_strats(-0.01)))
    lat = {"p": (1.0, 3, 0)}
    t = life_basis("p", lat, forward=f)
    assert NOT_APPLIED in t and "slope" in t and "life at latency 1" in t
    assert H_UNMEASURED not in t
    t2 = life_basis("q", lat, forward=None, forward_why="no frozen rules")
    assert "forward fold unread (no frozen rules)" in t2 and NOT_APPLIED in t2


def test_twin_basis_without_the_fold_is_unchanged():
    from adaptive_apex.prospecting.life_remaining import H_UNMEASURED, life_basis
    assert life_basis("p", {"p": (1.0, 3, 0)}).endswith(H_UNMEASURED)


def test_plant_e_run_prospecting_applies_no_life_factor():
    tree = ast.parse((REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "PatchEvidence"]
    assert calls, "PatchEvidence call not found"
    for c in calls:
        assert "life_remaining" not in {k.arg for k in c.keywords}


# Build part 2 (2026-12-21, session A5): the fold is read once per tick and
# reaches every patch's basis. Plants f-h are RED on 9df15a71 (no
# forward_fold; run_prospecting calls life_basis(p, _lat) bare).

def test_plant_f_forward_fold_reads_and_fits():
    from adaptive_apex.prospecting.life_remaining import forward_fold
    f, why = forward_fold("unused", reader=lambda repo: (_strats(-0.01), None))
    assert why is None and f is not None and f.beta is not None
    assert f.strategies == 12


def test_plant_g_unreadable_store_is_none_with_its_reason():
    from adaptive_apex.prospecting.life_remaining import forward_fold

    def boom(repo):
        raise OSError("disk gone")
    f, why = forward_fold("unused", reader=boom)
    assert f is None and "unreadable" in why and "disk gone" in why
    f2, why2 = forward_fold("unused", reader=lambda repo: ([], "no frozen rules"))
    assert f2 is None and why2 == "no frozen rules"


def test_plant_h_run_prospecting_passes_the_fold_to_every_basis():
    tree = ast.parse((REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "life_basis"]
    assert calls, "life_basis call not found"
    for c in calls:
        assert {"forward", "forward_why"} <= {k.arg for k in c.keywords}
    folds = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "forward_fold"]
    assert len(folds) == 1, "the fold is read once per tick"


def test_twin_forward_fold_on_too_little_evidence_fits_no_slope():
    from adaptive_apex.prospecting.life_remaining import forward_fold
    f, why = forward_fold("unused", reader=lambda repo: (_strats(-0.01, n=1), None))
    assert why is None and f.beta is None and "no slope" in f.text()
