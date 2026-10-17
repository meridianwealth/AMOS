"""CL-244, addendum 717 ruling 3: a release restarts a strategy's evaluation
window only where the replay shows its decisions changed; otherwise the window
carries on. `adaptive_apex/testing/window_restart.py`.

PLANT: a restart written on a word (no differing bars) is refused. TWIN: one
on a replay that differs is written, and the forward-path readers start the
window there while every other strategy's path is untouched.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.testing import window_restart as WR    # noqa: E402

ROWS = [
    {"strategy_id": "S-A", "last_date": "2026-10-01", "equity": 1.00},
    {"strategy_id": "S-A", "last_date": "2026-10-10", "equity": 1.02},
    {"strategy_id": "S-A", "last_date": "2026-10-17", "equity": 1.03},
    {"strategy_id": "S-A|ibkr", "last_date": "2026-10-10", "equity": 1.01},
    {"strategy_id": "S-AB", "last_date": "2026-10-01", "equity": 0.99},    # a longer id sharing the prefix
    {"strategy_id": "S-B", "last_date": "2026-10-01", "equity": 1.00},
]


def test_plant_a_restart_on_a_word_is_refused_and_the_twin_on_a_differing_replay_is_written(tmp_path):
    with pytest.raises(WR.WindowRestartMisuse):
        WR.restart(tmp_path, "S-A", on="2026-10-17", release="r1", reason="said so", replay={"bars_differing": 0})
    with pytest.raises(WR.WindowRestartMisuse):
        WR.restart(tmp_path, "S-A", on="2026-10-17", release="r1", reason="said so", replay={})
    assert WR.rows(tmp_path) == []
    row = WR.restart(tmp_path, "S-A", on="2026-10-10", release="r1", reason="replay",
                     replay={"bars_compared": 30, "bars_differing": 4, "first_differing": "2026-10-03"})
    assert row["from_date"] == "2026-10-10" and WR.starts(tmp_path) == {"S-A": "2026-10-10"}


def test_apply_starts_the_restarted_window_and_leaves_every_other_path_alone():
    out = WR.apply(ROWS, {"S-A": "2026-10-10"})
    kept = [(r["strategy_id"], r["last_date"]) for r in out]
    assert ("S-A", "2026-10-01") not in kept                # before the restart: gone from the window
    assert ("S-A", "2026-10-10") in kept and ("S-A", "2026-10-17") in kept
    assert ("S-A|ibkr", "2026-10-10") in kept               # a leg follows its strategy
    assert ("S-AB", "2026-10-01") in kept                   # a longer id is NOT the restarted one
    assert ("S-B", "2026-10-01") in kept                    # carries on
    assert WR.apply(ROWS, {}) == ROWS                       # no restart anywhere: identity


def test_the_newest_restart_wins_and_windowed_reads_the_live_ledger(tmp_path):
    WR.restart(tmp_path, "S-A", on="2026-10-05", release="r1", reason="first", replay={"bars_differing": 1})
    WR.restart(tmp_path, "S-A", on="2026-10-10", release="r2", reason="second", replay={"bars_differing": 2})
    assert WR.starts(tmp_path) == {"S-A": "2026-10-10"}
    assert [r["last_date"] for r in WR.windowed(tmp_path, ROWS) if r["strategy_id"] == "S-A"] == ["2026-10-10", "2026-10-17"]


def test_diff_replays_reads_changed_unchanged_and_unmeasured_and_restarts_only_the_changed():
    cur = {"S-A|X": {"dates": ["d1", "d2", "d3"], "signals": [1, 0, 1]},
           "S-B|Y": {"dates": ["d1", "d2", "d3"], "signals": [0, 0, 0]},
           "S-C|Z": {"dates": ["d1"], "signals": [1]}}
    cand = {"S-A|X": {"dates": ["d1", "d2", "d3"], "signals": [1, 1, 1]},     # d2 differs
            "S-B|Y": {"dates": ["d1", "d2", "d3"], "signals": [0, 0, 0]},     # same
            "S-C|Z": {"error": "BLOCKED"},                                    # one side could not replay
            "S-D|W": {"dates": ["d1"], "signals": [0]}}                       # only on one side
    d = WR.diff_replays(cur, cand)
    assert d["S-A|X"]["status"] == "CHANGED" and d["S-A|X"]["bars_differing"] == 1 and d["S-A|X"]["first_differing"] == "d2"
    assert d["S-B|Y"]["status"] == "UNCHANGED" and d["S-B|Y"]["bars_compared"] == 3
    assert d["S-C|Z"]["status"] == "UNMEASURED" and d["S-D|W"]["status"] == "UNMEASURED"
    assert list(WR.strategies_to_restart(d)) == ["S-A"]


def test_the_replay_bar_count_is_the_ruled_forward_floor():
    from adaptive_apex.testing.evidence_sizing import MIN_FORWARD_OBS
    assert WR.REPLAY_BARS == MIN_FORWARD_OBS == 30
