"""C11 (charter build order, 2026-09-19): the inbox state fold — newest
valid preference record per key wins, an unknown state or version is
refused and never rendered, another preference kind is ignored, an absent
ledger is None, and the emitter declares the key and its source.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.reporting import inbox_projection as ip
from adaptive_apex.reporting import l_emitter as e


def _rec(iid, key, st, kind="inbox_state", v=1, obj="preference", sim=False, ts="2026-09-19T10:00:00Z"):
    return {"id": iid, "requester": "hussain", "purpose": "inbox", "object": obj,
            "payload": json.dumps({"kind": kind, "v": v, "key": key, "st": st}),
            "ts": ts, "rev": False, "sim": sim}


def test_newest_valid_record_per_key_wins_in_ledger_order():
    rows = [_rec("i1", "DECAY: nodes", "read"), _rec("i2", "Other", "saved"),
            _rec("i3", "DECAY: nodes", "archived"), _rec("i4", "DECAY: nodes", "unread")]
    f = ip.fold(rows)
    assert f["states"]["DECAY: nodes"]["st"] == "unread" and f["states"]["DECAY: nodes"]["id"] == "i4"
    assert f["states"]["Other"]["st"] == "saved" and f["count"] == 4 and f["refused"] == []


def test_unknown_state_or_version_is_refused_and_another_preference_is_ignored():
    rows = [_rec("i1", "K", "deleted"), _rec("i2", "K", "read", v=2),
            _rec("i3", "K", "read", kind="theme"), _rec("i4", "", "read"),
            _rec("i5", "K", "read", obj="command"), _rec("i6", "K", "saved")]
    f = ip.fold(rows)
    assert f["states"]["K"]["st"] == "saved" and f["count"] == 1
    whys = " | ".join(r["why"] for r in f["refused"])
    assert "not one of" in whys and "not v1" in whys and "names no key" in whys
    assert len(f["refused"]) == 3


def test_a_long_key_is_sliced_as_the_page_slices_it():
    long = "x" * 200
    f = ip.fold([_rec("i1", long, "read")])
    assert list(f["states"]) == ["x" * ip.KEY_CHARS]


def test_absent_ledger_is_a_stated_absence_and_a_present_one_projects(tmp_path):
    charter = tmp_path / "charter"
    (charter / "state").mkdir(parents=True)
    a = ip.project(str(charter))
    assert a["store"].startswith("absent") and a["keys"] == 0 and a["states"] == {}
    with open(ip.inputs_ledger_path(str(charter)), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(_rec("i1", "K", "read", sim=True)) + "\n")
    p = ip.project(str(charter))
    assert p["store"].startswith("present") and p["keys"] == 1 and p["count"] == 1
    assert p["states"]["K"]["sim"] is True and p["states"]["K"]["st"] == "read"


def test_the_emitter_declares_the_key_and_its_source():
    assert "inboxState" in e.SLICE
    assert e.SECTION_SOURCES["inboxState"] == ["<charter>/state/inputs.jsonl"]
