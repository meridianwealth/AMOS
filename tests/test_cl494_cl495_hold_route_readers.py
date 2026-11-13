"""F127 / CL-494, CL-495 — two readers of the creation pass ledger took every
row as a timing-hunt pass, and the 34 `route: hold-premium` NOMINATIONS judged
on 2026-10-29 read through both.

CL-494: `creation_funnel.measure_creation_funnel` read FLOWING on 2026-11-02
off 34 hold passes while the last timing pass was 2026-10-02 (S-BG-18767), and
on 2026-11-13 still dated the last pass 2026-10-29. The plant is the live
shape: two sweep-era passes on 2026-10-02 with no route key, 34 hold passes on
2026-10-29, hold failures beside timing failures.

CL-495: `milestone_score.read_prl_trail` counted a strategy as DUE a g3
resolution from any pass row, where `g3_resolution.build_ledger` registers only
a final pass with a `g3`. A hold row carries none (its retention is written as
`g3_predicted_retention`, outside `judge.g3_persisted_fields`), so it could
never be resolved and the measure would read NOT_MET for good from about
2026-12-30. The fix makes `g3_resolution.registers` the one predicate both read.

Each plant has a GREEN twin on the same path: a real hunt pass still reads
FLOWING, and a real creation pass past the horizon with no resolution still
reads NOT_MET. A filter that silenced the readers would fail the twins.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.health import milestone_score as M
from adaptive_apex.health.creation_funnel import (
    FLOWING, STARVING, measure_creation_funnel)
from adaptive_apex.testing.g3_resolution import HORIZON_PERIODS, build_ledger

PASSES = "data/loop_state/bg_passes.jsonl"
FAILS = "data/loop_state/bg_failures.jsonl"


def _w(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _sweep_pass(sid, day, *, route=None):
    row = {"strategy_id": sid, "family": "f", "run_on": f"{day} 01:00",
           "final_pass": True, "g3": 1.2, "g1_state": "PASSED",
           "g1_doors": {}}
    if route is not None:
        row["route"] = route
    return row


def _hold(sym, day, *, final_pass=True, doors=None):
    return {"strategy_id": f"HOLD-{sym}-1d", "family": "hold",
            "run_on": day, "route": "hold-premium", "final_pass": final_pass,
            "g3_predicted_retention": 1.5, "g1_state": "PASSED" if final_pass
            else "FAILED", "g1_doors": doors or {}}


def _timing_fail(i, day):
    return {"strategy_id": f"S-F{i}", "family": "f", "run_on": f"{day} 02:00",
            "g1_state": "FAILED",
            "g1_doors": {"sample_sufficiency": "FAILED"}}


def _live_shape(root, *, hunt_pass_on=None):
    passes = [_sweep_pass("S-BG-18766", "2026-10-02"),
              _sweep_pass("S-BG-18767", "2026-10-02")]
    passes += [_hold(f"N{i}.US", "2026-10-29") for i in range(34)]
    if hunt_pass_on:
        passes.append(_sweep_pass("S-BG-20000", hunt_pass_on, route="sweep"))
    fails = [_timing_fail(i, "2026-10-30") for i in range(247)]
    fails += [_hold(f"F{i}.US", "2026-10-29", final_pass=False,
                    doors={"hold_only_door": "FAILED"}) for i in range(40)]
    _w(root, PASSES, passes)
    _w(root, FAILS, fails)


# ---- CL-494: the funnel --------------------------------------------------

def test_cl494_plant_hold_nominations_do_not_read_as_the_hunt_flowing(tmp_path):
    _live_shape(tmp_path)
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert m["state"] == STARVING, m["statement"]
    assert m["passes_in_window"] == 0
    assert m["last_pass_on"] == "2026-10-02"
    assert m["days_since_last_pass"] == 31
    # the hunt's judged count is its own: 247 timing failures, no hold rows
    assert m["judged_in_window"] == 247


def test_cl494_plant_nominations_are_reported_apart_not_dropped(tmp_path):
    _live_shape(tmp_path)
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert m["nomination_passes_in_window"] == 34
    assert m["nomination_judged_in_window"] == 74
    assert m["last_nomination_on"] == "2026-10-29"
    assert "nomination" in m["statement"]


def test_cl494_plant_hold_doors_do_not_name_the_hunts_cause(tmp_path):
    _live_shape(tmp_path)
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert "hold_only_door" not in dict(m["failing_doors"])
    assert dict(m["failing_doors"]).get("sample_sufficiency") == 247


def test_cl494_plant_the_pass_rate_is_the_hunts(tmp_path):
    _live_shape(tmp_path)
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert m["pass_rate"] == 0.0


def test_cl494_twin_a_hunt_pass_still_reads_flowing(tmp_path):
    _live_shape(tmp_path, hunt_pass_on="2026-10-31")
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert m["state"] == FLOWING
    assert m["last_pass_on"] == "2026-10-31"


def test_cl494_plant_a_hunt_pass_counts_alone_beside_nominations(tmp_path):
    _live_shape(tmp_path, hunt_pass_on="2026-10-31")
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert m["passes_in_window"] == 1


def test_cl494_twin_a_pre_route_row_is_a_hunt_row(tmp_path):
    """A row with no `route` key predates route-v1, when the sweep was the one
    open door: it is read as the hunt, never set aside."""
    _w(tmp_path, PASSES, [_sweep_pass("S-1", "2026-10-30")])
    _w(tmp_path, FAILS, [_timing_fail(i, "2026-10-30") for i in range(30)])
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert (m["state"], m["passes_in_window"]) == (FLOWING, 1)


def test_cl494_plant_the_last_pass_is_never_after_the_day_measured(tmp_path):
    """The CL-494 replay found HEAD naming 2026-10-29 as the last pass when
    measuring 2026-10-15: a pass dated after `today` is not yet on record."""
    _live_shape(tmp_path, hunt_pass_on="2026-11-20")
    m = measure_creation_funnel(str(tmp_path), "2026-11-02")
    assert m["last_pass_on"] == "2026-10-02"
    assert m["days_since_last_pass"] == 31


# ---- CL-495: the paper trail ----------------------------------------------

RUN_ON = "2026-12-31"


def _prl(root, passes, *, periods_by_sid, resolved=()):
    _w(root, M.PREDICTIONS_REL, [
        {"kind": "registered", "run_on": "2026-10-01"},
        {"kind": "resolved", "run_on": "2026-10-02",
         "registered_before_run": True}])
    _w(root, M.PASSES_REL, passes)
    tel = []
    for sid, n in periods_by_sid.items():
        tel += [{"shape": "period", "strategy_id": sid,
                 "period_end": f"2026-{8 + i // 28:02d}-{1 + i % 28:02d}"}
                for i in range(n)]
    _w(root, M.TELEMETRY_REL, tel)
    _w(root, M.G3_RECORD_REL, [{"prediction_id": s, "resolved_at": "2026-12-01"}
                               for s in resolved])


def test_cl495_plant_a_hold_past_the_horizon_is_not_due(tmp_path):
    hold = _hold("BTC-USD.CC", "2026-10-29")
    _prl(tmp_path, [hold], periods_by_sid={hold["strategy_id"]: HORIZON_PERIODS + 2})
    r = M.read_prl_trail(str(tmp_path), RUN_ON, "prl")
    assert (r.state, r.reason) == (M.UNMEASURED, "AWAITING_HORIZON"), r.detail


def test_cl495_plant_the_reading_names_what_it_leaves_out(tmp_path):
    hold = _hold("BTC-USD.CC", "2026-10-29")
    _prl(tmp_path, [hold], periods_by_sid={hold["strategy_id"]: HORIZON_PERIODS + 2})
    r = M.read_prl_trail(str(tmp_path), RUN_ON, "prl")
    assert "no registrable g3 prediction" in r.detail
    assert "hold-premium" in r.detail


def test_cl495_plant_due_is_exactly_what_the_ledger_registers(tmp_path):
    """The reader's due set and `build_ledger`'s registered set are one
    predicate: a final pass with a g3. A pass row without final_pass is not
    registered either."""
    rows = [_sweep_pass("S-A", "2026-08-01"),
            {**_sweep_pass("S-B", "2026-08-01"), "final_pass": False},
            _hold("ETH-USD.CC", "2026-10-29")]
    periods = {r["strategy_id"]: HORIZON_PERIODS + 1 for r in rows}
    _prl(tmp_path, rows, periods_by_sid=periods)
    ledger, _ = build_ledger(rows, recorded_ids=set())
    r = M.read_prl_trail(str(tmp_path), RUN_ON, "prl")
    assert set(ledger.registered_ids()) == {"S-A"}
    assert r.state == M.NOT_MET
    assert "1 of 1 paper" in r.detail and "S-A" in r.detail


def test_cl495_twin_a_creation_pass_past_the_horizon_still_bites(tmp_path):
    hold = _hold("BTC-USD.CC", "2026-10-29")
    sweep = _sweep_pass("S-BG-7685", "2026-08-01")
    periods = {hold["strategy_id"]: HORIZON_PERIODS + 2,
               "S-BG-7685": HORIZON_PERIODS}
    _prl(tmp_path, [sweep, hold], periods_by_sid=periods)
    assert M.read_prl_trail(str(tmp_path), RUN_ON, "prl").state == M.NOT_MET


def test_cl495_plant_a_resolved_creation_pass_meets_beside_a_hold(tmp_path):
    hold = _hold("BTC-USD.CC", "2026-10-29")
    sweep = _sweep_pass("S-BG-7685", "2026-08-01")
    periods = {hold["strategy_id"]: HORIZON_PERIODS + 2,
               "S-BG-7685": HORIZON_PERIODS}
    _prl(tmp_path, [sweep, hold], periods_by_sid=periods, resolved=("S-BG-7685",))
    r = M.read_prl_trail(str(tmp_path), RUN_ON, "prl")
    assert (r.state, r.mode) == (M.MET, "PAPER")
