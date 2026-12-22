"""F327 / CL-1409, R-CL1409-1 (PROVISIONAL, O2R): the manual lane's writer.

research/R-CL1409-1-lane-writer.md section 8. A PIN, PARK or LIFT is written only on a ruling by Hussain on
the COMMITTED ledger that names the patch and the act, once per (authority, patch, act), through
`FabricLedger.append`; a LIFT returns the patch to neutral; the table's lane block names the authority.

Plants (RED on HEAD 018ab6d4: `tools/manual_lane.py` and `FabricEvent.LIFT` do not exist):
  P1 free-text --by writes nothing           P2 a ruling about another patch writes nothing
  P3 a ruling for another act writes nothing  P4 a second use of one authority writes nothing
  P5 a LIFT drops the patch from the lane     P6 the table's lane block names the authority
Twin: a ruling that names the patch and the act writes exactly one row, carrying reason and authority.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from adaptive_apex.prospecting.emission import manual_lane_state
from adaptive_apex.prospecting.fabric_ledger import FabricEvent, FabricLedger

REPO = Path(__file__).resolve().parents[1]
PATCH, OTHER = "equity/US/tech", "equity/US/energy"
ON = "2026-12-11"


def _tool():
    spec = importlib.util.spec_from_file_location("manual_lane_tool", REPO / "tools" / "manual_lane.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["manual_lane_tool"] = mod
    spec.loader.exec_module(mod)
    return mod


LEDGER = "\n".join([
    "# ledger", "",
    f"## Addendum 2001 — R-LANE-1 RULED by Hussain: pin {PATCH}", "",
    f"RULINGS: R-LANE-1 RULED by Hussain, *\"pin it\"* (pin {PATCH} on the manual lane)", "",
    f"## Addendum 2002 — R-LANE-2 RULED by Hussain: park {OTHER}", "",
    f"RULINGS: R-LANE-2 RULED by Hussain, *\"park that one\"* (park {OTHER})", "",
    f"## Addendum 2003 — R-LANE-3 RULED by Hussain: lift {PATCH}", "",
    f"RULINGS: R-LANE-3 RULED by Hussain, *\"lift it\"* (lift {PATCH} back to neutral)", "",
])


def _write(tmp_path, act, patch, by, reason="his one-line reason"):
    tool = _tool()
    return tool.write_lane(act=act, patch=patch, reason=reason, by=by, on=ON,
                           ledger_path=tmp_path / "ledger.jsonl", ledger_text=LEDGER)


def _rows(tmp_path):
    return [e for e in FabricLedger.read_all(tmp_path / "ledger.jsonl")
            if e.event.value in ("PIN", "PARK", "LIFT")]


def test_twin_a_ruling_naming_patch_and_act_writes_one_row(tmp_path):
    out = _write(tmp_path, "pin", PATCH, "R-LANE-1")
    assert out.written, out.reason
    (row,) = _rows(tmp_path)
    assert row.event is FabricEvent.PIN and row.patch_id == PATCH
    assert row.reason == "his one-line reason"
    assert "R-LANE-1" in row.findings and "pin it" in row.findings
    assert manual_lane_state(tmp_path / "ledger.jsonl")[PATCH].event is FabricEvent.PIN


def test_plant_p1_free_text_by_writes_nothing(tmp_path):
    out = _write(tmp_path, "pin", PATCH, "Hussain")
    assert not out.written and "not a ruling id" in out.reason
    assert _rows(tmp_path) == []


def test_plant_p2_a_ruling_about_another_patch_writes_nothing(tmp_path):
    out = _write(tmp_path, "park", PATCH, "R-LANE-2")
    assert not out.written and PATCH in out.reason
    assert _rows(tmp_path) == []


def test_plant_p3_a_ruling_for_another_act_writes_nothing(tmp_path):
    out = _write(tmp_path, "park", PATCH, "R-LANE-1")
    assert not out.written and "park" in out.reason
    assert _rows(tmp_path) == []


def test_plant_p4_a_second_use_of_one_authority_writes_nothing(tmp_path):
    assert _write(tmp_path, "pin", PATCH, "R-LANE-1").written
    out = _write(tmp_path, "pin", PATCH, "R-LANE-1")
    assert not out.written and "already" in out.reason
    assert len(_rows(tmp_path)) == 1


def test_plant_p5_a_lift_returns_the_patch_to_neutral(tmp_path):
    assert _write(tmp_path, "pin", PATCH, "R-LANE-1").written
    out = _write(tmp_path, "lift", PATCH, "R-LANE-3")
    assert out.written, out.reason
    assert PATCH not in manual_lane_state(tmp_path / "ledger.jsonl")


def test_twin_a_lift_with_nothing_in_force_writes_nothing(tmp_path):
    out = _write(tmp_path, "lift", PATCH, "R-LANE-3")
    assert not out.written and "nothing" in out.reason
    assert _rows(tmp_path) == []


def test_twin_a_blank_reason_writes_nothing(tmp_path):
    out = _write(tmp_path, "pin", PATCH, "R-LANE-1", reason="  ")
    assert not out.written
    assert _rows(tmp_path) == []


def test_plant_p6_the_table_lane_block_names_the_authority(tmp_path):
    from tests.test_cl1409_lane_shown_and_prescreen_record import _tick
    assert _write(tmp_path, "pin", "equity/US/tech", "R-LANE-1").written
    t = _tick(tmp_path)
    lane = {m["patch_id"]: m for m in t.manual_lane}
    assert "R-LANE-1" in lane["equity/US/tech"]["authority"]


def test_twin_an_uncommitted_ledger_is_refused_by_the_cli(tmp_path, monkeypatch):
    tool = _tool()
    monkeypatch.setattr(tool, "committed_ledger", lambda root: None)
    rc = tool.main(["pin", PATCH, "--reason", "r", "--by", "R-LANE-1", "--on", ON,
                    "--ledger", str(tmp_path / "ledger.jsonl")])
    assert rc == 2
    assert _rows(tmp_path) == []
