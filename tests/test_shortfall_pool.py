"""T-R12 pooling assembly (build-order item 1).

Pins: the key is (family, venue) and nothing else; a row that cannot be
keyed is refused, never defaulted; strategies of the same family on
different venues never share a pool; per-strategy n is reported beside the
pooled n; the heterogeneity report says UNMEASURED where it cannot compute
and detects a planted outlier where it can; the own-containment line is a
report that names own n = 1 as one fill.
"""

from __future__ import annotations

import pytest

from adaptive_apex.testing.promotion_judge import shortfall_ci_gate
from adaptive_apex.testing.shortfall_pool import (
    PoolMisuse,
    heterogeneity,
    own_containment_fixed_n,
    pool_key,
    pool_shortfalls,
)

VENUES = {"equity": "ibkr", "crypto": "kraken"}


def _rows():
    return [
        {"strategy_id": "A", "family": "ma_cross", "instrument": "AMD.US"},
        {"strategy_id": "B", "family": "ma_cross", "instrument": "NVDA.US"},
        {"strategy_id": "C", "family": "breakout", "instrument": "AMD.US"},
        {"strategy_id": "D", "family": "ma_cross", "instrument": "BTC-USD.CC"},
    ]


def test_key_is_family_and_venue_only():
    row = {"strategy_id": "A", "family": "ma_cross", "instrument": "AMD.US"}
    assert pool_key(row, asset_class="equity", venue_by_class=VENUES) == \
        ("ma_cross", "ibkr")


def test_refuses_rather_than_defaults():
    with pytest.raises(PoolMisuse, match="no family"):
        pool_key({"strategy_id": "X"}, asset_class="equity",
                 venue_by_class=VENUES)
    with pytest.raises(PoolMisuse, match="class unresolved"):
        pool_key({"strategy_id": "X", "family": "f"}, asset_class=None,
                 venue_by_class=VENUES)
    with pytest.raises(PoolMisuse, match="no execution venue"):
        pool_key({"strategy_id": "X", "family": "f"}, asset_class="fx",
                 venue_by_class=VENUES)


def test_same_family_pools_across_strategies_but_never_across_venues():
    fills = {"A": [5.0, 6.0], "B": [5.5, 6.5, 7.0], "C": [4.0],
             "D": [90.0, 95.0]}
    cls = {"A": "equity", "B": "equity", "C": "equity", "D": "crypto"}
    pools, key_of, refused = pool_shortfalls(
        _rows(), fills, class_of=cls, venue_by_class=VENUES)
    assert not refused
    assert key_of["A"] == key_of["B"] == ("ma_cross", "ibkr")
    assert key_of["C"] == ("breakout", "ibkr")          # other family
    assert key_of["D"] == ("ma_cross", "kraken")        # same family, other venue
    p = pools[("ma_cross", "ibkr")]
    assert p.n == 5 and p.members == {"A": 2, "B": 3}   # own n beside pooled n
    assert 90.0 not in p.values                          # kraken never leaks in


def test_a_refused_row_is_in_no_pool_and_the_rest_still_pool():
    rows = _rows() + [{"strategy_id": "E", "family": "ma_cross",
                       "instrument": "CHFZAR.FOREX"}]
    fills = {"A": [5.0], "B": [6.0], "E": [30.0]}
    cls = {"A": "equity", "B": "equity", "C": "equity", "D": "crypto",
           "E": "fx"}
    pools, key_of, refused = pool_shortfalls(
        rows, fills, class_of=cls, venue_by_class=VENUES)
    assert "E" in refused and "E" not in key_of
    assert pools[("ma_cross", "ibkr")].values == (5.0, 6.0)


def test_pooled_values_feed_the_gate_where_own_n_could_not():
    # eight siblings x 15 fills = 120 pooled, each alone far below 30
    fills = {f"S{i}": [5.0 + 0.01 * j for j in range(15)] for i in range(8)}
    rows = [{"strategy_id": s, "family": "ma_cross", "instrument": "X.US"}
            for s in fills]
    pools, _, _ = pool_shortfalls(rows, fills,
                                  class_of={s: "equity" for s in fills},
                                  venue_by_class=VENUES)
    p = pools[("ma_cross", "ibkr")]
    assert p.n == 120
    assert shortfall_ci_gate(list(p.values), cost_dial_bps=11.02).met
    assert not shortfall_ci_gate(fills["S0"], cost_dial_bps=11.02).met


def test_heterogeneity_is_unmeasured_not_homogeneous_when_it_cannot_compute():
    r = heterogeneity({"A": [5.0], "B": [6.0, 7.0]})
    assert not r.computable and "UNMEASURED" in r.note
    r2 = heterogeneity({"A": [5.0, 5.0], "B": [6.0, 7.0]})
    assert not r2.computable and "zero variance" in r2.note


def test_heterogeneity_detects_a_planted_outlier_member():
    good = {f"G{i}": [3.0 + 0.5 * (j % 5) for j in range(20)] for i in range(3)}
    bad = {"BAD": [16.0 + 0.5 * (j % 5) for j in range(20)]}
    r = heterogeneity({**good, **bad})
    assert r.computable and r.df == 3 and r.exceeds_95 is True
    assert r.i2 > 0.9
    homog = heterogeneity({**good, "G3": [3.2 + 0.5 * (j % 5) for j in range(20)]})
    assert homog.computable and homog.exceeds_95 is False


def test_own_containment_names_one_fill_as_one_fill():
    r = own_containment_fixed_n([4.0], cost_dial_bps=11.02)
    assert r["own_n"] == 1 and r["own_contained_fixed_n"] is None
    assert "one fill" in r["note"]
    r2 = own_containment_fixed_n([4.0 + 0.1 * i for i in range(40)],
                                 cost_dial_bps=11.02)
    assert r2["own_contained_fixed_n"] is True
    r3 = own_containment_fixed_n([10.0 + 0.1 * i for i in range(40)],
                                 cost_dial_bps=11.02)
    assert r3["own_contained_fixed_n"] is False    # mean + width > dial
