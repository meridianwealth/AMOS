"""CL-1651 (F283, session A2): the capped, confidence-weighted credit, unwired.

Plants: a SIGN-FOLLOWING weight (M2, rejected in the note's step 3) must break the sign symmetry the
shipped weight keeps; the green twin is the shipped D1 weight on the same path.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import random

import pytest

from adaptive_apex.prospecting import capped_credit as cc

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _iid(n, mu=0.0005, seed=1):
    rng = random.Random(seed)
    return [rng.gauss(mu, 0.01) for _ in range(n)]


def test_weight_values_for_a_daily_series_match_the_note():
    assert cc.shrink_weight(42, 252) == pytest.approx(42 / 294)
    assert cc.shrink_weight(252, 252) == pytest.approx(0.5)
    assert cc.shrink_weight(1008, 252) == pytest.approx(0.8)


def test_cap_is_calendar_months_clamped_to_month_end():
    assert cc.cap_date(dt.date(2026, 10, 30)) == dt.date(2026, 12, 30)
    assert cc.cap_date(dt.date(2026, 12, 31)) == dt.date(2027, 2, 28)
    assert cc.cap_date(dt.date(2027, 12, 31)) == dt.date(2028, 2, 29)


def test_opening_boundary_is_first_on_or_after_the_cap():
    b = [dt.date(2026, 10, 1), dt.date(2027, 1, 1), dt.date(2027, 4, 1)]
    assert cc.opening_boundary(dt.date(2026, 10, 30), b) == dt.date(2027, 1, 1)
    assert cc.opening_boundary(dt.date(2027, 2, 1), b) == dt.date(2027, 4, 1)
    assert cc.opening_boundary(dt.date(2027, 3, 1), b) is None


def _sign_following_weight(xs):
    """The RED plant: M2's PSR-like weight, which follows the observed sign."""
    return 1.0 if sum(xs) > 0 else 0.0


@pytest.mark.parametrize("weight", ["shipped", pytest.param("plant", marks=pytest.mark.xfail(
    strict=True, reason="RED plant: a sign-following weight breaks the symmetry"))])
def test_weight_never_depends_on_the_sign_of_the_evidence(weight):
    xs = _iid(60)
    neg = [-v for v in xs]
    if weight == "shipped":
        a, b = cc.credit(xs, 252).credit, cc.credit(neg, 252).credit
    else:
        a = _sign_following_weight(xs) * sum(xs) / len(xs)
        b = _sign_following_weight(neg) * sum(neg) / len(neg)
    assert a == pytest.approx(-b)


def test_credit_rises_with_evidence_and_m1_is_the_raw_mean():
    xs = _iid(1008, seed=3)
    w = [cc.credit(xs[:k], 252).weight for k in (42, 252, 1008)]
    assert w[0] < w[1] < w[2]
    m1 = cc.credit(xs[:42], 252, "M1")
    assert m1.weight == 1.0 and m1.credit == pytest.approx(sum(xs[:42]) / 42)


def test_clustered_bars_are_discounted_through_effective_samples():
    rng = random.Random(7)
    e, xs = 0.0, []
    for _ in range(400):
        e = 0.6 * e + rng.gauss(0, 0.008)
        xs.append(e)
    r = cc.credit(xs, 252)
    assert r.n_eff < r.n
    assert r.weight < cc.shrink_weight(r.n, 252)


def test_m3_share_is_capped_at_one_and_needs_a_mintrl():
    assert cc.mintrl_share(5000, 700) == 1.0
    assert cc.credit(_iid(70), 252, "M3", mintrl=700).weight <= 0.1
    with pytest.raises(cc.CappedCreditMisuse):
        cc.credit(_iid(70), 252, "M3")


def test_refuses_below_two_returns_and_unknown_rules():
    assert cc.credit([0.01], 252) is None
    with pytest.raises(cc.CappedCreditMisuse):
        cc.credit(_iid(10), 252, "M2")


def test_moment_tau2_is_recorded_and_negative_on_pure_noise():
    recs = [_iid(40, mu=0.0, seed=s) for s in range(60)]
    assert cc.moment_tau2(recs) < 0
    assert cc.moment_tau2(recs[:1]) is None


def test_unwired_nothing_on_the_tick_path_imports_it():
    """Dated change, 2026-12-24 (CL-1651, R-CL1651-1 RULED, addendum 2037): D1 is now WIRED, and
    through ONE door only, `maturation_legs.d1_read`. Before the ruling this asserted no importer."""
    hits = [p.name for p in (ROOT / "adaptive_apex").rglob("*.py")
            if p.name != "capped_credit.py" and "capped_credit" in p.read_text(encoding="utf-8")]
    assert hits == ["maturation_legs.py"]
