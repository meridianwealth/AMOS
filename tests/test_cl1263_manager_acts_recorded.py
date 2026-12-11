"""F120 / CL-1263 (R-CL1263-1, PROVISIONAL, session A6, 2026-12-11): the Loop Manager's every act is a row in
the deploy decisions record, a refused launch is a row with its reason, and the page for a loop that stays down
names the recorded cause. Plants and twins pre-registered in research/R-CL1263-manager-acts-unrecorded.md
section 4 (commit 63fa5258)."""
import json
import os

from adaptive_apex.alerts import rules
from adaptive_apex.governance import deploy_gate as DG
from scripts import daemon_manager as dm


def _rows(root):
    p = os.path.join(str(root), DG.DECISIONS)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def _put(root, loop, action, fp="f", note=""):
    return DG.record(str(root), DG.Decision(action, loop, note=note), head="h", fp_running=None, fp_disk=fp)


def test_p1_a_second_start_onto_the_same_code_is_a_second_row(tmp_path):
    assert _put(tmp_path, "regime", DG.START)
    assert _put(tmp_path, "regime", DG.START)
    assert [r["action"] for r in _rows(tmp_path)] == [DG.START, DG.START]


def test_p1_twin_a_repeated_deferral_is_still_one_row(tmp_path):
    assert _put(tmp_path, "regime", DG.DEFER)
    assert not _put(tmp_path, "regime", DG.DEFER)
    assert [r["action"] for r in _rows(tmp_path)] == [DG.DEFER]


def _refusing_manager(monkeypatch, root):
    monkeypatch.setattr(dm, "ROOT", str(root))
    monkeypatch.setattr(dm, "_read_pid", lambda name: None)
    monkeypatch.setattr(dm, "_stand_down", lambda action: None)
    monkeypatch.setattr(dm, "_store_guard", lambda name, action: None)
    monkeypatch.setattr(dm, "_launch_python", lambda: None)
    monkeypatch.setattr(dm, "_launch_refusal", lambda: "no release environment at E")
    monkeypatch.setattr(dm, "_source_fingerprint", lambda name: "fp1")
    monkeypatch.setattr(dm, "_release_id", lambda: "r1")
    monkeypatch.setattr(dm, "_head_commit", lambda: "h")


def test_p2_a_refused_launch_is_recorded_with_its_reason(tmp_path, monkeypatch):
    _refusing_manager(monkeypatch, tmp_path)
    name = next(iter(dm.LOOPS))
    line = dm.start(name)
    assert "REFUSED" in line and "no release environment at E" in line
    rows = _rows(tmp_path)
    assert len(rows) == 1 and rows[0]["action"] == DG.LAUNCH_REFUSED
    assert rows[0]["loop"] == name and rows[0]["note"] == "no release environment at E"
    assert rows[0]["release"] == "r1"


def test_p2_twin_a_repeated_refusal_is_one_row(tmp_path, monkeypatch):
    _refusing_manager(monkeypatch, tmp_path)
    name = next(iter(dm.LOOPS))
    dm.start(name)
    dm.start(name)
    assert [r["action"] for r in _rows(tmp_path)] == [DG.LAUNCH_REFUSED]


def test_p3_the_down_page_names_the_refusal(tmp_path):
    _put(tmp_path, "regime", DG.START)
    _put(tmp_path, "regime", DG.LAUNCH_REFUSED, note="no release environment at E")
    cands, _ = rules.daemons_down({"regime": False}, root=str(tmp_path))
    assert len(cands) == 1 and cands[0].key == "daemon:regime"
    assert any("LAUNCH_REFUSED" in l and "no release environment at E" in l for l in cands[0].lines)


def test_p3_twin_an_act_names_no_cause_and_an_up_loop_is_not_paged(tmp_path):
    _put(tmp_path, "fabric", DG.START)
    _put(tmp_path, "tester", DG.START)
    cands, _ = rules.daemons_down({"fabric": False, "tester": True}, root=str(tmp_path))
    assert [c.source_id for c in cands] == ["fabric"]
    assert any("no recorded refusal names a cause" in l for l in cands[0].lines)


def test_a_guard_refusal_is_named_only_on_or_after_the_newest_act(tmp_path):
    decisions = [{"loop": "creation", "action": DG.START, "at": "2026-12-10T23:32:54+00:00"}]
    old = [{"loop": "creation", "on": "2026-11-18", "action": "start", "reason": "OLD"}]
    new = [{"loop": "creation", "on": "2026-12-11", "action": "start", "reason": "NEW"}]
    assert "OLD" not in rules.down_cause(str(tmp_path), "creation", guard_rows=old, decisions=decisions)
    assert "NEW" in rules.down_cause(str(tmp_path), "creation", guard_rows=new, decisions=decisions)


def test_an_unreadable_record_never_suppresses_the_page(tmp_path):
    os.makedirs(os.path.join(str(tmp_path), DG.DECISIONS))
    cands, diags = rules.daemons_down({"regime": False}, root=str(tmp_path))
    assert len(cands) == 1 and cands[0].key == "daemon:regime"
    assert any("unreadable" in d for d in diags)


def test_without_a_root_the_page_is_as_before():
    cands, diags = rules.daemons_down({"regime": False})
    assert len(cands) == 1 and len(cands[0].lines) == 2 and diags == []
