"""CL-1147 (F35, session A2; `research/R-CL1147-owed-pool.md`).

`scripts/mc_cl307_ruling_record.py` and `scripts/mc_cl313_ruling_anchor.py` draw up to six OWED rows from a clone of the
register and crashed (`ValueError: Sample larger than population`) whenever Hussain owed fewer. The clone is now
topped up with synthetic owed rows, in the clone only, so the gate's verdict never follows the queue's length.
"""
from __future__ import annotations

import importlib.util
import random
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]
GATES = ["scripts/mc_cl307_ruling_record.py", "scripts/mc_cl313_ruling_anchor.py"]


def _load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem + "_t1147", REPO / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _row(n: int, needs: str) -> str:
    return " | ".join([f"| **CL-{n}**", "**[GATES]** a fault", "`x.py`", "today", "evidence", "why", "eng", needs,
                       "-", "OPEN |"])


def _vault(tmp: Path, owed: int) -> Path:
    v = tmp / "v"
    reg = v / RR.OPEN_ITEMS_REL
    reg.parent.mkdir(parents=True)
    rows = [_row(100 + i, "**YES** - whether to do the thing") for i in range(owed)] + [_row(200, "no")]
    reg.write_text("# open items\n\n| Seq | Fault |\n|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    for cmd in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@l"],
                ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(v)] + cmd, check=True, env=git_env.scrubbed())
    return v


@pytest.mark.parametrize("gate", GATES)
def test_plant_a_short_owed_pool_is_topped_up_in_the_clone(gate, tmp_path):
    g = _load(gate)
    v = _vault(tmp_path, 2)
    assert g._owed_count(g.register(v)) == 2
    assert g.top_up_owed(v) == 4
    assert g._owed_count(g.register(v)) == 6
    pool = [ln.split(" | ")[0].strip("| *") for ln in g.register(v).split("\n") if "synthetic owed ruling" in ln]
    assert len(random.Random(1).sample(sorted(pool + ["CL-100", "CL-101"]), 6)) == 6
    head = subprocess.run(["git", "-C", str(v), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"], capture_output=True,
                          env=git_env.scrubbed()).stdout.decode("utf-8")
    assert head.count("synthetic owed ruling") == 4                     # committed in the clone, as head_blob reads


@pytest.mark.parametrize("gate", GATES)
def test_twin_a_full_pool_is_left_untouched(gate, tmp_path):
    g = _load(gate)
    v = _vault(tmp_path, 7)
    before = g.register(v)
    assert g.top_up_owed(v) == 0 and g.register(v) == before
