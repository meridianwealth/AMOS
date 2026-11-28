"""CL-163 — component 41 ("Promotion judge") reads the judge's OWN record.

Pins: the four lenses never read the T2 gate's file as the judge's verdicts;
each discriminating clause fires on its plant and stays quiet on a world the
real writer produced; the derived constants track their owners; and the one
real cross-record defect of the writer is pinned so its fix is noticed.
"""
from __future__ import annotations

import json
import os
import re

import pytest

from adaptive_apex.health import promotion_judge_check as P
from adaptive_apex.health.monitors import (AMBER, GREEN, RED, SKIPPED,
                                           WIRINGS, MonitorContext,
                                           build_registry)
from adaptive_apex.testing import forward_judge as fj

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ON = "2026-10-09"


def _w(root, rel, rows, mode="w"):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, mode, encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _json(root, rel, obj):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def _v(sid, on=ON, verdict="hold", ch=(), stage="T1", **over):
    r = {"shape": "verdict", "strategy_id": sid, "decided_on": on,
         "stage": stage, "verdict": verdict, "channels_fired": list(ch),
         "reason": "r", "evidence": {"asked": {"t_r7": "x"}},
         "batch_id": f"FJ-{on}",
         "thresholds_in_force": {"judge": fj.JUDGE_VERSION}}
    r.update(over)
    return r


def _real_world(tmp_path, *, late_lesson=False):
    """Two days of the REAL writer; optionally a dial lesson filed between
    the second day's two cycles."""
    _w(tmp_path, P.REGISTRY, [{"strategy_id": s, "instrument": "I",
                               "verified_on": "2026-10-08"}
                              for s in ("S-A", "S-B")])
    _w(tmp_path, "data/loop_state/bg_passes.jsonl",
       [{"strategy_id": "S-A", "f28": {"cost_dial_bps": 10.0}}])
    for on in ("2026-10-08", ON):
        for c in range(2):
            if late_lesson and on == ON and c == 1:
                _w(tmp_path, P.LESSONS, [{
                    "lesson_id": "L1", "kind": "REAL", "strategy_id": "S-A",
                    "date": ON, "cause": "cost crossed"}], "a")
            j = fj.run_cycle(tmp_path, on=on)
            _w(tmp_path, P.PROGRESS, [{"cycle_on": on, "forward_learning": {
                "judge": {"counts": j["counts"]}}}], "a")
    _json(tmp_path, P.T2_STATUS, {"as_of": ON, "status": {
        "S-A": {"state": "HOLDING_AT_T1", "why": "T-R3"},
        "S-B": {"state": "HOLDING_AT_T1", "why": "T-R3"}}})
    return P.load(str(tmp_path))


# ----------------------------------------------------- what is read

def test_component_41_no_longer_reads_the_t2_gate_as_its_record():
    assert WIRINGS[41].artifact == "data/tester/telemetry.jsonl"
    assert WIRINGS[41] != WIRINGS[39]


def test_a_t2_status_alone_is_not_read_as_judge_verdicts(tmp_path):
    """The defect: 15 gate outcomes read as '15 verdicts'. With no verdict
    ledger every lens says so; none reports the gate's rows."""
    _json(tmp_path, P.T2_STATUS, {"as_of": ON, "status": {
        f"S{i}": {"state": "HOLDING_AT_T1", "why": "T-R3"} for i in range(15)}})
    reg = build_registry()
    ctx = MonitorContext(run_on=ON, now=1.8e9, root=str(tmp_path),
                         health_root=str(tmp_path / "health"))
    for lens in ("C1", "A1", "G1", "P1"):
        res = reg[f"Q41.{lens}"](ctx)
        assert res.outcome == SKIPPED, (lens, res)
        assert "15 verdicts" not in res.detail


def test_verdicts_past_the_shared_readers_cap_are_read(tmp_path):
    """The shared `_telemetry` keeps the first 20,000 rows; the verdict rows
    sit in the tail. The check streams the whole store."""
    p = tmp_path / "data" / "tester" / "telemetry.jsonl"
    p.parent.mkdir(parents=True)
    with open(p, "w", encoding="utf-8") as fh:
        for _ in range(20_001):
            fh.write('{"shape": "period"}\n')
        fh.write(json.dumps(_v("S-A")) + "\n")
    assert len(P.load(str(tmp_path)).verdicts) == 1


