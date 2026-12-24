"""CL-1668 (F27): the CL-505 gate's live arm I5 re-derives each cluster's
founding rows from `tools/fold_clusters.py`'s git history. Before this fix it
took the rows of the formation commit (or of the last mechanism rewrite) and
never let a row LEAVE: a founder moved out of the cluster (F85's CL-286 to
F350, F360's CL-1524 back to F345) stayed in the derived founding set, so the
map's correctly re-pointed `founded_on` read as a disagreement and the gate
was RED on a correct map.

The history here is planted: `_git` is replaced, so no repository is read.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import tools.fold_clusters as FC                         # noqa: E402
import scripts.mc_cl505_mechanism_reading as G           # noqa: E402

KEY = "F99-PLANTED"


def _src(rows, mech="the founding defect"):
    return (f"Cluster(key={KEY!r}, mechanism={mech!r}, rows={tuple(rows)!r}, "
            f"files=('scripts/x.py',), tier=3)\n")


def _plant(monkeypatch, commits):
    """Each commit is the cluster's rows (and mechanism) at that commit."""
    shas = [f"{i:040x}" for i in range(1, len(commits) + 1)]
    by_sha = dict(zip(shas, commits))

    def fake_git(*a):
        if a[0] == "log":
            return "\n".join(shas) + "\n"
        if a[0] == "show":
            rows, mech = by_sha[a[1].split(":")[0]]
            return _src(rows, mech)
        raise AssertionError(a)
    monkeypatch.setattr(G, "_git", fake_git)
    return G.history_founding()[0][KEY]


def _cluster(rows, founded):
    return FC.Cluster(key=KEY, mechanism="the founding defect", rows=tuple(rows),
                      files=("scripts/x.py",), tier=3, founded_on=tuple(founded))


def _compare(founding, c):
    return G.live_compare([c], {KEY: founding}, set(), lambda c, live: {
        "reading": "DESCRIBES_OPEN"})


M = "the founding defect"


def test_red_plant_founder_moved_out_and_repointed_reads_no_mismatch(monkeypatch):
    """F85's shape: formed on 286, 711 joins, 286 moves out, founded_on is
    re-pointed to 711, the first remaining row. The map is correct."""
    founding = _plant(monkeypatch, [(("286",), M), (("286", "711"), M),
                                    (("711",), M)])
    out = _compare(founding, _cluster(["711"], ["711"]))
    assert out["founded_on_mismatch"] == {}, out


def test_red_plant_one_founder_of_many_moved_out(monkeypatch):
    """F360's shape: formed on 1524..1527, 1524 moves out, founded_on keeps
    the founders that remain."""
    founding = _plant(monkeypatch, [(("1524", "1525", "1526", "1527"), M),
                                    (("1525", "1526", "1527"), M)])
    out = _compare(founding, _cluster(["1525", "1526", "1527"],
                                      ["1525", "1526", "1527"]))
    assert out["founded_on_mismatch"] == {}, out


def test_green_twin_no_move_reads_no_mismatch(monkeypatch):
    founding = _plant(monkeypatch, [(("286",), M), (("286", "711"), M)])
    assert _compare(founding, _cluster(["286", "711"], ["286"])
                    )["founded_on_mismatch"] == {}


def test_a_departed_founder_left_in_founded_on_still_reads_as_a_mismatch(monkeypatch):
    """The fix must not accept anything: a map that keeps the departed row in
    founded_on is the stale map, and I5 reads it RED."""
    founding = _plant(monkeypatch, [(("1524", "1525"), M), (("1525",), M)])
    out = _compare(founding, _cluster(["1525"], ["1524", "1525"]))
    assert KEY in out["founded_on_mismatch"], out


def test_a_rewritten_mechanism_still_resets_the_founding_set(monkeypatch):
    """A3's re-founding of 2026-12-18: the founder leaves and the mechanism
    is restated for the rows that remain; those rows found it."""
    founding = _plant(monkeypatch, [(("778",), M), (("778", "800", "801"), M),
                                    (("800", "801"), "restated for 800 and 801")])
    assert founding == ("800", "801")
    assert _compare(founding, _cluster(["800", "801"], ["800", "801"])
                    )["founded_on_mismatch"] == {}


def test_a_join_after_a_repoint_does_not_widen_the_founding_set(monkeypatch):
    founding = _plant(monkeypatch, [(("286",), M), (("286", "711", "741"), M),
                                    (("711", "741"), M), (("711", "741", "900"), M)])
    assert "900" not in founding
    assert _compare(founding, _cluster(["711", "741", "900"], ["711"])
                    )["founded_on_mismatch"] == {}
