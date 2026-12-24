"""F352 / CL-1658: the release build names each NEW failure WITH the outcome the
comparison recorded for it, so a test removed or renamed since the base release
is never read as a regression.

`tools/release.py` printed `g['new_failures']` as bare names, while the one-run
comparison (`adaptive_apex/governance/suite_compare.py`) records each item's
candidate outcome (`failed`, `error`, `skipped` or `missing`). r20261223-7f9cd1f
printed 10 NEW failures: 6 failed and 4 missing (measured on its RELEASE.json,
research/R-CL1658-release-new-failure-outcomes.md). A `missing` item still COUNTS
as new (CL-370, so a deleted test is never silent); this only stops the reason
being dropped, and says whether the missing test is still in the candidate's
own source (unreported: the worrying case) or gone from it (removed or renamed).
"""
from __future__ import annotations

import importlib.util
import types
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def _rt():
    spec = importlib.util.spec_from_file_location("release_tool_cl1658", HERE / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


FAILED = "tests/test_x.py::test_breaks"
REMOVED = "tests/test_gone.py::test_was_deleted"
UNREPORTED = "tests/test_x.py::TestKeep::test_still_here[a-1]"


def _candidate(root: Path) -> Path:
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "test_x.py").write_text(
        "def test_breaks():\n    assert 0\n\n\nclass TestKeep:\n"
        "    def test_still_here(self, p):\n        pass\n", encoding="utf-8")
    return root


def _gate(rt, tmp_path, monkeypatch, regs):
    monkeypatch.setattr(rt.LR, "release_state", lambda live: {"current": "r-old"})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "old" if "r-old" in str(p) else "new"})
    from adaptive_apex.governance import release_gates as RG
    monkeypatch.setattr(RG, "gate_release", lambda *a, **k: {"status": "PASS"})
    monkeypatch.setattr(rt, "_hermetic_release", lambda commit, on, with_artifacts=False: tmp_path)
    monkeypatch.setattr(rt, "_twin_identity", lambda live, root, on: (
        {"root": tmp_path, "manifest_digest": "d", "release_manifest_digest": "d",
         "equal_to_release": True}, None))
    monkeypatch.setattr(rt, "_compared_suite", lambda live, root, base, python, on: {
        "status": "FAIL", "regressions": [{"item": i, "candidate": c} for i, c in regs],
        "collected": {"base": 3, "candidate": 2}, "runs": {"candidate": {"exit": 1}},
        "candidate_outcomes": {FAILED: "failed"}, "blind_spot": []})
    cand = _candidate(tmp_path / "cand")
    return rt.gate(tmp_path, cand, python="py", run_tests=True)


REGS = [(FAILED, "failed"), (REMOVED, "missing"), (UNREPORTED, "missing")]


def test_plant_the_gate_stamps_each_new_failure_with_its_outcome(tmp_path, monkeypatch):
    """RED on HEAD: the gate stamped bare names only."""
    rt = _rt()
    g = _gate(rt, tmp_path, monkeypatch, REGS)
    by = {x["item"]: x for x in g["new_failures_outcomes"]}
    assert by[FAILED]["outcome"] == "failed"
    assert by[REMOVED]["outcome"] == "missing" and by[REMOVED]["in_source"] is False
    assert by[UNREPORTED]["outcome"] == "missing" and by[UNREPORTED]["in_source"] is True
    assert g["new_failures_by_outcome"] == {"failed": 1, "missing (gone from source)": 1,
                                            "missing (still in source)": 1}


def test_plant_the_printed_line_tags_every_name(tmp_path, monkeypatch):
    """RED on HEAD: no formatter; the printed line carried bare names."""
    rt = _rt()
    text = rt.new_failures_text(_gate(rt, tmp_path, monkeypatch, REGS))
    lines = text.splitlines()
    assert lines[0].startswith("3 (") and "1 failed" in lines[0]
    assert "1 missing (gone from source)" in lines[0] and "1 missing (still in source)" in lines[0]
    assert any(FAILED in ln and "[failed]" in ln for ln in lines)
    assert any(REMOVED in ln and "[missing (gone from source)]" in ln for ln in lines)
    assert any(UNREPORTED in ln and "[missing (still in source)]" in ln for ln in lines)
    # the gone-from-source line says what it does NOT prove, never "deliberate"
    assert "deliberate" not in text.lower()


