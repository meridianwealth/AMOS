"""F176 / CL-697 part 2b (R-2) — both ruled baskets are REFUSED at KC,
recorded and never judged (RULED by Hussain 2026-11-18, ledger note
c1703b0e).

THE GAP. `adaptive_apex/research/basket_lane.py` defines the two baskets but
nothing in the loop forms them, so the ruling "recorded and never judged" had
no record: a basket trial the lane formed left no trace, and a later basket
kill-criteria route would start with an uncounted number of looks. The
mechanism: `refusals_due` forms each ruled basket on the decision date,
prices each member at N/B (condition (b)), and returns ONE refusal row per
trial key not already recorded; the loop appends it to
`STATE/bg_basket_refusals.jsonl`. `basket_cross_rule_pool` is the R-5 seam:
a basket gets `PoolUnavailable`, never an empty `RulePool` (an empty pool is
`not_consulted` and lets own-grid KC4 judge alone, step 2 af438bfe).

Plants (each RED on the code before this build) and twins (same path,
healthy).
"""
from __future__ import annotations

import ast
import json
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import basket_lane as bl  # noqa: E402

ON = date(2026, 11, 19)


class _Cost:
    def __init__(self, priced, rt, reason=""):
        self.priced, self.round_trip, self.reason = priced, rt, reason
        self.basis = "test"


def _rows():
    return [
        {"symbol": "AAA.US", "sector": "tech", "screening": "PASS"},
        {"symbol": "BBB.US", "sector": "materials", "screening": "PASS"},
        {"symbol": "CCC.US", "sector": "staples", "screening": "PASS"},
    ]


def _price(sym, notional):
    return {"AAA.US": 0.001, "BBB.US": 0.002, "CCC.US": 0.003}.get(sym)


def _cost_all(sym, *, basket_size, on):
    return _Cost(True, 0.004)


# ------------------------------------------------------------------ plants --
def test_plant_an_already_recorded_key_is_not_written_again():
    first = bl.refusals_due(on=ON, universe_rows=_rows(), recorded=[],
                            price_fn=_price, cost_fn=_cost_all)
    assert {r["lane"] for r in first} == {"us", "fx"}
    again = bl.refusals_due(on=ON, universe_rows=_rows(), recorded=first,
                            price_fn=_price, cost_fn=_cost_all)
    assert again == []
    # a NEW member set is a new trial and IS recorded (c4fe9d04)
    rows = _rows() + [{"symbol": "DDD.US", "sector": "energy", "screening": "PASS"}]
    p2 = lambda s, n: 0.0005 if s == "DDD.US" else _price(s, n)  # noqa: E731
    third = bl.refusals_due(on=ON, universe_rows=rows, recorded=first,
                            price_fn=p2, cost_fn=_cost_all)
    assert [r["lane"] for r in third] == ["us"]
    assert "DDD.US" in third[0]["members"]


def test_plant_an_unpriced_member_is_refused_with_its_reason_never_defaulted():
    def cost(sym, *, basket_size, on):
        if sym == "CHFZAR.FOREX":
            return _Cost(False, None, "CostScheduleAbsent: no schedule")
        return _Cost(True, 0.004)
    out = bl.refusals_due(on=ON, universe_rows=_rows(), recorded=[],
                          price_fn=_price, cost_fn=cost)
    fx = [r for r in out if r["lane"] == "fx"][0]
    m = {c["symbol"]: c for c in fx["member_costs"]}
    assert m["CHFZAR.FOREX"]["priced"] is False
    assert m["CHFZAR.FOREX"]["round_trip"] is None
    assert "CostScheduleAbsent" in m["CHFZAR.FOREX"]["reason"]
    assert fx["unpriced_members"] == ["CHFZAR.FOREX"]
    assert fx["state"] == bl.REFUSED_STATE and fx["judged"] is False


