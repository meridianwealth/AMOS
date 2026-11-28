"""F21 / CL-764: the landed-tree import check (CL-533) reads its importer
through a channel an imported module cannot close, and never reports a dead
importer as a time-out.

Measured 2026-11-17 (session A5): on the CL-755 fold (78c92fcf), two scripts
reached from `id_registry.py` wrapped `sys.stdout.buffer` in a new
`io.TextIOWrapper` at import; the second rebinding let the first wrapper be
collected and close the buffer, the importer died writing its reading
(`ValueError: I/O operation on closed file`, 0.2 s), and the route printed
"UNMEASURED ... ran past its 120 s budget" for a 2.5 s run. Plants are RED on
the parent of the fix; the twin is GREEN on both.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import landed_imports as LI

REPO = Path(__file__).resolve().parents[1]

#: the 2026-11-17 shape: a module that rebinds stdout over its buffer at import
REBINDER = ('import io, sys\n'
            'sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")\n')


def _tree(tmp_path, files):
    root = tmp_path / "t"
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    return root


def test_plant_two_stdout_rebinders_still_give_a_reading(tmp_path):
    root = _tree(tmp_path, {"adaptive_apex/__init__.py": "",
                            "adaptive_apex/a.py": REBINDER,
                            "adaptive_apex/b.py": REBINDER})
    got = LI.import_status(root, ["adaptive_apex/a.py", "adaptive_apex/b.py"], 60)
    assert got == {"adaptive_apex/a.py": "OK", "adaptive_apex/b.py": "OK"}


def test_plant_a_module_that_closes_stdout_still_gives_a_reading(tmp_path):
    root = _tree(tmp_path, {"adaptive_apex/__init__.py": "",
                            "adaptive_apex/c.py": "import sys\nsys.stdout.close()\n",
                            "adaptive_apex/bad.py": "import no_such_module_cl764\n"})
    got = LI.import_status(root, ["adaptive_apex/c.py", "adaptive_apex/bad.py"], 60)
    assert got["adaptive_apex/c.py"] == "OK"
    assert got["adaptive_apex/bad.py"].startswith("ModuleNotFoundError")   # a real break is still SEEN


def test_plant_a_dead_importer_is_named_not_called_a_time_out(tmp_path):
    root = _tree(tmp_path, {"adaptive_apex/__init__.py": "",
                            "adaptive_apex/die.py": "import os\nos._exit(3)\n"})
    got, why = LI.run_importer(root, ["adaptive_apex/die.py"], 60)
    assert got is None and why.startswith(LI.NO_READING) and "exited 3" in why, why
    assert LI.TIMED_OUT not in why


def test_twin_ordinary_modules_read_ok(tmp_path):
    root = _tree(tmp_path, {"adaptive_apex/__init__.py": "",
                            "adaptive_apex/ok.py": "X = 1\n"})
    assert LI.import_status(root, ["adaptive_apex/ok.py"], 60) == {"adaptive_apex/ok.py": "OK"}


def test_the_incident_set_reads_clean_on_this_tree():
    """The CL-755 fold's own import set: every module reached from
    id_registry.py, imported in one interpreter, gives a reading."""
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                          text=True, env=git_env.scrubbed()).stdout.strip()
    rd = LI.check(str(REPO), head, {"adaptive_apex/governance/id_registry.py":
                                    ("100644", subprocess.run(
                                        ["git", "rev-parse", f"{head}:adaptive_apex/governance/id_registry.py"],
                                        cwd=REPO, capture_output=True, text=True,
                                        env=git_env.scrubbed()).stdout.strip())})
    # skip only on a REAL overrun, read from the clock: the defect printed the
    # word "budget" for a 2.5 s run, so the note's words cannot be the test
    if rd.state == LI.UNMEASURED and rd.seconds >= 0.9 * LI.BUDGET_S:
        pytest.skip(f"a busy machine ran the check past its budget ({rd.seconds:.0f} s)")
    assert rd.state != LI.UNMEASURED, rd.note


def test_the_two_scripts_no_longer_rebind_stdout_at_import():
    for rel in ("scripts/mc_register_row_shape.py", "scripts/measure_register_row_shape.py"):
        text = (REPO / rel).read_text(encoding="utf-8")
        head, _, main = text.partition('if __name__ == "__main__":')
        assert "sys.stdout = " not in head, rel
        assert "reconfigure" in main, rel
