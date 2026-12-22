"""F04 / CL-1176, CL-1178: the unbalanced-panel bucket sort (research/R-F04-cross-sectional-and-scoped-families.md).

The PLANT is the fault the rows describe: a bucket whose members list at different dates is held to its
youngest member's history by v1's intersection, so a sort never sees most of its members' past. The
TWINS are the healthy path: v1 unchanged, causal weights, the peer floor, the frozen conventions.
"""
import math

import numpy as np
import pytest

from adaptive_apex.research import cs_momentum as csm
from adaptive_apex.research.family_scope import MIN_PEERS


def _panel(n_members=14, bars=900, young_from=700, seed=3):
    rng = np.random.default_rng(seed)
    dates = [f"D{i:04d}" for i in range(bars)]
    out = {}
    for j in range(n_members):
        start = young_from if j == 0 else 0
        r = rng.normal(0, 0.005 + 0.002 * j, bars)
        p = 100 * np.exp(np.cumsum(r))
        out[f"S{j:02d}"] = [(dates[t], float(p[t])) for t in range(start, bars)]
    return out


def test_plant_a_young_member_does_not_truncate_the_sort():
    """PLANT (RED on HEAD: no unbalanced sort exists). One member listing at bar 700 cuts v1's panel to
    200 bars; the unbalanced sort still ranks the other members from bar 253 onward."""
    prices = _panel()
    s = csm.unbalanced_streams(prices, convention=csm.CONVENTIONS["low_vol_bucket/v1"],
                               side_cost_by_member={m: 0.0 for m in prices})
    first_ranked = min(i for i, w in s["weights"] if w)
    assert first_ranked <= 253 + 21
    assert len(s["calendar"]) == 900
    expected = sum(1 for i in range(1, 899) if i % 21 == 0
                   and sum(1 for m, v in prices.items() if len(v) and v[0][0] <= f"D{i:04d}"
                           and (i - int(v[0][0][1:]) + 1) >= 253) >= MIN_PEERS)
    assert s["ranked_rebalances"] == expected


def test_twin_v1_bucket_streams_unchanged():
    """TWIN: v1 still intersects (its verdict's record stands), and still refuses a short panel."""
    prices = _panel(young_from=700)
    with pytest.raises(csm.CsMomentumMisuse):
        csm.bucket_streams(prices, side_cost_by_member={m: 0.0 for m in prices})
    assert (csm.LOOKBACK_BARS, csm.SKIP_BARS, csm.REBALANCE_BARS) == (12, 1, 21)


def test_twin_weights_are_causal():
    prices = _panel(young_from=0)
    conv = csm.CONVENTIONS["cs_momentum/v2"]
    base = csm.unbalanced_streams(prices, convention=conv, side_cost_by_member={m: 0.0 for m in prices})
    t = [i for i, w in base["weights"] if w][1]
    cut = base["calendar"][t]
    pert = {m: [(d, v * (2.0 if d > cut else 1.0)) for d, v in s] for m, s in prices.items()}
    moved = csm.unbalanced_streams(pert, convention=conv, side_cost_by_member={m: 0.0 for m in prices})
    assert [x for x in base["weights"] if x[0] <= t] == [x for x in moved["weights"] if x[0] <= t]


def test_twin_peer_floor_holds_weights():
    prices = dict(list(_panel(young_from=0).items())[: MIN_PEERS - 1])
    s = csm.unbalanced_streams(prices, convention=csm.CONVENTIONS["low_vol_bucket/v1"],
                               side_cost_by_member={m: 0.0 for m in prices})
    assert s["ranked_rebalances"] == 0
    assert all(w == {} for _, w in s["weights"])
    assert not np.any(s["M"])


def test_twin_conventions_are_the_ruled_figures():
    v2 = csm.CONVENTIONS["cs_momentum/v2"]
    lv = csm.CONVENTIONS["low_vol_bucket/v1"]
    assert (v2.signal, v2.formation, v2.skip, v2.select, v2.rebalance) == ("momentum", 252, 21, "top", 21)
    assert math.isclose(v2.fraction, 1 / 3)
    assert (lv.signal, lv.formation, lv.skip, lv.select, lv.fraction, lv.rebalance) == (
        "volatility", 252, 0, "bottom", 0.2, 21)


def test_twin_momentum_signal_is_twelve_minus_one():
    own = np.exp(np.linspace(0, 1, 300))
    v = csm._signal(csm.CONVENTIONS["cs_momentum/v2"], own)
    assert math.isclose(v, math.log(own[-22] / own[-274]))
