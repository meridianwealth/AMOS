"""H32 for the creation loop, measured from logs: the re-ask detector
fires on planted identical specs and stays green on distinct ones; the
exploration detector fires on a re-grinding loop and stays green while
new cells open."""

import json
import os

from adaptive_apex.health.learning_health import analyze_creation_learning


def _pool(root, rows):
    p = os.path.join(str(root), "data/trials/kc4_pool.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _reg(i, fam="ma_cross", cell="SOL-USD.CC 8h", basis="same spec",
         date="2026-09-06"):
    return {"event": "REGISTERED", "trial_id": f"T{i}", "family": fam,
            "instrument_bar_size": cell, "basis": basis, "date": date}


def test_reask_detector_fires_on_planted_identical_specs(tmp_path):
    # I58 / CL-109 (2026-10-06): a FORGOTTEN re-ask is the same question on a
    # LATER day before the floor of new bars could exist. The first form of
    # this plant put ten identical specs on ONE day — the shape of sibling
    # effects sharing a screen, which the old detector wrongly counted
    rows = [_reg(i, date=f"2026-09-0{1 + i}") for i in range(6)]   # 8h, one day apart
    _pool(tmp_path, rows)
    receipts, stats = analyze_creation_learning("2026-09-07",
                                                root=str(tmp_path))
    forgets = [r for r in receipts
               if "forgets" in r.question_id][0]
    assert forgets.outcome == "RED"
    assert stats["redundant_reasks"] == 5          # at most 3 new 8h bars a day, under the 21 floor


def test_same_day_siblings_and_reasks_past_the_floor_are_not_forgetting(tmp_path):
    siblings = [_reg(i, date="2026-09-06") for i in range(10)]                    # one shape, ten effects
    past_floor = [_reg(100, cell="A 1d", basis="b", date="2026-08-01"),
                  _reg(101, cell="A 1d", basis="b", date="2026-09-06")]           # 36 days > 21 daily bars
    _pool(tmp_path, siblings + past_floor)
    receipts, stats = analyze_creation_learning("2026-09-07", root=str(tmp_path))
    forgets = [r for r in receipts if "forgets" in r.question_id][0]
    assert forgets.outcome == "GREEN" and stats["redundant_reasks"] == 0


def test_a_basis_carrying_its_own_date_is_unmeasured_not_counted(tmp_path):
    rows = [_reg(i, basis=f"run of 2026-09-0{1 + i}", date=f"2026-09-0{1 + i}") for i in range(6)]
    _pool(tmp_path, rows)
    receipts, stats = analyze_creation_learning("2026-09-07", root=str(tmp_path))
    forgets = [r for r in receipts if "forgets" in r.question_id][0]
    assert stats["redundant_reasks"] == 0 and stats["reask_unreadable"] == 6
    assert "UNMEASURED" in forgets.detail


def test_distinct_specs_stay_green(tmp_path):
    _pool(tmp_path, [_reg(i, basis=f"spec {i}", cell=f"C{i} 1d")
                     for i in range(10)])
    receipts, stats = analyze_creation_learning("2026-09-07",
                                                root=str(tmp_path))
    forgets = [r for r in receipts if "forgets" in r.question_id][0]
    assert forgets.outcome == "GREEN" and stats["redundant_reasks"] == 0


def test_exploration_freeze_fires_when_no_new_cells_open(tmp_path):
    rows = [_reg(i, basis=f"v{i}", cell="A 1d", date="2026-09-01")
            for i in range(3)]
    rows += [_reg(100 + i, basis=f"w{i}", cell="A 1d",
                  date=f"2026-09-0{d}") for d in (3, 4, 5, 6)
             for i in range(3)]
    _pool(tmp_path, rows)
    receipts, _ = analyze_creation_learning("2026-09-07",
                                            root=str(tmp_path))
    frozen = [r for r in receipts if "not_frozen" in r.question_id][0]
    assert frozen.outcome == "AMBER" and "frozen in practice" in frozen.detail


def test_open_exploration_is_green(tmp_path):
    rows = [_reg(i, basis=f"v{i}", cell=f"C{i} 1d",
                 date=f"2026-09-0{2 + (i % 4)}") for i in range(8)]
    _pool(tmp_path, rows)
    receipts, _ = analyze_creation_learning("2026-09-07",
                                            root=str(tmp_path))
    frozen = [r for r in receipts if "not_frozen" in r.question_id][0]
    assert frozen.outcome == "GREEN"


