"""R-HC-VIS fix 3 (2026-09-17): creation-funnel throughput measured once
and surfaced three ways — the nightly PRODUCTIVE probe (Q26.P1), the
watcher's creation-starving rule, and L.loops.recs.

Break-test axes: lie (a pass inside the window must silence; IDLE must
WAIT not fire), die (dead ledgers => absent, named, never zero), drift
(the statement names the gate, not just the count).
"""

from __future__ import annotations

import json
import os

from adaptive_apex.health.creation_funnel import (
    FLOWING, IDLE, STARVE_JUDGED_FLOOR, STARVE_WINDOW_DAYS, STARVING,
    measure_creation_funnel)
from adaptive_apex.health.monitors import (
    AMBER, GREEN, SKIPPED, MonitorContext, build_registry)
from adaptive_apex.health.watcher import (
    creation_starving, funnel_snapshot, run_cycle)
from adaptive_apex.reporting import l_emitter

TODAY = "2026-09-17"
NOW = 1.7896e9   # 2026-09-17 in epoch seconds (local), for the emitter


def _w(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _judged(sid, day, state, doors=None):
    return {"batch_id": f"BG-{sid}", "strategy_id": sid, "family": "f",
            "instrument": "X-USD.CC", "interval": "1h",
            "run_on": f"{day} 01:00", "g1_state": state,
            "g1_doors": doors or {}}


def _cells(n_toll, n_other):
    rows = [{"cell": f"X|f|@1h|{TODAY} 09:{i:02d}",
             "outcome": "toll gate: -0.1bps/trip < 1.0x cost 160bps"}
            for i in range(n_toll)]
    rows += [{"cell": f"Y|f|@1h|{TODAY} 10:{i:02d}",
              "outcome": "judged: FAILED"} for i in range(n_other)]
    return rows


def _starving_estate(root):
    _w(root, "data/loop_state/bg_passes.jsonl",
       [_judged("S-1", "2026-09-01", "PASSED")])       # 16 days ago
    fails = [_judged(f"S-F{i}", "2026-09-15", "FAILED",
                     {"cost_speed_limit": "FAILED",
                      "sample_sufficiency": "FAILED",
                      "regime_lag": "PASSED"})
             for i in range(STARVE_JUDGED_FLOOR + 5)]
    _w(root, "data/loop_state/bg_failures.jsonl", fails)
    _w(root, "data/loop_state/bg_progress.jsonl", _cells(78, 22))


# ---------------------------------------------------------------------------
# The measurement.
# ---------------------------------------------------------------------------

def test_starving_names_the_gate_and_the_doors(tmp_path):
    _starving_estate(tmp_path)
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["state"] == STARVING
    assert m["passes_in_window"] == 0
    assert m["judged_in_window"] == STARVE_JUDGED_FLOOR + 5
    assert m["last_pass_on"] == "2026-09-01" and m["days_since_last_pass"] == 16
    assert m["failing_doors"][0] == ("cost_speed_limit", STARVE_JUDGED_FLOOR + 5)
    assert abs(m["toll_gate_share"] - 0.78) < 1e-9
    s = m["statement"]
    assert "STARVING" in s and "toll gate killed 78%" in s
    assert "cost_speed_limit" in s and len(s) >= 12


def test_a_pass_inside_the_window_is_flowing(tmp_path):
    _starving_estate(tmp_path)
    _w(tmp_path, "data/loop_state/bg_passes.jsonl",
       [_judged("S-1", "2026-09-01", "PASSED"),
        _judged("S-2", "2026-09-14", "PASSED")])       # 3 days ago
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["state"] == FLOWING and m["passes_in_window"] == 1


def test_below_the_judged_floor_is_idle_not_starving(tmp_path):
    _w(tmp_path, "data/loop_state/bg_passes.jsonl", [])
    _w(tmp_path, "data/loop_state/bg_failures.jsonl",
       [_judged(f"S-F{i}", TODAY, "FAILED") for i in range(3)])
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["state"] == IDLE
    assert "not starving, not running" in m["statement"]


def test_a_dead_ledger_reads_absent_never_zero(tmp_path):
    _w(tmp_path, "data/loop_state/bg_failures.jsonl",
       [_judged(f"S-F{i}", TODAY, "FAILED") for i in range(30)])
    # passes ledger absent: a "0 passes" here would be fabricated.
    assert measure_creation_funnel(str(tmp_path), TODAY) is None


def test_the_window_is_the_loops_own_history():
    # R1: 7 days, derived from the longest pass-to-pass gap on record (8d).
    assert STARVE_WINDOW_DAYS == 7


# ---------------------------------------------------------------------------
# Surface 1 — the nightly probe Q26.P1.
# ---------------------------------------------------------------------------

def _ctx(root):
    return MonitorContext(run_on=TODAY, now=NOW, root=str(root),
                          health_root=str(root / "health"))


def test_probe_is_amber_on_starving_and_names_the_cause(tmp_path):
    _starving_estate(tmp_path)
    res = build_registry()["Q26.P1"](_ctx(tmp_path))
    assert res.outcome == AMBER
    assert "STARVING" in res.detail and "cost_speed_limit" in res.detail
    assert "judged=" in res.inputs_note


def test_probe_waits_with_its_input_named_when_ledgers_are_absent(tmp_path):
    res = build_registry()["Q26.P1"](_ctx(tmp_path))
    assert res.outcome == SKIPPED
    assert "waiting on" in res.detail and "bg_passes" in res.detail


def test_probe_charts_the_rate_when_flowing(tmp_path):
    _starving_estate(tmp_path)
    _w(tmp_path, "data/loop_state/bg_passes.jsonl",
       [_judged("S-2", "2026-09-14", "PASSED")])
    res = build_registry()["Q26.P1"](_ctx(tmp_path))
    # First point: limits unmeasured => SKIPPED, but the statement rides.
    assert res.outcome in (SKIPPED, GREEN)
    assert "creation_pass_rate_14d" in res.detail and "FLOWING" in res.detail


# ---------------------------------------------------------------------------
# Surface 2 — the watcher rule.
# ---------------------------------------------------------------------------

def _base(root):
    _w(root, "data/kill_switch.json", [])   # overwritten below as JSON
    p = os.path.join(str(root), "data/kill_switch.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"enabled": True}, fh)
    p = os.path.join(str(root), "data/compliance/authority_signoff.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"authority": "Hussain", "signed_on": "2026-08-31"}, fh)


def test_watcher_fires_creation_starving_once_a_day_with_the_cause(tmp_path):
    _base(tmp_path)
    _starving_estate(tmp_path)
    snap = funnel_snapshot(str(tmp_path))
    assert creation_starving(snap)["state"] == STARVING
    receipts, _ = run_cycle(TODAY, now=NOW, root=str(tmp_path),
                            health_root=str(tmp_path / "health"))
    fired = [r for r in receipts if r.question_id == "WATCH.funnel_creation"]
    assert len(fired) == 1
    r = fired[0]
    assert r.outcome == "AMBER" and r.checker == "ALIVE"
    assert r.component_no == 26
    assert "CREATION STARVING" in r.detail and "toll gate" in r.detail
    assert "operator's call" in r.detail
    # Dedupe: the same day does not alarm twice.
    again, _ = run_cycle(TODAY, now=NOW, root=str(tmp_path),
                         health_root=str(tmp_path / "health"))
    assert not any(x.question_id == "WATCH.funnel_creation" for x in again)


def test_watcher_is_silent_when_flowing_or_idle(tmp_path):
    _base(tmp_path)
    _starving_estate(tmp_path)
    _w(tmp_path, "data/loop_state/bg_passes.jsonl",
       [_judged("S-2", "2026-09-14", "PASSED")])
    receipts, _ = run_cycle(TODAY, now=NOW, root=str(tmp_path),
                            health_root=str(tmp_path / "health"))
    assert not any(r.question_id == "WATCH.funnel_creation" for r in receipts)
    assert creation_starving(funnel_snapshot(str(tmp_path))) is None
    assert creation_starving({}) is None


# ---------------------------------------------------------------------------
# Surface 3 — the emitter's loops key (what the strat page renders).
# ---------------------------------------------------------------------------

def test_emitter_loops_recs_carry_the_finding_with_a_dottable_string(tmp_path):
    _starving_estate(tmp_path)
    loops = l_emitter._loops(str(tmp_path), NOW)
    assert loops["recs"] and loops["recs"][0][0] == "Creation funnel: STARVING"
    detail = loops["recs"][0][1]
    assert len(detail) >= 12 and "toll gate killed 78%" in detail
    assert "7d window: 0 passes" in loops["line"]


def test_emitter_loops_says_absent_when_the_ledgers_are_dead(tmp_path):
    loops = l_emitter._loops(str(tmp_path), NOW)
    assert loops["recs"][0][0] == "Creation funnel"
    assert "store absent" in loops["recs"][0][1]
