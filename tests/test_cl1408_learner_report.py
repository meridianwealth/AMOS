"""F327 / CL-1408, PROVISIONAL on R-CL1408-1 ("record every learner this
phase, feed none, calibrate the detector"): the fabric learner report.

Plants (RED on HEAD 7fb6fec5: `prospecting/learner_report.py` does not exist,
`page_hinkley_flags` takes no lambda, the index basis claims "SW-UCB form" of
a window that does not exist, and the tick records none of it):
  P-SHIPPED  the forgetting figure stands on a CALIBRATED lambda, never the
             shipped 0.05 that alarms on noise
  P-SUM      breakpoints are alarm INSTANTS (distinct days), not a sum
  P-PROP     a P-R9 proposal is counted apart, never as a not-ready verdict
  P-SHRINK   the ready rate is shrunk toward the pool by a derived strength,
             and not shrunk when the moments identify none
  P-SCREEN   the screening yield is recorded per patch
  P-TIER     the tier grid is recorded once a phase
  P-BASIS    the index basis says no window applies
  P-WIRE     the tick writes the report and keeps the tier grid
Twins: the shipped detector's default is unchanged; the report feeds nothing.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from types import SimpleNamespace

from adaptive_apex.prospecting import learner_report as LR
from adaptive_apex.prospecting.attention_index import PatchEvidence, attention_index
from adaptive_apex.prospecting.change_detector import PH_LAMBDA, page_hinkley_flags
from adaptive_apex.prospecting.fabric_ledger import (LOOK_COST, FabricEntry,
                                                     FabricEvent)

REPO = Path(__file__).resolve().parents[1]
ON = "2026-12-22"


def _sentinel(patch, day, hit, i):
    return FabricEntry(
        entry_id=f"{day}-s-{patch}-{i}", event=FabricEvent.LOOK,
        recorded_on=day, occurred_at=day, patch_id=patch, stage="sentinel",
        cost_vector=dict(LOOK_COST),
        findings=("quality=PASS anomaly=True" if hit else "quality=PASS anomaly=False"))


def _stationary_ledger(patches=12, days=80, members=3, seed=7):
    rng = random.Random(seed)
    out = []
    for p in range(patches):
        q = rng.uniform(0.1, 0.5)
        for d in range(days):
            day = f"2026-{9 + d // 28:02d}-{1 + d % 28:02d}"
            for m in range(members):
                out.append(_sentinel(f"c/p{p}", day, rng.random() < q, m))
    return out


def test_twin_shipped_detector_default_unchanged():
    ys = [0.0, 1.0, 0.0, 1.0, 0.33, 0.66]
    assert page_hinkley_flags(ys) == page_hinkley_flags(ys, lam=PH_LAMBDA)
    assert "a priori, grade E" in page_hinkley_flags(ys)[1]


def test_plant_p_shipped_forgetting_stands_on_a_calibrated_lambda():
    rec = LR.forgetting_record(_stationary_ledger(), seed=1)
    assert rec["lambda"] > PH_LAMBDA
    assert rec["shipped"]["alarm_instants"] > 10 * max(rec["alarm_instants"], 1)
    # no change in this world: the calibrated detector forgets almost nothing
    assert rec["gamma"] > 0.9 and rec["shipped"]["gamma"] < rec["gamma"]
    assert "FED TO NOTHING" in rec["use"]


def test_plant_p_sum_breakpoints_are_instants():
    ys = {"a": {"d1": 0.0, "d2": 1.0}, "b": {"d1": 0.0, "d2": 1.0}}
    # both patches alarm on d2: one instant, not two
    assert LR.alarm_instants(ys, PH_LAMBDA) == {"d2"}


def test_calibration_meets_its_false_alarm_target_and_is_seeded():
    ys = LR.sentinel_yields(_stationary_ledger())
    lam, why = LR.calibrated_lambda(ys, seed=3)
    assert lam in LR.LAMBDA_GRID and "seed 3" in why
    assert LR.calibrated_lambda(ys, seed=3) == (lam, why)


def _handoff(patch, verdict, i):
    return FabricEntry(
        entry_id=f"h-{patch}-{i}", event=FabricEvent.LOOK, recorded_on=ON,
        occurred_at=ON, patch_id=patch, stage="hand_off",
        cost_vector=dict(LOOK_COST), strategy_id=f"s{i}",
        findings=f"gate: {verdict}")


def _proposal(patch, i):
    return FabricEntry(
        entry_id=f"q-{patch}-{i}", event=FabricEvent.ACQUISITION_PROPOSAL,
        recorded_on=ON, occurred_at=ON, patch_id=patch,
        cost_vector={k: 0.0 for k in LOOK_COST}, findings="unfetched")


def test_plant_p_prop_proposals_are_counted_apart():
    e = [_handoff("a/x", "ready", 1), _handoff("a/x", "ready", 2)]
    e += [_proposal("a/x", i) for i in range(50)]
    rec = LR.ready_record(e)["patches"]["a/x"]
    assert (rec["ready"], rec["not_ready"], rec["proposals"]) == (2, 0, 50)
    assert rec["raw"] == 1.0


def test_plant_p_shrink_toward_the_pool_by_a_derived_strength():
    e = []
    for p, (r, n) in {"a/x": (1, 9), "b/y": (9, 1), "c/z": (5, 5),
                      "d/w": (0, 10)}.items():
        e += [_handoff(p, "ready", f"r{i}") for i in range(r)]
        e += [_handoff(p, "not-ready", f"n{i}") for i in range(n)]
    rec = LR.ready_record(e)
    assert rec["prior_strength"] and rec["prior_strength"] > 0
    assert "derived from data" in rec["prior_basis"]
    a = rec["patches"]["a/x"]
    assert a["raw"] < a["shrunk"] < rec["pool"]


def test_twin_no_shrinkage_when_the_moments_identify_none():
    e = []
    for p in ("a/x", "b/y", "c/z"):
        e += [_handoff(p, "ready", f"r{i}") for i in range(5)]
        e += [_handoff(p, "not-ready", f"n{i}") for i in range(5)]
    rec = LR.ready_record(e)
    assert rec["prior_strength"] is None and "not identified" in rec["prior_basis"]
    assert rec["patches"]["a/x"]["shrunk"] == rec["patches"]["a/x"]["raw"]


def test_plant_p_screen_yield_recorded_per_patch():
    nodes = [SimpleNamespace(instrument=i, venue="v", patch_id="a/x")
             for i in ("A", "B", "C")]
    verdicts = {("A", "v"): SimpleNamespace(bucket="approved"),
                ("B", "v"): SimpleNamespace(bucket="rejected")}
    from adaptive_apex.prospecting.screening_gate import APPROVED
    verdicts[("A", "v")] = SimpleNamespace(bucket=APPROVED)
    rec = LR.screening_record(nodes, lambda i, v: verdicts.get((i, v)))
    assert rec["patches"]["a/x"] == {"nodes": 3, "verdicted": 2,
                                     "approved": 1, "yield": 0.5}


def test_plant_p_tier_grid_once_a_phase(tmp_path):
    p = tmp_path / "tg.jsonl"
    g = {"KK": {"a/x": 0.5}}
    assert LR.record_tier_grid(p, phase="P1", on=ON, tick_id="t1", grid=g)
    assert not LR.record_tier_grid(p, phase="P1", on=ON, tick_id="t2", grid=g)
    assert LR.record_tier_grid(p, phase="P2", on=ON, tick_id="t3", grid=g)
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    assert [(r["phase"], r["tick"]) for r in rows] == [("P1", "t1"), ("P2", "t3")]


def test_plant_p_basis_says_no_window():
    iv = attention_index(PatchEvidence(patch_id="a/x", looks=5, finds=1.0,
                                       spend=5.0, trials_in_cluster=0),
                         pool_yield_per_cost=0.2, window_looks=10)
    assert "NO window" in iv.basis and "fed to nothing" in iv.basis


def test_plant_p_wire_the_tick_records_the_learners():
    src = (REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    assert "_LR.build_report(" in src and "record_tier_grid(" in src
    assert 'alloc_out["tier_grid"] = result.tier_grid' in src


def test_twin_the_report_feeds_nothing():
    # the allocator and the index never read the report or its stores
    for rel in ("adaptive_apex/prospecting/focus_allocator.py",
                "adaptive_apex/prospecting/attention_index.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        assert "learner_report" not in src.replace("learner_report.json", "")
