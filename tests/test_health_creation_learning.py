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
    _pool(tmp_path, [_reg(i) for i in range(10)])       # 10x same spec
    receipts, stats = analyze_creation_learning("2026-09-07",
                                                root=str(tmp_path))
    forgets = [r for r in receipts
               if "forgets" in r.question_id][0]
    assert forgets.outcome == "RED"
    assert stats["redundant_reasks"] == 9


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
