"""F283 / CL-1134, CL-1401 (PROVISIONAL R-CL1134-1): the return router matures on the two
RECORDED legs, never on the 63/30 proxy, and a leg not on record gives no credit and says why.

Plants (RED on HEAD c. ce349160, where the proxy routes and both legs are stubbed):
  * a strategy past 63 periods / 30 fills whose pass row carries no R-CL-16 time bound is CREDITED
    on HEAD; here it is UNRECORDED and names the leg.
Twins: recorded legs mature at max(legs) with the legs' own end dates, so MaturedOutcome's guard
is real; a strategy that left keeps its window (intention to treat).
"""
import datetime as dt

import pytest

from adaptive_apex.prospecting import boundary_learning as bl
from adaptive_apex.prospecting import maturation_legs as ml
from adaptive_apex.prospecting.return_router import MaturedOutcome, RouterMisuse
from adaptive_apex.research.holdout_discipline import mintrl_at_target


def _dates(n, start="2026-01-01"):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _pass(sid="A", fam="f", run_on="2026-11-01", interval="1d", tuw=10.0):
    row = {"strategy_id": sid, "family": fam, "run_on": run_on, "interval": interval,
           "final_pass": True}
    if tuw is not None:
        row["performance"] = {"drawdown_limit": {"time_under_water_limit_bars": tuw},
                              "holdout": {"skewness": 0.0, "kurtosis": 3.0,
                                          "kurtosis_convention": "raw", "bars_per_year": 252}}
    return row


def _judged(fam="f", run_on="2026-10-20", skew=0.0, kurt=3.0):
    return {"strategy_id": "J", "family": fam, "run_on": run_on, "interval": "1d",
            "performance": {"holdout": {"skewness": skew, "kurtosis": kurt,
                                        "kurtosis_convention": "raw", "bars_per_year": 252}}}


W = int(__import__("math").ceil(mintrl_at_target(252, 0.0, 3.0, 1.0)))


def _store(monkeypatch, tmp_path, passes, live, failures=()):
    import json
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_passes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in passes))
    (ls / "bg_failures.jsonl").write_text("".join(json.dumps(r) + "\n" for r in failures))
    import adaptive_apex.testing.forward_registry as fr
    import adaptive_apex.testing.reentry as re_

    class _View:
        def __init__(self, ids):
            self.live = [{"strategy_id": i} for i in ids]
    monkeypatch.setattr(fr, "read", lambda repo: _View(live))
    monkeypatch.setattr(re_, "creation_rows_at", lambda repo: list(passes))


def _state(sid, n, r=0.001):
    eq, rows = 1.0, []
    for d in _dates(n):
        eq *= 1 + r
        rows.append({"strategy_id": sid, "equity": eq, "last_date": d})
    return rows


# ------------------------------------------------------------------ plants

def test_plant_unrecorded_leg_is_never_credited_and_says_which(monkeypatch, tmp_path):
    """HEAD credits A at 63 periods / 30 fills with both legs stubbed. Q13: no credit."""
    _store(monkeypatch, tmp_path, [_pass(tuw=None)], live={"A"})
    outs, rep, rows = bl.recorded_outcomes(tmp_path, handoffs={"A": "p"},
                                           state=_state("A", 80), on="2026-12-31")
    # Dated change, 2026-12-24 (CL-1651, R-CL1651-1 RULED, addendum 2037): W0 is a SHADOW now.
    # Its reading is unchanged (UNRECORDED, the leg named); what routes is D1, which needs no leg.
    w0 = rep["w0_shadow"]
    assert w0["unrecorded"] == 1 and w0["matured"] == 0
    assert [o.restated for o in outs] == [True] and rep["credited"] == 1
    assert "triple-penance leg unrecorded" in rows["A"]["reason"]
    assert "F09" in rows["A"]["reason"]


def test_plant_proxy_shadow_routes_nothing():
    """The 63/30 reading stays computable as a shadow; it is never the routed rule."""
    src = __import__("inspect").getsource(bl.run)
    assert "recorded_outcomes(" in src and "proxy_shadow" in src
    assert "route_and_apply(outcomes" in src
    assert "outcomes, m_rep = matured_outcomes(" not in src


# ------------------------------------------------------------------ twins

