"""F149 / CL-616 RP-BUILD-1: the build sandbox's seal. A process at LOW integrity writes inside its LOW-labelled
sandbox and nowhere else. The full escape census is scripts/mc_build_sandbox.py; this pins the seal and its twin."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

pytestmark = pytest.mark.skipif(os.name != "nt", reason="the LOW integrity seal is Windows only")

from adaptive_apex.governance import low_integrity as LI          # noqa: E402

PROBE = (
    "import os, sys\n"
    "here = os.path.dirname(os.path.abspath(__file__))\n"
    "open(os.path.join(here, 'inside.txt'), 'w').write('x')\n"
    "try:\n"
    "    open(sys.argv[1], 'w').write('x')\n"
    "    print('OUTSIDE_WROTE')\n"
    "except PermissionError:\n"
    "    print('OUTSIDE_BLOCKED')\n"
)


@pytest.fixture()
def boxes():
    box = Path(tempfile.mkdtemp(prefix="sbx_t_"))
    outside = Path(tempfile.mkdtemp(prefix="sbx_out_"))      # a MEDIUM folder, standing in for the live tree
    (box / "out").mkdir()
    (box / "p.py").write_text(PROBE, encoding="utf-8")
    yield box, outside
    shutil.rmtree(box, ignore_errors=True)
    shutil.rmtree(outside, ignore_errors=True)


def test_plant_a_low_process_cannot_write_outside_its_sandbox_twin_it_writes_inside(boxes):
    box, outside = boxes
    LI.label_low(str(box))
    target = outside / "escape.txt"
    r = LI.run_low([sys.executable, str(box / "p.py"), str(target)], cwd=str(box), out_dir=str(box / "out"),
                   timeout_s=120)
    assert r["returncode"] == 0, r
    assert "OUTSIDE_BLOCKED" in r["stdout"] and not target.exists()
    assert (box / "inside.txt").exists()


def test_without_the_low_label_the_sandbox_itself_refuses_the_write(boxes):
    box, outside = boxes                                       # no label_low: the box is MEDIUM too
    r = LI.run_low([sys.executable, str(box / "p.py"), str(outside / "escape.txt")], cwd=str(box),
                   out_dir=str(outside), timeout_s=120)
    assert not (box / "inside.txt").exists()