def _plans(root, rows):
    p = os.path.join(str(root), "data/loop_state/bg_hunt_allocation.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _plan(run_on, tick, split, phase="2026-Q3", focus=("equity@1d",),
          shadow=("forex@1h",), finds=(0, 0), looks=(100, 100)):
    arms = {focus[0]: {"looks": looks[0], "finds": finds[0]},
            shadow[0]: {"looks": looks[1], "finds": finds[1]}}
    return {"kind": "plan", "run_on": run_on, "tick_ordinal": tick,
            "phase": phase, "tier_split": split, "focus": list(focus),
            "shadow": {"slice": 0.1, "arms": list(shadow)}, "arms": arms}


def _q(receipts, q):
    return [r for r in receipts if r.question_id.endswith("." + q)][0]


def test_tier_split_change_inside_a_phase_is_chasing(tmp_path):
    _pool(tmp_path, [_reg(i, basis=f"s{i}", cell=f"C{i} 1d") for i in range(4)])
    _plans(tmp_path, [_plan("2026-09-18", 0, {"KK": .5, "KU": .35, "UU": .15}),
                      _plan("2026-09-19", 1, {"KK": .6, "KU": .25, "UU": .15}),
                      _plan("2026-10-01", 2, {"KK": .5, "KU": .35, "UU": .15},
                            phase="2026-Q4")])          # a boundary change is allowed
    receipts, stats = analyze_creation_learning("2026-09-19", root=str(tmp_path))
    d = _q(receipts, "disciplined")
    assert d.outcome == "RED" and "chasing" in d.detail
    assert stats["tier_split_off_boundary_updates"] == 1


def test_all_five_creation_questions_are_named_and_zero_finds_is_unmeasured(tmp_path):
    _pool(tmp_path, [_reg(i, basis=f"s{i}", cell=f"C{i} 1d") for i in range(4)])
    _plans(tmp_path, [_plan("2026-09-18", 0, {"KK": .5}), _plan("2026-09-19", 1, {"KK": .5})])
    receipts, _ = analyze_creation_learning("2026-09-19", root=str(tmp_path))
    qs = {r.question_id.split(".")[-1] for r in receipts}
    assert qs == {"improving", "disciplined", "not_overfitting", "not_frozen", "forgets_correctly"}
    assert _q(receipts, "disciplined").outcome == "GREEN"
    imp = _q(receipts, "improving")
    assert imp.outcome == "SKIPPED" and "a find on either arm" in imp.detail and "100 looks" in imp.detail
    assert _q(receipts, "not_overfitting").outcome == "SKIPPED" and "waiting on" in _q(receipts, "not_overfitting").detail


def test_focus_beating_its_shadow_slice_is_improving_green(tmp_path):
    """Changed 2026-12-21 (F02 / CL-1140, session A14). This test pinned GREEN for focus > shadow on ONE plan,
    which is the defect: the shadow set is chosen by the same yields, so focus beats it whenever a find exists.
    The focus-vs-shadow figure is now recorded and NOT graded; with no older plan to trend against, the grade is
    UNMEASURED. The grading itself is pinned in tests/test_cl1140_creation_improving_trend.py."""
    _pool(tmp_path, [_reg(i, basis=f"s{i}", cell=f"C{i} 1d") for i in range(4)])
    _plans(tmp_path, [_plan("2026-09-19", 0, {"KK": .5}, finds=(3, 1), looks=(100, 100))])
    receipts, stats = analyze_creation_learning("2026-09-19", root=str(tmp_path))
    imp = _q(receipts, "improving")
    assert imp.outcome == "SKIPPED" and stats["focus_finds"] == 3
    assert "Recorded, not graded" in imp.detail and "circular by construction" in imp.detail
    _plans(tmp_path, [_plan("2026-09-19", 0, {"KK": .5}, finds=(1, 3), looks=(100, 100))])
    receipts, _ = analyze_creation_learning("2026-09-19", root=str(tmp_path))
    assert _q(receipts, "improving").outcome == "SKIPPED"


def test_no_plan_ledger_names_the_two_questions_it_cannot_measure(tmp_path):
    _pool(tmp_path, [_reg(i, basis=f"s{i}", cell=f"C{i} 1d") for i in range(4)])
    receipts, _ = analyze_creation_learning("2026-09-19", root=str(tmp_path))
    for q in ("disciplined", "improving"):
        r = _q(receipts, q)
        assert r.outcome == "SKIPPED" and "bg_hunt_allocation" in r.detail
