"""F01 / CL-1294 build 3 — T-R2 per live fill against the paper twin
(research/R-CL1294-testing-components-unreached.md s13). Plants
(`test_plant_*`) fail before the build; twins (`test_twin_*`) pin the
healthy path beside each."""
from __future__ import annotations

import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


def _live(**kw):
    r = {"as_of": "2026-12-24", "strategy_id": "S-1", "side": "buy",
         "decision_bar": "2026-12-23", "decision_price": 100.0,
         "order": {"quantity": 10.0},
         "fill": {"filled": True, "avg_fill_price": 100.5, "filled_quantity": 10.0,
                  "fee": 1.005}}
    r.update(kw)
    return r


def _twin(bar="2026-12-23", px=100.2):
    return {"shape": "trade", "strategy_id": "S-1", "decision_bar": bar,
            "decided_on": "2026-12-24", "fills": [{"px": px, "qty": 1.0}]}


def test_plant_a_live_fill_is_decomposed_against_its_twin():
    from adaptive_apex.testing import twin_shortfall as TS
    from adaptive_apex.testing.t2_live_gate import shortfall_vs_twin
    rec = TS.decompose([_live()], [_twin()])
    assert rec["formed"] == 1 and rec["gates"] is False
    want = shortfall_vs_twin(decision_price=100.0, live_fill=100.5, twin_fill=100.2,
                             fees_bps=1.005 / (100.5 * 10) * 1e4, filled_qty=10.0,
                             ordered_qty=10.0, close_after=100.0, side="buy")
    got = rec["rows"][0]["tr2"]
    assert got["total"] == pytest.approx(want["total"])
    assert got["delay"] == pytest.approx(20.0) and got["implicit"] == pytest.approx(30.0)


@pytest.mark.parametrize("live,twins,why", [
    (_live(fill={"filled": False}, fill_why="no fill in the wait"), [_twin()], "no fill in the wait"),
    (_live(decision_bar=None), [_twin()], "no decision bar"),
    (_live(), [], "no paper twin trade"),
    (_live(), [_twin(), _twin()], "is not chosen"),
    (_live(fill={"filled": True, "avg_fill_price": 100.5, "filled_quantity": 10.0}),
     [_twin()], "no fee"),
    (_live(fill={"filled": True, "avg_fill_price": 100.5, "filled_quantity": 4.0,
                 "fee": 0.4}), [_twin()], "part fill"),
])
def test_plant_every_missing_input_is_stated_never_a_zero(live, twins, why):
    from adaptive_apex.testing import twin_shortfall as TS
    rec = TS.decompose([live], twins)
    assert rec["formed"] == 0 and rec["rows"][0]["tr2"] is None
    assert why in rec["rows"][0]["absent"]


def test_twin_a_part_fill_with_a_close_is_decomposed():
    from adaptive_apex.testing import twin_shortfall as TS
    live = _live(close_after=101.0,
                 fill={"filled": True, "avg_fill_price": 100.5, "filled_quantity": 4.0,
                       "fee": 0.402})
    got = TS.decompose([live], [_twin()])["rows"][0]["tr2"]
    assert got["filled_fraction"] == pytest.approx(0.4)
    assert got["opportunity"] == pytest.approx(100.0 * 0.6)


def test_twin_another_strategys_trade_is_never_the_twin():
    from adaptive_apex.testing import twin_shortfall as TS
    other = dict(_twin(), strategy_id="S-2")
    assert TS.decompose([_live()], [other])["rows"][0]["absent"].startswith("no paper twin")


def test_twin_nothing_decides_on_it():
    hits = [p for p in (REPO / "adaptive_apex").rglob("*.py")
            if p.name != "twin_shortfall.py"
            and "twin_shortfall" in p.read_text(encoding="utf-8", errors="replace")]
    assert hits == []


def _t2_src() -> str:
    return (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")


def test_plant_the_decision_is_joined_from_the_journal_by_client_id():
    """The live row as `_live_order` writes it (no decision; F132's J6 pins its
    shape) is joined to the twin through the journal's SUBMIT_INTENT."""
    from adaptive_apex.testing import twin_shortfall as TS
    row = _live(decision_bar=None, decision_price=None,
                order={"quantity": 10.0, "client_order_id": "c-1"})
    intents = [{"kind": "SUBMIT_INTENT", "client_order_id": "c-1",
                "decision_bar": "2026-12-23", "decision_price": 100.0},
               {"kind": "SUBMIT_ACK", "client_order_id": "c-1"}]
    rec = TS.decompose([row], [_twin()], intents=intents)["rows"][0]
    assert rec["tr2"] is not None and rec["decision_from"] == "journal SUBMIT_INTENT"
    other = TS.decompose([row], [_twin()], intents=[dict(intents[0], client_order_id="c-9")])
    assert "no SUBMIT_INTENT for its client id c-1" in other["rows"][0]["absent"]


def test_twin_the_live_row_shape_is_unchanged():
    """F132's J6 pins the row: the decision is read from the journal, never added."""
    src = _t2_src()
    body = src[src.index("def _live_order("):src.index("\ndef _unsettled(")]
    write = body[body.index('fh.write(json.dumps({"as_of": as_of, "order": order,'):]
    write = write[:write.index("default=str)")]
    assert '"decision_bar"' not in write


def test_plant_t2_status_records_the_twin_shortfall_beside_the_gap_count():
    src = _t2_src()
    body = src[src.index("\ndef main("):]
    assert "_ts.decompose(" in body and '"twin_shortfall": _twin_shortfall' in body
    assert "intents=_oel.read(" in body
    assert body.index("_ts.decompose(") < body.index('"twin_shortfall": _twin_shortfall')
