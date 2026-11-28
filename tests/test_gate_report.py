"""CL-204 (F22 `HARNESS-HYGIENE`, 2026-10-09): a gate run never replaces the
record a ledger addendum cites. A run writes scratch; a record is a NEW file
under `artifacts/`, created exclusively."""

import ast
import json
import pathlib

import pytest

from adaptive_apex.governance import gate_report

REPO = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture()
def estate(tmp_path, monkeypatch):
    monkeypatch.setattr(gate_report, "REPO", tmp_path)
    monkeypatch.setattr(gate_report, "ARTIFACTS", tmp_path / "artifacts")
    monkeypatch.setattr(gate_report.tempfile, "gettempdir", lambda: str(tmp_path / "tmp"))
    (tmp_path / "artifacts").mkdir()
    return tmp_path


def test_a_run_without_record_writes_scratch_and_touches_no_artifact(estate):
    out = gate_report.write_report({"v": 1}, "mc_x.json")
    assert out == estate / "tmp" / "amos_gate_runs" / "mc_x.json"
    assert json.loads(out.read_text(encoding="utf-8")) == {"v": 1}
    assert list((estate / "artifacts").iterdir()) == []
    gate_report.write_report({"v": 2}, "mc_x.json")          # scratch is its own
    assert json.loads(out.read_text(encoding="utf-8")) == {"v": 2}


def test_a_record_is_written_once_and_never_replaced(estate):
    rec = "artifacts/mc_x_2026-10-09.json"
    out = gate_report.write_report({"verdict": "GREEN"}, "mc_x.json", record=rec)
    before = out.read_bytes()
    with pytest.raises(gate_report.RecordExists):
        gate_report.write_report({"verdict": "RED"}, "mc_x.json", record=rec)
    assert out.read_bytes() == before


def test_a_record_outside_artifacts_is_refused(estate):
    with pytest.raises(ValueError, match="under artifacts"):
        gate_report.write_report({}, "mc_x.json", record="data/health/x.json")
    assert not (estate / "data").exists()


@pytest.mark.parametrize("gate", ["scripts/mc_loop_stage_noop.py",
                                  "scripts/mc_f22_harness_hygiene.py"])
def test_the_gates_write_through_it_and_never_to_their_artifact(gate):
    """By AST: no call writes the gate's ARTIFACT constant directly, and the
    report goes through `write_report` with the `--record` value."""
    tree = ast.parse((REPO / gate).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in ("write_text", "write_bytes", "open"):
            base = node.func.value
            assert not (isinstance(base, ast.Name) and base.id == "ARTIFACT"), \
                f"{gate}:{node.lineno} writes ARTIFACT directly"
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", getattr(n.func, "attr", "")) == "write_report"]
    assert calls and any(k.arg == "record" for k in calls[0].keywords)
