"""I08 HC-ALIVE-ORDER and I33 HC-SNAPSHOT-FRESH — the liveness baseline holds
the spacing between writes; the open gap is judged and never recorded; a
store that is normally rewritten and stops is named, wired or not.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

from adaptive_apex.health.checkers.alive import (
    BASELINE_FLOOR, AliveBaselines, StageObservation, check_alive)
from adaptive_apex.health.monitors import AMBER, GREEN, SKIPPED, MonitorContext, alive_monitor
from adaptive_apex.health import store_liveness as sl

REPO = Path(__file__).resolve().parents[1]
DAY = 86400.0
T0 = 1.79e9


def _nights(b, stage, ages, start=0):
    """Look once a night, 1 day apart, at a store of the given ages."""
    out = []
    for i, age in enumerate(ages, start):
        out.append(b.observe(stage, age, T0 + i * DAY, on=f"n{i}"))
    return out


# ------------------------------------------------------------ observe

def test_a_write_since_the_last_look_records_the_spacing_between_the_writes(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    got = _nights(b, "s", [0.10, 0.30, 0.05])
    # night 0: first look, nothing to compare. night 1: written 0.3d ago,
    # a day later -> the two writes are 1 + 0.10 - 0.30 = 0.8 apart.
    assert got[0] is None
    assert abs(got[1] - 0.80) < 1e-9 and abs(got[2] - 1.25) < 1e-9
    assert [round(x, 2) for x in b.samples["s"]] == [0.8, 1.25]


def test_the_open_gap_is_never_recorded_however_long_the_stall(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    _nights(b, "s", [0.1, 0.2, 0.1, 0.3, 0.1, 0.2, 0.1, 0.2])
    before = list(b.samples["s"])
    stalled = [0.2 + k for k in range(1, 31)]      # no write for 30 nights
    assert _nights(b, "s", stalled, start=8) == [None] * 30
    assert b.samples["s"] == before
    assert b.quiet_looks("s") == 30
    # the write that ends the stall is an observation of the estate
    closed = b.observe("s", 0.1, T0 + 38 * DAY, on="n38")
    assert abs(closed - 31.1) < 1e-6 and b.quiet_looks("s") == 0


def test_a_second_look_the_same_day_changes_nothing(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    b.observe("s", 0.5, T0, on="2026-10-02")
    assert b.observe("s", 0.01, T0 + 0.3 * DAY, on="2026-10-02") is None
    assert b.samples == {} and b.quiet_looks("s") == 0


def test_read_only_and_unflushed_looks_write_nothing(tmp_path):
    seed = AliveBaselines(root=str(tmp_path))
    _nights(seed, "s", [0.1, 0.2])
    stamp = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    ro = AliveBaselines(root=str(tmp_path), read_only=True)
    ro.observe("s", 0.1, T0 + 2 * DAY, on="n2")
    assert len(ro.samples["s"]) == 2                 # judged in memory
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == stamp
    rw = AliveBaselines(root=str(tmp_path))
    rw.observe("s", 0.1, T0 + 2 * DAY, on="n2", persist=False)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == stamp
    rw.flush()
    assert len(json.loads((tmp_path / "alive_baselines.json").read_text())["s"]) == 2


# ------------------------------------------------------------ check_alive

def test_a_stall_is_alarmed_every_night_and_never_moves_its_own_limit(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    _nights(b, "s", [0.1, 0.3, 0.1, 0.2, 0.1, 0.3, 0.1, 0.2, 0.1])
    limit = b.deadline("s")
    assert limit is not None
    outcomes = []
    for k in range(1, 15):
        obs = StageObservation(f"n{8 + k}", "s", age_ticks=0.1 + k, queue_len=0,
                               heartbeat_age=0.0, observed_at=T0 + (8 + k) * DAY)
        receipt, _ = check_alive(obs, b, 34, "T0 parity runner")
        outcomes.append(receipt.outcome)
        assert b.deadline("s") == limit
    assert outcomes[0] == "GREEN"                    # one missed day is inside it
    assert set(outcomes[2:]) == {"AMBER"}


def test_without_its_own_time_a_look_judges_and_records_nothing(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    for i in range(BASELINE_FLOOR):
        b.record("s", 1.0 + 0.1 * (i % 2))
    obs = StageObservation("drill", "s", age_ticks=99.0, queue_len=5,
                           heartbeat_age=0.0)
    receipt, _ = check_alive(obs, b, 50, "Harness itself")
    assert receipt.outcome == "AMBER"
    assert len(b.samples["s"]) == BASELINE_FLOOR and 99.0 not in b.samples["s"]


def test_a_row_store_never_seen_written_says_so_at_the_firm_floor(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    outcomes = []
    for i in range(BASELINE_FLOOR + 2):
        obs = StageObservation(f"n{i}", "s", age_ticks=5.0 + i, queue_len=0,
                               heartbeat_age=0.0, observed_at=T0 + i * DAY)
        outcomes.append(check_alive(obs, b, 30, "Judge")[0])
    assert {r.outcome for r in outcomes[:BASELINE_FLOOR]} == {"SKIPPED"}
    late = outcomes[BASELINE_FLOOR]
    assert late.outcome == "AMBER" and "no write seen in 20 looks" in late.detail


# ------------------------------------------------------------ the monitor

def _look(root: Path, rel: str, night: int, no: int = 9):
    ctx = MonitorContext(f"n{night}", T0 + night * DAY, root=str(root))
    return alive_monitor(no, rel, "the store")(ctx)


def _touch(root: Path, rel: str, night: int, age: float):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("{}", encoding="utf-8")
    t = T0 + night * DAY - age * DAY
    os.utime(p, (t, t))


def test_a_snapshot_store_is_judged_once_it_has_shown_it_is_rewritten(tmp_path):
    rel = "data/prospecting/targeting_table.json"
    for night in range(8):
        _touch(tmp_path, rel, night, 0.1 + 0.1 * (night % 2))
        r = _look(tmp_path, rel, night)
        if night < 6:                 # six rewrites are seen on the seventh look
            assert r.outcome == GREEN and "snapshot store present" in r.detail
    assert r.outcome == GREEN and "measured deadline" in r.detail
    for night in range(8, 12):                       # it stops being rewritten
        r = _look(tmp_path, rel, night)
    assert r.outcome == AMBER and "measured deadline" in r.detail


def test_a_snapshot_store_that_never_changes_is_never_called_stalled(tmp_path):
    rel = "data/compliance/authority_signoff.json"
    _touch(tmp_path, rel, 0, 3.0)
    for night in range(BASELINE_FLOOR + 5):
        r = _look(tmp_path, rel, night, no=47)
    assert r.outcome == GREEN and "0/6 rewrites seen" in r.detail


def test_a_row_ledger_never_seen_written_goes_amber_not_unmeasured(tmp_path):
    rel = "data/calibration/judge_calibration.jsonl"
    _touch(tmp_path, rel, 0, 9.0)
    seen = [_look(tmp_path, rel, night, no=30).outcome
            for night in range(BASELINE_FLOOR + 2)]
    assert seen[0] == SKIPPED and seen[-1] == AMBER


# ------------------------------------------------------------ every store

def test_the_store_list_is_derived_and_a_dated_family_is_one_store(tmp_path):
    for rel in ("data/prospecting/bucket_odds_v1.json",
                "data/prospecting/universe_u-2026-10-01.json",
                "data/prospecting/universe_u-2026-10-02.json",
                "data/newloop/fresh.jsonl", "data/cache/AAA.json",
                "data/prospecting/notes.md"):
        _touch(tmp_path, rel, 0, 0.1)
    assert sorted(sl.stores(str(tmp_path))) == [
        "store:data/newloop/fresh.jsonl",
        "store:data/prospecting/bucket_odds_v1.json",
        "store:data/prospecting/universe_u-*.json"]
    assert len(sl.stores(str(tmp_path))["store:data/prospecting/universe_u-*.json"]) == 2


def _ask(root: Path, night: int, **kw):
    # the checker's own state sits outside the stores it looks at, so the
    # test's store list is exactly what the test wrote
    return sl.store_liveness_receipt(f"n{night}", T0 + night * DAY,
                                     root=str(root),
                                     health_root=str(root / "health_state"), **kw)


def test_an_unwired_store_that_stops_being_rewritten_is_named(tmp_path):
    odds, static = "data/prospecting/bucket_odds_v1.json", "data/tester/probe.json"
    _touch(tmp_path, static, 0, 30.0)
    for night in range(8):
        _touch(tmp_path, odds, night, 0.1 + 0.1 * (night % 2))
        receipt, late = _ask(tmp_path, night)
    assert receipt.outcome == "GREEN" and late == []
    assert "1 stores judged" in receipt.detail and "1 not judged" in receipt.detail
    for night in range(8, 12):
        receipt, late = _ask(tmp_path, night)
    assert receipt.outcome == "AMBER"
    assert [s["store"] for s in late] == [odds]
    assert "data/prospecting/bucket_odds_v1.json: 4." in receipt.detail


def test_nothing_judged_yet_is_unmeasured_not_green(tmp_path):
    _touch(tmp_path, "data/prospecting/bucket_odds_v1.json", 0, 0.1)
    receipt, _ = _ask(tmp_path, 0)
    assert receipt.outcome == "SKIPPED" and "UNMEASURED" in receipt.detail


def test_a_store_a_component_is_wired_to_is_left_to_that_component(tmp_path):
    _touch(tmp_path, "data/prospecting/targeting_table.json", 0, 0.1)
    receipt, _ = _ask(tmp_path, 0)
    assert "0 stores under data/" in receipt.inputs_note


def test_a_read_only_pass_writes_nothing(tmp_path):
    _touch(tmp_path, "data/prospecting/bucket_odds_v1.json", 0, 0.1)
    _ask(tmp_path, 0, read_only=True)
    assert not (tmp_path / "health_state").exists()


# ------------------------------------------------------------ the rebuild

def _rebase():
    spec = importlib.util.spec_from_file_location(
        "rebase_alive", REPO / "scripts" / "rebase_alive_baselines_to_spacing.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_spacings_are_rebuilt_from_what_each_night_attested():
    mod = _rebase()
    looks = [("2026-09-05", 0.10, 0.02), ("2026-09-06", 0.30, 0.02),
             ("2026-09-07", 1.30, 0.02),          # no write: a day older
             ("2026-09-08", 2.31, 0.02),          # no write: rounding, not a move
             ("2026-09-09", 0.05, 0.02)]
    spans, quiet = mod.spacings(looks)
    assert spans == [0.8, 3.25] and quiet == 0
    spans, quiet = mod.spacings(looks[:4])
    assert spans == [0.8] and quiet == 2
    # one-decimal ages: a 0.1 wobble is the print, not a write
    coarse = [("2026-09-05", 27.5, 0.2), ("2026-09-06", 28.4, 0.2),
              ("2026-09-07", 0.6, 0.2)]
    assert mod.spacings(coarse) == ([28.9], 0)


def test_the_rebuild_keeps_the_original_and_refuses_to_run_twice(
        tmp_path, monkeypatch, capsys):
    health = tmp_path / "data" / "health"
    health.mkdir(parents=True)
    before = {"tester.loop": [0.01, 0.02, 0.01]}
    (health / "alive_baselines.json").write_text(json.dumps(before), encoding="utf-8")
    rows = [{"checker": "ALIVE", "question_id": "tester.loop.A1",
             "run_on": f"2026-09-{d:02d}", "detail": "x",
             "inputs_note": f"stage=tester.loop age={0.01 * (1 + d % 3)} queue=0"}
            for d in range(1, 11)]
    (health / "harness_ledger.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    mod = _rebase()
    out = tmp_path / "kept"
    monkeypatch.setattr("sys.argv", ["x", "--apply", "--run-on", "2026-10-02",
                                     "--out", str(out)])
    assert mod.main() == 0
    assert json.loads((out / "alive_baselines.before.json").read_text()) == before
    after = json.loads((health / "alive_baselines.json").read_text())
    assert len(after["tester.loop"]) == 9
    assert all(0.9 < x < 1.1 for x in after["tester.loop"])
    last = json.loads((health / "alive_last_write.json").read_text())
    assert last["tester.loop"]["quiet"] == 0
    assert json.loads((health / "alive_last_on.json").read_text()) == {
        "tester.loop": "2026-09-10"}
    capsys.readouterr()
    assert mod.main() == 0
    assert "nothing to do" in capsys.readouterr().out
    assert json.loads((health / "alive_baselines.json").read_text()) == after


# ------------------------------------------------------------ the gate, the wiring

def test_the_simulation_gate_is_green_and_its_plants_turn_it_red():
    gate = str(REPO / "scripts" / "mc_alive_spacing.py")

    def run(*extra):
        return subprocess.run([sys.executable, gate, "--worlds", "20", *extra],
                              capture_output=True, text=True, cwd=str(REPO))
    clean = run()
    assert clean.returncode == 0, clean.stdout + clean.stderr
    for plant in ("--plant-record-the-open-gap", "--plant-no-quiet-rule"):
        assert run(plant).returncode == 1, plant


def test_the_nightly_passes_its_one_clock_read_and_asks_about_every_store():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    obs = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
           and getattr(n.func, "id", "") == "StageObservation"]
    assert len(obs) == 1
    assert any(k.arg == "observed_at" and getattr(k.value, "id", "") == "now"
               for k in obs[0].keywords)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "store_liveness_receipt"]
    assert len(calls) == 1
