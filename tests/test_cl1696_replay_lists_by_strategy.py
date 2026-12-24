"""F16 / CL-1696: the release replay's `unchanged` and `unmeasured` lists name STRATEGIES.

`tools/release.py` `replay_against_current` built both lists with `k.split("|", 1)[0]`, but a
multi-leg strategy's replay key is `S::instrument` (`adaptive_apex/testing/leg_keys.py` `leg_key`,
LEG_SEP `::`). So a two-leg strategy was listed by its two leg keys rather than its id, and a
strategy with one leg changed and one unchanged stayed in `unchanged` under a leg key the
`- set(changed)` subtraction could not remove. CL-1058 had fixed only `strategies_to_restart`.

The PLANTS run the SHIPPED `replay_against_current` with only its two replay subprocesses stubbed
(`run_replay`) and the release state planted; on HEAD 7a37fef2 they are RED. The GREEN twins run
the same path on bare single-leg ids and on the legacy `S|inst` keys, which HEAD already reads.
Every store here is planted under tmp_path; nothing live is read.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import window_restart as WR  # noqa: E402

DATES = ["2026-12-20", "2026-12-21", "2026-12-22"]


def _rt():
    spec = importlib.util.spec_from_file_location("release_tool_cl1696", REPO / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


def _leg(signals):
    return {"dates": list(DATES), "signals": list(signals)}


def _replay(tmp_path, monkeypatch, current: dict, candidate: dict) -> dict:
    """The shipped `replay_against_current`, its two replays answered from `current`/`candidate`."""
    rt = _rt()
    base = tmp_path / "temp"
    base.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(base))
    live = tmp_path / "live"
    rels = tmp_path / "releases"
    cur = rels / "r-current"
    (cur / "scripts").mkdir(parents=True)
    (cur / "scripts" / "replay_decisions.py").write_text("# planted\n", encoding="utf-8")
    cand = rels / "r-candidate"
    cand.mkdir()
    monkeypatch.setattr(rt.LR, "release_state", lambda _live: {"current": "r-current"})
    monkeypatch.setattr(rt.LR, "releases_dir", lambda _live: rels)

    def fake_run(root, *, python, on, out):
        return {"bars": len(DATES), "legs": current if Path(root) == cur else candidate}

    monkeypatch.setattr(rt, "run_replay", fake_run)
    return rt.replay_against_current(live, cand, python=sys.executable, on=dt.date(2026, 12, 24))


# ------------------------------------------------------------------ plants (RED on HEAD)

def test_plant_two_unchanged_legs_list_the_strategy_once(tmp_path, monkeypatch):
    legs = {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1])}
    r = _replay(tmp_path, monkeypatch, legs, legs)
    assert r["status"] == "RUN"
    assert r["unchanged"] == ["S"]
    assert r["unmeasured"] == [] and r["changed"] == {}


def test_plant_one_leg_changed_keeps_the_strategy_out_of_unchanged(tmp_path, monkeypatch):
    cur = {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1])}
    cand = {"S::A": _leg([1, 1, 1]), "S::B": _leg([0, 0, 1])}
    r = _replay(tmp_path, monkeypatch, cur, cand)
    assert sorted(r["changed"]) == ["S"] and r["changed"]["S"]["leg"] == "S::A"
    assert r["unchanged"] == []


def test_plant_an_unmeasured_leg_names_the_strategy_and_never_reads_unchanged(tmp_path, monkeypatch):
    """`diff_replays`' own rule: an unmeasured leg is 'never counted as unchanged'. A strategy with one
    leg unchanged and one unreplayable is unmeasured, and only that."""
    cur = {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1])}
    cand = {"S::A": _leg([1, 0, 1]), "S::B": {"error": "no bars"}}
    r = _replay(tmp_path, monkeypatch, cur, cand)
    assert r["unmeasured"] == ["S"]
    assert r["unchanged"] == []


def test_plant_every_listed_name_is_a_strategy_id(tmp_path, monkeypatch):
    cur = {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1]), "T": _leg([0, 1, 1]),
           "U::X": _leg([1, 1, 1]), "U::Y": _leg([1, 1, 0])}
    cand = {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1]), "T": _leg([0, 1, 1]),
            "U::X": _leg([0, 1, 1]), "U::Y": _leg([1, 1, 0])}
    r = _replay(tmp_path, monkeypatch, cur, cand)
    names = set(r["unchanged"]) | set(r["unmeasured"]) | set(r["changed"])
    assert names == {"S", "T", "U"}
    assert r["unchanged"] == ["S", "T"] and sorted(r["changed"]) == ["U"]
    assert set(r["legs"]) == set(cur)                      # the per-leg reading is still whole


# ------------------------------------------------------------------ twins (GREEN on HEAD and after)

def test_twin_bare_single_leg_ids_read_as_before(tmp_path, monkeypatch):
    cur = {"P": _leg([1, 0, 1]), "Q": _leg([0, 0, 1]), "R": _leg([1, 1, 1])}
    cand = {"P": _leg([1, 0, 1]), "Q": _leg([1, 0, 1]), "R": {"error": "gone"}}
    r = _replay(tmp_path, monkeypatch, cur, cand)
    assert r["unchanged"] == ["P"] and sorted(r["changed"]) == ["Q"] and r["unmeasured"] == ["R"]


def test_twin_legacy_pipe_keys_still_name_the_strategy(tmp_path, monkeypatch):
    legs = {"S|A": _leg([1, 0, 1]), "S|B": _leg([0, 0, 1])}
    r = _replay(tmp_path, monkeypatch, legs, legs)
    assert r["unchanged"] == ["S"]


# ------------------------------------------------------------------ the one owner of the lists

def test_replay_lists_is_the_one_reader_and_partitions_the_strategies():
    diff = WR.diff_replays(
        {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1]), "V::A": _leg([1, 0, 1]), "V::B": _leg([1, 1, 1]),
         "W": _leg([0, 0, 0])},
        {"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 1, 1]), "V::A": _leg([1, 0, 1]), "V::B": {"error": "x"},
         "W": _leg([0, 0, 0])})
    changed = WR.strategies_to_restart(diff)
    lists = WR.replay_lists(diff, changed)
    assert sorted(changed) == ["S"]
    assert lists == {"unchanged": ["W"], "unmeasured": ["V"]}


def test_replay_lists_changed_wins_over_unmeasured():
    """A strategy one of whose legs CHANGED restarts (`strategies_to_restart`); it is listed there and
    in neither other list, even when another leg of it could not be replayed."""
    diff = WR.diff_replays({"S::A": _leg([1, 0, 1]), "S::B": _leg([0, 0, 1])},
                           {"S::A": _leg([0, 0, 1]), "S::B": {"error": "x"}})
    changed = WR.strategies_to_restart(diff)
    assert sorted(changed) == ["S"]
    assert WR.replay_lists(diff, changed) == {"unchanged": [], "unmeasured": []}


def test_the_release_tool_no_longer_splits_leg_keys_itself():
    src = (REPO / "tools" / "release.py").read_text(encoding="utf-8")
    body = src.split("def replay_against_current", 1)[1].split("\ndef ", 1)[0]
    assert 'split("|"' not in body and "replay_lists" in body
