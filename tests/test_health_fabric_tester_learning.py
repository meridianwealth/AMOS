"""H32 for the fabric and tester learners, measured from their own
records — break-tests: each measured question fires on its planted
defect and holds on the clean inverse; unmeasured questions are NAMED."""

import json
import os

from adaptive_apex.health.learning_health import (
    analyze_fabric_learning, analyze_tester_learning)


def _w(root, rel, obj, jsonl=False):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if jsonl:
            for r in obj:
                fh.write(json.dumps(r) + "\n")
        else:
            json.dump(obj, fh)


def _fx(root, rows, cut=None):
    _w(root, "data/prospecting/fabric_ledger.jsonl", rows, jsonl=True)
    if cut is not None:
        _w(root, "data/prospecting/bucket_cut_v1.json", cut)


def _get(receipts, q):
    return [r for r in receipts if r.question_id.endswith(q)][0]


def test_fabric_improving_ambers_when_shadow_beats_the_index(tmp_path):
    rows = ([{"event": "SHADOW_CHALLENGE", "occurred_at": "2026-09-01"}] * 4
            + [{"event": "SHADOW_PROMOTION", "occurred_at": "2026-09-02",
                "displaced_patch_id": "p"}] * 3)
    _fx(tmp_path, rows)
    receipts, stats = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    assert _get(receipts, "improving").outcome == "AMBER"
    assert stats["incumbent_win_share"] == 0.25


def test_fabric_improving_green_when_index_wins(tmp_path):
    rows = ([{"event": "SHADOW_CHALLENGE", "occurred_at": "2026-09-01"}] * 10
            + [{"event": "SHADOW_PROMOTION", "occurred_at": "2026-09-02",
                "displaced_patch_id": "p"}] * 2)
    _fx(tmp_path, rows)
    receipts, _ = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    # Changed 2026-12-24 (F283 / CL-1656, session A2): the index winning over its residual shadow is not
    # a control, so it reads SKIPPED with the reason, never GREEN; losing still ambers (test above).
    imp = _get(receipts, "improving")
    assert imp.outcome == "SKIPPED" and "no-learning control" in imp.detail and "80%" in imp.detail


def test_fabric_frozen_index_ambers(tmp_path):
    rows = [{"event": "INDEX_VALUE", "occurred_at": f"2026-09-0{d}",
             "expected_value": 0.5} for d in (5, 6, 7)]
    _fx(tmp_path, rows)
    receipts, _ = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    assert _get(receipts, "not_frozen").outcome == "AMBER"


def test_fabric_moving_index_is_green(tmp_path):
    rows = [{"event": "INDEX_VALUE", "occurred_at": f"2026-09-0{d}",
             "expected_value": 0.5 + d / 100} for d in (5, 6, 7)]
    _fx(tmp_path, rows)
    receipts, _ = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    assert _get(receipts, "not_frozen").outcome == "GREEN"


def test_fabric_double_focus_per_tick_is_red(tmp_path):
    rows = [{"event": "FOCUS_DECISION", "ev_basis": "x",
             "entry_id": "2026-09-01-focus-p1", "occurred_at": "2026-09-01",
             "expected_value": 1.0},
            {"event": "FOCUS_DECISION", "ev_basis": "x",
             "entry_id": "2026-09-01-focus-p1", "occurred_at": "2026-09-01",
             "expected_value": 1.0}]
    _fx(tmp_path, rows)
    receipts, _ = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    assert _get(receipts, "disciplined").outcome == "RED"


def test_fabric_unmeasured_questions_are_named(tmp_path):
    _fx(tmp_path, [{"event": "LOOK", "occurred_at": "2026-09-01"}])
    receipts, _ = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    for q in ("not_overfitting", "forgets_correctly"):
        rec = _get(receipts, q)
        assert rec.outcome == "SKIPPED" and "waiting on" in rec.detail


def test_tester_authority_move_without_matured_n_is_red(tmp_path):
    _w(tmp_path, "data/tester/t2_status.json", {"status": {
        "S1": {"state": "PROMOTED", "why": "n=3 below the 30 floor"}}})
    receipts, stats = analyze_tester_learning("2026-09-08",
                                              root=str(tmp_path))
    d = _get(receipts, "disciplined")
    assert d.outcome == "RED" and "chasing" in d.detail
    assert stats["authority_moves"] == 1


def test_all_analyzers_survive_first_contact_with_the_real_repo():
    """THE H33 PROCESS FIX (2026-09-08): at least four analyzers/monitors
    broke on first LIVE contact because their schema assumptions met the
    real store in production (kc4 event pairs, telemetry shapes,
    published: hashes, bucket version-as-name). Past the recurrence
    limit of 3, the instance-fix era ends: every log-derived analyzer
    now runs against the LIVE repo inside the suite, so first contact
    happens here, where it fails loudly, not in a scheduled run."""
    from adaptive_apex.health.learning_health import (
        analyze_creation_learning, analyze_fabric_learning,
        analyze_tester_learning)
    for fn in (analyze_creation_learning, analyze_fabric_learning,
               analyze_tester_learning):
        receipts, _ = fn("2026-09-08", root=".")
        for r in receipts:      # every receipt well-formed against real data
            assert r.outcome in ("GREEN", "AMBER", "RED", "SKIPPED")
            assert r.detail


def test_tester_holding_below_floor_is_disciplined_green(tmp_path):
    _w(tmp_path, "data/tester/t2_status.json", {"status": {
        "S1": {"state": "HOLDING_AT_T1", "why": "n=1 below the 30 floor"}}})
    receipts, _ = analyze_tester_learning("2026-09-08", root=str(tmp_path))
    assert _get(receipts, "disciplined").outcome == "GREEN"
    named = [r for r in receipts if r.outcome == "SKIPPED"]
    assert len(named) == 4 and all("waiting on" in r.detail for r in named)
