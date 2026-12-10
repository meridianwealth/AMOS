"""F200 / CL-1396: a census whose writers inherit the parent's sys.path measures
the harness, not the lock.

Measured 2026-12-10 (session A15, a sys.path spy over the suite under -n 8):
`scripts/run_module_selftest.py` `tests_reaching` inserted its `root` at
sys.path[0] and never took it out, so after
`tests/test_cl554_suite_time.py::test_the_self_test_reads_the_same_selector` or
`tests/test_component_check_scripts.py::test_module_selftest_*` an xdist worker
resolved `adaptive_apex` from a pytest tmp tree holding a planted package with
no `governance`. A multiprocessing child is spawned with the parent's sys.path,
re-imports the test module to unpickle its target, and died on
`ModuleNotFoundError: No module named 'adaptive_apex.governance'`.

Two plants, each with a GREEN twin on the same path:
  P1 the helper leaves sys.path exactly as it found it (RED on HEAD);
  P2 the cross-process writers of both census tests run with a FOREIGN
     `adaptive_apex` first on the parent's sys.path and still write every row
     (RED on HEAD: every child exits non-zero)."""
from __future__ import annotations

import importlib.util
import pathlib
import sys

from tests import test_f200_append_census as census
from tests import test_locked_append as tla

REPO = pathlib.Path(__file__).resolve().parents[1]


def _load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _foreign_package(root: pathlib.Path) -> pathlib.Path:
    """A tree the way the selftest tests plant one: an adaptive_apex with no governance."""
    (root / "adaptive_apex" / "zone").mkdir(parents=True)
    (root / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (root / "adaptive_apex" / "zone" / "__init__.py").write_text("", encoding="utf-8")
    (root / "adaptive_apex" / "zone" / "thing.py").write_text("X = 1\n", encoding="utf-8")
    (root / "tests").mkdir()
    return root


# ------------------------------------------------------------------ P1 / twin
def test_p1_tests_reaching_on_a_foreign_root_leaves_sys_path_as_it_found_it(tmp_path):
    st = _load("run_module_selftest_cl1396", REPO / "scripts" / "run_module_selftest.py")
    root = _foreign_package(tmp_path / "mini")
    before = list(sys.path)
    st.tests_reaching(str(root), "zone/thing.py")
    assert sys.path == before, [p for p in sys.path if p not in before]


def test_p1_twin_tests_reaching_on_the_repo_leaves_sys_path_and_still_reads_the_closure():
    st = _load("run_module_selftest_cl1396t", REPO / "scripts" / "run_module_selftest.py")
    before = list(sys.path)
    got = st.tests_reaching(str(REPO), "governance/locked_append.py")
    assert sys.path == before
    assert "tests/test_locked_append.py" in got and "tests/test_f200_append_census.py" in got


# ------------------------------------------------------------------ P2 / twin
# The census tests' OWN bodies, run with each world first on the parent's sys.path.
# Both modules are imported ABOVE, at collection, as the suite imports them:
# importing test_locked_append re-inserts REPO at sys.path[0], which hid the
# fault when it was imported after the foreign tree was put first.
def _both_census_tests(tmp_path):
    (tmp_path / "c").mkdir()
    (tmp_path / "l").mkdir()
    census.test_open_append_and_append_line_serialise_across_processes(tmp_path / "c")
    tla.test_four_processes_through_the_lock_lose_and_tear_nothing(tmp_path / "l")


def test_p2_census_writers_survive_a_foreign_adaptive_apex_first_on_sys_path(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(_foreign_package(tmp_path / "foreign")))
    _both_census_tests(tmp_path)


def test_p2_twin_census_writers_with_the_repo_first_write_every_row(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO))
    _both_census_tests(tmp_path)
