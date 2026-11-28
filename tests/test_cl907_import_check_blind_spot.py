"""CL-907 (F21): the landed-tree import check (CL-533) must not read its own
blind spot as an inherited failure.

Before: the check exported only the code roots and `config/`. A module that
read another TRACKED file at import (`scripts/mc_fault_intake.py` reads
`tests/test_fault_intake.py`) failed with FileNotFoundError in the new tree AND
at HEAD, so it was printed `inherited` and never refused, and a landing that
really broke it read the same and landed (measured by A6, b42fee28).

Plants (RED before the fix): a landing that breaks such a module is REFUSED; a
module that reads an UNTRACKED file at import is reported as not measured, not
as inherited. Twins (GREEN before and after): a module reading `config/` is
CLEAN on a healthy landing; a module broken at HEAD for its own reason stays
inherited; a plain new break is refused.

Every repository here is a scratch repository under tmp_path.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import landed_imports as LI

GUARD = '\nif __name__ == "__main__":\n    pass\n'


def git(d, *a, inp=None):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True, input=inp,
                          encoding="utf-8", env=git_env.scrubbed(), check=True).stdout.strip()


def _write(d, rel, text):
    p = Path(d, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    _write(d, "adaptive_apex/__init__.py", "")
    _write(d, "tests/helper_rows.py", "ROWS = [1, 2]\n")
    _write(d, "config/knobs.txt", "7\n")
    _write(d, "scripts/gate_reads_tests.py",
           "from pathlib import Path\n"
           "HEALTHY = (Path(__file__).resolve().parents[1] / 'tests' / 'helper_rows.py').read_text()\n"
           + GUARD)
    _write(d, "scripts/gate_reads_config.py",
           "from pathlib import Path\n"
           "K = (Path(__file__).resolve().parents[1] / 'config' / 'knobs.txt').read_text()\n"
           + GUARD)
    _write(d, "scripts/gate_reads_store.py",
           "from pathlib import Path\n"
           "S = (Path(__file__).resolve().parents[1] / 'data' / 'cache' / 'series.csv').read_text()\n"
           + GUARD)
    _write(d, "scripts/broken_at_head.py", "import a_module_nobody_has\n" + GUARD)
    _write(d, "scripts/plain.py", "X = 1\n" + GUARD)
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    _write(d, "data/cache/series.csv", "untracked live store\n")     # on disk, never committed
    return d


def _planned(d, rel, text):
    blob = git(d, "hash-object", "-w", "--stdin", inp=text)
    return {rel: ("100644", blob)}


def _check(d, rel, text):
    return LI.check(d, git(d, "rev-parse", "HEAD"), _planned(d, rel, text))


def _names(pairs):
    return [r for r, _ in pairs]


# ------------------------------------------------------------------ plants --

def test_plant_a_real_break_of_a_module_that_reads_tests_at_import_is_refused(repo):
    text = Path(repo, "scripts/gate_reads_tests.py").read_text(encoding="utf-8")
    broken = text.replace("from pathlib import Path\n",
                          "from pathlib import Path\nHEALTHY0 = 1\n") + "import a_module_nobody_has\n"
    rd = _check(repo, "scripts/gate_reads_tests.py", broken)
    assert rd.state == LI.REFUSED, rd
    assert _names(rd.refused) == ["scripts/gate_reads_tests.py"]
    assert "a_module_nobody_has" in rd.refused[0][1]
    assert rd.inherited == []


def test_plant_a_healthy_landing_of_a_module_that_reads_tests_is_clean(repo):
    text = Path(repo, "scripts/gate_reads_tests.py").read_text(encoding="utf-8")
    rd = _check(repo, "scripts/gate_reads_tests.py", text + "Y = 2\n")
    assert rd.state == LI.CLEAN, rd
    assert rd.inherited == [] and rd.refused == []


def test_plant_a_module_reading_an_untracked_file_is_not_measured_not_inherited(repo):
    text = Path(repo, "scripts/gate_reads_store.py").read_text(encoding="utf-8")
    rd = _check(repo, "scripts/gate_reads_store.py", text + "Y = 2\n")
    assert rd.inherited == [], rd
    assert _names(rd.unmeasured) == ["scripts/gate_reads_store.py"], rd
    assert "data/cache/series.csv" in rd.unmeasured[0][1]
    lines = "\n".join(LI.describe(rd))
    assert "not measured" in lines and "inherited" not in lines


def test_plant_deleting_a_tracked_file_a_module_reads_at_import_is_refused(repo):
    head = git(repo, "rev-parse", "HEAD")
    rd = LI.check(repo, head, {"tests/helper_rows.py": ("100644", None),
                               "scripts/gate_reads_tests.py": (
                                   "100644", git(repo, "hash-object", "-w", "--stdin",
                                                 inp=Path(repo, "scripts/gate_reads_tests.py")
                                                 .read_text(encoding="utf-8") + "Y = 2\n"))})
    assert rd.state == LI.REFUSED and _names(rd.refused) == ["scripts/gate_reads_tests.py"], rd
    assert rd.unmeasured == []


# ------------------------------------------------------------------- twins --

def test_twin_a_module_reading_config_is_clean(repo):
    text = Path(repo, "scripts/gate_reads_config.py").read_text(encoding="utf-8")
    rd = _check(repo, "scripts/gate_reads_config.py", text + "Y = 2\n")
    assert rd.state == LI.CLEAN and rd.inherited == [] and rd.refused == [], rd


def test_twin_a_module_broken_at_head_for_its_own_reason_stays_inherited(repo):
    text = Path(repo, "scripts/broken_at_head.py").read_text(encoding="utf-8")
    rd = _check(repo, "scripts/broken_at_head.py", text + "Y = 2\n")
    assert rd.state == LI.CLEAN, rd
    assert _names(rd.inherited) == ["scripts/broken_at_head.py"]


def test_twin_a_plain_new_break_is_refused(repo):
    rd = _check(repo, "scripts/plain.py", "import a_module_nobody_has\n" + GUARD)
    assert rd.state == LI.REFUSED and _names(rd.refused) == ["scripts/plain.py"], rd
