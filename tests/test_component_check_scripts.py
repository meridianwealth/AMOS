"""C2 (charter build order, 2026-09-19): the two on-demand runners behind
the crew page's "Run a check now" (CMD-007) and the component lab's
"Check" (CMD-008). A component check evaluates the health checker's own
monitors for one component and files receipts marked as a manual check;
a module self-test runs the tests that import the module and reports an
un-imported module as UNTESTED, never passed.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(REPO, "scripts", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_component_check_files_manual_receipts_and_a_summary(tmp_path):
    rc = _load("run_component_check")
    hr = str(tmp_path / "health")
    s = rc.check_component(34, "2026-09-19", now=1_800_000_000.0,
                           root=str(tmp_path), health_root=hr)
    assert s["component"] == 34 and s["label"] == "T0 parity runner"
    assert s["loop"] == "TESTING LOOP" and s["monitors"] >= 1
    assert s["word"] in ("fine", "watch", "failing", "not graded")
    assert os.path.exists(os.path.join(hr, "component_checks", "c34_2026-09-19.json"))
    rows = [json.loads(l) for l in open(os.path.join(hr, "harness_ledger.jsonl"), encoding="utf-8")]
    assert len(rows) == s["monitors"]
    assert all(r["component_no"] == 34 and r["run_on"] == "2026-09-19"
               and r["inputs_note"].startswith("manual check (CMD-007)")
               and r["question_id"].startswith("Q34.") for r in rows)


def test_component_check_refuses_an_unknown_component(tmp_path):
    rc = _load("run_component_check")
    try:
        rc.check_component(51, "2026-09-19", now=0.0, root=str(tmp_path),
                           health_root=str(tmp_path / "h"))
    except SystemExit as ex:
        assert "not one of the spec" in str(ex)
    else:
        raise AssertionError("component 51 was accepted")


def _tree(tmp_path, with_test=True):
    (tmp_path / "adaptive_apex" / "zone").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "adaptive_apex" / "zone" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "adaptive_apex" / "zone" / "thing.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    if with_test:
        (tmp_path / "tests" / "test_thing.py").write_text(
            "from adaptive_apex.zone import thing\n\n\ndef test_f():\n    assert thing.f() == 1\n",
            encoding="utf-8")
    (tmp_path / "tests" / "test_other.py").write_text(
        "# adaptive_apex.zone.thing is only MENTIONED here\n\n\ndef test_o():\n    assert True\n",
        encoding="utf-8")


def test_module_selftest_runs_the_importing_tests_only(tmp_path):
    st = _load("run_module_selftest")
    _tree(tmp_path)
    s = st.selftest("zone/thing.py", "2026-09-19", root=str(tmp_path),
                    out_dir=str(tmp_path / "out"), timeout_s=120)
    assert s["tests"] == ["tests/test_thing.py"]        # the comment mention does not count
    assert s["verdict"] == "passed" and s["passed"] == 1 and s["rc"] == 0
    assert s["seed"] is None and "no seed" in s["seed_note"]
    assert os.path.exists(os.path.join(str(tmp_path), "out", "zone_thing_2026-09-19.json"))


def test_module_selftest_reports_an_unimported_module_as_untested(tmp_path):
    st = _load("run_module_selftest")
    _tree(tmp_path, with_test=False)
    s = st.selftest("adaptive_apex/zone/thing.py", "2026-09-19", root=str(tmp_path),
                    out_dir=str(tmp_path / "out"), timeout_s=60)
    assert s["verdict"] == "untested" and s["tests"] == [] and s["rc"] is None
    assert "not a pass" in s["detail"]


def test_module_selftest_refuses_a_module_outside_the_package(tmp_path):
    st = _load("run_module_selftest")
    _tree(tmp_path)
    for bad in ("../tests/test_thing.py", "zone/missing.py", "zone/thing"):
        try:
            st.selftest(bad, "2026-09-19", root=str(tmp_path),
                        out_dir=str(tmp_path / "out"), timeout_s=10)
        except SystemExit as ex:
            assert "absent under adaptive_apex/" in str(ex)
        else:
            raise AssertionError(bad + " was accepted")
