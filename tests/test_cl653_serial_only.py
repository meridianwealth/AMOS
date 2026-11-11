"""F157 / CL-653: a serial-only test is run - serially - by every runner that
keeps it out of its parallel pool.

Before this, `tools/release.py` deselected
`tests/test_l_metamorphic.py::test_same_inputs_build_byte_identical_l_except_seq`
from its compared suite and ran nothing after it, so the release gate read PASS
without it; the close's serial re-run was emptied by its hermetic lane; and the
promotion's sealed live lane ran it inside the 16-worker pool the other two
excluded it from. The set lived in two hand copies and the sealed lanes knew
neither. Now `suite_lanes.SERIAL_ONLY` is the one owner and each runner runs a
serial tail on the same verdict. Research: `research/R-CL653-serial-only-tail.md`.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import suite_lanes as LN

REPO = Path(__file__).resolve().parents[1]
NODE = "tests/test_l_metamorphic.py::test_same_inputs_build_byte_identical_l_except_seq"


# ---------------------------------------------------------------- one owner
def test_no_runner_carries_its_own_deselect_of_a_test():
    """PLANT (red on HEAD: `tools/release.py` held a `--deselect` literal). A
    deselection written into a runner is a quarantine with no exit; the only
    place a test is kept out of a pool is the owner, which owes it a tail."""
    pat = re.compile(r"""["']--deselect["']\s*,\s*["']tests/""")
    hits = []
    for base in ("tools", "adaptive_apex"):
        for f in sorted((REPO / base).rglob("*.py")):
            if f.name == "suite_lanes.py":
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            hits += [f"{f.relative_to(REPO).as_posix()}:{i}" for i, line in enumerate(text.splitlines(), 1)
                     if pat.search(line)]
    assert hits == [], f"a runner deselects a test by literal, with no serial tail: {hits}"


def test_the_close_reads_the_one_owner():
    from adaptive_apex.governance import handoff_check as HC
    assert tuple(HC.SERIAL_ONLY) == LN.serial_nodes()
    assert NODE in LN.serial_nodes()


def test_every_serial_entry_names_a_collected_test_and_its_measured_basis():
    """TWIN of the census: the real table against a real collection."""
    import os
    # every lane: a worktree's hermetic default deselects this live-state test
    # at collection, and the census asks whether it EXISTS, not where it runs
    env = dict(os.environ, **{LN.ENV_LANE: LN.ALL})
    env.pop("AMOS_SUITE_LANE_REPORT", None)
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
                          NODE.split("::")[0]], cwd=str(REPO), capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=env)
    collected = [ln.strip() for ln in out.stdout.splitlines() if "::" in ln]
    assert NODE in collected, out.stdout[-800:]
    assert LN.serial_census(collected) == []


def test_the_census_refuses_an_entry_without_basis_or_without_a_test():
    """PLANT on the census itself: it must read red when it should."""
    bad = {"tests/test_x.py::gone": {"basis": "", "measured": ""}}
    why = LN.serial_census(["tests/test_y.py::here"], bad)
    assert any("no basis" in w for w in why) and any("names no collected test" in w for w in why)


# ---------------------------------------------------------------- the lanes
def test_the_serial_test_belongs_to_the_live_lane_and_only_it_owes_the_tail():
    man = LN.load(REPO)
    assert LN.serial_tail(LN.LIVE, man) == [NODE]
    assert LN.serial_tail(LN.HERMETIC, man) == []
    assert LN.serial_tail(LN.ALL, man) == [NODE]


def test_a_sealed_lane_keeps_the_serial_test_out_of_its_pool_and_runs_it_after(tmp_path):
    """PLANT (red on HEAD: the promotion's sealed lanes ran it inside the
    16-worker pool, and had no tail at all)."""
    from adaptive_apex.governance import sealed_suite as SS
    pool = SS.lane_argv(tmp_path, LN.LIVE, 16)
    assert ["--deselect", NODE] == pool[pool.index("--deselect"):pool.index("--deselect") + 2]
    tail = SS.serial_argv(tmp_path, LN.LIVE, [NODE])
    assert NODE in tail and "-n" not in tail and "--deselect" not in tail
    # a serial run (workers=1) needs no deselection: nothing is pooled
    assert "--deselect" not in SS.lane_argv(tmp_path, LN.LIVE, 1)


# ---------------------------------------------------------------- the release gate
def test_the_release_suite_runs_the_serial_tail_and_a_red_tail_fails_it(monkeypatch, tmp_path):
    """PLANT (red on HEAD: one pool run with the test deselected, nothing after)."""
    sys.path.insert(0, str(REPO / "tools"))
    import release as REL
    calls = []

    class R:
        def __init__(self, rc, out):
            self.returncode, self.stdout, self.stderr = rc, out, ""

    def fake_run(cmd, **kw):
        calls.append(list(cmd))
        if "-n" in cmd:
            return R(0, "collected 3 items\n3 passed in 1s\n")
        return R(1, f"FAILED {NODE} - AssertionError\n1 failed in 1s\n")

    monkeypatch.setattr(REL.subprocess, "run", fake_run)
    res = REL.run_suite(tmp_path, python=sys.executable)
    assert len(calls) == 2
    pool, tail = calls
    assert ["--deselect", NODE] == pool[pool.index("--deselect"):pool.index("--deselect") + 2]
    assert NODE in tail and "-n" not in tail
    assert NODE in res["failed_names"] and res["exit"] != 0 and res["failed"] == 1


def test_a_green_serial_tail_leaves_the_release_suite_green(monkeypatch, tmp_path):
    """TWIN: same path, healthy tail."""
    sys.path.insert(0, str(REPO / "tools"))
    import release as REL

    class R:
        def __init__(self, rc, out):
            self.returncode, self.stdout, self.stderr = rc, out, ""

    monkeypatch.setattr(REL.subprocess, "run",
                        lambda cmd, **kw: R(0, ("collected 3 items\n3 passed\n" if "-n" in cmd else "1 passed\n")))
    res = REL.run_suite(tmp_path, python=sys.executable)
    assert res["exit"] == 0 and res["failed_names"] == [] and res["passed"] == 4


# ---------------------------------------------------------------- the comparison, end to end
def _side(root: Path, serial_passes: bool) -> Path:
    t = root / "tests"
    t.mkdir(parents=True)
    (t / "__init__.py").write_text("", encoding="utf-8")
    (t / "test_pool.py").write_text("def test_a():\n    assert True\n\ndef test_b():\n    assert True\n",
                                    encoding="utf-8")
    (t / "test_serial.py").write_text(f"def test_s():\n    assert {serial_passes}\n", encoding="utf-8")
    return root


ARGV = ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider", "-n", "2", "--dist", "worksteal"]
SNODE = "tests/test_serial.py::test_s"


def test_a_regression_in_a_serial_test_fails_the_comparison(tmp_path):
    """PLANT (red on HEAD: `run_compared` had no `serial`, and the gate's argv
    deselected the test, so this regression read PASS)."""
    from adaptive_apex.governance import suite_compare as SC
    base, cand = _side(tmp_path / "b", True), _side(tmp_path / "c", False)
    res = SC.run_compared(base, cand, sys.executable, ARGV, deny_network=False, guard_stores=False, data_root=str(tmp_path),
                          serial=[SNODE])
    assert res["status"] == SC.FAIL, res
    assert [r["item"] for r in res["regressions"]] == [SNODE]
    assert res["regressions"][0]["retried"] is True        # retried, and retried SERIALLY
    assert res["runs"]["serial"]["nodes"] == [SNODE]


def test_a_healthy_serial_test_is_measured_not_skipped(tmp_path):
    """TWIN: the same path, healthy. The serial test is MEASURED on the
    candidate, never absent (absence is how the gate read PASS before)."""
    from adaptive_apex.governance import suite_compare as SC
    base, cand = _side(tmp_path / "b", True), _side(tmp_path / "c", True)
    res = SC.run_compared(base, cand, sys.executable, ARGV, deny_network=False, guard_stores=False, data_root=str(tmp_path),
                          serial=[SNODE])
    assert res["status"] == SC.PASS, res
    assert res["candidate_outcomes"].get(SNODE) == SC.PASSED
    assert res["runs"]["candidate"]["collected"] == 3


def test_a_serial_tail_that_writes_no_result_voids_the_side(tmp_path):
    """A tail that cannot report is never read as a pass: the comparison is
    INCOMPLETE."""
    from adaptive_apex.governance import suite_compare as SC
    side = {"outcomes": {"tests/a.py::t": SC.PASSED}, "collected": 1, "exit": 0, "seconds": 1}
    out, rec = SC._with_tail(side, {"outcomes": None, "collected": None, "exit": 2, "seconds": 1})
    assert out["outcomes"] is None and rec.get("voided")
    # an id an older base cannot find (pytest usage error, exit 4) measures nothing, never voids
    out, rec = SC._with_tail(side, {"outcomes": None, "collected": None, "exit": 4, "seconds": 1})
    assert out["outcomes"] == side["outcomes"] and not rec.get("voided")
