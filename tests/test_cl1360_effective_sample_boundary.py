"""CL-1360 (F311-S39-T10-BOUNDARY): ARCH-06 section 39's T10 and Fix 4 section 4.2.

T10: *"passes when an object carrying nominal_n without effective_sample is rejected"*.
Fix 4 section 4.2: *"An object carrying `nominal_n` and no `effective_sample` is invalid at the
registry boundary, not merely incomplete."*

On HEAD 1b82b24c the one object carrying `nominal_n`, the S1-4 gate run artifact, accepted and
serialised `nominal_n` 147, `effective_n` None, `passed` True, and the Stage-1 reader
(`milestone_score.read_stage1_gate`) read such a stored record as a pass. The plants are that
record, written and read. The twins are the same paths with a healthy record, and the legacy
shape the reader's own tests use (a gate block with no count at all), which states no sample
size and so is not this boundary's object.
"""
import dataclasses
import json
import math
import os

import numpy as np
import pytest

from adaptive_apex.health import milestone_score as M
from adaptive_apex.scenarios.apex_gate import evaluate_apex_gate
from adaptive_apex.scenarios.gate_artifact import gate_run_artifact, write_gate_run_artifact
from adaptive_apex.scenarios.gate_scorer import score_scenario

RUN_DATE = "2026-12-24"


def _rows(n_families=3):
    out = []
    for f in range(n_families):
        for i in range(1, 5):
            out.append(score_scenario([{
                "scenario_id": f"X{f}-{i}", "family_id": f"X{f}",
                "class1": False, "class2": False, "class3": False,
                "class4_fatal": False, "class5": False, "refusal_reason": None,
            }]))
    return out


def _gate(**change):
    g = evaluate_apex_gate(_rows(), rng=np.random.default_rng(46))
    return dataclasses.replace(g, **change) if change else g


def _store(root, block, day="2026-12-18"):
    p = os.path.join(root, "data", "gate", f"m14_gate_run_{day}.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"gate": block}, fh)
    return p


_HEALTHY = {"passed": True, "reasons": [], "nominal_n": 147, "effective_n": 66.81818181818181,
            "design_effect": 2.2, "icc_criterion": 0.4}


# --------------------------------------------------------------- the writer boundary

def test_plant_the_artifact_refuses_a_nominal_count_without_its_effective_count():
    """The row's own plant: nominal_n 147, effective_n None, passed True."""
    g = _gate(nominal_n=147, effective_n=None, passed=True, reasons=[])
    with pytest.raises(ValueError, match="effective_n"):
        gate_run_artifact(g, (), None, run_date=RUN_DATE)


def test_plant_a_refused_artifact_writes_no_file(tmp_path):
    g = _gate(effective_n=None)
    with pytest.raises(ValueError, match="effective_n"):
        write_gate_run_artifact(g, run_date=RUN_DATE, root=tmp_path)
    assert not list(tmp_path.rglob("m14_gate_run_*.json"))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0, "66.8", True])
def test_plant_an_effective_count_that_is_not_a_finite_non_negative_number_is_refused(bad):
    with pytest.raises(ValueError, match="effective_n"):
        gate_run_artifact(_gate(effective_n=bad), run_date=RUN_DATE)


def test_plant_an_effective_count_without_its_deflation_basis_is_refused():
    """Fix 4 section 4.1 records the basis so the count can be challenged (section 6.1)."""
    with pytest.raises(ValueError, match="design_effect"):
        gate_run_artifact(_gate(design_effect=None), run_date=RUN_DATE)


def test_twin_a_gate_as_built_writes_and_round_trips(tmp_path):
    g = _gate()
    path = write_gate_run_artifact(g, run_date=RUN_DATE, root=tmp_path)
    block = json.loads(path.read_text(encoding="utf-8"))["gate"]
    assert block["nominal_n"] == g.nominal_n and block["effective_n"] == g.effective_n
    assert math.isfinite(block["effective_n"]) and block["design_effect"] == g.design_effect


def test_twin_an_effective_count_of_zero_is_a_measurement_not_an_absence():
    doc = gate_run_artifact(_gate(effective_n=0.0, passed=False), run_date=RUN_DATE)
    assert doc["gate"]["effective_n"] == 0.0


# --------------------------------------------------------------- the reader boundary

def test_plant_the_stage1_reader_refuses_a_stored_pass_without_its_effective_count(tmp_path):
    """A hand-built or older-writer record must not reach a Stage-1 verdict as a pass."""
    _store(str(tmp_path), dict(_HEALTHY, effective_n=None))
    with pytest.raises(ValueError, match="effective_n"):
        M.read_stage1_gate(str(tmp_path), "2026-12-24", "m4")


def test_plant_a_stored_count_with_the_effective_key_absent_is_refused(tmp_path):
    block = dict(_HEALTHY)
    del block["effective_n"]
    _store(str(tmp_path), block)
    with pytest.raises(ValueError, match="effective_n"):
        M.read_stage1_gate(str(tmp_path), "2026-12-24", "m4")


def test_plant_the_reader_refusal_names_the_record_and_is_the_boundary_error(tmp_path):
    """`milestone_score.score` turns a raising reader into READER_ERROR plus an integrity line
    carrying the exception (existing code); the refusal must be the boundary's own error and
    name the stored file, so that line says WHICH record is invalid."""
    _store(str(tmp_path), dict(_HEALTHY, effective_n=None))
    with pytest.raises(ValueError) as caught:
        M.read_stage1_gate(str(tmp_path), "2026-12-24", "m4")
    assert type(caught.value).__name__ == "EffectiveSampleAbsent"
    assert "data/gate/m14_gate_run_2026-12-18.json" in str(caught.value)


def test_twin_a_healthy_stored_pass_still_reads_as_before(tmp_path):
    _store(str(tmp_path), dict(_HEALTHY))
    r = M.read_stage1_gate(str(tmp_path), "2026-12-24", "m4")
    assert r.state == M.UNMEASURED and "NOT SATISFIABLE" in r.detail


def test_twin_a_block_that_states_no_count_is_not_this_boundarys_object(tmp_path):
    _store(str(tmp_path), {"passed": False, "reasons": ["run x"]})
    r = M.read_stage1_gate(str(tmp_path), "2026-12-24", "m4")
    assert r.state == M.NOT_MET and "run x" in r.detail


# --------------------------------------------------------------- the boundary itself

def test_the_boundary_reads_mappings_and_objects_alike():
    from adaptive_apex.governance import effective_sample as ES
    assert ES.missing_effective_sample({"nominal_n": 5, "effective_n": 2.0}) == []
    assert ES.missing_effective_sample({"effective_n": None}) == []  # no count stated
    ns = type("R", (), {"nominal_n": 5, "effective_n": None})()
    assert ES.missing_effective_sample(ns) == ["effective_n is None"]
    with pytest.raises(ES.EffectiveSampleAbsent):
        ES.require_effective_sample(ns, where="t")
