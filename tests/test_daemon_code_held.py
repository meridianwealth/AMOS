"""CL-288 (F22 third fold, 2026-10-16): `HC.daemon_code` tells a loop the
deploy gate is deliberately holding from one that failed to restart.

A fake manager stands in for `scripts/daemon_manager.py`; the deploy gate's
record is written under tmp_path. Nothing here reads the estate's daemons.
"""
from __future__ import annotations

import json
import types

from adaptive_apex.health.daemon_code import daemon_code_receipt


def _manager(tmp_path, rec, fp_disk="disk"):
    dm = types.SimpleNamespace()
    dm.ROOT = str(tmp_path)
    dm.LOOPS = {"creation": None}
    dm._read_pid = lambda name: dict(rec)
    dm._source_fingerprint = lambda name: fp_disk
    dm._watched = lambda name: []
    return dm


def _decisions(tmp_path, *rows):
    d = tmp_path / "data" / "daemon"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "deploy_decisions.jsonl", "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps({"loop": "creation", **r}) + "\n")


REC = {"source_fp": "running", "started_at": 0, "git_commit": "c1"}


def test_a_hold_begun_today_is_named_and_not_stale(tmp_path):
    _decisions(tmp_path, {"action": "DEFER_UNCOMMITTED", "fp_running": "running",
                          "fp_disk": "disk", "at": "2026-10-16T13:40:22+00:00"})
    r = daemon_code_receipt("2026-10-16", manager=_manager(tmp_path, REC))
    assert r.outcome == "GREEN" and "deliberately held today" in r.detail


def test_a_hold_that_survived_a_nightly_stays_amber_as_a_hold(tmp_path):
    _decisions(tmp_path,
               {"action": "DEFER_UNCOMMITTED", "fp_running": "running", "fp_disk": "x",
                "at": "2026-10-14T09:00:00+00:00"},
               {"action": "DEFER_UNCOMMITTED", "fp_running": "running", "fp_disk": "disk",
                "at": "2026-10-16T08:00:00+00:00"})
    r = daemon_code_receipt("2026-10-16", manager=_manager(tmp_path, REC))
    assert r.outcome == "AMBER" and "held by the deploy gate since 2026-10-14" in r.detail


def test_a_mismatch_the_gate_does_not_account_for_is_amber_as_before(tmp_path):
    """The plant: no hold on record (or a hold about other fingerprints)."""
    _decisions(tmp_path, {"action": "DEFER_UNCOMMITTED", "fp_running": "running",
                          "fp_disk": "older", "at": "2026-10-16T13:40:22+00:00"})
    r = daemon_code_receipt("2026-10-16", manager=_manager(tmp_path, REC))
    assert r.outcome == "AMBER"
    assert "has not been restarted" in r.detail or "different set of files" in r.detail


def test_a_restart_the_gate_allowed_but_that_did_not_happen_is_amber(tmp_path):
    _decisions(tmp_path, {"action": "RESTART", "fp_running": "running",
                          "fp_disk": "disk", "at": "2026-10-16T13:40:22+00:00"})
    r = daemon_code_receipt("2026-10-16", manager=_manager(tmp_path, REC))
    assert r.outcome == "AMBER"


def test_the_twin_on_current_code_is_green_with_no_hold(tmp_path):
    r = daemon_code_receipt("2026-10-16", manager=_manager(tmp_path, REC, fp_disk="running"))
    assert r.outcome == "GREEN" and "held" not in r.detail