def test_plant_cmd_build_prints_the_tagged_line(tmp_path, monkeypatch, capsys):
    """RED on HEAD: cmd_build printed `NEW failures: [names]`."""
    rt = _rt()
    g = {"status": "FAIL", "baseline": "r-old", "new_failures": [FAILED, REMOVED],
         "new_failures_outcomes": [{"item": FAILED, "outcome": "failed", "in_source": True},
                                   {"item": REMOVED, "outcome": "missing", "in_source": False}],
         "suite": {"collected": 2, "passed": 0, "failed": 1, "skipped": 0, "seconds": 1},
         "mc_gates": {"status": "PASS"}}
    dest = tmp_path / "rel"
    from adaptive_apex.governance import promotion as PR
    from adaptive_apex.governance import adopt_authority as AA
    monkeypatch.setattr(rt, "_live", lambda: tmp_path)
    monkeypatch.setattr(rt.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout="f" * 40))
    monkeypatch.setattr(PR, "is_promoted", lambda *a: (True, "ok", {"seq": 1, "event": {}}))
    monkeypatch.setattr(rt.R, "release_id_for", lambda full, on: "r-new")
    monkeypatch.setattr(rt.LR, "releases_dir", lambda live: tmp_path)
    monkeypatch.setattr(rt.R, "export", lambda *a, **k: {"files": 1, "tree_check": "ok", "junctions": {}})
    monkeypatch.setattr(rt, "_release_environment", lambda live, dest, a: "py")
    monkeypatch.setattr(rt.R, "record_environment", lambda dest, py: {})
    monkeypatch.setattr(rt, "_env_line", lambda e: "env")
    monkeypatch.setattr(rt, "gate", lambda *a, **k: dict(g))
    monkeypatch.setattr(rt, "replay_against_current", lambda *a, **k: {"status": "UNRUN"})
    monkeypatch.setattr(rt, "_env_during_gate", lambda dest, py, g: {})
    monkeypatch.setattr(rt.R, "update_stamp", lambda *a, **k: None)
    monkeypatch.setattr(AA, "record_build", lambda *a, **k: {"seq": 1, "event": {
        "stamp_digest": "d" * 12, "gate_status": "FAIL"}})
    a = types.SimpleNamespace(on="2026-12-24", commit="HEAD", unpromoted=False, no_suite=False,
                              no_mc_gates=False, no_replay=True, inventory=False)
    rt.cmd_build(a)
    out = capsys.readouterr().out
    assert f"[failed] {FAILED}" in out
    assert f"[missing (gone from source)] {REMOVED}" in out
    assert f"NEW failures: {[FAILED, REMOVED]}" not in out


def test_twin_new_failures_stays_the_bare_names_and_still_fails(tmp_path, monkeypatch):
    """GREEN twin (passes on HEAD and after): a missing test still COUNTS as new
    (CL-370) and `new_failures` keeps its shape for every reader of it
    (the stamp digest, test_suite_compare, the adopt case)."""
    rt = _rt()
    g = _gate(rt, tmp_path, monkeypatch, REGS)
    assert g["status"] == "FAIL"
    assert g["new_failures"] == [FAILED, REMOVED, UNREPORTED]


def test_twin_no_new_failures_reads_none(tmp_path, monkeypatch):
    """GREEN path: an empty list prints `none` and stamps empty tallies."""
    rt = _rt()
    g = _gate(rt, tmp_path, monkeypatch, [])
    assert g["new_failures"] == []
    if hasattr(rt, "new_failures_text"):
        assert rt.new_failures_text(g) == "none"
        assert g["new_failures_outcomes"] == [] and g["new_failures_by_outcome"] == {}


def test_a_stamp_from_before_the_tags_prints_its_bare_names():
    """An older gate dict (no outcomes stamped) is printed as it was, never
    with an invented tag."""
    rt = _rt()
    assert rt.new_failures_text({"new_failures": [FAILED]}) == f"1 (outcome not recorded): {[FAILED]}"
