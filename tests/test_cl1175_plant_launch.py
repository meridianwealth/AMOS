"""F20 / CL-1175: the weekly sealed-plant harness made no seed after 2026-11-08, and said nothing.

Two defects, measured (research/R-CL1175-plant-harness-silent.md): `scripts/plant_strategies.py`
imported the package above its own `sys.path` insert (2026-11-18), so every launch raised at
import; and a DETACHED_PROCESS child writes nothing to the log the launcher redirects, so the
traceback was lost on every run. RED plants and GREEN twins below; the launches go to tmp_path
and a fake repo root, never to the live tree.
"""
from __future__ import annotations

import ast
import glob
import os
import subprocess
import sys
import time

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_red_plant_strategies_imports_when_run_by_path():
    """RED on HEAD: run by path, as the harness runs it, the script raised ModuleNotFoundError."""
    r = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "plant_strategies.py"), "--help"],
                       cwd=REPO, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-400:]
    assert "usage:" in r.stdout


def _imports_package_before_path(path: str):
    tree = ast.parse(open(path, encoding="utf-8").read())
    first_imp = first_ins = None
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) and first_imp is None:
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            if any(m.split(".")[0] == "adaptive_apex" for m in mods):
                first_imp = node.lineno
        if first_ins is None and ("sys.path.insert" in ast.unparse(node) or "sys.path.append" in ast.unparse(node)):
            first_ins = node.lineno
    return first_imp is not None and first_ins is not None and first_imp < first_ins


def test_red_no_script_imports_the_package_above_its_own_path_insert():
    """The census, held at zero: a script that inserts the repo on sys.path must do it before its
    first top-level package import, or it cannot run by path (CL-1175's cause, in any script)."""
    bad = [os.path.relpath(p, REPO) for p in sorted(glob.glob(os.path.join(REPO, "scripts", "*.py")))
           if _imports_package_before_path(p)]
    assert bad == [], bad


def _fake_repo(tmp_path, body: str):
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "plant_strategies.py").write_text(body, encoding="utf-8")
    return root


def _wait_for(path, word, timeout=60.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if os.path.exists(path) and word in open(path, encoding="utf-8", errors="replace").read():
            return open(path, encoding="utf-8", errors="replace").read()
        time.sleep(0.5)
    return open(path, encoding="utf-8", errors="replace").read() if os.path.exists(path) else ""


@pytest.mark.skipif(os.name != "nt", reason="the detached launch is the Windows estate's")
def test_red_a_failing_harness_is_named_in_its_own_log(tmp_path):
    """RED on HEAD: the log stayed 0 bytes. The failure must be in the log, in the script's words."""
    from adaptive_apex.health.plant_weekly import launch_harness
    root = _fake_repo(tmp_path, "import nosuch_module_cl1175\n")
    assert launch_harness(424242, str(root)) is None
    log = _wait_for(str(root / "data" / "plants" / "run_424242.log"), "STOPPED")
    assert "nosuch_module_cl1175" in log and "STOPPED at generate" in log, log


@pytest.mark.skipif(os.name != "nt", reason="the detached launch is the Windows estate's")
def test_green_a_healthy_harness_runs_all_three_phases(tmp_path):
    """GREEN twin: the same launch with a script that succeeds runs generate, judge and the leak
    judge, in order, and says DONE."""
    from adaptive_apex.health.plant_weekly import launch_harness
    root = _fake_repo(tmp_path, "import sys\nprint('phase-ran', ' '.join(sys.argv[1:]))\n")
    assert launch_harness(434343, str(root)) is None
    log = _wait_for(str(root / "data" / "plants" / "run_434343.log"), "DONE")
    assert "DONE" in log, log
    assert log.index("phase-ran generate") < log.index("phase-ran judge --seed 434343\n") \
        < log.index("phase-ran judge --seed 434343 --trap-leak"), log
