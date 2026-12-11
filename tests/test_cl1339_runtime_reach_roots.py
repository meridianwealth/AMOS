"""F20 / CL-1339: the runtime reach watcher records every standing loop and scheduled process (bar the
order path, parked by decision), flushes only what a root has never recorded, and its comparison with the
static census runs every night.

Plants (RED on HEAD): the roots cover LOOPS and the scheduled processes; each entry point arms in its
`__main__` block; a second flush of nothing new writes no row; a root's summary naming a statically
unreached module reads AMBER on the nightly's receipt, which the nightly asks. Twins on the same paths:
the order path stays unarmed, and a summary whose modules are all statically reached reads GREEN.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from adaptive_apex.health import runtime_reach as rr

REPO = Path(__file__).resolve().parents[1]

ENTRY = {"scripts/cost_sensitivity_weekly.py": "cost_sensitivity", "scripts/venue_fee_measure.py": "venue_fees",
         "scripts/loop_alerts.py": "alerts", "scripts/regime_loop.py": "regime",
         "scripts/cross_asset_loop.py": "cross_asset", "scripts/capture_venue_telemetry.py": "fill_capture",
         "scripts/measure_kraken_kappa.py": "kappa_collector",
         "scripts/measure_per_instrument_cost.py": "major_cost", "scripts/weekly_probe.py": "probe_weekly",
         "scripts/loop_shared_watch.py": "shared_watch", "scripts/run_health_checker.py": "nightly",
         "scripts/run_health_watcher.py": "watcher", "scripts/run_backup.py": "backup"}
CYCLE_ARMED = {"tester": "tester", "creation": "creation", "fabric": "prospecting"}


@pytest.fixture(autouse=True)
def _always_disarm():
    yield
    rr.stop()


def test_plant_every_standing_loop_and_scheduled_process_is_a_declared_root():
    from scripts import daemon_manager
    from adaptive_apex.governance.store_write_census import scheduled_scripts
    for key in daemon_manager.LOOPS:
        assert CYCLE_ARMED.get(key, key) in rr.ROOTS, key
    sched = set(scheduled_scripts(REPO).values())
    by_script = {**ENTRY}
    for script in sched:
        assert script in by_script and by_script[script] in rr.ROOTS, script


def _main_block_calls(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    in_main, elsewhere = [], []
    for node in tree.body:
        is_main = (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                   and getattr(node.test.left, "id", "") == "__name__")
        for c in ast.walk(node):
            if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "arm_process":
                arg = c.args[0].value if c.args and isinstance(c.args[0], ast.Constant) else None
                (in_main if is_main else elsewhere).append(arg)
    return in_main, elsewhere


def test_plant_each_entry_point_arms_its_own_root_in_main_block_only():
    for rel, root in ENTRY.items():
        in_main, elsewhere = _main_block_calls(REPO / rel)
        assert in_main == [root], (rel, in_main)
        assert elsewhere == [], (rel, "armed outside __main__: a test driving main() would claim the root")


def test_twin_the_order_path_stays_unarmed_by_decision():
    for rel in ("scripts/loop_executor.py", "scripts/loop_bars.py"):
        in_main, elsewhere = _main_block_calls(REPO / rel)
        assert in_main == [] and elsewhere == [], rel
    assert set(rr.UNARMED_BY_DECISION) == {"executor", "bar_loop"}
    assert rr.arm_process("executor") is False and not rr.armed()


def _probe():
    ns: dict = {}
    code = compile("def a_probe():\n    return 1\ndef b_probe():\n    return 2\n",
                   "/tmp/adaptive_apex/probe_cl1339.py", "exec")
    exec(code, ns)
    return ns


def test_plant_flush_new_writes_only_what_the_root_never_recorded(tmp_path):
    ns = _probe()
    rr.start("alerts", "probe")
    ns["a_probe"]()
    assert rr.flush_new(str(tmp_path), stamp="2026-12-11T00:00:00+00:00") >= 1
    store = tmp_path / rr.STORE_BASENAME
    rows = store.read_text(encoding="utf-8").splitlines()
    assert any("adaptive_apex/probe_cl1339.py::a_probe" in r for r in rows)
    n_rows = len(rows)
    assert rr.flush_new(str(tmp_path), stamp="2026-12-11T01:00:00+00:00") == 0
    assert len(store.read_text(encoding="utf-8").splitlines()) == n_rows      # nothing new, nothing written
    seen = rr.read_seen(str(tmp_path))
    assert "adaptive_apex/probe_cl1339.py" in seen["alerts"]["modules"]
    assert seen["alerts"]["last_flush_at"] == "2026-12-11T01:00:00+00:00"


def _summary(tmp_path: Path, root: str, modules):
    d = tmp_path / rr.SEEN_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{root}.json").write_text(json.dumps({"root": root, "modules": modules, "functions": [],
                                                "last_flush_at": "2026-12-11T00:00:00+00:00"}),
                                    encoding="utf-8")


def test_plant_a_static_miss_reads_amber_and_is_named(tmp_path):
    _summary(tmp_path, "alerts", ["adaptive_apex/lazy.py", "adaptive_apex/wired.py"])
    r = rr.runtime_reach_receipt("2026-12-11", ["adaptive_apex/lazy.py"], str(tmp_path))
    assert r.outcome == "AMBER" and "adaptive_apex/lazy.py" in r.detail
    assert "never recorded:" in r.detail and "executor" in r.detail


def test_twin_executed_modules_all_reached_read_green(tmp_path):
    _summary(tmp_path, "alerts", ["adaptive_apex/wired.py"])
    r = rr.runtime_reach_receipt("2026-12-11", ["adaptive_apex/lazy.py"], str(tmp_path))
    assert r.outcome == "GREEN"


def test_plant_the_nightly_runs_the_comparison():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "runtime_reach_receipt(" in src
