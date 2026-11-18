"""F74 / CL-832: gates that read RED at the head while their invariant held, each because a seam moved
under it (research/R-CL832-nine-gates.md). One test per repaired seam; each was seen RED on e1000271.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _run(script: str, *args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(REPO / "scripts" / script), *args], cwd=str(REPO),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def test_spawn_provenance_run_bare_as_the_close_runs_it_runs_every_plant(tmp_path):
    """The close runs a gate BARE (release_gates.signal_of). Bare used to be the clean run alone,
    which exits 1 by construction ("NO PLANT RAN"), so every close read the gate RED."""
    out = tmp_path / "sp.json"
    r = _run("mc_spawn_provenance.py", "--artifact", str(out))
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stdout[-800:]
    assert rec["verdict"].startswith("GREEN with every plant RED (5 of 5)")


def test_spawn_provenance_one_named_plant_still_runs_that_plant_alone(tmp_path):
    """The twin: a named plant is that plant's run alone, as before (no clean run, no other plant)."""
    out = tmp_path / "sp.json"
    _run("mc_spawn_provenance.py", "--plant-new-field", "--artifact", str(out))
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert sorted(rec["runs"]) == ["new-field"]
