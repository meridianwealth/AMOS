"""C10 (charter build order, 2026-09-20; B-014's residual): the crew page's
activity from the crews' own ledgers - every stamp a row's own field, the
window ending at the store's newest day (never today), an absent store
listed and never drawn, the drill and the incident read from the harness
ledger's own receipts, the boundaries derived from store dates."""

import datetime as dt
import json
import os

from adaptive_apex.reporting import crew_activity as ca
from adaptive_apex.reporting import l_emitter as e


def _w(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if rel.endswith(".jsonl"):
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        elif rel.endswith(".log"):
            fh.write("\n".join(rows) + "\n")
        else:
            json.dump(rows, fh)


def test_activity_window_ends_at_the_stores_newest_day_never_today():
    rows = [{"recorded_on": "2025-01-0%d" % d} for d in (1, 1, 3, 5, 5, 5)]
    a = ca.activity(rows, "recorded_on", "x")
    assert a["newest"] == "2025-01-05" and a["days"][-1] == "2025-01-05"
    assert len(a["days"]) == ca.WINDOW_DAYS and a["counts"][-1] == 3
    assert a["counts"][a["days"].index("2025-01-01")] == 2
    assert a["counts"][a["days"].index("2025-01-02")] == 0
    assert dt.date.today().isoformat() not in a["days"]
    assert ca.activity([{"recorded_on": ""}, {}], "recorded_on", "x") is None
    a2 = ca.activity(rows + [{"recorded_on": "not a date"}], "recorded_on", "x")
    assert a2["undated"] == 1 and sum(a2["counts"]) == 6


def test_log_collapses_the_ledgers_own_repetition_with_a_count():
    log = [["d", "same", "s"], ["d", "same", "s"], ["d", "other", "s"], ["d", "same", "s"]]
    out = ca.collapse(log)
    assert [r[3] for r in out] == [2, 1, 1] and out[0][1] == "same"


def test_absent_stores_are_listed_never_drawn():
    lo = ca.look_parts(None, None, None)
    assert lo["stats"] == [] and lo["log"] == [] and lo["activity"] is None
    assert len(lo["absent"]) == 3
    ma = ca.make_parts(None)
    assert ma["absent"] and ma["activity"] is None
    assert ca.drill(None) is None and ca.quarantine(None) is None
    assert ca.incident(None, None)["alarms"] is None


def test_drill_and_incident_are_the_newest_receipts_in_ledger_order():
    led = [
        {"question_id": "Q17.C1.drill", "run_on": "2026-09-18", "outcome": "RED",
         "detail": "one plant missed"},
        {"question_id": "WATCH.funnel_stall", "run_on": "2026-09-11", "outcome": "AMBER",
         "detail": "stalled"},
        {"question_id": "WATCH.pulse", "run_on": "2026-09-19", "outcome": "GREEN",
         "detail": "fine"},
        {"question_id": "Q17.C1.drill", "run_on": "2026-09-19", "outcome": "GREEN",
         "detail": "all planted defects caught and attributed"},
    ]
    d = ca.drill(led)
    assert d["on"] == "2026-09-19" and d["outcome"] == "GREEN" and d["count"] == 2
    assert "41" not in json.dumps(d)          # no timing exists; none is printed
    i = ca.incident(led, ["2026-09-16T14:54:39 loop_tester: STARTED headless"])
    assert i["last"].startswith("2026-09-11 · AMBER WATCH.funnel_stall") and i["alarms"] == 1
    assert i["last_start"].startswith("2026-09-16T14:54:39")
    assert ca.incident([led[2]], [])["last"] == "none on record"


def test_boundaries_derive_from_store_dates_by_the_ruled_rules():
    b = ca.boundaries({"run_on": "2026-09-20"},
                      [{"kind": "plan", "run_on": "2026-09-19"}, {"kind": "other", "run_on": "2027-01-01"}])
    assert b[0][:3] == ["HE", "heavy suites for every checker (weekly boundary)", "2026-09-27"]
    assert b[1][:3] == ["MA", "tier split re-ruled from survival (phase boundary)", "2026-10-01"]
    assert ca.next_sunday_after("2026-09-27") == "2026-10-04"     # a Sunday moves to the next
    assert ca.next_phase_start_after("2026-11-05") == "2027-01-01"
    assert ca.boundaries(None, None) == []


def test_quarantine_reads_the_ladder_and_names_only_quarantined_suites():
    ladder = {"a.suite": {"rung": "AMBER_ONLY", "false_alarms": 1, "quarantine_note": None},
              "b.suite": {"rung": "QUARANTINED", "false_alarms": 2,
                          "quarantine_note": "2026-09-01: 2 consecutive false alarms"},
              "_meta": "ignored"}
    q = ca.quarantine(ladder)
    assert q["suites"] == 2 and q["quarantined"] == ["b.suite"] and q["false_alarms"] == 3


def test_project_reads_every_crew_from_its_own_stores(tmp_path):
    root = str(tmp_path)
    _w(root, ca.FABRIC, [{"event": "LOOK", "recorded_on": "2026-09-19", "occurred_at": "2026-09-19",
                          "findings": "X"}] * 3
       + [{"event": "FOCUS_DECISION", "recorded_on": "2026-09-20", "findings": "Y"}])
    _w(root, ca.PROSPECT_PROGRESS, [{"cycle_on": "2026-09-20", "presence_records": 7}])
    _w(root, ca.TARGETING, {"row_count": 5, "generated_on": "2026-09-20"})
    _w(root, ca.BG_FAILURES, [{"run_on": "2026-09-20 11:00", "strategy_id": "S1", "family": "f",
                               "instrument": "i", "interval": "1d", "g1_state": "FAILED",
                               "g1_doors": {"a": "FAILED", "b": "PASSED"}, "final_pass": False}])
    _w(root, ca.BG_PASSES, [{"run_on": "2026-09-19", "strategy_id": "S0", "g1_state": "PASSED",
                             "g1_doors": {}, "final_pass": True}])
    _w(root, ca.TESTER_PROGRESS, [{"cycle_on": "2026-09-20", "intake": {"admitted": ["s"]},
                                   "t0_rc": 0, "t1_rc": 0, "t2_rc": 0}] * 2)
    _w(root, ca.T2_STATUS, {"as_of": "2026-09-20", "status": {"S": {"state": "REFUSED"}}})
    _w(root, ca.ASSURANCE_REPORT, {"run_on": "2026-09-20", "receipts_graded": 9,
                                   "checker_words": {"ALIVE": "fine", "CORRECT": "failing"}})
    _w(root, ca.HARNESS_LEDGER, [{"question_id": "Q17.C1.drill", "run_on": "2026-09-20",
                                  "outcome": "GREEN", "detail": "caught", "checker": "CORRECT",
                                  "component_label": "Data gate"}])
    _w(root, ca.WORK_ORDERS, [{"status": "OPEN"}, {"status": "CLOSED"}])
    o = ca.project(root)
    assert o["absent"] == [] and set(o["crews"]) == {"LO", "MA", "PR", "HE"} and o["on"] == "2026-09-20"
    lo, ma, pr, he = (o["crews"][k] for k in ("LO", "MA", "PR", "HE"))
    assert lo["stats"][0][:2] == ["0", "looks recorded 2026-09-20"] and lo["stats"][1][0] == "5"
    assert lo["activity"]["counts"][-2:] == [3, 1]
    assert ma["stats"][0][0] == "1" and ma["stats"][2][0] == "a ×1" and ma["log"][0][0] == "2026-09-20 11:00"
    assert pr["stats"][1][0] == "2" and pr["log"][0][3] == 2 and "REFUSED 1" in pr["stats"][2][0]
    assert he["stats"][1][0] == "1 · 0 · 1" and he["stats"][2][0] == "1"
    assert o["drill"]["outcome"] == "GREEN" and o["incident"]["last"] == "none on record"
    assert o["quarantine"] is None and o["boundaries"][0][2] == "2026-09-27"
    for c in o["crews"].values():
        for s in c["stats"]:
            assert s[2].startswith("data/")


def test_project_with_nothing_under_the_root_is_a_stated_absence(tmp_path):
    o = ca.project(str(tmp_path))
    assert o["crews"] == {} and sorted(o["absent"]) == ["HE", "LO", "MA", "PR"]
    assert o["note"].startswith("absent")


def test_emitter_declares_the_key_and_its_sources():
    assert "crewActivity" in e.SLICE
    assert set(e.SECTION_SOURCES["crewActivity"]) >= {ca.FABRIC, ca.HARNESS_LEDGER,
                                                      ca.TESTER_PROGRESS, ca.BG_FAILURES}
