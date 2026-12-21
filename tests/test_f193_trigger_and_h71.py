"""F193 hand 4 (CL-1139, CL-1210): R-F08-2's re-open trigger read nightly, and H71 run over the stores.

Plants (RED on the code before the build: the readers did not exist) and their healthy twins on the
same path. research/R-F193-CL1139-CL1210-trigger-and-h71.md; four steps in
research/R-CL1139-1-R-CL1210-1-four-steps.md.
"""
import json

from adaptive_apex.health import decision_quality as DQ
from adaptive_apex.research import cross_rule_door as CRD


def _rows(pre, gate, record=0, new_family_gate=None):
    rows = []
    for i, (fam, n, k) in enumerate(pre):
        rows += [{"family": fam, "instrument": f"P{j}", "kc4_pass": j < k} for j in range(n)]
    for fam, n, k in gate:
        rows += [{"family": fam, "instrument": f"G{j}", "kc4_pass": j < k,
                  "kc4_cross_rule": {"policy": "GATE", "state": "FAILED"}} for j in range(n)]
    rows += [{"family": "a", "instrument": "R", "kc4_pass": True,
              "kc4_cross_rule": {"policy": "RECORD"}} for _ in range(record)]
    return rows


def test_plant_reopen_met_on_gate_rows_while_cumulative_is_not():
    # 0.18 before the GATE over many rows; 0.30 on the GATE's rows: the condition is MET.
    rows = _rows(pre=[("a", 5000, 900)], gate=[("a", 1000, 300)])
    r = CRD.reopen_reading(rows)
    assert r["deciding"]["met"] is True
    assert r["cumulative"]["reopens"] is False          # the reading the code had would never fire
    assert "cumulative" in r["agree"].split("differ")[0] or "cumulative" in r["agree"]


def test_twin_not_met_when_gate_rows_stay_low():
    rows = _rows(pre=[("a", 5000, 900)], gate=[("a", 1000, 180)])
    assert CRD.reopen_reading(rows)["deciding"]["met"] is False


def test_plant_record_policy_rows_are_never_the_gates():
    rows = _rows(pre=[("a", 100, 18)], gate=[("a", 100, 18)], record=500)
    r = CRD.reopen_reading(rows)
    assert r["deciding"]["rows"] == 100 and r["deciding"]["met"] is False


def test_plant_composition_rise_is_named():
    rows = _rows(pre=[("a", 3000, 540)], gate=[("a", 600, 108), ("new", 400, 200)])
    r = CRD.reopen_reading(rows)
    assert r["deciding"]["met"] is True and r["standardised"] < CRD.REOPEN_OWN_GRID_PASS_RATE
    assert "carried by the GATE era's family mix" in r["agree"]


def _refusal(door=None, **kw):
    doors = {d: "PASSED" for d in DQ.G1_ORDER}
    if door:
        doors[door] = "FAILED"
    r = {"final_pass": False, "g1_state": "FAILED" if door else "PASSED", "g1_doors": doors,
         "g1_door_values": {}, "kc4_pass": True}
    r.update(kw)
    return r


def test_refusal_classes_by_first_door():
    assert DQ.refusal_class(_refusal("kc1_risk_gate"))[0] == "risk_limited"
    inf = _refusal("sample_sufficiency", g1_door_values={"sample_sufficiency": {"threshold": None, "value": 9}})
    fin = _refusal("sample_sufficiency", g1_door_values={"sample_sufficiency": {"threshold": 900.0, "value": 9}})
    assert DQ.refusal_class(inf)[0] == "edge_insufficient_after_costs"
    assert DQ.refusal_class(fin)[0] == "unobservable"
    assert DQ.refusal_class(_refusal(kc4_pass=False))[0] == "correctly_rejected"
    cls, door, _ = DQ.refusal_class(_refusal("a_new_door"))
    assert cls is None and door == "a_new_door"


def _tel(sid, start, score, se):
    return [{"shape": "period", "strategy_id": sid, "period_end": start, "running_score": score,
             "running_score_basis": {"se": se}}]


def test_plant_luck_is_a_finding():
    # traded with no creation pass of record, outcome GOOD beyond noise: luck, still a finding
    c = DQ.census([], _tel("S-1", "2026-10-01", 3.0, 1.0))
    assert c["findings"] == ["S-1"]
    assert c["decisions"][0]["quadrant"] == "WRONG_DECISION_GOOD_OUTCOME"


def test_twin_noise_is_not_luck():
    c = DQ.census([], _tel("S-1", "2026-10-01", 1.5, 1.0))
    assert c["findings"] == [] and c["decisions"][0]["quadrant"] is None


def test_plant_hindsight_pass_is_not_correct_under_pit():
    passed_late = {"strategy_id": "S-1", "final_pass": True, "judged_on": "2026-10-05"}
    passed_early = dict(passed_late, judged_on="2026-09-25")
    assert DQ.census([passed_late], _tel("S-1", "2026-10-01", 3.0, 1.0))["findings"] == ["S-1"]
    assert DQ.census([passed_early], _tel("S-1", "2026-10-01", 3.0, 1.0))["findings"] == []


def test_receipts_shadow_and_never_raise(tmp_path):
    from adaptive_apex.health.decision_quality import h71_receipt
    from adaptive_apex.health.f08_reopen import reopen_receipt
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    rows = _rows(pre=[("a", 500, 90)], gate=[("a", 100, 40)])
    (ls / "bg_failures.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert reopen_receipt("2026-12-21", str(tmp_path)).outcome == "AMBER"
    sh = reopen_receipt("2026-12-21", str(tmp_path), shadow=True)
    assert sh.outcome == "SKIPPED" and "would read AMBER" in sh.detail
    tel = tmp_path / "data" / "tester"
    tel.mkdir(parents=True)
    (tel / "telemetry.jsonl").write_text(json.dumps(_tel("S-9", "2026-10-01", 3.0, 1.0)[0]), encoding="utf-8")
    assert h71_receipt("2026-12-21", str(tmp_path)).outcome == "AMBER"
    assert h71_receipt("2026-12-21", str(tmp_path / "nowhere")).outcome == "SKIPPED"
