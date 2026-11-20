"""F241 / CL-899: a pytest selection reaches pytest by FILE, whatever its size.

THE GAP. `handoff_check.run_pytest` passed every selected path as its own
command-line argument. Windows allows one command line 32,767 characters
(Microsoft, CreateProcessW, lpCommandLine), and on 2026-11-20 the 1028
`tests/test_*.py` paths of this tree joined by spaces were 35,206, so F161's
close died three runs at the launch with `[WinError 206] The filename or
extension is too long`: no T line, no verdict, nothing for its session to fix.

The plant is a selection longer than that limit; its twin is a short one. The
census keeps a new launch that splats a selection onto a pytest command line
out of `adaptive_apex/`, `tools/` and `scripts/`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import pytest_launch as PL

REPO = Path(__file__).resolve().parents[1]

PROBE = (
    "import pytest\n\n"
    "def test_passes():\n    assert True\n\n"
    "@pytest.mark.parametrize('v', ['a b', 'c'])\n"
    "def test_param(v):\n    assert v\n\n"
    "def test_red():\n    assert 1 == 2, 'planted red'\n"
)


def _repo(tmp_path: Path) -> Path:
    d = tmp_path / "r"
    d.mkdir()
    (d / "test_probe.py").write_text(PROBE, encoding="utf-8")
    return d


def _long(n_chars: int = 3 * PL.WINDOWS_COMMAND_LINE_LIMIT):
    """One node id repeated until the selection is far over the limit; pytest
    runs a repeated argument once, so the run's count stays 1."""
    node = "test_probe.py::test_passes"
    return [node] * (n_chars // len(node) + 1)


# --- the plant: RED on the code before the fix (WinError 206 at the launch) ---

def test_a_selection_longer_than_one_command_line_still_gets_a_verdict(tmp_path):
    sel = _long()
    assert sum(len(t) + 1 for t in sel) > PL.WINDOWS_COMMAND_LINE_LIMIT
    ok, tail, failed = HC.run_pytest(sel, _repo(tmp_path))
    assert ok, tail
    assert "1 passed" in tail and list(failed) == []


def test_the_launch_line_does_not_grow_with_the_selection(tmp_path, monkeypatch):
    """The mechanism, not the platform: the command line `run_pytest` launches
    is the same length for 1 selected test and for thousands, and the file it
    names holds the selection in order, one per line."""
    seen = []
    real = subprocess.run

    def spy(argv, *a, **k):
        if "pytest" in argv:
            arg = [x for x in argv if str(x).startswith(PL.FROM_FILE_PREFIX)]
            body = Path(arg[0][1:]).read_text(encoding="utf-8").splitlines() if arg else None
            seen.append((sum(len(str(x)) + 1 for x in argv), body))
        return real(argv, *a, **k)

    monkeypatch.setattr(HC.subprocess, "run", spy)
    repo = _repo(tmp_path)
    HC.run_pytest(["test_probe.py::test_passes"], repo)
    sel = _long()
    HC.run_pytest(sel, repo)
    (short_len, short_body), (long_len, long_body) = seen
    assert short_body == ["test_probe.py::test_passes"]
    assert long_body == sel
    assert abs(long_len - short_len) < 64          # two temp-folder names, never the selection
    assert long_len < PL.WINDOWS_COMMAND_LINE_LIMIT


# --- the twin: the same path, healthy, and nothing about a run's reading moved ---

def test_a_short_selection_reads_as_before_with_its_red_and_reason(tmp_path):
    ok, tail, failed = HC.run_pytest(["test_probe.py"], _repo(tmp_path))
    assert not ok
    assert list(failed) == ["test_probe.py::test_red"]
    assert "planted red" in failed.reasons["test_probe.py::test_red"]
    assert "1 failed, 3 passed" in tail


def test_a_node_id_with_a_space_in_it_survives_the_file(tmp_path):
    ok, tail, failed = HC.run_pytest(["test_probe.py::test_param[a b]"], _repo(tmp_path))
    assert ok and "1 passed" in tail, tail


def test_a_long_selection_runs_under_the_pool_too(tmp_path):
    d = _repo(tmp_path)
    (d / "test_other.py").write_text("def test_o():\n    assert True\n", encoding="utf-8")
    sel = ["test_other.py"] + ["test_probe.py"] * (3 * PL.WINDOWS_COMMAND_LINE_LIMIT // 14)
    ok, tail, failed = HC.run_pytest(sel, d, workers=2)
    assert not ok and list(failed) == ["test_probe.py::test_red"], tail
    assert "1 failed, 4 passed" in tail


# --- the helper's own contract ---

def test_by_file_writes_the_selection_and_removes_its_folder():
    with PL.by_file(["tests/a.py", "tests/b.py::t[x y]"]) as args:
        assert len(args) == 1 and args[0].startswith(PL.FROM_FILE_PREFIX)
        p = Path(args[0][1:])
        assert p.is_absolute()
        assert p.read_text(encoding="utf-8") == "tests/a.py\ntests/b.py::t[x y]\n"
    assert not p.exists() and not p.parent.exists()


def test_an_empty_selection_adds_no_argument(tmp_path):
    assert PL.selection_args([], tmp_path) == []
    with PL.by_file([]) as args:
        assert args == []


def test_a_selection_that_would_read_as_an_option_or_a_second_file_is_refused(tmp_path):
    import pytest
    for bad in ("-x", "@other.txt", "tests/a.py\ntests/b.py", ""):
        with pytest.raises(ValueError):
            PL.selection_args(["tests/ok.py", bad], tmp_path)


# --- the census: no launch splats a selection onto a pytest command line ---

def test_census_no_pytest_launch_passes_a_selection_on_the_command_line():
    found = PL.census(REPO)
    assert found["undeclared"] == [], (
        "a pytest command line built with a starred selection: pass it with "
        "pytest_launch.by_file / selection_args, or declare why it is bounded in "
        f"pytest_launch.BOUNDED_SPLATS: {found['undeclared']}")
    assert found["stale"] == [], f"declared in BOUNDED_SPLATS but no longer in the code: {found['stale']}"
    # ~~assert found["by_file"] >= 6, found     # the close, the three builder runs, the two tools~~
    # Dated note, 2026-11-20 (F234 / CL-837, session A12; reported by A10 and A15): 3e4ef7b5 merged the
    # `focused --run` and `select --run` launches of tools/suite_time.py into ONE by-file site,
    # `run_selection`, which both verbs call (they now also read their run's lane report). The builder
    # runs are still three, and all three still pass their selection by file; the SITES fell from 6 to 5.
    # The census above is unchanged and still reads undeclared [] and stale [].
    assert found["by_file"] >= 5, found     # the close, the builder runs (two sites), the two tools


def test_the_census_sees_a_planted_splat(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "x.py").write_text(
        "import subprocess, sys\n"
        "def go(sel):\n"
        "    subprocess.run([sys.executable, '-m', 'pytest', '-q', *sel])\n", encoding="utf-8")
    found = PL.census(tmp_path)
    assert found["undeclared"] == [("tools/x.py", "go", "sel")]