# ------------------------------------------------- derived constants

def test_t2_states_are_every_state_the_station_can_write():
    src = open(os.path.join(REPO, "scripts", "t2_live_run.py"),
               encoding="utf-8").read()
    # every "state": "X" literal, plus the conditional's other arm
    # ("state": "RETIRED" if st.retired else "DEMOTED")
    lits = set(re.findall(r'"state":\s*"([A-Z0-9_]+)"', src))
    lits |= set(re.findall(r'"state":\s*"[A-Z_]+"\s+if\s+[^\n]+?else\s+'
                           r'"([A-Z0-9_]+)"', src))
    assert lits == set(P.T2_STATES)


def test_verdicts_are_the_writers_verdicts():
    from adaptive_apex.testing.telemetry_store import VERDICTS
    assert set(VERDICTS) == set(P.VERDICTS)


def test_the_judge_version_names_the_forward_judge():
    assert fj.JUDGE_VERSION.startswith(P.FORWARD_JUDGE)


# ------------------------------------------- correct: known answers

def test_the_real_judge_agrees_with_every_construction_case():
    assert P.construction_cases() == []


def test_a_judge_that_needs_two_alarms_fails_the_cases():
    from adaptive_apex.testing import promotion_judge as pj

    def two(**kw):
        kw = dict(kw, dials_crossed=[]) if len(kw["dials_crossed"]) == 1 \
            else kw
        return pj.judge_promotion(**kw)
    f = P.construction_cases(two)
    assert f and all(x.severity == RED for x in f)
    assert any("one crossed dial demotes" in x.text for x in f)


# --------------------------------------------- correct: the trace

@pytest.mark.parametrize("rows,clause", [
    ([_v("S-A", verdict="promote")], "T2"),
    ([_v("S-A", ch=["dial:cost"])], "T5"),
    ([_v("S-A", verdict="retire", ch=["dial:cost"])], "T3"),
    ([_v("S-A", "2026-10-08", verdict="retire", ch=["stopout"]),
      _v("S-A")], "T4"),
    ([_v("S-A"), _v("S-A")], "T6"),
])
def test_each_trace_clause_fires_on_its_plant(rows, clause):
    assert clause in {f.clause for f in P.trace_findings(rows)}


def test_a_held_alarm_on_a_demoted_strategy_is_not_a_finding():
    rows = [_v("S-A", "2026-10-08", verdict="demote", ch=["dial:cost"]),
            _v("S-A", ch=["dial:cost"], stage="T0")]
    assert P.trace_findings(rows) == []


def _sup(prev):
    return {"previous_verdict": prev, "previous_batch_id": "B-1",
            "why": "a later cycle decided differently"}


def test_a_same_day_supersession_is_not_a_second_count():
    # CL-169's writer contract: the later row names what it replaces.
    later = _v("S-A", verdict="demote", ch=["dial:cost"])
    later["supersedes"] = _sup("hold")
    assert "T6" not in {f.clause for f in P.trace_findings([_v("S-A"),
                                                            later])}


def test_a_supersession_naming_the_wrong_previous_verdict_still_counts():
    later = _v("S-A", verdict="demote", ch=["dial:cost"])
    later["supersedes"] = _sup("retire")
    assert "T6" in {f.clause for f in P.trace_findings([_v("S-A"), later])}


def test_a_supersession_repeating_the_same_verdict_still_counts():
    later = _v("S-A")
    later["supersedes"] = _sup("hold")
    assert "T6" in {f.clause for f in P.trace_findings([_v("S-A"), later])}


# --------------------------------------- correct: the records agree

def test_an_act_missing_from_the_ledger_is_x1():
    ev = [{"event": "demote", "strategy_id": "S-A", "on": ON,
           "stage_after": "T0"}]
    f = P.cross_record_findings([_v("S-A")], ev, None)
    assert [x.clause for x in f] == ["X1"]


