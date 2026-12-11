"""F20 / CL-1265 (R-CL1265-1 RULED, ledger addendum 1710): the off-machine dead-man's switch.

Plants (RED on HEAD, where nothing pings off the machine): a configured switch with a fresh notifier pings
once and records success; a stale notifier silences it; a failing receiver is named AMBER with the URL
scrubbed; an unconfigured switch is SKIPPED "UNCONFIGURED", never GREEN; the watcher cycle calls it after
the heartbeat is written. Twin on the same path: a recent successful ping reads GREEN.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
URL = "https://hc-ping.example/plant-0000-secret"
NOW = 1_800_000_000.0


def _root(tmp_path: Path, *, url: bool = True, notifier_age: float = 60.0) -> Path:
    (tmp_path / "data" / "alerts").mkdir(parents=True)
    (tmp_path / "data" / "alerts" / "heartbeat.json").write_text(
        json.dumps({"last_cycle_epoch": NOW - notifier_age}), encoding="utf-8")
    (tmp_path / "data" / "alerts" / "outbox.jsonl").write_text(
        json.dumps({"kind": "sent"}) + "\n", encoding="utf-8")
    (tmp_path / ".env").write_text((f"DEADMAN_PING_URL={URL}\n" if url else "OTHER=1\n"), encoding="utf-8")
    return tmp_path


def _all_text(root: Path) -> str:
    return "".join(p.read_text(encoding="utf-8", errors="replace")
                   for p in (root / "data" / "health").rglob("*") if p.is_file())


def test_plant_configured_and_fresh_pings_once_and_records_no_url(tmp_path):
    from adaptive_apex.health import deadman
    root = _root(tmp_path)
    calls = []
    st = deadman.cycle(str(root), NOW, get=lambda u, t: calls.append(u) or 200)
    assert calls == [URL]
    assert st["last_outcome"] == deadman.PINGED and st["last_success_epoch"] == NOW
    assert URL not in _all_text(root) and "plant-0000-secret" not in _all_text(root)


def test_plant_a_stale_notifier_silences_the_switch(tmp_path):
    from adaptive_apex.health import deadman
    root = _root(tmp_path, notifier_age=45 * 60)
    calls = []
    st = deadman.cycle(str(root), NOW, get=lambda u, t: calls.append(u) or 200)
    assert calls == [] and st["last_outcome"] == deadman.WITHHELD


def test_plant_a_failing_receiver_is_amber_and_the_url_is_scrubbed(tmp_path):
    from adaptive_apex.health import deadman

    def boom(u, t):
        raise OSError(f"cannot reach {u}")
    root = _root(tmp_path)
    st = deadman.cycle(str(root), NOW, get=boom)
    assert st["last_outcome"] == deadman.FAILED and "<url>" in st["last_why"]
    assert URL not in _all_text(root)
    r = deadman.deadman_receipt("2027-01-15", str(root), NOW + 60)
    assert r.outcome == "AMBER" and URL not in r.detail and "FAILED" in r.detail


def test_plant_unconfigured_is_named_and_never_green(tmp_path):
    from adaptive_apex.health import deadman
    root = _root(tmp_path, url=False)
    calls = []
    st = deadman.cycle(str(root), NOW, get=lambda u, t: calls.append(u) or 200)
    assert calls == [] and st["last_outcome"] == deadman.UNCONFIGURED
    r = deadman.deadman_receipt("2027-01-15", str(root), NOW)
    assert r.outcome == "SKIPPED" and r.detail.startswith("UNCONFIGURED")


def test_plant_a_success_older_than_the_grace_is_amber(tmp_path):
    from adaptive_apex.health import deadman
    root = _root(tmp_path)
    deadman.cycle(str(root), NOW, get=lambda u, t: 200)
    r = deadman.deadman_receipt("2027-01-15", str(root), NOW + deadman.GRACE_S + 60)
    assert r.outcome == "AMBER"


def test_twin_a_recent_successful_ping_reads_green(tmp_path):
    from adaptive_apex.health import deadman
    root = _root(tmp_path)
    deadman.cycle(str(root), NOW, get=lambda u, t: 200)
    r = deadman.deadman_receipt("2027-01-15", str(root), NOW + 300)
    assert r.outcome == "GREEN"


def _calls_in_order(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    names = []
    for node in ast.walk(main):
        if isinstance(node, ast.Call):
            f = node.func
            names.append((node.lineno, getattr(f, "id", None) or getattr(f, "attr", None)))
    return [n for _, n in sorted(names)]


def test_plant_the_watcher_cycle_pings_after_its_heartbeat_and_the_nightly_reads_it():
    calls = _calls_in_order(REPO / "scripts" / "run_health_watcher.py")
    assert "_deadman_cycle" in calls
    assert calls.index("write_heartbeat") < calls.index("_deadman_cycle")
    nightly = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "deadman_receipt(run_on" in nightly
