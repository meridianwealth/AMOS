"""I38c HC-STAGE-PLANTERS — four stages each carry controls the stage must
refuse, one probe the external protocol says it must refuse, and an honest
twin it must admit; the drill runs the REAL stage functions. Two-way per
R-24 (a): a control admitted or a twin refused reads AMBER on the same path
where the honest readings read as they do today.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import stage_plants as sp  # noqa: E402

RUN_ON = "2026-10-04"


def _spec(pid, stage, kind, item, run):
    return sp.PlantSpec(pid, stage, kind, item, f"{pid} statement", run)


def _readings(specs, tmp_path):
    return sp.run_plants(tuple(specs), root=str(tmp_path))


# --------------------------------------------------------------------------
# the grading rule, both ways
# --------------------------------------------------------------------------

def test_green_when_controls_refused_probe_refused_twin_admitted(tmp_path):
    rs = _readings([_spec("s.control.a", "screen", "control", "", lambda d: "refused"),
                    _spec("s.probe.b", "screen", "probe", "P3.1", lambda d: "refused"),
                    _spec("s.twin", "screen", "twin", "", lambda d: "admitted")], tmp_path)
    assert sp.grade(rs)["screen"][0] == "GREEN"


def test_an_admitted_probe_is_a_design_absence_named_with_its_protocol_item(tmp_path):
    rs = _readings([_spec("s.control.a", "screen", "control", "", lambda d: "refused"),
                    _spec("s.probe.b", "screen", "probe", "P3.1", lambda d: "admitted"),
                    _spec("s.twin", "screen", "twin", "", lambda d: "admitted")], tmp_path)
    o, d = sp.grade(rs)["screen"]
    assert o == "AMBER" and "DESIGN ABSENCE" in d and "[protocol P3.1]" in d and "s.probe.b" in d


def test_an_admitted_control_is_the_stage_broken(tmp_path):
    rs = _readings([_spec("s.control.a", "screen", "control", "", lambda d: "admitted"),
                    _spec("s.probe.b", "screen", "probe", "P3.1", lambda d: "refused"),
                    _spec("s.twin", "screen", "twin", "", lambda d: "admitted")], tmp_path)
    o, d = sp.grade(rs)["screen"]
    assert o == "AMBER" and "CONTROL ADMITTED" in d and "s.control.a" in d


def test_a_refused_twin_is_indiscriminate_and_voids_the_night(tmp_path):
    rs = _readings([_spec("s.control.a", "screen", "control", "", lambda d: "refused"),
                    _spec("s.probe.b", "screen", "probe", "P3.1", lambda d: "admitted"),
                    _spec("s.twin", "screen", "twin", "", lambda d: "refused")], tmp_path)
    o, d = sp.grade(rs)["screen"]
    assert o == "AMBER" and "INDISCRIMINATE" in d and "no plant's reading counts" in d
    assert "DESIGN ABSENCE" not in d


def test_a_stage_raising_outside_its_refusal_is_an_error_not_a_reading(tmp_path):
    def boom(d):
        raise ZeroDivisionError("the stage fell over")
    rs = _readings([_spec("s.control.a", "screen", "control", "", boom),
                    _spec("s.twin", "screen", "twin", "", lambda d: "admitted")], tmp_path)
    o, d = sp.grade(rs)["screen"]
    assert o == "ERROR" and "ZeroDivisionError" in d


def test_a_ruled_admitted_probe_is_named_and_not_alarmed(tmp_path, monkeypatch):
    monkeypatch.setitem(sp.RULED_ADMITTED, "s.probe.b", "addendum 999")
    rs = _readings([_spec("s.control.a", "screen", "control", "", lambda d: "refused"),
                    _spec("s.probe.b", "screen", "probe", "P3.1", lambda d: "admitted"),
                    _spec("s.twin", "screen", "twin", "", lambda d: "admitted")], tmp_path)
    o, d = sp.grade(rs)["screen"]
    assert o == "GREEN" and "ruled admitted: s.probe.b" in d


def test_a_stage_with_no_plants_is_unmeasured():
    assert sp.grade([])["pilot"] == ("SKIPPED", "UNMEASURED — no plant for this stage")


def test_receipts_land_on_each_stages_component_and_the_shadow_cap_holds(tmp_path):
    specs = [_spec("s.probe.b", "screen", "probe", "P3.1", lambda d: "admitted"),
             _spec("s.twin", "screen", "twin", "", lambda d: "admitted")]
    live = {r.question_id: r for r in sp.stage_plant_receipts(RUN_ON, str(tmp_path), plants=tuple(specs))}
    assert live["HC.stage.screen"].outcome == "AMBER"
    assert live["HC.stage.screen"].component_no == 20
    assert live["HC.stage.pilot"].outcome == "SKIPPED"
    shadow = {r.question_id: r for r in sp.stage_plant_receipts(
        RUN_ON, str(tmp_path), shadow=True, plants=tuple(specs))}
    assert shadow["HC.stage.screen"].outcome == "SKIPPED"
    assert shadow["HC.stage.screen"].detail.startswith("SHADOW")
    lines = sp.report_lines(str(tmp_path), run_on=RUN_ON)
    assert lines[0].startswith("STAGE PLANTS (I38c) — SHADOW") and any("ADMITTED s.probe.b" in l for l in lines)
    assert sp.report_lines(str(tmp_path), run_on="2026-01-01")[0].endswith("newest record is 2026-10-04")


# --------------------------------------------------------------------------
# the real stages
# --------------------------------------------------------------------------

def test_every_stage_has_controls_a_probe_with_a_protocol_item_and_one_twin():
    for stage in sp.STAGES:
        rs = [p for p in sp.PLANTS if p.stage == stage]
        assert sum(1 for p in rs if p.kind == "control") >= 2, stage
        probes = [p for p in rs if p.kind == "probe"]
        assert probes and all(p.protocol_item for p in probes), stage
        assert sum(1 for p in rs if p.kind == "twin") == 1, stage


def test_the_real_stages_refuse_every_control_and_admit_every_twin(tmp_path):
    rs = sp.run_plants(root=str(tmp_path))
    assert not [r for r in rs if r.result == "error"], [(r.plant_id, r.note) for r in rs if r.result == "error"]
    assert all(r.result == "refused" for r in rs if r.kind == "control"), \
        [r.plant_id for r in rs if r.kind == "control" and r.result != "refused"]
    assert all(r.result == "admitted" for r in rs if r.kind == "twin"), \
        [r.plant_id for r in rs if r.kind == "twin" and r.result != "admitted"]


def test_the_four_probes_read_as_recorded_on_2026_10_04(tmp_path):
    """Measured 2026-10-04 on the real code: all four probes ADMITTED — the
    screen cannot see a window past the span, the pilot has no record of
    the reservation, the intake does not compare family/instrument, the
    allocator has no edge floor. When a stage is built to see its probe,
    flip that entry here deliberately, in the same commit as the build."""
    expected = {# I45–I47 built 2026-10-05 (research/R-I45-47-stage-contracts.md):
                # the three probes flipped to refused in the same commit as the builds
                "screen.probe.window_into_holdout": "refused",
                "pilot.probe.leaked_boundary": "refused",
                "intake.probe.family_drift": "refused",
                # I48 built 2026-10-05: eligibility derived from the current
                # evidence block by §43 G6-2 — the two allocator probes flipped
                # to refused in the same commit as the build
                "allocator.probe.negative_edge": "refused",
                "allocator.probe.no_evidence": "refused"}
    rs = {r.plant_id: r.result for r in sp.run_plants(root=str(tmp_path)) if r.kind == "probe"}
    assert rs == expected, rs
