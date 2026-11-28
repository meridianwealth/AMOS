"""F155 / CL-648: the close read a node its LANE deselected as a failure.

Close F131-20261111T112249Z-38 read ``BAD T ... 6181 passed ...; then serially:
1 deselected``: `handoff_check.SERIAL_ONLY` names a node that
`tests/live_state_tests.json` also declares, so in the close's hermetic worktree
the serial re-run collected nothing and pytest exited 5. The same mechanism has
a second form: `tests/test_l_metamorphic.py` is the one file whose every test is
live-state (measured 2026-11-11 over the manifest's 68 files), so a close that
selects only it collects nothing at all.

The plants run the REAL conftest, so a change to the lane report's shape fails
here rather than quietly un-explaining a run. The twins hold pytest's default:
an empty run the lane does not explain stays a failure, and a red the lane did
not run at HEAD is never cleared.
"""
from __future__ import annotations

import os
from pathlib import Path

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import suite_lanes as LN

REPO = Path(__file__).resolve().parents[1]
ALL_LIVE_FILE = "tests/test_l_metamorphic.py"


def _hermetic():
    return dict(os.environ, **{LN.ENV_LANE: LN.HERMETIC})


# ------------------------------------------------------------------ the plants
def test_the_serial_tail_the_lane_deselects_does_not_fail_the_close():
    """PLANT (the founding close): a parallel run, then the serial tail, which
    the hermetic lane deselects. HEAD read (False, '...; then serially: 1 deselected')."""
    assert HC.SERIAL_ONLY[0].split("::")[0] == ALL_LIVE_FILE
    ok, tail, failed = HC.run_pytest([ALL_LIVE_FILE, "tests/test_suite_lanes.py"], REPO,
                                     env=_hermetic(), workers=2)
    assert ok, tail
    assert list(failed) == []
    assert "then serially" in tail and "lane hermetic deselected" in tail
    assert HC.SERIAL_ONLY[0] in HC.not_run_of(failed)


def test_a_selection_the_lane_deselects_entirely_fails_and_says_why():
    """PLANT (the second form): the one all-live file alone. HEAD read
    (False, '3 deselected'), a bare count that reads as a failure of the code.
    It still FAILS - R-F91-3: a run in which no test ran verifies nothing - and
    now names the lane and the ruling."""
    ok, tail, failed = HC.run_pytest([ALL_LIVE_FILE], REPO, env=_hermetic(), workers=8)
    assert not ok and list(failed) == []
    assert "none ran here" in tail and LN.MANIFEST.as_posix() in tail and "R-F91-3" in tail
    assert all(n.startswith(ALL_LIVE_FILE + "::") for n in HC.not_run_of(failed))
    assert len(HC.not_run_of(failed)) >= 1


# ------------------------------------------------------------------- the twins
def test_an_empty_run_the_lane_does_not_explain_stays_a_failure(tmp_path):
    """TWIN: a file with no tests, run where no conftest writes a lane report,
    exits 5 and stays BAD - pytest's default, kept (the Pants default too)."""
    (tmp_path / "test_nothing.py").write_text("X = 1\n", encoding="utf-8")
    ok, tail, failed = HC.run_pytest(["test_nothing.py"], tmp_path, env=_hermetic())
    assert not ok and list(failed) == [] and "lane" not in tail


def test_the_explanation_needs_every_collected_test_deselected_by_a_lane():
    """TWIN, the rule itself: only a lane that dropped EVERY collected test explains."""
    full = {"lane": "hermetic", "collected_names": ["a::x", "a::y"], "deselected_names": ["a::x", "a::y"]}
    assert HC.lane_explains_empty(full)
    assert not HC.lane_explains_empty(None)
    assert not HC.lane_explains_empty({**full, "lane": "all"})
    assert not HC.lane_explains_empty({**full, "lane": "nonsense"})
    assert not HC.lane_explains_empty({**full, "collected_names": []})
    assert not HC.lane_explains_empty({**full, "deselected_names": ["a::x"]})


def test_a_red_its_lane_did_not_run_at_head_is_not_cleared(monkeypatch):
    """TWIN (the break test's finding): a live-state red re-run at HEAD in a
    hermetic worktree is deselected; that run now reads ok, and must still keep
    the red. Before this build the same run exited 5 and kept it for that reason."""
    red, other = HC.SERIAL_ONLY[0], "tests/test_x.py::passes_at_head"

    class _Tree:
        def __init__(self, repo):
            pass

        def __enter__(self):
            return REPO

        def __exit__(self, *a):
            return False

    class _Vault:
        def __enter__(self):
            return None

        def __exit__(self, *a):
            return False

    def fake_run(nodes, wt, env=None):
        out = HC.Reds()
        out.not_run = [red]
        return True, "1 passed, 1 deselected", out

    monkeypatch.setattr(HC, "HeadWorktree", _Tree)
    monkeypatch.setattr(HC, "_gate_vault", lambda: _Vault())
    monkeypatch.setattr(HC, "run_pytest", fake_run)
    assert HC.rerun_at_head([red, other]) == [red]


def test_a_requested_function_id_matches_its_unrun_parameters():
    assert HC._was_not_run("tests/a.py::t", ["tests/a.py::t[1]"])
    assert HC._was_not_run("tests/a.py", ["tests/a.py::t"])
    assert not HC._was_not_run("tests/a.py::u", ["tests/a.py::t[1]"])
    assert HC.not_run_of(["plain", "list"]) == [] and HC.not_run_of(None) == []


def test_the_child_run_never_inherits_an_xdist_worker_identity(tmp_path):
    """Found by running these plants under -n 8: each child inherited gwN, so
    the conftest wrote no lane report and the lane went unexplained."""
    env = dict(os.environ, PYTEST_XDIST_WORKER="gw3", PYTEST_XDIST_WORKER_COUNT="8",
               PYTEST_XDIST_TESTRUNUID="x")
    out = HC._child_env(env, tmp_path / "lane.json")
    assert not any(k in out for k in HC.XDIST_WORKER_ENV)
    assert out[HC.LANE_REPORT_ENV] == str(tmp_path / "lane.json")
