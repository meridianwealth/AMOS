"""F236 / CL-1004 and CL-1012: a gate's fresh seed that equals one of its fixed seeds is named, not silently
collapsed; and a malformed R24 `seeds` field is named, never a crash.

Each RED plant is paired with a GREEN twin on the same path (R-24). The plants were run on HEAD 9c743bb5 before
the build and failed there (CL-1012: AttributeError in `conforms`; survey's fixed seeds read a string's
characters; CL-1004: no collision named by `run_gates`).
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import r24_conformance as R  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402

BASE = {"red": ["--plant-x: RED"], "green": ["the healthy run"], "same_path": "one world"}

GATE_SRC = '''"""a planted gate"""
import argparse, sys
R24 = {{"red": ["--plant-x"], "green": ["healthy"], "same_path": "one world",
        "seeds": {{"fixed": [7, {fixed}], "fresh": "{fresh}"}}}}
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.parse_args()
    return 1
if __name__ == "__main__":
    sys.exit(main())
'''


def _release(tmp_path, fixed, fresh):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mc_planted.py").write_text(GATE_SRC.format(fixed=fixed, fresh=fresh), encoding="utf-8")
    return tmp_path


def _run(root, on):
    def runner(argv, cwd, timeout):
        return {"rc": 1, "seconds": 0.1, "tail": "RED", "out": "RED"}
    res = RG.run_gates(root, {"gates": {"scripts/mc_planted.py": "planted"}}, python=sys.executable, on=on,
                       runner=runner, workers=1)
    return res["scripts/mc_planted.py"] if "scripts/mc_planted.py" in res else res["gates"]["scripts/mc_planted.py"]


# ---- CL-1012: malformed seeds are named, never a crash ----------------------------------------------------

def test_plant_string_seeds_are_named_not_a_crash():
    why = R.conforms(dict(BASE, seeds="none: a deterministic replay of a snapshot"))
    assert any("seeds" in w and "not a dict" in w for w in why), why


def test_twin_dict_seeds_conform():
    assert R.conforms(dict(BASE, seeds={"fixed": [7, 11], "fresh": "the run day"})) == []


def test_plant_string_fixed_is_not_read_as_characters(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mc_replay.py").write_text(
        'R24 = {"red": ["x"], "green": ["y"], "same_path": "z", '
        '"seeds": {"fixed": "none: a deterministic replay", "fresh": "not applicable"}}\n', encoding="utf-8")
    (tmp_path / "research").mkdir()
    gates = R.survey(str(tmp_path))["gates"]
    assert gates["mc_replay.py"]["fixed_seeds"] == ["none: a deterministic replay"], gates["mc_replay.py"]


def test_twin_integer_fixed_seeds_are_listed(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mc_seeded.py").write_text(
        'R24 = {"red": ["x"], "green": ["y"], "same_path": "z", '
        '"seeds": {"fixed": [11, 7], "fresh": "the run day"}}\n', encoding="utf-8")
    (tmp_path / "research").mkdir()
    assert R.survey(str(tmp_path))["gates"]["mc_seeded.py"]["fixed_seeds"] == [7, 11]


# ---- CL-1004: a fresh seed equal to a fixed one is named where the gate runs -------------------------------

def test_plant_run_day_equal_to_a_fixed_seed_is_named(tmp_path):
    root = _release(tmp_path, 20261130, "the run day, as --seed")
    res = _run(root, "2026-11-30")
    assert "20261130" in str(res.get("fresh_collapsed") or ""), res
    assert res["verdict"] == RG.RED                    # the annotation changes no verdict


def test_twin_run_day_unlike_every_fixed_seed_is_quiet(tmp_path):
    root = _release(tmp_path, 20261130, "the run day, as --seed")
    res = _run(root, "2026-12-01")
    assert not res.get("fresh_collapsed"), res


def test_plant_ordinal_fresh_equal_to_a_fixed_seed_is_named(tmp_path):
    root = _release(tmp_path, 739950, "the ordinal of --run-on")      # date(2026, 11, 30).toordinal()
    res = _run(root, "2026-11-30")
    assert "739950" in str(res.get("fresh_collapsed") or ""), res


def test_twin_ordinal_on_another_day_is_quiet(tmp_path):
    root = _release(tmp_path, 739950, "the ordinal of --run-on")
    assert not _run(root, "2026-11-29").get("fresh_collapsed")
