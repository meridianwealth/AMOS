"""F176 / CL-697: the basket lane's definition — R-a, member cost at N/B, the
common calendar and the basket's return series (adaptive_apex/research/
basket_lane.py; ruled c4fe9d04)."""
from __future__ import annotations

import math
from datetime import date

import pytest

from adaptive_apex.research import basket_lane as bl

ON = date(2026, 11, 17)


def _rows():
    return [
        {"symbol": "AAA.US", "sector": "semis", "screening": "PASS-business+index"},
        {"symbol": "BBB.US", "sector": "semis", "screening": "PASS-business+index"},
        {"symbol": "CCC.US", "sector": "staples", "screening": "PASS-business+index"},
        {"symbol": "DDD.US", "sector": "materials", "screening": "PASS-business+index"},
        {"symbol": "EEE.US", "sector": "tech", "screening": "FAIL-as-fund"},
        {"symbol": "FFF.L", "sector": "tech", "screening": "PASS-business+index"},
    ]


FEES = {"AAA.US": 0.0010, "BBB.US": 0.0011, "CCC.US": 0.0015, "DDD.US": 0.0016,
        "EEE.US": 0.0001, "FFF.L": 0.0001}


def _price(sym, notional):
    return FEES.get(sym)


def test_r_a_keeps_one_name_per_sector():
    """PLANT side: without the sector step, the two cheapest (both semis)
    would be chosen; R-a takes the cheapest per sector, then the cheapest."""
    b = bl.select_us(_rows(), on=ON, price_fn=_price, size=3)
    assert b.members == ("AAA.US", "CCC.US", "DDD.US")
    assert "BBB.US" not in b.members


def test_r_a_refuses_failed_screening_and_non_us():
    b = bl.select_us(_rows(), on=ON, price_fn=_price, size=3)
    assert "EEE.US" not in b.members and "FFF.L" not in b.members


def test_r_a_unpriced_name_is_skipped_not_defaulted():
    fees = dict(FEES)
    fees["AAA.US"] = None
    b = bl.select_us(_rows(), on=ON, price_fn=lambda s, n: fees.get(s), size=3)
    assert b.members == ("BBB.US", "CCC.US", "DDD.US")


def test_r_a_refuses_too_few_sectors():
    with pytest.raises(bl.BasketLaneMisuse):
        bl.select_us(_rows(), on=ON, price_fn=_price, size=4)


def test_r_a_on_the_live_universe_and_registry_is_the_ruled_basket():
    """GREEN twin on the shipped inputs: the ruling's 'today AMD, LIN, COST'."""
    import yaml
    with open("config/instrument_universe.yaml", encoding="utf-8") as fh:
        u = yaml.safe_load(fh)
    rows = []

    def walk(x):
        if isinstance(x, dict):
            if "symbol" in x:
                rows.append(x)
            else:
                for v in x.values():
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(u)
    b = bl.select_us(rows, on=ON)
    assert b.members == ("AMD.US", "LIN.US", "COST.US")
    assert b.rule == "R-a" and b.lane == "us"


def test_member_cost_is_priced_at_the_member_notional():
    """PLANT: pricing a member at the basket's notional (CL-765's mechanism)
    under-charges a flat fee. At N/3 the member pays more than at N."""
    from adaptive_apex.research import cell_cost as cc
    at_member = bl.member_cost("AMD.US", basket_size=3, on=ON, share_price_usd=100.0)
    at_basket = cc.registry_cost("AMD.US", as_of=ON, share_price_usd=100.0,
                                 notional_usd=cc.CREATION_NOTIONAL_USD)
    assert at_member.priced and at_basket.priced
    assert at_member.round_trip > at_basket.round_trip


def test_fx_basket_is_the_tradeable_pair():
    b = bl.fx_basket(ON)
    assert b.members == ("EURUSD.FOREX", "CHFZAR.FOREX")
    assert not set(b.members) & set(bl.RESEARCH_ONLY_FX)


def test_trial_key_changes_with_the_member_set():
    a = bl.Basket("us", ("AMD.US", "LIN.US", "COST.US"), "R-a", "2026-11-17")
    b = bl.Basket("us", ("AMD.US", "LIN.US", "DE.US"), "R-a", "2026-11-18")
    c = bl.Basket("us", ("COST.US", "AMD.US", "LIN.US"), "R-a", "2026-11-18")
    assert a.trial_key != b.trial_key
    assert a.trial_key == c.trial_key       # order does not make a new trial


def _walk(n, start, drift, seed):
    import random
    rng = random.Random(seed)
    out, px = [], start
    for i in range(n):
        px *= math.exp(drift + rng.gauss(0, 0.01))
        out.append((f"2000-{1 + i // 28 % 12:02d}-{1 + i % 28:02d}-{i:05d}", px))
    return out


def test_align_keeps_only_common_dates():
    a = _walk(400, 100, 0.0, 1)
    b = [x for i, x in enumerate(_walk(400, 50, 0.0, 2)) if i % 7]   # gaps
    al = bl.align({"A": a, "B": b})
    assert [d for d, _ in al["A"]] == [d for d, _ in al["B"]]
    assert len(al["A"]) < len(a)


def _first_params(rs, fam):
    p = rs.GRIDS[fam]
    while isinstance(p, (list, tuple)):
        p = p[0]
    return p


def test_basket_returns_equal_the_creation_function_on_a_common_calendar():
    """GREEN twin: with one cost for every member and aligned series, the
    basket is exactly run_specifications.single_returns over the members."""
    import scripts.run_specifications as rs
    fam = next(iter(rs.SINGLE))
    params = _first_params(rs, fam)
    a, b = _walk(700, 100, 0.0004, 3), _walk(700, 80, -0.0002, 4)
    b = [(a[i][0], b[i][1]) for i in range(len(a))]
    got = [r for _, r in bl.basket_returns({"A": a, "B": b}, fam, params, {"A": 0.002, "B": 0.002})]
    want = rs.single_returns({"A": a, "B": b}, fam, params, 0.002)
    assert len(got) == len(want)
    assert all(abs(x - y) < 1e-12 for x, y in zip(got, want))


def test_basket_returns_misaligned_plant_differs():
    """PLANT: averaging two calendars by bar index (no align) is not the basket."""
    import scripts.run_specifications as rs
    fam = next(iter(rs.SINGLE))
    params = _first_params(rs, fam)
    a = _walk(700, 100, 0.0004, 5)
    bp = _walk(700, 80, -0.0002, 6)
    # B trades on A's calendar with every fifth day missing: its OWN dates
    b = [(a[i][0], bp[i][1]) for i in range(len(a)) if i % 5]
    got = [r for _, r in bl.basket_returns({"A": a, "B": b}, fam, params, {"A": 0.002, "B": 0.002})]
    naive = rs.single_returns({"A": a, "B": b}, fam, params, 0.002)
    assert any(x != 0.0 for x in got)          # the rule traded
    assert got != naive[: len(got)]


def test_missing_member_cost_refuses():
    a = _walk(400, 100, 0.0, 7)
    with pytest.raises(bl.BasketLaneMisuse):
        bl.basket_returns({"A": a, "B": a}, "x", None, {"A": 0.001})


def test_mean_cost_is_the_members_mean():
    assert bl.mean_cost({"A": 0.002, "B": 0.004}) == pytest.approx(0.003)