def test_plant_a_basket_never_gets_an_empty_rule_pool():
    from adaptive_apex.research import cross_rule_door as xrd
    pool = bl.basket_cross_rule_pool()
    assert isinstance(pool, xrd.PoolUnavailable)
    assert not isinstance(pool, xrd.RulePool)
    assert "basket" in pool.reason and "c1703b0e" in pool.reason


def test_plant_an_unformable_us_basket_is_recorded_once_not_dropped():
    rows = _rows()[:2]                       # two sectors, three needed
    out = bl.refusals_due(on=ON, universe_rows=rows, recorded=[],
                          price_fn=_price, cost_fn=_cost_all)
    us = [r for r in out if r["lane"] == "us"][0]
    assert us["state"] == bl.UNFORMED_STATE and us["members"] == []
    assert "R-a needs 3" in us["reason"]
    assert bl.refusals_due(on=ON, universe_rows=rows, recorded=out,
                           price_fn=_price, cost_fn=_cost_all) == []


def test_plant_the_member_is_priced_at_n_over_b_not_the_basket_notional():
    seen = []

    def cost(sym, *, basket_size, on):
        seen.append((sym, basket_size))
        return _Cost(True, 0.004)
    out = bl.refusals_due(on=ON, universe_rows=_rows(), recorded=[],
                          price_fn=_price, cost_fn=cost)
    assert sorted(seen) == sorted([("AAA.US", 3), ("BBB.US", 3), ("CCC.US", 3),
                                   ("EURUSD.FOREX", 2), ("CHFZAR.FOREX", 2)])
    from adaptive_apex.research.cell_cost import CREATION_NOTIONAL_USD
    us = [r for r in out if r["lane"] == "us"][0]
    assert us["member_notional_usd"] == pytest.approx(CREATION_NOTIONAL_USD / 3)


# ------------------------------------------------------------------- twins --
def test_twin_the_live_universe_gives_the_two_ruled_refusals():
    rows = bl.universe_rows_from(REPO)
    out = bl.refusals_due(on=ON, universe_rows=rows, recorded=[])
    by = {r["lane"]: r for r in out}
    assert by["us"]["members"] == ["AMD.US", "LIN.US", "COST.US"]
    assert by["fx"]["members"] == ["EURUSD.FOREX", "CHFZAR.FOREX"]
    for r in out:
        assert r["state"] == "REFUSED_KC_UNDESIGNED"
        assert r["judged"] is False
        assert "c1703b0e" in r["ruling"]
        assert r["trial_key"].startswith(f"BASKET:{r['lane']}:")
        assert r["recorded_on"] == ON.isoformat()
        json.dumps(r)                         # one JSON line each


def test_twin_rows_are_deterministic_for_the_same_inputs():
    a = bl.refusals_due(on=ON, universe_rows=_rows(), recorded=[],
                        price_fn=_price, cost_fn=_cost_all)
    b = bl.refusals_due(on=ON, universe_rows=_rows(), recorded=[],
                        price_fn=_price, cost_fn=_cost_all)
    assert a == b


# --------------------------------------------------------- the loop wiring --
def _main_src():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "main")
    return ast.get_source_segment(src, fn)


def test_main_records_refusals_one_row_per_open_and_judges_none():
    m = _main_src()
    i = m.index("basket_lane")
    block = m[i:i + 2500]
    assert "refusals_due" in block and "REFUSALS_BASENAME" in block
    # F176 / CL-1184 (A3, 2026-12-10): the append goes through the lock (F200 / CL-100's owed move)
    assert 'open_append(_bl_store, "a"' in block
    # one record per open (F98): the write sits inside the per-row loop
    assert block.index("for _br in") < block.index('open_append(_bl_store, "a"')
    # never judged: the basket lane hands nothing to the judge
    assert "judge_survivor" not in block and "run_cell_pipeline" not in block
    # the refusals run before the queue loop judges any cell
    assert m.index("basket_lane") < m.index("cells_run = 0")
