"""F20 / CL-993 (session A8, 2026-11-30; research/R-CL993-benchmark-copied-a-worktree.md): the health
benchmark's K03 "regression" of 2026-11-29 (d2eb8a15) was a run from WORKTREE wt-A1. The runner copied its
own tree (`REPO` from `__file__`), a session's worktree carries no live stores under ARCH-06 §28.F, so the
copy held no `data/health/reach_state.json` and HC.reach ran its first night: SKIPPED, naming no module, graded
MISSED, and written into the append-only history as a REGRESSION that the ratchet test reads.

The build: a copy takes its CODE from the tree it is made from and its STORES from the §28.F live tree
(`benchmark.stores_root`, over `governance.live_root.live_root`); the runner refuses to record a run whose
stores are not the live tree's and records the store root on every row; the ratchet reads only rows taken on
the live stores (`benchmark.ratchet_previous`); `scripts/fix_blast.py`'s before-copy takes the same stores.

On the base 0f29ed8f: 10 RED, 1 GREEN (the behavioural twin, a copy from the live tree). Every plant is RED;
the twins that call a function the base lacks are RED there too, by AttributeError, not by assertion.
On the build: 11 GREEN.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.health import benchmark as bm

REPO = Path(__file__).resolve().parents[1]
HISTORY = REPO / "artifacts" / "health_benchmark" / "history.jsonl"
STATE = "data/health/reach_state.json"


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _main_tree(tmp_path: Path) -> Path:
    """A main git working tree holding the live stores and its own code."""
    m = tmp_path / "live"
    _write(m / STATE, json.dumps({"modules": ["adaptive_apex/x.py"]}))
    _write(m / "data" / "loop_state" / "bg_progress.jsonl", '{"i": 1}\n')
    _write(m / "adaptive_apex" / "x.py", "WHO = 'live'\n")
    subprocess.run(["git", "init", "-q", str(m)], check=True, capture_output=True,
                   env=git_env.scratch_env(str(m)))
    return m


def _worktree(tmp_path: Path, main: Path) -> Path:
    """A LINKED worktree of `main` as git lays it out (git-worktree(1), DETAILS): a `.git` FILE naming its
    git dir, whose `commondir` leads back to the main tree's `.git`. Its own code, and only the git-tracked
    residue of `data/` (none here) — no live store."""
    w = tmp_path / "wt-X"
    gd = main / ".git" / "worktrees" / "wt-X"
    gd.mkdir(parents=True)
    (gd / "commondir").write_text("../..\n", encoding="utf-8")
    _write(w / ".git", f"gitdir: {gd}\n")
    _write(w / "adaptive_apex" / "x.py", "WHO = 'worktree'\n")
    return w


# ------------------------------------------------------------------ the copy

def test_plant_a_copy_made_from_a_worktree_carries_the_live_stores(tmp_path):
    main = _main_tree(tmp_path)
    wt = _worktree(tmp_path, main)
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(wt), str(dest))
    assert (dest / STATE).is_file(), "the copy holds no live store: its nightly runs a first night"
    assert (dest / "data" / "loop_state" / "bg_progress.jsonl").is_file()


def test_twin_a_copy_made_from_the_live_tree_is_what_it_was(tmp_path):
    main = _main_tree(tmp_path)
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(main), str(dest))
    assert (dest / STATE).is_file()
    assert (dest / "adaptive_apex" / "x.py").read_text(encoding="utf-8") == "WHO = 'live'\n"


def test_plant_the_copy_runs_the_worktrees_code_beside_the_live_stores(tmp_path):
    main = _main_tree(tmp_path)
    wt = _worktree(tmp_path, main)
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(wt), str(dest))
    assert (dest / "adaptive_apex" / "x.py").read_text(encoding="utf-8") == "WHO = 'worktree'\n"
    assert (dest / STATE).is_file()


def test_twin_a_plain_folder_is_its_own_store_root(tmp_path):
    plain = tmp_path / "plain"
    _write(plain / STATE, "{}")
    assert bm.stores_root(str(plain)) == os.path.abspath(str(plain))
    dest = tmp_path / "copy"
    bm.make_estate_copy(str(plain), str(dest))
    assert (dest / STATE).read_text(encoding="utf-8") == "{}"


def test_a_copy_may_not_sit_inside_the_store_root(tmp_path):
    main = _main_tree(tmp_path)
    wt = _worktree(tmp_path, main)
    with pytest.raises(ValueError):
        bm.make_estate_copy(str(wt), str(main / "scratch" / "copy"))


# ------------------------------------------------------------------ the record

def test_plant_a_run_on_stores_that_are_not_the_live_trees_is_refused_recording(tmp_path):
    plain = tmp_path / "plain"
    _write(plain / STATE, "{}")
    why = bm.record_refusal(str(plain))
    assert why and "not the live tree" in why


def test_twin_a_run_from_a_worktree_resolves_to_the_live_tree_and_may_record(tmp_path):
    main = _main_tree(tmp_path)
    wt = _worktree(tmp_path, main)
    stores = bm.stores_root(str(wt))
    assert os.path.normcase(stores) == os.path.normcase(os.path.abspath(str(main)))
    assert bm.record_refusal(stores) is None


def _hist(run_on, grade, stores=None):
    h = {"run_on": run_on, "rows": [{"klass": "K03", "seed": 1, "target": "t", "grade": grade,
                                     "fresh": False}]}
    if stores is not None:
        h["stores"] = stores
    return h


def test_plant_a_store_less_row_neither_raises_nor_masks_a_regression():
    """The 2026-11-29 shape: CAUGHT on the live stores, then MISSED in a store-less copy. Read whole, that
    MISSED overwrote the CAUGHT and every later MISSED passed the ratchet."""
    hist = [_hist("2026-10-02", "CAUGHT"), _hist("2026-11-29", "MISSED")]
    now = [{"klass": "K03", "seed": 1, "target": "t", "grade": "MISSED"}]
    assert bm.regressions(bm.ratchet_previous(hist), now), "a real fall was masked by a store-less row"


def test_twin_a_row_that_records_live_stores_is_read_by_the_ratchet():
    hist = [_hist("2026-10-02", "CAUGHT"),
            _hist("2026-11-30", "MISSED", {"root": "L", "live": True, "code_root": "W"})]
    now = [{"klass": "K03", "seed": 1, "target": "t", "grade": "MISSED"}]
    assert bm.regressions(bm.ratchet_previous(hist), now) == []
    assert not bm.on_live_stores(_hist("2026-11-30", "CAUGHT", {"root": "W", "live": False}))


def test_the_recorded_2026_11_29_row_is_read_as_store_less_and_every_earlier_row_as_live():
    rows = [json.loads(line) for line in HISTORY.read_text(encoding="utf-8").splitlines() if line.strip()]
    worktree_run = [h for h in rows if h.get("run_on") == "2026-11-29" and h.get("head") == "9343e67e"]
    assert len(worktree_run) == 1 and not bm.on_live_stores(worktree_run[0])
    assert all(bm.on_live_stores(h) for h in rows if h.get("run_on", "") < bm.LIVE_STORES_UNPROVEN_FROM)


# ------------------------------------------------------------------ fix_blast's before-copy

def test_plant_fix_blasts_before_copy_from_a_worktree_takes_the_live_stores(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO))
    import scripts.fix_blast as fb
    monkeypatch.setattr(fb, "tracked_at", lambda rev, dest, include_config=False: [])
    main = _main_tree(tmp_path)
    wt = _worktree(tmp_path, main)
    dest = tmp_path / "before"
    fb.make_before(str(wt), str(dest), "HEAD")
    assert (dest / STATE).is_file(), "the before-copy and the after-copy would read different stores"
