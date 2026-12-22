"""F43 / CL-1500: a T1 leg's booked equity drifts from the vendor's final closes
when a consumed close is restated between two steps, and nothing said by how
much, or for which leg. `holder_restatement.leg_drift` names the drift per leg
(R-CL1500-1, pre-registration 16da5fa9); the switch that would book it,
`REMARK_BOOKED`, stays off until judge question Q1 is ruled.

Each plant is RED on the code before the build (no reading existed) and its
twin is the same path with a healthy vendor.
"""
import math

import pytest

from adaptive_apex.testing import holder_restatement as hr

SER = "X|1d"


def _consumed(rows):
    """rows: (date, prev_date, prev_value, value) as T1 consumed them."""
    return [{"series": SER, "date": d, "prev_date": p, "prev_value": pv,
             "value": v, "trusted": True, "consumed_on": d} for d, p, pv, v in rows]


def _step(last, held, bars, trades=0):
    return {"strategy_id": "L", "held": held, "last_date": last,
            "bars_this_step": len(bars), "trades_this_step": trades,
            "bar_equity": [[b, 1.0] for b in bars]}


NOW = [("2026-01-01", 100.0), ("2026-01-02", 101.0), ("2026-01-03", 99.0),
       ("2026-01-04", 102.0)]


def _healthy():
    return _consumed([("2026-01-02", "2026-01-01", 100.0, 101.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])


def _held_steps():
    return [_step("2026-01-01", True, ["2026-01-01"]),
            _step("2026-01-02", True, ["2026-01-02"]),
            _step("2026-01-03", True, ["2026-01-03"]),
            _step("2026-01-04", True, ["2026-01-04"])]


def test_p1_a_close_restated_between_two_steps_is_named_as_the_legs_drift():
    # 2026-01-02 was consumed at 104.0 (a stale first print); the vendor now
    # says 101.0, and the next step read 101.0 as its previous close.
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    got = hr.leg_drift(rows, _held_steps(), NOW)
    assert got["drift"] == pytest.approx(math.log(104.0 / 101.0), abs=1e-12)
    assert got["restated"] == ["2026-01-02"]
    assert got["provisional"] == "2026-01-04"


def test_p2_twin_no_restatement_is_exactly_zero_drift():
    got = hr.leg_drift(_healthy(), _held_steps(), NOW)
    assert got["drift"] == 0.0
    assert got["restated"] == [] and got["unattributed"] == []


def test_p3_a_uniform_back_adjustment_of_history_is_drift_only_at_the_ex_date():
    # The vendor back-adjusts every close before 2026-01-04 by 0.97 (a
    # dividend); the 2026-01-04 step had consumed the unadjusted previous close.
    now = [(d, v * 0.97 if d < "2026-01-04" else v) for d, v in NOW]
    got = hr.leg_drift(_healthy(), _held_steps(), now)
    assert got["restated"] == ["2026-01-04"]
    assert got["drift"] == pytest.approx(math.log(102.0 / 99.0) - math.log(102.0 / (99.0 * 0.97)),
                                         abs=1e-12)


def test_p4_a_leg_flat_over_the_restated_bar_is_not_charged():
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    steps = [_step("2026-01-01", False, ["2026-01-01"]),
             _step("2026-01-02", False, ["2026-01-02"]),     # flat into 01-02
             _step("2026-01-03", True, ["2026-01-03"], trades=1),
             _step("2026-01-04", True, ["2026-01-04"])]
    got = hr.leg_drift(rows, steps, NOW)
    assert got["drift"] == 0.0
    assert got["exposed"] == ["2026-01-04"]


def test_p5_a_multi_bar_step_that_traded_is_unattributed_and_not_charged():
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    steps = [_step("2026-01-01", True, ["2026-01-01"]),
             _step("2026-01-03", False, ["2026-01-02", "2026-01-03"], trades=1),
             _step("2026-01-04", False, ["2026-01-04"])]
    got = hr.leg_drift(rows, steps, NOW)
    assert got["unattributed"] == ["2026-01-02", "2026-01-03"]
    assert got["drift"] == 0.0


def test_a_multi_bar_step_with_no_trade_keeps_the_held_state_and_is_charged():
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    steps = [_step("2026-01-01", True, ["2026-01-01"]),
             _step("2026-01-03", True, ["2026-01-02", "2026-01-03"]),
             _step("2026-01-04", True, ["2026-01-04"])]
    got = hr.leg_drift(rows, steps, NOW)
    assert got["unattributed"] == []
    assert got["drift"] == pytest.approx(math.log(104.0 / 101.0), abs=1e-12)


def test_the_switch_that_would_book_the_re_mark_is_off_until_q1():
    assert hr.REMARK_BOOKED is False


def test_legs_drift_ranks_legs_by_size_and_names_an_unread_series():
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    state = [dict(s, strategy_id="BIG") for s in _held_steps()]
    state += [dict(s, strategy_id="NOREAD") for s in _held_steps()]
    reg = [{"strategy_id": "BIG", "instrument": "X", "interval": "1d"},
           {"strategy_id": "NOREAD", "instrument": "Y", "interval": "1d"}]
    got = hr.legs_drift(rows, state, reg, {SER: NOW})
    assert [g["strategy_id"] for g in got] == ["BIG", "NOREAD"]
    assert got[0]["drift"] == pytest.approx(math.log(104.0 / 101.0), abs=1e-12)
    assert got[1]["cause"] == "UNREAD"


def test_the_activity_line_names_the_largest_leg_drift(tmp_path):
    import json
    from adaptive_apex.alerts import activity
    root = tmp_path
    (root / "data" / "tester").mkdir(parents=True)
    (root / "data" / "cache").mkdir(parents=True)
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    (root / "data" / "tester" / "consumed_bars.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (root / "data" / "tester" / "t1_state.jsonl").write_text(
        "".join(json.dumps(dict(s, strategy_id="LEG-X")) + "\n" for s in _held_steps()),
        encoding="utf-8")
    (root / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "LEG-X", "instrument": "X", "interval": "1d"}) + "\n",
        encoding="utf-8")
    (root / "data" / "cache" / "X_daily.csv").write_text(
        "date,value\n" + "".join(f"{d},{v}\n" for d, v in NOW), encoding="utf-8")
    text, _day = activity._restated(str(root))
    assert "LEG-X" in text and "+2.9%" in text


def test_a_bar_booked_before_the_consumed_record_began_is_not_charged():
    # The record began on 2026-01-03: the 2026-01-02 row was written then,
    # after the step that booked 2026-01-02, so it is not what was booked.
    rows = _consumed([("2026-01-02", "2026-01-01", 100.0, 104.0),
                      ("2026-01-03", "2026-01-02", 101.0, 99.0),
                      ("2026-01-04", "2026-01-03", 99.0, 102.0)])
    for r in rows:
        r["consumed_on"] = max(r["date"], "2026-01-03")
    got = hr.leg_drift(rows, _held_steps(), NOW)
    assert got["before_record"] == ["2026-01-02"]
    assert got["drift"] == 0.0
