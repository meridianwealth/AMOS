"""F100 / CL-462: the vault-readers gate's own harness.

The gate (`scripts/mc_f100_vault_readers.py`) runs pytest over the repository's
test files plus two probe files it writes BESIDE the repository. With no ini
file, pytest's confcutdir defaults to its rootdir, the common ancestor of the
invocation directory and every argument, and `Session.collect` lists every
directory from the confcutdir down to each argument. Then on Windows it lstats
each sibling that is not the path it wants (`_pytest.pathlib.samefile_nofollow`).
A sibling another process removes between the listing and that lstat raises
FileNotFoundError, and the whole session reads one nameless collection error.
That happened in system temp in every release build, research note
`research/R-CL462-collection-boundary.md`.

PLANT  the harness's pre-CL-462 argv over a layout whose repository has a
       sibling that vanishes mid-collection: one session-level error.
TWIN   the gate's argv (`_pytest_cmd`, confcutdir pinned to the repository),
       same layout, same vanishing sibling: both tests collected and run, the
       repository's conftest loaded, the junit keys unchanged.
And a run that tested nothing is VOID: the gate exits the ruled harness code
(`release_gates.HARNESS_ERROR_RC`, CL-449) instead of judging I1 to I7 on it.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts" / "mc_f100_vault_readers.py"

VANISH_PLUGIN = (
    "import shutil\n"
    "def pytest_collect_directory(path, parent):\n"
    "    # a sibling sorted after the trigger is already in the parent's listing:\n"
    "    # remove it now, so the prune's lstat finds it gone (the CL-462 race)\n"
    "    if path.name == 'a_trigger':\n"
    "        shutil.rmtree(path.parent / 'b_victim', ignore_errors=True)\n"
)


def _gate():
    spec = importlib.util.spec_from_file_location("mc_f100_vault_readers_t", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _layout(tmp: Path) -> dict:
    x = tmp / "X"
    repo = x / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "conftest.py").write_text("import os\nos.environ['F100_T_CONFTEST'] = '1'\n")
    (repo / "tests" / "test_reader.py").write_text(
        "import os\ndef test_reads():\n    assert os.environ.get('F100_T_CONFTEST') == '1'\n")
    probes = x / "mc_f100_probes_t" / "probes"
    probes.mkdir(parents=True)
    (probes / "test_f100_probe_routed.py").write_text("def test_routed():\n    pass\n")
    (x / "a_trigger").mkdir()
    (x / "b_victim").mkdir()
    plug = tmp / "plug"
    plug.mkdir()
    (plug / "f100_vanish.py").write_text(VANISH_PLUGIN)
    return {"x": x, "repo": repo, "probes": probes, "plug": plug}


def _pytest(cmd: list, lay: dict, out: Path) -> subprocess.CompletedProcess:
    import os
    env = dict(os.environ, PYTHONPATH=str(lay["plug"]))
    env.pop("PYTEST_ADDOPTS", None)
    return subprocess.run(cmd + ["-p", "f100_vanish", "--junitxml", str(out)], cwd=str(lay["repo"]),
                          env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _keys(out: Path) -> set:
    return {f"{tc.get('classname')}::{tc.get('name')}" for tc in ET.parse(out).getroot().iter("testcase")}


def test_plant_the_unpinned_harness_dies_on_a_vanishing_sibling(tmp_path):
    lay = _layout(tmp_path)
    files = ["tests/test_reader.py", str(lay["probes"] / "test_f100_probe_routed.py")]
    old = [sys.executable, "-m", "pytest", *files, "-q", "-p", "no:cacheprovider",
           "--basetemp", str(tmp_path / "bt")]
    r = _pytest(old, lay, tmp_path / "old.xml")
    assert r.returncode != 0
    assert "FileNotFoundError" in r.stdout
    assert _keys(tmp_path / "old.xml") == {"::"}, "the nameless session-level case, CL-462's signature"


def test_twin_the_gate_argv_collects_past_a_vanishing_sibling(tmp_path):
    G = _gate()
    lay = _layout(tmp_path)
    files = ["tests/test_reader.py", str(lay["probes"] / "test_f100_probe_routed.py")]
    cmd = G._pytest_cmd(files, repo=lay["repo"], basetemp=tmp_path / "bt")
    r = _pytest(cmd, lay, tmp_path / "new.xml")
    assert r.returncode == 0, r.stdout[-2000:]
    # rootdir unmoved, so the keys `_file_of` and `_node` parse are the same as before
    assert _keys(tmp_path / "new.xml") == {"repo.tests.test_reader::test_reads",
                                           "mc_f100_probes_t.probes.test_f100_probe_routed::test_routed"}
    assert (lay["x"] / "b_victim").exists(), "the repository's parent was never listed"


def test_every_pytest_the_gate_spawns_is_pinned():
    text = GATE.read_text(encoding="utf-8")
    assert text.count('"-m", "pytest"') == 1, "one argv builder, _pytest_cmd, for the parallel and serial runs"
    G = _gate()
    cmd = G._pytest_cmd(["tests/x.py"], basetemp=Path("bt"))
    assert cmd[cmd.index("--confcutdir") + 1] == str(G.REPO)


def _junit(path: Path, cases: list) -> Path:
    suite = "".join(f'<testcase classname="{c}" name="{n}"/>' for c, n in cases)
    path.write_text(f'<testsuites><testsuite name="pytest">{suite}</testsuite></testsuites>')
    return path


def test_a_run_that_tested_nothing_is_void(tmp_path):
    G = _gate()
    with pytest.raises(G.VoidRun, match="no junit"):
        G._read_junit(tmp_path / "absent.xml")
    with pytest.raises(G.VoidRun, match="session-level"):
        G._read_junit(_junit(tmp_path / "s.xml", [("", "")]))
    with pytest.raises(G.VoidRun, match="no test"):
        G._read_junit(_junit(tmp_path / "e.xml", []))
    ok = G._read_junit(_junit(tmp_path / "k.xml", [("repo.tests.test_a", "test_x")]))
    assert ok == {"repo.tests.test_a::test_x": "PASS"}


def test_a_void_run_exits_the_ruled_harness_code(monkeypatch, capsys):
    from adaptive_apex.governance import release_gates as RG
    G = _gate()

    def void(*a, **k):
        raise G.VoidRun("S1/live: session-level collection error")
    monkeypatch.setattr(G, "run", void)
    assert G.main([]) == RG.HARNESS_ERROR_RC
    assert RG.read_run({"rc": RG.HARNESS_ERROR_RC}) == RG.ERROR
    assert "S1/live" in capsys.readouterr().out
