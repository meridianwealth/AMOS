"""CL-707 (F35-SITTING-RULING-ROUTE): the board's views printed a cluster DEFERRED to an occasion by his ruling
as READY, while the dispatcher and the claim route (CL-703) hold it.

`tools/fold_clusters.py` `next_view` is the ONE computation `--waves`, `--status` and the dispatcher read (CL-645);
it now leaves an all-deferred cluster out of the build waves, and both views print it on a DEFERRED line, neither
researched nor built. Hermetic: the cluster table, the register and the two ruling reads are planted.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import fold_clusters as FC  # noqa: E402
from adaptive_apex.alerts import rulings as RL  # noqa: E402

HELD = "F71-PERMISSION-OWNERS-DISAGREE"
OTHER = "F35-SITTING-RULING-ROUTE"


@pytest.fixture
def world(monkeypatch):
    table = {c.key: c for c in FC.CLUSTERS}
    keep = [table[HELD], table[OTHER]]
    live = {"221", table[OTHER].rows[-1]}

    def plant(deferred):
        monkeypatch.setattr(FC, "CLUSTERS", keep)
        monkeypatch.setattr(FC, "open_rows", lambda *a, **k: set(live))
        monkeypatch.setattr(FC, "done_keys", lambda *a, **k: set())
        monkeypatch.setattr(FC, "ruling_queue_ids", lambda: set())
        monkeypatch.setattr(RL, "deferred_ids", lambda *a, **k: set(deferred))
        return live
    return plant


def _wave_keys(B):
    return {c.key for w in B for c in w}


def test_plant_a_deferred_cluster_is_not_in_the_build_waves(world):
    """RED on d931b7e7: next_view packed F71 into a build wave although its one open row is DEFERRED."""
    live = world({"CL-221"})
    B, blocked, err = FC.next_view(live)
    assert err is None and HELD not in _wave_keys(B) and OTHER in _wave_keys(B)
    assert FC.deferred_held(live) == {HELD: ["CL-221"]}


def test_twin_an_undeferred_cluster_stays_in_the_build_waves(world):
    live = world(set())
    B, _blocked, _err = FC.next_view(live)
    assert {HELD, OTHER} <= _wave_keys(B)
    assert FC.deferred_held(live) == {}


@pytest.mark.parametrize("flag", ["--waves", "--status"])
def test_both_views_print_it_deferred_never_ready(world, capsys, flag):
    world({"CL-221"})
    FC.main([flag])
    out = capsys.readouterr().out
    assert "DEFERRED to an occasion" in out
    deferred_block = out.split("DEFERRED to an occasion", 1)[1]
    assert HELD in deferred_block
    before = out.split("DEFERRED to an occasion", 1)[0]
    ready_lines = [l for l in before.splitlines() if HELD in l]
    assert not ready_lines, ready_lines           # not in a build wave, not in the research layer