def test_two_acts_in_one_day_each_match_the_days_chain():
    ev = [{"event": "demote", "strategy_id": "S-A", "on": ON,
           "stage_after": "T0"},
          {"event": "retire", "strategy_id": "S-A", "on": ON,
           "stage_after": "retired"}]
    first = _v("S-A", verdict="demote", ch=["dial:cost"])
    later = _v("S-A", verdict="retire", ch=["stopout"])
    later["supersedes"] = _sup("demote")
    assert P.cross_record_findings([first, later], ev, None) == []


def test_an_act_absent_from_the_whole_chain_is_still_x1():
    ev = [{"event": "retire", "strategy_id": "S-A", "on": ON,
           "stage_after": "retired"}]
    later = _v("S-A", verdict="demote", ch=["dial:cost"])
    later["supersedes"] = _sup("hold")
    f = P.cross_record_findings([_v("S-A"), later], ev, None)
    assert "X1" in {x.clause for x in f}


def test_a_later_row_superseding_the_days_last_act_is_x1():
    """Found by session -1d's F50 gate (plant hold-supersedes, seed 7): an
    evening hold superseding the afternoon demote folds the day to hold."""
    ev = [{"event": "demote", "strategy_id": "S-A", "on": ON,
           "stage_after": "T0"}]
    act = _v("S-A", verdict="demote", ch=["dial:cost"])
    act["supersedes"] = _sup("hold")
    evening = _v("S-A", stage="T0")
    evening["supersedes"] = _sup("demote")
    f = P.cross_record_findings([_v("S-A"), act, evening], ev, None)
    assert [x.clause for x in f] == ["X1"]
    assert "folded day says hold" in f[0].text


def test_a_superseded_demote_that_did_not_act_is_still_x2():
    later = _v("S-A")
    later["supersedes"] = _sup("demote")
    f = P.cross_record_findings(
        [_v("S-A", verdict="demote", ch=["dial:cost"]), later], [], None)
    assert [x.clause for x in f] == ["X2"]


def test_a_decision_that_did_not_act_is_x2():
    f = P.cross_record_findings(
        [_v("S-A", verdict="demote", ch=["dial:cost"])], [], None)
    assert [x.clause for x in f] == ["X2"]


def test_the_station_may_reflect_either_cut_of_the_status_day():
    """Demoted before the day, reinstated in its first cycle: a status of
    HOLDING (saw the reinstatement) and of DEMOTED (did not) are both
    truthful. Found by the gate's healthy worlds."""
    ev = [{"event": "demote", "strategy_id": "S-A", "on": "2026-10-08",
           "stage_after": "T0"},
          {"event": "reinstate", "strategy_id": "S-A", "on": ON,
           "stage_after": "T1"}]
    v = [_v("S-A", "2026-10-08", verdict="demote", ch=["dial:cost"]),
         _v("S-A", stage="T0")]
    for state in ("HOLDING_AT_T1", "DEMOTED"):
        t2 = {"as_of": ON, "status": {"S-A": {"state": state, "why": "x"}}}
        assert P.cross_record_findings(v, ev, t2) == [], state


def test_a_demotion_the_station_never_saw_is_x3():
    ev = [{"event": "demote", "strategy_id": "S-A", "on": "2026-10-08",
           "stage_after": "T0"}]
    v = [_v("S-A", "2026-10-08", verdict="demote", ch=["dial:cost"]),
         _v("S-A", stage="T0")]
    t2 = {"as_of": ON, "status": {"S-A": {"state": "HOLDING_AT_T1",
                                          "why": "x"}}}
    assert [x.clause for x in P.cross_record_findings(v, ev, t2)] == ["X3"]


# ------------------------------------------------ the real writer

def test_a_world_the_real_writer_produced_reads_green(tmp_path):
    rec = _real_world(tmp_path)
    assert P.correct(rec)[0] == GREEN
    assert P.alive(rec, ON)[0] == GREEN
    assert P.grounded(rec)[0] == GREEN


