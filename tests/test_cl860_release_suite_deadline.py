"""F118 / CL-860 (session A7, 2026-11-19): the release gate's compared suite runs every test under F140's
per-test deadline, on BOTH sides, and names a test the deadline cut.

Found by A4 building r20261118-9af1181: one worker of the BASE run (b88fad4's code) spun 2.7 h at 100% CPU,
the build never reached its gates, and nothing named the test, because `suite_compare.run_compared` loaded
only the network and store guards. The base side is an OLDER commit that may not carry the plugin, so the
gate supplies it (`test_deadline.PLUGIN_DIR` on PYTHONPATH, `-p amos_test_deadline`), never the tree under test.

The plant is a base tree whose test loops forever. Before the fix the comparison never returns (the plant
bounds it with a subprocess timeout so HEAD reads RED, not hung). The twin is two healthy trees that load
the plugin from a tree with no `adaptive_apex` at all, and still read PASS."""
import inspect
import sys
import time
from pathlib import Path

from adaptive_apex.governance import suite_compare as SC
from adaptive_apex.governance import test_deadline as TDL

REPO = Path(__file__).resolve().parents[1]
ARGV = ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"]
LOOP = ("def test_spins_forever():\n    while True:\n        pass\n\n"
        "def test_fine():\n    assert True\n")
HEALTHY = ("import sys\n\n"
           "def test_fine():\n    assert True\n\n"
           "def test_the_gate_supplied_the_deadline_plugin():\n"
           "    assert 'amos_test_deadline' in sys.modules\n")


def _tree(root: Path, body: str) -> Path:
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_x.py").write_text(body, encoding="utf-8")
    return root


def _bounded(monkeypatch, seconds: int = 150):
    """Every side run bounded, so the unfixed gate reads RED in the plant instead of hanging the suite."""
    real = SC.run_side

    def run_side(root, python, argv, *, env=None, timeout=None):
        return real(root, python, argv, env=env, timeout=timeout or seconds)
    monkeypatch.setattr(SC, "run_side", run_side)


def test_cl860_plant_a_looping_base_test_is_cut_and_named(tmp_path, monkeypatch):
    _bounded(monkeypatch)
    monkeypatch.setenv(TDL.ENV, "5")
    b, c = _tree(tmp_path / "b", LOOP), _tree(tmp_path / "c", HEALTHY)
    t0 = time.monotonic()
    r = SC.run_compared(b, c, sys.executable, ARGV, data_root=str(tmp_path), retry_cap=0)
    took = time.monotonic() - t0
    base = r["runs"]["base"]
    assert base["exit"] is not None, f"the base side ran into the bound ({took:.0f} s): no deadline cut it"
    assert "test_spins_forever" in (base.get("deadline_dump") or ""), base
    assert r["status"] != "PASS"


def test_cl860_plant_under_xdist_the_cut_test_reads_failed_by_name(tmp_path, monkeypatch):
    _bounded(monkeypatch)
    monkeypatch.setenv(TDL.ENV, "5")
    b, c = _tree(tmp_path / "b", LOOP), _tree(tmp_path / "c", LOOP)
    r = SC.run_compared(b, c, sys.executable, [*ARGV, "-n", "2"], data_root=str(tmp_path), retry_cap=0)
    assert r["runs"]["base"]["exit"] is not None and r["runs"]["candidate"]["exit"] is not None, r["runs"]
    assert "tests/test_x.py::test_spins_forever" in r["blind_spot"], r
    assert r["candidate_outcomes"]["tests/test_x.py::test_fine"] == "passed"


def test_cl860_twin_healthy_trees_load_the_plugin_without_adaptive_apex_and_pass(tmp_path, monkeypatch):
    _bounded(monkeypatch)
    monkeypatch.setenv(TDL.ENV, "60")
    b, c = _tree(tmp_path / "b", HEALTHY), _tree(tmp_path / "c", HEALTHY)
    r = SC.run_compared(b, c, sys.executable, ARGV, data_root=str(tmp_path))
    assert r["status"] == "PASS", r
    assert r["runs"]["base"].get("deadline_dump") is None
    assert r["candidate_outcomes"]["tests/test_x.py::test_the_gate_supplied_the_deadline_plugin"] == "passed"


def test_cl860_the_release_build_runs_the_compared_suite_under_the_deadline():
    assert inspect.signature(SC.run_compared).parameters["deadline"].default is True
    src = (REPO / "tools" / "release.py").read_text(encoding="utf-8")
    assert "deadline=False" not in src
    assert "TDL.PLUGIN_ARGS" in src and "TDL.with_plugin_path" in src, "release.run_suite runs unbounded"
