"""F74 / CL-871 (session A6, 2026-11-19): mc_cl636's live replay read 0 exposure days for both designs in
every estate copy, so K2c (0 < 0) was RED in every close and promotion. Two causes, both fixed:

* the copy carries no `.git` (benchmark.NEVER_COPIED), so the gate's `git log` on the live root read no first
  adds and no .gitignore versions: no spans, no days. The git facts are now read from the gate's own
  repository, which every copy's release clone carries;
* the copy's files are all born on the copy's day (Windows ctime is creation time). The copier now carries
  each `data/` file's LIVE birth in a sidecar, `benchmark.ESTATE_BIRTHS`, which the gate reads first.

Plants (RED on the base 477371db) and a twin (GREEN before and after).
"""
from __future__ import annotations

import datetime
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLANTED = "data/loop_state/zz_cl871_planted.jsonl"      # never in this repository's history


def _gate():
    spec = importlib.util.spec_from_file_location("cl871_mc_cl636", REPO / "scripts" / "mc_cl636_ignore_at_birth.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cl871_mc_cl636"] = mod
    spec.loader.exec_module(mod)
    return mod


def _root(root: Path, git: bool = True) -> Path:
    if git:
        from adaptive_apex.governance import git_env
        subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True,
                       env=git_env.scratch_env(str(root)))
    fp = root / PLANTED
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text("{}\n", encoding="utf-8")
    return root


def test_the_copier_writes_each_data_files_live_birth(tmp_path):
    from adaptive_apex.health import benchmark as B
    live = _root(tmp_path / "live")
    dest = _root(tmp_path / "copy", git=False)
    B._write_births(str(live), str(dest))
    got = json.loads((dest / B.ESTATE_BIRTHS).read_text(encoding="utf-8"))
    assert got == {PLANTED: B._birth_day(os.stat(live / PLANTED))}


def test_plant_a_copys_untracked_store_reads_its_carried_birth_not_today(tmp_path):
    G = _gate()
    copy = _root(tmp_path / "copy")
    (copy / ".estate_births.json").write_text(json.dumps({PLANTED: "2026-09-01"}), encoding="utf-8")
    assert G.births(str(copy)).get(PLANTED) == "2026-09-01"


def test_twin_the_live_tree_with_no_sidecar_reads_the_creation_time(tmp_path):
    G = _gate()
    live = _root(tmp_path / "live")
    want = datetime.date.fromtimestamp(os.path.getctime(live / PLANTED)).isoformat()
    assert G.births(str(live)).get(PLANTED) == want


def test_plant_a_root_without_git_still_reads_the_repositorys_history(tmp_path):
    """A copy has no .git; the first adds and .gitignore versions come from the gate's own repository."""
    G = _gate()
    copy = _root(tmp_path / "copy", git=False)
    first = G.births(str(copy))
    assert sum(1 for p in first if p != PLANTED) > 100, "the repository's first adds are read"
    assert G.gitignore_versions(str(G.REPO)), "the repository carries .gitignore history"
    src = (REPO / "scripts" / "mc_cl636_ignore_at_birth.py").read_text(encoding="utf-8")
    assert "versions = gitignore_versions(str(REPO))" in src
