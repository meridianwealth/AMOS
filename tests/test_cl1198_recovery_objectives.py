"""F104 / CL-1198 (R-CL1198-1, PROVISIONAL): the declared recovery objectives and what the backup
record achieves against them. Note research/R-CL1198-rpo-rto-four-steps.md; gate
scripts/mc_cl1198_recovery_objectives.py (pre-registration 8e64b812)."""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.governance import recovery_objectives as RO
from adaptive_apex.governance.backup_verdict import STALE_HOURS
from adaptive_apex.governance.live_stores import U, classify

H = 3600.0
T0 = 1_790_000_000.0


def _rec(gaps, ok=None, extra=None):
    rows, t = [], T0
    for i in range(len(gaps) + 1):
        if i:
            t += gaps[i - 1] * H
        rows.append({"kind": "run", "stamp": f"s{i:02d}", "epoch": t,
                     "copy_ok": True if ok is None else ok[i]})
    for i, k, v in extra or ():
        rows[i][k] = v
    return rows


def _all(out, key):
    return {g[key] for g in out["groups"]}


def test_plant_red_a_gap_over_the_rpo_reads_exceeded():
    rows = _rec([24, 24, 30, 24])
    out = RO.assess(rows, rows[-1]["epoch"] + H)
    assert _all(out, "worst_state") == {"EXCEEDED"}
    assert {g["worst_hours"] for g in out["groups"]} == {30.0}
    assert {g["worst_gap_ends"] for g in out["groups"]} == {"s03"}


def test_green_twin_the_same_record_at_24h_reads_met():
    rows = _rec([24, 24, 24, 24])
    out = RO.assess(rows, rows[-1]["epoch"] + H)
    assert _all(out, "worst_state") == {"MET"} and _all(out, "now_state") == {"MET"}


def test_a_stale_newest_copy_reads_exceeded_now():
    rows = _rec([24, 24])
    out = RO.assess(rows, rows[-1]["epoch"] + 27 * H)
    assert _all(out, "now_state") == {"EXCEEDED"}


def test_a_failed_or_undrillable_night_is_not_a_recovery_point():
    rows = _rec([24, 24, 24, 24], ok=[True, True, False, True, True])
    out = RO.assess(rows, rows[-1]["epoch"])
    assert {g["worst_hours"] for g in out["groups"]} == {48.0}
    rows2 = _rec([24, 24, 24], extra=[(2, "drill_ok", False)])
    assert {g["worst_hours"] for g in RO.assess(rows2, rows2[-1]["epoch"])["groups"]} == {48.0}


def test_no_recovery_point_is_said_not_defaulted():
    out = RO.assess([{"kind": "run", "stamp": "x", "epoch": T0, "copy_ok": False}], T0)
    assert _all(out, "now_state") == {"NO_RECOVERY_POINT"}
    assert _all(out, "worst_state") == {"NO_GAP_ON_RECORD"}


def test_the_rto_is_unmeasured_and_a_drill_is_only_its_lower_bound():
    rows = _rec([24, 24, 24], extra=[(1, "drill_s", 13.74), (3, "store_drill_s", 12.54)])
    out = RO.assess(rows, rows[-1]["epoch"])
    assert _all(out, "rto_state") == {"UNMEASURED"}
    assert {(g["rto_lower_bound_s"], g["rto_lower_bound_from"]) for g in out["groups"]} == {(12.54, "s03 store_drill_s")}
    for g in out["groups"]:
        numeric = [k for k, v in g.items() if "rto" in k and isinstance(v, (int, float)) and "lower_bound" not in k]
        assert numeric == []
    assert "lower bound" in RO.render(out)


def test_the_host_loss_sits_in_the_same_table_unbounded_citing_863():
    out = RO.assess(_rec([24]), T0 + 25 * H)
    assert out["host_loss"]["state"] == "UNBOUNDED" and "863" in out["host_loss"]["cite"]
    text = RO.render(out)
    assert "HOST LOSS" in text and "UNBOUNDED" in text and "863" in text


def test_an_unclassified_store_has_no_objective_and_no_group():
    probe = "data/aux/zz_cl1198_unclassified_probe.bin"
    assert classify(probe) == U
    out = RO.assess(_rec([24]), T0 + 25 * H, census=["data/tester/t1_state.jsonl", probe])
    assert out["unclassified"] == {"files": 1, "paths": [probe]}
    assert all(probe not in g["paths"] and U not in g["classes"] for g in out["groups"])
    assert "data/tester/t1_state.jsonl" in [p for g in out["groups"] for p in g["paths"]]


def test_the_provisional_rpo_is_the_existing_stale_bound_not_a_new_number():
    assert set(RO.RPO_HOURS.values()) == {float(STALE_HOURS)}
    assert "PROVISIONAL" in RO.STATUS
    covered = {c for _, cs, _ in RO.GROUPS for c in cs}
    assert U not in covered and len(covered) == 9


def test_assess_reads_no_clock_and_is_pure():
    rows = _rec([24, 24])
    snap = json.dumps(rows, sort_keys=True)
    a = RO.assess(rows, rows[-1]["epoch"] + H)
    b = RO.assess(rows, rows[-1]["epoch"] + H)
    assert a == b and json.dumps(rows, sort_keys=True) == snap


def test_the_tool_prints_the_table_over_a_tree(tmp_path, capsys):
    from tools import recovery_objectives as T
    rec = tmp_path / RO.RECORD_REL
    rec.parent.mkdir(parents=True)
    rec.write_text("\n".join(json.dumps(r) for r in _rec([24, 24])) + "\n", encoding="utf-8")
    assert T.main(["--root", str(tmp_path)]) == 0
    printed = capsys.readouterr().out
    assert "RECOVERY OBJECTIVES" in printed and "HOST LOSS" in printed
    assert T.main(["--root", str(tmp_path / "absent")]) == 1
