"""CL-244, addendum 717 ruling 1 — *"Every record row carries the release id"* —
and ruling 3's *"the release id is recorded on its rows"*: the record writers
the standing loops reach stamp `release` from ONE reader of the running code's
identity, `adaptive_apex/governance/live_root.py` `release_id_here`.

In the working tree the stamp is None — honest, not blank: the tree is not a
release. In a release it is the stamp's id. A writer that already set a
`release` (a replay naming the release it replays) keeps it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import live_root as LR    # noqa: E402


@pytest.fixture
def in_release(monkeypatch):
    monkeypatch.setattr(LR, "release_id_here", lambda: "r20261017-abcdef0")
    return "r20261017-abcdef0"


def _rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def test_the_tree_stamps_none_and_a_writer_that_names_a_release_keeps_it(monkeypatch):
    monkeypatch.setattr(LR, "release_id_here", lambda: None)
    assert LR.stamp_row({"a": 1}) == {"a": 1, "release": None}
    assert LR.stamp_row({"a": 1, "release": "r-replayed"})["release"] == "r-replayed"


def test_release_id_here_reads_this_packages_own_root_once(tmp_path, monkeypatch):
    """None in the working tree, the stamp's id inside a release — this test
    runs in both (the release gate runs the suite INSIDE the release), so it
    asserts the reading equals the package's own root's identity, and that
    it is cached after one read."""
    LR._HERE.clear()
    first = LR.release_id_here()
    assert first == LR.release_id(LR.root_of(LR.__file__)) and LR._HERE == {"id": first}
    LR._HERE.clear()


def test_the_paper_engine_and_the_telemetry_store_stamp_every_row(tmp_path, in_release):
    from adaptive_apex.testing import t1_paper, telemetry_store
    t1_paper._append(tmp_path / "t1_state.jsonl", {"strategy_id": "S", "equity": 1.0})
    telemetry_store._append(tmp_path / "telemetry.jsonl", {"shape": "period", "strategy_id": "S"})
    assert _rows(tmp_path / "t1_state.jsonl")[0]["release"] == in_release
    assert _rows(tmp_path / "telemetry.jsonl")[0]["release"] == in_release


def test_the_alerts_outbox_the_venue_fee_ledger_and_the_executor_store_stamp_rows(tmp_path, in_release):
    from adaptive_apex.alerts import outbox
    from adaptive_apex.execution import venue_fee_measure as vf
    from adaptive_apex.runtime import command_executor as cx
    row = outbox.append(str(tmp_path), {"kind": "queued", "at": 1.0, "day": "2026-10-17", "key": "k", "tier": "P2"})
    assert row["release"] == in_release
    assert _rows(outbox.path(str(tmp_path)))[0]["release"] == in_release
    p = vf.append_rows([{"run_on": "2026-10-17", "venue": "kraken"}], root=str(tmp_path))
    assert _rows(p)[0]["release"] == in_release
    store = tmp_path / "runs" / "runs.jsonl"
    cx.append_row(str(store), {"state": "x"})
    assert _rows(store)[0]["release"] == in_release and _rows(store)[0]["seq"] == 0


def test_a_fill_capture_run_record_carries_the_release(in_release):
    from adaptive_apex.connectors.fill_capture import CaptureRun
    rec = CaptureRun("kraken", "2026-10-17", "2026-10-17T00:00:00Z", "OK").as_record()
    assert rec["release"] == in_release and rec["venue"] == "kraken"


def test_every_loop_script_names_the_stamp():
    """Each standing loop's script (or the library writer it records through)
    reaches `release_id_here` / `stamp_row`: the manager's `LOOPS` table is the
    list, so a loop added tomorrow without a stamp fails here by name."""
    import ast
    src = (HERE / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    loops = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "LOOPS" for t in node.targets):
            loops = eval(compile(ast.Expression(node.value), "<LOOPS>", "eval"), {}, {"LAUNCH_DATE": "D"})
    assert loops
    # where each loop's record is written: the script itself, or the library
    # module its rows go through
    via = {
        "tester": ["scripts/loop_tester.py", "adaptive_apex/testing/t1_paper.py", "adaptive_apex/testing/telemetry_store.py"],
        "creation": ["scripts/loop_background.py"],
        "fabric": ["scripts/loop_fabric.py"],
        "cost_sensitivity": ["scripts/cost_sensitivity_weekly.py"],
        "venue_fees": ["adaptive_apex/execution/venue_fee_measure.py"],
        "executor": ["adaptive_apex/runtime/command_executor.py"],
        "alerts": ["adaptive_apex/alerts/outbox.py"],
        "regime": ["scripts/regime_loop.py"],
        "cross_asset": ["scripts/cross_asset_loop.py"],
        "fill_capture": ["adaptive_apex/connectors/fill_capture.py"],
        "kappa_collector": ["scripts/measure_kraken_kappa.py"],
        "major_cost": ["scripts/measure_per_instrument_cost.py"],    # F10 / CL-442
        "probe_weekly": ["scripts/weekly_probe.py"],
        "shared_watch": ["adaptive_apex/governance/shared_watch.py"],  # F150 / CL-621
        "bar_loop": ["scripts/loop_bars.py"],                          # F153 / CL-629
        "phase_ledger": ["scripts/run_phase_ledger.py"],               # F08 / CL-1555
        "replay_nightly": ["scripts/replay_nightly.py"],               # F01 / CL-1294
    }
    missing = [n for n in loops if n not in via]
    assert not missing, f"loops with no declared record writer here: {missing}"
    unstamped = []
    for name, files in via.items():
        if not any(("release_id_here" in (HERE / f).read_text(encoding="utf-8")
                    or "stamp_row" in (HERE / f).read_text(encoding="utf-8")) for f in files):
            unstamped.append(name)
    assert not unstamped, unstamped
