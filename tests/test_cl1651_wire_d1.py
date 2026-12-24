"""CL-1651 (F283, session A2): D1 WIRED into the router's maturation, as R-CL1651-1 was RULED
(ledger addendum 2037). Plants first: each test below fails on the tree before the wiring
(d7a85e57), where an UNRECORDED leg withheld every credit and nothing opened at two months.

RED plant: a handed-off strategy three months into paper with BOTH legs unrecorded (no pass row,
the state of every live strategy on 2026-12-11) must credit its D1 read. GREEN twin: the same
path one month in credits nothing and says when it opens.
"""
from __future__ import annotations

import datetime as dt
import math
import random

import pytest

from adaptive_apex.prospecting import boundary_learning as bl
from adaptive_apex.prospecting import capped_credit as cc
from adaptive_apex.prospecting import maturation_legs as ml
from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES, FabricEntry, FabricEvent
from adaptive_apex.prospecting.return_router import (
    MaturedOutcome, ReturnRouter, RouterMisuse)


def _weekdays(start: str, n: int, seed: int = 7, mu: float = 0.0005):
    rng = random.Random(seed)
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append((d.isoformat(), mu + rng.gauss(0, 0.01)))
        d += dt.timedelta(days=1)
    return out


def _record(rets, *, on, live=True):
    return ml.record(handoffs={"S1": "p1"}, pass_rows=[], judged_rows=[],
                     returns_of=lambda sid: rets, live_ids={"S1"} if live else set(), on=on)


def test_red_plant_unrecorded_legs_still_credit_d1_after_two_months():
    rets = _weekdays("2026-09-01", 65)            # to about 2026-11-30
    rows, rep = _record(rets, on="2026-12-01")
    r = rows["S1"]
    assert r["state"] == ml.UNRECORDED              # the W0 shadow still says why it cannot mature
    d1 = r["d1"]
    assert d1["state"] == ml.D1_OPEN and d1["opens_on"] == "2026-11-01"
    want = cc.credit([x for _d, x in rets], 252, "D1")
    assert d1["credit"] == pytest.approx(want.credit) and d1["weight"] == pytest.approx(want.weight)
    assert d1["restated"] is True and rep["d1_counts"] == {ml.D1_OPEN: 1}


def test_green_twin_one_month_in_credits_nothing_and_names_its_opening():
    rets = _weekdays("2026-09-01", 20)
    rows, _ = _record(rets, on="2026-09-30")
    d1 = rows["S1"]["d1"]
    assert d1["state"] == ml.D1_NOT_YET and "credit" not in d1
    assert "2026-11-01" in d1["reason"]


def test_a_leaver_counts_its_later_periods_as_zero_and_is_restated():
    rets = _weekdays("2026-09-01", 50)
    last = dt.date.fromisoformat(rets[-1][0])
    on = (last + dt.timedelta(days=14)).isoformat()
    rows, _ = _record(rets, on=on, live=False)
    d1 = rows["S1"]["d1"]
    assert d1["left_tester"] is True and d1["itt_zero_periods"] == 10
    want = cc.credit([x for _d, x in rets] + [0.0] * 10, 252, "D1")
    assert d1["credit"] == pytest.approx(want.credit)


def test_q_is_the_paper_records_own_calendar():
    wk = _weekdays("2026-09-01", 50)
    d = dt.date(2026, 9, 1)
    seven = [((d + dt.timedelta(days=i)).isoformat(), 0.001) for i in range(70)]
    assert ml.paper_calendar(wk)[0] == 252 and ml.paper_calendar(seven)[0] == 365
    rows, _ = _record(seven, on="2026-11-09")
    assert rows["S1"]["d1"]["q"] == 365 and "derived from data" in rows["S1"]["d1"]["q_basis"]


def test_restated_outcome_guard_is_the_opening_date():
    kw = dict(strategy_id="A", contribution=0.001, triple_penance_horizon_end="",
              min_trl_forward_end="", membership={"p1": 1.0}, restated=True)
    with pytest.raises(RouterMisuse, match="names no opening date"):
        MaturedOutcome(matured_on="2026-12-01", **kw)
    with pytest.raises(RouterMisuse, match="before it opens"):
        MaturedOutcome(matured_on="2026-10-31", opens_on="2026-11-01", **kw)
    MaturedOutcome(matured_on="2026-11-01", opens_on="2026-11-01", **kw)


def test_router_row_is_marked_restated_and_says_never_sum():
    o = MaturedOutcome(strategy_id="A", contribution=0.001, matured_on="2026-12-01",
                       triple_penance_horizon_end="", min_trl_forward_end="",
                       membership={"p1": 1.0}, restated=True, opens_on="2026-11-01")
    e = FabricEntry(entry_id="e1", event=FabricEvent.LOOK, recorded_on="2026-09-01",
                    occurred_at="2026-09-01T00:00:00Z", patch_id="p1", stage="hand_off",
                    strategy_id="A", expected_value=0.0, ev_basis="test",
                    cost_vector={k: 0.0 for k in BUDGET_TYPES})
    rep, credits = bl.route_and_apply([o], [e], boundary_on="2026-12-01")
    assert rep["routed"] == 1
    c = credits["p1"]
    assert c["restated"] is True and c["members"][0]["restated"] is True
    assert "SUPERSEDES" in c["basis"]
    assert c["shrunk"] == pytest.approx(0.001 * 1 / 5)


def test_stock_record_follows_what_routes():
    rows = {"A": {"state": ml.UNRECORDED, "instrument": "X.US", "patch": "p1",
                  "d1": {"state": ml.D1_OPEN, "credit": 0.0002, "weight": 0.14,
                         "opens_on": "2026-11-01"}},
            "B": {"state": ml.MATURED, "instrument": "X.US", "patch": "p1", "contribution": 0.5,
                  "matured_on": "2028-01-03", "window_periods": 685,
                  "d1": {"state": ml.D1_NOT_YET}}}
    sc = ml.stock_credits(rows)
    assert [(e["strategy_id"], e["contribution"], e["restated"]) for e in sc["X.US"]] == [
        ("A", 0.0002, True)]


def test_weight_reads_the_amount_of_evidence_never_its_sign():
    rets = _weekdays("2026-09-01", 80, mu=0.002)
    neg = [(d, -x) for d, x in rets]
    a = _record(rets, on="2026-12-31")[0]["S1"]["d1"]
    b = _record(neg, on="2026-12-31")[0]["S1"]["d1"]
    assert a["weight"] == pytest.approx(b["weight"]) and a["credit"] == pytest.approx(-b["credit"])
    assert 0 < a["weight"] < 1 and math.isfinite(a["credit"])
