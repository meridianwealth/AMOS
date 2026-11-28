"""CL-464 (F22 `HARNESS-HYGIENE`, 2026-11-03; research/R-CL464-fence-roots.md):
the F22 gate's FENCE arm allows only each world's own scratch, refuses to
plant a target an allowed root contains, and counts a plant caught only at its
own site. The full worlds run in `scripts/mc_cl464_fence_roots.py`; these pin
the pieces without running the judge.
"""
from __future__ import annotations

import ast
import types
from pathlib import Path

from adaptive_apex.research import write_fence as W
from scripts import mc_f22_harness_hygiene as G

REPO = Path(__file__).resolve().parents[1]


def _targets(estate: Path) -> dict:
    return {"module_leak": estate / "data" / "loop_state" / "F22_PLANT_module_leak.json",
            "swallowed": estate / "data" / "forward" / "F22_PLANT_swallowed.json",
            "replace": estate / "data" / "tester" / "F22_PLANT_replace.json"}


def test_a_world_allows_only_its_own_scratch(tmp_path):
    assert G.own_roots(tmp_path / "s") == [tmp_path / "s"]


def test_a_target_inside_a_wide_root_is_named_and_one_outside_is_not(tmp_path):
    # the plant: the pre-fold roots, with the estate under the folder they allow
    estate, scratch = tmp_path / "estate", tmp_path / "scratch"
    scratch.mkdir()
    assert G.targets_inside_roots(_targets(estate), [scratch, tmp_path]) == [
        "module_leak", "replace", "swallowed"]
    # the twin: the fold's roots, the same estate
    assert G.targets_inside_roots(_targets(estate), G.own_roots(scratch)) == []


def _row(paths, hermetic=False, created=False, verdict=True):
    return {"verdict": verdict, "refused_paths": paths, "hermetic": hermetic,
            "live_file_created": created}


def test_a_plant_is_caught_only_at_its_own_site(tmp_path):
    tgt = W._norm(_targets(tmp_path)["replace"])
    stray = W._norm(tmp_path / "f22_honest_x" / "loop_state" / "bg_regime_lag_live.json")
    src = W._norm(tmp_path / "temp" / "f22_1.json")
    assert G.caught_at_site(_row([tgt]), tgt)                       # the twin
    assert not G.caught_at_site(_row([stray, tgt]), tgt)            # a stray refusal beside it
    assert not G.caught_at_site(_row([src]), tgt)                   # its own source, wrong site
    assert not G.caught_at_site(_row([tgt], created=True), tgt)     # it was written anyway
    assert not G.caught_at_site(_row([tgt], hermetic=True), tgt)
    assert not G.caught_at_site(_row([], verdict="NOT PLANTED"), tgt)


def test_the_fence_arm_never_allows_the_temp_folder():
    tree = ast.parse((REPO / "scripts" / "mc_f22_harness_hygiene.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "arm_fence")
    arms = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
            and isinstance(c.func, ast.Attribute) and c.func.attr == "arm"]
    assert arms, "the FENCE arm no longer arms the fence"
    for c in arms:
        assert "gettempdir" not in ast.unparse(c), ast.unparse(c)
    own = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "own_roots")
    assert "gettempdir" not in ast.unparse(own)


def test_the_gates_stale_sandbox_plant_reproduces_the_defect(tmp_path):
    from scripts.mc_cl464_fence_roots import legacy_redirect
    repo = tmp_path / "repo"
    mod = types.ModuleType("fake_loop")
    mod.REPO = repo
    mod.LIVE_LAG = repo / "data" / "loop_state" / "bg_regime_lag_live.json"
    legacy_redirect(mod, tmp_path / "first")
    assert legacy_redirect(mod, tmp_path / "second") == {}          # moves nothing
    assert mod.LIVE_LAG == tmp_path / "first" / "loop_state" / "bg_regime_lag_live.json"
