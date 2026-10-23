"""CL-378 (F106): the suite's two lanes, `suite_lanes`, and the live-state
manifest the conftest reads (`tests/live_state_tests.json`).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.governance import suite_lanes as LN

REPO = Path(__file__).resolve().parents[1]
M = {"tests/test_a.py::test_live": {"reads": "data/tester/x.jsonl", "reason": "asserts on live rows"},
     "tests/test_b.py::test_param": {"reads": ["data/a", "data/b"], "reason": "every parameter reads live"}}
IDS = ["tests/test_a.py::test_code", "tests/test_a.py::test_live",
       "tests/test_b.py::test_param[x]", "tests/test_b.py::test_param[y]", "tests/test_c.py::test_c"]


def test_all_runs_everything_so_an_ordinary_run_is_unchanged():
    assert LN.partition(IDS, M, LN.ALL) == (IDS, [])


def test_the_two_lanes_are_a_partition_of_the_collection():
    hk, hd = LN.partition(IDS, M, LN.HERMETIC)
    lk, ld = LN.partition(IDS, M, LN.LIVE)
    assert set(hk) & set(lk) == set() and set(hk) | set(lk) == set(IDS)
    assert hd == lk and ld == hk                        # what one lane drops, the other runs
    assert lk == ["tests/test_a.py::test_live", "tests/test_b.py::test_param[x]",
                  "tests/test_b.py::test_param[y]"]     # a function entry covers its parameters


def test_an_unknown_lane_and_an_unreadable_manifest_raise_never_default(tmp_path):
    with pytest.raises(LN.ManifestInvalid):
        LN.requested_lane({LN.ENV_LANE: "sealed"})
    assert LN.requested_lane({}) == LN.ALL
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "live_state_tests.json").write_text("[1, 2]")
    with pytest.raises(LN.ManifestInvalid):
        LN.load(tmp_path)
    (tmp_path / "tests" / "live_state_tests.json").write_text("{not json")
    with pytest.raises(LN.ManifestInvalid):
        LN.load(tmp_path)
    assert LN.load(tmp_path / "absent") == {}


def test_the_census_refuses_a_stale_a_reasonless_and_a_storeless_entry():
    assert LN.census(M, IDS) == []
    bad = dict(M)
    bad["tests/test_a.py::test_renamed"] = {"reads": "data/x", "reason": "r"}
    bad["tests/test_c.py::test_c"] = {"reads": "data/x", "reason": " "}
    bad["tests/test_a.py::test_code"] = {"reason": "no store named"}
    why = LN.census(bad, IDS)
    assert any("test_renamed: names no collected test" in w for w in why)
    assert any("test_c: no reason" in w for w in why)
    assert any("test_code: no reads" in w for w in why)


def test_the_real_manifest_is_sound_against_this_collection(request):
    """Every entry has a store and a reason and names a collected test. Entries
    whose FILE was not collected in this run are not judged (a one-file run)."""
    manifest = LN.load(REPO)
    assert manifest, "the live-state manifest is missing or empty"
    collected = getattr(request.config, "_amos_collected_ids", None)
    assert collected is not None, "the conftest did not record the collection"
    files = {c.split("::", 1)[0] for c in collected}
    judged = {k: v for k, v in manifest.items() if k.split("::", 1)[0] in files}
    assert LN.census(judged, collected) == []


def test_every_declared_store_is_live_content_never_a_tracked_fixture():
    """A live-state test is one that reads what the loops write; a store the
    commit itself carries is a fixture, and its test belongs in the hermetic lane."""
    import subprocess
    from adaptive_apex.governance import git_env
    tracked = set(subprocess.run(["git", "-C", str(REPO), "ls-files", "data", "artifacts"],
                                 capture_output=True, text=True, env=git_env.scrubbed()).stdout.split())
    if not tracked:
        pytest.skip("no git index here (a sealed export): checked in the tree")
    for k, v in LN.load(REPO).items():
        reads = v["reads"] if isinstance(v["reads"], list) else [v["reads"]]
        for r in reads:
            assert r not in tracked, f"{k} declares {r}, which the commit tracks: a fixture, not live state"


def test_the_manifest_file_is_one_object_of_entries():
    data = json.loads((REPO / LN.MANIFEST).read_text(encoding="utf-8"))
    assert set(data) >= {"tests", "measured"}, "the manifest names the measurement it came from"