def test_a_demotion_decided_after_the_days_first_cycle_reaches_the_ledger(
        tmp_path):
    """CL-169, FIXED by its owner (F50, session -1d, 2026-10-09). This
    replaces the pin that reproduced the defect (it read RED [X1] on the
    real writer). A dial lesson filed between two hourly cycles of one day
    demotes on the stage record, and the writer now appends a demote row
    that supersedes the day's first-cycle hold; the check reads the
    supersession as one decision and the three records as agreeing."""
    rec = _real_world(tmp_path, late_lesson=True)
    day = [v for v in rec.verdicts
           if v["strategy_id"] == "S-A" and v["decided_on"] == ON]
    assert [v["verdict"] for v in day] == ["hold", "demote"]
    assert day[1]["supersedes"]["previous_verdict"] == "hold"
    assert any(e["event"] == "demote" and e["on"] == ON for e in rec.events)
    out, detail, _ = P.correct(rec)
    assert out == GREEN, detail
    assert "1 supersede an earlier same-day row" in detail


# ----------------------------------------------------------- alive

def test_alive_names_a_vacuous_clause_rather_than_passing_it(tmp_path):
    rec = _real_world(tmp_path)
    out, detail, _ = P.alive(rec, ON)
    assert out == GREEN and "vacuous, not passed" in detail


def test_a_dial_lesson_from_an_earlier_day_must_be_seen(tmp_path):
    rec = _real_world(tmp_path)
    les = {"lesson_id": "LB", "kind": "REAL", "strategy_id": "S-B",
           "date": "2026-10-08", "cause": "cost crossed"}
    v = [dict(r, evidence={"asked": {"t_r7": P._NO_DIAL_SEEN}})
         if r["strategy_id"] == "S-B" and r["decided_on"] == ON else r
         for r in rec.verdicts]
    import dataclasses
    out, detail, _ = P.alive(dataclasses.replace(
        rec, lessons=rec.lessons + [les], verdicts=v), ON)
    assert out == AMBER and "[A5]" in detail


def test_a_same_day_lesson_is_x1s_question_not_a5s(tmp_path):
    rec = _real_world(tmp_path, late_lesson=True)
    out, detail, _ = P.alive(rec, ON)
    assert "[A5]" not in detail


def test_staleness_bound_is_the_writers_daily_contract(tmp_path):
    rec = _real_world(tmp_path)
    assert P.alive(rec, "2026-10-10")[0] == GREEN
    out, detail, _ = P.alive(rec, "2026-10-11")
    assert out == AMBER and "[A3]" in detail


# --------------------------------------------------------- the gate

def test_the_gate_declares_r24_and_conforms():
    import sys
    sys.path.insert(0, os.path.join(REPO, "tools"))
    from r24_conformance import conforms, read_r24
    decl = read_r24(os.path.join(REPO, "scripts",
                                 "mc_cl163_promotion_judge_check.py"))
    assert conforms(decl) == []


def test_the_gate_artifact_is_green_with_every_plant_run():
    with open(os.path.join(REPO, "artifacts",
                           "mc_cl163_promotion_judge_check.json"),
              encoding="utf-8") as fh:
        d = json.load(fh)
    assert d["verdict"] == "GREEN"
    for r in d["runs"]:
        # 21 since 2026-10-09: `lastrow` added after CL-169's writer fix
        assert r["plants_ran"] == r["plants_declared"] == 21
        assert set(r["healthy_false_alarms"].values()) == {0}
        assert r["sameday_green_worlds"] > 0


# ------------------------------------------------------- productive

def test_vindication_is_owed_from_the_first_act_not_from_maturity(tmp_path):
    """The stage pattern: correctly absent while every verdict is a hold;
    OWED (RED) from the first non-hold verdict, because a vindication record
    registered after the outcome is known is reconstruction, not a record."""
    rec = _real_world(tmp_path)
    assert P.productive(rec, root=str(tmp_path))[0] == GREEN
    rec2 = _real_world(tmp_path / "late", late_lesson=True)
    import dataclasses
    acted = dataclasses.replace(rec2, verdicts=rec2.verdicts + [
        _v("S-A", "2026-10-10", verdict="demote", ch=["dial:cost"])])
    out, detail, _ = P.productive(acted, root=str(tmp_path / "late"))
    assert out == RED and "OWED" in detail
