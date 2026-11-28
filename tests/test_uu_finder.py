"""CL-21: the unknown-unknown finder as a library module.

The load-bearing tests are PORT FIDELITY: the library and the harness that
was measured on planted worlds (`scripts/mc_uu_finder.py`, addendum 529;
`scripts/mc_uu_none_path.py`, session 7d) are driven over identical inputs
and identical generators, and must return identical numbers. Few draws are
used: fidelity is a property of the arithmetic, not of the draw count.
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("sklearn")

from adaptive_apex.research import uu_finder as U  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
N = 2000


def _harness():
    sys.path.insert(0, str(REPO))
    sys.path.insert(0, str(REPO / "scripts"))
    return pytest.importorskip("scripts.mc_uu_finder")


def _series(seed=3, ar=0.0, n=N):
    rng = np.random.default_rng(seed)
    e = rng.standard_normal(n) * 0.01
    r = e.copy()
    for t in range(1, n):
        r[t] = e[t] + ar * r[t - 1]
    partner = rng.standard_normal(n) * 0.01
    vol = np.exp(0.3 * rng.standard_normal(n))
    return r, partner, vol


def test_statistics_and_null_are_identical_to_the_harness():
    F = _harness()
    r, _, _ = _series()
    x = (r - r.mean()) / U.vol_path(r)
    assert U.bicorr_stat(x) == F.bicorr_stat(x)
    assert U.mvr_stat(r) == F.mvr_stat(r)
    assert U.fisher_g_stat(r) == F.fisher_g_stat(r)
    assert U.perm_entropy(r) == F.perm_entropy(r)
    a = U.residual_shuffle(r, np.random.default_rng(5))
    b = F.residual_shuffle(r, np.random.default_rng(5))
    assert np.array_equal(a, b)


def test_features_with_the_harness_calendar_are_identical():
    F = _harness()
    r, p, v = _series()
    dates = list(F.DATES[:N])
    Xh, nh = F.features(r, p, v)
    Xl, nl = U.features(r, p, v, dates)
    assert nh == nl and np.array_equal(Xh, Xl)


def test_battery_p_is_identical_to_the_harness_on_the_same_generator():
    F = _harness()
    r, p, v = _series(ar=0.12)
    dates = list(F.DATES[:N])
    ph, pbh = F.battery_p(r, p, v, np.random.default_rng(11), draws=9)
    pl, pbl = U.battery_p(r, p, v, dates, np.random.default_rng(11), draws=9)
    assert pbh == pbl and ph == pl


def test_attribution_is_identical_to_the_harness():
    F = _harness()
    r, p, v = _series(ar=0.15)
    dates = list(F.DATES[:N])
    r2h, imph, toph, _, lh = F.attribute(r, p, v, np.random.default_rng(13))
    r2l, impl, topl, ll = U.attribute(r, p, v, dates, np.random.default_rng(13))
    assert (r2h, toph, lh) == (r2l, topl, ll)
    assert imph == impl


def _dates(n):
    d0 = date(2015, 1, 1)
    return [d0 + timedelta(days=i) for i in range(n)]


def test_a_short_series_is_refused_not_computed():
    r, _, _ = _series(n=1500)
    with pytest.raises(U.FinderRefused):
        U.find("X 1D", r, _dates(1500), np.random.default_rng(1))


def test_absent_inputs_drop_their_cluster_and_name_it():
    r, _, _ = _series()
    cl = U.clusters_for(has_partner=False, has_volume=False)
    assert "PARTNER" not in cl and "VOLUME" not in cl
    X, names = U.features(r, None, None, _dates(N))
    assert "plag1" not in names and "volz" not in names and X.shape[1] == len(names)


def test_the_calendar_is_causal_and_a_leaky_feature_is_refused():
    r, p, v = _series()
    d = _dates(N)
    assert U.assert_causal(U.features, r, p, v, d)

    def leaky(rr, pp, vv, dd):
        X, nn = U.features(rr, pp, vv, dd)
        return np.column_stack([X, np.concatenate([rr[1:], [0.0]])]), nn + ["next_r"]
    with pytest.raises(U.FinderRefused):
        U.assert_causal(leaky, r, p, v, d)


def test_a_lead_is_never_spawnable_and_lanes_follow_the_two_rules():
    lead = U.Lead("X", 0.01, True, U.NONE_WEAK, "VOL", "TREND", True, False, 0.02, "tree")
    assert lead.spawnable is False and not lead.proposer_eligible
    strong = U.Lead("X", 0.01, True, U.NONE_STRONG, "INTERACT", "TREND", True, True, 0.01, "tree")
    assert strong.proposer_eligible and strong.candidate_shapes == ()
    shape = U.Lead("X", 0.01, True, U.SHAPE_LEAD, "MA", "MA", False, False, 0.4, "linear")
    assert shape.candidate_shapes == ("ma_cross", "stretch")
    adr = U.Lead("X", 0.01, True, U.SHAPE_LEAD, "PARTNER", "TREND", False, True, 0.4,
                 "linear", microstructure_suspect=True)
    assert not adr.proposer_eligible


def test_an_unfired_battery_files_no_lead():
    r, _, _ = _series(seed=8)
    lead = U.find("X 1D", r, _dates(N), np.random.default_rng(2), battery_draws=19)
    if not lead.fired:
        assert lead.lane == U.NO_LEAD and lead.top_cluster is None
    assert set(lead.clusters_dropped) == {"PARTNER", "VOLUME"}
