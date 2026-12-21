"""F53 hand #7 (session A1): the Stage-1 exit scorer's date, integrity and domain defects, and the PROVISIONAL
builds of research/R-F53-7-stage1-asks.md (R-CL1123-1, R-CL1182-1, R-CL1219-1, R-CL1227-1).

Each RED plant reproduces a register row on the code before this build; each GREEN twin runs the same path
on a healthy input and must stay as it was.
"""
from __future__ import annotations

import json
import math
import os
from datetime import date, timedelta

import pytest

from adaptive_apex.health import milestone_score as M
from adaptive_apex.health import s42_instruments as S


def _reading(state="MET", as_of="2026-12-20", mode="PAPER"):
    return M.Reading("m one", state, "MET" if state == "MET" else "FAILED", mode, as_of, ("x",), "crit", "d")


def _contract(root, versions):
    p = os.path.join(root, M.CONTRACT_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(versions, fh)


def _version(v, day, line_id="M1"):
    return {"version": v, "version_date": day, "ratified_by": "Hussain", "provisional": False,
            "lines": [{"line_id": line_id, "scope": "stage", "done_measures": ["m one"]}]}


def _window(lower=0.002, n=63):
    ser = [((date(2026, 11, 17) + timedelta(days=i)).isoformat(), lower + (0.001 if i % 2 else -0.001), 0.0)
           for i in range(n)]
    return S.windows(ser)[0]


_COST = S.Cost("2026-11-16", 100.0, 0.0, "GBP 100, ledger note 513b23c6")


# --- CL-1221: a record dated after run_on, or an undated MET, is not current evidence ----------------------

def test_cl1221_plant_a_met_dated_after_run_on_is_not_current():
    r = M._stale(_reading(as_of="2026-12-25"), "2026-12-21")
    assert r.state == M.UNMEASURED and r.reason == "POSTDATES_RUN"


def test_cl1221_plant_an_undated_met_is_not_current():
    r = M._stale(_reading(as_of=None), "2026-12-21")
    assert r.state == M.UNMEASURED


def test_cl1221_twin_a_dated_met_inside_shelf_life_stays_met():
    assert M._stale(_reading(as_of="2026-12-20"), "2026-12-21").state == M.MET


# --- CL-1277: one unparsable as_of is that reading's problem, never the whole receipt's ---------------------

def test_cl1277_plant_an_unparsable_as_of_reads_unmeasured_not_error(tmp_path):
    _contract(str(tmp_path), [_version(5, "2026-09-11")])
    ms = M.score(str(tmp_path), "2026-12-21", readers={"m one": lambda root, run_on, m: _reading(as_of="None")})
    assert ms.readings[0].state == M.UNMEASURED
    assert any("as_of" in i for i in ms.integrity)


def test_cl1277_twin_a_dated_reading_scores_unchanged(tmp_path):
    _contract(str(tmp_path), [_version(5, "2026-09-11")])
    ms = M.score(str(tmp_path), "2026-12-21", readers={"m one": lambda root, run_on, m: _reading()})
    assert ms.readings[0].state == M.MET and ms.integrity == ()


# --- CL-1275: a torn store row is named, never dropped without a word --------------------------------------

def test_cl1275_plant_a_torn_row_is_an_integrity_finding(tmp_path):
    store = tmp_path / "store.jsonl"
    store.write_text('{"a": 1}\n{"a": 2\n{"a": 3}\n', encoding="utf-8")
    _contract(str(tmp_path), [_version(5, "2026-09-11")])

    def reader(root, run_on, m):
        assert len(M._jsonl(str(store))) == 2
        return _reading()
    ms = M.score(str(tmp_path), "2026-12-21", readers={"m one": reader})
    assert any("unparsable" in i and "store.jsonl" in i for i in ms.integrity)


def test_cl1275_twin_a_clean_store_adds_no_finding(tmp_path):
    store = tmp_path / "store.jsonl"
    store.write_text('{"a": 1}\n{"a": 3}\n', encoding="utf-8")
    _contract(str(tmp_path), [_version(5, "2026-09-11")])
    ms = M.score(str(tmp_path), "2026-12-21",
                 readers={"m one": lambda root, run_on, m: (M._jsonl(str(store)), _reading())[1]})
    assert ms.integrity == ()


# --- CL-1276: a past run_on is scored against the contract in force then ----------------------------------

def test_cl1276_plant_a_past_run_on_reads_the_contract_ratified_by_then():
    versions = [_version(1, "2026-09-01", "M1"), _version(2, "2026-10-01", "M2")]
    v, line = M.current_milestone(versions, "2026-09-15")
    assert v == 1 and line["line_id"] == "M1"


def test_cl1276_twin_today_reads_the_newest():
    versions = [_version(1, "2026-09-01", "M1"), _version(2, "2026-10-01", "M2")]
    assert M.current_milestone(versions, "2026-12-21")[0] == 2


# --- CL-1220: the exit verdict reads the scorer's own integrity --------------------------------------------

def test_cl1220_plant_complete_is_refused_while_integrity_is_not_empty():
    ms = M.MilestoneScore("2026-12-21", "M1", 5, (_reading(),), ("no reader for measure 'x'",))
    assert ms.exit_evidence_complete is False


def test_cl1220_twin_complete_when_sound():
    assert M.MilestoneScore("2026-12-21", "M1", 5, (_reading(),), ()).exit_evidence_complete is True


# --- CL-1174: an unusable equity reads UNMEASURED -------------------------------------------------------

@pytest.mark.parametrize("bad", [math.inf, math.nan, -5.0])
def test_cl1174_plant_a_non_finite_or_negative_equity_is_unmeasured(bad):
    assert S.continuation(_window(), equity_gbp=bad, cost=_COST).state == S.UNMEASURED


def test_cl1174_twin_a_finite_equity_still_reads():
    assert S.continuation(_window(), equity_gbp=1e6, cost=_COST).state == S.MET


# --- CL-1160: 63 returns over 62 date intervals ----------------------------------------------------------

def test_cl1160_plant_periods_per_month_is_one_a_day_on_a_daily_window():
    w = _window()
    assert w.n / w.months == pytest.approx(30.4375)


# --- CL-1126: an unmeasured venue book is not dropped from the sum -----------------------------------------

def test_cl1126_plant_an_unmeasured_venue_makes_the_equity_unmeasured():
    doc = {"framework": {"book": {"kraken": {"reading": {"equity_gbp": 500.0}}, "ibkr": {"reading": {}}}}}
    eq, why = M._venue_equity(doc)
    assert eq is None and "ibkr" in why


def test_cl1126_twin_every_venue_measured_sums():
    doc = {"framework": {"book": {"kraken": {"reading": {"equity_gbp": 500.0}},
                                  "ibkr": {"reading": {"equity_gbp": 250.0}}}}}
    assert M._venue_equity(doc)[0] == 750.0


# --- R-CL1182-1 (PROVISIONAL): paper pounds at T-R8's rate, read from its owner -----------------------------

def test_rcl1182_plant_paper_excess_is_priced_at_the_t_r8_rate():
    from adaptive_apex.testing.t1_paper import PAPER_WEIGHT
    w = _window()
    c = S.continuation(w, equity_gbp=10000.0, cost=_COST)
    assert c.improvement_low_gbp == pytest.approx(w.lower * w.n / w.months * 10000.0 * PAPER_WEIGHT)


# --- R-CL1219-1 (PROVISIONAL): the reading says what the cost leaves out ----------------------------------

def test_rcl1219_plant_the_cost_line_names_what_it_excludes():
    assert "agent compute not included" in S.continuation(_window(), equity_gbp=1e6, cost=_COST).detail


# --- R-CL1227-1 / CL-1124 (PROVISIONAL): an ask carries its recording day; a back-dated one needs a witness ---

def test_rcl1227_plant_a_back_dated_ask_without_a_witness_is_refused(tmp_path):
    with pytest.raises(ValueError):
        S.record_ask(str(tmp_path), item="CL-1", klass="rulings", asked_on="2026-12-01",
                     recorded_on="2026-12-21", by="amos-assistant")


def test_rcl1227_twin_a_contemporaneous_ask_and_a_witnessed_one_are_recorded(tmp_path):
    S.record_ask(str(tmp_path), item="CL-1", klass="rulings", asked_on="2026-12-21",
                 recorded_on="2026-12-21", by="amos-assistant")
    row = S.record_ask(str(tmp_path), item="CL-2", klass="rulings", asked_on="2026-12-01",
                       recorded_on="2026-12-21", by="amos-assistant", witness="698c4bc7")
    assert row["recorded_on"] == "2026-12-21" and row["witness"] == "698c4bc7"
    assert S.read_asks(str(tmp_path), "2026-12-21") == {"CL-1": "2026-12-21", "CL-2": "2026-12-01"}


def test_rcl1227_a_legacy_row_without_recorded_on_does_not_time_a_decision(tmp_path):
    p = tmp_path / S.ASKS_REL
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"item": "CL-9", "class": "rulings", "asked_on": "2026-12-01", "by": "x"}) + "\n",
                 encoding="utf-8")
    assert S.read_asks(str(tmp_path), "2026-12-21") == {}


# --- R-CL1123-1 (PROVISIONAL): measure 4 says why it cannot be met --------------------------------------

def test_rcl1123_plant_a_passing_gate_names_the_detector_finding(tmp_path):
    p = tmp_path / "artifacts" / "gate" / "m14_gate_run_2026-12-18.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"gate": {"passed": True}}), encoding="utf-8")
    r = M.read_stage1_gate(str(tmp_path), "2026-12-21", "m4")
    assert r.state == M.UNMEASURED and "NOT SATISFIABLE" in r.detail
