"""I11 HC-HARMONY-NIGHTLY — the reconciliation and the Make -> Prove joint
run nightly on real counts; a planted desync goes non-green.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.checkers.alive import BASELINE_FLOOR
from adaptive_apex.health.harmony_nightly import (counts, joint_receipts, load_joints,
                                                  measured_deadline, reconcile_receipt)

REPO = Path(__file__).resolve().parents[1]


def _jsonl(p: Path, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _estate(root: Path, *, spawns, registered, halted, t2=None, benchmark=True):
    _jsonl(root / "data/loop_state/bg_passes.jsonl",
           [{"strategy_id": s, "final_pass": True, "run_on": d} for s, d in spawns])
    reg = [{"strategy_id": s, "verified_on": d} for s, d in registered]
    if benchmark:
        reg.append({"strategy_id": "BH-ISUS-001", "verified_on": "2026-09-01"})
    _jsonl(root / "data/tester/registry.jsonl", reg)
    _jsonl(root / "data/tester/loop_progress.jsonl",
           [{"cycle_on": "2026-09-20", "intake": {"halted": [f"{s}: parked" for s in halted],
                                                   "admitted": [], "parked_settled": []}}])
    (root / "data/tester").mkdir(parents=True, exist_ok=True)
    ids = t2 if t2 is not None else [s for s, _ in registered]
    (root / "data/tester/t2_status.json").write_text(
        json.dumps({"status": {s: {"state": "HOLDING_AT_T1"} for s in ids}}), encoding="utf-8")
    (root / "data/health").mkdir(parents=True, exist_ok=True)


def test_every_spawn_accounted_for_reconciles_and_the_benchmark_is_set_aside(tmp_path):
    _estate(tmp_path, spawns=[("A", "2026-09-10"), ("B", "2026-09-11"), ("C", "2026-09-12")],
            registered=[("A", "2026-09-12"), ("B", "2026-09-13")], halted=["C"])
    c = counts(str(tmp_path))
    assert (c["spawns"], c["registry_rows"], c["paper_strategies"], c["rejections"], c["open"]) == (3, 2, 2, 1, [])
    assert c["registry_other"] == ["BH-ISUS-001"]
    r = reconcile_receipt("2026-10-03", str(tmp_path))
    assert r.outcome == "GREEN" and "set aside: ['BH-ISUS-001']" in r.inputs_note


def test_a_spawn_lost_at_the_joint_is_amber_and_named(tmp_path):
    _estate(tmp_path, spawns=[("A", "2026-09-10"), ("B", "2026-09-11"), ("LOST", "2026-09-01")],
            registered=[("A", "2026-09-12"), ("B", "2026-09-13")], halted=[])
    r = reconcile_receipt("2026-10-03", str(tmp_path))
    assert r.outcome == "AMBER" and "LOST" in r.detail and "open at the Make -> Prove joint" in r.detail
    j = [x for x in joint_receipts("2026-10-03", str(tmp_path), str(tmp_path / "data/health"))
         if x.question_id == "SYS.make_to_prove"][0]
    assert "open hand-offs=1 (oldest 32 d)" in j.inputs_note


def test_a_registered_strategy_without_a_paper_row_breaks_the_second_equality(tmp_path):
    _estate(tmp_path, spawns=[("A", "2026-09-10"), ("B", "2026-09-11")],
            registered=[("A", "2026-09-12"), ("B", "2026-09-13")], halted=[], t2=["A"])
    r = reconcile_receipt("2026-10-03", str(tmp_path))
    assert r.outcome == "GREEN"                      # B is registered and not paper: accounted, not lost
    assert "paper=1" in r.inputs_note


def test_the_joint_measures_until_the_floor_then_judges_against_its_own_p95(tmp_path):
    _estate(tmp_path, spawns=[("A", "2026-09-10")], registered=[("A", "2026-09-12")], halted=[])
    hr = str(tmp_path / "data/health")
    rs = joint_receipts("2026-10-03", str(tmp_path), hr)
    mp = [x for x in rs if x.question_id == "SYS.make_to_prove"][0]
    assert mp.outcome == "SKIPPED" and "UNMEASURED" in mp.detail and "observations=1/" in mp.inputs_note
    assert load_joints(hr)["make_to_prove"] == [2.0] and load_joints(hr)["make_to_prove_ids"] == ["A"]
    # the store keeps each admission once
    joint_receipts("2026-10-04", str(tmp_path), hr)
    assert load_joints(hr)["make_to_prove"] == [2.0]
    # at the floor the deadline is the stored p95; a slow hand-off is RED
    assert measured_deadline([1.0] * (BASELINE_FLOOR - 1)) is None
    assert measured_deadline([1.0] * BASELINE_FLOOR + [9.0]) == 1.0
    store = {"make_to_prove": [1.0] * BASELINE_FLOOR, "make_to_prove_ids": [f"X{i}" for i in range(BASELINE_FLOOR)]}
    (tmp_path / "data/health/harmony_joints.json").write_text(json.dumps(store), encoding="utf-8")
    _estate(tmp_path / "b", spawns=[("S", "2026-09-01")], registered=[("S", "2026-09-30")], halted=[])
    (tmp_path / "b/data/health").mkdir(parents=True, exist_ok=True)
    (tmp_path / "b/data/health/harmony_joints.json").write_text(json.dumps(store), encoding="utf-8")
    rs = joint_receipts("2026-10-03", str(tmp_path / "b"), str(tmp_path / "b/data/health"))
    mp = [x for x in rs if x.question_id == "SYS.make_to_prove"][0]
    assert mp.outcome == "RED" and "latency 29.0 > measured deadline 1.0" in mp.detail
    # the three joints with no dated pair are SKIPPED with the record named
    others = [x for x in rs if x.question_id != "SYS.make_to_prove"]
    assert len(others) == 3 and all(x.outcome == "SKIPPED" and "UNMEASURED" in x.detail for x in others)


def test_an_absent_store_is_unmeasured_not_green(tmp_path):
    (tmp_path / "data/health").mkdir(parents=True)
    assert counts(str(tmp_path)) is None
    assert reconcile_receipt("2026-10-03", str(tmp_path)).outcome == "SKIPPED"
    rs = joint_receipts("2026-10-03", str(tmp_path), str(tmp_path / "data/health"))
    assert all(x.outcome == "SKIPPED" for x in rs) and len(rs) == 4


def test_the_nightly_asks_both_questions():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    names = [getattr(n.func, "id", "") for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)]
    assert names.count("reconcile_receipt") == 1 and names.count("joint_receipts") == 1
