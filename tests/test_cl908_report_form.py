"""CL-908 (F91-SESSION-ACCOUNTABILITY): `tools/assignments.py report` names the
form its `--file` must take, and refuses any other by name.

The verb read `--file` as a JSON object keyed by `assignments.SECTIONS` and said
so nowhere: `--help` printed `--file FILE` with no description, and a file of
the five sections written as headed text ended in a bare
`json.decoder.JSONDecodeError` traceback (A6, 2026-11-20), so the report was
not recorded and the close read H as missing. A key spelled otherwise (say
`still open`) was dropped in silence, and the refusal that followed named only
the section it then lacked. Now `--help` names the form and the keys, and a
file that is not a JSON object, or that carries a key outside the form, is
REFUSED with the form named (exit 1, nothing written).

Each plant has a GREEN twin on the same path. research/R-CL1000-close-verifier-five-rows.md.
"""
from __future__ import annotations

import importlib.util as _ilu
import json
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import session_binding as SB

ROOT = Path(__file__).resolve().parents[1]
GOOD = {"landed": "x", "rulings": "none", "provisionals": "none", "still_open": "none", "suite": "5/5",
        "tests": ["tests/test_x.py"]}


def _tool():
    spec = _ilu.spec_from_file_location("_tool_assignments_cl908", ROOT / "tools" / "assignments.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def asg(monkeypatch):
    mod = _tool()
    monkeypatch.setattr(SB, "actor_refusal", lambda *a, **k: None)
    calls = []
    monkeypatch.setattr(mod.AS, "record_handoff", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(mod, "_ask_readiness", lambda body: None)
    mod.calls = calls
    return mod


def _run(asg, tmp_path, text, capsys):
    f = tmp_path / "report.any"
    f.write_text(text, encoding="utf-8")
    rc = asg.main(["report", "F1-X", "--session", "A2", "--by", "amos-assistant", "--file", str(f)])
    return rc, capsys.readouterr().out


def test_plant_a_headed_text_report_is_refused_with_the_form_named(asg, tmp_path, capsys):
    rc, out = _run(asg, tmp_path, "## LANDED\nx\n## FOR HUSSAIN — RULINGS\nnone\n", capsys)
    assert rc == 1 and "REFUSED" in out
    assert "JSON object" in out and all(s in out for s in AS.SECTIONS)
    assert asg.calls == []


def test_plant_a_json_list_is_refused_with_the_form_named(asg, tmp_path, capsys):
    rc, out = _run(asg, tmp_path, json.dumps([GOOD]), capsys)
    assert rc == 1 and "JSON object" in out and asg.calls == []


def test_plant_a_key_outside_the_form_is_named_not_dropped(asg, tmp_path, capsys):
    body = dict(GOOD)
    body["still open"] = body.pop("still_open")
    rc, out = _run(asg, tmp_path, json.dumps(body), capsys)
    assert rc == 1 and "'still open'" in out and asg.calls == []


def test_twin_a_json_object_keyed_by_the_sections_is_recorded(asg, tmp_path, capsys):
    rc, out = _run(asg, tmp_path, json.dumps(GOOD), capsys)
    assert rc == 0 and "REPORT RECORDED" in out
    (_a, k), = asg.calls
    assert k["sections"] == {s: GOOD[s] for s in AS.SECTIONS} and k["tests"] == ["tests/test_x.py"]


def test_plant_help_names_the_form_and_every_key(capsys):
    with pytest.raises(SystemExit):
        _tool().main(["report", "--help"])
    out = " ".join(capsys.readouterr().out.split())
    assert "JSON object" in out and all(s in out for s in AS.SECTIONS) and "tests" in out
