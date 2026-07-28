import numpy as np
import pytest

from adaptive_apex.runtime.universe import vol_ratio


def test_vol_ratio_at_n1_is_1_0():
    """Milestone 8's own Definition of Done: at Apex's current single-
    instrument universe, vol_ratio sits exactly on the 1/sqrt(1) floor."""
    rng = np.random.default_rng(1)
    returns = rng.standard_normal((252, 1)) * 0.01
    assert vol_ratio(returns) == pytest.approx(1.0)


def test_vol_ratio_below_1_for_uncorrelated_instruments():
    rng = np.random.default_rng(2)
    returns = rng.standard_normal((252, 10)) * 0.01
    ratio = vol_ratio(returns)
    assert ratio < 1.0
    assert ratio == pytest.approx(1.0 / np.sqrt(10), abs=0.05)


def test_vol_ratio_at_1_0_when_instruments_move_in_lockstep():
    rng = np.random.default_rng(3)
    common = rng.standard_normal((252, 1)) * 0.01
    returns = np.repeat(common, 5, axis=1)
    assert vol_ratio(returns) == pytest.approx(1.0)


def test_vol_ratio_rejects_non_2d_input():
    with pytest.raises(ValueError):
        vol_ratio(np.array([1.0, 2.0, 3.0]))


def test_vol_ratio_rejects_mismatched_weights():
    returns = np.ones((10, 3))
    with pytest.raises(ValueError):
        vol_ratio(returns, weights=np.array([0.5, 0.5]))


def test_vol_ratio_rejects_all_constant_returns():
    returns = np.ones((10, 2))
    with pytest.raises(ValueError):
        vol_ratio(returns)
