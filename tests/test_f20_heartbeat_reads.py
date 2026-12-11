"""F20 / CL-1352, CL-1353, CL-1378 and protocol item O1.1: how the estate's two
watcher heartbeats are written and read (research/R-CL1352-1353-1378-heartbeat-reads.md).

Each RED plant names the defect it would catch; each GREEN twin runs the same path
healthy. Every test builds its own root under tmp_path; nothing reads the live tree.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.health import watcher as W

DAY = "2026-12-10"
NOW = 1_797_000_000.0          # a fixed epoch; no clock is read


def _root(tmp_path, *, outbox_rows=None, notifier_hb=None, raw_hb=None):
    root = tmp_path / "estate"
    (root / "data" / "alerts").mkdir(parents=True)
    (root / "data" / "health").mkdir(parents=True)
    (root / "data" / "kill_switch.json").write_text(
        json.dumps({"enabled": False, "reason": "test"}), encoding="utf-8")
    (root / "data" / "compliance").mkdir(parents=True)
    (root / "data" / "compliance" / "authority_signoff.json").write_text(
        json.dumps({"authority": "test"}), encoding="utf-8")
    if outbox_rows is not None:
        (root / "data" / "alerts" / "outbox.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in outbox_rows), encoding="utf-8")
    hb = root / "data" / "alerts" / "heartbeat.json"
    if raw_hb is not None:
        hb.write_bytes(raw_hb)
    elif notifier_hb is not None:
        hb.write_text(json.dumps(notifier_hb), encoding="utf-8")
    return root


def _notifier_receipts(root, now=NOW):
    receipts, _ = W.run_cycle(DAY, now, root=str(root), health_root=str(root / "data" / "health"))
    return [r for r in receipts if r.question_id in ("WATCH.alerts_notifier", "WATCH.alerts_digest")]


SENT = [{"kind": "sent", "day": DAY}, {"kind": "digest", "day": "2026-12-09"}]


# ---------------------------------------------------------------- CL-1352
def test_red_absent_notifier_heartbeat_where_the_notifier_has_run(tmp_path):
    """RED plant: the outbox shows the notifier ran here; its heartbeat file is gone."""
    root = _root(tmp_path, outbox_rows=SENT)
    got = _notifier_receipts(root)
    assert any(r.question_id == "WATCH.alerts_notifier" and r.outcome == "RED"
               and "ABSENT" in r.detail for r in got), got


def test_red_torn_notifier_heartbeat(tmp_path):
    """RED plant: a truncated heartbeat file reads as a finding, not as 'never ran'."""
    root = _root(tmp_path, outbox_rows=SENT, raw_hb=b'{"last_cycle_ep')
    got = _notifier_receipts(root)
    assert any(r.question_id == "WATCH.alerts_notifier" and r.outcome == "RED"
               and "UNREADABLE" in r.detail for r in got), got


def test_red_non_object_notifier_heartbeat_does_not_raise(tmp_path):
    """RED plant: a JSON list used to reach ahb.get and raise out of the cycle."""
    root = _root(tmp_path, outbox_rows=SENT, raw_hb=b"[1, 2]")
    got = _notifier_receipts(root)
    assert any(r.question_id == "WATCH.alerts_notifier" and r.outcome == "RED" for r in got), got


def test_red_digest_dead_mans_switch_still_runs_without_a_heartbeat(tmp_path):
    """RED plant: no heartbeat, a notifier that has sent digests, none today after 09:00."""
    root = _root(tmp_path, outbox_rows=SENT)
    import datetime as dt
    ten_am = dt.datetime(2026, 12, 10, 10, 0).timestamp()
    got = _notifier_receipts(root, now=ten_am)
    assert any(r.question_id == "WATCH.alerts_digest" and r.outcome == "RED" for r in got), got


def test_green_fresh_root_with_no_notifier_record_reads_nothing(tmp_path):
    """GREEN twin: a root where the notifier never ran (no outbox, no heartbeat) grades nothing."""
    root = _root(tmp_path)
    assert _notifier_receipts(root) == []


def test_green_fresh_notifier_heartbeat_reads_nothing_from_the_watcher(tmp_path):
    """GREEN twin: a fresh, readable heartbeat on a root where the notifier runs raises no alarm."""
    root = _root(tmp_path, outbox_rows=SENT,
                 notifier_hb={"last_cycle_epoch": NOW - 60, "configured": False})
    assert _notifier_receipts(root) == []


# ---------------------------------------------------------------- CL-1353 / CL-1378
def _write(tmp_path, data: bytes):
    p = tmp_path / W.HEARTBEAT_BASENAME
    p.write_bytes(data)
    return str(p)


def test_red_watcher_stopped_after_the_nightly_began(tmp_path):
    """RED plant (CL-1353): the heartbeat is 40 minutes old when READ, though younger than the
    nightly's start clock. Measured against the read clock it must be RED."""
    start = NOW
    read_at = NOW + 3 * 3600
    p = _write(tmp_path, json.dumps({"last_cycle_epoch": NOW + 3 * 3600 - 40 * 60}).encode())
    r = W.watcher_heartbeat_receipt(DAY, p, read_at)
    assert r.outcome == "RED", r
    assert (read_at - (NOW + 3 * 3600 - 40 * 60)) > (start - start)


