"""I06 HC-PLANT-LEAK — a harness that sandboxes the creation loop's judge
moves every path the loop binds, and the three harnesses do so.
"""

from __future__ import annotations

import ast
import types
from pathlib import Path

from adaptive_apex.research.loop_sandbox import live_paths_left, redirect_loop_paths

REPO = Path(__file__).resolve().parents[1]


def _fake_loop(tmp_path):
    repo = tmp_path / "repo"
    mod = types.ModuleType("fake_loop")
    mod.REPO = repo
    mod.POOL = repo / "data" / "trials" / "kc4_pool.jsonl"
    mod.STATE = repo / "data" / "loop_state"
    mod.PROGRESS = mod.STATE / "bg_progress.jsonl"
    mod.LIVE_LAG = mod.STATE / "bg_regime_lag_live.json"
    mod.AS_TEXT = str(repo / "data" / "loop_state" / "bg_dials.json")
    mod.CACHE = repo / "data" / "cache"
    mod.CODE = repo / "scripts" / "x.py"
    mod.NUMBER = 504
    mod.NAME = "kc4_pool"
    return mod, repo


def test_every_path_under_the_data_folder_moves_and_nothing_else_does(tmp_path):
    mod, repo = _fake_loop(tmp_path)
    scratch = tmp_path / "scratch"
    moved = redirect_loop_paths(mod, scratch)
    assert set(moved) == {"POOL", "STATE", "PROGRESS", "LIVE_LAG", "AS_TEXT", "CACHE"}
    assert mod.LIVE_LAG == scratch / "loop_state" / "bg_regime_lag_live.json"
    assert mod.POOL == scratch / "trials" / "kc4_pool.jsonl"
    assert isinstance(mod.AS_TEXT, str) and mod.AS_TEXT.endswith("bg_dials.json")
    assert mod.CODE == repo / "scripts" / "x.py" and mod.NUMBER == 504
    assert live_paths_left(mod, repo / "data") == []


def test_what_is_left_live_is_named(tmp_path):
    mod, repo = _fake_loop(tmp_path)
    mod.POOL = tmp_path / "scratch" / "pool.jsonl"      # one moved by hand
    assert live_paths_left(mod, repo / "data") == [
        "AS_TEXT", "CACHE", "LIVE_LAG", "PROGRESS", "STATE"]


def test_the_real_loop_module_has_no_live_path_left_after_the_redirect(tmp_path):
    import scripts.loop_background as lb
    before = {k: v for k, v in vars(lb).items()}
    try:
        moved = redirect_loop_paths(lb, tmp_path / "scratch")
        assert "LIVE_LAG" in moved and "PROGRESS" in moved and "POOL" in moved
        assert live_paths_left(lb, REPO / "data") == []
    finally:
        for k, v in before.items():                 # the import is shared
            setattr(lb, k, v)


def test_every_harness_that_sandboxes_the_judge_moves_every_path():
    for rel in ("scripts/plant_strategies.py", "scripts/plant_buckets.py",
                "scripts/counterfactual_cost_rejudge.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
                 and getattr(n.func, "id", "") == "redirect_loop_paths"]
        assert calls, f"{rel} sandboxes the judge and moves two paths by hand"


# ---- I49 (2026-10-05; research/R-I49-harness-crash.md): the scratch mirrors
# the data folder's LAYOUT, never its contents — two-way.

def test_the_loops_first_write_into_a_redirected_folder_succeeds(tmp_path):
    mod, repo = _fake_loop(tmp_path)
    mod.DIALS = mod.STATE / "bg_regime_dials.json"
    scratch = tmp_path / "scratch"
    redirect_loop_paths(mod, scratch)
    # the write that raised on 192 of 192 cells of seed 20261004
    mod.DIALS.write_text("{}", encoding="utf-8")
    assert (scratch / "loop_state" / "bg_regime_dials.json").exists()
    assert mod.STATE.is_dir() and mod.CACHE.is_dir()


def test_no_live_file_is_copied_into_the_scratch(tmp_path):
    mod, repo = _fake_loop(tmp_path)
    live = repo / "data" / "loop_state"
    live.mkdir(parents=True)
    (live / "bg_regime_dials.json").write_text('{"24-7": 3.0}', encoding="utf-8")
    mod.DIALS = live / "bg_regime_dials.json"
    redirect_loop_paths(mod, tmp_path / "scratch")
    assert not Path(mod.DIALS).exists()          # hermetic: measured afresh, never inherited
    assert (live / "bg_regime_dials.json").read_text(encoding="utf-8") == '{"24-7": 3.0}'


# ---- CL-464 (F22, 2026-11-03; research/R-CL464-fence-roots.md): a SECOND
# redirect in one process moves every path into ITS scratch, never leaving one
# in the first run's.

def test_a_second_redirect_moves_every_path_into_the_second_scratch(tmp_path):
    mod, repo = _fake_loop(tmp_path)
    first, second = tmp_path / "first", tmp_path / "second"
    redirect_loop_paths(mod, first)
    moved = redirect_loop_paths(mod, second)
    # the plant: before CL-464 the second call moved NOTHING (every path was
    # already outside the data folder), so LIVE_LAG stayed in `first`
    assert set(moved) == {"POOL", "STATE", "PROGRESS", "LIVE_LAG", "AS_TEXT", "CACHE"}
    assert mod.LIVE_LAG == second / "loop_state" / "bg_regime_lag_live.json"
    assert mod.AS_TEXT == str(second / "loop_state" / "bg_dials.json")
    assert moved["LIVE_LAG"][0] == str(first / "loop_state" / "bg_regime_lag_live.json")
    assert live_paths_left(mod, repo / "data") == []
    assert mod.CODE == repo / "scripts" / "x.py" and mod.NUMBER == 504


def test_a_harness_assignment_after_the_redirect_still_wins_and_a_repoint_is_read(tmp_path):
    mod, repo = _fake_loop(tmp_path)
    redirect_loop_paths(mod, tmp_path / "first")
    mod.POOL = tmp_path / "own" / "pool.jsonl"            # the harness's own choice
    assert mod.POOL == tmp_path / "own" / "pool.jsonl"
    # a caller that re-points a path under ANOTHER data folder and redirects
    # from that folder is read from its current binding, not the first one
    other = tmp_path / "other_repo" / "data"
    mod.STATE = other / "loop_state"
    moved = redirect_loop_paths(mod, tmp_path / "third", data_root=other)
    assert moved == {"STATE": (str(other / "loop_state"), str(tmp_path / "third" / "loop_state"))}


def test_the_first_binding_is_kept_on_the_module_and_skipped_as_a_path(tmp_path):
    from adaptive_apex.research.loop_sandbox import ORIGINS_ATTR
    mod, repo = _fake_loop(tmp_path)
    redirect_loop_paths(mod, tmp_path / "first")
    origins = getattr(mod, ORIGINS_ATTR)
    assert origins["LIVE_LAG"] == repo / "data" / "loop_state" / "bg_regime_lag_live.json"
    assert ORIGINS_ATTR.startswith("__")                # never itself redirected
