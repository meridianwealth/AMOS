"""F118 / CL-877 (session A7, 2026-11-19): the sealed suite (the nightly promotion's stage 1) runs every
test under F140's per-test deadline, and names a test it cut.

Before, a lane carried only a whole-lane timeout (3,600 s here, `SEALED_TIMEOUT_S` 7,200 s in
`tools/promote.py`): a test that never returned held the lane to that bound, the lane read INCOMPLETE,
and nothing named the test. The plant runs a looping test through the lane's own argv and environment
with a 150 s outer bound; before the fix it runs into the bound uncut. The twin is a healthy tree that
loads the plugin through the same allow-listed environment and passes."""
import os
import sys
from pathlib import Path

from adaptive_apex.governance import sealed_suite as SS
from adaptive_apex.governance import suite_lanes as LN
from adaptive_apex.governance import test_deadline as TDL

LOOP = ("def test_spins_forever():\n    while True:\n        pass\n\n"
        "def test_fine():\n    assert True\n")
HEALTHY = ("import sys\n\n"
           "def test_the_lane_supplied_the_deadline_plugin():\n"
           "    assert 'amos_test_deadline' in sys.modules\n")


def _lane(tmp_path: Path, body: str, deadline: str):
    root, work = tmp_path / "seal", tmp_path / "work"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_x.py").write_text(body, encoding="utf-8")
    env = SS.environment(work, root, None, LN.LIVE, base=dict(os.environ, **{TDL.ENV: deadline}))
    argv = [*SS.BASE_ARGV, "tests/", "--basetemp", str(work / "bt"), "--junitxml", str(work / "j.xml")]
    run = SS._pytest(root, sys.executable, argv, env, 150)
    return run, SS.outcomes(work / "j.xml")


def test_cl877_plant_a_looping_test_is_cut_inside_the_lane_and_named(tmp_path):
    run, _ = _lane(tmp_path, LOOP, "5")
    assert run["exit"] is not None, f"the lane ran into its whole-lane bound uncut: {run['tail'][-300:]}"
    assert "test_spins_forever" in (run.get("deadline_dump") or ""), run


def test_cl877_twin_a_healthy_lane_loads_the_plugin_and_passes(tmp_path):
    run, oc = _lane(tmp_path, HEALTHY, "60")
    assert run["exit"] == 0, run["tail"][-800:]
    assert run.get("deadline_dump") is None
    assert [v["outcome"] for v in (oc or {}).values()] == ["passed"], oc


def test_cl877_both_lane_argvs_load_the_deadline_and_the_env_carries_its_folder(tmp_path):
    for argv in (SS.lane_argv(tmp_path, LN.LIVE, 16), SS.serial_argv(tmp_path, LN.LIVE, ["tests/x.py::t"])):
        i = argv.index("amos_test_deadline")
        assert argv[i - 1] == "-p"
    env = SS.environment(tmp_path / "w", tmp_path / "s", None, LN.HERMETIC, base={})
    assert str(TDL.PLUGIN_DIR) in env["PYTHONPATH"].split(os.pathsep)
    assert TDL.ENV in SS.KEEP_ENV