def test_green_watcher_heartbeat_fresh_at_read_time(tmp_path):
    """GREEN twin (CL-1353): written 3 minutes before the read; never a negative age."""
    p = _write(tmp_path, json.dumps({"last_cycle_epoch": NOW - 180}).encode())
    r = W.watcher_heartbeat_receipt(DAY, p, NOW)
    assert r.outcome == "GREEN", r
    assert "heartbeat_age_min=3.0" in r.inputs_note


@pytest.mark.parametrize("data", [b"", b'{"last_cycle_epo', b"[]", b'{"last_cycle_epoch": "x"}'])
def test_red_torn_or_empty_watcher_heartbeat_is_a_receipt_not_a_raise(tmp_path, data):
    """RED plant (CL-1378): an empty, torn, non-object or non-numeric heartbeat is a RED receipt,
    never an exception out of the nightly's main()."""
    r = W.watcher_heartbeat_receipt(DAY, _write(tmp_path, data), NOW)
    assert r.outcome == "RED" and "UNREADABLE" in r.detail, r


def test_red_absent_watcher_heartbeat(tmp_path):
    """The existing reading kept: no file is WATCHER NEVER RAN, RED."""
    r = W.watcher_heartbeat_receipt(DAY, str(tmp_path / "none.json"), NOW)
    assert r.outcome == "RED" and "NEVER RAN" in r.detail


def test_red_heartbeat_stamped_ahead_of_the_read_clock(tmp_path):
    """RED-side plant: a heartbeat stamped after the read reads as a clock disagreement, never GREEN."""
    p = _write(tmp_path, json.dumps({"last_cycle_epoch": NOW + 600}).encode())
    r = W.watcher_heartbeat_receipt(DAY, p, NOW)
    assert r.outcome != "GREEN", r


def test_watcher_heartbeat_writer_leaves_no_temp_and_never_truncates_in_place(tmp_path):
    """CL-1378's writer: the heartbeat goes through the kill-safe replace; the file is whole JSON."""
    W.write_heartbeat(str(tmp_path), {"last_cycle_epoch": NOW, "day": DAY})
    p = tmp_path / W.HEARTBEAT_BASENAME
    assert json.loads(p.read_text(encoding="utf-8"))["last_cycle_epoch"] == NOW
    assert sorted(os.listdir(tmp_path)) == [W.HEARTBEAT_BASENAME]


# ---------------------------------------------------------------- O1.1
def test_o11_exercise_has_a_green_receipt_on_a_healthy_night(tmp_path):
    """RED plant on HEAD (O1.1): the nightly writes WATCH.alerts_notifier GREEN when the notifier is
    fresh, so the protocol item's exercise has something to pass on."""
    root = _root(tmp_path, outbox_rows=SENT, notifier_hb={"last_cycle_epoch": NOW - 120})
    r = W.notifier_heartbeat_receipt(DAY, str(root), NOW)
    assert r.question_id == "WATCH.alerts_notifier" and r.outcome == "GREEN", r


def test_o11_stale_notifier_reads_red_in_the_nightly(tmp_path):
    root = _root(tmp_path, outbox_rows=SENT, notifier_hb={"last_cycle_epoch": NOW - 3600})
    r = W.notifier_heartbeat_receipt(DAY, str(root), NOW)
    assert r.outcome == "RED", r


def test_o11_fresh_root_reads_skipped_not_green(tmp_path):
    """GREEN-side twin: where the notifier never ran, the nightly says so (SKIPPED), never GREEN."""
    r = W.notifier_heartbeat_receipt(DAY, str(_root(tmp_path)), NOW)
    assert r.outcome == "SKIPPED", r
