"""The constant watcher: money-path invariants fire instantly, the funnel
rules detect starvation and stalls (and never mistake unknown-for-still),
promotions trigger owed-store checks, quiet cycles stay quiet, and alarms
dedupe per day."""

import json
import os

import pytest

from adaptive_apex.health.watcher import (
    STALL_DAYS, WatcherState, backfill_funnel_history, funnel_snapshot,
    intake_starving, record_funnel_day, run_cycle, stalled_stations)


def _w(root, rel, obj, jsonl=False):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if jsonl:
            for r in obj:
                fh.write(json.dumps(r) + "\n")
        else:
            json.dump(obj, fh)


def _base_estate(root):
    _w(root, "data/kill_switch.json", {"enabled": True})
    _w(root, "data/compliance/authority_signoff.json",
       {"authority": "Hussain", "signed_on": "2026-08-31"})


def _cycle(root, day="2026-09-07"):
    return run_cycle(day, now=1.8e9, root=str(root),
                     health_root=str(root / "health"))


def test_missing_kill_switch_fires_instantly(tmp_path):
    _w(tmp_path, "data/compliance/authority_signoff.json",
       {"authority": "H"})
    receipts, _ = _cycle(tmp_path)
    assert any(r.question_id == "WATCH.kill_switch" and r.outcome == "RED"
               for r in receipts)


def test_statusless_fill_fires(tmp_path):
    _base_estate(tmp_path)
    _w(tmp_path, "data/forward/fills_unattributed.jsonl",
       [{"fill_id": "F1", "venue": "kraken"}], jsonl=True)
    receipts, _ = _cycle(tmp_path)
    assert any(r.question_id == "WATCH.fill" for r in receipts)


def test_promotion_triggers_owed_store_checks_immediately(tmp_path):
    _base_estate(tmp_path)
    _w(tmp_path, "data/tester/t2_status.json",
       {"status": {"S1": {"state": "PROMOTED", "why": "gate"}}})
    receipts, _ = _cycle(tmp_path)
    owed = [r for r in receipts if r.question_id == "WATCH.promotion"]
    assert len(owed) == 2 and all(r.outcome == "RED" for r in owed)


def test_quiet_cycle_appends_nothing_but_heartbeat(tmp_path):
    _base_estate(tmp_path)
    receipts, hb = _cycle(tmp_path)
    assert receipts == []
    assert hb["alarms_this_cycle"] == 0


def test_alarms_dedupe_per_day(tmp_path):
    receipts1, _ = _cycle(tmp_path)          # kill switch + signoff absent
    assert receipts1
    receipts2, _ = _cycle(tmp_path)          # same day: silent
    assert receipts2 == []
    receipts3, _ = _cycle(tmp_path, day="2026-09-08")   # new day: refires
    assert receipts3


def test_intake_starvation_detected_across_backfilled_days(tmp_path):
    hroot = tmp_path / "health"
    state = WatcherState(root=str(hroot))
    for d in ("2026-09-05", "2026-09-06", "2026-09-07"):
        record_funnel_day({"intake_admitted": 0, "intake_halted": 5,
                           "intake_halt_reason": "scorecard parked",
                           "backfilled_from": "loop_progress"},
                          d, state, root=str(hroot))
    got = intake_starving(state, health_root=str(hroot))
    assert got is not None
    days, reason = got
    assert len(days) == STALL_DAYS and "parked" in reason


def test_moving_intake_is_not_starvation(tmp_path):
    hroot = tmp_path / "health"
    state = WatcherState(root=str(hroot))
    for d, adm in (("2026-09-05", 0), ("2026-09-06", 2), ("2026-09-07", 0)):
        record_funnel_day({"intake_admitted": adm, "intake_halted": 5,
                           "intake_halt_reason": "x"}, d, state,
                          root=str(hroot))
    assert intake_starving(state, health_root=str(hroot)) is None


def test_full_stall_never_counts_backfilled_unknowns_as_stillness(tmp_path):
    hroot = tmp_path / "health"
    state = WatcherState(root=str(hroot))
    for d in ("2026-09-05", "2026-09-06", "2026-09-07"):
        record_funnel_day({"intake_admitted": 0, "intake_halted": 5,
                           "backfilled_from": "loop_progress"},
                          d, state, root=str(hroot))
    assert stalled_stations(state) == []     # unknown != unchanged


def test_full_stall_fires_on_three_identical_live_days(tmp_path):
    hroot = tmp_path / "health"
    state = WatcherState(root=str(hroot))
    live = {"registry_rows": 3, "intake_admitted": 0, "intake_halted": 5,
            "parity_rows": 6, "t2_states": {"HOLDING_AT_T1": 2},
            "t1_n_toward_30_floor": [1, 0]}
    for d in ("2026-09-05", "2026-09-06", "2026-09-07"):
        record_funnel_day(dict(live), d, state, root=str(hroot))
    assert len(stalled_stations(state)) == STALL_DAYS


def test_backfill_seeds_from_real_tester_ledger_and_is_idempotent(tmp_path):
    lp = [{"cycle_on": "2026-09-0%d" % d,
           "intake": {"admitted": [], "halted": ["S1: parked"]}}
          for d in range(1, 5)]
    _w(tmp_path, "data/tester/loop_progress.jsonl", lp, jsonl=True)
    n1 = backfill_funnel_history(root=str(tmp_path),
                                 health_root=str(tmp_path / "health"))
    assert n1 == 4
    n2 = backfill_funnel_history(root=str(tmp_path),
                                 health_root=str(tmp_path / "health"))
    assert n2 == 0


def test_snapshot_parses_the_n_floor_from_real_t2_wording(tmp_path):
    _w(tmp_path, "data/tester/t2_status.json", {"status": {
        "S1": {"state": "HOLDING_AT_T1",
               "why": "holding at T1: d_ci_gate; n=7 below the 30 floor "
                      "(T-R3)"}}})
    snap = funnel_snapshot(root=str(tmp_path))
    assert snap["t1_n_toward_30_floor"] == [7]
