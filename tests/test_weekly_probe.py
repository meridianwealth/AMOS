"""CL-244, addendum 717 ruling 4: the weekly GBP 10 probe runs validate-only
every week and sends a LIVE round trip only when an arm file a person wrote on
Hussain's word says so. A venue order is a HALT class: this test proves the
script never passes `--live` unarmed, refuses an arm that names the wrong
size or the wrong code, and records every cycle with the release id.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))


def _load():
    spec = importlib.util.spec_from_file_location("weekly_probe", HERE / "scripts" / "weekly_probe.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Runner:
    def __init__(self):
        self.calls = []

    def __call__(self, argv):
        self.calls.append(argv)
        return SimpleNamespace(returncode=0, stdout="validate-only: ok")


def _rows(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def test_unarmed_the_probe_validates_only_and_never_passes_live(tmp_path):
    wp = _load()
    r = Runner()
    row = wp.run_once("2026-10-17", runner=r, arm_path=tmp_path / "arm.json", runs_path=tmp_path / "runs.jsonl")
    assert row["outcome"] == wp.UNARMED and row["armed"] is False
    assert len(r.calls) == 1 and "--live" not in r.calls[0]
    assert "release" in _rows(tmp_path / "runs.jsonl")[0]


def test_an_arm_of_the_wrong_size_or_the_wrong_code_is_refused_and_nothing_is_sent(tmp_path, monkeypatch):
    wp = _load()
    from adaptive_apex.governance import live_root as LR
    monkeypatch.setattr(LR, "release_id_here", lambda: None)      # the WORKING TREE, wherever this test runs
    for arm in ({"armed": True, "by": "H", "on": "2026-10-17", "max_gbp": 100},
                {"armed": True, "by": "H", "on": "2026-10-17", "max_gbp": 5},
                {"armed": True, "by": "H", "on": "2026-10-17", "max_gbp": 10, "release_prefix": "r2026"},  # the tree is not a release
                {"armed": True, "max_gbp": 10}):
        (tmp_path / "arm.json").write_text(json.dumps(arm), encoding="utf-8")
        r = Runner()
        row = wp.run_once("2026-10-17", runner=r, arm_path=tmp_path / "arm.json", runs_path=tmp_path / "runs.jsonl")
        assert row["outcome"] == wp.REFUSED, (arm, row)
        assert all("--live" not in c for c in r.calls)


def test_the_twin_an_exact_arm_sends_the_live_round_trip_after_the_validate_only_run(tmp_path, monkeypatch):
    wp = _load()
    from adaptive_apex.governance import live_root as LR
    monkeypatch.setattr(LR, "release_id_here", lambda: "r20261017-abcdef0")
    (tmp_path / "arm.json").write_text(json.dumps({"armed": True, "by": "Hussain", "on": "2026-10-17",
                                                   "max_gbp": 10, "release_prefix": "r"}), encoding="utf-8")
    r = Runner()
    row = wp.run_once("2026-10-17", runner=r, arm_path=tmp_path / "arm.json", runs_path=tmp_path / "runs.jsonl")
    assert row["outcome"] == wp.LIVE_SENT and row["release"] == "r20261017-abcdef0"
    assert len(r.calls) == 2 and "--live" not in r.calls[0] and "--live" in r.calls[1]


def test_a_failed_validate_only_run_never_reaches_the_live_send(tmp_path):
    wp = _load()
    (tmp_path / "arm.json").write_text(json.dumps({"armed": True, "by": "H", "on": "2026-10-17", "max_gbp": 10}), encoding="utf-8")
    calls = []

    def failing(argv):
        calls.append(argv)
        return SimpleNamespace(returncode=1, stdout="kill switch DISABLED — halt")
    row = wp.run_once("2026-10-17", runner=failing, arm_path=tmp_path / "arm.json", runs_path=tmp_path / "runs.jsonl")
    assert row["outcome"] == wp.FAILED and len(calls) == 1 and "--live" not in calls[0]


def test_the_probe_is_a_standing_loop_with_a_weekly_cadence():
    import ast
    src = (HERE / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    loops = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "LOOPS" for t in node.targets):
            loops = eval(compile(ast.Expression(node.value), "<LOOPS>", "eval"), {}, {"LAUNCH_DATE": "D"})
    argv, _log = loops["probe_weekly"]
    assert argv[0] == "scripts/weekly_probe.py" and "--continuous" in argv
    assert argv[argv.index("--interval-seconds") + 1] == str(7 * 86400)
