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
    # 2026-10-20: the cadence guard fails closed on a MISSING run record, so the
    # "no history" premise of this twin is now an existing, empty record.
    (tmp_path / "runs.jsonl").write_text("", encoding="utf-8")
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


# ---- 2026-10-20: ruling 4's ONCE A WEEK, read from the probe's own record.
# The loop runs a cycle at every START; armed, every restart would send live.

def _armed(tmp_path, monkeypatch):
    wp = _load()
    from adaptive_apex.governance import live_root as LR
    monkeypatch.setattr(LR, "release_id_here", lambda: "r20261020-abcdef0")
    arm = tmp_path / "arm.json"
    arm.write_text(json.dumps({"armed": True, "by": "Hussain", "on": "2026-10-20", "max_gbp": 10,
                               "release_prefix": "r"}), encoding="utf-8")
    return wp, arm


def _history(path, *rows):
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _cycle(wp, arm, runs, on):
    r = Runner()
    row = wp.run_once(on, runner=r, arm_path=arm, runs_path=runs)
    return row, r.calls


def test_plant_a_restart_two_days_after_a_live_send_does_not_send(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    runs = tmp_path / "runs.jsonl"
    _history(runs, {"on": "2026-10-18", "outcome": "LIVE_SENT", "live_exit": 0})
    row, calls = _cycle(wp, arm, runs, "2026-10-20")
    assert row["outcome"] == wp.VALIDATED and all("--live" not in c for c in calls)
    assert "2 day(s) ago" in row["cadence"]


def test_twin_eight_days_after_a_live_send_sends(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    runs = tmp_path / "runs.jsonl"
    _history(runs, {"on": "2026-10-12", "outcome": "LIVE_SENT", "live_exit": 0},
             {"on": "2026-10-15", "outcome": "VALIDATED"})
    row, calls = _cycle(wp, arm, runs, "2026-10-20")
    assert row["outcome"] == wp.LIVE_SENT and "--live" in calls[-1]


def test_the_boundary_six_days_does_not_send_and_seven_does(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    for on, sends in (("2026-10-19", False), ("2026-10-20", True)):
        runs = tmp_path / f"runs_{on}.jsonl"
        _history(runs, {"on": "2026-10-13", "outcome": "LIVE_SENT", "live_exit": 0})
        row, calls = _cycle(wp, arm, runs, on)
        assert (row["outcome"] == wp.LIVE_SENT) is sends
        assert any("--live" in c for c in calls) is sends


def test_plant_a_send_that_died_mid_way_is_counted_at_the_next_start(tmp_path, monkeypatch):
    """The attempt row is written BEFORE the send; a crash leaves only it."""
    wp, arm = _armed(tmp_path, monkeypatch)
    runs = tmp_path / "runs.jsonl"
    _history(runs, {"on": "2026-10-20", "outcome": "LIVE_ATTEMPT"})
    row, calls = _cycle(wp, arm, runs, "2026-10-20")
    assert row["outcome"] == wp.VALIDATED and all("--live" not in c for c in calls)


def test_the_attempt_row_is_on_record_before_the_live_send_runs(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    runs = tmp_path / "runs.jsonl"
    runs.write_text("", encoding="utf-8")
    seen = []

    def runner(argv):
        if "--live" in argv:
            seen.append([json.loads(l)["outcome"] for l in runs.read_text(encoding="utf-8").splitlines()])
        return SimpleNamespace(returncode=0, stdout="ok")
    wp.run_once("2026-10-20", runner=runner, arm_path=arm, runs_path=runs)
    assert seen == [["LIVE_ATTEMPT"]]
    assert [r["outcome"] for r in _rows(runs)] == ["LIVE_ATTEMPT", "LIVE_SENT"]


def test_a_live_send_that_failed_still_counts_as_this_weeks_send(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    runs = tmp_path / "runs.jsonl"
    _history(runs, {"on": "2026-10-19", "outcome": "FAILED", "live_exit": 1})
    row, calls = _cycle(wp, arm, runs, "2026-10-20")
    assert row["outcome"] == wp.VALIDATED and all("--live" not in c for c in calls)


def test_plant_a_missing_record_fails_closed(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    row, calls = _cycle(wp, arm, tmp_path / "absent" / "runs.jsonl", "2026-10-20")
    assert row["outcome"] == wp.VALIDATED and all("--live" not in c for c in calls)
    assert "fail closed" in row["cadence"]


def test_plant_an_unreadable_or_malformed_record_fails_closed(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    cases = {
        "not_json": "{\"on\": \"2026-10-01\", \"outcome\": \"LIVE_SENT\"}\nthis is not json\n",
        "not_object": "[1, 2]\n",
        "bad_bytes": None,
        "a_directory": "DIR",
    }
    for name, body in cases.items():
        runs = tmp_path / f"runs_{name}.jsonl"
        if body is None:
            runs.write_bytes(b"\xff\xfe\x00bad")
        elif body == "DIR":
            runs.mkdir()
        else:
            runs.write_text(body, encoding="utf-8")
        r = Runner()
        try:
            row = wp.run_once("2026-10-20", runner=r, arm_path=arm, runs_path=runs)
        except OSError:
            # a record that cannot even be appended to raises after the decision;
            # what matters is that nothing was sent before it did
            row = {"outcome": wp.VALIDATED}
        assert all("--live" not in c for c in r.calls), name
        assert row["outcome"] in (wp.VALIDATED, wp.FAILED), name


def test_plant_a_clock_or_timestamp_problem_fails_closed(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    history = {
        "row_after_today": [{"on": "2026-10-25", "outcome": "VALIDATED"}],
        "live_row_without_date": [{"outcome": "LIVE_SENT", "live_exit": 0}],
        "garbled_date": [{"on": "20/10/2026", "outcome": "VALIDATED"}],
    }
    for name, rows in history.items():
        runs = tmp_path / f"runs_{name}.jsonl"
        _history(runs, *rows)
        row, calls = _cycle(wp, arm, runs, "2026-10-20")
        assert row["outcome"] == wp.VALIDATED and all("--live" not in c for c in calls), name
    ok, why = wp.cadence_decision(tmp_path / "runs_row_after_today.jsonl", "not-a-date")
    assert ok is False and "does not parse" in why


def test_the_arm_removed_or_malformed_never_sends_whatever_the_cadence(tmp_path, monkeypatch):
    wp, arm = _armed(tmp_path, monkeypatch)
    runs = tmp_path / "runs.jsonl"
    _history(runs, {"on": "2026-09-01", "outcome": "LIVE_SENT", "live_exit": 0})
    arm.unlink()
    row, calls = _cycle(wp, arm, runs, "2026-10-20")
    assert row["outcome"] == wp.UNARMED and all("--live" not in c for c in calls)
    for body in ("{not json", "[true]", json.dumps({"armed": "true", "by": "H", "on": "2026-10-20", "max_gbp": 10})):
        arm.write_text(body, encoding="utf-8")
        row, calls = _cycle(wp, arm, runs, "2026-10-20")
        assert row["outcome"] == wp.UNARMED and all("--live" not in c for c in calls), body