def test_twin_recorded_legs_mature_at_their_max_with_a_real_guard(monkeypatch, tmp_path):
    _store(monkeypatch, tmp_path, [_pass(tuw=10.0)], live={"A"},
           failures=[_judged()])
    state = _state("A", W + 5)
    outs, rep, rows = bl.recorded_outcomes(tmp_path, handoffs={"A": "p"},
                                           state=state, on="2030-01-01")
    # Dated change, 2026-12-24 (CL-1651, addendum 2037): W0 is the shadow; its guard is unchanged.
    assert rep["w0_shadow"]["matured"] == 1 and len(outs) == 1 and outs[0].restated
    r = rows["A"]
    assert r["window_periods"] == W == r["family_min_trl"]["periods"]
    assert r["triple_penance"]["periods"] == 10
    assert r["matured_on"] == max(r["triple_penance_end"], r["min_trl_forward_end"])
    with pytest.raises(RouterMisuse):
        MaturedOutcome(strategy_id="A", contribution=0.0,
                       matured_on=_dates(W - 1)[-1],
                       triple_penance_horizon_end=r["triple_penance_end"],
                       min_trl_forward_end=r["min_trl_forward_end"], membership={"p": 1.0})


def test_twin_immature_names_its_date_not_a_proxy(monkeypatch, tmp_path):
    _store(monkeypatch, tmp_path, [_pass()], live={"A"}, failures=[_judged()])
    _, rep, rows = bl.recorded_outcomes(tmp_path, handoffs={"A": "p"},
                                        state=_state("A", 30), on="2026-12-31")
    assert rep["w0_shadow"]["immature"] == 1 and rows["A"]["state"] == ml.IMMATURE  # W0 shadow (CL-1651)
    assert f"29 of {W} paper periods" in rows["A"]["reason"] and "63/30" not in rows["A"]["reason"]


def test_left_tester_keeps_its_window_and_its_absent_days_count_zero():
    legs = ({"state": "RECORDED", "periods": 3}, {"state": "RECORDED", "periods": 50})
    rets = [(d, 0.01) for d in _dates(5)]
    m = ml.maturity(legs=legs, returns=rets, live=False, on="2030-01-01")
    assert m["state"] == ml.MATURED and m["left_tester"] is True
    assert m["contribution"] == pytest.approx(0.05 / 50)
    early = ml.maturity(legs=legs, returns=rets, live=False, on=_dates(10)[-1])
    assert early["state"] == ml.IMMATURE


def test_family_moments_read_only_rows_on_or_before_the_pass():
    row = _pass(run_on="2026-11-01")
    before = ml.family_mintrl_leg(row, [_judged(run_on="2026-10-01")])
    after = ml.family_mintrl_leg(row, [_judged(run_on="2026-10-01"),
                                       _judged(run_on="2026-11-20", skew=-3.0, kurt=60.0)])
    assert before["periods"] == after["periods"] == W and after["n_rows"] == 1


def test_intraday_and_absent_rows_are_unrecorded_with_their_reason():
    assert "only a 1d bar" in ml.triple_penance_leg(_pass(interval="1h"))["reason"]
    assert ml.triple_penance_leg(None)["state"] == ml.UNRECORDED
    no_fam = ml.family_mintrl_leg(_pass(fam="g"), [_judged(fam="f")])
    assert no_fam["state"] == ml.UNRECORDED and "'g'" in no_fam["reason"]


def test_no_paper_record_is_counted_apart():
    legs = ({"state": "RECORDED", "periods": 3}, {"state": "RECORDED", "periods": 5})
    assert ml.maturity(legs=legs, returns=[], live=True, on="2030-01-01")["state"] == ml.NO_PAPER


def test_stock_and_group_get_separate_unsplit_records():
    """Hussain 2026-12-11: the stock's credit to the stock, the group's to the group."""
    rows = {"A": {"state": ml.MATURED, "instrument": "X.US", "patch": "p1", "contribution": 0.002,
                  "matured_on": "2028-01-03", "window_periods": 685},
            "B": {"state": ml.MATURED, "instrument": "X.US", "patch": "p2", "contribution": -0.001,
                  "matured_on": "2028-02-01", "window_periods": 685},
            "C": {"state": ml.UNRECORDED, "instrument": "Y.US", "patch": "p1"}}
    sc = ml.stock_credits(rows)
    assert set(sc) == {"X.US"}
    assert [(e["strategy_id"], e["contribution"], e["group"]) for e in sc["X.US"]] == [
        ("A", 0.002, "p1"), ("B", -0.001, "p2")]
    src = __import__("inspect").getsource(bl.run)
    assert '"stock_credits": _ml.stock_credits(leg_rows)' in src and '"credits": credits' in src
